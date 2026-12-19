import json

import anthropic
import httpx
import httpx2
import pytest

from app.core.config import Settings
from app.core.exceptions import LLMError, LLMNotConfiguredError, LLMOutputError
from app.services.job_parsing import split_requirements
from app.services.llm import AnthropicProvider, GeminiProvider, get_llm_provider
from app.services.llm_output import parse_json_object
from app.services.prompts import render_prompt


def test_split_requirements_cleans_bullets_and_dedupes():
    text = (
        "About us\n"
        "- Build REST APIs with Python and FastAPI\n"
        "* Build REST APIs with Python and FastAPI\n"
        "1. Deploy services with Docker on cloud platforms\n"
        "Short line"
    )
    queries = split_requirements(text)
    assert queries[0] == text.strip()  # the whole posting comes first
    assert "Build REST APIs with Python and FastAPI" in queries
    assert queries.count("Build REST APIs with Python and FastAPI") == 1
    assert "Deploy services with Docker on cloud platforms" in queries
    assert "Short line" not in queries


def test_split_requirements_is_capped():
    text = "\n".join(f"Requirement number {i} about backend work" for i in range(40))
    assert len(split_requirements(text, max_queries=5)) == 6


def test_parse_json_object_variants():
    assert parse_json_object('{"a": 1}') == {"a": 1}
    assert parse_json_object('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json_object('Here you go: {"a": 1} Hope it helps') == {"a": 1}
    for bad in ["no json", "{broken", "[1, 2]"]:
        with pytest.raises(LLMOutputError):
            parse_json_object(bad)


def test_render_prompt_never_reprocesses_inserted_text():
    rendered = render_prompt(
        "match",
        job_description="{{evidence}}",
        evidence="SECRET",
        language_name="English",
    )
    assert "{{evidence}}" in rendered  # inserted text is left untouched


def _provider(handler) -> AnthropicProvider:
    client = anthropic.Anthropic(
        api_key="test-key",
        base_url="https://example.test",
        http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
        max_retries=0,
    )
    return AnthropicProvider(api_key="test-key", model="test-model", client=client)


def test_anthropic_provider_returns_text_and_sends_system_prompt():
    seen = {}

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.update(json.loads(request.content))
        return httpx2.Response(
            200,
            json={
                "id": "msg_1",
                "type": "message",
                "role": "assistant",
                "model": "test-model",
                "content": [{"type": "text", "text": "Hello there"}],
                "stop_reason": "end_turn",
                "stop_sequence": None,
                "usage": {"input_tokens": 3, "output_tokens": 2},
            },
        )

    assert _provider(handler).generate("be nice", "hi", max_tokens=50) == "Hello there"
    assert seen["system"] == "be nice"
    assert seen["messages"] == [{"role": "user", "content": "hi"}]
    assert seen["max_tokens"] == 50


def test_anthropic_provider_wraps_api_errors():
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            401,
            json={
                "type": "error",
                "error": {"type": "authentication_error", "message": "bad key"},
            },
        )

    with pytest.raises(LLMError):
        _provider(handler).generate("s", "u")


def _gemini(handler) -> GeminiProvider:
    client = httpx.Client(
        base_url="https://example.test/v1beta",
        headers={"x-goog-api-key": "test-key"},
        transport=httpx.MockTransport(handler),
    )
    return GeminiProvider(api_key="test-key", model="test-model", client=client)


def test_gemini_provider_sends_expected_request_and_returns_text():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["key"] = request.headers["x-goog-api-key"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {"content": {"parts": [{"text": "Hello "}, {"text": "there"}]}}
                ]
            },
        )

    assert _gemini(handler).generate("be nice", "hi", max_tokens=50) == "Hello there"
    assert seen["path"] == "/v1beta/models/test-model:generateContent"
    assert seen["key"] == "test-key"
    assert seen["body"]["system_instruction"]["parts"][0]["text"] == "be nice"
    assert seen["body"]["contents"][0]["parts"][0]["text"] == "hi"
    assert seen["body"]["generationConfig"]["maxOutputTokens"] > 50


def test_gemini_provider_reports_quota_errors():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"error": {"message": "quota"}})

    with pytest.raises(LLMError, match="quota"):
        _gemini(handler).generate("s", "u")


def test_gemini_provider_rejects_empty_or_blocked_answers():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"promptFeedback": {"blockReason": "SAFETY"}})

    with pytest.raises(LLMError):
        _gemini(handler).generate("s", "u")


def test_factory_requires_the_key_of_the_selected_provider(monkeypatch):
    def use(**values):
        monkeypatch.setattr(
            "app.services.llm.get_settings", lambda: Settings(_env_file=None, **values)
        )
        get_llm_provider.cache_clear()

    try:
        use(llm_provider="gemini", gemini_api_key="", anthropic_api_key="sk-ant-unused")
        with pytest.raises(LLMNotConfiguredError):
            get_llm_provider()
        use(llm_provider="gemini", gemini_api_key="key")
        assert isinstance(get_llm_provider(), GeminiProvider)
        use(llm_provider="anthropic", anthropic_api_key="key")
        assert isinstance(get_llm_provider(), AnthropicProvider)
    finally:
        get_llm_provider.cache_clear()
