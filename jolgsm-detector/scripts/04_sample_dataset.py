"""
클래스 균형 맞춤 샘플링 스크립트

processed/images + processed/labels 에서
클래스별로 균등하게 샘플링해 최종 학습용 데이터셋을 구성한다.

기본 목표: 5~8만 장 (--total-train 인수로 조정)
데모 모드:  --demo 플래그로 5,000장으로 축소

샘플링 기준:
  - 이미지 단위 샘플링 (이미지 안에 어떤 클래스가 있느냐로 분류)
  - face_distracted(통화) 이미지 기준으로 face_normal을 1:1~1:2 비율로 맞춤
  - 선택된 이미지의 라벨 파일도 함께 이동/복사
"""

import argparse
import random
import shutil
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from tqdm import tqdm

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).parent.parent
PROC_DIR = ROOT / "data" / "processed"
LOG_DIR = ROOT / "outputs" / "logs"

CLASS_FACE_NORMAL = 0
CLASS_FACE_DISTRACTED = 1
CLASS_PHONE = 2

SEED = 42


def classify_image(label_path: Path) -> str:
    """라벨 파일을 읽어 이미지의 주요 클래스 반환"""
    content = label_path.read_text(encoding="utf-8").strip()
    if not content:
        return "empty"
    classes = {int(line.split()[0]) for line in content.splitlines() if line.strip()}
    if CLASS_FACE_DISTRACTED in classes:
        return "distracted"
    if CLASS_FACE_NORMAL in classes:
        return "normal"
    return "other"


def sample_split(split: str, target_total: int) -> dict:
    lbl_dir = PROC_DIR / "labels" / split
    img_dir = PROC_DIR / "images" / split

    buckets = defaultdict(list)  # "normal" | "distracted" | "empty"
    for txt in lbl_dir.glob("*.txt"):
        img_path = img_dir / (txt.stem + ".jpg")
        if not img_path.exists():
            continue
        cls = classify_image(txt)
        buckets[cls].append(txt.stem)

    n_distracted = len(buckets["distracted"])
    n_normal = len(buckets["normal"])
    n_empty = len(buckets["empty"])

    print(f"\n  [{split}] 원본: distracted={n_distracted}  normal={n_normal}  empty={n_empty}")

    # distracted 전부 사용, normal은 최대 2배, empty는 최대 distracted 수만큼
    use_distracted = min(n_distracted, target_total // 3)
    use_normal = min(n_normal, use_distracted * 2, target_total - use_distracted)
    use_empty = min(n_empty, use_distracted, target_total - use_distracted - use_normal)

    rng = random.Random(SEED)
    selected = (
        rng.sample(buckets["distracted"], use_distracted)
        + rng.sample(buckets["normal"], use_normal)
        + rng.sample(buckets["empty"], use_empty)
    )
    rng.shuffle(selected)

    return {
        "split": split,
        "selected": selected,
        "use_distracted": use_distracted,
        "use_normal": use_normal,
        "use_empty": use_empty,
    }


def apply_sampling(result: dict, dry_run: bool = False):
    """샘플링된 파일만 남기고 나머지 삭제 (dry_run=True면 삭제 안 함)"""
    split = result["split"]
    selected_set = set(result["selected"])
    lbl_dir = PROC_DIR / "labels" / split
    img_dir = PROC_DIR / "images" / split

    removed_lbl = removed_img = 0
    for txt in list(lbl_dir.glob("*.txt")):
        if txt.stem not in selected_set:
            if not dry_run:
                txt.unlink()
            removed_lbl += 1
    for jpg in list(img_dir.glob("*.jpg")):
        if jpg.stem not in selected_set:
            if not dry_run:
                jpg.unlink()
            removed_img += 1

    return removed_lbl, removed_img


def main():
    parser = argparse.ArgumentParser(description="클래스 균형 샘플링")
    parser.add_argument("--demo", action="store_true", help="데모 모드: 5,000장 train, 1,000장 val")
    parser.add_argument("--total-train", type=int, default=60000, help="train 목표 이미지 수 (기본 60,000)")
    parser.add_argument("--total-val", type=int, default=10000, help="val 목표 이미지 수 (기본 10,000)")
    parser.add_argument("--dry-run", action="store_true", help="삭제 없이 통계만 출력")
    args = parser.parse_args()

    if args.demo:
        target_train = 5000
        target_val = 1000
    else:
        target_train = args.total_train
        target_val = args.total_val

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = LOG_DIR / f"{date_str}_04_sample_dataset.log"

    mode = "데모" if args.demo else "전체"
    lines = []
    lines.append("=" * 70)
    lines.append(f"04_sample_dataset — 클래스 균형 샘플링 ({mode} 모드)")
    lines.append(f"목표: train {target_train}장  val {target_val}장")
    lines.append(f"dry_run: {args.dry_run}")
    lines.append("=" * 70)

    for split, target in [("train", target_train), ("val", target_val)]:
        result = sample_split(split, target)
        removed_lbl, removed_img = apply_sampling(result, dry_run=args.dry_run)

        lines.append(f"\n[ {split} ]")
        lines.append(f"  선택: distracted={result['use_distracted']}  normal={result['use_normal']}  empty={result['use_empty']}")
        lines.append(f"  총 선택: {len(result['selected'])}장")
        lines.append(f"  제거된 파일: 라벨 {removed_lbl}개  이미지 {removed_img}개")
        if args.dry_run:
            lines.append("  (dry-run: 실제 파일 변경 없음)")

    lines.append(f"\n완료: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report = "\n".join(lines)
    print(report)
    log_path.write_text(report, encoding="utf-8")
    print(f"\n로그 저장: {log_path}")


if __name__ == "__main__":
    main()
