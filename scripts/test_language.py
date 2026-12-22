from app.genie import run_genie_turn

samples = [
    ("mujhe spicy veg khana chahiye 300 ke andar", {"city": "Bengaluru", "diet": "veg"}),
    ("मुझे बिना पीनट के जैन खाना चाहिए", {"city": "Mumbai", "diet": "jain", "allergens": ["peanut"]}),
    ("order something spicy under 300", {"city": "Delhi", "diet": "veg"}),
]

for text, profile in samples:
    res = run_genie_turn(text, profile)
    print(res["language"], "->", res["action"], "|", res["reply"])