import argparse
import json
import shutil
import sys
import time
import zipfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from rich.columns import Columns
from rich.console import Console
from rich.panel import Panel
from rich.progress import BarColumn, Progress, TaskProgressColumn, TextColumn, TimeElapsedColumn, TimeRemainingColumn
from rich.rule import Rule
from rich.table import Table
from ultralytics import RTDETR

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).parent
RAW_ROOT = ROOT / "data" / "raw" / "학습 태도"
STUDY_DIR = ROOT / "data" / "study_processed"
STUDY_YAML = ROOT / "data" / "study_dataset.yaml"
DEFAULT_WEIGHTS = ROOT / ".." / "runs" / "detect" / "runs" / "distraction_rtdetr" / "weights" / "best.pt"

CLASS_NAMES = {
    0: "face_normal",
    1: "face_distracted",
    2: "face_drowsy",
}

console = Console()
_total_epochs = 0
_train_start = 0.0
_epoch_start = 0.0
_epoch_times: list[float] = []
_history: list[dict] = []


@dataclass(frozen=True)
class ImageRef:
    kind: str
    path: Path
    member: str | None = None


def class_id_for(category: str | None, emotion: str | None) -> int | None:
    if category == "졸음":
        return 2
    if category == "집중":
        return 0
    if category == "집중하지않음":
        return 1
    return None


def bbox_to_yolo(face_box: list, width: int, height: int) -> tuple[float, float, float, float] | None:
    if not face_box or len(face_box) != 2:
        return None
    (x1, y1), (x2, y2) = face_box
    x1, x2 = sorted((float(x1), float(x2)))
    y1, y2 = sorted((float(y1), float(y2)))
    bw = x2 - x1
    bh = y2 - y1
    if bw <= 0 or bh <= 0 or width <= 0 or height <= 0:
        return None
    return ((x1 + x2) / 2 / width, (y1 + y2) / 2 / height, bw / width, bh / height)


def build_image_index(image_root: Path, extra_image_root: Path | None) -> dict[str, ImageRef]:
    roots = []
    candidate = image_root / "01.원천데이터"
    if candidate.exists():
        roots.append(candidate)
    if extra_image_root and extra_image_root.exists():
        roots.append(extra_image_root)

    index: dict[str, ImageRef] = {}
    for root in roots:
        for path in root.rglob("*"):
            if path.suffix.lower() in {".jpg", ".jpeg", ".png"}:
                index.setdefault(path.name, ImageRef("file", path))
            elif path.suffix.lower() == ".zip":
                try:
                    with zipfile.ZipFile(path) as zf:
                        for name in zf.namelist():
                            if Path(name).suffix.lower() in {".jpg", ".jpeg", ".png"}:
                                index.setdefault(Path(name).name, ImageRef("zip", path, name))
                except zipfile.BadZipFile:
                    continue
    return index


def copy_image(ref: ImageRef, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if ref.kind == "file":
        shutil.copy2(ref.path, out_path)
        return
    with zipfile.ZipFile(ref.path) as zf:
        with zf.open(ref.member) as src, out_path.open("wb") as dst:
            shutil.copyfileobj(src, dst)


def write_dataset_yaml() -> None:
    STUDY_YAML.write_text(
        "\n".join(
            [
                f"path: {STUDY_DIR.as_posix()}",
                "train: images/train",
                "val: images/val",
                "",
                "nc: 3",
                "names:",
                "  0: face_normal",
                "  1: face_distracted",
                "  2: face_drowsy",
                "",
            ]
        ),
        encoding="utf-8",
    )


def prepare_split(split: str, json_paths: list[Path], image_index: dict[str, ImageRef]) -> dict:
    img_out = STUDY_DIR / "images" / split
    lbl_out = STUDY_DIR / "labels" / split
    img_out.mkdir(parents=True, exist_ok=True)
    lbl_out.mkdir(parents=True, exist_ok=True)

    stats = Counter()
    class_counts = Counter()

    for json_path in json_paths:
        stats["json"] += 1
        data = json.loads(json_path.read_text(encoding="utf-8-sig"))
        image = data.get("이미지", {})
        image_name = image.get("format")
        ref = image_index.get(image_name)
        if not ref:
            stats["missing_image"] += 1
            continue

        cid = class_id_for(image.get("category", {}).get("name"), image.get("emotion"))
        yolo = bbox_to_yolo(image.get("face_box"), int(image.get("width", 0)), int(image.get("height", 0)))
        if cid is None or yolo is None:
            stats["skipped_label"] += 1
            continue

        stem = Path(image_name).stem
        out_img = img_out / image_name
        out_lbl = lbl_out / f"{stem}.txt"
        if not out_img.exists():
            copy_image(ref, out_img)
        out_lbl.write_text(f"{cid} {yolo[0]:.6f} {yolo[1]:.6f} {yolo[2]:.6f} {yolo[3]:.6f}\n", encoding="utf-8")
        stats["written"] += 1
        class_counts[cid] += 1

    stats["images_indexed"] = len(image_index)
    return {"stats": stats, "class_counts": class_counts}


def prepare_dataset(image_root: Path | None = None) -> None:
    write_dataset_yaml()

    label_root = RAW_ROOT / "02.라벨링데이터"
    # 클래스별 층화 80/20 split: 폴더 단위 분리 시 특정 클래스가 한쪽에만 몰리는 문제 방지
    by_class: dict[int, list[Path]] = {}
    for json_path in sorted(label_root.rglob("*.json")):
        data = json.loads(json_path.read_text(encoding="utf-8-sig"))
        image = data.get("이미지", {})
        cid = class_id_for(image.get("category", {}).get("name"), image.get("emotion"))
        if cid is not None:
            by_class.setdefault(cid, []).append(json_path)

    train_jsons: list[Path] = []
    val_jsons: list[Path] = []
    for cid, paths in sorted(by_class.items()):
        split_idx = max(1, int(len(paths) * 0.8))
        train_jsons.extend(paths[:split_idx])
        val_jsons.extend(paths[split_idx:])

    image_index = build_image_index(RAW_ROOT, image_root)
    if not image_index:
        raise RuntimeError(
            f"원천 이미지가 없습니다. {RAW_ROOT / '01.원천데이터'} 에 jpg/png 이미지를 넣어주세요."
        )

    table = Table(title="Study dataset prepare", header_style="bold cyan")
    table.add_column("split")
    table.add_column("json", justify="right")
    table.add_column("written", justify="right")
    table.add_column("missing_image", justify="right")
    table.add_column("classes")

    for split, json_paths in [("train", train_jsons), ("val", val_jsons)]:
        result = prepare_split(split, json_paths, image_index)
        stats = result["stats"]
        class_counts = result["class_counts"]
        classes = ", ".join(f"{CLASS_NAMES[k]}={v}" for k, v in sorted(class_counts.items()))
        table.add_row(split, str(stats["json"]), str(stats["written"]), str(stats["missing_image"]), classes)

    console.print(table)


def reset_training_state() -> None:
    global _total_epochs, _train_start, _epoch_start, _epoch_times, _history
    _total_epochs = 0
    _train_start = 0.0
    _epoch_start = 0.0
    _epoch_times = []
    _history = []


def on_train_start(trainer):
    global _total_epochs, _train_start
    _total_epochs = trainer.epochs
    _train_start = time.time()
    info = Table.grid(padding=(0, 2))
    info.add_row("[cyan]mode[/]", "study fine-tune")
    info.add_row("[cyan]model[/]", str(trainer.args.model))
    info.add_row("[cyan]data[/]", str(trainer.args.data))
    info.add_row("[cyan]epochs[/]", str(trainer.epochs))
    info.add_row("[cyan]batch[/]", str(trainer.args.batch))
    info.add_row("[cyan]imgsz[/]", str(trainer.args.imgsz))
    info.add_row("[cyan]device[/]", str(trainer.args.device))
    console.print(Panel(info, title="[bold]JolGSM fine-tune start", border_style="green"))


def on_train_epoch_start(trainer):
    global _epoch_start
    _epoch_start = time.time()


def on_fit_epoch_end(trainer):
    sec = time.time() - _epoch_start
    _epoch_times.append(sec)
    m = trainer.metrics or {}
    epoch = trainer.epoch + 1
    row = {
        "epoch": epoch,
        "giou": float(trainer.loss_items[0]) if trainer.loss_items is not None else 0.0,
        "cls": float(trainer.loss_items[1]) if trainer.loss_items is not None and len(trainer.loss_items) > 1 else 0.0,
        "P": float(m.get("metrics/precision(B)", 0)),
        "R": float(m.get("metrics/recall(B)", 0)),
        "mAP50": float(m.get("metrics/mAP50(B)", 0)),
        "mAP50_95": float(m.get("metrics/mAP50-95(B)", 0)),
        "min": sec / 60,
    }
    _history.append(row)

    progress = Progress(
        TextColumn("[bold blue]epoch"),
        BarColumn(bar_width=36),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        TimeRemainingColumn(),
        console=console,
    )
    task = progress.add_task("", total=_total_epochs, completed=epoch)
    progress._tasks[task].start_time = _train_start

    avg = sum(_epoch_times) / len(_epoch_times)
    remain = max(_total_epochs - epoch, 0) * avg
    table = Table(title=f"Epoch {epoch}/{_total_epochs}", header_style="bold cyan")
    for col in ["giou", "cls", "P", "R", "mAP50", "mAP50-95", "epoch min", "ETA min"]:
        table.add_column(col, justify="right")
    table.add_row(
        f"{row['giou']:.4f}",
        f"{row['cls']:.4f}",
        f"{row['P']:.4f}",
        f"{row['R']:.4f}",
        f"{row['mAP50']:.4f}",
        f"{row['mAP50_95']:.4f}",
        f"{row['min']:.1f}",
        f"{remain / 60:.0f}",
    )
    console.print(Rule(style="cyan"))
    console.print(Columns([progress, table], expand=True))


def on_train_end(trainer):
    console.print(Rule("[bold green]fine-tune complete", style="green"))
    if _history:
        best = max(_history, key=lambda x: x["mAP50"])
        console.print(
            Panel(
                f"best mAP50={best['mAP50']:.4f} epoch={best['epoch']}\n"
                f"best path={trainer.save_dir}/weights/best.pt",
                border_style="green",
            )
        )


def validate_processed_dataset() -> None:
    missing = []
    for split in ["train", "val"]:
        img_dir = STUDY_DIR / "images" / split
        lbl_dir = STUDY_DIR / "labels" / split
        if not img_dir.exists() or not any(img_dir.glob("*")):
            missing.append(str(img_dir))
        if not lbl_dir.exists() or not any(lbl_dir.glob("*.txt")):
            missing.append(str(lbl_dir))
    if missing:
        raise RuntimeError("학습용 study dataset이 비어 있습니다. 누락: " + ", ".join(missing))


def train(args) -> None:
    validate_processed_dataset()
    weights = args.weights.resolve()
    if not weights.exists():
        raise RuntimeError(f"기존 checkpoint가 없습니다: {weights}")

    reset_training_state()
    model = RTDETR(str(weights))
    model.add_callback("on_train_start", on_train_start)
    model.add_callback("on_train_epoch_start", on_train_epoch_start)
    model.add_callback("on_fit_epoch_end", on_fit_epoch_end)
    model.add_callback("on_train_end", on_train_end)
    model.train(
        data=str(STUDY_YAML),
        epochs=args.epochs,
        batch=args.batch,
        imgsz=args.imgsz,
        device=args.device,
        project=str((ROOT / ".." / "runs" / "detect").resolve()),
        name=args.name,
        exist_ok=args.exist_ok,
        patience=args.patience,
        hsv_h=0.02,
        hsv_s=0.7,
        hsv_v=0.5,
        fliplr=0.5,
        degrees=10.0,
    )


def parse_args():
    parser = argparse.ArgumentParser(description="Fine-tune JolGSM RT-DETR on study-attitude labels.")
    parser.add_argument("--prepare-only", action="store_true", help="라벨 변환/검증만 수행")
    parser.add_argument("--skip-prepare", action="store_true", help="이미 변환된 data/study_processed 를 그대로 사용")
    parser.add_argument("--image-root", type=Path, default=None, help="추가 원천 이미지 폴더")
    parser.add_argument("--weights", type=Path, default=DEFAULT_WEIGHTS, help="기존 best.pt 경로")
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--device", default="0")
    parser.add_argument("--patience", type=int, default=5)
    parser.add_argument("--name", default="study_finetune")
    parser.add_argument("--exist-ok", action="store_true")
    parser.add_argument("--demo", action="store_true", help="빠른 점검용: epochs=2, batch=4")
    return parser.parse_args()


def main():
    args = parse_args()
    if args.demo:
        args.epochs = 2
        args.batch = 4
        args.name = "study_finetune_demo"
        args.exist_ok = True

    try:
        if not args.skip_prepare:
            prepare_dataset(args.image_root)
        if args.prepare_only:
            return
        train(args)
    except Exception as exc:
        console.print(f"[red]ERROR:[/] {exc}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
