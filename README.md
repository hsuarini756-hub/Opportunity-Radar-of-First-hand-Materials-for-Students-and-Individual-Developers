# Opportunity Radar

面向学生和个人开发者的低成本一手资料机会雷达。系统会从公开信息源和终端 AI Agent 中收集机会线索，筛选免费 AI/API token、学生福利、云资源、开发者活动、竞赛奖金、训练营补贴、新产品注册送额度等信息，并自动写入飞书多维表和飞书群机器人。

> 本项目只做信息收集、真实性验证、风险提示和结构化整理，不提供资金盘投入建议，不鼓励拉人头、押金项目、灰色套利或规避平台规则。

## Features

- 自动采集公开来源：Hacker News、GitHub、Product Hunt、GitHub Education、AI 厂商官网、RSS 等。
- AI 结构化筛选：按收益、成功率、时效、成本、风险进行评分。
- 飞书多维表写入：生成机会库，支持今日必做、AI资源、长期积累、高风险观察等视图。
- 远端去重：写入前读取飞书已有记录，按稳定 ID、原始链接、标题+来源平台去重。
- 飞书群机器人通知：新增机会成功写入后，自动推送到群聊，手机提醒更稳定。
- Hermes 双引擎：支持终端版 Hermes 深度搜索，自动生成 JSON、校验、导入飞书。
- 腾讯云函数部署：支持每天多次定时抓取，不依赖本地电脑。

## Architecture

```text
公开信息源
  -> scripts/opportunity_radar.py
  -> AI 评分与结构化
  -> 飞书多维表
  -> 飞书群机器人通知

终端 Hermes
  -> scripts/run_hermes_daily.py
  -> outputs/opportunity-radar/hermes/hermes_daily.json
  -> scripts/import_hermes_json.py
  -> 飞书多维表
  -> 飞书群机器人通知
```

## Repository Layout

```text
config/sources.example.json        信息源配置
prompts/                           Hermes 提示词
scripts/opportunity_radar.py       主采集、AI评分、飞书写入、群机器人通知
scripts/run_hermes_daily.py        终端 Hermes 一键深搜
scripts/import_hermes_json.py      Hermes JSON 校验与导入
scripts/check_feishu_access.py     飞书权限检查
scripts/send_feishu_bot_test.py    飞书群机器人测试
index.py                           腾讯云函数入口，处理方法 index.main_handler
run_hermes_pipeline.bat            Windows 本地 Hermes 全流程
.env.example                       环境变量模板
```

## Quick Start

1. 安装 Python 3.10+。
2. 复制环境变量模板：

```powershell
copy .env.example .env
```

3. 编辑 `.env`，填入 AI、飞书多维表和飞书群机器人配置：

```powershell
notepad .env
```

4. 检查飞书访问权限：

```powershell
python .\scripts\check_feishu_access.py
```

5. 本地运行公开源采集：

```powershell
python .\scripts\opportunity_radar.py --limit 5
```

6. 测试飞书群机器人：

```powershell
python .\scripts\send_feishu_bot_test.py
```

## Hermes Workflow

如果你使用终端版 Hermes，可以运行：

```powershell
.\run_hermes_pipeline.bat
```

它会自动完成：

```text
Hermes 深搜 -> JSON 提取与合并 -> 格式校验 -> 飞书去重写入 -> 群机器人通知
```

也可以拆开手动运行：

```powershell
.\run_hermes_daily.bat
.\validate_hermes_json.bat
.\import_hermes_to_feishu.bat
```

## Tencent SCF Deployment

上传到腾讯云函数时，代码包根目录必须包含：

```text
index.py
scripts/opportunity_radar.py
config/sources.example.json
```

处理方法：

```text
index.main_handler
```

推荐环境变量：

```text
AI_API_KEY
AI_API_BASE
AI_MODEL
FEISHU_APP_ID
FEISHU_APP_SECRET
FEISHU_APP_TOKEN
FEISHU_TABLE_ID
FEISHU_DATE_AS_TEXT
FEISHU_BOT_WEBHOOK
FEISHU_BOT_SECRET
RADAR_LIMIT
```

推荐触发器：

```text
0 10 8 * * * *
0 10 12 * * * *
0 10 20 * * * *
```

腾讯云 Cron 使用北京时间时，以上分别表示每天 08:10、12:10、20:10。

## Security Notes

- 不要提交 `.env`、日志、数据库、输出文件或云函数 zip 包。
- 公开仓库前请确认 `.gitignore` 生效。
- 如果曾经把 key 发到公开环境，建议在对应平台立刻重置 key。
- 飞书机器人建议使用签名校验，不建议使用 IP 白名单。
- 本项目的高风险项目只做预警，不进入“今日必做”。

## License

You can choose a license before publishing. MIT is a common default for small automation tools.
