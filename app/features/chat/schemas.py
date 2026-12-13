# Request/response shapes for POST /chat.
# The frontend (fe-myne) should mirror these in its chat types.ts.

from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    # Trim spaces first, so a message of only spaces fails min_length.
    model_config = ConfigDict(str_strip_whitespace=True)

    message: str = Field(
        min_length=1,
        max_length=2000,  # keeps requests (and OpenAI costs) bounded
        examples=["What kind of projects has Yasmeen worked on?"],
    )


class ChatResponse(BaseModel):
    reply: str
