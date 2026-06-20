#!/usr/bin/env python3
"""Validate Hermes JSON output and optionally write it to Feishu Bitable."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from opportunity_radar import (
    FEISHU_FIELDS,
    OUTBOX_DIR,
    ensure_stable_record_id,
    load_env,
    normalize_record,
    write_feishu,
)


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "outputs" / "opportunity-radar" / "hermes" / "hermes_daily.json"


def read_json_maybe_markdown(path: Path) -> Any:
    text = path.read_text(encoding="utf-8-sig").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I | re.S).strip()
    return json.loads(text)


def dedupe(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    deduped: list[dict[str, Any]] = []
    for record in records:
        title = str(record.get("标题", "")).strip().lower()
        url = str(record.get("原始链接", "")).strip().lower()
        key = url or title
        if not key or key in seen:
            continue
        seen.add(key)
        deduped.append(record)
    return deduped


def validate(records: list[dict[str, Any]]) -> list[str]:
    warnings: list[str] = []
    for index, record in enumerate(records, start=1):
        if not record.get("标题"):
            warnings.append(f"第 {index} 条缺少标题")
        if not record.get("原始链接") and record.get("推荐视图") == "今日必做":
            warnings.append(f"第 {index} 条是今日必做但缺少原始链接")
        if record.get("推荐视图") == "今日必做" and record.get("风险等级") in {"高", "极高"}:
            warnings.append(f"第 {index} 条高风险但进入今日必做")
        risk_score = record.get("风险分")
        try:
            if float(risk_score) >= 8 and record.get("推荐视图") == "今日必做":
                warnings.append(f"第 {index} 条风险分>=8但进入今日必做")
        except Exception:
            pass
    return warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Import Hermes JSON output into Feishu")
    parser.add_argument("--input", default=str(DEFAULT_INPUT), help="Hermes JSON file")
    parser.add_argument("--env", default=str(ROOT / ".env"), help="Path to .env file")
    parser.add_argument("--no-feishu", action="store_true", help="Validate only, do not write to Feishu")
    parser.add_argument("--max-records", type=int, default=10, help="Maximum records to import")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"[error] input file not found: {input_path}", file=sys.stderr)
        return 1

    load_env(Path(args.env))
    payload = read_json_maybe_markdown(input_path)
    if not isinstance(payload, list):
        print("[error] Hermes output must be a JSON array", file=sys.stderr)
        return 1

    normalized = [normalize_record(record) for record in payload if isinstance(record, dict)]
    normalized = dedupe(normalized)[: args.max_records]

    for i, record in enumerate(normalized, start=1):
        if not record.get("ID"):
            record["ID"] = f"HERMES-{i:03d}"
        ensure_stable_record_id(record)
        if not record.get("状态"):
            record["状态"] = "待验证"
        for field in FEISHU_FIELDS:
            record.setdefault(field, "")

    OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTBOX_DIR / "latest_hermes_records.json"
    out_path.write_text(json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8")

    warnings = validate(normalized)
    print(f"[ok] parsed {len(normalized)} Hermes records")
    print(f"[ok] normalized output: {out_path}")
    if warnings:
        print("[warn] validation warnings:")
        for warning in warnings:
            print(f"  - {warning}")

    if args.no_feishu:
        print("[ok] --no-feishu set, not writing to Feishu")
        return 0

    write_feishu(normalized)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
