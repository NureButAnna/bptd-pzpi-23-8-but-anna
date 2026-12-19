// Відкриті ключі, які проходять через канал.

import { clearElement, createElement } from '../../utils/dom.js';
import { shortenNumber } from '../../utils/format.js';

export function renderParticipantsTable(container, { participants, mitmEnabled }) {
  clearElement(container);
  if (participants.length === 0) {
    container.append(createElement('p', { className: 'muted', text: 'Учасників немає. Відкрийте сторінку демонстрації.' }));
    return;
  }

  const headerCells = [
    createElement('th', { text: 'Учасник' }),
    createElement('th', { text: 'Справжній Y (перехоплено)' }),
  ];
  if (mitmEnabled) {
    headerCells.push(createElement('th', { text: 'Підмінений Y (отримують інші)' }));
  }

  const body = createElement('tbody');
  for (const participant of participants) {
    const cells = [
      createElement('td', {}, [
        createElement('span', { className: 'user-label', style: { '--user-color': participant.color } }, [
          createElement('span', { className: 'user-dot', style: { '--user-color': participant.color } }),
          createElement('span', { text: participant.name }),
        ]),
      ]),
      createElement('td', {
        className: 'mono',
        text: participant.public_key ? shortenNumber(participant.public_key, 14, 10) : 'ще не надіслано',
        attributes: { title: participant.public_key ?? '' },
      }),
    ];
    if (mitmEnabled) {
      cells.push(
        createElement('td', {
          className: 'mono cell--danger',
          text: participant.public_key ? shortenNumber(participant.fake_public_key, 14, 10) : '-',
          attributes: { title: participant.fake_public_key },
        }),
      );
    }
    body.append(createElement('tr', {}, cells));
  }

  container.append(
    createElement('table', { className: 'table' }, [
      createElement('thead', {}, [createElement('tr', {}, headerCells)]),
      body,
    ]),
  );
}
