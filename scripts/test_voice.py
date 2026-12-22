from pathlib import Path
from app.genie import run_genie_turn
from app.voice import synthesize_voice_over

res = run_genie_turn(
    "mujhe spicy veg khana chahiye 300 ke andar",
    {"city": "Bengaluru", "diet": "veg"},
)
wav_path = Path(synthesize_voice_over(res["reply"], res["language"]))
print("Language:", res["language"])
print("Saved WAV:", wav_path, "| Exists:", wav_path.exists(), "| Bytes:", wav_path.stat().st_size)