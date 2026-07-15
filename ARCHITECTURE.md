# AI 서비스 아키텍처

## 개요

두 개의 독립적인 마이크로서비스로 구성된 AI 파이프라인:
- **llm-agent**: LLM 기반 피드백 생성 서버
- **detection-ai**: CV 기반 이벤트 감지 패키지

---

## 1. llm-agent (FastAPI)

### 목적
Ollama를 백엔드로 사용하여 학습 피드백을 생성합니다.

### 구조
```
llm-agent/
├── src/llm_agent/
│   ├── main.py              # FastAPI 앱
│   ├── config.py            # 환경변수
│   ├── auth.py              # JWT 검증
│   ├── ollama_client.py     # Ollama 호출
│   ├── prompt_builder.py    # 프롬프트 생성
│   ├── response_parser.py   # 응답 파싱
│   ├── schemas.py           # Pydantic 모델
│   ├── exceptions.py        # 예외 처리
│   ├── utils.py             # 유틸리티 (로깅 데코레이터)
│   └── routers/
│       └── generate.py      # POST /llm/generate
```

### API 엔드포인트
- `GET /health` - 헬스체크
- `POST /llm/generate` - 피드백 생성 (JWT 필수)

### 피드백 유형
| 타입 | 입력 | 출력 |
|------|------|------|
| schedule | 캘린더 이벤트 | summary + suggestions |
| session | 세션 데이터 + CV 통계 | summary + analysis + advice |
| daily | 전체 세션 + 실행률 | execution_summary + pattern_analysis + tomorrow_suggestion |

### 의존성
- FastAPI + uvicorn
- pydantic + pydantic-settings
- python-jose (JWT)
- httpx (async HTTP)

---

## 2. detection-ai (Python Package)

### 목적
웹캠 실시간 졸음/딴짓 감지 및 이벤트 보고

### 구조
```
detection-ai/
├── src/detection_ai/
│   ├── config.py            # 환경변수
│   ├── drowsiness.py        # EAR + PERCLOS 기반 졸음 감지
│   ├── distraction.py       # YOLO 기반 딴짓 감지
│   ├── event_buffer.py      # 상태 머신
│   ├── event_sender.py      # 백엔드 이벤트 전송
│   ├── pipeline.py          # 메인 루프
│   ├── metrics.py           # 통계 추적
│   ├── cli.py               # CLI 진입점
│   └── __init__.py
```

### 감지 로직

#### 졸음 (Drowsiness)
1. MediaPipe: 얼굴 랜드마크 추출 (6개 눈 포인트)
2. EAR 계산: Eye Aspect Ratio
3. PERCLOS: 슬라이딩 윈도우 (60초 기준)
   - 눈 감힌 시간 비율 > 15% → 졸음 상태

#### 딴짓 (Distraction)
1. YOLO (RT-DETR): 객체 감지
2. 감지 클래스: phone, face_distracted
3. Confidence > 0.65 → 딴짓 상태

### 이벤트 흐름
```
프레임 읽기
  ↓
MediaPipe 처리 (얼굴 인식)
  ↓
YOLO 추론 (객체 감지)
  ↓
DrowsinessDetector.update() → is_drowsy (bool)
DistractionDetector.update() → is_distracted (bool)
  ↓
EventBuffer (상태 머신)
  ├→ drowsy_active 변경 감지
  └→ distraction_active 변경 감지
  ↓
이벤트 발생 시:
  - EventMetrics 업데이트
  - EventSender.send_event() (비동기)
  ↓
시각화 (demo=False일 때)
```

### 메트릭 추적
`EventMetrics` 클래스가 세션 중 통계를 기록:
- 졸음 이벤트 개수 & 누적 시간
- 딴짓 이벤트 개수 & 누적 시간
- 세션 경과 시간

세션 종료 시 `print_summary()` 호출

### 의존성
- opencv-python (cv2)
- mediapipe (face_mesh)
- ultralytics (YOLO/RT-DETR)
- numpy
- httpx (async HTTP)
- pydantic-settings

---

## 3. 백엔드 통합

### CV 이벤트 전송
```
detection-ai → POST /ai/cv/sessions/{session_id}/events
{
  "event_type": "drowsy|distraction",
  "start_time": "ISO8601",
  "end_time": "ISO8601"
}
```

백엔드가 수집 후 DB 저장.

### LLM 피드백 요청
```
backend → POST http://llm-agent:8011/llm/generate
{
  "feedback_type": "schedule|session|daily",
  "context": {...}
}

← {
  "content": {
    "summary": "...",
    ...
  }
}
```

---

## 4. 인증

### JWT (llm-agent)
- 알고리즘: HS256
- 토큰 위치: Authorization: Bearer <token>
- 시크릿: JWT_SECRET_KEY (환경변수)

### CV 이벤트 전송 (detection-ai)
- Bearer 토큰: BACKEND_API_KEY (선택)
- 미설정 시 데모 모드 (콘솔 출력만)

---

## 5. 배포

### llm-agent
```bash
cd llm-agent
uv sync
uv run uvicorn llm_agent.main:app --port 8011
```

### detection-ai
```bash
cd detection-ai
uv sync

# 데모 모드
python -m detection_ai --demo

# 백엔드 연결
python -m detection_ai --session-id <session-id>
```

---

## 6. 환경변수

### llm-agent/.env
```
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=exaone3.5:7.8b
OLLAMA_TIMEOUT_SEC=120
JWT_SECRET_KEY=<secret>
JWT_ALGORITHM=HS256
PORT=8011
```

### detection-ai/.env
```
BACKEND_URL=http://backend:8000
BACKEND_API_KEY=<api-key>
SESSION_ID=
CV_MODEL_PATH=../model_checkpoints/best.pt
CONF_THRESH=0.65
EAR_THRESH=0.20
PERCLOS_WINDOW_SEC=60
DROWSY_RATIO_THRESH=0.15
```

---

## 7. 핵심 설계 결정

1. **마이크로서비스**: 감지(detection-ai)와 피드백 생성(llm-agent) 분리
2. **비동기 이벤트**: fire-and-forget으로 실시간 성능 보장
3. **데모 모드**: 백엔드 없이도 로컬 테스트 가능
4. **PERCLOS 슬라이딩 윈도우**: 정확한 이벤트 경계 (start_time/end_time)
5. **메트릭 추적**: 세션 통계 자동 기록

---

## 8. 성능 특성

| 항목 | 값 |
|------|-----|
| YOLO 추론 시간 | ~30-50ms |
| MediaPipe 처리 시간 | ~10-20ms |
| 프레임 레이트 | ~20-30 FPS |
| PERCLOS 윈도우 메모리 | ~1.8KB |
| 이벤트 전송 타임아웃 | 10s |
| Ollama 호출 타임아웃 | 120s |
