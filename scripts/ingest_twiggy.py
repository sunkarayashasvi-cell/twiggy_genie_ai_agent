import csv
import json
import os
from pathlib import Path
from typing import Any
from dotenv import load_dotenv
from supabase import Client, create_client
from app.config import get_settings

load_dotenv()

RAW_DIR = Path("data/raw")
BATCH_SIZE = 200


def to_bool(val: Any, default: bool = False) -> bool:
    if isinstance(val, bool):
        return val
    if val is None:
        return default
    return str(val).strip().lower() in {"true", "1", "yes", "y"}


def parse_allergens(val: Any) -> list[str]:
    if val is None:
        return []
    if isinstance(val, list):
        return [str(x).strip().lower() for x in val if str(x).strip()]
    return [x.strip().lower() for x in str(val).split(";") if x.strip()]


def load_tabular(stem: str) -> list[dict[str, Any]]:
    json_path = RAW_DIR / f"{stem}.json"
    csv_path = RAW_DIR / f"{stem}.csv"
    if json_path.exists():
        data = json.loads(json_path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError(f"{json_path} must contain a JSON array")
        return data
    if csv_path.exists():
        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    raise FileNotFoundError(f"Missing {json_path} or {csv_path}")


def get_admin_client() -> Client:
    settings = get_settings()
    secret_key = os.getenv("SUPABASE_SECRET_KEY", "").strip()
    key = secret_key or settings.supabase_key
    return create_client(settings.supabase_url, key)


def upsert_batches(
    client: Client,
    table: str,
    rows: list[dict[str, Any]],
    conflict_col: str = "id",
) -> None:
    for i in range(0, len(rows), BATCH_SIZE):
        batch = rows[i : i + BATCH_SIZE]
        client.table(table).upsert(batch, on_conflict=conflict_col).execute()
    print(f"Upserted {len(rows)} rows into {table}")


def main() -> None:
    client = get_admin_client()

    restaurants_raw = load_tabular("restaurants")
    restaurants = [
        {
            "id": str(r["id"]).strip(),
            "name": str(r["name"]).strip(),
            "city": str(r["city"]).strip(),
            "cuisine": str(r["cuisine"]).strip(),
            "description": str(r.get("description") or ""),
            "lat": float(r["lat"]),
            "lng": float(r["lng"]),
            "rating": float(r["rating"]) if r.get("rating") not in (None, "") else None,
            "open_hours": str(r.get("open_hours") or ""),
            "is_open": to_bool(r.get("is_open"), True),
            "price_band": int(float(r.get("price_band") or 2)),
        }
        for r in restaurants_raw
    ]
    upsert_batches(client, "restaurants", restaurants)

    dishes_raw = load_tabular("dishes")
    dishes = [
        {
            "id": str(d["id"]).strip(),
            "restaurant_id": str(d.get("restaurant_id") or d.get("restaurant") or "").strip(),
            "name": str(d["name"]).strip(),
            "veg_type": str(d["veg_type"]).strip().lower(),
            "jain_friendly": to_bool(d.get("jain_friendly"), False),
            "spice_level": int(float(d.get("spice_level") or 1)),
            "allergens": parse_allergens(d.get("allergens")),
            "price": float(d["price"]),
            "prep_minutes": int(float(d.get("prep_minutes") or 20)),
            "rating": float(d["rating"]) if d.get("rating") not in (None, "") else None,
        }
        for d in dishes_raw
    ]
    upsert_batches(client, "dishes", dishes)

    intents_path = RAW_DIR / "intents.json"
    if intents_path.exists():
        intents_raw = json.loads(intents_path.read_text(encoding="utf-8"))
        intents = [
            {
                "id": int(item["id"]),
                "profile": item.get("profile", {}),
                "text": str(item["text"]),
                "expect": item.get("expect", {}),
            }
            for item in intents_raw
        ]
        upsert_batches(client, "eval_intents", intents)


if __name__ == "__main__":
    main()