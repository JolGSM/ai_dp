"""
bbox 시각화 검증 스크립트 — 무작위 20장 샘플

processed 데이터에서 이미지를 불러와 YOLO 라벨 기준으로 bbox를 그리고
outputs/visualized_samples/ 에 저장한다.
좌표 변환이 맞는지 눈으로 확인하는 가장 중요한 단계.

클래스별 색상:
  0 face_normal     → 초록
  1 face_distracted → 빨강
  2 phone           → 파랑
"""

import random
import sys
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).parent.parent
PROC_DIR = ROOT / "data" / "processed"
OUT_DIR = ROOT / "outputs" / "visualized_samples"
LOG_DIR = ROOT / "outputs" / "logs"

SAMPLE_COUNT = 20
SEED = 42

CLASS_COLORS = {
    0: (0, 200, 0),    # face_normal  → 초록
    1: (0, 0, 220),    # face_distracted → 빨강 (BGR)
    2: (220, 0, 0),    # phone → 파랑 (BGR)
}
CLASS_NAMES = {0: "face_normal", 1: "face_distracted", 2: "phone"}
LINE_THICKNESS = 2
FONT_SCALE = 0.55


def draw_labels(img_path: Path, label_path: Path, out_path: Path) -> bool:
    # cv2.imread는 Windows에서 한글 경로 미지원 → np.fromfile로 우회
    buf = np.fromfile(str(img_path), dtype=np.uint8)
    img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
    if img is None:
        return False

    h, w = img.shape[:2]
    content = label_path.read_text(encoding="utf-8").strip()

    if content:
        for line in content.splitlines():
            parts = line.strip().split()
            if len(parts) != 5:
                continue
            cid, cx, cy, bw, bh = int(parts[0]), *map(float, parts[1:])

            # YOLO 정규화 좌표 → 픽셀 좌표
            x1 = int((cx - bw / 2) * w)
            y1 = int((cy - bh / 2) * h)
            x2 = int((cx + bw / 2) * w)
            y2 = int((cy + bh / 2) * h)

            color = CLASS_COLORS.get(cid, (128, 128, 128))
            label = CLASS_NAMES.get(cid, str(cid))

            cv2.rectangle(img, (x1, y1), (x2, y2), color, LINE_THICKNESS)

            # 라벨 텍스트 배경
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, FONT_SCALE, 1)
            cv2.rectangle(img, (x1, y1 - th - 6), (x1 + tw + 4, y1), color, -1)
            cv2.putText(img, label, (x1 + 2, y1 - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, FONT_SCALE, (255, 255, 255), 1)
    else:
        # 빈 라벨 (negative sample) 표시
        cv2.putText(img, "EMPTY LABEL (negative)", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2)

    # cv2.imwrite도 Windows 한글 경로 미지원 → imencode로 우회
    ok, buf = cv2.imencode(".jpg", img)
    if not ok:
        return False
    out_path.write_bytes(buf.tobytes())
    return True


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = LOG_DIR / f"{date_str}_05_visualize_labels.log"

    lines = []
    lines.append("=" * 70)
    lines.append("05_visualize_labels — bbox 시각화 검증")
    lines.append(f"시각: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"출력 위치: {OUT_DIR}")
    lines.append("=" * 70)

    # train + val 합쳐서 샘플링
    candidates = []
    for split in ("train", "val"):
        lbl_dir = PROC_DIR / "labels" / split
        img_dir = PROC_DIR / "images" / split
        for txt in lbl_dir.glob("*.txt"):
            jpg = img_dir / (txt.stem + ".jpg")
            if jpg.exists():
                candidates.append((jpg, txt, split))

    if not candidates:
        lines.append("오류: processed 이미지/라벨이 없습니다. 02_convert_labels.py 먼저 실행하세요.")
        print("\n".join(lines))
        return

    rng = random.Random(SEED)
    sampled = rng.sample(candidates, min(SAMPLE_COUNT, len(candidates)))

    saved = 0
    failed = []
    for img_path, lbl_path, split in sampled:
        out_name = f"{split}_{img_path.stem}_viz.jpg"
        out_path = OUT_DIR / out_name
        ok = draw_labels(img_path, lbl_path, out_path)
        if ok:
            saved += 1
            content = lbl_path.read_text(encoding="utf-8").strip()
            n_bbox = len(content.splitlines()) if content else 0
            lines.append(f"  OK [{split}] {img_path.name}  bbox={n_bbox}")
        else:
            failed.append(img_path.name)
            lines.append(f"  FAIL: {img_path.name}")

    lines.append(f"\n저장 완료: {saved}/{len(sampled)}장  →  {OUT_DIR}")
    if failed:
        lines.append(f"실패: {failed}")

    report = "\n".join(lines)
    print(report)
    log_path.write_text(report, encoding="utf-8")
    print(f"\n로그 저장: {log_path}")


if __name__ == "__main__":
    main()
