# Tests for POST /chat. The service is mocked, so no real AI calls happen.
import json

from fastapi.testclient import TestClient

from app.ai.llm import LLMError
from app.features.chat import router as chat_router
from app.main import app

client = TestClient(app)


def test_chat_returns_reply(monkeypatch):
    async def fake_answer(message):
        return f"echo: {message}"

    monkeypatch.setattr(chat_router, "answer_recruiter_message", fake_answer)

    response = client.post("/chat", json={"message": "  Hello  "})

    assert response.status_code == 200
    assert response.json() == {"reply": "echo: Hello"}  # whitespace was trimmed


def test_chat_rejects_empty_message():
    response = client.post("/chat", json={"message": "   "})

    assert response.status_code == 422  # FastAPI's "validation failed" status


def test_chat_returns_502_when_ai_fails(monkeypatch):
    async def failing_answer(message):
        raise LLMError("The AI service is unavailable right now. Please try again.")

    monkeypatch.setattr(chat_router, "answer_recruiter_message", failing_answer)

    response = client.post("/chat", json={"message": "Hello"})

    assert response.status_code == 502
    assert "unavailable" in response.json()["detail"]


# ---------- POST /chat/stream ----------


def parse_sse(body: str) -> list[tuple[str, dict]]:
    """Turn an SSE response body back into a list of (event name, data) pairs.

    Messages are separated by a blank line; each has an "event:" line and a "data:" line.
    """
    events = []
    for message in body.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in message.split("\n"))
        events.append((lines["event"], json.loads(lines["data"])))
    return events


def test_stream_sends_pieces_then_done(monkeypatch):
    async def fake_stream(message):
        # The second piece includes a paragraph break on purpose.
        for piece in ["Yasmeen ", "has\n\nbuilt"]:
            yield piece

    monkeypatch.setattr(chat_router, "stream_recruiter_answer", fake_stream)

    response = client.post("/chat/stream", json={"message": "Hello"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert parse_sse(response.text) == [
        ("token", {"text": "Yasmeen "}),
        ("token", {"text": "has\n\nbuilt"}),  # the line breaks survived inside the JSON
        ("done", {}),
    ]


def test_stream_sends_error_event_when_ai_fails_midway(monkeypatch):
    async def fake_stream(message):
        yield "Hel"
        raise LLMError("The answer was cut off. Please try again.")

    monkeypatch.setattr(chat_router, "stream_recruiter_answer", fake_stream)

    response = client.post("/chat/stream", json={"message": "Hello"})

    assert response.status_code == 200  # already sent before the failure
    assert parse_sse(response.text) == [
        ("token", {"text": "Hel"}),
        ("error", {"message": "The answer was cut off. Please try again."}),
    ]  # no "done" after an error


def test_stream_returns_502_when_ai_fails_before_first_piece(monkeypatch):
    async def fake_stream(message):
        raise LLMError("The AI service is unavailable right now. Please try again.")
        yield  # never reached, but makes this function a stream like the real one

    monkeypatch.setattr(chat_router, "stream_recruiter_answer", fake_stream)

    response = client.post("/chat/stream", json={"message": "Hello"})

    assert response.status_code == 502
    assert "unavailable" in response.json()["detail"]


def test_stream_rejects_empty_message():
    response = client.post("/chat/stream", json={"message": "   "})

    assert response.status_code == 422
