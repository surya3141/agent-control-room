"""
Replay service for step-by-step replay of failed agent runs.
Supports interactive debugging with state snapshots and diffs.
"""

import logging
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.models import AgentRun, RunStep, RunStatus

logger = logging.getLogger(__name__)


async def get_replay_data(
    db: AsyncSession,
    run_id: UUID,
    start_step: int = 0,
    end_step: Optional[int] = None,
) -> dict:
    """
    Build replay data for a given agent run.
    Returns ordered steps with state snapshots and diffs for debugging.
    """
    # Fetch run with steps
    result = await db.execute(
        select(AgentRun)
        .options(selectinload(AgentRun.steps))
        .where(AgentRun.id == run_id)
    )
    run = result.scalar_one_or_none()
    
    if not run:
        return None
    
    # Sort steps by order
    steps = sorted(run.steps, key=lambda s: s.step_order)
    
    # Apply range filters
    if end_step is not None:
        steps = [s for s in steps if start_step <= s.step_order <= end_step]
    else:
        steps = [s for s in steps if s.step_order >= start_step]
    
    # Build replay steps with state tracking
    replay_steps = []
    cumulative_state = {}
    error_step = None
    
    for i, step in enumerate(steps):
        state_before = dict(cumulative_state)
        
        # Update cumulative state based on step output
        step_state_update = _compute_state_update(step)
        cumulative_state.update(step_state_update)
        
        state_after = dict(cumulative_state)
        diff = _compute_diff(state_before, state_after)
        
        replay_step = {
            "step": _step_to_dict(step),
            "state_before": state_before,
            "state_after": state_after,
            "diff": diff,
        }
        replay_steps.append(replay_step)
        
        if step.is_error and error_step is None:
            error_step = step.step_order
    
    return {
        "run_id": str(run.id),
        "agent_id": str(run.agent_id),
        "status": run.status.value if isinstance(run.status, RunStatus) else run.status,
        "total_steps": len(steps),
        "steps": replay_steps,
        "error_step": error_step,
        "run_metadata": {
            "input_data": run.input_data,
            "output_data": run.output_data,
            "error_message": run.error_message,
            "total_tokens": run.total_tokens,
            "total_cost_usd": run.total_cost_usd,
            "started_at": run.started_at.isoformat() if run.started_at else None,
            "completed_at": run.completed_at.isoformat() if run.completed_at else None,
            "duration_ms": run.duration_ms,
        },
    }


def _compute_state_update(step: RunStep) -> dict:
    """Extract state changes from a run step."""
    state = {}
    
    # Track tool outputs
    if step.tool_name and step.tool_output:
        state[f"tool:{step.tool_name}:last_output"] = step.tool_output
    
    # Track LLM responses
    if step.model_name and step.output_data:
        state[f"llm:{step.model_name}:last_response"] = (
            step.output_data.get("response", step.output_data.get("output", ""))
        )
    
    # Track tokens
    if step.total_tokens:
        state["cumulative_tokens"] = state.get("cumulative_tokens", 0) + step.total_tokens
    
    # Track costs
    if step.cost_usd:
        state["cumulative_cost"] = state.get("cumulative_cost", 0) + step.cost_usd
    
    # Track errors
    if step.is_error:
        state["last_error"] = {
            "type": step.error_type,
            "message": step.error_message,
            "step": step.step_order,
        }
    
    # Track data sources
    if step.data_sources_accessed:
        state.setdefault("data_sources_used", [])
        if isinstance(state.get("data_sources_used"), list):
            state["data_sources_used"].extend(step.data_sources_accessed)
    
    # Use replay snapshot if available
    if step.replay_snapshot:
        state.update(step.replay_snapshot)
    
    return state


def _compute_diff(before: dict, after: dict) -> dict:
    """Compute the diff between two state dictionaries."""
    diff = {"added": {}, "modified": {}, "removed": {}}
    
    for key in after:
        if key not in before:
            diff["added"][key] = after[key]
        elif before[key] != after[key]:
            diff["modified"][key] = {"from": before[key], "to": after[key]}
    
    for key in before:
        if key not in after:
            diff["removed"][key] = before[key]
    
    return diff


def _step_to_dict(step: RunStep) -> dict:
    """Convert a RunStep ORM object to a dictionary."""
    return {
        "id": str(step.id),
        "run_id": str(step.run_id),
        "step_order": step.step_order,
        "step_type": step.step_type.value if hasattr(step.step_type, 'value') else step.step_type,
        "name": step.name,
        "description": step.description,
        "input_data": step.input_data or {},
        "output_data": step.output_data or {},
        "tool_name": step.tool_name,
        "tool_input": step.tool_input,
        "tool_output": step.tool_output,
        "data_sources_accessed": step.data_sources_accessed or [],
        "model_name": step.model_name,
        "prompt_tokens": step.prompt_tokens or 0,
        "completion_tokens": step.completion_tokens or 0,
        "total_tokens": step.total_tokens or 0,
        "cost_usd": step.cost_usd or 0.0,
        "is_error": step.is_error or False,
        "error_type": step.error_type,
        "error_message": step.error_message,
        "error_traceback": step.error_traceback,
        "retry_count": step.retry_count or 0,
        "started_at": step.started_at.isoformat() if step.started_at else None,
        "completed_at": step.completed_at.isoformat() if step.completed_at else None,
        "duration_ms": step.duration_ms,
        "is_replayable": step.is_replayable,
        "replay_snapshot": step.replay_snapshot,
    }
