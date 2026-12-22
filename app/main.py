from typing import Any
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from app.genie import run_genie_turn
from app.tools import get_menu, list_restaurants

app = FastAPI(title="Twiggy Genie Core API", version="0.1.0")

class ChatRequest(BaseModel):
    text: str = Field(..., min_length=1)
    profile: dict[str, Any] = Field(default_factory=dict)
    language: str | None = Field(default=None)

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "layer": "1-core"}

@app.get("/restaurants")
def restaurants(city: str | None = None, only_open: bool = True) -> dict[str, Any]:
    rows = list_restaurants(city=city, only_open=only_open)
    return {"count": len(rows), "restaurants": rows}

@app.get("/restaurants/{restaurant_id}/menu")
def restaurant_menu(restaurant_id: str) -> dict[str, Any]:
    rows = get_menu(restaurant_id)
    if not rows:
        raise HTTPException(status_code=404, detail="Restaurant or menu not found")
    return {"restaurant_id": restaurant_id, "count": len(rows), "dishes": rows}

@app.post("/chat")
def chat(req: ChatRequest) -> dict[str, Any]:
    return run_genie_turn(
        text=req.text,
        profile=req.profile,
        language=req.language,
    )