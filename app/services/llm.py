from functools import lru_cache
from typing import Protocol

import anthropic
import httpx

from app.core.config import get_settings
from app.core.exceptions import LLMError, LLMNotConfiguredError

DEFAULT_MODELS = {"gemini": "gemini-3.8-flash", "anthropic": "claude-sonnet-5-5"}
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
# Gemini "thinking" models spend part of the output budget on internal reasoning.
THINKING_HEADROOM = 2048


class LLMProvider(Protocol):
    def generate(self, system: str, user: str, max_tokens: int = 2000) -> str: ...


class AnthropicProvider:
    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: float = 60.0,
        client: anthropic.Anthropic | None = None,
    ) -> None:
        self._model = model
        self._client = client or anthropic.Anthropic(
            api_key=api_key, timeout=timeout, max_retries=2
        )

    def generate(self, system: str, user: str, max_tokens: int = 2000) -> str:
        try:
            message = self._client.messages.create(
                model=self._model,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
        except anthropic.APIError as exc:
            raise LLMError(f"The LLM request failed ({type(exc).__name__}).") from exc
        return "".join(block.text for block in message.content if block.type == "text")


class GeminiProvider:
    """Google Gemini through its REST API (free tier available in Google AI Studio)."""

    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: float = 60.0,
        client: httpx.Client | None = None,
    ) -> None:
        self._model = model
        self._client = client or httpx.Client(
            base_url=GEMINI_BASE_URL,
            headers={"x-goog-api-key": api_key},
            timeout=timeout,
        )

    def generate(self, system: str, user: str, max_tokens: int = 2000) -> str:
        payload = {
            "system_instruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"maxOutputTokens": max_tokens + THINKING_HEADROOM},
        }
        try:
            response = self._client.post(
                f"/models/{self._model}:generateContent", json=payload
            )
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status == 429:
                raise LLMError(
                    "LLM quota reached (HTTP 429). Wait a minute and retry."
                ) from exc
            raise LLMError(f"The LLM request failed (HTTP {status}).") from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise LLMError(
                "The LLM request failed (network error or invalid response)."
            ) from exc

        candidates = data.get("candidates") or [{}]
        parts = (candidates[0].get("content") or {}).get("parts") or []
        text = "".join(part.get("text", "") for part in parts)
        if not text.strip():
            raise LLMError(
                "The model returned an empty answer (it may have been blocked)."
            )
        return text


@lru_cache
def get_llm_provider() -> LLMProvider:
    settings = get_settings()
    model = settings.llm_model or DEFAULT_MODELS[settings.llm_provider]
    if settings.llm_provider == "gemini":
        if not settings.gemini_api_key:
            raise LLMNotConfiguredError("GEMINI_API_KEY is not set.")
        return GeminiProvider(
            settings.gemini_api_key, model, settings.llm_timeout_seconds
        )
    if not settings.anthropic_api_key:
        raise LLMNotConfiguredError("ANTHROPIC_API_KEY is not set.")
    return AnthropicProvider(
        settings.anthropic_api_key, model, settings.llm_timeout_seconds
    )
