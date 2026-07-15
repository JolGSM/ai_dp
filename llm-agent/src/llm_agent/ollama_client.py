import json
import logging
from typing import Optional

import httpx

from .config import settings
from .exceptions import AiNotConfigured, AiServiceUnavailable

logger = logging.getLogger(__name__)


class OllamaClient:
    def __init__(self):
        self.base_url = settings.ollama_base_url
        self.model = settings.ollama_model
        self.timeout = settings.ollama_timeout_sec

    async def generate(self, system_prompt: str, user_message: str) -> str:
        """Generate text using Ollama with JSON format constraint."""
        if not self.base_url or not self.model:
            logger.error("Ollama configuration missing")
            raise AiNotConfigured("Ollama base URL or model not configured")

        logger.debug(f"Calling Ollama: model={self.model}, timeout={self.timeout}s")

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            "stream": False,
            "format": "json",
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                content = data.get("message", {}).get("content", "")
                logger.debug(f"Ollama response received: {len(content)} chars")
                return content
        except httpx.ConnectError as e:
            raise AiServiceUnavailable(f"Cannot connect to Ollama: {str(e)}")
        except httpx.TimeoutException as e:
            raise AiServiceUnavailable(f"Ollama request timed out: {str(e)}")
        except httpx.HTTPStatusError as e:
            raise AiServiceUnavailable(f"Ollama returned error: {e.response.status_code}")
        except Exception as e:
            raise AiServiceUnavailable(f"Ollama service error: {str(e)}")


_ollama_client: Optional[OllamaClient] = None


def get_ollama_client() -> OllamaClient:
    global _ollama_client
    if _ollama_client is None:
        _ollama_client = OllamaClient()
    return _ollama_client
