# Tests for POST /chat. The service is mocked, so no real AI calls happen.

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
