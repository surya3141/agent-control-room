import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatCost(cost: number): string {
  if (cost < 0.01) return `$${cost.toFixed(6)}`;
  if (cost < 1) return `$${cost.toFixed(4)}`;
  return `$${cost.toFixed(2)}`;
}

export function formatTokens(tokens: number): string {
  if (tokens >= 1_000_000) return `${(tokens / 1_000_000).toFixed(1)}M`;
  if (tokens >= 1_000) return `${(tokens / 1_000).toFixed(1)}K`;
  return String(tokens);
}

export function formatDuration(ms: number | null): string {
  if (!ms) return '-';
  if (ms < 1000) return `${ms}ms`;
  if (ms < 60_000) return `${(ms / 1000).toFixed(1)}s`;
  return `${(ms / 60_000).toFixed(1)}m`;
}

export function getStatusColor(status: string): string {
  switch (status) {
    case 'completed': return 'text-green-400';
    case 'running': return 'text-blue-400';
    case 'pending': return 'text-yellow-400';
    case 'failed': return 'text-red-400';
    case 'cancelled': return 'text-gray-400';
    case 'retrying': return 'text-orange-400';
    default: return 'text-gray-400';
  }
}

export function getStatusBgColor(status: string): string {
  switch (status) {
    case 'completed': return 'bg-green-500/10 border-green-500/20';
    case 'running': return 'bg-blue-500/10 border-blue-500/20';
    case 'pending': return 'bg-yellow-500/10 border-yellow-500/20';
    case 'failed': return 'bg-red-500/10 border-red-500/20';
    case 'cancelled': return 'bg-gray-500/10 border-gray-500/20';
    case 'retrying': return 'bg-orange-500/10 border-orange-500/20';
    default: return 'bg-gray-500/10 border-gray-500/20';
  }
}

export function getStepTypeIcon(type: string): string {
  switch (type) {
    case 'llm_call': return '🤖';
    case 'tool_use': return '🔧';
    case 'data_access': return '📊';
    case 'decision': return '🧠';
    case 'validation': return '✅';
    case 'error': return '❌';
    case 'retry': return '🔄';
    case 'human_input': return '👤';
    default: return '⚡';
  }
}

export function timeAgo(dateStr: string): string {
  const date = new Date(dateStr);
  const now = new Date();
  const seconds = Math.floor((now.getTime() - date.getTime()) / 1000);

  if (seconds < 60) return `${seconds}s ago`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
  return `${Math.floor(seconds / 86400)}d ago`;
}
