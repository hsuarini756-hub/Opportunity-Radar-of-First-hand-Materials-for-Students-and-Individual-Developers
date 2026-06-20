#!/usr/bin/env python3
"""Write one harmless Feishu record that should trigger the 今日必做 automation."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from opportunity_radar import load_env, write_feishu


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    load_env(ROOT / ".env")
    today = dt.date.today().isoformat()
    record = {
        "ID": f"TEST-{dt.datetime.now().strftime('%Y%m%d%H%M%S')}",
        "标题": "今日必做自动化测试记录",
        "分类": "免费Token",
        "来源级别": "A",
        "来源平台": "系统测试",
        "原始链接": "https://example.com/test-notification",
        "发布时间": today,
        "发现时间": today,
        "截止时间": today,
        "机会窗口": "测试用，收到消息后可删除",
        "可获得利益": "测试手机和电脑飞书是否会收到通知",
        "门槛": "无",
        "行动步骤": "如果收到这条消息，说明今日必做自动化已生效；随后删除这条测试记录。",
        "证据/截图": "系统测试",
        "需要账号": "否",
        "KYC/实名": "否",
        "押金/本金": "否",
        "收益分": 9,
        "成功率": 10,
        "时效分": 10,
        "成本分": 1,
        "风险分": 1,
        "综合分": 9.5,
        "风险等级": "低",
        "推荐视图": "今日必做",
        "状态": "待行动",
        "AI摘要": "这是一条自动化触发测试记录，不是真实机会。",
        "复查时间": today,
        "实际结果": "",
        "收益估值": 0,
        "备注": "测试记录，确认推送后删除",
    }
    write_feishu([record])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
