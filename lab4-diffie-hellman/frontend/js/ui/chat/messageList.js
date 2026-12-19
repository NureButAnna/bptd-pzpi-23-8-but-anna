// Стрічка повідомлень.

import { createElement, createValueRow } from '../../utils/dom.js';
import { formatTime } from '../../utils/format.js';

export class MessageList {
  constructor(container) {
    this.container = container;
    this.emptyState = createElement('p', {
      className: 'messages__empty',
      text: 'Повідомлень поки немає. Кожне повідомлення шифрується окремо для кожного учасника його спільним ключем.',
    });
    this.container.append(this.emptyState);
  }

  addSystem(text) {
    this.append(createElement('div', { className: 'message-system', text }));
  }

  addIncoming({ sender, text, error, fingerprint, iv, ciphertext, sentAt }) {
    const technicalRows = [
      fingerprint && createValueRow('Ключ (відбиток)', fingerprint),
      createValueRow('IV', iv),
      createValueRow('Отриманий шифротекст', ciphertext),
    ];
    this.append(
      this.createBubble({
        direction: 'incoming',
        author: sender,
        body: error ? null : text,
        error,
        meta: error ? 'не розшифровано' : 'розшифровано',
        sentAt,
        technicalRows,
      }),
    );
  }

  addOutgoing({ sender, text, envelopes, sentAt }) {
    const recipientNames = envelopes.map((envelope) => envelope.recipientName).join(', ');
    const technicalRows = envelopes.flatMap((envelope) => [
      createValueRow(`Для ${envelope.recipientName}, ключ ${envelope.fingerprint}`, envelope.ciphertext),
    ]);
    this.append(
      this.createBubble({
        direction: 'outgoing',
        author: sender,
        body: text,
        meta: `зашифровано для: ${recipientNames}`,
        sentAt,
        technicalRows,
      }),
    );
  }

  createBubble({ direction, author, body, error, meta, sentAt, technicalRows }) {
    const bubble = createElement('article', {
      className: `message message--${direction}${error ? ' message--error' : ''}`,
      style: { '--user-color': author.color },
    });

    bubble.append(
      createElement('header', { className: 'message__header' }, [
        createElement('span', { className: 'message__author', text: author.name }),
        createElement('time', { className: 'message__time', text: formatTime(sentAt) }),
      ]),
      createElement('p', { className: 'message__body', text: body ?? error }),
      createElement('details', { className: 'message__technical' }, [
        createElement('summary', { text: meta }),
        ...technicalRows.filter(Boolean),
      ]),
    );
    return bubble;
  }

  append(node) {
    this.emptyState.remove();
    const shouldScroll =
      this.container.scrollHeight - this.container.scrollTop - this.container.clientHeight < 80;
    this.container.append(node);
    if (shouldScroll) this.container.scrollTop = this.container.scrollHeight;
  }
}
