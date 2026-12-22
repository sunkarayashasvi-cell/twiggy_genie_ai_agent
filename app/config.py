import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class Settings:
    supabase_url: str
    supabase_key: str
    app_env: str = "dev"

def get_settings() -> Settings:
    url = os.getenv("SUPABASE_URL", "").strip()
    key = os.getenv("SUPABASE_KEY", "").strip()
    if not url or not key:
        raise RuntimeError("Missing SUPABASE_URL or SUPABASE_KEY in .env")
    return Settings(
        supabase_url=url,
        supabase_key=key,
        app_env=os.getenv("APP_ENV", "dev").strip(),
    )