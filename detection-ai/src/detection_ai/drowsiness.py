import numpy as np
from collections import deque
from typing import Optional

from .config import settings


def calc_ear(eye_landmarks: list[tuple[float, float]]) -> float:
    """
    Calculate Eye Aspect Ratio (EAR).
    Eye landmarks: 6 points (mediapipe face_mesh eye indices)
    Formula: ||p2-p6|| + ||p3-p5|| / (2 * ||p1-p4||)
    """
    if len(eye_landmarks) < 6:
        return 1.0

    # Convert to numpy for calculation
    points = np.array(eye_landmarks[:6])

    # Vertical distances
    a = np.linalg.norm(points[1] - points[5])  # P2-P6
    b = np.linalg.norm(points[2] - points[4])  # P3-P5

    # Horizontal distance
    c = np.linalg.norm(points[0] - points[3])  # P1-P4

    if c == 0:
        return 1.0

    ear = (a + b) / (2 * c)
    return float(ear)


class DrowsinessDetector:
    def __init__(self, fps: int = 30):
        self.fps = fps
        self.ear_threshold = settings.ear_thresh

        # PERCLOS: sliding window based on FPS
        self.perclos_window_size = settings.perclos_window_sec * fps
        self.perclos_window = deque(maxlen=self.perclos_window_size)
        self.drowsy_ratio_threshold = settings.drowsy_ratio_thresh

    def update(self, eye_landmarks: Optional[list[tuple[float, float]]]) -> bool:
        """
        Update drowsiness state based on eye landmarks.
        Returns True if drowsy, False otherwise.
        """
        if eye_landmarks is None or len(eye_landmarks) == 0:
            # No face detected, assume not drowsy
            self.perclos_window.append(False)
            return False

        ear = calc_ear(eye_landmarks)
        eyes_closed = ear < self.ear_threshold

        # Add to PERCLOS window
        self.perclos_window.append(eyes_closed)

        # Calculate PERCLOS ratio
        if len(self.perclos_window) > 0:
            closed_ratio = sum(self.perclos_window) / len(self.perclos_window)
            is_drowsy = closed_ratio > self.drowsy_ratio_threshold
        else:
            is_drowsy = False

        return is_drowsy

    def reset(self):
        """Reset internal state."""
        self.perclos_window.clear()
