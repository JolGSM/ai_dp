"""
AI-Hub 173(통제환경 bbox) JSON → YOLO txt 변환.

입력: d:/JolGSM_data_set/extracted/{train,val}/labels/**/*.json
출력: data/raw/labels/{train,val}/*.txt (같은 stem, .jpg는 images 폴더 그대로)

JSON 스펙 (AI-Hub 173 통제환경):
    {
      "FileInfo": {"FileName": "...jpg", "Width": 1920, "Height": 1080, ...},
      "UserInfo": {...},
      "Accessory": {...},
      "ObjectInfo": [
        {
          "Class": "Face" | "Leye" | "Reye" | "Mouth" | "Cigar" | "Phone",
          "Position": [xtl, ytl, xbr, ybr],
          "isVisible": bool,
          "Opened": bool          # Leye, Reye, Mouth 에만 존재
        },
        ...
      ]
    }

클래스 매핑(8개):
    0: face          ← Face
    1: eye_open      ← Leye/Reye + Opened=True
    2: eye_closed    ← Leye/Reye + Opened=False
    3: mouth_closed  ← Mouth   + Opened=False
    4: mouth_open    ← Mouth   + Opened=True, aspect_ratio(h/w) < YAWN_RATIO
    5: yawn          ← Mouth   + Opened=True, aspect_ratio(h/w) ≥ YAWN_RATIO
    6: phone         ← Phone
    7: cigar         ← Cigar
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

# 실 데이터 확인 후 튜닝 (yawn 파생 임계값: mouth bbox 세로/가로 비)
YAWN_RATIO = 0.55

CLASS_FACE = 0
CLASS_EYE_OPEN = 1
CLASS_EYE_CLOSED = 2
CLASS_MOUTH_CLOSED = 3
CLASS_MOUTH_OPEN = 4
CLASS_YAWN = 5
CLASS_PHONE = 6
CLASS_CIGAR = 7


def bbox_to_yolo(x1: float, y1: float, x2: float, y2: float,
                 img_w: int, img_h: int) -> tuple[float, float, float, float] | None:
    if x2 <= x1 or y2 <= y1 or img_w <= 0 or img_h <= 0:
        return None
    cx = (x1 + x2) / 2.0 / img_w
    cy = (y1 + y2) / 2.0 / img_h
    w = (x2 - x1) / img_w
    h = (y2 - y1) / img_h
    if not (0.0 < w <= 1.0 and 0.0 < h <= 1.0):
        return None
    cx = max(0.0, min(1.0, cx))
    cy = max(0.0, min(1.0, cy))
    return cx, cy, w, h


def classify(obj: dict) -> int | None:
    cls = obj.get("Class")
    if cls == "Face":
        return CLASS_FACE
    if cls == "Phone":
        return CLASS_PHONE
    if cls == "Cigar":
        return CLASS_CIGAR
    if cls in ("Leye", "Reye"):
        return CLASS_EYE_OPEN if obj.get("Opened") else CLASS_EYE_CLOSED
    if cls == "Mouth":
        if not obj.get("Opened"):
            return CLASS_MOUTH_CLOSED
        # Opened=True인 경우 aspect ratio로 yawn 분기
        pos = obj.get("Position") or [0, 0, 0, 0]
        x1, y1, x2, y2 = pos
        w = max(1.0, x2 - x1)
        h = max(0.0, y2 - y1)
        return CLASS_YAWN if (h / w) >= YAWN_RATIO else CLASS_MOUTH_OPEN
    return None


def convert_one(json_path: Path, out_path: Path, stats: Counter) -> bool:
    try:
        with open(json_path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        stats["error_read"] += 1
        return False

    file_info = data.get("FileInfo") or {}
    img_w = file_info.get("Width") or file_info.get("width")
    img_h = file_info.get("Height") or file_info.get("height")
    if not (img_w and img_h):
        stats["error_no_size"] += 1
        return False

    objects = data.get("ObjectInfo") or data.get("annotations") or []
    lines = []
    for obj in objects:
        if obj.get("isVisible") is False:
            stats["skip_invisible"] += 1
            continue
        pos = obj.get("Position") or obj.get("bbox")
        if not pos or len(pos) != 4:
            stats["skip_no_bbox"] += 1
            continue
        cls_id = classify(obj)
        if cls_id is None:
            stats[f"unknown_class:{obj.get('Class')}"] += 1
            continue
        yolo = bbox_to_yolo(pos[0], pos[1], pos[2], pos[3], int(img_w), int(img_h))
        if yolo is None:
            stats["skip_bad_bbox"] += 1
            continue
        cx, cy, w, h = yolo
        lines.append(f"{cls_id} {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}")
        stats[f"class:{cls_id}"] += 1

    if not lines:
        stats["empty_output"] += 1
        return False

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
    stats["written"] += 1
    return True


def run_split(src_dir: Path, dst_dir: Path) -> Counter:
    stats: Counter = Counter()
    if not src_dir.exists():
        print(f"[SKIP] 원본 라벨 폴더 없음: {src_dir}")
        return stats

    json_paths = list(src_dir.rglob("*.json"))
    print(f"  JSON {len(json_paths)}개 발견 → {dst_dir}")
    for jp in json_paths:
        out = dst_dir / (jp.stem + ".txt")
        convert_one(jp, out, stats)
    return stats


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--src-train", default="d:/JolGSM_data_set/extracted/train/labels")
    p.add_argument("--src-val",   default="d:/JolGSM_data_set/extracted/val/labels")
    p.add_argument("--dst-train", default="data/raw/labels/train")
    p.add_argument("--dst-val",   default="data/raw/labels/val")
    return p.parse_args()


def main() -> None:
    args = parse_args()

    print("[TRAIN]")
    train_stats = run_split(Path(args.src_train), Path(args.dst_train))
    print("[VAL]")
    val_stats = run_split(Path(args.src_val), Path(args.dst_val))

    print("\n=== 변환 통계 ===")
    for tag, s in (("train", train_stats), ("val", val_stats)):
        print(f"[{tag}]")
        for k in sorted(s.keys()):
            print(f"  {k}: {s[k]}")


if __name__ == "__main__":
    main()
