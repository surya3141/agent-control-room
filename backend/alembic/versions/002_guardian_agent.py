"""Guardian Agent tables - policy_rules, agent_actions, risk_logs, approval_requests, audit_trail

Revision ID: 002_guardian_agent
Revises: 001_initial
Create Date: 2026-02-27 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

# revision identifiers, used by Alembic
revision = '002_guardian_agent'
down_revision = '001_initial'
branch_labels = None
depends_on = None


def upgrade():
    # ── policy_rules ─────────────────────────────────
    op.create_table(
        'policy_rules',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('version', sa.Integer, default=1, nullable=False),
        sa.Column('status', sa.Enum('active', 'draft', 'archived', 'disabled', name='policystatus'), nullable=False, server_default='draft'),
        sa.Column('rule_type', sa.String(50), nullable=False),
        sa.Column('conditions', JSONB, nullable=False, server_default='{}'),
        sa.Column('dsl_expression', sa.Text),
        sa.Column('actions', JSONB, server_default='{}'),
        sa.Column('target_agent_ids', JSONB, server_default='[]'),
        sa.Column('target_action_types', JSONB, server_default='[]'),
        sa.Column('severity', sa.Enum('low', 'medium', 'high', 'critical', name='risklevel'), nullable=False, server_default='medium'),
        sa.Column('risk_threshold', sa.Float, default=0.7),
        sa.Column('auto_rewrite_enabled', sa.Boolean, default=False),
        sa.Column('require_approval_above', sa.Float),
        sa.Column('created_by', UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('tags', JSONB, server_default='[]'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index('ix_policy_rules_name', 'policy_rules', ['name'])
    op.create_index('ix_policy_rules_status_severity', 'policy_rules', ['status', 'severity'])
    op.create_index('ix_policy_rules_type', 'policy_rules', ['rule_type'])

    # ── agent_actions ────────────────────────────────
    op.create_table(
        'agent_actions',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('agent_id', UUID(as_uuid=True), sa.ForeignKey('agents.id'), nullable=False),
        sa.Column('run_id', UUID(as_uuid=True), sa.ForeignKey('agent_runs.id'), nullable=True),
        sa.Column('step_id', UUID(as_uuid=True), sa.ForeignKey('run_steps.id'), nullable=True),
        sa.Column('action_type', sa.String(100), nullable=False),
        sa.Column('action_description', sa.Text, nullable=False),
        sa.Column('action_payload', JSONB, server_default='{}'),
        sa.Column('target_resource', sa.String(500)),
        sa.Column('target_type', sa.String(100)),
        sa.Column('is_external', sa.Boolean, default=False),
        sa.Column('is_sensitive', sa.Boolean, default=False),
        sa.Column('risk_score', sa.Float),
        sa.Column('risk_level', sa.Enum('low', 'medium', 'high', 'critical', name='risklevel', create_type=False)),
        sa.Column('risk_factors', JSONB, server_default='[]'),
        sa.Column('disposition', sa.Enum('allowed', 'blocked', 'rewritten', 'pending_approval', 'approved', 'rejected', name='actiondisposition'), nullable=False, server_default='allowed'),
        sa.Column('blocked_reason', sa.Text),
        sa.Column('original_payload', JSONB),
        sa.Column('rewritten_payload', JSONB),
        sa.Column('occurred_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('scored_at', sa.DateTime(timezone=True)),
        sa.Column('resolved_at', sa.DateTime(timezone=True)),
        sa.Column('stream_id', sa.String(100)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index('ix_agent_actions_agent_id', 'agent_actions', ['agent_id'])
    op.create_index('ix_agent_actions_run_id', 'agent_actions', ['run_id'])
    op.create_index('ix_agent_actions_action_type', 'agent_actions', ['action_type'])
    op.create_index('ix_agent_actions_agent_type', 'agent_actions', ['agent_id', 'action_type'])
    op.create_index('ix_agent_actions_disposition', 'agent_actions', ['disposition'])
    op.create_index('ix_agent_actions_risk', 'agent_actions', ['risk_level', 'risk_score'])
    op.create_index('ix_agent_actions_occurred', 'agent_actions', ['occurred_at'])

    # ── risk_logs ────────────────────────────────────
    op.create_table(
        'risk_logs',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('action_id', UUID(as_uuid=True), sa.ForeignKey('agent_actions.id'), nullable=False),
        sa.Column('policy_rule_id', UUID(as_uuid=True), sa.ForeignKey('policy_rules.id'), nullable=True),
        sa.Column('risk_score', sa.Float, nullable=False),
        sa.Column('risk_level', sa.Enum('low', 'medium', 'high', 'critical', name='risklevel', create_type=False), nullable=False),
        sa.Column('scoring_method', sa.String(50), nullable=False),
        sa.Column('model_used', sa.String(100)),
        sa.Column('policy_matched', sa.Boolean, default=False),
        sa.Column('policy_action_taken', sa.String(50)),
        sa.Column('policy_details', JSONB, server_default='{}'),
        sa.Column('llm_prompt', sa.Text),
        sa.Column('llm_response', sa.Text),
        sa.Column('llm_reasoning', sa.Text),
        sa.Column('llm_confidence', sa.Float),
        sa.Column('risk_factors', JSONB, server_default='[]'),
        sa.Column('scored_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('scoring_duration_ms', sa.Integer),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index('ix_risk_logs_action_id', 'risk_logs', ['action_id'])
    op.create_index('ix_risk_logs_policy_rule_id', 'risk_logs', ['policy_rule_id'])
    op.create_index('ix_risk_logs_action_score', 'risk_logs', ['action_id', 'risk_score'])
    op.create_index('ix_risk_logs_level', 'risk_logs', ['risk_level'])
    op.create_index('ix_risk_logs_scored_at', 'risk_logs', ['scored_at'])

    # ── approval_requests ────────────────────────────
    op.create_table(
        'approval_requests',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('action_id', UUID(as_uuid=True), sa.ForeignKey('agent_actions.id'), nullable=False),
        sa.Column('policy_rule_id', UUID(as_uuid=True), sa.ForeignKey('policy_rules.id'), nullable=True),
        sa.Column('status', sa.Enum('pending', 'approved', 'rejected', 'expired', 'auto_approved', name='approvalstatus'), nullable=False, server_default='pending'),
        sa.Column('risk_score', sa.Float, nullable=False),
        sa.Column('risk_summary', sa.Text, nullable=False),
        sa.Column('recommended_action', sa.String(50)),
        sa.Column('agent_id', UUID(as_uuid=True), sa.ForeignKey('agents.id'), nullable=False),
        sa.Column('action_type', sa.String(100), nullable=False),
        sa.Column('action_summary', sa.Text, nullable=False),
        sa.Column('action_payload', JSONB, server_default='{}'),
        sa.Column('suggested_rewrite', JSONB),
        sa.Column('rewrite_explanation', sa.Text),
        sa.Column('reviewed_by', UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(timezone=True)),
        sa.Column('reviewer_notes', sa.Text),
        sa.Column('final_decision', sa.String(50)),
        sa.Column('expires_at', sa.DateTime(timezone=True)),
        sa.Column('auto_action_on_expiry', sa.String(50), server_default='reject'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index('ix_approval_requests_action_id', 'approval_requests', ['action_id'])
    op.create_index('ix_approval_requests_status', 'approval_requests', ['status'])
    op.create_index('ix_approval_requests_agent', 'approval_requests', ['agent_id'])
    op.create_index('ix_approval_requests_expires', 'approval_requests', ['expires_at'])

    # ── audit_trail ──────────────────────────────────
    op.create_table(
        'audit_trail',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('event_type', sa.Enum(
            'action_logged', 'risk_scored', 'action_blocked', 'action_allowed',
            'action_rewritten', 'approval_requested', 'approval_granted',
            'approval_denied', 'policy_created', 'policy_updated',
            'policy_activated', 'policy_disabled', 'compliance_check',
            name='auditeventtype'
        ), nullable=False),
        sa.Column('agent_id', UUID(as_uuid=True), sa.ForeignKey('agents.id'), nullable=True),
        sa.Column('action_id', UUID(as_uuid=True), sa.ForeignKey('agent_actions.id'), nullable=True),
        sa.Column('policy_rule_id', UUID(as_uuid=True), sa.ForeignKey('policy_rules.id'), nullable=True),
        sa.Column('approval_id', UUID(as_uuid=True), sa.ForeignKey('approval_requests.id'), nullable=True),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('summary', sa.Text, nullable=False),
        sa.Column('details', JSONB, server_default='{}'),
        sa.Column('risk_score', sa.Float),
        sa.Column('risk_level', sa.Enum('low', 'medium', 'high', 'critical', name='risklevel', create_type=False)),
        sa.Column('state_before', JSONB),
        sa.Column('state_after', JSONB),
        sa.Column('source', sa.String(100)),
        sa.Column('ip_address', sa.String(45)),
        sa.Column('occurred_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index('ix_audit_trail_event_type', 'audit_trail', ['event_type'])
    op.create_index('ix_audit_trail_agent', 'audit_trail', ['agent_id'])
    op.create_index('ix_audit_trail_occurred', 'audit_trail', ['occurred_at'])
    op.create_index('ix_audit_trail_user', 'audit_trail', ['user_id'])


def downgrade():
    op.drop_table('audit_trail')
    op.drop_table('approval_requests')
    op.drop_table('risk_logs')
    op.drop_table('agent_actions')
    op.drop_table('policy_rules')

    # Drop enum types
    op.execute("DROP TYPE IF EXISTS auditeventtype")
    op.execute("DROP TYPE IF EXISTS approvalstatus")
    op.execute("DROP TYPE IF EXISTS actiondisposition")
    op.execute("DROP TYPE IF EXISTS policystatus")
    op.execute("DROP TYPE IF EXISTS risklevel")
