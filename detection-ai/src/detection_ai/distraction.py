from .config import settings


class DistractionDetector:
    """Detect distraction based on detected object classes."""

    def __init__(self):
        self.confidence_threshold = settings.conf_thresh
        # YOLOv8 class indices for phone and face distraction
        self.distraction_classes = {"phone", "face_distracted"}

    def update(self, detections: dict) -> bool:
        """
        Update distraction state based on YOLO detections.
        Returns True if distracted, False otherwise.

        Expected detections format:
        {
            "names": {0: "phone", 1: "person", ...},
            "boxes": [...],
            "conf": [...],
            "cls": [...]
        }
        """
        if not detections or "cls" not in detections or "conf" not in detections:
            return False

        # Check if any detected class is in distraction_classes
        class_indices = detections["cls"]
        confidences = detections["conf"]
        class_names = detections.get("names", {})

        for cls_idx, conf in zip(class_indices, confidences):
            if conf < self.confidence_threshold:
                continue

            # Get class name from index
            class_name = class_names.get(int(cls_idx), "")

            if class_name in self.distraction_classes:
                return True

        return False

    def reset(self):
        """Reset internal state (if any)."""
        pass
