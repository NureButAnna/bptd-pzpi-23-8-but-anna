from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from chat_room import ChatRoom
from diffie_hellman import DISCRETE_LOG_MAX_BITS, SUPPORTED_BIT_SIZES

DEFAULT_BITS = 256
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

room = ChatRoom()


@asynccontextmanager
async def lifespan(_: FastAPI):
    await room.initialize(DEFAULT_BITS)
    yield


app = FastAPI(title="ЛБ4. Обмін ключами Діффі-Хеллмана", lifespan=lifespan)


class ParametersRequest(BaseModel):
    bits: int


class MitmRequest(BaseModel):
    enabled: bool


class DiscreteLogRequest(BaseModel):
    user_id: str


# ---------------------------------------------------------------------------
# REST
# ---------------------------------------------------------------------------

@app.get("/api/config")
async def get_config():
    return {
        "supported_bits": list(SUPPORTED_BIT_SIZES),
        "discrete_log_max_bits": DISCRETE_LOG_MAX_BITS,
    }


@app.post("/api/parameters")
async def regenerate_parameters(request: ParametersRequest):
    if request.bits not in SUPPORTED_BIT_SIZES:
        raise HTTPException(status_code=400, detail="Непідтримуваний розмір Q")
    parameters = await room.regenerate_parameters(request.bits)
    return parameters.to_dict()


@app.post("/api/mitm")
async def set_mitm(request: MitmRequest):
    await room.set_mitm_enabled(request.enabled)
    return {"mitm_enabled": request.enabled}


@app.post("/api/discrete-log")
async def find_private_key(request: DiscreteLogRequest):
    try:
        return await room.find_private_key(request.user_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


# ---------------------------------------------------------------------------
# WebSocket
# ---------------------------------------------------------------------------

@app.websocket("/ws/chat")
async def chat_socket(websocket: WebSocket, name: str = Query(..., min_length=1, max_length=64)):
    await websocket.accept()
    participant = await room.join(websocket, name)
    try:
        while True:
            message = await websocket.receive_json()
            if isinstance(message, dict):
                await room.handle_client_message(participant.user_id, message)
    except (WebSocketDisconnect, ValueError):
        pass
    finally:
        await room.leave(participant.user_id)


@app.websocket("/ws/observer")
async def observer_socket(websocket: WebSocket):
    await websocket.accept()
    await room.add_observer(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        room.remove_observer(websocket)


app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
