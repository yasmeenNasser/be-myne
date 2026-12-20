# The ONLY place in the app that talks to the LLM provider (OpenAI).
# Features call generate_chat_reply(); models, timeout, retries and fallback are set here once.

import logging
from collections.abc import AsyncIterator
from functools import lru_cache

import openai
from openai import AsyncOpenAI

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class LLMError(Exception):
    """Raised when the AI provider fails, so callers don't depend on OpenAI's own error types."""


@lru_cache
def get_openai_client() -> AsyncOpenAI:
    # Created once and reused: the client keeps a connection pool, like a shared axios instance.
    settings = get_settings()
    return AsyncOpenAI(
        api_key=settings.openai_api_key.get_secret_value(),
        timeout=settings.openai_timeout_seconds,
        # The SDK retries short network hiccups once. We keep this low because
        # we also fall back to other models, and the user is waiting for a reply.
        max_retries=1,
    )


def _log_llm_failure(error: openai.APIError, model: str) -> None:
    # Log the error type, HTTP status and OpenAI's short error code (e.g. "model_not_found")
    # so failures are easy to debug. Never log the request (user data) or the full error
    # message (for a wrong key it includes part of the key).
    logger.error(
        "OpenAI request failed: %s (status=%s, code=%s, model=%s)",
        type(error).__name__,
        getattr(error, "status_code", None),
        getattr(error, "code", None),
        model,
    )


async def generate_chat_reply(messages: list[dict[str, str]]) -> str:
    """Send chat messages ({"role": ..., "content": ...}) and return the reply text.

    Tries each model in settings.openai_models in order (fallback), and returns
    the first good reply. Raises LLMError if every model fails.
    """
    settings = get_settings()
    client = get_openai_client()

    for model in settings.openai_models:
        try:
            response = await client.chat.completions.create(
                model=model,
                messages=messages,
            )
        except openai.AuthenticationError as error:
            # Wrong or missing API key: every model would fail the same way, so stop now.
            _log_llm_failure(error, model)
            break
        except openai.APIError as error:
            # Anything else (model retired, rate limit, timeout, server error): try the next model.
            _log_llm_failure(error, model)
            continue

        reply = response.choices[0].message.content
        if reply:
            return reply
        logger.warning("Model %s returned an empty reply, trying the next model", model)

    raise LLMError("The AI service is unavailable right now. Please try again.")


async def stream_chat_reply(messages: list[dict[str, str]]) -> AsyncIterator[str]:
    """Send chat messages and hand back the reply in small pieces as they arrive.

    Same fallback idea as generate_chat_reply, with one extra rule: we can only
    switch to the next model if NOTHING has been sent yet. Once the user has seen
    part of an answer, a failure raises LLMError instead.
    """
    settings = get_settings()
    client = get_openai_client()

    for model in settings.openai_models:
        # Tracks whether this model has already sent text to the user.
        sent_anything = False
        try:
            # stream=True: OpenAI sends the answer in small pieces instead of all at once.
            stream = await client.chat.completions.create(
                model=model,
                messages=messages,
                stream=True,
            )
            # "async with" closes the OpenAI connection as soon as we stop reading,
            # e.g. when the recruiter closes the chat, so we don't pay for unread words.
            async with stream:
                async for chunk in stream:
                    # Some chunks carry no text (e.g. the very last "finished" chunk), so skip them.
                    if not chunk.choices:
                        continue
                    text = chunk.choices[0].delta.content
                    if text:
                        sent_anything = True
                        yield text  # hand this piece out, then pause until asked for the next one
        except openai.AuthenticationError as error:
            # Wrong or missing API key: every model would fail the same way, so stop now.
            _log_llm_failure(error, model)
            break
        except openai.APIError as error:
            _log_llm_failure(error, model)
            if sent_anything:
                # Half an answer is already on screen, so switching models would glue
                # two different answers together. Report the failure instead.
                raise LLMError("The answer was cut off. Please try again.") from error
            # Nothing sent yet, so trying the next model is still safe.
            continue

        if sent_anything:
            return  # finished normally
        logger.warning("Model %s returned an empty reply, trying the next model", model)

    raise LLMError("The AI service is unavailable right now. Please try again.")
