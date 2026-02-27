"""
Guardian Agent - FastAPI Application
AI Risk Monitoring & Control System - Main application entry point.
"""

import asyncio
import logging

from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse

from app.config import get_settings
from app.database import init_db, engine
from app.tracing import setup_tracing
from app.services.notifications import manager as ws_manager

# Configure structured logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.add_log_level,
        structlog.dev.ConsoleRenderer(),
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager - startup and shutdown."""
    # ── Startup ──────────────────────────────
    logger.info("Starting Guardian Agent", env=settings.app_env)
    
    # Initialize database tables (dev only; use Alembic in prod)
    if settings.app_env == "development":
        await init_db()
        logger.info("Database tables created")
    
    # Start WebSocket notification listener
    redis_task = asyncio.create_task(ws_manager.start_redis_listener())
    
    logger.info("Guardian Agent started successfully")
    
    yield
    
    # ── Shutdown ─────────────────────────────
    logger.info("Shutting down Guardian Agent")
    await ws_manager.stop_redis_listener()
    redis_task.cancel()
    await engine.dispose()
    logger.info("Shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="Guardian Agent",
    description="""
    **Guardian Agent** — AI Risk Monitoring & Control System
    
    A robust system to oversee agent actions in real time, assess risks,
    and enforce compliance policies.
    
    Features:
    - 🛡️ Real-time agent action monitoring via Redis Streams
    - 🚫 Risk-based action blocking with LLM-powered scoring
    - 👤 Human-in-the-loop approval workflows for high-risk actions
    - 📋 Policy management dashboard with JSON/DSL rule engine
    - ✅ Compliance testing with DeepEval scenarios
    - 📊 Audit trails for all decisions and approvals
    - 🔄 Auto-rewrite of risky actions with periodic rechecks
    - 🔐 Role-based access control (RBAC)
    """,
    version="2.0.0",
    default_response_class=ORJSONResponse,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── Middleware ────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── OpenTelemetry Tracing ────────────────────────────────────

setup_tracing(app=app)

# ── Register API Routers ─────────────────────────────────────

from app.api import (
    agents_router,
    runs_router,
    quality_router,
    replay_router,
    auth_router,
    notifications_router,
    analytics_router,
    dashboard_router,
    policies_router,
    risk_router,
    approvals_router,
    audit_router,
    compliance_router,
)

prefix = settings.api_v1_prefix

app.include_router(auth_router, prefix=prefix)
app.include_router(agents_router, prefix=prefix)
app.include_router(runs_router, prefix=prefix)
app.include_router(quality_router, prefix=prefix)
app.include_router(replay_router, prefix=prefix)
app.include_router(notifications_router, prefix=prefix)
app.include_router(analytics_router, prefix=prefix)
app.include_router(dashboard_router, prefix=prefix)

# Guardian Agent routers
app.include_router(policies_router, prefix=prefix)
app.include_router(risk_router, prefix=prefix)
app.include_router(approvals_router, prefix=prefix)
app.include_router(audit_router, prefix=prefix)
app.include_router(compliance_router, prefix=prefix)


# ── Health Check ─────────────────────────────────────────────

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "guardian-agent"}


@app.get("/ready")
async def readiness_check():
    """Check if all dependencies are ready."""
    checks = {"database": False, "redis": False}
    
    # Check DB
    try:
        from sqlalchemy import text
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception:
        pass
    
    # Check Redis
    try:
        import redis.asyncio as aioredis
        r = aioredis.from_url(settings.redis_url)
        await r.ping()
        await r.close()
        checks["redis"] = True
    except Exception:
        pass
    
    all_ready = all(checks.values())
    return {
        "status": "ready" if all_ready else "degraded",
        "checks": checks,
    }
