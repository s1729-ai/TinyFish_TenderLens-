"""Module A: Autonomous Tender Discovery powered by TinyFish Web Agent API."""
from __future__ import annotations

import logging
import re
import uuid
from typing import Any, Dict, List, Optional

from app.database import get_db
from app.models.schemas import TenderDiscoveryRequest, TenderRecord, utc_now_iso
from app.services.scoring_service import compute_opportunity_score
from app.services.tinyfish_service import TinyFishAPIError, get_tinyfish_service

logger = logging.getLogger("tenderlens.discovery")

PORTAL_DIRECTORY: Dict[str, Dict[str, str]] = {
    "cppp": {
        "name": "Central Public Procurement Portal (CPPP)",
        "url": "https://eprocure.gov.in/eprocure/app?page=FrontEndLatestActiveTenders&service=page",
    },
    "gem": {
        "name": "Government e-Marketplace (GeM) Bids",
        "url": "https://bidplus.gem.gov.in/all-bids",
    },
    "up_etender": {
        "name": "Uttar Pradesh e-Procurement Portal",
        "url": "https://etender.up.nic.in/nicgep/app?page=FrontEndLatestActiveTenders&service=page",
    },
    "nic_gep": {
        "name": "NIC Government eProcurement",
        "url": "https://eprocure.gov.in/cppp/latestactivetendersnew/cpppdata",
    },
}


def _normalize_text(val: Optional[str]) -> str:
    return re.sub(r"\s+", " ", (val or "").strip().lower())


def _deduplicate_tenders(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen_keys = set()
    unique: List[Dict[str, Any]] = []
    for item in items:
        ref = _normalize_text(item.get("reference_number"))
        title = _normalize_text(item.get("title"))
        auth = _normalize_text(item.get("authority"))
        url = _normalize_text(item.get("source_url"))
        key = ref if (ref and ref != "n/a") else f"{title}|{auth}"
        if key in seen_keys or (url and url in seen_keys and not title):
            continue
        seen_keys.add(key)
        if url:
            seen_keys.add(url)
        unique.append(item)
    return unique


def _parse_inr(raw: Optional[str]) -> Optional[float]:
    if not raw:
        return None
    cleaned = str(raw).replace(",", "").lower()
    m = re.search(r"(\d+(?:\.\d+)?)", cleaned)
    if not m:
        return None
    val = float(m.group(1))
    if "crore" in cleaned or "cr" in cleaned:
        return val * 10_000_000.0
    if "lakh" in cleaned or "lac" in cleaned:
        return val * 100_000.0
    return val


async def run_tender_discovery(request: TenderDiscoveryRequest) -> Dict[str, Any]:
    """Start and execute an autonomous TinyFish tender discovery workflow."""
    tinyfish = get_tinyfish_service()
    db = get_db()

    targets: List[Dict[str, str]] = []
    if request.custom_url:
        targets.append({"name": "Custom Procurement URL", "url": request.custom_url.strip()})
    for p_key in request.portals:
        if p_key in PORTAL_DIRECTORY:
            targets.append(PORTAL_DIRECTORY[p_key])
    if not targets:
        targets = [PORTAL_DIRECTORY["cppp"], PORTAL_DIRECTORY["gem"]]

    primary_site = targets[0]["url"]
    run_record = tinyfish.create_run_record(
        task=f"Discover tenders for: {request.query}",
        task_type="discovery",
        website=primary_site,
    )
    run_id = run_record.run_id
    return {
        "run_id": run_id,
        "status": run_record.status,
        "targets": targets,
        "query": request.query,
    }


async def execute_discovery_background(run_id: str, request: TenderDiscoveryRequest) -> None:
    """Background task executing live TinyFish SSE automations across selected portals."""
    tinyfish = get_tinyfish_service()
    db = get_db()

    targets: List[Dict[str, str]] = []
    if request.custom_url:
        targets.append({"name": "Custom Procurement URL", "url": request.custom_url.strip()})
    for p_key in request.portals:
        if p_key in PORTAL_DIRECTORY:
            targets.append(PORTAL_DIRECTORY[p_key])
    if not targets:
        targets = [PORTAL_DIRECTORY["cppp"], PORTAL_DIRECTORY["gem"]]

    if not request.use_live_agent or not tinyfish.is_configured():
        tinyfish.fail_run(
            run_id,
            "Live TinyFish execution is required but TINYFISH_API_KEY is missing or live agent was disabled.",
        )
        return

    extracted_raw: List[Dict[str, Any]] = []
    portal_errors: List[str] = []
    per_portal_span = max(15, int(75 / max(len(targets), 1)))

    for idx, target in enumerate(targets):
        base_pct = 10 + idx * per_portal_span
        goal = (
            f"You are researching public procurement tenders for the query: '{request.query}'. "
            f"On this publicly accessible page ({target['url']}), look for open tenders matching the query or active public tender listings. "
            "IMPORTANT: Do NOT attempt to bypass any login, CAPTCHA, OTP, or anti-bot wall. "
            "If the page shows a CAPTCHA or login gate preventing listing access, stop immediately and return "
            '{"blocked": true, "reason": "<exact reason>", "tenders": []}. '
            "Otherwise extract up to 8 visible tenders in JSON format: "
            '{"blocked": false, "tenders": [{"title": "...", "reference_number": "...", "authority": "...", '
            '"location": "...", "state": "...", "category": "...", "estimated_value": "...", '
            '"deadline": "...", "eligibility": ["..."], "source_url": "..."}]}.'
        )
        try:
            tf_out = await tinyfish.execute_sse_automation(
                tl_run_id=run_id,
                url=target["url"],
                goal=goal,
                browser_profile=request.browser_profile,
                progress_base=base_pct,
                progress_span=per_portal_span,
            )
            payload = tf_out.get("result") or {}
            if isinstance(payload, dict) and payload.get("blocked"):
                reason = payload.get("reason") or "Portal presented a CAPTCHA/login restriction"
                portal_errors.append(f"{target['name']}: {reason}")
                tinyfish.append_action(
                    run_id,
                    action="Portal Gate Respected",
                    detail=f"Stopped on {target['name']} without bypassing protection: {reason}",
                    website=target["url"],
                    event_type="PROGRESS",
                )
                continue

            tender_list = []
            if isinstance(payload, dict):
                tender_list = payload.get("tenders") or payload.get("results") or payload.get("items") or []
            elif isinstance(payload, list):
                tender_list = payload

            for t in tender_list:
                if not isinstance(t, dict) or not t.get("title"):
                    continue
                t["source_portal"] = target["name"]
                t["source_url"] = t.get("source_url") or target["url"]
                extracted_raw.append(t)

        except TinyFishAPIError as exc:
            portal_errors.append(f"{target['name']}: {exc}")
            tinyfish.append_action(
                run_id,
                action="Portal Extraction Error",
                detail=f"{target['name']} reported: {exc}",
                website=target["url"],
                event_type="WARNING",
            )
        except Exception as exc:
            portal_errors.append(f"{target['name']}: {exc}")
            logger.exception("Unexpected discovery error for %s", target["url"])

    tinyfish.append_action(
        run_id,
        action="Deduplicating & Scoring Results",
        detail=f"Validating {len(extracted_raw)} extracted records and removing duplicates.",
        event_type="PROGRESS",
        progress_percent=92,
    )

    deduped = _deduplicate_tenders(extracted_raw)
    saved_tenders: List[Dict[str, Any]] = []
    for raw_t in deduped:
        est_str = raw_t.get("estimated_value") or "Not Disclosed"
        est_inr = _parse_inr(est_str)
        elig_raw = raw_t.get("eligibility") or []
        if isinstance(elig_raw, str):
            elig_raw = [elig_raw]

        t_dict: Dict[str, Any] = {
            "tender_id": f"tnd_{uuid.uuid4().hex[:10]}",
            "title": str(raw_t.get("title")).strip(),
            "reference_number": str(raw_t.get("reference_number") or "N/A").strip(),
            "authority": str(raw_t.get("authority") or raw_t.get("organization") or "Public Procurement Authority").strip(),
            "category": str(raw_t.get("category") or "IT Infrastructure").strip(),
            "location": str(raw_t.get("location") or "India").strip(),
            "state": str(raw_t.get("state") or "Uttar Pradesh").strip(),
            "estimated_value": str(est_str),
            "estimated_value_inr": est_inr,
            "emd": raw_t.get("emd"),
            "deadline": str(raw_t.get("deadline") or "See Portal").strip(),
            "deadline_iso": raw_t.get("deadline_iso"),
            "eligibility": [str(e) for e in elig_raw if e],
            "requirements": [],
            "source_portal": raw_t.get("source_portal") or "Public Portal",
            "source_url": str(raw_t.get("source_url") or primary_site),
            "summary": raw_t.get("summary") or f"Discovered via TinyFish live web agent for query: {request.query}",
            "is_saved": False,
            "is_simulated": False,
            "agent_run_id": run_id,
            "last_checked": utc_now_iso(),
            "created_at": utc_now_iso(),
        }
        score_obj = compute_opportunity_score(t_dict)
        t_dict["score"] = score_obj.model_dump()
        validated = TenderRecord(**t_dict).model_dump()
        db.upsert_one("tenders", {"tender_id": validated["tender_id"]}, validated)
        saved_tenders.append(validated)

    if not saved_tenders and portal_errors:
        tinyfish.complete_run(
            run_id,
            results={
                "tenders": [],
                "count": 0,
                "warnings": portal_errors,
                "note": "No live tenders extracted because target portals either had no matching active listings or presented access gates/CAPTCHAs.",
            },
            is_simulated=False,
        )
    else:
        tinyfish.complete_run(
            run_id,
            results={
                "tenders": saved_tenders,
                "count": len(saved_tenders),
                "warnings": portal_errors,
            },
            is_simulated=False,
        )
