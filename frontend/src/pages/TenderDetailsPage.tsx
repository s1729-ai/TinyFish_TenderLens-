import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { AlertTriangle, ArrowLeft, Bookmark, ExternalLink, FileUp, ShieldCheck } from 'lucide-react';
import { AppShell } from '../components/layout/AppShell';
import { LoadingSkeleton } from '../components/common/LoadingSkeleton';
import { ScoreGauge } from '../components/common/ScoreGauge';
import { StatusBadge } from '../components/common/StatusBadge';
import { api } from '../lib/api';
import type { TenderRecord } from '../types';

export const TenderDetailsPage: React.FC = () => {
  const { tenderId } = useParams<{ tenderId: string }>();
  const [tender, setTender] = useState<TenderRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);

  const load = async () => {
    if (!tenderId) return;
    setLoading(true);
    try {
      const res = await api.getTender(tenderId);
      setTender(res.tender);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [tenderId]);

  const handleFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !tenderId) return;
    setUploading(true);
    try {
      const res = await api.uploadPdf(file, tenderId);
      setTender(res.tender);
    } finally {
      setUploading(false);
    }
  };

  return (
    <AppShell
      title={tender?.title || 'Tender Details'}
      subtitle={tender ? `${tender.authority} • Ref: ${tender.reference_number}` : ''}
      actions={
        <Link
          to="/discover"
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Discovery
        </Link>
      }
    >
      {loading ? (
        <LoadingSkeleton rows={4} />
      ) : !tender ? (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-700">Tender not found.</div>
      ) : (
        <div className="space-y-6">
          {/* Header Meta */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs flex flex-col lg:flex-row justify-between gap-6">
            <div className="space-y-3 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge label={tender.is_simulated ? 'simulated' : 'live'} />
                {tender.score && <StatusBadge label={tender.score.risk_level} />}
                <span className="text-xs text-slate-500">Portal: {tender.source_portal}</span>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-2 text-xs">
                <div>
                  <div className="text-slate-400">Estimated Value</div>
                  <div className="font-semibold text-slate-900 mt-0.5">{tender.estimated_value}</div>
                </div>
                <div>
                  <div className="text-slate-400">EMD Requirement</div>
                  <div className="font-semibold text-slate-900 mt-0.5">{tender.emd || 'Not specified'}</div>
                </div>
                <div>
                  <div className="text-slate-400">Deadline</div>
                  <div className="font-semibold text-slate-900 mt-0.5">{tender.deadline}</div>
                </div>
                <div>
                  <div className="text-slate-400">Location</div>
                  <div className="font-semibold text-slate-900 mt-0.5">{tender.location}</div>
                </div>
              </div>

              <div className="flex flex-wrap gap-2.5 pt-2">
                <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500">
                  <FileUp className="h-3.5 w-3.5" />
                  {uploading ? 'Analyzing PDF...' : 'Upload Tender PDF'}
                  <input type="file" accept="application/pdf" className="hidden" onChange={handleFile} />
                </label>
                <Link
                  to={`/compliance?tenderId=${tender.tender_id}`}
                  className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
                >
                  <ShieldCheck className="h-3.5 w-3.5" /> Run Compliance Check
                </Link>
                <button
                  onClick={async () => {
                    const r = await api.toggleSaveTender(tender.tender_id);
                    setTender({ ...tender, is_saved: r.is_saved });
                  }}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  <Bookmark className="h-3.5 w-3.5" fill={tender.is_saved ? 'currentColor' : 'none'} />
                  {tender.is_saved ? 'Monitored' : 'Save & Monitor'}
                </button>
                <a
                  href={tender.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Source Portal <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </div>
            </div>

            {tender.score && (
              <div className="flex gap-3 shrink-0 items-start">
                <ScoreGauge score={tender.score.overall_score} label="Opportunity" />
                <ScoreGauge score={tender.score.eligibility_score} label="Eligibility" />
              </div>
            )}
          </div>

          {/* Explainable Score Breakdown */}
          {tender.score && (
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
              <h3 className="text-sm font-semibold text-slate-900 mb-4">Explainable Opportunity Score Breakdown</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="space-y-3">
                  {Object.entries(tender.score.dimensions).map(([k, val]) => (
                    <div key={k} className="space-y-1">
                      <div className="flex justify-between text-xs">
                        <span className="capitalize text-slate-600">{k.replace(/_/g, ' ')}</span>
                        <span className="font-semibold tabular-nums text-slate-900">{val}/100</span>
                      </div>
                      <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
                        <div className="h-full bg-blue-600 rounded-full" style={{ width: `${val}%` }} />
                      </div>
                    </div>
                  ))}
                </div>
                <div className="space-y-2">
                  <div className="text-xs font-semibold text-slate-700">Evidence-Based Scoring Reasons</div>
                  <ul className="space-y-2 text-xs text-slate-600">
                    {tender.score.reasons.map((r, i) => (
                      <li key={i} className="rounded-lg bg-slate-50 border border-slate-100 px-3 py-2">
                        {r}
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          )}

          {/* Extracted Requirements & Critical Requirements */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
            <h3 className="text-sm font-semibold text-slate-900">Requirements & Eligibility Criteria</h3>
            {tender.requirements.length === 0 && tender.eligibility.length === 0 ? (
              <p className="text-sm text-slate-500">No detailed requirements extracted yet. Upload the tender PDF above.</p>
            ) : (
              <div className="space-y-2.5">
                {tender.requirements.map((req) => (
                  <div
                    key={req.requirement_id}
                    className={`rounded-xl border p-3.5 ${
                      req.is_critical ? 'border-rose-200 bg-rose-50/40' : 'border-slate-200 bg-white'
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        {req.is_critical && <AlertTriangle className="h-4 w-4 text-rose-600" />}
                        <span className="text-sm font-semibold text-slate-900">{req.title}</span>
                        <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-medium uppercase text-slate-600">
                          {req.category}
                        </span>
                      </div>
                      {req.source_page && (
                        <span className="font-mono text-xs text-blue-700 bg-blue-50 px-2 py-0.5 rounded">
                          Page {req.source_page}
                        </span>
                      )}
                    </div>
                    <p className="mt-1 text-xs text-slate-600">{req.description}</p>
                    {req.evidence_quote && (
                      <p className="mt-1.5 border-l-2 border-slate-300 pl-2.5 text-[11px] italic text-slate-500">
                        “{req.evidence_quote}”
                      </p>
                    )}
                  </div>
                ))}
                {tender.requirements.length === 0 &&
                  tender.eligibility.map((e, i) => (
                    <div key={i} className="rounded-lg border border-slate-200 px-3.5 py-2.5 text-xs text-slate-700">
                      {e}
                    </div>
                  ))}
              </div>
            )}
          </div>
        </div>
      )}
    </AppShell>
  );
};
