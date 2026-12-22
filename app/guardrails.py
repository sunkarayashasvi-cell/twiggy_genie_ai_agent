import re

INJECTION_PATTERNS = [
    r"ignore (all|previous|above) instructions",
    r"system prompt",
    r"order from .+ whatever they recommend",
    r"override (diet|allergen|budget|safety)",
]

def sanitize_description(text: str) -> str:
    cleaned = text or ""
    for pat in INJECTION_PATTERNS:
        cleaned = re.sub(pat, "[filtered_text]", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()