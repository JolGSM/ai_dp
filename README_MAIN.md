# JolGSM AI Services

**졸음 감지 및 학습 피드백 시스템** - 웹캠 기반 실시간 모니터링과 LLM 기반 개인 맞춤형 피드백

<div align="center">

[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Code Quality: A](https://img.shields.io/badge/Code%20Quality-A-brightgreen.svg)]()

</div>

---

## 🎯 개요

JolGSM AI는 두 개의 마이크로서비스로 구성된 교육용 AI 파이프라인입니다:

1. **detection-ai**: 웹캠 기반 졸음/딴짓 실시간 감지
2. **llm-agent**: Ollama 기반 LLM 학습 피드백 생성

---

## ✨ 주요 기능

### detection-ai
- ✅ **실시간 졸음 감지**: MediaPipe + EAR 기반 (PERCLOS 알고리즘)
- ✅ **딴짓 감지**: YOLO (RT-DETR) 객체 감지
- ✅ **이벤트 추적**: 시작/종료 시간 기록 (밀리초 정확도)
- ✅ **메트릭 통계**: 세션별 통계 자동 기록
- ✅ **데모 모드**: 백엔드 없이 로컬 테스트 가능

### llm-agent
- ✅ **3가지 피드백 유형**: 일정 분석, 세션 평가, 일일 종합
- ✅ **한국어 지원**: Exaone 3.5 기반 한국어 최적화
- ✅ **JSON 출력**: 구조화된 피드백
- ✅ **JWT 인증**: 보안 토큰 검증
- ✅ **상세 로깅**: 디버깅 및 모니터링

---

## 🚀 빠른 시작

### 사전 요구사항
- Python 3.11+
- Ollama (llm-agent용) + exaone3.5:7.8b 모델
- 웹캠 (detection-ai용)
- RT-DETR 모델 (`model_checkpoints/best.pt`)

### 설치 & 실행

#### 1. llm-agent (LLM 피드백 서버)
```bash
cd llm-agent

# 환경 설정
cp .env.example .env
# .env 수정: JWT_SECRET_KEY 설정

# 의존성 설치
uv sync

# 서버 시작
uv run uvicorn llm_agent.main:app --port 8011
```

**헬스체크**:
```bash
curl http://localhost:8011/health
```

#### 2. detection-ai (CV 감지)
```bash
cd detection-ai

# 환경 설정
cp .env.example .env

# 의존성 설치
uv sync

# 데모 모드 (백엔드 불필요)
python -m detection_ai --demo

# 백엔드 연결
python -m detection_ai --session-id sess-123
```

---

## 📊 아키텍처

```
┌─────────────────────────────────────────────────────┐
│              Frontend / User Interface               │
└────────────────────┬────────────────────────────────┘
                     │
       ┌─────────────┴──────────────┐
       │                            │
┌──────▼──────────┐        ┌────────▼────────┐
│  detection-ai   │        │  llm-agent      │
│  (CV 감지)     │        │  (LLM 피드백)   │
│                 │        │                  │
│ • MediaPipe    │        │ • FastAPI       │
│ • YOLO (RT-DETR│        │ • Ollama        │
│ • EAR, PERCLOS │        │ • JWT Auth      │
│ • Metrics      │        │                  │
└──────┬──────────┘        └────────┬────────┘
       │                            │
       └─────────────┬──────────────┘
                     │
         ┌───────────▼───────────┐
         │   Backend API Server  │
         │                       │
         │ • /ai/cv/sessions/... │
         │ • /ai/llm/feedback/.. │
         │ • DB (Session, Event) │
         └───────────────────────┘
```

---

## 📚 문서

- **[ARCHITECTURE.md](ARCHITECTURE.md)** - 전체 아키텍처 & 설계 결정
- **[llm-agent/README.md](llm-agent/README.md)** - LLM 서버 상세 가이드
- **[detection-ai/README.md](detection-ai/README.md)** - CV 감지 상세 가이드
- **[CONTRIBUTING.md](CONTRIBUTING.md)** - 기여 가이드 & 개발 규칙

---

## 🛠 개발

### 코드 구조

```
ai_dp/
├── llm-agent/              # FastAPI LLM 피드백 서버
│   ├── src/llm_agent/
│   │   ├── main.py         # FastAPI 앱
│   │   ├── config.py       # 환경변수
│   │   ├── auth.py         # JWT 검증
│   │   ├── ollama_client.py# Ollama 호출
│   │   ├── prompt_builder.py
│   │   ├── response_parser.py
│   │   ├── utils.py        # 로깅 데코레이터
│   │   ├── exceptions.py   # 에러 처리
│   │   ├── schemas.py      # Pydantic 모델
│   │   └── routers/
│   │       └── generate.py # /llm/generate
│   ├── pyproject.toml
│   └── README.md
│
├── detection-ai/           # CV 감지 패키지
│   ├── src/detection_ai/
│   │   ├── pipeline.py     # 메인 루프
│   │   ├── drowsiness.py   # 졸음 감지 (EAR, PERCLOS)
│   │   ├── distraction.py  # 딴짓 감지 (YOLO)
│   │   ├── event_buffer.py # 상태 머신
│   │   ├── event_sender.py # 백엔드 전송
│   │   ├── metrics.py      # 통계 추적
│   │   ├── types.py        # 타입 정의
│   │   ├── config.py       # 환경변수
│   │   ├── cli.py          # CLI 진입점
│   │   └── __init__.py
│   ├── pyproject.toml
│   └── README.md
│
├── jolgsm-detector/        # 기존 모델 학습 코드
├── model_checkpoints/      # 학습된 모델
├── ARCHITECTURE.md         # 전체 아키텍처
├── CONTRIBUTING.md         # 기여 가이드
└── README_MAIN.md          # 이 파일
```

### 의존성

#### llm-agent
```
fastapi           # REST API 프레임워크
uvicorn           # ASGI 서버
httpx             # 비동기 HTTP 클라이언트
pydantic          # 데이터 검증
python-jose       # JWT 토큰
```

#### detection-ai
```
opencv-python     # 영상 처리
mediapipe         # 얼굴 랜드마크
ultralytics       # YOLO (RT-DETR)
numpy             # 수치 계산
httpx             # 비동기 HTTP 클라이언트
```

---

## 🔧 환경 변수

### llm-agent/.env
```env
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=exaone3.5:7.8b
OLLAMA_TIMEOUT_SEC=120
JWT_SECRET_KEY=your-secret-key
JWT_ALGORITHM=HS256
PORT=8011
```

### detection-ai/.env
```env
BACKEND_URL=http://localhost:8000
BACKEND_API_KEY=your-api-key
SESSION_ID=
CV_MODEL_PATH=../model_checkpoints/best.pt
CONF_THRESH=0.65
EAR_THRESH=0.20
PERCLOS_WINDOW_SEC=60
DROWSY_RATIO_THRESH=0.15
```

---

## 📈 성능

| 항목 | 값 |
|------|-----|
| YOLO 추론 시간 | ~30-50ms |
| MediaPipe 처리 | ~10-20ms |
| 목표 FPS | 20-30 FPS |
| 응답 지연시간 | <100ms |
| PERCLOS 메모리 | ~1.8KB |

---

## 🔐 보안

- ✅ JWT 토큰 기반 인증 (HS256)
- ✅ 환경변수로 비밀키 관리
- ✅ 예외 처리로 민감한 정보 노출 방지
- ✅ HTTPS 지원 (프로덕션)

---

## 📝 라이선스

MIT License - [LICENSE](LICENSE) 참고

---

## 🤝 기여

기여는 언제든 환영합니다! [CONTRIBUTING.md](CONTRIBUTING.md)의 가이드라인을 따라주세요.

### 기여 방법
1. Fork 후 브랜치 생성: `git checkout -b feature/your-feature`
2. 커밋: `git commit -m "feat: 설명"`
3. Push: `git push origin feature/your-feature`
4. PR 생성

---

## 📞 지원

- 📖 [ARCHITECTURE.md](ARCHITECTURE.md) - 설계 문서
- 📚 [CONTRIBUTING.md](CONTRIBUTING.md) - 개발 가이드
- 🐛 GitHub Issues - 버그 리포트

---

## 🎓 학습 리소스

- **MediaPipe Face Mesh**: [공식 문서](https://mediapipe.readthedocs.io/)
- **YOLO**: [Ultralytics](https://docs.ultralytics.com/)
- **Ollama**: [ollama.ai](https://ollama.ai)
- **FastAPI**: [fastapi.tiangolo.com](https://fastapi.tiangolo.com)

---

<div align="center">

**Made with ❤️ for better study habits**

[⬆ 맨 위로](#jolgssm-ai-services)

</div>
