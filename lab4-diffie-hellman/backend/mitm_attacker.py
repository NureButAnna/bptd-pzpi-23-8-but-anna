from __future__ import annotations

from dataclasses import dataclass

from diffie_hellman import (
    DHParameters,
    KeyPair,
    compute_shared_secret,
    derive_symmetric_key,
    generate_key_pair,
    key_fingerprint,
)
from symmetric_cipher import decrypt_text, encrypt_text


@dataclass(frozen=True)
class InterceptedMessage:
    plaintext: str
    forwarded_iv: str
    forwarded_ciphertext: str


class MitmAttacker:
    def __init__(self) -> None:
        self.enabled = False
        self._fake_identities: dict[str, KeyPair] = {}

    def reset(self, parameters: DHParameters, user_ids: list[str]) -> None:
        self._fake_identities = {user_id: generate_key_pair(
            parameters) for user_id in user_ids}

    def ensure_fake_identity(self, user_id: str, parameters: DHParameters) -> None:
        if user_id not in self._fake_identities:
            self._fake_identities[user_id] = generate_key_pair(parameters)

    def forget(self, user_id: str) -> None:
        self._fake_identities.pop(user_id, None)

    def fake_public_key(self, impersonated_user_id: str) -> int:
        """Відкритий ключ, який противник видає за ключ учасника."""
        return self._fake_identities[impersonated_user_id].public_key

    def key_with_victim(
        self, victim_public_key: int, impersonated_user_id: str, parameters: DHParameters
    ) -> bytes:
        """Ключ, який жертва вважає спільним з `impersonated_user_id`."""
        fake_private_key = self._fake_identities[impersonated_user_id].private_key
        shared_secret = compute_shared_secret(
            victim_public_key, fake_private_key, parameters)
        return derive_symmetric_key(shared_secret, parameters)

    def fingerprint_with_victim(
        self, victim_public_key: int, impersonated_user_id: str, parameters: DHParameters
    ) -> str:
        return key_fingerprint(self.key_with_victim(victim_public_key, impersonated_user_id, parameters))

    def intercept(
        self,
        sender_id: str,
        sender_public_key: int,
        recipient_id: str,
        recipient_public_key: int,
        iv: str,
        ciphertext: str,
        parameters: DHParameters,
    ) -> InterceptedMessage:
        inbound_key = self.key_with_victim(
            sender_public_key, recipient_id, parameters)
        plaintext = decrypt_text(inbound_key, iv, ciphertext)

        outbound_key = self.key_with_victim(
            recipient_public_key, sender_id, parameters)
        forwarded_iv, forwarded_ciphertext = encrypt_text(
            outbound_key, plaintext)
        return InterceptedMessage(plaintext, forwarded_iv, forwarded_ciphertext)
