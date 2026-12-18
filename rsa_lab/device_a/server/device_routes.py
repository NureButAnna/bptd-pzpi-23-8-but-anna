"""device_routes.py — інформація про пристрій, журнал мережі, скидання."""

from fastapi import APIRouter

from server.config import DEVICE, PEER, PEER_URL, own_network_address
from server.state import state

router = APIRouter(prefix="/api")


@router.get("/info")
def device_info():
    return {
        **DEVICE,
        "network": own_network_address(),
        "peer": {**PEER, "url": PEER_URL},
        "has_keys": state.public_key is not None,
        "public_key": state.public_key.to_dict() if state.public_key else None,
        "key_trace": state.key_trace,
        "key_shared_at": state.key_shared_at,
        "peer_public_key": state.peer_public_key,
    }


@router.get("/network-log")
def get_network_log():
    return state.network_log


@router.post("/reset")
def reset_device():
    state.reset()
    return {"status": "reset"}
