// Спроба пасивного противника знайти X = ind_A,Q(Y).

import { clearElement, createElement, createValueRow } from '../../utils/dom.js';

export function setupDiscreteLogPanel({ select, button, resultContainer, onSolve }) {
  button.addEventListener('click', async () => {
    if (!select.value) return;
    button.disabled = true;
    clearElement(resultContainer);
    resultContainer.append(createElement('p', { className: 'muted', text: 'Обчислення...' }));
    try {
      const result = await onSolve(select.value);
      clearElement(resultContainer);
      resultContainer.append(
        createElement('p', { className: 'result result--danger', text: `Закритий ключ учасника ${result.name} знайдено` }),
        createValueRow('X', result.private_key),
        createValueRow('Перевірка A^X mod Q = Y', result.verified ? 'так' : 'ні'),
        createValueRow('Час', `${result.elapsed_ms} мс`),
      );
    } catch (error) {
      clearElement(resultContainer);
      resultContainer.append(createElement('p', { className: 'result', text: error.message }));
    } finally {
      button.disabled = false;
    }
  });
}

export function renderDiscreteLogTargets({ select, button, hint }, { participants, parameters, maxBits }) {
  const previous = select.value;
  clearElement(select);
  const candidates = participants.filter((participant) => participant.public_key);
  for (const participant of candidates) {
    select.append(
      createElement('option', { text: participant.name, attributes: { value: participant.user_id } }),
    );
  }
  if (candidates.some((participant) => participant.user_id === previous)) {
    select.value = previous;
  }

  const isFeasible = parameters.bits <= maxBits;
  button.disabled = candidates.length === 0 || !isFeasible;
  hint.textContent = isFeasible
    ? `Для ${parameters.bits}-бітного Q атака «малий крок - великий крок» займає близько 2^${parameters.bits / 2} кроків. Це швидко.`
    : `Для ${parameters.bits}-бітного Q потрібно близько 2^${parameters.bits / 2} кроків. Це практично нездійсненно, тому DH вважається безпечним. Згенеруйте 32-бітні параметри, щоб побачити атаку.`;
}
