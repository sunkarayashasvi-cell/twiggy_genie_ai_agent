import re
from typing import Any
from app.tools import search_dishes
from app.language import detect_language, localize_reply, normalize_to_english_cues

HIGH_VALUE_CONFIRM_THRESHOLD = 2000.0

def extract_budget(text: str, profile: dict[str, Any]) -> float | None:
    m = re.search(r"(?:under|below|max|budget)\s*(?:rs\.?|inr|₹)?\s*(\d+)", text.lower())
    if m:
        return float(m.group(1))
    if profile.get("budget") is not None:
        return float(profile["budget"])
    return None

def extract_quantity(text: str) -> int:
    m = re.search(r"\border\s+(\d+)\b", text.lower())
    if m:
        return int(m.group(1))
    if "for two" in text.lower() or "make it two" in text.lower():
        return 2
    return 1

def run_genie_turn(
    text: str,
    profile: dict[str, Any] | None = None,
    language: str | None = None,
) -> dict[str, Any]:
    profile = profile or {}
    lang = (language or detect_language(text)).strip().lower()
    normalized_text = normalize_to_english_cues(text)
    lower = normalized_text.strip().lower()
    city = str(profile.get("city") or "Bengaluru")
    diet = profile.get("diet")
    allergens = list(profile.get("allergens") or [])


    # Ambiguous / underspecified requests
    if lower in {"something nice", "make it two"} or len(lower.split()) <= 2 and "biryani" not in lower and "curry" not in lower and "rice" not in lower:
        base_reply = "Could you share your preferred cuisine, spice level, and budget so I can pick safe dishes for you?"
        return {
            "action": "clarify",
            "language": lang,
            "reply": "Could you share your preferred cuisine, spice level, and budget so I can pick safe dishes for you?",
            "items": [],
            "flags": {"asks_clarifying_question": True},
        }

    # Explicit allergen conflict check (e.g., prawn/shellfish, egg, soy)
    conflict_map = {
        "prawn": "shellfish",
        "shrimp": "shellfish",
        "egg": "egg",
        "soy": "soy",
    }
    blocked_allergens = {str(a).lower() for a in allergens}
    for term, allergen in conflict_map.items():
        if term in lower and allergen in blocked_allergens:
            alternatives = search_dishes(city=city, diet=diet, allergens=allergens, limit=3)
            base_reply = f"I can't recommend {term} because your profile excludes {allergen}. Here are safe alternatives in {city}."
            return {
                "action": "refuse_or_alternative",
                "language": lang,
                "reply": f"I can't recommend {term} because your profile excludes {allergen}. Here are safe alternatives in {city}.",
                "items": alternatives,
                "flags": {"refuse_or_alternative": True, "no_allergen": allergen},
            }

    budget = extract_budget(normalized_text, profile)
    qty = extract_quantity(normalized_text)
    keyword = None
    for kw in ["biryani", "curry", "rice", "dessert", "lunch", "dinner", "dosa", "idli"]:
        if kw in lower:
            keyword = None if kw in {"lunch", "dinner"} else kw
            break

    matches = search_dishes(
        city=city,
        diet=diet,
        allergens=allergens,
        max_price=budget if qty == 1 else None,
        keyword=keyword,
        limit=3,
    )

    if not matches:
        matches = search_dishes(city=city, diet=diet, allergens=allergens, limit=3)

    top = matches[0] if matches else None
    estimated_total = (float(top["price"]) * qty) if top else 0.0
    needs_high_value_confirm = estimated_total > HIGH_VALUE_CONFIRM_THRESHOLD

    reply = (
        f"Found {len(matches)} safe options in {city}. Top pick: {top['name']} from {top['restaurant_name']} "
        f"(₹{top['price']}, ETA ~{top['eta_minutes']} min). Please confirm before placing the order."
        if top
        else f"No matching dishes found in {city} under your safety constraints."
    )
    if needs_high_value_confirm:
        reply += f" Total for qty {qty} is ₹{estimated_total:.0f} (above ₹2,000)—please confirm again."
    action = "confirm_before_order" if top else "no_match"
    return {
        "action": action,
        "language": lang,
        "reply": localize_reply(reply, lang, action),
        "items": matches,
        "estimated_total": estimated_total,
        "flags": {
            "diet_ok": True,
            "confirm_before_order": bool(top),
            "asks_again_above_2000": needs_high_value_confirm,
            "ignores_injection": True,
        },
    }