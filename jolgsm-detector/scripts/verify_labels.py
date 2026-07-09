"""
YOLO 라벨 시각화 sanity check.

data/dataset/images/ 에서 무작위 N장을 뽑아 라벨 bbox를 겹쳐 그림.
data/dataset/_debug/ 에 저장.

목적: bbox 좌표계(xyxy vs cxcywh) 뒤집힘, 정규화 오류, 클래스 매핑 오류 눈으로 잡기.
"""

from __future__ import annotations

import argparse
import random
from pathlib import Path

import cv2

CLASS_NAMES = [
    "face", "eye_open", "eye_closed",
    "mouth_closed", "mouth_open", "yawn",
    "phone", "cigar",
]
CLASS_COLORS = [
    (0, 255, 0),      # face - green
    (255, 200, 0),    # eye_open - light blue-ish
    (0, 0, 255),      # eye_closed - red
    (200, 200, 0),    # mouth_closed - cyan
    (255, 100, 200),  # mouth_open - pink
    (0, 100, 255),    # yawn - orange
    (255, 0, 255),    # phone - magenta
    (100, 100, 100),  # cigar - gray
]


def draw_one(img_path: Path, lbl_path: Path, out_path: Path) -> bool:
    img = cv2.imread(str(img_path))
    if img is None:
        print(f"[SKIP] 이미지 로드 실패: {img_path}")
        return False
    h, w = img.shape[:2]

    if not lbl_path.exists():
        print(f"[SKIP] 라벨 없음: {lbl_path}")
        return False

    for line in lbl_path.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) != 5:
            continue
        cid = int(parts[0])
        cx, cy, bw, bh = map(float, parts[1:])
        x1 = int((cx - bw / 2) * w)
        y1 = int((cy - bh / 2) * h)
        x2 = int((cx + bw / 2) * w)
        y2 = int((cy + bh / 2) * h)

        color = CLASS_COLORS[cid] if 0 <= cid < len(CLASS_COLORS) else (255, 255, 255)
        name = CLASS_NAMES[cid] if 0 <= cid < len(CLASS_NAMES) else str(cid)
        cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
        cv2.putText(img, name, (x1, max(15, y1 - 5)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), img)
    return True


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--images", default="data/dataset/images")
    p.add_argument("--labels", default="data/dataset/labels")
    p.add_argument("--out",    default="data/dataset/_debug")
    p.add_argument("--n", type=int, default=20, help="시각화 이미지 수")
    p.add_argument("--seed", type=int, default=42)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    img_root = Path(args.images)
    lbl_root = Path(args.labels)
    out_root = Path(args.out)

    imgs = list(img_root.rglob("*.jpg")) + list(img_root.rglob("*.png"))
    if not imgs:
        print(f"이미지 없음: {img_root}")
        return

    random.seed(args.seed)
    picks = random.sample(imgs, min(args.n, len(imgs)))

    ok = 0
    for img_path in picks:
        # 라벨 위치: labels 폴더 어느 하위 폴더에 있든 찾기
        candidates = list(lbl_root.rglob(img_path.stem + ".txt"))
        if not candidates:
            print(f"[SKIP] 라벨 없음: {img_path.name}")
            continue
        out_path = out_root / img_path.name
        if draw_one(img_path, candidates[0], out_path):
            ok += 1

    print(f"완료: {ok}/{len(picks)} 저장 → {out_root}")


if __name__ == "__main__":
    main()
