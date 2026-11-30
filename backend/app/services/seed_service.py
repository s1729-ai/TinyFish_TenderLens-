"""Transparent sample/demo dataset & sample PDF generator for initial onboarding."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.config import get_settings
from app.database import get_db
from app.models.schemas import (
    RequirementReference,
    TenderRecord,
    VendorEvidenceItem,
    VendorProfile,
    VerificationLevel,
    utc_now_iso,
)
from app.services.compliance_service import run_compliance_check
from app.services.monitoring_service import generate_monitoring_alerts
from app.services.scoring_service import compute_opportunity_score


def seed_demo_data_if_empty() -> None:
    """Populate clearly labeled simulated demo records ONLY if collections are empty."""
    db = get_db()
    if db.find_all("tenders"):
        return

    now = datetime.now(timezone.utc)
    d_5 = (now + timedelta(days=5)).strftime("%Y-%m-%d")
    d_12 = (now + timedelta(days=12)).strftime("%Y-%m-%d")
    d_21 = (now + timedelta(days=21)).strftime("%Y-%m-%d")

    sample_tenders = [
        TenderRecord(
            tender_id="tnd_demo_up_dc01",
            title="State Data Center Network & Hyperconverged IT Infrastructure Modernization — Lucknow",
            reference_number="UPLC/IT-INFRA/2026/048",
            authority="UP Electronics Corporation Ltd. (UPLC)",
            category="IT Infrastructure",
            location="Lucknow, Uttar Pradesh",
            state="Uttar Pradesh",
            estimated_value="₹4.50 Crore",
            estimated_value_inr=45_000_000.0,
            emd="₹9,00,000 (Bank Guarantee / e-BG)",
            deadline=d_12,
            deadline_iso=d_12,
            eligibility=[
                "Minimum 3 years experience in enterprise IT infrastructure or data center deployment",
                "Minimum average annual turnover of ₹15 Crore in last 3 financial years",
                "Valid ISO 9001:2015 and ISO/IEC 27001:2022 certifications",
                "Active GST registration and PAN in India",
            ],
            requirements=[
                RequirementReference(
                    requirement_id="REQ-1",
                    category="certification",
                    title="ISO 9001 & ISO 27001 Certification",
                    description="Bidder must hold valid ISO 9001:2015 and ISO 27001:2022 certificates.",
                    is_critical=True,
                    disqualification_risk="Technical bid rejected if valid ISO certificates are absent.",
                    source_page=4,
                    source_section="Section 3.2 Eligibility",
                    evidence_quote="The bidder shall possess valid ISO 9001 and ISO 27001 certifications as on bid date.",
                ),
                RequirementReference(
                    requirement_id="REQ-2",
                    category="experience",
                    title="3 years experience in IT infrastructure",
                    description="Minimum 3 years experience executing government/enterprise IT infrastructure projects.",
                    is_critical=True,
                    disqualification_risk="Mandatory past performance threshold.",
                    source_page=5,
                    source_section="Section 3.4 Experience",
                    evidence_quote="Bidder must have at least 3 years of experience in IT infrastructure implementation.",
                ),
                RequirementReference(
                    requirement_id="REQ-3",
                    category="financial",
                    title="Minimum turnover ₹15 Crore",
                    description="Minimum average annual turnover of ₹15 Crore over the preceding 3 financial years.",
                    is_critical=True,
                    disqualification_risk="Financial disqualification if audited turnover < ₹15 Cr.",
                    source_page=6,
                    source_section="Section 3.5 Financial",
                    evidence_quote="Minimum average annual turnover of INR 15 Crore certified by CA.",
                ),
                RequirementReference(
                    requirement_id="REQ-4",
                    category="document",
                    title="GST registration & PAN copy",
                    description="Submit valid GST registration certificate and PAN copy.",
                    is_critical=True,
                    disqualification_risk="Mandatory statutory compliance document.",
                    source_page=7,
                    source_section="Section 4 Checklist",
                    evidence_quote="Self-attested copies of GST Registration and PAN card are mandatory.",
                ),
            ],
            source_portal="UP e-Procurement (Sample Demo Record)",
            source_url="https://etender.up.nic.in/nicgep/app",
            summary="Sample demo tender for UP state data center modernization. Run live TinyFish discovery to replace with fresh portal extractions.",
            is_saved=True,
            is_simulated=True,
        ),
        TenderRecord(
            tender_id="tnd_demo_up_sec02",
            title="Cybersecurity SOC & Zero-Trust Firewall Deployment for Smart City Kanpur",
            reference_number="KSCL/ICT/2026/119",
            authority="Kanpur Smart City Limited",
            category="Cybersecurity & Networking",
            location="Kanpur, Uttar Pradesh",
            state="Uttar Pradesh",
            estimated_value="₹1.85 Crore",
            estimated_value_inr=18_500_000.0,
            emd="₹3,70,000",
            deadline=d_5,
            deadline_iso=d_5,
            eligibility=[
                "CERT-In empaneled or ISO 27001 certified bidder",
                "Minimum 3 years experience in SOC / firewall operations",
                "Minimum turnover ₹6 Crore",
                "Valid GST registration and OEM Authorization (MAF)",
            ],
            requirements=[
                RequirementReference(
                    requirement_id="REQ-1",
                    category="certification",
                    title="ISO 27001 / CERT-In",
                    description="Valid ISO 27001 certification required.",
                    is_critical=True,
                    source_page=3,
                ),
                RequirementReference(
                    requirement_id="REQ-2",
                    category="financial",
                    title="Minimum turnover ₹6 Crore",
                    description="Minimum annual turnover of ₹6 Crore.",
                    is_critical=True,
                    source_page=4,
                ),
            ],
            source_portal="GeM Portal (Sample Demo Record)",
            source_url="https://bidplus.gem.gov.in/all-bids",
            summary="Sample demo tender for Smart City cybersecurity infrastructure in UP.",
            is_saved=True,
            is_simulated=True,
        ),
        TenderRecord(
            tender_id="tnd_demo_cppp_03",
            title="Enterprise Cloud Migration & Disaster Recovery Setup — Noida Authority",
            reference_number="NOIDA/SYS/2026/082",
            authority="New Okhla Industrial Development Authority",
            category="Cloud & Networking",
            location="Noida, Uttar Pradesh",
            state="Uttar Pradesh",
            estimated_value="₹78 Lakh",
            estimated_value_inr=7_800_000.0,
            emd="₹1,56,000",
            deadline=d_21,
            deadline_iso=d_21,
            eligibility=[
                "ISO 9001 and ISO 27001 certification",
                "Minimum 3 years experience in cloud hosting & DR",
                "Minimum turnover ₹3 Crore",
                "GST registration",
            ],
            requirements=[],
            source_portal="CPPP Portal (Sample Demo Record)",
            source_url="https://eprocure.gov.in/eprocure/app",
            summary="Sample demo tender for cloud DR infrastructure in Noida, UP.",
            is_saved=False,
            is_simulated=True,
        ),
    ]

    for t in sample_tenders:
        d = t.model_dump()
        d["score"] = compute_opportunity_score(d).model_dump()
        db.upsert_one("tenders", {"tender_id": d["tender_id"]}, d)

    sample_vendor = VendorProfile(
        vendor_id="vnd_demo_nexora",
        company_name="Nexora Cloud & Infra Pvt. Ltd.",
        website="https://example.com",
        profile_summary="Sample demo vendor profile specializing in enterprise networking, hyperconverged servers, and government cloud deployments in North India.",
        business_activities=[
            "Data Center & Hyperconverged Infrastructure Integration",
            "Campus SD-WAN & Cybersecurity Operations",
            "Managed Cloud & Disaster Recovery Services",
        ],
        certifications=[
            VendorEvidenceItem(
                claim="ISO 9001:2015 Quality Management",
                category="certification",
                verification_level=VerificationLevel.REPORTED,
                source_url="https://example.com/certifications",
                notes="Self-reported sample record; pending authoritative certificate verification.",
            ),
            VendorEvidenceItem(
                claim="ISO/IEC 27001:2022 Information Security",
                category="certification",
                verification_level=VerificationLevel.VERIFIED,
                source_url="https://www.iafcertsearch.org/",
                notes="Sample verified registry entry.",
            ),
        ],
        experience=[
            VendorEvidenceItem(
                claim="4 years executing UP State Secretariat LAN & Server Consolidation (2022–2026)",
                category="experience",
                verification_level=VerificationLevel.VERIFIED,
                source_url="https://eprocure.gov.in/",
            ),
        ],
        uploaded_documents=["GST_Registration_Certificate.pdf", "ISO_9001_Certificate_2025.pdf"],
        contact_info={"email": "bids@nexorainfra.example", "location": "Lucknow & Noida, UP"},
        annual_turnover_inr=120_000_000.0,  # ₹12 Crore
        years_in_operation=4,
        source_evidence=[
            VendorEvidenceItem(
                claim="Company profile & GST registration listed",
                category="registration",
                verification_level=VerificationLevel.REPORTED,
                source_url="https://example.com",
            )
        ],
        is_simulated=True,
        last_researched=utc_now_iso(),
    ).model_dump()
    db.upsert_one("vendors", {"vendor_id": sample_vendor["vendor_id"]}, sample_vendor)

    run_compliance_check(
        db.find_one("tenders", {"tender_id": "tnd_demo_up_dc01"}) or sample_tenders[0].model_dump(),
        sample_vendor,
    )
    generate_monitoring_alerts()


def generate_sample_tender_pdf() -> Path:
    """Create a realistic multi-page sample RFP PDF using PyMuPDF for immediate live demo testing."""
    import fitz

    out_dir = get_settings().resolved_upload_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = out_dir / "Sample_UP_IT_Infrastructure_RFP_2026.pdf"
    if pdf_path.exists():
        return pdf_path

    doc = fitz.open()
    pages_content = [
        (
            "NOTICE INVITING TENDER (NIT) / REQUEST FOR PROPOSAL\n"
            "Tender Title: Supply, Installation & Maintenance of Enterprise IT Infrastructure & Campus Network in Uttar Pradesh\n"
            "Tender Reference No: UPLC/RFP/IT-INFRA/2026-091\n"
            "Issuing Authority: Uttar Pradesh Electronics Corporation Ltd. (UPLC), Lucknow\n"
            "Estimated Value: Rs. 2.40 Crore (INR 2,40,00,000)\n"
            "EMD: Rs. 4,80,000 via e-BG / Online Portal\n"
            "Submission Deadline: 2026-12-18\n\n"
            "1. Scope of Work\n"
            "The selected System Integrator shall supply, configure, and maintain rack servers, L3 core switches, "
            "next-generation firewalls, and hyperconverged storage across 6 district headquarters in Uttar Pradesh."
        ),
        (
            "2. Technical & Experience Eligibility Criteria\n"
            "2.1 Mandatory Experience: Bidder must have a minimum 3 years experience in enterprise IT infrastructure or data center deployment.\n"
            "2.2 Similar Work: At least 2 completed government/PSU IT infrastructure projects of value >= Rs. 80 Lakh each.\n"
            "2.3 Technical Specification: Core switches must support redundant power supplies and minimum 99.95% SLA uptime.\n"
            "2.4 OEM Authorization: Mandatory Manufacturer Authorization Form (MAF) from OEM for servers and firewalls; failure to submit MAF shall result in disqualification."
        ),
        (
            "3. Financial Eligibility & Mandatory Certifications\n"
            "3.1 Minimum Turnover: Bidder must have a minimum average annual turnover of Rs. 10 Crore during the last 3 financial years.\n"
            "3.2 Mandatory ISO 9001: Valid ISO 9001:2015 certification is mandatory.\n"
            "3.3 Mandatory ISO 27001: Valid ISO/IEC 27001:2022 Information Security certification is mandatory.\n"
            "3.4 Statutory Documents: Valid GST Registration certificate, PAN Card, Audited Balance Sheets (3 years), and Non-Blacklisting Affidavit must be uploaded.\n"
            "3.5 Liquidated Damages: Delay in delivery beyond 8 weeks attracts penalty of 0.5% per week up to 10%."
        ),
    ]
    for txt in pages_content:
        page = doc.new_page()
        page.insert_text((50, 60), txt, fontsize=11)
    doc.save(str(pdf_path))
    doc.close()
    return pdf_path
