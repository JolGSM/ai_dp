"""LLM 팩토리: 환경변수(LLM_PROVIDER)에 따라 Ollama/Claude를 생성한다."""

from langchain_core.language_models.chat_models import BaseChatModel

from app.core.config import settings
from app.core.exceptions import AiNotConfigured


def create_llm() -> BaseChatModel:
    if settings.llm_provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
            temperature=0.3,
            format="json",  # JSON 강제 출력 (구조화 피드백 파싱용)
        )
    if settings.llm_provider == "anthropic":
        if not settings.anthropic_api_key:
            raise AiNotConfigured()
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            api_key=settings.anthropic_api_key,
            model=settings.anthropic_model,
            temperature=0.3,
            max_tokens=1024,
        )
    raise AiNotConfigured()
