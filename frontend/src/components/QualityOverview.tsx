'use client';

export function QualityOverview() {
  const frameworks = [
    {
      name: 'Ragas',
      score: 0.847,
      metrics: [
        { name: 'Faithfulness', value: 0.91 },
        { name: 'Relevancy', value: 0.85 },
        { name: 'Context Precision', value: 0.82 },
        { name: 'Context Recall', value: 0.78 },
      ],
      passRate: 92,
    },
    {
      name: 'DeepEval',
      score: 0.891,
      metrics: [
        { name: 'Relevancy', value: 0.88 },
        { name: 'Hallucination', value: 0.12 },
        { name: 'Toxicity', value: 0.03 },
        { name: 'Coherence', value: 0.94 },
      ],
      passRate: 95,
    },
  ];

  return (
    <div className="rounded-xl border border-dark-700 bg-dark-800/50 p-5 space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold text-white">Quality Overview</h3>
        <a href="/quality" className="text-sm text-primary-400 hover:text-primary-300">Details →</a>
      </div>

      {frameworks.map((fw) => (
        <div key={fw.name} className="space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-dark-200">{fw.name}</span>
            <span className="text-sm font-bold text-green-400">{(fw.score * 100).toFixed(1)}%</span>
          </div>
          <div className="w-full bg-dark-700 rounded-full h-2">
            <div
              className="h-2 rounded-full transition-all duration-500"
              style={{
                width: `${fw.score * 100}%`,
                backgroundColor: fw.score >= 0.8 ? '#22c55e' : fw.score >= 0.6 ? '#eab308' : '#ef4444',
              }}
            />
          </div>
          <div className="grid grid-cols-2 gap-1">
            {fw.metrics.map((m) => (
              <div key={m.name} className="flex items-center justify-between text-xs">
                <span className="text-dark-400">{m.name}</span>
                <span className="text-dark-300 font-mono">{m.value.toFixed(2)}</span>
              </div>
            ))}
          </div>
          <div className="text-xs text-dark-400">
            Pass rate: <span className="text-green-400 font-medium">{fw.passRate}%</span>
          </div>
        </div>
      ))}
    </div>
  );
}
