from __future__ import annotations

import hashlib
import math
import secrets
from dataclasses import dataclass

SUPPORTED_BIT_SIZES = (32, 64, 128, 256, 512)
DISCRETE_LOG_MAX_BITS = 40

_SMALL_PRIMES = [
    n for n in range(3, 2000)
    if all(n % d for d in range(2, int(n ** 0.5) + 1))
]


@dataclass(frozen=True)
class DHParameters:
    """Загальновідомі елементи: просте Q і примітивний корінь A."""

    prime: int          # Q
    generator: int      # A
    subgroup_order: int  # p = (Q - 1) / 2
    bits: int

    @property
    def byte_length(self) -> int:
        return (self.prime.bit_length() + 7) // 8

    def to_dict(self) -> dict:
        # Великі числа передаються рядками, щоб не втратити точність у JSON/JS.
        return {
            "prime": str(self.prime),
            "generator": str(self.generator),
            "bits": self.bits,
        }


@dataclass(frozen=True)
class KeyPair:
    private_key: int  # X
    public_key: int   # Y


# ---------------------------------------------------------------------------
# Прості числа
# ---------------------------------------------------------------------------

def is_probable_prime(candidate: int, rounds: int = 40) -> bool:
    """Тест Міллера-Рабіна."""
    if candidate < 2:
        return False
    if candidate in (2, 3):
        return True
    if candidate % 2 == 0:
        return False
    for small_prime in _SMALL_PRIMES:
        if candidate == small_prime:
            return True
        if candidate % small_prime == 0:
            return False

    exponent, power_of_two = candidate - 1, 0
    while exponent % 2 == 0:
        exponent //= 2
        power_of_two += 1

    for _ in range(rounds):
        witness = secrets.randbelow(candidate - 3) + 2
        value = pow(witness, exponent, candidate)
        if value in (1, candidate - 1):
            continue
        for _ in range(power_of_two - 1):
            value = pow(value, 2, candidate)
            if value == candidate - 1:
                break
        else:
            return False
    return True


def _passes_small_prime_sieve(subgroup_order: int, prime: int) -> bool:
    for small_prime in _SMALL_PRIMES:
        if small_prime >= subgroup_order:
            break
        if subgroup_order % small_prime == 0 or prime % small_prime == 0:
            return False
    return True


def generate_safe_prime(bits: int) -> tuple[int, int]:
    """Повертає (Q, p), де Q = 2p + 1, обидва прості, Q має рівно `bits` біт."""
    if bits < 8:
        raise ValueError("Розмір простого числа має бути не менше 8 біт")
    while True:
        subgroup_order = secrets.randbits(bits - 1) | (1 << (bits - 2)) | 1
        prime = 2 * subgroup_order + 1
        if not _passes_small_prime_sieve(subgroup_order, prime):
            continue
        if is_probable_prime(subgroup_order, rounds=20) and is_probable_prime(prime, rounds=20):
            return prime, subgroup_order


# ---------------------------------------------------------------------------
# Примітивний корінь
# ---------------------------------------------------------------------------

def is_primitive_root(candidate: int, prime: int, subgroup_order: int) -> bool:
    """
    A є примітивним коренем Q, якщо його порядок дорівнює Q - 1.
    Для Q = 2p + 1 достатньо перевірити, що A^2 != 1 і A^p != 1 (mod Q).
    """
    if not 1 < candidate < prime - 1:
        return False
    return pow(candidate, 2, prime) != 1 and pow(candidate, subgroup_order, prime) != 1


def find_primitive_root(prime: int, subgroup_order: int) -> int:
    """Найменший примітивний корінь безпечного простого числа."""
    for candidate in range(2, prime - 1):
        if is_primitive_root(candidate, prime, subgroup_order):
            return candidate
    raise ValueError("Примітивний корінь не знайдено")


def generate_parameters(bits: int) -> DHParameters:
    if bits not in SUPPORTED_BIT_SIZES:
        raise ValueError(
            f"Підтримувані розміри: {', '.join(map(str, SUPPORTED_BIT_SIZES))}")
    prime, subgroup_order = generate_safe_prime(bits)
    generator = find_primitive_root(prime, subgroup_order)
    return DHParameters(prime=prime, generator=generator, subgroup_order=subgroup_order, bits=bits)


# ---------------------------------------------------------------------------
# Ключі
# ---------------------------------------------------------------------------

def generate_private_key(parameters: DHParameters) -> int:
    """Випадкове X з діапазону [2, Q - 2]."""
    return secrets.randbelow(parameters.prime - 3) + 2


def compute_public_key(parameters: DHParameters, private_key: int) -> int:
    """Y = A^X mod Q."""
    return pow(parameters.generator, private_key, parameters.prime)


def generate_key_pair(parameters: DHParameters) -> KeyPair:
    private_key = generate_private_key(parameters)
    return KeyPair(private_key=private_key, public_key=compute_public_key(parameters, private_key))


def is_valid_public_key(public_key: int, parameters: DHParameters) -> bool:
    """Відкидає тривіальні значення 0, 1, Q-1 та значення поза полем."""
    return 1 < public_key < parameters.prime - 1


def compute_shared_secret(peer_public_key: int, own_private_key: int, parameters: DHParameters) -> int:
    """K = (Y_іншого)^X_свій mod Q."""
    if not is_valid_public_key(peer_public_key, parameters):
        raise ValueError("Некоректний відкритий ключ")
    return pow(peer_public_key, own_private_key, parameters.prime)


def derive_symmetric_key(shared_secret: int, parameters: DHParameters) -> bytes:
    """
    Перетворює число K на 256-бітний ключ для AES: SHA-256(K у вигляді
    байтів фіксованої довжини). Ту саму процедуру виконує клієнт у браузері.
    """
    secret_bytes = shared_secret.to_bytes(parameters.byte_length, "big")
    return hashlib.sha256(secret_bytes).digest()


def key_fingerprint(symmetric_key: bytes) -> str:
    """Короткий відбиток ключа для візуального порівняння (16 hex-символів)."""
    digest = hashlib.sha256(symmetric_key).hexdigest()[:16]
    return " ".join(digest[i:i + 4] for i in range(0, 16, 4))


# ---------------------------------------------------------------------------
# Атака: обчислення дискретного логарифму
# ---------------------------------------------------------------------------

def solve_discrete_log(public_key: int, parameters: DHParameters) -> int | None:
    """
    Алгоритм «малий крок - великий крок» (baby-step giant-step):
    знаходить X таке, що A^X = Y (mod Q), за O(sqrt(Q)) операцій.
    Працює лише для малих Q - саме це демонструє стійкість DH.
    """
    if parameters.prime.bit_length() > DISCRETE_LOG_MAX_BITS:
        raise ValueError(
            f"Для {parameters.bits}-бітного Q потрібно близько 2^{parameters.bits // 2} операцій"
        )
    prime, generator = parameters.prime, parameters.generator
    step = math.isqrt(prime - 1) + 1

    baby_steps: dict[int, int] = {}
    value = 1
    for exponent in range(step):
        baby_steps.setdefault(value, exponent)
        value = value * generator % prime

    giant_factor = pow(generator, -step, prime)
    gamma = public_key
    for giant_index in range(step):
        baby_index = baby_steps.get(gamma)
        if baby_index is not None:
            return giant_index * step + baby_index
        gamma = gamma * giant_factor % prime
    return None
