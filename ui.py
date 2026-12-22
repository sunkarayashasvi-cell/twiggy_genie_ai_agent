import requests
import streamlit as st

API_BASE = "http://127.0.0.1:8000"

st.set_page_config(page_title="Twiggy Genie", page_icon="🍽️", layout="centered")
st.title("Twiggy Genie AI Agent")
st.caption("Layer 1 (Safety, Diet, ETA, Confirmations) + Layer 2 (Hinglish/Hindi & Voice-Over)")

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

# Chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("items"):
            for item in msg["items"]:
                st.info(
                    f"**{item['name']}** — {item['restaurant_name']}  \n"
                    f"₹{item['price']} · ETA ~{item['eta_minutes']} min · Rating: {item.get('rating', 'N/A')}"
                )
        if msg.get("audio"):
            st.audio(msg["audio"], format="audio/wav")

# Chat input
prompt = st.chat_input("e.g., mujhe spicy veg khana chahiye 300 ke andar")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    profile = {
        "city": city,
        "diet": diet,
        "allergens": allergens,
    }
    if budget > 0:
        profile["budget"] = budget

    payload = {
        "text": prompt,
        "profile": profile,
        "language": None if lang_choice == "auto" else lang_choice,
    }

    with st.chat_message("assistant"):
        try:
            resp = requests.post(f"{API_BASE}/chat", json=payload, timeout=15)
            resp.raise_for_status()
            data = resp.json()

            reply = data["reply"]
            items = data.get("items", [])
            st.markdown(f"**[{data['language']} · {data['action']}]**  \n{reply}")

            for item in items:
                st.info(
                    f"**{item['name']}** — {item['restaurant_name']}  \n"
                    f"₹{item['price']} · ETA ~{item['eta_minutes']} min · Rating: {item.get('rating', 'N/A')}"
                )

            audio_bytes = None
            if enable_voice:
                vresp = requests.post(
                    f"{API_BASE}/voice/speak",
                    json={"text": reply, "language": data["language"]},
                    timeout=30,
                )
                if vresp.ok:
                    audio_bytes = vresp.content
                    st.audio(audio_bytes, format="audio/wav")

            st.session_state.messages.append({
                "role": "assistant",
                "content": f"**[{data['language']} · {data['action']}]**  \n{reply}",
                "items": items,
                "audio": audio_bytes,
            })
        except requests.RequestException as exc:
            st.error(f"Could not reach FastAPI backend at {API_BASE}. Is uvicorn running?\n\n{exc}")