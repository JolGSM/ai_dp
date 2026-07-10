"""피드백 유형별 한국어 프롬프트."""

import json

SYSTEM_PROMPT = (
    "너는 학생의 공부 습관을 코칭하는 학습 코치다. "
    "주어진 데이터를 근거로 구체적이고 실행 가능한 피드백을 한국어로 작성한다. "
    "반드시 지정된 JSON 스키마에 맞는 JSON 객체 하나만 출력한다. "
    "다른 텍스트, 마크다운, 설명을 붙이지 않는다."
)

# 유형별: (작업 설명, 출력 스키마 예시)
_TASKS = {
    "schedule": (
        "오늘의 캘린더 일정을 분석해 학습 계획 피드백을 작성하라. "
        "summary에는 오늘 일정을 한두 문장으로 요약하고, "
        "suggestions에는 시간 배치·휴식·집중 전략 제안을 2~3개 담아라.",
        {"summary": "string", "suggestions": ["string", "string"]},
    ),
    "session": (
        "방금 끝난 학습 세션 데이터를 분석해 세션 피드백을 작성하라. "
        "summary에는 공부 시간을 요약하고, analysis에는 졸음/딴짓 이벤트 기반 집중도 분석을, "
        "advice에는 다음 세션을 위한 구체적 조언 한 가지를 담아라.",
        {"summary": "string", "analysis": "string", "advice": "string"},
    ),
    "daily": (
        "오늘 하루의 학습 데이터(세션, 실행률)를 종합 분석하라. "
        "execution_summary에는 계획 대비 실행률을, pattern_analysis에는 시간대별 집중 패턴을, "
        "tomorrow_suggestion에는 내일을 위한 구체적 제안 한 가지를 담아라.",
        {"execution_summary": "string", "pattern_analysis": "string", "tomorrow_suggestion": "string"},
    ),
}


def build_user_prompt(feedback_type: str, context: dict, previous_error: str | None = None) -> str:
    task, schema = _TASKS[feedback_type]
    parts = [
        task,
        f"\n[데이터]\n{json.dumps(context, ensure_ascii=False, default=str)}",
        "\n데이터가 비어 있으면 데이터가 부족하다는 사실을 언급하되 일반적인 학습 조언으로 채워라.",
        f"\n[출력 JSON 스키마]\n{json.dumps(schema, ensure_ascii=False)}",
    ]
    if previous_error:
        parts.append(f"\n직전 출력이 스키마 검증에 실패했다: {previous_error}\n스키마를 정확히 지켜 다시 출력하라.")
    return "\n".join(parts)
