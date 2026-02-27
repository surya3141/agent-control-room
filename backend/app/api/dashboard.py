"""
Dashboard API endpoints.
Provides aggregate statistics for the frontend dashboard.
"""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.models import Agent, AgentRun, QualityCheck, RunStatus
from app.schemas.schemas import DashboardStats

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(db: AsyncSession = Depends(get_db)):
    """Get aggregate dashboard statistics."""
    now = datetime.now(timezone.utc)
    day_ago = now - timedelta(days=1)
    
    # Total agents
    agents_result = await db.execute(select(func.count(Agent.id)))
    total_agents = agents_result.scalar() or 0
    
    # Total runs
    runs_result = await db.execute(select(func.count(AgentRun.id)))
    total_runs = runs_result.scalar() or 0
    
    # Active runs
    active_result = await db.execute(
        select(func.count(AgentRun.id)).where(
            AgentRun.status.in_([RunStatus.RUNNING, RunStatus.PENDING])
        )
    )
    active_runs = active_result.scalar() or 0
    
    # Failed runs in 24h
    failed_24h_result = await db.execute(
        select(func.count(AgentRun.id)).where(
            and_(
                AgentRun.status == RunStatus.FAILED,
                AgentRun.created_at >= day_ago,
            )
        )
    )
    failed_runs_24h = failed_24h_result.scalar() or 0
    
    # Cost and tokens in 24h
    cost_result = await db.execute(
        select(
            func.coalesce(func.sum(AgentRun.total_cost_usd), 0),
            func.coalesce(func.sum(AgentRun.total_tokens), 0),
        ).where(AgentRun.created_at >= day_ago)
    )
    cost_row = cost_result.one()
    total_cost_24h = float(cost_row[0])
    total_tokens_24h = int(cost_row[1])
    
    # Average quality score
    quality_result = await db.execute(
        select(func.avg(QualityCheck.overall_score))
        .where(QualityCheck.overall_score.isnot(None))
    )
    avg_quality_score = quality_result.scalar()
    if avg_quality_score is not None:
        avg_quality_score = round(float(avg_quality_score), 4)
    
    # Success rate
    completed_result = await db.execute(
        select(func.count(AgentRun.id)).where(
            AgentRun.status == RunStatus.COMPLETED
        )
    )
    completed_runs = completed_result.scalar() or 0
    success_rate = (completed_runs / total_runs * 100) if total_runs > 0 else 0.0
    
    return DashboardStats(
        total_agents=total_agents,
        total_runs=total_runs,
        active_runs=active_runs,
        failed_runs_24h=failed_runs_24h,
        total_cost_24h=total_cost_24h,
        total_tokens_24h=total_tokens_24h,
        avg_quality_score=avg_quality_score,
        success_rate=round(success_rate, 2),
    )


@router.get("/recent-runs")
async def get_recent_runs(
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    """Get most recent runs for dashboard feed."""
    result = await db.execute(
        select(AgentRun)
        .order_by(AgentRun.created_at.desc())
        .limit(limit)
    )
    runs = result.scalars().all()
    
    return [
        {
            "id": str(r.id),
            "agent_id": str(r.agent_id),
            "status": r.status.value if hasattr(r.status, 'value') else r.status,
            "trigger": r.trigger,
            "total_tokens": r.total_tokens,
            "total_cost_usd": r.total_cost_usd,
            "duration_ms": r.duration_ms,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "error_message": r.error_message[:100] if r.error_message else None,
        }
        for r in runs
    ]


@router.get("/status-distribution")
async def get_status_distribution(db: AsyncSession = Depends(get_db)):
    """Get run status distribution for pie chart."""
    result = await db.execute(
        select(
            AgentRun.status,
            func.count(AgentRun.id).label("count"),
        ).group_by(AgentRun.status)
    )
    rows = result.all()
    
    return [
        {
            "status": row.status.value if hasattr(row.status, 'value') else row.status,
            "count": row.count,
        }
        for row in rows
    ]
