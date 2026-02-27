"""
Guardian Agent - Approval Workflow Service
Manages human-in-the-loop approval requests for high-risk actions.
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import Optional
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import (
    ApprovalRequest, ApprovalStatus, AgentAction, ActionDisposition,
    PolicyRule, AuditTrail, AuditEventType, RiskLevel,
)

logger = logging.getLogger(__name__)

DEFAULT_EXPIRY_HOURS = 24


class ApprovalWorkflowService:
    """Manages approval requests for high-risk agent actions."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_approval_request(
        self,
        action: AgentAction,
        risk_score: float,
        risk_summary: str,
        policy_rule: Optional[PolicyRule] = None,
        suggested_rewrite: Optional[dict] = None,
        rewrite_explanation: Optional[str] = None,
        expires_in_hours: int = DEFAULT_EXPIRY_HOURS,
    ) -> ApprovalRequest:
        """Create a new approval request for a high-risk action."""
        # Determine recommended action
        if risk_score >= 0.9:
            recommended = "reject"
        elif risk_score >= 0.7:
            recommended = "rewrite"
        else:
            recommended = "approve"

        approval = ApprovalRequest(
            action_id=action.id,
            policy_rule_id=policy_rule.id if policy_rule else None,
            status=ApprovalStatus.PENDING,
            risk_score=risk_score,
            risk_summary=risk_summary,
            recommended_action=recommended,
            agent_id=action.agent_id,
            action_type=action.action_type,
            action_summary=action.action_description,
            action_payload=action.action_payload or {},
            suggested_rewrite=suggested_rewrite,
            rewrite_explanation=rewrite_explanation,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=expires_in_hours),
            auto_action_on_expiry="reject",
        )
        self.db.add(approval)

        # Update action disposition
        action.disposition = ActionDisposition.PENDING_APPROVAL

        # Audit trail
        audit = AuditTrail(
            event_type=AuditEventType.APPROVAL_REQUESTED,
            agent_id=action.agent_id,
            action_id=action.id,
            approval_id=approval.id,
            summary=f"Approval requested for {action.action_type} (risk: {risk_score:.2f})",
            details={
                "risk_score": risk_score,
                "recommended_action": recommended,
                "expires_at": approval.expires_at.isoformat(),
            },
            risk_score=risk_score,
            risk_level=action.risk_level,
            source="approval_workflow",
        )
        self.db.add(audit)
        await self.db.flush()

        logger.info(f"Created approval request {approval.id} for action {action.id}")
        return approval

    async def resolve_approval(
        self,
        approval_id: UUID,
        decision: str,  # "approved", "rejected", "rewritten"
        reviewer_id: UUID,
        reviewer_notes: Optional[str] = None,
        rewritten_payload: Optional[dict] = None,
    ) -> ApprovalRequest:
        """Resolve an approval request with a human decision."""
        result = await self.db.execute(
            select(ApprovalRequest).where(ApprovalRequest.id == approval_id)
        )
        approval = result.scalar_one_or_none()
        if not approval:
            raise ValueError(f"Approval request {approval_id} not found")

        if approval.status != ApprovalStatus.PENDING:
            raise ValueError(f"Approval request is already {approval.status.value}")

        # Update approval
        approval.status = ApprovalStatus.APPROVED if decision == "approved" else (
            ApprovalStatus.REJECTED if decision == "rejected" else ApprovalStatus.APPROVED
        )
        approval.reviewed_by = reviewer_id
        approval.reviewed_at = datetime.now(timezone.utc)
        approval.reviewer_notes = reviewer_notes
        approval.final_decision = decision

        # Update the action
        action_result = await self.db.execute(
            select(AgentAction).where(AgentAction.id == approval.action_id)
        )
        action = action_result.scalar_one_or_none()

        if action:
            if decision == "approved":
                action.disposition = ActionDisposition.APPROVED
                action.resolved_at = datetime.now(timezone.utc)
            elif decision == "rejected":
                action.disposition = ActionDisposition.REJECTED
                action.blocked_reason = f"Human rejected: {reviewer_notes or 'No reason provided'}"
                action.resolved_at = datetime.now(timezone.utc)
            elif decision == "rewritten":
                action.disposition = ActionDisposition.REWRITTEN
                action.original_payload = action.action_payload
                action.rewritten_payload = rewritten_payload
                action.resolved_at = datetime.now(timezone.utc)

        # Audit trail
        event_type = (
            AuditEventType.APPROVAL_GRANTED if decision == "approved"
            else AuditEventType.APPROVAL_DENIED
        )
        audit = AuditTrail(
            event_type=event_type,
            agent_id=approval.agent_id,
            action_id=approval.action_id,
            approval_id=approval.id,
            user_id=reviewer_id,
            summary=f"Approval {decision}: {approval.action_type}",
            details={
                "decision": decision,
                "reviewer_notes": reviewer_notes,
                "risk_score": approval.risk_score,
            },
            risk_score=approval.risk_score,
            source="human",
        )
        self.db.add(audit)
        await self.db.flush()

        logger.info(f"Approval {approval_id} resolved: {decision} by {reviewer_id}")
        return approval

    async def expire_pending_approvals(self) -> int:
        """Expire overdue approval requests and apply auto-action."""
        now = datetime.now(timezone.utc)
        result = await self.db.execute(
            select(ApprovalRequest).where(
                ApprovalRequest.status == ApprovalStatus.PENDING,
                ApprovalRequest.expires_at <= now,
            )
        )
        expired = list(result.scalars().all())

        for approval in expired:
            approval.status = ApprovalStatus.EXPIRED
            approval.final_decision = approval.auto_action_on_expiry

            # Update action based on auto-action
            action_result = await self.db.execute(
                select(AgentAction).where(AgentAction.id == approval.action_id)
            )
            action = action_result.scalar_one_or_none()
            if action:
                if approval.auto_action_on_expiry == "reject":
                    action.disposition = ActionDisposition.REJECTED
                    action.blocked_reason = "Approval expired — auto-rejected"
                elif approval.auto_action_on_expiry == "approve":
                    action.disposition = ActionDisposition.APPROVED
                action.resolved_at = now

            self.db.add(AuditTrail(
                event_type=AuditEventType.APPROVAL_DENIED,
                agent_id=approval.agent_id,
                action_id=approval.action_id,
                approval_id=approval.id,
                summary=f"Approval expired, auto-{approval.auto_action_on_expiry}",
                source="system",
            ))

        await self.db.flush()
        logger.info(f"Expired {len(expired)} approval requests")
        return len(expired)

    async def get_pending_count(self) -> int:
        """Get count of pending approval requests."""
        result = await self.db.execute(
            select(func.count(ApprovalRequest.id)).where(
                ApprovalRequest.status == ApprovalStatus.PENDING
            )
        )
        return result.scalar() or 0

    async def get_pending_approvals(
        self,
        agent_id: Optional[UUID] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ApprovalRequest]:
        """Get pending approval requests."""
        query = select(ApprovalRequest).where(
            ApprovalRequest.status == ApprovalStatus.PENDING
        ).order_by(ApprovalRequest.created_at.desc()).limit(limit).offset(offset)

        if agent_id:
            query = query.where(ApprovalRequest.agent_id == agent_id)

        result = await self.db.execute(query)
        return list(result.scalars().all())
