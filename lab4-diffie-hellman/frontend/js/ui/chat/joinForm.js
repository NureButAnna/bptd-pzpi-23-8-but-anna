// Форма входу в чат.

export function setupJoinForm({ form, input, onJoin }) {
  input.focus();
  form.addEventListener('submit', (event) => {
    event.preventDefault();
    const name = input.value.trim();
    if (!name) {
      input.focus();
      return;
    }
    onJoin(name);
  });
}
