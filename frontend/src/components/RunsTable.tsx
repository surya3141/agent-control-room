'use client';

import { formatCost, formatTokens, formatDuration, getStatusColor, getStatusBgColor, timeAgo } from '@/lib/utils';
import type { RecentRun } from '@/lib/api';

interface RunsTableProps {
  runs: RecentRun[];
  title?: string;
}

export function RunsTable({ runs, title = 'Agent Runs' }: RunsTableProps) {
  return (
    <div className="rounded-xl border border-dark-700 bg-dark-800/50 overflow-hidden">
      <div className="px-5 py-4 border-b border-dark-700 flex items-center justify-between">
        <h3 className="text-lg font-semibold text-white">{title}</h3>
        <a href="/runs" className="text-sm text-primary-400 hover:text-primary-300 transition-colors">
          View All →
        </a>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="border-b border-dark-700 text-dark-400 text-xs uppercase tracking-wider">
              <th className="px-5 py-3 text-left">Status</th>
              <th className="px-5 py-3 text-left">Run ID</th>
              <th className="px-5 py-3 text-left">Trigger</th>
              <th className="px-5 py-3 text-right">Tokens</th>
              <th className="px-5 py-3 text-right">Cost</th>
              <th className="px-5 py-3 text-right">Duration</th>
              <th className="px-5 py-3 text-right">Time</th>
            </tr>
          </thead>
          <tbody>
            {runs.map((run) => (
              <tr
                key={run.id}
                className="border-b border-dark-700/50 hover:bg-dark-700/30 transition-colors cursor-pointer"
              >
                <td className="px-5 py-3">
                  <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${getStatusBgColor(run.status)} ${getStatusColor(run.status)}`}>
                    {run.status === 'running' && <span className="w-1.5 h-1.5 rounded-full bg-current animate-status-pulse" />}
                    {run.status}
                  </span>
                </td>
                <td className="px-5 py-3">
                  <a href={`/runs/${run.id}`} className="text-sm text-primary-400 hover:text-primary-300 font-mono">
                    {run.id.slice(0, 8)}...
                  </a>
                </td>
                <td className="px-5 py-3 text-sm text-dark-300">{run.trigger || '-'}</td>
                <td className="px-5 py-3 text-sm text-dark-300 text-right font-mono">{formatTokens(run.total_tokens)}</td>
                <td className="px-5 py-3 text-sm text-dark-300 text-right font-mono">{formatCost(run.total_cost_usd)}</td>
                <td className="px-5 py-3 text-sm text-dark-300 text-right">{formatDuration(run.duration_ms)}</td>
                <td className="px-5 py-3 text-sm text-dark-400 text-right">{timeAgo(run.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {runs.length === 0 && (
        <div className="px-5 py-12 text-center text-dark-400">
          <p className="text-4xl mb-2">📭</p>
          <p>No runs found</p>
        </div>
      )}
    </div>
  );
}
