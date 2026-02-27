"""
Pydantic schemas for Guardian Agent – request/response validation.
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field, EmailStr


# ── Base Schemas ─────────────────────────────────────────────

class TimestampMixin(BaseModel):
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# ── User / Auth Schemas ─────────────────────────────────────

class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., min_length=8)
    role: str = "viewer"


class UserResponse(BaseModel):
    id: UUID
    username: str
    email: str
    role: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class LoginRequest(BaseModel):
    username: str
    password: str


# ── Agent Schemas ────────────────────────────────────────────

class AgentCreate(BaseModel):
    name: str = Field(..., max_length=200)
    description: Optional[str] = None
    version: str = "1.0.0"
    agent_type: Optional[str] = None
    config: dict[str, Any] = {}


class AgentUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    version: Optional[str] = None
    agent_type: Optional[str] = None
    config: Optional[dict[str, Any]] = None
    is_active: Optional[bool] = None


class AgentResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    version: str
    agent_type: Optional[str]
    config: dict[str, Any]
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Agent Run Schemas ────────────────────────────────────────

class RunCreate(BaseModel):
    agent_id: UUID
    trigger: str = "api"
    input_data: dict[str, Any] = {}
    parent_run_id: Optional[UUID] = None


class RunUpdate(BaseModel):
    status: Optional[str] = None
    output_data: Optional[dict[str, Any]] = None
    error_message: Optional[str] = None
    total_tokens: Optional[int] = None
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_cost_usd: Optional[float] = None


class RunStepCreate(BaseModel):
    step_order: int
    step_type: str
    name: str
    description: Optional[str] = None
    input_data: dict[str, Any] = {}
    output_data: dict[str, Any] = {}
    tool_name: Optional[str] = None
    tool_input: Optional[dict[str, Any]] = None
    tool_output: Optional[dict[str, Any]] = None
    data_sources_accessed: list[str] = []
    model_name: Optional[str] = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    is_error: bool = False
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    error_traceback: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_ms: Optional[int] = None
    replay_snapshot: Optional[dict[str, Any]] = None


class RunStepResponse(BaseModel):
    id: UUID
    run_id: UUID
    step_order: int
    step_type: str
    name: str
    description: Optional[str]
    input_data: dict[str, Any]
    output_data: dict[str, Any]
    tool_name: Optional[str]
    tool_input: Optional[dict[str, Any]]
    tool_output: Optional[dict[str, Any]]
    data_sources_accessed: Optional[list]
    model_name: Optional[str]
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost_usd: float
    is_error: bool
    error_type: Optional[str]
    error_message: Optional[str]
    error_traceback: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_ms: Optional[int]
    is_replayable: bool
    replay_snapshot: Optional[dict[str, Any]]
    created_at: datetime

    model_config = {"from_attributes": True}


class RunResponse(BaseModel):
    id: UUID
    agent_id: UUID
    parent_run_id: Optional[UUID]
    status: str
    trigger: Optional[str]
    input_data: dict[str, Any]
    output_data: dict[str, Any]
    error_message: Optional[str]
    total_tokens: int
    prompt_tokens: int
    completion_tokens: int
    total_cost_usd: float
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_ms: Optional[int]
    trace_id: Optional[str]
    created_at: datetime
    steps: list[RunStepResponse] = []

    model_config = {"from_attributes": True}


class RunSummaryResponse(BaseModel):
    """Lightweight run without steps for list views."""
    id: UUID
    agent_id: UUID
    status: str
    trigger: Optional[str]
    total_tokens: int
    total_cost_usd: float
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_ms: Optional[int]
    created_at: datetime
    error_message: Optional[str]

    model_config = {"from_attributes": True}


# ── Quality Check Schemas ────────────────────────────────────

class QualityCheckCreate(BaseModel):
    run_id: UUID
    check_type: str = "ragas"
    framework: str = "ragas"
    test_cases: list[dict[str, Any]] = []


class QualityCheckResponse(BaseModel):
    id: UUID
    run_id: UUID
    check_type: str
    framework: str
    overall_score: Optional[float]
    metric_scores: dict[str, Any]
    test_cases: list
    passed: Optional[bool]
    failure_reasons: list
    evaluated_at: datetime
    duration_ms: Optional[int]

    model_config = {"from_attributes": True}


# ── Notification Schemas ─────────────────────────────────────

class NotificationResponse(BaseModel):
    id: UUID
    notification_type: str
    title: str
    message: str
    metadata: dict[str, Any]
    is_read: bool
    sent_at: datetime
    read_at: Optional[datetime]

    model_config = {"from_attributes": True}


# ── Cost Analytics Schemas ───────────────────────────────────

class CostAnalyticsResponse(BaseModel):
    id: UUID
    agent_id: UUID
    period_start: datetime
    period_end: datetime
    period_type: str
    total_runs: int
    successful_runs: int
    failed_runs: int
    total_tokens: int
    total_cost_usd: float
    avg_cost_per_run: float
    avg_tokens_per_run: float
    avg_duration_ms: float
    model_breakdown: dict[str, Any]

    model_config = {"from_attributes": True}


# ── Replay Schemas ───────────────────────────────────────────

class ReplayRequest(BaseModel):
    run_id: UUID
    start_step: int = 0
    end_step: Optional[int] = None
    speed: float = 1.0  # Playback speed multiplier


class ReplayStepResponse(BaseModel):
    step: RunStepResponse
    state_before: Optional[dict[str, Any]] = None
    state_after: Optional[dict[str, Any]] = None
    diff: Optional[dict[str, Any]] = None


class ReplayResponse(BaseModel):
    run_id: UUID
    agent_id: UUID
    status: str
    total_steps: int
    steps: list[ReplayStepResponse]
    error_step: Optional[int] = None


# ── Pagination ───────────────────────────────────────────────

class PaginatedResponse(BaseModel):
    items: list[Any]
    total: int
    page: int
    page_size: int
    total_pages: int


# ── Dashboard Stats ──────────────────────────────────────────

class DashboardStats(BaseModel):
    total_agents: int
    total_runs: int
    active_runs: int
    failed_runs_24h: int
    total_cost_24h: float
    total_tokens_24h: int
    avg_quality_score: Optional[float]
    success_rate: float


# ═══════════════════════════════════════════════════════════════
# Guardian Agent Schemas — Risk Monitoring & Policy Enforcement
# ═══════════════════════════════════════════════════════════════


# ── Policy Rule Schemas ──────────────────────────────────────

class PolicyRuleCreate(BaseModel):
    name: str = Field(..., max_length=200)
    description: Optional[str] = None
    rule_type: str = Field(..., max_length=50)  # "block", "alert", "rewrite", "require_approval"
    conditions: dict[str, Any] = {}
    dsl_expression: Optional[str] = None
    actions: dict[str, Any] = {}
    target_agent_ids: list[str] = []
    target_action_types: list[str] = []
    severity: str = "medium"
    risk_threshold: float = Field(0.7, ge=0.0, le=1.0)
    auto_rewrite_enabled: bool = False
    require_approval_above: Optional[float] = Field(None, ge=0.0, le=1.0)
    tags: list[str] = []


class PolicyRuleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    rule_type: Optional[str] = None
    conditions: Optional[dict[str, Any]] = None
    dsl_expression: Optional[str] = None
    actions: Optional[dict[str, Any]] = None
    target_agent_ids: Optional[list[str]] = None
    target_action_types: Optional[list[str]] = None
    severity: Optional[str] = None
    status: Optional[str] = None
    risk_threshold: Optional[float] = Field(None, ge=0.0, le=1.0)
    auto_rewrite_enabled: Optional[bool] = None
    require_approval_above: Optional[float] = Field(None, ge=0.0, le=1.0)
    tags: Optional[list[str]] = None


class PolicyRuleResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    version: int
    status: str
    rule_type: str
    conditions: dict[str, Any]
    dsl_expression: Optional[str]
    actions: dict[str, Any]
    target_agent_ids: list
    target_action_types: list
    severity: str
    risk_threshold: float
    auto_rewrite_enabled: bool
    require_approval_above: Optional[float]
    tags: list
    created_by: Optional[UUID]
    created_at: datetime
    updated_at: Optional[datetime]

    model_config = {"from_attributes": True}


# ── Agent Action Schemas ─────────────────────────────────────

class AgentActionCreate(BaseModel):
    agent_id: UUID
    run_id: Optional[UUID] = None
    step_id: Optional[UUID] = None
    action_type: str = Field(..., max_length=100)
    action_description: str
    action_payload: dict[str, Any] = {}
    target_resource: Optional[str] = None
    target_type: Optional[str] = None
    is_external: bool = False
    is_sensitive: bool = False


class AgentActionResponse(BaseModel):
    id: UUID
    agent_id: UUID
    run_id: Optional[UUID]
    step_id: Optional[UUID]
    action_type: str
    action_description: str
    action_payload: dict[str, Any]
    target_resource: Optional[str]
    target_type: Optional[str]
    is_external: bool
    is_sensitive: bool
    risk_score: Optional[float]
    risk_level: Optional[str]
    risk_factors: list
    disposition: str
    blocked_reason: Optional[str]
    original_payload: Optional[dict[str, Any]]
    rewritten_payload: Optional[dict[str, Any]]
    occurred_at: datetime
    scored_at: Optional[datetime]
    resolved_at: Optional[datetime]
    stream_id: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class AgentActionSummary(BaseModel):
    """Lightweight action summary for list views."""
    id: UUID
    agent_id: UUID
    action_type: str
    action_description: str
    risk_score: Optional[float]
    risk_level: Optional[str]
    disposition: str
    is_external: bool
    is_sensitive: bool
    occurred_at: datetime

    model_config = {"from_attributes": True}


# ── Risk Log Schemas ─────────────────────────────────────────

class RiskLogResponse(BaseModel):
    id: UUID
    action_id: UUID
    policy_rule_id: Optional[UUID]
    risk_score: float
    risk_level: str
    scoring_method: str
    model_used: Optional[str]
    policy_matched: bool
    policy_action_taken: Optional[str]
    policy_details: dict[str, Any]
    llm_reasoning: Optional[str]
    llm_confidence: Optional[float]
    risk_factors: list
    scored_at: datetime
    scoring_duration_ms: Optional[int]

    model_config = {"from_attributes": True}


class RiskScoreRequest(BaseModel):
    """Manual risk score request."""
    action_id: UUID
    force_rescore: bool = False


# ── Approval Schemas ─────────────────────────────────────────

class ApprovalRequestResponse(BaseModel):
    id: UUID
    action_id: UUID
    policy_rule_id: Optional[UUID]
    status: str
    risk_score: float
    risk_summary: str
    recommended_action: Optional[str]
    agent_id: UUID
    action_type: str
    action_summary: str
    action_payload: dict[str, Any]
    suggested_rewrite: Optional[dict[str, Any]]
    rewrite_explanation: Optional[str]
    reviewed_by: Optional[UUID]
    reviewed_at: Optional[datetime]
    reviewer_notes: Optional[str]
    final_decision: Optional[str]
    expires_at: Optional[datetime]
    auto_action_on_expiry: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]

    model_config = {"from_attributes": True}


class ApprovalDecision(BaseModel):
    decision: str = Field(..., pattern="^(approved|rejected|rewritten)$")
    reviewer_notes: Optional[str] = None
    rewritten_payload: Optional[dict[str, Any]] = None  # If decision is "rewritten"


# ── Audit Trail Schemas ──────────────────────────────────────

class AuditTrailResponse(BaseModel):
    id: UUID
    event_type: str
    agent_id: Optional[UUID]
    action_id: Optional[UUID]
    policy_rule_id: Optional[UUID]
    approval_id: Optional[UUID]
    user_id: Optional[UUID]
    summary: str
    details: dict[str, Any]
    risk_score: Optional[float]
    risk_level: Optional[str]
    state_before: Optional[dict[str, Any]]
    state_after: Optional[dict[str, Any]]
    source: Optional[str]
    occurred_at: datetime

    model_config = {"from_attributes": True}


# ── Guardian Dashboard Stats ─────────────────────────────────

class GuardianDashboardStats(BaseModel):
    total_actions_monitored: int
    actions_blocked_24h: int
    actions_pending_approval: int
    avg_risk_score_24h: Optional[float]
    high_risk_actions_24h: int
    active_policies: int
    compliance_score: Optional[float]
    total_rewrites_24h: int


class RiskDistribution(BaseModel):
    risk_level: str
    count: int
    percentage: float


class PolicyEffectivenessStats(BaseModel):
    policy_id: UUID
    policy_name: str
    total_evaluations: int
    actions_blocked: int
    actions_rewritten: int
    approvals_requested: int
    avg_risk_score_matched: Optional[float]
