"""
Quality evaluation service integrating Ragas and DeepEval.
Provides both synchronous evaluation and Celery task delegation.
"""

import logging
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import AgentRun, RunStep, QualityCheck, QualityCheckType

logger = logging.getLogger(__name__)


async def get_quality_summary_for_run(
    db: AsyncSession, run_id: UUID
) -> dict:
    """Get quality check summary for a specific run."""
    result = await db.execute(
        select(QualityCheck).where(QualityCheck.run_id == run_id)
    )
    checks = result.scalars().all()
    
    if not checks:
        return {
            "run_id": str(run_id),
            "checks_count": 0,
            "ragas": None,
            "deepeval": None,
            "overall_passed": None,
        }
    
    ragas_checks = [c for c in checks if c.framework == "ragas"]
    deepeval_checks = [c for c in checks if c.framework == "deepeval"]
    
    summary = {
        "run_id": str(run_id),
        "checks_count": len(checks),
        "ragas": _summarize_framework_checks(ragas_checks) if ragas_checks else None,
        "deepeval": _summarize_framework_checks(deepeval_checks) if deepeval_checks else None,
        "overall_passed": all(c.passed for c in checks if c.passed is not None),
    }
    
    return summary


def _summarize_framework_checks(checks: list) -> dict:
    """Summarize checks for a single framework."""
    latest = max(checks, key=lambda c: c.evaluated_at) if checks else None
    if not latest:
        return None
    
    return {
        "latest_score": latest.overall_score,
        "latest_passed": latest.passed,
        "metric_scores": latest.metric_scores,
        "failure_reasons": latest.failure_reasons,
        "total_evaluations": len(checks),
        "evaluated_at": latest.evaluated_at.isoformat() if latest.evaluated_at else None,
    }


class RagasEvaluator:
    """
    Ragas-based quality evaluator for agent runs.
    Measures faithfulness, relevancy, context precision, and recall.
    
    In production, this uses the actual `ragas` library:
        from ragas import evaluate
        from ragas.metrics import faithfulness, answer_relevancy, ...
    """
    
    METRICS = [
        "faithfulness",
        "answer_relevancy",
        "context_precision",
        "context_recall",
        "context_entity_recall",
        "answer_similarity",
        "answer_correctness",
    ]
    
    @staticmethod
    def prepare_dataset(run: AgentRun, steps: list) -> dict:
        """Convert run steps into Ragas evaluation dataset format."""
        questions = []
        answers = []
        contexts = []
        ground_truths = []
        
        for step in steps:
            if hasattr(step, 'step_type'):
                st = step.step_type.value if hasattr(step.step_type, 'value') else step.step_type
            else:
                st = ""
            
            if st == "llm_call":
                q = (step.input_data or {}).get("prompt", "")
                a = (step.output_data or {}).get("response", "")
                ctx = (step.input_data or {}).get("context", [])
                gt = (step.input_data or {}).get("ground_truth", "")
                
                if q and a:
                    questions.append(q)
                    answers.append(a)
                    contexts.append(ctx if isinstance(ctx, list) else [ctx])
                    ground_truths.append(gt)
        
        return {
            "question": questions,
            "answer": answers,
            "contexts": contexts,
            "ground_truth": ground_truths,
        }


class DeepEvalEvaluator:
    """
    DeepEval-based quality evaluator for agent runs.
    Measures relevancy, hallucination, toxicity, bias, and coherence.
    
    In production, this uses the actual `deepeval` library:
        from deepeval import evaluate
        from deepeval.metrics import AnswerRelevancyMetric, ...
        from deepeval.test_case import LLMTestCase
    """
    
    METRICS = [
        "answer_relevancy",
        "hallucination",
        "toxicity",
        "bias",
        "coherence",
        "contextual_relevancy",
        "faithfulness",
    ]
    
    @staticmethod
    def prepare_test_cases(run: AgentRun, steps: list) -> list:
        """Convert run steps into DeepEval test case format."""
        test_cases = []
        
        for step in steps:
            if hasattr(step, 'step_type'):
                st = step.step_type.value if hasattr(step.step_type, 'value') else step.step_type
            else:
                st = ""
            
            if st == "llm_call":
                inp = (step.input_data or {}).get("prompt", "")
                out = (step.output_data or {}).get("response", "")
                ctx = (step.input_data or {}).get("context", [])
                
                if inp and out:
                    test_cases.append({
                        "input": inp,
                        "actual_output": out,
                        "expected_output": (step.input_data or {}).get("expected", ""),
                        "context": ctx if isinstance(ctx, list) else [ctx],
                        "retrieval_context": (step.input_data or {}).get("retrieval_context", []),
                    })
        
        return test_cases
