#!/usr/bin/env python3
"""Run terminal Hermes for the daily opportunity radar task.

This script calls `hermes -z`, captures the final response, validates that it is
JSON, and writes it to outputs/opportunity-radar/hermes/hermes_daily.json.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SYSTEM_PROMPT = ROOT / "prompts" / "hermes_system_prompt.md"
DAILY_PROMPT = ROOT / "prompts" / "hermes_daily_task.md"
OUTPUT_DIR = ROOT / "outputs" / "opportunity-radar" / "hermes"
OUTPUT_JSON = OUTPUT_DIR / "hermes_daily.json"
RAW_OUTPUT = OUTPUT_DIR / "hermes_daily.raw.txt"


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()


def extract_json_array(text: str) -> list[dict]:
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.I | re.S).strip()
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        return extract_json_fragments(cleaned)
    if isinstance(parsed, dict):
        return [parsed]
    if not isinstance(parsed, list):
        raise ValueError("Hermes output is not a JSON array")
    return [item for item in parsed if isinstance(item, dict)]


def extract_json_fragments(text: str) -> list[dict]:
    """Merge JSON fragments when Hermes prints multiple arrays or adds prose."""
    decoder = json.JSONDecoder()
    records: list[dict] = []
    index = 0
    while index < len(text):
        candidates = [pos for pos in (text.find("[", index), text.find("{", index)) if pos != -1]
        if not candidates:
            break
        start = min(candidates)
        try:
            parsed, end = decoder.raw_decode(text[start:])
        except json.JSONDecodeError:
            index = start + 1
            continue
        if isinstance(parsed, list):
            records.extend(item for item in parsed if isinstance(item, dict))
        elif isinstance(parsed, dict):
            records.append(parsed)
        index = start + end
    if not records:
        raise ValueError("No JSON records found in Hermes output")
    return records


def build_prompt(max_records: int) -> str:
    today = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    return f"""
今天时间：{today}

下面是你的系统规则，请严格遵守：

{read_text(SYSTEM_PROMPT)}

下面是今天要执行的任务：

{read_text(DAILY_PROMPT)}

本次终端执行要求：

1. 请使用联网搜索和网页浏览能力查找今天最新机会。
2. 最多输出 {max_records} 条，宁缺毋滥。
3. 优先官方来源、原始链接、可验证证据。
4. 资金盘、押金、拉人头、KYC 高风险项目只能进入“高风险观察”，不能进入“今日必做”。
5. 最终回答只能是合法 JSON 数组。
6. 不要 Markdown，不要解释，不要代码块，不要在 JSON 前后添加任何文字。
7. 每条记录必须尽量包含：标题、分类、来源级别、来源平台、原始链接、发布时间、发现时间、可获得利益、门槛、行动步骤、证据/截图、需要账号、KYC/实名、押金/本金、收益分、成功率、时效分、成本分、风险分、综合分、风险等级、推荐视图、状态、AI摘要、备注。
""".strip()


def main() -> int:
    parser = argparse.ArgumentParser(description="Run terminal Hermes daily opportunity radar")
    parser.add_argument("--max-records", type=int, default=8, help="Maximum Hermes records")
    parser.add_argument("--model", default="", help="Optional Hermes model override")
    parser.add_argument("--provider", default="", help="Optional Hermes provider override")
    parser.add_argument(
        "--from-raw",
        action="store_true",
        help="Parse the existing raw Hermes output instead of running Hermes again",
    )
    parser.add_argument(
        "--toolsets",
        default=os.environ.get("HERMES_TOOLSETS", "web,browser"),
        help="Hermes toolsets to enable for this run",
    )
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if args.from_raw:
        if not RAW_OUTPUT.exists():
            print(f"[error] raw output not found: {RAW_OUTPUT}", file=sys.stderr)
            return 1
        try:
            records = extract_json_array(RAW_OUTPUT.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"[error] raw Hermes output is not valid JSON: {exc}", file=sys.stderr)
            print(f"[saved] raw output: {RAW_OUTPUT}")
            return 1
        if len(records) > args.max_records:
            print(f"[warn] Hermes returned {len(records)} records, keeping first {args.max_records}")
            records = records[: args.max_records]
        OUTPUT_JSON.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[ok] wrote {len(records)} Hermes records: {OUTPUT_JSON}")
        print("[next] run: .\\validate_hermes_json.bat")
        print("[next] then: .\\import_hermes_to_feishu.bat")
        return 0

    prompt = build_prompt(args.max_records)

    cmd = ["hermes"]
    if args.model:
        cmd.extend(["--model", args.model])
    if args.provider:
        cmd.extend(["--provider", args.provider])
    if args.toolsets:
        cmd.extend(["--toolsets", args.toolsets])
    cmd.extend(["-z", prompt])

    print("[run] starting Hermes terminal search...")
    print(f"[run] toolsets={args.toolsets or '(default)'} max_records={args.max_records}")
    result = subprocess.run(
        cmd,
        cwd=str(ROOT),
        text=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=900,
    )

    RAW_OUTPUT.write_text(result.stdout, encoding="utf-8")
    if result.stderr.strip():
        (OUTPUT_DIR / "hermes_daily.stderr.txt").write_text(result.stderr, encoding="utf-8")

    if result.returncode != 0:
        print("[error] Hermes run failed", file=sys.stderr)
        print(result.stderr[-2000:], file=sys.stderr)
        print(f"[saved] raw stdout: {RAW_OUTPUT}")
        return result.returncode

    try:
        records = extract_json_array(result.stdout)
    except Exception as exc:
        print(f"[error] Hermes output is not valid JSON: {exc}", file=sys.stderr)
        print(f"[saved] raw output: {RAW_OUTPUT}")
        return 1
    if len(records) > args.max_records:
        print(f"[warn] Hermes returned {len(records)} records, keeping first {args.max_records}")
        records = records[: args.max_records]

    OUTPUT_JSON.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[ok] wrote {len(records)} Hermes records: {OUTPUT_JSON}")
    print("[next] run: .\\validate_hermes_json.bat")
    print("[next] then: .\\import_hermes_to_feishu.bat")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
