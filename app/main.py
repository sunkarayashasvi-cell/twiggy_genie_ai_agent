# ==============================================================================
# [BLOCK 1] Imports & App Setup  |  Category: Core · API
# ==============================================================================
from typing import Any
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from app.audit import get_audit_logs
from app.cart import add_dish_to_cart, confirm_order, get_cart
from app.genie import run_genie_turn
from app.tools import get_menu, list_restaurants
from app.voice import synthesize_voice_over, transcribe_audio_bytes

app = FastAPI(title="Twiggy Genie API", version="0.2.0")


class ChatRequest(BaseModel):
    text: str = Field(..., min_length=1)
    profile: dict[str, Any] = Field(default_factory=dict)
    language: str | None = None


class SpeakRequest(BaseModel):
    text: str = Field(..., min_length=1)
    language: str = Field(default="en")


class AddToCartRequest(BaseModel):
    session_id: str = Field(default="demo-session")
    dish_id: str = Field(..., min_length=1)
    qty: int = Field(default=1, ge=1)


class ConfirmOrderRequest(BaseModel):
    session_id: str = Field(default="demo-session")
    confirm_standard: bool = False
    confirm_high_value: bool = False


# ==============================================================================
# [BLOCK 2] Health & Catalog Routes  |  Category: Layer 1 · Read API
# ==============================================================================
@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "layer": "2-voice-stt"}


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


# ==============================================================================
# [BLOCK 3] Chat, Cart & Audit Routes  |  Category: Layer 1 + Layer 2 · API
# ==============================================================================
@app.post("/chat")
def chat(req: ChatRequest) -> dict[str, Any]:
    return run_genie_turn(text=req.text, profile=req.profile, language=req.language)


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


# ==============================================================================
# [BLOCK 4] Voice Routes  |  Category: Layer 2 · Voice API
# ==============================================================================
@app.post("/voice/speak")
def voice_speak(req: SpeakRequest) -> FileResponse:
    audio_path = synthesize_voice_over(text=req.text, language=req.language)
    return FileResponse(path=audio_path, media_type="audio/wav", filename="genie_reply.wav")


# [UPDATED] Reads audio bytes and runs real STT before Layer 1 Genie safety checks
@app.post("/voice/chat")
async def voice_chat(
    audio: UploadFile = File(...),
    city: str = Form(default="Bengaluru"),
    diet: str | None = Form(default=None),
    language: str | None = Form(default=None),
) -> dict[str, Any]:
    raw_bytes = await audio.read()
    try:
        transcript = transcribe_audio_bytes(
            audio_bytes=raw_bytes,
            filename=audio.filename or "input.wav",
            language=language or None,
        )
    except NotImplementedError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    result = run_genie_turn(
        text=transcript,
        input_source="voice",
        profile={"city": city, "diet": diet or None, "allergens": []},
        language=language or None,
    )
    result["transcript"] = transcript
    result["voice_over_path"] = synthesize_voice_over(result["reply"], result["language"])
    return result