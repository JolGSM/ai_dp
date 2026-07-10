"""
웹캠 실시간 성능 평가 + 눈 감김 졸음 감지

실행:
    uv run python webcam_eval.py

조작:
    Q  — 종료 (세션 통계 출력)
    S  — 현재 프레임 스크린샷 저장 (outputs/screenshots/)
"""

import time
import urllib.request
from collections import defaultdict
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision
from ultralytics import RTDETR

# ── 설정 ──────────────────────────────────────────────────────────────
BEST_PT = (
    Path(__file__).parent / ".." / "runs" / "detect" / "runs"
    / "distraction_rtdetr" / "weights" / "best.pt"
)
MODEL_PATH = Path(__file__).parent / "outputs" / "face_landmarker.task"
CONF_THRESH = 0.65
SCREENSHOT_DIR = Path(__file__).parent / "outputs" / "screenshots"

# 눈 EAR 랜드마크 인덱스 (MediaPipe 468점 기준)
RIGHT_EYE = [33,  160, 158, 133, 153, 144]
LEFT_EYE  = [362, 385, 387, 263, 373, 380]

# 눈 윤곽 (그리기용)
RIGHT_EYE_CONTOUR = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
LEFT_EYE_CONTOUR  = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]

EAR_THRESH    = 0.20  # 이 값 미만이면 눈 감힘
DROWSY_FRAMES = 15    # 연속 프레임 수 기준 (25fps ≈ 0.6초)

CLASS_COLORS = {
    "face_normal":     (0, 200, 0),
    "face_distracted": (0, 0, 230),
    "phone":           (230, 130, 0),
}

_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "face_landmarker/face_landmarker/float16/1/face_landmarker.task"
)


# ── 모델 파일 다운로드 ─────────────────────────────────────────────────
def ensure_model():
    if MODEL_PATH.exists():
        return
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    print(f"Face Landmarker 모델 다운로드 중... ({_MODEL_URL})")
    urllib.request.urlretrieve(_MODEL_URL, MODEL_PATH)
    print(f"다운로드 완료: {MODEL_PATH}")


# ── EAR 계산 ──────────────────────────────────────────────────────────
def calc_ear(landmarks, indices, w, h):
    pts = np.array([[landmarks[i].x * w, landmarks[i].y * h] for i in indices])
    v1 = np.linalg.norm(pts[1] - pts[5])
    v2 = np.linalg.norm(pts[2] - pts[4])
    hor = np.linalg.norm(pts[0] - pts[3])
    if hor < 1e-6:
        return 0.3
    return (v1 + v2) / (2.0 * hor)


# ── 그리기 함수 ────────────────────────────────────────────────────────
def draw_eye_contour(frame, landmarks, indices, w, h, color):
    pts = np.array([[int(landmarks[i].x * w), int(landmarks[i].y * h)] for i in indices])
    cv2.polylines(frame, [pts], isClosed=True, color=color, thickness=1)


def draw_boxes(frame, result, names):
    for box in result.boxes:
        cls_id = int(box.cls)
        conf = float(box.conf)
        name = names[cls_id]
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        color = CLASS_COLORS.get(name, (200, 200, 200))
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        label = f"{name} {conf:.2f}"
        (lw, lh), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)
        cv2.rectangle(frame, (x1, y1 - lh - 6), (x1 + lw + 4, y1), color, -1)
        cv2.putText(frame, label, (x1 + 2, y1 - 4),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)


def draw_hud(frame, fps, counts, total_frames, ear_val, eye_state):
    h, w = frame.shape[:2]
    overlay = frame.copy()
    cv2.rectangle(overlay, (8, 8), (270, 140), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.5, frame, 0.5, 0, frame)

    cv2.putText(frame, f"FPS: {fps:.1f}", (14, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
    cv2.putText(frame, f"Frames: {total_frames}", (14, 52),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 200, 200), 1)

    ear_color = (0, 255, 0) if ear_val >= EAR_THRESH else (0, 0, 255)
    cv2.putText(frame, f"EAR: {ear_val:.3f}  [{eye_state}]", (14, 74),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, ear_color, 1)

    y = 96
    for name, color in CLASS_COLORS.items():
        cv2.putText(frame, f"{name}: {counts[name]}", (14, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        y += 18

    cv2.putText(frame, "Q:quit  S:screenshot", (w - 220, h - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (160, 160, 160), 1)


def draw_drowsy_banner(frame):
    h, w = frame.shape[:2]
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, h // 2 - 50), (w, h // 2 + 50), (0, 0, 180), -1)
    cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
    text = "!  졸음  !"
    (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_DUPLEX, 2.0, 3)
    cv2.putText(frame, text, ((w - tw) // 2, h // 2 + th // 2),
                cv2.FONT_HERSHEY_DUPLEX, 2.0, (255, 255, 255), 3)


def print_summary(session_counts, conf_sums, total_frames, elapsed):
    print("\n" + "=" * 50)
    print("  세션 통계")
    print("=" * 50)
    print(f"  총 프레임: {total_frames}  /  경과: {elapsed:.1f}초  /  평균 FPS: {total_frames/max(elapsed,1):.1f}")
    print()
    for name in CLASS_COLORS:
        n = session_counts[name]
        avg_conf = conf_sums[name] / n if n > 0 else 0.0
        print(f"  {name:<20}  탐지 {n:>5}회  평균 conf {avg_conf:.3f}")
    print("=" * 50)


# ── 메인 ──────────────────────────────────────────────────────────────
def main():
    ensure_model()

    model = RTDETR(str(BEST_PT.resolve()))
    names = model.names
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

    # MediaPipe FaceLandmarker (Tasks API)
    options = mp_vision.FaceLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(MODEL_PATH)),
        num_faces=1,
        min_face_detection_confidence=0.5,
        min_face_presence_confidence=0.5,
        min_tracking_confidence=0.5,
        running_mode=mp_vision.RunningMode.VIDEO,
    )
    landmarker = mp_vision.FaceLandmarker.create_from_options(options)

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("웹캠을 열 수 없습니다.")
        return

    session_counts = defaultdict(int)
    conf_sums = defaultdict(float)
    total_frames = 0
    fps = 0.0
    fps_t = time.time()
    fps_count = 0
    start_time = time.time()
    closed_streak = 0

    print(f"모델 로드 완료: {BEST_PT.name}")
    print("웹캠 시작 — Q: 종료, S: 스크린샷")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        h, w = frame.shape[:2]
        timestamp_ms = int((time.time() - start_time) * 1000)

        # ── RT-DETR 탐지 ──
        results = model.predict(frame, conf=CONF_THRESH, verbose=False)
        result = results[0]
        for box in result.boxes:
            name = names[int(box.cls)]
            session_counts[name] += 1
            conf_sums[name] += float(box.conf)
        draw_boxes(frame, result, names)

        # ── MediaPipe 눈 감지 ──
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        lm_result = landmarker.detect_for_video(mp_image, timestamp_ms)

        ear_val = 0.3
        eye_state = "얼굴없음"
        drowsy = False

        if lm_result.face_landmarks:
            lm = lm_result.face_landmarks[0]
            r_ear = calc_ear(lm, RIGHT_EYE, w, h)
            l_ear = calc_ear(lm, LEFT_EYE, w, h)
            ear_val = (r_ear + l_ear) / 2.0

            if ear_val < EAR_THRESH:
                closed_streak += 1
                eye_color = (0, 255, 255)
                eye_state = "감김"
            else:
                closed_streak = 0
                eye_color = (0, 220, 0)
                eye_state = "열림"

            if closed_streak >= DROWSY_FRAMES:
                drowsy = True
                eye_color = (0, 0, 255)
                eye_state = "졸음"

            draw_eye_contour(frame, lm, RIGHT_EYE_CONTOUR, w, h, eye_color)
            draw_eye_contour(frame, lm, LEFT_EYE_CONTOUR,  w, h, eye_color)
        else:
            closed_streak = 0

        draw_hud(frame, fps, session_counts, total_frames, ear_val, eye_state)
        if drowsy:
            draw_drowsy_banner(frame)

        cv2.imshow("JolGSM RT-DETR + Eye Eval", frame)

        total_frames += 1
        fps_count += 1
        if fps_count >= 10:
            fps = fps_count / (time.time() - fps_t)
            fps_t = time.time()
            fps_count = 0

        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), ord("Q")):
            break
        elif key in (ord("s"), ord("S")):
            ts = time.strftime("%Y%m%d_%H%M%S")
            path = SCREENSHOT_DIR / f"screenshot_{ts}.jpg"
            cv2.imwrite(str(path), frame)
            print(f"저장: {path}")

    cap.release()
    cv2.destroyAllWindows()
    landmarker.close()
    print_summary(session_counts, conf_sums, total_frames, time.time() - start_time)


if __name__ == "__main__":
    main()
