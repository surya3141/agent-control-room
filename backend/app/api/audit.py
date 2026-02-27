"""
Guardian Agent - Audit Trail API
Comprehensive audit log access for all guardian decisions and actions.
"""

from datetime import datetime, timezone, timedelta
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.models import AuditTrail, AuditEventType
from app.schemas.schemas import AuditTrailResponse, PaginatedResponse

router = APIRouter(prefix="/audit", tags=["Audit Trail"])


@router.get("/", response_model=PaginatedResponse)
async def list_audit_entries(
    event_type: Optional[str] = Query(None),
    agent_id: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    hours: Optional[int] = Query(None, ge=1, le=720),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """List audit trail entries with comprehensive filtering."""
    query = select(AuditTrail).order_by(AuditTrail.occurred_at.desc())

    if event_type:
        query = query.where(AuditTrail.event_type == event_type)
    if agent_id:
        query = query.where(AuditTrail.agent_id == UUID(agent_id))
    if user_id:
        query = query.where(AuditTrail.user_id == UUID(user_id))
    if source:
        query = query.where(AuditTrail.source == source)
    if hours:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        query = query.where(AuditTrail.occurred_at >= cutoff)

    # Count
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # Paginate
    offset = (page - 1) * page_size
    items_result = await db.execute(query.offset(offset).limit(page_size))
    items = list(items_result.scalars().all())

    return PaginatedResponse(
        items=[AuditTrailResponse.model_validate(a) for a in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get("/{audit_id}", response_model=AuditTrailResponse)
async def get_audit_entry(audit_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get a specific audit trail entry."""
    result = await db.execute(select(AuditTrail).where(AuditTrail.id == audit_id))
    entry = result.scalar_one_or_none()
    if not entry:
        raise HTTPException(status_code=404, detail="Audit entry not found")
    return entry


@router.get("/action/{action_id}", response_model=list[AuditTrailResponse])
async def get_audit_for_action(action_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get all audit entries related to a specific action."""
    result = await db.execute(
        select(AuditTrail)
        .where(AuditTrail.action_id == action_id)
        .order_by(AuditTrail.occurred_at.asc())
    )
    return list(result.scalars().all())


@router.get("/agent/{agent_id}", response_model=list[AuditTrailResponse])
async def get_audit_for_agent(
    agent_id: UUID,
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
):
    """Get recent audit entries for a specific agent."""
    result = await db.execute(
        select(AuditTrail)
        .where(AuditTrail.agent_id == agent_id)
        .order_by(AuditTrail.occurred_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


@router.get("/stats/summary")
async def get_audit_summary(
    hours: int = Query(24, ge=1, le=720),
    db: AsyncSession = Depends(get_db),
):
    """Get a summary of audit events in the time window."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)

    result = await db.execute(
        select(
            AuditTrail.event_type,
            func.count(AuditTrail.id).label("count"),
        ).where(
            AuditTrail.occurred_at >= cutoff
        ).group_by(AuditTrail.event_type)
    )
    rows = result.all()

    return {
        "time_window_hours": hours,
        "events": [
            {"event_type": r.event_type.value if hasattr(r.event_type, 'value') else r.event_type, "count": r.count}
            for r in rows
        ],
        "total_events": sum(r.count for r in rows),
    }
