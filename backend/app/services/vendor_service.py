"""Module C: Vendor Intelligence Agent powered by TinyFish Web Agent API."""
from __future__ import annotations

import logging
import uuid
from typing import Any, Dict, List
from urllib.parse import quote_plus

from app.database import get_db
from app.models.schemas import VendorEvidenceItem, VendorProfile, VendorResearchRequest, VerificationLevel, utc_now_iso
from app.services.tinyfish_service import TinyFishAPIError, get_tinyfish_service

logger = logging.getLogger("tenderlens.vendor")


async def start_vendor_research(request: VendorResearchRequest) -> Dict[str, Any]:
    tinyfish = get_tinyfish_service()
    target_url = request.company_website.strip() if request.company_website else f"https://www.google.com/search?q={quote_plus(request.company_name + ' official website certifications')}"
    run_record = tinyfish.create_run_record(
        task=f"Research vendor credentials: {request.company_name}",
        task_type="vendor",
        website=target_url,
    )
    return {
        "run_id": run_record.run_id,
        "status": run_record.status,
        "company_name": request.company_name,
        "website": target_url,
    }


async def execute_vendor_research_background(run_id: str, request: VendorResearchRequest) -> None:
    tinyfish = get_tinyfish_service()
    db = get_db()

    if not request.use_live_agent or not tinyfish.is_configured():
        tinyfish.fail_run(run_id, "TinyFish API key is missing or live agent was disabled.")
        return

    urls_to_visit: List[str] = []
    if request.company_website:
        urls_to_visit.append(request.company_website.strip())
    for u in request.additional_urls:
        if u.strip() and u.strip() not in urls_to_visit:
            urls_to_visit.append(u.strip())
    if not urls_to_visit:
        urls_to_visit.append(
            f"https://html.duckduckgo.com/html/?q={quote_plus(request.company_name + ' official website ISO certification')}"
        )

    collected_profiles: List[str] = []
    activities: List[str] = []
    certifications: List[VendorEvidenceItem] = []
    experience: List[VendorEvidenceItem] = []
    source_evidence: List[VendorEvidenceItem] = []
    contact_info: Dict[str, Any] = {}
    warnings: List[str] = []

    span = max(20, int(75 / len(urls_to_visit)))
    for idx, url in enumerate(urls_to_visit):
        goal = (
            f"Research public company information for '{request.company_name}' on {url}. "
            "Do NOT bypass logins or CAPTCHAs. If blocked, return {\"blocked\": true, \"reason\": \"...\"}. "
            "Important evidence rule: distinguish between authoritative registry/verified certifications vs self-reported website claims. "
            "Return JSON ONLY: "
            "{"
            '"blocked": false, '
            '"company_summary": "...", '
            '"official_website": "...", '
            '"business_activities": ["..."], '
            '"certifications": [{"name": "ISO 9001", "verification_level": "reported|verified|unverified", "evidence_note": "..."}], '
            '"projects_and_experience": [{"summary": "...", "verification_level": "reported|verified|unverified"}], '
            '"contact_info": {"email": "...", "phone": "...", "address": "..."}'
            "}"
        )
        try:
            tf_res = await tinyfish.execute_sse_automation(
                tl_run_id=run_id,
                url=url,
                goal=goal,
                browser_profile="lite",
                progress_base=10 + idx * span,
                progress_span=span,
            )
            data = tf_res.get("result") or {}
            if isinstance(data, dict) and data.get("blocked"):
                warnings.append(f"{url}: {data.get('reason', 'Blocked')}")
                continue

            if isinstance(data, dict):
                if data.get("company_summary"):
                    collected_profiles.append(str(data["company_summary"]))
                for act in data.get("business_activities") or []:
                    if act and str(act) not in activities:
                        activities.append(str(act))
                for cert in data.get("certifications") or []:
                    if isinstance(cert, dict) and cert.get("name"):
                        lvl = str(cert.get("verification_level", "reported")).lower()
                        # Never upgrade self-reported company pages to verified automatically
                        if lvl == "verified" and not any(auth in url.lower() for auth in (".gov", "iaf", "nabcb", "bis.gov", "gem.gov", "mca.gov")):
                            lvl = "reported"
                        v_level = VerificationLevel(lvl) if lvl in ("verified", "reported", "unverified") else VerificationLevel.REPORTED
                        item = VendorEvidenceItem(
                            claim=str(cert["name"]),
                            category="certification",
                            verification_level=v_level,
                            source_url=url,
                            source_title=request.company_name,
                            notes=str(cert.get("evidence_note") or "Extracted from public page"),
                        )
                        certifications.append(item)
                        source_evidence.append(item)
                for exp in data.get("projects_and_experience") or []:
                    summary_txt = exp.get("summary") if isinstance(exp, dict) else str(exp)
                    if summary_txt:
                        item = VendorEvidenceItem(
                            claim=str(summary_txt),
                            category="experience",
                            verification_level=VerificationLevel.REPORTED,
                            source_url=url,
                            source_title=request.company_name,
                        )
                        experience.append(item)
                        source_evidence.append(item)
                if isinstance(data.get("contact_info"), dict):
                    for ck, cv in data["contact_info"].items():
                        if cv:
                            contact_info[ck] = cv
                source_evidence.append(
                    VendorEvidenceItem(
                        claim=f"Public profile inspected at {url}",
                        category="profile",
                        verification_level=VerificationLevel.REPORTED,
                        source_url=url,
                        source_title=request.company_name,
                    )
                )
        except TinyFishAPIError as exc:
            warnings.append(f"{url}: {exc}")
            tinyfish.append_action(
                run_id,
                action="Source Access Warning",
                detail=f"Could not complete extraction on {url}: {exc}",
                website=url,
                event_type="WARNING",
            )

    vendor_id = f"vnd_{uuid.uuid4().hex[:10]}"
    profile_summary = (
        " ".join(collected_profiles)
        if collected_profiles
        else f"Public research completed for {request.company_name}. Review extracted source evidence and upload supporting certificates for compliance verification."
    )

    vendor = VendorProfile(
        vendor_id=vendor_id,
        company_name=request.company_name.strip(),
        website=request.company_website or (urls_to_visit[0] if urls_to_visit else None),
        profile_summary=profile_summary,
        business_activities=activities,
        certifications=certifications,
        experience=experience,
        uploaded_documents=request.uploaded_documents,
        contact_info=contact_info,
        annual_turnover_inr=request.annual_turnover_inr,
        years_in_operation=request.years_in_operation,
        source_evidence=source_evidence,
        is_simulated=False,
        agent_run_id=run_id,
        last_researched=utc_now_iso(),
    )
    vendor_dict = vendor.model_dump()
    db.upsert_one("vendors", {"vendor_id": vendor_id}, vendor_dict)
    tinyfish.complete_run(
        run_id,
        results={"vendor": vendor_dict, "warnings": warnings},
        is_simulated=False,
    )
