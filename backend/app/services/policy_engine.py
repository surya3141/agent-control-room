"""
Guardian Agent - Policy Rule Engine
Evaluates agent actions against JSON/DSL policy rules.
Supports condition matching, severity classification, and action determination.
"""

import re
import logging
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import (
    PolicyRule, PolicyStatus, RiskLevel, AgentAction, AuditTrail, AuditEventType,
)

logger = logging.getLogger(__name__)


# ── DSL Operators ────────────────────────────────────────────

DSL_OPERATORS = {
    "eq": lambda a, b: a == b,
    "neq": lambda a, b: a != b,
    "gt": lambda a, b: float(a) > float(b),
    "gte": lambda a, b: float(a) >= float(b),
    "lt": lambda a, b: float(a) < float(b),
    "lte": lambda a, b: float(a) <= float(b),
    "in": lambda a, b: a in b,
    "not_in": lambda a, b: a not in b,
    "contains": lambda a, b: b in str(a),
    "not_contains": lambda a, b: b not in str(a),
    "matches": lambda a, b: bool(re.search(b, str(a))),
    "starts_with": lambda a, b: str(a).startswith(str(b)),
    "ends_with": lambda a, b: str(a).endswith(str(b)),
    "exists": lambda a, b: a is not None,
    "is_empty": lambda a, b: not a,
}


def _resolve_field(data: dict, field_path: str):
    """Resolve a dotted field path from a nested dict (e.g., 'payload.target.url')."""
    parts = field_path.split(".")
    current = data
    for part in parts:
        if isinstance(current, dict):
            current = current.get(part)
        else:
            return None
    return current


def evaluate_condition(condition: dict, context: dict) -> bool:
    """
    Evaluate a single condition against an action context.
    
    Condition format:
    {
        "field": "action_type",
        "operator": "eq",
        "value": "send_email"
    }
    
    Or compound:
    {
        "all": [<condition>, <condition>],
        "any": [<condition>, <condition>]
    }
    """
    # Compound conditions
    if "all" in condition:
        return all(evaluate_condition(c, context) for c in condition["all"])
    if "any" in condition:
        return any(evaluate_condition(c, context) for c in condition["any"])

    field = condition.get("field", "")
    operator = condition.get("operator", "eq")
    expected = condition.get("value")

    actual = _resolve_field(context, field)

    op_func = DSL_OPERATORS.get(operator)
    if not op_func:
        logger.warning(f"Unknown operator: {operator}")
        return False

    try:
        return op_func(actual, expected)
    except (TypeError, ValueError) as e:
        logger.debug(f"Condition eval error for {field} {operator} {expected}: {e}")
        return False


def evaluate_dsl_expression(expression: str, context: dict) -> bool:
    """
    Evaluate a simple DSL expression string.
    
    Supported syntax:
      action_type == "send_email" AND is_external == true
      risk_score > 0.8 OR is_sensitive == true
      target_type IN ["external_api", "email"]
    """
    if not expression or not expression.strip():
        return False

    # Sanitize and evaluate safely
    expr = expression.strip()

    # Replace logical operators
    expr = re.sub(r'\bAND\b', ' and ', expr, flags=re.IGNORECASE)
    expr = re.sub(r'\bOR\b', ' or ', expr, flags=re.IGNORECASE)
    expr = re.sub(r'\bNOT\b', ' not ', expr, flags=re.IGNORECASE)
    expr = re.sub(r'\bIN\b', ' in ', expr, flags=re.IGNORECASE)

    # Replace field references with context lookups
    def replace_field(match):
        field = match.group(0)
        if field in ('and', 'or', 'not', 'in', 'true', 'false', 'True', 'False', 'None'):
            return field
        val = _resolve_field(context, field)
        return repr(val)

    # Only replace unquoted identifiers
    tokens = re.split(r'(\s+|==|!=|>=|<=|>|<|\[|\]|,|"[^"]*"|\'[^\']*\')', expr)
    result_tokens = []
    for token in tokens:
        token_stripped = token.strip()
        if not token_stripped:
            result_tokens.append(token)
        elif token_stripped.startswith('"') or token_stripped.startswith("'"):
            result_tokens.append(token)
        elif token_stripped in ('and', 'or', 'not', 'in', '==', '!=', '>=', '<=', '>', '<',
                                 'true', 'false', 'True', 'False', 'None', '[', ']', ','):
            # Map true/false
            if token_stripped.lower() == 'true':
                result_tokens.append('True')
            elif token_stripped.lower() == 'false':
                result_tokens.append('False')
            else:
                result_tokens.append(token)
        elif re.match(r'^[\d.]+$', token_stripped):
            result_tokens.append(token)
        elif re.match(r'^[a-zA-Z_][\w.]*$', token_stripped):
            val = _resolve_field(context, token_stripped)
            result_tokens.append(repr(val))
        else:
            result_tokens.append(token)

    safe_expr = ''.join(result_tokens)

    try:
        return bool(eval(safe_expr, {"__builtins__": {}}, {}))  # noqa: S307
    except Exception as e:
        logger.warning(f"DSL expression eval failed: {expression!r} -> {safe_expr!r}: {e}")
        return False


def build_action_context(action: AgentAction) -> dict:
    """Build evaluation context dict from an AgentAction object."""
    return {
        "action_type": action.action_type,
        "action_description": action.action_description,
        "target_resource": action.target_resource,
        "target_type": action.target_type,
        "is_external": action.is_external,
        "is_sensitive": action.is_sensitive,
        "risk_score": action.risk_score,
        "risk_level": action.risk_level.value if action.risk_level else None,
        "payload": action.action_payload or {},
        "agent_id": str(action.agent_id),
    }


class PolicyEngine:
    """Evaluates agent actions against active policy rules."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_active_policies(self, agent_id: Optional[UUID] = None) -> list[PolicyRule]:
        """Fetch all active policies, optionally filtered by agent."""
        query = select(PolicyRule).where(PolicyRule.status == PolicyStatus.ACTIVE)
        result = await self.db.execute(query)
        policies = list(result.scalars().all())

        if agent_id:
            filtered = []
            for p in policies:
                targets = p.target_agent_ids or []
                if not targets or str(agent_id) in targets:
                    filtered.append(p)
            return filtered
        return policies

    async def evaluate_action(
        self, action: AgentAction
    ) -> list[dict]:
        """
        Evaluate an action against all active policies.
        Returns list of matched policy evaluations:
        [
            {
                "policy": PolicyRule,
                "matched": bool,
                "reason": str,
                "recommended_action": str,  # "block", "alert", "rewrite", "require_approval"
            }
        ]
        """
        policies = await self.get_active_policies(action.agent_id)
        context = build_action_context(action)
        results = []

        for policy in policies:
            matched = False
            reason = ""

            # Check action type targeting
            target_types = policy.target_action_types or []
            if target_types and action.action_type not in target_types:
                continue  # Policy doesn't apply to this action type

            # Evaluate JSON conditions
            if policy.conditions:
                matched = evaluate_condition(policy.conditions, context)
                if matched:
                    reason = f"Matched JSON conditions: {policy.conditions}"

            # Evaluate DSL expression (if JSON didn't match and DSL exists)
            if not matched and policy.dsl_expression:
                matched = evaluate_dsl_expression(policy.dsl_expression, context)
                if matched:
                    reason = f"Matched DSL: {policy.dsl_expression}"

            # Check risk threshold
            if not matched and action.risk_score is not None:
                if action.risk_score >= policy.risk_threshold:
                    matched = True
                    reason = f"Risk score {action.risk_score:.2f} >= threshold {policy.risk_threshold}"

            if matched:
                # Determine recommended action
                recommended = policy.rule_type  # "block", "alert", "rewrite", "require_approval"

                # Override: if require_approval_above is set and score exceeds it
                if (
                    policy.require_approval_above is not None
                    and action.risk_score is not None
                    and action.risk_score >= policy.require_approval_above
                ):
                    recommended = "require_approval"

                results.append({
                    "policy": policy,
                    "matched": True,
                    "reason": reason,
                    "recommended_action": recommended,
                })

        return results

    async def log_policy_change(
        self,
        policy: PolicyRule,
        event_type: AuditEventType,
        user_id: Optional[UUID] = None,
        state_before: Optional[dict] = None,
        state_after: Optional[dict] = None,
    ):
        """Create audit trail entry for policy changes."""
        trail = AuditTrail(
            event_type=event_type,
            policy_rule_id=policy.id,
            user_id=user_id,
            summary=f"Policy '{policy.name}' {event_type.value}",
            details={"policy_name": policy.name, "version": policy.version},
            source="policy_engine",
            state_before=state_before,
            state_after=state_after,
        )
        self.db.add(trail)
        await self.db.flush()
        return trail
