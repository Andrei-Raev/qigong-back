#!/usr/bin/env python3
"""Provision the customer-facing Editor access in Directus (idempotent).

Creates a non-admin "Editor" role + "Content Editor" policy with full CRUD on the
content collections and directus_files, and an editor user. The editor can manage
content but cannot touch schema, settings, permissions or other users
(admin_access = false) — so they "can't break anything".

Run against a running Directus:
    DIRECTUS_URL=...  DIRECTUS_EMAIL=<admin>  DIRECTUS_PASSWORD=<admin-pw> \
    EDITOR_EMAIL=...  EDITOR_PASSWORD=<temp>  python directus/setup_access.py

Permissions/roles/users are DATA (not part of schema snapshot), so this script is
how that access is reproduced on each instance.
"""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("DIRECTUS_URL", "http://localhost:8055").rstrip("/")
ADMIN_EMAIL = os.environ.get("DIRECTUS_EMAIL", "admin@example.com")
ADMIN_PASSWORD = os.environ.get("DIRECTUS_PASSWORD", "directus")
EDITOR_EMAIL = os.environ.get("EDITOR_EMAIL", "dianafom1213@gmail.com")
EDITOR_PASSWORD = os.environ.get("EDITOR_PASSWORD")

CONTENT = ["courses", "exercises", "articles", "course_tags",
           "content_blocks", "intro_video", "legal_documents"]
SYSTEM_RW = ["directus_files", "directus_folders"]
ACTIONS = ["create", "read", "update", "delete"]

_TOKEN = ""


def api(method, path, body=None):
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
    code, body = api("POST", "/auth/login", {"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    if code != 200:
        sys.exit(f"admin login failed ({code}): {body}")
    _TOKEN = body["data"]["access_token"]
    print(f"logged in to {BASE} as {ADMIN_EMAIL}")


def find_one(endpoint, field, value):
    q = urllib.parse.quote(str(value))
    code, body = api("GET", f"/{endpoint}?filter[{field}][_eq]={q}&limit=1")
    if code == 200 and body and body.get("data"):
        return body["data"][0]
    return None


def ensure_policy():
    existing = find_one("policies", "name", "Content Editor")
    if existing:
        print(f"  = policy Content Editor ({existing['id']})")
        return existing["id"]
    code, body = api("POST", "/policies", {
        "name": "Content Editor", "icon": "edit",
        "description": "Управление контентом без доступа к схеме/настройкам.",
        "admin_access": False, "app_access": True,
    })
    if code not in (200, 204):
        sys.exit(f"create policy failed ({code}): {body}")
    pid = body["data"]["id"]
    print(f"  + policy Content Editor ({pid})")
    return pid


def ensure_permission(policy_id, collection, action):
    code, body = api("GET",
                     f"/permissions?filter[policy][_eq]={policy_id}"
                     f"&filter[collection][_eq]={collection}"
                     f"&filter[action][_eq]={action}&limit=1")
    if code == 200 and body and body.get("data"):
        return
    code, body = api("POST", "/permissions", {
        "policy": policy_id, "collection": collection, "action": action,
        "fields": ["*"], "permissions": {}, "validation": {},
    })
    if code not in (200, 204):
        sys.exit(f"create permission {collection}.{action} failed ({code}): {body}")
    print(f"    + perm {collection}.{action}")


def ensure_role():
    existing = find_one("roles", "name", "Editor")
    if existing:
        print(f"  = role Editor ({existing['id']})")
        return existing["id"]
    code, body = api("POST", "/roles", {
        "name": "Editor", "icon": "edit",
        "description": "Редактор контента (заказчик).",
    })
    if code not in (200, 204):
        sys.exit(f"create role failed ({code}): {body}")
    rid = body["data"]["id"]
    print(f"  + role Editor ({rid})")
    return rid


def ensure_access(role_id, policy_id):
    code, body = api("GET", f"/access?filter[role][_eq]={role_id}"
                            f"&filter[policy][_eq]={policy_id}&limit=1")
    if code == 200 and body and body.get("data"):
        print("  = access role->policy")
        return
    code, body = api("POST", "/access", {"role": role_id, "policy": policy_id})
    if code not in (200, 204):
        sys.exit(f"create access failed ({code}): {body}")
    print("  + access role->policy")


def ensure_user(role_id):
    existing = find_one("users", "email", EDITOR_EMAIL)
    if existing:
        print(f"  = user {EDITOR_EMAIL} ({existing['id']}) — left as-is")
        return
    if not EDITOR_PASSWORD:
        sys.exit("EDITOR_PASSWORD env is required to create the editor user")
    code, body = api("POST", "/users", {
        "email": EDITOR_EMAIL, "password": EDITOR_PASSWORD,
        "role": role_id, "status": "active",
        "first_name": "Diana",
    })
    if code not in (200, 204):
        sys.exit(f"create user failed ({code}): {body}")
    print(f"  + user {EDITOR_EMAIL}")


if __name__ == "__main__":
    login()
    policy_id = ensure_policy()
    for c in CONTENT + SYSTEM_RW:
        for a in ACTIONS:
            ensure_permission(policy_id, c, a)
    role_id = ensure_role()
    ensure_access(role_id, policy_id)
    ensure_user(role_id)
    print("\naccess setup complete")
