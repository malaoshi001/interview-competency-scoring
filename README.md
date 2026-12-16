<div align="center">

![面试能力项识别与评分](docs/images/banner.png)

# 面试能力项识别与评分技能

给一段面试逐字稿，自动识别候选人能力项、抽取行为证据、按 25 分制证据化评分。每一分可追溯到原话，不给空泛印象分。

[![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE)
[![Positions](https://img.shields.io/badge/positions-63-orange.svg)]()
[![Indicators](https://img.shields.io/badge/indicators-30-blue.svg)]()
[![Standard](https://img.shields.io/badge/standard-Agent%20Skills-green.svg)]()

</div>

## 简介

这是一个遵循 Agent Skills 标准的面试评估技能。它把资深 HR 的面试判断力结构化为可计算的规则：63 个岗位的能力重点、30 项行为指标、5 类通用能力，全部沉淀在数据文件中，由脚本读取并生成评分。

核心设计原则：**证据优先**。评分必须能追溯到逐字稿中的具体原话，避免"感觉不错"式的主观判断。

## 解决什么问题

- 面试凭感觉，不同面试官标准不一
- 面完说不清"这个人到底强在哪、弱在哪"
- 评估报告主观，经不起追问
- 不知道某个岗位该重点考察哪几项能力

## 特性

- **岗位能力映射** —— 63 个岗位的能力重点与权重，自动匹配待评岗位
- **证据抽取** —— 从对话中定位行为事实，标注原话位置
- **25 分制评分** —— 按证据强度打分，附扣分理由与追问建议
- **数据驱动** —— 结构化数据放 `kb.json`，Markdown 只做人类速查，避免两处数据打架
- **脚本化** —— 评分与查表逻辑在 `scripts/` 中，可独立运行

## 技能构成

| 文件 | 作用 |
|---|---|
| `SKILL.md` | 技能主文件：触发词、工作流、输出规范 |
| `references/kb.json` | 核心知识库：63 岗位 + 30 指标 + 5 通用能力 + 公司数据 |
| `references/positions.md` | 岗位能力速查表（人类可读视图） |
| `references/indicators.md` | 30 项行为指标定义 |
| `references/universal.md` | 5 类通用能力说明 |
| `scripts/interview.py` | 评分与查表脚本 |
| `USAGE.md` | 使用说明 |

## 快速开始

```bash
git clone https://github.com/malaoshi001/interview-competency-scoring.git
cd interview-competency-scoring
cp -R . ~/.workbuddy/skills/interview-competency-scoring
```

安装后，用以下说法触发技能：

- "面试运营岗"
- "把这段逐字稿评一下"
- "识别他的能力项"

详细的评分流程与输出格式见 [`USAGE.md`](USAGE.md)。

## 目录结构

```
interview-competency-scoring/
├── SKILL.md                    # 技能主文件
├── USAGE.md                    # 使用说明
├── references/
│   ├── kb.json                 # 核心数据：63 岗位 / 30 指标 / 5 能力
│   ├── positions.md            # 岗位速查（人类视图）
│   ├── indicators.md           # 行为指标定义
│   └── universal.md            # 通用能力说明
├── scripts/
│   └── interview.py            # 评分脚本
└── docs/images/
```

## 相关知识库

- `kb.json` 中的 `positions` 含 63 个岗位，覆盖管理层到基层
- `indicators` 含 30 项可观察的行为指标
- `universal` 为 5 类跨岗位通用能力
- `company` 含组织架构与编制参考数据

## 相关项目

| 项目 | 说明 |
|---|---|
| [ai-interview-standards-85](https://github.com/malaoshi001/ai-interview-standards-85) | 64 个岗位的完整 AI 面试标准表，与本技能配套 |
| [mk-expert-packs](https://github.com/malaoshi001/mk-expert-packs) | 4 个 AI 专家包 |
| [ai-enablement-playbook](https://github.com/malaoshi001/ai-enablement-playbook) | 12 部门 AI 落地案例库 |

## 作者

马康 —— 16 年 HR / 组织专家。个人站：[makang.vip](https://makang.vip)

## License

[MIT](LICENSE) —— 可自由使用、修改与分发。

## 贡献

欢迎通过 Issue 反馈岗位覆盖缺口或评分规则问题，或通过 Pull Request 补充岗位数据。
