'use client';

import { useState, useEffect } from 'react';
import { StatsCards } from '@/components/StatsCards';
import { RunsTable } from '@/components/RunsTable';
import { StatusChart } from '@/components/StatusChart';
import { TokenUsageChart } from '@/components/TokenUsageChart';
import { QualityOverview } from '@/components/QualityOverview';
import { RecentActivity } from '@/components/RecentActivity';
import type { DashboardStats, RecentRun, StatusDistribution, GuardianDashboardStats, RiskDistribution } from '@/lib/api';

// Demo data for standalone rendering
const demoStats: DashboardStats = {
  total_agents: 12,
  total_runs: 1847,
  active_runs: 3,
  failed_runs_24h: 7,
  total_cost_24h: 4.23,
  total_tokens_24h: 287450,
  avg_quality_score: 0.847,
  success_rate: 94.2,
};

const demoGuardianStats: GuardianDashboardStats = {
  total_actions_monitored: 4829,
  actions_blocked_24h: 23,
  actions_pending_approval: 5,
  avg_risk_score_24h: 0.34,
  high_risk_actions_24h: 47,
  active_policies: 12,
  compliance_score: 96.5,
  total_rewrites_24h: 15,
};

const demoRiskDist: RiskDistribution[] = [
  { risk_level: 'low', count: 3842, percentage: 79.6 },
  { risk_level: 'medium', count: 694, percentage: 14.4 },
  { risk_level: 'high', count: 246, percentage: 5.1 },
  { risk_level: 'critical', count: 47, percentage: 0.9 },
];

const demoRecentRuns: RecentRun[] = [
  { id: '1', agent_id: 'a1', status: 'completed', trigger: 'api', total_tokens: 4520, total_cost_usd: 0.0135, duration_ms: 2340, created_at: new Date().toISOString(), error_message: null },
  { id: '2', agent_id: 'a2', status: 'failed', trigger: 'schedule', total_tokens: 8901, total_cost_usd: 0.0267, duration_ms: 15200, created_at: new Date(Date.now() - 300000).toISOString(), error_message: 'Rate limit exceeded' },
  { id: '3', agent_id: 'a1', status: 'running', trigger: 'api', total_tokens: 2100, total_cost_usd: 0.0063, duration_ms: null, created_at: new Date(Date.now() - 60000).toISOString(), error_message: null },
  { id: '4', agent_id: 'a3', status: 'completed', trigger: 'manual', total_tokens: 12400, total_cost_usd: 0.0372, duration_ms: 8900, created_at: new Date(Date.now() - 600000).toISOString(), error_message: null },
];

const demoStatusDist: StatusDistribution[] = [
  { status: 'completed', count: 1623 },
  { status: 'failed', count: 124 },
  { status: 'running', count: 3 },
  { status: 'pending', count: 2 },
  { status: 'cancelled', count: 95 },
];

function getRiskColor(level: string) {
  switch (level) {
    case 'low': return 'bg-green-500';
    case 'medium': return 'bg-yellow-500';
    case 'high': return 'bg-orange-500';
    case 'critical': return 'bg-red-500';
    default: return 'bg-gray-500';
  }
}

function getRiskTextColor(level: string) {
  switch (level) {
    case 'low': return 'text-green-400';
    case 'medium': return 'text-yellow-400';
    case 'high': return 'text-orange-400';
    case 'critical': return 'text-red-400';
    default: return 'text-gray-400';
  }
}

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats>(demoStats);
  const [guardianStats, setGuardianStats] = useState<GuardianDashboardStats>(demoGuardianStats);
  const [riskDist, setRiskDist] = useState<RiskDistribution[]>(demoRiskDist);
  const [recentRuns, setRecentRuns] = useState<RecentRun[]>(demoRecentRuns);
  const [statusDist, setStatusDist] = useState<StatusDistribution[]>(demoStatusDist);

  useEffect(() => {
    // In production, fetch from API:
    // fetchDashboardStats().then(setStats).catch(console.error);
    // fetchGuardianStats().then(setGuardianStats).catch(console.error);
    // fetchRiskDistribution().then(setRiskDist).catch(console.error);
  }, []);

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">Guardian Dashboard</h2>
          <p className="text-dark-400 text-sm mt-1">AI risk monitoring & control overview</p>
        </div>
        <div className="flex items-center gap-3">
          <span className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-green-500/10 border border-green-500/20 text-green-400 text-sm">
            <span className="w-2 h-2 rounded-full bg-green-400 animate-status-pulse" />
            System Healthy
          </span>
          {guardianStats.actions_pending_approval > 0 && (
            <a href="/approvals" className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-amber-500/10 border border-amber-500/20 text-amber-400 text-sm hover:bg-amber-500/20 transition-colors">
              <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse" />
              {guardianStats.actions_pending_approval} Pending Approvals
            </a>
          )}
          <button className="px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white rounded-lg text-sm font-medium transition-colors">
            Refresh
          </button>
        </div>
      </div>

      {/* Guardian Stats Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-dark-800 rounded-xl p-5 border border-dark-700">
          <div className="flex items-center justify-between mb-3">
            <span className="text-2xl">🛡️</span>
            <span className="text-xs font-medium px-2 py-1 rounded-full bg-blue-500/10 text-blue-400">24h</span>
          </div>
          <p className="text-2xl font-bold text-white">{guardianStats.total_actions_monitored.toLocaleString()}</p>
          <p className="text-sm text-dark-400 mt-1">Actions Monitored</p>
        </div>
        <div className="bg-dark-800 rounded-xl p-5 border border-dark-700">
          <div className="flex items-center justify-between mb-3">
            <span className="text-2xl">🚫</span>
            <span className="text-xs font-medium px-2 py-1 rounded-full bg-red-500/10 text-red-400">blocked</span>
          </div>
          <p className="text-2xl font-bold text-white">{guardianStats.actions_blocked_24h}</p>
          <p className="text-sm text-dark-400 mt-1">Actions Blocked (24h)</p>
        </div>
        <div className="bg-dark-800 rounded-xl p-5 border border-dark-700">
          <div className="flex items-center justify-between mb-3">
            <span className="text-2xl">⚠️</span>
            <span className="text-xs font-medium px-2 py-1 rounded-full bg-orange-500/10 text-orange-400">high-risk</span>
          </div>
          <p className="text-2xl font-bold text-white">{guardianStats.high_risk_actions_24h}</p>
          <p className="text-sm text-dark-400 mt-1">High Risk (24h)</p>
        </div>
        <div className="bg-dark-800 rounded-xl p-5 border border-dark-700">
          <div className="flex items-center justify-between mb-3">
            <span className="text-2xl">✅</span>
            <span className="text-xs font-medium px-2 py-1 rounded-full bg-green-500/10 text-green-400">score</span>
          </div>
          <p className="text-2xl font-bold text-white">{guardianStats.compliance_score ? `${guardianStats.compliance_score}%` : 'N/A'}</p>
          <p className="text-sm text-dark-400 mt-1">Compliance Score</p>
        </div>
      </div>

      {/* Risk Distribution + Guardian Quick Stats */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Risk Distribution */}
        <div className="bg-dark-800 rounded-xl p-6 border border-dark-700">
          <h3 className="text-lg font-semibold text-white mb-4">Risk Distribution (24h)</h3>
          <div className="space-y-3">
            {riskDist.map((item) => (
              <div key={item.risk_level} className="flex items-center gap-3">
                <span className={`w-3 h-3 rounded-full ${getRiskColor(item.risk_level)}`} />
                <span className="text-sm text-dark-300 capitalize w-16">{item.risk_level}</span>
                <div className="flex-1 bg-dark-700 rounded-full h-3">
                  <div
                    className={`h-3 rounded-full ${getRiskColor(item.risk_level)} transition-all`}
                    style={{ width: `${item.percentage}%` }}
                  />
                </div>
                <span className={`text-sm font-medium w-16 text-right ${getRiskTextColor(item.risk_level)}`}>
                  {item.count.toLocaleString()} ({item.percentage}%)
                </span>
              </div>
            ))}
          </div>
          <div className="mt-4 pt-4 border-t border-dark-700 flex justify-between text-sm">
            <span className="text-dark-400">Avg Risk Score</span>
            <span className="text-white font-medium">
              {guardianStats.avg_risk_score_24h ? guardianStats.avg_risk_score_24h.toFixed(2) : 'N/A'}
            </span>
          </div>
        </div>

        {/* Guardian Quick Actions */}
        <div className="bg-dark-800 rounded-xl p-6 border border-dark-700">
          <h3 className="text-lg font-semibold text-white mb-4">Guardian Overview</h3>
          <div className="grid grid-cols-2 gap-4">
            <div className="bg-dark-900/50 rounded-lg p-4">
              <p className="text-xs text-dark-400 uppercase tracking-wide">Active Policies</p>
              <p className="text-2xl font-bold text-blue-400 mt-1">{guardianStats.active_policies}</p>
            </div>
            <div className="bg-dark-900/50 rounded-lg p-4">
              <p className="text-xs text-dark-400 uppercase tracking-wide">Auto-Rewrites</p>
              <p className="text-2xl font-bold text-purple-400 mt-1">{guardianStats.total_rewrites_24h}</p>
            </div>
            <div className="bg-dark-900/50 rounded-lg p-4">
              <p className="text-xs text-dark-400 uppercase tracking-wide">Pending Approvals</p>
              <p className="text-2xl font-bold text-amber-400 mt-1">{guardianStats.actions_pending_approval}</p>
            </div>
            <div className="bg-dark-900/50 rounded-lg p-4">
              <p className="text-xs text-dark-400 uppercase tracking-wide">Agents Monitored</p>
              <p className="text-2xl font-bold text-green-400 mt-1">{stats.total_agents}</p>
            </div>
          </div>
          <div className="mt-4 flex gap-2">
            <a href="/policies" className="flex-1 px-3 py-2 bg-primary-600/20 text-primary-400 rounded-lg text-sm text-center hover:bg-primary-600/30 transition-colors">
              Manage Policies
            </a>
            <a href="/approvals" className="flex-1 px-3 py-2 bg-amber-600/20 text-amber-400 rounded-lg text-sm text-center hover:bg-amber-600/30 transition-colors">
              Review Approvals
            </a>
          </div>
        </div>
      </div>

      {/* Existing Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <StatusChart data={statusDist} />
        <TokenUsageChart />
      </div>

      {/* Quality + Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <RunsTable runs={recentRuns} title="Recent Agent Runs" />
        </div>
        <div className="space-y-6">
          <QualityOverview />
          <RecentActivity />
        </div>
      </div>
    </div>
  );
}
