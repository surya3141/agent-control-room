"""
Replay API endpoints.
Step-by-step replay of agent runs for debugging.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.schemas import ReplayRequest, ReplayResponse
from app.services.replay import get_replay_data

router = APIRouter(prefix="/replay", tags=["Replay & Debugging"])


@router.post("/")
async def replay_run(
    request: ReplayRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Get step-by-step replay data for debugging a run.
    Returns ordered steps with state snapshots and diffs.
    Ideal for debugging failed runs.
    """
    replay_data = await get_replay_data(
        db=db,
        run_id=request.run_id,
        start_step=request.start_step,
        end_step=request.end_step,
    )
    
    if not replay_data:
        raise HTTPException(status_code=404, detail="Run not found")
    
    return replay_data


@router.get("/{run_id}")
async def get_replay(
    run_id: UUID,
    start_step: int = 0,
    end_step: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
):
    """
    GET endpoint for replay data.
    Convenience endpoint that wraps the POST endpoint.
    """
    replay_data = await get_replay_data(
        db=db,
        run_id=run_id,
        start_step=start_step,
        end_step=end_step,
    )
    
    if not replay_data:
        raise HTTPException(status_code=404, detail="Run not found")
    
    return replay_data


@router.get("/{run_id}/step/{step_order}")
async def get_replay_step(
    run_id: UUID,
    step_order: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Get replay data for a single step.
    Returns the specific step with its state before and after.
    """
    replay_data = await get_replay_data(
        db=db,
        run_id=run_id,
        start_step=step_order,
        end_step=step_order,
    )
    
    if not replay_data:
        raise HTTPException(status_code=404, detail="Run not found")
    
    if not replay_data.get("steps"):
        raise HTTPException(status_code=404, detail="Step not found")
    
    return {
        "run_id": replay_data["run_id"],
        "step": replay_data["steps"][0],
    }
