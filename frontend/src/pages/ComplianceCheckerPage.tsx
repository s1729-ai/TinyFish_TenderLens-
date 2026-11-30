import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AlertTriangle, CheckSquare, Loader2, ShieldCheck } from 'lucide-react';
import { AppShell } from '../components/layout/AppShell';
import { EmptyState } from '../components/common/EmptyState';
import { ScoreGauge } from '../components/common/ScoreGauge';
import { StatusBadge } from '../components/common/StatusBadge';
import { api } from '../lib/api';
import type { ComplianceReport, TenderRecord, VendorProfile } from '../types';

export const ComplianceCheckerPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const [tenders, setTenders] = useState<TenderRecord[]>([]);
  const [vendors, setVendors] = useState<VendorProfile[]>([]);
  const [tenderId, setTenderId] = useState(searchParams.get('tenderId') || '');
  const [vendorId, setVendorId] = useState('');
  const [extraDocs, setExtraDocs] = useState('');
  const [running, setRunning] = useState(false);
  const [report, setReport] = useState<ComplianceReport | null>(null);
  const [history, setHistory] = useState<ComplianceReport[]>([]);

  useEffect(() => {
    Promise.all([api.listTenders(), api.listVendors(), api.listComplianceReports()]).then(([tRes, vRes, rRes]) => {
      setTenders(tRes.tenders);
      setVendors(vRes.vendors);
      setHistory(rRes.reports);
      if (!tenderId && tRes.tenders.length) setTenderId(tRes.tenders[0].tender_id);
      if (vRes.vendors.length) setVendorId(vRes.vendors[0].vendor_id);
      if (rRes.reports.length) setReport(rRes.reports[0]);
    });
  }, []);

  const handleCheck = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!tenderId || !vendorId) return;
    setRunning(true);
    try {
      const res = await api.checkCompliance({
        tender_id: tenderId,
        vendor_id: vendorId,
        additional_vendor_docs: extraDocs
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
      });
      setReport(res.report);
      const all = await api.listComplianceReports();
      setHistory(all.reports);
    } finally {
      setRunning(false);
    }
  };

  return (
    <AppShell
      title="Intelligent Compliance Checker"
      subtitle="Compare tender requirements against vendor evidence — never treating missing evidence as automatic failure"
    >
      <div className="space-y-6">
        <form onSubmit={handleCheck} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Select Tender</label>
              <select
                value={tenderId}
                onChange={(e) => setTenderId(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {tenders.map((t) => (
                  <option key={t.tender_id} value={t.tender_id}>
                    {t.title}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Select Vendor Profile</label>
              <select
                value={vendorId}
                onChange={(e) => setVendorId(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {vendors.map((v) => (
                  <option key={v.vendor_id} value={v.vendor_id}>
                    {v.company_name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Additional Uploaded Docs (Optional)</label>
              <input
                value={extraDocs}
                onChange={(e) => setExtraDocs(e.target.value)}
                placeholder="e.g., Audited_Balance_Sheet.pdf, OEM_MAF.pdf"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div className="flex justify-end">
            <button
              type="submit"
              disabled={running || !tenderId || !vendorId}
              className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60"
            >
              {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldCheck className="h-4 w-4" />}
              Generate Compliance Matrix
            </button>
          </div>
        </form>

        {!report ? (
          <EmptyState
            icon={ShieldCheck}
            title="No Compliance Report Selected"
            description="Choose a tender and vendor above to evaluate requirement-by-requirement compliance."
          />
        ) : (
          <div className="space-y-6">
            {/* Summary Banner */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs flex flex-wrap items-center justify-between gap-6">
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="text-base font-bold text-slate-900">{report.tender_title}</h2>
                  <StatusBadge label={report.risk_level} />
                </div>
                <p className="text-xs text-slate-500 mt-1">
                  Vendor: <strong>{report.vendor_name}</strong> • Generated {new Date(report.created_at).toLocaleString()}
                </p>
                {report.human_approval_required && (
                  <p className="mt-2 inline-flex items-center gap-1.5 rounded-lg bg-amber-50 border border-amber-200 px-2.5 py-1 text-xs font-medium text-amber-800">
                    <AlertTriangle className="h-3.5 w-3.5" />
                    Human procurement officer review required prior to final bid submission.
                  </p>
                )}
              </div>
              <div className="flex gap-3">
                <ScoreGauge score={Math.round(report.overall_compliance_pct)} label="Compliance %" />
                <ScoreGauge score={report.risk_score} label="Risk Score" />
              </div>
            </div>

            {/* Matrix Table */}
            <div className="rounded-2xl border border-slate-200 bg-white shadow-xs overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-900 text-slate-100">
                    <tr>
                      <th className="px-4 py-3 font-semibold">Requirement</th>
                      <th className="px-4 py-3 font-semibold">Vendor Evidence</th>
                      <th className="px-4 py-3 font-semibold">Status</th>
                      <th className="px-4 py-3 font-semibold">Rationale & Citation</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {report.matrix.map((row, idx) => (
                      <tr key={idx} className="hover:bg-slate-50/70">
                        <td className="px-4 py-3.5 font-medium text-slate-900">
                          <div>{row.requirement}</div>
                          <div className="mt-0.5 text-[11px] text-slate-400">
                            {row.category} {row.is_critical ? '• Critical' : ''}{' '}
                            {row.source_page ? `• Page ${row.source_page}` : ''}
                          </div>
                        </td>
                        <td className="px-4 py-3.5 text-slate-700">{row.vendor_evidence}</td>
                        <td className="px-4 py-3.5 whitespace-nowrap">
                          <StatusBadge label={row.status} />
                        </td>
                        <td className="px-4 py-3.5 text-slate-600">{row.rationale}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Actionable Intelligence */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                <h3 className="text-sm font-semibold text-slate-900 mb-2">Critical Missing Documents</h3>
                {report.critical_missing_documents.length === 0 ? (
                  <p className="text-xs text-emerald-700">No missing documents detected.</p>
                ) : (
                  <ul className="space-y-1.5 text-xs text-slate-700 list-disc pl-4">
                    {report.critical_missing_documents.map((d, i) => (
                      <li key={i}>{d}</li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="rounded-2xl border border-rose-200 bg-rose-50/40 p-5 shadow-xs">
                <h3 className="text-sm font-semibold text-rose-950 mb-2">Disqualification Risks</h3>
                {report.disqualification_risks.length === 0 ? (
                  <p className="text-xs text-emerald-700">No immediate disqualification triggers detected.</p>
                ) : (
                  <ul className="space-y-1.5 text-xs text-rose-900 list-disc pl-4">
                    {report.disqualification_risks.map((r, i) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                <h3 className="text-sm font-semibold text-slate-900 mb-2">Recommended Next Actions</h3>
                <ul className="space-y-2 text-xs text-slate-700">
                  {report.recommended_next_actions.map((a, i) => (
                    <li key={i} className="flex items-start gap-2">
                      <CheckSquare className="h-3.5 w-3.5 text-blue-600 shrink-0 mt-0.5" />
                      <span>{a}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            {history.length > 1 && (
              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                <h3 className="text-sm font-semibold text-slate-900 mb-3">Saved Compliance Reports</h3>
                <div className="flex flex-wrap gap-2">
                  {history.map((h) => (
                    <button
                      key={h.report_id}
                      onClick={() => setReport(h)}
                      className={`rounded-lg border px-3 py-1.5 text-xs font-medium ${
                        h.report_id === report.report_id
                          ? 'border-blue-600 bg-blue-50 text-blue-700'
                          : 'border-slate-200 text-slate-600 hover:bg-slate-50'
                      }`}
                    >
                      {h.tender_title.slice(0, 32)}... ({h.overall_compliance_pct}%)
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
};
