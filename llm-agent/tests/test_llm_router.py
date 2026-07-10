import pytest

from app.core.exceptions import AiServiceUnavailable
from app.services import llm_service

SCHEDULE_CONTENT = {"summary": "오늘 일정 2개", "suggestions": ["오전 집중", "휴식 추가"]}


@pytest.fixture()
def mock_graph(monkeypatch):
    """feedback_graph 호출을 가짜 content로 대체한다."""
    calls = []

    async def fake_run(feedback_type, context, llm=None):
        calls.append((feedback_type, context))
        return SCHEDULE_CONTENT

    monkeypatch.setattr(llm_service.feedback_graph, "run_feedback_graph", fake_run)
    return calls


def test_generate_feedback_success(client, auth_headers, mock_graph):
    response = client.post(
        "/llm/generate",
        json={"feedback_type": "schedule", "context": {"calendar_events": [{"title": "수학"}]}},
        headers=auth_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["content"] == SCHEDULE_CONTENT
    # 요청의 context가 그대로 그래프에 전달되는지 확인
    assert mock_graph == [("schedule", {"calendar_events": [{"title": "수학"}]})]


def test_generate_feedback_empty_context_success(client, auth_headers, mock_graph):
    response = client.post("/llm/generate", json={"feedback_type": "daily"}, headers=auth_headers)
    assert response.status_code == 200
    assert mock_graph == [("daily", {})]


def test_generate_feedback_unauthorized_without_token(client, mock_graph):
    response = client.post("/llm/generate", json={"feedback_type": "schedule"})
    assert response.status_code == 401
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_TOKEN_INVALID"
    assert mock_graph == []


def test_generate_feedback_invalid_type_returns_400(client, auth_headers, mock_graph):
    response = client.post("/llm/generate", json={"feedback_type": "weekly"}, headers=auth_headers)
    assert response.status_code == 400
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert mock_graph == []


def test_generate_feedback_returns_503_when_llm_unavailable(client, auth_headers, monkeypatch):
    async def fake_run(*args, **kwargs):
        raise AiServiceUnavailable()

    monkeypatch.setattr(llm_service.feedback_graph, "run_feedback_graph", fake_run)
    response = client.post("/llm/generate", json={"feedback_type": "schedule"}, headers=auth_headers)
    assert response.status_code == 503
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "AI_SERVICE_UNAVAILABLE"
