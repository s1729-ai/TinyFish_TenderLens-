import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowUpRight,
  Bot,
  Building2,
  Clock,
  FileText,
  Radar,
  Search,
  ShieldAlert,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AppShell } from '../components/layout/AppShell';
import { LoadingSkeleton } from '../components/common/LoadingSkeleton';
import { StatusBadge } from '../components/common/StatusBadge';
import { api } from '../lib/api';
import type { DashboardSummary } from '../types';

const CHART_COLORS = ['#2563EB', '#0EA5E9', '#10B981', '#F59E0B', '#EF4444'];

export const DashboardPage: React.FC = () => {
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .dashboardSummary()
      .then(setData)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <AppShell
      title="Procurement Intelligence Dashboard"
      subtitle="Live overview of discovered tenders, vendor verification, compliance risks, and TinyFish agent runs"
      actions={
        <Link
          to="/discover"
          className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500"
        >
          <Search className="h-4 w-4" /> Discover Tenders
        </Link>
      }
    >
      {loading ? (
        <LoadingSkeleton rows={5} />
      ) : error || !data ? (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
          Failed to load dashboard: {error}
        </div>
      ) : (
        <div className="space-y-6">
          {/* KPI Cards */}
          <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
            {[
              { label: 'Total Tenders', value: data.kpis.total_tenders, icon: FileText, tone: 'text-blue-600 bg-blue-50' },
              { label: 'Active Opportunities', value: data.kpis.active_opportunities, icon: Radar, tone: 'text-emerald-600 bg-emerald-50' },
              { label: 'Expiring Soon', value: data.kpis.expiring_soon, icon: Clock, tone: 'text-amber-600 bg-amber-50' },
              { label: 'Vendors Analyzed', value: data.kpis.vendors_analyzed, icon: Building2, tone: 'text-indigo-600 bg-indigo-50' },
              { label: 'Compliance Risks', value: data.kpis.compliance_risks, icon: ShieldAlert, tone: 'text-rose-600 bg-rose-50' },
              { label: 'Agent Runs', value: data.kpis.agent_runs, icon: Bot, tone: 'text-slate-700 bg-slate-100' },
            ].map((k) => {
              const Icon = k.icon;
              return (
                <div
                  key={k.label}
                  className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs flex flex-col justify-between"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-slate-500">{k.label}</span>
                    <span className={`rounded-lg p-1.5 ${k.tone}`}>
                      <Icon className="h-4 w-4" />
                    </span>
                  </div>
                  <div className="mt-3 text-2xl font-bold text-slate-900 tabular-nums">{k.value}</div>
                </div>
              );
            })}
          </div>

          {/* Charts Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Opportunity Trends */}
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <h3 className="text-sm font-semibold text-slate-900 mb-4">Opportunity & Eligibility Scores</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.charts.opportunity_trends}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="opportunity_score" name="Opportunity" fill="#2563EB" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="eligibility_score" name="Eligibility" fill="#0EA5E9" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Tenders by Category */}
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <h3 className="text-sm font-semibold text-slate-900 mb-4">Tenders by Category</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={data.charts.tenders_by_category}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      outerRadius={85}
                      label
                    >
                      {data.charts.tenders_by_category.map((_, idx) => (
                        <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Tenders by State */}
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <h3 className="text-sm font-semibold text-slate-900 mb-4">Tenders by State</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.charts.tenders_by_state} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
                    <YAxis dataKey="name" type="category" width={120} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="value" name="Tenders" fill="#1E293B" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Compliance Distribution */}
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <h3 className="text-sm font-semibold text-slate-900 mb-4">Compliance Distribution</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.charts.compliance_distribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="value" name="Requirements">
                      {data.charts.compliance_distribution.map((entry, idx) => {
                        const colorMap: Record<string, string> = {
                          Compliant: '#10B981',
                          'Needs Review': '#F59E0B',
                          'Missing Evidence': '#64748B',
                          'Non-Compliant': '#EF4444',
                        };
                        return <Cell key={idx} fill={colorMap[entry.name] || '#2563EB'} />;
                      })}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Recent TinyFish Agent Activities */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-sm font-semibold text-slate-900">Recent TinyFish Agent Runs</h3>
                <p className="text-xs text-slate-500">Real execution logs stored in MongoDB / persistent store</p>
              </div>
              <Link to="/discover" className="text-xs font-semibold text-blue-600 hover:underline inline-flex items-center gap-1">
                New Agent Run <ArrowUpRight className="h-3.5 w-3.5" />
              </Link>
            </div>

            {data.recent_agent_activities.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-200 p-6 text-center text-sm text-slate-500">
                No TinyFish agent runs executed yet. Launch a discovery or vendor intelligence run to see live browser execution logs.
              </div>
            ) : (
              <div className="divide-y divide-slate-100">
                {data.recent_agent_activities.map((run) => (
                  <div key={run.run_id} className="py-3 flex flex-wrap items-center justify-between gap-3">
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-medium text-slate-900 truncate">{run.task}</span>
                        <StatusBadge label={run.status} />
                      </div>
                      <div className="mt-0.5 text-xs text-slate-500 font-mono truncate">{run.website}</div>
                    </div>
                    <div className="text-xs text-slate-500 tabular-nums">
                      {run.num_of_steps} step(s) • {new Date(run.started_at).toLocaleString()}
                    </div>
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
