import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bookmark, ExternalLink, Filter, Globe, Loader2, Play, Search } from 'lucide-react';
import { AppShell } from '../components/layout/AppShell';
import { AgentActivityPanel } from '../components/agents/AgentActivityPanel';
import { EmptyState } from '../components/common/EmptyState';
import { ScoreGauge } from '../components/common/ScoreGauge';
import { StatusBadge } from '../components/common/StatusBadge';
import { api } from '../lib/api';
import type { TenderRecord } from '../types';

const PORTAL_OPTIONS = [
  { key: 'cppp', label: 'CPPP (eprocure.gov.in)' },
  { key: 'gem', label: 'GeM Bids (bidplus.gem.gov.in)' },
  { key: 'up_etender', label: 'UP e-Procurement (etender.up.nic.in)' },
];

export const TenderDiscoveryPage: React.FC = () => {
  const [query, setQuery] = useState(
    'Find open IT infrastructure tenders in Uttar Pradesh with a budget above ₹10 lakh.'
  );
  const [selectedPortals, setSelectedPortals] = useState<string[]>(['cppp', 'up_etender']);
  const [customUrl, setCustomUrl] = useState('');
  const [browserProfile, setBrowserProfile] = useState<'lite' | 'stealth'>('lite');
  const [activeRunId, setActiveRunId] = useState<string | null>(null);
  const [launching, setLaunching] = useState(false);
  const [launchError, setLaunchError] = useState<string | null>(null);

  const [tenders, setTenders] = useState<TenderRecord[]>([]);
  const [filterText, setFilterText] = useState('');
  const [loadingList, setLoadingList] = useState(true);

  const loadTenders = async (search?: string) => {
    setLoadingList(true);
    try {
      const res = await api.listTenders(search ? { search } : undefined);
      setTenders(res.tenders);
    } finally {
      setLoadingList(false);
    }
  };

  useEffect(() => {
    loadTenders();
  }, []);

  const togglePortal = (key: string) => {
    setSelectedPortals((prev) => (prev.includes(key) ? prev.filter((p) => p !== key) : [...prev, key]));
  };

  const handleDiscover = async (e: React.FormEvent) => {
    e.preventDefault();
    setLaunchError(null);
    setLaunching(true);
    try {
      const res = await api.discoverTenders({
        query,
        portals: selectedPortals,
        custom_url: customUrl.trim() || undefined,
        browser_profile: browserProfile,
        use_live_agent: true,
      });
      setActiveRunId(res.run_id);
    } catch (err) {
      setLaunchError(err instanceof Error ? err.message : 'Failed to start TinyFish agent');
    } finally {
      setLaunching(false);
    }
  };

  const handleToggleSave = async (tenderId: string) => {
    const res = await api.toggleSaveTender(tenderId);
    setTenders((prev) => prev.map((t) => (t.tender_id === tenderId ? { ...t, is_saved: res.is_saved } : t)));
  };

  return (
    <AppShell
      title="Autonomous Tender Discovery"
      subtitle="Deploy live TinyFish browser agents to search public procurement portals and deduplicate tender opportunities"
    >
      <div className="space-y-6">
        {/* Search & Agent Launcher */}
        <form onSubmit={handleDiscover} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
          <div className="flex flex-col md:flex-row gap-3">
            <div className="relative flex-1">
              <Search className="absolute left-3.5 top-3.5 h-4 w-4 text-slate-400" />
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                required
                placeholder="e.g., Find open IT infrastructure tenders in Uttar Pradesh with a budget above ₹10 lakh."
                className="w-full rounded-xl border border-slate-300 pl-10 pr-4 py-3 text-sm focus:border-blue-600 focus:outline-none"
              />
            </div>
            <button
              type="submit"
              disabled={launching}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-blue-600 px-6 py-3 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60 shrink-0"
            >
              {launching ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
              Run TinyFish Agent
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Target Portals:</span>
            {PORTAL_OPTIONS.map((p) => {
              const active = selectedPortals.includes(p.key);
              return (
                <button
                  type="button"
                  key={p.key}
                  onClick={() => togglePortal(p.key)}
                  className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
                    active
                      ? 'border-blue-600 bg-blue-50 text-blue-700'
                      : 'border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100'
                  }`}
                >
                  {p.label}
                </button>
              );
            })}
            <select
              value={browserProfile}
              onChange={(e) => setBrowserProfile(e.target.value as 'lite' | 'stealth')}
              className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs text-slate-700"
            >
              <option value="lite">Browser: Lite</option>
              <option value="stealth">Browser: Stealth</option>
            </select>
          </div>

          <div className="flex items-center gap-2">
            <Globe className="h-4 w-4 text-slate-400 shrink-0" />
            <input
              value={customUrl}
              onChange={(e) => setCustomUrl(e.target.value)}
              placeholder="Optional public PSU/government tender URL (e.g., https://etenders.gov.in/...)"
              className="w-full rounded-lg border border-slate-200 px-3 py-2 text-xs focus:border-blue-600 focus:outline-none"
            />
          </div>

          {launchError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {launchError}
            </div>
          )}
        </form>

        {/* Real-time TinyFish Agent Activity Panel */}
        <AgentActivityPanel runId={activeRunId} onComplete={() => loadTenders()} />

        {/* Searchable Results Dashboard */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-4 mb-5">
            <div>
              <h2 className="text-base font-semibold text-slate-900">
                Discovered Tenders ({tenders.length})
              </h2>
              <p className="text-xs text-slate-500">
                Deduplicated opportunities ranked by explainable Opportunity Score. Sample demo records are clearly badged.
              </p>
            </div>
            <div className="flex items-center gap-2">
              <div className="relative">
                <Filter className="absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-400" />
                <input
                  value={filterText}
                  onChange={(e) => {
                    setFilterText(e.target.value);
                    loadTenders(e.target.value);
                  }}
                  placeholder="Filter stored tenders..."
                  className="rounded-lg border border-slate-200 pl-8 pr-3 py-1.5 text-xs focus:border-blue-600 focus:outline-none"
                />
              </div>
            </div>
          </div>

          {loadingList ? (
            <div className="py-10 text-center text-sm text-slate-500">Loading tender records...</div>
          ) : tenders.length === 0 ? (
            <EmptyState
              icon={Search}
              title="No matching tenders found"
              description="Adjust your filter or launch a live TinyFish agent discovery run above."
            />
          ) : (
            <div className="space-y-3">
              {tenders.map((t) => (
                <div
                  key={t.tender_id}
                  className="rounded-xl border border-slate-200 p-4 hover:border-blue-300 transition-colors flex flex-col lg:flex-row lg:items-center justify-between gap-4"
                >
                  <div className="space-y-1.5 min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <Link
                        to={`/tenders/${t.tender_id}`}
                        className="text-sm font-semibold text-slate-900 hover:text-blue-600"
                      >
                        {t.title}
                      </Link>
                      {t.is_simulated ? (
                        <StatusBadge label="simulated" />
                      ) : (
                        <StatusBadge label="live" />
                      )}
                      {t.score && <StatusBadge label={t.score.risk_level} />}
                    </div>
                    <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-600">
                      <span><strong>Authority:</strong> {t.authority}</span>
                      <span><strong>Location:</strong> {t.location}</span>
                      <span><strong>Value:</strong> {t.estimated_value}</span>
                      <span><strong>Deadline:</strong> {t.deadline}</span>
                      <span className="font-mono text-slate-500">Ref: {t.reference_number}</span>
                    </div>
                    {t.eligibility?.length > 0 && (
                      <p className="text-xs text-slate-500 truncate">
                        <strong>Eligibility:</strong> {t.eligibility.slice(0, 2).join(' • ')}
                      </p>
                    )}
                  </div>

                  <div className="flex items-center gap-3 shrink-0">
                    {t.score && <ScoreGauge score={t.score.overall_score} size="md" />}
                    <button
                      onClick={() => handleToggleSave(t.tender_id)}
                      className={`rounded-lg border p-2 transition-colors ${
                        t.is_saved
                          ? 'border-blue-600 bg-blue-50 text-blue-600'
                          : 'border-slate-200 text-slate-500 hover:bg-slate-100'
                      }`}
                      title={t.is_saved ? 'Saved for Monitoring' : 'Save & Monitor'}
                    >
                      <Bookmark className="h-4 w-4" fill={t.is_saved ? 'currentColor' : 'none'} />
                    </button>
                    <a
                      href={t.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="rounded-lg border border-slate-200 p-2 text-slate-500 hover:bg-slate-100"
                      title="Open Source URL"
                    >
                      <ExternalLink className="h-4 w-4" />
                    </a>
                    <Link
                      to={`/tenders/${t.tender_id}`}
                      className="rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800"
                    >
                      Inspect
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
};
