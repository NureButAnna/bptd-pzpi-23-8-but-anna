// Власна пара ключів і спільні ключі з кожним співрозмовником.
// Для N учасників кожен клієнт зберігає N-1 парних ключів.

import { DiffieHellmanParty } from '../crypto/diffieHellman.js';
import { deriveSymmetricKey } from '../crypto/keyDerivation.js';

export class PeerKeyStore {
  constructor() {
    this.parameters = null;
    this.party = null;
    this.peerKeys = new Map();
  }

  /** Нові параметри Q, A -> нова пара ключів X, Y. Повертає Y. */
  resetParameters(rawParameters) {
    this.parameters = {
      prime: BigInt(rawParameters.prime),
      generator: BigInt(rawParameters.generator),
      bits: rawParameters.bits,
    };
    this.party = new DiffieHellmanParty(this.parameters);
    this.party.generateKeyPair();
    this.peerKeys.clear();
    return this.party.publicKey;
  }

  get ownKeys() {
    return { privateKey: this.party?.privateKey, publicKey: this.party?.publicKey };
  }

  /**
   * Обчислює спільний ключ, якщо відкритий ключ співрозмовника новий.
   * Повертає 'created', 'changed' або 'unchanged'.
   */
  async updatePeer({ user_id: userId, public_key: publicKeyText }) {
    const existing = this.peerKeys.get(userId);
    if (!publicKeyText) {
      this.peerKeys.delete(userId);
      return 'unchanged';
    }
    if (existing?.publicKeyText === publicKeyText) {
      return 'unchanged';
    }

    const peerPublicKey = BigInt(publicKeyText);
    const sharedSecret = this.party.computeSharedSecret(peerPublicKey);
    const derived = await deriveSymmetricKey(sharedSecret, this.parameters.prime);
    this.peerKeys.set(userId, { publicKeyText, peerPublicKey, sharedSecret, ...derived });
    return existing ? 'changed' : 'created';
  }

  keepOnlyPeers(userIds) {
    const allowed = new Set(userIds);
    for (const userId of this.peerKeys.keys()) {
      if (!allowed.has(userId)) this.peerKeys.delete(userId);
    }
  }

  getPeerKey(userId) {
    return this.peerKeys.get(userId) ?? null;
  }
}
