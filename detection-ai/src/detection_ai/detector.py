"""YOLOv8 추론 래퍼: 프레임 -> FrameObservation."""

from datetime import datetime, timezone

import numpy as np
from ultralytics import YOLO

from detection_ai.label_convert import CIGAR, EYE_CLOSED, EYE_OPEN, FACE, MOUTH_OPEN, PHONE
from detection_ai.temporal import FrameObservation

CONFIDENCE_THRESHOLD = 0.4


class PartDetector:
    """학습된 YOLOv8 모델로 얼굴 부위/객체를 감지한다."""

    def __init__(self, weights_path: str, confidence: float = CONFIDENCE_THRESHOLD) -> None:
        self.model = YOLO(weights_path)
        self.confidence = confidence

    def detect(self, frame: np.ndarray):
        """프레임 1장을 추론해 (FrameObservation, YOLO 결과) 를 반환한다."""
        result = self.model.predict(frame, conf=self.confidence, verbose=False)[0]
        class_ids = set(result.boxes.cls.int().tolist()) if result.boxes is not None else set()

        # 눈: 감은 눈이 검출되고 뜬 눈이 없으면 '눈 감김'으로 판정
        eyes_closed = EYE_CLOSED in class_ids and EYE_OPEN not in class_ids

        obs = FrameObservation(
            timestamp=datetime.now(timezone.utc),
            face_visible=FACE in class_ids,
            eyes_closed=eyes_closed,
            mouth_open=MOUTH_OPEN in class_ids,
            phone_visible=PHONE in class_ids,
            cigar_visible=CIGAR in class_ids,
        )
        return obs, result
