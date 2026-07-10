"""
인물 기준 train/val 분리 검증 스크립트

원본 데이터가 이미 Training/Validation으로 나뉘어 있으며,
각 폴더명 앞자리가 인물 ID(예: 001_G1)로 구성됨.
이 스크립트는 동일 인물이 train/val에 동시에 존재하지 않는지 검증하고
분포 통계를 출력한다. 재분할이 필요한 경우 이 스크립트에서 수행.
"""

import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).parent.parent
PROC_DIR = ROOT / "data" / "processed"
LOG_DIR = ROOT / "outputs" / "logs"

TRAIN_LBL = PROC_DIR / "labels" / "train"
VAL_LBL = PROC_DIR / "labels" / "val"
TRAIN_IMG = PROC_DIR / "images" / "train"
VAL_IMG = PROC_DIR / "images" / "val"


def extract_person_id(filename: str) -> str:
    """파일명에서 인물 ID 추출: 001_G1_01_... → 001_G1"""
    parts = filename.split("_")
    if len(parts) >= 2:
        return f"{parts[0]}_{parts[1]}"
    return parts[0]


def collect_stats(label_dir: Path) -> dict:
    stats = {
        "total": 0,
        "with_labels": 0,
        "empty_labels": 0,
        "class_counter": Counter(),
        "person_ids": set(),
    }
    for txt in label_dir.glob("*.txt"):
        stats["total"] += 1
        pid = extract_person_id(txt.stem)
        stats["person_ids"].add(pid)

        content = txt.read_text(encoding="utf-8").strip()
        if not content:
            stats["empty_labels"] += 1
        else:
            stats["with_labels"] += 1
            for line in content.splitlines():
                class_id = int(line.split()[0])
                stats["class_counter"][class_id] += 1

    return stats


def main():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = LOG_DIR / f"{date_str}_03_split_dataset.log"

    class_names = {0: "face_normal", 1: "face_distracted", 2: "phone"}

    lines = []
    lines.append("=" * 70)
    lines.append("03_split_dataset — 인물 기준 분리 검증")
    lines.append(f"시각: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("=" * 70)

    train_stats = collect_stats(TRAIN_LBL)
    val_stats = collect_stats(VAL_LBL)

    # 인물 ID 겹침 검사
    overlap = train_stats["person_ids"] & val_stats["person_ids"]

    lines.append("\n[ 인물 ID 분리 검증 ]")
    lines.append(f"  train 인물 수: {len(train_stats['person_ids'])}")
    lines.append(f"  val 인물 수:   {len(val_stats['person_ids'])}")
    if overlap:
        lines.append(f"  *** 경고: train/val 겹치는 인물 ID {len(overlap)}개 ***")
        for pid in sorted(overlap):
            lines.append(f"    - {pid}")
    else:
        lines.append("  OK: train/val 인물 ID 겹침 없음")

    for split_name, stats, img_dir in [
        ("train", train_stats, TRAIN_IMG),
        ("val", val_stats, VAL_IMG),
    ]:
        img_count = len(list(img_dir.glob("*.jpg"))) if img_dir.exists() else 0
        lines.append(f"\n[ {split_name} ]")
        lines.append(f"  라벨 파일: {stats['total']}  이미지: {img_count}")
        lines.append(f"  라벨 있음: {stats['with_labels']}  빈 라벨: {stats['empty_labels']}")
        lines.append("  클래스 분포:")
        for cid, cname in class_names.items():
            count = stats["class_counter"].get(cid, 0)
            lines.append(f"    class {cid} ({cname}): {count} bbox")

    # 클래스 불균형 비율 체크
    lines.append("\n[ 클래스 균형 분석 (train 기준) ]")
    tc = train_stats["class_counter"]
    total_bbox = sum(tc.values())
    if total_bbox > 0:
        for cid, cname in class_names.items():
            ratio = tc.get(cid, 0) / total_bbox * 100
            lines.append(f"  class {cid} ({cname}): {ratio:.1f}%")
    else:
        lines.append("  (라벨 데이터 없음 — 02_convert_labels.py 먼저 실행)")

    # 재분할 필요 여부 판단
    lines.append("\n[ 판단 ]")
    if overlap:
        lines.append("  재분할 필요: 아래 인물들을 val에서 train으로 이동하거나 제거 권장")
    else:
        lines.append("  현재 분할 유효 — 재분할 불필요")

    report = "\n".join(lines)
    print(report)
    log_path.write_text(report, encoding="utf-8")
    print(f"\n로그 저장: {log_path}")


if __name__ == "__main__":
    main()
