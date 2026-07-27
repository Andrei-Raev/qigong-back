# Directus — схема как код

Контентная схема CMS (коллекции `courses`, `exercises`, `articles`, `course_tags`,
`content_blocks`, `intro_video`, `legal_documents`) живёт в схеме Postgres `cms` и
управляется Directus. Здесь — её версионируемое определение.

## Файлы

- **`build_schema.py`** — человекочитаемое определение модели (idempotent-bootstrap через
  Directus REST API). Используется для первичной сборки на чистом инстансе и как «исходник».
- **`snapshot.yaml`** — канонический артефакт (`directus schema snapshot`). Именно он
  применяется на других инстансах через `directus schema apply`. **Источник истины для деплоя.**

## Как менять схему

1. Поменять модель на **локальном** Directus — либо в UI (Settings → Data Model),
   либо правкой `build_schema.py` и повторным запуском:
   ```bash
   python directus/build_schema.py        # DIRECTUS_URL/EMAIL/PASSWORD при необходимости
   ```
2. Снять свежий снапшот (на Windows/Git Bash нужен `MSYS_NO_PATHCONV=1`, иначе путь внутри
   контейнера ломается):
   ```bash
   MSYS_NO_PATHCONV=1 docker compose exec -T directus npx directus schema snapshot --yes /directus/uploads/snapshot.yaml
   MSYS_NO_PATHCONV=1 docker compose cp directus:/directus/uploads/snapshot.yaml directus/snapshot.yaml
   ```
3. Закоммитить `directus/snapshot.yaml`.
4. Выкатить: `./deploy.ps1` — он синхронизирует папку `directus/` на сервер и сам выполнит
   `schema apply` (папка примонтирована в контейнер как `/schema:ro`).

## Применить вручную (без деплоя)

```bash
docker compose exec -T directus npx directus schema apply --dry-run /schema/snapshot.yaml   # посмотреть диф
docker compose exec -T directus npx directus schema apply --yes     /schema/snapshot.yaml   # применить
```

## Примечания

- Directus живёт в одной схеме `cms` (`DB_SEARCH_PATH=cms`); мульти-схему он не поддерживает.
- Файловые поля (`preview_image`, `video`, `image`, `document`) — это M2O на `directus_files`;
  физический объект лежит в MinIO под префиксом `directus/` (`STORAGE_S3_ROOT`).
- `order_index` — поле ручной сортировки (drag-and-drop), задано как `sort_field` коллекции.
- `telegram_file_id` (exercises, intro_video) — скрытое readonly-поле, пишется ботом.
