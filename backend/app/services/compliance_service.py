"""Module D: Intelligent Compliance Checker comparing tender requirements against vendor evidence."""
from __future__ import annotations

import re
import uuid
from typing import Any, Dict, List, Optional

from app.database import get_db
from app.models.schemas import ComplianceMatrixRow, ComplianceReport, ComplianceStatus, utc_now_iso


def _extract_number_years(text: str) -> Optional[int]:
    m = re.search(r"(\d+)\s*\+?\s*(?:years?|yrs?)", text, re.IGNORECASE)
    return int(m.group(1)) if m else None


def _extract_turnover_inr(text: str) -> Optional[float]:
    m = re.search(r"(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)\s*(crores?|cr|lakhs?|lac)", text, re.IGNORECASE)
    if not m:
        return None
    val = float(m.group(1))
    unit = m.group(2).lower()
    return val * 10_000_000.0 if ("cr" in unit) else val * 100_000.0


def run_compliance_check(
    tender: Dict[str, Any],
    vendor: Dict[str, Any],
    additional_docs: Optional[List[str]] = None,
) -> ComplianceReport:
    db = get_db()
    reqs = tender.get("requirements") or []
    if not reqs:
        # Synthesize requirement dicts from eligibility list if PDF hasn't been analyzed yet
        reqs = [
            {
                "requirement_id": f"ELG-{idx}",
                "category": "eligibility",
                "title": str(item)[:80],
                "description": str(item),
                "is_critical": True,
                "source_page": None,
            }
            for idx, item in enumerate(tender.get("eligibility") or [], start=1)
        ]

    uploaded_docs = list(
        dict.fromkeys(
            [str(d) for d in (vendor.get("uploaded_documents") or [])]
            + [str(d) for d in (additional_docs or [])]
        )
    )
    uploaded_lower = [d.lower() for d in uploaded_docs]

    certs = vendor.get("certifications") or []
    exp_items = vendor.get("experience") or []
    vendor_years = vendor.get("years_in_operation")
    vendor_turnover = vendor.get("annual_turnover_inr")

    matrix: List[ComplianceMatrixRow] = []
    missing_docs: List[str] = []
    disqualification_risks: List[str] = []
    next_actions: List[str] = []

    for req in reqs:
        desc = str(req.get("description") or req.get("title") or "")
        title = str(req.get("title") or desc[:65])
        cat = str(req.get("category") or "technical")
        is_crit = bool(req.get("is_critical", False))
        src_page = req.get("source_page")
        lower_desc = desc.lower()

        status = ComplianceStatus.MISSING_EVIDENCE
        evidence_str = "No supporting evidence or document attached yet"
        ver_level = "unverified"
        rationale = "Evidence is missing; missing evidence is NOT treated as failure, but verification is required prior to bid submission."

        # 1. Experience / years check
        req_years = _extract_number_years(desc)
        if req_years is not None and ("year" in lower_desc or "experience" in lower_desc):
            if vendor_years is not None:
                if vendor_years >= req_years:
                    status = ComplianceStatus.COMPLIANT
                    evidence_str = f"Vendor profile & records show {vendor_years} years in operation (meets {req_years}+ years)"
                    ver_level = "verified" if exp_items else "reported"
                    rationale = f"Vendor's {vendor_years} years meets the {req_years}-year requirement."
                else:
                    status = ComplianceStatus.NON_COMPLIANT
                    evidence_str = f"Vendor has {vendor_years} years vs required {req_years} years"
                    ver_level = "reported"
                    rationale = f"Stated operating history ({vendor_years} yrs) is below minimum {req_years} yrs."
            elif exp_items:
                status = ComplianceStatus.NEEDS_REVIEW
                evidence_str = f"{len(exp_items)} project record(s) found; confirm total duration >= {req_years} years"
                ver_level = exp_items[0].get("verification_level", "reported")
                rationale = "Project records exist, but exact cumulative years require manual confirmation."

        # 2. Financial turnover check
        elif "turnover" in lower_desc or "net worth" in lower_desc:
            req_amt = _extract_turnover_inr(desc)
            if vendor_turnover is not None and req_amt is not None:
                if vendor_turnover >= req_amt:
                    status = ComplianceStatus.COMPLIANT
                    evidence_str = f"Annual turnover ₹{vendor_turnover/100000:.1f}L meets ₹{req_amt/100000:.1f}L requirement"
                    ver_level = "reported"
                    rationale = "Financial turnover satisfies threshold; attach CA-audited balance sheet."
                else:
                    status = ComplianceStatus.NON_COMPLIANT
                    evidence_str = f"Vendor turnover ₹{vendor_turnover/100000:.1f}L < required ₹{req_amt/100000:.1f}L"
                    ver_level = "reported"
                    rationale = "Vendor turnover is below the tender's minimum threshold."
            elif any("turnover" in d or "balance" in d or "financial" in d or "audit" in d for d in uploaded_lower):
                status = ComplianceStatus.NEEDS_REVIEW
                evidence_str = "Financial statement uploaded (match pending verification)"
                ver_level = "reported"
                rationale = "Financial document uploaded; verify exact audited figures against threshold."
            else:
                status = ComplianceStatus.MISSING_EVIDENCE
                evidence_str = "No audited turnover statement uploaded"
                missing_docs.append(f"Audited Financial / Turnover Statement ({title})")

        # 3. Certification / ISO / CMMI / GST / PAN / MSME checks
        else:
            tokens = [
                tok
                for tok in ("iso 9001", "iso 27001", "iso 20000", "cmmi", "soc 2", "gst", "pan", "msme", "udyam", "oem", "emd", "cert-in", "stqc")
                if tok in lower_desc
            ]
            matched_cert = next(
                (c for c in certs if any(tok in c.get("claim", "").lower() for tok in tokens) or (tokens == [] and any(w in c.get("claim", "").lower() for w in re.findall(r"[a-z0-9]{4,}", lower_desc)[:4]))),
                None,
            )
            matched_doc = next(
                (d for d in uploaded_docs if any(tok in d.lower() for tok in tokens) or any(w in d.lower() for w in re.findall(r"[a-z0-9]{4,}", lower_desc)[:4])),
                None,
            )

            if matched_cert:
                c_ver = str(matched_cert.get("verification_level", "reported"))
                if c_ver == "verified":
                    status = ComplianceStatus.COMPLIANT
                    evidence_str = f"Verified: {matched_cert.get('claim')} ({matched_cert.get('source_url') or 'Registry'})"
                    ver_level = "verified"
                    rationale = "Verified via authoritative public registry evidence."
                else:
                    status = ComplianceStatus.NEEDS_REVIEW
                    evidence_str = f"Publicly reported: {matched_cert.get('claim')} — match pending verification"
                    ver_level = c_ver
                    rationale = "Reported on vendor page or uploaded; verify certificate number & validity before bid."
            elif matched_doc:
                status = ComplianceStatus.NEEDS_REVIEW
                evidence_str = f"Document uploaded ({matched_doc}) — match pending verification"
                ver_level = "reported"
                rationale = "Supporting file uploaded; human reviewer must verify signature, dates, and scope."
            else:
                # Check general experience overlap
                if cat in ("technical", "experience") and exp_items:
                    exp_match = next(
                        (e for e in exp_items if any(w in e.get("claim", "").lower() for w in re.findall(r"[a-z0-9]{5,}", lower_desc)[:5])),
                        None,
                    )
                    if exp_match:
                        status = ComplianceStatus.NEEDS_REVIEW
                        evidence_str = f"Related project record: {exp_match.get('claim')[:100]}"
                        ver_level = str(exp_match.get("verification_level", "reported"))
                        rationale = "Relevant prior experience found; attach formal completion certificate."
                if status == ComplianceStatus.MISSING_EVIDENCE:
                    missing_docs.append(title)

        if is_crit and status in (ComplianceStatus.NON_COMPLIANT, ComplianceStatus.MISSING_EVIDENCE):
            disqualification_risks.append(f"[{status.value}] {title} — {rationale}")

        matrix.append(
            ComplianceMatrixRow(
                requirement=title,
                category=cat,
                is_critical=is_crit,
                source_page=src_page,
                vendor_evidence=evidence_str,
                verification_level=ver_level,
                status=status,
                rationale=rationale,
            )
        )

    total = max(len(matrix), 1)
    compliant_cnt = sum(1 for m in matrix if m.status == ComplianceStatus.COMPLIANT)
    review_cnt = sum(1 for m in matrix if m.status == ComplianceStatus.NEEDS_REVIEW)
    non_comp_cnt = sum(1 for m in matrix if m.status == ComplianceStatus.NON_COMPLIANT)
    missing_cnt = sum(1 for m in matrix if m.status == ComplianceStatus.MISSING_EVIDENCE)

    # Needs Review counts partially (0.5) so missing evidence isn't conflated with failure
    compliance_pct = round(((compliant_cnt + 0.5 * review_cnt) / total) * 100.0, 1)
    risk_score = min(100, int((non_comp_cnt * 28) + (missing_cnt * 12) + (review_cnt * 5)))
    if non_comp_cnt > 0 or risk_score >= 70:
        risk_level = "High" if risk_score < 85 else "Critical"
    elif missing_cnt >= 3 or risk_score >= 40:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    if missing_docs:
        next_actions.append(f"Collect & upload {len(missing_docs)} missing supporting document(s): {', '.join(missing_docs[:4])}.")
    if review_cnt:
        next_actions.append(f"Verify {review_cnt} 'Needs Review' item(s) with authoritative certificates/work orders before bid submission.")
    if non_comp_cnt:
        next_actions.append("Assess consortium/JV eligibility or seek pre-bid clarification for non-compliant criteria.")
    next_actions.append("Obtain final human procurement & legal sign-off prior to portal submission.")

    report = ComplianceReport(
        report_id=f"cmp_{uuid.uuid4().hex[:10]}",
        tender_id=tender["tender_id"],
        tender_title=tender.get("title", "Untitled Tender"),
        vendor_id=vendor["vendor_id"],
        vendor_name=vendor.get("company_name", "Vendor"),
        overall_compliance_pct=compliance_pct,
        risk_score=risk_score,
        risk_level=risk_level,
        matrix=matrix,
        critical_missing_documents=list(dict.fromkeys(missing_docs)),
        disqualification_risks=disqualification_risks,
        recommended_next_actions=next_actions,
        human_approval_required=True,
        created_at=utc_now_iso(),
    )
    report_dict = report.model_dump()
    db.upsert_one("compliance_reports", {"report_id": report.report_id}, report_dict)
    return report
