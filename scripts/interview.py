#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""面试能力项工具：查岗位 / 出评分提示词 / 出面试执行包 / 导出评分表

用法：
  python3 interview.py list [关键词]
  python3 interview.py show  <岗位关键词>
  python3 interview.py prompt <岗位关键词> [--transcript 文件]
  python3 interview.py kit   <岗位关键词> [--out 文件.md]
  python3 interview.py sheet <岗位关键词> [--out 文件.xlsx]
  python3 interview.py json  <岗位关键词>
"""
import os, sys, json, argparse, re

HERE = os.path.dirname(os.path.abspath(__file__))
KB = json.load(open(os.path.join(HERE, "..", "references", "kb.json"), encoding="utf-8"))
IND, POS = KB["indicators"], KB["positions"]


# ---------------------------------------------------------------- 匹配
def norm(s):
    return re.sub(r"[\s\-_/（）()·]+", "", str(s)).lower()


ALIAS = {
    "后端": "后端开发工程师", "前端": "前端开发工程师", "测试": "测试",
    "hr": "人力资源", "人事": "人力资源", "销售": "销售", "运营": "运营",
    "产品": "产品", "设计": "设计师", "数据": "数据", "客服": "客服",
    "财务": "财务", "会计": "会计", "出纳": "出纳", "法务": "法务",
    "老板": "CEO", "总经理": "CEO", "ceo": "CEO", "cto": "CTO",
    "coo": "COO", "技术总监": "CTO", "算法": "算法工程师",
}


def find(kw):
    """返回匹配到的岗位列表（可能多个）"""
    k = norm(kw)
    if k.isdigit():
        return [p for p in POS if p["idx"] == int(k)]
    # 1. 全名精确
    exact = [p for p in POS if norm(p["name"]) == k]
    if exact:
        return exact
    # 2. 同义词归一后再匹配
    alias = ALIAS.get(k)
    if alias:
        hit = [p for p in POS if norm(alias) in norm(p["name"])]
        if hit:
            return hit
    # 3. 名称包含 / 被包含 / 部门包含
    hit = [p for p in POS if k in norm(p["name"]) or norm(p["name"]) in k]
    if not hit:
        hit = [p for p in POS if k in norm(p["sub"]) or k in norm(p["dept"])]
    return hit


def pick(kw, allow_multi=False):
    hit = find(kw)
    if not hit:
        print(f"✗ 未找到匹配「{kw}」的岗位。运行 list 查看 63 个岗位。", file=sys.stderr)
        sys.exit(1)
    if len(hit) > 1 and not allow_multi:
        print(f"「{kw}」匹配到 {len(hit)} 个岗位，请指定编号或更完整名称：", file=sys.stderr)
        for p in hit:
            print(f"  {p['idx']:02d}  {p['name']}（{p['level']}｜{p['sub']}）", file=sys.stderr)
        sys.exit(2)
    return hit[0] if len(hit) == 1 else hit


def head(p):
    return f"{p['idx']:02d} {p['name']}（{p['level']}｜{p['sub']}）"


# ---------------------------------------------------------------- list
def cmd_list(kw=None):
    rows = find(kw) if kw else POS
    if kw and not rows:
        print(f"✗ 无匹配「{kw}」")
        return
    print(f"共 {len(rows)} 个岗位\n")
    print("| 编号 | 岗位 | 职级 | 二级部门 | 五项面试重点 |")
    print("|---|---|---|---|---|")
    for p in rows:
        names = "、".join(IND[k]["name"] for k in p["keys"])
        print(f"| {p['idx']:02d} | {p['name']} | {p['level']} | {p['sub']} | {names} |")


# ---------------------------------------------------------------- show
def cmd_show(kw):
    p = pick(kw)
    print(f"# {head(p)}\n")
    print(f"- 一级部门：{p['dept']}\n- 二级部门：{p['sub']}\n- 汇报对象：{p['report']}\n"
          f"- 编制人数：{p['hc']} 人\n- 核心职责：{p['duty']}\n"
          f"- 提问对象表述：{p['obj']}\n")
    print("## 五项面试重点（每项 5 分，合计 25 分）\n")
    for i, k in enumerate(p["keys"], 1):
        d = IND[k]
        print(f"### {i}. {d['name']}　`{k}`｜满分 5")
        print(f"- 行为定义：{d['define']}")
        print(f"- AI 怎么测：{d['measure']}")
        for j, lv in enumerate(d["levels"], 1):
            print(f"- {j} 分：{lv}")
        print(f"- 辅助修正：{d['fix']}")
        print(f"- 必问：{d['q'].format(obj=p['obj'])}")
        print(f"- 追问：{d['follow']}\n")
    print("## 通用素质 / 公司特性 / 红线\n")
    print("见 references/universal.md（不计入 25 分；任一项 ≤2 分整体降一档）。")


# ---------------------------------------------------------------- prompt
PROMPT_RULES = """【任务】
1. 在逐字稿中定位与该 5 项重点相关的回答片段，允许跨轮次拼合同一事件的描述；
2. 逐项打 1-5 分整数：先按「1-5 分锚定」定档，再套用「辅助修正」加减，最终夹在 1-5；
3. 每项必须给出「原文证据」（候选人原话，≥10 字，可检索回原文）与「定档理由」（说清命中哪一档的哪句话）；
4. 计算总分（满分 25 分）并映射等级；
5. 追加通用素质、公司特性的观察分（不计入总分），识别红线；
6. 输出机读 JSON，供后续筛选系统入库。

【评分规则】
1. 只依据逐字稿内容，不得推测未出现的信息；简历、JD 只能用作交叉校验，不能当分数来源；
2. 关键信息缺失（问题没问到 / 候选人未回答）→ 该项记 1 分并标注「信息不足」，不许给中间分凑数；
3. 无原文证据的分数视为无效，必须重新评估；
4. 不因礼貌、态度好、表达亲切、口音好听而加分；
5. 分数只取整数 1/2/3/4/5；
6. 不评价外貌、口音、性别、年龄、婚育等与岗位无关的信息；
7. 逐字稿少于 800 字时，在结论前提示「信息量不足，评分仅供参考」。

【等级映射】
- ≥20 分 · 非常符合：建议直接进入下一轮，可优先安排；
- 15-19 分 · 符合：可进入下一轮，复试重点验证低分项；
- 5-14 分 · 基本匹配：条件性考虑，仅在有编制余量或可培养时推进；
- <5 分 · 不匹配：建议淘汰。

【输出格式】
一、结论卡：岗位 / 总分（x/25）/ 等级 / 一句话结论 / 最大风险点
二、逐项评分表（表格）：面试重点 | 得分 | 原文证据 | 定档理由 | 辅助修正
三、通用素质与公司特性：每项 1-5 分 + 依据 + 是否触发红线
四、追问建议：针对最低分 2 项，各给 2 个可当场追问的问题（要能分辨真假）
五、机读结果（JSON，字段固定，不要增删）：
{"岗位":"","总分":0,"等级":"","评分":[{"重点":"","代码":"","得分":0,"证据":"","理由":"","修正":""}],"素质":{"诚信正直":0,"责任心":0,"协作意识":0,"学习意愿":0,"稳定意愿":0},"公司特性":{"客户第一":0,"结果导向":0,"拥抱变化":0,"务实落地":0},"红线":[],"结论":"","建议":""}
"""


def profile_block(p):
    L = [f"目标岗位：{p['name']}（{p['level']}｜{p['sub']}）",
         f"核心职责：{p['duty']}",
         f"本岗考察的 5 项能力重点如下，每项满分 5 分，合计 25 分：", ""]
    for i, k in enumerate(p["keys"], 1):
        d = IND[k]
        L.append(f"{i}. {d['name']}（代码 {k}）")
        L.append(f"   行为定义：{d['define']}")
        L.append(f"   AI 测量方式：{d['measure']}")
        for j, lv in enumerate(d["levels"], 1):
            L.append(f"   {j} 分：{lv}")
        L.append(f"   辅助修正：{d['fix']}")
        L.append(f"   参考问法：{d['q'].format(obj=p['obj'])}")
        L.append(f"   参考追问：{d['follow']}")
        L.append("")
    return "\n".join(L)


def cmd_prompt(kw, transcript=None):
    p = pick(kw)
    body = transcript or "（在此粘贴本次面试逐字稿，保留「面试官：/ 候选人：」标记）"
    out = f"""【角色】
你是一名有 15 年经验的软件服务（SaaS / 项目交付）行业招聘面试官兼测评分析师。
你的任务：依据下方岗位档案，对候选人面试逐字稿逐项打分，输出可审计、可复核的结论。

════════ 第一段 · 岗位档案（固定，不用改） ════════
{profile_block(p)}
════════ 第二段 · 评分规则与输出格式（固定，不用改） ════════
{PROMPT_RULES}
════════ 第三段 · 本次素材（每次只换这里） ════════
【面试逐字稿】
{body}

【其他已知信息（可留空）】
- 简历关键信息：
- 本轮面试官：
- 本轮关注点（如某岗位卡点、某段经历真假）：
"""
    print(out)


# ---------------------------------------------------------------- kit
def cmd_kit(kw, out=None):
    p = pick(kw)
    L = [f"# 面试执行包 · {p['name']}（{p['level']}）", "",
         f"部门：{p['dept']} / {p['sub']}　汇报对象：{p['report']}　编制：{p['hc']} 人", "",
         f"核心职责：{p['duty']}", "",
         "---", "", "## 一、面试前：按顺序问这 5 题（约 30 分钟）", ""]
    for i, k in enumerate(p["keys"], 1):
        d = IND[k]
        L += [f"### Q{i}　{d['name']}　（满分 5）",
              f"**问**：{d['q'].format(obj=p['obj'])}",
              f"**追**：{d['follow']}",
              f"**听什么**：{d['define']}",
              f"**怎么算分**：{d['measure']}",
              f"**扣分点**：{d['fix']}", ""]
    L += ["---", "", "## 二、面试中：边听边记（原文摘录，≥10 字）", "",
          "| 序号 | 能力项 | 得分 1-5 | 候选人原话摘录 | 定档理由 |",
          "|---|---|---|---|---|"]
    for i, k in enumerate(p["keys"], 1):
        L.append(f"| {i} | {IND[k]['name']} |  |  |  |")
    L += ["", f"合计：____ / 25　　等级：____", "",
          "---", "", "## 三、面试后：红线与素质速判", "",
          "| 通用素质 | 1-5 分 | 依据 |", "|---|---|---|"]
    for u in KB["universal"]:
        L.append(f"| {u['name']} |  |  |")
    L += ["", "| 公司特性 | 1-5 分 | 依据 |", "|---|---|---|"]
    for c in KB["company"]:
        L.append(f"| {c['name']} |  |  |")
    L += ["", "红线（命中即淘汰）：诚信正直 ≤2 / 稳定意愿 ≤2 / 客户第一 ≤2 / 规则意识 ≤2（财务法务出纳安全岗）/ 信息前后矛盾", "",
          "---", "", "## 四、面试后：把逐字稿交给 AI 复核", "",
          f"`python3 scripts/interview.py prompt {p['idx']}` 取回本岗专属评分提示词，"
          "把逐字稿贴上，即可得到逐项证据 + 分数 + 追问建议。", ""]
    text = "\n".join(L)
    if out:
        open(out, "w", encoding="utf-8").write(text)
        print(f"✓ 已写入 {out}")
    else:
        print(text)


# ---------------------------------------------------------------- sheet
def cmd_sheet(kw, out=None):
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    p = pick(kw)
    P, S, LT, GY = "FF1F4E79", "FF2E75B6", "FFDDEBF7", "FFF2F2F2"
    thin = Side(style="thin", color="FFBFBFBF")
    BD = Border(left=thin, right=thin, top=thin, bottom=thin)
    wb = openpyxl.Workbook()

    def title(ws, txt, n):
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n)
        c = ws["A1"]; c.value = txt
        c.font = Font(bold=True, color="FFFFFF", size=13)
        c.fill = PatternFill("solid", fgColor=P)
        c.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 28

    def hdr(ws, row, cols):
        for i in range(1, cols + 1):
            c = ws.cell(row=row, column=i)
            c.font = Font(bold=True, color="FFFFFF", size=10)
            c.fill = PatternFill("solid", fgColor=S)
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            c.border = BD

    def body(ws, r1, r2, cols):
        for r in range(r1, r2 + 1):
            for i in range(1, cols + 1):
                c = ws.cell(row=r, column=i)
                c.border = BD
                c.alignment = Alignment(vertical="center", wrap_text=True)
                if (r - r1) % 2 == 1:
                    c.fill = PatternFill("solid", fgColor=GY)

    # 评分表
    ws = wb.active
    ws.title = "评分表"
    title(ws, f"面试评分表 · {p['name']}（{p['level']}）　满分 25 分", 5)
    for i, h in enumerate(["序号", "能力项", "得分(1-5)", "候选人原话证据（≥10字）", "定档理由 / 扣分说明"], 1):
        ws.cell(row=2, column=i, value=h)
    hdr(ws, 2, 5)
    for i, k in enumerate(p["keys"], 1):
        r = 2 + i
        ws.cell(row=r, column=1, value=i)
        ws.cell(row=r, column=2, value=IND[k]["name"])
        ws.cell(row=r, column=3, value=None)
        ws.row_dimensions[r].height = 42
    body(ws, 3, 7, 5)
    for r in range(3, 8):
        for i in (1, 2, 3):
            ws.cell(row=r, column=i).alignment = Alignment(horizontal="center", vertical="center")
    ws.cell(row=8, column=1, value="合计")
    ws.merge_cells("A8:B8")
    ws.cell(row=8, column=3, value="=SUM(C3:C7)")
    ws.cell(row=8, column=4, value="满分 25")
    ws.cell(row=9, column=1, value="等级")
    ws.merge_cells("A9:B9")
    ws.cell(row=9, column=3, value='=IF(C8>=20,"非常符合",IF(C8>=15,"符合",IF(C8>=5,"基本匹配","不匹配")))')
    ws.cell(row=9, column=4, value="≥20 非常符合 / 15-19 符合 / 5-14 基本匹配 / <5 不匹配")
    for r in (8, 9):
        for i in range(1, 6):
            c = ws.cell(row=r, column=i)
            c.border = BD
            c.font = Font(bold=True, color="FFFFFF" if r == 8 else "FF1F4E79")
            c.fill = PatternFill("solid", fgColor=P if r == 8 else LT)
            c.alignment = Alignment(horizontal="center" if i != 4 else "left", vertical="center", wrap_text=True)
    ws.merge_cells("A11:E11")
    ws["A11"] = "填法：先按 1-5 分锚定定档，再套辅助修正；证据列必须摘原话，无证据的分数无效。"
    ws["A11"].font = Font(size=9, italic=True)
    for col, w in {"A": 6, "B": 16, "C": 10, "D": 52, "E": 34}.items():
        ws.column_dimensions[col].width = w

    # 评分标准
    ws2 = wb.create_sheet("评分标准")
    title(ws2, "五项能力项 × 1-5 分锚定", 8)
    for i, h in enumerate(["能力项", "AI 测量方式", "1 分", "2 分", "3 分", "4 分", "5 分", "辅助修正项"], 1):
        ws2.cell(row=2, column=i, value=h)
    hdr(ws2, 2, 8)
    for i, k in enumerate(p["keys"], 1):
        r = 2 + i
        d = IND[k]
        ws2.cell(row=r, column=1, value=d["name"])
        ws2.cell(row=r, column=2, value=d["measure"])
        for j, lv in enumerate(d["levels"]):
            ws2.cell(row=r, column=3 + j, value=lv)
        ws2.cell(row=r, column=8, value=d["fix"])
        ws2.row_dimensions[r].height = 78
    body(ws2, 3, 7, 8)
    for col, w in {"A": 14, "B": 30, "C": 20, "D": 20, "E": 22, "F": 22, "G": 26, "H": 30}.items():
        ws2.column_dimensions[col].width = w

    # 必问问题
    ws3 = wb.create_sheet("必问问题")
    title(ws3, "面试必问 5 题 + 追问", 5)
    for i, h in enumerate(["编号", "能力项", "必问问题", "追问", "考察要点"], 1):
        ws3.cell(row=2, column=i, value=h)
    hdr(ws3, 2, 5)
    for i, k in enumerate(p["keys"], 1):
        r = 2 + i
        d = IND[k]
        ws3.cell(row=r, column=1, value=f"Q{i} ★")
        ws3.cell(row=r, column=2, value=d["name"])
        ws3.cell(row=r, column=3, value=d["q"].format(obj=p["obj"]))
        ws3.cell(row=r, column=4, value=d["follow"])
        ws3.cell(row=r, column=5, value=d["define"])
        ws3.row_dimensions[r].height = 58
    body(ws3, 3, 7, 5)
    for col, w in {"A": 8, "B": 14, "C": 44, "D": 28, "E": 28}.items():
        ws3.column_dimensions[col].width = w

    # 素质与红线
    ws4 = wb.create_sheet("素质与红线")
    title(ws4, "通用素质 / 公司特性 / 红线（不计入 25 分）", 4)
    for i, h in enumerate(["类别", "项目", "得分(1-5)", "依据（原话）"], 1):
        ws4.cell(row=2, column=i, value=h)
    hdr(ws4, 2, 4)
    r = 3
    for u in KB["universal"]:
        ws4.cell(row=r, column=1, value="通用素质")
        ws4.cell(row=r, column=2, value=u["name"])
        r += 1
    for c in KB["company"]:
        ws4.cell(row=r, column=1, value="公司特性")
        ws4.cell(row=r, column=2, value=c["name"])
        r += 1
    body(ws4, 3, r - 1, 4)
    for rr in range(3, r):
        for i in (1, 3):
            ws4.cell(row=rr, column=i).alignment = Alignment(horizontal="center", vertical="center")
    ws4.merge_cells(start_row=r + 1, start_column=1, end_row=r + 1, end_column=4)
    ws4.cell(row=r + 1, column=1,
             value="降档规则：通用素质任一项 ≤2 分，总分结论降一档。"
                   "红线：诚信正直≤2 / 稳定意愿≤2 / 客户第一≤2 / 规则意识≤2（财务法务出纳安全岗）/ 信息前后矛盾，命中即淘汰。")
    ws4.cell(row=r + 1, column=1).font = Font(size=9, italic=True, color="FFC00000")
    ws4.cell(row=r + 1, column=1).alignment = Alignment(wrap_text=True, vertical="center")
    ws4.row_dimensions[r + 1].height = 34
    for col, w in {"A": 12, "B": 18, "C": 12, "D": 60}.items():
        ws4.column_dimensions[col].width = w

    out = out or f"/Users/makang/Desktop/{p['idx']:02d}-{p['name']}-{p['level']}-面试评分表.xlsx"
    wb.save(out)
    print(f"✓ 已生成 {out}")


# ---------------------------------------------------------------- json
def cmd_json(kw):
    p = pick(kw)
    d = {k: p[k] for k in ("idx", "name", "level", "dept", "sub", "duty", "report", "hc", "obj")}
    d["indicators"] = [dict(code=k, **IND[k]) for k in p["keys"]]
    print(json.dumps(d, ensure_ascii=False, indent=1))


# ---------------------------------------------------------------- main
ap = argparse.ArgumentParser(add_help=True)
ap.add_argument("cmd", choices=["list", "show", "prompt", "kit", "sheet", "json"])
ap.add_argument("kw", nargs="?", default=None)
ap.add_argument("--out", default=None)
ap.add_argument("--transcript", default=None)
a = ap.parse_args()

if a.cmd == "list":
    cmd_list(a.kw)
elif a.cmd == "show":
    cmd_show(a.kw)
elif a.cmd == "prompt":
    t = open(a.transcript, encoding="utf-8").read() if a.transcript else None
    cmd_prompt(a.kw, t)
elif a.cmd == "kit":
    cmd_kit(a.kw, a.out)
elif a.cmd == "sheet":
    cmd_sheet(a.kw, a.out)
elif a.cmd == "json":
    cmd_json(a.kw)
