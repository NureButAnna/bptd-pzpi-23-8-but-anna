// Обгортка над WebSocket з підпискою на типи повідомлень.

export function buildSocketUrl(path) {
  const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws';
  return `${protocol}://${window.location.host}${path}`;
}

export class SocketClient {
  constructor(path) {
    this.path = path;
    this.socket = null;
    this.handlers = new Map();
    this.statusListener = () => {};
  }

  on(type, handler) {
    this.handlers.set(type, handler);
    return this;
  }

  onStatusChange(listener) {
    this.statusListener = listener;
    return this;
  }

  connect() {
    this.statusListener('connecting');
    this.socket = new WebSocket(buildSocketUrl(this.path));
    this.socket.addEventListener('open', () => this.statusListener('online'));
    this.socket.addEventListener('close', () => this.statusListener('offline'));
    this.socket.addEventListener('message', (event) => this.dispatch(JSON.parse(event.data)));
  }

  dispatch(message) {
    const handler = this.handlers.get(message.type);
    if (handler) handler(message);
  }

  send(payload) {
    if (this.socket?.readyState === WebSocket.OPEN) {
      this.socket.send(JSON.stringify(payload));
    }
  }
}
