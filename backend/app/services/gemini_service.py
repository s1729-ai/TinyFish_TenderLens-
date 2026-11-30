"""Gemini AI integration for structured tender document analysis, compliance reasoning, and comparison."""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from app.config import get_settings

logger = logging.getLogger("tenderlens.gemini")


class GeminiService:
    """Uses Google Gemini API when GEMINI_API_KEY is configured, with transparent deterministic fallback."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def is_configured(self) -> bool:
        return bool(self.settings.gemini_api_key.strip())

    def _get_client(self):
        from google import genai  # type: ignore

        return genai.Client(api_key=self.settings.gemini_api_key.strip())

    def generate_json(self, prompt: str) -> Optional[Dict[str, Any]]:
        if not self.is_configured():
            return None
        try:
            client = self._get_client()
            response = client.models.generate_content(
                model=self.settings.gemini_model,
                contents=prompt,
                config={"response_mime_type": "application/json"},
            )
            text = (response.text or "").strip()
            if not text:
                return None
            # Strip optional markdown fences
            if text.startswith("```"):
                text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.DOTALL).strip()
            return json.loads(text)
        except Exception as exc:
            logger.warning("Gemini JSON generation failed (%s); using deterministic fallback.", exc)
            return None

    def analyze_tender_pages(self, filename: str, pages: List[Tuple[int, str]]) -> Dict[str, Any]:
        """Analyze extracted PDF pages into structured TenderAnalysisSummary fields with page citations."""
        joined_pages = "\n\n".join(
            f"=== PAGE {page_num} ===\n{text[:4500]}" for page_num, text in pages[:25]
        )
        prompt = f"""
You are a senior government & enterprise procurement analyst.
Analyze the following tender PDF pages and extract accurate, verifiable structured information.
NEVER invent values not supported by the text. If a field is absent, return null or [].
Every requirement in critical_requirements and all_requirements MUST include source_page (integer page number from === PAGE N ===) and an exact short evidence_quote from that page.

Return ONLY valid JSON with this schema:
{{
  "tender_title": "string",
  "reference_number": "string or null",
  "issuing_authority": "string or null",
  "estimated_value": "string or null",
  "estimated_value_inr": "number or null (convert lakh=100000, crore=10000000 if clear)",
  "emd_requirement": "string or null",
  "submission_deadline": "string or null",
  "technical_eligibility": ["string"],
  "financial_eligibility": ["string"],
  "required_certifications": ["string"],
  "experience_requirements": ["string"],
  "required_documents": ["string"],
  "important_terms": ["string"],
  "critical_requirements": [
    {{
      "requirement_id": "CR-1",
      "category": "technical|financial|certification|experience|document|terms",
      "title": "short title",
      "description": "mandatory rule and disqualification risk",
      "is_critical": true,
      "disqualification_risk": "why non-compliance leads to rejection",
      "source_page": 1,
      "source_section": "section heading if visible",
      "evidence_quote": "short quote from page"
    }}
  ],
  "all_requirements": [
    {{
      "requirement_id": "REQ-1",
      "category": "technical|financial|certification|experience|document|terms",
      "title": "short title",
      "description": "requirement description",
      "is_critical": false,
      "disqualification_risk": "string or null",
      "source_page": 1,
      "source_section": "string or null",
      "evidence_quote": "short quote"
    }}
  ]
}}

Document filename: {filename}
Pages:
{joined_pages}
"""
        ai_result = self.generate_json(prompt)
        if ai_result and isinstance(ai_result, dict) and ai_result.get("tender_title"):
            ai_result["extraction_engine"] = "gemini"
            return ai_result

        return self._deterministic_pdf_extract(filename, pages)

    def _deterministic_pdf_extract(self, filename: str, pages: List[Tuple[int, str]]) -> Dict[str, Any]:
        """Deterministic rule-based parser preserving page-level citations when Gemini key is absent."""
        full_text = "\n".join(text for _, text in pages)
        lines = [(p, ln.strip()) for p, txt in pages for ln in txt.splitlines() if ln.strip()]

        def find_match(patterns: List[str]) -> Optional[str]:
            for pat in patterns:
                m = re.search(pat, full_text, re.IGNORECASE | re.MULTILINE)
                if m:
                    return m.group(1).strip()
            return None

        title = find_match([
            r"(?:Tender\s+Title|Name\s+of\s+Work|Project\s+Title|Subject)\s*[:\-]\s*(.+)",
            r"(?:RFP|NIT|Tender)\s+(?:for|Notice\s+for)\s+(.+)",
        ]) or (lines[0][1][:140] if lines else filename.replace(".pdf", ""))

        ref_no = find_match([
            r"(?:Tender\s+(?:Ref(?:erence)?\s*(?:No\.?|Number)|ID)|NIT\s*No\.?|RFP\s*No\.?)\s*[:\-]\s*([A-Za-z0-9/\-_.]+)",
        ])
        authority = find_match([
            r"(?:Issuing\s+Authority|Department|Organization|Client|Tendering\s+Authority)\s*[:\-]\s*(.+)",
        ])
        est_val_str = find_match([
            r"(?:Estimated\s+(?:Cost|Value|Budget)|Tender\s+Value)\s*[:\-]\s*((?:₹|Rs\.?|INR)?\s*[\d,.]+\s*(?:Lakhs?|Lakh|Crores?|Crore)?)",
        ])
        emd_str = find_match([
            r"(?:EMD|Earnest\s+Money\s+Deposit)\s*[:\-]\s*(.+)",
        ])
        deadline_str = find_match([
            r"(?:Submission\s+Deadline|Bid\s+Submission\s+End\s+Date|Last\s+Date\s+of\s+Submission|Closing\s+Date)\s*[:\-]\s*(.+)",
        ])

        est_inr = _parse_inr_amount(est_val_str)

        technical: List[str] = []
        financial: List[str] = []
        certs: List[str] = []
        experience: List[str] = []
        docs: List[str] = []
        terms: List[str] = []
        all_reqs: List[Dict[str, Any]] = []
        critical_reqs: List[Dict[str, Any]] = []

        cert_keywords = ["ISO 9001", "ISO 27001", "ISO 20000", "CMMI", "SOC 2", "CERT-In", "STQC", "BIS", "OEM Authorization"]
        doc_keywords = ["GST", "PAN", "Audited Balance Sheet", "Turnover Certificate", "Affidavit", "Power of Attorney", "Incorporation", "MSME", "Udyam", "Work Order", "Completion Certificate"]

        seen_lines = set()
        req_idx = 1
        crit_idx = 1
        for page_num, ln in lines:
            lower = ln.lower()
            if len(ln) < 12 or ln in seen_lines:
                continue
            is_mandatory = any(k in lower for k in ("mandatory", "shall", "must", "disqualif", "liable to be rejected", "minimum", "emd"))

            matched_cat: Optional[str] = None
            if any(c.lower() in lower for c in cert_keywords) or "certification" in lower or "iso " in lower:
                matched_cat = "certification"
                if ln not in certs:
                    certs.append(ln[:220])
            elif any(k in lower for k in ("turnover", "net worth", "solvency", "emd", "earnest money", "crore", "lakh", "financial")):
                matched_cat = "financial"
                if ln not in financial:
                    financial.append(ln[:220])
            elif any(k in lower for k in ("experience", "years", "completed project", "similar work", "past performance")):
                matched_cat = "experience"
                if ln not in experience:
                    experience.append(ln[:220])
            elif any(d.lower() in lower for d in doc_keywords) or "document" in lower or "certificate" in lower:
                matched_cat = "document"
                if ln not in docs:
                    docs.append(ln[:220])
            elif any(k in lower for k in ("technical", "infrastructure", "server", "network", "sla", "uptime", "bandwidth", "specification", "manpower")):
                matched_cat = "technical"
                if ln not in technical:
                    technical.append(ln[:220])
            elif any(k in lower for k in ("penalty", "liquidated damages", "arbitration", "jurisdiction", "warranty", "validity", "blacklisted")):
                matched_cat = "terms"
                if ln not in terms:
                    terms.append(ln[:220])

            if matched_cat and len(all_reqs) < 28:
                seen_lines.add(ln)
                req_item = {
                    "requirement_id": f"REQ-{req_idx}",
                    "category": matched_cat,
                    "title": ln[:75] + ("..." if len(ln) > 75 else ""),
                    "description": ln[:300],
                    "is_critical": is_mandatory,
                    "disqualification_risk": "Non-submission or non-compliance may lead to technical bid rejection." if is_mandatory else None,
                    "source_page": page_num,
                    "source_section": f"Page {page_num}",
                    "evidence_quote": ln[:180],
                }
                all_reqs.append(req_item)
                req_idx += 1
                if is_mandatory and len(critical_reqs) < 12:
                    crit_item = dict(req_item)
                    crit_item["requirement_id"] = f"CR-{crit_idx}"
                    critical_reqs.append(crit_item)
                    crit_idx += 1

        return {
            "tender_title": title,
            "reference_number": ref_no,
            "issuing_authority": authority,
            "estimated_value": est_val_str,
            "estimated_value_inr": est_inr,
            "emd_requirement": emd_str,
            "submission_deadline": deadline_str,
            "technical_eligibility": technical[:8],
            "financial_eligibility": financial[:8],
            "required_certifications": certs[:8],
            "experience_requirements": experience[:8],
            "required_documents": docs[:10],
            "important_terms": terms[:8],
            "critical_requirements": critical_reqs,
            "all_requirements": all_reqs,
            "extraction_engine": "deterministic",
        }

    def generate_comparison_narrative(self, tenders_summary: List[Dict[str, Any]]) -> Dict[str, Any]:
        prompt = f"""
You are a senior procurement advisor. Compare these tenders strictly from the provided fields.
Return ONLY JSON:
{{
  "executive_summary": "concise 2-3 sentence comparison",
  "recommended_priority_tender_id": "tender_id of best risk-adjusted option",
  "key_tradeoffs": ["string"],
  "risk_highlights": ["string"]
}}

Tenders:
{json.dumps(tenders_summary, indent=2)}
"""
        ai_res = self.generate_json(prompt)
        if ai_res and ai_res.get("executive_summary"):
            return ai_res

        # Deterministic comparison summary from actual fields
        sorted_t = sorted(
            tenders_summary,
            key=lambda t: (t.get("overall_score") or 0),
            reverse=True,
        )
        top = sorted_t[0] if sorted_t else {}
        tradeoffs = [
            f"{t['title']} ({t['authority']}) — Value: {t.get('estimated_value', 'N/A')}, Deadline: {t.get('deadline', 'TBD')}, Score: {t.get('overall_score', 'N/A')}/100"
            for t in tenders_summary
        ]
        risks = [
            f"{t['title']}: {t.get('risk_count', 0)} critical/eligibility requirements flagged; EMD: {t.get('emd', 'Not specified')}"
            for t in tenders_summary
        ]
        return {
            "executive_summary": (
                f"Compared {len(tenders_summary)} tenders. "
                f"'{top.get('title', 'Top option')}' ranks highest on evidence-based opportunity score ({top.get('overall_score', 0)}/100) "
                "based on eligibility clarity, budget alignment, and deadline window."
            ),
            "recommended_priority_tender_id": top.get("tender_id"),
            "key_tradeoffs": tradeoffs,
            "risk_highlights": risks,
        }


def _parse_inr_amount(raw: Optional[str]) -> Optional[float]:
    if not raw:
        return None
    cleaned = raw.replace(",", "").lower()
    m = re.search(r"(\d+(?:\.\d+)?)", cleaned)
    if not m:
        return None
    num = float(m.group(1))
    if "crore" in cleaned or "cr" in cleaned:
        return num * 10_000_000.0
    if "lakh" in cleaned or "lac" in cleaned:
        return num * 100_000.0
    return num


_gemini_service: Optional[GeminiService] = None


def get_gemini_service() -> GeminiService:
    global _gemini_service
    if _gemini_service is None:
        _gemini_service = GeminiService()
    return _gemini_service
