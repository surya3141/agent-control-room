"""
Guardian Agent - Policy Management API
CRUD operations for policy rules with versioning and audit trails.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.models import (
    PolicyRule, PolicyStatus, RiskLevel, AuditTrail, AuditEventType,
)
from app.schemas.schemas import (
    PolicyRuleCreate, PolicyRuleUpdate, PolicyRuleResponse,
    PaginatedResponse, PolicyEffectivenessStats,
)
from app.services.policy_engine import PolicyEngine

router = APIRouter(prefix="/policies", tags=["Policy Management"])


@router.get("/", response_model=list[PolicyRuleResponse])
async def list_policies(
    status: Optional[str] = Query(None, description="Filter by status"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
    rule_type: Optional[str] = Query(None, description="Filter by rule_type"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """List all policy rules with optional filters."""
    query = select(PolicyRule).order_by(PolicyRule.created_at.desc())

    if status:
        query = query.where(PolicyRule.status == status)
    if severity:
        query = query.where(PolicyRule.severity == severity)
    if rule_type:
        query = query.where(PolicyRule.rule_type == rule_type)

    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())


@router.get("/{policy_id}", response_model=PolicyRuleResponse)
async def get_policy(policy_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get a specific policy rule by ID."""
    result = await db.execute(select(PolicyRule).where(PolicyRule.id == policy_id))
    policy = result.scalar_one_or_none()
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    return policy


@router.post("/", response_model=PolicyRuleResponse, status_code=201)
async def create_policy(
    data: PolicyRuleCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new policy rule."""
    policy = PolicyRule(
        name=data.name,
        description=data.description,
        rule_type=data.rule_type,
        conditions=data.conditions,
        dsl_expression=data.dsl_expression,
        actions=data.actions,
        target_agent_ids=data.target_agent_ids,
        target_action_types=data.target_action_types,
        severity=RiskLevel(data.severity) if data.severity else RiskLevel.MEDIUM,
        risk_threshold=data.risk_threshold,
        auto_rewrite_enabled=data.auto_rewrite_enabled,
        require_approval_above=data.require_approval_above,
        tags=data.tags,
        status=PolicyStatus.DRAFT,
        version=1,
    )
    db.add(policy)
    await db.flush()

    # Audit trail
    engine = PolicyEngine(db)
    await engine.log_policy_change(
        policy, AuditEventType.POLICY_CREATED,
        state_after={"name": policy.name, "rule_type": policy.rule_type},
    )

    await db.commit()
    await db.refresh(policy)
    return policy


@router.put("/{policy_id}", response_model=PolicyRuleResponse)
async def update_policy(
    policy_id: UUID,
    data: PolicyRuleUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update a policy rule. Increments version automatically."""
    result = await db.execute(select(PolicyRule).where(PolicyRule.id == policy_id))
    policy = result.scalar_one_or_none()
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")

    state_before = {"name": policy.name, "version": policy.version, "status": policy.status.value}

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if field == "severity" and value:
            setattr(policy, field, RiskLevel(value))
        elif field == "status" and value:
            setattr(policy, field, PolicyStatus(value))
        else:
            setattr(policy, field, value)

    policy.version += 1

    state_after = {"name": policy.name, "version": policy.version, "status": policy.status.value}

    engine = PolicyEngine(db)
    await engine.log_policy_change(
        policy, AuditEventType.POLICY_UPDATED,
        state_before=state_before, state_after=state_after,
    )

    await db.commit()
    await db.refresh(policy)
    return policy


@router.post("/{policy_id}/activate", response_model=PolicyRuleResponse)
async def activate_policy(policy_id: UUID, db: AsyncSession = Depends(get_db)):
    """Activate a policy rule."""
    result = await db.execute(select(PolicyRule).where(PolicyRule.id == policy_id))
    policy = result.scalar_one_or_none()
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")

    old_status = policy.status.value
    policy.status = PolicyStatus.ACTIVE

    engine = PolicyEngine(db)
    await engine.log_policy_change(
        policy, AuditEventType.POLICY_ACTIVATED,
        state_before={"status": old_status},
        state_after={"status": "active"},
    )

    await db.commit()
    await db.refresh(policy)
    return policy


@router.post("/{policy_id}/disable", response_model=PolicyRuleResponse)
async def disable_policy(policy_id: UUID, db: AsyncSession = Depends(get_db)):
    """Disable a policy rule."""
    result = await db.execute(select(PolicyRule).where(PolicyRule.id == policy_id))
    policy = result.scalar_one_or_none()
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")

    old_status = policy.status.value
    policy.status = PolicyStatus.DISABLED

    engine = PolicyEngine(db)
    await engine.log_policy_change(
        policy, AuditEventType.POLICY_DISABLED,
        state_before={"status": old_status},
        state_after={"status": "disabled"},
    )

    await db.commit()
    await db.refresh(policy)
    return policy


@router.delete("/{policy_id}", status_code=204)
async def delete_policy(policy_id: UUID, db: AsyncSession = Depends(get_db)):
    """Archive (soft-delete) a policy rule."""
    result = await db.execute(select(PolicyRule).where(PolicyRule.id == policy_id))
    policy = result.scalar_one_or_none()
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")

    policy.status = PolicyStatus.ARCHIVED
    await db.commit()


@router.get("/stats/effectiveness", response_model=list[PolicyEffectivenessStats])
async def get_policy_effectiveness(
    db: AsyncSession = Depends(get_db),
):
    """Get effectiveness stats for active policies."""
    from app.models.models import RiskLog

    policies_result = await db.execute(
        select(PolicyRule).where(PolicyRule.status == PolicyStatus.ACTIVE)
    )
    policies = list(policies_result.scalars().all())

    stats = []
    for policy in policies:
        logs_result = await db.execute(
            select(
                func.count(RiskLog.id).label("total"),
                func.count(RiskLog.id).filter(RiskLog.policy_action_taken == "blocked").label("blocked"),
                func.count(RiskLog.id).filter(RiskLog.policy_action_taken == "rewritten").label("rewritten"),
                func.count(RiskLog.id).filter(RiskLog.policy_action_taken == "require_approval").label("approvals"),
                func.avg(RiskLog.risk_score).label("avg_score"),
            ).where(RiskLog.policy_rule_id == policy.id)
        )
        row = logs_result.one()
        stats.append(PolicyEffectivenessStats(
            policy_id=policy.id,
            policy_name=policy.name,
            total_evaluations=row.total or 0,
            actions_blocked=row.blocked or 0,
            actions_rewritten=row.rewritten or 0,
            approvals_requested=row.approvals or 0,
            avg_risk_score_matched=float(row.avg_score) if row.avg_score else None,
        ))

    return stats
