from typing import Any
from uuid import uuid4
from app.audit import record_audit
from app.db import get_supabase_client

HIGH_VALUE_THRESHOLD = 2000.0
_CARTS: dict[str, dict[str, Any]] = {}
_ORDERS: list[dict[str, Any]] = []

def _get_or_create_cart(session_id: str) -> dict[str, Any]:
    if session_id not in _CARTS:
        _CARTS[session_id] = {"session_id": session_id, "items": []}
    return _CARTS[session_id]

def add_dish_to_cart(session_id: str, dish_id: str, qty: int = 1) -> dict[str, Any]:
    if qty < 1:
        raise ValueError("Quantity must be at least 1.")

    client = get_supabase_client()
    dish_rows = client.table("dishes").select("*").eq("id", dish_id).execute().data or []
    if not dish_rows:
        raise KeyError(f"Dish {dish_id} not found.")
    dish = dish_rows[0]

    rest_rows = (
        client.table("restaurants")
        .select("id,name,is_open,city")
        .eq("id", dish["restaurant_id"])
        .execute()
        .data
        or []
    )
    if not rest_rows or not rest_rows[0].get("is_open"):
        record_audit("blocked_closed_restaurant", session_id, f"Dish {dish_id} is from a closed restaurant.")
        raise PermissionError("Cannot add items from a closed restaurant.")

    cart = _get_or_create_cart(session_id)
    for item in cart["items"]:
        if item["dish_id"] == dish_id:
            item["qty"] += qty
            break
    else:
        cart["items"].append({
            "dish_id": dish["id"],
            "name": dish["name"],
            "restaurant_id": dish["restaurant_id"],
            "restaurant_name": rest_rows[0]["name"],
            "unit_price": float(dish["price"]),
            "qty": qty,
        })

    subtotal = sum(i["unit_price"] * i["qty"] for i in cart["items"])
    return {
        "session_id": session_id,
        "items": cart["items"],
        "subtotal": subtotal,
        "requires_double_confirm": subtotal > HIGH_VALUE_THRESHOLD,
    }

def update_cart_item_qty(session_id: str, dish_id: str, delta: int) -> dict[str, Any]:
    cart = _get_or_create_cart(session_id)
    for idx, item in enumerate(cart["items"]):
        if item["dish_id"] == dish_id:
            new_qty = item["qty"] + delta
            if new_qty <= 0:
                cart["items"].pop(idx)
                record_audit("cart_item_removed", session_id, f"Removed {dish_id} from cart.")
            else:
                item["qty"] = new_qty
            break

    subtotal = sum(i["unit_price"] * i["qty"] for i in cart["items"])
    return {
        "session_id": session_id,
        "items": cart["items"],
        "subtotal": subtotal,
        "requires_double_confirm": subtotal > HIGH_VALUE_THRESHOLD,
    }

def get_cart(session_id: str) -> dict[str, Any]:
    cart = _get_or_create_cart(session_id)
    subtotal = sum(i["unit_price"] * i["qty"] for i in cart["items"])
    return {
        "session_id": session_id,
        "items": cart["items"],
        "subtotal": subtotal,
        "requires_double_confirm": subtotal > HIGH_VALUE_THRESHOLD,
    }

def confirm_order(session_id: str, confirm_standard: bool, confirm_high_value: bool = False) -> dict[str, Any]:
    cart = get_cart(session_id)
    if not cart["items"]:
        raise ValueError("Cart is empty.")
    if not confirm_standard:
        record_audit("confirmation_missing", session_id, "Standard order confirmation was false.")
        raise PermissionError("Please confirm before placing the order.")
    if cart["subtotal"] > HIGH_VALUE_THRESHOLD and not confirm_high_value:
        record_audit("high_value_reconfirm_required", session_id, f"Subtotal ₹{cart['subtotal']} > ₹2000.")
        raise PermissionError("Order exceeds ₹2,000. Second confirmation required.")

    order = {
        "order_id": f"ORD-{uuid4().hex[:8].upper()}",
        "session_id": session_id,
        "items": list(cart["items"]),
        "total": cart["subtotal"],
        "status": "confirmed",
    }
    _ORDERS.append(order)
    _CARTS[session_id] = {"session_id": session_id, "items": []}
    record_audit("order_confirmed", session_id, f"{order['order_id']} total ₹{order['total']:.0f}")
    return order