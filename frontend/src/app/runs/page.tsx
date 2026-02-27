'use client';

import { RunsTable } from '@/components/RunsTable';
import type { RecentRun } from '@/lib/api';

const demoRuns: RecentRun[] = [
  { id: 'r1a2b3c4', agent_id: 'rag-qa-agent', status: 'completed', trigger: 'api', total_tokens: 4520, total_cost_usd: 0.0135, duration_ms: 2340, created_at: new Date().toISOString(), error_message: null },
  { id: 'r2b3c4d5', agent_id: 'code-review-agent', status: 'failed', trigger: 'schedule', total_tokens: 8901, total_cost_usd: 0.0267, duration_ms: 15200, created_at: new Date(Date.now() - 300000).toISOString(), error_message: 'Rate limit exceeded' },
  { id: 'r3c4d5e6', agent_id: 'data-pipeline-agent', status: 'running', trigger: 'api', total_tokens: 2100, total_cost_usd: 0.0063, duration_ms: null, created_at: new Date(Date.now() - 60000).toISOString(), error_message: null },
  { id: 'r4d5e6f7', agent_id: 'summarizer-agent', status: 'completed', trigger: 'manual', total_tokens: 12400, total_cost_usd: 0.0372, duration_ms: 8900, created_at: new Date(Date.now() - 600000).toISOString(), error_message: null },
  { id: 'r5e6f7g8', agent_id: 'rag-qa-agent', status: 'completed', trigger: 'api', total_tokens: 3200, total_cost_usd: 0.0096, duration_ms: 1800, created_at: new Date(Date.now() - 900000).toISOString(), error_message: null },
  { id: 'r6f7g8h9', agent_id: 'code-review-agent', status: 'failed', trigger: 'api', total_tokens: 550, total_cost_usd: 0.0016, duration_ms: 540, created_at: new Date(Date.now() - 1200000).toISOString(), error_message: 'Tool execution timeout' },
  { id: 'r7g8h9i0', agent_id: 'email-agent', status: 'completed', trigger: 'schedule', total_tokens: 6780, total_cost_usd: 0.0203, duration_ms: 4500, created_at: new Date(Date.now() - 1500000).toISOString(), error_message: null },
  { id: 'r8h9i0j1', agent_id: 'data-pipeline-agent', status: 'cancelled', trigger: 'api', total_tokens: 1200, total_cost_usd: 0.0036, duration_ms: 890, created_at: new Date(Date.now() - 1800000).toISOString(), error_message: null },
];

export default function RunsPage() {
  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">Agent Runs</h2>
          <p className="text-dark-400 text-sm mt-1">Browse, filter, and inspect all agent run executions</p>
        </div>
        <div className="flex items-center gap-3">
          <select className="bg-dark-800 border border-dark-600 text-dark-200 rounded-lg px-3 py-2 text-sm">
            <option value="">All Statuses</option>
            <option value="completed">Completed</option>
            <option value="failed">Failed</option>
            <option value="running">Running</option>
            <option value="pending">Pending</option>
          </select>
          <select className="bg-dark-800 border border-dark-600 text-dark-200 rounded-lg px-3 py-2 text-sm">
            <option value="">All Agents</option>
            <option value="rag-qa-agent">rag-qa-agent</option>
            <option value="code-review-agent">code-review-agent</option>
            <option value="data-pipeline-agent">data-pipeline-agent</option>
          </select>
          <input
            type="text"
            placeholder="Search runs..."
            className="bg-dark-800 border border-dark-600 text-dark-200 rounded-lg px-3 py-2 text-sm w-48"
          />
        </div>
      </div>

      <RunsTable runs={demoRuns} title="All Runs" />
    </div>
  );
}
