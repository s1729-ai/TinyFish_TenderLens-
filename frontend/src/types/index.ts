export interface UserPreferences {
  preferred_states: string[];
  preferred_categories: string[];
  min_budget_inr?: number | null;
  max_budget_inr?: number | null;
}

export interface UserProfile {
  user_id: string;
  name: string;
  email: string;
  organization: string;
  role: string;
  preferences: UserPreferences;
}

export interface AgentActionLog {
  timestamp: string;
  action: string;
  detail: string;
  website?: string | null;
  event_type: string;
}

export interface AgentRunRecord {
  run_id: string;
  tinyfish_run_id?: string | null;
  task: string;
  task_type: string;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED';
  website: string;
  streaming_url?: string | null;
  video_url?: string | null;
  actions: AgentActionLog[];
  results?: Record<string, unknown> | null;
  error?: string | null;
  num_of_steps: number;
  progress_percent: number;
  is_simulated: boolean;
  started_at: string;
  finished_at?: string | null;
}

export interface RequirementReference {
  requirement_id: string;
  category: string;
  title: string;
  description: string;
  is_critical: boolean;
  disqualification_risk?: string | null;
  source_page?: number | null;
  source_section?: string | null;
  evidence_quote?: string | null;
}

export interface TenderAnalysisSummary {
  document_name: string;
  page_count: number;
  tender_title: string;
  reference_number?: string | null;
  issuing_authority?: string | null;
  estimated_value?: string | null;
  estimated_value_inr?: number | null;
  emd_requirement?: string | null;
  submission_deadline?: string | null;
  technical_eligibility: string[];
  financial_eligibility: string[];
  required_certifications: string[];
  experience_requirements: string[];
  required_documents: string[];
  important_terms: string[];
  critical_requirements: RequirementReference[];
  all_requirements: RequirementReference[];
  extraction_engine: string;
  analyzed_at: string;
}

export interface OpportunityScoreBreakdown {
  overall_score: number;
  eligibility_score: number;
  risk_level: 'Low' | 'Medium' | 'High' | 'Critical' | string;
  dimensions: Record<string, number>;
  reasons: string[];
  data_completeness: string;
}

export interface TenderRecord {
  tender_id: string;
  title: string;
  reference_number: string;
  authority: string;
  category: string;
  location: string;
  state: string;
  estimated_value: string;
  estimated_value_inr?: number | null;
  emd?: string | null;
  deadline: string;
  deadline_iso?: string | null;
  eligibility: string[];
  requirements: RequirementReference[];
  source_portal: string;
  source_url: string;
  summary?: string | null;
  analysis?: TenderAnalysisSummary | null;
  score?: OpportunityScoreBreakdown | null;
  is_saved: boolean;
  is_simulated: boolean;
  agent_run_id?: string | null;
  last_checked: string;
  created_at: string;
}

export interface VendorEvidenceItem {
  claim: string;
  category: string;
  verification_level: 'verified' | 'reported' | 'unverified';
  source_url?: string | null;
  source_title?: string | null;
  extracted_at: string;
  notes?: string | null;
}

export interface VendorProfile {
  vendor_id: string;
  company_name: string;
  website?: string | null;
  profile_summary: string;
  business_activities: string[];
  certifications: VendorEvidenceItem[];
  experience: VendorEvidenceItem[];
  uploaded_documents: string[];
  contact_info: Record<string, string>;
  annual_turnover_inr?: number | null;
  years_in_operation?: number | null;
  source_evidence: VendorEvidenceItem[];
  is_simulated: boolean;
  agent_run_id?: string | null;
  last_researched: string;
}

export interface ComplianceMatrixRow {
  requirement: string;
  category: string;
  is_critical: boolean;
  source_page?: number | null;
  vendor_evidence: string;
  verification_level: string;
  status: 'Compliant' | 'Non-Compliant' | 'Needs Review' | 'Missing Evidence';
  rationale: string;
}

export interface ComplianceReport {
  report_id: string;
  tender_id: string;
  tender_title: string;
  vendor_id: string;
  vendor_name: string;
  overall_compliance_pct: number;
  risk_score: number;
  risk_level: string;
  matrix: ComplianceMatrixRow[];
  critical_missing_documents: string[];
  disqualification_risks: string[];
  recommended_next_actions: string[];
  human_approval_required: boolean;
  created_at: string;
}

export interface MonitoringAlert {
  alert_id: string;
  tender_id: string;
  tender_title: string;
  alert_type: 'deadline' | 'change' | 'missing_doc' | 'high_risk';
  severity: 'low' | 'medium' | 'high' | 'critical';
  message: string;
  due_date?: string | null;
  acknowledged: boolean;
  created_at: string;
}

export interface DashboardSummary {
  kpis: {
    total_tenders: number;
    active_opportunities: number;
    expiring_soon: number;
    vendors_analyzed: number;
    compliance_risks: number;
    agent_runs: number;
  };
  charts: {
    tenders_by_category: { name: string; value: number }[];
    tenders_by_state: { name: string; value: number }[];
    opportunity_trends: { name: string; opportunity_score: number; eligibility_score: number }[];
    compliance_distribution: { name: string; value: number }[];
  };
  recent_agent_activities: AgentRunRecord[];
}
