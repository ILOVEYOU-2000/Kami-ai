"""Scheme knowledge base: loading, keyword matching, eligibility triage, checklist."""
from __future__ import annotations
import json
from functools import lru_cache
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "schemes.json"
POTENTIAL, INELIGIBLE, INSUFFICIENT = "potentially_eligible", "apparently_ineligible", "insufficient_information"
STATUS_LABELS = {
    POTENTIAL: "✅ संभावित रूप से पात्र",
    INELIGIBLE: "⛔ प्रथम दृष्टया पात्र नहीं",
    INSUFFICIENT: "❓ जानकारी अधूरी है",
}


@lru_cache(maxsize=1)
def load_data() -> dict:
    with open(DATA_PATH, encoding="utf-8") as f:
        return json.load(f)


def all_schemes() -> list[dict]:
    return load_data()["schemes"]


def get_scheme(scheme_id: str) -> dict | None:
    return next((s for s in all_schemes() if s["id"] == scheme_id), None)


def portal() -> dict:
    return load_data()["portal"]


def match_schemes(text: str) -> list[dict]:
    """Keyword shortlist only. A match NEVER means the person is eligible."""
    t = (text or "").lower()
    scored = []
    for s in all_schemes():
        score = sum(1 for k in s["keywords"] if k.lower() in t)
        if score:
            scored.append((score, s))
    scored.sort(key=lambda x: -x[0])
    return [s for _, s in scored]


def assess(scheme_id: str, facts: dict) -> str:
    """facts: is_farmer / owns_land / insured -> True, False or None (unknown)."""
    f = lambda k: facts.get(k)
    if f("is_farmer") is False:
        return INELIGIBLE
    if scheme_id == "pm_kisan":
        if f("owns_land") is False:
            return INELIGIBLE
        return POTENTIAL if f("is_farmer") and f("owns_land") else INSUFFICIENT
    if scheme_id == "pmfby":
        if f("insured") is False:
            return INELIGIBLE  # no existing policy -> no claim for this loss
        return POTENTIAL if f("is_farmer") and f("insured") else INSUFFICIENT
    return INSUFFICIENT


def checklist(scheme: dict) -> list[str]:
    items = [f"दस्तावेज़ तैयार करें: {d}" for d in scheme.get("required_documents", [])]
    if scheme.get("required_documents_note"):
        items.append("दस्तावेज़ों की सूची आधिकारिक स्रोत/बैंक/CSC से पुष्ट करें।")
    items += scheme.get("application_steps", [])
    items.append(f"आधिकारिक साइट पर अंतिम जानकारी जाँचें: {scheme['official_source']}")
    return items
