import os
import random
from typing import Any
from dotenv import load_dotenv
from supabase import Client, create_client
from app.config import get_settings

load_dotenv()

BATCH_SIZE = 200

CITIES: list[tuple[str, float, float]] = [
    ("Bengaluru", 12.9716, 77.5946),
    ("Mumbai", 19.0760, 72.8777),
    ("Delhi", 28.6139, 77.2090),
    ("Hyderabad", 17.3850, 78.4867),
    ("Chennai", 13.0827, 80.2707),
    ("Pune", 18.5204, 73.8567),
]

CUISINE_TEMPLATES: list[tuple[str, list[tuple[str, str, bool, int, list[str], float, int]]]] = [
    (
        "Coastal & Chettinad",
        [
            ("Malabar Parotta & Kurma", "veg", False, 3, ["gluten", "dairy"], 195.0, 18),
            ("Nethili Fry", "nonveg", False, 5, [], 260.0, 20),
            ("Podi Idli Ghee Roast", "veg", True, 3, ["dairy"], 145.0, 12),
            ("Kara Kuzhambu Rice Bowl", "veg", True, 4, [], 180.0, 16),
            ("Pepper Chicken Dry", "nonveg", False, 5, [], 295.0, 22),
        ],
    ),
    (
        "Mughlai & Kebab",
        [
            ("Paneer Tikka Kathi Roll", "veg", False, 3, ["gluten", "dairy"], 210.0, 15),
            ("Lucknowi Veg Galouti", "veg", False, 2, ["gluten"], 230.0, 18),
            ("Awadhi Subz Dum Biryani", "veg", False, 3, ["dairy", "tree_nut"], 310.0, 25),
            ("Egg Mughlai Paratha", "egg", False, 3, ["gluten", "egg"], 175.0, 14),
            ("Zafrani Phirni", "veg", True, 1, ["dairy", "tree_nut"], 140.0, 10),
        ],
    ),
    (
        "Pan-Asian & Ramen",
        [
            ("Tofu Chili Garlic Noodles", "veg", False, 4, ["gluten", "soy"], 245.0, 16),
            ("Edamame Truffle Dumplings", "veg", False, 2, ["gluten", "soy"], 260.0, 18),
            ("Crispy Lotus Stem Honey Chili", "veg", False, 3, ["soy"], 220.0, 15),
            ("Kimchi Fried Rice Bowl", "veg", False, 4, ["soy"], 235.0, 15),
            ("Matcha Basque Slice", "veg", False, 1, ["dairy", "egg"], 215.0, 10),
        ],
    ),
    (
        "Mediterranean & Bowls",
        [
            ("Falafel Hummus Grain Bowl", "veg", True, 2, ["gluten"], 250.0, 15),
            ("Muhammara Pita Pocket", "veg", False, 3, ["gluten", "tree_nut"], 190.0, 12),
            ("Lemon Herb Paneer Skewers", "veg", False, 2, ["dairy"], 275.0, 18),
            ("Zaatar Roasted Cauliflower", "veg", True, 2, [], 185.0, 14),
            ("Baklava Tart", "veg", False, 1, ["gluten", "tree_nut"], 165.0, 10),
        ],
    ),
    (
        "Jain & Sattvic Kitchen",
        [
            ("Jain Sabudana Khichdi", "veg", True, 2, ["peanut"], 155.0, 14),
            ("Jain Paneer Lababdar Bowl", "veg", True, 3, ["dairy", "tree_nut"], 240.0, 18),
            ("Jain Bajra Roti Thali", "veg", True, 2, ["dairy"], 225.0, 20),
            ("Sattvic Moong Dal Chilla", "veg", True, 2, [], 135.0, 12),
            ("Kesar Badam Milk", "veg", True, 1, ["dairy", "tree_nut"], 120.0, 8),
        ],
    ),
]


def get_admin_client() -> Client:
    settings = get_settings()
    secret_key = os.getenv("SUPABASE_SECRET_KEY", "").strip()
    key = secret_key or settings.supabase_key
    return create_client(settings.supabase_url, key)


def upsert_batches(client: Client, table: str, rows: list[dict[str, Any]]) -> None:
    for i in range(0, len(rows), BATCH_SIZE):
        batch = rows[i : i + BATCH_SIZE]
        client.table(table).upsert(batch, on_conflict="id").execute()
    print(f"Upserted {len(rows)} expansion rows into {table}")


def main() -> None:
    rng = random.Random(2026)
    restaurants: list[dict[str, Any]] = []
    dishes: list[dict[str, Any]] = []

    rest_counter = 1
    dish_counter = 1

    for city, base_lat, base_lng in CITIES:
        for cuisine, menu_items in CUISINE_TEMPLATES:
            for branch in range(1, 3):  # 2 restaurants per cuisine per city = 60 total
                rest_id = f"RX{rest_counter:03d}"
                rest_counter += 1

                lat = round(base_lat + rng.uniform(-0.08, 0.08), 5)
                lng = round(base_lng + rng.uniform(-0.08, 0.08), 5)
                rating = round(rng.uniform(3.8, 4.9), 2)
                price_band = rng.randint(1, 3)

                restaurants.append({
                    "id": rest_id,
                    "name": f"{cuisine.split()[0]} House X{branch} ({city[:3].upper()})",
                    "city": city,
                    "cuisine": cuisine,
                    "description": f"Curated {cuisine} kitchen serving fresh regional plates in {city}.",
                    "lat": lat,
                    "lng": lng,
                    "rating": rating,
                    "open_hours": "09:00-23:30",
                    "is_open": True,
                    "price_band": price_band,
                })

                for dish_name, veg_type, jain_ok, spice, allergens, base_price, prep in menu_items:
                    dish_id = f"DX{dish_counter:04d}"
                    dish_counter += 1
                    price_jitter = rng.choice([-25.0, -10.0, 0.0, 15.0, 35.0])
                    dishes.append({
                        "id": dish_id,
                        "restaurant_id": rest_id,
                        "name": f"{dish_name} (X{branch})",
                        "veg_type": veg_type,
                        "jain_friendly": jain_ok,
                        "spice_level": spice,
                        "allergens": allergens,
                        "price": max(90.0, round(base_price + price_jitter, 2)),
                        "prep_minutes": max(8, prep + rng.choice([-3, 0, 4])),
                        "rating": round(rng.uniform(3.9, 4.9), 2),
                    })

    client = get_admin_client()
    upsert_batches(client, "restaurants", restaurants)
    upsert_batches(client, "dishes", dishes)


if __name__ == "__main__":
    main()