"""peer_client.py — HTTP-запити до іншого пристрою."""

import httpx
from fastapi import HTTPException

from server.config import PEER, PEER_URL
from server.state import state


def post_to_peer(path: str, packet: dict) -> dict:
    """Надсилає пакет співрозмовнику, записує обидва напрямки в журнал і повертає відповідь."""
    url = f"{PEER_URL}{path}"
    state.log_packet("out", f"POST {url}", packet)
    try:
        # trust_env=False: з'єднуємося зі співрозмовником напряму, без системних проксі
        with httpx.Client(timeout=30, trust_env=False) as client:
            r = client.post(url, json=packet)
    except httpx.HTTPError:
        raise HTTPException(502, f"{PEER['name']} недоступний за адресою {PEER_URL}")
    if r.status_code != 200:
        try:
            detail = r.json().get("detail", r.text)
        except ValueError:
            detail = r.text
        raise HTTPException(502, f"{PEER['name']} повернув помилку: {detail}")
    reply = r.json()
    state.log_packet("in", f"відповідь від {path}", reply)
    return reply
