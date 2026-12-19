from __future__ import annotations

import argparse
import itertools

from diffie_hellman import (
    compute_shared_secret,
    derive_symmetric_key,
    generate_key_pair,
    generate_parameters,
    key_fingerprint,
    solve_discrete_log,
)
from mitm_attacker import MitmAttacker
from symmetric_cipher import decrypt_text, encrypt_text

USER_NAMES = ["B", "C", "D", "E", "F", "G"]


def print_header(title: str) -> None:
    print(f"\n{title}\n{'-' * len(title)}")


def run_key_exchange(bits: int, user_count: int) -> None:
    parameters = generate_parameters(bits)
    print_header("Загальновідомі елементи")
    print(f"Q = {parameters.prime}  ({bits} біт)")
    print(f"A = {parameters.generator}  (примітивний корінь Q)")

    names = USER_NAMES[:user_count]
    key_pairs = {name: generate_key_pair(parameters) for name in names}
    print_header("Пари ключів")
    for name, key_pair in key_pairs.items():
        print(f"{name}: X = {key_pair.private_key}")
        print(f"   Y = A^X mod Q = {key_pair.public_key}")

    print_header("Спільні ключі для кожної пари")
    all_match = True
    for first, second in itertools.combinations(names, 2):
        secret_first = compute_shared_secret(
            key_pairs[second].public_key, key_pairs[first].private_key, parameters)
        secret_second = compute_shared_secret(
            key_pairs[first].public_key, key_pairs[second].private_key, parameters)
        match = secret_first == secret_second
        all_match &= match
        print(f"{first}-{second}: K({first}) = {secret_first}")
        print(
            f"     K({second}) = {secret_second}  -> {'збігаються' if match else 'НЕ збігаються'}")
    print(
        f"\nУсі пари отримали однакові ключі: {'так' if all_match else 'ні'}")

    print_header("Шифрування повідомлення спільним ключем B-C")
    key_bc = derive_symmetric_key(
        compute_shared_secret(
            key_pairs["C"].public_key, key_pairs["B"].private_key, parameters), parameters
    )
    iv, ciphertext = encrypt_text(key_bc, "Привіт від B")
    print(f"Шифротекст: {ciphertext}")
    key_cb = derive_symmetric_key(
        compute_shared_secret(
            key_pairs["B"].public_key, key_pairs["C"].private_key, parameters), parameters
    )
    print(f"C розшифровує: {decrypt_text(key_cb, iv, ciphertext)}")

    print_header("Що бачить пасивний противник")
    print("Q, A та всі Y. Щоб знайти K, потрібно обчислити X = ind_A,Q(Y).")
    small_parameters = generate_parameters(32)
    victim = generate_key_pair(small_parameters)
    found = solve_discrete_log(victim.public_key, small_parameters)
    print(
        f"Для 32-бітного Q = {small_parameters.prime}: знайдено X = {found}, справжній X = {victim.private_key}")
    print(f"Для {bits}-бітного Q знадобиться близько 2^{bits // 2} операцій.")

    print_header("Атака man-in-the-middle на пару B-C")
    attacker = MitmAttacker()
    attacker.reset(parameters, ["B", "C"])
    fake_c = attacker.fake_public_key("C")
    fake_b = attacker.fake_public_key("B")
    key_b = derive_symmetric_key(compute_shared_secret(
        fake_c, key_pairs["B"].private_key, parameters), parameters)
    key_c = derive_symmetric_key(compute_shared_secret(
        fake_b, key_pairs["C"].private_key, parameters), parameters)
    print(f"Відбиток ключа B для C: {key_fingerprint(key_b)}")
    print(
        f"Відбиток ключа C для B: {key_fingerprint(key_c)}  -> відбитки різні, ключі спільні з противником")
    iv, ciphertext = encrypt_text(key_b, "Секрет для C")
    intercepted = attacker.intercept(
        "B", key_pairs["B"].public_key, "C", key_pairs["C"].public_key, iv, ciphertext, parameters
    )
    print(f"Противник прочитав: {intercepted.plaintext}")
    print(
        f"C отримує: {decrypt_text(key_c, intercepted.forwarded_iv, intercepted.forwarded_ciphertext)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Демонстрація обміну ключами Діффі-Хеллмана")
    parser.add_argument("--bits", type=int, default=64,
                        choices=[32, 64, 128, 256, 512])
    parser.add_argument("--users", type=int, default=3,
                        choices=range(2, len(USER_NAMES) + 1))
    arguments = parser.parse_args()
    run_key_exchange(arguments.bits, arguments.users)
