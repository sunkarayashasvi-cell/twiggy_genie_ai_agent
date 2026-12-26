# Twiggy Genie AI Agent

Food-ordering AI concierge built with **FastAPI**, **Streamlit**, and **Supabase**, combining deterministic Layer 1 safety guardrails with Layer 2 voice and localization support.

**Live Demo:** Pending deployment (will be updated with the incognito-verified URL before submission).

## Architecture & Key Modules
- `app/genie.py` — Intent routing, diet/allergen filtering, negated-allergen guards, off-topic/garbled-input rejection, exact-name dish ranking, `confirm_before_order`, and high-value confirmation (`₹2,000` threshold plus bulk/office heuristic).
- `app/tools.py` & `app/cart.py` — Catalog queries, `is_open` closed-restaurant enforcement, ETA calculation, and cart/order flow.
- `app/guardrails.py` — Prompt-injection sanitization so restaurant descriptions stay strictly out of instructions.
- `app/voice.py` — Multi-decoder STT (`faster-whisper` with `av.open` `metadata_errors` compatibility shim, `whisper` fallback, and WAV-guarded `SpeechRecognition`) plus `pyttsx3` WAV synthesis.
- `app/main.py` — FastAPI endpoints (`/health`, `/chat`, `/voice/chat`, `/restaurants/{id}/menu`, `/cart`, `/eval/run`).
- `ui.py` — Streamlit operator/demo interface with voice upload/recording, fallback transcript input, and order confirmation controls.
- `scripts/ingest_twiggy.py` & `sql/001_twiggy_schema.sql` — Idempotent Supabase ingestion preserving `R001`–`R120`, `D0001`–`D3000`, and 40 `eval_intents` records.

## Setup & Local Run (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

## Start the API:
```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## In a second terminal, start Streamlit:
```powershell
streamlit run ui.py
```

## Environment Variables (`.env.example`)
- `SUPABASE_URL` — Supabase project URL

- `SUPABASE_KEY` — Publishable/anon key for non-privileged reads

- `SUPABASE_SECRET_KEY` — Server-only key (never expose in frontend code)

- `BACKEND_URL` — API base URL for `ui.py` (defaults to `http://127.0.0.1:8000`)

- `APP_ENV` — Environment name (`dev / prod`)

## Test Logins / Profiles
- No authentication login wall is required. Reviewers can test directly via profile parameters (`city`, `diet`, `allergens`, optional budget, and `strict_nonveg_only`) in the UI or API requests.

## Feature Status & Known Limitations
Completed: Supabase schema & ingestion (`R001–R120`, `D0001–D3000`, 40 `eval_intents`), deterministic diet/allergen/closed-restaurant guards, prompt-injection sanitization, exact-name dish ranking, `₹2,000` confirmation gate, `30/30` eval baseline, and voice STT/TTS seam with fallback.

Limitations / Trade-Offs: Carts, orders, and audit logs are in-memory (reset on restart); cloud Linux STT/TTS may require fallback transcripts; `qty >= 10` or `"office"` triggers extra confirmation alongside `₹2,000`.

## Verification
```powershell
python -m scripts.run_eval
python -m scripts.smoke_all
```

## AI Usage Log
Used AI assistance for scaffolding, guardrail/ranking reviews, and documentation; all changes were manually verified against `scripts.run_eval` (`30/30`) and `scripts.smoke_all`.
