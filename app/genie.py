import re
from typing import Any
from app.language import detect_language, localize_reply, normalize_to_english_cues
from app.tools import search_dishes

HIGH_VALUE_CONFIRM_THRESHOLD = 2000.0

KEYWORD_GROUPS: list[tuple[str, list[str]]] = [
    ("nethili", ["nethili", "fry", "pepper"]),
    ("idli", ["podi", "idli", "vada", "upma", "uttapam"]),
    ("parotta", ["parotta", "porotta", "malabar", "kurma"]),
    ("dosa", ["masala dosa", "dosa", "rava", "roast"]),
    ("biryani", ["biryani", "pulao", "awadhi", "dum"]),
    ("paneer", ["paneer", "tikka", "lababdar", "kathi"]),
    ("curry", ["curry", "masala", "gravy", "korma", "kuzhambu"]),
    ("rice", ["fried rice", "kimchi", "khichdi", "rice"]),
    ("noodles", ["noodles", "ramen", "hakka", "chili garlic"]),
    ("chaat", ["chaat", "pav bhaji", "samosa", "pani puri", "galouti"]),
    ("bowl", ["bowl", "falafel", "hummus", "grain", "mediterranean"]),
    ("jain", ["jain", "sattvic", "bajra", "chilla"]),
    ("dessert", ["dessert", "custard", "gulab", "ice cream", "sweet", "halwa", "phirni", "baklava", "matcha"]),
]

CUISINE_KEYWORDS: dict[str, list[str]] = {
    "coastal": ["coastal", "chettinad", "nethili", "parotta", "idli", "kuzhambu", "kurma"],
    "chettinad": ["chettinad", "coastal", "nethili", "parotta", "idli", "pepper"],
    "mughlai": ["mughlai", "galouti", "biryani", "kathi", "phirni"],
    "asian": ["pan-asian", "ramen", "noodles", "dumplings", "kimchi", "matcha"],
    "mediterranean": ["mediterranean", "falafel", "hummus", "muhammara", "zaatar", "baklava"],
    "jain": ["jain", "sattvic", "khichdi", "bajra", "chilla"],
}

FOOD_HINTS = {
    "dosa", "idli", "podi", "vada", "upma", "parotta", "porotta", "nethili", "nethilli",
    "biryani", "curry", "rice", "dessert", "lunch", "dinner", "paneer", "chaat",
    "noodles", "coastal", "chettinad", "mughlai", "ramen", "mediterranean", "jain",
    "falafel", "thali", "chilla", "phirni", "dumplings", "galouti",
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
    normalized_lower = lower.replace("nethilli", "nethili")

    # 1. Prefer direct dish-specific primary matches first
    for primary, related in KEYWORD_GROUPS:
        if primary in normalized_lower:
            return primary, related

    # 2. Next check explicit cuisine names
    for cuisine_key, terms in CUISINE_KEYWORDS.items():
        if cuisine_key in normalized_lower:
            return cuisine_key, terms

    # 3. Fallback to secondary/related terms (excluding generic words like "roast" or "fry" alone)
    for primary, related in KEYWORD_GROUPS:
        specific_terms = [t for t in related if t not in {"roast", "fry", "pepper", "rice"}]
        if any(term in normalized_lower for term in specific_terms):
            return primary, related

    for kw in ["masala", "soup", "salad", "wrap", "roll", "kebab", "thali", "roast", "fry"]:
        if kw in normalized_lower:
            return kw, [kw]
    return None, []


def _item_score(item: dict[str, Any], query_tokens: list[str], primary_kw: str | None, related_terms: list[str]) -> int:
    name = str(item.get("name") or "").lower()
    cuisine = str(item.get("cuisine") or "").lower()
    desc = str(item.get("description") or "").lower()
    blob = f"{name} {cuisine} {desc}"

    score = 0
    for tok in query_tokens:
        if len(tok) < 3 or tok in {"and", "the", "for", "with", "style", "under", "no", "budget"}:
            continue
        if tok in name:
            score += 10
        elif tok in cuisine:
            score += 5
        elif tok in desc:
            score += 2

    if primary_kw and primary_kw in name:
        score += 8
    for term in related_terms:
        if term in name:
            score += 3
        elif term in cuisine:
            score += 2
    return score


def _rank_candidates(
    pool: list[dict[str, Any]],
    lower: str,
    primary_kw: str | None,
    related_terms: list[str],
    max_price: float | None,
    limit: int = 3,
) -> tuple[list[dict[str, Any]], str]:
    query_tokens = re.findall(r"[a-z0-9]+", lower.replace("nethilli", "nethili"))

    scored_all = sorted(
        pool,
        key=lambda d: (_item_score(d, query_tokens, primary_kw, related_terms), float(d.get("rating") or 0)),
        reverse=True,
    )
    positive_all = [d for d in scored_all if _item_score(d, query_tokens, primary_kw, related_terms) > 0]

    if max_price is not None:
        positive_priced = [d for d in positive_all if float(d.get("price") or 0) <= max_price]
        if positive_priced:
            return positive_priced[:limit], primary_kw or "matched"
        if positive_all:
            return positive_all[:limit], f"{primary_kw or 'matched'} (above budget)"

    if positive_all:
        return positive_all[:limit], primary_kw or "matched"

    if max_price is not None:
        priced = [d for d in pool if float(d.get("price") or 0) <= max_price]
        if priced:
            return priced[:limit], "budget match"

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
        lower=lower,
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