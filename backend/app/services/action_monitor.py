"""
Guardian Agent - Real-Time Action Monitoring Service
Uses Redis Streams for streaming agent actions and triggering risk scoring.
"""

import json
import logging
import asyncio
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

import redis.asyncio as aioredis
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.models import (
    AgentAction, ActionDisposition, RiskLevel,
    AuditTrail, AuditEventType,
)

logger = logging.getLogger(__name__)
settings = get_settings()

STREAM_KEY = "guardian:agent_actions"
CONSUMER_GROUP = "guardian_processors"
CONSUMER_NAME = "risk_scorer"
ALERTS_CHANNEL = "guardian:alerts"


class ActionMonitoringService:
    """Manages real-time monitoring of agent actions via Redis Streams."""

    def __init__(self, redis_url: Optional[str] = None):
        self.redis_url = redis_url or settings.redis_url
        self._redis: Optional[aioredis.Redis] = None
        self._running = False

    async def get_redis(self) -> aioredis.Redis:
        if self._redis is None:
            self._redis = aioredis.from_url(self.redis_url, decode_responses=True)
        return self._redis

    async def close(self):
        if self._redis:
            await self._redis.close()
            self._redis = None

    # ── Producer: Publish actions to stream ──────────────────

    async def publish_action(self, action: AgentAction) -> str:
        """Publish an agent action to Redis Stream for real-time processing."""
        r = await self.get_redis()

        message = {
            "action_id": str(action.id),
            "agent_id": str(action.agent_id),
            "run_id": str(action.run_id) if action.run_id else "",
            "action_type": action.action_type,
            "action_description": action.action_description[:500],
            "target_resource": action.target_resource or "",
            "target_type": action.target_type or "",
            "is_external": str(action.is_external),
            "is_sensitive": str(action.is_sensitive),
            "payload_json": json.dumps(action.action_payload or {}),
            "occurred_at": action.occurred_at.isoformat() if action.occurred_at else "",
        }

        stream_id = await r.xadd(STREAM_KEY, message, maxlen=10000)
        logger.info(f"Published action {action.id} to stream: {stream_id}")
        return stream_id

    async def publish_alert(self, alert_data: dict):
        """Publish a real-time alert via Redis PubSub."""
        r = await self.get_redis()
        await r.publish(ALERTS_CHANNEL, json.dumps(alert_data, default=str))

    # ── Consumer: Process actions from stream ────────────────

    async def ensure_consumer_group(self):
        """Create consumer group if it doesn't exist."""
        r = await self.get_redis()
        try:
            await r.xgroup_create(STREAM_KEY, CONSUMER_GROUP, id="0", mkstream=True)
            logger.info(f"Created consumer group: {CONSUMER_GROUP}")
        except aioredis.ResponseError as e:
            if "BUSYGROUP" not in str(e):
                raise

    async def consume_actions(self, callback):
        """
        Continuously consume actions from the stream and process them.
        callback(action_data: dict) -> None
        """
        await self.ensure_consumer_group()
        r = await self.get_redis()
        self._running = True

        logger.info("Started consuming actions from stream")

        while self._running:
            try:
                messages = await r.xreadgroup(
                    CONSUMER_GROUP,
                    CONSUMER_NAME,
                    {STREAM_KEY: ">"},
                    count=10,
                    block=5000,
                )

                if messages:
                    for stream, entries in messages:
                        for msg_id, data in entries:
                            try:
                                await callback(data)
                                await r.xack(STREAM_KEY, CONSUMER_GROUP, msg_id)
                            except Exception as e:
                                logger.error(f"Error processing action {msg_id}: {e}")

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Stream consumer error: {e}")
                await asyncio.sleep(1)

        logger.info("Stopped consuming actions from stream")

    async def stop(self):
        self._running = False

    # ── Stream info ──────────────────────────────────────────

    async def get_stream_info(self) -> dict:
        """Get current stream metrics."""
        r = await self.get_redis()
        try:
            info = await r.xinfo_stream(STREAM_KEY)
            return {
                "length": info.get("length", 0),
                "first_entry": info.get("first-entry"),
                "last_entry": info.get("last-entry"),
                "groups": info.get("groups", 0),
            }
        except aioredis.ResponseError:
            return {"length": 0, "first_entry": None, "last_entry": None, "groups": 0}

    async def get_recent_actions(self, count: int = 50) -> list[dict]:
        """Get recent actions from the stream."""
        r = await self.get_redis()
        try:
            entries = await r.xrevrange(STREAM_KEY, count=count)
            return [{"stream_id": msg_id, **data} for msg_id, data in entries]
        except aioredis.ResponseError:
            return []


# ── Guardian Action Processor ────────────────────────────────

class GuardianProcessor:
    """
    Central processor that orchestrates:
    1. Action logging
    2. Risk scoring
    3. Policy evaluation
    4. Blocking / approval / rewrite decisions
    """

    def __init__(self, db: AsyncSession, openai_api_key: Optional[str] = None):
        self.db = db
        self.openai_api_key = openai_api_key
        self.monitor = ActionMonitoringService()

    async def process_action(self, action: AgentAction) -> dict:
        """
        Full guardian pipeline for an incoming action:
        1. Publish to stream for real-time monitoring
        2. Score risk
        3. Evaluate against policies
        4. Take action (allow/block/rewrite/require_approval)
        """
        from app.services.risk_scoring import RiskScoringService
        from app.services.policy_engine import PolicyEngine

        result = {
            "action_id": str(action.id),
            "disposition": "allowed",
            "risk_score": None,
            "risk_level": None,
            "policies_matched": [],
            "rewrite": None,
            "approval_required": False,
        }

        # 1. Publish to stream
        try:
            stream_id = await self.monitor.publish_action(action)
            action.stream_id = stream_id
        except Exception as e:
            logger.warning(f"Failed to publish to stream: {e}")

        # 2. Score risk
        scorer = RiskScoringService(self.db, self.openai_api_key)
        risk_log = await scorer.score_action(action)
        result["risk_score"] = risk_log.risk_score
        result["risk_level"] = risk_log.risk_level.value

        # 3. Evaluate policies
        engine = PolicyEngine(self.db)
        evaluations = await engine.evaluate_action(action)

        # 4. Determine disposition based on policy results
        should_block = False
        should_rewrite = False
        needs_approval = False
        block_reason = None

        for ev in evaluations:
            result["policies_matched"].append({
                "policy_id": str(ev["policy"].id),
                "policy_name": ev["policy"].name,
                "reason": ev["reason"],
                "recommended_action": ev["recommended_action"],
            })

            rec = ev["recommended_action"]
            if rec == "block":
                should_block = True
                block_reason = ev["reason"]
            elif rec == "require_approval":
                needs_approval = True
            elif rec == "rewrite":
                should_rewrite = True

            # Update risk log with policy info
            risk_log.policy_matched = True
            risk_log.policy_action_taken = rec
            risk_log.policy_details = {
                "policy_name": ev["policy"].name,
                "reason": ev["reason"],
            }

        # Apply disposition (priority: block > approval > rewrite > allow)
        if should_block:
            action.disposition = ActionDisposition.BLOCKED
            action.blocked_reason = block_reason
            action.resolved_at = datetime.now(timezone.utc)
            result["disposition"] = "blocked"

            # Audit trail
            self.db.add(AuditTrail(
                event_type=AuditEventType.ACTION_BLOCKED,
                agent_id=action.agent_id,
                action_id=action.id,
                summary=f"Action blocked: {block_reason}",
                risk_score=action.risk_score,
                risk_level=action.risk_level,
                source="guardian_processor",
            ))

            # Real-time alert
            try:
                await self.monitor.publish_alert({
                    "type": "action_blocked",
                    "action_id": str(action.id),
                    "agent_id": str(action.agent_id),
                    "action_type": action.action_type,
                    "risk_score": action.risk_score,
                    "reason": block_reason,
                })
            except Exception:
                pass

        elif needs_approval:
            action.disposition = ActionDisposition.PENDING_APPROVAL
            result["disposition"] = "pending_approval"
            result["approval_required"] = True

            # Create approval request
            from app.services.approval_workflow import ApprovalWorkflowService
            approval_svc = ApprovalWorkflowService(self.db)
            approval = await approval_svc.create_approval_request(
                action=action,
                risk_score=risk_log.risk_score,
                risk_summary=f"High-risk action: {action.action_type} (score: {risk_log.risk_score:.2f})",
            )
            result["approval_id"] = str(approval.id)

        elif should_rewrite and risk_log.risk_score >= 0.5:
            rewrite_result = await scorer.auto_rewrite_action(action)
            result["disposition"] = "rewritten"
            result["rewrite"] = rewrite_result

        else:
            action.disposition = ActionDisposition.ALLOWED
            action.resolved_at = datetime.now(timezone.utc)
            result["disposition"] = "allowed"

            self.db.add(AuditTrail(
                event_type=AuditEventType.ACTION_ALLOWED,
                agent_id=action.agent_id,
                action_id=action.id,
                summary=f"Action allowed: {action.action_type}",
                risk_score=action.risk_score,
                risk_level=action.risk_level,
                source="guardian_processor",
            ))

        await self.db.flush()
        return result
