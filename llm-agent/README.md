# LLM Agent — JolGSM Feedback Microservice

FastAPI 기반 LLM 피드백 서버. Ollama를 백엔드로 사용하여 학습 계획, 세션, 일일 피드백을 생성합니다.

## 빌드 및 실행

### 환경 설정
```bash
cp .env.example .env
# .env에서 다음을 수정하세요:
# - OLLAMA_BASE_URL: Ollama 서버 주소 (기본값: http://localhost:11434)
# - OLLAMA_MODEL: 사용할 모델 (기본값: exaone3.5:7.8b)
# - JWT_SECRET_KEY: 백엔드와 동일한 JWT 시크릿
```

### 의존성 설치
```bash
uv sync
```

### Ollama 모델 확인
```bash
# Ollama 서버 실행 중이어야 함
ollama pull exaone3.5:7.8b
ollama serve
```

### 서버 실행
```bash
uv run uvicorn llm_agent.main:app --port 8011
```

## API 엔드포인트

### GET /health
헬스체크 엔드포인트.
```bash
curl http://localhost:8011/health
```

### POST /llm/generate
피드백 생성 엔드포인트. JWT 토큰 필수.

**Request:**
```json
{
  "feedback_type": "schedule|session|daily",
  "context": {}
}
```

**Context 예시:**
- `schedule`: `{"calendar_events": [...]}`
- `session`: `{"session": {...}, "cv_summary": {...}}`
- `daily`: `{"sessions": [...], "execution": {...}}`

**Response:**
```json
{
  "success": true,
  "data": {
    "content": {
      "summary": "...",
      "suggestions": ["..."],
      ...
    }
  }
}
```

**에러 코드:**
- `AUTH_TOKEN_INVALID` (401): JWT 토큰 검증 실패
- `AI_NOT_CONFIGURED` (503): Ollama 설정 없음
- `AI_SERVICE_UNAVAILABLE` (503): Ollama 연결 실패

## JWT 토큰 생성 (테스트용)

```python
from jose import jwt
from datetime import datetime, timedelta

secret = "your-secret-key"
algorithm = "HS256"

payload = {
    "sub": "test-user",
    "exp": datetime.utcnow() + timedelta(hours=1),
}
token = jwt.encode(payload, secret, algorithm=algorithm)
print(token)
```

그 후:
```bash
curl -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"feedback_type":"schedule","context":{"calendar_events":[]}}' \
  http://localhost:8011/llm/generate
```

## 아키텍처

- **config.py**: 환경변수 로딩 (pydantic-settings)
- **schemas.py**: Request/Response 모델
- **auth.py**: JWT Bearer 검증
- **ollama_client.py**: Ollama API 호출 (AsyncClient)
- **prompt_builder.py**: 피드백 유형별 프롬프트 생성
- **response_parser.py**: JSON 응답 파싱 (여러 전략)
- **routers/generate.py**: POST /llm/generate 라우터
- **main.py**: FastAPI 앱, 예외 핸들러 등록

## 주의사항

- Ollama 서버가 실행 중이어야 하며, 지정된 모델이 다운로드되어야 함
- JWT_SECRET_KEY는 백엔드 서버와 반드시 동일해야 함
- 응답 파싱이 실패하면 `{"raw_text": "..."}` 형태의 폴백 응답을 반환
