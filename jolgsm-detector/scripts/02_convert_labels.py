"""
JSON 라벨 → YOLO txt 변환 + 소스 이미지 추출

클래스:
  0 = face_normal     (정상주시, Face bbox)
  1 = face_distracted (통화재현, Face bbox)
  2 = phone           (통화재현, Phone bbox, isVisible=True인 경우만)

처리 대상: 통제환경 Training + Validation (실제도로환경/준통제환경 제외)
결과 위치: data/processed/images/{train,val}/  data/processed/labels/{train,val}/
"""

import json
import sys
import zipfile
from datetime import datetime
from pathlib import Path

from tqdm import tqdm

sys.stdout.reconfigure(encoding="utf-8")

# ── 경로 ──────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent.parent
RAW_DIR = ROOT / "data" / "raw" / "졸음운전 예방을 위한 운전자 상태 정보 영상"
PROC_DIR = ROOT / "data" / "processed"
LOG_DIR = ROOT / "outputs" / "logs"

SPLITS = {
    "train": {
        "label_zip": RAW_DIR / "Training" / "[라벨]bbox(통제환경).zip",
        "source_zip": RAW_DIR / "Training" / "[원천]bbox(통제환경).zip",
        "img_out": PROC_DIR / "images" / "train",
        "lbl_out": PROC_DIR / "labels" / "train",
    },
    "val": {
        "label_zip": RAW_DIR / "Validation" / "[라벨]bbox(통제환경).zip",
        "source_zip": RAW_DIR / "Validation" / "[원천]bbox(통제환경).zip",
        "img_out": PROC_DIR / "images" / "val",
        "lbl_out": PROC_DIR / "labels" / "val",
    },
}

# ── 클래스 ────────────────────────────────────────────────────────────
CLASS_FACE_NORMAL = 0
CLASS_FACE_DISTRACTED = 1
CLASS_PHONE = 2

TARGET_ACTIONS = {"정상주시", "통화재현"}
KNOWN_ACTIONS = {"정상주시", "졸음재현", "하품재현", "흡연재현", "통화재현"}


# ── 유틸 ──────────────────────────────────────────────────────────────
def decode_zip_name(raw_name: str) -> str:
    """zip 내부 파일명 EUC-KR → Unicode 디코딩"""
    try:
        return raw_name.encode("cp437").decode("euc-kr", errors="replace")
    except Exception:
        return raw_name


def extract_action(decoded_path: str) -> str | None:
    """파일명 5번째 언더스코어 세그먼트에서 행동 분류 추출"""
    base = decoded_path.split("/")[-1].replace(".json", "")
    parts = base.split("_")
    if len(parts) >= 6 and parts[5] in KNOWN_ACTIONS:
        return parts[5]
    # 폴백: 알려진 키워드 위치 탐색
    for part in parts:
        if part in KNOWN_ACTIONS:
            return part
    return None


def bbox_to_yolo(pos: list, img_w: int, img_h: int) -> tuple[float, float, float, float]:
    """[x1, y1, x2, y2] → YOLO (cx, cy, w, h) 정규화"""
    x1, y1, x2, y2 = pos
    cx = ((x1 + x2) / 2) / img_w
    cy = ((y1 + y2) / 2) / img_h
    w = (x2 - x1) / img_w
    h = (y2 - y1) / img_h
    return cx, cy, w, h


def json_to_yolo_lines(data: dict, action: str) -> list[str]:
    """JSON 데이터 → YOLO 라벨 줄 목록 (빈 리스트 = negative sample)"""
    bb = data.get("ObjectInfo", {}).get("BoundingBox", {})
    fi = data.get("FileInfo", {})
    img_w = fi.get("Width", 800)
    img_h = fi.get("Height", 1280)

    lines = []

    face = bb.get("Face", {})
    if face.get("isVisible") and face.get("Position", [0, 0, 0, 0]) != [0, 0, 0, 0]:
        class_id = CLASS_FACE_NORMAL if action == "정상주시" else CLASS_FACE_DISTRACTED
        cx, cy, w, h = bbox_to_yolo(face["Position"], img_w, img_h)
        if w > 0 and h > 0:
            lines.append(f"{class_id} {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}")

    if action == "통화재현":
        phone = bb.get("Phone", {})
        if phone.get("isVisible") and phone.get("Position", [0, 0, 0, 0]) != [0, 0, 0, 0]:
            cx, cy, w, h = bbox_to_yolo(phone["Position"], img_w, img_h)
            if w > 0 and h > 0:
                lines.append(f"{CLASS_PHONE} {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}")

    return lines


# ── 핵심 처리 ──────────────────────────────────────────────────────────
def process_split(split_name: str, cfg: dict) -> dict:
    """
    단계 1: label_zip 전수 읽기 → YOLO 라벨 생성 & 대상 이미지 파악
    단계 2: source_zip 선형 스캔 → 필요한 이미지만 추출
    """
    cfg["img_out"].mkdir(parents=True, exist_ok=True)
    cfg["lbl_out"].mkdir(parents=True, exist_ok=True)

    stats = {
        "split": split_name,
        "total_json": 0,
        "skipped_action": 0,
        "face_normal": 0,
        "face_distracted": 0,
        "phone": 0,
        "empty_labels": 0,
        "images_extracted": 0,
        "images_missing": 0,
    }

    # ── 단계 1: 라벨 변환 ─────────────────────────────────────────────
    # base_name (확장자 없음) → (img_filename, yolo_lines)
    needed: dict[str, tuple[str, list[str]]] = {}

    print(f"\n[{split_name}] 라벨 변환 중 …  {cfg['label_zip'].name}")
    with zipfile.ZipFile(cfg["label_zip"], "r") as lz:
        json_entries = [n for n in lz.namelist() if n.endswith(".json")]
        stats["total_json"] = len(json_entries)

        for entry in tqdm(json_entries, desc=f"  label→yolo [{split_name}]", unit="file"):
            decoded = decode_zip_name(entry)
            action = extract_action(decoded)

            if action not in TARGET_ACTIONS:
                stats["skipped_action"] += 1
                continue

            with lz.open(entry) as f:
                try:
                    data = json.load(f)
                except Exception:
                    stats["skipped_action"] += 1
                    continue

            img_filename = data.get("FileInfo", {}).get("FileName", "")
            if not img_filename:
                stats["skipped_action"] += 1
                continue

            img_base = img_filename.rsplit(".", 1)[0]
            yolo_lines = json_to_yolo_lines(data, action)

            # 라벨 txt 즉시 저장
            label_path = cfg["lbl_out"] / f"{img_base}.txt"
            label_path.write_text("\n".join(yolo_lines), encoding="utf-8")

            # 통계 업데이트
            if action == "정상주시":
                stats["face_normal"] += 1
            else:
                stats["face_distracted"] += 1
            if any(line.startswith(str(CLASS_PHONE)) for line in yolo_lines):
                stats["phone"] += 1
            if not yolo_lines:
                stats["empty_labels"] += 1

            needed[img_base] = img_filename

    print(f"  라벨 저장 완료: {len(needed)}개")

    # ── 단계 2: 이미지 추출 (source_zip 선형 스캔) ────────────────────
    print(f"\n[{split_name}] 이미지 추출 중 …  {cfg['source_zip'].name}")
    print(f"  추출 대상: {len(needed)}개 (source zip 선형 스캔)")

    needed_lower = {k.lower(): (k, v) for k, v in needed.items()}

    with zipfile.ZipFile(cfg["source_zip"], "r") as sz:
        all_src = sz.namelist()
        for entry in tqdm(all_src, desc=f"  img extract [{split_name}]", unit="file"):
            decoded = decode_zip_name(entry)
            base = decoded.split("/")[-1].rsplit(".", 1)[0]

            if base.lower() not in needed_lower:
                continue

            orig_base, img_filename = needed_lower[base.lower()]
            out_path = cfg["img_out"] / img_filename

            if out_path.exists():
                stats["images_extracted"] += 1
                continue

            with sz.open(entry) as src:
                out_path.write_bytes(src.read())
            stats["images_extracted"] += 1

    # 추출 못한 이미지 확인
    extracted_bases = {p.stem.lower() for p in cfg["img_out"].iterdir() if p.suffix == ".jpg"}
    for base_lower, (orig_base, _) in needed_lower.items():
        if base_lower not in extracted_bases:
            stats["images_missing"] += 1

    return stats


# ── 메인 ──────────────────────────────────────────────────────────────
def main():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = LOG_DIR / f"{date_str}_02_convert_labels.log"

    lines = []
    lines.append("=" * 70)
    lines.append("02_convert_labels — JSON → YOLO 변환 + 이미지 추출")
    lines.append(f"시작: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("클래스: 0=face_normal  1=face_distracted  2=phone")
    lines.append("=" * 70)

    all_stats = []
    for split_name, cfg in SPLITS.items():
        stats = process_split(split_name, cfg)
        all_stats.append(stats)

        lines.append(f"\n[{split_name}] 결과")
        lines.append(f"  전체 JSON:      {stats['total_json']}")
        lines.append(f"  스킵 (행동 제외): {stats['skipped_action']}")
        lines.append(f"  face_normal:    {stats['face_normal']}")
        lines.append(f"  face_distracted:{stats['face_distracted']}")
        lines.append(f"  phone bbox:     {stats['phone']}")
        lines.append(f"  빈 라벨:        {stats['empty_labels']}")
        lines.append(f"  이미지 추출:    {stats['images_extracted']}")
        lines.append(f"  이미지 누락:    {stats['images_missing']}")

    lines.append(f"\n완료: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("=" * 70)

    report = "\n".join(lines)
    print("\n" + report)
    log_path.write_text(report, encoding="utf-8")
    print(f"\n로그 저장: {log_path}")


if __name__ == "__main__":
    main()
