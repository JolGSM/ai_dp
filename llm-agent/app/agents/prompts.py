"""피드백 유형별 한국어 프롬프트."""

import json

SYSTEM_PROMPT = (
    "너는 학생 학습 코치다. "
    "각 문자열 필드는 한 문장(40자 이내)으로만 작성한다. "
    "반드시 지정된 JSON 스키마에 맞는 JSON 객체 하나만 출력한다. "
    "다른 텍스트, 마크다운, 설명을 붙이지 않는다."
)

# 유형별: (작업 설명, 출력 스키마 예시)
_TASKS = {
    "schedule": (
        "오늘 일정을 보고 한 줄 요약과 실행 가능한 제안 2개를 작성하라. "
        "suggestions 각 항목은 한 문장으로.",
        {"summary": "string", "suggestions": ["string", "string"]},
    ),
    "session": (
        "세션 데이터를 보고 공부 시간 요약, 집중도 분석, 다음 세션 조언을 각각 한 문장으로 작성하라.",
        {"summary": "string", "analysis": "string", "advice": "string"},
    ),
    "daily": (
        "오늘 학습 데이터를 보고 실행률 요약, 집중 패턴, 내일 제안을 각각 한 문장으로 작성하라.",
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
