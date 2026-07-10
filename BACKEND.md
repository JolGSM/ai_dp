# 백엔드 → AI 서버 연동 가이드

백엔드 개발자용 문서입니다. AI 서버는 **무상태(DB 없음) 생성 전용**이라, 피드백에 필요한 데이터는 전부 백엔드가 수집해서 요청에 담아 보내야 합니다. 저장(feedback_id 발급)·조회·히스토리는 백엔드 담당입니다.

```
프론트 ──▶ 백엔드 (/ai/llm/* 서빙, 자기 DB에 저장)
              │ 1. 컨텍스트 수집 (자기 서비스들 조회)
              │ 2. AI 서버 호출 ──▶ POST {ai_server_url}/llm/generate
              │ 3. 받은 content를 DB에 저장 후 프론트에 응답
```

---

## 1. 호출 방법

`POST {ai_server_url}/llm/generate`

| 항목 | 값 |
|---|---|
| 인증 | `Authorization: Bearer {access_token}` — **사용자의 토큰을 그대로 전달** (AI 서버가 공유 JWT_SECRET_KEY로 자체 검증) |
| 타임아웃 | **30초** (LLM 호출 규칙, code-conventions 7.4) |
| ai_server_url | 백엔드 config의 환경변수로 관리 (예: `http://llm-server:8011`) |

**Request Body**
```json
{
  "feedback_type": "schedule | session | daily",
  "context": { ... }
}
```

**Response** `200`
```json
{ "success": true, "data": { "content": { ... } } }
```

`content`는 feedback_type별로 API.md 5.1~5.3의 content 형식과 동일합니다. 백엔드는 이 content를 저장하고 `feedback_id`, `status: "completed"`를 붙여 프론트에 응답하면 됩니다.

---

## 2. feedback_type별 보내야 하는 context

context의 각 값은 **백엔드 각 서비스 API 응답의 `data` 부분을 그대로** 넣으면 됩니다 (재가공 불필요).
일부 데이터가 없으면 해당 키를 빼고 보내도 됩니다 — AI 서버는 있는 데이터만으로 생성하고, 전부 비어 있으면 "데이터 부족"을 언급하는 일반 조언을 생성합니다.

### 2.1 schedule (일정 사전 피드백)

| context 키 | 출처 | 내용 |
|---|---|---|
| `calendar_events` | calendar-service `GET /calendar/events?date={date}` (API.md 2.2) | 해당 날짜의 일정 배열 |

```json
{
  "feedback_type": "schedule",
  "context": {
    "calendar_events": [
      {
        "event_id": 1,
        "title": "알고리즘 공부",
        "description": "백준 골드 5문제",
        "start_at": "2026-07-10T09:00:00",
        "end_at": "2026-07-10T11:00:00"
      }
    ]
  }
}
```

→ content: `{ "summary": "...", "suggestions": ["...", "..."] }`

### 2.2 session (세션 피드백)

| context 키 | 출처 | 내용 |
|---|---|---|
| `session` | session-service `GET /sessions/{id}` (API.md 3.5) | 세션 상세 (공부 시간 등) |
| `cv_summary` | CV 통계 `GET /ai/cv/sessions/{id}/summary` (API.md 4.2) | 졸음/딴짓 횟수·시간 |

```json
{
  "feedback_type": "session",
  "context": {
    "session": {
      "session_id": 10,
      "status": "ended",
      "started_at": "2026-07-10T09:00:00+00:00",
      "ended_at": "2026-07-10T11:00:00+00:00",
      "total_study_seconds": 7200
    },
    "cv_summary": {
      "drowsy_count": 3,
      "total_drowsy_seconds": 45,
      "distraction_count": 7,
      "total_distraction_seconds": 120
    }
  }
}
```

→ content: `{ "summary": "...", "analysis": "...", "advice": "..." }`

### 2.3 daily (하루 종합 피드백)

| context 키 | 출처 | 내용 |
|---|---|---|
| `sessions` | session-service `GET /sessions` (API.md 3.6) | 해당 날짜의 세션 목록 (백엔드에서 날짜 필터링 권장) |
| `execution` | execution-service `GET /executions?date={date}` (API.md 6.1) | 실행률 |

```json
{
  "feedback_type": "daily",
  "context": {
    "sessions": [
      { "session_id": 10, "status": "ended", "total_study_seconds": 7200, "started_at": "2026-07-10T09:00:00+00:00", "ended_at": "2026-07-10T11:00:00+00:00" }
    ],
    "execution": {
      "date": "2026-07-10",
      "planned_count": 4,
      "completed_count": 3,
      "execution_rate": 75.0
    }
  }
}
```

→ content: `{ "execution_summary": "...", "pattern_analysis": "...", "tomorrow_suggestion": "..." }`

---

## 3. 에러 처리

AI 서버의 에러도 공통 에러 형식(`{ "success": false, "error": { "code", "message" } }`)으로 옵니다.

| 코드 | HTTP | 상황 | 백엔드 권장 처리 |
|---|---|---|---|
| `AUTH_TOKEN_INVALID` | 401 | 토큰 없음/만료/서명 불일치 | 그대로 프론트에 401 전달. 양쪽 JWT_SECRET_KEY 일치 확인 |
| `VALIDATION_ERROR` | 400 | feedback_type 오타, body 형식 오류 | 백엔드 코드 버그 — 요청 형식 점검 |
| `AI_NOT_CONFIGURED` | 503 | AI 서버 LLM 제공자 설정 미비 | 프론트에 503 전달 (운영팀 문의 안내) |
| `AI_SERVICE_UNAVAILABLE` | 503 | LLM 호출 실패 / 유효한 출력 생성 실패 | 프론트에 503 전달 (재시도 가능 안내). 타임아웃(30초 초과)도 동일 취급 권장 |

- 저장하기 전에 실패하므로, 에러 시 DB에 피드백 레코드를 만들지 마세요.
- 세션 피드백 get-or-create(API.md 5.2): **AI 서버 호출 전에** 백엔드 DB에서 기존 피드백을 먼저 조회하고, 있으면 AI 서버를 호출하지 않고 즉시 반환하세요 (LLM 호출은 느리고 비쌉니다).

---

## 4. 체크리스트

- [ ] `ai_server_url` 환경변수 추가 (하드코딩 금지)
- [ ] AI 서버와 동일한 `JWT_SECRET_KEY` 공유
- [ ] 호출 코드는 `app/clients/ai_client.py`에만 작성, 타임아웃 30초 명시
- [ ] 피드백 저장 테이블: `user_id`, `feedback_type`, `session_id`(session형), `target_date`(schedule/daily형), `status`, `content`(JSON), `created_at`(UTC) — API.md 5.4 히스토리 응답을 만들 수 있는 구성
- [ ] 테스트에서는 AI 서버 호출을 mock 처리 (code-conventions 16)
