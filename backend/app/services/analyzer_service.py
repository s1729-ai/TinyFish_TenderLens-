"""Module B: AI Tender Document Analyzer service."""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any, Dict, Optional

from app.database import get_db
from app.models.schemas import RequirementReference, TenderAnalysisSummary, TenderRecord, utc_now_iso
from app.services.gemini_service import get_gemini_service
from app.services.pdf_service import extract_pdf_pages
from app.services.scoring_service import compute_opportunity_score


def analyze_uploaded_pdf(
    file_path: Path,
    original_filename: str,
    tender_id: Optional[str] = None,
) -> Dict[str, Any]:
    pages = extract_pdf_pages(file_path)
    if not pages or not any(txt for _, txt in pages):
        raise ValueError("No readable text found in PDF. Scanned image-only PDFs require OCR before extraction.")

    gemini = get_gemini_service()
    extracted = gemini.analyze_tender_pages(original_filename, pages)

    def _to_req_list(items: Any, default_critical: bool = False) -> list[RequirementReference]:
        out: list[RequirementReference] = []
        if not isinstance(items, list):
            return out
        for idx, item in enumerate(items, start=1):
            if not isinstance(item, dict):
                continue
            out.append(
                RequirementReference(
                    requirement_id=str(item.get("requirement_id") or f"REQ-{idx}"),
                    category=str(item.get("category") or "technical"),
                    title=str(item.get("title") or "Requirement"),
                    description=str(item.get("description") or ""),
                    is_critical=bool(item.get("is_critical", default_critical)),
                    disqualification_risk=item.get("disqualification_risk"),
                    source_page=item.get("source_page"),
                    source_section=item.get("source_section"),
                    evidence_quote=item.get("evidence_quote"),
                )
            )
        return out

    crit_reqs = _to_req_list(extracted.get("critical_requirements"), default_critical=True)
    all_reqs = _to_req_list(extracted.get("all_requirements"), default_critical=False)
    if not all_reqs and crit_reqs:
        all_reqs = list(crit_reqs)

    summary = TenderAnalysisSummary(
        document_name=original_filename,
        page_count=len(pages),
        tender_title=str(extracted.get("tender_title") or original_filename),
        reference_number=extracted.get("reference_number"),
        issuing_authority=extracted.get("issuing_authority"),
        estimated_value=extracted.get("estimated_value"),
        estimated_value_inr=extracted.get("estimated_value_inr"),
        emd_requirement=extracted.get("emd_requirement"),
        submission_deadline=extracted.get("submission_deadline"),
        technical_eligibility=[str(x) for x in extracted.get("technical_eligibility") or []],
        financial_eligibility=[str(x) for x in extracted.get("financial_eligibility") or []],
        required_certifications=[str(x) for x in extracted.get("required_certifications") or []],
        experience_requirements=[str(x) for x in extracted.get("experience_requirements") or []],
        required_documents=[str(x) for x in extracted.get("required_documents") or []],
        important_terms=[str(x) for x in extracted.get("important_terms") or []],
        critical_requirements=crit_reqs,
        all_requirements=all_reqs,
        extraction_engine=str(extracted.get("extraction_engine") or "deterministic"),
    )

    db = get_db()
    doc_record = {
        "document_id": f"doc_{uuid.uuid4().hex[:10]}",
        "filename": original_filename,
        "stored_path": str(file_path),
        "page_count": len(pages),
        "tender_id": tender_id,
        "analysis": summary.model_dump(),
        "uploaded_at": utc_now_iso(),
    }
    db.insert_one("documents", doc_record)

    target_tender: Optional[Dict[str, Any]] = None
    if tender_id:
        target_tender = db.find_one("tenders", {"tender_id": tender_id})

    if target_tender:
        target_tender["analysis"] = summary.model_dump()
        target_tender["requirements"] = [r.model_dump() for r in all_reqs]
        if summary.emd_requirement:
            target_tender["emd"] = summary.emd_requirement
        if summary.estimated_value:
            target_tender["estimated_value"] = summary.estimated_value
        if summary.estimated_value_inr:
            target_tender["estimated_value_inr"] = summary.estimated_value_inr
        if summary.submission_deadline:
            target_tender["deadline"] = summary.submission_deadline
        combined_elig = summary.technical_eligibility + summary.financial_eligibility + summary.required_certifications
        if combined_elig:
            target_tender["eligibility"] = combined_elig
        target_tender["last_checked"] = utc_now_iso()
        target_tender["score"] = compute_opportunity_score(target_tender).model_dump()
        db.upsert_one("tenders", {"tender_id": tender_id}, target_tender)
    else:
        new_id = f"tnd_{uuid.uuid4().hex[:10]}"
        new_tender = TenderRecord(
            tender_id=new_id,
            title=summary.tender_title,
            reference_number=summary.reference_number or "Extracted from PDF",
            authority=summary.issuing_authority or "Uploaded Tender Authority",
            category="IT Infrastructure",
            location="India",
            state="Uttar Pradesh",
            estimated_value=summary.estimated_value or "Not Disclosed",
            estimated_value_inr=summary.estimated_value_inr,
            emd=summary.emd_requirement,
            deadline=summary.submission_deadline or "See Document",
            eligibility=summary.technical_eligibility + summary.financial_eligibility + summary.required_certifications,
            requirements=all_reqs,
            source_portal="Uploaded PDF Document",
            source_url=f"local://uploads/{original_filename}",
            summary=f"Analyzed from {original_filename} ({len(pages)} pages).",
            analysis=summary,
            is_saved=True,
            is_simulated=False,
        ).model_dump()
        new_tender["score"] = compute_opportunity_score(new_tender).model_dump()
        db.upsert_one("tenders", {"tender_id": new_id}, new_tender)
        target_tender = new_tender
        doc_record["tender_id"] = new_id

    return {
        "document_id": doc_record["document_id"],
        "tender_id": target_tender["tender_id"],
        "analysis": summary.model_dump(),
        "tender": target_tender,
    }
