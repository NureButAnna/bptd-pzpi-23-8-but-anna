// REST-запити сторінки «Канал зв'язку».

async function postJson(url, body) {
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || 'Помилка запиту');
  }
  return data;
}

export async function fetchConfig() {
  const response = await fetch('/api/config');
  return response.json();
}

export function regenerateParameters(bits) {
  return postJson('/api/parameters', { bits });
}

export function setMitmEnabled(enabled) {
  return postJson('/api/mitm', { enabled });
}

export function findPrivateKey(userId) {
  return postJson('/api/discrete-log', { user_id: userId });
}
