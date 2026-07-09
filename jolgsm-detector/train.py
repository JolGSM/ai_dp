"""
RT-DETR fine-tuning 학습 스크립트
pretrained rtdetr-l.pt 기반으로 data/dataset.yaml 클래스를 학습한다.
"""

import logging

from ultralytics import RTDETR

from callbacks.cli_visualizer import register

logging.getLogger("ultralytics").setLevel(logging.WARNING)

DATA = "data/dataset.yaml"
PRETRAINED = "rtdetr-l.pt"

EPOCHS = 50
IMG_SIZE = 640
BATCH = 8          # VRAM에 따라 조정
WORKERS = 4
DEVICE = 0         # GPU 0번. CPU는 "cpu"


def main() -> None:
    model = RTDETR(PRETRAINED)
    register(model)

    model.train(
        data=DATA,
        epochs=EPOCHS,
        imgsz=IMG_SIZE,
        batch=BATCH,
        workers=WORKERS,
        device=DEVICE,
        project="runs/detect",
        name="jolgsm",
        exist_ok=True,
        patience=10,
        save=True,
        val=True,
        verbose=False,
    )


if __name__ == "__main__":
    main()
