# Twiggy Genie AI Agent

Food-ordering AI concierge built with **FastAPI**, **Streamlit**, and **Supabase**, combining deterministic Layer 1 safety guardrails with Layer 2 voice and localization support.

Like Demo: Restaurant finding and navigation; use a food-ordering workflow with strict dietary and allergen checks.

---

## Architecture & Key Modules

```text
app/genie.py    — Intent routing, diet/allergen filtering, negated-allergen guards, off-topic/garbled-input
                  rejection, exact-name dish ranking, confirm_before_order, and high-value confirmation
                  (₹2,000 threshold plus bulk/office heuristic).

app/tools.py
app/cart.py     — Catalog queries, is_open closed-restaurant enforcement, ETA calculation, and cart/order flow.

app/guardrails.py — Prompt-injection sanitization so restaurant descriptions stay strictly out of instructions.

app/voice.py    — Multi-decoder STT (faster-whisper with av.open metadata_errors compatibility shim, whisper
                  fallback, and WAV-guarded SpeechRecognition) plus pyttsx3 WAV synthesis.

app/main.py     — FastAPI endpoints: /health, /chat, /voice/chat, /restaurants/{id}/menu, /cart, /eval/run.

ui.py           — Streamlit operator/demo interface with voice upload/recording, fallback transcript input,
                  and order confirmation controls.

scripts/ingest_twiggy.py
sql/001_twiggy_schema.sql — Idempotent Supabase ingestion preserving R001–R120, D0001–D3000,
                           and 40 eval_intents records.
```

---

## Setup & Local Run (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

### Start the API

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Start Streamlit in a second terminal

```powershell
streamlit run ui.py
```

---

## Environment Variables

```dotenv
SUPABASE_URL         = https://your-project.supabase.co
SUPABASE_KEY         = your publishable/anon key for non-privileged reads
SUPABASE_SECRET_KEY  = your server-only key (never expose in frontend code)
BACKEND_URL          = http://127.0.0.1:8000
APP_ENV              = dev
```

---

## Test Logins / Profiles

```text
No authentication login wall is required.

Test directly through profile parameters:

  city       — User location or restaurant region
  diet       — vegetarian, vegan, eggetarian, or non-vegetarian
  allergens  — Optional allergen exclusions
  budget     — Optional spending limit
  strict_nonveg_only — Restrict results to explicitly non-vegetarian dishes
```

---

## Feature Status & Known Limitations

```text
COMPLETED
  ✓ Supabase schema and ingestion: R001–R120, D0001–D3000, 40 eval_intents
  ✓ Deterministic diet, allergen, and closed-restaurant guards
  ✓ Prompt-injection sanitization and exact-name dish ranking
  ✓ ₹2,000 confirmation gate
  ✓ 30/30 evaluation baseline
  ✓ Voice STT/TTS seam with fallback

LIMITATIONS / TRADE-OFFS
  • Carts, orders, and audit logs are in-memory and reset on restart
  • Cloud Linux STT/TTS may require fallback transcripts
  • qty >= 10 or "office" triggers extra confirmation alongside ₹2,000
```

---

## Verification

```powershell
python -m scripts.run_eval
python -m scripts.smoke_all
```

---

## AI Usage Log

```text
Used AI assistance for scaffolding, guardrail/ranking reviews, and documentation.
All changes were manually verified against scripts.run_eval (30/30) and scripts.smoke_all.
```
