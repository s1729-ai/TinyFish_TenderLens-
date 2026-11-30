"""Module E: Explainable Opportunity Scoring Engine."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.models.schemas import OpportunityScoreBreakdown, UserPreferences


def _parse_deadline_days(deadline_str: Optional[str], deadline_iso: Optional[str]) -> Optional[int]:
    now = datetime.now(timezone.utc)
    for candidate in (deadline_iso, deadline_str):
        if not candidate:
            continue
        cleaned = candidate.strip()
        for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ", "%d-%m-%Y", "%d/%m/%Y", "%d %b %Y", "%d %B %Y"):
            try:
                dt = datetime.strptime(cleaned[:25], fmt)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return (dt - now).days
            except ValueError:
                continue
        try:
            dt = datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return (dt - now).days
        except ValueError:
            pass
    return None


def compute_opportunity_score(
    tender: Dict[str, Any],
    preferences: Optional[UserPreferences] = None,
    vendor: Optional[Dict[str, Any]] = None,
) -> OpportunityScoreBreakdown:
    prefs = preferences or UserPreferences()
    reasons: List[str] = []
    known_fields = 0

    # 1. Business relevance (0-100)
    cat = (tender.get("category") or "").lower()
    title_desc = f"{tender.get('title', '')} {tender.get('summary', '')}".lower()
    pref_cats = [c.lower() for c in prefs.preferred_categories]
    relevance = 55
    if any(pc in cat or pc in title_desc for pc in pref_cats):
        relevance = 88
        reasons.append(f"Strong category alignment with target domains ({tender.get('category', 'IT')}).")
        known_fields += 1
    elif any(k in title_desc for k in ("it", "software", "network", "server", "cloud", "data", "cyber", "hardware")):
        relevance = 78
        reasons.append("Relevant technology/infrastructure scope detected in tender title.")
        known_fields += 1
    else:
        reasons.append("General domain match; verify scope alignment manually.")

    # 2. Location preference (0-100)
    loc_text = f"{tender.get('location', '')} {tender.get('state', '')}".lower()
    pref_states = [s.lower() for s in prefs.preferred_states]
    location_score = 50
    if any(st in loc_text for st in pref_states):
        location_score = 92
        reasons.append(f"Located in preferred geography ({tender.get('state') or tender.get('location')}).")
        known_fields += 1
    elif loc_text.strip():
        location_score = 62
        reasons.append(f"Outside primary target states ({tender.get('location')}).")

    # 3. Budget suitability (0-100)
    val_inr = tender.get("estimated_value_inr")
    budget_score = 55
    if isinstance(val_inr, (int, float)) and val_inr > 0:
        known_fields += 1
        min_b = prefs.min_budget_inr or 0
        max_b = prefs.max_budget_inr or float("inf")
        if min_b <= val_inr <= max_b:
            budget_score = 90
            reasons.append(f"Estimated value ({tender.get('estimated_value')}) fits configured budget band.")
        elif val_inr >= min_b:
            budget_score = 72
            reasons.append(f"High-value tender ({tender.get('estimated_value')}); verify EMD & turnover capacity.")
        else:
            budget_score = 45
            reasons.append(f"Estimated value ({tender.get('estimated_value')}) is below preferred minimum budget.")
    else:
        reasons.append("Estimated budget not explicitly disclosed; budget score weighted conservatively.")

    # 4. Deadline feasibility (0-100)
    days_left = _parse_deadline_days(tender.get("deadline"), tender.get("deadline_iso"))
    deadline_score = 55
    if days_left is not None:
        known_fields += 1
        if days_left < 0:
            deadline_score = 10
            reasons.append(f"Deadline has passed ({abs(days_left)} days ago).")
        elif days_left <= 3:
            deadline_score = 35
            reasons.append(f"Urgent deadline: only {days_left} day(s) remaining for bid preparation.")
        elif days_left <= 10:
            deadline_score = 68
            reasons.append(f"Tight window: {days_left} days left until submission.")
        else:
            deadline_score = 90
            reasons.append(f"Healthy preparation window ({days_left} days remaining).")
    else:
        reasons.append("Submission deadline could not be parsed as an exact date.")

    # 5. Technical capability & Vendor eligibility (0-100)
    reqs = tender.get("requirements") or []
    elig = tender.get("eligibility") or []
    crit_count = sum(1 for r in reqs if isinstance(r, dict) and r.get("is_critical"))
    eligibility_score = 65
    tech_score = 72
    if vendor:
        known_fields += 1
        certs_text = " ".join(c.get("claim", "").lower() for c in vendor.get("certifications", []))
        exp_text = " ".join(e.get("claim", "").lower() for e in vendor.get("experience", []))
        combined_vendor = f"{certs_text} {exp_text} {vendor.get('profile_summary', '').lower()}"
        req_texts = [
            (r.get("description", "") if isinstance(r, dict) else str(r)).lower()
            for r in (reqs or elig)
        ]
        if req_texts:
            matches = sum(1 for rt in req_texts if any(tok in combined_vendor for tok in re.findall(r"[a-z0-9]{4,}", rt)[:5]))
            ratio = matches / max(len(req_texts), 1)
            eligibility_score = min(95, max(35, int(45 + ratio * 50)))
            tech_score = min(95, max(45, int(55 + ratio * 40)))
            reasons.append(f"Vendor '{vendor.get('company_name')}' shows keyword evidence overlap on {matches}/{len(req_texts)} stated requirements.")
    else:
        if elig or reqs:
            known_fields += 1
            eligibility_score = 70 if crit_count <= 3 else 58
            reasons.append(f"{len(elig) + len(reqs)} eligibility/requirement items identified ({crit_count} critical); attach a vendor profile for exact matching.")
        else:
            eligibility_score = 50
            reasons.append("Detailed eligibility PDF not yet analyzed; upload tender PDF for full eligibility scoring.")

    dimensions = {
        "business_relevance": relevance,
        "vendor_eligibility": eligibility_score,
        "budget_suitability": budget_score,
        "location_preference": location_score,
        "technical_capability": tech_score,
        "deadline_feasibility": deadline_score,
    }

    overall = int(
        round(
            relevance * 0.22
            + eligibility_score * 0.24
            + budget_score * 0.16
            + location_score * 0.12
            + tech_score * 0.14
            + deadline_score * 0.12
        )
    )

    if (days_left is not None and days_left < 0) or eligibility_score < 40:
        risk_level = "Critical"
    elif (days_left is not None and days_left <= 5) or crit_count >= 5 or eligibility_score < 60:
        risk_level = "High"
    elif overall < 72:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    completeness = "high" if known_fields >= 4 else ("partial" if known_fields >= 2 else "low")

    return OpportunityScoreBreakdown(
        overall_score=overall,
        eligibility_score=eligibility_score,
        risk_level=risk_level,
        dimensions=dimensions,
        reasons=reasons,
        data_completeness=completeness,
    )
