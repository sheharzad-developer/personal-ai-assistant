from fastapi import APIRouter

from app.api.routes import approvals, auth, chat, google, memories, tasks, users

# Every endpoint lives under /api, e.g. POST /api/chat.
api_router = APIRouter(prefix="/api")
for module in (auth, users, tasks, chat, approvals, memories, google):
    api_router.include_router(module.router)
