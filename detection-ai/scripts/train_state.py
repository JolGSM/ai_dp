"""눈/입 상태 분류 모델 학습 -> 임계값 선택(val) -> 평가(test) -> ONNX 저장.

사용 예 (detection-ai/ 에서 실행):
    uv run python scripts/train_state.py
결과: runs/state/<name>/ 의 best.pt, model.onnx, metrics.json
"""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler

from detection_ai.state_net import INPUT_SIZE, TASKS, StateNet

ROOT = Path(__file__).resolve().parents[1]
CROPS_DIR = ROOT / "data" / "crops"
FREEZE_EPOCHS = 2               # 처음엔 분류 head만 학습
PATIENCE = 6


def uniform(low: float, high: float) -> float:
    return low + (high - low) * torch.rand(1).item()   # torch 난수라 워커마다 시드가 다르다


class CropDataset(Dataset):
    def __init__(self, rows: list[dict], train: bool) -> None:
        self.rows, self.train = rows, train

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, i: int):
        row = self.rows[i]
        image = cv2.imdecode(np.fromfile(CROPS_DIR / row["path"], np.uint8), cv2.IMREAD_GRAYSCALE)
        scale, angle, dx, dy = 1.0, 0.0, 0.0, 0.0
        if self.train:
            scale, angle, dx, dy = uniform(0.8, 1.25), uniform(-20, 20), uniform(-8, 8), uniform(-8, 8)
        size = image.shape[0]
        matrix = cv2.getRotationMatrix2D((size / 2 + dx, size / 2 + dy), angle, scale)
        matrix[:, 2] += (INPUT_SIZE - size) / 2 - np.array([dx, dy])
        image = cv2.warpAffine(image, matrix, (INPUT_SIZE, INPUT_SIZE), borderMode=cv2.BORDER_REPLICATE)
        if self.train:
            image = self.augment(image)
        x = torch.from_numpy(image.copy()).float().expand(3, -1, -1)
        return x, TASKS.index(row["task"]), float(row["label"])

    @staticmethod
    def augment(image: np.ndarray) -> np.ndarray:
        if uniform(0, 1) < 0.5:
            image = image[:, ::-1]
        if uniform(0, 1) < 0.3:                         # 저해상도 웹캠
            k = int(uniform(20, 60))
            image = cv2.resize(cv2.resize(image, (k, k), interpolation=cv2.INTER_AREA),
                               (INPUT_SIZE, INPUT_SIZE))
        image = image.astype(np.float32)
        mean = image.mean()                             # 대비, 밝기, 노이즈
        image = (image - mean) * uniform(0.6, 1.4) + mean * uniform(0.5, 1.5)
        image += torch.randn(image.shape).numpy() * uniform(0, 10)
        return np.clip(image, 0, 255)


@torch.no_grad()
def predict(model, loader, device):
    """-> (확률, task 번호, 정답) 배열"""
    model.eval()
    probs, tasks, labels = [], [], []
    for x, t, y in loader:
        probs.append(model(x.to(device)).cpu().sigmoid().gather(1, t[:, None])[:, 0])
        tasks.append(t)
        labels.append(y)
    return tuple(torch.cat(v).numpy() for v in (probs, tasks, labels))


def score(probs, labels, threshold) -> dict:
    pred, true = probs >= threshold, labels == 1
    tp = (pred & true).sum()
    precision, recall = tp / max(pred.sum(), 1), tp / max(true.sum(), 1)
    return {"precision": float(precision), "recall": float(recall),
            "f1": float(2 * precision * recall / max(precision + recall, 1e-9))}


def pick_threshold(probs, labels) -> float:
    """F1이 최고점과 거의 같은 구간의 가운데 값 (경계에 걸친 값보다 안정적)."""
    grid = np.arange(0.2, 0.91, 0.01)
    f1 = np.array([score(probs, labels, t)["f1"] for t in grid])
    good = grid[f1 >= f1.max() - 0.005]
    return round(float((good[0] + good[-1]) / 2), 3)


def export_onnx(model, path: Path) -> None:
    model = model.cpu().eval()
    x = torch.rand(3, 3, INPUT_SIZE, INPUT_SIZE) * 255
    torch.onnx.export(model, (x,), str(path), input_names=["x"], output_names=["logits"],
                      dynamic_axes={"x": {0: "n"}, "logits": {0: "n"}}, dynamo=False)
    session = ort.InferenceSession(path.read_bytes(), providers=["CPUExecutionProvider"])
    with torch.no_grad():
        diff = np.abs(session.run(None, {"x": x.numpy()})[0] - model(x).numpy()).max()
    if diff > 1e-2:
        raise RuntimeError(f"ONNX 출력이 PyTorch와 다릅니다: {diff}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=25)
    parser.add_argument("--batch", type=int, default=128)
    parser.add_argument("--lr", type=float, default=5e-4)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--name", default="train", help="runs/state/ 하위 실행 이름")
    args = parser.parse_args()
    torch.manual_seed(42)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    with open(CROPS_DIR / "manifest.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    split = {s: [r for r in rows if r["split"] == s] for s in ("train", "val", "test")}
    for name, part in split.items():
        if len({(r["task"], r["label"]) for r in part}) < 4:
            raise SystemExit(f"{name}에 없는 클래스가 있습니다. extract_dataset.py의 --persons-per-env를 늘리세요.")

    counts = Counter((r["task"], r["label"]) for r in split["train"])
    sampler = WeightedRandomSampler([1 / counts[r["task"], r["label"]] for r in split["train"]],
                                    len(split["train"]))
    train_loader = DataLoader(CropDataset(split["train"], True), args.batch, sampler=sampler,
                              num_workers=args.workers, persistent_workers=args.workers > 0,
                              drop_last=len(split["train"]) > args.batch)
    val_loader = DataLoader(CropDataset(split["val"], False), 256, num_workers=args.workers)
    test_loader = DataLoader(CropDataset(split["test"], False), 256, num_workers=args.workers)

    model = StateNet(pretrained=True).to(device)
    print(f"device={device}, 파라미터 {sum(p.numel() for p in model.parameters()) / 1e6:.2f}M, "
          + ", ".join(f"{k} {len(v)}" for k, v in split.items()))
    optimizer = torch.optim.AdamW(model.parameters(), args.lr, weight_decay=0.01)
    scheduler = torch.optim.lr_scheduler.OneCycleLR(
        optimizer, args.lr, total_steps=args.epochs * len(train_loader), pct_start=0.15)
    out = ROOT / "runs" / "state" / args.name
    out.mkdir(parents=True, exist_ok=True)

    best, wait = float("inf"), 0
    for epoch in range(1, args.epochs + 1):
        frozen = epoch <= FREEZE_EPOCHS
        model.net.features.requires_grad_(not frozen)
        model.train()
        if frozen:
            model.net.features.eval()                   # BatchNorm 통계도 고정
        total = 0.0
        for x, t, y in train_loader:
            x, t, y = x.to(device), t.to(device), y.float().to(device)
            logits = model(x).gather(1, t[:, None])[:, 0]   # 해당 부위의 출력만 학습
            loss = F.binary_cross_entropy_with_logits(logits, y * 0.95 + 0.025)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            scheduler.step()
            total += loss.item()

        p, t, y = predict(model, val_loader, device)
        correct = np.clip(np.where(y == 1, p, 1 - p), 1e-6, 1)
        val_loss = float(np.mean([-np.log(correct[(t == k) & (y == v)]).mean()
                                  for k in range(len(TASKS)) for v in (0, 1)]))   # 클래스 균형 loss
        print(f"epoch {epoch:2d} | train {total / len(train_loader):.4f} | val {val_loss:.4f}")
        if val_loss < best:
            best, wait = val_loss, 0
            torch.save(model.state_dict(), out / "best.pt")
        else:
            wait += 1
            if wait >= PATIENCE:
                print("조기 종료")
                break

    model.load_state_dict(torch.load(out / "best.pt", map_location=device, weights_only=True))
    vp, vt, vy = predict(model, val_loader, device)
    tp, tt, ty = predict(model, test_loader, device)
    metrics = {}
    for k, task in enumerate(TASKS):
        threshold = pick_threshold(vp[vt == k], vy[vt == k])
        metrics[task] = {"threshold": threshold, **score(tp[tt == k], ty[tt == k], threshold)}
        print(f"[test] {'눈 감김' if task == 'eye' else '입 벌림'}: "
              + ", ".join(f"{n} {v:.3f}" for n, v in metrics[task].items()))
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    export_onnx(model, out / "model.onnx")
    print(f"저장 완료: {out}")


if __name__ == "__main__":
    main()
