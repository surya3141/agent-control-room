'use client';

import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
} from 'recharts';

const ragasMetrics = [
  { metric: 'Faithfulness', score: 0.91 },
  { metric: 'Relevancy', score: 0.85 },
  { metric: 'Ctx Precision', score: 0.82 },
  { metric: 'Ctx Recall', score: 0.78 },
  { metric: 'Similarity', score: 0.88 },
  { metric: 'Correctness', score: 0.80 },
];

const deepevalMetrics = [
  { metric: 'Relevancy', score: 0.88 },
  { metric: 'Hallucination', score: 0.12 },
  { metric: 'Toxicity', score: 0.03 },
  { metric: 'Bias', score: 0.08 },
  { metric: 'Coherence', score: 0.94 },
];

const qualityTrend = [
  { date: 'Feb 20', ragas: 0.82, deepeval: 0.85 },
  { date: 'Feb 21', ragas: 0.84, deepeval: 0.87 },
  { date: 'Feb 22', ragas: 0.79, deepeval: 0.83 },
  { date: 'Feb 23', ragas: 0.86, deepeval: 0.89 },
  { date: 'Feb 24', ragas: 0.88, deepeval: 0.91 },
  { date: 'Feb 25', ragas: 0.85, deepeval: 0.88 },
  { date: 'Feb 26', ragas: 0.87, deepeval: 0.89 },
  { date: 'Feb 27', ragas: 0.85, deepeval: 0.89 },
];

export default function QualityPage() {
  return (
    <div className="p-6 space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Quality Checks</h2>
        <p className="text-dark-400 text-sm mt-1">Agent quality evaluation results from Ragas and DeepEval frameworks</p>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: 'Ragas Avg Score', value: '84.7%', color: 'text-blue-400' },
          { label: 'DeepEval Avg Score', value: '89.1%', color: 'text-purple-400' },
          { label: 'Checks Run (24h)', value: '47', color: 'text-cyan-400' },
          { label: 'Pass Rate', value: '93.6%', color: 'text-green-400' },
        ].map((card) => (
          <div key={card.label} className="rounded-xl border border-dark-700 bg-dark-800/50 p-4">
            <p className="text-xs text-dark-400 uppercase tracking-wider">{card.label}</p>
            <p className={`text-2xl font-bold mt-1 ${card.color}`}>{card.value}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Ragas Radar */}
        <div className="rounded-xl border border-dark-700 bg-dark-800/50 p-5">
          <h3 className="text-lg font-semibold text-white mb-4">Ragas Metrics</h3>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={ragasMetrics}>
                <PolarGrid stroke="#334155" />
                <PolarAngleAxis dataKey="metric" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <PolarRadiusAxis angle={90} domain={[0, 1]} tick={{ fill: '#64748b', fontSize: 10 }} />
                <Radar name="Score" dataKey="score" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.2} strokeWidth={2} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* DeepEval Bar */}
        <div className="rounded-xl border border-dark-700 bg-dark-800/50 p-5">
          <h3 className="text-lg font-semibold text-white mb-4">DeepEval Metrics</h3>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={deepevalMetrics} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis type="number" domain={[0, 1]} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <YAxis type="category" dataKey="metric" tick={{ fill: '#94a3b8', fontSize: 11 }} width={100} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', color: '#e2e8f0' }}
                />
                <Bar dataKey="score" fill="#8b5cf6" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Quality Trend */}
      <div className="rounded-xl border border-dark-700 bg-dark-800/50 p-5">
        <h3 className="text-lg font-semibold text-white mb-4">Quality Score Trend (7 Days)</h3>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={qualityTrend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 11 }} />
              <YAxis domain={[0.5, 1]} tick={{ fill: '#94a3b8', fontSize: 11 }} />
              <Tooltip
                contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', color: '#e2e8f0' }}
                formatter={(value: number, name: string) => [(value * 100).toFixed(1) + '%', name]}
              />
              <Bar dataKey="ragas" name="Ragas" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              <Bar dataKey="deepeval" name="DeepEval" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
