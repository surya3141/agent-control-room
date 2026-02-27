'use client';

import { timeAgo } from '@/lib/utils';

const demoActivities = [
  { type: 'completed', message: 'rag-qa-agent completed run', time: new Date().toISOString(), icon: '✅' },
  { type: 'failed', message: 'code-review-agent failed: timeout', time: new Date(Date.now() - 180000).toISOString(), icon: '❌' },
  { type: 'quality', message: 'Quality check passed (Ragas: 0.92)', time: new Date(Date.now() - 360000).toISOString(), icon: '🏆' },
  { type: 'started', message: 'data-pipeline-agent started', time: new Date(Date.now() - 540000).toISOString(), icon: '▶️' },
  { type: 'alert', message: 'Cost alert: $2.50 in last hour', time: new Date(Date.now() - 900000).toISOString(), icon: '⚠️' },
  { type: 'completed', message: 'summarizer-agent completed run', time: new Date(Date.now() - 1200000).toISOString(), icon: '✅' },
];

export function RecentActivity() {
  return (
    <div className="rounded-xl border border-dark-700 bg-dark-800/50 p-5">
      <h3 className="text-lg font-semibold text-white mb-4">Recent Activity</h3>
      <div className="space-y-3">
        {demoActivities.map((activity, idx) => (
          <div key={idx} className="flex items-start gap-3">
            <span className="text-base mt-0.5">{activity.icon}</span>
            <div className="flex-1 min-w-0">
              <p className="text-sm text-dark-200 truncate">{activity.message}</p>
              <p className="text-xs text-dark-500">{timeAgo(activity.time)}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
