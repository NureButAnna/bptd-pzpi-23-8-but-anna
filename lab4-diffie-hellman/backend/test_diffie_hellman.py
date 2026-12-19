import itertools

import pytest
from cryptography.exceptions import InvalidTag

from diffie_hellman import (
    DHParameters,
    compute_shared_secret,
    derive_symmetric_key,
    find_primitive_root,
    generate_key_pair,
    generate_parameters,
    is_primitive_root,
    is_probable_prime,
    solve_discrete_log,
)
from mitm_attacker import MitmAttacker
from symmetric_cipher import decrypt_text, encrypt_text


def test_primality_test():
    assert is_probable_prime(2_147_483_647)
    assert not is_probable_prime(2_147_483_649)
    assert not is_probable_prime(561)  # число Кармайкла


def test_primitive_root_of_small_prime_generates_whole_group():
    prime, subgroup_order = 23, 11
    generator = find_primitive_root(prime, subgroup_order)
    powers = {pow(generator, exponent, prime) for exponent in range(1, prime)}
    assert powers == set(range(1, prime))


def test_non_primitive_root_rejected():
    assert not is_primitive_root(4, 23, 11)  # 4 = 2^2 - квадратичний лишок


@pytest.mark.parametrize("bits", [32, 64, 256])
def test_parameters_are_valid(bits):
    parameters = generate_parameters(bits)
    assert parameters.prime.bit_length() == bits
    assert is_probable_prime(parameters.prime)
    assert parameters.prime == 2 * parameters.subgroup_order + 1
    assert is_primitive_root(parameters.generator, parameters.prime, parameters.subgroup_order)


def test_all_pairs_of_four_users_agree_on_key():
    parameters = generate_parameters(128)
    users = [generate_key_pair(parameters) for _ in range(4)]
    for first, second in itertools.combinations(users, 2):
        assert compute_shared_secret(second.public_key, first.private_key, parameters) == \
               compute_shared_secret(first.public_key, second.private_key, parameters)


def test_invalid_public_key_rejected():
    parameters = generate_parameters(64)
    key_pair = generate_key_pair(parameters)
    for bad_key in (0, 1, parameters.prime - 1, parameters.prime):
        with pytest.raises(ValueError):
            compute_shared_secret(bad_key, key_pair.private_key, parameters)


def test_discrete_log_breaks_small_prime():
    parameters = generate_parameters(32)
    key_pair = generate_key_pair(parameters)
    assert solve_discrete_log(key_pair.public_key, parameters) == key_pair.private_key


def test_encryption_with_derived_key():
    parameters = generate_parameters(64)
    first, second = generate_key_pair(parameters), generate_key_pair(parameters)
    key = derive_symmetric_key(compute_shared_secret(second.public_key, first.private_key, parameters), parameters)
    wrong_key = derive_symmetric_key(12345, parameters)
    iv, ciphertext = encrypt_text(key, "Тест")
    assert decrypt_text(key, iv, ciphertext) == "Тест"
    with pytest.raises(InvalidTag):
        decrypt_text(wrong_key, iv, ciphertext)


def test_mitm_attacker_reads_and_forwards():
    parameters = generate_parameters(64)
    alice, bob = generate_key_pair(parameters), generate_key_pair(parameters)
    attacker = MitmAttacker()
    attacker.reset(parameters, ["alice", "bob"])

    alice_key = derive_symmetric_key(
        compute_shared_secret(attacker.fake_public_key("bob"), alice.private_key, parameters), parameters)
    bob_key = derive_symmetric_key(
        compute_shared_secret(attacker.fake_public_key("alice"), bob.private_key, parameters), parameters)
    assert alice_key != bob_key

    iv, ciphertext = encrypt_text(alice_key, "секрет")
    result = attacker.intercept("alice", alice.public_key, "bob", bob.public_key, iv, ciphertext, parameters)
    assert result.plaintext == "секрет"
    assert decrypt_text(bob_key, result.forwarded_iv, result.forwarded_ciphertext) == "секрет"
