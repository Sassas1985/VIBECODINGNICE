# VibeMaster AI ⚡

Telegram-бот — личный ассистент вайб-кодера. Превращает идеи в ТЗ, генерирует визуал, учит работать с Claude Code и помогает задеплоить продукт.

## Возможности

| Режим | Описание |
|-------|----------|
| 📋 Создать ТЗ | Пошаговый опрос → готовое Markdown-ТЗ для Claude Code |
| 🎨 Визуал | Улучшение промпта + генерация изображений через OpenRouter |
| 🚀 Деплой | Анализ проекта → рекомендация платформы + пошаговый гайд |
| 🤖 Claude Code | База знаний: команды, лимиты, советы, MCP |

## Быстрый старт

```bash
# 1. Клонируй репозиторий
git clone https://github.com/your-username/vibemaster-ai
cd vibemaster-ai

# 2. Создай виртуальное окружение
python -m venv venv
source venv/bin/activate      # Linux/macOS
venv\Scripts\activate         # Windows

# 3. Установи зависимости
pip install -r requirements.txt

# 4. Настрой переменные окружения
cp .env.example .env
# Заполни .env своими ключами

# 5. Запусти
python bot.py
```

## Переменные окружения

| Переменная | Описание |
|------------|----------|
| `TELEGRAM_BOT_TOKEN` | Токен бота от [@BotFather](https://t.me/BotFather) |
| `OPENROUTER_API_KEY_TEXT` | API-ключ OpenRouter для текстовых моделей |
| `OPENROUTER_API_KEY_IMAGE` | API-ключ OpenRouter для генерации изображений |
| `DEFAULT_TEXT_MODEL` | Модель для текста (по умолчанию: `anthropic/claude-3.5-sonnet`) |
| `DEFAULT_IMAGE_MODEL` | Модель для изображений (по умолчанию: `black-forest-labs/flux-pro`) |
| `LOG_LEVEL` | Уровень логирования (INFO/DEBUG) |
| `MAX_CONCURRENT_TASKS` | Макс. параллельных задач генерации (по умолчанию: 5) |

## Деплой на Railway

1. Зайди на [railway.app](https://railway.app) и создай новый проект
2. Подключи GitHub репозиторий
3. Добавь переменные окружения в настройках проекта
4. Railway автоматически подберёт Dockerfile и запустит бота

Или через CLI:
```bash
npm install -g @railway/cli
railway login
railway init
railway up
```

## Docker

```bash
# Запуск
docker-compose up -d

# Просмотр логов
docker-compose logs -f

# Остановка
docker-compose down
```

## Разработка

```bash
# Запуск тестов
pytest tests/ -v

# Линтер
ruff check .

# Форматирование
ruff format .

# Перезагрузка базы знаний без рестарта
# Отправь боту команду: /reload_kb
```

## Структура проекта

```
├── bot.py              # Точка входа
├── config.py           # Конфигурация через pydantic-settings
├── handlers/           # Обработчики команд и сообщений
├── fsm/                # Состояния конечных автоматов
├── services/           # Бизнес-логика (OpenRouter, DB, KB)
├── models/             # Pydantic-модели
├── middleware/         # Логирование и rate limiting
├── utils/              # Клавиатуры, форматтеры, утилиты
├── prompts/            # Шаблоны промптов для LLM
├── data/               # claude_knowledge.json + БД
└── tests/              # Тесты
```

## Технологии

- **Python 3.12+** + **aiogram 3.x** — Telegram-бот
- **OpenRouter API** — все LLM-вызовы (текст + изображения)
- **SQLite** — хранение ТЗ и логов
- **pydantic-settings** — конфигурация
- **aiohttp** — HTTP-клиент
- **Railway** — деплой (free tier)
