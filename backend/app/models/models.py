"""
SQLAlchemy ORM Models for Guardian Agent – AI Risk Monitoring & Control.
Records every agent action with risk metadata, policy evaluation, and audit trails.
"""

import enum
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.database import Base


# ── Enums ────────────────────────────────────────────────────

class RunStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RETRYING = "retrying"


class StepType(str, enum.Enum):
    LLM_CALL = "llm_call"
    TOOL_USE = "tool_use"
    DATA_ACCESS = "data_access"
    DECISION = "decision"
    VALIDATION = "validation"
    ERROR = "error"
    RETRY = "retry"
    HUMAN_INPUT = "human_input"


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    OPERATOR = "operator"
    VIEWER = "viewer"


class QualityCheckType(str, enum.Enum):
    RAGAS = "ragas"
    DEEPEVAL = "deepeval"
    CUSTOM = "custom"


class NotificationType(str, enum.Enum):
    FAILURE = "failure"
    ANOMALY = "anomaly"
    COST_ALERT = "cost_alert"
    QUALITY_ALERT = "quality_alert"
    RISK_ALERT = "risk_alert"
    ACTION_BLOCKED = "action_blocked"
    APPROVAL_REQUIRED = "approval_required"
    POLICY_VIOLATION = "policy_violation"


# ── Guardian Agent Enums ─────────────────────────────────────

class RiskLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ActionDisposition(str, enum.Enum):
    ALLOWED = "allowed"
    BLOCKED = "blocked"
    REWRITTEN = "rewritten"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"


class PolicyStatus(str, enum.Enum):
    ACTIVE = "active"
    DRAFT = "draft"
    ARCHIVED = "archived"
    DISABLED = "disabled"


class ApprovalStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    AUTO_APPROVED = "auto_approved"


class AuditEventType(str, enum.Enum):
    ACTION_LOGGED = "action_logged"
    RISK_SCORED = "risk_scored"
    ACTION_BLOCKED = "action_blocked"
    ACTION_ALLOWED = "action_allowed"
    ACTION_REWRITTEN = "action_rewritten"
    APPROVAL_REQUESTED = "approval_requested"
    APPROVAL_GRANTED = "approval_granted"
    APPROVAL_DENIED = "approval_denied"
    POLICY_CREATED = "policy_created"
    POLICY_UPDATED = "policy_updated"
    POLICY_ACTIVATED = "policy_activated"
    POLICY_DISABLED = "policy_disabled"
    COMPLIANCE_CHECK = "compliance_check"


# ── Models ───────────────────────────────────────────────────

class User(Base):
    """RBAC user model."""
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.VIEWER, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    notifications = relationship("Notification", back_populates="user")


class Agent(Base):
    """Registered AI agent definitions."""
    __tablename__ = "agents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(200), nullable=False, index=True)
    description = Column(Text)
    version = Column(String(50), default="1.0.0")
    agent_type = Column(String(100))  # e.g., "langchain", "autogen", "crewai"
    config = Column(JSONB, default={})  # Agent configuration / parameters
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    runs = relationship("AgentRun", back_populates="agent", cascade="all, delete-orphan")


class AgentRun(Base):
    """A single execution of an agent from start to finish."""
    __tablename__ = "agent_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id"), nullable=False, index=True)
    parent_run_id = Column(UUID(as_uuid=True), ForeignKey("agent_runs.id"), nullable=True)
    
    # Run metadata
    status = Column(Enum(RunStatus), default=RunStatus.PENDING, nullable=False, index=True)
    trigger = Column(String(100))  # "api", "schedule", "manual", "parent_agent"
    input_data = Column(JSONB, default={})
    output_data = Column(JSONB, default={})
    error_message = Column(Text)
    error_traceback = Column(Text)

    # Cost metrics
    total_tokens = Column(Integer, default=0)
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_cost_usd = Column(Float, default=0.0)
    
    # Timing
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    duration_ms = Column(Integer)
    
    # Tracing
    trace_id = Column(String(64), index=True)
    span_id = Column(String(32))
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    agent = relationship("Agent", back_populates="runs")
    steps = relationship("RunStep", back_populates="run", cascade="all, delete-orphan", order_by="RunStep.step_order")
    quality_checks = relationship("QualityCheck", back_populates="run", cascade="all, delete-orphan")
    child_runs = relationship("AgentRun", backref="parent_run", remote_side=[id])
    notifications = relationship("Notification", back_populates="run")

    __table_args__ = (
        Index("ix_agent_runs_agent_status", "agent_id", "status"),
        Index("ix_agent_runs_created", "created_at"),
    )


class RunStep(Base):
    """Individual step within an agent run — the core audit log."""
    __tablename__ = "run_steps"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("agent_runs.id"), nullable=False, index=True)
    step_order = Column(Integer, nullable=False)
    step_type = Column(Enum(StepType), nullable=False)
    
    # Step details
    name = Column(String(200), nullable=False)
    description = Column(Text)
    input_data = Column(JSONB, default={})
    output_data = Column(JSONB, default={})
    
    # Tool usage
    tool_name = Column(String(200))
    tool_input = Column(JSONB)
    tool_output = Column(JSONB)
    
    # Data access tracking
    data_sources_accessed = Column(JSONB, default=[])  # List of data sources read/written
    
    # LLM-specific metrics
    model_name = Column(String(100))
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    cost_usd = Column(Float, default=0.0)
    
    # Error tracking
    is_error = Column(Boolean, default=False)
    error_type = Column(String(200))
    error_message = Column(Text)
    error_traceback = Column(Text)
    retry_count = Column(Integer, default=0)
    
    # Timing
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    duration_ms = Column(Integer)
    
    # Tracing
    span_id = Column(String(32))
    parent_span_id = Column(String(32))
    
    # Replay metadata
    is_replayable = Column(Boolean, default=True)
    replay_snapshot = Column(JSONB)  # Frozen state for replay

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    run = relationship("AgentRun", back_populates="steps")

    __table_args__ = (
        Index("ix_run_steps_run_order", "run_id", "step_order"),
        Index("ix_run_steps_type", "step_type"),
        Index("ix_run_steps_error", "is_error"),
    )


class QualityCheck(Base):
    """Quality evaluation results from Ragas and DeepEval."""
    __tablename__ = "quality_checks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("agent_runs.id"), nullable=False, index=True)
    
    check_type = Column(Enum(QualityCheckType), nullable=False)
    framework = Column(String(50), nullable=False)  # "ragas" or "deepeval"
    
    # Scores
    overall_score = Column(Float)
    metric_scores = Column(JSONB, default={})  # {"faithfulness": 0.95, "relevancy": 0.88, ...}
    
    # Details
    test_cases = Column(JSONB, default=[])  # Input test cases used
    raw_results = Column(JSONB, default={})  # Full framework output
    
    passed = Column(Boolean)
    failure_reasons = Column(JSONB, default=[])
    
    # Timing
    evaluated_at = Column(DateTime(timezone=True), server_default=func.now())
    duration_ms = Column(Integer)

    # Relationships
    run = relationship("AgentRun", back_populates="quality_checks")

    __table_args__ = (
        Index("ix_quality_checks_run_type", "run_id", "check_type"),
    )


class Notification(Base):
    """Real-time notifications for failures, anomalies, and alerts."""
    __tablename__ = "notifications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    run_id = Column(UUID(as_uuid=True), ForeignKey("agent_runs.id"), nullable=True)
    
    notification_type = Column(Enum(NotificationType), nullable=False)
    title = Column(String(300), nullable=False)
    message = Column(Text, nullable=False)
    metadata = Column(JSONB, default={})
    
    is_read = Column(Boolean, default=False)
    sent_at = Column(DateTime(timezone=True), server_default=func.now())
    read_at = Column(DateTime(timezone=True))

    # Relationships
    user = relationship("User", back_populates="notifications")
    run = relationship("AgentRun", back_populates="notifications")


class CostAnalytics(Base):
    """Aggregated cost analytics for optimization insights."""
    __tablename__ = "cost_analytics"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id"), nullable=False, index=True)
    
    period_start = Column(DateTime(timezone=True), nullable=False)
    period_end = Column(DateTime(timezone=True), nullable=False)
    period_type = Column(String(20), nullable=False)  # "hourly", "daily", "weekly"
    
    total_runs = Column(Integer, default=0)
    successful_runs = Column(Integer, default=0)
    failed_runs = Column(Integer, default=0)
    
    total_tokens = Column(Integer, default=0)
    total_cost_usd = Column(Float, default=0.0)
    avg_cost_per_run = Column(Float, default=0.0)
    avg_tokens_per_run = Column(Float, default=0.0)
    avg_duration_ms = Column(Float, default=0.0)
    
    model_breakdown = Column(JSONB, default={})  # {model: {tokens, cost}}
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("ix_cost_analytics_agent_period", "agent_id", "period_start"),
    )


# ═══════════════════════════════════════════════════════════════
# Guardian Agent Models — Risk Monitoring & Policy Enforcement
# ═══════════════════════════════════════════════════════════════


class PolicyRule(Base):
    """Policy rules defined in JSON/DSL for risk evaluation and compliance."""
    __tablename__ = "policy_rules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(200), nullable=False, index=True)
    description = Column(Text)
    version = Column(Integer, default=1, nullable=False)
    status = Column(Enum(PolicyStatus), default=PolicyStatus.DRAFT, nullable=False, index=True)

    # Policy definition — JSON or DSL
    rule_type = Column(String(50), nullable=False)  # "block", "alert", "rewrite", "require_approval"
    conditions = Column(JSONB, nullable=False, default={})  # JSON conditions to match
    dsl_expression = Column(Text)  # Optional DSL expression
    actions = Column(JSONB, default={})  # What to do when triggered

    # Scope & targeting
    target_agent_ids = Column(JSONB, default=[])  # Empty = all agents
    target_action_types = Column(JSONB, default=[])  # e.g., ["data_access", "tool_use"]
    severity = Column(Enum(RiskLevel), default=RiskLevel.MEDIUM, nullable=False)

    # Thresholds
    risk_threshold = Column(Float, default=0.7)  # Score above which policy activates
    auto_rewrite_enabled = Column(Boolean, default=False)
    require_approval_above = Column(Float)  # Risk score threshold for human approval

    # Metadata
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    tags = Column(JSONB, default=[])
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    creator = relationship("User", foreign_keys=[created_by])
    risk_logs = relationship("RiskLog", back_populates="policy_rule")

    __table_args__ = (
        Index("ix_policy_rules_status_severity", "status", "severity"),
        Index("ix_policy_rules_type", "rule_type"),
    )


class AgentAction(Base):
    """Detailed record of every agent action for real-time monitoring."""
    __tablename__ = "agent_actions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id"), nullable=False, index=True)
    run_id = Column(UUID(as_uuid=True), ForeignKey("agent_runs.id"), nullable=True, index=True)
    step_id = Column(UUID(as_uuid=True), ForeignKey("run_steps.id"), nullable=True)

    # Action details
    action_type = Column(String(100), nullable=False, index=True)  # "send_email", "read_db", "call_api", etc.
    action_description = Column(Text, nullable=False)
    action_payload = Column(JSONB, default={})  # Full action parameters

    # Target / resource
    target_resource = Column(String(500))  # e.g., "external_api:openai", "db:users_table"
    target_type = Column(String(100))  # "external_api", "database", "file_system", "email"
    is_external = Column(Boolean, default=False)  # Does action reach outside the system?
    is_sensitive = Column(Boolean, default=False)  # Involves PII / secrets?

    # Risk assessment (filled after scoring)
    risk_score = Column(Float)  # 0.0 - 1.0
    risk_level = Column(Enum(RiskLevel))
    risk_factors = Column(JSONB, default=[])  # Explanations from LLM

    # Disposition
    disposition = Column(Enum(ActionDisposition), default=ActionDisposition.ALLOWED, nullable=False, index=True)
    blocked_reason = Column(Text)
    original_payload = Column(JSONB)  # If rewritten, store original here
    rewritten_payload = Column(JSONB)  # The safe version

    # Timing
    occurred_at = Column(DateTime(timezone=True), server_default=func.now())
    scored_at = Column(DateTime(timezone=True))
    resolved_at = Column(DateTime(timezone=True))

    # Stream tracking
    stream_id = Column(String(100))  # Redis Stream ID

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    agent = relationship("Agent")
    run = relationship("AgentRun")
    step = relationship("RunStep")
    risk_logs = relationship("RiskLog", back_populates="action", cascade="all, delete-orphan")
    approval_requests = relationship("ApprovalRequest", back_populates="action", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_agent_actions_agent_type", "agent_id", "action_type"),
        Index("ix_agent_actions_disposition", "disposition"),
        Index("ix_agent_actions_risk", "risk_level", "risk_score"),
        Index("ix_agent_actions_occurred", "occurred_at"),
    )


class RiskLog(Base):
    """Detailed risk scoring results and policy evaluation log."""
    __tablename__ = "risk_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    action_id = Column(UUID(as_uuid=True), ForeignKey("agent_actions.id"), nullable=False, index=True)
    policy_rule_id = Column(UUID(as_uuid=True), ForeignKey("policy_rules.id"), nullable=True, index=True)

    # Risk scoring details
    risk_score = Column(Float, nullable=False)  # 0.0 - 1.0
    risk_level = Column(Enum(RiskLevel), nullable=False)
    scoring_method = Column(String(50), nullable=False)  # "llm", "rule_engine", "ml_model"
    model_used = Column(String(100))  # e.g., "gpt-4", "rule_v2.3"

    # Policy evaluation
    policy_matched = Column(Boolean, default=False)
    policy_action_taken = Column(String(50))  # "blocked", "alerted", "rewritten", "approval_requested"
    policy_details = Column(JSONB, default={})  # Full evaluation context

    # LLM reasoning (if used)
    llm_prompt = Column(Text)
    llm_response = Column(Text)
    llm_reasoning = Column(Text)  # Chain-of-thought explanation
    llm_confidence = Column(Float)

    # Factors breakdown
    risk_factors = Column(JSONB, default=[])  # [{factor, weight, score, explanation}]

    # Timing
    scored_at = Column(DateTime(timezone=True), server_default=func.now())
    scoring_duration_ms = Column(Integer)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    action = relationship("AgentAction", back_populates="risk_logs")
    policy_rule = relationship("PolicyRule", back_populates="risk_logs")

    __table_args__ = (
        Index("ix_risk_logs_action_score", "action_id", "risk_score"),
        Index("ix_risk_logs_level", "risk_level"),
        Index("ix_risk_logs_scored_at", "scored_at"),
    )


class ApprovalRequest(Base):
    """Human-in-the-loop approval workflow for high-risk actions."""
    __tablename__ = "approval_requests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    action_id = Column(UUID(as_uuid=True), ForeignKey("agent_actions.id"), nullable=False, index=True)
    policy_rule_id = Column(UUID(as_uuid=True), ForeignKey("policy_rules.id"), nullable=True)

    # Request details
    status = Column(Enum(ApprovalStatus), default=ApprovalStatus.PENDING, nullable=False, index=True)
    risk_score = Column(Float, nullable=False)
    risk_summary = Column(Text, nullable=False)  # Human-readable risk description
    recommended_action = Column(String(50))  # "approve", "reject", "rewrite"

    # Agent & action context
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id"), nullable=False)
    action_type = Column(String(100), nullable=False)
    action_summary = Column(Text, nullable=False)
    action_payload = Column(JSONB, default={})

    # Rewrite option
    suggested_rewrite = Column(JSONB)  # Auto-generated safe alternative
    rewrite_explanation = Column(Text)

    # Resolution
    reviewed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True))
    reviewer_notes = Column(Text)
    final_decision = Column(String(50))  # "approved", "rejected", "rewritten"

    # Expiry
    expires_at = Column(DateTime(timezone=True))
    auto_action_on_expiry = Column(String(50), default="reject")  # What to do if no review

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    action = relationship("AgentAction", back_populates="approval_requests")
    policy_rule = relationship("PolicyRule")
    agent = relationship("Agent")
    reviewer = relationship("User", foreign_keys=[reviewed_by])

    __table_args__ = (
        Index("ix_approval_requests_status", "status"),
        Index("ix_approval_requests_agent", "agent_id"),
        Index("ix_approval_requests_expires", "expires_at"),
    )


class AuditTrail(Base):
    """Comprehensive audit trail for all guardian decisions, human approvals, and policy changes."""
    __tablename__ = "audit_trail"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_type = Column(Enum(AuditEventType), nullable=False, index=True)

    # Context references
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id"), nullable=True)
    action_id = Column(UUID(as_uuid=True), ForeignKey("agent_actions.id"), nullable=True)
    policy_rule_id = Column(UUID(as_uuid=True), ForeignKey("policy_rules.id"), nullable=True)
    approval_id = Column(UUID(as_uuid=True), ForeignKey("approval_requests.id"), nullable=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    # Event details
    summary = Column(Text, nullable=False)
    details = Column(JSONB, default={})
    risk_score = Column(Float)
    risk_level = Column(Enum(RiskLevel))

    # Before/after state (for policy changes, rewrites)
    state_before = Column(JSONB)
    state_after = Column(JSONB)

    # Source
    source = Column(String(100))  # "risk_engine", "policy_engine", "human", "auto_rewrite"
    ip_address = Column(String(45))

    occurred_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    agent = relationship("Agent")
    user = relationship("User")

    __table_args__ = (
        Index("ix_audit_trail_event_type", "event_type"),
        Index("ix_audit_trail_agent", "agent_id"),
        Index("ix_audit_trail_occurred", "occurred_at"),
        Index("ix_audit_trail_user", "user_id"),
    )
