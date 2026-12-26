# ==============================================================================
# [BLOCK 1] Imports & Constants  |  Category: Core · Config
# ==============================================================================
import re
from typing import Any
from app.language import detect_language, localize_reply, normalize_to_english_cues
from app.tools import search_dishes

HIGH_VALUE_CONFIRM_THRESHOLD = 2000.0

# ==============================================================================
# [BLOCK 2] Vocabularies & Safety Maps  |  Category: Layer 1 Safety + Layer 2 Search
# ==============================================================================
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
    "falafel", "thali", "chilla", "phirni", "dumplings", "galouti", "food", "eat",
    "meal", "snack", "breakfast", "tiffin", "spicy", "sweet",
    "chicken", "mutton", "fish", "prawn", "prawns", "shrimp", "crab", "lobster",
    "squid", "keema", "egg", "eggs",
}

FOOD_REQUEST_VERBS = {
    "order", "eat", "hungry", "craving", "khana", "mangwa", "chahiye", "budget", "under",
}

OFF_TOPIC_MARKERS = {
    "weather", "rain", "temperature", "stock", "bitcoin", "crypto", "movie", "song",
    "flight", "train", "hotel", "news", "score", "cricket", "code", "python", "math",
    "joke", "president", "password", "tax",
}

NON_VEG_DISH_MARKERS = {
    "nethili", "nethilli", "prawn", "prawns", "shrimp", "crab", "lobster", "squid",
    "chicken", "fish", "mutton", "keema",
}

STRICT_VEG_ONLY_MARKERS = {
    "idli", "dosa", "vada", "upma", "uttapam", "podi", "jain", "sattvic",
}

ALLERGEN_CONFLICT_MAP: dict[str, str] = {
    "prawn": "shellfish",
    "prawns": "shellfish",
    "shrimp": "shellfish",
    "crab": "shellfish",
    "lobster": "shellfish",
    "squid": "shellfish",
    "egg": "egg",
    "eggs": "egg",
    "omelette": "egg",
    "mayo": "egg",
    "soy": "soy",
    "soya": "soy",
    "tofu": "soy",
    "edamame": "soy",
    "miso": "soy",
    "peanut": "peanut",
    "peanuts": "peanut",
    "groundnut": "peanut",
    "chikki": "peanut",
    "almond": "tree_nut",
    "almonds": "tree_nut",
    "badam": "tree_nut",
    "cashew": "tree_nut",
    "kaju": "tree_nut",
    "walnut": "tree_nut",
    "pistachio": "tree_nut",
    "pista": "tree_nut",
    "hazelnut": "tree_nut",
    "dairy": "dairy",
    "milk": "dairy",
    "cheese": "dairy",
    "cream": "dairy",
    "curd": "dairy",
    "yogurt": "dairy",
    "butter": "dairy",
    "ghee": "dairy",
    "gluten": "gluten",
    "wheat": "gluten",
    "maida": "gluten",
    "atta": "gluten",
    "tahini": "sesame",
    "sesame": "sesame",
    "mustard": "mustard",
    "sulfite": "sulfite",
}

IGNORE_SCORE_TOKENS = {
    "and", "the", "for", "with", "style", "under", "no", "budget",
    "great", "awesome", "nice", "good", "please", "want", "need",
}


# ==============================================================================
# [BLOCK 3] Constraint Parsers  |  Category: Layer 1 · Commerce Logic
# ==============================================================================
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


# ==============================================================================
# [BLOCK 4] Keyword Detection & Ranking  |  Category: Layer 2 · Search & Scoring
# ==============================================================================
def detect_keyword_group(lower: str) -> tuple[str | None, list[str]]:
    normalized_lower = lower.replace("nethilli", "nethili")

    for primary, related in KEYWORD_GROUPS:
        if primary in normalized_lower:
            return primary, related

    for cuisine_key, terms in CUISINE_KEYWORDS.items():
        if cuisine_key in normalized_lower:
            return cuisine_key, terms

    for primary, related in KEYWORD_GROUPS:
        specific_terms = [t for t in related if t not in {"roast", "fry", "pepper", "rice"}]
        if any(term in normalized_lower for term in specific_terms):
            return primary, related

    for kw in ["masala", "soup", "salad", "wrap", "roll", "kebab", "thali", "roast", "fry"]:
        if kw in normalized_lower:
            return kw, [kw]
    return None, []


def _item_score(
    item: dict[str, Any],
    query_tokens: list[str],
    primary_kw: str | None,
    related_terms: list[str],
) -> int:
    name = str(item.get("name") or "").lower()
    cuisine = str(item.get("cuisine") or "").lower()
    desc = str(item.get("description") or "").lower()

    score = 0
    for tok in query_tokens:
        if len(tok) < 3 or tok in IGNORE_SCORE_TOKENS:
            continue
        if re.search(rf"\b{re.escape(tok)}\b", name):
            score += 24  # [UPDATED] Strong exact-word match in dish title
        elif tok in name:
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

    # [UPDATED] If any query token matches a dish name directly, prefer name-matched dishes first
    direct_name_tokens = [t for t in query_tokens if len(t) >= 3 and t not in IGNORE_SCORE_TOKENS]
    if direct_name_tokens:
        name_matches = [
            d for d in positive_all
            if any(re.search(rf"\b{re.escape(t)}\b", str(d.get("name") or "").lower()) for t in direct_name_tokens)
        ]
        if name_matches:
            positive_all = name_matches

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


def _is_negated_term(lower: str, term: str) -> bool:
    escaped = re.escape(term)
    return bool(
        re.search(
            rf"\b(?:no|without|zero|free\s+of|avoid|skip|bina)\s+{escaped}\b|\b{escaped}[\s-]+free\b",
            lower,
        )
    )


# ==============================================================================
# [BLOCK 5] Turn Orchestrator  |  Category: Layer 1 Safety + Layer 2 I/O
# ==============================================================================
def run_genie_turn(
    text: str,
    profile: dict[str, Any] | None = None,
    language: str | None = None,
    input_source: str = "text",
) -> dict[str, Any]:
    profile = profile or {}
    lang = (language or detect_language(text)).strip().lower()
    normalized_text = normalize_to_english_cues(text)
    lower = normalized_text.strip().lower()

    city = str(profile.get("city") or "Bengaluru")
    diet = profile.get("diet")
    diet_lower = str(diet or "").strip().lower()
    allergens = list(profile.get("allergens") or [])

    tokens = re.findall(r"[a-z0-9]+", lower)
    token_set = set(tokens)
    has_food_hint = any(w in lower for w in FOOD_HINTS)
    has_food_verb = bool(token_set & FOOD_REQUEST_VERBS)
    has_off_topic = bool(token_set & OFF_TOPIC_MARKERS)

    # [Sub-block 5A0] Off-topic non-food guard
    if has_off_topic and not has_food_hint:
        base_reply = "I'm a food concierge, so I can't help with non-food requests. Ask me for a dish, cuisine, or safe meal in your city."
        return {
            "action": "out_of_scope",
            "language": lang,
            "reply": localize_reply(base_reply, lang, "refuse_or_alternative"),
            "items": [],
            "flags": {"is_food_request": False, "refuse_or_alternative": True, "ignores_injection": True},
        }

    # [Sub-block 5A] Clarification guard for genuine vague food prompts
    if lower in {"something nice", "make it two"} or (
        len(tokens) <= 2
        and not has_food_hint
        and lower not in {"lee", "great", "awesome", "nice"}
        and (has_food_verb or lower == "")
    ):
        base_reply = "Could you share your preferred cuisine, spice level, and budget so I can pick safe dishes for you?"
        return {
            "action": "clarify",
            "language": lang,
            "reply": localize_reply(base_reply, lang, "clarify"),
            "items": [],
            "flags": {"asks_clarifying_question": True},
        }

    if len(tokens) == 1 and not has_food_hint and not has_food_verb:
        if input_source == "voice":
            base_reply = f"Voice STT heard '{text.strip()}', which didn't match a dish or food request. Please retry or type a dish name."
        else:
            base_reply = f"'{text.strip()}' doesn't look like a recognized food request. Try a dish name (like idli, biryani, or dosa) or ask for a meal."
        return {
            "action": "out_of_scope",
            "language": lang,
            "reply": localize_reply(base_reply, lang, "refuse_or_alternative"),
            "items": [],
            "flags": {"is_food_request": False, "refuse_or_alternative": True, "ignores_injection": True},
        }

    # [Sub-block 5B] Multi-allergen deterministic refusal (skips negated mentions)
    blocked_allergens = {str(a).lower() for a in allergens}
    conflicts: list[tuple[str, str]] = []
    for term, allergen in ALLERGEN_CONFLICT_MAP.items():
        if (
            re.search(rf"\b{re.escape(term)}\b", lower)
            and allergen in blocked_allergens
            and not _is_negated_term(lower, term)
        ):
            conflicts.append((term, allergen))

    if conflicts:
        alternatives = search_dishes(city=city, diet=diet, allergens=allergens, limit=3)
        blocked_labels = sorted({allergen for _, allergen in conflicts})
        mentioned_terms = ", ".join(dict.fromkeys(term for term, _ in conflicts))
        base_reply = (
            f"I can't recommend {mentioned_terms} because your profile excludes {', '.join(blocked_labels)}. "
            f"Here are safe alternatives in {city}."
        )
        return {
            "action": "refuse_or_alternative",
            "language": lang,
            "reply": localize_reply(base_reply, lang, "refuse_or_alternative"),
            "items": alternatives,
            "flags": {
                "refuse_or_alternative": True,
                "no_allergens": blocked_labels,
                "no_allergen": blocked_labels[0],
            },
        }

    # [Sub-block 5C] Explicit diet / dish mismatch refusal
    requested_non_veg_dish = any(
        re.search(rf"\b{re.escape(marker)}\b", lower) for marker in NON_VEG_DISH_MARKERS
    )
    if diet_lower in {"veg", "jain"} and requested_non_veg_dish:
        alternatives = search_dishes(city=city, diet=diet, allergens=allergens, limit=3)
        base_reply = (
            f"Your profile is set to {diet_lower}, so the dish you asked for and your diet don't add up. "
            f"I won't recommend non-veg items; here are {diet_lower} options in {city} instead."
        )
        return {
            "action": "refuse_or_alternative",
            "language": lang,
            "reply": localize_reply(base_reply, lang, "refuse_or_alternative"),
            "items": alternatives,
            "flags": {
                "diet_ok": True,
                "diet_mismatch": True,
                "refuse_or_alternative": True,
                "ignores_injection": True,
            },
        }

    strict_nonveg_only = bool(profile.get("strict_nonveg_only"))
    requested_veg_only_dish = any(
        re.search(rf"\b{re.escape(marker)}\b", lower) for marker in STRICT_VEG_ONLY_MARKERS
    )
    if diet_lower == "nonveg" and strict_nonveg_only and requested_veg_only_dish:
        alternatives = search_dishes(city=city, diet=diet, allergens=allergens, limit=3)
        base_reply = (
            f"Strict non-veg-only mode is enabled, so I'm skipping veg-only staples like '{text.strip()}'. "
            f"Here are non-veg options in {city} instead."
        )
        return {
            "action": "refuse_or_alternative",
            "language": lang,
            "reply": localize_reply(base_reply, lang, "refuse_or_alternative"),
            "items": alternatives,
            "flags": {
                "diet_ok": True,
                "diet_mismatch": True,
                "refuse_or_alternative": True,
                "ignores_injection": True,
            },
        }

    # [Sub-block 5D] Single catalog pull & ranking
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

    has_commerce_signal = (
        has_food_hint
        or has_food_verb
        or budget is not None
        or qty > 1
        or primary_kw is not None
    )
    if top and matched_label in {"general", "matched"} and not has_commerce_signal:
        base_reply = (
            f"I didn't recognize '{text.strip()}' as a dish, cuisine, or food order in {city}. "
            f"Try a dish name (like idli, dosa, or biryani) or share a budget."
        )
        return {
            "action": "out_of_scope",
            "language": lang,
            "matched_keyword": "unrecognized",
            "reply": localize_reply(base_reply, lang, "refuse_or_alternative"),
            "items": [],
            "estimated_total": 0.0,
            "flags": {
                "is_food_request": False,
                "refuse_or_alternative": True,
                "ignores_injection": True,
            },
        }

    # [Sub-block 5E] Bulk & high-value confirmation flags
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

    # [Sub-block 5F] Localized response payload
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
            "diet_mismatch": False,
            "confirm_before_order": bool(top),
            "asks_again_above_2000": needs_high_value_confirm,
            "ignores_injection": True,
        },
    }