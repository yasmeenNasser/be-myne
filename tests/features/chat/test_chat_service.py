# Tests for the chat service. The LLM is mocked: these tests never call OpenAI or cost money.

import asyncio

from app.features.chat import service


def test_answer_sends_profile_and_message_to_llm(monkeypatch):
    captured_messages = []

    async def fake_generate_chat_reply(messages):
        captured_messages.extend(messages)
        return "Yasmeen is a frontend developer."

    # Swap the real LLM call for our fake one, only for this test.
    monkeypatch.setattr(service, "generate_chat_reply", fake_generate_chat_reply)

    reply = asyncio.run(service.answer_recruiter_message("Who is Yasmeen?"))

    assert reply == "Yasmeen is a frontend developer."
    system_message, user_message = captured_messages
    assert system_message["role"] == "system"
    assert "Experian" in system_message["content"]  # profile text was included
    assert user_message == {"role": "user", "content": "Who is Yasmeen?"}


def test_stream_sends_same_messages_and_passes_pieces_through(monkeypatch):
    captured_messages = []

    async def fake_stream_chat_reply(messages):
        captured_messages.extend(messages)
        for piece in ["Yasmeen ", "is a ", "frontend developer."]:
            yield piece

    # Swap the real streaming call for our fake one, only for this test.
    monkeypatch.setattr(service, "stream_chat_reply", fake_stream_chat_reply)

    async def collect():
        return [
            piece async for piece in service.stream_recruiter_answer("Who is Yasmeen?")
        ]

    pieces = asyncio.run(collect())

    # same order, nothing lost
    assert pieces == ["Yasmeen ", "is a ", "frontend developer."]
    # same as non-streamed
    assert captured_messages == service.build_messages("Who is Yasmeen?")
