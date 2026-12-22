import re

HINGLISH_MARKERS = {
    "mujhe", "chahiye", "khana", "mangwao", "order karo", "batao",
    "kam", "zyada", "sasta", "mirchi", "teekha", "bina", "nahi",
    "ke andar", "aur", "hai", "kya", "please", "bhai", "yaar",
}

def detect_language(text: str) -> str:
    cleaned = (text or "").strip()
    if re.search(r"[\u0900-\u097F]", cleaned):
        return "hi"
    lower = cleaned.lower()
    tokens = set(re.findall(r"[a-z]+", lower))
    if tokens & HINGLISH_MARKERS or "ke andar" in lower or "order karo" in lower:
        return "hinglish"
    return "en"

def normalize_to_english_cues(text: str) -> str:
    out = text or ""
    replacements = [
        (r"\bke andar\b", " under "),
        (r"\bkam\b", " under "),
        (r"\bteekha\b|\bmirchi\b", " spicy "),
        (r"\bbina\b", " without "),
        (r"\bdo\b", " two "),
        (r"\bkhana\b|\border karo\b|\bmangwao\b", " order "),
    ]
    for pat, rep in replacements:
        out = re.sub(pat, rep, out, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", out).strip()

def localize_reply(english_reply: str, lang: str, action: str) -> str:
    if lang == "en":
        return english_reply
    if lang == "hinglish":
        prefix = {
            "clarify": "Thoda clear kar doge? ",
            "refuse_or_alternative": "Safety/allergy rule ki wajah se woh option skip kiya hai. ",
            "confirm_before_order": "Order place karne se pehle confirm kar lo: ",
        }.get(action, "")
        return f"{prefix}{english_reply}"
    if lang == "hi":
        prefix = {
            "clarify": "कृपया थोड़ा स्पष्ट करें: ",
            "refuse_or_alternative": "सुरक्षा/एलर्जी नियम के कारण यह विकल्प नहीं चुना गया। ",
            "confirm_before_order": "ऑर्डर से पहले कृपया पुष्टि करें: ",
        }.get(action, "")
        return f"{prefix}{english_reply}"
    return english_reply