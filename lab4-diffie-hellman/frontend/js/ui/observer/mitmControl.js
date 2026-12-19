// Перемикач атаки «людина посередині» та таблиця підмінених ключів.

import { clearElement, createElement } from '../../utils/dom.js';

export function setupMitmToggle({ checkbox, onToggle }) {
  checkbox.addEventListener('change', async () => {
    checkbox.disabled = true;
    try {
      await onToggle(checkbox.checked);
    } catch (error) {
      checkbox.checked = !checkbox.checked;
      throw error;
    } finally {
      checkbox.disabled = false;
    }
  });
}

function createUserLabel(profile) {
  return createElement('span', { className: 'user-label', style: { '--user-color': profile.color } }, [
    createElement('span', { className: 'user-dot', style: { '--user-color': profile.color } }),
    createElement('span', { text: profile.name }),
  ]);
}

export function renderMitmState({ checkbox, statusElement, channelsContainer }, { enabled, channels }) {
  checkbox.checked = enabled;
  statusElement.textContent = enabled ? 'атака активна' : 'вимкнено';
  statusElement.className = enabled ? 'tag tag--danger' : 'tag';

  clearElement(channelsContainer);
  if (!enabled) {
    channelsContainer.append(
      createElement('p', {
        className: 'muted',
        text: 'Канал пересилає справжні відкриті ключі. Противник бачить лише Q, A, Y і шифротексти.',
      }),
    );
    return;
  }
  if (channels.length === 0) {
    channelsContainer.append(
      createElement('p', { className: 'muted', text: 'Потрібно щонайменше два учасники з ключами.' }),
    );
    return;
  }

  channelsContainer.append(
    createElement('p', {
      className: 'panel__hint',
      text: 'Кожен учасник фактично ділить ключ з противником. Порівняйте відбитки з панелями учасників: у парі вони тепер різні.',
    }),
  );
  const table = createElement('table', { className: 'table' }, [
    createElement('thead', {}, [
      createElement('tr', {}, [
        createElement('th', { text: 'Учасник' }),
        createElement('th', { text: 'Вважає, що ключ спільний з' }),
        createElement('th', { text: 'Відбиток (відомий противнику)' }),
      ]),
    ]),
  ]);
  const body = createElement('tbody');
  for (const channel of channels) {
    body.append(
      createElement('tr', {}, [
        createElement('td', {}, [createUserLabel(channel.victim)]),
        createElement('td', {}, [createUserLabel(channel.impersonated)]),
        createElement('td', { className: 'mono fingerprint', text: channel.fingerprint }),
      ]),
    );
  }
  table.append(body);
  channelsContainer.append(table);
}
