# AI 서비스 연동 가이드

AI 서비스는 두 가지 기능으로 구성됩니다.

- **CV (Computer Vision)**: 졸음·딴짓 이벤트를 기록하고 집계합니다. 프론트엔드가 직접 감지 후 서버에 전송합니다.
- **LLM**: 일정·세션·하루 단위 피드백을 Claude AI로 생성합니다.

모든 요청에 `Authorization: Bearer {access_token}` 헤더가 필요합니다.

---

## 1. CV — 졸음·딴짓 이벤트

### 언제 호출하나

세션 진행 중, 프론트엔드(웹캠 AI 모델)가 졸음 또는 딴짓을 감지할 때마다 호출합니다.

```
세션 시작 → [웹캠 분석] → 이벤트 감지 → POST /ai/cv/sessions/{session_id}/events
                                        → 이벤트 종료 시점에 end_time 함께 전송
```

### POST /ai/cv/sessions/{session_id}/events

이벤트 1건을 기록합니다. 이벤트가 끝난 뒤(end_time 확정 후) 호출하세요.

**Request**
```json
{
  "event_type": "drowsy",
  "start_time": "2026-07-09T14:10:00+09:00",
  "end_time": "2026-07-09T14:10:15+09:00"
}
```

| 필드 | 설명 |
|---|---|
| `event_type` | `"drowsy"` (졸음) 또는 `"distraction"` (딴짓) |
| `start_time` | 이벤트 시작 시각 (ISO 8601) |
| `end_time` | 이벤트 종료 시각 (ISO 8601, start_time보다 이후여야 함) |

**Response (201)**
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

### GET /ai/cv/sessions/{session_id}/summary

특정 세션의 CV 통계를 조회합니다. 세션 피드백 조회 전에 미리 볼 때 사용합니다.

**Response (200)**
```json
{
  "success": true,
  "data": {
    "drowsy_count": 3,
    "total_drowsy_seconds": 45,
    "distraction_count": 7,
    "total_distraction_seconds": 120
  }
}
```

### GET /ai/cv/users/{user_id}/summary

특정 사용자의 전체 세션에 걸친 CV 누적 통계를 조회합니다. 프로필 화면이나 대시보드에서 집중도 이력을 표시할 때 사용합니다.

**Response (200)**
```json
{
  "success": true,
  "data": {
    "drowsy_count": 12,
    "total_drowsy_seconds": 180,
    "distraction_count": 34,
    "total_distraction_seconds": 510
  }
}
```

---

## 2. LLM — AI 피드백

### 2.1 일정 사전 피드백

#### POST /ai/llm/feedback/schedule

오늘 캘린더 일정을 분석해 학습 계획 피드백을 생성합니다.  
공부 시작 전, 오늘 일정을 확인하는 화면에서 호출하세요.

**Request**
```json
{
  "date": "2026-07-09"
}
```

**Response (200)**
```json
{
  "success": true,
  "data": {
    "feedback_id": 1,
    "status": "completed",
    "content": {
      "summary": "오늘은 수학과 영어 2개 일정이 있습니다.",
      "suggestions": [
        "오후 일정이 몰려 있으니 오전에 집중 공부를 시작하세요.",
        "각 과목 사이에 10분 휴식을 넣어보세요."
      ]
    }
  }
}
```

### 2.2 세션 피드백 조회

#### GET /ai/llm/feedback/session/{session_id}

세션이 종료된 후 해당 세션의 AI 피드백을 가져옵니다.  
이미 생성된 피드백이 있으면 즉시 반환하고, 없으면 Claude가 새로 생성합니다.

> 세션 종료(`POST /sessions/{id}/end`) 직후 호출하면 됩니다.

**Response (200)**
```json
{
  "success": true,
  "data": {
    "feedback_id": 5,
    "status": "completed",
    "content": {
      "summary": "총 1시간 30분을 공부했습니다.",
      "analysis": "졸음 이벤트가 3회 발생해 집중도가 다소 낮았습니다.",
      "advice": "다음 세션엔 50분 공부 후 10분 휴식 패턴을 시도해보세요."
    }
  }
}
```

### 2.3 하루 종합 피드백

#### POST /ai/llm/feedback/daily

하루가 끝난 후 전체 학습 데이터를 종합 분석합니다.

**Request**
```json
{
  "date": "2026-07-09"
}
```

**Response (200)**
```json
{
  "success": true,
  "data": {
    "feedback_id": 12,
    "status": "completed",
    "content": {
      "execution_summary": "오늘 계획 5개 중 4개를 완료해 실행률 80%를 달성했습니다.",
      "pattern_analysis": "오전에 집중도가 높았고, 오후 3시 이후 딴짓이 잦았습니다.",
      "tomorrow_suggestion": "오후 집중력 저하를 막기 위해 오후 3시에 짧은 산책을 권장합니다."
    }
  }
}
```

### 2.4 피드백 히스토리

#### GET /ai/llm/feedback

과거에 생성된 피드백 목록을 페이지네이션으로 조회합니다.

**Query Parameters**

| 파라미터 | 필수 | 설명 |
|---|---|---|
| `type` | 선택 | `schedule` / `session` / `daily` — 미지정 시 전체 |
| `page` | 선택 | 페이지 번호 (기본값: 1) |
| `size` | 선택 | 페이지당 항목 수 (기본값: 10, 최대: 100) |

**예시**
```
GET /ai/llm/feedback?type=session&page=1&size=10
```

**Response (200)**
```json
{
  "success": true,
  "data": {
    "feedbacks": [
      {
        "feedback_id": 5,
        "feedback_type": "session",
        "status": "completed",
        "content": { "summary": "...", "analysis": "...", "advice": "..." },
        "created_at": "2026-07-09T18:30:00+09:00"
      }
    ],
    "page": 1,
    "size": 10,
    "total": 1
  }
}
```

---

## 3. 권장 호출 타이밍

```
[아침 - 일정 확인 화면]
  └─ POST /ai/llm/feedback/schedule   ← 오늘 일정 피드백 받기

[세션 진행 중]
  └─ 졸음/딴짓 감지 시마다
       POST /ai/cv/sessions/{id}/events

[세션 종료 직후]
  └─ GET /ai/llm/feedback/session/{id} ← 세션 피드백

[하루 마무리]
  └─ POST /ai/llm/feedback/daily       ← 종합 피드백
```

---

## 4. 에러 코드

| 코드 | HTTP | 상황 |
|---|---|---|
| `AUTH_TOKEN_INVALID` | 401 | 토큰 만료 또는 유효하지 않음 |
| `AI_NOT_CONFIGURED` | 503 | 서버에 ANTHROPIC_API_KEY 미설정 (운영팀 문의) |
| `AI_SERVICE_UNAVAILABLE` | 503 | Claude API 호출 실패 (일시적 오류, 재시도 가능) |

`AI_SERVICE_UNAVAILABLE` 발생 시 프론트에서 "잠시 후 다시 시도하세요" 메시지를 표시하고 재시도하세요.
