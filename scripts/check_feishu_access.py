#!/usr/bin/env python3
"""Read-only Feishu Bitable access checker."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

from opportunity_radar import load_env


ROOT = Path(__file__).resolve().parents[1]


def mask(value: str) -> str:
    if not value:
        return "EMPTY"
    return f"SET prefix={value[:8]}*** len={len(value)}"


def get_tenant_token() -> str:
    payload = json.dumps(
        {
            "app_id": os.environ.get("FEISHU_APP_ID", ""),
            "app_secret": os.environ.get("FEISHU_APP_SECRET", ""),
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))
    print("auth:", data.get("code"), data.get("msg"))
    if data.get("code") != 0:
        raise RuntimeError("Feishu app auth failed. Check FEISHU_APP_ID / FEISHU_APP_SECRET.")
    return data["tenant_access_token"]


def main() -> int:
    load_env(ROOT / ".env")
    for key in ["FEISHU_APP_ID", "FEISHU_APP_SECRET", "FEISHU_APP_TOKEN", "FEISHU_TABLE_ID"]:
        print(f"{key}: {mask(os.environ.get(key, ''))}")

    token = get_tenant_token()
    app_token = os.environ.get("FEISHU_APP_TOKEN", "")
    table_id = os.environ.get("FEISHU_TABLE_ID", "")

    try:
        list_url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{app_token}/tables?page_size=100"
        request = urllib.request.Request(
            list_url,
            headers={"Authorization": f"Bearer {token}"},
            method="GET",
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
        print("list tables:", data.get("code"), data.get("msg"))
        items = data.get("data", {}).get("items", []) or []
        if not items:
            print("No tables visible to this app.")
        for item in items:
            marker = " <- configured table" if item.get("table_id") == table_id else ""
            print(f"- {item.get('name')} | {item.get('table_id')}{marker}")
        if table_id and not any(item.get("table_id") == table_id for item in items):
            print("Configured FEISHU_TABLE_ID was not found in visible tables.")
            return 2
        print("Feishu access check passed.")
        return 0
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        print(f"HTTP {exc.code}: {body}")
        if '"code":91402' in body:
            print(
                "Diagnosis: the app cannot see this Bitable app_token. "
                "Check that FEISHU_APP_TOKEN is copied from the current /base/ URL, "
                "the app is in the same Feishu organization, and the app has been added "
                "as an editable collaborator on the Bitable."
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
