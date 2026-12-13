# Calling an LLM (and keeping it honest)

**What:** An LLM call sends a list of *messages* to the model and gets text back.
- `system` message: the rules and background (our prompt + Yasmeen's profile)
- `user` message: what the recruiter typed

**Grounding / "context stuffing":** we paste `knowledge/about-me.md` into the system prompt
and tell the model to answer *only* from it. This is the simplest form of RAG
("look things up in our own documents first, then answer"). It works while the document is small.
Once there are many documents, real RAG takes over: search for the relevant pieces, then send only those.

**Where it lives:**
- `app/ai/llm.py`: the one place that talks to OpenAI (model, timeout, retries, error handling)
- `app/features/chat/prompts.py`: the prompt text
- `app/features/chat/service.py`: puts the messages together

**Why one LLM file?** It's the same reason the frontend has one shared HTTP client:
switching model or provider (e.g. to Azure OpenAI) means changing one file.

**Model fallback:** `OPENAI_MODELS` in `.env` is a list. `llm.py` tries each model in order and
uses the first one that answers, so one retired or overloaded model doesn't break the chat.
A wrong API key stops right away, because every model would fail the same way.

**Testing:** tests replace `generate_chat_reply` with a fake (`monkeypatch`), so they are fast, free
and give the same result every time.
