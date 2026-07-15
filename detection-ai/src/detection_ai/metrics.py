"""Event metrics tracking for detection-ai."""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class EventMetrics:
    """Track event statistics during detection."""

    drowsy_events: int = 0
    distraction_events: int = 0
    total_drowsy_seconds: float = 0.0
    total_distraction_seconds: float = 0.0
    start_time: datetime = field(default_factory=datetime.now)

    def add_drowsy_event(self, duration_seconds: float):
        """Record a drowsy event."""
        self.drowsy_events += 1
        self.total_drowsy_seconds += duration_seconds

    def add_distraction_event(self, duration_seconds: float):
        """Record a distraction event."""
        self.distraction_events += 1
        self.total_distraction_seconds += duration_seconds

    def elapsed_time(self) -> float:
        """Get elapsed time since session start (seconds)."""
        return (datetime.now() - self.start_time).total_seconds()

    def print_summary(self):
        """Print current metrics summary."""
        elapsed = self.elapsed_time()
        print(f"\n{'='*50}")
        print(f"Event Metrics Summary (elapsed: {elapsed:.1f}s)")
        print(f"{'='*50}")
        print(f"Drowsy events: {self.drowsy_events} ({self.total_drowsy_seconds:.1f}s)")
        print(f"Distraction events: {self.distraction_events} ({self.total_distraction_seconds:.1f}s)")
        print(f"Total alert time: {self.total_drowsy_seconds + self.total_distraction_seconds:.1f}s")
        print(f"{'='*50}\n")
