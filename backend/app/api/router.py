from fastapi import APIRouter

from app.api.routes import agent, approvals, auth, conversations, google, memories, tasks, users

# Every endpoint lives under /api, e.g. POST /api/agent/chat.
api_router = APIRouter(prefix="/api")
for module in (auth, users, conversations, agent, approvals, tasks, memories, google):
    api_router.include_router(module.router)
