# Учёт инвестиционных накоплений

Личный сервис учёта инвестиционных накоплений. Пользователь ведёт записи по категориям, строит графики динамики и прибыли, входит по JWT. Отдельная админ-панель управляет пользователями: видит список и может задать или сбросить пароль.

Интерфейс на русском языке.

## Стек

- Бэкенд: Python 3.12, FastAPI, SQLAlchemy 2, Alembic.
- База данных: PostgreSQL.
- Фронтенд: React 19, TypeScript, Vite, Tailwind CSS 4, Zustand, Recharts, React Router 7.
- HTTP-клиент: Axios (baseURL `/api`, `withCredentials`).
- Развёртывание: Docker Compose (контейнер приложения и контейнер PostgreSQL с volume).

## Структура

- `backend/`: FastAPI-приложение, модели, роутеры, схема и миграции Alembic.
- `frontend/`: React-приложение на Vite.
- `docker-compose.yml`, `Dockerfile`: сборка и запуск всего сервиса.

## Быстрый старт в разработке

Нужны Python 3.12, Node.js 22 и запущенный PostgreSQL. Порт БД по умолчанию в `.env` равен `5432`. Если у вас локальный PostgreSQL на другом порту или вы используете контейнер из docker-compose (он выведен на `5433`), поправьте `DATABASE_URL`.

### Бэкенд

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate      # Linux/macOS
pip install -r requirements.txt

copy .env.example .env           # Windows
# cp .env.example .env           # Linux/macOS

alembic upgrade head             # применить схему БД
python -m app.seed               # создать администратора
uvicorn app.main:app --reload --port 8000
```

### Фронтенд

```bash
cd frontend
npm install
npm run dev
```

Фронтенд открывается на `http://localhost:5173`. Vite-прокси отправляет запросы `/api` на `http://localhost:8000`.

## Запуск через Docker

```bash
docker compose up --build
```

Сервис поднимается на `http://localhost:8000`. Контейнер приложения при старте выполняет `alembic upgrade head`, создаёт администратора и запускает uvicorn. FastAPI отдаёт собранный фронтенд (SPA), поэтому отдельный dev-сервер не нужен. PostgreSQL слушает хост-порт `5433`.

## Настройка

Параметры берутся из `backend/.env` (пример в `backend/.env.example`). Основные:

- `DATABASE_URL`: строка подключения к PostgreSQL.
- `JWT_SECRET`: секрет подписи токенов. Замените на длинную случайную строку.
- `JWT_EXPIRES_DAYS`: срок жизни токена, по умолчанию 7.
- `ADMIN_PASSWORD`: пароль администратора, создаётся в `app.seed`. По умолчанию `admin123`.
- `COOKIE_SECURE`, `COOKIE_SAMESITE`: параметры cookie сессии.
- `CORS_ORIGINS`: список разрешённых origin в dev (по умолчанию `http://localhost:5173`).
- `SPA_DIST_DIR`: путь к собранному фронтенду, задаётся только в Docker.

## Аутентификация

- Пароли хранятся в базе как bcrypt-хэш.
- JWT кладётся в httpOnly-cookie. Cookie недоступна из JavaScript, срок жизни 7 дней.
- Срок обновляется (sliding): когда пользователь активен в новый календарный день, токен перевыпускается.
- Выход инвалидирует сессию на сервере и удаляет cookie.
- На мутирующих запросах действует CSRF-защита (double-submit cookie `csrf_token`).

## Админ-панель

Вход на `/admin/login`. Логин `admin`, пароль из `ADMIN_PASSWORD`. Админ не видит записи и категории пользователей.

## Маршруты

- `/`: редирект на `/records`.
- `/login`, `/register`, `/admin/login`: вход и регистрация.
- `/records`, `/records/new`, `/records/:id`: записи (динамический маршрут с `useParams`).
- `/analytics`: графики.
- `/securities`: учёт акций и ценных бумаг.
- `/categories`: категории.
- `/profile`: смена пароля.
- `/admin`: админ-панель (защищена).
- Любой другой путь ведёт на страницу 404.

## Графики

Для выбранной категории строится одна линия плюс линия суммы по всем категориям. Каждую линию можно включить и выключить. Все графики используют общий период с пресетами (текущая неделя, месяц, год, последние 7/30/365 дней, всё время) и произвольными границами. Прибыль за день считается как `баланс(d) - баланс(d-1) - (пополнение(d-1) - вывод(d-1))`.

## Проверка

### Тесты бэкенда

Тесты бэкенда запускаются через pytest и работают на PostgreSQL. Нужна отдельная база с `test` в имени. `conftest.py` создаёт её при отсутствии, накатывает миграции Alembic и очищает таблицы между тестами. Для локального запуска используйте PostgreSQL из `docker-compose.yml` на порту `5433`.

```powershell
cd backend
.venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
$env:DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5433/savings_test"
pytest -q
```

```bash
# Linux/macOS
cd backend
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
export DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5433/savings_test"
pytest -q
```

### Фронтенд

```bash
cd frontend
npm run typecheck
npm run build
```

### CI

Workflow `.github/workflows/ci.yml` запускает тесты бэкенда на PostgreSQL и проверяет фронтенд командами `npm run typecheck` и `npm run build`. Запуск идёт при каждом push и pull request, по расписанию раз в сутки в 03:00 UTC и вручную через `workflow_dispatch`.

## Примечания

- Схема БД создаётся только миграциями Alembic, автосоздание при старте отключено.
- Категории персональные. Запись уникальна в разрезе дата + категория.
- Удалённая категория мягко удаляет свои записи. Восстановление категории возвращает её записи. Записи, помеченные удалёнными более 30 дней, удаляются лениво при чтении.
- Админская панель, пароли по умолчанию и секрет JWT предназначены для локальной разработки. Для публичного деплоя замените `JWT_SECRET` и `ADMIN_PASSWORD`.
