# chat

`POST /chat`: a recruiter sends a message, and the AI replies using only `knowledge/about-me.md`.
`POST /chat/stream`: same request, but the reply arrives piece by piece as Server-Sent Events:
`token` → `{"text": "..."}`, then either `done` → `{}` or `error` → `{"message": "..."}`.
If the AI fails before the first piece, it returns a normal 502 like `/chat`.
See `docs/learning/streaming.md`.

- `router.py`: the HTTP layer (validates input, maps AI failures to a 502 error or an `error` event)
- `service.py`: loads the profile, builds the messages, calls `app/ai/llm.py`
- `prompts.py`: the system prompt that keeps answers grounded in the profile
- `schemas.py`: `ChatRequest` / `ChatResponse` (fe-myne mirrors these)
