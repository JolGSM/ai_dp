"""
RT-DETR-L fine-tuning 학습 스크립트.

phase별 프리셋:
    smoke   — 파이프라인 무결성 확인 (200장 / 3 epoch / aug on / batch 4)
    overfit — 모델·라벨 sanity (32장 / 100 epoch / aug OFF / patience 200)
    subset  — 스케일업 1단계 (5000장 / 50 epoch / aug on / patience 15)
    main    — 본학습 (전체 / 80 epoch / patience 20)

사용 예:
    python train.py --phase smoke
    python train.py --phase overfit
    python train.py --phase subset
    python train.py --phase main --data data/dataset.yaml
"""

from __future__ import annotations

import argparse
import logging

from ultralytics import RTDETR

from callbacks.cli_visualizer import register

logging.getLogger("ultralytics").setLevel(logging.WARNING)


PRETRAINED = "rtdetr-l.pt"

# phase별 하이퍼파라미터 프리셋. train() 인자로 그대로 unpack.
PHASE_PRESETS: dict[str, dict] = {
    "smoke": dict(
        epochs=3, batch=4, imgsz=640,
        patience=100,       # 조기종료 방지 (짧은 학습)
        amp=False,
        optimizer="AdamW", lr0=1e-4, lrf=0.01, weight_decay=1e-4,
        warmup_epochs=0.0, warmup_momentum=0.8, warmup_bias_lr=0.0,
        cos_lr=False, close_mosaic=0,
        mosaic=1.0, mixup=0.0,
        hsv_h=0.015, hsv_s=0.5, hsv_v=0.3,
        degrees=0.0, translate=0.05, scale=0.3, shear=0.0, perspective=0.0,
        fliplr=0.5, flipud=0.0,
    ),
    "overfit": dict(
        epochs=100, batch=4, imgsz=640,
        patience=200,       # 조기종료 사실상 off
        amp=False,
        optimizer="AdamW", lr0=1e-4, lrf=1.0, weight_decay=0.0,
        warmup_epochs=0.0, warmup_momentum=0.8, warmup_bias_lr=0.0,
        cos_lr=False, close_mosaic=0,
        # augmentation OFF — 모델이 데이터에 정확히 맞출 수 있는지만 확인
        mosaic=0.0, mixup=0.0,
        hsv_h=0.0, hsv_s=0.0, hsv_v=0.0,
        degrees=0.0, translate=0.0, scale=0.0, shear=0.0, perspective=0.0,
        fliplr=0.0, flipud=0.0,
    ),
    "subset": dict(
        epochs=50, batch=8, imgsz=640,
        patience=15,
        amp=False,
        optimizer="AdamW", lr0=1e-4, lrf=0.01, weight_decay=1e-4,
        warmup_epochs=3.0, warmup_momentum=0.8, warmup_bias_lr=0.0,
        cos_lr=True, close_mosaic=10,
        mosaic=1.0, mixup=0.15,
        hsv_h=0.015, hsv_s=0.5, hsv_v=0.3,
        degrees=5.0, translate=0.05, scale=0.3, shear=0.0, perspective=0.0,
        fliplr=0.5, flipud=0.0,
    ),
    "main": dict(
        epochs=80, batch=8, imgsz=640,
        patience=20,
        amp=False,
        optimizer="AdamW", lr0=1e-4, lrf=0.01, weight_decay=1e-4,
        warmup_epochs=3.0, warmup_momentum=0.8, warmup_bias_lr=0.0,
        cos_lr=True, close_mosaic=10,
        mosaic=1.0, mixup=0.15,
        hsv_h=0.015, hsv_s=0.5, hsv_v=0.3,
        degrees=5.0, translate=0.05, scale=0.3, shear=0.0, perspective=0.0,
        fliplr=0.5, flipud=0.0,
    ),
}


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--phase", choices=list(PHASE_PRESETS.keys()), required=True,
                   help="학습 프리셋 선택")
    p.add_argument("--data", default="data/dataset.yaml", help="dataset.yaml 경로")
    p.add_argument("--pretrained", default=PRETRAINED, help="pretrained weight (기본 rtdetr-l.pt)")
    p.add_argument("--device", default="0", help="GPU 인덱스 또는 'cpu'")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--project", default="runs/detect")
    p.add_argument("--name", default=None, help="run 이름 (기본: jolgsm_{phase})")
    # 개별 override
    p.add_argument("--epochs", type=int, default=None)
    p.add_argument("--batch", type=int, default=None)
    p.add_argument("--imgsz", type=int, default=None)
    return p.parse_args()


def main() -> None:
    args = parse_args()

    preset = dict(PHASE_PRESETS[args.phase])
    if args.epochs is not None:
        preset["epochs"] = args.epochs
    if args.batch is not None:
        preset["batch"] = args.batch
    if args.imgsz is not None:
        preset["imgsz"] = args.imgsz

    run_name = args.name or f"jolgsm_{args.phase}"

    model = RTDETR(args.pretrained)
    register(model)

    print(f"[phase={args.phase}] preset:")
    for k, v in preset.items():
        print(f"  {k}={v}")

    model.train(
        data=args.data,
        device=args.device,
        workers=args.workers,
        project=args.project,
        name=run_name,
        exist_ok=True,
        save=True,
        val=True,
        verbose=False,
        **preset,
    )


if __name__ == "__main__":
    main()
