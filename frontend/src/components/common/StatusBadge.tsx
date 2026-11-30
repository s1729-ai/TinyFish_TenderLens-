import React from 'react';
import { clsx } from 'clsx';

const VARIANT_STYLES: Record<string, string> = {
  Compliant: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  verified: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  COMPLETED: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  Low: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  'Needs Review': 'bg-amber-50 text-amber-700 border-amber-200',
  reported: 'bg-amber-50 text-amber-700 border-amber-200',
  Medium: 'bg-amber-50 text-amber-700 border-amber-200',
  RUNNING: 'bg-blue-50 text-blue-700 border-blue-200',
  PENDING: 'bg-slate-100 text-slate-700 border-slate-200',
  'Missing Evidence': 'bg-slate-100 text-slate-700 border-slate-300',
  unverified: 'bg-slate-100 text-slate-600 border-slate-200',
  'Non-Compliant': 'bg-rose-50 text-rose-700 border-rose-200',
  High: 'bg-orange-50 text-orange-700 border-orange-200',
  Critical: 'bg-rose-50 text-rose-700 border-rose-200',
  FAILED: 'bg-rose-50 text-rose-700 border-rose-200',
  CANCELLED: 'bg-slate-100 text-slate-600 border-slate-200',
  simulated: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  live: 'bg-blue-50 text-blue-700 border-blue-200',
};

export const StatusBadge: React.FC<{ label: string; className?: string }> = ({ label, className }) => {
  const style = VARIANT_STYLES[label] || 'bg-slate-100 text-slate-700 border-slate-200';
  return (
    <span
      className={clsx(
        'inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium',
        style,
        className
      )}
    >
      {label === 'RUNNING' && <span className="h-1.5 w-1.5 rounded-full bg-blue-600 animate-pulse" />}
      {label}
    </span>
  );
};
