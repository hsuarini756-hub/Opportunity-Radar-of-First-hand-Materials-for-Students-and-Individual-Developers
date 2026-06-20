import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, "..");
const outputDir = path.join(rootDir, "outputs", "opportunity-radar");
const outputPath = path.join(outputDir, "飞书导入专用-一手资料机会雷达.xlsx");

await fs.mkdir(outputDir, { recursive: true });

const workbook = Workbook.create();
const headerFill = "#0F766E";
const headerFont = "#FFFFFF";
const border = "#CBD5E1";

function setupSheet(sheet, headerRange, bodyRange) {
  sheet.showGridLines = false;
  sheet.freezePanes.freezeRows(1);
  sheet.getRange(headerRange).format = {
    fill: headerFill,
    font: { bold: true, color: headerFont },
    horizontalAlignment: "center",
    verticalAlignment: "middle",
    wrapText: true,
    borders: { preset: "all", style: "thin", color: border },
  };
  sheet.getRange(bodyRange).format = {
    verticalAlignment: "top",
    wrapText: true,
    borders: { preset: "all", style: "thin", color: border },
  };
}

const opportunityHeaders = [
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
];

const opportunityRows = [
  [
    "OPP-0001",
    "GitHub Student Developer Pack",
    "学生资源",
    "A",
    "GitHub Education",
    "https://education.github.com/pack",
    new Date("2026-06-01"),
    new Date("2026-06-20"),
    "",
    "长期有效",
    "学生开发者工具包、云资源、课程权益",
    "需要学生邮箱或学籍证明",
    "提交学生认证，认证通过后逐项领取权益",
    "官方页面",
    "是",
    "是",
    "否",
    9,
    8,
    5,
    3,
    2,
    7.1,
    "低",
    "AI资源",
    "待行动",
    "官方长期学生权益，适合先完成认证。",
    "",
    "",
    "",
    "",
  ],
  [
    "OPP-0002",
    "Product Hunt 新 AI 工具注册送额度",
    "免费Token",
    "A",
    "Product Hunt",
    "https://www.producthunt.com/topics/artificial-intelligence",
    new Date("2026-06-20"),
    new Date("2026-06-20"),
    new Date("2026-06-23"),
    "72小时内",
    "可能获得免费额度或内测资格",
    "邮箱/Google账号",
    "进入官网，确认是否注册送额度，记录额度到账截图",
    "产品发布页+官网",
    "是",
    "否",
    "否",
    7,
    6,
    8,
    2,
    3,
    6.5,
    "低",
    "候选池",
    "待验证",
    "需逐项确认官网福利是否仍有效。",
    "",
    "",
    "",
    "",
  ],
  [
    "OPP-0003",
    "某高收益拉人头项目",
    "资金盘/高风险预警",
    "C",
    "群聊搬运",
    "",
    "",
    new Date("2026-06-20"),
    "",
    "不明",
    "宣称高返利",
    "需投入本金/邀请下线",
    "仅记录传播路径和风险，不参与、不拉人、不投入",
    "聊天截图",
    "是",
    "可能",
    "是",
    4,
    2,
    6,
    9,
    10,
    3.1,
    "极高",
    "高风险观察",
    "疑似骗局",
    "典型高风险信号：高收益、拉人头、押金/本金。",
    "",
    "",
    "",
    "",
  ],
];

const opportunity = workbook.worksheets.add("机会库");
opportunity.getRange("A1:AE1").values = [opportunityHeaders];
opportunity.getRange("A2:AE4").values = opportunityRows;
setupSheet(opportunity, "A1:AE1", "A2:AE60");
opportunity.getRange("G2:I60").setNumberFormat("yyyy-mm-dd");
opportunity.getRange("R2:W60").setNumberFormat("0.0");
opportunity.getRange("AD2:AD60").setNumberFormat('"¥"#,##0');
opportunity.getRange("A:A").format.columnWidth = 12;
opportunity.getRange("B:B").format.columnWidth = 30;
opportunity.getRange("C:E").format.columnWidth = 16;
opportunity.getRange("F:F").format.columnWidth = 42;
opportunity.getRange("J:M").format.columnWidth = 24;
opportunity.getRange("N:Q").format.columnWidth = 14;
opportunity.getRange("R:Y").format.columnWidth = 10;
opportunity.getRange("Z:AE").format.columnWidth = 20;
opportunity.getRange("A2:AE60").format.rowHeight = 46;

const daily = workbook.worksheets.add("每日简报");
daily.getRange("A1:L1").values = [[
  "日期",
  "今日必做",
  "AI趋势",
  "长期机会",
  "高风险预警",
  "已获得",
  "失败/放弃",
  "今日收益估值",
  "耗时分钟",
  "最高价值机会",
  "明日跟进",
  "复盘备注",
]];
const baseDate = new Date("2026-06-20");
daily.getRange("A2:L15").values = Array.from({ length: 14 }, (_, i) => {
  const d = new Date(baseDate);
  d.setDate(baseDate.getDate() + i);
  return [d, "", "", "", "", "", "", "", "", "", "", ""];
});
setupSheet(daily, "A1:L1", "A2:L15");
daily.getRange("A2:A15").setNumberFormat("yyyy-mm-dd");
daily.getRange("H2:H15").setNumberFormat('"¥"#,##0');
daily.getRange("I2:I15").setNumberFormat("0");
daily.getRange("A:L").format.columnWidth = 18;
daily.getRange("B:E").format.columnWidth = 28;
daily.getRange("J:L").format.columnWidth = 28;
daily.getRange("A2:L15").format.rowHeight = 50;

const sources = workbook.worksheets.add("信息源库");
sources.getRange("A1:J1").values = [[
  "级别",
  "来源名称",
  "类型",
  "链接/入口",
  "检查频率",
  "关键词",
  "主要价值",
  "噪音风险",
  "命中次数",
  "保留/删除",
]];
sources.getRange("A2:J17").values = [
  ["A", "OpenAI News", "官方博客", "https://openai.com/news/", "每天", "API credits, model, free", "AI官方动态", "低", 0, "保留"],
  ["A", "Anthropic News", "官方博客", "https://www.anthropic.com/news", "每天", "Claude, API, free", "模型与产品动态", "低", 0, "保留"],
  ["A", "GitHub Trending", "开源项目", "https://github.com/trending", "每天", "AI, agents, LLM", "开源趋势和工具", "中", 0, "保留"],
  ["A", "GitHub Education", "学生福利", "https://education.github.com/pack", "每周", "student, credits", "学生权益", "低", 0, "保留"],
  ["A", "Product Hunt AI", "新站/内测", "https://www.producthunt.com/topics/artificial-intelligence", "每天", "free credits, launch", "新产品福利", "中", 0, "保留"],
  ["A", "Hacker News", "开发者社区", "https://news.ycombinator.com/", "每天", "AI, launch, open source", "一手技术讨论", "中", 0, "保留"],
  ["A", "阿里云开发者活动", "云资源", "https://developer.aliyun.com/", "每天", "学生, 免费, 试用, AI", "国内云资源", "中", 0, "保留"],
  ["A", "硅基流动", "AI平台", "https://siliconflow.cn/", "每天", "free, token, API", "模型API与活动", "中", 0, "保留"],
  ["B", "Reddit r/LocalLLaMA", "社区", "https://www.reddit.com/r/LocalLLaMA/", "每两天", "free, credits, open source", "开源模型动向", "中", 0, "观察"],
  ["B", "X/Twitter AI关键词", "社交", "https://x.com/search", "每两天", "AI credits, student, grant", "早期消息", "高", 0, "观察"],
  ["B", "掘金 AI", "国内社区", "https://juejin.cn/tag/AI", "每两天", "AI, 免费, 活动", "国内开发者消息", "中", 0, "观察"],
  ["B", "少数派", "工具/效率", "https://sspai.com/", "每两天", "AI工具, 免费, 限免", "工具福利", "中", 0, "观察"],
  ["B", "知乎 AI/云服务关键词", "问答社区", "https://www.zhihu.com/search", "每两天", "免费额度, 学生认证, AI工具", "中文经验贴", "高", 0, "观察"],
  ["C", "抖音关键词", "短视频", "App内搜索", "关键词触发", "免费token, AI羊毛, 学生福利", "传播快", "很高", 0, "观察"],
  ["C", "小红书关键词", "社区搬运", "App内搜索", "关键词触发", "AI工具, 限免, 薅羊毛", "中文福利线索", "很高", 0, "观察"],
  ["C", "Telegram/Discord空投群", "群聊", "群内搜索", "关键词触发", "airdrop, free credits, grant", "早期线索", "极高", 0, "观察"],
];
setupSheet(sources, "A1:J1", "A2:J40");
sources.getRange("A:J").format.columnWidth = 18;
sources.getRange("B:B").format.columnWidth = 26;
sources.getRange("D:D").format.columnWidth = 42;
sources.getRange("F:H").format.columnWidth = 24;
sources.getRange("A2:J40").format.rowHeight = 40;

const review = workbook.worksheets.add("14天复盘");
review.getRange("A1:K1").values = [[
  "日期",
  "新增机会数",
  "今日必做数",
  "实际完成数",
  "已获得资源数",
  "收益估值",
  "浪费时间分钟",
  "疑似骗局数",
  "最佳来源",
  "要删除来源",
  "明日优化",
]];
review.getRange("A2:K15").values = Array.from({ length: 14 }, (_, i) => {
  const d = new Date(baseDate);
  d.setDate(baseDate.getDate() + i);
  return [d, "", "", "", "", "", "", "", "", "", ""];
});
setupSheet(review, "A1:K1", "A2:K15");
review.getRange("A2:A15").setNumberFormat("yyyy-mm-dd");
review.getRange("B2:H15").setNumberFormat("0");
review.getRange("F2:F15").setNumberFormat('"¥"#,##0');
review.getRange("A:K").format.columnWidth = 18;
review.getRange("I:K").format.columnWidth = 26;
review.getRange("A2:K15").format.rowHeight = 40;

const prompt = workbook.worksheets.add("AI提示词");
prompt.getRange("A1:B1").values = [["模块", "内容"]];
prompt.getRange("A2:B9").values = [
  ["角色", "你是我的一手资料机会雷达。请基于我给你的信息源、链接、截图或订阅内容，筛选今天最值得行动的机会。"],
  ["目标用户", "大专生，预算每月 20-50 元，每天最多 1 小时。"],
  ["优先级", "免费 AI token/API 额度、学生福利、云资源、开发者活动、竞赛奖金、训练营补贴、新产品注册送额度。"],
  ["风险边界", "不要把资金盘、押金项目、拉人头项目推荐为行动机会；它们只能进入高风险预警。"],
  ["输出1", "今日必做 5-8 条：标题、收益、门槛、操作步骤、截止时间、风险等级、原始链接。"],
  ["输出2", "AI趋势 5 条；长期机会 3 条；高风险预警；去重结果。"],
  ["评分规则", "综合分 = 收益分*30% + 成功率*25% + 时效分*20% + (10-成本分)*15% + (10-风险分)*10%。"],
  ["禁止进入今日必做", "资金盘、押金项目、拉人头项目、风险分>=8 的项目。"],
];
setupSheet(prompt, "A1:B1", "A2:B20");
prompt.getRange("A:A").format.columnWidth = 18;
prompt.getRange("B:B").format.columnWidth = 90;
prompt.getRange("A2:B20").format.rowHeight = 42;

const setup = workbook.worksheets.add("导入后设置");
setup.getRange("A1:D1").values = [["步骤", "位置", "怎么做", "目的"]];
setup.getRange("A2:D14").values = [
  ["1", "飞书云文档", "上传本文件，选择导入为多维表", "确保第一行被识别成字段名"],
  ["2", "机会库", "删除示例行或保留作为参考", "开始填自己的机会"],
  ["3", "机会库", "创建视图：今日必做", "筛选 推荐视图=今日必做，状态不等于已获得/失败/放弃"],
  ["4", "机会库", "创建视图：AI资源", "筛选 推荐视图=AI资源"],
  ["5", "机会库", "创建视图：长期积累", "筛选 推荐视图=长期积累"],
  ["6", "机会库", "创建视图：高风险观察", "筛选 推荐视图=高风险观察"],
  ["7", "字段配置", "把 分类/来源级别/状态/风险等级/推荐视图 设置为单选", "手机端录入更快"],
  ["8", "字段配置", "把 发布时间/发现时间/截止时间/复查时间 设置为日期", "方便排序提醒"],
  ["9", "字段配置", "把 收益分/成功率/时效分/成本分/风险分/综合分/收益估值 设置为数字", "方便排序和复盘"],
  ["10", "手机飞书", "收藏 今日必做 视图", "每天手机直接打开"],
  ["11", "飞书日历", "建 8:30、20:30、23:00 三个重复提醒", "手机每天自动提醒"],
  ["12", "多维表自动化", "可选：当推荐视图=今日必做时发消息给自己", "不用打开电脑也能收到机会"],
  ["13", "已导错的表", "如果字段名全是长标题，直接删除旧表，重新导入本文件", "最快修复当前截图里的问题"],
];
setupSheet(setup, "A1:D1", "A2:D20");
setup.getRange("A:A").format.columnWidth = 10;
setup.getRange("B:B").format.columnWidth = 18;
setup.getRange("C:D").format.columnWidth = 42;
setup.getRange("A2:D20").format.rowHeight = 42;

for (const sheet of [opportunity, daily, sources, review, prompt, setup]) {
  const used = sheet.getUsedRange();
  if (used) {
    used.format.font = { name: "Microsoft YaHei", size: 10 };
  }
}

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 100 },
  summary: "formula error scan",
});
console.log(errors.ndjson);

const preview = await workbook.render({
  sheetName: "机会库",
  range: "A1:AE8",
  scale: 1,
  format: "png",
});
await fs.writeFile(path.join(outputDir, "飞书导入专用-机会库预览.png"), new Uint8Array(await preview.arrayBuffer()));

const xlsx = await SpreadsheetFile.exportXlsx(workbook);
await xlsx.save(outputPath);
console.log(outputPath);
