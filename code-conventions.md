# JolGsm 코드 컨벤션 (전체 통합본)

## 1. 적용 범위 및 전제

- AI 레포와 백엔드 레포가 분리되어 있음
- 백엔드 레포는 MSA로 구성함: Gateway, Auth, Calendar, Session, Execution, Dashboard가 각각 독립 서비스로 분리됨
- AI 레포는 MSA로 나누지 않고 단일 서비스로 구성함: CV와 LLM 기능은 라우터로만 구분하고 같은 프로세스, 같은 DB를 씀
- 이 문서는 두 레포 전체에 동일하게 적용되는 컨벤션임

---

## 2. 레포 및 폴더 구조

API 명세서의 8개 구분(인증, 캘린더, 학습 세션, AI-CV, AI-LLM, 실행률, 대시보드, 추가 기능)을 기준으로 서비스를 나눔.

### 2.1 백엔드 레포 (MSA)

```
backend-repo/
├── gateway/
├── auth-service/          # 1 인증
├── calendar-service/      # 2 캘린더
├── session-service/       # 3 학습 세션
├── execution-service/     # 6 실행률
├── dashboard-service/     # 7 대시보드
├── block-service/         # 8.1~8.3 웹 차단
├── room-service/          # 8.4~8.7 화상, 채팅
└── docker-compose.yml
```

추가 기능(8번)은 웹 차단과 화상/채팅이 서로 다른 데이터와 외부 연동(Chrome Extension API, 화상 API, WebSocket)을 쓰므로 하나로 묶지 않고 `block-service`, `room-service`로 분리함.

### 2.2 Gateway 라우팅 맵

Gateway는 자체 로직 없이 API 명세서의 URL 규칙에 따라 요청을 각 서비스로 프록시함.

| URL 접두어 | 대상 서비스 |
|---|---|
| /auth/* | auth-service |
| /calendar/* | calendar-service |
| /sessions/* | session-service |
| /ai/cv/*, /ai/llm/* | 백엔드가 직접 서빙 (저장·조회는 자체 DB). LLM 생성만 ai-repo의 내부 API(`POST /llm/generate`)를 호출 — 상세: 루트 BACKEND.md |
| /executions/* | execution-service |
| /dashboard/* | dashboard-service |
| /block-rules/* | block-service |
| /rooms/* | room-service |

### 2.3 서비스별 상세 폴더 구조

**auth-service** (1.1~1.4)

```
auth-service/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py        # JWT 발급/검증, 비밀번호 해싱
│   │   └── exceptions.py
│   ├── db/
│   ├── models/
│   │   └── user.py
│   ├── schemas/
│   │   └── user.py            # UserCreate, UserResponse, LoginRequest, TokenResponse
│   ├── routers/
│   │   └── auth.py            # signup, login, logout, refresh
│   ├── services/
│   │   └── auth_service.py
│   ├── repositories/
│   │   └── user_repository.py
│   └── clients/
├── tests/
├── .env
├── Dockerfile
└── requirements.txt
```

**calendar-service** (2.1~2.4)

```
calendar-service/
├── app/
│   ├── main.py
│   ├── core/
│   ├── db/
│   ├── models/
│   │   └── calendar_event.py
│   ├── schemas/
│   │   └── calendar_event.py  # EventCreate, EventUpdate, EventResponse
│   ├── routers/
│   │   └── calendar.py        # 일정 등록/조회/수정/삭제
│   ├── services/
│   │   └── calendar_service.py
│   ├── repositories/
│   │   └── calendar_repository.py
│   └── clients/
│       └── ai_client.py       # AI 레포의 /ai/llm/feedback/schedule 호출
├── tests/
├── .env
├── Dockerfile
└── requirements.txt
```

**session-service** (3.1~3.6)

```
session-service/
├── app/
│   ├── main.py
│   ├── core/
│   ├── db/
│   ├── models/
│   │   └── session.py
│   ├── schemas/
│   │   └── session.py         # SessionCreate, SessionSummaryResponse
│   ├── routers/
│   │   └── sessions.py        # 시작/정지/재개/종료/상세/목록
│   ├── services/
│   │   └── session_service.py # 집계 로직 (실제 공부 시간 계산 등)
│   ├── repositories/
│   │   └── session_repository.py
│   └── clients/
│       └── ai_client.py       # AI 레포의 /ai/cv/*, /ai/llm/feedback/session 호출
├── tests/
├── .env
├── Dockerfile
└── requirements.txt
```

**execution-service** (6.1)

```
execution-service/
├── app/
│   ├── main.py
│   ├── core/
│   ├── schemas/
│   │   └── execution.py       # ExecutionResponse
│   ├── routers/
│   │   └── executions.py
│   ├── services/
│   │   └── execution_service.py  # 실행률 = 완료 ÷ 계획 × 100
│   └── clients/
│       ├── calendar_client.py # calendar-service 조회
│       └── session_client.py  # session-service 조회
├── tests/
├── .env
├── Dockerfile
└── requirements.txt
```

DB 없이 다른 서비스 데이터를 조합해서 계산하므로 `db/`, `models/`, `repositories/`를 생략함

**dashboard-service** (7.1~7.3)

```
dashboard-service/
├── app/
│   ├── main.py
│   ├── core/
│   ├── schemas/
│   │   └── dashboard.py       # ExecutionRateResponse, ActivityStatsResponse, PatternResponse
│   ├── routers/
│   │   └── dashboard.py
│   ├── services/
│   │   └── dashboard_service.py
│   └── clients/
│       ├── session_client.py
│       ├── execution_client.py
│       └── ai_client.py       # CV 통계(/ai/cv/.../summary) 조회
├── tests/
├── .env
├── Dockerfile
└── requirements.txt
```

**block-service** (8.1~8.3)

```
block-service/
├── app/
│   ├── main.py
│   ├── core/
│   ├── db/
│   ├── models/
│   │   └── block_rule.py
│   ├── schemas/
│   │   └── block_rule.py      # BlockRuleCreate, BlockRuleResponse
│   ├── routers/
│   │   └── block_rules.py
│   ├── services/
│   │   └── block_service.py
│   └── repositories/
│       └── block_rule_repository.py
├── tests/
├── .env
├── Dockerfile
└── requirements.txt
```

**room-service** (8.4~8.7, 화상/채팅 WebSocket 포함)

```
room-service/
├── app/
│   ├── main.py
│   ├── core/
│   ├── db/
│   ├── models/
│   │   ├── room.py
│   │   └── message.py
│   ├── schemas/
│   │   └── room.py            # RoomCreate, RoomResponse, MessageResponse
│   ├── routers/
│   │   ├── rooms.py           # 룸 생성/목록/참가/채팅 내역 조회
│   │   └── websocket.py       # chat:send, chat:receive, room:user_joined/left
│   ├── services/
│   │   └── room_service.py
│   ├── repositories/
│   │   └── room_repository.py
│   └── clients/
│       └── video_client.py    # Daily.co 등 화상 API 토큰 발급 요청
├── tests/
├── .env
├── Dockerfile
└── requirements.txt
```

### 2.4 백엔드 서비스 공통 계층 구조 (요약 템플릿)

```
{service-name}/
├── app/
│   ├── main.py               # FastAPI 앱 생성, 라우터 등록, 예외 핸들러 등록
│   ├── core/
│   │   ├── config.py          # 환경변수, 설정값
│   │   ├── security.py        # JWT 검증
│   │   └── exceptions.py      # 커스텀 예외 클래스
│   ├── db/
│   │   ├── session.py         # engine, SessionLocal, get_db
│   │   └── base.py            # Base 모델 선언
│   ├── models/                # SQLAlchemy ORM 모델
│   ├── schemas/               # Pydantic 스키마 (요청/응답)
│   ├── routers/               # API 엔드포인트
│   ├── services/              # 비즈니스 로직
│   ├── repositories/          # 자기 DB 접근 쿼리
│   └── clients/               # 다른 서비스/레포 호출 코드
├── tests/
├── .env
├── Dockerfile
└── requirements.txt
```

DB가 없는 서비스(Gateway, Execution)는 `db/`, `models/`, `repositories/`를 생략함

### 2.5 AI 레포 (무상태 LLM 생성 전용, MSA 미적용)

```
ai-repo/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py               # DB 없음. llm_provider(ollama|anthropic) 등 LLM 설정만
│   │   ├── security.py
│   │   └── exceptions.py
│   ├── schemas/
│   │   └── llm_feedback.py        # GenerateRequest, GenerateResponse, 유형별 content 검증 스키마
│   ├── routers/
│   │   └── llm.py                 # POST /llm/generate 하나 (백엔드 전용 내부 API)
│   ├── services/
│   │   └── llm_service.py         # 그래프 호출만, 저장 없음
│   └── agents/                    # LangGraph 생성 그래프, 프롬프트, LLM 팩토리
├── tests/
├── .env
├── Dockerfile
└── requirements.txt
```

AI 레포는 자체 DB 없이 LLM content 생성 기능만 제공함. CV 이벤트의 저장·집계와 LLM 피드백의 저장·조회·컨텍스트 수집(캘린더/세션/실행률/CV통계)은 전부 백엔드가 담당하고, AI 레포는 백엔드가 모아 보낸 컨텍스트로 content를 만들어 반환하기만 함 (`db/`, `models/`, `repositories/`, `clients/` 불필요). 상세 계약: 루트 BACKEND.md.

### 2.6 계층 역할 (두 레포 공통)

| 계층 | 역할 |
|---|---|
| routers | 요청/응답 처리만 담당, 비즈니스 로직 작성 금지 |
| services | 비즈니스 로직 (실행률 계산, 세션 집계, 프롬프트 구성 등) |
| repositories | 자기 DB 접근 쿼리만 담당 |
| clients | 다른 서비스/레포에 보내는 HTTP 요청 코드. 서비스 로직에서 직접 httpx를 호출하지 않고 반드시 이 계층을 거침 |

---

## 3. 네이밍 규칙

| 대상 | 규칙 | 예시 |
|---|---|---|
| 레포명 | kebab-case | backend-repo, ai-repo |
| 서비스 폴더명 | kebab-case, -service 접미사 | auth-service, calendar-service |
| 파일명 | snake_case | calendar_event.py |
| 클래스명 | PascalCase | CalendarEvent, UserCreate |
| 함수/변수명 | snake_case | get_today_events, session_id |
| 상수 | UPPER_SNAKE_CASE | MAX_SESSION_DURATION |
| 도커 컨테이너명 | docker-compose 서비스명과 동일 | auth-service, auth-db |
| 환경변수 파일 | {service-name}/.env | auth-service/.env |
| 라우터 prefix | 소문자 복수형 | /calendar/events, /sessions |

### Pydantic 스키마 접미사 규칙

```python
class UserCreate(BaseModel):      # 생성 요청
    email: str
    password: str

class UserUpdate(BaseModel):      # 수정 요청, 모든 필드 Optional
    nickname: str | None = None

class UserResponse(BaseModel):    # 응답
    user_id: int
    email: str
    nickname: str

    class Config:
        from_attributes = True
```

---

## 4. 공통 응답 형식 (두 레포 동일 적용)

모든 서비스가 아래와 동일한 응답 구조를 사용함. Gateway와 프론트엔드에서 어떤 서비스의 응답이든 같은 방식으로 처리할 수 있게 하기 위함.

```python
# app/schemas/common.py
from typing import Generic, TypeVar
from pydantic import BaseModel

T = TypeVar("T")

class SuccessResponse(BaseModel, Generic[T]):
    success: bool = True
    data: T

class ErrorDetail(BaseModel):
    code: str
    message: str

class ErrorResponse(BaseModel):
    success: bool = False
    error: ErrorDetail
```

```python
@router.get("/{session_id}", response_model=SuccessResponse[SessionDetailResponse])
def get_session(session_id: int):
    ...
```

응답 JSON 형태:

```json
// 성공
{ "success": true, "data": { ... } }

// 실패
{ "success": false, "error": { "code": "ERROR_CODE", "message": "오류 설명" } }
```

---

## 5. 예외 처리 규칙 (두 레포 동일 적용)

### 5.1 커스텀 예외 클래스

```python
# app/core/exceptions.py
class JolGsmException(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code

# 사용 예시
class SessionAlreadyInProgress(JolGsmException):
    def __init__(self):
        super().__init__(
            code="SESSION_ALREADY_IN_PROGRESS",
            message="이미 진행 중인 세션이 있습니다.",
            status_code=409
        )
```

### 5.2 전역 예외 핸들러

```python
# app/main.py
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.core.exceptions import JolGsmException

app = FastAPI()

@app.exception_handler(JolGsmException)
def handle_jolgsm_exception(request: Request, exc: JolGsmException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {"code": exc.code, "message": exc.message}
        }
    )
```

서비스 계층에서 예외를 던지고, 라우터에서는 try/except를 쓰지 않음. 전역 핸들러가 일괄 처리함.

### 5.3 에러 코드 네이밍

`{영역약어}_{내용}` 형식으로 레포와 서비스 간 코드 충돌 방지

| 소속 레포 | 서비스/영역 | 예시 코드 |
|---|---|---|
| 백엔드 레포 | Auth | AUTH_EMAIL_DUPLICATED, AUTH_INVALID_CREDENTIALS |
| 백엔드 레포 | Calendar | CALENDAR_EVENT_NOT_FOUND |
| 백엔드 레포 | Session | SESSION_ALREADY_IN_PROGRESS, SESSION_NOT_FOUND |
| AI 레포 | CV (라우터 영역) | CV_INVALID_EVENT_TYPE |
| AI 레포 | LLM (라우터 영역) | LLM_GENERATION_FAILED |

AI 레포는 하나의 서비스이지만 에러 코드는 CV와 LLM 영역을 구분해서 어느 라우터에서 발생했는지 알 수 있게 함.

### 5.4 공통 상태 코드

| 코드 | 의미 |
|---|---|
| 200 | 조회/수정 성공 |
| 201 | 생성 성공 |
| 400 | 잘못된 요청 (필수값 누락, 형식 오류) |
| 401 | 인증 실패 (토큰 없음/만료) |
| 403 | 권한 없음 (타인의 리소스 접근) |
| 404 | 리소스 없음 |
| 409 | 충돌 (이메일 중복, 진행 중 세션 존재) |

---

## 6. 레포 간 공유 코드 관리

응답 형식(common.py), 예외 클래스(exceptions.py), 인증 검증(security.py)은 두 레포에서 내용이 동일해야 함. 레포가 분리되어 있어 파일 복사로 유지할 수 없으므로 아래 방식으로 관리함.

### 방식 A: 공유 패키지 배포 (권장)

```
jolgsm-common (별도 레포)
├── jolgsm_common/
│   ├── schemas.py       # SuccessResponse, ErrorResponse
│   ├── exceptions.py    # JolGsmException
│   └── security.py      # get_current_user
└── setup.py
```

각 레포의 requirements.txt에 버전 태그를 명시해서 추가함.

```
jolgsm-common @ git+https://github.com/{organization}/jolgsm-common.git@v1.0.0
```

버전 태그를 고정하면 한쪽 레포가 새 버전을 먼저 반영해도 다른 쪽은 태그를 올리기 전까지 이전 버전을 유지하므로, 한쪽 변경이 다른 쪽을 즉시 깨뜨리지 않음.

### 방식 B: 패키지화 전 임시 방식

아래 세 파일의 내용을 두 레포에 동일하게 작성하고, 수정 시 양쪽 반영 여부를 체크리스트로 확인함.

- app/schemas/common.py
- app/core/exceptions.py
- app/core/security.py

프로젝트 초기에는 방식 B로 시작하고, 안정화되면 방식 A로 전환함.

---

## 7. 레포 간 API 통신 규칙

### 7.1 API 명세서를 계약 문서로 취급

레포가 분리되어 있어 상대 코드를 직접 확인할 수 없으므로 API 명세서가 두 레포 사이의 실제 계약임. API 요청/응답 형식을 변경하면 명세서 갱신을 먼저 완료한 뒤 코드를 수정함.

### 7.2 OpenAPI 자동 문서 활용

FastAPI가 기본 제공하는 /docs, /openapi.json을 상대 레포 개발 시 참고 자료로 사용함. 예: 백엔드 레포에서 AI 레포 API를 호출하는 코드를 작성할 때 AI 레포 실행 후 openapi.json으로 확인 (포트는 서비스마다 다르므로 각 레포의 실행 안내(README) 기준으로 확인).

### 7.3 하위 호환 유지 원칙

- 필드 추가는 자유롭게 진행
- 필드 삭제나 타입 변경은 URL 버전을 분리함 (/v1/feedback/session → /v2/feedback/session)
- 배포 시점이 어긋나도 기존 호출이 깨지지 않도록 함

### 7.4 클라이언트 코드 규칙

다른 서비스/레포를 호출하는 코드는 반드시 app/clients/ 폴더에만 작성함.

```python
# backend-repo/{feedback 담당 서비스}/app/clients/ai_client.py
import httpx
from app.core.config import settings

async def request_generate(feedback_type: str, context: dict, access_token: str) -> dict:
    """AI 레포의 무상태 생성 API 호출 (상세: 루트 BACKEND.md)."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            f"{settings.ai_server_url}/llm/generate",
            json={"feedback_type": feedback_type, "context": context},
            headers={"Authorization": f"Bearer {access_token}"},
        )
        response.raise_for_status()
        return response.json()["data"]["content"]
```

- 파일명: {호출대상}_client.py (예: ai_client.py, calendar_client.py)
- 함수명: 호출하는 API 기능을 그대로 반영 (request_generate, get_today_events)
- 타임아웃 명시 필수: 일반 호출 10초, LLM 호출 30초
- 상대 서비스 URL은 하드코딩하지 않고 config.py의 환경변수로 관리 (예시 포트를 그대로 베끼지 말 것 — 각 레포의 실제 실행 포트는 해당 레포 README 기준)
- AI 레포는 LLM 생성 기능만 가진 무상태 서비스이므로 백엔드 쪽에서는 ai_server_url 하나만 관리하고 `POST /llm/generate` 하나만 호출함. CV 이벤트(/ai/cv/*)는 AI 레포를 거치지 않고 백엔드가 자체 DB에 직접 저장·집계함

---

## 8. 환경변수 관리 규칙

```python
# app/core/config.py (백엔드 레포, feedback 담당 서비스)
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str | None = None
    jwt_secret_key: str
    ai_server_url: str | None = None   # AI 레포(무상태 생성 서버) 주소
    rabbitmq_url: str | None = None

    class Config:
        env_file = ".env"

settings = Settings()
```

```python
# app/core/config.py (AI 레포 — DB 없음, LLM 설정만)
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    jwt_secret_key: str
    llm_provider: str = "ollama"       # ollama | anthropic
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "exaone3.5:7.8b"
    anthropic_api_key: str | None = None

    class Config:
        env_file = ".env"

settings = Settings()
```

- .env 파일은 서비스별로 관리하고 각 레포의 .gitignore에 등록함
- JWT_SECRET_KEY는 두 레포가 동일한 값을 공유함 (자체 토큰 검증용). 이 값은 코드에 넣지 않고 배포 환경의 시크릿 관리 도구 또는 별도 전달 경로로 관리함
- AI 레포는 자체 DB가 없으므로 database_url이 없음. LLM 제공자 설정(ollama/anthropic)만 가짐
- 백엔드 레포는 AI 레포 주소를 ai_server_url 하나로만 가짐 (포트는 배포 시 실제 값으로 주입 — 예시 포트를 하드코딩하지 말 것)

---

## 9. 인증 처리 규칙 (두 레포 동일 적용)

각 서비스가 Auth 서비스에 매번 검증을 요청하지 않고 JWT를 자체 검증함. Auth 서비스는 로그인 시 user_id가 포함된 JWT를 발급하고, 나머지 모든 서비스는 공유된 JWT_SECRET_KEY로 서명만 검증함.

```python
# app/core/security.py
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from app.core.config import settings

bearer_scheme = HTTPBearer()

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> int:
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"])
        return payload["user_id"]
    except JWTError:
        raise HTTPException(status_code=401, detail="유효하지 않은 토큰입니다.")
```

---

## 10. 라우터 작성 규칙

```python
# routers/sessions.py
from fastapi import APIRouter, Depends
from app.schemas.session import SessionCreate, SessionResponse
from app.schemas.common import SuccessResponse
from app.services.session_service import SessionService
from app.core.security import get_current_user

router = APIRouter(prefix="/sessions", tags=["Sessions"])

@router.post("", response_model=SuccessResponse[SessionResponse], status_code=201)
def start_session(
    payload: SessionCreate,
    user_id: int = Depends(get_current_user),
    service: SessionService = Depends()
):
    result = service.start_session(user_id=user_id, payload=payload)
    return SuccessResponse(data=result)
```

- response_model과 status_code를 항상 명시 (생성 201, 조회/수정 200)
- 인증이 필요한 엔드포인트는 Depends(get_current_user)로 통일
- 라우터에는 비즈니스 로직을 쓰지 않고 서비스 호출과 응답 반환만 작성

---

## 11. DB 접근 규칙

```python
# db/session.py
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- DB 세션은 Depends(get_db)로 주입
- 각 서비스는 자기 DB에만 접근함. 다른 서비스의 데이터가 필요하면 그 서비스의 API를 호출해서 받음 (DB 직접 접근 금지)
- AI 레포 내부에서는 CV와 LLM이 같은 DB(ai_db)를 공유함 (단일 서비스이므로 허용)

---

## 12. 시간/날짜 처리 규칙

- 서버 내부 저장은 항상 UTC 기준. API 응답 시점에 클라이언트가 타임존 변환
- API 요청/응답의 시간 형식은 ISO 8601로 통일 (예: 2026-07-07T09:30:00+09:00)

```python
from datetime import datetime, timezone

now_utc = datetime.now(timezone.utc)
```

---

## 13. 비동기/동기 처리 기준

| 상황 | 처리 방식 |
|---|---|
| 자기 서비스 DB 조회/수정만 하는 경우 | 동기(def) |
| 다른 서비스/레포의 API를 호출하는 경우 | 비동기(async def) + httpx.AsyncClient |
| 즉시 응답이 필요 없는 무거운 작업 (LLM 피드백 생성) | 메시지 큐 발행 후 비동기 처리 |

---

## 14. 메시지 큐 이벤트 규칙

이벤트 스키마도 API 명세서와 같은 수준으로 문서화함.

**이벤트명 규칙**: {도메인}.{동작} (과거형)

| 이벤트명 | 발행 | 구독 |
|---|---|---|
| session.ended | 백엔드 레포 / Session 서비스 | AI 레포 (LLM 처리) |

```python
# backend-repo/session-service/app/services/session_service.py (발행 측)
import json
import pika
from app.core.config import settings

def publish_session_ended(session_summary: dict):
    connection = pika.BlockingConnection(pika.URLParameters(settings.rabbitmq_url))
    channel = connection.channel()
    channel.queue_declare(queue="session.ended")
    channel.basic_publish(
        exchange="",
        routing_key="session.ended",
        body=json.dumps(session_summary)
    )
    connection.close()
```

- payload에는 최소한 user_id, 처리에 필요한 도메인 데이터, event_timestamp를 포함함
- payload 구조 변경 시 필드 추가만 허용하고, 삭제나 타입 변경은 이벤트명에 버전을 붙임 (session.ended.v2)

---

## 15. 커밋 / 브랜치 컨벤션

| 항목 | 규칙 | 예시 |
|---|---|---|
| 브랜치명 | {서비스명}/feature/기능명 | session-service/feature/pause-api |
| 커밋 메시지 | {서비스명}: feat/fix/docs 설명 | session-service: feat 세션 정지 API 추가 |
| PR 단위 | 서비스 하나 + 기능 ID 단위 | SES-02 단위로 PR 하나 |

- AI 레포는 서비스가 하나이므로 브랜치명에 영역을 씀: cv/feature/drowsy-detection, llm/feature/daily-feedback
- 레포가 분리되어 있으므로 PR도 각 레포에서 독립적으로 생성, 리뷰, 머지함
- 한쪽 레포의 API 변경이 다른 레포 대응을 필요로 하면 PR 설명에 상대 레포에서 필요한 작업을 명시함

---

## 16. 테스트 규칙

```python
# tests/test_sessions.py
def test_start_session_success():
    ...

def test_start_session_conflict_when_already_in_progress():
    ...
```

- 테스트 함수명: test_행위_결과 형식
- 각 기능 ID(SES-01, SES-02 등)마다 성공 케이스 1개, 실패 케이스 1개 이상 작성
- clients/ 폴더의 상대 서비스/레포 호출 코드는 실제 호출 대신 mock 처리함. 테스트가 상대 서비스 실행 여부에 의존하지 않게 하기 위함

---

## 17. 배포 및 버전 관리 규칙

- 각 레포는 독립적인 CI/CD 파이프라인을 가지며 서로의 파이프라인을 트리거하지 않음
- 백엔드 레포 안의 각 서비스는 독립 컨테이너로 배포함. 서비스 하나만 수정해도 그 컨테이너만 재배포 가능해야 함
- 공유 패키지(jolgsm-common) 버전업 시 반영 순서: 공유 패키지 배포 → AI 레포 반영 → 백엔드 레포 반영
- 하위 호환이 깨지는 API 배포는 두 레포의 배포 순서를 README 또는 배포 문서에 명시함

---

## 18. 역할별 담당 영역 (참고용)

아래는 이 컨벤션의 각 섹션을 실제로 누가 적용/유지하는지 참고하기 위한 매핑임. 업무 목록 전체를 나열한 것이 아니라, 컨벤션 항목과 역할을 연결하는 용도로만 사용함.

| 섹션 | 내용 | 주 담당 |
|---|---|---|
| 2.1, 2.2 | 백엔드 레포 구조, 서비스별 폴더 | 백엔드 개발자 |
| 2.3 | AI 레포 구조 (CV/LLM 라우터 구분) | AI 개발자 |
| 3~5 | 네이밍, 응답 형식, 예외 처리 | 백엔드 개발자 + AI 개발자 (두 레포 동일 규칙 적용) |
| 6 | 레포 간 공유 코드 관리 | 백엔드 개발자 + AI 개발자 협의, 배포 방식은 데브옵스 |
| 7 | 레포 간 API 통신 규칙 | 백엔드 개발자 + AI 개발자 협의 |
| 8 | 환경변수 관리 | 백엔드 개발자 + AI 개발자 작성, 실제 값 주입은 데브옵스 |
| 9 | 인증 처리 (JWT) | 백엔드 개발자 (Auth 서비스) 구현, 나머지 서비스는 검증 로직만 공유 |
| 10, 11 | 라우터 작성, DB 접근 | 각 서비스를 개발하는 쪽 (백엔드 서비스는 백엔드 개발자, AI 서비스는 AI 개발자) |
| 12, 13 | 시간 처리, 동기/비동기 기준 | 백엔드 개발자 + AI 개발자 공통 적용 |
| 14 | 메시지 큐 이벤트 | 발행측 백엔드 개발자, 구독측 AI 개발자 |
| 15 | 커밋/브랜치 컨벤션 | 백엔드 개발자 + AI 개발자 공통 적용 |
| 16 | 테스트 규칙 | 각자 자기 레포/서비스 코드에 대해 백엔드 개발자와 AI 개발자가 각각 작성. 특정 역할 전담이 아님 |
| 17 | 배포 및 버전 관리 | 데브옵스 (파이프라인 구성), 배포 순서 결정은 개발자와 협의 |

세부 업무 단위(예: 서버 환경 구축, 모니터링, DB 프로비저닝 등)는 이 컨벤션 문서의 범위가 아니며, 별도 역할 분담 문서에서 다룸.