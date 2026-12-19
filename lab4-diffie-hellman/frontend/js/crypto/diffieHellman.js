// Сторона обміну ключами Діффі-Хеллмана.
// Q - просте число, A - примітивний корінь Q (загальновідомі елементи).

import { modularPower, randomBigIntInRange } from './bigIntMath.js';

export function isValidPublicKey(publicKey, prime) {
  return publicKey > 1n && publicKey < prime - 1n;
}

export class DiffieHellmanParty {
  constructor({ prime, generator }) {
    this.prime = prime;
    this.generator = generator;
    this.privateKey = null;
    this.publicKey = null;
  }

  /** X - випадкове з [2, Q-2], Y = A^X mod Q. */
  generateKeyPair() {
    this.privateKey = randomBigIntInRange(2n, this.prime - 1n);
    this.publicKey = modularPower(this.generator, this.privateKey, this.prime);
    return { privateKey: this.privateKey, publicKey: this.publicKey };
  }

  /** K = (Y_іншого)^X mod Q. */
  computeSharedSecret(peerPublicKey) {
    if (!isValidPublicKey(peerPublicKey, this.prime)) {
      throw new Error('Некоректний відкритий ключ співрозмовника');
    }
    return modularPower(peerPublicKey, this.privateKey, this.prime);
  }
}
