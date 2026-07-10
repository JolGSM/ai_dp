"""변환된 YOLO 라벨을 이미지에 그려 눈검수용 샘플을 만든다.

사용 예 (detection-ai/ 에서 실행):
    uv run python scripts/visualize_labels.py --count 8
출력: data/label_preview/*.jpg
"""

import argparse
import random
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from detection_ai.label_convert import CLASS_NAMES

YOLO_DIR = Path(__file__).resolve().parents[1] / "data" / "yolo"
OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "label_preview"

COLORS = [(0, 255, 0), (255, 200, 0), (0, 0, 255), (255, 0, 255), (128, 128, 255), (0, 165, 255), (255, 255, 0)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=8)
    parser.add_argument("--split", default="train", choices=["train", "val"])
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    images = sorted((YOLO_DIR / "images" / args.split).glob("*.jpg"))
    samples = random.Random(args.seed).sample(images, min(args.count, len(images)))
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    for image_path in samples:
        label_path = YOLO_DIR / "labels" / args.split / (image_path.stem + ".txt")
        # np.fromfile + imdecode: Windows에서 비ASCII 경로도 읽을 수 있음
        img = cv2.imdecode(np.fromfile(str(image_path), dtype=np.uint8), cv2.IMREAD_COLOR)
        h, w = img.shape[:2]
        for line in label_path.read_text(encoding="utf-8").splitlines():
            cid, cx, cy, bw, bh = line.split()
            cid = int(cid)
            cx, cy, bw, bh = float(cx) * w, float(cy) * h, float(bw) * w, float(bh) * h
            x1, y1 = int(cx - bw / 2), int(cy - bh / 2)
            x2, y2 = int(cx + bw / 2), int(cy + bh / 2)
            cv2.rectangle(img, (x1, y1), (x2, y2), COLORS[cid], 2)
            cv2.putText(img, CLASS_NAMES[cid], (x1, max(15, y1 - 5)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, COLORS[cid], 2)
        out = OUT_DIR / image_path.name
        cv2.imwrite(str(out), img)
        print(f"저장: {out}")


if __name__ == "__main__":
    main()
