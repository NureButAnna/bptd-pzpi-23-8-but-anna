// Протокол чату поверх WebSocket.

import { SocketClient } from './socketClient.js';

export class ChatConnection extends SocketClient {
  constructor(userName) {
    super(`/ws/chat?name=${encodeURIComponent(userName)}`);
  }

  publishPublicKey(publicKey) {
    this.send({ type: 'public_key', value: publicKey.toString() });
  }

  sendEncryptedMessage(messageId, envelopes) {
    this.send({ type: 'chat_message', message_id: messageId, envelopes });
  }
}
