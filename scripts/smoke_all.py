from app.genie import run_genie_turn
from app.voice import synthesize_voice_over

def main() -> None:
    checks = [
        ("en", "order something spicy under 300", {"city": "Bengaluru", "diet": "veg"}),
        ("hinglish", "mujhe spicy veg khana chahiye 300 ke andar", {"city": "Mumbai", "diet": "veg"}),
        ("refusal", "I want prawn curry", {"city": "Chennai", "diet": "nonveg", "allergens": ["shellfish"]}),
    ]
    for label, text, profile in checks:
        res = run_genie_turn(text, profile)
        wav = synthesize_voice_over(res["reply"], res["language"])
        print(f"[{label}] lang={res['language']} action={res['action']} wav={wav}")

if __name__ == "__main__":
    main()