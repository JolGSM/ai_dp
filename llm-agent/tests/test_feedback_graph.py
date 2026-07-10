import pytest
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage

from app.agents.feedback_graph import run_feedback_graph
from app.core.exceptions import AiServiceUnavailable

VALID_SCHEDULE_JSON = '{"summary": "일정 요약", "suggestions": ["제안1", "제안2"]}'


def make_llm(responses: list[str]) -> FakeMessagesListChatModel:
    return FakeMessagesListChatModel(responses=[AIMessage(content=r) for r in responses])


@pytest.mark.anyio
async def test_generate_valid_json_success():
    llm = make_llm([VALID_SCHEDULE_JSON])
    content = await run_feedback_graph("schedule", context={"calendar_events": []}, llm=llm)
    assert content == {"summary": "일정 요약", "suggestions": ["제안1", "제안2"]}


@pytest.mark.anyio
async def test_invalid_json_retried_then_success():
    llm = make_llm(["이건 JSON이 아님", '{"summary": "요약만 있음"}', VALID_SCHEDULE_JSON])
    content = await run_feedback_graph("schedule", context={}, llm=llm)
    assert content["summary"] == "일정 요약"


@pytest.mark.anyio
async def test_all_attempts_invalid_raises_service_unavailable():
    llm = make_llm(["잘못1", "잘못2", "잘못3", "잘못4"])
    with pytest.raises(AiServiceUnavailable):
        await run_feedback_graph("schedule", context={}, llm=llm)


@pytest.fixture
def anyio_backend():
    return "asyncio"
