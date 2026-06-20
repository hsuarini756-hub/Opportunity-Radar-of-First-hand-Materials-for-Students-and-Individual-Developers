import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, "..");
const outputDir = path.join(rootDir, "outputs", "opportunity-radar");
const outputPath = path.join(outputDir, "高性价比一手资料机会雷达.xlsx");

await fs.mkdir(outputDir, { recursive: true });

const workbook = Workbook.create();

const palette = {
  navy: "#123047",
  teal: "#0F766E",
  green: "#15803D",
  amber: "#B45309",
  red: "#B91C1C",
  blue: "#1D4ED8",
  gray: "#475569",
  lightTeal: "#D9F0EC",
  lightGreen: "#DCFCE7",
  lightAmber: "#FEF3C7",
  lightRed: "#FEE2E2",
  lightBlue: "#DBEAFE",
  lightGray: "#F1F5F9",
  border: "#CBD5E1",
};

function setTitle(sheet, range, title, subtitle) {
  sheet.getRange(range).merge();
  sheet.getRange(range).values = [[title]];
  sheet.getRange(range).format = {
    fill: palette.navy,
    font: { bold: true, color: "#FFFFFF", size: 16 },
    horizontalAlignment: "left",
    verticalAlignment: "middle",
  };
  if (subtitle) {
    const start = range.split(":")[0].replace(/\d+$/, "");
    sheet.getRange(`${start}2`).values = [[subtitle]];
  }
}

function styleHeader(range) {
  range.format = {
    fill: palette.teal,
    font: { bold: true, color: "#FFFFFF" },
    horizontalAlignment: "center",
    verticalAlignment: "middle",
    wrapText: true,
    borders: { preset: "all", style: "thin", color: palette.border },
  };
}

function styleBody(range) {
  range.format = {
    verticalAlignment: "top",
    wrapText: true,
    borders: { preset: "all", style: "thin", color: palette.border },
  };
}

function addListValidation(sheet, range, values) {
  sheet.getRange(range).dataValidation = {
    rule: { type: "list", values },
  };
}

function applyBasicSheetStyle(sheet) {
  sheet.showGridLines = false;
  sheet.getUsedRange()?.format?.autofitColumns?.();
  sheet.getUsedRange()?.format?.autofitRows?.();
}

const opportunitySheet = workbook.worksheets.add("机会库");
opportunitySheet.showGridLines = false;
opportunitySheet.freezePanes.freezeRows(4);

opportunitySheet.getRange("A1:AE1").merge();
opportunitySheet.getRange("A1").values = [["高性价比一手资料机会雷达 - 机会库"]];
opportunitySheet.getRange("A1:AE1").format = {
  fill: palette.navy,
  font: { bold: true, color: "#FFFFFF", size: 16 },
  verticalAlignment: "middle",
};
opportunitySheet.getRange("A2:AE2").merge();
opportunitySheet.getRange("A2").values = [[
  "导入飞书多维表后，以“推荐视图”“状态”“分类”“风险等级”建立视图筛选；资金盘/押金/高风险项目只进入高风险观察，不进入今日必做。",
]];
opportunitySheet.getRange("A2:AE2").format = {
  fill: palette.lightBlue,
  font: { color: palette.navy },
  wrapText: true,
};

const headers = [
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
opportunitySheet.getRange("A4:AE4").values = [headers];
styleHeader(opportunitySheet.getRange("A4:AE4"));

const exampleRows = [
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
    null,
    null,
    null,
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
    null,
    null,
    null,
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
    null,
    null,
    null,
    "疑似骗局",
    "典型高风险信号：高收益、拉人头、押金/本金。",
    "",
    "",
    "",
    "",
  ],
];
opportunitySheet.getRange("A5:AE7").values = exampleRows;
styleBody(opportunitySheet.getRange("A5:AE204"));

opportunitySheet.getRange("W5").formulas = [["=MAX(0,ROUND((R5*0.30+S5*0.25+T5*0.20+(10-U5)*0.15+(10-V5)*0.10),1))"]];
opportunitySheet.getRange("W5:W204").fillDown();
opportunitySheet.getRange("X5").formulas = [[
  '=IF(V5>=8,"极高",IF(V5>=6,"高",IF(V5>=4,"中","低")))',
]];
opportunitySheet.getRange("X5:X204").fillDown();
opportunitySheet.getRange("Y5").formulas = [[
  '=IF(OR(C5="资金盘/高风险预警",V5>=8,Q5="是"),"高风险观察",IF(AND(W5>=7,T5>=7,V5<=5,Z5<>"已获得",Z5<>"失败"),"今日必做",IF(OR(C5="AI趋势",C5="免费Token",C5="新站福利",C5="学生资源",C5="开源项目"),"AI资源",IF(OR(C5="长期积累",C5="学习资料"),"长期积累","候选池"))))',
]];
opportunitySheet.getRange("Y5:Y204").fillDown();

opportunitySheet.getRange("G5:I204").setNumberFormat("yyyy-mm-dd");
opportunitySheet.getRange("R5:W204").setNumberFormat("0.0");
opportunitySheet.getRange("AD5:AD204").setNumberFormat('"¥"#,##0');

addListValidation(opportunitySheet, "C5:C204", [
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
]);
addListValidation(opportunitySheet, "D5:D204", ["A", "B", "C"]);
addListValidation(opportunitySheet, "O5:Q204", ["是", "否", "可能", "不明"]);
addListValidation(opportunitySheet, "Z5:Z204", [
  "待验证",
  "待行动",
  "进行中",
  "已获得",
  "失败",
  "疑似骗局",
  "放弃",
  "待跟进",
]);
opportunitySheet.getRange("R5:V204").dataValidation = {
  rule: { type: "whole", operator: "between", formula1: 1, formula2: 10 },
};

opportunitySheet.getRange("A4:AE204").format.borders = { preset: "all", style: "thin", color: palette.border };
opportunitySheet.getRange("A5:A204").format.columnWidth = 12;
opportunitySheet.getRange("B5:B204").format.columnWidth = 28;
opportunitySheet.getRange("C5:F204").format.columnWidth = 16;
opportunitySheet.getRange("F5:F204").format.columnWidth = 32;
opportunitySheet.getRange("J5:M204").format.columnWidth = 22;
opportunitySheet.getRange("N5:Q204").format.columnWidth = 14;
opportunitySheet.getRange("R5:Y204").format.columnWidth = 10;
opportunitySheet.getRange("Z5:AE204").format.columnWidth = 18;
opportunitySheet.getRange("A4:AE4").format.rowHeight = 34;
opportunitySheet.getRange("A5:AE204").format.rowHeight = 48;

opportunitySheet.getRange("Y5:Y204").conditionalFormats.add("containsText", {
  text: "今日必做",
  format: { fill: palette.lightGreen, font: { bold: true, color: palette.green } },
});
opportunitySheet.getRange("Y5:Y204").conditionalFormats.add("containsText", {
  text: "高风险观察",
  format: { fill: palette.lightRed, font: { bold: true, color: palette.red } },
});
opportunitySheet.getRange("X5:X204").conditionalFormats.add("containsText", {
  text: "极高",
  format: { fill: palette.lightRed, font: { bold: true, color: palette.red } },
});
opportunitySheet.getRange("W5:W204").conditionalFormats.add("colorScale", {
  thresholds: ["min", "50%", "max"],
  colors: [palette.lightRed, palette.lightAmber, palette.lightGreen],
});

const dashboard = workbook.worksheets.add("每日简报");
dashboard.showGridLines = false;
dashboard.freezePanes.freezeRows(3);
dashboard.getRange("A1:L1").merge();
dashboard.getRange("A1").values = [["每日一手资料简报"]];
dashboard.getRange("A1:L1").format = {
  fill: palette.navy,
  font: { bold: true, color: "#FFFFFF", size: 16 },
  verticalAlignment: "middle",
};
dashboard.getRange("A3:L3").values = [[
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
styleHeader(dashboard.getRange("A3:L3"));
const today = new Date("2026-06-20");
dashboard.getRange("A4:L17").values = Array.from({ length: 14 }, (_, i) => {
  const d = new Date(today);
  d.setDate(today.getDate() + i);
  return [d, "", "", "", "", "", "", "", "", "", "", ""];
});
styleBody(dashboard.getRange("A4:L17"));
dashboard.getRange("A4:A17").setNumberFormat("yyyy-mm-dd");
dashboard.getRange("H4:H17").setNumberFormat('"¥"#,##0');
dashboard.getRange("I4:I17").setNumberFormat("0");
dashboard.getRange("A3:L17").format.borders = { preset: "all", style: "thin", color: palette.border };
dashboard.getRange("A:L").format.columnWidth = 17;
dashboard.getRange("B4:E17").format.columnWidth = 28;
dashboard.getRange("J4:L17").format.columnWidth = 26;
dashboard.getRange("A4:L17").format.rowHeight = 58;

dashboard.getRange("A20:D24").values = [
  ["今日筛选规则", "", "", ""],
  ["先看", "今日必做", "低风险高回报，24-72小时内可能过期", ""],
  ["再看", "AI趋势", "判断是否值得学习、收藏、申请内测", ""],
  ["最后", "高风险预警", "只观察风险，不投钱、不拉人、不绕规则", ""],
  ["结束", "记录结果", "睡前 10 分钟标记状态和真实收益", ""],
];
dashboard.getRange("A20:D20").merge();
dashboard.getRange("A20:D20").format = {
  fill: palette.teal,
  font: { bold: true, color: "#FFFFFF" },
};
styleBody(dashboard.getRange("A21:D24"));
dashboard.getRange("A20:D24").format.borders = { preset: "all", style: "thin", color: palette.border };

const sources = workbook.worksheets.add("信息源库");
sources.showGridLines = false;
sources.freezePanes.freezeRows(3);
sources.getRange("A1:J1").merge();
sources.getRange("A1").values = [["信息源库 - 按性价比分层维护"]];
sources.getRange("A1:J1").format = {
  fill: palette.navy,
  font: { bold: true, color: "#FFFFFF", size: 16 },
};
sources.getRange("A3:J3").values = [[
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
styleHeader(sources.getRange("A3:J3"));
const sourceRows = [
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
sources.getRange(`A4:J${3 + sourceRows.length}`).values = sourceRows;
styleBody(sources.getRange("A4:J60"));
addListValidation(sources, "A4:A60", ["A", "B", "C"]);
addListValidation(sources, "J4:J60", ["保留", "观察", "删除"]);
sources.getRange("I4:I60").setNumberFormat("0");
sources.getRange("A:J").format.columnWidth = 17;
sources.getRange("B:B").format.columnWidth = 24;
sources.getRange("D:D").format.columnWidth = 38;
sources.getRange("F:H").format.columnWidth = 24;
sources.getRange("A4:J60").format.rowHeight = 42;
sources.getRange("A4:A60").conditionalFormats.add("containsText", {
  text: "A",
  format: { fill: palette.lightGreen, font: { bold: true, color: palette.green } },
});
sources.getRange("A4:A60").conditionalFormats.add("containsText", {
  text: "C",
  format: { fill: palette.lightAmber, font: { bold: true, color: palette.amber } },
});

const review = workbook.worksheets.add("14天复盘");
review.showGridLines = false;
review.freezePanes.freezeRows(3);
review.getRange("A1:K1").merge();
review.getRange("A1").values = [["14天试运行复盘"]];
review.getRange("A1:K1").format = {
  fill: palette.navy,
  font: { bold: true, color: "#FFFFFF", size: 16 },
};
review.getRange("A3:K3").values = [[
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
styleHeader(review.getRange("A3:K3"));
review.getRange("A4:K17").values = Array.from({ length: 14 }, (_, i) => {
  const d = new Date(today);
  d.setDate(today.getDate() + i);
  return [d, "", "", "", "", "", "", "", "", "", ""];
});
styleBody(review.getRange("A4:K17"));
review.getRange("A4:A17").setNumberFormat("yyyy-mm-dd");
review.getRange("B4:H17").setNumberFormat("0");
review.getRange("F4:F17").setNumberFormat('"¥"#,##0');
review.getRange("A:K").format.columnWidth = 16;
review.getRange("I:K").format.columnWidth = 24;
review.getRange("A4:K17").format.rowHeight = 44;
review.getRange("A20:B25").values = [
  ["有效标准", "目标"],
  ["每周真实资源", "至少 2-3 个"],
  ["每日筛选时间", "不超过 60 分钟"],
  ["高风险误推", "0 次"],
  ["来源保留原则", "14天后只保留命中率最高的20个"],
  ["收益口径", "现金、token、会员、课程、云资源、竞赛机会"],
];
styleHeader(review.getRange("A20:B20"));
styleBody(review.getRange("A21:B25"));
review.getRange("A20:B25").format.borders = { preset: "all", style: "thin", color: palette.border };

const prompt = workbook.worksheets.add("AI提示词");
prompt.showGridLines = false;
prompt.getRange("A1:D1").merge();
prompt.getRange("A1").values = [["每日可复制 AI 提示词"]];
prompt.getRange("A1:D1").format = {
  fill: palette.navy,
  font: { bold: true, color: "#FFFFFF", size: 16 },
};
prompt.getRange("A3:D22").merge();
prompt.getRange("A3").values = [[`你是我的一手资料机会雷达。请基于我给你的信息源、链接、截图或订阅内容，筛选今天最值得行动的机会。

目标用户：大专生，预算每月 20-50 元，每天最多 1 小时。
优先级：免费 AI token/API 额度、学生福利、云资源、开发者活动、竞赛奖金、训练营补贴、新产品注册送额度。
不要把资金盘、押金项目、拉人头项目推荐为行动机会；它们只能进入高风险预警。

请输出：
1. 今日必做 5-8 条：标题、收益、门槛、操作步骤、截止时间、风险等级、原始链接。
2. AI趋势 5 条：说明为什么值得关注。
3. 长期机会 3 条：适合学生积累的资源或项目。
4. 高风险预警：说明风险点，不提供投入建议。
5. 去重结果：合并重复信息，保留最原始或最可信来源。

评分规则：
综合分 = 收益分*30% + 成功率*25% + 时效分*20% + (10-成本分)*15% + (10-风险分)*10%。
资金盘、押金项目、拉人头项目、风险分>=8 的项目不能进入今日必做。`]];
prompt.getRange("A3:D22").format = {
  fill: palette.lightGray,
  font: { color: "#0F172A", size: 11 },
  wrapText: true,
  verticalAlignment: "top",
  borders: { preset: "outside", style: "thin", color: palette.border },
};
prompt.getRange("A24:D31").values = [
  ["每日执行节奏", "", "", ""],
  ["早上 10 分钟", "把新增链接、截图、群聊摘要交给 AI 生成候选", "", ""],
  ["晚上 40 分钟", "只处理今日必做，不被低分信息拖走", "", ""],
  ["睡前 10 分钟", "更新状态、收益、失败原因和明日跟进", "", ""],
  ["每周复盘", "删除低命中来源，提高有效来源权重", "", ""],
  ["禁止事项", "不投入资金盘、不拉人头、不规避平台规则、不买卖账号", "", ""],
  ["优先事项", "先做官方/学生/开发者/云资源，再做新站福利", "", ""],
  ["证据要求", "每条机会必须保留原始链接或截图来源", "", ""],
];
prompt.getRange("A24:D24").merge();
prompt.getRange("A24:D24").format = {
  fill: palette.teal,
  font: { bold: true, color: "#FFFFFF" },
};
styleBody(prompt.getRange("A25:D31"));
prompt.getRange("A:D").format.columnWidth = 28;
prompt.getRange("A3:D22").format.rowHeight = 18;

const guide = workbook.worksheets.add("使用说明");
guide.showGridLines = false;
guide.getRange("A1:F1").merge();
guide.getRange("A1").values = [["如何把这个模板变成飞书多维表系统"]];
guide.getRange("A1:F1").format = {
  fill: palette.navy,
  font: { bold: true, color: "#FFFFFF", size: 16 },
};
guide.getRange("A3:F16").values = [
  ["步骤", "要做什么", "结果", "注意事项", "", ""],
  ["1", "把本 Excel 上传到飞书，选择导入为多维表", "得到基础字段", "导入后保留“机会库”为主表", "", ""],
  ["2", "在飞书里按“推荐视图”创建四个视图", "今日必做、AI资源、长期积累、高风险观察", "视图只是筛选，不要复制多份数据", "", ""],
  ["3", "每天把信息源新增内容交给 AI", "生成候选机会", "必须保留原始链接/截图", "", ""],
  ["4", "把候选机会填入机会库", "自动得到综合分、风险等级、推荐视图", "分数 1-10，成本/风险越高分越高", "", ""],
  ["5", "只处理今日必做", "每天 1 小时内完成高价值动作", "高风险观察不投入本金", "", ""],
  ["6", "睡前更新状态和实际收益", "能算出真正命中率", "不要只收藏不复盘", "", ""],
  ["7", "14天后删除低质量来源", "保留命中率最高的来源", "宁可少而准", "", ""],
  ["", "", "", "", "", ""],
  ["飞书视图筛选建议", "", "", "", "", ""],
  ["今日必做", "推荐视图 = 今日必做", "状态 != 已获得/失败/放弃", "按综合分降序", "", ""],
  ["AI资源", "推荐视图 = AI资源", "分类包含免费Token/学生资源/开源项目", "按发现时间降序", "", ""],
  ["长期积累", "推荐视图 = 长期积累", "状态 != 放弃", "按截止时间升序", "", ""],
  ["高风险观察", "推荐视图 = 高风险观察", "仅观察风险", "不推荐行动", "", ""],
];
styleHeader(guide.getRange("A3:F3"));
styleBody(guide.getRange("A4:F16"));
guide.getRange("A12:F12").merge();
guide.getRange("A12:F12").format = {
  fill: palette.lightAmber,
  font: { bold: true, color: palette.amber },
};
guide.getRange("A:F").format.columnWidth = 22;
guide.getRange("B:D").format.columnWidth = 34;
guide.getRange("A3:F16").format.rowHeight = 44;

for (const sheet of [opportunitySheet, dashboard, sources, review, prompt, guide]) {
  const used = sheet.getUsedRange();
  if (used) {
    used.format.font = { name: "Microsoft YaHei", size: 10 };
  }
}

const inspect = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 100 },
  summary: "formula error scan",
});
console.log(inspect.ndjson);

for (const sheetName of ["机会库", "每日简报", "信息源库", "14天复盘", "AI提示词", "使用说明"]) {
  const preview = await workbook.render({
    sheetName,
    autoCrop: "all",
    scale: 1,
    format: "png",
  });
  await fs.writeFile(
    path.join(outputDir, `${sheetName}.png`),
    new Uint8Array(await preview.arrayBuffer()),
  );
}

const xlsx = await SpreadsheetFile.exportXlsx(workbook);
await xlsx.save(outputPath);
console.log(outputPath);
