import React, { useEffect, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  ExternalLink,
  Globe,
  Loader2,
  MonitorPlay,
  StopCircle,
  Terminal,
} from 'lucide-react';
import { api } from '../../lib/api';
import type { AgentActionLog, AgentRunRecord } from '../../types';
import { StatusBadge } from '../common/StatusBadge';

interface AgentActivityPanelProps {
  runId: string | null;
  onComplete?: (run: AgentRunRecord) => void;
}

export const AgentActivityPanel: React.FC<AgentActivityPanelProps> = ({ runId, onComplete }) => {
  const [run, setRun] = useState<AgentRunRecord | null>(null);
  const [logs, setLogs] = useState<AgentActionLog[]>([]);
  const [currentAction, setCurrentAction] = useState<string>('Waiting to start...');
  const [currentWebsite, setCurrentWebsite] = useState<string>('');
  const [progress, setProgress] = useState<number>(0);
  const [status, setStatus] = useState<string>('PENDING');
  const [streamingUrl, setStreamingUrl] = useState<string | null>(null);
  const [showEmbed, setShowEmbed] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!runId) return;
    let active = true;

    // Fetch initial snapshot
    api
      .getAgentRun(runId)
      .then(({ run: initial }) => {
        if (!active) return;
        setRun(initial);
        setLogs(initial.actions || []);
        setStatus(initial.status);
        setProgress(initial.progress_percent || 0);
        setCurrentWebsite(initial.website || '');
        setStreamingUrl(initial.streaming_url || null);
        setErrorMsg(initial.error || null);
        if (initial.actions?.length) {
          const last = initial.actions[initial.actions.length - 1];
          setCurrentAction(`${last.action}: ${last.detail}`);
        }
      })
      .catch(() => {});

    const es = new EventSource(`/api/agents/${runId}/stream`);
    es.onmessage = (msg) => {
      if (!active) return;
      try {
        const ev = JSON.parse(msg.data);
        if (ev.status) setStatus(ev.status);
        if (typeof ev.progress_percent === 'number') setProgress(ev.progress_percent);
        if (ev.website) setCurrentWebsite(ev.website);
        if (ev.streaming_url) setStreamingUrl(ev.streaming_url);

        if (ev.action || ev.detail) {
          setCurrentAction(`${ev.action || 'Action'}: ${ev.detail || ''}`);
          setLogs((prev) => {
            const exists = prev.some(
              (l) => l.timestamp === ev.timestamp && l.detail === ev.detail && l.action === ev.action
            );
            if (exists) return prev;
            return [
              ...prev,
              {
                timestamp: ev.timestamp || new Date().toISOString(),
                action: ev.action || ev.type,
                detail: ev.detail || ev.message || '',
                website: ev.website,
                event_type: ev.type,
              },
            ];
          });
        }

        if (ev.type === 'RUN_FINISHED' || ev.type === 'RUN_FAILED') {
          if (ev.error) setErrorMsg(ev.error);
          es.close();
          api
            .getAgentRun(runId)
            .then(({ run: finalRun }) => {
              if (!active) return;
              setRun(finalRun);
              setLogs(finalRun.actions || []);
              setStatus(finalRun.status);
              setProgress(finalRun.progress_percent || (finalRun.status === 'COMPLETED' ? 100 : 0));
              setStreamingUrl(finalRun.streaming_url || null);
              setErrorMsg(finalRun.error || null);
              if (onComplete) onComplete(finalRun);
            })
            .catch(() => {});
        }
      } catch {
        // ignore malformed chunk
      }
    };

    es.onerror = () => {
      es.close();
    };

    return () => {
      active = false;
      es.close();
    };
  }, [runId]);

  if (!runId) return null;

  const isActive = status === 'PENDING' || status === 'RUNNING';

  return (
    <div className="rounded-2xl border border-slate-800 bg-[#0B132B] text-slate-100 shadow-lg overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 px-5 py-3.5">
        <div className="flex items-center gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600/20 text-blue-400">
            {isActive ? <Loader2 className="h-4 w-4 animate-spin" /> : <Terminal className="h-4 w-4" />}
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm font-semibold text-white">TinyFish Live Agent Execution</span>
              <StatusBadge label={status} />
            </div>
            <p className="text-xs text-slate-400 truncate max-w-xl">{run?.task || `Run ID: ${runId}`}</p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {streamingUrl && (
            <>
              <button
                onClick={() => setShowEmbed((s) => !s)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-blue-500/40 bg-blue-600/20 px-3 py-1.5 text-xs font-medium text-blue-200 hover:bg-blue-600/30"
              >
                <MonitorPlay className="h-3.5 w-3.5" />
                {showEmbed ? 'Hide Browser View' : 'Watch Live Browser'}
              </button>
              <a
                href={streamingUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1.5 text-xs text-slate-300 hover:bg-slate-800"
              >
                Open Stream <ExternalLink className="h-3 w-3" />
              </a>
            </>
          )}
          {isActive && (
            <button
              onClick={() => api.cancelAgentRun(runId).catch(() => {})}
              className="inline-flex items-center gap-1 rounded-lg border border-rose-500/40 bg-rose-500/10 px-2.5 py-1.5 text-xs font-medium text-rose-300 hover:bg-rose-500/20"
            >
              <StopCircle className="h-3.5 w-3.5" /> Cancel
            </button>
          )}
        </div>
      </div>

      {/* Live Status Strip */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3 border-b border-slate-800/80 bg-slate-900/50 px-5 py-3 text-xs">
        <div className="flex items-center gap-2 min-w-0">
          <Globe className="h-3.5 w-3.5 shrink-0 text-blue-400" />
          <span className="text-slate-400 shrink-0">Website:</span>
          <span className="truncate font-mono text-slate-200">{currentWebsite || 'Initializing'}</span>
        </div>
        <div className="flex items-center gap-2 min-w-0">
          <Terminal className="h-3.5 w-3.5 shrink-0 text-emerald-400" />
          <span className="text-slate-400 shrink-0">Action:</span>
          <span className="truncate text-slate-200">{currentAction}</span>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-slate-400 shrink-0">Progress:</span>
          <div className="flex-1 h-2 rounded-full bg-slate-800 overflow-hidden">
            <div
              className="h-full bg-blue-500 transition-all duration-300"
              style={{ width: `${Math.min(100, Math.max(0, progress))}%` }}
            />
          </div>
          <span className="font-mono font-semibold text-blue-300 tabular-nums">{progress}%</span>
        </div>
      </div>

      {/* Optional Embedded Live TinyFish Browser Stream */}
      {showEmbed && streamingUrl && (
        <div className="border-b border-slate-800 bg-black p-3">
          <iframe
            src={streamingUrl}
            title="TinyFish Live Browser Stream"
            className="h-[380px] w-full rounded-lg border border-slate-700 bg-white"
          />
        </div>
      )}

      {/* Error Callout */}
      {errorMsg && (
        <div className="mx-5 mt-3 flex items-start gap-2 rounded-lg border border-rose-500/40 bg-rose-950/50 px-3.5 py-2.5 text-xs text-rose-200">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-400 mt-0.5" />
          <div>
            <div className="font-semibold">Agent Execution Error</div>
            <div className="mt-0.5 text-rose-300">{errorMsg}</div>
          </div>
        </div>
      )}

      {/* Step Logs */}
      <div className="max-h-56 overflow-y-auto px-5 py-3 space-y-2">
        {logs.map((log, i) => (
          <div key={i} className="flex items-start gap-2.5 text-xs">
            <CheckCircle2
              className={`h-3.5 w-3.5 mt-0.5 shrink-0 ${
                log.event_type === 'ERROR'
                  ? 'text-rose-400'
                  : log.event_type === 'WARNING'
                  ? 'text-amber-400'
                  : 'text-emerald-400'
              }`}
            />
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2">
                <span className="font-semibold text-slate-200">{log.action}</span>
                <span className="font-mono text-[10px] text-slate-500">
                  {new Date(log.timestamp).toLocaleTimeString()}
                </span>
              </div>
              <p className="text-slate-400 break-words">{log.detail}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
