'use client';

import { useState } from 'react';
import { timeAgo } from '@/lib/utils';

const demoNotifications = [
  { id: '1', type: 'failure', title: 'Agent Run Failed', message: 'code-review-agent failed: RateLimitError - GitHub API rate limit exceeded', is_read: false, sent_at: new Date().toISOString() },
  { id: '2', type: 'quality_alert', title: 'Low Quality Score', message: 'rag-qa-agent run scored 0.45 on Ragas evaluation (threshold: 0.7)', is_read: false, sent_at: new Date(Date.now() - 600000).toISOString() },
  { id: '3', type: 'cost_alert', title: 'Cost Alert', message: 'Total hourly cost exceeded $5.00 threshold: $5.23 in the last hour', is_read: false, sent_at: new Date(Date.now() - 1200000).toISOString() },
  { id: '4', type: 'anomaly', title: 'Anomaly Detected', message: 'data-pipeline-agent latency is 3x higher than average (12.4s vs 4.1s avg)', is_read: true, sent_at: new Date(Date.now() - 3600000).toISOString() },
  { id: '5', type: 'failure', title: 'Agent Run Failed', message: 'email-agent failed: ConnectionError - SMTP server unavailable', is_read: true, sent_at: new Date(Date.now() - 7200000).toISOString() },
  { id: '6', type: 'quality_alert', title: 'Quality Degradation', message: 'summarizer-agent quality score dropped 15% over the last 24 hours', is_read: true, sent_at: new Date(Date.now() - 14400000).toISOString() },
];

const typeConfig: Record<string, { icon: string; color: string; bg: string }> = {
  failure: { icon: '❌', color: 'text-red-400', bg: 'bg-red-500/10 border-red-500/20' },
  quality_alert: { icon: '⚠️', color: 'text-yellow-400', bg: 'bg-yellow-500/10 border-yellow-500/20' },
  cost_alert: { icon: '💰', color: 'text-orange-400', bg: 'bg-orange-500/10 border-orange-500/20' },
  anomaly: { icon: '🔍', color: 'text-purple-400', bg: 'bg-purple-500/10 border-purple-500/20' },
};

export default function NotificationsPage() {
  const [notifications, setNotifications] = useState(demoNotifications);
  const [filter, setFilter] = useState('all');

  const filtered = filter === 'all' ? notifications :
    filter === 'unread' ? notifications.filter(n => !n.is_read) :
    notifications.filter(n => n.type === filter);

  const unreadCount = notifications.filter(n => !n.is_read).length;

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">Notifications</h2>
          <p className="text-dark-400 text-sm mt-1">
            {unreadCount > 0 ? `${unreadCount} unread notifications` : 'All caught up!'}
          </p>
        </div>
        <button
          onClick={() => setNotifications(notifications.map(n => ({ ...n, is_read: true })))}
          className="px-4 py-2 bg-dark-700 hover:bg-dark-600 text-dark-200 rounded-lg text-sm transition-colors"
        >
          Mark all read
        </button>
      </div>

      {/* Filters */}
      <div className="flex gap-2">
        {[
          { key: 'all', label: 'All' },
          { key: 'unread', label: `Unread (${unreadCount})` },
          { key: 'failure', label: '❌ Failures' },
          { key: 'quality_alert', label: '⚠️ Quality' },
          { key: 'cost_alert', label: '💰 Cost' },
          { key: 'anomaly', label: '🔍 Anomalies' },
        ].map((f) => (
          <button
            key={f.key}
            onClick={() => setFilter(f.key)}
            className={`px-3 py-1.5 rounded-lg text-sm transition-colors ${
              filter === f.key ? 'bg-primary-600 text-white' : 'bg-dark-700 text-dark-300 hover:bg-dark-600'
            }`}
          >
            {f.label}
          </button>
        ))}
      </div>

      {/* Notification List */}
      <div className="space-y-2">
        {filtered.map((notification) => {
          const config = typeConfig[notification.type] || typeConfig.failure;
          return (
            <div
              key={notification.id}
              className={`rounded-xl border p-4 card-transition cursor-pointer ${
                notification.is_read
                  ? 'border-dark-700 bg-dark-800/30'
                  : `${config.bg} border`
              }`}
              onClick={() => {
                setNotifications(notifications.map(n =>
                  n.id === notification.id ? { ...n, is_read: true } : n
                ));
              }}
            >
              <div className="flex items-start gap-3">
                <span className="text-xl mt-0.5">{config.icon}</span>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <h4 className={`text-sm font-semibold ${notification.is_read ? 'text-dark-300' : 'text-white'}`}>
                      {notification.title}
                    </h4>
                    {!notification.is_read && (
                      <span className="w-2 h-2 rounded-full bg-primary-500" />
                    )}
                  </div>
                  <p className={`text-sm mt-0.5 ${notification.is_read ? 'text-dark-400' : 'text-dark-200'}`}>
                    {notification.message}
                  </p>
                  <p className="text-xs text-dark-500 mt-1">{timeAgo(notification.sent_at)}</p>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
