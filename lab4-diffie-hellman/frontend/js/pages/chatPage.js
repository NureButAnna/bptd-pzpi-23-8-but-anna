// Сторінка учасника чату: обмін ключами, шифрування і розшифрування.

import { ChatConnection } from '../network/chatConnection.js';
import { PeerKeyStore } from '../state/peerKeyStore.js';
import { decryptMessage, encryptMessage } from '../crypto/messageCipher.js';
import { createRandomId } from '../utils/encoding.js';
import { setupJoinForm } from '../ui/chat/joinForm.js';
import { renderOwnKeysPanel, renderParametersPanel } from '../ui/chat/keyPanels.js';
import { renderParticipantsPanel } from '../ui/chat/participantsPanel.js';
import { MessageList } from '../ui/chat/messageList.js';
import { setupComposer } from '../ui/chat/composer.js';
import { renderConnectionStatus, renderSelfBadge, setupMobileTabs } from '../ui/chat/headerBar.js';

const elements = {
  joinView: document.getElementById('join-view'),
  joinForm: document.getElementById('join-form'),
  joinInput: document.getElementById('join-name'),
  chatView: document.getElementById('chat-view'),
  chatLayout: document.getElementById('chat-layout'),
  selfBadge: document.getElementById('self-badge'),
  connectionStatus: document.getElementById('connection-status'),
  mobileTabs: document.getElementById('mobile-tabs'),
  parametersPanel: document.getElementById('parameters-panel'),
  ownKeysPanel: document.getElementById('own-keys-panel'),
  participantsPanel: document.getElementById('participants-panel'),
  messageList: document.getElementById('message-list'),
  composerForm: document.getElementById('composer'),
  composerInput: document.getElementById('composer-input'),
};

const UNKNOWN_SENDER = { name: 'Невідомий', color: '#6b7280' };

const keyStore = new PeerKeyStore();
const state = { self: null, peers: [], connection: null };
let messageList = null;

// Події обробляються строго по черзі: обчислення ключів асинхронні,
// а порядок «нові параметри -> нові ключі учасників» важливий.
let eventQueue = Promise.resolve();
function enqueue(handler) {
  return (payload) => {
    eventQueue = eventQueue.then(() => handler(payload)).catch((error) => {
      console.error(error);
      messageList?.addSystem(`Помилка: ${error.message}`);
    });
  };
}

function findPeer(userId) {
  return state.peers.find((peer) => peer.user_id === userId) ?? null;
}

function renderKeyPanels() {
  renderParametersPanel(elements.parametersPanel, keyStore.parameters);
  renderOwnKeysPanel(elements.ownKeysPanel, keyStore.ownKeys);
}

function renderParticipants() {
  renderParticipantsPanel(elements.participantsPanel, {
    self: state.self,
    peers: state.peers,
    keyStore,
  });
}

function applyParameters(parameters) {
  const publicKey = keyStore.resetParameters(parameters);
  state.connection.publishPublicKey(publicKey);
  renderKeyPanels();
}

// --- Обробники подій сервера -------------------------------------------

function handleWelcome({ self, parameters }) {
  state.self = self;
  renderSelfBadge(elements.selfBadge, self);
  document.title = `${self.name} - ЛБ4`;
  applyParameters(parameters);
  messageList.addSystem(`Згенеровано пару ключів. Y надіслано іншим учасникам, X залишається в цьому браузері.`);
}

function handleParametersChanged({ parameters }) {
  applyParameters(parameters);
  messageList.addSystem(`Нові параметри (${parameters.bits} біт). Згенеровано нову пару ключів.`);
}

async function handleParticipants({ participants }) {
  state.peers = participants.filter((participant) => participant.user_id !== state.self.user_id);
  keyStore.keepOnlyPeers(state.peers.map((peer) => peer.user_id));

  for (const peer of state.peers) {
    const result = await keyStore.updatePeer(peer);
    if (result === 'changed') {
      messageList.addSystem(`Відкритий ключ учасника ${peer.name} змінився, спільний ключ перераховано.`);
    }
  }
  renderParticipants();
}

async function handleIncomingMessage(payload) {
  const sender = findPeer(payload.from) ?? UNKNOWN_SENDER;
  const peerKey = keyStore.getPeerKey(payload.from);
  const messageData = { sender, iv: payload.iv, ciphertext: payload.ciphertext, sentAt: payload.sent_at };

  if (!peerKey) {
    messageList.addIncoming({ ...messageData, error: 'Немає спільного ключа з відправником' });
    return;
  }
  try {
    const text = await decryptMessage(peerKey.cryptoKey, payload);
    messageList.addIncoming({ ...messageData, text, fingerprint: peerKey.fingerprint });
  } catch {
    messageList.addIncoming({
      ...messageData,
      fingerprint: peerKey.fingerprint,
      error: 'Не вдалося розшифрувати: ключ відправника не збігається з вашим',
    });
  }
}

// --- Надсилання ---------------------------------------------------------

async function sendMessage(text) {
  const recipients = state.peers.filter((peer) => keyStore.getPeerKey(peer.user_id));
  if (recipients.length === 0) {
    messageList.addSystem('Немає учасників з узгодженим ключем. Дочекайтеся, поки хтось приєднається.');
    return false;
  }

  const envelopes = [];
  for (const recipient of recipients) {
    const peerKey = keyStore.getPeerKey(recipient.user_id);
    const encrypted = await encryptMessage(peerKey.cryptoKey, text);
    envelopes.push({
      to: recipient.user_id,
      ...encrypted,
      recipientName: recipient.name,
      fingerprint: peerKey.fingerprint,
    });
  }

  state.connection.sendEncryptedMessage(
    createRandomId(),
    envelopes.map(({ to, iv, ciphertext }) => ({ to, iv, ciphertext })),
  );
  messageList.addOutgoing({ sender: state.self, text, envelopes, sentAt: new Date().toISOString() });
  return true;
}

// --- Запуск -------------------------------------------------------------

function startChat(userName) {
  elements.joinView.hidden = true;
  elements.chatView.hidden = false;
  messageList = new MessageList(elements.messageList);

  state.connection = new ChatConnection(userName)
    .onStatusChange((status) => renderConnectionStatus(elements.connectionStatus, status))
    .on('welcome', enqueue(handleWelcome))
    .on('parameters_changed', enqueue(handleParametersChanged))
    .on('participants', enqueue(handleParticipants))
    .on('chat_message', enqueue(handleIncomingMessage))
    .on('system', enqueue(({ text }) => messageList.addSystem(text)))
    .on('error', enqueue(({ text }) => messageList.addSystem(`Сервер: ${text}`)));
  state.connection.connect();

  setupComposer({ form: elements.composerForm, textarea: elements.composerInput, onSend: sendMessage });
  setupMobileTabs({ tabsContainer: elements.mobileTabs, layout: elements.chatLayout });
  elements.composerInput.focus();
}

const nameFromUrl = new URLSearchParams(window.location.search).get('name');
if (nameFromUrl) {
  startChat(nameFromUrl);
} else {
  setupJoinForm({ form: elements.joinForm, input: elements.joinInput, onJoin: startChat });
}
