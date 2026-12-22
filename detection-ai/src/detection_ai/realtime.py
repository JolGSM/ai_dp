"""웹캠 실시간 졸음/딴짓 감지 데모.

사용 예 (detection-ai/ 에서 실행):
    uv run python -m detection_ai.realtime --weights runs/detect/train/weights/best.pt

q 키로 종료.
"""

import argparse

import cv2

from detection_ai.backend_client import BackendClient
from detection_ai.detector import PartDetector
from detection_ai.stream_client import StreamClient
from detection_ai.temporal import EventDetector


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", default="runs/detect/train/weights/best.pt")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--grayscale", action="store_true",
                        help="추론 전 그레이스케일 변환 (근적외선 학습 데이터와 도메인 정합)")
    args = parser.parse_args()

    detector = PartDetector(args.weights)
    event_detector = EventDetector()
    client = BackendClient()
    stream = StreamClient()
    stream.start()
    print(f"백엔드 전송: {'활성' if client.enabled else '비활성 (콘솔 출력만)'}")

    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        raise RuntimeError(f"카메라 {args.camera}를 열 수 없습니다.")

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            infer_frame = frame
            if args.grayscale:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                infer_frame = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

            obs, result = detector.detect(infer_frame)
            events = event_detector.update(obs)
            for event in events:
                client.send_detection_event(event)

            annotated = result.plot(img=frame)
            status = ",".join(event_detector.active_event_types) or "normal"
            cv2.putText(annotated, f"PERCLOS {event_detector.perclos:.2f}  [{status}]",
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                        (0, 0, 255) if status != "normal" else (0, 255, 0), 2)
            stream.send_frame(annotated, status, event_detector.perclos)
            cv2.imshow("detection-ai", annotated)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        # 종료 시 진행 중이던 이벤트도 확정해서 전송 (유실 방지)
        for event in event_detector.flush():
            client.send_detection_event(event)
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
