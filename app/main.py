from typing import Any
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from app.genie import run_genie_turn
from app.tools import get_menu, list_restaurants
from fastapi import File, Form, UploadFile
from fastapi.responses import FileResponse
from app.voice import synthesize_voice_over, transcribe_audio_placeholder
import logging
import time
from fastapi import Request
from app.audit import get_audit_logs
from app.cart import add_dish_to_cart, confirm_order, get_cart

app = FastAPI(title="Twiggy Genie Core API", version="0.1.0")

logger = logging.getLogger("twiggy.api")
logging.basicConfig(level=logging.INFO)

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000
    logger.info("%s %s -> %s (%.1f ms)", request.method, request.url.path, response.status_code, elapsed_ms)
    return response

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

class SpeakRequest(BaseModel):
    text: str = Field(..., min_length=1)
    language: str = Field(default="en")


@app.post("/voice/speak")
def voice_speak(req: SpeakRequest) -> FileResponse:
    audio_path = synthesize_voice_over(text=req.text, language=req.language)
    return FileResponse(path=audio_path, media_type="audio/wav", filename="genie_reply.wav")


@app.post("/voice/chat")
async def voice_chat(
    audio: UploadFile = File(...),
    city: str = Form(default="Bengaluru"),
    diet: str | None = Form(default=None),
    language: str | None = Form(default=None),
) -> dict[str, Any]:
    try:
        transcript = transcribe_audio_placeholder(audio.filename or "input.wav")
    except NotImplementedError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from exc

    result = run_genie_turn(
        text=transcript,
        profile={"city": city, "diet": diet, "allergens": []},
        language=language,
    )
    result["transcript"] = transcript
    result["voice_over_path"] = synthesize_voice_over(result["reply"], result["language"])
    return result

class AddToCartRequest(BaseModel):
    session_id: str = Field(default="demo-session")
    dish_id: str = Field(..., min_length=1)
    qty: int = Field(default=1, ge=1)

class ConfirmOrderRequest(BaseModel):
    session_id: str = Field(default="demo-session")
    confirm_standard: bool = False
    confirm_high_value: bool = False

@app.post("/cart/add")
def cart_add(req: AddToCartRequest) -> dict[str, Any]:
    try:
        return add_dish_to_cart(req.session_id, req.dish_id, req.qty)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (ValueError, PermissionError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

@app.get("/cart/{session_id}")
def cart_view(session_id: str) -> dict[str, Any]:
    return get_cart(session_id)

@app.post("/orders/confirm")
def order_confirm(req: ConfirmOrderRequest) -> dict[str, Any]:
    try:
        return confirm_order(req.session_id, req.confirm_standard, req.confirm_high_value)
    except (ValueError, PermissionError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

@app.get("/audit")
def audit_view(limit: int = 30) -> dict[str, Any]:
    return {"logs": get_audit_logs(limit=limit)}