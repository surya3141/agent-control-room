"""
Guardian Agent - Approval Workflow API
Human-in-the-loop approval management endpoints.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.models import ApprovalRequest, ApprovalStatus
from app.schemas.schemas import ApprovalRequestResponse, ApprovalDecision
from app.services.approval_workflow import ApprovalWorkflowService

router = APIRouter(prefix="/approvals", tags=["Approval Workflow"])


@router.get("/", response_model=list[ApprovalRequestResponse])
async def list_approvals(
    status: Optional[str] = Query(None),
    agent_id: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """List approval requests with optional filters."""
    query = select(ApprovalRequest).order_by(ApprovalRequest.created_at.desc())

    if status:
        query = query.where(ApprovalRequest.status == status)
    if agent_id:
        query = query.where(ApprovalRequest.agent_id == UUID(agent_id))

    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())


@router.get("/pending", response_model=list[ApprovalRequestResponse])
async def get_pending_approvals(
    agent_id: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """Get pending approval requests that need human review."""
    svc = ApprovalWorkflowService(db)
    approvals = await svc.get_pending_approvals(
        agent_id=UUID(agent_id) if agent_id else None,
        limit=limit,
    )
    return approvals


@router.get("/pending/count")
async def get_pending_count(db: AsyncSession = Depends(get_db)):
    """Get the count of pending approvals."""
    svc = ApprovalWorkflowService(db)
    count = await svc.get_pending_count()
    return {"pending_count": count}


@router.get("/{approval_id}", response_model=ApprovalRequestResponse)
async def get_approval(approval_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get a specific approval request by ID."""
    result = await db.execute(
        select(ApprovalRequest).where(ApprovalRequest.id == approval_id)
    )
    approval = result.scalar_one_or_none()
    if not approval:
        raise HTTPException(status_code=404, detail="Approval request not found")
    return approval


@router.post("/{approval_id}/decide", response_model=ApprovalRequestResponse)
async def decide_approval(
    approval_id: UUID,
    decision: ApprovalDecision,
    db: AsyncSession = Depends(get_db),
):
    """
    Submit a decision for an approval request.
    Decisions: approved, rejected, rewritten.
    """
    import uuid as uuid_mod
    # In production, reviewer_id comes from auth token
    reviewer_id = uuid_mod.uuid4()  # Placeholder

    svc = ApprovalWorkflowService(db)
    try:
        approval = await svc.resolve_approval(
            approval_id=approval_id,
            decision=decision.decision,
            reviewer_id=reviewer_id,
            reviewer_notes=decision.reviewer_notes,
            rewritten_payload=decision.rewritten_payload,
        )
        await db.commit()
        await db.refresh(approval)
        return approval
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/expire-pending")
async def expire_pending_approvals(db: AsyncSession = Depends(get_db)):
    """Expire overdue approval requests (admin/system endpoint)."""
    svc = ApprovalWorkflowService(db)
    count = await svc.expire_pending_approvals()
    await db.commit()
    return {"expired_count": count}
