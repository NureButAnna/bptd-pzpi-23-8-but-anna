// Шифрування повідомлень AES-256-GCM ключем, отриманим з Діффі-Хеллмана.

import { base64ToBytes, bytesToBase64 } from '../utils/encoding.js';

const IV_LENGTH = 12;

export async function encryptMessage(cryptoKey, plaintext) {
  const iv = crypto.getRandomValues(new Uint8Array(IV_LENGTH));
  const encoded = new TextEncoder().encode(plaintext);
  const ciphertext = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, cryptoKey, encoded);
  return {
    iv: bytesToBase64(iv),
    ciphertext: bytesToBase64(new Uint8Array(ciphertext)),
  };
}

/** Кидає помилку, якщо ключ не збігається (перевірка тегу GCM). */
export async function decryptMessage(cryptoKey, { iv, ciphertext }) {
  const plaintext = await crypto.subtle.decrypt(
    { name: 'AES-GCM', iv: base64ToBytes(iv) },
    cryptoKey,
    base64ToBytes(ciphertext),
  );
  return new TextDecoder().decode(plaintext);
}
