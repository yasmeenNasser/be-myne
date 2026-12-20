# HTTP layer for the chat feature: POST /chat and POST /chat/stream.
# Thin on purpose: validate input (Pydantic does it), call the service, return the output.

import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.ai.llm import LLMError
from app.features.chat.schemas import ChatRequest, ChatResponse
from app.features.chat.service import answer_recruiter_message, stream_recruiter_answer

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    try:
        reply = await answer_recruiter_message(request.message)
    except LLMError as error:
        # 502 Bad Gateway = "our server is fine, but the service we depend on failed".
        raise HTTPException(status_code=502, detail=str(error)) from error
    return ChatResponse(reply=reply)


def format_sse(event: str, data: dict) -> str:
    """Turn one event into SSE text: a name line, a data line, then a blank line ("end of message").

    data is sent as JSON so line breaks in the AI's answer can't end the message early.
    """
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.post("/stream")
async def chat_stream(request: ChatRequest) -> StreamingResponse:
    pieces = stream_recruiter_answer(request.message)

    # Wait for the FIRST piece before replying. If the AI fails here, nothing has been
    # sent yet, so we can still answer with a normal 502 (same as POST /chat).
    try:
        first_piece = await anext(pieces)
    except LLMError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    async def event_stream() -> AsyncIterator[str]:
        yield format_sse("token", {"text": first_piece})
        try:
            async for piece in pieces:
                yield format_sse("token", {"text": piece})
        except LLMError as error:
            # The 200 status is already sent, so a failure now becomes an "error" event.
            yield format_sse("error", {"message": str(error)})
            return
        yield format_sse("done", {})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",  # don't let the browser or a proxy cache the stream
            "X-Accel-Buffering": "no",  # stop some hosting servers holding pieces back
        },
    )
