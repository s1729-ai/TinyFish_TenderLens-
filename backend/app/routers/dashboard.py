"""Dashboard KPIs and chart aggregation endpoints."""
from __future__ import annotations

from collections import Counter
from fastapi import APIRouter

from app.database import get_db
from app.services.scoring_service import _parse_deadline_days

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary")
def get_dashboard_summary():
    db = get_db()
    tenders = db.find_all("tenders")
    vendors = db.find_all("vendors")
    reports = db.find_all("compliance_reports")
    runs = db.find_all("agent_runs")
    alerts = db.find_all("monitoring_alerts")

    expiring_soon = 0
    active_opps = 0
    cat_counts: Counter = Counter()
    state_counts: Counter = Counter()
    score_series = []

    for t in tenders:
        days = _parse_deadline_days(t.get("deadline"), t.get("deadline_iso"))
        if days is None or days >= 0:
            active_opps += 1
        if days is not None and 0 <= days <= 10:
            expiring_soon += 1
        cat_counts[t.get("category") or "Other"] += 1
        state_counts[t.get("state") or "Other"] += 1
        sc = (t.get("score") or {}).get("overall_score")
        if sc is not None:
            score_series.append(
                {
                    "name": (t.get("title") or "Tender")[:22] + ("..." if len(t.get("title") or "") > 22 else ""),
                    "opportunity_score": sc,
                    "eligibility_score": (t.get("score") or {}).get("eligibility_score", 0),
                }
            )

    compliance_dist = {"Compliant": 0, "Needs Review": 0, "Missing Evidence": 0, "Non-Compliant": 0}
    high_risks = 0
    for r in reports:
        if r.get("risk_level") in ("High", "Critical"):
            high_risks += 1
        for row in r.get("matrix") or []:
            st = row.get("status")
            if st in compliance_dist:
                compliance_dist[st] += 1

    recent_runs = sorted(runs, key=lambda x: x.get("started_at", ""), reverse=True)[:8]

    return {
        "kpis": {
            "total_tenders": len(tenders),
            "active_opportunities": active_opps,
            "expiring_soon": expiring_soon,
            "vendors_analyzed": len(vendors),
            "compliance_risks": high_risks + sum(1 for a in alerts if a.get("severity") in ("high", "critical") and not a.get("acknowledged")),
            "agent_runs": len(runs),
        },
        "charts": {
            "tenders_by_category": [{"name": k, "value": v} for k, v in cat_counts.items()],
            "tenders_by_state": [{"name": k, "value": v} for k, v in state_counts.items()],
            "opportunity_trends": score_series[:8],
            "compliance_distribution": [{"name": k, "value": v} for k, v in compliance_dist.items()],
        },
        "recent_agent_activities": recent_runs,
    }
