"""바운딩박스가 그려진 프레임을 백엔드에 WebSocket으로 스트리밍한다.

환경변수는 BackendClient와 동일하게 공유한다:
- DETECTION_BACKEND_URL   예: http://ai-service:8010/api/v1
- DETECTION_ACCESS_TOKEN  Bearer 토큰
- DETECTION_SESSION_ID    현재 학습 세션 ID

셋 중 하나라도 없으면 전송을 생략한다.
"""

import base64
import json
import os
import queue
import threading

import cv2

FRAME_QUEUE_MAX = 2  # 큐가 꽉 차면 오래된 프레임을 버려 지연 방지


class StreamClient:
    """annotated 프레임을 백엔드 WebSocket으로 전송한다."""

    def __init__(self) -> None:
        self.base_url = os.environ.get("DETECTION_BACKEND_URL")
        self.access_token = os.environ.get("DETECTION_ACCESS_TOKEN")
        self.session_id = os.environ.get("DETECTION_SESSION_ID")
        self._queue: queue.Queue = queue.Queue(maxsize=FRAME_QUEUE_MAX)
        self._thread: threading.Thread | None = None

    @property
    def enabled(self) -> bool:
        return bool(self.base_url and self.access_token and self.session_id)

    @property
    def _ws_url(self) -> str:
        base = self.base_url.replace("http://", "ws://").replace("https://", "wss://")
        base = base.split("/api/")[0]
        return f"{base}/ws/cv/sessions/{self.session_id}/stream/ingest"

    def start(self) -> None:
        if not self.enabled:
            print("[스트림] 환경변수 미설정, 프레임 전송 비활성")
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def send_frame(self, annotated_frame, status: str, perclos: float) -> None:
        if not self.enabled:
            return
        _, buf = cv2.imencode(".jpg", annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
        payload = {
            "session_id": self.session_id,
            "frame": base64.b64encode(buf).decode(),
            "status": status,
            "perclos": round(perclos, 3),
        }
        if self._queue.full():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                pass
        try:
            self._queue.put_nowait(payload)
        except queue.Full:
            pass

    def _run(self) -> None:
        import time

        import websocket

        def on_open(ws):
            print(f"[스트림] 백엔드 연결됨: {self._ws_url}")
            threading.Thread(target=_sender, args=(ws,), daemon=True).start()

        def on_error(ws, error):
            print(f"[스트림] 오류: {error}")

        def on_close(ws, code, msg):
            print(f"[스트림] 연결 종료: {code}")

        def _sender(ws):
            while True:
                try:
                    payload = self._queue.get(timeout=1.0)
                    ws.send(json.dumps(payload))
                except queue.Empty:
                    continue
                except Exception:
                    break

        while True:
            try:
                ws = websocket.WebSocketApp(
                    self._ws_url,
                    header=[f"Authorization: Bearer {self.access_token}"],
                    on_open=on_open,
                    on_error=on_error,
                    on_close=on_close,
                )
                ws.run_forever()
            except Exception as e:
                print(f"[스트림] 재연결 대기: {e}")
            time.sleep(5)
