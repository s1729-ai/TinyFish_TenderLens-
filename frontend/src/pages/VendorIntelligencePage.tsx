import React, { useEffect, useState } from 'react';
import { Building2, ExternalLink, Globe, Loader2, Play, ShieldAlert } from 'lucide-react';
import { AppShell } from '../components/layout/AppShell';
import { AgentActivityPanel } from '../components/agents/AgentActivityPanel';
import { EmptyState } from '../components/common/EmptyState';
import { StatusBadge } from '../components/common/StatusBadge';
import { api } from '../lib/api';
import type { VendorProfile } from '../types';

export const VendorIntelligencePage: React.FC = () => {
  const [companyName, setCompanyName] = useState('');
  const [companyWebsite, setCompanyWebsite] = useState('');
  const [years, setYears] = useState('');
  const [turnoverCrore, setTurnoverCrore] = useState('');
  const [uploadedDocs, setUploadedDocs] = useState('GST_Registration_Certificate.pdf, ISO_9001_Certificate.pdf');
  const [activeRunId, setActiveRunId] = useState<string | null>(null);
  const [launching, setLaunching] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [vendors, setVendors] = useState<VendorProfile[]>([]);

  const loadVendors = () => {
    api.listVendors().then((r) => setVendors(r.vendors)).catch(() => {});
  };

  useEffect(() => {
    loadVendors();
  }, []);

  const handleResearch = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLaunching(true);
    try {
      const res = await api.researchVendor({
        company_name: companyName.trim(),
        company_website: companyWebsite.trim() || undefined,
        years_in_operation: years ? Number(years) : undefined,
        annual_turnover_inr: turnoverCrore ? Number(turnoverCrore) * 10_000_000 : undefined,
        uploaded_documents: uploadedDocs
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
        use_live_agent: true,
      });
      setActiveRunId(res.run_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Vendor research failed');
    } finally {
      setLaunching(false);
    }
  };

  return (
    <AppShell
      title="Vendor Intelligence Agent"
      subtitle="Research public vendor websites & directories with TinyFish — strictly separating verified, reported, and unverified claims"
    >
      <div className="space-y-6">
        <form onSubmit={handleResearch} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Vendor / Company Name *</label>
              <input
                required
                value={companyName}
                onChange={(e) => setCompanyName(e.target.value)}
                placeholder="e.g., Infosys Limited or Tata Consultancy Services"
                className="w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm focus:border-blue-600 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Official Website (Optional)</label>
              <input
                value={companyWebsite}
                onChange={(e) => setCompanyWebsite(e.target.value)}
                placeholder="https://www.company.com"
                className="w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm focus:border-blue-600 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Years in Operation (Optional)</label>
              <input
                type="number"
                value={years}
                onChange={(e) => setYears(e.target.value)}
                placeholder="e.g., 5"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Annual Turnover in ₹ Crore (Optional)</label>
              <input
                type="number"
                step="0.1"
                value={turnoverCrore}
                onChange={(e) => setTurnoverCrore(e.target.value)}
                placeholder="e.g., 20"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Available Vendor Documents (Comma-separated filenames for Compliance matching)
            </label>
            <input
              value={uploadedDocs}
              onChange={(e) => setUploadedDocs(e.target.value)}
              className="w-full rounded-lg border border-slate-200 px-3 py-2 text-xs"
            />
          </div>

          {error && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">{error}</div>
          )}

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={launching}
              className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60"
            >
              {launching ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
              Run TinyFish Vendor Research
            </button>
          </div>
        </form>

        <AgentActivityPanel runId={activeRunId} onComplete={() => loadVendors()} />

        {/* Evidence Principle Notice */}
        <div className="rounded-xl border border-blue-200 bg-blue-50/70 px-4 py-3 text-xs text-blue-900 flex items-start gap-2.5">
          <ShieldAlert className="h-4 w-4 text-blue-600 shrink-0 mt-0.5" />
          <span>
            <strong>Evidence Integrity Rule:</strong> Claims scraped from a company&apos;s own website are labeled{' '}
            <strong>reported</strong>. Only records backed by authoritative registries (.gov / IAF / BIS) are marked{' '}
            <strong>verified</strong>.
          </span>
        </div>

        {/* Vendor Profiles */}
        {vendors.length === 0 ? (
          <EmptyState
            icon={Building2}
            title="No Vendors Researched Yet"
            description="Enter a vendor name and official website above to launch a live TinyFish research agent."
          />
        ) : (
          <div className="space-y-5">
            {vendors.map((v) => (
              <div key={v.vendor_id} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <div className="flex items-center gap-2">
                      <h3 className="text-base font-bold text-slate-900">{v.company_name}</h3>
                      <StatusBadge label={v.is_simulated ? 'simulated' : 'live'} />
                    </div>
                    {v.website && (
                      <a
                        href={v.website}
                        target="_blank"
                        rel="noreferrer"
                        className="mt-1 inline-flex items-center gap-1 text-xs text-blue-600 hover:underline font-mono"
                      >
                        <Globe className="h-3.5 w-3.5" /> {v.website} <ExternalLink className="h-3 w-3" />
                      </a>
                    )}
                    <p className="mt-2 text-sm text-slate-600">{v.profile_summary}</p>
                  </div>
                  <div className="text-right text-xs text-slate-500">
                    <div>Researched: {new Date(v.last_researched).toLocaleString()}</div>
                    {v.years_in_operation && <div>Experience: {v.years_in_operation} years</div>}
                    {v.annual_turnover_inr && <div>Turnover: ₹{(v.annual_turnover_inr / 10_000_000).toFixed(2)} Cr</div>}
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="rounded-xl border border-slate-100 bg-slate-50 p-4">
                    <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2.5">
                      Certifications & Credentials
                    </h4>
                    {v.certifications.length === 0 ? (
                      <p className="text-xs text-slate-400">No public certifications extracted.</p>
                    ) : (
                      <div className="space-y-2">
                        {v.certifications.map((c, idx) => (
                          <div key={idx} className="rounded-lg bg-white border border-slate-200 p-2.5 text-xs">
                            <div className="flex items-center justify-between gap-2">
                              <span className="font-semibold text-slate-900">{c.claim}</span>
                              <StatusBadge label={c.verification_level} />
                            </div>
                            {c.notes && <p className="mt-1 text-slate-500">{c.notes}</p>}
                            {c.source_url && (
                              <a
                                href={c.source_url}
                                target="_blank"
                                rel="noreferrer"
                                className="mt-1 inline-flex items-center gap-1 text-[11px] text-blue-600 hover:underline"
                              >
                                Evidence Source <ExternalLink className="h-2.5 w-2.5" />
                              </a>
                            )}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  <div className="rounded-xl border border-slate-100 bg-slate-50 p-4">
                    <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2.5">
                      Experience, Activities & Evidence Links
                    </h4>
                    <ul className="space-y-2 text-xs text-slate-700">
                      {v.experience.map((e, idx) => (
                        <li key={idx} className="flex items-center justify-between gap-2 rounded-lg bg-white border border-slate-200 p-2.5">
                          <span>{e.claim}</span>
                          <StatusBadge label={e.verification_level} />
                        </li>
                      ))}
                      {v.business_activities.map((a, idx) => (
                        <li key={`act_${idx}`} className="rounded-lg bg-white border border-slate-200 px-2.5 py-1.5">
                          {a}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
};
