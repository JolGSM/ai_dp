# llm-agent

JolGsm AI 서버 (무상태 LLM 생성 전용). LangChain + LangGraph + Ollama(exaone3.5:7.8b) 기반,
환경변수로 Claude API 전환 가능.

**아키텍처**: 프론트의 `/ai/llm/*` 요청은 백엔드가 받고, 백엔드가 컨텍스트(일정/세션/실행률/CV통계)를
수집해 이 서버의 내부 API `POST /llm/generate`를 호출한다. 이 서버는 DB 없이 content 생성만 담당하고,
저장·조회는 전부 백엔드 DB에서 이뤄진다. (상세: 루트 BACKEND.md)

## 실행 (llm-agent/ 에서)

```bash
uv sync                              # 의존성 설치
cp .env.example .env                 # 값 채우기 (JWT_SECRET_KEY 등)
ollama pull exaone3.5:7.8b           # 최초 1회

uv run uvicorn app.main:app --port 8011   # 서버 기동 → http://localhost:8011/docs
uv run pytest                              # 테스트
```

## 로컬 API 호출 테스트

```bash
TOKEN=$(uv run python scripts/make_test_token.py)
curl -X POST http://localhost:8011/llm/generate \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"feedback_type": "schedule", "context": {"calendar_events": [{"title": "수학 공부", "start_at": "2026-07-10T09:00:00", "end_at": "2026-07-10T11:00:00"}]}}'
```

## 구조

- `app/routers/llm.py` — `POST /llm/generate` (백엔드 전용 내부 API, 유일한 엔드포인트)
- `app/agents/` — LangGraph 생성 그래프 (generate → 스키마 검증, 실패 시 재시도 ≤2)
- `app/schemas/llm_feedback.py` — 요청/응답 + 피드백 유형별 content 검증 스키마
- 응답 형식·예외 처리·JWT 검증은 code-conventions.md 공통 규칙 준수

## 에러 코드

| 코드 | HTTP | 상황 |
|---|---|---|
| AUTH_TOKEN_INVALID | 401 | 토큰 없음/만료/유효하지 않음 |
| VALIDATION_ERROR | 400 | 요청 필수값 누락, 형식 오류 |
| AI_NOT_CONFIGURED | 503 | LLM 제공자 설정 오류 (예: anthropic 선택 + 키 없음) |
| AI_SERVICE_UNAVAILABLE | 503 | LLM 호출 실패 또는 재시도 후에도 유효한 출력 생성 실패 |
