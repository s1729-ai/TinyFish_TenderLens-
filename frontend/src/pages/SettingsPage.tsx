import React, { useEffect, useState } from 'react';
import { CheckCircle2, Database, KeyRound, Save } from 'lucide-react';
import { AppShell } from '../components/layout/AppShell';
import { api } from '../lib/api';

export const SettingsPage: React.FC = () => {
  const [states, setStates] = useState('Uttar Pradesh, Delhi, Maharashtra');
  const [categories, setCategories] = useState('IT Infrastructure, Cloud & Networking, Software');
  const [minBudget, setMinBudget] = useState('1000000');
  const [geminiKey, setGeminiKey] = useState('');
  const [mongoUri, setMongoUri] = useState('');
  const [integrations, setIntegrations] = useState<{
    tinyfish_configured: boolean;
    tinyfish_base_url: string;
    gemini_configured: boolean;
    gemini_model: string;
    database_mode: string;
    database_error?: string | null;
  } | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    api.getSettings().then((s) => {
      setStates((s.preferences.preferred_states || []).join(', '));
      setCategories((s.preferences.preferred_categories || []).join(', '));
      setMinBudget(String(s.preferences.min_budget_inr || 1000000));
      setIntegrations(s.integrations);
    });
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavedMsg(null);
    await api.updateSettings({
      preferred_states: states.split(',').map((s) => s.trim()).filter(Boolean),
      preferred_categories: categories.split(',').map((s) => s.trim()).filter(Boolean),
      min_budget_inr: Number(minBudget) || 1000000,
      ...(geminiKey.trim() ? { gemini_api_key: geminiKey.trim() } : {}),
      ...(mongoUri.trim() ? { mongodb_uri: mongoUri.trim() } : {}),
    });
    const refreshed = await api.getSettings();
    setIntegrations(refreshed.integrations);
    setGeminiKey('');
    setMongoUri('');
    setSavedMsg('Preferences and backend integration settings saved.');
  };

  return (
    <AppShell
      title="Workspace & Integration Settings"
      subtitle="Configure procurement scoring preferences and verify backend TinyFish, Gemini, and MongoDB Atlas status"
    >
      <div className="space-y-6 max-w-4xl">
        {integrations && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
              <div className="text-xs font-semibold text-slate-500">TinyFish Web Agent API</div>
              <div className="mt-2 flex items-center gap-2 text-sm font-bold text-slate-900">
                <CheckCircle2 className={`h-4 w-4 ${integrations.tinyfish_configured ? 'text-emerald-600' : 'text-rose-500'}`} />
                {integrations.tinyfish_configured ? 'Configured (Backend Only)' : 'Missing Key'}
              </div>
              <div className="mt-1 text-[11px] font-mono text-slate-400">{integrations.tinyfish_base_url}</div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
              <div className="text-xs font-semibold text-slate-500">Gemini AI Engine</div>
              <div className="mt-2 flex items-center gap-2 text-sm font-bold text-slate-900">
                <KeyRound className={`h-4 w-4 ${integrations.gemini_configured ? 'text-emerald-600' : 'text-amber-500'}`} />
                {integrations.gemini_configured ? `Active (${integrations.gemini_model})` : 'Deterministic Fallback'}
              </div>
              <div className="mt-1 text-[11px] text-slate-400">Set GEMINI_API_KEY in backend/.env or below</div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
              <div className="text-xs font-semibold text-slate-500">Storage Backend</div>
              <div className="mt-2 flex items-center gap-2 text-sm font-bold text-slate-900">
                <Database
                  className={`h-4 w-4 ${
                    integrations.database_mode === 'mongodb_atlas' ||
                    integrations.database_mode === 'temporary_storage'
                      ? 'text-emerald-600'
                      : 'text-amber-500'
                  }`}
                />
                {integrations.database_mode === 'mongodb_atlas'
                  ? 'MongoDB Atlas Connected'
                  : 'Temporary Local Storage'}
              </div>
              <div className="mt-1 text-[11px] text-slate-400 truncate">
                {integrations.database_error || 'Active JSON persistence in backend/data/local_db.json'}
              </div>
            </div>
          </div>
        )}

        <form onSubmit={handleSave} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
          <h3 className="text-sm font-semibold text-slate-900">Procurement Scoring Preferences</h3>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Preferred States</label>
            <input
              value={states}
              onChange={(e) => setStates(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Preferred Categories</label>
            <input
              value={categories}
              onChange={(e) => setCategories(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Minimum Budget Threshold (INR)</label>
            <input
              type="number"
              value={minBudget}
              onChange={(e) => setMinBudget(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <hr className="border-slate-200 my-2" />
          <h3 className="text-sm font-semibold text-slate-900">Optional Backend Runtime Keys (Stored Only on Server)</h3>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Gemini API Key (leave blank to keep current)</label>
            <input
              type="password"
              value={geminiKey}
              onChange={(e) => setGeminiKey(e.target.value)}
              placeholder="AIza..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">MongoDB Atlas URI (leave blank to keep current)</label>
            <input
              type="password"
              value={mongoUri}
              onChange={(e) => setMongoUri(e.target.value)}
              placeholder="mongodb+srv://..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          {savedMsg && (
            <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
              {savedMsg}
            </div>
          )}

          <button
            type="submit"
            className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-500"
          >
            <Save className="h-4 w-4" /> Save Settings
          </button>
        </form>
      </div>
    </AppShell>
  );
};
