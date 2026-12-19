// Журнал усього, що проходить через канал зв'язку.

import { clearElement, createElement, createValueRow } from '../../utils/dom.js';
import { formatTime } from '../../utils/format.js';

const KIND_LABELS = {
  parameters: 'параметри',
  join: 'підключення',
  leave: 'відключення',
  public_key: 'відкритий ключ',
  ciphertext: 'шифротекст',
  intercepted: 'перехоплено',
  attack: 'атака',
  error: 'помилка',
};

const DANGER_KINDS = new Set(['intercepted', 'attack', 'error']);

export class ChannelLog {
  constructor(container, counterElement) {
    this.container = container;
    this.counterElement = counterElement;
    this.count = 0;
  }

  replaceAll(events) {
    clearElement(this.container);
    this.count = 0;
    for (const event of events) this.add(event);
  }

  add(event) {
    const kindClass = DANGER_KINDS.has(event.kind) ? 'tag tag--danger' : 'tag';
    const entry = createElement('article', {
      className: `log-entry log-entry--${event.kind}`,
      style: event.color ? { '--user-color': event.color } : undefined,
    }, [
      createElement('header', { className: 'log-entry__header' }, [
        createElement('time', { className: 'log-entry__time mono', text: formatTime(event.time) }),
        createElement('span', { className: kindClass, text: KIND_LABELS[event.kind] ?? event.kind }),
        createElement('span', { className: 'log-entry__title', text: event.title }),
      ]),
    ]);

    const detailEntries = Object.entries(event.details ?? {});
    if (detailEntries.length > 0) {
      entry.append(
        createElement('div', { className: 'log-entry__details' },
          detailEntries.map(([label, value]) => createValueRow(label, value))),
      );
    }

    this.container.prepend(entry);
    this.count += 1;
    this.counterElement.textContent = String(this.count);
  }
}
