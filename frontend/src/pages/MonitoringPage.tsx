import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bell, Check, RefreshCw } from 'lucide-react';
import { AppShell } from '../components/layout/AppShell';
import { EmptyState } from '../components/common/EmptyState';
import { StatusBadge } from '../components/common/StatusBadge';
import { api } from '../lib/api';
import type { MonitoringAlert, TenderRecord } from '../types';

export const MonitoringPage: React.FC = () => {
  const [alerts, setAlerts] = useState<MonitoringAlert[]>([]);
  const [savedTenders, setSavedTenders] = useState<TenderRecord[]>([]);
  const [checkingId, setCheckingId] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const load = () => {
    api.getMonitoringAlerts().then((r) => {
      setAlerts(r.alerts);
      setSavedTenders(r.saved_tenders);
    });
  };

  useEffect(() => {
    load();
  }, []);

  const handleRecheck = async (tenderId: string) => {
    setCheckingId(tenderId);
    setStatusMsg(null);
    try {
      const res = await api.recheckTender(tenderId);
      setStatusMsg(`TinyFish portal check completed (${res.run_id}).`);
      load();
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : 'Portal recheck encountered an error.');
    } finally {
      setCheckingId(null);
    }
  };

  return (
    <AppShell
      title="Deadline & Risk Monitoring"
      subtitle="Track saved tenders, submission countdowns, missing document reminders, and portal changes"
    >
      <div className="space-y-6">
        {statusMsg && (
          <div className="rounded-xl border border-blue-200 bg-blue-50 px-4 py-2.5 text-xs text-blue-900">
            {statusMsg}
          </div>
        )}

        {/* Active Alerts */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <h2 className="text-sm font-semibold text-slate-900 mb-4">Active Alerts ({alerts.length})</h2>
          {alerts.length === 0 ? (
            <EmptyState
              icon={Bell}
              title="No Active Alerts"
              description="Save tenders from Tender Discovery to monitor deadlines, missing documents, and high-risk terms."
            />
          ) : (
            <div className="space-y-3">
              {alerts.map((a) => (
                <div
                  key={a.alert_id}
                  className={`rounded-xl border p-4 flex flex-wrap items-center justify-between gap-4 ${
                    a.acknowledged ? 'border-slate-200 bg-slate-50 opacity-70' : 'border-amber-200 bg-amber-50/30'
                  }`}
                >
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <StatusBadge label={a.severity === 'critical' ? 'Critical' : a.severity === 'high' ? 'High' : 'Medium'} />
                      <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                        {a.alert_type.replace('_', ' ')}
                      </span>
                      <Link to={`/tenders/${a.tender_id}`} className="text-sm font-semibold text-slate-900 hover:text-blue-600">
                        {a.tender_title}
                      </Link>
                    </div>
                    <p className="text-xs text-slate-600">{a.message}</p>
                  </div>

                  {!a.acknowledged && (
                    <button
                      onClick={async () => {
                        await api.acknowledgeAlert(a.alert_id);
                        load();
                      }}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                    >
                      <Check className="h-3.5 w-3.5" /> Acknowledge
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Monitored Tenders */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <h2 className="text-sm font-semibold text-slate-900 mb-4">Monitored Saved Tenders ({savedTenders.length})</h2>
          <div className="divide-y divide-slate-100">
            {savedTenders.map((t) => (
              <div key={t.tender_id} className="py-3.5 flex flex-wrap items-center justify-between gap-4">
                <div>
                  <Link to={`/tenders/${t.tender_id}`} className="text-sm font-semibold text-slate-900 hover:text-blue-600">
                    {t.title}
                  </Link>
                  <div className="text-xs text-slate-500 mt-0.5">
                    Deadline: <span className="font-mono">{t.deadline}</span> • Last checked:{' '}
                    {new Date(t.last_checked).toLocaleString()}
                  </div>
                </div>
                <button
                  onClick={() => handleRecheck(t.tender_id)}
                  disabled={checkingId === t.tender_id}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-blue-200 bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-700 hover:bg-blue-100 disabled:opacity-60"
                >
                  <RefreshCw className={`h-3.5 w-3.5 ${checkingId === t.tender_id ? 'animate-spin' : ''}`} />
                  Re-check via TinyFish
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>
    </AppShell>
  );
};
