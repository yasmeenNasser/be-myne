# Business logic for the chat feature: turns a recruiter's message into an AI reply.
# Called by app/features/chat/router.py.

from functools import lru_cache
from pathlib import Path

from app.ai.llm import generate_chat_reply
from app.features.chat.prompts import build_recruiter_system_prompt

# repo root / knowledge / about-me.md  (this file is app/features/chat/service.py)
ABOUT_ME_PATH = Path(__file__).resolve().parents[3] / "knowledge" / "about-me.md"


@lru_cache
def load_about_me() -> str:
    # Read once and cached: the file only changes when we redeploy.
    return ABOUT_ME_PATH.read_text(encoding="utf-8")


async def answer_recruiter_message(message: str) -> str:
    """Answer one recruiter message, grounded in knowledge/about-me.md."""
    system_prompt = build_recruiter_system_prompt(load_about_me())
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": message},
    ]
    return await generate_chat_reply(messages)
