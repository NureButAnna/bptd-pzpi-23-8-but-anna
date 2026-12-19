// Мінімальний помічник для побудови DOM. Текст завжди через textContent,
// тож повідомлення користувачів не можуть вставити HTML.

export function createElement(tag, options = {}, children = []) {
  const element = document.createElement(tag);
  const { className, text, attributes, style, onClick } = options;
  if (className) element.className = className;
  if (text !== undefined && text !== null) element.textContent = text;
  if (attributes) {
    for (const [name, value] of Object.entries(attributes)) {
      element.setAttribute(name, value);
    }
  }
  if (style) {
    for (const [name, value] of Object.entries(style)) {
      element.style.setProperty(name, value);
    }
  }
  if (onClick) element.addEventListener('click', onClick);
  for (const child of children) {
    if (child) element.append(child);
  }
  return element;
}

export function clearElement(element) {
  element.replaceChildren();
}

/** Рядок «назва - значення» з моноширинним значенням. */
export function createValueRow(label, value, { muted = false } = {}) {
  return createElement('div', { className: 'value-row' }, [
    createElement('span', { className: 'value-row__label', text: label }),
    createElement('span', {
      className: `value-row__value mono${muted ? ' value-row__value--muted' : ''}`,
      text: value,
    }),
  ]);
}
