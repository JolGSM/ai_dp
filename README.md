<div align="center">

# 🤖 JolGSM · AI

**졸음과 딴짓을 알아채고, 하루를 돌아보게 도와주는 JolGSM의 AI 서버**

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)
![YOLOv8](https://img.shields.io/badge/YOLOv8-00FFFF?style=for-the-badge&logo=yolo&logoColor=black)
![LangChain](https://img.shields.io/badge/LangChain-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?style=for-the-badge&logo=langgraph&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)

[🚀 대시보드 바로가기](https://jolgsm.https.gsmsv.site/dashboard) · [🏠 JolGSM 조직](https://github.com/JolGSM) · [🎨 Front-end](https://github.com/JolGSM/front_end) · [⚙️ Back-end](https://github.com/JolGSM/back_end)

</div>

---

## ✨ 소개

JolGSM의 AI는 두 개의 서비스로 나뉩니다.

| 서비스 | 하는 일 |
| --- | --- |
| 👁️ [`detection-ai`](./detection-ai) | 웹캠 영상에서 **졸음·딴짓**을 감지합니다. YOLOv8 부위 감지에 시간 규칙을 더해 이벤트를 판정합니다. |
| 🧠 [`llm-agent`](./llm-agent) | 일정, 세션, 실행률, 감지 통계를 바탕으로 **학습 피드백**을 생성합니다. |

> 이 AI가 만든 결과는 👉 **[jolgsm.https.gsmsv.site/dashboard](https://jolgsm.https.gsmsv.site/dashboard)** 의 AI 일일 인사이트에서 확인할 수 있어요.

## 🗺️ 동작 흐름

```text
웹캠 ──▶ detection-ai ──▶ 졸음/딴짓 이벤트 ──▶ POST /ai/cv/sessions/{id}/events ──▶ Back-end

Front-end ──▶ Back-end ──(일정·세션·실행률·감지 통계 수집)──▶ llm-agent POST /llm/generate
                │                                              │
                └────────────── 피드백 저장 및 조회 ◀───────────┘
```

`llm-agent` 는 DB 없이 내용 생성만 담당하고, 저장과 조회는 모두 백엔드가 맡습니다.

## 👁️ detection-ai

```bash
cd detection-ai
uv sync                                   # 의존성 설치
uv run python scripts/train.py --epochs 40  # 학습
uv run python -m detection_ai.realtime --weights runs/detect/train/weights/best.pt  # 웹캠 데모
uv run pytest                             # 테스트
```

데이터 준비부터 학습까지의 전체 순서와 백엔드 연동 환경 변수는 [`detection-ai/README.md`](./detection-ai/README.md) 를 참고하세요.

## 🧠 llm-agent

LangChain과 LangGraph 기반으로 동작하며, 기본은 로컬 Ollama 모델이고 환경 변수로 Claude API로 바꿀 수 있습니다. 생성 결과는 스키마로 검증하고, 실패하면 최대 2번까지 다시 시도합니다.

```bash
cd llm-agent
uv sync
cp .env.example .env                 # 값 채우기
uv run uvicorn app.main:app --port 8011
```

서버가 뜨면 [http://localhost:8011/docs](http://localhost:8011/docs) 에서 API 문서를 볼 수 있습니다.

### 만들어 주는 피드백

| 종류 | 시점 | 내용 |
| --- | --- | --- |
| `schedule` | 공부 시작 전 | 오늘 일정을 보고 학습 계획 제안 |
| `session` | 세션 종료 직후 | 집중도 분석과 다음 세션 조언 |
| `daily` | 하루 마무리 | 실행률, 시간대별 패턴, 내일의 제안 |

## 📚 문서

| 문서 | 설명 |
| --- | --- |
| [AI.md](./AI.md) | 프론트엔드 연동 가이드 |
| [API.md](./API.md) | API 명세 |
| [BACKEND.md](./BACKEND.md) | 백엔드와의 연동 구조 |
| [code-conventions.md](./code-conventions.md) | 코드 컨벤션 |

## 🔗 함께 보기

| 레포 | 설명 |
| --- | --- |
| [front_end](https://github.com/JolGSM/front_end) | Next.js 웹 클라이언트 |
| [back_end](https://github.com/JolGSM/back_end) | 마이크로서비스 백엔드 |
| [대시보드](https://jolgsm.https.gsmsv.site/dashboard) | 실제 서비스 화면 |

---

<div align="center">

Made with ☕ by **JolGSM** · [대시보드 열기](https://jolgsm.https.gsmsv.site/dashboard)

</div>
