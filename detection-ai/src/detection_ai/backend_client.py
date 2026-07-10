"""감지 이벤트를 백엔드 AI 서비스로 전송하는 클라이언트 (AI.md 4.1 기준).

환경변수:
- DETECTION_BACKEND_URL   예: http://localhost:8000/api/v1
- DETECTION_ACCESS_TOKEN  Bearer 토큰
- DETECTION_SESSION_ID    현재 학습 세션 ID

셋 중 하나라도 없으면 전송을 생략하고 콘솔 출력만 한다 (백엔드 없이 단독 데모 가능).
"""

import os

import httpx

from detection_ai.temporal import DetectionEvent

REQUEST_TIMEOUT_SECONDS = 10.0  # code-conventions: 일반 호출 10초


class BackendClient:
    def __init__(self) -> None:
        self.base_url = os.environ.get("DETECTION_BACKEND_URL")
        self.access_token = os.environ.get("DETECTION_ACCESS_TOKEN")
        self.session_id = os.environ.get("DETECTION_SESSION_ID")

    @property
    def enabled(self) -> bool:
        return bool(self.base_url and self.access_token and self.session_id)

    def send_detection_event(self, event: DetectionEvent) -> None:
        """이벤트 1건을 POST /ai/cv/sessions/{session_id}/events 로 전송한다."""
        payload = {
            "event_type": event.event_type,
            "start_time": event.start_time.isoformat(),
            "end_time": event.end_time.isoformat(),
        }
        if not self.enabled:
            print(f"[이벤트] (백엔드 미설정, 전송 생략) {payload}")
            return
        try:
            response = httpx.post(
                f"{self.base_url}/ai/cv/sessions/{self.session_id}/events",
                json=payload,
                headers={"Authorization": f"Bearer {self.access_token}"},
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            print(f"[이벤트] 전송 완료: {payload}")
        except httpx.HTTPError as e:
            print(f"[이벤트] 전송 실패 ({e}): {payload}")
