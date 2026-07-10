  # JolGsm API 명세서

  ## 공통 사항

  | 항목 | 내용 |
  |---|---|
  | Base URL | /api/v1 |
  | 데이터 형식 | JSON |
  | 인증 방식 | JWT Bearer Token (Authorization: Bearer {access_token}) |
  | 인증 예외 | OAuth URL 발급, OAuth 콜백은 토큰 불필요 |
  | 시간 형식 | ISO 8601 (예: 2026-07-07T09:30:00+09:00) |

  ## 공통 응답 형식

  ```json
  // 성공
  { "success": true, "data": { ... } }

  // 실패
  { "success": false, "error": { "code": "ERROR_CODE", "message": "오류 설명" } }
  ```

  ## 공통 상태 코드

  | 코드 | 의미 |
  |---|---|
  | 200 | 조회/수정 성공 |
  | 201 | 생성 성공 |
  | 400 | 잘못된 요청 (필수값 누락, 형식 오류) |
  | 401 | 인증 실패 (토큰 없음/만료) |
  | 403 | 권한 없음 (타인의 리소스 접근) |
  | 404 | 리소스 없음 |
  | 409 | 충돌 (진행 중 세션 존재 등) |
  | 502 | 외부 API 호출 실패 (NEIS 등 응답 오류) |
  | 503 | 내부 서비스 연결 실패 (하위 마이크로서비스 unavailable) |

  ---

  ## 1. 인증 (auth-service)

  ### 1.1 OAuth URL 발급
  `GET /auth/oauth/url`  
  인증 불필요

  **Response**
  ```json
  {
    "success": true,
    "data": {
      "url": "https://auth.datagsm.kr/oauth/authorize?client_id=...&code_challenge=...&code_challenge_method=S256&...",
      "code_verifier": "abc123..."
    }
  }
  ```
  > `code_verifier`는 클라이언트(sessionStorage 등)에 보관했다가 1.2에서 전달

  ---

  ### 1.2 OAuth 콜백
  `POST /auth/oauth/callback`  
  인증 불필요

  **Request**
  ```json
  {
    "code": "DataGSM에서 redirect로 받은 인가 코드",
    "code_verifier": "1.1에서 받은 code_verifier"
  }
  ```

  **Response**
  ```json
  {
    "success": true,
    "data": {
      "access_token": "eyJ...",
      "refresh_token": "eyJ...",
      "token_type": "bearer"
    }
  }
  ```

  **에러 코드**
  | 코드 | 상태 | 설명 |
  |---|---|---|
  | AUTH_OAUTH_FAILED | 401 | DataGSM 인증 실패 |
  | AUTH_NOT_GSM_STUDENT | 403 | GSM 재학생 아님 |

  ---

  ### 1.3 로그아웃
  `POST /auth/logout`  
  인증 필요

  **Response**
  ```json
  { "success": true, "data": {} }
  ```

  ---

  ### 1.4 토큰 재발급
  `POST /auth/refresh`

  **Request**
  ```json
  { "refresh_token": "eyJ..." }
  ```

  **Response**
  ```json
  {
    "success": true,
    "data": {
      "access_token": "eyJ...",
      "refresh_token": "eyJ...",
      "token_type": "bearer"
    }
  }
  ```

  ---

  ## 2. 캘린더 (calendar-service)

  ### 2.1 일정 등록
  `POST /calendar/events`  
  인증 필요

  **Request**
  ```json
  {
    "title": "알고리즘 공부",
    "description": "백준 골드 5문제",
    "start_at": "2026-07-08T09:00:00",
    "end_at": "2026-07-08T11:00:00"
  }
  ```
  > `description`은 선택 필드

  **Response** `201`
  ```json
  {
    "success": true,
    "data": {
      "event_id": 1,
      "user_id": 42,
      "title": "알고리즘 공부",
      "description": "백준 골드 5문제",
      "start_at": "2026-07-08T09:00:00",
      "end_at": "2026-07-08T11:00:00",
      "created_at": "2026-07-08T08:00:00",
      "updated_at": "2026-07-08T08:00:00"
    }
  }
  ```

  ---

  ### 2.2 일정 목록 조회
  `GET /calendar/events?date=2026-07-08`  
  인증 필요

  > `date` 쿼리 파라미터 없으면 전체 조회

  **Response** `200`
  ```json
  {
    "success": true,
    "data": [
      {
        "event_id": 1,
        "user_id": 42,
        "title": "알고리즘 공부",
        "description": "백준 골드 5문제",
        "start_at": "2026-07-08T09:00:00",
        "end_at": "2026-07-08T11:00:00",
        "created_at": "2026-07-08T08:00:00",
        "updated_at": "2026-07-08T08:00:00"
      }
    ]
  }
  ```

  ---

  ### 2.3 일정 단건 조회
  `GET /calendar/events/{event_id}`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "event_id": 1,
      "user_id": 42,
      "title": "알고리즘 공부",
      "description": "백준 골드 5문제",
      "start_at": "2026-07-08T09:00:00",
      "end_at": "2026-07-08T11:00:00",
      "created_at": "2026-07-08T08:00:00",
      "updated_at": "2026-07-08T08:00:00"
    }
  }
  ```

  ---

  ### 2.4 일정 수정
  `PATCH /calendar/events/{event_id}`  
  인증 필요

  **Request** (수정할 필드만 전달)
  ```json
  {
    "title": "알고리즘 공부 (수정)",
    "end_at": "2026-07-08T12:00:00"
  }
  ```

  **Response** `200` — 수정된 일정 (2.3과 동일 형식)

  ---

  ### 2.5 일정 삭제
  `DELETE /calendar/events/{event_id}`  
  인증 필요

  **Response** `200`
  ```json
  { "success": true, "data": {} }
  ```

  ---

  ## 3. 학습 세션 (session-service)

  ### 3.1 세션 시작
  `POST /sessions`  
  인증 필요 / Request Body 없음

  **Response** `201`
  ```json
  {
    "success": true,
    "data": {
      "session_id": 10,
      "user_id": 42,
      "status": "in_progress",
      "started_at": "2026-07-08T09:00:00+00:00",
      "paused_at": null,
      "ended_at": null,
      "total_study_seconds": 0,
      "created_at": "2026-07-08T09:00:00+00:00"
    }
  }
  ```

  **에러 코드**
  | 코드 | 상태 | 설명 |
  |---|---|---|
  | SESSION_ALREADY_IN_PROGRESS | 409 | 이미 진행 중이거나 일시정지된 세션 존재 |

  ---

  ### 3.2 세션 일시정지
  `POST /sessions/{session_id}/pause`  
  인증 필요 / Request Body 없음

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "session_id": 10,
      "user_id": 42,
      "status": "paused",
      "started_at": "2026-07-08T09:00:00+00:00",
      "paused_at": "2026-07-08T10:00:00+00:00",
      "ended_at": null,
      "total_study_seconds": 3600,
      "created_at": "2026-07-08T09:00:00+00:00"
    }
  }
  ```

  ---

  ### 3.3 세션 재개
  `POST /sessions/{session_id}/resume`  
  인증 필요 / Request Body 없음

  **Response** `200` — 3.2와 동일 형식 (`status: "in_progress"`)

  ---

  ### 3.4 세션 종료
  `POST /sessions/{session_id}/end`  
  인증 필요 / Request Body 없음

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "session_id": 10,
      "user_id": 42,
      "status": "ended",
      "started_at": "2026-07-08T09:00:00+00:00",
      "paused_at": null,
      "ended_at": "2026-07-08T11:00:00+00:00",
      "total_study_seconds": 7200,
      "created_at": "2026-07-08T09:00:00+00:00"
    }
  }
  ```
  > 종료 시 RabbitMQ `session.ended` 이벤트 발행

  ---

  ### 3.5 세션 단건 조회
  `GET /sessions/{session_id}`  
  인증 필요

  **Response** `200` — 3.1과 동일 형식

  ---

  ### 3.6 세션 목록 조회
  `GET /sessions`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": [
      {
        "session_id": 10,
        "user_id": 42,
        "status": "ended",
        "started_at": "2026-07-08T09:00:00+00:00",
        "paused_at": null,
        "ended_at": "2026-07-08T11:00:00+00:00",
        "total_study_seconds": 7200,
        "created_at": "2026-07-08T09:00:00+00:00"
      }
    ]
  }
  ```

  ---

  ## 4. AI - CV (ai-service)

  ### 4.1 감지 이벤트 기록
  `POST /ai/cv/sessions/{session_id}/events`  
  인증 필요

  **Request**
  ```json
  {
    "event_type": "drowsy",
    "start_time": "2026-07-08T09:30:00",
    "end_time": "2026-07-08T09:32:00"
  }
  ```
  > `event_type`: `drowsy` (졸음) 또는 `distraction` (딴짓)

  **Response** `201`
  ```json
  {
    "success": true,
    "data": {
      "id": 5,
      "event_type": "drowsy",
      "duration_seconds": 120
    }
  }
  ```

  ---

  ### 4.2 세션 CV 통계 조회
  `GET /ai/cv/sessions/{session_id}/summary`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "drowsy_count": 3,
      "total_drowsy_seconds": 240,
      "distraction_count": 5,
      "total_distraction_seconds": 450
    }
  }
  ```

  ---

  ### 4.3 사용자 전체 CV 통계 조회
  `GET /ai/cv/users/{user_id}/summary`  
  인증 필요

  전체 세션에 걸친 누적 통계를 반환합니다.

  **Response** `200` — 4.2와 동일 형식

  ---

  ## 5. AI - LLM (ai-service)

  ### 5.1 일정 사전 피드백
  `POST /ai/llm/feedback/schedule`  
  인증 필요

  **Request**
  ```json
  { "date": "2026-07-08" }
  ```

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "feedback_id": 1,
      "status": "completed",
      "content": {
        "summary": "오늘 일정 3개, 예상 학습 5시간",
        "suggestions": ["오전 집중 권장", "중간 휴식 15분 추가"]
      }
    }
  }
  ```

  ---

  ### 5.2 세션 피드백 조회
  `GET /ai/llm/feedback/session/{session_id}`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "feedback_id": 2,
      "status": "completed",
      "content": {
        "summary": "2시간 학습, 졸음 3회",
        "analysis": "오전 집중도 높음",
        "advice": "다음 세션엔 10분 휴식 후 시작 권장"
      }
    }
  }
  ```

  ---

  ### 5.3 하루 종합 피드백
  `POST /ai/llm/feedback/daily`  
  인증 필요

  **Request**
  ```json
  { "date": "2026-07-08" }
  ```

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "feedback_id": 3,
      "status": "completed",
      "content": {
        "execution_summary": "계획 4개 중 3개 완료 (75%)",
        "pattern_analysis": "오전 집중도 높고 오후 졸음 잦음",
        "tomorrow_suggestion": "오후 일정 줄이고 오전에 집중"
      }
    }
  }
  ```

  ---

  ### 5.4 피드백 히스토리 조회
  `GET /ai/llm/feedback?type=session&page=1&size=10`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "feedbacks": [ ... ],
      "page": 1,
      "size": 10,
      "total": 25
    }
  }
  ```

  ---

  ## 6. 실행률 (execution-service)

  ### 6.1 실행률 조회
  `GET /executions?date=2026-07-08`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "user_id": 42,
      "date": "2026-07-08",
      "planned_count": 4,
      "completed_count": 3,
      "execution_rate": 75.0
    }
  }
  ```
  > 실행률 = 완료 ÷ 계획 × 100 (단순 집계, AI 아님)

  ---

  ## 7. 대시보드 (dashboard-service)

  ### 7.1 실행률 현황
  `GET /dashboard/execution-rate?target_date=2026-07-08`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "user_id": 42,
      "date": "2026-07-08",
      "execution_rate": 75.0
    }
  }
  ```

  ---

  ### 7.2 활동별 통계
  `GET /dashboard/activity-stats`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "user_id": 42,
      "total_study_seconds": 36000,
      "session_count": 5,
      "average_study_seconds": 7200.0
    }
  }
  ```

  ---

  ### 7.3 패턴 분석
  `GET /dashboard/pattern`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "user_id": 42,
      "pattern_summary": "오전 집중도 높고 오후 졸음 빈도 높음"
    }
  }
  ```

  ---

  ## 8. 차단 URL (block-service)

  ### 8.1 차단 URL 등록
  `POST /block-rules`  
  인증 필요

  **Request**
  ```json
  { "url_pattern": "youtube.com" }
  ```

  **Response** `201`
  ```json
  {
    "success": true,
    "data": {
      "rule_id": 3,
      "user_id": 42,
      "url_pattern": "youtube.com",
      "is_active": true,
      "created_at": "2026-07-08T09:00:00"
    }
  }
  ```

  ---

  ### 8.2 차단 URL 목록
  `GET /block-rules`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": [
      {
        "rule_id": 3,
        "user_id": 42,
        "url_pattern": "youtube.com",
        "is_active": true,
        "created_at": "2026-07-08T09:00:00"
      }
    ]
  }
  ```

  ---

  ### 8.3 차단 URL 수정
  `PATCH /block-rules/{rule_id}`  
  인증 필요

  **Request** (수정할 필드만 전달)
  ```json
  {
    "url_pattern": "youtube.com/shorts",
    "is_active": false
  }
  ```

  **Response** `200` — 수정된 rule (8.1과 동일 형식)

  ---

  ### 8.4 차단 URL 삭제
  `DELETE /block-rules/{rule_id}`  
  인증 필요

  **Response** `200`
  ```json
  { "success": true, "data": {} }
  ```

  ---

  ## 9. 화상 룸 (room-service)

  ### 9.1 룸 생성
  `POST /rooms`  
  인증 필요

  **Request**
  ```json
  {
    "name": "알고리즘 스터디",
    "is_private": true,
    "password": "1234"
  }
  ```
  > `is_private` 기본값 false. `password`는 비공개 방일 때만 필수이며 서버는 해시(bcrypt)로 저장하고 평문 저장하지 않음

  **Response** `201`
  ```json
  {
    "success": true,
    "data": {
      "room_id": 1,
      "owner_id": 42,
      "name": "알고리즘 스터디",
      "is_private": true,
      "is_active": true,
      "participant_count": 0,
      "created_at": "2026-07-08T09:00:00"
    }
  }
  ```
  > 응답에 password는 어떤 형태로도 포함하지 않음  
  > 최대 참여 인원은 **9명**. 방 생성 시 participant_count는 0

  **에러 코드**
  | 코드 | 상태 | 설명 |
  |---|---|---|
  | ROOM_PASSWORD_REQUIRED | 400 | 비공개 방인데 비밀번호 미입력 |

  ---

  ### 9.2 룸 목록 조회
  `GET /rooms`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": [
      {
        "room_id": 1,
        "owner_id": 42,
        "name": "알고리즘 스터디",
        "is_private": true,
        "is_active": true,
        "participant_count": 3,
        "participants_preview": [
          { "user_id": 42, "nickname": "민기" },
          { "user_id": 43, "nickname": "지훈" },
          { "user_id": 44, "nickname": "서연" }
        ],
        "created_at": "2026-07-08T09:00:00"
      }
    ]
  }
  ```
  > `participants_preview`는 최대 5명까지만 반환 (룸 목록 미리보기용)
  > `is_private: true`인 방은 프론트에서 자물쇠 표시. 비밀번호는 응답에 포함하지 않음
  > 방 안의 인원이 전부 나가면(WebSocket 연결 수 0) 서버가 방을 자동 삭제함

  ---

  ### 9.3 룸 단건 조회
  `GET /rooms/{room_id}`  
  인증 필요

  **Response** `200` — 9.1과 동일 형식 (`participant_count` 포함)

  ---

  ### 9.4 채팅 내역 조회
  `GET /rooms/{room_id}/messages`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": [
      {
        "message_id": 1,
        "room_id": 1,
        "user_id": 42,
        "content": "안녕하세요!",
        "sent_at": "2026-07-08T09:05:00"
      }
    ]
  }
  ```

  ---

  ### 9.5 룸 입장 토큰 발급
  `POST /rooms/{room_id}/join`  
  인증 필요

  **Request**
  ```json
  { "password": "1234" }
  ```
  > 공개 방은 Request Body 없음. 비공개 방은 `password` 필수.
  > 단, 유효한 초대(9.6)를 받은 사용자는 비공개 방도 비밀번호 없이 입장 가능.

  **Response** `201`
  ```json
  {
    "success": true,
    "data": {
      "join_token": "eyJ..."
    }
  }
  ```
  > 화상 룸 입장 시 사용할 토큰. WebSocket 연결 전 발급 필요.

  **에러 코드**
  | 코드 | 상태 | 설명 |
  |---|---|---|
  | ROOM_INVALID_PASSWORD | 403 | 비밀번호 불일치 |
  | ROOM_PASSWORD_REQUIRED | 400 | 비공개 방인데 비밀번호 미입력 (초대도 없음) |
  | ROOM_FULL | 409 | 참여 인원이 최대(9명)에 도달함 |

  ---

  ### 9.6 방 초대 보내기
  `POST /rooms/{room_id}/invites`  
  인증 필요

  **Request**
  ```json
  { "friend_user_id": 43 }
  ```
  > 초대는 친구 관계인 사용자에게만 보낼 수 있음. 초대를 보내는 사용자는 해당 방에 참여 중이어야 함.

  **Response** `201`
  ```json
  {
    "success": true,
    "data": {
      "invite_id": 7,
      "room_id": 1,
      "inviter_id": 42,
      "invitee_id": 43,
      "status": "pending",
      "expires_at": "2026-07-08T10:00:00"
    }
  }
  ```
  > 초대는 일정 시간(예: 1시간) 후 만료. 초대받은 사용자에게 WebSocket `room:invited` 이벤트 전송

  **에러 코드**
  | 코드 | 상태 | 설명 |
  |---|---|---|
  | ROOM_INVITE_NOT_FRIEND | 403 | 친구 관계가 아닌 사용자에게 초대 |
  | ROOM_INVITE_NOT_PARTICIPANT | 403 | 방에 참여하지 않은 사용자가 초대 시도 |

  ---

  ### 9.7 받은 초대 목록 조회
  `GET /rooms/invites`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": [
      {
        "invite_id": 7,
        "room_id": 1,
        "room_name": "알고리즘 스터디",
        "inviter_id": 42,
        "inviter_nickname": "민기",
        "status": "pending",
        "expires_at": "2026-07-08T10:00:00"
      }
    ]
  }
  ```
  > 만료되지 않은 pending 초대만 반환

  ---

  ## 10. 학교 정보 (school-service) — NEIS 급식/시간표

  > NEIS 교육정보 개방 포털 Open API를 호출해서 급식과 시간표를 제공함.
  > 학교 식별 정보(시도교육청 코드, 학교 코드)와 NEIS API 키는 서버 환경변수로 관리하고 클라이언트에 노출하지 않음.
  > NEIS 데이터는 자주 바뀌지 않으므로 서버에서 캐싱(당일 데이터 기준 1시간 이상)해서 NEIS 호출 횟수를 줄임.

  ### 10.1 급식 조회
  `GET /school/meals?date=2026-07-08`  
  인증 필요

  > `date` 없으면 오늘 날짜 기준 조회

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "date": "2026-07-08",
      "meals": [
        {
          "meal_type": "breakfast",
          "menu": ["백미밥", "미역국", "제육볶음", "배추김치"],
          "calorie": "720.5 Kcal"
        },
        {
          "meal_type": "lunch",
          "menu": ["잡곡밥", "된장찌개", "치킨까스", "샐러드", "깍두기"],
          "calorie": "850.2 Kcal"
        },
        {
          "meal_type": "dinner",
          "menu": ["백미밥", "부대찌개", "계란말이", "총각김치"],
          "calorie": "780.0 Kcal"
        }
      ]
    }
  }
  ```
  > `meal_type`: `breakfast`(조식) / `lunch`(중식) / `dinner`(석식). NEIS 응답의 알레르기 표기 번호는 제거 후 반환.

  **에러 코드**
  | 코드 | 상태 | 설명 |
  |---|---|---|
  | SCHOOL_MEAL_NOT_FOUND | 404 | 해당 날짜 급식 정보 없음 (주말, 방학 등) |
  | SCHOOL_NEIS_API_ERROR | 502 | NEIS API 호출 실패 |

  ---

  ### 10.2 시간표 조회
  `GET /school/timetable?date=2026-07-08&grade=2&class_nm=3`  
  인증 필요

  > `date` 없으면 오늘 날짜 기준 조회. `grade`(학년), `class_nm`(반)은 필수.

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "date": "2026-07-08",
      "grade": 2,
      "class_nm": 3,
      "periods": [
        { "period": 1, "subject": "수학" },
        { "period": 2, "subject": "영어" },
        { "period": 3, "subject": "프로그래밍" },
        { "period": 4, "subject": "자료구조" },
        { "period": 5, "subject": "체육" },
        { "period": 6, "subject": "국어" },
        { "period": 7, "subject": "자율동아리" }
      ]
    }
  }
  ```

  **에러 코드**
  | 코드 | 상태 | 설명 |
  |---|---|---|
  | SCHOOL_TIMETABLE_NOT_FOUND | 404 | 해당 날짜 시간표 정보 없음 (주말, 방학 등) |
  | SCHOOL_NEIS_API_ERROR | 502 | NEIS API 호출 실패 |

  ---

  ### 10.3 주간 시간표 조회
  `GET /school/timetable/week?start_date=2026-07-06&grade=2&class_nm=3`  
  인증 필요

  > `start_date`는 주의 시작일(월요일). 없으면 이번 주 월요일 기준.

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "start_date": "2026-07-06",
      "end_date": "2026-07-10",
      "grade": 2,
      "class_nm": 3,
      "days": [
        {
          "date": "2026-07-06",
          "weekday": "MON",
          "periods": [
            { "period": 1, "subject": "국어" },
            { "period": 2, "subject": "수학" }
          ]
        },
        {
          "date": "2026-07-07",
          "weekday": "TUE",
          "periods": [
            { "period": 1, "subject": "영어" },
            { "period": 2, "subject": "프로그래밍" }
          ]
        }
      ]
    }
  }
  ```

  ---

  ## 11. 스트릭 / 뱃지 / 주간 리포트 (dashboard-service)

  > 스트릭 계산, 뱃지 조건 판정, 주간 데이터 집계는 서버가 담당함.
  > 온보딩, 세션 시작 전 체크리스트, 리포트 카드 이미지 생성은 프론트엔드 전용이므로 이 명세서에 포함하지 않음.

  ### 11.1 스트릭 조회
  `GET /streaks`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "user_id": 42,
      "current_streak": 5,
      "longest_streak": 12,
      "last_session_date": "2026-07-08"
    }
  }
  ```
  > `current_streak`: 연속으로 세션을 1회 이상 완료한 일수. 하루라도 완료 세션이 없으면 0으로 초기화
  > 스트릭은 별도 저장 없이 세션 기록 기반으로 계산하거나, 세션 종료 이벤트 시점에 갱신함

  ---

  ### 11.2 뱃지 목록 조회
  `GET /badges`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": [
      {
        "badge_id": 1,
        "name": "첫 걸음",
        "description": "첫 세션 완료",
        "achieved": true,
        "achieved_at": "2026-07-01T10:00:00"
      },
      {
        "badge_id": 2,
        "name": "일주일 개근",
        "description": "7일 연속 세션 완료",
        "achieved": false,
        "achieved_at": null
      },
      {
        "badge_id": 3,
        "name": "50시간 돌파",
        "description": "누적 공부 시간 50시간 달성",
        "achieved": false,
        "achieved_at": null
      }
    ]
  }
  ```
  > 미달성 뱃지도 함께 반환 (프론트에서 잠금 상태로 표시)
  > 뱃지 달성 판정은 세션 종료 이벤트(`session.ended`) 처리 시점에 수행

  ---

  ### 11.3 주간 리포트 조회
  `GET /dashboard/weekly-report?start_date=2026-07-06`  
  인증 필요

  > `start_date`는 주의 시작일(월요일). 없으면 이번 주 월요일 기준.

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "start_date": "2026-07-06",
      "end_date": "2026-07-12",
      "total_study_seconds": 54000,
      "session_count": 12,
      "average_execution_rate": 78.5,
      "current_streak": 5,
      "drowsy_count": 8,
      "distraction_count": 14,
      "daily_summary": [
        { "date": "2026-07-06", "study_seconds": 7200, "execution_rate": 80.0 },
        { "date": "2026-07-07", "study_seconds": 10800, "execution_rate": 100.0 }
      ]
    }
  }
  ```
  > 공유 카드 이미지 생성은 프론트엔드가 이 데이터를 받아 처리함

  ---

  ## 12. 프로필 / 친구 (user-service)

  > 프로필 화면 UI, 친구 목록 화면 구성은 프론트엔드 담당이므로 포함하지 않음. 이 섹션은 데이터 저장/조회/관계 관리만 다룸.

  ### 12.1 내 프로필 조회
  `GET /users/me`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "user_id": 42,
      "nickname": "민기",
      "profile_image_url": "https://.../42.png",
      "status_message": "골드 가자"
    }
  }
  ```

  ---

  ### 12.2 내 프로필 수정
  `PATCH /users/me`  
  인증 필요

  **Request** (수정할 필드만 전달)
  ```json
  {
    "nickname": "민기2",
    "status_message": "플래티넘 가자"
  }
  ```

  **Response** `200` — 수정된 프로필 (12.1과 동일 형식)

  ---

  ### 12.3 다른 사용자 프로필 조회
  `GET /users/{user_id}`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "user_id": 43,
      "nickname": "지훈",
      "profile_image_url": "https://.../43.png",
      "status_message": "코테 준비 중",
      "is_friend": true
    }
  }
  ```
  > 이메일 등 민감 정보는 포함하지 않음. `is_friend`는 조회자와의 친구 관계 여부

  ---

  ### 12.4 사용자 검색
  `GET /users/search?nickname=지훈`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": [
      {
        "user_id": 43,
        "nickname": "지훈",
        "profile_image_url": "https://.../43.png",
        "is_friend": false
      }
    ]
  }
  ```
  > 부분 일치 검색, 최대 20건 반환

  ---

  ### 12.5 친구 요청 보내기
  `POST /friends/requests`  
  인증 필요

  **Request**
  ```json
  { "target_user_id": 43 }
  ```

  **Response** `201`
  ```json
  {
    "success": true,
    "data": {
      "request_id": 5,
      "requester_id": 42,
      "target_user_id": 43,
      "status": "pending",
      "created_at": "2026-07-08T09:00:00"
    }
  }
  ```
  > 요청받은 사용자에게 WebSocket `friend:request_received` 이벤트 전송

  **에러 코드**
  | 코드 | 상태 | 설명 |
  |---|---|---|
  | FRIEND_REQUEST_SELF | 400 | 자기 자신에게 요청 |
  | FRIEND_REQUEST_DUPLICATED | 409 | 이미 요청했거나 이미 친구 관계 |

  ---

  ### 12.6 받은 친구 요청 목록
  `GET /friends/requests`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": [
      {
        "request_id": 5,
        "requester_id": 42,
        "requester_nickname": "민기",
        "requester_profile_image_url": "https://.../42.png",
        "created_at": "2026-07-08T09:00:00"
      }
    ]
  }
  ```

  ---

  ### 12.7 친구 요청 수락 / 거절
  `POST /friends/requests/{request_id}/accept`  
  `POST /friends/requests/{request_id}/reject`  
  인증 필요 / Request Body 없음

  **Response** `200`
  ```json
  { "success": true, "data": {} }
  ```
  > 수락 시 친구 관계 생성. 요청자에게 WebSocket `friend:request_accepted` 이벤트 전송

  ---

  ### 12.8 친구 목록 조회
  `GET /friends`  
  인증 필요

  **Response** `200`
  ```json
  {
    "success": true,
    "data": [
      {
        "user_id": 43,
        "nickname": "지훈",
        "profile_image_url": "https://.../43.png",
        "status_message": "코테 준비 중",
        "current_room_id": 1
      }
    ]
  }
  ```
  > `current_room_id`: 친구가 현재 참여 중인 공개 방 ID (없거나 비공개 방이면 null). 친구 목록에서 방 초대/따라 들어가기에 사용

  ---

  ### 12.9 친구 삭제
  `DELETE /friends/{user_id}`  
  인증 필요

  **Response** `200`
  ```json
  { "success": true, "data": {} }
  ```
  > 양방향 관계 모두 삭제

  ---

  ## WebSocket (room-service)

  **URL:** `ws://host/rooms/{room_id}/ws?token={access_token}`

  > `token`은 쿼리 파라미터로 전달. WebSocket은 HTTP 헤더 인증을 지원하지 않음.

  **연결 실패 close code**

  | code | 의미 |
  |---|---|
  | 1008 | 토큰 인증 실패 또는 방 없음/비활성 |
  | 4003 | 방이 가득 참 (최대 9명 초과) |

  ### 메시지 전송 (Client → Server)
  ```json
  {
    "type": "chat:send",
    "content": "안녕하세요!"
  }
  ```
  > `user_id`는 서버에서 토큰으로 추출하므로 전송하지 않음.

  ### 메시지 수신 (Server → Client)
  ```json
  {
    "type": "chat:receive",
    "room_id": 1,
    "user_id": 42,
    "content": "안녕하세요!"
  }
  ```

  ### 입장 알림 (Server → Client)
  ```json
  {
    "type": "room:user_joined",
    "room_id": 1,
    "user_id": 43,
    "nickname": "지훈"
  }
  ```
  > 참여자 목록 실시간 동기화용

  ### 퇴장 알림 (Server → Client)
  ```json
  {
    "type": "room:user_left",
    "room_id": 1,
    "user_id": 43
  }
  ```

  ### 방 삭제 알림 (Server → Client)
  ```json
  {
    "type": "room:deleted",
    "room_id": 1
  }
  ```
  > 방 안의 인원이 전부 나가 서버가 방을 자동 삭제할 때, 룸 목록 화면을 보고 있는 클라이언트에 전달

  ### 방 초대 알림 (Server → Client)
  ```json
  {
    "type": "room:invited",
    "invite_id": 7,
    "room_id": 1,
    "room_name": "알고리즘 스터디",
    "inviter_id": 42,
    "inviter_nickname": "민기"
  }
  ```
  > 초대받은 사용자에게 실시간 전달 (9.6 초대 생성 시)

  ### 친구 요청 알림 (Server → Client)
  ```json
  {
    "type": "friend:request_received",
    "request_id": 5,
    "requester_id": 42,
    "requester_nickname": "민기"
  }
  ```

  ### 친구 수락 알림 (Server → Client)
  ```json
  {
    "type": "friend:request_accepted",
    "user_id": 43,
    "nickname": "지훈"
  }
  ```
  > 내가 보낸 친구 요청이 수락됐을 때 요청자에게 전달

  ---

  ## 13. LLM 서버 내부 API (llm-server, 포트 8011)

  > ai-service만 호출하는 내부 전용 엔드포인트. 프론트엔드에서 직접 호출하지 않음.  
  > JWT Bearer 인증 필요 (ai-service가 사용자 토큰을 그대로 전달).

  ### 13.1 피드백 생성
  `POST /llm/generate`

  **Request**
  ```json
  {
    "feedback_type": "schedule",
    "context": { ... }
  }
  ```

  `feedback_type`별 `context` 구조:

  | feedback_type | context 필드 |
  |---|---|
  | `schedule` | `calendar_events`: 캘린더 일정 배열 (`title`, `start_at`, `end_at`) |
  | `session` | `session`: 세션 객체 (`total_study_seconds` 등), `cv_summary`: CV 집계 (`drowsy_count`, `total_drowsy_seconds`, `distraction_count`, `total_distraction_seconds`) |
  | `daily` | `sessions`: 세션 배열 (`status`, `total_study_seconds`), `execution`: 실행률 객체 (`planned_count`, `completed_count`, `execution_rate`) |

  **Response** `200`
  ```json
  {
    "success": true,
    "data": {
      "content": { ... }
    }
  }
  ```

  `content` 구조는 `feedback_type`에 따라 다름:

  | feedback_type | content 필드 |
  |---|---|
  | `schedule` | `summary` (string), `suggestions` (string[]) |
  | `session` | `summary` (string), `analysis` (string), `advice` (string) |
  | `daily` | `execution_summary` (string), `pattern_analysis` (string), `tomorrow_suggestion` (string) |

  **에러 코드**
  | 코드 | 상태 | 설명 |
  |---|---|---|
  | AI_NOT_CONFIGURED | 503 | ANTHROPIC_API_KEY 미설정 |
  | AI_SERVICE_UNAVAILABLE | 503 | Claude API 호출 실패 |