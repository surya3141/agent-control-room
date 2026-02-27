'use client';

import {
  AreaChart, Area, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, PieChart, Pie, Cell, Legend,
} from 'recharts';
import { formatCost, formatTokens } from '@/lib/utils';

const costTrend = [
  { date: 'Feb 20', cost: 3.42, tokens: 234000 },
  { date: 'Feb 21', cost: 4.18, tokens: 287000 },
  { date: 'Feb 22', cost: 2.91, tokens: 198000 },
  { date: 'Feb 23', cost: 5.23, tokens: 356000 },
  { date: 'Feb 24', cost: 3.87, tokens: 264000 },
  { date: 'Feb 25', cost: 4.56, tokens: 312000 },
  { date: 'Feb 26', cost: 3.95, tokens: 271000 },
  { date: 'Feb 27', cost: 4.23, tokens: 287000 },
];

const modelCosts = [
  { model: 'gpt-4o', cost: 12.45, percentage: 48 },
  { model: 'gpt-4o-mini', cost: 3.21, percentage: 12 },
  { model: 'claude-3.5-sonnet', cost: 6.89, percentage: 27 },
  { model: 'gemini-pro', cost: 2.14, percentage: 8 },
  { model: 'llama-3.1', cost: 1.15, percentage: 5 },
];

const COLORS = ['#3b82f6', '#8b5cf6', '#06b6d4', '#22c55e', '#eab308'];

const recommendations = [
  { icon: '💡', text: 'Switch simple classification tasks from gpt-4o to gpt-4o-mini to save ~35% on those calls', impact: 'High' },
  { icon: '📦', text: 'Enable response caching for repeated tool calls - 23% of calls are duplicates', impact: 'High' },
  { icon: '✂️', text: 'Implement prompt compression for context-heavy steps to reduce token usage by ~20%', impact: 'Medium' },
  { icon: '⚡', text: 'Set cost alerts at $5/hour to prevent runaway agent costs', impact: 'Medium' },
  { icon: '🔄', text: 'Batch similar agent runs together to reduce overhead token costs', impact: 'Low' },
];

export default function AnalyticsPage() {
  return (
    <div className="p-6 space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Cost Analytics</h2>
        <p className="text-dark-400 text-sm mt-1">Token usage analysis and cost optimization insights</p>
      </div>

      {/* Summary */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {[
          { label: 'Total Cost (7d)', value: '$32.35', color: 'text-yellow-400', change: '+12%' },
          { label: 'Total Tokens (7d)', value: '2.2M', color: 'text-cyan-400', change: '+8%' },
          { label: 'Avg Cost/Run', value: '$0.018', color: 'text-green-400', change: '-3%' },
          { label: 'Cost Efficiency', value: '94.2%', color: 'text-purple-400', change: '+1.5%' },
        ].map((card) => (
          <div key={card.label} className="rounded-xl border border-dark-700 bg-dark-800/50 p-4">
            <p className="text-xs text-dark-400 uppercase tracking-wider">{card.label}</p>
            <div className="flex items-end gap-2 mt-1">
              <p className={`text-2xl font-bold ${card.color}`}>{card.value}</p>
              <span className={`text-xs pb-1 ${card.change.startsWith('+') ? 'text-red-400' : 'text-green-400'}`}>
                {card.change}
              </span>
            </div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Cost Trend */}
        <div className="rounded-xl border border-dark-700 bg-dark-800/50 p-5">
          <h3 className="text-lg font-semibold text-white mb-4">Daily Cost Trend</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={costTrend}>
                <defs>
                  <linearGradient id="costGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} tickFormatter={(v) => `$${v}`} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', color: '#e2e8f0' }}
                  formatter={(value: number) => [`$${value.toFixed(2)}`, 'Cost']}
                />
                <Area type="monotone" dataKey="cost" stroke="#3b82f6" fill="url(#costGradient)" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Cost by Model Pie */}
        <div className="rounded-xl border border-dark-700 bg-dark-800/50 p-5">
          <h3 className="text-lg font-semibold text-white mb-4">Cost by Model</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={modelCosts}
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={85}
                  dataKey="cost"
                  nameKey="model"
                  strokeWidth={2}
                  stroke="#0f172a"
                >
                  {modelCosts.map((_, idx) => (
                    <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', color: '#e2e8f0' }}
                  formatter={(value: number) => [`$${value.toFixed(2)}`, 'Cost']}
                />
                <Legend
                  verticalAlign="bottom"
                  formatter={(value: string) => <span style={{ color: '#94a3b8', fontSize: '11px' }}>{value}</span>}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Optimization Recommendations */}
      <div className="rounded-xl border border-dark-700 bg-dark-800/50 p-5">
        <h3 className="text-lg font-semibold text-white mb-4">💡 Optimization Recommendations</h3>
        <div className="space-y-3">
          {recommendations.map((rec, idx) => (
            <div key={idx} className="flex items-start gap-3 p-3 rounded-lg hover:bg-dark-700/30 transition-colors">
              <span className="text-xl">{rec.icon}</span>
              <div className="flex-1">
                <p className="text-sm text-dark-200">{rec.text}</p>
              </div>
              <span className={`text-xs px-2 py-1 rounded-full font-medium ${
                rec.impact === 'High' ? 'bg-red-500/10 text-red-400 border border-red-500/20' :
                rec.impact === 'Medium' ? 'bg-yellow-500/10 text-yellow-400 border border-yellow-500/20' :
                'bg-green-500/10 text-green-400 border border-green-500/20'
              }`}>
                {rec.impact}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
