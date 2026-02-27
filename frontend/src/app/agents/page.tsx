'use client';

export default function AgentsPage() {
  const agents = [
    { id: 'a1', name: 'rag-qa-agent', type: 'langchain', version: '2.1.0', runs: 542, successRate: 96.3, avgCost: 0.013, status: true },
    { id: 'a2', name: 'code-review-agent', type: 'crewai', version: '1.4.0', runs: 389, successRate: 91.2, avgCost: 0.028, status: true },
    { id: 'a3', name: 'data-pipeline-agent', type: 'autogen', version: '3.0.1', runs: 278, successRate: 97.1, avgCost: 0.009, status: true },
    { id: 'a4', name: 'summarizer-agent', type: 'langchain', version: '1.2.0', runs: 456, successRate: 98.5, avgCost: 0.007, status: true },
    { id: 'a5', name: 'email-assistant', type: 'custom', version: '1.0.0', runs: 123, successRate: 94.8, avgCost: 0.015, status: true },
    { id: 'a6', name: 'legacy-classifier', type: 'langchain', version: '0.9.0', runs: 59, successRate: 88.1, avgCost: 0.022, status: false },
  ];

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">Agents</h2>
          <p className="text-dark-400 text-sm mt-1">Manage and monitor registered AI agents</p>
        </div>
        <button className="px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white rounded-lg text-sm font-medium transition-colors">
          + Register Agent
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {agents.map((agent) => (
          <div key={agent.id} className="rounded-xl border border-dark-700 bg-dark-800/50 p-5 card-transition hover:border-dark-600">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <span className="text-xl">🤖</span>
                <h3 className="font-semibold text-white">{agent.name}</h3>
              </div>
              <span className={`w-2.5 h-2.5 rounded-full ${agent.status ? 'bg-green-400' : 'bg-gray-500'}`} />
            </div>

            <div className="space-y-2 mb-4">
              <div className="flex items-center justify-between text-sm">
                <span className="text-dark-400">Type</span>
                <span className="text-dark-200 bg-dark-700 px-2 py-0.5 rounded text-xs">{agent.type}</span>
              </div>
              <div className="flex items-center justify-between text-sm">
                <span className="text-dark-400">Version</span>
                <span className="text-dark-300">{agent.version}</span>
              </div>
              <div className="flex items-center justify-between text-sm">
                <span className="text-dark-400">Total Runs</span>
                <span className="text-dark-300">{agent.runs}</span>
              </div>
              <div className="flex items-center justify-between text-sm">
                <span className="text-dark-400">Success Rate</span>
                <span className={agent.successRate >= 95 ? 'text-green-400' : agent.successRate >= 90 ? 'text-yellow-400' : 'text-red-400'}>
                  {agent.successRate}%
                </span>
              </div>
              <div className="flex items-center justify-between text-sm">
                <span className="text-dark-400">Avg Cost/Run</span>
                <span className="text-dark-300 font-mono">${agent.avgCost.toFixed(3)}</span>
              </div>
            </div>

            <div className="flex gap-2">
              <button className="flex-1 px-3 py-1.5 bg-dark-700 hover:bg-dark-600 text-dark-200 rounded-lg text-xs transition-colors">
                View Runs
              </button>
              <button className="flex-1 px-3 py-1.5 bg-primary-600/10 hover:bg-primary-600/20 text-primary-400 rounded-lg text-xs transition-colors">
                Configure
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
