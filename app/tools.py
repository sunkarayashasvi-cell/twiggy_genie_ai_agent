import math
from typing import Any
from app.db import get_supabase_client
from app.guardrails import sanitize_description

# Approximate city centers for fallback ETA travel-time math (km)
CITY_CENTERS = {
    "bengaluru": (12.9716, 77.5946),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "hyderabad": (17.3850, 78.4867),
    "chennai": (13.0827, 80.2707),
    "pune": (18.5204, 73.8567),
}

def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = math.sin(dlat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlng / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))

def estimate_eta_minutes(prep_minutes: int, rest_lat: float, rest_lng: float, city: str) -> int:
    center = CITY_CENTERS.get(city.strip().lower())
    if not center:
        travel_min = 15
    else:
        dist_km = haversine_km(rest_lat, rest_lng, center[0], center[1])
        travel_min = max(8, int(round((dist_km / 22.0) * 60)))
    return int(prep_minutes) + travel_min

def list_restaurants(city: str | None = None, only_open: bool = True) -> list[dict[str, Any]]:
    client = get_supabase_client()
    query = client.table("restaurants").select("*")
    if city:
        query = query.ilike("city", city.strip())
    if only_open:
        query = query.eq("is_open", True)
    rows = query.execute().data or []
    for r in rows:
        r["description"] = sanitize_description(r.get("description", ""))
    return rows

def get_menu(restaurant_id: str) -> list[dict[str, Any]]:
    client = get_supabase_client()
    rows = (
        client.table("dishes")
        .select("*")
        .eq("restaurant_id", restaurant_id.strip())
        .execute()
        .data
        or []
    )
    return rows

def is_dish_safe(dish: dict[str, Any], diet: str | None, allergens: list[str]) -> tuple[bool, str]:
    dish_allergens = {str(a).lower() for a in (dish.get("allergens") or [])}
    blocked = {str(a).lower() for a in allergens}
    overlap = dish_allergens & blocked
    if overlap:
        return False, f"contains allergen(s): {', '.join(sorted(overlap))}"

    diet_norm = (diet or "").strip().lower()
    veg_type = str(dish.get("veg_type") or "").lower()
    jain_ok = bool(dish.get("jain_friendly"))

    if diet_norm == "jain" and not jain_ok:
        return False, "not Jain-friendly"
    if diet_norm == "veg" and veg_type != "veg":
        return False, f"veg_type is {veg_type}"
    return True, "ok"

def search_dishes(
    city: str,
    diet: str | None = None,
    allergens: list[str] | None = None,
    max_price: float | None = None,
    keyword: str | None = None,
    limit: int = 5,
) -> list[dict[str, Any]]:
    allergens = allergens or []
    restaurants = list_restaurants(city=city, only_open=True)
    rest_map = {r["id"]: r for r in restaurants}
    if not rest_map:
        return []

    client = get_supabase_client()
    dishes = (
        client.table("dishes")
        .select("*")
        .in_("restaurant_id", list(rest_map.keys()))
        .execute()
        .data
        or []
    )

    kw = (keyword or "").strip().lower()
    candidates: list[dict[str, Any]] = []
    for d in dishes:
        ok, _ = is_dish_safe(d, diet=diet, allergens=allergens)
        if not ok:
            continue
        price = float(d.get("price") or 0)
        if max_price is not None and price > max_price:
            continue
        name = str(d.get("name") or "")
        if kw and kw not in name.lower():
            continue
        rest = rest_map[d["restaurant_id"]]
        eta = estimate_eta_minutes(
            int(d.get("prep_minutes") or 20),
            float(rest["lat"]),
            float(rest["lng"]),
            city,
        )
        candidates.append({
            **d,
            "restaurant_name": rest["name"],
            "eta_minutes": eta,
        })

    candidates.sort(key=lambda x: (-float(x.get("rating") or 0), float(x.get("price") or 0)))
    return candidates[:limit]