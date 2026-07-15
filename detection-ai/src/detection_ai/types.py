"""Type definitions for detection-ai."""

from typing import Optional, NamedTuple


class EyeState(NamedTuple):
    """Eye state during detection."""

    is_closed: bool
    ear_value: float


class DetectionResult(NamedTuple):
    """YOLO detection result."""

    class_ids: list[int]
    confidences: list[float]
    class_names: dict[int, str]


class FrameAnalysis(NamedTuple):
    """Analysis result for a single frame."""

    drowsy: bool
    distracted: bool
    frame_num: int
    timestamp: float
