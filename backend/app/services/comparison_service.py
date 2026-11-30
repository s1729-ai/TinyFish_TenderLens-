"""Module F: Tender Comparison & AI Report Generation."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.services.gemini_service import get_gemini_service
from app.services.scoring_service import compute_opportunity_score


def compare_tenders(tenders: List[Dict[str, Any]], vendor: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    rows: List[Dict[str, Any]] = []
    for t in tenders:
        score = compute_opportunity_score(t, vendor=vendor).model_dump()
        reqs = t.get("requirements") or []
        crit_reqs = [r for r in reqs if isinstance(r, dict) and r.get("is_critical")]
        rows.append(
            {
                "tender_id": t["tender_id"],
                "title": t.get("title"),
                "reference_number": t.get("reference_number", "N/A"),
                "authority": t.get("authority"),
                "location": t.get("location"),
                "state": t.get("state"),
                "estimated_value": t.get("estimated_value", "Not Disclosed"),
                "estimated_value_inr": t.get("estimated_value_inr"),
                "deadline": t.get("deadline", "TBD"),
                "emd": t.get("emd") or "Not specified",
                "eligibility_criteria": t.get("eligibility") or [],
                "technical_requirements": [
                    r.get("title") or r.get("description")
                    for r in reqs
                    if isinstance(r, dict) and r.get("category") == "technical"
                ][:5],
                "compliance_risks": [
                    r.get("title") or r.get("description")
                    for r in crit_reqs
                ][:5],
                "risk_count": len(crit_reqs),
                "overall_score": score["overall_score"],
                "eligibility_score": score["eligibility_score"],
                "risk_level": score["risk_level"],
                "source_url": t.get("source_url"),
            }
        )

    narrative = get_gemini_service().generate_comparison_narrative(rows)
    return {
        "compared_count": len(rows),
        "tenders": rows,
        "ai_report": narrative,
    }
