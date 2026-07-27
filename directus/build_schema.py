#!/usr/bin/env python3
"""Build the Qigong content schema in Directus (schema-as-code bootstrap).

This is the human-readable definition of the content model. It talks to the
Directus REST API and is idempotent — safe to re-run; existing collections,
fields and relations are skipped.

Workflow:
    1. python directus/build_schema.py            # build on a running Directus
    2. export the canonical snapshot (see directus/README.md) -> directus/snapshot.yaml
    3. commit snapshot.yaml; apply on other instances with `directus schema apply`

Env overrides: DIRECTUS_URL, DIRECTUS_EMAIL, DIRECTUS_PASSWORD.
Uses only the Python standard library (no external deps).
"""

import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("DIRECTUS_URL", "http://localhost:8055").rstrip("/")
EMAIL = os.environ.get("DIRECTUS_EMAIL", "admin@example.com")
PASSWORD = os.environ.get("DIRECTUS_PASSWORD", "directus")

_TOKEN = ""


def api(method, path, body=None):
    """Call the Directus API; return (status_code, parsed_body)."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"{BASE}{path}", data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if _TOKEN:
        req.add_header("Authorization", f"Bearer {_TOKEN}")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw.decode(errors="replace")


def login():
    global _TOKEN
    code, body = api("POST", "/auth/login", {"email": EMAIL, "password": PASSWORD})
    if code != 200:
        sys.exit(f"login failed ({code}): {body}")
    _TOKEN = body["data"]["access_token"]
    print(f"logged in to {BASE}")


def ensure_collection(payload):
    name = payload["collection"]
    code, _ = api("GET", f"/collections/{name}")
    if code == 200:
        print(f"  = collection {name}")
        return
    code, body = api("POST", "/collections", payload)
    if code not in (200, 204):
        sys.exit(f"create collection {name} failed ({code}): {body}")
    print(f"  + collection {name}")


def ensure_field(coll, payload):
    field = payload["field"]
    code, _ = api("GET", f"/fields/{coll}/{field}")
    if code == 200:
        print(f"    = {coll}.{field}")
        return
    code, body = api("POST", f"/fields/{coll}", payload)
    if code not in (200, 204):
        sys.exit(f"create field {coll}.{field} failed ({code}): {body}")
    print(f"    + {coll}.{field}")


def ensure_relation(payload):
    coll, field = payload["collection"], payload["field"]
    code, _ = api("GET", f"/relations/{coll}/{field}")
    if code == 200:
        print(f"    ~ relation {coll}.{field} (exists)")
        return
    code, body = api("POST", "/relations", payload)
    if code not in (200, 204):
        sys.exit(f"create relation {coll}.{field} failed ({code}): {body}")
    print(f"    ~ relation {coll}.{field} -> {payload['related_collection']}")


def set_sort_field(coll, field="order_index"):
    api("PATCH", f"/collections/{coll}", {"meta": {"sort_field": field}})


# ── field builders ────────────────────────────────────────────────────────────

def uuid_pk():
    return {"field": "id", "type": "uuid",
            "meta": {"hidden": True, "readonly": True, "interface": "input", "special": ["uuid"]},
            "schema": {"is_primary_key": True, "length": 36, "has_auto_increment": False}}


def string_pk(field="id"):
    return {"field": field, "type": "string",
            "meta": {"interface": "input", "required": True},
            "schema": {"is_primary_key": True, "has_auto_increment": False}}


def f_string(field, required=True):
    return {"field": field, "type": "string",
            "meta": {"interface": "input", "required": required},
            "schema": {"is_nullable": not required}}


def f_textarea(field, required=True):
    return {"field": field, "type": "text",
            "meta": {"interface": "input-multiline", "required": required},
            "schema": {"is_nullable": not required}}


def f_markdown(field, required=True):
    return {"field": field, "type": "text",
            "meta": {"interface": "input-rich-text-md", "required": required},
            "schema": {"is_nullable": not required}}


def f_bool(field, default=True):
    return {"field": field, "type": "boolean",
            "meta": {"interface": "boolean"},
            "schema": {"default_value": default, "is_nullable": False}}


def f_int(field, default=0, hidden=False):
    return {"field": field, "type": "integer",
            "meta": {"interface": "input", "hidden": hidden},
            "schema": {"default_value": default, "is_nullable": False}}


def f_json(field, required=True):
    return {"field": field, "type": "json",
            "meta": {"interface": "input-code", "options": {"language": "json"}, "required": required},
            "schema": {"is_nullable": not required}}


def f_dropdown(field, choices, required=True):
    return {"field": field, "type": "string",
            "meta": {"interface": "select-dropdown", "required": required,
                     "options": {"choices": [{"text": c, "value": c} for c in choices]}},
            "schema": {"is_nullable": not required}}


def f_hidden_string(field):
    return {"field": field, "type": "string",
            "meta": {"interface": "input", "readonly": True, "hidden": True},
            "schema": {"is_nullable": True}}


def f_date_created():
    return {"field": "date_created", "type": "timestamp",
            "meta": {"special": ["date-created"], "interface": "datetime",
                     "readonly": True, "hidden": True, "width": "half"},
            "schema": {}}


def f_date_updated():
    return {"field": "date_updated", "type": "timestamp",
            "meta": {"special": ["date-updated"], "interface": "datetime",
                     "readonly": True, "hidden": True, "width": "half"},
            "schema": {}}


def add_file(coll, field, image=False, nullable=True):
    ensure_field(coll, {
        "field": field, "type": "uuid",
        "meta": {"special": ["file"],
                 "interface": "file-image" if image else "file",
                 "required": not nullable},
        "schema": {"is_nullable": nullable},
    })
    ensure_relation({
        "collection": coll, "field": field, "related_collection": "directus_files",
        "schema": {"on_delete": "SET NULL"},
        "meta": {"sort_field": None},
    })


def add_m2o(coll, field, related, ftype, one_field=None, on_delete="SET NULL", required=False):
    ensure_field(coll, {
        "field": field, "type": ftype,
        "meta": {"special": ["m2o"], "interface": "select-dropdown-m2o", "required": required},
        "schema": {"is_nullable": not required},
    })
    if one_field:
        code, _ = api("GET", f"/fields/{related}/{one_field}")
        if code != 200:
            ensure_field(related, {"field": one_field, "type": "alias",
                                   "meta": {"special": ["o2m"], "interface": "list-o2m"}})
    ensure_relation({
        "collection": coll, "field": field, "related_collection": related,
        "schema": {"on_delete": on_delete},
        "meta": {"one_field": one_field, "sort_field": None},
    })


# ── schema definition ─────────────────────────────────────────────────────────

def build():
    # 1. course_tags (string PK)
    ensure_collection({"collection": "course_tags",
                       "meta": {"icon": "label", "note": "Группы курсов (теги)"},
                       "schema": {}, "fields": [string_pk("id")]})
    ensure_field("course_tags", f_string("label"))
    ensure_field("course_tags", f_int("order_index"))
    set_sort_field("course_tags")

    # 2. courses (uuid PK)
    ensure_collection({"collection": "courses",
                       "meta": {"icon": "school", "note": "Курсы"},
                       "schema": {}, "fields": [uuid_pk()]})
    ensure_field("courses", f_string("title"))
    ensure_field("courses", f_textarea("description"))
    ensure_field("courses", f_textarea("for_whom"))
    ensure_field("courses", f_textarea("how_to_practice"))
    ensure_field("courses", f_bool("is_free", default=True))
    ensure_field("courses", f_int("order_index"))
    add_file("courses", "preview_image", image=True)
    add_m2o("courses", "tag", "course_tags", "string",
            one_field="courses", on_delete="RESTRICT", required=True)
    ensure_field("courses", f_date_created())
    ensure_field("courses", f_date_updated())
    set_sort_field("courses")

    # 3. exercises (uuid PK)
    ensure_collection({"collection": "exercises",
                       "meta": {"icon": "self_improvement", "note": "Упражнения курса"},
                       "schema": {}, "fields": [uuid_pk()]})
    ensure_field("exercises", f_string("title"))
    ensure_field("exercises", f_markdown("description"))
    ensure_field("exercises", f_string("repetitions"))
    ensure_field("exercises", f_int("order_index"))
    add_file("exercises", "video", image=False)
    add_m2o("exercises", "course", "courses", "uuid",
            one_field="exercises", on_delete="CASCADE", required=True)
    ensure_field("exercises", f_hidden_string("telegram_file_id"))
    ensure_field("exercises", f_date_created())
    ensure_field("exercises", f_date_updated())
    set_sort_field("exercises")

    # 4. articles (uuid PK)
    ensure_collection({"collection": "articles",
                       "meta": {"icon": "article", "note": "Статьи"},
                       "schema": {}, "fields": [uuid_pk()]})
    ensure_field("articles", f_string("title"))
    ensure_field("articles", f_markdown("content"))
    ensure_field("articles", f_dropdown("article_type",
                 ["how_to_practice", "what_you_need", "about_trainer"]))
    ensure_field("articles", f_int("order_index"))
    add_file("articles", "image", image=True)
    ensure_field("articles", f_date_created())
    ensure_field("articles", f_date_updated())
    set_sort_field("articles")

    # 5. content_blocks (string PK + JSON payload + optional image)
    ensure_collection({"collection": "content_blocks",
                       "meta": {"icon": "dashboard", "note": "CMS-блоки экранов"},
                       "schema": {}, "fields": [string_pk("id")]})
    ensure_field("content_blocks", f_json("payload"))
    add_file("content_blocks", "image", image=True)
    ensure_field("content_blocks", f_date_updated())

    # 6. intro_video (singleton)
    ensure_collection({"collection": "intro_video",
                       "meta": {"icon": "movie", "note": "Интро-видео (синглтон)", "singleton": True},
                       "schema": {}, "fields": [string_pk("id")]})
    add_file("intro_video", "video", image=False)
    ensure_field("intro_video", f_hidden_string("telegram_file_id"))

    # 7. legal_documents (string PK `key` + PDF)
    ensure_collection({"collection": "legal_documents",
                       "meta": {"icon": "gavel", "note": "Юридические документы (PDF)"},
                       "schema": {}, "fields": [string_pk("key")]})
    add_file("legal_documents", "document", image=False, nullable=False)


if __name__ == "__main__":
    login()
    build()
    print("\nschema build complete")
