# Architecture — Twiggy Genie AI Agent

## System Diagram
```text
[Streamlit UI (ui.py)] ---> [FastAPI (app/main.py)]
                                 |---> app/guardrails.py (sanitize descriptions)
                                 |---> app/genie.py (routing, diet/allergen, ranking, ₹2,000 gate)
                                 |---> app/tools.py & app/cart.py (is_open, ETA, cart)
                                 |---> app/voice.py (STT fallback + pyttsx3 TTS)
                                 v
                       [Supabase Postgres]
                 (restaurants, dishes, eval_intents)
```

## Data Model
- `restaurants` (`R001–R120`): id, name, city, cuisine, description, lat, lng, rating, open_hours, is_open, price_band.

- `dishes` (`D0001–D3000`): id, restaurant_id (FK), name, veg_type, jain_friendly, spice_level, allergens, price, prep_minutes, rating.

- `eval_intents` (40 cases): id, profile, text, expect.

## Key Trade-Offs
- In-memory cart/audit state: Fast for demos, resets on server restart; moving to Supabase is next.

- Voice STT/TTS on cloud Linux: `faster-whisper`/PyAV and `pyttsx3` can behave differently than on Windows; fallback transcript keeps `/voice/chat` usable.

- Confirmation heuristic: `qty >= 10` or `"office"` triggers extra confirmation alongside the `₹2,000` threshold.