// Арифметика великих чисел (BigInt) для Діффі-Хеллмана.

/** Швидке піднесення до степеня за модулем (square-and-multiply). */
export function modularPower(base, exponent, modulus) {
  if (modulus === 1n) return 0n;
  let result = 1n;
  let currentBase = base % modulus;
  let remainingExponent = exponent;
  while (remainingExponent > 0n) {
    if (remainingExponent & 1n) {
      result = (result * currentBase) % modulus;
    }
    remainingExponent >>= 1n;
    currentBase = (currentBase * currentBase) % modulus;
  }
  return result;
}

export function byteLengthOf(value) {
  return Math.ceil(value.toString(2).length / 8);
}

/** Число -> масив байтів фіксованої довжини (big-endian), як int.to_bytes у Python. */
export function bigIntToBytes(value, length) {
  const hex = value.toString(16).padStart(length * 2, '0');
  const bytes = new Uint8Array(length);
  for (let index = 0; index < length; index += 1) {
    bytes[index] = parseInt(hex.slice(index * 2, index * 2 + 2), 16);
  }
  return bytes;
}

export function bytesToBigInt(bytes) {
  let result = 0n;
  for (const byte of bytes) {
    result = (result << 8n) | BigInt(byte);
  }
  return result;
}

/** Криптографічно стійке випадкове число з [min, max). */
export function randomBigIntInRange(min, max) {
  const range = max - min;
  // Додаткові 8 байтів роблять зміщення від операції mod нехтовно малим.
  const randomBytes = crypto.getRandomValues(new Uint8Array(byteLengthOf(range) + 8));
  return min + (bytesToBigInt(randomBytes) % range);
}
