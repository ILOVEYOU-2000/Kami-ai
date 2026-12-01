# KAMI.AI — Hindi government-scheme assistant (hackathon demo)

Tagline: *आपकी समस्या, सरकारी मदद का सही रास्ता।*
Describe a problem in Hindi (type or speak); KAMI.AI suggests *potentially* relevant schemes (PM-KISAN, PMFBY) with official links. It never guarantees eligibility and never submits applications.

## Run on Windows (PowerShell)
```powershell
cd kami-ai
python -m venv .venv
.\.venv\Scripts\Activate.ps1      # if blocked: Set-ExecutionPolicy -Scope Process Bypass
pip install -r requirements.txt
streamlit run app.py
```
Opens at http://localhost:8501.

## Demo mode (no API key)
Just run the commands above. A yellow "डेमो मोड" banner appears; answers are limited rule-based, labeled as not AI.

## AI mode (Gemini)
```powershell
Copy-Item .env.example .env
notepad .env        # put your key from https://aistudio.google.com/apikey ; optionally change GEMINI_MODEL
streamlit run app.py
```
`.env` is git-ignored. Never commit keys. On Streamlit Cloud use *Secrets* instead.
If the model name is rejected, set `GEMINI_MODEL` to one your key can access; the app shows the error and falls back to labeled demo mode.

## Tests
```powershell
python -m unittest discover -s tests -t .
```

## Data accuracy
`data/schemes.json` holds the knowledge base. Benefit amount, premium rates, the 72-hour loss-reporting rule and helplines came from public sources found on 2026-10-23, mostly secondary; exclusion lists, PMFBY documents and deadlines are NOT verified and are marked so. **Before the demo, open pmkisan.gov.in and pmfby.gov.in and confirm every field**, then update `last_verified`.

## Voice limits
Speech recognition (Chrome/Edge, needs internet + mic permission) and Hindi voices (installed on the device) vary. Firefox lacks speech recognition; typing always works.

## Deployment
Streamlit Community Cloud (push to GitHub, add `GEMINI_API_KEY` in Secrets), or any VM/Docker running `streamlit run app.py`. Microphone needs HTTPS (localhost is fine).

## Future: phone calls (not implemented)
Inbound number via an Indian provider (e.g. Exotel — check availability/pricing) → webhook/streaming service → Hindi STT → `ai_service.respond()` (same engine) → Hindi TTS → audio back to caller. Needs per-call conversation state, silence timeouts, barge-in handling and disconnect cleanup. Keep `ai_service.respond(history, facts)` provider-independent.
