"""
Agent Run API endpoints.
Query, create, and manage agent runs with full step tracking.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.models import AgentRun, RunStep, RunStatus, StepType
from app.schemas.schemas import (
    RunCreate, RunUpdate, RunStepCreate,
    RunResponse, RunSummaryResponse, RunStepResponse,
    PaginatedResponse,
)
from app.celery_app.tasks import process_agent_run

router = APIRouter(prefix="/runs", tags=["Agent Runs"])


@router.get("/", response_model=PaginatedResponse)
async def list_runs(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    agent_id: Optional[UUID] = None,
    status: Optional[str] = None,
    trigger: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    has_errors: Optional[bool] = None,
    min_cost: Optional[float] = None,
    max_cost: Optional[float] = None,
    db: AsyncSession = Depends(get_db),
):
    """
    List agent runs with comprehensive filtering and pagination.
    Supports filtering by agent, status, date range, errors, and cost.
    """
    query = select(AgentRun)
    count_query = select(func.count(AgentRun.id))
    
    # Apply filters
    filters = []
    if agent_id:
        filters.append(AgentRun.agent_id == agent_id)
    if status:
        filters.append(AgentRun.status == status)
    if trigger:
        filters.append(AgentRun.trigger == trigger)
    if start_date:
        filters.append(AgentRun.created_at >= start_date)
    if end_date:
        filters.append(AgentRun.created_at <= end_date)
    if has_errors is True:
        filters.append(AgentRun.status == RunStatus.FAILED)
    if min_cost is not None:
        filters.append(AgentRun.total_cost_usd >= min_cost)
    if max_cost is not None:
        filters.append(AgentRun.total_cost_usd <= max_cost)
    
    if filters:
        query = query.where(and_(*filters))
        count_query = count_query.where(and_(*filters))
    
    # Get total count
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # Paginate
    offset = (page - 1) * page_size
    query = query.order_by(AgentRun.created_at.desc()).offset(offset).limit(page_size)
    result = await db.execute(query)
    runs = result.scalars().all()
    
    return PaginatedResponse(
        items=[RunSummaryResponse.model_validate(r) for r in runs],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get("/{run_id}", response_model=RunResponse)
async def get_run(run_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get a specific run with all steps."""
    result = await db.execute(
        select(AgentRun)
        .options(selectinload(AgentRun.steps))
        .where(AgentRun.id == run_id)
    )
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.post("/", response_model=RunSummaryResponse, status_code=201)
async def create_run(
    run_data: RunCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Start a new agent run.
    Creates the run record and optionally triggers async processing.
    """
    run = AgentRun(
        agent_id=run_data.agent_id,
        parent_run_id=run_data.parent_run_id,
        trigger=run_data.trigger,
        input_data=run_data.input_data,
        status=RunStatus.PENDING,
        started_at=datetime.utcnow(),
    )
    db.add(run)
    await db.flush()
    await db.refresh(run)
    return run


@router.patch("/{run_id}", response_model=RunSummaryResponse)
async def update_run(
    run_id: UUID,
    run_data: RunUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update a run's status or output data."""
    result = await db.execute(select(AgentRun).where(AgentRun.id == run_id))
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    
    update_data = run_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(run, key, value)
    
    # If completing, trigger post-processing
    if run_data.status in ("completed", "failed"):
        run.completed_at = datetime.utcnow()
        process_agent_run.delay(str(run_id))
    
    await db.flush()
    await db.refresh(run)
    return run


@router.post("/{run_id}/steps", response_model=RunStepResponse, status_code=201)
async def add_step(
    run_id: UUID,
    step_data: RunStepCreate,
    db: AsyncSession = Depends(get_db),
):
    """Add a step to an agent run."""
    # Verify run exists
    result = await db.execute(select(AgentRun).where(AgentRun.id == run_id))
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    
    step = RunStep(
        run_id=run_id,
        **step_data.model_dump(),
    )
    db.add(step)
    await db.flush()
    await db.refresh(step)
    return step


@router.get("/{run_id}/steps", response_model=list[RunStepResponse])
async def get_run_steps(
    run_id: UUID,
    step_type: Optional[str] = None,
    errors_only: bool = False,
    db: AsyncSession = Depends(get_db),
):
    """Get all steps for a run with optional filters."""
    query = select(RunStep).where(RunStep.run_id == run_id)
    
    if step_type:
        query = query.where(RunStep.step_type == step_type)
    if errors_only:
        query = query.where(RunStep.is_error == True)
    
    query = query.order_by(RunStep.step_order)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{run_id}/timeline")
async def get_run_timeline(run_id: UUID, db: AsyncSession = Depends(get_db)):
    """
    Get a timeline view of a run for visualization.
    Returns steps formatted for Gantt-style timeline display.
    """
    result = await db.execute(
        select(RunStep)
        .where(RunStep.run_id == run_id)
        .order_by(RunStep.step_order)
    )
    steps = result.scalars().all()
    
    timeline = []
    for step in steps:
        timeline.append({
            "id": str(step.id),
            "order": step.step_order,
            "name": step.name,
            "type": step.step_type.value if hasattr(step.step_type, 'value') else step.step_type,
            "started_at": step.started_at.isoformat() if step.started_at else None,
            "completed_at": step.completed_at.isoformat() if step.completed_at else None,
            "duration_ms": step.duration_ms,
            "is_error": step.is_error,
            "tokens": step.total_tokens,
            "cost": step.cost_usd,
            "tool": step.tool_name,
            "model": step.model_name,
        })
    
    return {"run_id": str(run_id), "timeline": timeline}
