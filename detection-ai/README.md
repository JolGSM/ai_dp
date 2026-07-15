# Detection AI — JolGSM CV Event Detection

웹캠 기반 졸음/딴짓 감지 및 이벤트 보고 패키지. YOLO + MediaPipe를 사용하여 실시간으로 학습 상태를 분석합니다.

## 빌드 및 실행

### 환경 설정
```bash
cp .env.example .env
# .env 수정:
# - BACKEND_URL: 백엔드 서버 주소 (미설정 시 데모 모드)
# - SESSION_ID: 현재 세션 ID
# - CV_MODEL_PATH: YOLO 모델 경로 (기본값: ../model_checkpoints/best.pt)
```

### 의존성 설치
```bash
uv sync
```

### 데모 모드 실행
```bash
python -m detection_ai --demo
```
백엔드 연결 없이 웹캠 영상에 가능 상태를 표시하고 이벤트를 콘솔에 출력합니다.

### 백엔드 연결 모드 실행
```bash
python -m detection_ai --session-id your-session-id
```
`BACKEND_URL` 환경변수가 설정되어 있으면 감지 이벤트를 백엔드로 전송합니다.

## API 사양

### 전송 대상: POST /ai/cv/sessions/{session_id}/events

**Request:**
```json
{
  "event_type": "drowsy|distraction",
  "start_time": "2026-07-15T14:10:00+09:00",
  "end_time": "2026-07-15T14:10:15+09:00"
}
```

**Response (201):**
```json
{
  "success": true,
  "data": {
    "id": 42,
    "event_type": "drowsy",
    "duration_seconds": 15
  }
}
```

## 감지 로직

### 졸음 (Drowsiness)
- **방법**: Eye Aspect Ratio (EAR) + PERCLOS (Percentage of Eyelid Closure over the Pupil)
- **PERCLOS**: 지난 60초 중 눈이 감긴 비율이 15% 이상이면 졸음 상태로 판정
- **구현**: 슬라이딩 윈도우 기반, 정확한 event start_time/end_time 기록

### 딴짓 (Distraction)
- **방법**: YOLOv8 객체 감지
- **감지 클래스**: phone (휴대폰), face_distracted (고개 돌림/시선 분산)
- **신뢰도 임계값**: 0.65 (config.CONF_THRESH)

## 아키텍처

- **config.py**: 환경변수 로딩 (pydantic-settings)
- **drowsiness.py**: EAR 계산, PERCLOS 슬라이딩 윈도우 기반 판정
- **distraction.py**: YOLO 감지 기반 딴짓 판정
- **event_buffer.py**: 이벤트 on/off 상태 머신
- **event_sender.py**: 백엔드로 이벤트 전송 (httpx AsyncClient, 데모 모드)
- **pipeline.py**: 메인 웹캠 루프 (cv2, mediapipe, YOLO 통합)
- **cli.py**: 명령줄 진입점

## 주의사항

- 웹캠이 연결되어야 합니다
- YOLO 모델이 `CV_MODEL_PATH`에 있어야 합니다 (기본값: ../model_checkpoints/best.pt)
- 첫 시작 시 MediaPipe 모델 다운로드 필요
- 데모 모드(`--demo`)에서는 백엔드 연결을 시도하지 않으므로 BACKEND_URL 설정 불필요
- PERCLOS 윈도우는 30fps 기준 약 1800 프레임을 유지하므로 메모리 사용량은 미미

## CLI 옵션

```
usage: detection-ai [-h] [--session-id SESSION_ID] [--demo]

optional arguments:
  -h, --help            show this help message and exit
  --session-id SESSION_ID
                        Session ID for backend reporting
  --demo                Demo mode (no backend connection, console output only)
```

## 예시

```bash
# 데모 모드: 백엔드 없이 콘솔 출력만
python -m detection_ai --demo

# 세션 ID 지정
python -m detection_ai --session-id sess-12345

# 환경변수 우선순위: CLI > .env 파일
SESSION_ID=sess-env python -m detection_ai --session-id sess-cli
# → 최종: sess-cli (CLI 인자 우선)
```
