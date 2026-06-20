#!/usr/bin/env python3
"""Send a test message to the Feishu custom bot webhook."""

from __future__ import annotations

import sys
from pathlib import Path

from opportunity_radar import load_env, send_feishu_bot_summary


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    load_env(ROOT / ".env")
    send_feishu_bot_summary(
        [
            {
                "标题": "飞书群机器人测试消息",
                "推荐视图": "系统测试",
                "风险等级": "低",
                "可获得利益": "如果你在手机飞书群里看到这条消息，说明机器人通知已接通。",
                "原始链接": "https://www.feishu.cn/",
            }
        ]
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"[error] {exc}", file=sys.stderr)
        raise SystemExit(1)
