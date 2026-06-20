#!/usr/bin/env python3
"""Collect opportunity signals, score them with AI, and write to Feishu Bitable.

The script is intentionally dependency-free so it can run on a cheap VPS,
Tencent Cloud Function, GitHub Actions, Windows Task Scheduler, or a local PC.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import email.utils
import hmac
import hashlib
import html
import json
import os
import re
import sqlite3
import sys
import textwrap
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any


ROOT = Path(os.environ.get("RADAR_ROOT", Path(__file__).resolve().parents[1])).resolve()
DATA_DIR = Path(os.environ.get("RADAR_DATA_DIR", ROOT / "data")).resolve()
OUTBOX_DIR = Path(
    os.environ.get("RADAR_OUTBOX_DIR", ROOT / "outputs" / "opportunity-radar" / "collector")
).resolve()
DEFAULT_CONFIG = ROOT / "config" / "sources.example.json"
DB_PATH = DATA_DIR / "opportunity_radar.sqlite3"


CATEGORIES = [
    "AI趋势",
    "免费Token",
    "新站福利",
    "学生资源",
    "开源项目",
    "副业/活动补贴",
    "空投/撸毛",
    "资金盘/高风险预警",
    "学习资料",
    "长期积累",
]


FEISHU_FIELDS = [
    "ID",
    "标题",
    "分类",
    "来源级别",
    "来源平台",
    "原始链接",
    "发布时间",
    "发现时间",
    "截止时间",
    "机会窗口",
    "可获得利益",
    "门槛",
    "行动步骤",
    "证据/截图",
    "需要账号",
    "KYC/实名",
    "押金/本金",
    "收益分",
    "成功率",
    "时效分",
    "成本分",
    "风险分",
    "综合分",
    "风险等级",
    "推荐视图",
    "状态",
    "AI摘要",
    "复查时间",
    "实际结果",
    "收益估值",
    "备注",
]


@dataclass
class Candidate:
    source_name: str
    source_tier: str
    source_type: str
    title: str
    url: str
    published_at: str
    discovered_at: str
    snippet: str
    fingerprint: str


def load_env(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ[key.strip()] = value.strip().strip('"').strip("'")


def http_get(url: str, headers: dict[str, str] | None = None, timeout: int = 25) -> str:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "OpportunityRadar/1.0 (+local student research)",
            "Accept": "text/html,application/rss+xml,application/json,*/*",
            **(headers or {}),
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = response.read()
        charset = response.headers.get_content_charset() or "utf-8"
        return data.decode(charset, errors="replace")


def normalize_text(text: str) -> str:
    text = html.unescape(text or "")
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def parse_date(value: str | None) -> str:
    if not value:
        return ""
    value = normalize_text(value)
    try:
        parsed = email.utils.parsedate_to_datetime(value)
        if parsed.tzinfo:
            parsed = parsed.astimezone(dt.timezone.utc).replace(tzinfo=None)
        return parsed.date().isoformat()
    except Exception:
        pass
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(value[: len(fmt)], fmt).date().isoformat()
        except Exception:
            continue
    return ""


def fingerprint(source: str, title: str, url: str) -> str:
    normalized = f"{source}|{title.lower().strip()}|{url.strip()}"
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]


def stable_record_id(source: Any, title: Any, url: Any) -> str:
    normalized_url = normalize_url(url)
    normalized_source = normalize_key(source)
    normalized_title = normalize_key(title)
    seed = normalized_url or f"{normalized_source}|{normalized_title}"
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:24]
    return f"OPP-{digest}"


def is_volatile_record_id(value: Any) -> bool:
    text = normalize_key(value).upper()
    if not text:
        return True
    return bool(
        re.fullmatch(r"AUTO-\d{8}-\d{3}", text)
        or re.fullmatch(r"HERMES-\d{3}", text)
        or re.fullmatch(r"LOCAL-.+-TEST", text)
    )


def ensure_stable_record_id(record: dict[str, Any]) -> dict[str, Any]:
    if not is_volatile_record_id(record.get("ID", "")):
        return record
    title = record.get("标题", "")
    source = record.get("来源平台", "")
    url = record.get("原始链接", "")
    if title or url:
        record["ID"] = stable_record_id(source, title, url)
    return record


def init_db() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS seen_items (
            fingerprint TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            url TEXT,
            source_name TEXT,
            first_seen TEXT NOT NULL,
            last_seen TEXT NOT NULL,
            sent_to_feishu INTEGER DEFAULT 0
        )
        """
    )
    conn.commit()
    return conn


def is_new(conn: sqlite3.Connection, item: Candidate) -> bool:
    now = dt.datetime.now().isoformat(timespec="seconds")
    row = conn.execute(
        "SELECT fingerprint FROM seen_items WHERE fingerprint = ?",
        (item.fingerprint,),
    ).fetchone()
    if row:
        conn.execute(
            "UPDATE seen_items SET last_seen = ? WHERE fingerprint = ?",
            (now, item.fingerprint),
        )
        conn.commit()
        return False
    conn.execute(
        """
        INSERT INTO seen_items (fingerprint, title, url, source_name, first_seen, last_seen)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (item.fingerprint, item.title, item.url, item.source_name, now, now),
    )
    conn.commit()
    return True


def collect_rss(source: dict[str, Any]) -> list[Candidate]:
    text = http_get(source["url"])
    root = ET.fromstring(text)
    now = dt.date.today().isoformat()
    items: list[Candidate] = []

    channel_items = root.findall(".//item")
    atom_entries = root.findall(".//{http://www.w3.org/2005/Atom}entry")

    for node in channel_items:
        title = normalize_text(node.findtext("title"))
        link = normalize_text(node.findtext("link"))
        published = parse_date(node.findtext("pubDate") or node.findtext("published"))
        desc = normalize_text(node.findtext("description") or node.findtext("summary"))
        if title:
            items.append(make_candidate(source, title, link, published, now, desc))

    for node in atom_entries:
        title = normalize_text(node.findtext("{http://www.w3.org/2005/Atom}title"))
        link = ""
        for link_node in node.findall("{http://www.w3.org/2005/Atom}link"):
            if link_node.attrib.get("href"):
                link = link_node.attrib["href"]
                break
        published = parse_date(
            node.findtext("{http://www.w3.org/2005/Atom}published")
            or node.findtext("{http://www.w3.org/2005/Atom}updated")
        )
        desc = normalize_text(
            node.findtext("{http://www.w3.org/2005/Atom}summary")
            or node.findtext("{http://www.w3.org/2005/Atom}content")
        )
        if title:
            items.append(make_candidate(source, title, link, published, now, desc))

    return items[:30]


def collect_hn_algolia(source: dict[str, Any]) -> list[Candidate]:
    query = urllib.parse.quote(source.get("query", "AI OR LLM"))
    url = f"https://hn.algolia.com/api/v1/search_by_date?query={query}&tags=story&hitsPerPage=30"
    payload = json.loads(http_get(url, headers={"Accept": "application/json"}))
    now = dt.date.today().isoformat()
    items: list[Candidate] = []
    for hit in payload.get("hits", []):
        title = normalize_text(hit.get("title") or hit.get("story_title") or "")
        link = hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}"
        published = parse_date(hit.get("created_at"))
        snippet = f"HN points: {hit.get('points', 0)}, comments: {hit.get('num_comments', 0)}"
        if title:
            items.append(make_candidate(source, title, link, published, now, snippet))
    return items


def collect_github_search(source: dict[str, Any]) -> list[Candidate]:
    days_back = int(source.get("days_back", 14))
    since = (dt.date.today() - dt.timedelta(days=days_back)).isoformat()
    query_text = f"{source.get('query', 'AI LLM agent')} created:>={since}"
    params = urllib.parse.urlencode({
        "q": query_text,
        "sort": "stars",
        "order": "desc",
        "per_page": "20",
    })
    url = f"https://api.github.com/search/repositories?{params}"
    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    payload = json.loads(http_get(url, headers=headers))
    now = dt.date.today().isoformat()
    items: list[Candidate] = []
    for repo in payload.get("items", []):
        title = normalize_text(repo.get("full_name", ""))
        link = repo.get("html_url", "")
        published = parse_date(repo.get("created_at"))
        desc = normalize_text(repo.get("description", ""))
        snippet = f"{desc} Stars: {repo.get('stargazers_count', 0)}, language: {repo.get('language')}"
        if title:
            items.append(make_candidate(source, title, link, published, now, snippet))
    return items


def collect_web_page(source: dict[str, Any]) -> list[Candidate]:
    text = http_get(source["url"])
    title_match = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S)
    title = normalize_text(title_match.group(1) if title_match else source["name"])
    body = normalize_text(text)
    snippet = body[:1000]
    now = dt.date.today().isoformat()
    return [make_candidate(source, title, source["url"], "", now, snippet)]


def make_candidate(
    source: dict[str, Any],
    title: str,
    url: str,
    published: str,
    discovered: str,
    snippet: str,
) -> Candidate:
    title = normalize_text(title)[:180]
    url = url.strip()
    return Candidate(
        source_name=source.get("name", ""),
        source_tier=source.get("tier", "B"),
        source_type=source.get("type", ""),
        title=title,
        url=url,
        published_at=published,
        discovered_at=discovered,
        snippet=normalize_text(snippet)[:1600],
        fingerprint=fingerprint(source.get("name", ""), title, url),
    )


def keyword_filter(items: list[Candidate], keywords: list[str]) -> list[Candidate]:
    if not keywords:
        return items
    lowered_keywords = [kw.lower() for kw in keywords if kw.strip()]
    kept = []
    for item in items:
        haystack = f"{item.title} {item.snippet} {item.url}".lower()
        if any(kw in haystack for kw in lowered_keywords):
            kept.append(item)
    return kept


def collect_all(config: dict[str, Any]) -> list[Candidate]:
    collectors = {
        "rss": collect_rss,
        "hn_algolia": collect_hn_algolia,
        "github_search": collect_github_search,
        "web_page": collect_web_page,
    }
    all_items: list[Candidate] = []
    for source in config.get("sources", []):
        source_type = source.get("type")
        collector = collectors.get(source_type)
        if not collector:
            print(f"[skip] unsupported source type: {source_type} ({source.get('name')})", file=sys.stderr)
            continue
        try:
            items = collector(source)
            all_items.extend(items)
            print(f"[ok] {source.get('name')}: {len(items)} candidates")
            time.sleep(0.4)
        except Exception as exc:
            print(f"[warn] {source.get('name')} failed: {exc}", file=sys.stderr)
    return keyword_filter(all_items, config.get("keywords", []))


def fallback_score(item: Candidate, index: int) -> dict[str, Any]:
    text = f"{item.title} {item.snippet}".lower()
    category = "AI趋势"
    if any(k in text for k in ["student", "学生", "education", "github education"]):
        category = "学生资源"
    elif any(k in text for k in ["credit", "token", "free", "免费", "额度"]):
        category = "免费Token"
    elif any(k in text for k in ["github", "open source", "开源"]):
        category = "开源项目"
    elif any(k in text for k in ["airdrop", "空投", "返利", "拉人头", "押金", "资金盘"]):
        category = "资金盘/高风险预警"

    risk_score = 8 if category == "资金盘/高风险预警" else 4
    benefit_score = 8 if category in {"免费Token", "学生资源"} else 6
    success_rate = 7 if item.source_tier == "A" else 5
    time_score = 7 if item.published_at == dt.date.today().isoformat() else 4
    cost_score = 2 if category in {"免费Token", "学生资源", "开源项目"} else 5
    total = round(
        benefit_score * 0.30
        + success_rate * 0.25
        + time_score * 0.20
        + (10 - cost_score) * 0.15
        + (10 - risk_score) * 0.10,
        1,
    )
    risk_level = "极高" if risk_score >= 8 else "中" if risk_score >= 4 else "低"
    recommended_view = "高风险观察" if risk_score >= 8 else "AI资源"
    return {
        "ID": stable_record_id(item.source_name, item.title, item.url),
        "标题": item.title,
        "分类": category,
        "来源级别": item.source_tier,
        "来源平台": item.source_name,
        "原始链接": item.url,
        "发布时间": item.published_at,
        "发现时间": item.discovered_at,
        "截止时间": "",
        "机会窗口": "待验证",
        "可获得利益": "待 AI 或人工确认",
        "门槛": "待验证",
        "行动步骤": "打开原始链接，确认是否仍有效；保留截图或官方证据。",
        "证据/截图": item.snippet[:300],
        "需要账号": "不明",
        "KYC/实名": "不明",
        "押金/本金": "不明",
        "收益分": benefit_score,
        "成功率": success_rate,
        "时效分": time_score,
        "成本分": cost_score,
        "风险分": risk_score,
        "综合分": total,
        "风险等级": risk_level,
        "推荐视图": recommended_view,
        "状态": "待验证",
        "AI摘要": item.snippet[:500],
        "复查时间": "",
        "实际结果": "",
        "收益估值": "",
        "备注": f"自动采集指纹: {item.fingerprint}",
    }


def ai_prompt(items: list[Candidate]) -> str:
    candidate_json = json.dumps([asdict(i) for i in items], ensure_ascii=False, indent=2)
    return f"""
你是我的一手资料机会雷达。请从候选消息中筛选真正值得进入飞书机会库的条目。

目标用户：大专生，预算每月 20-50 元，每天最多 1 小时。
优先级：免费 AI token/API 额度、学生福利、云资源、开发者活动、竞赛奖金、训练营补贴、新产品注册送额度、开源项目。
风险边界：资金盘、押金项目、拉人头项目、风险分>=8 的项目不能进入“今日必做”，只能进入“高风险观察”。

请只输出 JSON 数组，不要输出解释。每个对象必须包含这些字段，字段名必须完全一致：
{json.dumps(FEISHU_FIELDS, ensure_ascii=False)}

评分规则：
综合分 = 收益分*30% + 成功率*25% + 时效分*20% + (10-成本分)*15% + (10-风险分)*10%。
收益分、成功率、时效分、成本分、风险分均为 1-10；成本分/风险分越高代表越差。
推荐视图只能是：今日必做、AI资源、长期积累、高风险观察、候选池。
分类只能是：{", ".join(CATEGORIES)}。
需要账号、KYC/实名、押金/本金只能是：是、否、可能、不明。
状态默认填：待验证。
如果证据不足，可放入“候选池”，但必须保留原始链接。

候选消息：
{candidate_json}
""".strip()


def call_ai(items: list[Candidate]) -> list[dict[str, Any]]:
    api_key = os.environ.get("AI_API_KEY")
    api_base = os.environ.get("AI_API_BASE", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("AI_MODEL", "gpt-4.1-mini")
    if not api_key:
        raise RuntimeError("AI_API_KEY is not set")

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You output strict JSON only."},
            {"role": "user", "content": ai_prompt(items)},
        ],
        "temperature": 0.1,
    }
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        f"{api_base}/chat/completions",
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        data = json.loads(response.read().decode("utf-8"))
    content = data["choices"][0]["message"]["content"].strip()
    content = re.sub(r"^```json\s*|\s*```$", "", content, flags=re.I | re.S).strip()
    parsed = json.loads(content)
    if not isinstance(parsed, list):
        raise ValueError("AI response is not a JSON array")
    return [normalize_record(record) for record in parsed]


def normalize_record(record: dict[str, Any]) -> dict[str, Any]:
    normalized = {field: record.get(field, "") for field in FEISHU_FIELDS}
    for field in ["收益分", "成功率", "时效分", "成本分", "风险分", "综合分", "收益估值"]:
        value = normalized.get(field)
        if value == "" or value is None:
            continue
        try:
            normalized[field] = float(value)
        except Exception:
            normalized[field] = ""
    return normalized


def feishu_tenant_token() -> str:
    app_id = os.environ["FEISHU_APP_ID"]
    app_secret = os.environ["FEISHU_APP_SECRET"]
    payload = json.dumps({"app_id": app_id, "app_secret": app_secret}).encode("utf-8")
    request = urllib.request.Request(
        "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))
    if data.get("code") != 0:
        raise RuntimeError(f"Feishu auth failed: {data}")
    return data["tenant_access_token"]


def date_to_feishu(value: Any) -> Any:
    if not value or os.environ.get("FEISHU_DATE_AS_TEXT") == "1":
        return value
    if isinstance(value, (int, float)):
        return value
    text = str(value).strip()
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", text):
        return value
    local_date = dt.datetime.strptime(text, "%Y-%m-%d")
    return int(local_date.timestamp() * 1000)


def write_feishu(records: list[dict[str, Any]]) -> None:
    required = ["FEISHU_APP_ID", "FEISHU_APP_SECRET", "FEISHU_APP_TOKEN", "FEISHU_TABLE_ID"]
    missing = [key for key in required if not os.environ.get(key)]
    if missing:
        raise RuntimeError(f"Missing Feishu env vars: {', '.join(missing)}")

    records = [ensure_stable_record_id(record) for record in records]
    print_record_summary(records)
    token = feishu_tenant_token()
    app_token = os.environ["FEISHU_APP_TOKEN"]
    table_id = os.environ["FEISHU_TABLE_ID"]
    field_meta = get_feishu_field_meta(token, app_token, table_id)
    records = filter_existing_feishu_records(token, app_token, table_id, field_meta, records)
    if not records:
        print("[ok] no new Feishu records after remote duplicate check")
        return
    url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records/batch_create"
    payload_records = []
    for record in records:
        fields = {}
        for key, value in record.items():
            if value in ("", None):
                continue
            actual_name = resolve_feishu_field_name(key, field_meta)
            if not actual_name:
                continue
            fields[actual_name] = convert_feishu_value(value, field_meta[actual_name])
        payload_records.append({"fields": fields})

    for i in range(0, len(payload_records), 100):
        chunk = payload_records[i : i + 100]
        payload = json.dumps({"records": chunk}, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json; charset=utf-8",
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=45) as response:
            data = json.loads(response.read().decode("utf-8"))
        if data.get("code") != 0:
            raise RuntimeError(f"Feishu write failed: {data}")
        print(f"[ok] wrote {len(chunk)} records to Feishu")
    send_feishu_bot_summary(records)


def send_feishu_bot_summary(records: list[dict[str, Any]]) -> None:
    webhook = os.environ.get("FEISHU_BOT_WEBHOOK", "").strip()
    if not webhook or not records:
        return

    text = build_feishu_bot_text(records)
    payload: dict[str, Any] = {
        "msg_type": "text",
        "content": {"text": text},
    }
    secret = os.environ.get("FEISHU_BOT_SECRET", "").strip()
    if secret:
        timestamp = str(int(time.time()))
        sign_text = f"{timestamp}\n{secret}".encode("utf-8")
        sign = base64.b64encode(
            hmac.new(sign_text, b"", digestmod=hashlib.sha256).digest()
        ).decode("utf-8")
        payload["timestamp"] = timestamp
        payload["sign"] = sign

    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        webhook,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.loads(response.read().decode("utf-8"))
        if data.get("StatusCode") not in (0, None) or data.get("code") not in (0, None):
            print(f"[warn] Feishu bot notification may have failed: {data}", file=sys.stderr)
        else:
            print(f"[ok] sent Feishu bot notification for {len(records)} records")
    except Exception as exc:
        print(f"[warn] Feishu bot notification failed: {exc}", file=sys.stderr)


def build_feishu_bot_text(records: list[dict[str, Any]]) -> str:
    at_all = os.environ.get("FEISHU_BOT_AT_ALL", "").strip() in {"1", "true", "TRUE", "yes", "YES"}
    lines = []
    if at_all:
        lines.append('<at user_id="all">所有人</at>')
    lines.append(f"机会雷达新增 {len(records)} 条")
    lines.append(dt.datetime.now().strftime("%Y-%m-%d %H:%M"))
    lines.append("")
    for index, record in enumerate(records[:8], start=1):
        title = feishu_value_to_text(record.get("标题", "")).strip() or "未命名机会"
        view = feishu_value_to_text(record.get("推荐视图", "")).strip() or "候选池"
        risk = feishu_value_to_text(record.get("风险等级", "")).strip() or "未评估"
        benefit = feishu_value_to_text(record.get("可获得利益", "")).strip()
        url = feishu_value_to_text(record.get("原始链接", "")).strip()
        lines.append(f"{index}. [{view}/{risk}] {title}")
        if benefit:
            lines.append(f"收益：{shorten_text(benefit, 80)}")
        if url:
            lines.append(f"链接：{url}")
    if len(records) > 8:
        lines.append(f"... 还有 {len(records) - 8} 条已写入飞书")
    return "\n".join(lines)


def shorten_text(text: str, limit: int) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


def filter_existing_feishu_records(
    token: str,
    app_token: str,
    table_id: str,
    field_meta: dict[str, dict[str, Any]],
    records: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    existing_ids, existing_urls, existing_title_sources = get_existing_feishu_keys(
        token, app_token, table_id, field_meta
    )
    kept: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    seen_urls: set[str] = set()
    seen_title_sources: set[tuple[str, str]] = set()

    for record in records:
        record_id = normalize_key(record.get("ID", ""))
        url = normalize_url(record.get("原始链接", ""))
        title_source = (
            normalize_key(record.get("标题", "")),
            normalize_key(record.get("来源平台", "")),
        )

        duplicate_reason = ""
        if record_id and (record_id in existing_ids or record_id in seen_ids):
            duplicate_reason = f"ID={record.get('ID')}"
        elif url and (url in existing_urls or url in seen_urls):
            duplicate_reason = f"URL={record.get('原始链接')}"
        elif all(title_source) and (
            title_source in existing_title_sources or title_source in seen_title_sources
        ):
            duplicate_reason = f"title/source={record.get('标题')} / {record.get('来源平台')}"

        if duplicate_reason:
            print(f"[skip] duplicate Feishu record: {duplicate_reason}")
            continue

        kept.append(record)
        if record_id:
            seen_ids.add(record_id)
        if url:
            seen_urls.add(url)
        if all(title_source):
            seen_title_sources.add(title_source)

    print(f"[summary] duplicate check kept={len(kept)} skipped={len(records) - len(kept)}")
    return kept


def get_existing_feishu_keys(
    token: str,
    app_token: str,
    table_id: str,
    field_meta: dict[str, dict[str, Any]],
) -> tuple[set[str], set[str], set[tuple[str, str]]]:
    id_field = resolve_feishu_field_name("ID", field_meta)
    url_field = resolve_feishu_field_name("原始链接", field_meta)
    title_field = resolve_feishu_field_name("标题", field_meta)
    source_field = resolve_feishu_field_name("来源平台", field_meta)
    wanted_fields = [field for field in [id_field, url_field, title_field, source_field] if field]

    existing_ids: set[str] = set()
    existing_urls: set[str] = set()
    existing_title_sources: set[tuple[str, str]] = set()
    page_token = ""

    while True:
        params = {
            "page_size": "500",
        }
        if page_token:
            params["page_token"] = page_token
        if wanted_fields:
            params["field_names"] = json.dumps(wanted_fields, ensure_ascii=False)
        query = urllib.parse.urlencode(params)
        url = (
            f"https://open.feishu.cn/open-apis/bitable/v1/apps/{app_token}"
            f"/tables/{table_id}/records?{query}"
        )
        request = urllib.request.Request(
            url,
            headers={"Authorization": f"Bearer {token}"},
            method="GET",
        )
        with urllib.request.urlopen(request, timeout=45) as response:
            data = json.loads(response.read().decode("utf-8"))
        if data.get("code") != 0:
            raise RuntimeError(f"Feishu list records failed: {data}")

        for item in data.get("data", {}).get("items", []) or []:
            fields = item.get("fields", {}) or {}
            record_id = normalize_key(fields.get(id_field, "")) if id_field else ""
            record_url = normalize_url(fields.get(url_field, "")) if url_field else ""
            title = normalize_key(fields.get(title_field, "")) if title_field else ""
            source = normalize_key(fields.get(source_field, "")) if source_field else ""
            if record_id:
                existing_ids.add(record_id)
            if record_url:
                existing_urls.add(record_url)
            if title and source:
                existing_title_sources.add((title, source))

        if not data.get("data", {}).get("has_more"):
            break
        page_token = data.get("data", {}).get("page_token", "")
        if not page_token:
            break

    print(
        "[summary] existing Feishu keys: "
        f"ids={len(existing_ids)} urls={len(existing_urls)} title_sources={len(existing_title_sources)}"
    )
    return existing_ids, existing_urls, existing_title_sources


def feishu_value_to_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return " ".join(feishu_value_to_text(item) for item in value if item is not None).strip()
    if isinstance(value, dict):
        for key in ("link", "url", "text", "name", "value"):
            if value.get(key):
                return feishu_value_to_text(value.get(key))
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


def normalize_key(value: Any) -> str:
    text = feishu_value_to_text(value)
    return re.sub(r"\s+", " ", text).strip().lower()


def normalize_url(value: Any) -> str:
    text = feishu_value_to_text(value).strip()
    if not text:
        return ""
    try:
        parsed = urllib.parse.urlsplit(text)
        scheme = parsed.scheme.lower()
        netloc = parsed.netloc.lower()
        path = parsed.path.rstrip("/")
        query_pairs = [
            (k, v)
            for k, v in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
            if not k.lower().startswith("utm_")
        ]
        query = urllib.parse.urlencode(query_pairs, doseq=True)
        return urllib.parse.urlunsplit((scheme, netloc, path, query, ""))
    except Exception:
        return text.lower()


def print_record_summary(records: list[dict[str, Any]]) -> None:
    print("[summary] records prepared for Feishu:")
    for index, record in enumerate(records, start=1):
        title = str(record.get("标题", ""))[:60]
        view = record.get("推荐视图", "")
        status = record.get("状态", "")
        score = record.get("综合分", "")
        risk = record.get("风险等级", "")
        print(f"  {index}. view={view} status={status} score={score} risk={risk} title={title}")


def get_feishu_field_meta(token: str, app_token: str, table_id: str) -> dict[str, dict[str, Any]]:
    url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/fields?page_size=100"
    request = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {token}"},
        method="GET",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))
    if data.get("code") != 0:
        raise RuntimeError(f"Feishu field metadata failed: {data}")
    return {
        item["field_name"]: item
        for item in data.get("data", {}).get("items", [])
        if item.get("field_name")
    }


def resolve_feishu_field_name(name: str, field_meta: dict[str, dict[str, Any]]) -> str | None:
    if name in field_meta:
        return name
    slash_to_pipe = name.replace("/", "|")
    if slash_to_pipe in field_meta:
        return slash_to_pipe
    pipe_to_slash = name.replace("|", "/")
    if pipe_to_slash in field_meta:
        return pipe_to_slash
    return None


def convert_feishu_value(value: Any, meta: dict[str, Any]) -> Any:
    field_type = meta.get("type")
    ui_type = meta.get("ui_type")
    if field_type == 5 or ui_type == "DateTime":
        return date_to_feishu(value)
    if field_type == 2 or ui_type == "Number":
        try:
            return float(value)
        except Exception:
            return value
    if field_type == 1 or ui_type in {"Text", "Barcode"}:
        if isinstance(value, (dict, list)):
            return json.dumps(value, ensure_ascii=False)
        return str(value)
    return value


def save_outbox(name: str, data: Any) -> Path:
    OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTBOX_DIR / name
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def write_prompt_file(items: list[Candidate]) -> Path:
    OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTBOX_DIR / "manual_ai_prompt.txt"
    path.write_text(ai_prompt(items), encoding="utf-8")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description="Opportunity radar collector")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG), help="Path to sources JSON")
    parser.add_argument("--env", default=str(ROOT / ".env"), help="Path to .env file")
    parser.add_argument("--limit", type=int, default=30, help="Max new candidates passed to AI")
    parser.add_argument("--no-ai", action="store_true", help="Skip AI and use conservative local scoring")
    parser.add_argument("--no-feishu", action="store_true", help="Do not write records to Feishu")
    parser.add_argument("--ignore-seen", action="store_true", help="Reprocess collected candidates for testing")
    args = parser.parse_args()

    load_env(Path(args.env))
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    conn = init_db()

    collected = collect_all(config)
    if args.ignore_seen:
        new_items = collected
    else:
        new_items = [item for item in collected if is_new(conn, item)]
    new_items = new_items[: args.limit]
    print(f"[summary] collected={len(collected)} new={len(new_items)}")

    save_outbox("latest_candidates.json", [asdict(i) for i in new_items])
    write_prompt_file(new_items)

    if not new_items:
        return 0

    try:
        if args.no_ai:
            records = [fallback_score(item, i + 1) for i, item in enumerate(new_items)]
        else:
            records = call_ai(new_items)
    except Exception as exc:
        print(f"[warn] AI failed, using fallback scoring: {exc}", file=sys.stderr)
        records = [fallback_score(item, i + 1) for i, item in enumerate(new_items)]

    records = [record for record in records if record.get("标题") and record.get("原始链接")]
    outbox_path = save_outbox("latest_feishu_records.json", records)
    print(f"[ok] prepared {len(records)} Feishu records: {outbox_path}")

    if args.no_feishu:
        return 0
    write_feishu(records)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        print(f"[error] HTTP {exc.code}: {detail}", file=sys.stderr)
        raise SystemExit(1)
    except Exception as exc:
        print(f"[error] {exc}", file=sys.stderr)
        raise SystemExit(1)
