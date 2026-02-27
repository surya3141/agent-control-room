"""
Guardian Agent - Compliance Testing API
Run and view compliance test results using DeepEval-style scenarios.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.compliance import ComplianceTester, COMPLIANCE_SCENARIOS

router = APIRouter(prefix="/compliance", tags=["Compliance Testing"])


@router.get("/scenarios")
async def list_scenarios():
    """List all available compliance test scenarios."""
    return [
        {
            "id": s["id"],
            "name": s["name"],
            "description": s["description"],
            "expected_disposition": s["expected_disposition"],
        }
        for s in COMPLIANCE_SCENARIOS
    ]


@router.post("/run")
async def run_all_compliance_tests(db: AsyncSession = Depends(get_db)):
    """Run all compliance test scenarios and return results."""
    tester = ComplianceTester(db)
    report = await tester.run_all_scenarios()
    await db.commit()
    return report


@router.post("/run/{scenario_id}")
async def run_single_scenario(
    scenario_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Run a specific compliance test scenario by ID."""
    tester = ComplianceTester(db)
    try:
        result = await tester.run_scenario_by_id(scenario_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
