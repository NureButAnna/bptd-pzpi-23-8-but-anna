from __future__ import annotations

import asyncio
import secrets
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone

from cryptography.exceptions import InvalidTag
from fastapi import WebSocket

from diffie_hellman import (
    DHParameters,
    generate_parameters,
    is_valid_public_key,
    solve_discrete_log,
)
from mitm_attacker import MitmAttacker

USER_COLORS = [
    "#2563eb",  # синій
    "#d97706",  # бурштиновий
    "#9333ea",  # фіолетовий
    "#db2777",  # рожевий
    "#0891b2",  # бірюзовий
    "#dc2626",  # червоний
    "#4f46e5",  # індиго
    "#65a30d",  # оливковий
]
MAX_NAME_LENGTH = 32
MAX_EVENTS = 300


@dataclass
class Participant:
    user_id: str
    name: str
    color: str
    websocket: WebSocket
    public_key: int | None = None

    def profile(self) -> dict:
        return {"user_id": self.user_id, "name": self.name, "color": self.color}


@dataclass
class ChannelEvent:
    kind: str
    title: str
    details: dict = field(default_factory=dict)
    color: str | None = None
    event_id: str = field(default_factory=lambda: secrets.token_hex(6))
    time: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "id": self.event_id,
            "kind": self.kind,
            "title": self.title,
            "details": self.details,
            "color": self.color,
            "time": self.time,
        }


class ChatRoom:
    def __init__(self) -> None:
        self.parameters: DHParameters | None = None
        self.participants: dict[str, Participant] = {}
        self.observers: set[WebSocket] = set()
        self.attacker = MitmAttacker()
        self.events: deque[ChannelEvent] = deque(maxlen=MAX_EVENTS)

    # ------------------------------------------------------------------
    # Параметри
    # ------------------------------------------------------------------

    async def initialize(self, bits: int) -> None:
        self.parameters = await asyncio.to_thread(generate_parameters, bits)
        self.attacker.reset(self.parameters, [])
        self._record_event(self._parameters_event("Згенеровано загальновідомі параметри"))

    async def regenerate_parameters(self, bits: int) -> DHParameters:
        self.parameters = await asyncio.to_thread(generate_parameters, bits)
        for participant in self.participants.values():
            participant.public_key = None
        self.attacker.reset(self.parameters, list(self.participants))

        await self._broadcast_to_clients(
            {"type": "parameters_changed", "parameters": self.parameters.to_dict()}
        )
        await self._broadcast_participants()
        await self._publish_event(self._parameters_event("Параметри оновлено, усі учасники генерують нові ключі"))
        return self.parameters

    def _parameters_event(self, title: str) -> ChannelEvent:
        return ChannelEvent(
            kind="parameters",
            title=title,
            details={
                "Q": str(self.parameters.prime),
                "A": str(self.parameters.generator),
                "Розмір": f"{self.parameters.bits} біт",
            },
        )

    # ------------------------------------------------------------------
    # Учасники
    # ------------------------------------------------------------------

    async def join(self, websocket: WebSocket, name: str) -> Participant:
        clean_name = " ".join(name.split())[:MAX_NAME_LENGTH] or "Без імені"
        participant = Participant(
            user_id=secrets.token_hex(4),
            name=clean_name,
            color=self._pick_free_color(),
            websocket=websocket,
        )
        self.participants[participant.user_id] = participant
        self.attacker.ensure_fake_identity(participant.user_id, self.parameters)

        await self._send(
            websocket,
            {
                "type": "welcome",
                "self": participant.profile(),
                "parameters": self.parameters.to_dict(),
            },
        )
        await self._broadcast_system(f"{clean_name} приєднується до чату", exclude=participant.user_id)
        await self._broadcast_participants()
        await self._publish_event(
            ChannelEvent(kind="join", title=f"{clean_name} підключається", color=participant.color)
        )
        return participant

    async def leave(self, user_id: str) -> None:
        participant = self.participants.pop(user_id, None)
        if participant is None:
            return
        self.attacker.forget(user_id)
        await self._broadcast_system(f"{participant.name} виходить з чату")
        await self._broadcast_participants()
        await self._publish_event(
            ChannelEvent(kind="leave", title=f"{participant.name} відключається", color=participant.color)
        )

    def _pick_free_color(self) -> str:
        used = {participant.color for participant in self.participants.values()}
        for color in USER_COLORS:
            if color not in used:
                return color
        return USER_COLORS[len(self.participants) % len(USER_COLORS)]

    # ------------------------------------------------------------------
    # Повідомлення від клієнтів
    # ------------------------------------------------------------------

    async def handle_client_message(self, user_id: str, message: dict) -> None:
        message_type = message.get("type")
        if message_type == "public_key":
            await self._register_public_key(user_id, message.get("value"))
        elif message_type == "chat_message":
            await self._relay_chat_message(user_id, message)
        else:
            await self._send_error(user_id, "Невідомий тип повідомлення")

    async def _register_public_key(self, user_id: str, raw_value) -> None:
        participant = self.participants[user_id]
        try:
            public_key = int(str(raw_value))
        except ValueError:
            await self._send_error(user_id, "Відкритий ключ має бути цілим числом")
            return
        if not is_valid_public_key(public_key, self.parameters):
            await self._send_error(user_id, "Відкритий ключ поза допустимим діапазоном (1, Q-1)")
            return

        participant.public_key = public_key
        await self._broadcast_participants()
        await self._publish_event(
            ChannelEvent(
                kind="public_key",
                title=f"{participant.name} публікує відкритий ключ Y",
                details={"Y": str(public_key)},
                color=participant.color,
            )
        )

    async def _relay_chat_message(self, sender_id: str, message: dict) -> None:
        sender = self.participants[sender_id]
        message_id = str(message.get("message_id", ""))[:64]
        envelopes = message.get("envelopes")
        if not isinstance(envelopes, list):
            await self._send_error(sender_id, "Некоректний формат повідомлення")
            return

        sent_at = datetime.now(timezone.utc).isoformat()
        for envelope in envelopes:
            if not isinstance(envelope, dict):
                continue
            recipient = self.participants.get(str(envelope.get("to")))
            iv, ciphertext = envelope.get("iv"), envelope.get("ciphertext")
            if recipient is None or not isinstance(iv, str) or not isinstance(ciphertext, str):
                continue

            await self._publish_event(
                ChannelEvent(
                    kind="ciphertext",
                    title=f"{sender.name} -> {recipient.name}: шифротекст",
                    details={"IV": iv, "Шифротекст": ciphertext},
                    color=sender.color,
                )
            )

            if self.attacker.enabled:
                forwarded = await self._intercept(sender, recipient, iv, ciphertext)
                if forwarded is None:
                    continue
                iv, ciphertext = forwarded

            await self._send(
                recipient.websocket,
                {
                    "type": "chat_message",
                    "message_id": message_id,
                    "from": sender.user_id,
                    "iv": iv,
                    "ciphertext": ciphertext,
                    "sent_at": sent_at,
                },
            )

    async def _intercept(
        self, sender: Participant, recipient: Participant, iv: str, ciphertext: str
    ) -> tuple[str, str] | None:
        if sender.public_key is None or recipient.public_key is None:
            return None
        try:
            intercepted = self.attacker.intercept(
                sender.user_id, sender.public_key,
                recipient.user_id, recipient.public_key,
                iv, ciphertext, self.parameters,
            )
        except (InvalidTag, ValueError):
            await self._publish_event(
                ChannelEvent(
                    kind="error",
                    title=f"Противник не зміг розшифрувати {sender.name} -> {recipient.name}",
                    details={"Причина": "повідомлення зашифроване ключем, якого противник не знає"},
                )
            )
            return None

        await self._publish_event(
            ChannelEvent(
                kind="intercepted",
                title=f"Противник прочитав {sender.name} -> {recipient.name}",
                details={
                    "Відкритий текст": intercepted.plaintext,
                    "Новий шифротекст": intercepted.forwarded_ciphertext,
                },
                color=sender.color,
            )
        )
        return intercepted.forwarded_iv, intercepted.forwarded_ciphertext

    # ------------------------------------------------------------------
    # Атаки
    # ------------------------------------------------------------------

    async def set_mitm_enabled(self, enabled: bool) -> None:
        self.attacker.enabled = enabled
        await self._broadcast_participants()
        title = (
            "Увімкнено атаку MITM: відкриті ключі підмінюються"
            if enabled
            else "Атаку MITM вимкнено: пересилаються справжні ключі"
        )
        await self._publish_event(ChannelEvent(kind="attack", title=title))

    async def find_private_key(self, user_id: str) -> dict:
        participant = self.participants.get(user_id)
        if participant is None or participant.public_key is None:
            raise ValueError("Учасник ще не опублікував відкритий ключ")

        started = time.perf_counter()
        private_key = await asyncio.to_thread(solve_discrete_log, participant.public_key, self.parameters)
        elapsed_ms = (time.perf_counter() - started) * 1000
        if private_key is None:
            raise ValueError("Дискретний логарифм не знайдено")

        result = {
            "user_id": user_id,
            "name": participant.name,
            "public_key": str(participant.public_key),
            "private_key": str(private_key),
            "elapsed_ms": round(elapsed_ms, 2),
            "verified": pow(self.parameters.generator, private_key, self.parameters.prime) == participant.public_key,
        }
        await self._publish_event(
            ChannelEvent(
                kind="attack",
                title=f"Знайдено закритий ключ X учасника {participant.name}",
                details={"X": str(private_key), "Час": f"{result['elapsed_ms']} мс"},
                color=participant.color,
            )
        )
        return result

    # ------------------------------------------------------------------
    # Представлення стану
    # ------------------------------------------------------------------

    def _participants_view_for(self, viewer_id: str) -> list[dict]:
        """Те, що отримує конкретний клієнт. Під час MITM ключі інших підмінені."""
        view = []
        for participant in self.participants.values():
            public_key = participant.public_key
            if self.attacker.enabled and participant.user_id != viewer_id and public_key is not None:
                public_key = self.attacker.fake_public_key(participant.user_id)
            view.append({**participant.profile(), "public_key": str(public_key) if public_key else None})
        return view

    def observer_state(self) -> dict:
        participants = []
        for participant in self.participants.values():
            participants.append(
                {
                    **participant.profile(),
                    "public_key": str(participant.public_key) if participant.public_key else None,
                    "fake_public_key": str(self.attacker.fake_public_key(participant.user_id)),
                }
            )
        return {
            "type": "state",
            "parameters": self.parameters.to_dict(),
            "mitm_enabled": self.attacker.enabled,
            "participants": participants,
            "mitm_channels": self._mitm_channels() if self.attacker.enabled else [],
        }

    def _mitm_channels(self) -> list[dict]:
        """Для кожної впорядкованої пари: відбиток ключа, який жертва ділить з противником."""
        channels = []
        members = [p for p in self.participants.values() if p.public_key is not None]
        for victim in members:
            for impersonated in members:
                if victim.user_id == impersonated.user_id:
                    continue
                channels.append(
                    {
                        "victim": victim.profile(),
                        "impersonated": impersonated.profile(),
                        "fingerprint": self.attacker.fingerprint_with_victim(
                            victim.public_key, impersonated.user_id, self.parameters
                        ),
                    }
                )
        return channels

    # ------------------------------------------------------------------
    # Спостерігачі (сторінка «Канал зв'язку»)
    # ------------------------------------------------------------------

    async def add_observer(self, websocket: WebSocket) -> None:
        self.observers.add(websocket)
        await self._send(websocket, self.observer_state())
        await self._send(websocket, {"type": "events", "events": [e.to_dict() for e in self.events]})

    def remove_observer(self, websocket: WebSocket) -> None:
        self.observers.discard(websocket)

    def _record_event(self, event: ChannelEvent) -> None:
        self.events.append(event)

    async def _publish_event(self, event: ChannelEvent) -> None:
        self._record_event(event)
        await self._broadcast_to_observers({"type": "event", "event": event.to_dict()})
        await self._broadcast_to_observers(self.observer_state())

    # ------------------------------------------------------------------
    # Надсилання
    # ------------------------------------------------------------------

    async def _broadcast_participants(self) -> None:
        for participant in list(self.participants.values()):
            await self._send(
                participant.websocket,
                {"type": "participants", "participants": self._participants_view_for(participant.user_id)},
            )

    async def _broadcast_system(self, text: str, exclude: str | None = None) -> None:
        for participant in list(self.participants.values()):
            if participant.user_id != exclude:
                await self._send(participant.websocket, {"type": "system", "text": text})

    async def _broadcast_to_clients(self, payload: dict) -> None:
        for participant in list(self.participants.values()):
            await self._send(participant.websocket, payload)

    async def _broadcast_to_observers(self, payload: dict) -> None:
        for observer in list(self.observers):
            if not await self._send(observer, payload):
                self.observers.discard(observer)

    async def _send_error(self, user_id: str, text: str) -> None:
        participant = self.participants.get(user_id)
        if participant:
            await self._send(participant.websocket, {"type": "error", "text": text})

    @staticmethod
    async def _send(websocket: WebSocket, payload: dict) -> bool:
        try:
            await websocket.send_json(payload)
            return True
        except Exception:
            return False
