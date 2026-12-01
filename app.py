"""KAMI.AI — Hindi AI assistant for government schemes. Run: streamlit run app.py"""
import json, time
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from services import ai_service as ai, scheme_service as ss

st.set_page_config(page_title="KAMI.AI", page_icon="🌾", layout="centered")
st.markdown("""<style>
html, body, [class*="css"] { font-size: 20px; }
.stButton > button, .stFormSubmitButton > button { font-size: 22px; padding: 0.7em 1.2em; border-radius: 12px; width: 100%; }
textarea { font-size: 22px !important; }
.hero { background: #14532d; color: #fff; padding: 1.2rem 1.4rem; border-radius: 16px; margin-bottom: 1rem; }
.hero h1 { color: #fff; margin: 0; font-size: 2.2rem; } .hero p { margin: .3rem 0 0; font-size: 1.15rem; }
.warn { background: #fff7e6; border-left: 6px solid #d97706; padding: .7rem 1rem; border-radius: 8px; color: #1f1f1f; }
</style>""", unsafe_allow_html=True)

S = st.session_state
S.setdefault("messages", [])
S.setdefault("reply", None)

TRI = {"पता नहीं": None, "हाँ": True, "नहीं": False}
with st.sidebar:
    st.header("थोड़ी जानकारी (वैकल्पिक)")
    st.caption("सिर्फ़ हाँ/नहीं। आधार, बैंक नंबर या OTP यहाँ न डालें।")
    facts = {
        "is_farmer": TRI[st.radio("क्या आप किसान हैं?", list(TRI), horizontal=True)],
        "owns_land": TRI[st.radio("क्या परिवार के नाम खेती की ज़मीन है?", list(TRI), horizontal=True)],
        "insured": TRI[st.radio("क्या फसल का बीमा कराया था?", list(TRI), horizontal=True)],
    }
    if st.button("🔄 नई बातचीत"):
        S.messages, S.reply = [], None
        st.rerun()

st.markdown('<div class="hero"><h1>🌾 KAMI.AI</h1><p>आपकी समस्या, सरकारी मदद का सही रास्ता।</p></div>', unsafe_allow_html=True)
if ai.ai_available():
    st.success(f"AI मोड चालू (मॉडल: {ai.model_name()})")
else:
    st.warning("⚠️ डेमो मोड: API कुंजी सेट नहीं है। जवाब असली AI से नहीं, सीमित नियमों से बन रहे हैं।")
st.markdown('<div class="warn">⚠️ यह सिर्फ़ मार्गदर्शन है। पात्रता और मंज़ूरी का अंतिम फ़ैसला संबंधित सरकारी विभाग करता है। '
            'हम सरकारी डेटाबेस से आपकी पात्रता नहीं जाँचते और कोई आवेदन जमा नहीं करते।</div>', unsafe_allow_html=True)

MIC_HTML = """
<div style="font-family:sans-serif">
<button id="m" style="font-size:22px;padding:14px 22px;border-radius:12px;border:0;background:#14532d;color:#fff;width:100%">🎤 बोलकर बताएँ</button>
<p id="s" style="font-size:16px;color:#333;margin:8px 0 0"></p></div>
<script>
const b=document.getElementById('m'),s=document.getElementById('s');
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
if(!SR){b.disabled=true;b.style.opacity=.5;s.textContent='इस ब्राउज़र में आवाज़ से लिखना उपलब्ध नहीं है। कृपया Chrome/Edge आज़माएँ, या नीचे टाइप करें।';}
else{const r=new SR();r.lang='hi-IN';r.interimResults=false;
b.onclick=()=>{s.textContent='सुन रहा हूँ… बोलिए';try{r.start()}catch(e){}};
r.onresult=e=>{const t=e.results[0][0].transcript;s.textContent='सुना: '+t+' (नीचे ठीक करके भेजें)';
 try{const ta=window.parent.document.querySelector('textarea[aria-label="आपकी समस्या"]');
 const set=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;
 set.call(ta,t);ta.dispatchEvent(new Event('input',{bubbles:true}));}catch(err){s.textContent='सुना: '+t+' — कृपया इसे नीचे बॉक्स में लिख दें।';}};
r.onerror=e=>{s.textContent=(e.error==='not-allowed')?'माइक्रोफ़ोन की अनुमति नहीं मिली। ब्राउज़र सेटिंग में अनुमति दें, या टाइप करें।':'आवाज़ पहचान में दिक्कत ('+e.error+'). कृपया टाइप करें।';};}
</script>"""

TTS_HTML = """
<div style="font-family:sans-serif;display:flex;gap:10px">
<button id="p" style="flex:1;font-size:20px;padding:12px;border-radius:12px;border:0;background:#1d4ed8;color:#fff">🔊 सुनें</button>
<button id="x" style="flex:1;font-size:20px;padding:12px;border-radius:12px;border:0;background:#6b7280;color:#fff">⏹ रोकें</button></div>
<p id="n" style="font-size:15px;color:#333"></p>
<script>
const T=__TEXT__, n=document.getElementById('n');
if(!('speechSynthesis' in window)){n.textContent='इस ब्राउज़र में आवाज़ से सुनना उपलब्ध नहीं है।';}
document.getElementById('p').onclick=()=>{const u=new SpeechSynthesisUtterance(T);u.lang='hi-IN';
 const v=speechSynthesis.getVoices().find(v=>v.lang&&v.lang.toLowerCase().startsWith('hi'));
 if(v)u.voice=v;else n.textContent='इस डिवाइस पर हिंदी आवाज़ नहीं मिली; उच्चारण ठीक न हो सकता है।';
 speechSynthesis.cancel();speechSynthesis.speak(u);};
document.getElementById('x').onclick=()=>speechSynthesis.cancel();
</script>"""

tab_chat, tab_apply, tab_about = st.tabs(["💬 बात करें", "📝 आवेदन में मदद", "ℹ️ KAMI.AI के बारे में"])

with tab_chat:
    if not S.messages:
        st.info("नमस्ते! 🙏 मैं KAMI.AI हूँ। अपनी समस्या सरल हिंदी में बताइए — जैसे: “मेरी फसल बारिश से खराब हो गई है।”")
    for m in S.messages:
        with st.chat_message("user" if m["role"] == "user" else "assistant"):
            st.markdown(m["content"])

    components.html(MIC_HTML, height=110)
    with st.form("ask", clear_on_submit=True):
        text = st.text_area("आपकी समस्या", height=120, placeholder="यहाँ हिंदी में लिखें…")
        sent = st.form_submit_button("📨 भेजें")
    if sent and text.strip():
        S.messages.append({"role": "user", "content": text.strip()})
        with st.spinner("जवाब तैयार हो रहा है…"):
            r = ai.respond(S.messages, facts)
        reply_text = r.text + (f"\n\n**अगला सवाल:** {r.follow_up}" if r.follow_up else "")
        S.messages.append({"role": "assistant", "content": reply_text})
        S.reply = r
        st.rerun()

    r = S.reply
    if r:
        if r.notice:
            st.warning(r.notice)
        st.caption("🤖 असली AI जवाब" if r.mode == "ai" else "🧪 डेमो (नियम-आधारित) जवाब")
        components.html(TTS_HTML.replace("__TEXT__", json.dumps(S.messages[-1]["content"].replace("**", ""))), height=110)
        if r.missing_info:
            st.markdown("**अभी चाहिए जानकारी:** " + "; ".join(r.missing_info))
        if r.next_steps:
            st.markdown("**अगले कदम:**\n" + "\n".join(f"- {x}" for x in r.next_steps))
        for sid in r.scheme_ids:
            sc = ss.get_scheme(sid)
            if not sc:
                continue
            with st.expander(f"{sc['name']} — {ss.STATUS_LABELS[r.statuses.get(sid, ss.INSUFFICIENT)]}", expanded=len(r.scheme_ids) == 1):
                st.write(sc["purpose"])
                st.markdown("**लाभ**\n" + "\n".join(f"- {x}" for x in sc["benefits"]))
                st.markdown("**पात्रता शर्तें**\n" + "\n".join(f"- {x}" for x in sc["eligibility"]))
                st.markdown(f"**हेल्पलाइन:** {sc['helpline']}")
                st.caption(f"आख़िरी जाँच: {sc['last_verified']} · {sc['verification_level']}")
                st.link_button("🌐 आधिकारिक वेबसाइट", sc["official_source"])
        if not r.scheme_ids:
            st.link_button("🔎 myScheme पोर्टल पर खोजें", ss.portal()["url"])
        st.markdown("**क्या यह जवाब काम का था?**")
        c1, c2 = st.columns(2)
        for col, label, val in ((c1, "👍 हाँ", "up"), (c2, "👎 नहीं", "down")):
            if col.button(label, key=f"fb_{val}"):
                with open(Path("feedback.jsonl"), "a", encoding="utf-8") as f:  # no personal data stored
                    f.write(json.dumps({"ts": int(time.time()), "vote": val, "mode": r.mode}) + "\n")
                st.toast("धन्यवाद! 🙏")

with tab_apply:
    st.subheader("आवेदन में मदद")
    st.markdown('<div class="warn">यह <b>नमूना मार्गदर्शन</b> है — असली आवेदन नहीं। KAMI.AI कोई फ़ॉर्म जमा नहीं करता। '
                'आधार, बैंक खाता नंबर, पासवर्ड या OTP कभी यहाँ न डालें।</div>', unsafe_allow_html=True)
    names = {s["name"]: s for s in ss.all_schemes()}
    sc = names[st.selectbox("योजना चुनें", list(names))]
    st.markdown("### ✅ आपकी चेकलिस्ट")
    for i, item in enumerate(ss.checklist(sc)):
        st.checkbox(item, key=f"chk_{sc['id']}_{i}")
    if sc.get("required_documents_note"):
        st.info(sc["required_documents_note"])
    st.link_button("🌐 असली आवेदन: आधिकारिक वेबसाइट", sc["application_url"])

with tab_about:
    st.markdown(f"""
**KAMI.AI** आपकी हिंदी में कही बात समझकर संभावित सरकारी योजनाएँ बताता है।

- अभी जानकारी सिर्फ़ **PM-KISAN** और **PMFBY** की है। बाकी योजनाओं के लिए [myScheme]({ss.portal()['url']}) देखें।
- योजना की जानकारी सार्वजनिक स्रोतों से जुटाई गई है; हर योजना के साथ आख़िरी जाँच की तारीख और आधिकारिक लिंक दिया है। कृपया अंतिम पुष्टि आधिकारिक साइट से करें।
- **फ़ोन कॉल अभी उपलब्ध नहीं है** — यह भविष्य की योजना है (README देखें)।
- आवाज़ वाली सुविधाएँ आपके ब्राउज़र पर निर्भर हैं (Chrome/Edge पर सबसे अच्छी)।
""")
