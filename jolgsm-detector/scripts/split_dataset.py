"""
인물 기준 train/val 분할.

이미 convert_labels가 train/val 폴더로 분리해 저장했으면 이 스크립트를 안 써도 됨.
sample_dataset.py로 클래스 균형 샘플링 후, images/ 루트에 몰려 있는 상태에서
같은 인물이 train/val 양쪽에 들어가지 않도록 다시 분할할 때 사용.

파일명 규칙 (AI-Hub 173):
    수집환경_운전자ID_나이_성별_영상번호_마스크_안경_모자_프레임번호.jpg
    → 인물 ID = split("_")[1]
"""

from __future__ import annotations

import random
import shutil
from collections import defaultdict
from pathlib import Path

IMAGE_DIR = Path("data/dataset/images")
LABEL_DIR = Path("data/dataset/labels")
VAL_RATIO = 0.2
SEED = 42


def extract_person_id(filename: str) -> str:
    """AI-Hub 파일명 → 인물 ID.

    예: '01_A001_25_M_S001_0_0_0_00001' → 'A001'
    """
    parts = filename.split("_")
    if len(parts) < 2:
        return filename
    return parts[1]


def move(src: Path, dst_dir: Path) -> None:
    dst_dir.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src), dst_dir / src.name)


def split_by_person(images: list[Path]) -> tuple[list[Path], list[Path], set[str], set[str]]:
    person_to_images: dict[str, list[Path]] = defaultdict(list)
    for img in images:
        pid = extract_person_id(img.stem)
        person_to_images[pid].append(img)

    persons = list(person_to_images.keys())
    random.seed(SEED)
    random.shuffle(persons)

    val_count = max(1, int(len(persons) * VAL_RATIO))
    val_persons = set(persons[:val_count])
    train_persons = set(persons[val_count:])

    train_imgs, val_imgs = [], []
    for pid, imgs in person_to_images.items():
        if pid in val_persons:
            val_imgs.extend(imgs)
        else:
            train_imgs.extend(imgs)

    return train_imgs, val_imgs, train_persons, val_persons


def relocate(images: list[Path], target_split: str) -> None:
    img_dst = IMAGE_DIR / target_split
    lbl_dst = LABEL_DIR / target_split
    for img in images:
        move(img, img_dst)
        lbl = LABEL_DIR / img.with_suffix(".txt").name
        if lbl.exists():
            move(lbl, lbl_dst)


def main() -> None:
    all_images = list(IMAGE_DIR.glob("*.*"))
    if not all_images:
        print("images/ 루트에 이미지가 없습니다. 이미 분할되어 있을 수 있습니다.")
        return

    train_imgs, val_imgs, train_pids, val_pids = split_by_person(all_images)

    overlap = train_pids & val_pids
    assert not overlap, f"인물 leakage! 겹치는 인물: {overlap}"

    print(f"train: 인물 {len(train_pids)}명 / 이미지 {len(train_imgs)}장")
    print(f"val:   인물 {len(val_pids)}명 / 이미지 {len(val_imgs)}장")
    print(f"인물 교집합: {len(overlap)} (0이어야 함)")

    relocate(train_imgs, "train")
    relocate(val_imgs, "val")
    print("분할 완료")


if __name__ == "__main__":
    main()
