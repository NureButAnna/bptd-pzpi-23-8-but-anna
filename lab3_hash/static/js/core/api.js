// Запити до серверної частини (FastAPI)

async function parse(response) {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = Array.isArray(data.detail) ? data.detail.map(d => d.msg).join('; ') : data.detail;
    throw new Error(detail || `Помилка сервера (${response.status})`);
  }
  return data;
}

/** POST multipart/form-data: значення можуть бути рядками або File. */
export async function post(url, fields) {
  const form = new FormData();
  for (const [key, value] of Object.entries(fields)) form.append(key, value);
  return parse(await fetch(url, { method: 'POST', body: form }));
}

export async function get(url) {
  return parse(await fetch(url));
}

export const api = {
  hash:      file                    => post('/api/hash', { file }),
  verify:    (file, bits, expected)  => post('/api/verify', { file, bits, expected }),
  compare:   (fileA, fileB)          => post('/api/compare', { file_a: fileA, file_b: fileB }),
  collide:   (original, modified, bits) => post('/api/collide', { original, modified, bits }),
  textHash:  text                    => post('/api/text/hash', { text }),
  textChange: (text, position, replacement) => post('/api/text/change', { text, position, replacement }),
  textCheckAll: text                 => post('/api/text/check-all', { text }),
  keygen:    bits                    => post('/api/rsa/keygen', { bits }),
  sign:      (file, bits, n, d)      => post('/api/rsa/sign', { file, bits, n, d }),
  verifySig: (file, bits, n, e, signature) => post('/api/rsa/verify', { file, bits, n, e, signature }),
};
