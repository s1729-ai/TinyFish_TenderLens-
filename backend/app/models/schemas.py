"""Pydantic schemas for TenderLens API requests, responses, and MongoDB documents."""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Auth & Users
# ---------------------------------------------------------------------------
class UserPreferences(BaseModel):
    preferred_states: List[str] = Field(default_factory=lambda: ["Uttar Pradesh", "Delhi", "Maharashtra"])
    preferred_categories: List[str] = Field(default_factory=lambda: ["IT Infrastructure", "Cloud & Networking", "Software"])
    min_budget_inr: Optional[float] = 1_000_000.0
    max_budget_inr: Optional[float] = 100_000_000.0
    default_vendor_id: Optional[str] = None


class UserProfile(BaseModel):
    user_id: str
    name: str
    email: str
    organization: str
    role: str = "Procurement Analyst"
    preferences: UserPreferences = Field(default_factory=UserPreferences)
    created_at: str = Field(default_factory=utc_now_iso)


class LoginRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str
    organization: str


# ---------------------------------------------------------------------------
# TinyFish Agent Runs
# ---------------------------------------------------------------------------
class AgentActionLog(BaseModel):
    timestamp: str = Field(default_factory=utc_now_iso)
    action: str
    detail: str
    website: Optional[str] = None
    event_type: str = "PROGRESS"


class AgentRunRecord(BaseModel):
    run_id: str
    tinyfish_run_id: Optional[str] = None
    task: str
    task_type: str = "discovery"  # discovery | vendor | monitoring
    status: str = "PENDING"  # PENDING | RUNNING | COMPLETED | FAILED | CANCELLED
    website: str
    streaming_url: Optional[str] = None
    video_url: Optional[str] = None
    actions: List[AgentActionLog] = Field(default_factory=list)
    results: Optional[Any] = None
    error: Optional[str] = None
    num_of_steps: int = 0
    progress_percent: int = 0
    is_simulated: bool = False
    started_at: str = Field(default_factory=utc_now_iso)
    finished_at: Optional[str] = None


# ---------------------------------------------------------------------------
# Module A & B: Tenders & Document Analysis
# ---------------------------------------------------------------------------
class RequirementReference(BaseModel):
    requirement_id: str
    category: str  # technical | financial | certification | experience | document | terms
    title: str
    description: str
    is_critical: bool = False
    disqualification_risk: Optional[str] = None
    source_page: Optional[int] = None
    source_section: Optional[str] = None
    evidence_quote: Optional[str] = None


class TenderAnalysisSummary(BaseModel):
    document_name: str
    page_count: int = 0
    tender_title: str
    reference_number: Optional[str] = None
    issuing_authority: Optional[str] = None
    estimated_value: Optional[str] = None
    estimated_value_inr: Optional[float] = None
    emd_requirement: Optional[str] = None
    submission_deadline: Optional[str] = None
    technical_eligibility: List[str] = Field(default_factory=list)
    financial_eligibility: List[str] = Field(default_factory=list)
    required_certifications: List[str] = Field(default_factory=list)
    experience_requirements: List[str] = Field(default_factory=list)
    required_documents: List[str] = Field(default_factory=list)
    important_terms: List[str] = Field(default_factory=list)
    critical_requirements: List[RequirementReference] = Field(default_factory=list)
    all_requirements: List[RequirementReference] = Field(default_factory=list)
    extraction_engine: str = "gemini"  # gemini | deterministic
    analyzed_at: str = Field(default_factory=utc_now_iso)


class OpportunityScoreBreakdown(BaseModel):
    overall_score: int = Field(ge=0, le=100)
    eligibility_score: int = Field(ge=0, le=100)
    risk_level: str  # Low | Medium | High | Critical
    dimensions: Dict[str, int] = Field(default_factory=dict)
    reasons: List[str] = Field(default_factory=list)
    data_completeness: str = "partial"


class TenderRecord(BaseModel):
    tender_id: str
    title: str
    reference_number: str = "N/A"
    authority: str
    category: str = "IT Infrastructure"
    location: str
    state: str = "Uttar Pradesh"
    estimated_value: str = "Not Disclosed"
    estimated_value_inr: Optional[float] = None
    emd: Optional[str] = None
    deadline: str = "TBD"
    deadline_iso: Optional[str] = None
    eligibility: List[str] = Field(default_factory=list)
    requirements: List[RequirementReference] = Field(default_factory=list)
    source_portal: str = "Public Portal"
    source_url: str
    summary: Optional[str] = None
    analysis: Optional[TenderAnalysisSummary] = None
    score: Optional[OpportunityScoreBreakdown] = None
    is_saved: bool = False
    is_simulated: bool = False
    agent_run_id: Optional[str] = None
    last_checked: str = Field(default_factory=utc_now_iso)
    created_at: str = Field(default_factory=utc_now_iso)


class TenderDiscoveryRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=500)
    portals: List[str] = Field(default_factory=lambda: ["cppp", "gem", "up_etender"])
    custom_url: Optional[str] = None
    browser_profile: str = "lite"
    use_live_agent: bool = True


# ---------------------------------------------------------------------------
# Module C: Vendor Intelligence
# ---------------------------------------------------------------------------
class VerificationLevel(str, Enum):
    VERIFIED = "verified"
    REPORTED = "reported"
    UNVERIFIED = "unverified"


class VendorEvidenceItem(BaseModel):
    claim: str
    category: str  # certification | experience | registration | profile | financial
    verification_level: VerificationLevel = VerificationLevel.REPORTED
    source_url: Optional[str] = None
    source_title: Optional[str] = None
    extracted_at: str = Field(default_factory=utc_now_iso)
    notes: Optional[str] = None


class VendorProfile(BaseModel):
    vendor_id: str
    company_name: str
    website: Optional[str] = None
    profile_summary: str
    business_activities: List[str] = Field(default_factory=list)
    certifications: List[VendorEvidenceItem] = Field(default_factory=list)
    experience: List[VendorEvidenceItem] = Field(default_factory=list)
    uploaded_documents: List[str] = Field(default_factory=list)
    contact_info: Dict[str, Any] = Field(default_factory=dict)
    annual_turnover_inr: Optional[float] = None
    years_in_operation: Optional[int] = None
    source_evidence: List[VendorEvidenceItem] = Field(default_factory=list)
    is_simulated: bool = False
    agent_run_id: Optional[str] = None
    last_researched: str = Field(default_factory=utc_now_iso)


class VendorResearchRequest(BaseModel):
    company_name: str = Field(..., min_length=2, max_length=200)
    company_website: Optional[str] = None
    additional_urls: List[str] = Field(default_factory=list)
    annual_turnover_inr: Optional[float] = None
    years_in_operation: Optional[int] = None
    uploaded_documents: List[str] = Field(default_factory=list)
    use_live_agent: bool = True


# ---------------------------------------------------------------------------
# Module D: Compliance Checker
# ---------------------------------------------------------------------------
class ComplianceStatus(str, Enum):
    COMPLIANT = "Compliant"
    NON_COMPLIANT = "Non-Compliant"
    NEEDS_REVIEW = "Needs Review"
    MISSING_EVIDENCE = "Missing Evidence"


class ComplianceMatrixRow(BaseModel):
    requirement: str
    category: str
    is_critical: bool = False
    source_page: Optional[int] = None
    vendor_evidence: str
    verification_level: str = "unverified"
    status: ComplianceStatus
    rationale: str


class ComplianceReport(BaseModel):
    report_id: str
    tender_id: str
    tender_title: str
    vendor_id: str
    vendor_name: str
    overall_compliance_pct: float
    risk_score: int = Field(ge=0, le=100)
    risk_level: str
    matrix: List[ComplianceMatrixRow] = Field(default_factory=list)
    critical_missing_documents: List[str] = Field(default_factory=list)
    disqualification_risks: List[str] = Field(default_factory=list)
    recommended_next_actions: List[str] = Field(default_factory=list)
    human_approval_required: bool = True
    created_at: str = Field(default_factory=utc_now_iso)


class ComplianceCheckRequest(BaseModel):
    tender_id: str
    vendor_id: str
    additional_vendor_docs: List[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Module F & G: Comparison & Monitoring
# ---------------------------------------------------------------------------
class TenderCompareRequest(BaseModel):
    tender_ids: List[str] = Field(..., min_length=2, max_length=6)
    vendor_id: Optional[str] = None


class MonitoringAlert(BaseModel):
    alert_id: str
    tender_id: str
    tender_title: str
    alert_type: str  # deadline | change | missing_doc | high_risk
    severity: str  # low | medium | high | critical
    message: str
    due_date: Optional[str] = None
    acknowledged: bool = False
    created_at: str = Field(default_factory=utc_now_iso)


class SettingsUpdateRequest(BaseModel):
    preferred_states: Optional[List[str]] = None
    preferred_categories: Optional[List[str]] = None
    min_budget_inr: Optional[float] = None
    max_budget_inr: Optional[float] = None
    mongodb_uri: Optional[str] = None
    gemini_api_key: Optional[str] = None
