"""Module G: Deadline & Risk Monitoring service."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List

from app.database import get_db
from app.models.schemas import MonitoringAlert, utc_now_iso
from app.services.scoring_service import _parse_deadline_days
from app.services.tinyfish_service import TinyFishAPIError, get_tinyfish_service


def generate_monitoring_alerts() -> List[Dict[str, Any]]:
    """Inspect saved tenders and compliance reports to generate real-time monitoring alerts."""
    db = get_db()
    tenders = db.find_all("tenders")
    reports = db.find_all("compliance_reports")
    existing_alerts = {a.get("alert_id"): a for a in db.find_all("monitoring_alerts")}

    alerts: List[Dict[str, Any]] = []
    for t in tenders:
        if not t.get("is_saved"):
            continue
        t_id = t["tender_id"]
        title = t.get("title", "Saved Tender")
        days_left = _parse_deadline_days(t.get("deadline"), t.get("deadline_iso"))
        if days_left is not None and days_left <= 14:
            sev = "critical" if days_left <= 3 else ("high" if days_left <= 7 else "medium")
            aid = f"alt_dl_{t_id}"
            msg = (
                f"Deadline expired {abs(days_left)} day(s) ago."
                if days_left < 0
                else f"Submission deadline in {days_left} day(s) ({t.get('deadline')})."
            )
            alert = MonitoringAlert(
                alert_id=aid,
                tender_id=t_id,
                tender_title=title,
                alert_type="deadline",
                severity=sev,
                message=msg,
                due_date=t.get("deadline"),
                acknowledged=existing_alerts.get(aid, {}).get("acknowledged", False),
                created_at=existing_alerts.get(aid, {}).get("created_at", utc_now_iso()),
            ).model_dump()
            db.upsert_one("monitoring_alerts", {"alert_id": aid}, alert)
            alerts.append(alert)

        reqs = t.get("requirements") or []
        crit = [r for r in reqs if isinstance(r, dict) and r.get("is_critical")]
        if len(crit) >= 2:
            aid = f"alt_risk_{t_id}"
            alert = MonitoringAlert(
                alert_id=aid,
                tender_id=t_id,
                tender_title=title,
                alert_type="high_risk",
                severity="high",
                message=f"{len(crit)} mandatory/disqualification requirement(s) flagged in tender terms.",
                due_date=t.get("deadline"),
                acknowledged=existing_alerts.get(aid, {}).get("acknowledged", False),
                created_at=existing_alerts.get(aid, {}).get("created_at", utc_now_iso()),
            ).model_dump()
            db.upsert_one("monitoring_alerts", {"alert_id": aid}, alert)
            alerts.append(alert)

        # Missing documents from latest compliance report for this tender
        t_reports = [r for r in reports if r.get("tender_id") == t_id]
        if t_reports:
            latest = t_reports[-1]
            missing = latest.get("critical_missing_documents") or []
            if missing:
                aid = f"alt_doc_{t_id}"
                alert = MonitoringAlert(
                    alert_id=aid,
                    tender_id=t_id,
                    tender_title=title,
                    alert_type="missing_doc",
                    severity="high",
                    message=f"Missing {len(missing)} document(s) for {latest.get('vendor_name')}: {', '.join(missing[:3])}",
                    due_date=t.get("deadline"),
                    acknowledged=existing_alerts.get(aid, {}).get("acknowledged", False),
                    created_at=existing_alerts.get(aid, {}).get("created_at", utc_now_iso()),
                ).model_dump()
                db.upsert_one("monitoring_alerts", {"alert_id": aid}, alert)
                alerts.append(alert)

    return db.find_all("monitoring_alerts")


async def recheck_tender_via_tinyfish(tender_id: str) -> Dict[str, Any]:
    """Use TinyFish to re-check a publicly accessible tender source URL for updates/corrigenda."""
    db = get_db()
    tender = db.find_one("tenders", {"tender_id": tender_id})
    if not tender:
        raise ValueError(f"Tender {tender_id} not found")
    url = tender.get("source_url", "")
    if not url.startswith("http"):
        raise ValueError("Tender does not have a live HTTP source_url to re-check.")

    tinyfish = get_tinyfish_service()
    run = tinyfish.create_run_record(
        task=f"Monitor tender updates for {tender.get('title')}",
        task_type="monitoring",
        website=url,
    )
    try:
        tf_res = await tinyfish.execute_sse_automation(
            tl_run_id=run.run_id,
            url=url,
            goal=(
                f"Check this tender page ({url}) for any corrigendum, deadline extension, or status changes "
                f"for '{tender.get('title')}'. Do NOT bypass logins or CAPTCHAs. "
                'Return JSON: {"blocked": false, "status": "open|closed|unknown", "deadline": "...", "corrigendum_notes": "..."}'
            ),
            progress_base=20,
            progress_span=70,
        )
        res = tf_res.get("result") or {}
        tender["last_checked"] = utc_now_iso()
        if isinstance(res, dict) and res.get("corrigendum_notes"):
            aid = f"alt_chg_{tender_id}_{uuid.uuid4().hex[:5]}"
            db.upsert_one(
                "monitoring_alerts",
                {"alert_id": aid},
                MonitoringAlert(
                    alert_id=aid,
                    tender_id=tender_id,
                    tender_title=tender.get("title", "Tender"),
                    alert_type="change",
                    severity="medium",
                    message=f"Portal update detected: {res.get('corrigendum_notes')}",
                    due_date=res.get("deadline") or tender.get("deadline"),
                ).model_dump(),
            )
        db.upsert_one("tenders", {"tender_id": tender_id}, tender)
        tinyfish.complete_run(run.run_id, results=res, is_simulated=False)
        return {"run_id": run.run_id, "result": res, "last_checked": tender["last_checked"]}
    except TinyFishAPIError as exc:
        tinyfish.fail_run(run.run_id, str(exc))
        raise
