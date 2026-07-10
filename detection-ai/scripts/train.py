"""YOLOv8 학습 스크립트.

사용 예 (detection-ai/ 에서 실행):
    uv run python scripts/train.py --epochs 40
    uv run python scripts/train.py --resume --name train_full   # 중단된 학습 재개
"""

import argparse
from pathlib import Path

import yaml
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "data.yaml"


def resolve_data_config() -> Path:
    """configs/data.yaml의 상대 path를 절대 경로로 풀어 런타임 yaml을 만든다.

    ultralytics는 상대 path를 전역 datasets_dir 기준으로 해석하므로 절대 경로가 필요하다.
    """
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    config["path"] = str((CONFIG.parent / config["path"]).resolve())
    runtime_path = ROOT / "data" / "yolo" / "dataset.yaml"
    runtime_path.parent.mkdir(parents=True, exist_ok=True)
    runtime_path.write_text(yaml.safe_dump(config, allow_unicode=True), encoding="utf-8")
    return runtime_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="yolov8n.pt", help="사전학습 가중치 (yolov8n.pt / yolov8s.pt)")
    parser.add_argument("--epochs", type=int, default=40)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=-1, help="-1이면 GPU 메모리에 맞게 자동")
    parser.add_argument("--name", default="train", help="runs/detect/ 하위 실행 이름")
    parser.add_argument("--resume", action="store_true",
                        help="중단된 학습을 last.pt에서 재개 (--name으로 run 지정)")
    args = parser.parse_args()

    data_config = resolve_data_config()

    if args.resume:
        # last.pt에는 옵티마이저 상태와 epoch 번호가 저장되어 있어 그 지점부터 이어서 학습됨
        last = ROOT / "runs" / "detect" / args.name / "weights" / "last.pt"
        model = YOLO(str(last))
        model.train(resume=True)
    else:
        model = YOLO(args.model)
        model.train(
            data=str(data_config),
            epochs=args.epochs,
            imgsz=args.imgsz,
            batch=args.batch,
            device=0,
            project=str(ROOT / "runs" / "detect"),  # 전역 runs_dir 설정 무시하고 레포 안에 저장
            name=args.name,
            # 근적외선(흑백) 학습 데이터 <-> 컬러 웹캠 도메인 갭 완화: 색상 증강 억제 + 그레이스케일 계열 증강
            hsv_h=0.0,
            hsv_s=0.0,
        )

    metrics = model.val(data=str(data_config))
    print(f"\nmAP50: {metrics.box.map50:.4f}, mAP50-95: {metrics.box.map:.4f}")


if __name__ == "__main__":
    main()
