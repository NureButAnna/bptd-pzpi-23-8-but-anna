// Демонстрація: кілька учасників чату на одному екрані.

import { createElement } from '../utils/dom.js';

const PARTICIPANT_NAMES = ['Анна', 'Богдан', 'Віра', 'Григорій', 'Дарина', 'Євген'];
const INITIAL_PARTICIPANTS = 3;
const MAX_PARTICIPANTS = PARTICIPANT_NAMES.length;

const elements = {
  grid: document.getElementById('participants-grid'),
  addButton: document.getElementById('add-participant'),
  removeButton: document.getElementById('remove-participant'),
  counter: document.getElementById('participants-counter'),
};

function createParticipantFrame(name) {
  return createElement('div', { className: 'demo-frame' }, [
    createElement('iframe', {
      className: 'demo-frame__iframe',
      attributes: { src: `index.html?name=${encodeURIComponent(name)}`, title: `Чат учасника ${name}` },
    }),
  ]);
}

function participantCount() {
  return elements.grid.children.length;
}

function updateControls() {
  const count = participantCount();
  elements.counter.textContent = `${count} учасників, ${(count * (count - 1)) / 2} парних ключів`;
  elements.addButton.disabled = count >= MAX_PARTICIPANTS;
  elements.removeButton.disabled = count <= 2;
  elements.grid.dataset.count = String(count);
}

function addParticipant() {
  const count = participantCount();
  if (count >= MAX_PARTICIPANTS) return;
  elements.grid.append(createParticipantFrame(PARTICIPANT_NAMES[count]));
  updateControls();
}

function removeParticipant() {
  if (participantCount() <= 2) return;
  elements.grid.lastElementChild.remove();
  updateControls();
}

elements.addButton.addEventListener('click', addParticipant);
elements.removeButton.addEventListener('click', removeParticipant);

for (let index = 0; index < INITIAL_PARTICIPANTS; index += 1) {
  addParticipant();
}
