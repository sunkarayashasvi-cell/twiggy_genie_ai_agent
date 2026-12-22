from app.db import get_supabase_client

def main() -> None:
    client = get_supabase_client()
    print("Supabase client initialized:", client.supabase_url)

if __name__ == "__main__":
    main()