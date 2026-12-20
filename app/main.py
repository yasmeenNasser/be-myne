from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.features.chat.router import router as chat_router
from app.features.health.router import router as health_router

app = FastAPI(title="Myne Portfolio", version="0.1.0")

# CORS: browsers block a page on one origin (the Vue app on :5173) from calling
# an API on another origin (this API on :8000) unless the API says it's allowed.
# This middleware adds those "allowed" headers for the origins listed in settings.
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(chat_router)
