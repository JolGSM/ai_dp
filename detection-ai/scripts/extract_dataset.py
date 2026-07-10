"""AI Hub 졸음운전 데이터셋 zip에서 bbox 라벨/원천 이미지를 추출한다.

- zip 내 파일명이 cp949로 저장되어 있어 cp437 -> cp949 재디코딩으로 복원한다.
- 서브셋 모드: 인물(최상위 폴더) 단위로 샘플링해 train/val 간 인물 누수를 방지한다.
- 라벨 zip에서 뽑은 인물과 동일한 인물의 이미지만 원천 zip에서 추출한다.

사용 예 (detection-ai/ 에서 실행):
    uv run python scripts/extract_dataset.py --persons-per-env 10
"""

import argparse
import random
import zipfile
from collections import defaultdict
from pathlib import Path

DATASET_DIR = Path(__file__).resolve().parents[2] / "dataset" / "졸음운전 예방을 위한 운전자 상태 정보 영상"
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

# (환경 이름, 라벨 zip, 원천 zip)
ENVIRONMENTS = [
    ("real_road", "[라벨]bbox(실제도로환경).zip", "[원천]bbox(실제도로환경).zip"),
    ("controlled", "[라벨]bbox(통제환경).zip", "[원천]bbox(통제환경).zip"),
]
SPLITS = ["Training", "Validation"]


def fix_name(name: str) -> str:
    """cp949 파일명이 cp437로 잘못 읽힌 것을 복원한다."""
    try:
        return name.encode("cp437").decode("cp949")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return name


def person_key(fixed_name: str) -> str:
    """zip 내 경로에서 인물 식별 폴더명을 뽑는다 (최상위 의미 있는 폴더)."""
    parts = [p for p in fixed_name.split("/") if p]
    if not parts:
        return ""
    # 실제도로환경은 "1.어쩌구/R_216_60_M/..." 처럼 한 단계 더 있음
    if len(parts) >= 2 and parts[0][0].isdigit() and "." in parts[0]:
        return parts[1]
    return parts[0]


def extract_zip(zip_path: Path, dest: Path, persons: set[str] | None) -> int:
    """zip에서 (persons가 None이 아니면 해당 인물만) 파일을 추출한다. 추출 파일 수 반환."""
    count = 0
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            fixed = fix_name(info.filename)
            if persons is not None and person_key(fixed) not in persons:
                continue
            target = dest / fixed
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, open(target, "wb") as dst:
                dst.write(src.read())
            count += 1
    return count


def list_persons(zip_path: Path) -> list[str]:
    """파일 엔트리에서만 인물 키를 수집한다.

    디렉터리 단독 엔트리(예: "1.졸음/")를 포함하면 wrapper 폴더명이
    인물로 오인되어 샘플링 슬롯을 낭비하므로 제외한다.
    """
    with zipfile.ZipFile(zip_path) as zf:
        persons = {
            person_key(fix_name(info.filename))
            for info in zf.infolist()
            if not info.is_dir()
        }
    return sorted(p for p in persons if p)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--persons-per-env", type=int, default=10,
                        help="환경별 샘플링 인물 수 (Training 기준, Validation은 절반). 0이면 전체 추출")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    summary: dict[str, int] = defaultdict(int)

    for split in SPLITS:
        for env_name, label_zip, source_zip in ENVIRONMENTS:
            label_path = DATASET_DIR / split / label_zip
            source_path = DATASET_DIR / split / source_zip

            persons: set[str] | None = None
            if args.persons_per_env > 0:
                all_persons = list_persons(label_path)
                n = args.persons_per_env if split == "Training" else max(1, args.persons_per_env // 2)
                persons = set(rng.sample(all_persons, min(n, len(all_persons))))
                print(f"[{split}/{env_name}] {len(all_persons)}명 중 {len(persons)}명 샘플링: {sorted(persons)}")

            dest = OUTPUT_DIR / split / env_name
            n_labels = extract_zip(label_path, dest / "labels", persons)
            n_images = extract_zip(source_path, dest / "images", persons)
            summary[f"{split}/{env_name}"] = n_images
            print(f"[{split}/{env_name}] 라벨 {n_labels}개, 이미지 {n_images}개 추출 -> {dest}")

    total = sum(summary.values())
    print(f"\n총 이미지 {total}개 추출 완료: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
