"""추출된 라벨 JSON을 YOLO 학습 형식으로 변환한다.

data/raw/{Training,Validation}/{env}/labels/**.json + images/**.jpg
  -> data/yolo/images/{train,val}/ + data/yolo/labels/{train,val}/

사용 예 (detection-ai/ 에서 실행):
    uv run python scripts/convert_to_yolo.py
"""

import hashlib
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from detection_ai.label_convert import convert_annotation

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
YOLO_DIR = Path(__file__).resolve().parents[1] / "data" / "yolo"

SPLIT_MAP = {"Training": "train", "Validation": "val"}


def safe_stem(stem: str) -> str:
    """한글 등 비ASCII 문자를 제거하고 해시로 유일성을 보존한다.

    OpenCV(ultralytics 학습 포함)가 Windows에서 비ASCII 경로를 읽지 못하므로
    출력 파일명은 ASCII로 정규화한다.
    """
    ascii_part = "".join(ch if ch.isascii() and (ch.isalnum() or ch == "_") else "" for ch in stem)
    if ascii_part == stem:
        return stem
    digest = hashlib.md5(stem.encode("utf-8")).hexdigest()[:8]
    return f"{ascii_part}_{digest}"


def find_image(json_path: Path, labels_root: Path, images_root: Path) -> Path | None:
    """라벨 JSON에 대응하는 이미지를 images 폴더에서 찾는다 (동일 상대 경로 우선)."""
    rel = json_path.relative_to(labels_root)
    candidate = images_root / rel.with_suffix(".jpg")
    if candidate.exists():
        return candidate
    # 폴더 구조가 다를 경우 파일명으로 탐색
    matches = list(images_root.rglob(json_path.stem + ".jpg"))
    return matches[0] if matches else None


def main() -> None:
    stats = {"converted": 0, "no_image": 0, "no_label": 0, "error": 0}

    for split_src, split_dst in SPLIT_MAP.items():
        img_out = YOLO_DIR / "images" / split_dst
        lbl_out = YOLO_DIR / "labels" / split_dst
        img_out.mkdir(parents=True, exist_ok=True)
        lbl_out.mkdir(parents=True, exist_ok=True)

        for env_dir in sorted((RAW_DIR / split_src).glob("*")):
            labels_root = env_dir / "labels"
            images_root = env_dir / "images"
            if not labels_root.exists():
                continue

            for json_path in labels_root.rglob("*.json"):
                try:
                    annotation = json.loads(json_path.read_text(encoding="utf-8"))
                    lines = convert_annotation(annotation)
                except (json.JSONDecodeError, KeyError, ValueError) as e:
                    print(f"변환 실패: {json_path.name}: {e}")
                    stats["error"] += 1
                    continue

                if not lines:
                    stats["no_label"] += 1
                    continue

                image_path = find_image(json_path, labels_root, images_root)
                if image_path is None:
                    stats["no_image"] += 1
                    continue

                # 환경 접두사로 파일명 충돌 방지 + ASCII 정규화
                stem = safe_stem(f"{env_dir.name}_{json_path.stem}")
                shutil.copy2(image_path, img_out / f"{stem}.jpg")
                (lbl_out / f"{stem}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
                stats["converted"] += 1

        n = len(list((YOLO_DIR / "images" / split_dst).glob("*.jpg")))
        print(f"[{split_dst}] 이미지 {n}개")

    print(f"\n변환 완료: {stats}")
    print(f"출력 위치: {YOLO_DIR}")


if __name__ == "__main__":
    main()
