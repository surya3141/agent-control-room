'use client';

import { formatCost, formatTokens } from '@/lib/utils';
import type { DashboardStats } from '@/lib/api';

interface StatsCardsProps {
  stats: DashboardStats;
}

export function StatsCards({ stats }: StatsCardsProps) {
  const cards = [
    {
      title: 'Total Agents',
      value: stats.total_agents,
      icon: '🤖',
      color: 'from-blue-500/10 to-blue-600/5 border-blue-500/20',
      textColor: 'text-blue-400',
    },
    {
      title: 'Total Runs',
      value: stats.total_runs.toLocaleString(),
      icon: '▶️',
      color: 'from-purple-500/10 to-purple-600/5 border-purple-500/20',
      textColor: 'text-purple-400',
    },
    {
      title: 'Active Runs',
      value: stats.active_runs,
      icon: '⚡',
      color: 'from-green-500/10 to-green-600/5 border-green-500/20',
      textColor: 'text-green-400',
      pulse: stats.active_runs > 0,
    },
    {
      title: 'Failed (24h)',
      value: stats.failed_runs_24h,
      icon: '❌',
      color: 'from-red-500/10 to-red-600/5 border-red-500/20',
      textColor: 'text-red-400',
    },
    {
      title: 'Cost (24h)',
      value: formatCost(stats.total_cost_24h),
      icon: '💰',
      color: 'from-yellow-500/10 to-yellow-600/5 border-yellow-500/20',
      textColor: 'text-yellow-400',
    },
    {
      title: 'Tokens (24h)',
      value: formatTokens(stats.total_tokens_24h),
      icon: '🔤',
      color: 'from-cyan-500/10 to-cyan-600/5 border-cyan-500/20',
      textColor: 'text-cyan-400',
    },
    {
      title: 'Quality Score',
      value: stats.avg_quality_score ? `${(stats.avg_quality_score * 100).toFixed(1)}%` : 'N/A',
      icon: '✅',
      color: 'from-emerald-500/10 to-emerald-600/5 border-emerald-500/20',
      textColor: 'text-emerald-400',
    },
    {
      title: 'Success Rate',
      value: `${stats.success_rate}%`,
      icon: '📈',
      color: 'from-indigo-500/10 to-indigo-600/5 border-indigo-500/20',
      textColor: 'text-indigo-400',
    },
  ];

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
      {cards.map((card) => (
        <div
          key={card.title}
          className={`relative overflow-hidden rounded-xl border bg-gradient-to-br ${card.color} p-4 card-transition`}
        >
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-medium text-dark-400 uppercase tracking-wider">
              {card.title}
            </span>
            <span className="text-lg">{card.icon}</span>
          </div>
          <div className={`text-2xl font-bold ${card.textColor}`}>
            {card.pulse && <span className="animate-status-pulse">{card.value}</span>}
            {!card.pulse && card.value}
          </div>
        </div>
      ))}
    </div>
  );
}
