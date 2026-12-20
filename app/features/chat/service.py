# Business logic for the chat feature: turns a recruiter's message into an AI reply.
# Called by app/features/chat/router.py.

from collections.abc import AsyncIterator
from functools import lru_cache
from pathlib import Path

from app.ai.llm import generate_chat_reply, stream_chat_reply
from app.features.chat.prompts import build_recruiter_system_prompt

# repo root / knowledge / about-me.md  (this file is app/features/chat/service.py)
ABOUT_ME_PATH = Path(__file__).resolve().parents[3] / "knowledge" / "about-me.md"


@lru_cache
def load_about_me() -> str:
    # Read once and cached: the file only changes when we redeploy.
    return ABOUT_ME_PATH.read_text(encoding="utf-8")


def build_messages(message: str) -> list[dict[str, str]]:
    """Build the list sent to the AI: the rules + profile first, then the recruiter's message.

    Shared by the normal and streamed replies, so both always send exactly the same thing.
    """
    system_prompt = build_recruiter_system_prompt(load_about_me())
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": message},
    ]


async def answer_recruiter_message(message: str) -> str:
    """Answer one recruiter message in one go, grounded in knowledge/about-me.md."""
    return await generate_chat_reply(build_messages(message))


async def stream_recruiter_answer(message: str) -> AsyncIterator[str]:
    """Same answer as answer_recruiter_message, but handed out piece by piece."""
    async for piece in stream_chat_reply(build_messages(message)):
        yield piece
