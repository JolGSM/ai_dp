"""LangGraph 피드백 생성 그래프.

generate ─(스키마 통과)→ END
    ↑_______(검증 실패, 재시도 ≤ MAX_ATTEMPTS)

- AI 서버는 무상태: 컨텍스트는 백엔드가 수집해 요청으로 전달한다.
- 모든 피드백 유형이 같은 그래프를 쓰고, 유형별 프롬프트/스키마만 주입된다.
- Ollama의 format=json + Pydantic 검증 + 오류 피드백 재시도로 구조화 출력을 보장한다.
- LangSmith 트레이싱은 LANGSMITH_TRACING 환경변수 설정 시 자동 활성화된다.
"""

import json
from typing import TypedDict

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from app.agents.llm import create_llm
from app.agents.prompts import SYSTEM_PROMPT, build_user_prompt
from app.core.exceptions import AiServiceUnavailable, JolGsmException
from app.schemas.llm_feedback import CONTENT_SCHEMAS

MAX_ATTEMPTS = 3  # 최초 1회 + 재시도 2회


class FeedbackState(TypedDict):
    feedback_type: str          # schedule | session | daily
    context: dict               # 백엔드가 전달한 데이터
    content: dict | None
    error: str | None
    attempts: int


def _build_graph(llm: BaseChatModel):
    async def generate(state: FeedbackState) -> dict:
        prompt = build_user_prompt(state["feedback_type"], state["context"], state["error"])
        response = await llm.ainvoke([SystemMessage(SYSTEM_PROMPT), HumanMessage(prompt)])

        schema = CONTENT_SCHEMAS[state["feedback_type"]]
        try:
            parsed = schema.model_validate(json.loads(response.content))
            return {"content": parsed.model_dump(), "error": None, "attempts": state["attempts"] + 1}
        except (json.JSONDecodeError, ValidationError) as e:
            return {"content": None, "error": str(e)[:500], "attempts": state["attempts"] + 1}

    def should_retry(state: FeedbackState) -> str:
        if state["content"] is not None:
            return "done"
        if state["attempts"] >= MAX_ATTEMPTS:
            return "failed"
        return "retry"

    graph = StateGraph(FeedbackState)
    graph.add_node("generate", generate)
    graph.add_edge(START, "generate")
    graph.add_conditional_edges("generate", should_retry, {"done": END, "failed": END, "retry": "generate"})
    return graph.compile()


async def run_feedback_graph(
    feedback_type: str,
    context: dict,
    llm: BaseChatModel | None = None,
) -> dict:
    """피드백 content dict를 생성한다. 실패 시 JolGsmException을 던진다."""
    graph = _build_graph(llm or create_llm())
    initial: FeedbackState = {
        "feedback_type": feedback_type,
        "context": context,
        "content": None,
        "error": None,
        "attempts": 0,
    }
    try:
        final = await graph.ainvoke(initial)
    except JolGsmException:
        raise
    except Exception:
        # Ollama 서버 미기동, 네트워크 오류 등 LLM 호출 자체의 실패
        raise AiServiceUnavailable()

    if final["content"] is None:
        # 재시도 소진 — AI.md 에러 표에 따라 재시도 가능한 503 하나로 통일
        raise AiServiceUnavailable()
    return final["content"]
