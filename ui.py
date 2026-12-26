# ==============================================================================
# [BLOCK 1] Imports, Theme CSS & Media Helper  |  Category: Layer 2 · UI
# ==============================================================================
import base64
import html
import requests
import streamlit as st
import streamlit.components.v1 as components
import os


def _get_api_base() -> str:
    env_url = os.getenv("BACKEND_URL", "").strip()
    if env_url:
        return env_url.rstrip("/")
    try:
        secret_url = str(st.secrets.get("BACKEND_URL", "")).strip()
        if secret_url:
            return secret_url.rstrip("/")
    except Exception:
        pass
    return "http://127.0.0.1:8000"

API_BASE = _get_api_base()
SESSION_ID = "demo-session"

st.set_page_config(page_title="TWIGGY · Genie AI", page_icon="🪄", layout="wide")

st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,800&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

      .stApp,
      .stApp [data-testid="stMarkdownContainer"],
      .stApp [data-testid="stMarkdownContainer"] p,
      .stApp [data-testid="stMarkdownContainer"] li,
      .stApp [data-testid="stCaptionContainer"],
      .stApp .stCheckbox label,
      .stApp .stCheckbox label span,
      .stApp [data-testid="stWidgetLabel"] label,
      .stApp [data-testid="stWidgetLabel"] p {
        color: #241914 !important;
        font-family: "Plus Jakarta Sans", "Segoe UI", sans-serif;
      }

      .stApp {
        background: linear-gradient(160deg, #fbf6ee 0%, #f5ebdc 55%, #ede0cb 100%) !important;
      }

      header[data-testid="stHeader"] {
        background: rgba(251, 246, 238, 0.85) !important;
      }

      [data-testid="stSidebar"] > div:first-child {
        background: linear-gradient(180deg, #fffaf2 0%, #f4e7d3 100%) !important;
        border-right: 1px solid rgba(110, 66, 36, 0.2) !important;
      }
      [data-testid="stSidebar"] h2 {
        font-family: "Fraunces", Georgia, serif !important;
        color: #7c2d12 !important;
        border-bottom: 2px solid rgba(217, 78, 31, 0.28);
        padding-bottom: 6px;
      }

      .twiggy-hero {
        background: linear-gradient(115deg, #fffdf9 0%, #ffeed9 65%, #ffe2c2 100%);
        border: 1px solid rgba(110, 66, 36, 0.2);
        border-left: 7px solid #c94114;
        border-radius: 18px;
        padding: 16px 24px;
        margin-bottom: 18px;
        box-shadow: 0 12px 28px rgba(68, 38, 18, 0.08);
      }
      .twiggy-brand {
        display: inline-flex;
        align-items: center;
        gap: 12px;
      }
      .twiggy-mark {
        font-family: "Fraunces", Georgia, serif;
        font-size: 2.6rem;
        font-weight: 800;
        letter-spacing: 0.08em;
        line-height: 1;
        color: #b8330a !important;
      }
      .twiggy-pill {
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: #9e2d0b !important;
        background: rgba(217, 78, 31, 0.14);
        border: 1px solid rgba(217, 78, 31, 0.4);
        padding: 5px 11px;
        border-radius: 999px;
      }
      .twiggy-sub {
        font-family: "Fraunces", Georgia, serif;
        font-style: italic;
        color: #6c5a50 !important;
        font-size: 1.04rem;
        margin-top: 6px;
      }

      h3, .stSubheader, [data-testid="stHeading"] h3 {
        font-family: "Fraunces", Georgia, serif !important;
        color: #241914 !important;
      }

      [data-testid="stVerticalBlockBorderWrapper"] {
        background: #fffdf9 !important;
        border: 1px solid rgba(110, 66, 36, 0.22) !important;
        border-radius: 16px !important;
        box-shadow: 0 10px 24px rgba(68, 38, 18, 0.06);
      }

      [data-testid="column"]:nth-of-type(2) [data-testid="stVerticalBlockBorderWrapper"] {
        border-top: 5px solid #c94114 !important;
      }

      code {
        background: #f5e6d3 !important;
        color: #7c2d12 !important;
        border-radius: 6px;
        padding: 2px 6px;
      }

      .stButton > button[kind="primary"] {
        background: linear-gradient(95deg, #c94114 0%, #e47417 100%) !important;
        color: #fffdf9 !important;
        border: none !important;
        font-weight: 700;
        border-radius: 10px;
      }
      .stButton > button {
        border-radius: 10px;
      }

      .dish-thumb-wrap {
        width: 84px;
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 4px;
      }
      .dish-thumb-wrap img {
        width: 84px;
        height: 64px;
        object-fit: cover;
        border-radius: 10px;
        border: 1px solid rgba(92, 58, 36, 0.25);
      }
      .dish-thumb-wrap.nonveg img {
        border: 2px solid #dc2626;
      }
      .dish-price-under {
        width: 100%;
        text-align: center;
        font-size: 0.78rem;
        font-weight: 700;
        color: #8f290a !important;
        background: rgba(232, 141, 20, 0.22);
        border-radius: 6px;
        padding: 1px 4px;
      }
      .dish-diet-tag {
        font-size: 0.65rem;
        letter-spacing: 0.07em;
        text-transform: uppercase;
        color: #1f5132 !important;
        font-weight: 700;
      }
      .dish-diet-tag.nonveg {
        color: #b91c1c !important;
      }
      /* [UPDATED] Compact diff pills inside Cart & Checkout */
      .diff-pill {
        display: inline-block;
        font-size: 0.72rem;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 999px;
        margin-right: 6px;
        margin-bottom: 4px;
        background: #f5e6d3;
        color: #7c2d12;
      }
    </style>
    <div class="twiggy-hero">
      <div class="twiggy-brand">
        <span class="twiggy-mark">TWIGGY</span>
        <span class="twiggy-pill">Genie AI</span>
      </div>
      <div class="twiggy-sub">
        Warm safety-first dining &middot; Layer 1 Guardrails &amp; Layer 2 Multilingual Concierge
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)


def _resolve_diet_bucket(item: dict) -> str:
    veg_type = str(item.get("veg_type") or "").strip().lower()
    name_lower = str(item.get("name") or "").lower()
    if item.get("jain_friendly") or "jain" in name_lower or "sattvic" in name_lower:
        return "jain"
    if veg_type in {"nonveg", "non-veg", "egg"} or any(
        k in name_lower for k in ("chicken", "mutton", "fish", "prawn", "shrimp", "nethili", "egg")
    ):
        return "nonveg"
    return "veg"


def _dish_thumb_data_uri(item: dict) -> tuple[str, str]:
    name_cuisine = f"{item.get('name', '')} {item.get('cuisine', '')}".lower()
    diet_bucket = _resolve_diet_bucket(item)

    if diet_bucket == "nonveg":
        glyph, bg, stroke = "🍖", "#fde8e8", "#dc2626"
    elif diet_bucket == "jain":
        glyph, bg, stroke = "🪷", "#e6f6ee", "#16a34a"
    elif "biryani" in name_cuisine or "rice" in name_cuisine or "pulao" in name_cuisine:
        glyph, bg, stroke = "🍚", "#fef3c7", "#d97706"
    elif any(k in name_cuisine for k in ("dosa", "idli", "parotta", "porotta", "upma", "uttapam", "vada", "podi", "tiffin")):
        glyph, bg, stroke = "🥬", "#dcfce7", "#15803d"
    else:
        glyph, bg, stroke = "🥗", "#e7f5ec", "#16a34a"

    svg = (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='168' height='128'>"
        f"<rect x='2' y='2' width='164' height='124' rx='14' fill='{bg}' stroke='{stroke}' stroke-width='4'/>"
        f"<text x='84' y='80' font-size='54' text-anchor='middle'>{glyph}</text>"
        f"</svg>"
    )
    encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}", diet_bucket


def _render_pic_and_price(item: dict) -> None:
    data_uri, diet_bucket = _dish_thumb_data_uri(item)
    src = html.escape(data_uri, quote=True)
    price_txt = html.escape(f"₹{item['price']}")
    label_txt = html.escape(diet_bucket.replace("nonveg", "non-veg"))
    bucket_cls = html.escape(diet_bucket, quote=True)
    st.markdown(
        f"""
        <div class="dish-thumb-wrap {bucket_cls}">
          <img src="{src}" alt="{html.escape(str(item.get('name', 'Dish')))}" />
          <div class="dish-price-under">{price_txt}</div>
          <div class="dish-diet-tag {bucket_cls}">{label_txt}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# [BLOCK 2] Sidebar Profile & Session State  |  Category: Layer 2 · Controls
# ==============================================================================
with st.sidebar:
    st.header("Your Profile")
    city = st.selectbox(
        "City",
        ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"],
    )
    diet = st.selectbox("Diet", ["veg", "jain", "nonveg"])
    allergens = st.multiselect(
        "Allergens to block",
        [
            "peanut", "tree_nut", "dairy", "gluten", "sesame",
            "soy", "egg", "shellfish", "mustard", "sulfite",
        ],
    )
    budget = st.number_input("Max Budget (₹, optional)", min_value=0, value=0, step=50)
    lang_choice = st.selectbox("Language", ["auto", "en", "hinglish", "hi", "te", "ta", "kn", "mr"])
    enable_voice = st.checkbox("Generate voice-over audio", value=True)
    show_dish_pics = st.checkbox("Show dish photos", value=True)

if "messages" not in st.session_state:
    st.session_state.messages = []
if "cart_toast" not in st.session_state:
    st.session_state.cart_toast = None
if "scroll_seq" not in st.session_state:
    st.session_state.scroll_seq = 0
if "pending_query" not in st.session_state:
    st.session_state.pending_query = ""
# [UPDATED] Last confirmed receipt & ETA breakdown state
if "last_order_receipt" not in st.session_state:
    st.session_state.last_order_receipt = None
if "eta_by_dish" not in st.session_state:
    st.session_state.eta_by_dish = {}


# ==============================================================================
# [BLOCK 3] Cart, Diff & Voice Helpers  |  Category: Layer 2 · API Client
# ==============================================================================
def add_item_to_cart(dish_id: str, qty: int = 1, meta: dict | None = None) -> bool:
    try:
        r = requests.post(
            f"{API_BASE}/cart/add",
            json={"session_id": SESSION_ID, "dish_id": dish_id.strip(), "qty": int(qty)},
            timeout=15,
        )
        if r.ok:
            if meta:
                st.session_state.eta_by_dish[dish_id] = {
                    "name": meta.get("name", dish_id),
                    "restaurant_name": meta.get("restaurant_name", "Kitchen"),
                    "eta_minutes": int(meta.get("eta_minutes") or 25),
                    "prep_minutes": int(meta.get("prep_minutes") or max(10, int(meta.get("eta_minutes") or 25) - 10)),
                    "unit_price": float(meta.get("price") or 0),
                }
            st.session_state.cart_toast = f"Added {dish_id} ×{qty} to cart."
            st.session_state.scroll_seq += 1
            return True
        st.session_state.cart_toast = f"Could not add {dish_id}: {r.json().get('detail', r.text)}"
        return False
    except requests.RequestException as exc:
        st.session_state.cart_toast = f"Cart error: {exc}"
        return False


def change_cart_qty(dish_id: str, delta: int) -> None:
    try:
        r = requests.post(
            f"{API_BASE}/cart/update",
            json={"session_id": SESSION_ID, "dish_id": dish_id, "delta": delta},
            timeout=15,
        )
        if r.ok:
            st.rerun()
        else:
            st.session_state.cart_toast = f"Update failed: {r.json().get('detail', r.text)}"
            st.rerun()
    except requests.RequestException as exc:
        st.session_state.cart_toast = f"Cart error: {exc}"
        st.rerun()


def compute_cart_diff(current_items: list[dict], last_items: list[dict]) -> dict[str, list[str]]:
    curr_map = {str(i["dish_id"]): int(i["qty"]) for i in current_items}
    prev_map = {str(i["dish_id"]): int(i["qty"]) for i in last_items}
    added, removed, changed = [], [], []
    for k, q in curr_map.items():
        if k not in prev_map:
            added.append(f"+{k}×{q}")
        elif q != prev_map[k]:
            delta = q - prev_map[k]
            changed.append(f"{k} ({delta:+d})")
    for k, q in prev_map.items():
        if k not in curr_map:
            removed.append(f"-{k}×{q}")
    return {"added": added, "removed": removed, "changed": changed}


def reorder_last_basket() -> None:
    receipt = st.session_state.last_order_receipt
    if not receipt or not receipt.get("items"):
        return
    ok_count = 0
    for ci in receipt["items"]:
        if add_item_to_cart(ci["dish_id"], qty=int(ci["qty"])):
            ok_count += 1
    st.session_state.cart_toast = f"Re-ordered {ok_count}/{len(receipt['items'])} items from {receipt['order_id']}."
    st.rerun()


def submit_chat_turn(user_text: str, transcript_source: str = "text") -> None:
    st.session_state.messages.append({"role": "user", "content": user_text})
    combined_text = (
        f"{st.session_state.pending_query} {user_text}".strip()
        if st.session_state.pending_query
        else user_text
    )
    profile = {"city": city, "diet": diet, "allergens": allergens}
    if budget > 0:
        profile["budget"] = budget

    payload = {
        "text": combined_text,
        "profile": profile,
        "language": None if lang_choice == "auto" else lang_choice,
    }
    try:
        resp = requests.post(f"{API_BASE}/chat", json=payload, timeout=35)
        resp.raise_for_status()
        data = resp.json()
        st.session_state.pending_query = combined_text if data.get("action") == "clarify" else ""

        reply = data["reply"]
        items = data.get("items", [])
        for it in items:
            did = str(it.get("id") or "")
            if did:
                eta = int(it.get("eta_minutes") or 25)
                st.session_state.eta_by_dish[did] = {
                    "name": it.get("name", did),
                    "restaurant_name": it.get("restaurant_name", "Kitchen"),
                    "eta_minutes": eta,
                    "prep_minutes": int(it.get("prep_minutes") or max(10, eta - 10)),
                    "unit_price": float(it.get("price") or 0),
                }

        matched_kw = data.get("matched_keyword", "general")
        src_tag = " · voice" if transcript_source == "voice" else ""
        formatted_reply = f"**[{data['language']} · {data['action']} · {matched_kw}{src_tag}]**  \n{reply}"

        audio_bytes = None
        if enable_voice:
            vresp = requests.post(
                f"{API_BASE}/voice/speak",
                json={"text": reply, "language": data["language"]},
                timeout=45,
            )
            if vresp.ok:
                audio_bytes = vresp.content

        st.session_state.messages.append({
            "role": "assistant",
            "content": formatted_reply,
            "items": items,
            "audio": audio_bytes,
        })
        st.session_state.scroll_seq += 1
        st.rerun()
    except requests.RequestException as exc:
        st.error(f"Could not reach FastAPI backend at {API_BASE}. Is uvicorn running?\n\n{exc}")


if st.session_state.cart_toast:
    st.toast(st.session_state.cart_toast)
    st.session_state.cart_toast = None

chat_col, cart_col = st.columns([1.65, 1.0], gap="large")

# ==============================================================================
# [BLOCK 4] Genie Chat Column  |  Category: Layer 2 · Concierge UI
# ==============================================================================
with chat_col:
    st.subheader("Genie Concierge")

    chat_box = st.container(height=450, border=True)
    with chat_box:
        for msg_idx, msg in enumerate(st.session_state.messages):
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg.get("items"):
                    for item_idx, item in enumerate(msg["items"]):
                        dish_id = item.get("id", f"D{item_idx:04d}")
                        rest_name = item.get("restaurant_name") or item.get("restaurant_id") or "Kitchen"
                        eta = item.get("eta_minutes", "—")
                        rating = item.get("rating", "N/A")
                        with st.container(border=True):
                            if show_dish_pics:
                                pic_c, info_c, btn_c = st.columns([0.95, 3.0, 1.05])
                                with pic_c:
                                    _render_pic_and_price(item)
                                info_c.markdown(
                                    f"**{item.get('name', 'Dish')}** (`{dish_id}`) — {rest_name}  \n"
                                    f"ETA ~{eta} min · Rating: {rating}"
                                )
                            else:
                                info_c, btn_c = st.columns([3.4, 1.1])
                                info_c.markdown(
                                    f"**{item.get('name', 'Dish')}** (`{dish_id}`) — {rest_name}  \n"
                                    f"₹{item.get('price', 0)} · ETA ~{eta} min · Rating: {rating}"
                                )
                            if btn_c.button(
                                "Add to Cart",
                                key=f"add_{msg_idx}_{item_idx}_{dish_id}",
                                use_container_width=True,
                            ):
                                add_item_to_cart(dish_id, qty=1, meta=item)
                                st.rerun()
                if msg.get("audio"):
                    st.audio(msg["audio"], format="audio/wav")

        st.markdown('<div id="twiggy-chat-end"></div>', unsafe_allow_html=True)

    components.html(
        f"""
        <script>
          // scroll_seq={st.session_state.scroll_seq}
          (function() {{
            const parentDoc = window.parent.document;
            const anchor = parentDoc.getElementById("twiggy-chat-end");
            if (!anchor) return;

            let el = anchor.parentElement;
            while (el && el !== parentDoc.body) {{
              const style = window.parent.getComputedStyle(el);
              const overflowY = style.overflowY;
              if ((overflowY === "auto" || overflowY === "scroll") && el.scrollHeight > el.clientHeight) {{
                el.scrollTop = el.scrollHeight;
                break;
              }}
              el = el.parentElement;
            }}
            anchor.scrollIntoView({{ block: "end", behavior: "instant" }});
          }})();
        </script>
        """,
        height=0,
    )

    # [UPDATED] Feature 1: Browser Mic / Audio Upload wired to /voice/chat seam
    with st.expander("Voice Input (Mic / Audio Upload)"):
        mic_audio = st.audio_input("Record voice prompt", key="twiggy_mic")
        up_audio = st.file_uploader("Or upload WAV/MP3", type=["wav", "mp3", "m4a"], key="twiggy_audio_up")
        audio_payload = mic_audio or up_audio
        fallback_transcript = st.text_input(
            "Fallback transcript (used if /voice/chat STT returns 501)",
            placeholder="e.g., mujhe coastal parotta chahiye",
        )
        if st.button("Send Audio to Genie", key="send_audio_btn", disabled=audio_payload is None):
            try:
                files = {
                    "audio": (
                        getattr(audio_payload, "name", "voice_input.wav"),
                        audio_payload.getvalue(),
                        getattr(audio_payload, "type", "audio/wav") or "audio/wav",
                    )
                }
                vresp = requests.post(
                    f"{API_BASE}/voice/chat",
                    files=files,
                    data={"city": city, "diet": diet or "", "language": "" if lang_choice == "auto" else lang_choice},
                    timeout=35,
                )
                if vresp.ok:
                    vdata = vresp.json()
                    submit_chat_turn(vdata.get("transcript") or fallback_transcript or "voice order", transcript_source="voice")
                elif vresp.status_code == 501 and fallback_transcript.strip():
                    st.info("STT hook not wired yet (501); routed fallback transcript through Genie safety pipeline.")
                    submit_chat_turn(fallback_transcript.strip(), transcript_source="voice")
                else:
                    st.warning(f"Voice endpoint returned {vresp.status_code}: {vresp.text}. Enter a fallback transcript to test.")
            except requests.RequestException as exc:
                st.error(f"Voice request failed: {exc}")

    prompt = st.chat_input("e.g., mujhe spicy veg khana chahiye 300 ke andar")
    if prompt:
        submit_chat_turn(prompt, transcript_source="text")

# ==============================================================================
# [BLOCK 5] Cart, Diff, Re-Order & Receipt Drawer  |  Category: Layer 2 · UI
# ==============================================================================
with cart_col:
    with st.container(border=True):
        st.subheader("Cart & Checkout")
        st.caption(f"Session: `{SESSION_ID}`")

        cart_items = []
        subtotal = 0.0
        double_confirm = False
        try:
            cart_data = requests.get(f"{API_BASE}/cart/{SESSION_ID}", timeout=15).json()
            cart_items = cart_data.get("items", [])
            subtotal = float(cart_data.get("subtotal", 0))
            double_confirm = bool(cart_data.get("requires_double_confirm", False))

            # [UPDATED] Feature 2: Cart Diff vs. Last Confirmed Basket
            last_receipt = st.session_state.last_order_receipt
            if last_receipt:
                diff = compute_cart_diff(cart_items, last_receipt.get("items", []))
                pills = []
                if diff["added"]:
                    pills.append(f"Added: {', '.join(diff['added'])}")
                if diff["changed"]:
                    pills.append(f"Qty: {', '.join(diff['changed'])}")
                if diff["removed"]:
                    pills.append(f"Removed: {', '.join(diff['removed'])}")
                if pills:
                    st.markdown(
                        "".join(f"<span class='diff-pill'>{html.escape(p)}</span>" for p in pills),
                        unsafe_allow_html=True,
                    )
                else:
                    st.caption(f"Matches last order (`{last_receipt['order_id']}`).")

            if cart_items:
                for ci in cart_items:
                    line_total = float(ci["unit_price"]) * int(ci["qty"])
                    name_c, minus_c, qty_c, plus_c = st.columns([2.6, 0.55, 0.45, 0.55])
                    name_c.markdown(f"**{ci['name']}**  \n`{ci['dish_id']}` · ₹{line_total:.0f}")
                    if minus_c.button("−", key=f"dec_{ci['dish_id']}", use_container_width=True):
                        change_cart_qty(ci["dish_id"], -1)
                    qty_c.markdown(
                        f"<div style='text-align:center; padding-top:8px; color:#241914;'><b>{ci['qty']}</b></div>",
                        unsafe_allow_html=True,
                    )
                    if plus_c.button("+", key=f"inc_{ci['dish_id']}", use_container_width=True):
                        change_cart_qty(ci["dish_id"], 1)
            else:
                st.caption("Cart is empty. Click Add to Cart on any dish card.")

            st.markdown(f"**Subtotal:** ₹{subtotal:.0f}")
            if double_confirm:
                st.warning("Above ₹2,000 — second confirmation required.")

            chk_std = st.checkbox("Confirm order")
            chk_hi = st.checkbox("Confirm > ₹2,000", disabled=not double_confirm)

            if st.button("Place Order", type="primary", use_container_width=True):
                r = requests.post(
                    f"{API_BASE}/orders/confirm",
                    json={
                        "session_id": SESSION_ID,
                        "confirm_standard": chk_std,
                        "confirm_high_value": chk_hi,
                    },
                    timeout=15,
                )
                if r.ok:
                    order = r.json()
                    # Snapshot basket + ETA breakdown for the receipt drawer & diff
                    eta_lines = []
                    max_eta = 0
                    for ci in cart_items:
                        did = str(ci["dish_id"])
                        meta = st.session_state.eta_by_dish.get(did, {})
                        prep = int(meta.get("prep_minutes") or 15)
                        total_eta = int(meta.get("eta_minutes") or (prep + 10))
                        travel = max(5, total_eta - prep)
                        max_eta = max(max_eta, total_eta)
                        eta_lines.append({
                            "dish_id": did,
                            "name": ci["name"],
                            "qty": int(ci["qty"]),
                            "unit_price": float(ci["unit_price"]),
                            "prep_minutes": prep,
                            "travel_minutes": travel,
                            "total_eta": total_eta,
                        })
                    st.session_state.last_order_receipt = {
                        "order_id": order.get("order_id", "ORD-DEMO"),
                        "total": float(order.get("total", subtotal)),
                        "max_eta": max_eta or 25,
                        "items": eta_lines,
                    }
                    st.success(f"Confirmed: {st.session_state.last_order_receipt['order_id']} (₹{st.session_state.last_order_receipt['total']:.0f})")
                    st.rerun()
                else:
                    st.error(r.json().get("detail", r.text))

            # [UPDATED] Feature 2: Re-Order Last Basket button
            if st.session_state.last_order_receipt:
                if st.button("Re-Order Last Basket", key="reorder_last_btn", use_container_width=True):
                    reorder_last_basket()
        except requests.RequestException as exc:
            st.error(f"Cart unavailable: {exc}")

    # [UPDATED] Feature 3: Order Receipt & ETA Breakdown Drawer
    with st.expander("Order Receipt & ETA Breakdown", expanded=bool(st.session_state.last_order_receipt)):
        receipt = st.session_state.last_order_receipt
        if not receipt:
            st.caption("Place an order to view receipt lines and prep + travel ETA breakdown.")
        else:
            st.markdown(f"**Order:** `{receipt['order_id']}` · **Est. Delivery:** ~{receipt['max_eta']} min")
            for line in receipt.get("items", []):
                st.markdown(
                    f"- **{line['name']}** ×{line['qty']} — ₹{line['unit_price'] * line['qty']:.0f}  \n"
                    f"  `prep {line['prep_minutes']}m + travel {line['travel_minutes']}m = {line['total_eta']}m`"
                )
            st.markdown(f"**Total Paid:** ₹{receipt['total']:.0f}")

    with st.expander("Safety & Audit Log"):
        try:
            logs = requests.get(f"{API_BASE}/audit", params={"limit": 15}, timeout=15).json().get("logs", [])
            st.json(logs)
        except requests.RequestException as exc:
            st.caption(f"Audit log unavailable: {exc}")