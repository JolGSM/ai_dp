"""추출된 데이터(data/raw)에서 눈/입 크롭을 만들어 data/crops/ 에 저장한다.

- MediaPipe 랜드마크가 잡히면 랜드마크 기준으로, 아니면 라벨 박스 기준으로 자른다.
- 인물 단위 분할: Training 인물의 15%는 val, 나머지는 train, Validation 인물은 test.

사용 예 (detection-ai/ 에서 실행):
    uv run python scripts/prepare_crops.py
"""

import argparse
import csv
import json
import random
import shutil
import urllib.request
from collections import Counter
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from convert_to_yolo import RAW_DIR, find_image
from extract_dataset import person_key
from mediapipe.tasks.python import BaseOptions, vision

from detection_ai.label_convert import (EYE_CLOSED, EYE_OPEN, MOUTH_CLOSED, MOUTH_OPEN,
                                        convert_annotation)
from detection_ai.state_net import CROP_SCALE, INPUT_SIZE, square_crop

ROOT = Path(__file__).resolve().parents[1]
CROPS_DIR = ROOT / "data" / "crops"
FACE_MODEL = ROOT / "data" / "face_landmarker.task"
FACE_MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/"
                  "face_landmarker/float16/1/face_landmarker.task")

STORE_MARGIN = 1.35             # 학습 증강(이동/확대)용 여유
VAL_RATIO = 0.15
TARGETS = {EYE_OPEN: ("eye", 0), EYE_CLOSED: ("eye", 1),
           MOUTH_CLOSED: ("mouth", 0), MOUTH_OPEN: ("mouth", 1)}
# MediaPipe Face Mesh의 양 끝점과 위/아래 점: 눈 2개, 입
PART_POINTS = {"eye": [(33, 133, 159, 145), (263, 362, 386, 374)], "mouth": [(61, 291, 0, 17)]}


def create_landmarker():
    if not FACE_MODEL.exists():
        urllib.request.urlretrieve(FACE_MODEL_URL, FACE_MODEL)
    return vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_buffer=FACE_MODEL.read_bytes()), num_faces=1))


def landmark_boxes(landmarker, image: np.ndarray) -> dict:
    """{"eye"|"mouth": [(cx, cy, 가로 길이)]}. 얼굴이 없으면 빈 dict."""
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    faces = landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)).face_landmarks
    if not faces:
        return {}
    h, w = image.shape[:2]
    points = np.array([(p.x * w, p.y * h) for p in faces[0]])
    result = {}
    for task, parts in PART_POINTS.items():
        result[task] = []
        for part in parts:
            lo, hi = points[list(part)].min(0), points[list(part)].max(0)
            result[task].append((*((lo + hi) / 2), hi[0] - lo[0]))
    return result


def assign_splits(train_persons: list[str], seed: int) -> dict[str, str]:
    if len(train_persons) < 2:
        raise SystemExit("Training 인물이 2명 이상 필요합니다. extract_dataset.py를 먼저 실행하세요.")
    shuffled = sorted(train_persons)
    random.Random(seed).shuffle(shuffled)
    n_val = max(1, round(len(shuffled) * VAL_RATIO))
    return {p: "val" if i < n_val else "train" for i, p in enumerate(shuffled)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-per-person", type=int, default=400,
                        help="인물별·클래스별 최대 크롭 수 (비슷한 프레임 편중 방지)")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    records = []                # (원본 split, 인물, json, labels_root, images_root)
    for split in ("Training", "Validation"):
        for labels_root in sorted((RAW_DIR / split).glob("*/labels")):
            env = labels_root.parent.name
            for path in sorted(labels_root.rglob("*.json")):
                person = f"{env}/{person_key(path.relative_to(labels_root).as_posix())}"
                records.append((split, person, path, labels_root, labels_root.parent / "images"))
    splits = assign_splits(list({r[1] for r in records if r[0] == "Training"}), args.seed)
    leaked = {r[1] for r in records if r[0] == "Validation"} & splits.keys()
    if leaked:
        print(f"Training과 겹치는 인물 {len(leaked)}명은 test에서 제외")
    random.Random(args.seed).shuffle(records)

    if CROPS_DIR.exists():
        shutil.rmtree(CROPS_DIR)
    (CROPS_DIR / "images").mkdir(parents=True)
    landmarker = create_landmarker()
    used, stats, rows = Counter(), Counter(), []

    for i, (split, person, path, labels_root, images_root) in enumerate(records):
        if split == "Validation" and person in leaked:
            continue
        try:
            lines = convert_annotation(json.loads(path.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, KeyError, ValueError):
            stats["라벨 오류"] += 1
            continue
        parts = []
        for line in lines:
            class_id, *box = line.split()
            if int(class_id) in TARGETS:
                task, label = TARGETS[int(class_id)]
                if used[person, task, label] < args.max_per_person:
                    parts.append((task, label, [float(v) for v in box]))
        if not parts:
            continue
        image_path = find_image(path, labels_root, images_root)
        # Windows의 OpenCV는 한글 경로를 못 읽으므로 바이트로 읽어 디코딩한다
        image = (cv2.imdecode(np.fromfile(image_path, np.uint8), cv2.IMREAD_COLOR)
                 if image_path else None)
        if image is None:
            stats["이미지 없음"] += 1
            continue

        h, w = image.shape[:2]
        marks = landmark_boxes(landmarker, image)
        for j, (task, label, (cx, cy, bw, _)) in enumerate(parts):
            cx, cy, side = cx * w, cy * h, bw * w
            near = [m for m in marks.get(task, [])
                    if abs(m[0] - cx) < 0.6 * side and abs(m[1] - cy) < 0.6 * side]
            stats["랜드마크 크롭" if near else "라벨 박스 크롭"] += 1
            if near:
                cx, cy, side = min(near, key=lambda m: abs(m[0] - cx) + abs(m[1] - cy))
            crop = square_crop(image, cx, cy, side * CROP_SCALE * STORE_MARGIN,
                               round(INPUT_SIZE * STORE_MARGIN))
            name = f"images/{i:07d}_{j}.jpg"
            cv2.imencode(".jpg", crop)[1].tofile(CROPS_DIR / name)
            rows.append((name, task, label, person, splits.get(person, "test")))
            used[person, task, label] += 1
        if (i + 1) % 2000 == 0:
            print(f"{i + 1}/{len(records)}")
    landmarker.close()

    with open(CROPS_DIR / "manifest.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(("path", "task", "label", "person", "split"))
        writer.writerows(rows)

    print(f"\n{dict(stats)}")
    counts = Counter((r[4], r[1], r[2]) for r in rows)
    for split in ("train", "val", "test"):
        persons = len({r[3] for r in rows if r[4] == split})
        print(f"[{split}] {persons}명 | 눈 뜸 {counts[split, 'eye', 0]}, 눈 감음 {counts[split, 'eye', 1]}, "
              f"입 다묾 {counts[split, 'mouth', 0]}, 입 벌림 {counts[split, 'mouth', 1]}")


if __name__ == "__main__":
    main()
