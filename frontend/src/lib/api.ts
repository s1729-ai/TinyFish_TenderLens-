import type {
  AgentRunRecord,
  ComplianceReport,
  DashboardSummary,
  MonitoringAlert,
  TenderAnalysisSummary,
  TenderRecord,
  UserProfile,
  VendorProfile,
} from '../types';

const API_BASE = '/api';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const token = localStorage.getItem('tl_token');
  const headers: Record<string, string> = {
    ...(options?.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...((options?.headers as Record<string, string>) || {}),
  };

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      detail = errBody.detail || errBody.message || detail;
    } catch {
      // ignore json parse failure
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () =>
    request<{
      status: string;
      database_mode: string;
      database_error?: string | null;
      tinyfish_configured: boolean;
      gemini_configured: boolean;
    }>('/health'),

  login: (email: string, password: string) =>
    request<{ token: string; user: UserProfile }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),

  register: (name: string, email: string, password: string, organization: string) =>
    request<{ token: string; user: UserProfile }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ name, email, password, organization }),
    }),

  dashboardSummary: () => request<DashboardSummary>('/dashboard/summary'),

  listPortals: () =>
    request<{ portals: { key: string; name: string; url: string }[] }>('/tenders/portals'),

  discoverTenders: (payload: {
    query: string;
    portals: string[];
    custom_url?: string;
    browser_profile?: string;
    use_live_agent?: boolean;
  }) =>
    request<{ run_id: string; status: string; targets: { name: string; url: string }[]; query: string }>(
      '/tenders/discover',
      { method: 'POST', body: JSON.stringify(payload) }
    ),

  listTenders: (params?: { search?: string; state?: string; saved_only?: boolean }) => {
    const qs = new URLSearchParams();
    if (params?.search) qs.set('search', params.search);
    if (params?.state) qs.set('state', params.state);
    if (params?.saved_only) qs.set('saved_only', 'true');
    const q = qs.toString();
    return request<{ tenders: TenderRecord[]; total: number }>(`/tenders${q ? `?${q}` : ''}`);
  },

  getTender: (tenderId: string) => request<{ tender: TenderRecord }>(`/tenders/${tenderId}`),

  toggleSaveTender: (tenderId: string) =>
    request<{ tender_id: string; is_saved: boolean }>(`/tenders/${tenderId}/save`, { method: 'POST' }),

  scoreTender: (tenderId: string, vendorId?: string) =>
    request<{ tender_id: string; score: TenderRecord['score'] }>(
      `/tenders/${tenderId}/score${vendorId ? `?vendor_id=${vendorId}` : ''}`,
      { method: 'POST' }
    ),

  uploadPdf: (file: File, tenderId?: string) => {
    const fd = new FormData();
    fd.append('file', file);
    if (tenderId) fd.append('tender_id', tenderId);
    return request<{
      document_id: string;
      tender_id: string;
      analysis: TenderAnalysisSummary;
      tender: TenderRecord;
    }>('/analyzer/upload', { method: 'POST', body: fd });
  },

  analyzeSamplePdf: (tenderId?: string) =>
    request<{
      document_id: string;
      tender_id: string;
      analysis: TenderAnalysisSummary;
      tender: TenderRecord;
    }>(`/analyzer/analyze-sample${tenderId ? `?tender_id=${tenderId}` : ''}`, { method: 'POST' }),

  listDocuments: () => request<{ documents: Record<string, unknown>[] }>('/analyzer/documents'),

  researchVendor: (payload: {
    company_name: string;
    company_website?: string;
    annual_turnover_inr?: number;
    years_in_operation?: number;
    uploaded_documents?: string[];
    use_live_agent?: boolean;
  }) =>
    request<{ run_id: string; status: string; company_name: string; website: string }>(
      '/vendors/research',
      { method: 'POST', body: JSON.stringify(payload) }
    ),

  listVendors: () => request<{ vendors: VendorProfile[] }>('/vendors'),

  checkCompliance: (payload: {
    tender_id: string;
    vendor_id: string;
    additional_vendor_docs?: string[];
  }) => request<{ report: ComplianceReport }>('/compliance/check', { method: 'POST', body: JSON.stringify(payload) }),

  listComplianceReports: () => request<{ reports: ComplianceReport[] }>('/compliance/reports'),

  compareTenders: (tenderIds: string[], vendorId?: string) =>
    request<{
      compared_count: number;
      tenders: Array<{
        tender_id: string;
        title: string;
        reference_number: string;
        authority: string;
        location: string;
        state: string;
        estimated_value: string;
        deadline: string;
        emd: string;
        eligibility_criteria: string[];
        technical_requirements: string[];
        compliance_risks: string[];
        overall_score: number;
        eligibility_score: number;
        risk_level: string;
        source_url: string;
      }>;
      ai_report: {
        executive_summary: string;
        recommended_priority_tender_id: string;
        key_tradeoffs: string[];
        risk_highlights: string[];
      };
    }>('/comparison', { method: 'POST', body: JSON.stringify({ tender_ids: tenderIds, vendor_id: vendorId }) }),

  getMonitoringAlerts: () =>
    request<{ alerts: MonitoringAlert[]; saved_tenders: TenderRecord[] }>('/monitoring/alerts'),

  acknowledgeAlert: (alertId: string) =>
    request<{ alert: MonitoringAlert }>(`/monitoring/alerts/${alertId}/acknowledge`, { method: 'POST' }),

  recheckTender: (tenderId: string) =>
    request<{ run_id: string; result: Record<string, unknown>; last_checked: string }>(
      `/monitoring/recheck/${tenderId}`,
      { method: 'POST' }
    ),

  listAgentRuns: () => request<{ runs: AgentRunRecord[] }>('/agents'),
  getAgentRun: (runId: string) => request<{ run: AgentRunRecord }>(`/agents/${runId}`),
  cancelAgentRun: (runId: string) => request<{ run: AgentRunRecord }>(`/agents/${runId}/cancel`, { method: 'POST' }),

  getSettings: () =>
    request<{
      preferences: UserProfile['preferences'];
      integrations: {
        tinyfish_configured: boolean;
        tinyfish_base_url: string;
        gemini_configured: boolean;
        gemini_model: string;
        database_mode: string;
        database_error?: string | null;
      };
    }>('/settings'),

  updateSettings: (payload: Record<string, unknown>) =>
    request('/settings', { method: 'PUT', body: JSON.stringify(payload) }),
};
