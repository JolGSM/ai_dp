import asyncio
import json
import logging
from datetime import datetime
from typing import Optional

import httpx

from .config import settings

logger = logging.getLogger(__name__)


class EventSender:
    """Send detected events to backend API."""

    def __init__(self, session_id: Optional[str] = None):
        self.backend_url = settings.backend_url
        self.backend_api_key = settings.backend_api_key
        self.session_id = session_id or settings.session_id
        self.demo_mode = not bool(self.backend_url)

    async def send_event(
        self,
        event_type: str,
        start_time: datetime,
        end_time: datetime,
    ) -> bool:
        """
        Send detection event to backend.
        Returns True if successful, False otherwise.
        """
        if self.demo_mode:
            self._print_event(event_type, start_time, end_time)
            return True

        if not self.session_id:
            logger.warning("No session_id configured, skipping send")
            return False

        payload = {
            "event_type": event_type,
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
        }

        url = f"{self.backend_url}/ai/cv/sessions/{self.session_id}/events"

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                headers = {}
                if self.backend_api_key:
                    headers["Authorization"] = f"Bearer {self.backend_api_key}"

                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                logger.info(f"Event sent: {event_type} ({start_time} ~ {end_time})")
                return True
        except httpx.ConnectError as e:
            logger.error(f"Connection error: {str(e)}")
            return False
        except httpx.TimeoutException as e:
            logger.error(f"Timeout error: {str(e)}")
            return False
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error {e.response.status_code}: {e.response.text}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            return False

    def _print_event(self, event_type: str, start_time: datetime, end_time: datetime):
        """Log event in demo mode."""
        duration = (end_time - start_time).total_seconds()
        logger.info(
            f"[DEMO] Event: {event_type:12} | "
            f"Start: {start_time.strftime('%H:%M:%S')} | "
            f"End: {end_time.strftime('%H:%M:%S')} | "
            f"Duration: {duration:.1f}s"
        )
