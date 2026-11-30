import React from 'react';

export const ScoreGauge: React.FC<{ score: number; label?: string; size?: 'sm' | 'md' }> = ({
  score,
  label = 'Opportunity',
  size = 'md',
}) => {
  const color =
    score >= 75 ? 'text-emerald-600 border-emerald-200 bg-emerald-50' : score >= 55 ? 'text-blue-600 border-blue-200 bg-blue-50' : 'text-amber-600 border-amber-200 bg-amber-50';

  if (size === 'sm') {
    return (
      <span className={`inline-flex items-center gap-1 rounded-lg border px-2 py-0.5 text-xs font-semibold tabular-nums ${color}`}>
        {score}/100
      </span>
    );
  }

  return (
    <div className={`flex flex-col items-center justify-center rounded-xl border px-3.5 py-2 tabular-nums ${color}`}>
      <span className="text-xl font-bold leading-none">{score}</span>
      <span className="mt-0.5 text-[10px] font-medium uppercase tracking-wider opacity-80">{label}</span>
    </div>
  );
};
