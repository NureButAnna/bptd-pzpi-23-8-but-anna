"""
rsa_core.py — ядро алгоритму RSA, реалізоване з нуля (без криптографічних бібліотек).

Етапи (згідно з методичними вказівками, п. 2.3):
  1. Обираються два випадкові прості числа P і Q заданого розміру.
  2. Обчислюється модуль N = P * Q.
  3. Обчислюється функція Ейлера φ(N) = (P - 1)(Q - 1).
  4. Обирається E (1 < E < φ(N)), взаємно просте з φ(N) (зазвичай 65537).
  5. Обчислюється D — мультиплікативно обернене до E за модулем φ(N): D*E ≡ 1 (mod φ(N)).
  Відкритий ключ: (E, N).  Закритий ключ: (D, N).

Шифрування:     Ci = Mi^E mod N
Розшифрування:  Mi = Ci^D mod N
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass, asdict

# Малі прості числа для швидкого відсіювання кандидатів перед тестом Міллера–Рабіна
SMALL_PRIMES = [
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71,
    73, 79, 83, 89, 97, 101, 103, 107, 109, 113, 127, 131, 137, 139, 149, 151,
    157, 163, 167, 173, 179, 181, 191, 193, 197, 199, 211, 223, 227, 229, 233,
    239, 241, 251, 257, 263, 269, 271, 277, 281, 283, 293, 307, 311, 313, 317,
]

# Прості числа Ферма, рекомендовані в методичці як відкрита експонента
FERMAT_PRIMES = [65537, 257, 17, 5, 3]


# ─────────────────────────── Базова модульна арифметика ───────────────────────────

def modular_power(base: int, exponent: int, modulus: int) -> int:
    """Швидке піднесення до степеня за модулем методом «квадрат і множення»
    (двійкове розкладання показника). Обчислює base^exponent mod modulus."""
    if modulus == 1:
        return 0
    result = 1
    base %= modulus
    while exponent > 0:
        if exponent & 1:                 # поточний біт показника = 1 → множимо
            result = (result * base) % modulus
        base = (base * base) % modulus   # підносимо основу до квадрата
        exponent >>= 1                   # переходимо до наступного біта
    return result


def modular_power_with_trace(base: int, exponent: int, modulus: int) -> tuple[int, list[dict]]:
    """Те саме, що modular_power, але записує кожен крок алгоритму «квадрат і множення»
    (для демонстрації). Біти показника переглядаються від молодшого до старшого."""
    steps = []
    result = 1
    base %= modulus
    bit_index = 0
    while exponent > 0:
        bit = exponent & 1
        if bit:
            result = (result * base) % modulus
        steps.append({"bit_index": bit_index, "bit": bit, "result": result, "base": base})
        base = (base * base) % modulus
        exponent >>= 1
        bit_index += 1
    return result % modulus if modulus != 1 else 0, steps


def greatest_common_divisor(a: int, b: int) -> int:
    """НСД двох чисел за алгоритмом Евкліда."""
    while b:
        a, b = b, a % b
    return abs(a)


def extended_euclid(a: int, b: int) -> tuple[int, int, int]:
    """Розширений алгоритм Евкліда (ітеративний).
    Повертає (g, x, y), де g = НСД(a, b) і a*x + b*y = g."""
    old_r, r = a, b
    old_x, x = 1, 0
    old_y, y = 0, 1
    while r != 0:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_x, x = x, old_x - q * x
        old_y, y = y, old_y - q * y
    return old_r, old_x, old_y


def modular_inverse(e: int, phi: int) -> int:
    """Знаходить D таке, що D*E ≡ 1 (mod φ). Кидає ValueError, якщо оберненого не існує."""
    g, x, _ = extended_euclid(e, phi)
    if g != 1:
        raise ValueError(f"E={e} не взаємно просте з φ(N) — оберненого не існує")
    return x % phi


# ─────────────────────────── Генерація простих чисел ───────────────────────────

def miller_rabin_test(n: int, rounds: int = 40) -> bool:
    """Імовірнісний тест простоти Міллера–Рабіна.
    Імовірність помилки ≤ 4^(-rounds)."""
    if n < 2:
        return False
    for p in SMALL_PRIMES:
        if n == p:
            return True
        if n % p == 0:
            return False

    # Представляємо n - 1 = 2^s * d, де d непарне
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1

    for _ in range(rounds):
        a = secrets.randbelow(n - 3) + 2          # випадкова основа 2 ≤ a ≤ n-2
        x = modular_power(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = modular_power(x, 2, n)
            if x == n - 1:
                break
        else:
            return False                           # знайдено «свідка» складеності
    return True


def generate_random_prime(bits: int) -> int:
    """Генерує випадкове просте число рівно заданої бітової довжини."""
    if bits < 8:
        raise ValueError("Розмір простого числа має бути не менше 8 біт")
    while True:
        candidate = secrets.randbits(bits)
        candidate |= (1 << (bits - 1)) | (1 << (bits - 2))  # старші 2 біти = 1 → N матиме рівно 2*bits біт
        candidate |= 1                                       # непарне
        if miller_rabin_test(candidate):
            return candidate


# ─────────────────────────── Ключі RSA ───────────────────────────

@dataclass
class PublicKey:
    e: int
    n: int

    def to_dict(self) -> dict:
        return {"e": str(self.e), "n": str(self.n), "bits": self.n.bit_length()}

    @staticmethod
    def from_dict(d: dict) -> "PublicKey":
        return PublicKey(e=int(d["e"]), n=int(d["n"]))


@dataclass
class PrivateKey:
    d: int
    n: int


@dataclass
class KeyGenerationTrace:
    """Повний протокол генерації ключів — для демонстрації етапів у інтерфейсі."""
    p: int
    q: int
    n: int
    phi: int
    e: int
    d: int
    k: int               # D*E = 1 + k*φ(N)
    check: int           # (D*E) mod φ(N) — має дорівнювати 1
    prime_bits: int

    def to_dict(self) -> dict:
        return {key: str(val) if isinstance(val, int) and key != "prime_bits" else val
                for key, val in asdict(self).items()}


def compute_euler_totient(p: int, q: int) -> int:
    """φ(N) = (P - 1)(Q - 1) для N = P*Q, де P, Q — прості."""
    return (p - 1) * (q - 1)


def choose_public_exponent(phi: int) -> int:
    """Обирає відкриту експоненту E серед простих чисел Ферма (65537, 257, 17 …),
    взаємно просту з φ(N)."""
    for e in FERMAT_PRIMES:
        if 1 < e < phi and greatest_common_divisor(e, phi) == 1:
            return e
    # запасний варіант: найменше непарне число, взаємно просте з φ
    e = 3
    while greatest_common_divisor(e, phi) != 1:
        e += 2
    return e


def build_rsa_keypair_from_primes(p: int, q: int, e: int | None = None
                                  ) -> tuple[PublicKey, PrivateKey, KeyGenerationTrace]:
    """Будує пару ключів із заданих простих P і Q (кроки 2–5 методички).
    E можна задати вручну; інакше обирається просте число Ферма. Кидає ValueError з поясненням."""
    if p < 2 or q < 2:
        raise ValueError("P і Q мають бути додатними цілими числами, більшими за 1")
    if p.bit_length() > 4096 or q.bit_length() > 4096:
        raise ValueError("P і Q не можуть бути довшими за 4096 біт")
    if not miller_rabin_test(p):
        raise ValueError(f"P = {p} не є простим числом")
    if not miller_rabin_test(q):
        raise ValueError(f"Q = {q} не є простим числом")
    if p == q:
        raise ValueError("P і Q мають бути різними")

    n = p * q                                            # крок 2
    if n < 256:
        raise ValueError(f"N = P·Q = {n} замале: потрібно N ≥ 256")
    phi = compute_euler_totient(p, q)                    # крок 3

    if e is None:                                        # крок 4
        e = choose_public_exponent(phi)
    elif not 1 < e < phi:
        raise ValueError(f"E має задовольняти умову 1 < E < φ(N) = {phi}")
    elif greatest_common_divisor(e, phi) != 1:
        raise ValueError(f"E = {e} не взаємно просте з φ(N) = {phi}: НСД = {greatest_common_divisor(e, phi)}")

    d = modular_inverse(e, phi)                          # крок 5
    k = (d * e - 1) // phi
    trace = KeyGenerationTrace(p=p, q=q, n=n, phi=phi, e=e, d=d, k=k,
                               check=(d * e) % phi, prime_bits=max(p.bit_length(), q.bit_length()))
    return PublicKey(e, n), PrivateKey(d, n), trace


def generate_rsa_keypair(prime_bits: int = 512) -> tuple[PublicKey, PrivateKey, KeyGenerationTrace]:
    """Генерує пару ключів RSA за п. 2.3 методички з випадкових простих P і Q."""
    while True:
        p = generate_random_prime(prime_bits)            # крок 1
        q = generate_random_prime(prime_bits)
        if p == q:
            continue
        try:
            return build_rsa_keypair_from_primes(p, q)
        except ValueError:                               # E не взаємно просте з φ — пробуємо інші P, Q
            continue


# ─────────────────────────── Перетворення тексту ↔ блоки чисел ───────────────────────────

def block_size_bytes(n: int) -> int:
    """Максимальна довжина блоку в байтах, щоб число блоку гарантовано було < N."""
    size = (n.bit_length() - 1) // 8
    if size < 1:
        raise ValueError("Модуль N замалий для шифрування")
    return size


def split_text_into_blocks(text: str, n: int) -> tuple[list[int], int]:
    """Перетворює текст (UTF-8) у послідовність чисел Mi < N.
    Повертає (список блоків, загальна довжина в байтах)."""
    data = text.encode("utf-8")
    size = block_size_bytes(n)
    blocks = [int.from_bytes(data[i:i + size], "big") for i in range(0, len(data), size)]
    return blocks, len(data)


def join_blocks_into_text(blocks: list[int], n: int, total_length: int) -> str:
    """Зворотне перетворення: числа Mi → байти → текст UTF-8."""
    size = block_size_bytes(n)
    raw = bytearray()
    remaining = total_length
    for block in blocks:
        chunk = min(size, remaining)
        raw += block.to_bytes(chunk, "big")
        remaining -= chunk
    return raw.decode("utf-8")


# ─────────────────────────── Шифрування / розшифрування ───────────────────────────

def encrypt_block(m: int, public_key: PublicKey) -> int:
    """Ci = Mi^E mod N"""
    if not 0 <= m < public_key.n:
        raise ValueError("Блок повідомлення має бути в межах 0 ≤ M < N")
    return modular_power(m, public_key.e, public_key.n)


def decrypt_block(c: int, private_key: PrivateKey) -> int:
    """Mi = Ci^D mod N"""
    return modular_power(c, private_key.d, private_key.n)


def encrypt_message(text: str, public_key: PublicKey) -> dict:
    """Шифрує текст відкритим ключем отримувача. Повертає блоки M та C для демонстрації."""
    plain_blocks, total_length = split_text_into_blocks(text, public_key.n)
    cipher_blocks = [encrypt_block(m, public_key) for m in plain_blocks]
    return {
        "plain_blocks": plain_blocks,
        "cipher_blocks": cipher_blocks,
        "length": total_length,
        "block_size": block_size_bytes(public_key.n),
    }


def decrypt_message(cipher_blocks: list[int], total_length: int, private_key: PrivateKey) -> dict:
    """Розшифровує блоки закритим ключем. Повертає відновлені блоки M і текст."""
    plain_blocks = [decrypt_block(c, private_key) for c in cipher_blocks]
    text = join_blocks_into_text(plain_blocks, private_key.n, total_length)
    return {"plain_blocks": plain_blocks, "text": text}


def blocks_to_byte_chunks(blocks: list[int], n: int, total_length: int) -> list[bytes]:
    """Кожне число Mi → його байти (останній блок може бути коротшим).
    Кидає OverflowError, якщо число не вміщується в блок — ознака розшифрування чужим ключем."""
    size = block_size_bytes(n)
    chunks, remaining = [], total_length
    for block in blocks:
        chunk = min(size, remaining)
        chunks.append(block.to_bytes(chunk, "big"))
        remaining -= chunk
    return chunks


def decrypt_message_detailed(cipher_blocks: list[int], total_length: int,
                             private_key: PrivateKey) -> dict:
    """Розшифрування з повним протоколом для демонстрації:
    Ci → Mi = Ci^D mod N → байти → текст UTF-8, плюс кроки піднесення до степеня для 1-го блоку."""
    plain_blocks = [decrypt_block(c, private_key) for c in cipher_blocks]
    _, power_steps = modular_power_with_trace(cipher_blocks[0], private_key.d, private_key.n)

    result = {"plain_blocks": plain_blocks, "power_steps": power_steps,
              "byte_chunks": None, "text": None, "error": None}
    try:
        chunks = blocks_to_byte_chunks(plain_blocks, private_key.n, total_length)
        result["byte_chunks"] = chunks
        result["text"] = b"".join(chunks).decode("utf-8")
    except OverflowError:
        result["error"] = "Отримані числа Mi не вміщуються в блоки — шифротекст створено іншим ключем"
    except UnicodeDecodeError:
        result["error"] = "Байти не утворюють коректний текст UTF-8 — шифротекст створено іншим ключем"
    return result
