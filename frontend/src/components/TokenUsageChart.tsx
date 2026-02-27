'use client';

import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Legend,
} from 'recharts';

const demoData = [
  { model: 'gpt-4o', prompt: 145000, completion: 52000, cost: 2.85 },
  { model: 'gpt-4o-mini', prompt: 89000, completion: 31000, cost: 0.42 },
  { model: 'claude-3.5', prompt: 67000, completion: 28000, cost: 1.24 },
  { model: 'gemini-pro', prompt: 43000, completion: 19000, cost: 0.31 },
  { model: 'llama-3.1', prompt: 22000, completion: 11000, cost: 0.08 },
];

export function TokenUsageChart() {
  return (
    <div className="rounded-xl border border-dark-700 bg-dark-800/50 p-5">
      <h3 className="text-lg font-semibold text-white mb-4">Token Usage by Model</h3>
      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={demoData} barGap={2}>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
            <XAxis
              dataKey="model"
              tick={{ fill: '#94a3b8', fontSize: 11 }}
              axisLine={{ stroke: '#334155' }}
            />
            <YAxis
              tick={{ fill: '#94a3b8', fontSize: 11 }}
              axisLine={{ stroke: '#334155' }}
              tickFormatter={(v) => v >= 1000 ? `${(v / 1000).toFixed(0)}K` : v}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: '#1e293b',
                border: '1px solid #334155',
                borderRadius: '8px',
                color: '#e2e8f0',
              }}
              formatter={(value: number, name: string) => [
                value.toLocaleString(),
                name === 'prompt' ? 'Prompt Tokens' : 'Completion Tokens'
              ]}
            />
            <Legend
              formatter={(value: string) => (
                <span style={{ color: '#94a3b8', fontSize: '12px' }}>
                  {value === 'prompt' ? 'Prompt Tokens' : 'Completion Tokens'}
                </span>
              )}
            />
            <Bar dataKey="prompt" fill="#3b82f6" radius={[4, 4, 0, 0]} />
            <Bar dataKey="completion" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
