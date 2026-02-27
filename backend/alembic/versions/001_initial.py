"""Initial migration - create all tables

Revision ID: 001_initial
Revises: 
Create Date: 2026-02-27
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision: str = "001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Users table
    op.create_table(
        "users",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("username", sa.String(100), unique=True, nullable=False, index=True),
        sa.Column("email", sa.String(255), unique=True, nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("role", sa.Enum("admin", "operator", "viewer", name="userrole"), default="viewer"),
        sa.Column("is_active", sa.Boolean, default=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # Agents table
    op.create_table(
        "agents",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False, index=True),
        sa.Column("description", sa.Text),
        sa.Column("version", sa.String(50), default="1.0.0"),
        sa.Column("agent_type", sa.String(100)),
        sa.Column("config", JSONB, default={}),
        sa.Column("is_active", sa.Boolean, default=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # Agent runs table
    op.create_table(
        "agent_runs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("agent_id", UUID(as_uuid=True), sa.ForeignKey("agents.id"), nullable=False),
        sa.Column("parent_run_id", UUID(as_uuid=True), sa.ForeignKey("agent_runs.id")),
        sa.Column("status", sa.Enum("pending", "running", "completed", "failed", "cancelled", "retrying", name="runstatus"), default="pending"),
        sa.Column("trigger", sa.String(100)),
        sa.Column("input_data", JSONB, default={}),
        sa.Column("output_data", JSONB, default={}),
        sa.Column("error_message", sa.Text),
        sa.Column("error_traceback", sa.Text),
        sa.Column("total_tokens", sa.Integer, default=0),
        sa.Column("prompt_tokens", sa.Integer, default=0),
        sa.Column("completion_tokens", sa.Integer, default=0),
        sa.Column("total_cost_usd", sa.Float, default=0.0),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("duration_ms", sa.Integer),
        sa.Column("trace_id", sa.String(64), index=True),
        sa.Column("span_id", sa.String(32)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_agent_runs_agent_status", "agent_runs", ["agent_id", "status"])
    op.create_index("ix_agent_runs_created", "agent_runs", ["created_at"])

    # Run steps table
    op.create_table(
        "run_steps",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("run_id", UUID(as_uuid=True), sa.ForeignKey("agent_runs.id"), nullable=False),
        sa.Column("step_order", sa.Integer, nullable=False),
        sa.Column("step_type", sa.Enum("llm_call", "tool_use", "data_access", "decision", "validation", "error", "retry", "human_input", name="steptype")),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("input_data", JSONB, default={}),
        sa.Column("output_data", JSONB, default={}),
        sa.Column("tool_name", sa.String(200)),
        sa.Column("tool_input", JSONB),
        sa.Column("tool_output", JSONB),
        sa.Column("data_sources_accessed", JSONB, default=[]),
        sa.Column("model_name", sa.String(100)),
        sa.Column("prompt_tokens", sa.Integer, default=0),
        sa.Column("completion_tokens", sa.Integer, default=0),
        sa.Column("total_tokens", sa.Integer, default=0),
        sa.Column("cost_usd", sa.Float, default=0.0),
        sa.Column("is_error", sa.Boolean, default=False),
        sa.Column("error_type", sa.String(200)),
        sa.Column("error_message", sa.Text),
        sa.Column("error_traceback", sa.Text),
        sa.Column("retry_count", sa.Integer, default=0),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("duration_ms", sa.Integer),
        sa.Column("span_id", sa.String(32)),
        sa.Column("parent_span_id", sa.String(32)),
        sa.Column("is_replayable", sa.Boolean, default=True),
        sa.Column("replay_snapshot", JSONB),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_run_steps_run_order", "run_steps", ["run_id", "step_order"])
    op.create_index("ix_run_steps_type", "run_steps", ["step_type"])
    op.create_index("ix_run_steps_error", "run_steps", ["is_error"])

    # Quality checks table
    op.create_table(
        "quality_checks",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("run_id", UUID(as_uuid=True), sa.ForeignKey("agent_runs.id"), nullable=False),
        sa.Column("check_type", sa.Enum("ragas", "deepeval", "custom", name="qualitychecktype")),
        sa.Column("framework", sa.String(50), nullable=False),
        sa.Column("overall_score", sa.Float),
        sa.Column("metric_scores", JSONB, default={}),
        sa.Column("test_cases", JSONB, default=[]),
        sa.Column("raw_results", JSONB, default={}),
        sa.Column("passed", sa.Boolean),
        sa.Column("failure_reasons", JSONB, default=[]),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("duration_ms", sa.Integer),
    )
    op.create_index("ix_quality_checks_run_type", "quality_checks", ["run_id", "check_type"])

    # Notifications table
    op.create_table(
        "notifications",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id")),
        sa.Column("run_id", UUID(as_uuid=True), sa.ForeignKey("agent_runs.id")),
        sa.Column("notification_type", sa.Enum("failure", "anomaly", "cost_alert", "quality_alert", name="notificationtype")),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("message", sa.Text, nullable=False),
        sa.Column("metadata", JSONB, default={}),
        sa.Column("is_read", sa.Boolean, default=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("read_at", sa.DateTime(timezone=True)),
    )

    # Cost analytics table
    op.create_table(
        "cost_analytics",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("agent_id", UUID(as_uuid=True), sa.ForeignKey("agents.id"), nullable=False),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("period_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("period_type", sa.String(20), nullable=False),
        sa.Column("total_runs", sa.Integer, default=0),
        sa.Column("successful_runs", sa.Integer, default=0),
        sa.Column("failed_runs", sa.Integer, default=0),
        sa.Column("total_tokens", sa.Integer, default=0),
        sa.Column("total_cost_usd", sa.Float, default=0.0),
        sa.Column("avg_cost_per_run", sa.Float, default=0.0),
        sa.Column("avg_tokens_per_run", sa.Float, default=0.0),
        sa.Column("avg_duration_ms", sa.Float, default=0.0),
        sa.Column("model_breakdown", JSONB, default={}),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_cost_analytics_agent_period", "cost_analytics", ["agent_id", "period_start"])


def downgrade() -> None:
    op.drop_table("cost_analytics")
    op.drop_table("notifications")
    op.drop_table("quality_checks")
    op.drop_table("run_steps")
    op.drop_table("agent_runs")
    op.drop_table("agents")
    op.drop_table("users")
    
    # Drop enums
    op.execute("DROP TYPE IF EXISTS userrole")
    op.execute("DROP TYPE IF EXISTS runstatus")
    op.execute("DROP TYPE IF EXISTS steptype")
    op.execute("DROP TYPE IF EXISTS qualitychecktype")
    op.execute("DROP TYPE IF EXISTS notificationtype")
