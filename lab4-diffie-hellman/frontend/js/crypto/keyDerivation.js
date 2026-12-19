// Перетворення спільного секрету K на ключ AES-256: SHA-256(K).
// Процедура збігається з derive_symmetric_key у backend/diffie_hellman.py.

import { bigIntToBytes, byteLengthOf } from './bigIntMath.js';
import { bytesToHex } from '../utils/encoding.js';

export function formatFingerprint(hex) {
  return hex.slice(0, 16).match(/.{4}/g).join(' ');
}

export async function deriveSymmetricKey(sharedSecret, prime) {
  const secretBytes = bigIntToBytes(sharedSecret, byteLengthOf(prime));
  const keyBytes = new Uint8Array(await crypto.subtle.digest('SHA-256', secretBytes));
  const fingerprintBytes = new Uint8Array(await crypto.subtle.digest('SHA-256', keyBytes));

  const cryptoKey = await crypto.subtle.importKey(
    'raw',
    keyBytes,
    { name: 'AES-GCM' },
    false,
    ['encrypt', 'decrypt'],
  );

  return {
    cryptoKey,
    keyHex: bytesToHex(keyBytes),
    fingerprint: formatFingerprint(bytesToHex(fingerprintBytes)),
  };
}
