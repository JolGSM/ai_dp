from datetime import datetime
from typing import Optional


class EventBuffer:
    """
    State machine for tracking drowsy/distraction events.
    Manages event start/end times and generates complete (start_time, end_time) tuples.
    """

    def __init__(self):
        self.drowsy_active = False
        self.drowsy_start: Optional[datetime] = None

        self.distraction_active = False
        self.distraction_start: Optional[datetime] = None

    def update_drowsy(self, is_drowsy: bool) -> Optional[tuple[str, datetime, datetime]]:
        """
        Update drowsy state.
        Returns (event_type, start_time, end_time) tuple when event ends, None otherwise.
        """
        now = datetime.now()

        if is_drowsy and not self.drowsy_active:
            # Event starts
            self.drowsy_active = True
            self.drowsy_start = now
            return None
        elif not is_drowsy and self.drowsy_active:
            # Event ends
            self.drowsy_active = False
            end_time = now
            start_time = self.drowsy_start
            self.drowsy_start = None
            return ("drowsy", start_time, end_time)

        return None

    def update_distraction(self, is_distracted: bool) -> Optional[tuple[str, datetime, datetime]]:
        """
        Update distraction state.
        Returns (event_type, start_time, end_time) tuple when event ends, None otherwise.
        """
        now = datetime.now()

        if is_distracted and not self.distraction_active:
            # Event starts
            self.distraction_active = True
            self.distraction_start = now
            return None
        elif not is_distracted and self.distraction_active:
            # Event ends
            self.distraction_active = False
            end_time = now
            start_time = self.distraction_start
            self.distraction_start = None
            return ("distraction", start_time, end_time)

        return None
