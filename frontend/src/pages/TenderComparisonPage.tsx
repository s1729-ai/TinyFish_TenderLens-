import React, { useEffect, useState } from 'react';
import { GitCompare, Loader2, Sparkles } from 'lucide-react';
import { AppShell } from '../components/layout/AppShell';
import { ScoreGauge } from '../components/common/ScoreGauge';
import { StatusBadge } from '../components/common/StatusBadge';
import { api } from '../lib/api';
import type { TenderRecord } from '../types';

export const TenderComparisonPage: React.FC = () => {
  const [tenders, setTenders] = useState<TenderRecord[]>([]);
  const [selected, setSelected] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [comparison, setComparison] = useState<Awaited<ReturnType<typeof api.compareTenders>> | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.listTenders().then((r) => {
      setTenders(r.tenders);
      if (r.tenders.length >= 2) {
        setSelected(r.tenders.slice(0, 2).map((t) => t.tender_id));
      }
    });
  }, []);

  const toggleSelect = (id: string) => {
    setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id].slice(0, 5)));
  };

  const handleCompare = async () => {
    if (selected.length < 2) {
      setError('Please select at least 2 tenders to compare.');
      return;
    }
    setError(null);
    setLoading(true);
    try {
      const res = await api.compareTenders(selected);
      setComparison(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Comparison failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppShell
      title="Tender Comparison & AI Tradeoff Report"
      subtitle="Select 2 to 5 tenders to compare estimated value, EMD, deadlines, eligibility, and compliance risks"
    >
      <div className="space-y-6">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-sm font-semibold text-slate-900">Select Tenders ({selected.length} selected)</h2>
            <button
              onClick={handleCompare}
              disabled={loading || selected.length < 2}
              className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-5 py-2.5 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-60"
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <GitCompare className="h-4 w-4" />}
              Generate Comparison Report
            </button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2.5">
            {tenders.map((t) => {
              const isSel = selected.includes(t.tender_id);
              return (
                <button
                  type="button"
                  key={t.tender_id}
                  onClick={() => toggleSelect(t.tender_id)}
                  className={`rounded-xl border p-3 text-left transition-colors ${
                    isSel ? 'border-blue-600 bg-blue-50/70' : 'border-slate-200 hover:bg-slate-50'
                  }`}
                >
                  <div className="text-xs font-semibold text-slate-900 line-clamp-1">{t.title}</div>
                  <div className="mt-1 text-[11px] text-slate-500">
                    {t.authority} • {t.estimated_value}
                  </div>
                </button>
              );
            })}
          </div>
          {error && <div className="text-xs text-rose-600">{error}</div>}
        </div>

        {comparison && (
          <div className="space-y-6">
            <div className="rounded-2xl border border-blue-200 bg-blue-50/50 p-6 shadow-xs space-y-3">
              <div className="flex items-center gap-2 text-sm font-bold text-blue-950">
                <Sparkles className="h-4 w-4 text-blue-600" />
                AI Procurement Comparison Summary
              </div>
              <p className="text-sm text-slate-800">{comparison.ai_report.executive_summary}</p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2 text-xs">
                <div>
                  <div className="font-semibold text-slate-700 mb-1">Key Tradeoffs</div>
                  <ul className="list-disc pl-4 space-y-1 text-slate-600">
                    {comparison.ai_report.key_tradeoffs.map((k, i) => (
                      <li key={i}>{k}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <div className="font-semibold text-slate-700 mb-1">Risk Highlights</div>
                  <ul className="list-disc pl-4 space-y-1 text-slate-600">
                    {comparison.ai_report.risk_highlights.map((r, i) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white shadow-xs overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-900 text-slate-100">
                  <tr>
                    <th className="px-4 py-3">Dimension</th>
                    {comparison.tenders.map((t) => (
                      <th key={t.tender_id} className="px-4 py-3 min-w-[220px]">
                        {t.title}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  <tr>
                    <td className="px-4 py-3 font-semibold text-slate-700">Opportunity Score</td>
                    {comparison.tenders.map((t) => (
                      <td key={t.tender_id} className="px-4 py-3">
                        <ScoreGauge score={t.overall_score} size="sm" />
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="px-4 py-3 font-semibold text-slate-700">Risk Level</td>
                    {comparison.tenders.map((t) => (
                      <td key={t.tender_id} className="px-4 py-3">
                        <StatusBadge label={t.risk_level} />
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="px-4 py-3 font-semibold text-slate-700">Organization</td>
                    {comparison.tenders.map((t) => (
                      <td key={t.tender_id} className="px-4 py-3 text-slate-700">{t.authority}</td>
                    ))}
                  </tr>
                  <tr>
                    <td className="px-4 py-3 font-semibold text-slate-700">Location</td>
                    {comparison.tenders.map((t) => (
                      <td key={t.tender_id} className="px-4 py-3 text-slate-700">{t.location}</td>
                    ))}
                  </tr>
                  <tr>
                    <td className="px-4 py-3 font-semibold text-slate-700">Estimated Value</td>
                    {comparison.tenders.map((t) => (
                      <td key={t.tender_id} className="px-4 py-3 font-semibold text-slate-900">{t.estimated_value}</td>
                    ))}
                  </tr>
                  <tr>
                    <td className="px-4 py-3 font-semibold text-slate-700">EMD</td>
                    {comparison.tenders.map((t) => (
                      <td key={t.tender_id} className="px-4 py-3 text-slate-700">{t.emd}</td>
                    ))}
                  </tr>
                  <tr>
                    <td className="px-4 py-3 font-semibold text-slate-700">Submission Deadline</td>
                    {comparison.tenders.map((t) => (
                      <td key={t.tender_id} className="px-4 py-3 font-mono text-slate-700">{t.deadline}</td>
                    ))}
                  </tr>
                  <tr>
                    <td className="px-4 py-3 font-semibold text-slate-700">Key Eligibility</td>
                    {comparison.tenders.map((t) => (
                      <td key={t.tender_id} className="px-4 py-3 text-slate-600">
                        {t.eligibility_criteria.slice(0, 3).join('; ') || 'See portal'}
                      </td>
                    ))}
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
};
