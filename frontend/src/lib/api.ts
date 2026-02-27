/**
 * API client for Guardian Agent backend.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

interface FetchOptions extends RequestInit {
  token?: string;
}

async function apiFetch<T>(path: string, options: FetchOptions = {}): Promise<T> {
  const { token, ...fetchOptions } = options;
  
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  };
  
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  
  const response = await fetch(`${API_BASE}${path}`, {
    ...fetchOptions,
    headers,
  });
  
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || `API Error: ${response.status}`);
  }
  
  return response.json();
}

// ── Dashboard ────────────────────────────────────────────────

export async function fetchDashboardStats() {
  return apiFetch<DashboardStats>('/dashboard/stats');
}

export async function fetchRecentRuns(limit = 20) {
  return apiFetch<RecentRun[]>(`/dashboard/recent-runs?limit=${limit}`);
}

export async function fetchStatusDistribution() {
  return apiFetch<StatusDistribution[]>('/dashboard/status-distribution');
}

// ── Agents ───────────────────────────────────────────────────

export async function fetchAgents(params?: { skip?: number; limit?: number; search?: string }) {
  const searchParams = new URLSearchParams();
  if (params?.skip) searchParams.set('skip', String(params.skip));
  if (params?.limit) searchParams.set('limit', String(params.limit));
  if (params?.search) searchParams.set('search', params.search);
  return apiFetch<Agent[]>(`/agents/?${searchParams}`);
}

export async function fetchAgent(id: string) {
  return apiFetch<Agent>(`/agents/${id}`);
}

// ── Runs ─────────────────────────────────────────────────────

export async function fetchRuns(params?: RunQueryParams) {
  const searchParams = new URLSearchParams();
  if (params?.page) searchParams.set('page', String(params.page));
  if (params?.page_size) searchParams.set('page_size', String(params.page_size));
  if (params?.agent_id) searchParams.set('agent_id', params.agent_id);
  if (params?.status) searchParams.set('status', params.status);
  if (params?.has_errors !== undefined) searchParams.set('has_errors', String(params.has_errors));
  return apiFetch<PaginatedResponse<RunSummary>>(`/runs/?${searchParams}`);
}

export async function fetchRun(id: string) {
  return apiFetch<RunDetail>(`/runs/${id}`);
}

export async function fetchRunTimeline(id: string) {
  return apiFetch<TimelineResponse>(`/runs/${id}/timeline`);
}

export async function fetchRunSteps(id: string, params?: { step_type?: string; errors_only?: boolean }) {
  const searchParams = new URLSearchParams();
  if (params?.step_type) searchParams.set('step_type', params.step_type);
  if (params?.errors_only) searchParams.set('errors_only', 'true');
  return apiFetch<RunStep[]>(`/runs/${id}/steps?${searchParams}`);
}

// ── Replay ───────────────────────────────────────────────────

export async function fetchReplayData(runId: string, startStep = 0, endStep?: number) {
  const params = new URLSearchParams({ start_step: String(startStep) });
  if (endStep !== undefined) params.set('end_step', String(endStep));
  return apiFetch<ReplayData>(`/replay/${runId}?${params}`);
}

// ── Quality ──────────────────────────────────────────────────

export async function fetchQualityChecks(params?: { run_id?: string; framework?: string }) {
  const searchParams = new URLSearchParams();
  if (params?.run_id) searchParams.set('run_id', params.run_id);
  if (params?.framework) searchParams.set('framework', params.framework);
  return apiFetch<QualityCheck[]>(`/quality/?${searchParams}`);
}

export async function fetchQualitySummary() {
  return apiFetch<QualitySummary[]>('/quality/summary/stats');
}

export async function triggerQualityCheck(runId: string, framework: string) {
  return apiFetch('/quality/trigger', {
    method: 'POST',
    body: JSON.stringify({ run_id: runId, framework }),
  });
}

// ── Analytics ────────────────────────────────────────────────

export async function fetchTokenUsage(agentId?: string) {
  const params = agentId ? `?agent_id=${agentId}` : '';
  return apiFetch<TokenUsage[]>(`/analytics/token-usage${params}`);
}

export async function fetchCostOptimization(agentId?: string) {
  const params = agentId ? `?agent_id=${agentId}` : '';
  return apiFetch<CostOptimization>(`/analytics/cost-optimization${params}`);
}

// ── Notifications ────────────────────────────────────────────

export async function fetchNotifications(params?: { is_read?: boolean; limit?: number }) {
  const searchParams = new URLSearchParams();
  if (params?.is_read !== undefined) searchParams.set('is_read', String(params.is_read));
  if (params?.limit) searchParams.set('limit', String(params.limit));
  return apiFetch<Notification[]>(`/notifications/?${searchParams}`);
}

export async function fetchUnreadCount() {
  return apiFetch<{ unread_count: number }>('/notifications/unread-count');
}

export async function markNotificationRead(id: string) {
  return apiFetch(`/notifications/${id}/read`, { method: 'PATCH' });
}

// ── Types ────────────────────────────────────────────────────

export interface DashboardStats {
  total_agents: number;
  total_runs: number;
  active_runs: number;
  failed_runs_24h: number;
  total_cost_24h: number;
  total_tokens_24h: number;
  avg_quality_score: number | null;
  success_rate: number;
}

export interface RecentRun {
  id: string;
  agent_id: string;
  status: string;
  trigger: string | null;
  total_tokens: number;
  total_cost_usd: number;
  duration_ms: number | null;
  created_at: string;
  error_message: string | null;
}

export interface StatusDistribution {
  status: string;
  count: number;
}

export interface Agent {
  id: string;
  name: string;
  description: string | null;
  version: string;
  agent_type: string | null;
  config: Record<string, any>;
  is_active: boolean;
  created_at: string;
}

export interface RunSummary {
  id: string;
  agent_id: string;
  status: string;
  trigger: string | null;
  total_tokens: number;
  total_cost_usd: number;
  started_at: string | null;
  completed_at: string | null;
  duration_ms: number | null;
  created_at: string;
  error_message: string | null;
}

export interface RunStep {
  id: string;
  run_id: string;
  step_order: number;
  step_type: string;
  name: string;
  description: string | null;
  input_data: Record<string, any>;
  output_data: Record<string, any>;
  tool_name: string | null;
  tool_input: Record<string, any> | null;
  tool_output: Record<string, any> | null;
  data_sources_accessed: string[];
  model_name: string | null;
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  cost_usd: number;
  is_error: boolean;
  error_type: string | null;
  error_message: string | null;
  error_traceback: string | null;
  started_at: string | null;
  completed_at: string | null;
  duration_ms: number | null;
  is_replayable: boolean;
  replay_snapshot: Record<string, any> | null;
}

export interface RunDetail extends RunSummary {
  parent_run_id: string | null;
  input_data: Record<string, any>;
  output_data: Record<string, any>;
  prompt_tokens: number;
  completion_tokens: number;
  trace_id: string | null;
  steps: RunStep[];
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface RunQueryParams {
  page?: number;
  page_size?: number;
  agent_id?: string;
  status?: string;
  has_errors?: boolean;
  start_date?: string;
  end_date?: string;
}

export interface TimelineResponse {
  run_id: string;
  timeline: TimelineEntry[];
}

export interface TimelineEntry {
  id: string;
  order: number;
  name: string;
  type: string;
  started_at: string | null;
  completed_at: string | null;
  duration_ms: number | null;
  is_error: boolean;
  tokens: number;
  cost: number;
  tool: string | null;
  model: string | null;
}

export interface ReplayData {
  run_id: string;
  agent_id: string;
  status: string;
  total_steps: number;
  steps: ReplayStep[];
  error_step: number | null;
}

export interface ReplayStep {
  step: Record<string, any>;
  state_before: Record<string, any>;
  state_after: Record<string, any>;
  diff: {
    added: Record<string, any>;
    modified: Record<string, any>;
    removed: Record<string, any>;
  };
}

export interface QualityCheck {
  id: string;
  run_id: string;
  check_type: string;
  framework: string;
  overall_score: number | null;
  metric_scores: Record<string, number>;
  passed: boolean | null;
  failure_reasons: string[];
  evaluated_at: string;
  duration_ms: number | null;
}

export interface QualitySummary {
  framework: string;
  total_checks: number;
  avg_score: number | null;
  min_score: number | null;
  max_score: number | null;
  passed_count: number;
  failed_count: number;
  pass_rate: number;
}

export interface TokenUsage {
  model: string;
  total_prompt_tokens: number;
  total_completion_tokens: number;
  total_tokens: number;
  total_cost: number;
  call_count: number;
  avg_tokens_per_call: number;
}

export interface CostOptimization {
  most_expensive_runs: Array<{
    run_id: string;
    agent_id: string;
    cost: number;
    tokens: number;
    status: string;
  }>;
  costliest_step_types: Array<{
    step_type: string;
    tool_name: string | null;
    avg_tokens: number;
    avg_cost: number;
    count: number;
  }>;
  recommendations: string[];
}

export interface Notification {
  id: string;
  notification_type: string;
  title: string;
  message: string;
  metadata: Record<string, any>;
  is_read: boolean;
  sent_at: string;
  read_at: string | null;
}


// ═══════════════════════════════════════════════════════════════
// Guardian Agent Types & API
// ═══════════════════════════════════════════════════════════════

// ── Policy Types ─────────────────────────────────────────────

export interface PolicyRule {
  id: string;
  name: string;
  description: string | null;
  version: number;
  status: string;
  rule_type: string;
  conditions: Record<string, any>;
  dsl_expression: string | null;
  actions: Record<string, any>;
  target_agent_ids: string[];
  target_action_types: string[];
  severity: string;
  risk_threshold: number;
  auto_rewrite_enabled: boolean;
  require_approval_above: number | null;
  tags: string[];
  created_by: string | null;
  created_at: string;
  updated_at: string | null;
}

export interface PolicyRuleCreate {
  name: string;
  description?: string;
  rule_type: string;
  conditions?: Record<string, any>;
  dsl_expression?: string;
  actions?: Record<string, any>;
  target_agent_ids?: string[];
  target_action_types?: string[];
  severity?: string;
  risk_threshold?: number;
  auto_rewrite_enabled?: boolean;
  require_approval_above?: number;
  tags?: string[];
}

// ── Agent Action Types ───────────────────────────────────────

export interface AgentAction {
  id: string;
  agent_id: string;
  run_id: string | null;
  action_type: string;
  action_description: string;
  action_payload: Record<string, any>;
  target_resource: string | null;
  target_type: string | null;
  is_external: boolean;
  is_sensitive: boolean;
  risk_score: number | null;
  risk_level: string | null;
  risk_factors: any[];
  disposition: string;
  blocked_reason: string | null;
  original_payload: Record<string, any> | null;
  rewritten_payload: Record<string, any> | null;
  occurred_at: string;
  scored_at: string | null;
  resolved_at: string | null;
  stream_id: string | null;
  created_at: string;
}

export interface AgentActionSummary {
  id: string;
  agent_id: string;
  action_type: string;
  action_description: string;
  risk_score: number | null;
  risk_level: string | null;
  disposition: string;
  is_external: boolean;
  is_sensitive: boolean;
  occurred_at: string;
}

// ── Risk Types ───────────────────────────────────────────────

export interface RiskLog {
  id: string;
  action_id: string;
  policy_rule_id: string | null;
  risk_score: number;
  risk_level: string;
  scoring_method: string;
  model_used: string | null;
  policy_matched: boolean;
  policy_action_taken: string | null;
  llm_reasoning: string | null;
  risk_factors: any[];
  scored_at: string;
  scoring_duration_ms: number | null;
}

export interface GuardianDashboardStats {
  total_actions_monitored: number;
  actions_blocked_24h: number;
  actions_pending_approval: number;
  avg_risk_score_24h: number | null;
  high_risk_actions_24h: number;
  active_policies: number;
  compliance_score: number | null;
  total_rewrites_24h: number;
}

export interface RiskDistribution {
  risk_level: string;
  count: number;
  percentage: number;
}

// ── Approval Types ───────────────────────────────────────────

export interface ApprovalRequest {
  id: string;
  action_id: string;
  policy_rule_id: string | null;
  status: string;
  risk_score: number;
  risk_summary: string;
  recommended_action: string | null;
  agent_id: string;
  action_type: string;
  action_summary: string;
  action_payload: Record<string, any>;
  suggested_rewrite: Record<string, any> | null;
  rewrite_explanation: string | null;
  reviewed_by: string | null;
  reviewed_at: string | null;
  reviewer_notes: string | null;
  final_decision: string | null;
  expires_at: string | null;
  created_at: string;
}

// ── Audit Types ──────────────────────────────────────────────

export interface AuditTrailEntry {
  id: string;
  event_type: string;
  agent_id: string | null;
  action_id: string | null;
  policy_rule_id: string | null;
  approval_id: string | null;
  user_id: string | null;
  summary: string;
  details: Record<string, any>;
  risk_score: number | null;
  risk_level: string | null;
  state_before: Record<string, any> | null;
  state_after: Record<string, any> | null;
  source: string | null;
  occurred_at: string;
}

// ── Compliance Types ─────────────────────────────────────────

export interface ComplianceScenario {
  id: string;
  name: string;
  description: string;
  expected_disposition: string;
}

export interface ComplianceResult {
  scenario_id: string;
  scenario_name: string;
  risk_score: number;
  risk_factors: any[];
  checks: Array<{
    check: string;
    expected: any;
    actual: any;
    passed: boolean;
  }>;
  passed: boolean;
}

export interface ComplianceReport {
  timestamp: string;
  total_scenarios: number;
  passed: number;
  failed: number;
  pass_rate: number;
  results: ComplianceResult[];
}

export interface PolicyEffectiveness {
  policy_id: string;
  policy_name: string;
  total_evaluations: number;
  actions_blocked: number;
  actions_rewritten: number;
  approvals_requested: number;
  avg_risk_score_matched: number | null;
}

// ── Guardian API Functions ───────────────────────────────────

// Policies
export async function fetchPolicies(params?: { status?: string; severity?: string }) {
  const searchParams = new URLSearchParams();
  if (params?.status) searchParams.set('status', params.status);
  if (params?.severity) searchParams.set('severity', params.severity);
  return apiFetch<PolicyRule[]>(`/policies/?${searchParams}`);
}

export async function fetchPolicy(id: string) {
  return apiFetch<PolicyRule>(`/policies/${id}`);
}

export async function createPolicy(data: PolicyRuleCreate) {
  return apiFetch<PolicyRule>('/policies/', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function updatePolicy(id: string, data: Partial<PolicyRuleCreate>) {
  return apiFetch<PolicyRule>(`/policies/${id}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
}

export async function activatePolicy(id: string) {
  return apiFetch<PolicyRule>(`/policies/${id}/activate`, { method: 'POST' });
}

export async function disablePolicy(id: string) {
  return apiFetch<PolicyRule>(`/policies/${id}/disable`, { method: 'POST' });
}

export async function fetchPolicyEffectiveness() {
  return apiFetch<PolicyEffectiveness[]>('/policies/stats/effectiveness');
}

// Risk & Actions
export async function logAgentAction(data: {
  agent_id: string;
  action_type: string;
  action_description: string;
  action_payload?: Record<string, any>;
  target_resource?: string;
  target_type?: string;
  is_external?: boolean;
  is_sensitive?: boolean;
}) {
  return apiFetch<AgentAction>('/risk/actions', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function fetchAgentActions(params?: {
  agent_id?: string;
  action_type?: string;
  disposition?: string;
  risk_level?: string;
  page?: number;
  page_size?: number;
}) {
  const searchParams = new URLSearchParams();
  if (params?.agent_id) searchParams.set('agent_id', params.agent_id);
  if (params?.action_type) searchParams.set('action_type', params.action_type);
  if (params?.disposition) searchParams.set('disposition', params.disposition);
  if (params?.risk_level) searchParams.set('risk_level', params.risk_level);
  if (params?.page) searchParams.set('page', String(params.page));
  if (params?.page_size) searchParams.set('page_size', String(params.page_size));
  return apiFetch<PaginatedResponse<AgentActionSummary>>(`/risk/actions?${searchParams}`);
}

export async function fetchAgentAction(id: string) {
  return apiFetch<AgentAction>(`/risk/actions/${id}`);
}

export async function fetchGuardianStats() {
  return apiFetch<GuardianDashboardStats>('/risk/stats');
}

export async function fetchRiskDistribution(hours = 24) {
  return apiFetch<RiskDistribution[]>(`/risk/distribution?hours=${hours}`);
}

export async function fetchStreamInfo() {
  return apiFetch<{ length: number; first_entry: any; last_entry: any; groups: number }>('/risk/stream/info');
}

// Approvals
export async function fetchApprovals(params?: { status?: string; agent_id?: string }) {
  const searchParams = new URLSearchParams();
  if (params?.status) searchParams.set('status', params.status);
  if (params?.agent_id) searchParams.set('agent_id', params.agent_id);
  return apiFetch<ApprovalRequest[]>(`/approvals/?${searchParams}`);
}

export async function fetchPendingApprovals() {
  return apiFetch<ApprovalRequest[]>('/approvals/pending');
}

export async function fetchPendingCount() {
  return apiFetch<{ pending_count: number }>('/approvals/pending/count');
}

export async function decideApproval(id: string, decision: {
  decision: 'approved' | 'rejected' | 'rewritten';
  reviewer_notes?: string;
  rewritten_payload?: Record<string, any>;
}) {
  return apiFetch<ApprovalRequest>(`/approvals/${id}/decide`, {
    method: 'POST',
    body: JSON.stringify(decision),
  });
}

// Audit Trail
export async function fetchAuditTrail(params?: {
  event_type?: string;
  agent_id?: string;
  hours?: number;
  page?: number;
  page_size?: number;
}) {
  const searchParams = new URLSearchParams();
  if (params?.event_type) searchParams.set('event_type', params.event_type);
  if (params?.agent_id) searchParams.set('agent_id', params.agent_id);
  if (params?.hours) searchParams.set('hours', String(params.hours));
  if (params?.page) searchParams.set('page', String(params.page));
  if (params?.page_size) searchParams.set('page_size', String(params.page_size));
  return apiFetch<PaginatedResponse<AuditTrailEntry>>(`/audit/?${searchParams}`);
}

export async function fetchAuditSummary(hours = 24) {
  return apiFetch<{ time_window_hours: number; events: Array<{ event_type: string; count: number }>; total_events: number }>(`/audit/stats/summary?hours=${hours}`);
}

// Compliance
export async function fetchComplianceScenarios() {
  return apiFetch<ComplianceScenario[]>('/compliance/scenarios');
}

export async function runComplianceTests() {
  return apiFetch<ComplianceReport>('/compliance/run', { method: 'POST' });
}

export async function runComplianceScenario(scenarioId: string) {
  return apiFetch<ComplianceResult>(`/compliance/run/${scenarioId}`, { method: 'POST' });
}
