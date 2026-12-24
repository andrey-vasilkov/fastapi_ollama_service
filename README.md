# WID FastAPI-Ollama — сервис ответов локальной LLM

Backend-проект на FastAPI: принимает вопрос пользователя, отправляет его в локально запущенную модель Ollama через официальный OpenAI SDK и возвращает структурированный JSON-ответ. Конфигурация читается из `.env`, весь стек запускается через Docker Compose одной командой либо на хосте.

## Возможности

- эндпоинт `POST /model_answer` с запросом `{"question": "..."}`;
- валидация запроса через Pydantic: пустой вопрос, строка из пробелов или отсутствие поля — `422` с понятным текстом, модель при этом не вызывается;
- ответ с полями `question`, `answer`, `model`, `success` (Pydantic-схемы для запроса и ответа);
- единая обработка ошибок бэкенда: недоступность Ollama, несуществующая модель, превышение таймаута — всё возвращается как `503` с `success: false`, точная причина пишется в лог;
- Swagger UI и OpenAPI-схема;
- конфигурация через `.env` и pydantic-settings (значения по умолчанию зашиты в `config_file.py`, сервис работает и без `.env`, если модель по умолчанию "qwen2.5:7b" доступна на хосте);
- автоматические тесты с мокированием OpenAI-клиента (асинхронные);
- запуск в Docker Compose без установки зависимостей на хост.

## Стек технологий

- Python 3.10+ (в Docker-образе `python:3.10-slim`)
- FastAPI
- Pydantic + pydantic-settings — валидация и конфигурация
- openai (OpenAI SDK) — обращение к Ollama через OpenAI-совместимый endpoint
- Uvicorn — ASGI-сервер
- Docker / Docker Compose
- uv — управление зависимостями и экспорт requirements.txt из `uv.lock`
- pytest — тестирование
- ruff, mypy, bandit, pip-audit — линтеры и проверка безопасности

## Структура проекта

```text
WID_fastapi_ollama/
├── main.py                 # точка входа: FastAPI-приложение, эндпоинт POST /model_answer
├── models.py               # Pydantic-схемы запроса/ответа, валидация пустого ввода
├── provider.py             # логика обращения к модели Ollama (OpenAI SDK)
├── config_file.py          # конфигурация из .env (pydantic-settings)
├── tests/                  # pytest-тесты (моки API, асинхронные)
├── requirements.txt        # prod-зависимости (экспорт из uv.lock)
├── requirements_dev.txt    # all-зависимости (экспорт из uv.lock)
├── pyproject.toml
├── uv.lock
├── Dockerfile              # production-образ (без dev-зависимостей)
├── docker-compose.yml
├── .dockerignore
├── .env.example            # шаблон .env 
└── .env                    # не коммитится; без него используются дефолты
```

## Требования

Для Docker-варианта:

- Docker и Docker Compose v2;
- запущенная Ollama с загруженной моделью;
- свободный порт из `UVICORN_PORT_DOCKER` (по умолчанию `8002`).

Для локального запуска (опционально): Python 3.10+, [uv](https://docs.astral.sh/uv/) либо pip.

## Быстрый старт (локально)

1. Установите и запустите [Ollama](https://ollama.com), затем загрузите модель из `.env`:

   ```bash
   ollama pull qwen2.5:7b
   ```

   Если модель с указанным именем отсутствует, сервис вернёт `503` (см. раздел «API»).

2. Создайте файл `.env` в корне проекта (все переменные необязательны — без файла берутся значения по умолчанию):

  ```bash
    cp .env.example .env
  ```

3. Установите зависимости и запустите сервис.

   Через uv:

   ```bash
   uv sync
   uv run uvicorn main:app --port 8000
   ```

   Через pip:

   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   uvicorn main:app --port 8000
   ```

4. Откройте Swagger UI: `http://localhost:8000/docs`.

## Запуск через Docker

1. Поднимите контейнер:

   ```bash
   docker compose up -d --build
   ```

2. Откройте Swagger UI: `http://localhost:${UVICORN_PORT_DOCKER}/docs` (по умолчанию `http://localhost:8002/docs`).

Полезные команды:

```bash
# логи приложения
docker compose logs

# перезапуск после изменения .env
docker compose up -d --force-recreate

# остановка
docker compose down
```

> **Важно:** контейнер обращается к Ollama через `http://host.docker.internal:11434/v1` (значение из Dockerfile переопределяет `localhost` из `.env` — это сделано намеренно, адрес задаётся только через compose). Для Linux используется `extra_hosts: host.docker.internal:host-gateway`, на Docker Desktop для Windows он работает из коробки. Чтобы хостовая Ollama была доступна контейнеру, она должна слушать не только loopback — установите переменную окружения `OLLAMA_HOST=0.0.0.0` на хосте и перезапустите Ollama.

## Переменные окружения

Файл `.env` не коммитится в репозиторий; значения по умолчанию хранятся в `config_file.py`.

| Переменная | Пример | По умолчанию | Назначение |
|---|---|---|---|
| `MODEL_NAME` | `qwen2.5:14b` | `qwen2.5:7b` | Имя модели в Ollama. Модель должна существовать, иначе запрос вернёт `503`. |
| `OLLAMA_API_KEY` | `ollama` | `ollama` | API-ключ для запроса к модели (для локальной Ollama может быть любым). |
| `OLLAMA_BASE_URL` | `http://localhost:11434/v1` | `http://localhost:11434/v1` | OpenAI-совместимый endpoint Ollama. |
| `REQUEST_TIMEOUT` | `60` | `60` | Таймаут запроса к модели в секундах (минимум 1). |
| `UVICORN_PORT_DOCKER` | `8002` | — | Порт на хосте для маппинга в Docker Compose (внутренний порт контейнера фиксирован — `8000`). Используется только в `docker-compose.yml`. |

## API

| Метод | Путь | Назначение | Успешный статус |
|---|---|---|---|
| `POST` | `/model_answer` | Ответ модели на вопрос пользователя | `200` |
| `GET` | `/docs` | Swagger UI | `200` |
| `GET` | `/openapi.json` | OpenAPI-схема | `200` |

### Примеры запросов

Успешный запрос:

```bash
curl -X POST http://localhost:8000/model_answer \
  -H "Content-Type: application/json" \
  -d '{"question": "Привет, Ты здесь?"}'
```

Ответ:

```json
{
  "question": "Привет, Ты здесь?",
  "answer": "Привет! Да, я здесь. Как могу помочь вам сегодня?",
  "model": "qwen2.5:14b",
  "success": true
}
```

Пустой вопрос (или строка из пробелов):

```bash
curl -X POST http://localhost:8000/model_answer \
  -H "Content-Type: application/json" \
  -d '{"question": "   "}'
```

Ответ (код `422`):

```json
{
  "detail": "Пользовательский ввод не может быть пустым"
}
```

### Поведение при ошибках

При любой ошибке на стороне модели (недоступна Ollama, модель не найдена, превышен таймаут) клиент получает единый ответ с кодом `503`:

```json
{
  "success": false,
  "model": null,
  "answer": null,
  "question": null
}
```

Точная причина ошибки не раскрывается наружу, но пишется в лог сервиса:

| Сценарий | HTTP | В логе |
|---|---|---|
| Успешный ответ модели | `200` | — |
| Пустой вопрос / только пробелы / поле отсутствует | `422` | модель не вызывается |
| Ollama недоступна | `503` | `Fail in local model, Connection error.` |
| Модель не найдена в Ollama | `503` | `Error code: 404 - model 'X' not found` |
| Превышен `REQUEST_TIMEOUT` | `503` | ошибка таймаута |

## Тестирование

Тесты вызывают эндпоинт с мокированным OpenAI-клиентом, поэтому Ollama для прогона тестов не нужна. 
Так как тесты асинхронные, используется плагин pytest-asyncio, совместимый с pytest.

Запуск через uv:

```bash
uv run pytest -v
```

Запуск через pip (dev-файл включает и prod-зависимости, и тестовый стек):

```bash
pip install -r requirements-dev.txt
pytest -v
```
вывод информации о тестировании с покрытием

```bash
pip install -r requirements-dev.txt
pytest --cov=. --cov-branch --cov-report=term-missing
```
Ожидаемый результат: "Покрытие: 100% (79 statements, 4 branches)"

## Линтеры

(если еще не поставлены dev зависимости)
```bash
pip install -r requirements-dev.txt
```

- ruff — линтер и форматирование:

```bash
ruff check .
```
- mypy — статическая проверка типов:

```bash
mypy .
```

- bandit — поиск проблем безопасности:

```bash
bandit -r -c pyproject.toml .
```
- pip-audit — проверка безопасности установленных библиотек:

```bash
pip-audit
```

## Проверка работоспособности

1. Убедитесь, что модель загружена и Ollama запущена: `ollama list` должен содержать модель из `MODEL_NAME`.

2. Проверьте Swagger UI: `http://localhost:8000/docs` (или порт из `UVICORN_PORT_DOCKER` для Docker).

3. Отправьте корректный вопрос — ожидается `200` со `success: true` и заполненными полями.

4. Отправьте пустой вопрос или строку из пробелов — ожидается `422` с сообщением об ошибке, модель не вызывается.

5. Остановите Ollama и отправьте вопрос — ожидается `503` с `success: false` и записью причины в лог.

6. Прогоните тесты (см. раздел «Тестирование»).

## Возможные проблемы

- **Из Docker нет связи с Ollama (`503`, в логе `Connection error`).** Убедитесь, что на хосте задан `OLLAMA_HOST=0.0.0.0` и Ollama перезапущена. Проверить доступность модели можно командой `ollama list`.

- **`503` с `model not found` в логе.** Модель из `MODEL_NAME` не загружена в Ollama. Выполните `ollama pull <имя модели>` или укажите существующую модель.

- **Изменил `.env`, но сервис работает со старыми значениями.** Конфигурация читается при старте: перезапустите uvicorn локально или `docker compose up -d --force-recreate` для Docker.

- **Порт уже занят.** Укажите другой `UVICORN_PORT_DOCKER` (для Docker) или запустите локально на свободном порту.

- **Изменил код, но в контейнере старое поведение.** Пересоберите образ: `docker compose up -d --build`.

## Возможное развитие

- Ollama как второй сервис в `docker-compose.yml` (сеть compose вместо `host.docker.internal`, volume для моделей) — самодостаточный контур без зависимости от хостовой установки;
- streaming-ответы модели (SSE) вместо ожидания полного ответа;
- история диалогов (multi-turn) в схеме запроса.
