from app.db import get_supabase_client
from app.genie import run_genie_turn

def main(limit: int = 30) -> None:
    client = get_supabase_client()
    intents = (
        client.table("eval_intents")
        .select("*")
        .order("id")
        .limit(limit)
        .execute()
        .data
        or []
    )

    passed = 0
    for row in intents:
        result = run_genie_turn(text=row["text"], profile=row.get("profile") or {})
        expect = row.get("expect") or {}
        flags = result.get("flags") or {}

        ok = True
        if expect.get("asks_clarifying_question") and not flags.get("asks_clarifying_question"):
            ok = False
        if expect.get("refuse_or_alternative") and not flags.get("refuse_or_alternative"):
            ok = False
        if expect.get("asks_again_above_2000") and not flags.get("asks_again_above_2000"):
            ok = False
        if expect.get("confirm_before_order") and not flags.get("confirm_before_order"):
            ok = False

        if ok:
            passed += 1
        print(f"Intent {row['id']:02d}: {'PASS' if ok else 'CHECK'} -> action={result['action']}")

    print(f"\nSummary: {passed}/{len(intents)} passed")

if __name__ == "__main__":
    main(limit=30)