# ==============================================================================
# [BLOCK 1] Language Markers & Cue Maps  |  Category: Layer 2 · Localization
# ==============================================================================
import re

HINGLISH_MARKERS = {
    "mujhe", "chahiye", "khana", "mangwao", "order karo", "batao",
    "kam", "zyada", "sasta", "mirchi", "teekha", "bina", "nahi",
    "ke andar", "aur", "hai", "kya", "please", "bhai", "yaar",
}

# [UPDATED] Regional script & Romanized cue markers (Telugu, Tamil, Kannada, Marathi)
MARATHI_MARKERS = {"mala", "pahije", "jevaycha", "tikhat", "kami", "madhe"}
TELUGU_MARKERS = {"naaku", "kavali", "tini", "kaaram", "takkuva", "lopa"}
TAMIL_MARKERS = {"enakku", "venum", "sappadu", "kaaram", "kammi", "kulla"}
KANNADA_MARKERS = {"nanage", "beku", "oota", "khara", "kadime", "olage"}

LOCALIZED_PREFIXES: dict[str, dict[str, str]] = {
    "hinglish": {
        "clarify": "Thoda clear kar doge? ",
        "refuse_or_alternative": "Safety/diet/allergy rule ki wajah se woh option skip kiya hai. ",
        "confirm_before_order": "Order place karne se pehle confirm kar lo: ",
    },
    "hi": {
        "clarify": "कृपया थोड़ा स्पष्ट करें: ",
        "refuse_or_alternative": "सुरक्षा/डाइट/एलर्जी नियम के कारण यह विकल्प नहीं चुना गया। ",
        "confirm_before_order": "ऑर्डर से पहले कृपया पुष्टि करें: ",
    },
    "mr": {
        "clarify": "कृपया थोडे स्पष्ट सांगा: ",
        "refuse_or_alternative": "सुरक्षा/आहार/ॲलर्जी नियमामुळे हा पर्याय वगळला आहे. ",
        "confirm_before_order": "ऑर्डर करण्यापूर्वी कृपया खात्री करा: ",
    },
    "te": {
        "clarify": "దయచేసి కొంచెం స్పష్టంగా చెప్పండి: ",
        "refuse_or_alternative": "భద్రత/డైట్/అలెర్జీ నియమం వల్ల ఈ ఎంపికను దాటవేశాము. ",
        "confirm_before_order": "ఆర్డర్ చేసే ముందు దయచేసి నిర్ధారించండి: ",
    },
    "ta": {
        "clarify": "தயவுசெய்து சற்று தெளிவாகச் சொல்லவும்: ",
        "refuse_or_alternative": "பாதுகாப்பு/உணவு/ஒவ்வாமை விதியால் இந்தத் தேர்வு தவிர்க்கப்பட்டது. ",
        "confirm_before_order": "ஆர்டர் செய்வதற்கு முன் உறுதிப்படுத்தவும்: ",
    },
    "kn": {
        "clarify": "ದಯವಿಟ್ಟು ಸ್ವಲ್ಪ ಸ್ಪಷ್ಟವಾಗಿ ತಿಳಿಸಿ: ",
        "refuse_or_alternative": "ಸುರಕ್ಷತೆ/ಆಹಾರ/ಅಲರ್ಜಿ ನಿಯಮದಿಂದ ಈ ಆಯ್ಕೆಯನ್ನು ಬಿಡಲಾಗಿದೆ. ",
        "confirm_before_order": "ಆರ್ಡರ್ ಮಾಡುವ ಮೊದಲು ದಯವಿಟ್ಟು ದೃಢೀಕರಿಸಿ: ",
    },
}


# ==============================================================================
# [BLOCK 2] Detection & Normalization  |  Category: Layer 2 · I/O Boundary
# ==============================================================================
def detect_language(text: str) -> str:
    cleaned = (text or "").strip()
    if re.search(r"[\u0C00-\u0C7F]", cleaned):
        return "te"
    if re.search(r"[\u0B80-\u0BFF]", cleaned):
        return "ta"
    if re.search(r"[\u0C80-\u0CFF]", cleaned):
        return "kn"
    if re.search(r"[\u0900-\u097F]", cleaned):
        return "hi"

    lower = cleaned.lower()
    tokens = set(re.findall(r"[a-z]+", lower))
    if tokens & MARATHI_MARKERS:
        return "mr"
    if tokens & TELUGU_MARKERS:
        return "te"
    if tokens & TAMIL_MARKERS:
        return "ta"
    if tokens & KANNADA_MARKERS:
        return "kn"
    if tokens & HINGLISH_MARKERS or "ke andar" in lower or "order karo" in lower:
        return "hinglish"
    return "en"


def normalize_to_english_cues(text: str) -> str:
    out = text or ""
    replacements = [
        (r"\bke andar\b|\bmadhe\b|\blopa\b|\bkulla\b|\bolage\b", " under "),
        (r"\bkam\b|\bkami\b|\btakkuva\b|\bkammi\b|\bkadime\b", " under "),
        (r"\bteekha\b|\bmirchi\b|\btikhat\b|\bkaaram\b|\bkhara\b", " spicy "),
        (r"\bbina\b", " without "),
        (r"\bdo\b", " two "),
        (r"\bkhana\b|\border karo\b|\bmangwao\b|\bjevaycha\b|\boota\b|\bsappadu\b", " order "),
    ]
    for pat, rep in replacements:
        out = re.sub(pat, rep, out, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", out).strip()


# ==============================================================================
# [BLOCK 3] Reply Localization  |  Category: Layer 2 · Response Formatting
# ==============================================================================
def localize_reply(english_reply: str, lang: str, action: str) -> str:
    code = (lang or "en").strip().lower()
    if code == "en":
        return english_reply
    prefix = LOCALIZED_PREFIXES.get(code, {}).get(action, "")
    return f"{prefix}{english_reply}"