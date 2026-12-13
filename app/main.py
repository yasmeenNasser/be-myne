from fastapi import FastAPI

from app.features.chat.router import router as chat_router
from app.features.health.router import router as health_router

app = FastAPI(title="Myne Portfolio", version="0.1.0")

app.include_router(health_router)
app.include_router(chat_router)
