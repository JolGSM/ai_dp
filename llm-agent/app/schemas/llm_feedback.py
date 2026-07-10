from typing import Literal

from pydantic import BaseModel, Field

# --- 피드백 content 스키마 (LLM 구조화 출력 검증용, API.md 5.1~5.3의 content 형식) ---


class ScheduleFeedbackContent(BaseModel):
    summary: str
    suggestions: list[str]


class SessionFeedbackContent(BaseModel):
    summary: str
    analysis: str
    advice: str


class DailyFeedbackContent(BaseModel):
    execution_summary: str
    pattern_analysis: str
    tomorrow_suggestion: str


CONTENT_SCHEMAS: dict[str, type[BaseModel]] = {
    "schedule": ScheduleFeedbackContent,
    "session": SessionFeedbackContent,
    "daily": DailyFeedbackContent,
}


# --- 내부 생성 API (백엔드 → AI 서버) 요청/응답 ---


class GenerateRequest(BaseModel):
    feedback_type: Literal["schedule", "session", "daily"]
    # 백엔드가 수집한 컨텍스트. 유형별 권장 키:
    #   schedule: calendar_events / session: session, cv_summary / daily: sessions, execution
    # 비어 있어도 생성은 진행됨 (데이터 부족을 언급하는 일반 조언)
    context: dict = Field(default_factory=dict)


class GenerateResponse(BaseModel):
    content: dict
