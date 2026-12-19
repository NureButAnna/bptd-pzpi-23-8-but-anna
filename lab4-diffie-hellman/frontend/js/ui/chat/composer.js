// Поле введення повідомлення. Enter - надіслати, Shift+Enter - новий рядок.

export function setupComposer({ form, textarea, onSend }) {
  async function submit() {
    const text = textarea.value.trim();
    if (!text) return;
    const isSent = await onSend(text);
    if (isSent) {
      textarea.value = '';
      textarea.focus();
    }
  }

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    submit();
  });

  textarea.addEventListener('keydown', (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      submit();
    }
  });
}
