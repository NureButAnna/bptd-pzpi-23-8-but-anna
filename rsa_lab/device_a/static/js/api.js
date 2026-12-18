/* api.js — функції обміну даними з сервером пристрою.
 *
 * Вимога завдання:
 *   (а) requestKeyGeneration(bits) — формує ключі на сервері пристрою;
 *   (б) sendEncryptedMessage(text) — відправляє дані та отримує відповідь.
 */

async function apiRequest(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || `Помилка ${response.status}`);
  return data;
}

/** (а) Формування ключів RSA на сервері цього пристрою.
 *  options: { mode: "random", primeBits } або { mode: "manual", p, q, e } */
export function requestKeyGeneration(options) {
  const body = options.mode === "manual"
    ? { mode: "manual", p: options.p, q: options.q, e: options.e || null }
    : { mode: "random", prime_bits: Number(options.primeBits) };
  return apiRequest("/api/keys/generate", { method: "POST", body: JSON.stringify(body) });
}

/** Передача СВОГО відкритого ключа (E, N) співрозмовнику. */
export function shareMyPublicKey() {
  return apiRequest("/api/keys/share", { method: "POST" });
}

/** Розшифрування повідомлення з «Вхідних» закритим ключем цього пристрою. */
export function requestDecryption(messageId) {
  return apiRequest(`/api/inbox/${messageId}/decrypt`, { method: "POST" });
}

/** (б) Відправлення повідомлення: сервер шифрує його відкритим ключем, отриманим
 *  від співрозмовника, передає шифротекст і повертає відповідь отримувача. */
export function sendEncryptedMessage(text) {
  return apiRequest("/api/send", {
    method: "POST",
    body: JSON.stringify({ message: text }),
  });
}

export const fetchDeviceInfo = () => apiRequest("/api/info");
export const fetchInbox = () => apiRequest("/api/inbox");
export const fetchNetworkLog = () => apiRequest("/api/network-log");
export const resetDevice = () => apiRequest("/api/reset", { method: "POST" });
