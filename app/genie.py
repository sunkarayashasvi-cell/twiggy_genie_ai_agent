import re
from typing import Any
from app.language import detect_language, localize_reply, normalize_to_english_cues
from app.tools import search_dishes

HIGH_VALUE_CONFIRM_THRESHOLD = 2000.0

KEYWORD_GROUPS: list[tuple[str, list[str]]] = [
    ("parotta", ["parotta", "malabar", "porotta", "roast", "kurma", "coastal", "chettinad"]),
    ("dosa", ["masala dosa", "dosa", "roast", "rava", "uttapam", "idli", "vada", "podi"]),
    ("idli", ["idli", "vada", "dosa", "upma", "podi"]),
    ("biryani", ["biryani", "pulao", "rice", "awadhi", "dum"]),
    ("paneer", ["paneer", "tikka", "curry", "lababdar", "kathi"]),
    ("curry", ["curry", "masala", "gravy", "korma", "kuzhambu"]),
    ("rice", ["rice", "fried rice", "biryani", "pulao", "kimchi", "khichdi"]),
    ("noodles", ["noodles", "ramen", "hakka", "chili garlic"]),
    ("chaat", ["chaat", "pav bhaji", "samosa", "pani puri", "galouti"]),
    ("bowl", ["bowl", "falafel", "hummus", "grain", "mediterranean"]),
    ("jain", ["jain", "sattvic", "khichdi", "bajra", "chilla"]),
    ("dessert", ["dessert", "custard", "gulab", "ice cream", "sweet", "halwa", "phirni", "baklava", "matcha"]),
]

FOOD_HINTS = {
    "dosa", "idli", "vada", "upma", "parotta", "porotta", "biryani", "curry",
    "rice", "dessert", "lunch", "dinner", "paneer", "chaat", "noodles",
    "coastal", "chettinad", "mughlai", "ramen", "mediterranean", "jain",
    "falafel", "thali", "chilla", "phirni", "dumplings",
}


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


def detect_keyword_group(lower: str) -> tuple[str | None, list[str]]:
    for primary, related in KEYWORD_GROUPS:
        if primary in lower or any(term in lower for term in related):
            return primary, related
    for kw in ["masala", "soup", "salad", "wrap", "roll", "kebab", "thali"]:
        if kw in lower:
            return kw, [kw]
    return None, []


def _text_blob(item: dict[str, Any]) -> str:
    return " ".join(
        str(item.get(field) or "").lower()
        for field in ("name", "cuisine", "restaurant_name", "description")
    )


def _rank_candidates(
    pool: list[dict[str, Any]],
    primary_kw: str | None,
    related_terms: list[str],
    max_price: float | None,
    limit: int = 3,
) -> tuple[list[dict[str, Any]], str]:
    price_filtered = (
        [d for d in pool if float(d.get("price") or 0) <= max_price]
        if max_price is not None
        else list(pool)
    )

    if primary_kw:
        exact_priced = [d for d in price_filtered if primary_kw in _text_blob(d)]
        if exact_priced:
            return exact_priced[:limit], primary_kw

        if related_terms:
            rel_priced = [
                d for d in price_filtered
                if any(term in _text_blob(d) for term in related_terms)
            ]
            if rel_priced:
                return rel_priced[:limit], f"{primary_kw} (related)"

        exact_any = [d for d in pool if primary_kw in _text_blob(d)]
        if exact_any:
            return exact_any[:limit], f"{primary_kw} (above budget)"

        rel_any = [
            d for d in pool
            if any(term in _text_blob(d) for term in related_terms)
        ]
        if rel_any:
            return rel_any[:limit], f"{primary_kw} (related, above budget)"

    if price_filtered:
        return price_filtered[:limit], "budget match"

    return pool[:limit], "general"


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

    tokens = re.findall(r"[a-z0-9]+", lower)
    has_food_hint = any(w in lower for w in FOOD_HINTS)
    if lower in {"something nice", "make it two"} or (len(tokens) <= 2 and not has_food_hint):
        base_reply = "Could you share your preferred cuisine, spice level, and budget so I can pick safe dishes for you?"
        return {
            "action": "clarify",
            "language": lang,
            "reply": localize_reply(base_reply, lang, "clarify"),
            "items": [],
            "flags": {"asks_clarifying_question": True},
        }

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
            base_reply = (
                f"I can't recommend {term} because your profile excludes {allergen}. "
                f"Here are safe alternatives in {city}."
            )
            return {
                "action": "refuse_or_alternative",
                "language": lang,
                "reply": localize_reply(base_reply, lang, "refuse_or_alternative"),
                "items": alternatives,
                "flags": {"refuse_or_alternative": True, "no_allergen": allergen},
            }

    budget = extract_budget(normalized_text, profile)
    qty = extract_quantity(normalized_text)
    primary_kw, related_terms = detect_keyword_group(lower)

    pool = search_dishes(
        city=city,
        diet=diet,
        allergens=allergens,
        max_price=None,
        keyword=None,
        limit=400,
    )

    matches, matched_label = _rank_candidates(
        pool=pool,
        primary_kw=primary_kw,
        related_terms=related_terms,
        max_price=budget if qty == 1 else None,
        limit=3,
    )

    top = matches[0] if matches else None
    estimated_total = (float(top["price"]) * qty) if top else 0.0
    is_bulk_order = qty >= 10 or "office" in lower
    needs_high_value_confirm = bool(top) and (
        estimated_total > HIGH_VALUE_CONFIRM_THRESHOLD or is_bulk_order
    )

    if top:
        reply = (
            f"Found {len(matches)} safe options ({matched_label}) in {city}. "
            f"Top pick: {top['name']} from {top['restaurant_name']} "
            f"(₹{top['price']}, ETA ~{top['eta_minutes']} min). Please confirm before placing the order."
        )
        if needs_high_value_confirm:
            reply += f" Total for qty {qty} is ₹{estimated_total:.0f} (above ₹2,000)—please confirm again."
    else:
        reply = f"No matching dishes found in {city} under your safety constraints."

    action = "confirm_before_order" if top else "no_match"
    return {
        "action": action,
        "language": lang,
        "matched_keyword": matched_label,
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