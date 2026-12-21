"""LLM 팩토리: LLM_MODEL 환경변수(provider/model 형식)로 어떤 LLM이든 교체 가능."""

from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel

from app.core.config import settings
from app.core.exceptions import AiNotConfigured


def create_llm() -> BaseChatModel:
    if not settings.llm_model:
        raise AiNotConfigured()

    kwargs = {"temperature": 0.3}
    if settings.llm_api_key:
        kwargs["api_key"] = settings.llm_api_key
    if settings.llm_base_url:
        kwargs["base_url"] = settings.llm_base_url

    return init_chat_model(settings.llm_model, **kwargs)
