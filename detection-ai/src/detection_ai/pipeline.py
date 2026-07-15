import asyncio
import logging
from pathlib import Path

import cv2
import mediapipe as mp
from ultralytics import YOLO

from .config import settings
from .distraction import DistractionDetector
from .drowsiness import DrowsinessDetector
from .event_buffer import EventBuffer
from .event_sender import EventSender
from .metrics import EventMetrics

logger = logging.getLogger(__name__)


class DetectionPipeline:
    def __init__(self, session_id: str = "", demo: bool = False):
        self.demo = demo
        self.session_id = session_id or settings.session_id

        # Initialize detectors
        logger.info("Initializing detection models...")

        try:
            model_path = Path(settings.cv_model_path)
            if not model_path.exists():
                raise FileNotFoundError(f"Model file not found: {model_path}")
            self.model = YOLO(settings.cv_model_path)
            logger.info(f"YOLO model loaded: {settings.cv_model_path}")
        except FileNotFoundError as e:
            logger.error(f"Model initialization failed: {e}")
            raise
        except Exception as e:
            logger.error(f"YOLO initialization error: {e}")
            raise

        try:
            self.mp_face_mesh = mp.solutions.face_mesh.FaceMesh(
                static_image_mode=False,
                max_num_faces=1,
                refine_landmarks=True,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5,
            )
            logger.info("MediaPipe face_mesh initialized")
        except Exception as e:
            logger.error(f"MediaPipe initialization error: {e}")
            raise

        self.drowsiness_detector = DrowsinessDetector(fps=30)
        self.distraction_detector = DistractionDetector()
        self.event_buffer = EventBuffer()
        self.event_sender = EventSender(session_id=self.session_id)
        self.metrics = EventMetrics()

        logger.info("Initialization complete")

    async def run(self):
        """Main detection loop."""
        cap = cv2.VideoCapture(0)

        if not cap.isOpened():
            logger.error("Cannot open webcam")
            return

        logger.info("Starting detection loop (press 'q' to quit)")

        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    logger.warning("Failed to read frame")
                    break

                # Convert BGR to RGB for MediaPipe
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w, _ = frame.shape

                # Detect faces and landmarks
                face_results = self.mp_face_mesh.process(rgb_frame)
                eye_landmarks = self._extract_eye_landmarks(
                    face_results, h, w
                ) if face_results.multi_face_landmarks else None

                # Run YOLO detection
                yolo_results = self.model(frame, verbose=False)
                detections = self._parse_yolo_results(yolo_results[0])

                # Update detectors
                is_drowsy = self.drowsiness_detector.update(eye_landmarks)
                is_distracted = self.distraction_detector.update(detections)

                # Check for event transitions
                drowsy_event = self.event_buffer.update_drowsy(is_drowsy)
                if drowsy_event:
                    event_type, start_time, end_time = drowsy_event
                    duration = (end_time - start_time).total_seconds()
                    self.metrics.add_drowsy_event(duration)
                    asyncio.create_task(self.event_sender.send_event(*drowsy_event))

                distraction_event = self.event_buffer.update_distraction(is_distracted)
                if distraction_event:
                    event_type, start_time, end_time = distraction_event
                    duration = (end_time - start_time).total_seconds()
                    self.metrics.add_distraction_event(duration)
                    asyncio.create_task(self.event_sender.send_event(*distraction_event))

                # Draw visualization
                if not self.demo:
                    self._draw_frame(frame, is_drowsy, is_distracted)
                    cv2.imshow("Detection", frame)

                # Exit on 'q'
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

        finally:
            cap.release()
            cv2.destroyAllWindows()
            self.metrics.print_summary()
            logger.info("Detection loop ended")

    def _extract_eye_landmarks(self, face_results, h: int, w: int):
        """Extract eye landmarks from face mesh."""
        if not face_results.multi_face_landmarks:
            return None

        face_landmarks = face_results.multi_face_landmarks[0]

        # MediaPipe face_mesh eye indices
        # Left eye: 33, 160, 158, 133, 153, 144
        # Right eye: 362, 385, 387, 362, 263, 466
        # Using left eye for simplicity
        left_eye_indices = [33, 160, 158, 133, 153, 144]

        eye_landmarks = []
        for idx in left_eye_indices:
            landmark = face_landmarks.landmark[idx]
            x = int(landmark.x * w)
            y = int(landmark.y * h)
            eye_landmarks.append((x, y))

        return eye_landmarks

    def _parse_yolo_results(self, results):
        """Parse YOLO detection results."""
        if not hasattr(results, "boxes"):
            return {}

        boxes = results.boxes
        if len(boxes) == 0:
            return {}

        return {
            "cls": boxes.cls.cpu().numpy() if boxes.cls is not None else [],
            "conf": boxes.conf.cpu().numpy() if boxes.conf is not None else [],
            "names": results.names if hasattr(results, "names") else {},
        }

    def _draw_frame(self, frame, is_drowsy: bool, is_distracted: bool):
        """Draw detection status on frame."""
        h, w, _ = frame.shape

        # Draw status text
        status = []
        if is_drowsy:
            status.append("DROWSY")
            cv2.putText(
                frame,
                "DROWSY",
                (50, 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.5,
                (0, 0, 255),
                3,
            )

        if is_distracted:
            status.append("DISTRACTED")
            cv2.putText(
                frame,
                "DISTRACTED",
                (50, 100),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.5,
                (0, 165, 255),
                3,
            )

        if not status:
            cv2.putText(
                frame,
                "NORMAL",
                (50, 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.5,
                (0, 255, 0),
                3,
            )
