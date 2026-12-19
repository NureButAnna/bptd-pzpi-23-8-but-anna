// Список учасників і спільні ключі з кожним із них.

import { clearElement, createElement, createValueRow } from '../../utils/dom.js';

const expandedPeerIds = new Set();

function createUserDot(color) {
  return createElement('span', { className: 'user-dot', style: { '--user-color': color } });
}

function createSelfItem(self) {
  return createElement('div', { className: 'peer peer--self' }, [
    createElement('div', { className: 'peer__summary' }, [
      createUserDot(self.color),
      createElement('span', { className: 'peer__name', text: self.name }),
      createElement('span', { className: 'tag', text: 'ви' }),
    ]),
  ]);
}

function createPeerItem(peer, peerKey) {
  const details = createElement('details', {
    className: 'peer',
    style: { '--user-color': peer.color },
  });
  details.open = expandedPeerIds.has(peer.user_id);
  details.addEventListener('toggle', () => {
    if (details.open) expandedPeerIds.add(peer.user_id);
    else expandedPeerIds.delete(peer.user_id);
  });

  const statusTag = peerKey
    ? createElement('span', { className: 'tag tag--accent', text: 'ключ узгоджено' })
    : createElement('span', { className: 'tag', text: 'очікування Y' });

  details.append(
    createElement('summary', { className: 'peer__summary' }, [
      createUserDot(peer.color),
      createElement('span', { className: 'peer__name', text: peer.name }),
      statusTag,
    ]),
  );

  if (peerKey) {
    details.append(
      createElement('div', { className: 'peer__fingerprint' }, [
        createElement('span', { className: 'value-row__label', text: 'Відбиток ключа' }),
        createElement('span', { className: 'mono fingerprint', text: peerKey.fingerprint }),
      ]),
      createElement('div', { className: 'peer__details' }, [
        createValueRow(`Y учасника ${peer.name}`, peerKey.publicKeyText),
        createValueRow('K = Y^X mod Q, спільний секрет', peerKey.sharedSecret.toString()),
        createValueRow('Ключ AES-256 = SHA-256(K)', peerKey.keyHex),
      ]),
    );
  }
  return details;
}

export function renderParticipantsPanel(container, { self, peers, keyStore }) {
  clearElement(container);
  container.append(
    createElement('h2', { className: 'panel__title', text: `Учасники (${peers.length + 1})` }),
    createElement('p', {
      className: 'panel__hint',
      text: 'Відбиток ключа з учасником має збігатися з відбитком у нього. Різні відбитки означають підміну ключів.',
    }),
  );

  const list = createElement('div', { className: 'peer-list' }, [createSelfItem(self)]);
  for (const peer of peers) {
    list.append(createPeerItem(peer, keyStore.getPeerKey(peer.user_id)));
  }
  if (peers.length === 0) {
    list.append(createElement('p', { className: 'muted', text: 'Інших учасників поки немає' }));
  }
  container.append(list);
}
