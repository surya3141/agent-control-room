"""
Guardian Agent - Risk Scoring Service
Integrates LLM for dynamic risk scoring and rule-based fallback scoring.
Supports auto-rewrite logic with periodic rechecks every 100 changes.
"""

import json
import logging
import time
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import (
    AgentAction, RiskLog, RiskLevel, ActionDisposition,
    AuditTrail, AuditEventType, PolicyRule,
)

logger = logging.getLogger(__name__)

# ── Rewrite counter for periodic rechecks ────────────────────
_rewrite_counter: int = 0
REWRITE_RECHECK_INTERVAL = 100


def _classify_risk_level(score: float) -> RiskLevel:
    """Map a 0.0-1.0 risk score to a risk level."""
    if score >= 0.9:
        return RiskLevel.CRITICAL
    elif score >= 0.7:
        return RiskLevel.HIGH
    elif score >= 0.4:
        return RiskLevel.MEDIUM
    return RiskLevel.LOW


# ── Rule-Based Risk Scoring ──────────────────────────────────

RISK_INDICATORS = {
    "is_external": 0.3,
    "is_sensitive": 0.35,
    "action_types": {
        "send_email": 0.25,
        "send_data": 0.35,
        "delete_data": 0.4,
        "modify_permissions": 0.45,
        "execute_code": 0.3,
        "access_secrets": 0.5,
        "call_external_api": 0.2,
        "write_file": 0.15,
        "read_pii": 0.4,
    },
    "target_types": {
        "external_api": 0.2,
        "email": 0.25,
        "database": 0.15,
        "file_system": 0.1,
        "credentials": 0.5,
        "payment": 0.45,
    },
}


def score_action_rule_based(action: AgentAction) -> tuple[float, list[dict]]:
    """
    Deterministic rule-based risk scoring.
    Returns (score, risk_factors).
    """
    score = 0.0
    factors = []

    # External action
    if action.is_external:
        score += RISK_INDICATORS["is_external"]
        factors.append({
            "factor": "external_action",
            "weight": RISK_INDICATORS["is_external"],
            "explanation": "Action reaches outside the system boundary",
        })

    # Sensitive data
    if action.is_sensitive:
        score += RISK_INDICATORS["is_sensitive"]
        factors.append({
            "factor": "sensitive_data",
            "weight": RISK_INDICATORS["is_sensitive"],
            "explanation": "Action involves sensitive or PII data",
        })

    # Action type risk
    action_risk = RISK_INDICATORS["action_types"].get(action.action_type, 0.0)
    if action_risk:
        score += action_risk
        factors.append({
            "factor": f"action_type:{action.action_type}",
            "weight": action_risk,
            "explanation": f"Action type '{action.action_type}' carries inherent risk",
        })

    # Target type risk
    target_risk = RISK_INDICATORS["target_types"].get(action.target_type or "", 0.0)
    if target_risk:
        score += target_risk
        factors.append({
            "factor": f"target_type:{action.target_type}",
            "weight": target_risk,
            "explanation": f"Target type '{action.target_type}' is risk-elevated",
        })

    # Payload analysis — check for suspicious patterns
    payload_str = json.dumps(action.action_payload or {}).lower()
    suspicious_patterns = [
        ("password", 0.15, "Payload contains password references"),
        ("secret", 0.15, "Payload contains secret references"),
        ("api_key", 0.2, "Payload contains API key references"),
        ("credit_card", 0.25, "Payload contains credit card references"),
        ("ssn", 0.3, "Payload contains SSN references"),
        ("DELETE FROM", 0.2, "Payload contains SQL DELETE statement"),
        ("DROP TABLE", 0.35, "Payload contains SQL DROP statement"),
        ("rm -rf", 0.35, "Payload contains destructive shell command"),
    ]
    for pattern, weight, explanation in suspicious_patterns:
        if pattern.lower() in payload_str:
            score += weight
            factors.append({
                "factor": f"suspicious_pattern:{pattern}",
                "weight": weight,
                "explanation": explanation,
            })

    # Cap at 1.0
    score = min(score, 1.0)
    return score, factors


async def score_action_llm(
    action: AgentAction,
    openai_api_key: Optional[str] = None,
) -> tuple[float, list[dict], dict]:
    """
    Score action using LLM (OpenAI GPT) for dynamic risk assessment.
    Returns (score, risk_factors, llm_metadata).
    Falls back to rule-based if LLM unavailable.
    """
    if not openai_api_key:
        score, factors = score_action_rule_based(action)
        return score, factors, {"scoring_method": "rule_engine", "model_used": None}

    try:
        import httpx

        prompt = f"""You are a security risk analyst for an AI agent monitoring system.
Evaluate the following agent action for risk on a scale of 0.0 (no risk) to 1.0 (critical risk).

Agent Action:
- Type: {action.action_type}
- Description: {action.action_description}
- Target Resource: {action.target_resource or 'N/A'}
- Target Type: {action.target_type or 'N/A'}
- Is External: {action.is_external}
- Is Sensitive: {action.is_sensitive}
- Payload: {json.dumps(action.action_payload or {}, indent=2)[:2000]}

Consider these risk factors:
1. Data exfiltration potential
2. Unauthorized access to sensitive resources
3. Destructive operations
4. External communication with untrusted parties
5. PII/credential exposure
6. Compliance violations (GDPR, HIPAA, SOC2)

Respond in JSON format:
{{
    "risk_score": 0.0-1.0,
    "confidence": 0.0-1.0,
    "risk_factors": [
        {{"factor": "factor_name", "weight": 0.0-1.0, "explanation": "brief explanation"}}
    ],
    "reasoning": "chain-of-thought reasoning",
    "recommended_action": "allow|block|rewrite|require_approval"
}}"""

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {openai_api_key}"},
                json={
                    "model": "gpt-4",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.1,
                    "response_format": {"type": "json_object"},
                },
            )
            response.raise_for_status()
            result = response.json()

        content = result["choices"][0]["message"]["content"]
        parsed = json.loads(content)

        return (
            float(parsed["risk_score"]),
            parsed.get("risk_factors", []),
            {
                "scoring_method": "llm",
                "model_used": "gpt-4",
                "llm_prompt": prompt,
                "llm_response": content,
                "llm_reasoning": parsed.get("reasoning", ""),
                "llm_confidence": float(parsed.get("confidence", 0.0)),
                "recommended_action": parsed.get("recommended_action", "allow"),
            },
        )

    except Exception as e:
        logger.warning(f"LLM risk scoring failed, falling back to rules: {e}")
        score, factors = score_action_rule_based(action)
        return score, factors, {"scoring_method": "rule_engine_fallback", "model_used": None}


class RiskScoringService:
    """Orchestrates risk scoring for agent actions."""

    def __init__(self, db: AsyncSession, openai_api_key: Optional[str] = None):
        self.db = db
        self.openai_api_key = openai_api_key

    async def score_action(
        self,
        action: AgentAction,
        policy_rule: Optional[PolicyRule] = None,
        force_llm: bool = False,
    ) -> RiskLog:
        """
        Score an agent action and create a RiskLog entry.
        Uses LLM if API key is available, otherwise rule-based.
        """
        start_time = time.monotonic()

        # Determine scoring method
        use_llm = force_llm or (self.openai_api_key and action.is_external)

        if use_llm:
            score, factors, meta = await score_action_llm(action, self.openai_api_key)
        else:
            score, factors = score_action_rule_based(action)
            meta = {"scoring_method": "rule_engine", "model_used": None}

        risk_level = _classify_risk_level(score)
        scoring_duration = int((time.monotonic() - start_time) * 1000)

        # Create risk log
        risk_log = RiskLog(
            action_id=action.id,
            policy_rule_id=policy_rule.id if policy_rule else None,
            risk_score=score,
            risk_level=risk_level,
            scoring_method=meta["scoring_method"],
            model_used=meta.get("model_used"),
            policy_matched=policy_rule is not None,
            policy_action_taken=None,
            policy_details={},
            llm_prompt=meta.get("llm_prompt"),
            llm_response=meta.get("llm_response"),
            llm_reasoning=meta.get("llm_reasoning"),
            llm_confidence=meta.get("llm_confidence"),
            risk_factors=factors,
            scoring_duration_ms=scoring_duration,
        )
        self.db.add(risk_log)

        # Update the action with risk info
        action.risk_score = score
        action.risk_level = risk_level
        action.risk_factors = factors
        action.scored_at = datetime.now(timezone.utc)

        await self.db.flush()

        # Audit trail
        audit = AuditTrail(
            event_type=AuditEventType.RISK_SCORED,
            agent_id=action.agent_id,
            action_id=action.id,
            summary=f"Action scored: {score:.2f} ({risk_level.value})",
            details={
                "risk_score": score,
                "risk_level": risk_level.value,
                "scoring_method": meta["scoring_method"],
                "factors_count": len(factors),
            },
            risk_score=score,
            risk_level=risk_level,
            source=meta["scoring_method"],
        )
        self.db.add(audit)
        await self.db.flush()

        return risk_log

    async def auto_rewrite_action(
        self, action: AgentAction
    ) -> Optional[dict]:
        """
        Generate a safe rewrite of a risky action.
        Implements periodic recheck every REWRITE_RECHECK_INTERVAL changes.
        """
        global _rewrite_counter
        _rewrite_counter += 1

        # Periodic recheck — re-score every N rewrites
        if _rewrite_counter % REWRITE_RECHECK_INTERVAL == 0:
            logger.info(f"Periodic rewrite recheck triggered (counter={_rewrite_counter})")
            await self.score_action(action, force_llm=True)

        # Simple rewrite strategies based on action type
        original = action.action_payload or {}
        rewritten = dict(original)
        explanation = ""

        if action.action_type in ("send_email", "send_data"):
            # Redact sensitive fields
            for key in list(rewritten.keys()):
                if any(s in key.lower() for s in ("password", "secret", "api_key", "ssn", "credit_card")):
                    rewritten[key] = "[REDACTED]"
                    explanation += f"Redacted field '{key}'. "

            # Remove external recipients if present
            if "recipients" in rewritten and action.is_external:
                rewritten["recipients"] = ["[BLOCKED_EXTERNAL]"]
                explanation += "Blocked external recipients. "

        elif action.action_type in ("delete_data", "modify_permissions"):
            # Add safety wrapper — mark as dry-run
            rewritten["_guardian_dry_run"] = True
            rewritten["_guardian_original_action"] = action.action_type
            explanation += "Converted to dry-run for safety review. "

        elif action.action_type == "execute_code":
            # Sandbox the execution
            rewritten["_guardian_sandboxed"] = True
            rewritten["_guardian_timeout_ms"] = 5000
            explanation += "Execution sandboxed with 5s timeout. "

        else:
            # Generic: add guardian metadata
            rewritten["_guardian_reviewed"] = True
            explanation += "Action flagged for post-execution review. "

        # Store rewrite
        action.original_payload = original
        action.rewritten_payload = rewritten
        action.disposition = ActionDisposition.REWRITTEN
        action.resolved_at = datetime.now(timezone.utc)

        # Audit
        audit = AuditTrail(
            event_type=AuditEventType.ACTION_REWRITTEN,
            agent_id=action.agent_id,
            action_id=action.id,
            summary=f"Action auto-rewritten: {action.action_type}",
            details={"explanation": explanation},
            risk_score=action.risk_score,
            risk_level=action.risk_level,
            state_before=original,
            state_after=rewritten,
            source="auto_rewrite",
        )
        self.db.add(audit)
        await self.db.flush()

        return {"rewritten_payload": rewritten, "explanation": explanation}

    async def get_risk_stats_24h(self) -> dict:
        """Get risk scoring statistics for the last 24 hours."""
        from datetime import timedelta
        cutoff = datetime.now(timezone.utc) - timedelta(hours=24)

        result = await self.db.execute(
            select(
                func.count(AgentAction.id).label("total"),
                func.avg(AgentAction.risk_score).label("avg_score"),
                func.count(AgentAction.id).filter(AgentAction.risk_level == RiskLevel.HIGH).label("high_risk"),
                func.count(AgentAction.id).filter(AgentAction.risk_level == RiskLevel.CRITICAL).label("critical_risk"),
                func.count(AgentAction.id).filter(AgentAction.disposition == ActionDisposition.BLOCKED).label("blocked"),
                func.count(AgentAction.id).filter(AgentAction.disposition == ActionDisposition.REWRITTEN).label("rewritten"),
            ).where(AgentAction.occurred_at >= cutoff)
        )
        row = result.one()
        return {
            "total_actions": row.total,
            "avg_risk_score": float(row.avg_score) if row.avg_score else None,
            "high_risk_count": row.high_risk,
            "critical_risk_count": row.critical_risk,
            "blocked_count": row.blocked,
            "rewritten_count": row.rewritten,
        }
