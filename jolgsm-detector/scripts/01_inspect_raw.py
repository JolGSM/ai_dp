"""
raw 데이터 구조·JSON 포맷·클래스 종류 확인 전용 스크립트 (출력만, 변환 없음)
실제도로환경 데이터는 스코프 밖이므로 통제환경·준통제환경만 검사
"""

import json
import sys
import zipfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

RAW_ROOT = Path(__file__).parent.parent / "data" / "raw"
DATASET_DIR = RAW_ROOT / "졸음운전 예방을 위한 운전자 상태 정보 영상"
LOG_DIR = Path(__file__).parent.parent / "outputs" / "logs"

TARGET_ZIPS = {
    "Training/[라벨]bbox(통제환경).zip": "label_bbox_controlled_train",
    "Training/[라벨]keypoint(준통제환경).zip": "label_keypoint_semi_train",
    "Validation/[라벨]bbox(통제환경).zip": "label_bbox_controlled_val",
    "Validation/[라벨]keypoint(준통제환경).zip": "label_keypoint_semi_val",
}

SAMPLE_COUNT = 3  # JSON 샘플 몇 개씩 출력할지


def inspect_zip(zip_path: Path, alias: str) -> dict:
    result = {
        "alias": alias,
        "zip_path": str(zip_path),
        "total_files": 0,
        "json_count": 0,
        "extension_counts": Counter(),
        "top_dirs": Counter(),
        "sample_jsons": [],
        "all_categories": set(),
        "class_counter": Counter(),
        "annotation_count": 0,
        "image_ids_seen": set(),
    }

    if not zip_path.exists():
        result["error"] = "파일 없음"
        return result

    with zipfile.ZipFile(zip_path, "r") as zf:
        all_names = zf.namelist()
        result["total_files"] = len(all_names)

        for name in all_names:
            ext = Path(name).suffix.lower()
            result["extension_counts"][ext] += 1
            top = name.split("/")[0] if "/" in name else "(root)"
            result["top_dirs"][top] += 1

        json_names = [n for n in all_names if n.endswith(".json")]
        result["json_count"] = len(json_names)

        sampled = json_names[:SAMPLE_COUNT]
        for jname in sampled:
            with zf.open(jname) as f:
                try:
                    data = json.load(f)
                    result["sample_jsons"].append({
                        "file": jname,
                        "top_keys": list(data.keys()) if isinstance(data, dict) else f"(list, len={len(data)})",
                        "preview": _summarize(data),
                    })
                except Exception as e:
                    result["sample_jsons"].append({"file": jname, "error": str(e)})

        # 클래스 전수 조사
        for jname in json_names:
            with zf.open(jname) as f:
                try:
                    data = json.load(f)
                    _collect_classes(data, result)
                except Exception:
                    pass

    result["all_categories"] = sorted(result["all_categories"])
    return result


def _summarize(data: dict) -> dict:
    """상위 키의 타입과 값(또는 첫 원소)만 요약"""
    if not isinstance(data, dict):
        return {}
    summary = {}
    for k, v in data.items():
        if isinstance(v, list):
            summary[k] = f"list[{len(v)}]  첫원소: {json.dumps(v[0], ensure_ascii=False)[:200] if v else '[]'}"
        elif isinstance(v, dict):
            summary[k] = f"dict, keys={list(v.keys())}"
        else:
            summary[k] = v
    return summary


def _collect_classes(data: dict, result: dict):
    """COCO 스타일 또는 커스텀 JSON에서 카테고리/클래스 추출"""
    if not isinstance(data, dict):
        return

    # COCO 스타일: categories 키
    if "categories" in data:
        for cat in data["categories"]:
            name = cat.get("name") or cat.get("supercategory") or str(cat)
            result["all_categories"].add(name)

    # annotations에서 category_id 또는 label
    if "annotations" in data:
        for ann in data["annotations"]:
            result["annotation_count"] += 1
            if "category_id" in ann:
                result["class_counter"][ann["category_id"]] += 1
            if "label" in ann:
                result["class_counter"][ann["label"]] += 1
            if "attributes" in ann and isinstance(ann["attributes"], dict):
                for k, v in ann["attributes"].items():
                    result["all_categories"].add(f"attr:{k}={v}")

    # 최상위 label/class 키 (비-COCO 포맷)
    for key in ("label", "class", "category", "status"):
        if key in data:
            val = data[key]
            if isinstance(val, str):
                result["all_categories"].add(f"{key}:{val}")


def print_and_log(lines: list[str], log_file: Path):
    output = "\n".join(lines)
    sys.stdout.reconfigure(encoding="utf-8")
    print(output)
    log_file.write_text(output, encoding="utf-8")
    print(f"\n로그 저장: {log_file}")


def main():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = LOG_DIR / f"{date_str}_01_inspect_raw.log"

    lines = []
    lines.append("=" * 70)
    lines.append("RAW 데이터 구조 검사 (읽기 전용, 변환 없음)")
    lines.append(f"검사 시각: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"데이터 루트: {DATASET_DIR}")
    lines.append("제외: 실제도로환경 (차량 내부 환경, 스코프 밖)")
    lines.append("=" * 70)

    all_results = {}
    for rel_path, alias in TARGET_ZIPS.items():
        zip_path = DATASET_DIR / Path(rel_path)
        lines.append(f"\n{'─'*70}")
        lines.append(f"[{alias}]  {zip_path.name}")
        lines.append(f"경로: {zip_path}")

        res = inspect_zip(zip_path, alias)
        all_results[alias] = res

        if "error" in res:
            lines.append(f"  오류: {res['error']}")
            continue

        lines.append(f"  총 파일 수: {res['total_files']}")
        lines.append(f"  JSON 수:   {res['json_count']}")
        lines.append(f"  확장자 분포: {dict(res['extension_counts'].most_common(10))}")
        lines.append(f"  최상위 폴더 (상위 5): {dict(res['top_dirs'].most_common(5))}")

        lines.append(f"\n  ── JSON 샘플 ({SAMPLE_COUNT}개) ──")
        for s in res["sample_jsons"]:
            lines.append(f"  파일: {s['file']}")
            if "error" in s:
                lines.append(f"    오류: {s['error']}")
                continue
            lines.append(f"  최상위 키: {s['top_keys']}")
            for k, v in s["preview"].items():
                lines.append(f"    {k}: {v}")

        lines.append(f"\n  ── 발견된 카테고리/클래스 (전수) ──")
        if res["all_categories"]:
            for cat in res["all_categories"]:
                lines.append(f"    - {cat}")
        else:
            lines.append("    (카테고리 키 없음 — 아래 annotation 상세 확인 필요)")

        lines.append(f"  총 annotation 수: {res['annotation_count']}")
        if res["class_counter"]:
            lines.append(f"  class_id 분포 (상위 20): {dict(res['class_counter'].most_common(20))}")

    lines.append(f"\n{'='*70}")
    lines.append("검사 완료")

    print_and_log(lines, log_file)


if __name__ == "__main__":
    main()
