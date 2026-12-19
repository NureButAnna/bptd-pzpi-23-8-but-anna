from __future__ import annotations

import random
from hash_function import HashFunction, SUPPORTED_BITS


def _hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def avalanche(bits: int, trials: int = 2000, msg_len: int = 64, seed: int = 2025) -> dict:
    rnd = random.Random(seed)
    total_changed_bits = 0
    changed_digests = 0
    per_position: dict[str, list[float]] = {"first": [], "middle": [], "last": []}
    hist = [0] * (bits + 1)

    for t in range(trials):
        msg = bytearray(rnd.getrandbits(8) for _ in range(msg_len))
        pos_kind = ("first", "middle", "last")[t % 3]
        pos = {"first": 0, "middle": msg_len // 2, "last": msg_len - 1}[pos_kind]
        if t % 4 == 3:                       # частина дослідів — довільна позиція
            pos = rnd.randrange(msg_len)
        h1 = HashFunction(bits, bytes(msg)).digest_int()
        old = msg[pos]
        new = old
        while new == old:
            new = rnd.getrandbits(8)
        msg[pos] = new
        h2 = HashFunction(bits, bytes(msg)).digest_int()

        d = _hamming(h1, h2)
        hist[d] += 1
        total_changed_bits += d
        changed_digests += d > 0
        per_position[pos_kind].append(d / bits)

    mean = total_changed_bits / (trials * bits)
    return {
        "bits": bits,
        "trials": trials,
        "mean_changed_percent": round(mean * 100, 2),
        "digest_changed_percent": round(changed_digests / trials * 100, 2),
        "ideal_digest_changed_percent": round((1 - 2 ** -bits) * 100, 2),
        "per_position_percent": {k: round(sum(v) / len(v) * 100, 2) for k, v in per_position.items() if v},
        "hamming_histogram": hist,
        "requirement_30_percent": mean >= 0.30,
    }


def single_bit_flip(bits: int, trials: int = 2000, msg_len: int = 64, seed: int = 7) -> float:
    """Найсуворіший випадок: змінюється лише один біт одного байту."""
    rnd = random.Random(seed)
    tot = 0
    for _ in range(trials):
        msg = bytearray(rnd.getrandbits(8) for _ in range(msg_len))
        h1 = HashFunction(bits, bytes(msg)).digest_int()
        msg[rnd.randrange(msg_len)] ^= 1 << rnd.randrange(8)
        tot += _hamming(h1, HashFunction(bits, bytes(msg)).digest_int())
    return round(tot / (trials * bits) * 100, 2)


EXHAUSTIVE_LIMIT = 64   # байтів: повний перебір має квадратичну складність


def single_change(data: bytes, pos: int, new_byte: int) -> dict:
    """Одна заміна байту: дайджести та 32-бітовий стан до і після."""
    if not data:
        raise ValueError("Повідомлення порожнє")
    if not 0 <= pos < len(data):
        raise ValueError(f"Номер байту має бути від 1 до {len(data)}")
    if new_byte == data[pos]:
        raise ValueError("Нове значення збігається зі старим — зміни немає")
    changed = bytearray(data)
    changed[pos] = new_byte
    result = {}
    for b in SUPPORTED_BITS:
        h1, h2 = HashFunction(b, data), HashFunction(b, bytes(changed))
        d = _hamming(h1.digest_int(), h2.digest_int())
        s = _hamming(h1.state32(), h2.state32())
        result[str(b)] = {
            "before": h1.binary(), "after": h2.binary(),
            "changed_bits": d, "changed_percent": round(d / b * 100, 1),
            "state_before": format(h1.state32(), "032b"), "state_after": format(h2.state32(), "032b"),
            "state_changed_percent": round(s / 32 * 100, 1),
        }
    return {"position": pos + 1, "old_byte": data[pos], "new_byte": new_byte,
            "changed_text": bytes(changed).decode("utf-8", errors="replace"), "digests": result}


def exhaustive_check(data: bytes) -> dict:
    """
    Повна перевірка вимоги на конкретному тексті: КОЖЕН байт замінюється
    на КОЖНЕ з 255 інших значень, для кожної заміни рахується частка змінених бітів.
    Проміжні стани префіксів кешуються, тому перераховується лише хвіст повідомлення.
    """
    if not data:
        raise ValueError("Повідомлення порожнє")
    if len(data) > EXHAUSTIVE_LIMIT:
        raise ValueError(f"Для повного перебору текст має бути не довшим за {EXHAUSTIVE_LIMIT} байти "
                         f"(зараз {len(data)})")
    out = {}
    for b in SUPPORTED_BITS:
        base = HashFunction(b, data).digest_int()
        prefix = [HashFunction(b)]
        for i in range(0, len(data), 4):
            prefix.append(prefix[-1].copy().update(data[i:i + 4]))

        hist = [0] * (b + 1)
        per_position = []
        for p in range(len(data)):
            blk = p // 4
            tail = bytearray(data[blk * 4:])
            changed_bits = 0
            for v in range(256):
                if v == data[p]:
                    continue
                tail[p - blk * 4] = v
                h = prefix[blk].copy().update(bytes(tail)).digest_int()
                d = _hamming(base, h)
                hist[d] += 1
                changed_bits += d
            per_position.append(round(changed_bits / (255 * b) * 100, 1))

        total = len(data) * 255
        mean = sum(i * c for i, c in enumerate(hist)) / (total * b) * 100
        ge30 = sum(c for i, c in enumerate(hist) if i / b >= 0.30)
        out[str(b)] = {
            "mean_percent": round(mean, 1),
            "share_ge30_percent": round(ge30 / total * 100, 1),
            "min_position_percent": min(per_position),
            "per_position_percent": per_position,
            "histogram": hist,
            "requirement_met": mean >= 30 and min(per_position) >= 30,
        }
    return {"length": len(data), "changes": len(data) * 255, "results": out}


if __name__ == "__main__":
    for b in SUPPORTED_BITS:
        r = avalanche(b)
        print(r)
        print("  single-bit flip:", single_bit_flip(b), "%")
