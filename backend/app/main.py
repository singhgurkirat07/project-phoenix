"""
Phoenix AI — FastAPI Application Entry Point (Phase 2)
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import asyncio
from app.api.v1 import v1_router
from app.config import get_settings
from app.database import init_db
from app.utils import PhoenixError, logger, setup_logger
from app.utils.errors import generic_error_handler, phoenix_error_handler
import sys
settings = get_settings()

if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )

print(
    "EVENT LOOP:",
    type(asyncio.get_event_loop_policy()).__name__
)

print(
    "EVENT LOOP:",
    type(asyncio.get_event_loop_policy()).__name__
)
@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──────────────────────────────────────────────────────
    setup_logger(debug=settings.debug)
    settings.ensure_dirs()

    logger.info(f"🔥 Starting {settings.app_name} AI  (Phase 2 — Memory + Tools)")
    logger.info(f"   Env         : {settings.app_env}")
    logger.info(f"   Ollama URL  : {settings.ollama_base_url}")
    logger.info(f"   Default model: {settings.ollama_default_model}")

    await init_db()
    logger.info("   Database    : initialized ✓")

    # Seed default user profile if missing
    from app.database import AsyncSessionLocal
    from app.models import UserProfile
    from sqlalchemy import select
    async with AsyncSessionLocal() as db:
        r = await db.execute(select(UserProfile).where(UserProfile.id == "default"))
        if not r.scalar_one_or_none():
            db.add(UserProfile(id="default"))
            await db.commit()
            logger.info("   User profile: created default ✓")

    # Register all tools (imports trigger self-registration)
    import app.tools  # noqa: F401
    from app.tools import list_tools
    tools = list_tools()
    logger.info(f"   Tools       : {len(tools)} registered ✓")

    # Ollama health
    from app.llm.client import get_ollama_client
    ollama = get_ollama_client()
    if await ollama.health_check():
        models = await ollama.list_models()
        logger.info(f"   Ollama      : connected ✓ ({len(models)} models)")
    else:
        logger.warning(f"   Ollama      : unreachable — run 'ollama serve'")

    logger.info(f"🔥 Phoenix ready → http://localhost:{settings.app_port}/docs")
    yield

    # ── Shutdown ─────────────────────────────────────────────────────
    logger.info("Phoenix shutting down…")


app = FastAPI(
    title="Phoenix AI",
    description="Local-first modular AI operating system — Phase 2",
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(PhoenixError, phoenix_error_handler)
app.add_exception_handler(Exception, generic_error_handler)

app.include_router(v1_router)


@app.get("/", tags=["root"])
async def root():
    return {"name": "Phoenix AI", "version": "2.0.0", "phase": 2, "docs": "/docs"}


@app.get("/health", tags=["root"])
async def health():
    return {"status": "ok"}
