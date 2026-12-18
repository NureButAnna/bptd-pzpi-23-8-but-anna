"""key_routes.py — кроки 1–2: генерація ключів і передача відкритого ключа співрозмовнику."""

import time

from fastapi import APIRouter, HTTPException

import rsa_core as rsa
from server.config import DEVICE
from server.peer_client import post_to_peer
from server.schemas import KeyGenerationRequest, PublicKeyPacket
from server.state import now, require_keys, state

router = APIRouter(prefix="/api/keys")


def parse_integer(value: str | None, name: str) -> int | None:
    if value is None or not value.strip():
        return None
    try:
        return int(value.strip())
    except ValueError:
        raise HTTPException(400, f"{name} має бути цілим числом")


@router.post("/generate")
def generate_keys(req: KeyGenerationRequest):
    """Крок 1. Формує пару ключів: з випадкових простих P, Q або з введених вручну."""
    started = time.perf_counter()
    if req.mode == "manual":
        p, q = parse_integer(req.p, "P"), parse_integer(req.q, "Q")
        if p is None or q is None:
            raise HTTPException(400, "Введіть обидва числа P і Q")
        try:
            public_key, private_key, trace = rsa.build_rsa_keypair_from_primes(p, q, parse_integer(req.e, "E"))
        except ValueError as err:
            raise HTTPException(400, str(err))
    else:
        public_key, private_key, trace = rsa.generate_rsa_keypair(req.prime_bits)

    state.public_key, state.private_key = public_key, private_key
    state.key_shared_at = None           # нові ключі — співрозмовник про них ще не знає
    state.key_trace = {**trace.to_dict(),
                       "source": req.mode,
                       "elapsed_ms": round((time.perf_counter() - started) * 1000, 1),
                       "n_bits": public_key.n.bit_length()}
    return state.key_trace


@router.post("/share")
def share_public_key():
    """Крок 2. Надсилає СВІЙ відкритий ключ (E, N) співрозмовнику. Закритий ключ не передається."""
    require_keys()
    packet = {"sender_id": DEVICE["id"], "public_key": state.public_key.to_dict()}
    post_to_peer("/api/keys/incoming", packet)
    state.key_shared_at = now()
    return {"shared_at": state.key_shared_at, "packet": packet}


@router.post("/incoming")
def accept_peer_public_key(packet: PublicKeyPacket):
    """Приймає відкритий ключ співрозмовника — ним шифруватимуться повідомлення для нього."""
    state.log_packet("in", "POST /api/keys/incoming", packet.model_dump())
    try:
        key = rsa.PublicKey.from_dict(packet.public_key)
    except (KeyError, ValueError):
        raise HTTPException(400, "Некоректний відкритий ключ")
    state.peer_public_key = {**key.to_dict(), "from": packet.sender_id, "received_at": now()}
    reply = {"status": "key accepted"}
    state.log_packet("out", "відповідь на /api/keys/incoming", reply)
    return reply
