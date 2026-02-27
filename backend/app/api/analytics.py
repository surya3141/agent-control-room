"""
Cost analytics API endpoints.
Token usage analysis and cost optimization insights.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.models import CostAnalytics, AgentRun, RunStep
from app.schemas.schemas import CostAnalyticsResponse

router = APIRouter(prefix="/analytics", tags=["Cost Analytics"])


@router.get("/cost", response_model=list[CostAnalyticsResponse])
async def get_cost_analytics(
    agent_id: Optional[UUID] = None,
    period_type: str = Query("daily", regex="^(hourly|daily|weekly)$"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """Get cost analytics with optional agent filtering."""
    query = select(CostAnalytics)
    
    if agent_id:
        query = query.where(CostAnalytics.agent_id == agent_id)
    
    query = query.where(CostAnalytics.period_type == period_type)
    query = query.order_by(CostAnalytics.period_start.desc()).offset(skip).limit(limit)
    
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/token-usage")
async def get_token_usage(
    agent_id: Optional[UUID] = None,
    db: AsyncSession = Depends(get_db),
):
    """Get token usage breakdown by model."""
    query = select(
        RunStep.model_name,
        func.sum(RunStep.prompt_tokens).label("total_prompt_tokens"),
        func.sum(RunStep.completion_tokens).label("total_completion_tokens"),
        func.sum(RunStep.total_tokens).label("total_tokens"),
        func.sum(RunStep.cost_usd).label("total_cost"),
        func.count(RunStep.id).label("call_count"),
    ).where(RunStep.model_name.isnot(None))
    
    if agent_id:
        query = query.join(AgentRun, RunStep.run_id == AgentRun.id)
        query = query.where(AgentRun.agent_id == agent_id)
    
    query = query.group_by(RunStep.model_name)
    result = await db.execute(query)
    rows = result.all()
    
    return [
        {
            "model": row.model_name,
            "total_prompt_tokens": row.total_prompt_tokens or 0,
            "total_completion_tokens": row.total_completion_tokens or 0,
            "total_tokens": row.total_tokens or 0,
            "total_cost": round(float(row.total_cost or 0), 6),
            "call_count": row.call_count,
            "avg_tokens_per_call": round(
                (row.total_tokens or 0) / row.call_count, 2
            ) if row.call_count else 0,
        }
        for row in rows
    ]


@router.get("/cost-optimization")
async def get_cost_optimization_insights(
    agent_id: Optional[UUID] = None,
    db: AsyncSession = Depends(get_db),
):
    """
    Get cost optimization recommendations.
    Analyzes token usage patterns and suggests optimizations.
    """
    # Most expensive runs
    expensive_query = select(AgentRun).order_by(AgentRun.total_cost_usd.desc()).limit(10)
    if agent_id:
        expensive_query = expensive_query.where(AgentRun.agent_id == agent_id)
    
    expensive_result = await db.execute(expensive_query)
    expensive_runs = expensive_result.scalars().all()
    
    # Most token-heavy steps
    heavy_steps_query = (
        select(
            RunStep.step_type,
            RunStep.tool_name,
            func.avg(RunStep.total_tokens).label("avg_tokens"),
            func.avg(RunStep.cost_usd).label("avg_cost"),
            func.count(RunStep.id).label("count"),
        )
        .group_by(RunStep.step_type, RunStep.tool_name)
        .order_by(func.avg(RunStep.cost_usd).desc())
        .limit(10)
    )
    
    heavy_result = await db.execute(heavy_steps_query)
    heavy_steps = heavy_result.all()
    
    insights = {
        "most_expensive_runs": [
            {
                "run_id": str(r.id),
                "agent_id": str(r.agent_id),
                "cost": r.total_cost_usd,
                "tokens": r.total_tokens,
                "status": r.status.value if hasattr(r.status, 'value') else r.status,
            }
            for r in expensive_runs
        ],
        "costliest_step_types": [
            {
                "step_type": str(s.step_type),
                "tool_name": s.tool_name,
                "avg_tokens": round(float(s.avg_tokens or 0), 2),
                "avg_cost": round(float(s.avg_cost or 0), 6),
                "count": s.count,
            }
            for s in heavy_steps
        ],
        "recommendations": [
            "Consider caching frequent tool calls to reduce redundant token usage",
            "Review the most expensive runs for optimization opportunities",
            "Use smaller models for simple classification tasks",
            "Implement prompt compression for high-token-usage steps",
            "Set up cost alerts for runs exceeding budget thresholds",
        ],
    }
    
    return insights
