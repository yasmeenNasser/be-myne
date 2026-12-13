# chat

`POST /chat`: a recruiter sends a message, and the AI replies using only `knowledge/about-me.md`.

- `router.py`: the HTTP layer (validates input, maps AI failures to a 502 error)
- `service.py`: loads the profile, builds the messages, calls `app/ai/llm.py`
- `prompts.py`: the system prompt that keeps answers grounded in the profile
- `schemas.py`: `ChatRequest` / `ChatResponse` (fe-myne mirrors these)
