"""
Guardian Agent - Risk Monitoring API
Endpoints for agent action logging, risk scoring, and real-time monitoring.
"""

from datetime import datetime, timezone, timedelta
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.config import get_settings
from app.models.models import (
    AgentAction, RiskLog, RiskLevel, ActionDisposition,
    AuditTrail, AuditEventType,
)
from app.schemas.schemas import (
    AgentActionCreate, AgentActionResponse, AgentActionSummary,
    RiskLogResponse, RiskScoreRequest, PaginatedResponse,
    GuardianDashboardStats, RiskDistribution,
)
from app.services.action_monitor import GuardianProcessor, ActionMonitoringService
from app.services.risk_scoring import RiskScoringService

router = APIRouter(prefix="/risk", tags=["Risk Monitoring"])
settings = get_settings()


# ── Agent Action Endpoints ───────────────────────────────────

@router.post("/actions", response_model=AgentActionResponse, status_code=201)
async def log_agent_action(
    data: AgentActionCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Log an agent action and run it through the Guardian pipeline.
    This is the primary ingestion endpoint — actions are scored, evaluated
    against policies, and blocked/approved/rewritten as needed.
    """
    action = AgentAction(
        agent_id=data.agent_id,
        run_id=data.run_id,
        step_id=data.step_id,
        action_type=data.action_type,
        action_description=data.action_description,
        action_payload=data.action_payload,
        target_resource=data.target_resource,
        target_type=data.target_type,
        is_external=data.is_external,
        is_sensitive=data.is_sensitive,
        occurred_at=datetime.now(timezone.utc),
    )
    db.add(action)
    await db.flush()

    # Run through Guardian processor
    openai_key = getattr(settings, "openai_api_key", None)
    processor = GuardianProcessor(db, openai_api_key=openai_key)
    result = processor_result = await processor.process_action(action)

    await db.commit()
    await db.refresh(action)
    return action


@router.get("/actions", response_model=PaginatedResponse)
async def list_agent_actions(
    agent_id: Optional[str] = Query(None),
    action_type: Optional[str] = Query(None),
    disposition: Optional[str] = Query(None),
    risk_level: Optional[str] = Query(None),
    is_external: Optional[bool] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List agent actions with filters and pagination."""
    query = select(AgentAction).order_by(AgentAction.occurred_at.desc())

    if agent_id:
        query = query.where(AgentAction.agent_id == UUID(agent_id))
    if action_type:
        query = query.where(AgentAction.action_type == action_type)
    if disposition:
        query = query.where(AgentAction.disposition == disposition)
    if risk_level:
        query = query.where(AgentAction.risk_level == risk_level)
    if is_external is not None:
        query = query.where(AgentAction.is_external == is_external)

    # Count
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # Paginate
    offset = (page - 1) * page_size
    items_result = await db.execute(query.offset(offset).limit(page_size))
    items = list(items_result.scalars().all())

    return PaginatedResponse(
        items=[AgentActionSummary.model_validate(a) for a in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get("/actions/{action_id}", response_model=AgentActionResponse)
async def get_agent_action(action_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get detailed information about a specific agent action."""
    result = await db.execute(select(AgentAction).where(AgentAction.id == action_id))
    action = result.scalar_one_or_none()
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    return action


@router.get("/actions/{action_id}/logs", response_model=list[RiskLogResponse])
async def get_action_risk_logs(action_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get all risk scoring logs for an action."""
    result = await db.execute(
        select(RiskLog).where(RiskLog.action_id == action_id).order_by(RiskLog.scored_at.desc())
    )
    return list(result.scalars().all())


# ── Risk Scoring Endpoints ───────────────────────────────────

@router.post("/score", response_model=RiskLogResponse)
async def score_action(
    data: RiskScoreRequest,
    db: AsyncSession = Depends(get_db),
):
    """Manually trigger risk scoring for an action."""
    result = await db.execute(select(AgentAction).where(AgentAction.id == data.action_id))
    action = result.scalar_one_or_none()
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")

    openai_key = getattr(settings, "openai_api_key", None)
    scorer = RiskScoringService(db, openai_api_key=openai_key)
    risk_log = await scorer.score_action(action, force_llm=data.force_rescore)

    await db.commit()
    await db.refresh(risk_log)
    return risk_log


# ── Risk Statistics ──────────────────────────────────────────

@router.get("/stats", response_model=GuardianDashboardStats)
async def get_guardian_stats(db: AsyncSession = Depends(get_db)):
    """Get Guardian Agent dashboard statistics."""
    from app.models.models import PolicyRule, PolicyStatus, ApprovalRequest, ApprovalStatus

    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)

    # Actions stats
    actions_result = await db.execute(
        select(
            func.count(AgentAction.id).label("total"),
            func.avg(AgentAction.risk_score).label("avg_score"),
            func.count(AgentAction.id).filter(
                and_(AgentAction.risk_level.in_([RiskLevel.HIGH, RiskLevel.CRITICAL]),
                     AgentAction.occurred_at >= cutoff)
            ).label("high_risk"),
            func.count(AgentAction.id).filter(
                and_(AgentAction.disposition == ActionDisposition.BLOCKED,
                     AgentAction.occurred_at >= cutoff)
            ).label("blocked"),
            func.count(AgentAction.id).filter(
                and_(AgentAction.disposition == ActionDisposition.REWRITTEN,
                     AgentAction.occurred_at >= cutoff)
            ).label("rewritten"),
        )
    )
    actions_row = actions_result.one()

    # Pending approvals
    pending_result = await db.execute(
        select(func.count(ApprovalRequest.id)).where(
            ApprovalRequest.status == ApprovalStatus.PENDING
        )
    )
    pending_approvals = pending_result.scalar() or 0

    # Active policies
    policies_result = await db.execute(
        select(func.count(PolicyRule.id)).where(PolicyRule.status == PolicyStatus.ACTIVE)
    )
    active_policies = policies_result.scalar() or 0

    return GuardianDashboardStats(
        total_actions_monitored=actions_row.total or 0,
        actions_blocked_24h=actions_row.blocked or 0,
        actions_pending_approval=pending_approvals,
        avg_risk_score_24h=float(actions_row.avg_score) if actions_row.avg_score else None,
        high_risk_actions_24h=actions_row.high_risk or 0,
        active_policies=active_policies,
        compliance_score=None,  # Computed from DeepEval results
        total_rewrites_24h=actions_row.rewritten or 0,
    )


@router.get("/distribution", response_model=list[RiskDistribution])
async def get_risk_distribution(
    hours: int = Query(24, ge=1, le=720),
    db: AsyncSession = Depends(get_db),
):
    """Get risk level distribution for the specified time window."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)

    result = await db.execute(
        select(
            AgentAction.risk_level,
            func.count(AgentAction.id).label("count"),
        ).where(
            AgentAction.occurred_at >= cutoff,
            AgentAction.risk_level.isnot(None),
        ).group_by(AgentAction.risk_level)
    )
    rows = result.all()

    total = sum(r.count for r in rows) or 1
    return [
        RiskDistribution(
            risk_level=r.risk_level.value if r.risk_level else "unknown",
            count=r.count,
            percentage=round(r.count / total * 100, 1),
        )
        for r in rows
    ]


# ── Real-Time Stream Info ────────────────────────────────────

@router.get("/stream/info")
async def get_stream_info():
    """Get Redis Stream status for real-time monitoring."""
    monitor = ActionMonitoringService()
    try:
        info = await monitor.get_stream_info()
        return info
    finally:
        await monitor.close()


@router.get("/stream/recent")
async def get_recent_stream_actions(count: int = Query(50, ge=1, le=200)):
    """Get recent actions from the Redis Stream."""
    monitor = ActionMonitoringService()
    try:
        actions = await monitor.get_recent_actions(count)
        return actions
    finally:
        await monitor.close()
