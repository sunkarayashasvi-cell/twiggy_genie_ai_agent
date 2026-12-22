import requests
import streamlit as st

API_BASE = "http://127.0.0.1:8000"
SESSION_ID = "demo-session"

st.set_page_config(page_title="TWIGGY · Genie AI", page_icon="🪄", layout="wide")

# Stylized TWIGGY logo header + clean right-rail card styling
st.markdown(
    """
    <style>
      .twiggy-brand {
        display: inline-flex;
        align-items: center;
        gap: 12px;
        padding: 6px 2px 2px 2px;
      }
      .twiggy-mark {
        font-family: "Trebuchet MS", "Segoe UI", sans-serif;
        font-size: 2.35rem;
        font-weight: 900;
        letter-spacing: 0.14em;
        line-height: 1;
        background: linear-gradient(90deg, #ff6b35 0%, #ff9f1c 55%, #ffd166 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
      }
      .twiggy-pill {
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #ff9f1c;
        border: 1px solid rgba(255, 159, 28, 0.45);
        background: rgba(255, 107, 53, 0.12);
        padding: 4px 10px;
        border-radius: 999px;
      }
      .twiggy-sub {
        color: #a3a3a3;
        font-size: 0.92rem;
        margin-top: 4px;
        margin-bottom: 14px;
      }
    </style>
    <div class="twiggy-brand">
      <span class="twiggy-mark">TWIGGY</span>
      <span class="twiggy-pill">Genie AI</span>
    </div>
    <div class="twiggy-sub">
      Layer 1 (Safety, Diet, ETA, Confirmations) &middot; Layer 2 (Hinglish/Hindi, Voice-Over &amp; Cart)
    </div>
    """,
    unsafe_allow_html=True,
)

# Sidebar: User Profile
with st.sidebar:
    st.header("Your Profile")
    city = st.selectbox(
        "City",
        ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"],
    )
    diet = st.selectbox("Diet", ["veg", "jain", "nonveg"])
    allergens = st.multiselect(
        "Allergens to block",
        ["peanut", "tree_nut", "dairy", "gluten", "soy", "egg", "shellfish"],
    )
    budget = st.number_input("Max Budget (₹, optional)", min_value=0, value=0, step=50)
    lang_choice = st.selectbox("Language", ["auto", "en", "hinglish", "hi"])
    enable_voice = st.checkbox("Generate voice-over audio", value=True)

if "messages" not in st.session_state:
    st.session_state.messages = []

chat_col, cart_col = st.columns([1.65, 1.0], gap="large")

# Left column: Genie Chat
with chat_col:
    st.subheader("Genie Concierge")

    chat_box = st.container(height=470)
    with chat_box:
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg.get("items"):
                    for item in msg["items"]:
                        st.info(
                            f"**{item['name']}** ({item['id']}) — {item['restaurant_name']}  \n"
                            f"₹{item['price']} · ETA ~{item['eta_minutes']} min · Rating: {item.get('rating', 'N/A')}"
                        )
                if msg.get("audio"):
                    st.audio(msg["audio"], format="audio/wav")

    prompt = st.chat_input("e.g., mujhe spicy veg khana chahiye 300 ke andar")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})

        profile = {"city": city, "diet": diet, "allergens": allergens}
        if budget > 0:
            profile["budget"] = budget

        payload = {
            "text": prompt,
            "profile": profile,
            "language": None if lang_choice == "auto" else lang_choice,
        }

        try:
            resp = requests.post(f"{API_BASE}/chat", json=payload, timeout=15)
            resp.raise_for_status()
            data = resp.json()

            reply = data["reply"]
            items = data.get("items", [])
            formatted_reply = f"**[{data['language']} · {data['action']}]**  \n{reply}"

            audio_bytes = None
            if enable_voice:
                vresp = requests.post(
                    f"{API_BASE}/voice/speak",
                    json={"text": reply, "language": data["language"]},
                    timeout=30,
                )
                if vresp.ok:
                    audio_bytes = vresp.content

            st.session_state.messages.append({
                "role": "assistant",
                "content": formatted_reply,
                "items": items,
                "audio": audio_bytes,
            })
            st.rerun()
        except requests.RequestException as exc:
            st.error(f"Could not reach FastAPI backend at {API_BASE}. Is uvicorn running?\n\n{exc}")

# Right column: Cart, Checkout & Audit
with cart_col:
    with st.container(border=True):
        st.subheader("Cart & Checkout")
        st.caption(f"Session: `{SESSION_ID}`")

        c1, c2 = st.columns([1.4, 1.0])
        dish_id_input = c1.text_input("Dish ID", value="D0001")
        qty_input = c2.number_input("Qty", min_value=1, value=1)

        if st.button("Add to Cart", use_container_width=True):
            try:
                r = requests.post(
                    f"{API_BASE}/cart/add",
                    json={"session_id": SESSION_ID, "dish_id": dish_id_input.strip(), "qty": int(qty_input)},
                    timeout=15,
                )
                if r.ok:
                    st.success("Added to cart.")
                    st.rerun()
                else:
                    st.warning(r.json().get("detail", r.text))
            except requests.RequestException as exc:
                st.error(str(exc))

        try:
            cart_data = requests.get(f"{API_BASE}/cart/{SESSION_ID}", timeout=15).json()
            cart_items = cart_data.get("items", [])
            if cart_items:
                for ci in cart_items:
                    line_total = ci["unit_price"] * ci["qty"]
                    st.markdown(f"- **{ci['name']}** (`{ci['dish_id']}`) × {ci['qty']} — ₹{line_total:.0f}")
            else:
                st.caption("Cart is empty.")

            subtotal = float(cart_data.get("subtotal", 0))
            double_confirm = bool(cart_data.get("requires_double_confirm", False))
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
                    st.success(f"Confirmed: {order['order_id']} (₹{order['total']:.0f})")
                    st.rerun()
                else:
                    st.error(r.json().get("detail", r.text))
        except requests.RequestException as exc:
            st.error(f"Cart unavailable: {exc}")

    with st.expander("Safety & Audit Log"):
        try:
            logs = requests.get(f"{API_BASE}/audit", params={"limit": 15}, timeout=15).json().get("logs", [])
            st.json(logs)
        except requests.RequestException as exc:
            st.caption(f"Audit log unavailable: {exc}")