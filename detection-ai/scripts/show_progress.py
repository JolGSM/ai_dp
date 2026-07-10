"""학습 진행 상황을 results.csv에서 읽어 표로 출력한다 (학습 중에도 사용 가능).

사용 예 (detection-ai/ 에서 실행):
    uv run python scripts/show_progress.py                # 최신 run 자동 선택
    uv run python scripts/show_progress.py train_full     # run 이름 지정
"""

import csv
import sys
from pathlib import Path

RUNS_DIR = Path(__file__).resolve().parents[1] / "runs" / "detect"


def main() -> None:
    if len(sys.argv) > 1:
        run_dir = RUNS_DIR / sys.argv[1]
    else:
        candidates = [d for d in RUNS_DIR.iterdir() if (d / "results.csv").exists()]
        run_dir = max(candidates, key=lambda d: (d / "results.csv").stat().st_mtime)

    csv_path = run_dir / "results.csv"
    with open(csv_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    print(f"run: {run_dir.name} ({len(rows)} epoch 완료)\n")
    header = f"{'epoch':>5} {'lr':>10} {'box_loss':>9} {'cls_loss':>9} {'P':>7} {'R':>7} {'mAP50':>7} {'mAP50-95':>9}"
    print(header)
    print("-" * len(header))
    for row in rows:
        print(
            f"{row['epoch']:>5}"
            f" {float(row['lr/pg0']):>10.6f}"
            f" {float(row['train/box_loss']):>9.4f}"
            f" {float(row['train/cls_loss']):>9.4f}"
            f" {float(row['metrics/precision(B)']):>7.4f}"
            f" {float(row['metrics/recall(B)']):>7.4f}"
            f" {float(row['metrics/mAP50(B)']):>7.4f}"
            f" {float(row['metrics/mAP50-95(B)']):>9.4f}"
        )


if __name__ == "__main__":
    main()
