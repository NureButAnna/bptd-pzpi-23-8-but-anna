export function formatTime(isoString) {
  const date = isoString ? new Date(isoString) : new Date();
  return date.toLocaleTimeString('uk-UA', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

export function shortenNumber(text, head = 8, tail = 6) {
  if (!text || text.length <= head + tail + 3) return text;
  return `${text.slice(0, head)}...${text.slice(-tail)}`;
}

export function maskSecret(text) {
  return '\u2022'.repeat(Math.min(text.length, 24));
}
