"""Phoenix AI — API v1 Router (Phase 7: Browser + Email + Calendar)"""
from fastapi import APIRouter
from .chat import router as chat_router
from .agents import router as agents_router
from .memory import router as memory_router
from .tools import router as tools_router
from .settings import router as settings_router
from .knowledge import router as knowledge_router
from .projects import router as projects_router
from .tasks import router as tasks_router
from .notes import router as notes_router
from .goals import router as goals_router
from .search import router as search_router
from .voice import router as voice_router
from .browser import router as browser_router
from .email import router as email_router
from .calendar import router as calendar_router

v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(chat_router)
v1_router.include_router(agents_router)
v1_router.include_router(memory_router)
v1_router.include_router(tools_router)
v1_router.include_router(settings_router)
v1_router.include_router(knowledge_router)
v1_router.include_router(projects_router)
v1_router.include_router(tasks_router)
v1_router.include_router(notes_router)
v1_router.include_router(goals_router)
v1_router.include_router(search_router)
v1_router.include_router(voice_router)
v1_router.include_router(browser_router)
v1_router.include_router(email_router)
v1_router.include_router(calendar_router)
