# Twiggy Genie AI Agent

Food-ordering AI concierge built with **FastAPI**, **Streamlit**, and **Supabase**, combining deterministic Layer 1 safety guardrails with Layer 2 voice and localization support.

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

# Start API
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# In a second terminal, start Streamlit
streamlit run ui.py