"""
Quality check API endpoints.
Query and trigger Ragas/DeepEval quality evaluations.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.models import QualityCheck, QualityCheckType
from app.schemas.schemas import QualityCheckCreate, QualityCheckResponse
from app.celery_app.tasks import run_quality_check

router = APIRouter(prefix="/quality", tags=["Quality Checks"])


@router.get("/", response_model=list[QualityCheckResponse])
async def list_quality_checks(
    run_id: Optional[UUID] = None,
    framework: Optional[str] = None,
    passed: Optional[bool] = None,
    min_score: Optional[float] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """List quality check results with filters."""
    query = select(QualityCheck)
    
    filters = []
    if run_id:
        filters.append(QualityCheck.run_id == run_id)
    if framework:
        filters.append(QualityCheck.framework == framework)
    if passed is not None:
        filters.append(QualityCheck.passed == passed)
    if min_score is not None:
        filters.append(QualityCheck.overall_score >= min_score)
    
    if filters:
        query = query.where(and_(*filters))
    
    query = query.order_by(QualityCheck.evaluated_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{check_id}", response_model=QualityCheckResponse)
async def get_quality_check(check_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get a specific quality check result."""
    result = await db.execute(
        select(QualityCheck).where(QualityCheck.id == check_id)
    )
    check = result.scalar_one_or_none()
    if not check:
        raise HTTPException(status_code=404, detail="Quality check not found")
    return check


@router.post("/trigger", status_code=202)
async def trigger_quality_check(
    data: QualityCheckCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Trigger an async quality check on a run.
    Queues the evaluation as a Celery task.
    """
    task = run_quality_check.delay(str(data.run_id), data.framework)
    return {
        "message": "Quality check queued",
        "task_id": task.id,
        "run_id": str(data.run_id),
        "framework": data.framework,
    }


@router.get("/summary/stats")
async def quality_summary(
    agent_id: Optional[UUID] = None,
    db: AsyncSession = Depends(get_db),
):
    """Get aggregate quality statistics."""
    query = select(
        QualityCheck.framework,
        func.count(QualityCheck.id).label("total_checks"),
        func.avg(QualityCheck.overall_score).label("avg_score"),
        func.min(QualityCheck.overall_score).label("min_score"),
        func.max(QualityCheck.overall_score).label("max_score"),
        func.count(QualityCheck.id).filter(QualityCheck.passed == True).label("passed_count"),
        func.count(QualityCheck.id).filter(QualityCheck.passed == False).label("failed_count"),
    ).group_by(QualityCheck.framework)
    
    result = await db.execute(query)
    rows = result.all()
    
    return [
        {
            "framework": row.framework,
            "total_checks": row.total_checks,
            "avg_score": round(float(row.avg_score), 4) if row.avg_score else None,
            "min_score": round(float(row.min_score), 4) if row.min_score else None,
            "max_score": round(float(row.max_score), 4) if row.max_score else None,
            "passed_count": row.passed_count,
            "failed_count": row.failed_count,
            "pass_rate": round(row.passed_count / row.total_checks, 4) if row.total_checks else 0,
        }
        for row in rows
    ]
