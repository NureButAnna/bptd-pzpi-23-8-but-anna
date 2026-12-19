// Дрібні DOM-утиліти, спільні для всіх вкладок

export const $ = id => document.getElementById(id);

/** Екранування тексту перед вставкою в innerHTML (імена файлів тощо). */
export function esc(value) {
  return String(value).replace(/[&<>"']/g, c =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
}

export function fmtSize(bytes) {
  return bytes < 1024 ? `${bytes} Б` : `${(bytes / 1024).toFixed(1)} КБ`;
}

/** Обраний у полі файл або помилка з підказкою. */
export function pickFile(inputId) {
  const file = $(inputId).files[0];
  if (!file) throw new Error('Оберіть файл');
  return file;
}

/**
 * Прив'язує асинхронну дію до кнопки: блокує кнопку на час виконання
 * і виводить текст помилки у вказаний елемент.
 */
export function onAction(buttonId, errorId, action) {
  const button = $(buttonId);
  const error = errorId ? $(errorId) : null;
  button.addEventListener('click', async () => {
    if (error) error.textContent = '';
    button.disabled = true;
    try {
      await action();
    } catch (e) {
      if (error) error.textContent = e.message;
      else console.error(e);
    } finally {
      button.disabled = false;
    }
  });
}
