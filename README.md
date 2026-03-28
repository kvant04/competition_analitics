# Мониторинг конкурентов — AI-ассистент

MVP для анализа конкурентной среды: текст, изображения и парсинг сайтов с вызовом моделей OpenAI. Есть веб-интерфейс (FastAPI + статический фронтенд) и отдельное **десктоп-приложение** на PyQt6.

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)
![OpenAI](https://img.shields.io/badge/OpenAI-API-purple.svg)

---

## Содержание

1. [Возможности](#возможности)
2. [Архитектура](#архитектура)
3. [Требования](#требования)
4. [Установка](#установка)
5. [Переменные окружения (.env)](#переменные-окружения-env)
6. [Запуск веб-версии](#запуск-веб-версии)
7. [Десктоп-приложение (PyQt6)](#десктоп-приложение-pyqt6)
8. [Структура репозитория](#структура-репозитория)
9. [REST API (кратко)](#rest-api-кратко)
10. [История запросов](#история-запросов)
11. [Парсинг и Selenium](#парсинг-и-selenium)
12. [Документация и отладка](#документация-и-отладка)
13. [Типичные проблемы](#типичные-проблемы)
14. [Безопасность](#безопасность)
15. [Лицензия](#лицензия)

---

## Возможности

| Модуль | Описание |
|--------|----------|
| **Анализ текста** | Текст конкурента (лендинг, реклама, описание) → JSON: сильные/слабые стороны, уникальная ценность (`unique_value`), рекомендации, резюме, оценки 0–10 (понятность, конверсия, потенциал анимации). |
| **Анализ изображений** | Баннер, скриншот, упаковка → описание, инсайты, рекомендации, оценки дизайна и «продающести». Поддержка PNG, JPEG, GIF, WebP. |
| **Парсинг одного URL** | Загрузка страницы (по умолчанию **Selenium + Chrome**, запасной вариант **httpx**), извлечение `title`, `h1`, первого содержательного абзаца → тот же смысловой анализ через ИИ. |
| **Пакетный парсинг** | Список URL из `COMPETITOR_URLS` в `.env` → последовательная/параллельная (с лимитом) обработка, отдельная запись в историю на каждый URL. |
| **История** | До **10** последних операций в файле `history.json` (тип, краткое описание запроса и ответа, время). |

Ответы модели для текста и картинок запрашиваются в режиме **JSON** (`response_format=json_object`), схемы описаны в Pydantic-моделях в `backend/models/schemas.py`.

---

## Архитектура

- **Backend:** `FastAPI` (`backend/main.py`), сервисы: OpenAI, парсер (Selenium/httpx + BeautifulSoup), история (JSON-файл).
- **Frontend:** одностраничное приложение (`frontend/`: HTML, CSS, JS), отдаётся с `/` и статикой `/static/`.
- **Десктоп:** каталог `desktop_app/` — PyQt6 без встроенного браузера: те же сценарии через **прямой импорт** `backend` (без uvicorn). Сборка **PyInstaller** → `CompetitorMonitor.exe`.
- **Конфиг:** `backend/config.py` — переменные из `.env`; для exe поддерживаются `COMPETITOR_MONITOR_BUNDLE_ROOT` и `COMPETITOR_MONITOR_DATA_DIR` (код рядом с приложением, данные рядом с `.exe`).

---

## Требования

- **Python** 3.9+ (рекомендуется 3.11–3.12; на 3.14 проверяйте наличие колёс у зависимостей).
- **OpenAI API key** с доступом к выбранным моделям (например `gpt-4o-mini`).
- **Сеть** для API OpenAI и для парсинга URL.
- **Google Chrome** — если включён парсинг через Selenium (`PARSER_USE_SELENIUM=true`). Драйвер подтягивает **webdriver-manager**.
- Для **сборки exe**: Windows, установленные `PyQt6` и `PyInstaller` (см. раздел про десктоп).

---

## Установка

Все команды ниже предполагают, что вы находитесь в **корне проекта** (папка `competition_analitics`, где лежат `backend/`, `frontend/`, `requirements.txt`).

### 1. Виртуальное окружение (рекомендуется)

**Windows (PowerShell):**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Если политика запрещает скрипты:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**Linux / macOS:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Зависимости

```bash
pip install -U pip
pip install -r requirements.txt
```

Для десктопа дополнительно:

```bash
pip install -r desktop_app/requirements-desktop.txt
```

---

## Переменные окружения (.env)

Создайте файл **`.env`** в корне проекта (для exe — **рядом с `CompetitorMonitor.exe`**). Шаблон: **`env.example.txt`**.

| Переменная | Назначение | Пример / по умолчанию |
|------------|------------|------------------------|
| `OPENAI_API_KEY` | Ключ OpenAI | `sk-...` |
| `OPENAI_MODEL` | Модель для текста и парсинга | `gpt-4o-mini` |
| `OPENAI_VISION_MODEL` | Модель для изображений | `gpt-4o-mini` |
| `API_HOST` | Хост uvicorn (веб) | `0.0.0.0` |
| `API_PORT` | Порт | `8000` |
| `PARSER_USE_SELENIUM` | Парсинг через браузер | `true` / `false` |
| `SELENIUM_HEADLESS` | Headless Chrome | `true` |
| `SELENIUM_PAGE_LOAD_TIMEOUT` | Таймаут загрузки страницы (сек) | `30` |
| `COMPETITOR_URLS` | Список URL через **запятую** для пакетного парсинга | `https://a.ru,https://b.ru` |
| `PARSE_BATCH_CONCURRENCY` | Одновременных «вкладок» Selenium в пакете | `2` |

Файл **`history.json`** по умолчанию создаётся в том же каталоге, что и `.env` (в режиме разработки — в корне репозитория).

---

## Запуск веб-версии

```bash
python run.py
```

или:

```bash
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

- Интерфейс: [http://127.0.0.1:8000](http://127.0.0.1:8000)
- Swagger: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- ReDoc: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

Оставьте терминал открытым, пока работаете с сайтом. Остановка: **Ctrl+C**.

---

## Десктоп-приложение (PyQt6)

Нативное окно: вкладки «Текст», «Изображения», «Парсинг», «История»; результаты справа в HTML-представлении. **HTTP-сервер не поднимается** — используются те же сервисы, что и у API.

### Запуск из исходников

Из **корня** репозитория:

```bash
python desktop_app/main.py
```

### Сборка `.exe` (Windows)

Из **корня** репозитория:

```powershell
pip install -r requirements.txt -r desktop_app/requirements-desktop.txt
python desktop_app/build.py
```

Если вы уже в каталоге `desktop_app`:

```powershell
pip install -r ..\requirements.txt -r requirements-desktop.txt
python build.py
```

Результат:

- **`desktop_app/dist/CompetitorMonitor/`** — папка с `CompetitorMonitor.exe` и зависимостями (**рекомендуется**).
- Опция **`python desktop_app/build.py --onefile`** — один файл exe (медленный старт, иногда капризнее с Qt).
- **`python desktop_app/build.py --console`** — консоль для отладки.

Скопируйте **`.env`** в ту же папку, что и `CompetitorMonitor.exe`. Рядом появится **`history.json`**.

---

## Структура репозитория

```
competition_analitics/
├── backend/
│   ├── main.py              # FastAPI, маршруты
│   ├── config.py            # Настройки, пути bundle/data для exe
│   ├── models/schemas.py    # Pydantic-схемы запросов/ответов
│   └── services/
│       ├── openai_service.py
│       ├── parser_service.py
│       └── history_service.py
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── desktop_app/
│   ├── main.py              # Точка входа exe
│   ├── main_window.py       # UI PyQt6
│   ├── desktop_logic.py     # Вызовы backend без HTTP
│   ├── formatters.py        # HTML для панели результатов
│   ├── build.py             # PyInstaller
│   └── requirements-desktop.txt
├── requirements.txt
├── run.py
├── env.example.txt
├── docs.md                  # Подробное описание API и примеры
├── history.json             # Создаётся при работе (в .gitignore)
└── README.md
```

---

## REST API (кратко)

| Метод | Путь | Назначение |
|-------|------|------------|
| GET | `/` | Веб-интерфейс |
| POST | `/analyze_text` | Анализ текста |
| POST | `/analyze_image` | Анализ файла изображения |
| POST | `/parse_demo` | Парсинг одного URL + анализ |
| POST | `/parse_competitors` | Парсинг всех URL из `COMPETITOR_URLS` |
| GET | `/history` | Список истории |
| DELETE | `/history` | Очистка истории |
| GET | `/health` | Проверка живости сервиса |

Тела запросов, коды ответов и примеры `curl` — в **[docs.md](docs.md)**.

---

## История запросов

- Хранится в **`history.json`** (UTF-8).
- Не более **10** записей; новые добавляются в начало, старые отбрасываются.
- Типы записей: `text`, `image`, `parse`.
- При пакетном парсинге на каждый URL создаётся **отдельная** запись (учитывайте лимит 10).

---

## Парсинг и Selenium

1. При **`PARSER_USE_SELENIUM=true`** страница открывается в **Chrome** (headless по умолчанию), затем разбирается **BeautifulSoup** (`lxml`).
2. При ошибке Selenium выполняется запасной запрос **httpx** (статический HTML).
3. Пакетный режим может занимать **много минут** (браузер + ИИ на каждый URL). Параллельность ограничена **`PARSE_BATCH_CONCURRENCY`**.
4. В веб-интерфейсе при длительных операциях отображается оверлей с поясняющим текстом — это нормально, дождитесь ответа.

---

## Документация и отладка

- **[docs.md](docs.md)** — структура проекта, таблица эндпоинтов, примеры JSON, описание полей ответов.
- Интерактивно: **Swagger** по адресу `/docs` после запуска сервера.
- Логи uvicorn — в терминале; для десктопа при необходимости соберите с флагом **`--console`**.

---

## Типичные проблемы

| Симптом | Что проверить |
|---------|----------------|
| `No module named 'pip'` / странная версия Python | Установите Python с [python.org](https://www.python.org/downloads/), отметьте «Add to PATH», затем `python -m ensurepip --upgrade` и `pip install -r requirements.txt`. |
| `pip install -r requirements.txt` не находит файл | Вы не в корне проекта; `cd` в папку, где лежит `requirements.txt`. |
| Ошибка OpenAI / 401 | Корректный **`OPENAI_API_KEY`** в `.env`, файл в нужной папке (для exe — рядом с exe). |
| Парсинг падает | Установлен ли **Chrome**; попробуйте `PARSER_USE_SELENIUM=false` (только httpx, без JS). |
| Порт 8000 занят | Смените `API_PORT` в `.env` или завершите другой процесс. |
| `uvicorn run:app` — нет атрибута `app` | В `run.py` экспортируется `app`; используйте `uvicorn run:app` или `python run.py`. |
| Долгая «загрузка» при пакетном парсинге | Ожидаемо: несколько сайтов × (Selenium + ИИ). Уменьшите список URL или `PARSE_BATCH_CONCURRENCY`. |
| Белый экран / вечная загрузка в браузере | Обновите страницу с **Ctrl+F5**; убедитесь, что сервер запущен и не падает при старте. |

---

## Безопасность

- **Не коммитьте** `.env` и ключи (в репозитории должен быть только `env.example.txt`).
- В продакшене ограничьте **CORS**, используйте **HTTPS**, не выставляйте API в открытый интернет без авторизации.
- Десктоп-приложение по умолчанию слушает только **127.0.0.1** при встроенном сценарии; веб-сервер с `0.0.0.0` доступен из сети — учитывайте риски.

---

## Лицензия

MIT License
