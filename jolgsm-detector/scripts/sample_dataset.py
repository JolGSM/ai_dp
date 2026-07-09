"""
클래스 균형 + 프레임 stride 샘플링.

입력:
    raw 이미지: d:/JolGSM_data_set/extracted/{train,val}/images/**/*.jpg
    raw 라벨:  data/raw/labels/{train,val}/*.txt   (convert_labels.py 결과)

출력:
    data/dataset/images/  (플랫)
    data/dataset/labels/  (플랫)
    → split_dataset.py로 인물 단위 재분할

전략:
    1. (인물, 영상) 그룹으로 묶은 뒤 stride마다 1프레임만 유지 → 연속 프레임 유사 중복 제거
    2. 이미지가 포함한 각 클래스에 대해 그 이미지를 후보로 등록 (이미지가 여러 클래스에 걸림)
    3. 클래스별로 `total // n_classes` 만큼 shuffled로 pick, 이미지 set에 union
    4. 결과 union set을 dataset/으로 복사(또는 하드링크)
"""

from __future__ import annotations

import argparse
import os
import random
import shutil
from collections import defaultdict
from pathlib import Path

SEED = 42
DEFAULT_STRIDE = 15


def person_and_video(stem: str) -> tuple[str, str]:
    """파일명 stem → (인물ID, 영상ID). 규칙: env_pid_age_gender_vid_mask_glass_cap_frame"""
    parts = stem.split("_")
    if len(parts) < 5:
        return ("_".join(parts[:-1]) or stem, "0")
    return parts[1], parts[4]


def frame_number(stem: str) -> int:
    parts = stem.split("_")
    try:
        return int(parts[-1])
    except ValueError:
        return 0


def collect_pairs(image_root: Path, label_root: Path) -> list[tuple[Path, Path]]:
    pairs: list[tuple[Path, Path]] = []
    for img in image_root.rglob("*.jpg"):
        lbl = label_root / (img.stem + ".txt")
        if lbl.exists():
            pairs.append((img, lbl))
    for img in image_root.rglob("*.png"):
        lbl = label_root / (img.stem + ".txt")
        if lbl.exists():
            pairs.append((img, lbl))
    return pairs


def stride_sample(pairs: list[tuple[Path, Path]], stride: int) -> list[tuple[Path, Path]]:
    """같은 (인물, 영상) 그룹 안에서 프레임 번호 기준 stride마다 1개만 유지."""
    if stride <= 1:
        return pairs
    grouped: dict[tuple[str, str], list[tuple[Path, Path, int]]] = defaultdict(list)
    for img, lbl in pairs:
        pid, vid = person_and_video(img.stem)
        grouped[(pid, vid)].append((img, lbl, frame_number(img.stem)))

    kept: list[tuple[Path, Path]] = []
    for items in grouped.values():
        items.sort(key=lambda t: t[2])
        for i, (img, lbl, _) in enumerate(items):
            if i % stride == 0:
                kept.append((img, lbl))
    return kept


def classes_in_label(label_path: Path) -> set[int]:
    classes: set[int] = set()
    try:
        for line in label_path.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if parts:
                classes.add(int(parts[0]))
    except (OSError, ValueError):
        pass
    return classes


def balanced_sample(pairs: list[tuple[Path, Path]], total: int) -> list[tuple[Path, Path]]:
    """
    클래스별로 그 클래스가 등장하는 이미지 후보 리스트를 만든 뒤,
    per_class = total // n_classes 만큼 랜덤 pick하고 union.
    """
    by_class: dict[int, list[tuple[Path, Path]]] = defaultdict(list)
    for pair in pairs:
        for cls in classes_in_label(pair[1]):
            by_class[cls].append(pair)

    if not by_class:
        return []

    n_classes = len(by_class)
    per_class = max(1, total // n_classes)
    random.seed(SEED)

    picked: set[tuple[Path, Path]] = set()
    for cls, items in by_class.items():
        random.shuffle(items)
        picked.update(items[:per_class])
        print(f"  class {cls}: 후보 {len(items)} → pick {min(per_class, len(items))}")
    return list(picked)


def copy_or_link(pairs: list[tuple[Path, Path]], img_out: Path, lbl_out: Path, mode: str) -> None:
    img_out.mkdir(parents=True, exist_ok=True)
    lbl_out.mkdir(parents=True, exist_ok=True)
    for img, lbl in pairs:
        img_dst = img_out / img.name
        lbl_dst = lbl_out / lbl.name
        if img_dst.exists() and lbl_dst.exists():
            continue
        try:
            if mode == "hardlink":
                if not img_dst.exists():
                    os.link(img, img_dst)
                if not lbl_dst.exists():
                    os.link(lbl, lbl_dst)
            else:
                if not img_dst.exists():
                    shutil.copy2(img, img_dst)
                if not lbl_dst.exists():
                    shutil.copy2(lbl, lbl_dst)
        except OSError:
            # 다른 드라이브라 하드링크 실패 → copy로 폴백
            if not img_dst.exists():
                shutil.copy2(img, img_dst)
            if not lbl_dst.exists():
                shutil.copy2(lbl, lbl_dst)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--image-root", default="d:/JolGSM_data_set/extracted/train/images",
                   help="raw 이미지 루트 (재귀 탐색)")
    p.add_argument("--label-root", default="data/raw/labels/train",
                   help="convert_labels.py 결과 라벨 폴더")
    p.add_argument("--img-out", default="data/dataset/images")
    p.add_argument("--lbl-out", default="data/dataset/labels")
    p.add_argument("--total", type=int, default=5000,
                   help="샘플링할 총 이미지 수 (스모크: 200, 서브셋: 5000, 본학습: 30000)")
    p.add_argument("--stride", type=int, default=DEFAULT_STRIDE,
                   help="같은 인물+영상 안 프레임 stride (1=off)")
    p.add_argument("--mode", choices=["copy", "hardlink"], default="hardlink",
                   help="파일 배치 방식. D:\\ 안이면 hardlink 권장.")
    return p.parse_args()


def main() -> None:
    args = parse_args()

    print(f"raw 이미지 스캔: {args.image_root}")
    pairs = collect_pairs(Path(args.image_root), Path(args.label_root))
    print(f"라벨 있는 이미지 {len(pairs)}쌍")

    if args.stride > 1:
        pairs = stride_sample(pairs, args.stride)
        print(f"프레임 stride={args.stride} 적용 → {len(pairs)}쌍")

    sampled = balanced_sample(pairs, args.total)
    print(f"클래스 균형 pick: {len(sampled)}쌍 (union)")

    copy_or_link(sampled, Path(args.img_out), Path(args.lbl_out), args.mode)
    print(f"완료 → {args.img_out}")


if __name__ == "__main__":
    main()
