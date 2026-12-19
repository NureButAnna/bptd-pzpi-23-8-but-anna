# ЛБ4. Алгоритм обміну ключами Діффі-Хеллмана

Чат для трьох і більше користувачів. Ключі узгоджуються за алгоритмом Діффі-Хеллмана.

## Запуск

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

Сторінки:

- http://localhost:8000/demo.html — три учасники на одному екрані (можна додати до шести);
- http://localhost:8000/observer.html — канал зв'язку: що бачить противник, атака MITM, дискретний логарифм;
- http://localhost:8000/ — вхід окремого учасника (можна відкрити в кількох вкладках).

Консольна демонстрація і тести:

```bash
python console_demo.py --bits 64 --users 3
python -m pytest -q
```

## Як це працює

1. Сервер генерує загальновідомі параметри: безпечне просте `Q = 2p + 1` (тест Міллера-Рабіна) і примітивний корінь `A` (`A^2 != 1` і `A^p != 1 mod Q`).
2. Кожен браузер обирає випадковий `X` з `[2, Q-2]` і надсилає `Y = A^X mod Q`. `X` нікуди не передається.
3. Для кожного іншого учасника браузер обчислює `K = Y_іншого^X mod Q`. Для N учасників утворюється N(N-1)/2 парних ключів.
4. Ключ AES-256 = SHA-256(K). Повідомлення шифрується окремо для кожного отримувача його парним ключем.
5. Сервер лише пересилає `Y` та шифротексти, тобто виконує роль відкритого каналу.

Перевірка: відбиток ключа Анни з Богданом має дорівнювати відбитку ключа Богдана з Анною (панель «Ключі»).

## Атаки (сторінка «Канал зв'язку»)

- **Пасивна.** Противник бачить `Q, A, Y` і шифротексти. Для 32-бітного `Q` закритий `X` знаходиться за мілісекунди алгоритмом «малий крок - великий крок». Для 256 біт потрібно близько 2^128 кроків.
- **Man-in-the-middle.** Противник підмінює відкриті ключі своїми, розшифровує і повторно шифрує кожне повідомлення. Учасники отримують повідомлення як зазвичай, але відбитки ключів у парі перестають збігатися.

## Структура

```
backend/
  diffie_hellman.py      прості числа, примітивний корінь, ключі, дискретний логарифм
  symmetric_cipher.py    AES-256-GCM
  mitm_attacker.py       противник «людина посередині»
  chat_room.py           учасники, пересилання ключів і повідомлень, журнал каналу
  main.py                FastAPI: WebSocket, REST, статика
  console_demo.py        консольна демонстрація для звіту
  test_diffie_hellman.py тести
frontend/
  index.html, demo.html, observer.html
  css/                   base.css, chat.css, observer.css, demo.css
  js/crypto/             bigIntMath, diffieHellman, keyDerivation, messageCipher
  js/network/            socketClient, chatConnection, channelApi
  js/state/              peerKeyStore
  js/ui/chat/            joinForm, headerBar, keyPanels, participantsPanel, messageList, composer
  js/ui/observer/        parametersControl, participantsTable, discreteLogPanel, mitmControl, channelLog
  js/utils/              dom, encoding, format
  js/pages/              chatPage, observerPage, demoPage
```
