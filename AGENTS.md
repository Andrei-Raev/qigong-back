# Инструкции для агентов

Этот проект — FastAPI backend на Python 3.14 с `src` layout, PDM, PostgreSQL, async SQLAlchemy и Alembic. Работай аккуратно: сохраняй архитектурные границы и не добавляй обходные зависимости между слоями.

## Архитектура

Код приложения лежит в `src/qigong_back/`:

- `application/` собирает приложение: `create_app()`, lifespan, dependency wiring.
- `presentation/` отвечает за HTTP API: роуты, версии API, request/response-схемы.
- `domain/` содержит бизнес-фичи: entities, services, repository contracts.
- `infra/` содержит внешние механизмы: settings, logging, database, SQLAlchemy-модели и реализации репозиториев.

Основное правило зависимостей:

```text
presentation -> application/domain
application -> presentation/domain/infra
infra -> domain
domain -> только стандартная библиотека и доменные зависимости
```

`domain` не должен импортировать FastAPI, SQLAlchemy, `pydantic-settings`, structlog-конфигурацию или инфраструктурные модели.

## Работа с БД

- SQLAlchemy-модели держи только в `src/qigong_back/infra/db/models/`.
- Все модели должны импортироваться через `qigong_back.infra.db.models`, чтобы Alembic видел единый `Base.metadata`.
- Интерфейсы репозиториев объявляй в `domain/features/*/repositories.py`.
- Реализации репозиториев размещай в `infra/db/repositories/`.
- Не клади ORM-модели внутрь `domain` или `presentation`.

## Работа с S3/MinIO

- S3-compatible интеграции держи только в `src/qigong_back/infra/storage/`.
- Домен должен зависеть только от contract/protocol для генерации URL, а не от `boto3` или MinIO.
- Для видео уроков backend возвращает presigned URL; не проксируй видео через FastAPI без отдельного решения.
- Object key можно хранить в БД, но не раскрывай его напрямую в публичных API-схемах.

## API и доменные фичи

- Роуты размещай в `presentation/api/v1/`.
- Pydantic-схемы API размещай в `presentation/api/schemas/`.
- Бизнес-логику размещай в `domain/features/<feature>/services.py`.
- Доступ к данным из домена должен идти через интерфейсы репозиториев, а не напрямую через SQLAlchemy.

## Настройки и запуск

- Используй PDM-команды из `pyproject.toml`.
- Для локального запуска: `pdm run dev`.
- Для всех проверок: `pdm run check`.
- При добавлении зависимостей обновляй `pdm.lock`.
- Не коммить `.env`, секреты, локальные кеши и виртуальное окружение.

## Проверки перед завершением

После изменений в Python-коде запускай:

```powershell
pdm run ruff check .
pdm run ruff format --check .
pdm run mypy src
pdm run pytest
```

Если менял только документацию, достаточно проверить релевантный файл и убедиться, что не затронуты runtime-конфиги.

## Стиль изменений

- Держи изменения маленькими и связанными с задачей.
- Не добавляй новые абстракции без реальной необходимости.
- Не ломай `src` layout: импорты приложения должны идти от `qigong_back.*`.
- Если меняешь Alembic или модели, проверь autogenerate и миграции.
- Если меняешь IDE-настройки, предпочитай локальные workspace-настройки в `.vscode/settings.json`, а не глобальные настройки пользователя.
