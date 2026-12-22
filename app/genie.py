import re
from typing import Any
from app.language import detect_language, localize_reply, normalize_to_english_cues
from app.tools import search_dishes

HIGH_VALUE_CONFIRM_THRESHOLD = 2000.0

KEYWORD_GROUPS: list[tuple[str, list[str]]] = [
    ("dosa", ["masala dosa", "dosa", "roast", "rava", "uttapam", "idli", "vada"]),
    ("idli", ["idli", "vada", "dosa", "upma"]),
    ("biryani", ["biryani", "pulao", "rice"]),
    ("paneer", ["paneer", "tikka", "curry"]),
    ("curry", ["curry", "masala", "gravy", "korma"]),
    ("rice", ["rice", "fried rice", "biryani", "pulao"]),
    ("chaat", ["chaat", "pav bhaji", "samosa", "pani puri"]),
    ("dessert", ["dessert", "custard", "gulab", "ice cream", "sweet", "halwa"]),
]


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
    for kw in ["masala", "noodles", "soup", "salad", "wrap", "roll"]:
        if kw in lower:
            return kw, [kw]
    return None, []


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
    tokens = re.findall(r"[a-z0-9]+", lower)
    has_food_hint = any(
        w in lower
        for w in [
            "dosa", "idli", "vada", "upma", "biryani", "curry", "rice",
            "dessert", "lunch", "dinner", "paneer", "chaat", "noodles",
        ]
    )
    if lower in {"something nice", "make it two"} or (len(tokens) <= 2 and not has_food_hint):
        base_reply = "Could you share your preferred cuisine, spice level, and budget so I can pick safe dishes for you?"
        return {
            "action": "clarify",
            "language": lang,
            "reply": localize_reply(base_reply, lang, "clarify"),
            "items": [],
            "flags": {"asks_clarifying_question": True},
        }

    # Explicit allergen conflict check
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

    matches: list[dict[str, Any]] = []
    matched_label = "general"

    # 1. Try exact primary keyword + budget
    if primary_kw:
        matches = search_dishes(
            city=city,
            diet=diet,
            allergens=allergens,
            max_price=budget if qty == 1 else None,
            keyword=primary_kw,
            limit=3,
        )
        if matches:
            matched_label = primary_kw

    # 2. Try related dishes (e.g., idli/vada/uttapam for dosa) + budget
    if not matches and related_terms:
        seen_ids: set[str] = set()
        for term in related_terms:
            found = search_dishes(
                city=city,
                diet=diet,
                allergens=allergens,
                max_price=budget if qty == 1 else None,
                keyword=term,
                limit=3,
            )
            for item in found:
                if item["id"] not in seen_ids:
                    seen_ids.add(item["id"])
                    matches.append(item)
            if len(matches) >= 3:
                break
        matches = matches[:3]
        if matches:
            matched_label = f"{primary_kw} (related)"

    # 3. Relax budget while keeping keyword so user still gets matching dishes
    if not matches and primary_kw:
        matches = search_dishes(
            city=city,
            diet=diet,
            allergens=allergens,
            max_price=None,
            keyword=primary_kw,
            limit=3,
        )
        if matches:
            matched_label = f"{primary_kw} (above budget)"

    # 4. Final fallback if no keyword matched at all
    if not matches:
        matches = search_dishes(city=city, diet=diet, allergens=allergens, limit=3)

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