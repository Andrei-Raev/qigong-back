# Qigong Backend

FastAPI backend для Дианиного приложения.

## Стек

- Python 3.14
- FastAPI
- PostgreSQL
- SQLAlchemy 2 с async runtime
- Alembic
- PDM
- Ruff, mypy, pytest

## Архитектура

Проект использует слоистую структуру с feature-first доменом:

```text
src/qigong_back/
  application/   # сборка FastAPI, lifespan, wiring зависимостей
  presentation/  # API-роуты и HTTP-схемы
  domain/        # бизнес-фичи, сущности, сервисы, контракты репозиториев
  infra/         # настройки, логирование, база данных, реализации репозиториев
```

Границы:

- `domain` не импортирует FastAPI, SQLAlchemy, pydantic settings или настройку логирования.
- `presentation` отвечает за HTTP-роуты и request/response-схемы.
- `infra` отвечает за внешние механизмы: PostgreSQL, SQLAlchemy-модели, настройки и логирование.
- `application` соединяет слои и экспортирует ASGI-приложение.

## Локальный Запуск

```powershell
pdm install
Copy-Item .env.example .env
pdm run dev
```

API будет доступно на `http://localhost:8000`.

## Docker

```powershell
docker compose up --build
```

Compose-файл запускает API и PostgreSQL.

## Миграции

Создать миграцию:

```powershell
pdm run alembic revision --autogenerate -m "describe change"
```

Применить миграции:

```powershell
pdm run alembic upgrade head
```

SQLAlchemy-модели должны регистрироваться через `qigong_back.infra.db.models`, чтобы Alembic видел единый `Base.metadata`.

## Проверки Качества

```powershell
pdm run lint
pdm run format-check
pdm run typecheck
pdm run test
```

Или запустить все проверки сразу:

```powershell
pdm run check
```
