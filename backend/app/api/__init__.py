from app.api.agents import router as agents_router
from app.api.runs import router as runs_router
from app.api.quality import router as quality_router
from app.api.replay import router as replay_router
from app.api.auth import router as auth_router
from app.api.notifications import router as notifications_router
from app.api.analytics import router as analytics_router
from app.api.dashboard import router as dashboard_router
from app.api.policies import router as policies_router
from app.api.risk import router as risk_router
from app.api.approvals import router as approvals_router
from app.api.audit import router as audit_router
from app.api.compliance import router as compliance_router

__all__ = [
    "agents_router",
    "runs_router",
    "quality_router",
    "replay_router",
    "auth_router",
    "notifications_router",
    "analytics_router",
    "dashboard_router",
    "policies_router",
    "risk_router",
    "approvals_router",
    "audit_router",
    "compliance_router",
]
