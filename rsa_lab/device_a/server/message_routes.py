"""message_routes.py — кроки 3–4: шифрування й відправлення, приймання, розшифрування."""

import time

from fastapi import APIRouter, HTTPException

import rsa_core as rsa
from server.config import DEVICE, PEER
from server.peer_client import post_to_peer
from server.schemas import EncryptedPacket, SendRequest
from server.state import blocks_to_strings, now, require_keys, state

router = APIRouter(prefix="/api")

POWER_STEPS_SHOWN = 64     # скільки кроків «квадрат і множення» віддаємо інтерфейсу


@router.post("/send")
def send_message(req: SendRequest):
    """Крок 3. Шифрує повідомлення відкритим ключем співрозмовника: Ci = Mi^E mod N,
    і надсилає шифротекст. Власні ключі відправнику не потрібні."""
    if state.peer_public_key is None:
        raise HTTPException(409, f"Немає відкритого ключа пристрою {PEER['id']}")
    encrypted = rsa.encrypt_message(req.message, rsa.PublicKey.from_dict(state.peer_public_key))
    packet = {
        "sender_id": DEVICE["id"],
        "length": encrypted["length"],
        "cipher_blocks": blocks_to_strings(encrypted["cipher_blocks"]),
    }
    reply = post_to_peer("/api/receive", packet)
    return {
        "peer_public_key": state.peer_public_key,
        "block_size": encrypted["block_size"],
        "length": encrypted["length"],
        "plain_blocks": blocks_to_strings(encrypted["plain_blocks"]),
        "cipher_blocks": packet["cipher_blocks"],
        "packet": packet,
        "reply": reply,
    }


@router.post("/receive")
def receive_message(packet: EncryptedPacket):
    """Приймання шифротексту. Повідомлення зберігається ЗАШИФРОВАНИМ —
    розшифровується лише тоді, коли користувач натисне «Розшифрувати»."""
    state.log_packet("in", "POST /api/receive", packet.model_dump())
    try:
        cipher_blocks = [int(c) for c in packet.cipher_blocks]
    except ValueError:
        raise HTTPException(400, "Шифротекст має складатися з цілих чисел")
    if not cipher_blocks or packet.length < 1:
        raise HTTPException(400, "Порожнє повідомлення")

    entry = {
        "id": len(state.inbox) + 1,
        "time": now(),
        "from": packet.sender_id,
        "length": packet.length,
        "cipher_blocks": packet.cipher_blocks,
        "decryption": None,                      # з'явиться після натискання «Розшифрувати»
    }
    state.inbox.insert(0, entry)
    reply = {"status": "delivered", "message_id": entry["id"]}
    state.log_packet("out", "відповідь на /api/receive", reply)
    return reply


@router.get("/inbox")
def get_inbox():
    return state.inbox


@router.post("/inbox/{message_id}/decrypt")
def decrypt_inbox_message(message_id: int):
    """Крок 4. Розшифровує повідомлення закритим ключем цього пристрою: Mi = Ci^D mod N,
    і повертає всі проміжні дані для покрокового показу."""
    require_keys()
    entry = next((m for m in state.inbox if m["id"] == message_id), None)
    if entry is None:
        raise HTTPException(404, f"Повідомлення №{message_id} не знайдено")

    started = time.perf_counter()
    key = state.private_key
    detailed = rsa.decrypt_message_detailed([int(c) for c in entry["cipher_blocks"]], entry["length"], key)
    chunks = detailed["byte_chunks"]

    entry["decryption"] = {
        "d": str(key.d),
        "n": str(key.n),
        "d_bits": key.d.bit_length(),
        "block_size": rsa.block_size_bytes(key.n),
        "plain_blocks": blocks_to_strings(detailed["plain_blocks"]),
        "byte_chunks": [c.hex(" ") for c in chunks] if chunks else None,
        # протокол «квадрат і множення» для 1-го блоку
        "power_steps": [{k: str(v) for k, v in step.items()}
                        for step in detailed["power_steps"][:POWER_STEPS_SHOWN]],
        "power_steps_total": len(detailed["power_steps"]),
        "power_multiplications": bin(key.d).count("1"),
        "text": detailed["text"],
        "error": detailed["error"],
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
    }
    return entry
