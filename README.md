# Qigong Backend

FastAPI-бэкенд платформы школы цигун — источник истины для Telegram-бота и мобильного приложения.

## Стек

- Python 3.14
- FastAPI
- PostgreSQL
- S3-compatible storage через MinIO локально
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

## Локальный запуск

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

Compose-файл запускает API, PostgreSQL и MinIO. Консоль MinIO доступна на `http://localhost:9001`.

Локальные S3-настройки по умолчанию:

```text
endpoint: http://localhost:9000
bucket: qigong-videos
access key: qigong
secret key: qigong-password
```

Bucket создается автоматически сервисом `minio-init`.

## Видео упражнений

Видео хранится в S3/MinIO. Бэкенд сам байты не отдаёт — он проверяет доступ и
возвращает временную presigned-ссылку:

```text
GET /api/v1/media/exercise_video/{exercise_id}?parent_id={course_id}
```

Ответ:

```json
{
  "url": "https://storage.example/...",
  "expires_in": 3600
}
```

Object key видео хранится в БД в поле `exercises.video_object_key` и не раскрывается напрямую в API.

Старый маршрут `GET /api/v1/courses/{course_id}/exercises/{exercise_id}/video` помечен
`deprecated` и оставлен для совместимости.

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

## Проверки качества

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
