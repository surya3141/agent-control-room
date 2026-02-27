'use client';

import { useState } from 'react';
import { getStepTypeIcon, getStatusColor, formatDuration, formatCost, formatTokens } from '@/lib/utils';

// Demo replay data for a failed run
const demoReplay = {
  run_id: 'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
  agent_id: 'code-review-agent',
  status: 'failed',
  total_steps: 6,
  error_step: 4,
  steps: [
    {
      step: {
        step_order: 0, step_type: 'llm_call', name: 'Parse PR Description',
        input_data: { prompt: 'Analyze this pull request description and extract key changes...' },
        output_data: { response: 'The PR introduces a new caching layer for database queries...' },
        model_name: 'gpt-4o', total_tokens: 1200, cost_usd: 0.0036,
        is_error: false, duration_ms: 1850, tool_name: null,
      },
      state_before: {},
      state_after: { 'llm:gpt-4o:last_response': 'The PR introduces...', cumulative_tokens: 1200 },
      diff: { added: { 'llm:gpt-4o:last_response': '...', cumulative_tokens: 1200 }, modified: {}, removed: {} },
    },
    {
      step: {
        step_order: 1, step_type: 'tool_use', name: 'Fetch Changed Files',
        input_data: { pr_number: 142 },
        output_data: { files: ['src/cache.py', 'tests/test_cache.py', 'config.yaml'] },
        tool_name: 'github_api', total_tokens: 0, cost_usd: 0,
        is_error: false, duration_ms: 320, model_name: null,
      },
      state_before: { cumulative_tokens: 1200 },
      state_after: { cumulative_tokens: 1200, 'tool:github_api:last_output': { files: ['...'] } },
      diff: { added: { 'tool:github_api:last_output': '...' }, modified: {}, removed: {} },
    },
    {
      step: {
        step_order: 2, step_type: 'data_access', name: 'Read File Contents',
        input_data: { files: ['src/cache.py', 'tests/test_cache.py'] },
        output_data: { contents: { 'src/cache.py': 'class CacheLayer:...' } },
        tool_name: 'file_reader', total_tokens: 0, cost_usd: 0,
        is_error: false, duration_ms: 150, model_name: null,
        data_sources_accessed: ['github:repo/src/cache.py', 'github:repo/tests/test_cache.py'],
      },
      state_before: { cumulative_tokens: 1200 },
      state_after: { cumulative_tokens: 1200, data_sources_used: ['github:repo/src/cache.py'] },
      diff: { added: { data_sources_used: ['...'] }, modified: {}, removed: {} },
    },
    {
      step: {
        step_order: 3, step_type: 'llm_call', name: 'Analyze Code Quality',
        input_data: { prompt: 'Review this code for quality issues, bugs, and improvements...' },
        output_data: { response: 'Found 3 issues: 1) Missing error handling...' },
        model_name: 'gpt-4o', total_tokens: 3400, cost_usd: 0.0102,
        is_error: false, duration_ms: 4200, tool_name: null,
      },
      state_before: { cumulative_tokens: 1200 },
      state_after: { cumulative_tokens: 4600, 'llm:gpt-4o:last_response': 'Found 3 issues...' },
      diff: { added: {}, modified: { cumulative_tokens: { from: 1200, to: 4600 } }, removed: {} },
    },
    {
      step: {
        step_order: 4, step_type: 'tool_use', name: 'Post Review Comments',
        input_data: { pr_number: 142, comments: [{ file: 'src/cache.py', line: 45, body: 'Missing error handling' }] },
        output_data: {},
        tool_name: 'github_api', total_tokens: 0, cost_usd: 0,
        is_error: true, error_type: 'RateLimitError', error_message: 'GitHub API rate limit exceeded. Retry after 60 seconds.',
        error_traceback: 'Traceback (most recent call last):\n  File "agent.py", line 142\n    response = github.post_review()\n  ...\nRateLimitError: 403 rate limit exceeded',
        duration_ms: 540, model_name: null,
      },
      state_before: { cumulative_tokens: 4600 },
      state_after: { cumulative_tokens: 4600, last_error: { type: 'RateLimitError', message: 'GitHub API rate limit exceeded' } },
      diff: { added: { last_error: '...' }, modified: {}, removed: {} },
    },
    {
      step: {
        step_order: 5, step_type: 'error', name: 'Run Failed',
        input_data: {},
        output_data: { final_status: 'failed', reason: 'Unrecoverable error after max retries' },
        tool_name: null, total_tokens: 0, cost_usd: 0,
        is_error: true, error_type: 'MaxRetriesExceeded',
        error_message: 'Max retries (3) exceeded for step "Post Review Comments"',
        duration_ms: 10, model_name: null,
      },
      state_before: { cumulative_tokens: 4600, last_error: {} },
      state_after: { cumulative_tokens: 4600, last_error: { type: 'MaxRetriesExceeded' } },
      diff: { added: {}, modified: { last_error: { from: '...', to: '...' } }, removed: {} },
    },
  ],
};

export default function ReplayPage() {
  const [currentStep, setCurrentStep] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const replay = demoReplay;
  const step = replay.steps[currentStep];

  const handlePlay = () => {
    setIsPlaying(true);
    const interval = setInterval(() => {
      setCurrentStep((prev) => {
        if (prev >= replay.steps.length - 1) {
          clearInterval(interval);
          setIsPlaying(false);
          return prev;
        }
        return prev + 1;
      });
    }, 2000 / speed);
  };

  return (
    <div className="p-6 space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Replay & Debug</h2>
        <p className="text-dark-400 text-sm mt-1">Step-by-step replay of agent runs for root cause analysis</p>
      </div>

      {/* Run Info Bar */}
      <div className="rounded-xl border border-dark-700 bg-dark-800/50 p-4 flex items-center justify-between">
        <div className="flex items-center gap-6">
          <div>
            <span className="text-xs text-dark-400">Run ID</span>
            <p className="text-sm text-primary-400 font-mono">{replay.run_id.slice(0, 12)}...</p>
          </div>
          <div>
            <span className="text-xs text-dark-400">Agent</span>
            <p className="text-sm text-dark-200">{replay.agent_id}</p>
          </div>
          <div>
            <span className="text-xs text-dark-400">Status</span>
            <p className={`text-sm font-medium ${getStatusColor(replay.status)}`}>{replay.status}</p>
          </div>
          <div>
            <span className="text-xs text-dark-400">Error at Step</span>
            <p className="text-sm text-red-400 font-bold">#{replay.error_step}</p>
          </div>
        </div>
      </div>

      {/* Playback Controls */}
      <div className="rounded-xl border border-dark-700 bg-dark-800/50 p-4">
        <div className="flex items-center gap-4">
          <button
            onClick={() => setCurrentStep(0)}
            className="p-2 rounded-lg bg-dark-700 hover:bg-dark-600 text-dark-300 transition-colors"
          >
            ⏮
          </button>
          <button
            onClick={() => setCurrentStep(Math.max(0, currentStep - 1))}
            className="p-2 rounded-lg bg-dark-700 hover:bg-dark-600 text-dark-300 transition-colors"
          >
            ⏪
          </button>
          <button
            onClick={isPlaying ? () => setIsPlaying(false) : handlePlay}
            className="px-4 py-2 rounded-lg bg-primary-600 hover:bg-primary-700 text-white font-medium transition-colors"
          >
            {isPlaying ? '⏸ Pause' : '▶ Play'}
          </button>
          <button
            onClick={() => setCurrentStep(Math.min(replay.steps.length - 1, currentStep + 1))}
            className="p-2 rounded-lg bg-dark-700 hover:bg-dark-600 text-dark-300 transition-colors"
          >
            ⏩
          </button>
          <button
            onClick={() => setCurrentStep(replay.steps.length - 1)}
            className="p-2 rounded-lg bg-dark-700 hover:bg-dark-600 text-dark-300 transition-colors"
          >
            ⏭
          </button>

          <div className="flex-1" />

          <span className="text-sm text-dark-400">Speed:</span>
          {[0.5, 1, 2, 4].map((s) => (
            <button
              key={s}
              onClick={() => setSpeed(s)}
              className={`px-3 py-1 rounded text-sm ${speed === s ? 'bg-primary-600 text-white' : 'bg-dark-700 text-dark-300'} transition-colors`}
            >
              {s}x
            </button>
          ))}

          <span className="text-sm text-dark-300 font-mono ml-4">
            Step {currentStep + 1} / {replay.total_steps}
          </span>
        </div>

        {/* Step Progress Bar */}
        <div className="flex gap-1 mt-3">
          {replay.steps.map((s, idx) => (
            <button
              key={idx}
              onClick={() => setCurrentStep(idx)}
              className={`flex-1 h-2 rounded-full transition-colors ${
                idx === currentStep
                  ? 'bg-primary-500'
                  : idx < currentStep
                  ? s.step.is_error ? 'bg-red-500/60' : 'bg-green-500/60'
                  : 'bg-dark-600'
              }`}
              title={`Step ${idx}: ${s.step.name}`}
            />
          ))}
        </div>
      </div>

      {/* Step Detail */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Step Info */}
        <div className="space-y-4">
          <div className={`rounded-xl border p-5 ${step.step.is_error ? 'border-red-500/30 bg-red-500/5' : 'border-dark-700 bg-dark-800/50'}`}>
            <div className="flex items-center gap-3 mb-4">
              <span className="text-2xl">{getStepTypeIcon(step.step.step_type)}</span>
              <div>
                <h4 className="text-lg font-semibold text-white">{step.step.name}</h4>
                <p className="text-sm text-dark-400">
                  {step.step.step_type} {step.step.tool_name ? `• ${step.step.tool_name}` : ''} {step.step.model_name ? `• ${step.step.model_name}` : ''}
                </p>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-3 mb-4">
              <div className="bg-dark-700/50 rounded-lg p-2 text-center">
                <p className="text-xs text-dark-400">Duration</p>
                <p className="text-sm font-mono text-dark-200">{formatDuration(step.step.duration_ms)}</p>
              </div>
              <div className="bg-dark-700/50 rounded-lg p-2 text-center">
                <p className="text-xs text-dark-400">Tokens</p>
                <p className="text-sm font-mono text-dark-200">{formatTokens(step.step.total_tokens)}</p>
              </div>
              <div className="bg-dark-700/50 rounded-lg p-2 text-center">
                <p className="text-xs text-dark-400">Cost</p>
                <p className="text-sm font-mono text-dark-200">{formatCost(step.step.cost_usd)}</p>
              </div>
            </div>

            {/* Input */}
            <div className="mb-3">
              <h5 className="text-xs font-medium text-dark-400 uppercase tracking-wider mb-1">Input</h5>
              <pre className="bg-dark-900 rounded-lg p-3 text-xs text-dark-300 overflow-auto max-h-32 font-mono">
                {JSON.stringify(step.step.input_data, null, 2)}
              </pre>
            </div>

            {/* Output */}
            <div className="mb-3">
              <h5 className="text-xs font-medium text-dark-400 uppercase tracking-wider mb-1">Output</h5>
              <pre className="bg-dark-900 rounded-lg p-3 text-xs text-dark-300 overflow-auto max-h-32 font-mono">
                {JSON.stringify(step.step.output_data, null, 2)}
              </pre>
            </div>

            {/* Error Details */}
            {step.step.is_error && (
              <div className="mt-4 p-3 rounded-lg bg-red-500/10 border border-red-500/20">
                <h5 className="text-sm font-medium text-red-400 mb-1">
                  ❌ {step.step.error_type}
                </h5>
                <p className="text-sm text-red-300">{step.step.error_message}</p>
                {step.step.error_traceback && (
                  <pre className="mt-2 text-xs text-red-300/70 font-mono overflow-auto max-h-24">
                    {step.step.error_traceback}
                  </pre>
                )}
              </div>
            )}
          </div>
        </div>

        {/* State & Diff */}
        <div className="space-y-4">
          {/* State Diff */}
          <div className="rounded-xl border border-dark-700 bg-dark-800/50 p-5">
            <h4 className="text-lg font-semibold text-white mb-3">State Changes</h4>
            
            {Object.keys(step.diff.added).length > 0 && (
              <div className="mb-3">
                <h5 className="text-xs font-medium text-green-400 uppercase tracking-wider mb-1">+ Added</h5>
                <pre className="bg-green-500/5 border border-green-500/10 rounded-lg p-2 text-xs text-green-300 font-mono overflow-auto max-h-24">
                  {JSON.stringify(step.diff.added, null, 2)}
                </pre>
              </div>
            )}
            
            {Object.keys(step.diff.modified).length > 0 && (
              <div className="mb-3">
                <h5 className="text-xs font-medium text-yellow-400 uppercase tracking-wider mb-1">~ Modified</h5>
                <pre className="bg-yellow-500/5 border border-yellow-500/10 rounded-lg p-2 text-xs text-yellow-300 font-mono overflow-auto max-h-24">
                  {JSON.stringify(step.diff.modified, null, 2)}
                </pre>
              </div>
            )}
            
            {Object.keys(step.diff.removed).length > 0 && (
              <div className="mb-3">
                <h5 className="text-xs font-medium text-red-400 uppercase tracking-wider mb-1">- Removed</h5>
                <pre className="bg-red-500/5 border border-red-500/10 rounded-lg p-2 text-xs text-red-300 font-mono overflow-auto max-h-24">
                  {JSON.stringify(step.diff.removed, null, 2)}
                </pre>
              </div>
            )}
          </div>

          {/* Timeline Mini */}
          <div className="rounded-xl border border-dark-700 bg-dark-800/50 p-5">
            <h4 className="text-lg font-semibold text-white mb-3">Step Timeline</h4>
            <div className="space-y-2">
              {replay.steps.map((s, idx) => (
                <button
                  key={idx}
                  onClick={() => setCurrentStep(idx)}
                  className={`w-full flex items-center gap-3 p-2 rounded-lg transition-colors text-left ${
                    idx === currentStep
                      ? 'bg-primary-500/10 border border-primary-500/20'
                      : 'hover:bg-dark-700/50'
                  }`}
                >
                  <span className="text-base">{getStepTypeIcon(s.step.step_type)}</span>
                  <div className="flex-1 min-w-0">
                    <p className={`text-sm truncate ${idx === currentStep ? 'text-white' : 'text-dark-300'}`}>
                      {s.step.name}
                    </p>
                  </div>
                  {s.step.is_error && <span className="text-red-400 text-xs">ERROR</span>}
                  <span className="text-xs text-dark-500">{formatDuration(s.step.duration_ms)}</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
