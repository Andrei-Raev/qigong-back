#!/usr/bin/env python3
"""Migrate legacy content (public schema) into Directus collections (cms schema).

Additive and idempotent: reads a JSON export of the old content tables, creates the
matching Directus items (preserving UUIDs), and ingests every referenced file via
Directus' native `POST /files/import` (so files become proper directus_files rows
under the `directus/` storage root). Existing items are skipped.

It does NOT touch the legacy tables or the legacy MinIO objects — safe to re-run.

Run with the app venv (boto3 needed for presigning):
    SOURCE_JSON=... DIRECTUS_URL=... DIRECTUS_EMAIL=... DIRECTUS_PASSWORD=... \
    S3_ENDPOINT=http://minio:9000 S3_KEY=... S3_SECRET=... S3_BUCKET=qigong-videos \
    pdm run python directus/migrate_content.py

S3_ENDPOINT must be the URL the *Directus server* can reach (internal minio:9000).
"""

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import boto3
from botocore.config import Config

BASE = os.environ["DIRECTUS_URL"].rstrip("/")
ADMIN_EMAIL = os.environ["DIRECTUS_EMAIL"]
ADMIN_PASSWORD = os.environ["DIRECTUS_PASSWORD"]
SOURCE_JSON = os.environ["SOURCE_JSON"]

S3_ENDPOINT = os.environ.get("S3_ENDPOINT", "http://minio:9000")
S3_KEY = os.environ.get("S3_KEY", "qigong")
S3_SECRET = os.environ.get("S3_SECRET", "qigong-password")
S3_BUCKET = os.environ.get("S3_BUCKET", "qigong-videos")
S3_REGION = os.environ.get("S3_REGION", "us-east-1")

_TOKEN = ""
_FILE_CACHE = {}


def api(method, path, body=None, retries=4):
    """Call Directus; retry on transient connection/timeout errors. Returns (code, body)."""
    data = json.dumps(body).encode() if body is not None else None
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(f"{BASE}{path}", data=data, method=method)
        req.add_header("Content-Type", "application/json")
        if _TOKEN:
            req.add_header("Authorization", f"Bearer {_TOKEN}")
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                raw = resp.read()
                return resp.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                return e.code, json.loads(raw)
            except Exception:
                return e.code, raw.decode(errors="replace")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = e
            if attempt < retries - 1:
                time.sleep(2 * (attempt + 1))
    return 0, f"connection failed after {retries} tries: {last}"


def login():
    global _TOKEN
    code, body = api("POST", "/auth/login", {"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    if code != 200:
        sys.exit(f"admin login failed ({code}): {body}")
    _TOKEN = body["data"]["access_token"]
    print(f"logged in to {BASE}")


def s3_client():
    return boto3.client(
        "s3", endpoint_url=S3_ENDPOINT, region_name=S3_REGION,
        aws_access_key_id=S3_KEY, aws_secret_access_key=S3_SECRET,
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
    )


def import_file(s3, key):
    """Ingest a legacy object into Directus via import-from-URL; return file id or None."""
    if not key:
        return None
    if key in _FILE_CACHE:
        return _FILE_CACHE[key]
    url = s3.generate_presigned_url("get_object",
                                    Params={"Bucket": S3_BUCKET, "Key": key}, ExpiresIn=3600)
    code, body = api("POST", "/files/import", {"url": url})
    if code not in (200, 204) or not body or "data" not in body:
        print(f"      ! file import FAILED [{key}]: {code} {str(body)[:160]}")
        _FILE_CACHE[key] = None
        return None
    fid = body["data"]["id"]
    _FILE_CACHE[key] = fid
    print(f"      +file {key.split('/')[-1]} -> {fid}")
    return fid


def item_exists(coll, pk):
    code, _ = api("GET", f"/items/{coll}/{urllib.parse.quote(str(pk))}")
    return code == 200


def create_item(coll, pk, payload):
    if item_exists(coll, pk):
        print(f"  = {coll}/{pk}")
        return
    code, body = api("POST", f"/items/{coll}", payload)
    if code not in (200, 204):
        print(f"  ! create {coll}/{pk} FAILED: {code} {str(body)[:300]}")
        return
    print(f"  + {coll}/{pk}")


def main():
    with open(SOURCE_JSON, encoding="utf-8") as f:
        data = json.load(f)
    login()
    s3 = s3_client()

    print("course_tags:")
    for t in data.get("course_tags", []):
        create_item("course_tags", t["id"],
                    {"id": t["id"], "label": t["label"], "order_index": t.get("order_index", 0)})

    print("courses:")
    for c in data.get("courses", []):
        if item_exists("courses", c["id"]):
            print(f"  = courses/{c['id']}")
            continue
        preview = import_file(s3, c.get("preview_image_key"))
        create_item("courses", c["id"], {
            "id": c["id"], "title": c["title"], "description": c["description"],
            "for_whom": c["for_whom"], "how_to_practice": c["how_to_practice"],
            "is_free": c["is_free"], "order_index": c.get("order_index", 0),
            "tag": c["tag_id"], "preview_image": preview,
        })

    print("exercises:")
    for e in data.get("exercises", []):
        if item_exists("exercises", e["id"]):
            print(f"  = exercises/{e['id']}")
            continue
        video = import_file(s3, e.get("video_object_key"))
        create_item("exercises", e["id"], {
            "id": e["id"], "course": e["course_id"], "title": e["title"],
            "description": e["description"], "repetitions": e["repetitions"],
            "order_index": e.get("order_index", 0), "video": video,
            "telegram_file_id": e.get("telegram_file_id"),
        })

    media_map = {m["block_id"]: m["object_key"] for m in data.get("content_block_media", [])}
    print("content_blocks:")
    for b in data.get("content_blocks", []):
        if item_exists("content_blocks", b["id"]):
            print(f"  = content_blocks/{b['id']}")
            continue
        image = import_file(s3, media_map.get(b["id"]))
        create_item("content_blocks", b["id"],
                    {"id": b["id"], "payload": b["payload"], "image": image})

    print("intro_video (singleton):")
    for iv in data.get("intro_video", []):
        cur_code, cur = api("GET", "/items/intro_video")
        if cur_code == 200 and cur and cur.get("data") and cur["data"].get("video"):
            print("  = intro_video (already set)")
            continue
        video = import_file(s3, iv.get("object_key"))
        # singleton collection: no POST /items route — PATCH the single object (upserts)
        code, body = api("PATCH", "/items/intro_video",
                         {"id": iv["id"], "video": video,
                          "telegram_file_id": iv.get("telegram_file_id")})
        if code in (200, 204):
            print("  ~ intro_video set")
        else:
            print(f"  ! intro_video FAILED: {code} {str(body)[:200]}")

    print("legal_documents:")
    for d in data.get("legal_documents", []):
        if item_exists("legal_documents", d["key"]):
            print(f"  = legal_documents/{d['key']}")
            continue
        doc = import_file(s3, d.get("object_key"))
        create_item("legal_documents", d["key"], {"key": d["key"], "document": doc})

    print("\ncontent migration complete")


if __name__ == "__main__":
    main()
