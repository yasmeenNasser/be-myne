# Tests for app/ai/llm.py. OpenAI is replaced by a fake client: no real API calls.

import asyncio
import logging
from types import SimpleNamespace

import httpx
import openai
import pytest

from app.ai import llm
from app.core.config import Settings

MESSAGES = [{"role": "user", "content": "Hi"}]


def make_openai_error(error_class, status_code, code):
    """Build an error that looks exactly like the one OpenAI's SDK raises."""
    fake_response = httpx.Response(
        status_code,
        request=httpx.Request("POST", "https://api.openai.com/v1/chat/completions"),
    )
    return error_class("fake error", response=fake_response, body={"code": code})


def use_fake_openai(monkeypatch, models, results_by_model):
    """Swap in fake settings and a fake client.

    results_by_model maps a model name to either reply text or an error to raise.
    Returns the list of models that were called, in order.
    """
    called_models = []

    async def fake_create(model, messages):
        called_models.append(model)
        result = results_by_model[model]
        if isinstance(result, Exception):
            raise result
        message = SimpleNamespace(content=result)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=fake_create))
    )
    monkeypatch.setattr(llm, "get_openai_client", lambda: fake_client)
    monkeypatch.setattr(
        llm,
        "get_settings",
        lambda: Settings(openai_api_key="test-key", openai_models=models),
    )
    return called_models


def test_falls_back_to_next_model_when_first_is_retired(monkeypatch, caplog):
    retired = make_openai_error(openai.NotFoundError, 404, "model_not_found")
    called_models = use_fake_openai(
        monkeypatch,
        models=["gpt-5-mini", "gpt-4.1-mini"],
        results_by_model={"gpt-5-mini": retired, "gpt-4.1-mini": "Hello!"},
    )

    with caplog.at_level(logging.ERROR):
        reply = asyncio.run(llm.generate_chat_reply(MESSAGES))

    assert reply == "Hello!"
    assert called_models == ["gpt-5-mini", "gpt-4.1-mini"]
    # The failure of the first model is still logged, so we notice and fix .env.
    assert "status=404" in caplog.text
    assert "code=model_not_found" in caplog.text
    assert "model=gpt-5-mini" in caplog.text


def test_raises_llm_error_when_every_model_fails(monkeypatch):
    retired = make_openai_error(openai.NotFoundError, 404, "model_not_found")
    called_models = use_fake_openai(
        monkeypatch,
        models=["model-a", "model-b"],
        results_by_model={"model-a": retired, "model-b": retired},
    )

    with pytest.raises(llm.LLMError):
        asyncio.run(llm.generate_chat_reply(MESSAGES))

    assert called_models == ["model-a", "model-b"]


def test_wrong_api_key_stops_without_trying_other_models(monkeypatch):
    bad_key = make_openai_error(openai.AuthenticationError, 401, "invalid_api_key")
    called_models = use_fake_openai(
        monkeypatch,
        models=["model-a", "model-b"],
        results_by_model={"model-a": bad_key, "model-b": "never used"},
    )

    with pytest.raises(llm.LLMError):
        asyncio.run(llm.generate_chat_reply(MESSAGES))

    assert called_models == ["model-a"]  # model-b was never tried


def test_empty_models_list_is_rejected():
    # A typo like OPENAI_MODELS=[] should fail loudly at startup, not on the first chat.
    with pytest.raises(ValueError):
        Settings(openai_api_key="test-key", openai_models=[])
