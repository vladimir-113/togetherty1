# Forkies MVP — Рязань

Telegram Mini App для дружеских ужинов с незнакомцами.

## Структура проекта

```
forkies/
├── bot/
│   └── bot.py          # Telegram-бот
├── algo/
│   └── matcher.py      # Алгоритм подбора групп
├── db/
│   └── database.py     # База данных (SQLite)
├── webapp/
│   └── index.html      # Telegram Mini App (фронтенд)
├── requirements.txt
└── README.md
```

---

## Быстрый старт

### 1. Получи токен бота

1. Напиши [@BotFather](https://t.me/BotFather) → `/newbot`
2. Сохрани токен

### 2. Задеплой webapp

Вариант A — **Telegram CloudFlare Pages** (бесплатно, быстро):
```bash
# Зарегистрируйся на pages.cloudflare.com
# Загрузи папку webapp/
# Получишь URL вида: https://forkies.pages.dev
```

Вариант B — **GitHub Pages** (бесплатно):
```bash
cd webapp
git init && git add . && git commit -m "init"
git branch -gh-pages
# В настройках репозитория включи GitHub Pages
```

### 3. Настрой Mini App в BotFather

```
/mybots → выбери бота → Bot Settings → Menu Button
URL: https://твой-домен.com/index.html
```

### 4. Запусти бота

```bash
pip install -r requirements.txt

# Создай .env файл:
BOT_TOKEN=твой_токен_от_BotFather
WEBAPP_URL=https://твой-домен.com/index.html
ADMIN_ID=твой_telegram_id  # узнай у @userinfobot

python bot/bot.py
```

Вариант деплоя бота — **Railway.app** (бесплатный тариф):
1. Подключи GitHub репозиторий
2. Добавь env переменные
3. Команда запуска: `python bot/bot.py`

---

## Как работает алгоритм

Файл `algo/matcher.py` — жадный алгоритм подбора:

| Параметр | Вес |
|---|---|
| Общие интересы (Jaccard) | 60% |
| Баланс темпераментов | 25% |
| Близость возраста | 15% |

Формирует группы по 6 человек. Запускается вручную из админ-панели (`/admin` в боте).

---

## Сценарий использования

1. Пользователь пишет боту `/start`
2. Нажимает кнопку → открывается Mini App
3. Заполняет анкету (4 шага) → оплачивает 500₽
4. Бот получает данные и сохраняет в БД
5. В понедельник-вторник ты запускаешь `/admin` → "Подбор групп"
6. Бот автоматически рассылает уведомление за 24 часа с адресом
7. Бот рассылает напоминание за 2 часа

---

## Что добавить в v2

- [ ] Реальная оплата через ЮКасса
- [ ] Автоматические уведомления (scheduler)
- [ ] Личный кабинет с историей ужинов
- [ ] Отзывы после ужина
- [ ] PostgreSQL вместо SQLite
- [ ] Веб-панель администратора
