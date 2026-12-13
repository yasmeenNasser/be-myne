# HTTP layer for the chat feature: POST /chat.
# Thin on purpose: validate input (Pydantic does it), call the service, return the output.

from fastapi import APIRouter, HTTPException

from app.ai.llm import LLMError
from app.features.chat.schemas import ChatRequest, ChatResponse
from app.features.chat.service import answer_recruiter_message

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    try:
        reply = await answer_recruiter_message(request.message)
    except LLMError as error:
        # 502 Bad Gateway = "our server is fine, but the service we depend on failed".
        raise HTTPException(status_code=502, detail=str(error)) from error
    return ChatResponse(reply=reply)
