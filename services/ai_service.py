"""AI layer. UI only calls respond(). Swap the model/provider here without touching app.py."""
from __future__ import annotations
import json, os, re
from dataclasses import dataclass, field
from . import scheme_service as ss

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

VALID_STATUS = {ss.POTENTIAL, ss.INELIGIBLE, ss.INSUFFICIENT}


@dataclass
class Reply:
    text: str
    follow_up: str = ""
    scheme_ids: list = field(default_factory=list)
    statuses: dict = field(default_factory=dict)
    missing_info: list = field(default_factory=list)
    next_steps: list = field(default_factory=list)
    mode: str = "demo"          # "ai" or "demo"
    notice: str = ""            # shown to user (errors / limits)


def api_key() -> str:
    return os.getenv("GEMINI_API_KEY", "").strip()


def model_name() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


def ai_available() -> bool:
    return bool(api_key())


SYSTEM = """You are KAMI.AI, a careful Hindi-speaking assistant helping rural Indians find government schemes.
Rules:
- Reply in simple conversational Hindi (Devanagari), short sentences.
- Use ONLY the SCHEMES JSON provided. Never invent benefits, eligibility rules, deadlines, documents, links or helplines.
- Never promise eligibility, approval or compensation. Say final decisions rest with the government department.
- Ask at most ONE short follow-up question (follow_up). Leave it empty if nothing is needed.
- If no scheme in SCHEMES fits, say your knowledge is limited, ask a clarifying question if useful, scheme_ids=[] and point to myScheme (https://www.myscheme.gov.in/).
- Never ask for Aadhaar, bank account numbers, passwords or OTPs.
- For each recommended scheme give a status: potentially_eligible, apparently_ineligible, or insufficient_information, based only on facts the user stated.
Return ONLY JSON: {"reply_hindi": str, "follow_up": str, "scheme_ids": [str], "statuses": {scheme_id: status}, "missing_info": [str], "next_steps": [str]}"""


def _strip(raw: str) -> str:
    return re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()


def validate(data: dict) -> Reply:
    """Validate/clean model output; raises ValueError if unusable."""
    if not isinstance(data, dict) or not str(data.get("reply_hindi", "")).strip():
        raise ValueError("missing reply_hindi")
    known = {s["id"] for s in ss.all_schemes()}
    ids = [i for i in data.get("scheme_ids", []) if isinstance(i, str) and i in known]
    st_raw = data.get("statuses", {}) if isinstance(data.get("statuses"), dict) else {}
    statuses = {i: (st_raw.get(i) if st_raw.get(i) in VALID_STATUS else ss.INSUFFICIENT) for i in ids}
    lst = lambda k: [str(x) for x in data.get(k, []) if str(x).strip()] if isinstance(data.get(k), list) else []
    return Reply(str(data["reply_hindi"]).strip(), str(data.get("follow_up", "") or "").strip(),
                 ids, statuses, lst("missing_info"), lst("next_steps"), mode="ai")


def _ai_respond(history: list, facts: dict) -> Reply:
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=api_key())
    convo = "\n".join(f"{m['role']}: {m['content']}" for m in history[-8:])
    prompt = (f"SCHEMES:\n{json.dumps(ss.all_schemes(), ensure_ascii=False)}\n\n"
              f"USER_FACTS (True/False/None=unknown): {json.dumps(facts)}\n\nCONVERSATION:\n{convo}")
    resp = client.models.generate_content(
        model=model_name(), contents=prompt,
        config=types.GenerateContentConfig(system_instruction=SYSTEM, temperature=0.2,
                                           response_mime_type="application/json"))
    return validate(json.loads(_strip(resp.text)))


def _demo_respond(history: list, facts: dict, notice: str = "") -> Reply:
    user_msgs = [m["content"] for m in history if m["role"] == "user"]
    matches = ss.match_schemes(" ".join(user_msgs))
    if not matches:
        return Reply("माफ़ कीजिए, मेरे पास अभी इस समस्या से जुड़ी योजना की जानकारी नहीं है। "
                     "कृपया सरकारी पोर्टल myScheme पर खोजें: " + ss.portal()["url"],
                     follow_up="क्या आप अपनी समस्या थोड़ा और बता सकते हैं?", mode="demo", notice=notice)
    top, turn = matches[0], len(user_msgs) - 1
    qs = top["follow_up_questions"]
    follow = qs[turn] if turn < len(qs) else ""
    statuses = {s["id"]: ss.assess(s["id"], facts) for s in matches}
    text = (f"आपकी बात से **{top['name']}** आपके काम की हो सकती है। यह पक्का नहीं है कि आप पात्र हैं — "
            "इसका फ़ैसला संबंधित सरकारी विभाग करता है। नीचे योजना की जानकारी देखें।")
    return Reply(text, follow, [s["id"] for s in matches], statuses, mode="demo", notice=notice)


def respond(history: list, facts: dict | None = None) -> Reply:
    facts = facts or {}
    if not ai_available():
        return _demo_respond(history, facts, "डेमो मोड: API कुंजी सेट नहीं है, इसलिए यह AI नहीं बल्कि सीमित नियम-आधारित जवाब है।")
    try:
        return _ai_respond(history, facts)
    except Exception as e:  # network, quota, bad JSON ...
        return _demo_respond(history, facts, f"AI सेवा उपलब्ध नहीं ({type(e).__name__}). यह AI नहीं, सीमित डेमो जवाब है।")
