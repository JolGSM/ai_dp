from typing import Any, Literal, Union

from pydantic import BaseModel, Field


class ScheduleContent(BaseModel):
    summary: str
    suggestions: list[str]


class SessionContent(BaseModel):
    summary: str
    analysis: str
    advice: str


class DailyContent(BaseModel):
    execution_summary: str
    pattern_analysis: str
    tomorrow_suggestion: str


ContentType = Union[ScheduleContent, SessionContent, DailyContent]


class GenerateRequest(BaseModel):
    feedback_type: Literal["schedule", "session", "daily"]
    context: dict[str, Any]


class GenerateResponse(BaseModel):
    content: ContentType = Field(discriminator="type", default=None)
