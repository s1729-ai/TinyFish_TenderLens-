import React, { useEffect, useState } from 'react';
import { AlertOctagon, CheckCircle2, FileSearch, FileText, FileUp, Loader2, Sparkles } from 'lucide-react';
import { AppShell } from '../components/layout/AppShell';
import { EmptyState } from '../components/common/EmptyState';
import { api } from '../lib/api';
import type { TenderAnalysisSummary, TenderRecord } from '../types';

export const DocumentAnalyzerPage: React.FC = () => {
  const [tenders, setTenders] = useState<TenderRecord[]>([]);
  const [selectedTenderId, setSelectedTenderId] = useState<string>('');
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<TenderAnalysisSummary | null>(null);
  const [attachedTenderId, setAttachedTenderId] = useState<string | null>(null);

  useEffect(() => {
    api.listTenders().then((r) => setTenders(r.tenders)).catch(() => {});
  }, []);

  const handleUpload = async (file: File) => {
    setError(null);
    setAnalyzing(true);
    try {
      const res = await api.uploadPdf(file, selectedTenderId || undefined);
      setAnalysis(res.analysis);
      setAttachedTenderId(res.tender_id);
      const updated = await api.listTenders();
      setTenders(updated.tenders);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'PDF analysis failed');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleSampleAnalyze = async () => {
    setError(null);
    setAnalyzing(true);
    try {
      const res = await api.analyzeSamplePdf(selectedTenderId || undefined);
      setAnalysis(res.analysis);
      setAttachedTenderId(res.tender_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sample PDF analysis failed');
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <AppShell
      title="AI Tender Document Analyzer"
      subtitle="Upload PDF tender documents to extract structured criteria, Critical Requirements, and exact page references"
      actions={
        <a
          href="/api/analyzer/sample-pdf"
          className="rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
        >
          Download Sample RFP PDF
        </a>
      }
    >
      <div className="space-y-6">
        {/* Upload Card */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="flex-1">
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Attach to Existing Tender (Optional)
              </label>
              <select
                value={selectedTenderId}
                onChange={(e) => setSelectedTenderId(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="">Create new tender record from PDF</option>
                {tenders.map((t) => (
                  <option key={t.tender_id} value={t.tender_id}>
                    {t.title} ({t.reference_number})
                  </option>
                ))}
              </select>
            </div>
            <div className="flex items-end gap-3 pt-4 md:pt-0">
              <button
                type="button"
                onClick={handleSampleAnalyze}
                disabled={analyzing}
                className="inline-flex items-center gap-2 rounded-xl border border-blue-200 bg-blue-50 px-4 py-2.5 text-xs font-semibold text-blue-700 hover:bg-blue-100 disabled:opacity-60"
              >
                <Sparkles className="h-4 w-4" /> Analyze Sample UP RFP PDF
              </button>
              <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl bg-blue-600 px-5 py-2.5 text-xs font-semibold text-white hover:bg-blue-500">
                {analyzing ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileUp className="h-4 w-4" />}
                {analyzing ? 'Extracting & Analyzing...' : 'Upload Tender PDF'}
                <input
                  type="file"
                  accept="application/pdf"
                  className="hidden"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) handleUpload(f);
                  }}
                />
              </label>
            </div>
          </div>

          {error && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {error}
            </div>
          )}
        </div>

        {!analysis ? (
          <EmptyState
            icon={FileSearch}
            title="No Tender PDF Analyzed Yet"
            description="Upload a procurement RFP/NIT PDF above, or click 'Analyze Sample UP RFP PDF' to test structured extraction with page citations."
          />
        ) : (
          <div className="space-y-6">
            {/* Structured Tender Summary */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
                <div>
                  <h2 className="text-base font-bold text-slate-900">{analysis.tender_title}</h2>
                  <p className="text-xs text-slate-500">
                    Document: <span className="font-mono">{analysis.document_name}</span> • {analysis.page_count} pages •
                    Engine: <span className="font-semibold uppercase">{analysis.extraction_engine}</span>
                    {attachedTenderId && ` • Tender ID: ${attachedTenderId}`}
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-5 gap-4 rounded-xl bg-slate-50 border border-slate-200 p-4 text-xs">
                <div>
                  <div className="text-slate-400">Reference No.</div>
                  <div className="font-semibold text-slate-900 mt-0.5">{analysis.reference_number || 'Not detected'}</div>
                </div>
                <div>
                  <div className="text-slate-400">Issuing Authority</div>
                  <div className="font-semibold text-slate-900 mt-0.5">{analysis.issuing_authority || 'Not detected'}</div>
                </div>
                <div>
                  <div className="text-slate-400">Estimated Value</div>
                  <div className="font-semibold text-slate-900 mt-0.5">{analysis.estimated_value || 'Not disclosed'}</div>
                </div>
                <div>
                  <div className="text-slate-400">EMD Requirement</div>
                  <div className="font-semibold text-slate-900 mt-0.5">{analysis.emd_requirement || 'Not detected'}</div>
                </div>
                <div>
                  <div className="text-slate-400">Submission Deadline</div>
                  <div className="font-semibold text-slate-900 mt-0.5">{analysis.submission_deadline || 'Not detected'}</div>
                </div>
              </div>
            </div>

            {/* Critical Requirements */}
            <div className="rounded-2xl border border-rose-200 bg-rose-50/40 p-6 shadow-xs">
              <div className="flex items-center gap-2 mb-4">
                <AlertOctagon className="h-5 w-5 text-rose-600" />
                <h3 className="text-base font-bold text-rose-950">
                  Critical Requirements & Disqualification Conditions ({analysis.critical_requirements.length})
                </h3>
              </div>
              {analysis.critical_requirements.length === 0 ? (
                <p className="text-xs text-rose-800">No explicit mandatory disqualification triggers flagged.</p>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {analysis.critical_requirements.map((cr) => (
                    <div key={cr.requirement_id} className="rounded-xl border border-rose-200 bg-white p-4">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-semibold text-slate-900">{cr.title}</span>
                        {cr.source_page && (
                          <span className="rounded bg-blue-50 px-2 py-0.5 font-mono text-[11px] font-semibold text-blue-700">
                            Page {cr.source_page}
                          </span>
                        )}
                      </div>
                      <p className="mt-1 text-xs text-slate-600">{cr.description}</p>
                      {cr.disqualification_risk && (
                        <p className="mt-1.5 text-[11px] font-medium text-rose-700">
                          Risk: {cr.disqualification_risk}
                        </p>
                      )}
                      {cr.evidence_quote && (
                        <p className="mt-1.5 border-l-2 border-rose-300 pl-2 text-[11px] italic text-slate-500">
                          “{cr.evidence_quote}”
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Category Breakdown */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
              {[
                { title: 'Technical Eligibility', items: analysis.technical_eligibility },
                { title: 'Financial Eligibility', items: analysis.financial_eligibility },
                { title: 'Required Certifications', items: analysis.required_certifications },
                { title: 'Experience Requirements', items: analysis.experience_requirements },
                { title: 'Required Documents', items: analysis.required_documents },
                { title: 'Important Terms & Conditions', items: analysis.important_terms },
              ].map((sec) => (
                <div key={sec.title} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                  <h4 className="text-sm font-semibold text-slate-900 mb-3 flex items-center gap-2">
                    <FileText className="h-4 w-4 text-blue-600" />
                    {sec.title}
                  </h4>
                  {sec.items.length === 0 ? (
                    <p className="text-xs text-slate-400">None explicitly extracted.</p>
                  ) : (
                    <ul className="space-y-2 text-xs text-slate-700">
                      {sec.items.map((item, idx) => (
                        <li key={idx} className="flex items-start gap-2">
                          <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600 shrink-0 mt-0.5" />
                          <span>{item}</span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
};
