import json
from typing import Any


def build_schedule_prompt(context: dict[str, Any]) -> tuple[str, str]:
    """Build system and user prompts for schedule feedback."""
    calendar_events = context.get("calendar_events", [])

    system_prompt = """당신은 학생의 학습 계획을 분석하는 AI 학습 코치입니다.
사용자가 제공하는 캘린더 일정을 분석하여 오늘의 학습 계획 피드백을 생성하세요.

응답은 다음의 JSON 형식으로 제공하세요:
{
    "summary": "일정 분석 한 문장 요약",
    "suggestions": ["제안 1", "제안 2", "제안 3"]
}"""

    events_str = json.dumps(calendar_events, ensure_ascii=False, indent=2)
    user_message = f"""다음은 오늘의 캘린더 일정입니다:

{events_str}

이 일정을 분석하여 효과적인 학습 계획 피드백을 제공해주세요.
각 과목 사이의 휴식 시간, 집중력이 높은 시간대 활용 등을 고려하세요."""

    return system_prompt, user_message


def build_session_prompt(context: dict[str, Any]) -> tuple[str, str]:
    """Build system and user prompts for session feedback."""
    session = context.get("session", {})
    cv_summary = context.get("cv_summary", {})

    system_prompt = """당신은 학생의 학습 세션을 평가하는 AI 학습 코치입니다.
세션 데이터와 졸음/딴짓 분석 결과를 바탕으로 실질적인 피드백을 생성하세요.

응답은 다음의 JSON 형식으로 제공하세요:
{
    "summary": "세션 요약 (총 공부 시간, 완료 내용 등)",
    "analysis": "집중도 분석 (졸음/딴짓 빈도, 패턴)",
    "advice": "다음 세션 개선 방안"
}"""

    session_str = json.dumps(session, ensure_ascii=False, indent=2)
    cv_str = json.dumps(cv_summary, ensure_ascii=False, indent=2)

    user_message = f"""세션 정보:
{session_str}

집중도 분석 (CV 감지):
{cv_str}

이 데이터를 바탕으로 학생의 학습 패턴을 분석하고 개선 방안을 제시해주세요."""

    return system_prompt, user_message


def build_daily_prompt(context: dict[str, Any]) -> tuple[str, str]:
    """Build system and user prompts for daily feedback."""
    sessions = context.get("sessions", [])
    execution = context.get("execution", {})

    system_prompt = """당신은 학생의 일일 학습을 종합 평가하는 AI 학습 코치입니다.
하루 전체의 세션 데이터와 실행률을 분석하여 패턴을 파악하고 내일의 개선 방안을 제시하세요.

응답은 다음의 JSON 형식으로 제공하세요:
{
    "execution_summary": "오늘 계획 대비 실행 결과 (실행률, 완료한 과목 등)",
    "pattern_analysis": "시간대별 집중도 패턴, 취약점 분석",
    "tomorrow_suggestion": "내일 학습 개선 방안"
}"""

    sessions_str = json.dumps(sessions, ensure_ascii=False, indent=2)
    execution_str = json.dumps(execution, ensure_ascii=False, indent=2)

    user_message = f"""오늘의 모든 세션:
{sessions_str}

실행률 분석:
{execution_str}

이 데이터를 종합하여 오늘의 학습 패턴을 분석하고, 내일 개선할 점을 제시해주세요."""

    return system_prompt, user_message


def build_prompts(feedback_type: str, context: dict[str, Any]) -> tuple[str, str]:
    """Route to appropriate prompt builder based on feedback type."""
    if feedback_type == "schedule":
        return build_schedule_prompt(context)
    elif feedback_type == "session":
        return build_session_prompt(context)
    elif feedback_type == "daily":
        return build_daily_prompt(context)
    else:
        raise ValueError(f"Unknown feedback_type: {feedback_type}")
