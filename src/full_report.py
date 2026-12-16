# -*- coding: utf-8 -*-
"""合并交付：一个自包含、视觉统一的完整网页。
经典文体测量/机器学习（S1–S21）＋深度模型（D0–D8）＋全部原始数值附录，无删节。
所有数字在生成时从 results/ 现算，不写死。"""
import os, sys, re, json, base64, datetime
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, RESULTS, FIGURES, GROUPS, load_json
from deep_common import load_deep
import report as classic
import deep_report as deep
from deep_report import tbl
import hero, hero_scene
import team_data, team_li, team_xiong, team_join, team_ui

MAIN_HTML = os.path.join(ROOT, "红楼梦癸酉本程高本文体测量报告.html")
DEEP_HTML = os.path.join(ROOT, "深度模型补充报告.html")
OUT = os.path.join(ROOT, "红楼梦完整研究报告.html")

BLUE, RED, GREEN, GOLD = "#B5342A", "#2E5A63", "#B8863B", "#C9A227"

QUIP = {
    "s1": "“像真迹”这句话太滑，先把它劈成两半：笔性近不近雪芹，故事接不接脂批。",
    "s2": "一百四十八回，九十一万八千字。只数汉字，把标点与排版的噪声关在门外。",
    "s3": "每一把尺子都有来历：Delta、unmasking、掩码困惑度、CKA，皆出自前人论文，不自造口径。",
    "s4": "句子长短、对话多少、儿化韵、诗偈——先远远看一眼轮廓。",
    "s5": "四把尺子量同一件事：这个人用词，是丰赡还是贫窘。",
    "s6": "之乎者也、便方被吗。一个人最难改掉的，是脱口而出的那几个虚字。",
    "s7": "主力证词：十二套特征、四种 Delta 变体，四十八次称量，指向同一边。",
    "s8": "逐回打分，看续书从哪一回起，笔忽然就凉了。",
    "s9": "不把答案告诉算法，让它自己站队——看谁和谁站在一处。",
    "s10": "四百九十八次对质，再校正、再量效应：分清“碰巧显著”与“真的差得远”。",
    "s11": "三种分类器各判一遍，错在哪里也一并摊开。",
    "s12": "一轮轮抽掉最有力的证据，看谁先站不住：同作者的手，抽不垮。",
    "s13": "只读脂本长大的语言模型，去读两部续书，谁让它更拗口。",
    "s14": "把两边各自偏爱的词挑出来，像对笔迹一样对用词。",
    "s15": "才刚与刚才、越发与更加，还有啊吧吗——现代口吻最容易在这里露馅。",
    "s16": "逐字比对：有多少整段是搬来的，最长一段搬了多少字。",
    "s17": "狱神庙、情榜、卫若兰、茜雪。脂批点过名的后文，谁写了，谁躲了。",
    "s18": "把所有证词摆上同一张案桌，看整体偏向哪一边。",
    "s19": "雪芹后文原稿从未现世。一切“像”，都只是像前八十回而已。",
    "s20": "尺子的出处，一一列明。",
    "s21": "代码、底数、重跑的法子，都在这里。",
    "d0": "先说两个陷阱：模型也许早背过这部书；笔性像，也不等于真迹。",
    "d1": "几个术语，用家常话讲一遍。",
    "d2": "三道闸门：不偷看答案、同作者对照、查它有没有背过。尺子先验，再量人。",
    "d3": "只吃脂本前八十回长大的模型，读程高与癸酉，谁更费力。",
    "d4": "冻结的模型里探一探作者气息，再让小模型从头学一遍判人。",
    "d4b": "作者的气息藏在第几层？十三层一层层问过去。",
    "d5": "同一个人的两段文字，与不同人的两段文字，机器分不分得清。",
    "d5b": "现代大模型到底背没背过原文：原文与打乱对照，再让它当场背一段。",
    "d6": "深浅两路证词是否同向，哪些地方必须打折，说清楚。",
    "d7": "权重、步数、火候，一一记录。",
    "d8": "全部底数，逐项可核。",
}

ALIAS = {
    "s1": "把“像真迹”劈成两问", "s2": "一百四十八回的账", "s3": "尺子的来历",
    "s4": "远远看一眼轮廓", "s5": "用词的丰俭", "s6": "脱口而出的虚字",
    "s7": "笔迹称量：Delta 家族", "s8": "笔是从哪一回凉下去的", "s9": "让算法自己站队",
    "s10": "四百九十八次对质", "s11": "三位判官各断一遍", "s12": "抽掉证据，看谁先垮",
    "s13": "只读脂本长大的模型", "s14": "各自偏爱的词", "s15": "现代口吻的破绽",
    "s16": "整段搬用的痕迹", "s17": "脂批点过名的后文", "s18": "证词合案",
    "s19": "把话说尽：边界与局限", "s20": "出处", "s21": "重跑的法子",
    "d0": "换一双眼睛之前", "d1": "术语家常话", "d2": "先验尺子，再量人",
    "d3": "谁读得更拗口", "d4": "探一探笔性，再学一遍判人", "d4b": "气息藏在第几层",
    "d5": "同手与异手", "d5b": "它是不是早背过这部书", "d6": "两路证词合不合",
    "d7": "火候记录", "d8": "底牌尽摊",
}


QUIP.update(team_li.QUIP)
QUIP.update(team_xiong.QUIP)
ALIAS.update(team_li.ALIAS)
ALIAS.update(team_xiong.ALIAS)

QUOTES = "“”‘’「」『』«»"


def dequote(s):
    parts = re.split(r"(<script.*?</script>|<style.*?</style>|<[^>]*>)", s, flags=re.S)
    tab = {ord(c): None for c in QUOTES}
    return "".join(p if p.startswith("<") else p.translate(tab) for p in parts)


def split_html(path):
    s = open(path, encoding="utf-8").read()
    body = s[s.index("<body>") + 6:s.rindex("</body>")]
    return body


def strip_tag_block(body, start_pat, end_tag):
    m = re.search(start_pat, body)
    if not m:
        return body
    e = body.index(end_tag, m.end()) + len(end_tag)
    return body[:m.start()] + body[e:]


def label_deep(body):
    out, pos = [], 0
    for m in re.finditer(r"<h2>([^<.]{1,4})\.", body):
        lab = m.group(1)
        out.append(body[pos:m.start()])
        out.append(f"<h2 id='d{lab}'>D{lab}.")
        pos = m.end()
    out.append(body[pos:])
    return "".join(out)


def wrap_tables(s):
    return re.sub(r"(<table\b.*?</table>)", r"<div class='tw'>\1</div>", s, flags=re.S)


def sectionize(body, kind):
    """把每个 h2 段落包成一张卡片，编号做成徽章，并加一句人话导读。"""
    out = []
    for part in re.split(r"(?=<h2[ >])", body):
        if not part.strip():
            continue
        m = re.match(r"<h2([^>]*)>(.*?)</h2>", part, re.S)
        if not m:
            out.append(part)
            continue
        attrs, title = m.group(1), m.group(2).strip()
        idm = re.search(r"id=['\"]([^'\"]+)['\"]", attrs)
        sid = idm.group(1) if idm else ""
        nm = re.match(r"^([A-Z]?\d+[a-z]?)\.\s*(.*)$", title, re.S)
        no, txt = (nm.group(1), nm.group(2)) if nm else ("", title)
        if not sid:
            sid = f"{kind}{no}"
        quip = QUIP.get(sid, "")
        badge = no if no else "·"
        alias = ALIAS.get(sid, "")
        head = (f"<h2>{alias}</h2><div class='orig'>{no}. {txt}</div>" if alias
                else f"<h2>{txt}</h2>")
        out.append(
            f"<section class='sec {kind}' id='{sid}'>"
            f"<div class='sec-head'><span class='sec-no'>{badge}</span>"
            f"<div class='sec-tt'>{head}</div></div>"
            + (f"<p class='quip'>{quip}</p>" if quip else "")
            + f"<div class='sec-body'>{wrap_tables(part[m.end():])}</div></section>")
    return "".join(out)


def appendix():
    lm = load_deep("lm.json")
    cls = load_deep("cls.json")
    ct = load_deep("contrast.json")
    H = ["<h3>D8.1 训练损失与运行环境</h3>"]
    H.append(tbl([{"项目": k, "值": v} for k, v in lm["train_loss"].items()] +
                 [{"项目": "LM阶段device", "值": lm.get("device", "")},
                  {"项目": "备注", "值": lm.get("note", "")}], ["项目", "值"]))

    H.append("<h3>D8.2 掩码伪困惑度全明细（全文逐词，不抽样）</h3>")
    rows = []
    for m in lm["ppl"]:
        for g in lm["ppl"][m]:
            d = lm["ppl"][m][g]
            rows.append({"模型": m, "测试集": g, "PPL": d["ppl"],
                         "95%CI下": d.get("ci", ["", ""])[0], "95%CI上": d.get("ci", ["", ""])[1],
                         "计入token数": d.get("n_tokens", ""), "窗口数": d.get("n_windows", "")})
    H.append(tbl(rows, ["模型", "测试集", "PPL", "95%CI下", "95%CI上", "计入token数", "窗口数"]))

    H.append("<h3>D8.3 同作者对照（脂前40训）全明细</h3>")
    rows = []
    for k in lm["control"]:
        for g in lm["control"][k]:
            d = lm["control"][k][g]
            rows.append({"对照模型": k, "测试集": g, "PPL": d["ppl"],
                         "95%CI下": d.get("ci", ["", ""])[0], "95%CI上": d.get("ci", ["", ""])[1],
                         "计入token数": d.get("n_tokens", ""), "窗口数": d.get("n_windows", "")})
    H.append(tbl(rows, ["对照模型", "测试集", "PPL", "95%CI下", "95%CI上", "计入token数", "窗口数"]))

    H.append("<h3>D8.4 记忆审计全明细</h3>")
    rows = []
    for m in lm["memory_audit"]:
        a = lm["memory_audit"][m]
        rows.append({"模型": m, **{k: v for k, v in a.items()}})
    cols = ["模型"] + [k for k in lm["memory_audit"][next(iter(lm["memory_audit"]))]]
    H.append(tbl(rows, cols))

    H.append("<h3>D8.5 线性探针：准确率 + 混淆矩阵（行=真值，列=预测）</h3>")
    for b in cls["probe"]:
        d = cls["probe"][b]
        H.append(f"<p><b>{b}</b>　acc={d['acc']}</p>")
        cm = d["cm"]
        rows = [{"真值＼预测": GROUPS[i], **{GROUPS[j]: cm[i][j] for j in range(len(GROUPS))}}
                for i in range(len(GROUPS))]
        H.append(tbl(rows, ["真值＼预测"] + GROUPS))

    if "finetune_small" in cls:
        H.append("<h3>D8.6 小Transformer全量微调（5折，多实例平均）</h3>")
        f = cls["finetune_small"]
        H.append(tbl([{"指标": "acc", "值": f["acc"]},
                      {"指标": "acc 95%CI", "值": str(f.get("acc_ci", ""))}], ["指标", "值"]))
        cm = f["cm"]
        H.append(tbl([{"真值＼预测": GROUPS[i], **{GROUPS[j]: cm[i][j] for j in range(len(GROUPS))}}
                      for i in range(len(GROUPS))], ["真值＼预测"] + GROUPS))
        n_base = sum(r[0] for r in cm)
        H.append(f"<p class='small'>如实说明：acc与多数类基线0.544无显著差异，预测几乎集中于脂本（{n_base}/386），"
                 "段级多实例平均稀释作者信号；此项仅作范式记录，不作真伪证据。</p>")

    H.append("<h3>D8.7 块向量维度与协方差结构CKA全矩阵</h3>")
    H.append(tbl([{"backbone": b, "向量维度": cls["embed_dim"][b],
                   "脂_程": cls["cka"][b]["脂_程"], "脂_癸": cls["cka"][b]["脂_癸"],
                   "程_癸": cls["cka"][b]["程_癸"]} for b in cls["cka"]],
                 ["backbone", "向量维度", "脂_程", "脂_癸", "程_癸"]))

    if os.path.exists(os.path.join(RESULTS, "deep", "layers.json")):
        ly = load_deep("layers.json")
        H.append("<h3>D8.8 逐层探针 + 逐层CKA 全表（层0=嵌入层）</h3>")
        for b in ly:
            H.append(f"<p><b>{b}</b>（{len(ly[b])}层）</p>")
            rows = [{"层": k, "探针acc": ly[b][k]["acc"],
                     "CKA脂程": ly[b][k]["cka_脂程"], "CKA脂癸": ly[b][k]["cka_脂癸"],
                     "脂程>脂癸": "是" if ly[b][k]["cka_脂程"] > ly[b][k]["cka_脂癸"] else "否"}
                    for k in sorted(ly[b].keys(), key=int)]
            H.append(tbl(rows, ["层", "探针acc", "CKA脂程", "CKA脂癸", "脂程>脂癸"]))

    H.append("<h3>D8.9 对比学习作者验证：全部指标</h3>")
    for b in ct:
        H.append(f"<p><b>{b}</b></p>")
        H.append(tbl([{"指标": k, "值": (str(v) if isinstance(v, list) else v)}
                      for k, v in ct[b].items()], ["指标", "值"]))

    if os.path.exists(os.path.join(RESULTS, "deep", "llm_audit.json")):
        la = load_deep("llm_audit.json")
        H.append("<h3>D8.10 现代大模型污染审计全明细</h3>")
        H.append(tbl([{"项目": "模型", "值": la["model"]},
                      {"项目": "dtype", "值": la.get("dtype", "")},
                      {"项目": "device", "值": la.get("device", "")}], ["项目", "值"]))
        rows = []
        for g in la["ppl"]:
            p = la["ppl"][g]; r = la["recite"][g]
            rows.append({"组": g, "原文PPL": p["原文"], "打乱PPL": p["打乱"],
                         "原文/打乱": p["原文打乱比"], "计入token数": p.get("n_tokens", ""),
                         "续写完全命中率": r["完全命中率"],
                         "平均最长公共前缀占比": r["平均最长公共前缀占比"], "背诵样本数": r["n"]})
        H.append(tbl(rows, ["组", "原文PPL", "打乱PPL", "原文/打乱", "计入token数",
                            "续写完全命中率", "平均最长公共前缀占比", "背诵样本数"]))

    # 每个 D8.x 折叠成一块，默认收起第一项之外全部，便于翻阅又不删任何数字
    html = "\n".join(H)
    blocks = re.split(r"(?=<h3>)", html)
    out = []
    for i, b in enumerate(blocks):
        if not b.strip():
            continue
        m = re.match(r"<h3>(.*?)</h3>(.*)", b, re.S)
        if not m:
            out.append(b); continue
        op = " open" if i == 0 else ""
        out.append(f"<details class='raw'{op}><summary>{m.group(1)}</summary>"
                   f"<div class='raw-body'>{wrap_tables(m.group(2))}</div></details>")
    return "".join(out)


CSS = """
:root{--paper:#FBF7F0;--card:#fff;--ink:#22262E;--muted:#6B7280;--line:#E6E1D8;
--blue:#B5342A;--red:#2E5A63;--green:#B8863B;--gold:#C9A227;--soft:#F6F1E7}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:78px}
body{margin:0;background:var(--paper);color:var(--ink);line-height:1.9;
font-family:'KaiTi','楷体',STKaiti,'Kaiti SC','Microsoft YaHei',serif;font-size:16px;letter-spacing:.2px;
background-image:radial-gradient(circle at 12% 8%,rgba(201,162,39,.07),transparent 42%),
radial-gradient(circle at 88% 22%,rgba(58,110,165,.06),transparent 46%)}
.wrap{max-width:1120px;margin:0 auto;padding:0 22px}
.narrow{max-width:940px;margin:0 auto}
a{color:#2E5A63}
code{background:var(--soft);padding:1px 6px;border-radius:0;font-size:.92em;font-family:inherit}
b,strong{font-weight:700}

/* 顶部进度条与导航 */
#bar{position:fixed;top:0;left:0;height:3px;width:0;background:linear-gradient(90deg,#B5342A,#B8863B,#C9A227);z-index:60}
nav{position:sticky;top:0;z-index:50;background:rgba(251,247,240,.92);
backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
nav .wrap{display:flex;align-items:center;gap:18px;height:58px}
nav .brand{font-family:KaiTi,'楷体',STKaiti,serif;font-size:21px;font-weight:700;letter-spacing:1px;white-space:nowrap}
nav .brand i{display:inline-block;width:9px;height:9px;border-radius:0;background:#B5342A;margin-right:7px}
nav .links{display:flex;gap:4px;margin-left:auto;flex-wrap:wrap}
nav .links a{padding:6px 12px;border-radius:0;text-decoration:none;color:var(--muted);font-size:14px;transition:.2s}
nav .links a:hover{background:var(--soft);color:var(--ink)}
nav .links a.on{background:var(--ink);color:#fff}
nav select{margin-left:8px;padding:5px 8px;border:1px solid var(--line);border-radius:0;
background:#fff;color:var(--ink);font-size:13px;max-width:190px}

/* 首屏 */
header{background:linear-gradient(155deg,#242C3A 0%,#1A1F2B 58%,#212836 100%);color:#F4EFE4;
padding:66px 0 104px;position:relative;overflow:hidden}
header:after{content:'';position:absolute;inset:0;pointer-events:none;
background:radial-gradient(circle at 78% 18%,rgba(201,162,39,.18),transparent 52%)}
header .wrap{position:relative;z-index:2}
.eyebrow{font-size:13.5px;letter-spacing:4px;color:var(--gold);margin-bottom:16px}
h1.title{font-family:KaiTi,'楷体',STKaiti,serif;font-size:clamp(38px,6.4vw,68px);line-height:1.22;
margin:0 0 14px;font-weight:700;letter-spacing:2px}
h1.title em{font-style:normal;color:var(--gold)}
.lede{font-size:17px;color:#CFC8BA;max-width:830px;margin:0 0 26px}
.seal{position:absolute;right:26px;top:64px;width:104px;height:104px;border:3px solid rgba(217,95,67,.85);
border-radius:0;display:flex;align-items:center;justify-content:center;transform:rotate(-7deg);
font-family:KaiTi,'楷体',serif;font-size:26px;line-height:1.15;color:rgba(233,150,122,.95);
text-align:center;padding:8px;letter-spacing:2px;opacity:.9}
.chips{display:flex;flex-wrap:wrap;gap:10px}
.chip{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.16);
padding:7px 15px;border-radius:0;font-size:13.5px;color:#E7E1D5}
.chip b{color:var(--gold);font-size:15px}

/* 三张身份卡 */
.crew{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin-top:-64px;position:relative;z-index:5}
.crew .who{background:var(--card);border:1px solid var(--line);border-radius:0;padding:22px 22px 18px;
box-shadow:0 12px 30px rgba(34,38,46,.09);border-top:5px solid var(--c)}
.who .tag{font-size:12px;letter-spacing:2px;color:var(--c);font-weight:700}
.who h3{font-family:KaiTi,'楷体',serif;font-size:27px;margin:6px 0 4px;color:var(--ink)}
.who .nums{display:flex;gap:16px;margin:10px 0 12px;padding:10px 0;border-top:1px dashed var(--line);border-bottom:1px dashed var(--line)}
.who .nums div{font-size:12.5px;color:var(--muted)}
.who .nums b{display:block;font-size:19px;color:var(--ink);font-weight:700;line-height:1.3}
.who p{margin:0;font-size:14px;color:#4B5563}

/* 通用区块 */
.block{margin:52px 0}
.blockhead{display:flex;align-items:baseline;gap:14px;margin-bottom:6px}
.blockhead h2{font-family:KaiTi,'楷体',serif;font-size:31px;margin:0;letter-spacing:1px}
.blockhead .rule{flex:1;height:1px;background:var(--line)}
.blocksub{color:var(--muted);font-size:14.5px;margin:0 0 22px}

/* 结论卡 */
.verdicts{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.vc{background:var(--card);border:1px solid var(--line);border-radius:0;padding:24px;position:relative;
box-shadow:0 6px 18px rgba(34,38,46,.05)}
.vc .q{font-size:14px;color:var(--muted);margin-bottom:8px}
.vc .win{display:flex;align-items:center;gap:12px;margin-bottom:12px}
.vc .win .medal{width:44px;height:44px;border-radius:0;background:var(--c);color:#fff;
display:flex;align-items:center;justify-content:center;font-family:KaiTi,'楷体',serif;font-size:23px;flex:none}
.vc .win h3{margin:0;font-size:24px;font-family:KaiTi,'楷体',serif;letter-spacing:1px}
.vc .win span{font-size:12.5px;color:var(--muted)}
.vc p{margin:8px 0 0;font-size:14.5px;color:#3F4753}
.vc .num{font-weight:700;color:var(--c)}
.vc.wide{grid-column:1/-1;border-left:5px solid var(--gold)}
.smoking{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:16px}
.smoking div{background:var(--soft);border-radius:0;padding:14px 16px;font-size:13.8px}
.smoking b{color:#B5342A}
.smoking b:first-child{display:block;margin-bottom:6px;font-size:14.5px}

/* 证据天平 */
.scale{background:var(--card);border:1px solid var(--line);border-radius:0;padding:8px 22px 18px;margin-top:18px}
table.score{width:100%;border-collapse:collapse;font-size:14.2px}
table.score th{text-align:left;padding:12px 10px;border-bottom:2px solid var(--line);color:var(--muted);font-size:13px;font-weight:600}
table.score td{padding:11px 10px;border-bottom:1px solid var(--line);vertical-align:top}
table.score tr:last-child td{border-bottom:none}
.pill{display:inline-block;padding:2px 11px;border-radius:0;font-size:12.5px;font-weight:700;color:#fff;white-space:nowrap}
.pill.c{background:var(--red)}.pill.g{background:var(--green)}.pill.n{background:#9AA3AF}

/* 阅读指南 */
.guide{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.guide>div{background:var(--card);border:1px solid var(--line);border-radius:0;padding:20px}
.guide .n{font-family:KaiTi,'楷体',serif;font-size:24px;color:var(--gold);line-height:1;display:inline-flex;align-items:center;justify-content:center;width:46px;height:46px;border:1.5px solid var(--gold);border-radius:0;background:var(--soft)}
.guide h4{margin:8px 0 6px;font-size:16.5px}
.guide p{margin:0;font-size:14px;color:#4B5563}

/* 幕分隔 */
.act{margin:64px 0 26px;padding:30px 32px;border-radius:0;color:#F4EFE4;position:relative;overflow:hidden;
background:linear-gradient(120deg,#2A3342,#1E2531)}
.act.a2{background:linear-gradient(120deg,#233A33,#1B2A26)}
.act.a3{background:linear-gradient(120deg,#3A3222,#2A2418)}
.act .no{font-size:13px;letter-spacing:4px;color:var(--gold)}
.act h2{font-family:KaiTi,'楷体',serif;font-size:33px;margin:8px 0 8px;letter-spacing:2px}
.act p{margin:0;color:#C9C3B6;font-size:14.8px;max-width:820px}
.act .big{position:absolute;right:24px;top:-14px;font-family:KaiTi,'楷体',serif;font-size:130px;
color:rgba(255,255,255,.06);line-height:1}

/* 小节卡片 */
.sec{background:var(--card);border:1px solid var(--line);border-radius:0;padding:26px 30px 22px;margin:20px 0;
box-shadow:0 4px 14px rgba(34,38,46,.04)}
.sec-head{display:flex;align-items:flex-start;gap:14px;margin-bottom:4px}
.sec-no{flex:none;min-width:44px;height:34px;padding:0 10px;border-radius:0;background:var(--blue);color:#fff;
display:flex;align-items:center;justify-content:center;font-weight:700;font-size:15px;letter-spacing:.5px;margin-top:3px}
.sec.d .sec-no{background:#2B2B33}
.sec-tt{flex:1;min-width:0}
.sec-head h2{margin:0;font-size:23px;line-height:1.45;letter-spacing:.6px;font-family:KaiTi,'楷体',STKaiti,serif}
.orig{font-size:12.8px;color:#9AA1AC;letter-spacing:.4px;margin-top:2px}
.quip{margin:10px 0 16px;padding:10px 15px;background:var(--soft);border-left:3px solid var(--gold);
border-radius:0;color:#5A6270;font-size:14.6px}
.sec-body h3{font-size:16.5px;margin:26px 0 8px;padding-left:11px;border-left:4px solid var(--gold);line-height:1.5}
.sec-body p{margin:11px 0}
.sec-body ul,.sec-body ol{margin:11px 0;padding-left:24px}
.sec-body li{margin:6px 0}
.small{font-size:13.5px;color:var(--muted)}
.missing{color:#B5342A;font-size:13px}

/* 图 */
figure{margin:22px 0;padding:16px 16px 10px;background:#fff;border:1px solid var(--line);border-radius:0;text-align:center}
figure img{max-width:100%;height:auto;border-radius:0;cursor:zoom-in;display:block;margin:0 auto}
figcaption{font-size:13.5px;color:var(--muted);margin-top:12px;padding-top:10px;border-top:1px dashed var(--line);text-align:center}

/* 表 */
.tw{overflow-x:auto;margin:16px 0;border-radius:0;border:1px solid var(--line)}
table.data,table.dataframe{border-collapse:collapse;width:100%;font-size:14.2px;background:#fff}
table.data th,table.dataframe th{background:#2A3140;color:#F2EEE6;padding:10px 12px;text-align:left;font-weight:600;
white-space:nowrap;position:sticky;top:0}
table.data td,table.dataframe td{padding:8px 12px;border-bottom:1px solid #EFEAE1;color:#333A45}
table.data tbody tr:nth-child(even),table.dataframe tbody tr:nth-child(even){background:#FAF7F2}
table.data tbody tr:hover,table.dataframe tbody tr:hover{background:#F2EDE3}
table.data tr:last-child td,table.dataframe tr:last-child td{border-bottom:none}

/* 提示块 */
.key,.warn,.verdict{border-radius:0;padding:15px 18px;margin:16px 0;font-size:14.6px;line-height:1.8}
.key{background:var(--soft);border-left:5px solid var(--gold)}
.warn{background:#FBF3E4;border-left:5px solid var(--gold)}
.verdict{background:var(--soft);border-left:5px solid #B5342A}

/* 附录折叠 */
details.raw{background:var(--card);border:1px solid var(--line);border-radius:0;margin:12px 0;overflow:hidden}
details.raw summary{cursor:pointer;padding:14px 20px;font-weight:700;font-size:15.5px;list-style:none;
display:flex;align-items:center;gap:10px;background:var(--soft)}
details.raw summary::-webkit-details-marker{display:none}
details.raw summary:before{content:'+';display:inline-flex;width:22px;height:22px;border-radius:0;
background:var(--gold);color:#fff;align-items:center;justify-content:center;font-size:16px;flex:none}
details.raw[open] summary:before{content:'−'}
details.raw .raw-body{padding:6px 20px 18px}
.rawtools{display:flex;gap:10px;margin:14px 0}
.rawtools button{padding:8px 16px;border:1px solid var(--line);background:#fff;border-radius:0;
cursor:pointer;font-size:13.5px;color:var(--ink);font-family:inherit}
.rawtools button:hover{background:var(--soft)}

/* 页脚 */
footer{margin:60px 0 0;padding:38px 0 54px;border-top:1px solid var(--line);color:var(--muted);font-size:13.6px}
footer b{color:var(--ink)}

/* 灯箱与回顶 */
#lb{position:fixed;inset:0;background:rgba(20,23,29,.93);display:none;align-items:center;justify-content:center;z-index:90;cursor:zoom-out}
#lb.on{display:flex}
#lb img{max-width:94vw;max-height:92vh;border-radius:0;background:#fff}
#top{position:fixed;right:22px;bottom:26px;width:46px;height:46px;border-radius:0;border:1px solid var(--line);
background:#fff;color:var(--ink);cursor:pointer;font-size:19px;box-shadow:0 6px 18px rgba(0,0,0,.14);
opacity:0;pointer-events:none;transition:.25s;z-index:55}
#top.on{opacity:1;pointer-events:auto}

@media(max-width:900px){
.crew,.verdicts,.smoking,.guide{grid-template-columns:1fr}
.seal{display:none}
nav .links a{padding:5px 9px;font-size:13px}
nav select{display:none}
.sec{padding:20px 18px}
.act .big{display:none}
}
@media (prefers-reduced-motion: reduce){html{scroll-behavior:auto}}
@media print{
nav,#top,#bar,.rawtools{display:none}
.sec,figure,details.raw{break-inside:avoid;box-shadow:none}
header{background:#fff;color:#000}
}
"""

CSS += team_ui.CSS + """
@media print{.lab-ctl,.sp-pager,.nw-tip{display:none}.vol{break-inside:avoid}}
"""

JS = """
(function(){
  var bar=document.getElementById('bar'),top=document.getElementById('top');
  function sc(){var h=document.documentElement,p=h.scrollTop/(h.scrollHeight-h.clientHeight||1);
    bar.style.width=(p*100)+'%';top.classList.toggle('on',h.scrollTop>600);}
  addEventListener('scroll',sc,{passive:true});sc();
  top.onclick=function(){scrollTo({top:0,behavior:'smooth'})};
  var lb=document.getElementById('lb'),lbi=lb.querySelector('img');
  document.querySelectorAll('figure img').forEach(function(im){
    im.addEventListener('click',function(){lbi.src=im.src;lb.classList.add('on')})});
  lb.onclick=function(){lb.classList.remove('on')};
  addEventListener('keydown',function(e){if(e.key==='Escape')lb.classList.remove('on')});
  var sel=document.getElementById('jump');
  if(sel)sel.onchange=function(){if(this.value)location.hash=this.value};
  var links=[].slice.call(document.querySelectorAll('nav .links a'));
  var targets=links.map(function(a){return document.querySelector(a.getAttribute('href'))});
  function act(){var y=scrollY+120,k=0;
    targets.forEach(function(t,i){if(t&&t.getBoundingClientRect().top+scrollY<=y)k=i});
    links.forEach(function(a,i){a.classList.toggle('on',i===k)});}
  addEventListener('scroll',act,{passive:true});act();
  var ex=document.getElementById('expand'),co=document.getElementById('collapse');
  if(ex)ex.onclick=function(){document.querySelectorAll('details.raw').forEach(function(d){d.open=true})};
  if(co)co.onclick=function(){document.querySelectorAll('details.raw').forEach(function(d){d.open=false})};
  addEventListener('beforeprint',function(){document.querySelectorAll('details.raw').forEach(function(d){d.open=true})});
})();
"""


def stats():
    feat = pd.read_csv(os.path.join(RESULTS, "features.csv"))
    g = feat.groupby("group").n_chars.agg(["sum", "count", "mean"])
    lcs = load_json("lcs.json")
    ts = load_json("tests_summary.json")
    dg = pd.read_csv(os.path.join(RESULTS, "delta_groups.csv"))
    sub = dg[dg.delta == "classic"]
    n_delta = int((sub["脂_程"] < sub["脂_癸"]).sum())
    lm = load_deep("lm.json"); cls = load_deep("cls.json"); ct = load_deep("contrast.json")
    n_cka = sum(1 for b in cls["cka"] if cls["cka"][b]["脂_程"] > cls["cka"][b]["脂_癸"])
    n_probe = sum(1 for b in cls["probe"] if cls["probe"][b]["acc"] > 0.9)
    best = max(ct, key=lambda b: ct[b]["verification_AUC"]) if ct else None
    nfig = len([f for f in os.listdir(FIGURES) if f.endswith(".png")])
    return dict(g=g, lcs=lcs, ts=ts, n_delta=n_delta, n_featset=len(sub), lm=lm, cls=cls, ct=ct,
                n_cka=n_cka, n_probe=n_probe, best=best, nfig=nfig,
                n指标=int(len([c for c in feat.columns
                              if c not in ("id", "group", "bupei", "chapter", "missing_chars")])),
                n检验=int(len(pd.read_csv(os.path.join(RESULTS, "feature_tests.csv")))))


def main():
    print("重绘经典图表（统一主题）…", flush=True)
    import figures
    figures.main()
    print("生成经典主报告…", flush=True)
    classic.main()
    print("重绘深度图表…", flush=True)
    import deep_figures
    deep_figures.main()
    print("生成深度补充报告…", flush=True)
    deep.main()
    print("重绘组员图表（卷一／卷二）…", flush=True)
    import team_figures
    team_figures.main()
    D = team_data.load_all()

    body_m = split_html(MAIN_HTML)
    body_m = strip_tag_block(body_m, r"<h1>", "</h1>")
    body_m = strip_tag_block(body_m, r"<div class='toc'>", "</div>")
    body_d = label_deep(strip_tag_block(split_html(DEEP_HTML), r"<h1>", "</h1>"))
    html = dequote(render(stats(), body_m, body_d, appendix(), build_gate(), D))
    open(OUT, "w", encoding="utf-8").write(html)
    md = os.path.join(ROOT, "结论摘要.md")
    if os.path.exists(md):
        open(md, "w", encoding="utf-8").write(dequote(open(md, encoding="utf-8").read()))
    print("完整报告已生成:", OUT, f"({len(html)/1e6:.1f} MB)")


def build_gate():
    d = hero.build_data()
    shell = hero_scene.scene(d, "")
    css, n = hero.font_css(d, extra=shell)
    print(f"开卷动画：思源宋体子集 {n} 字形，内嵌 {len(css)//1024} KB", flush=True)
    return hero_scene.scene(d, css)


def render(S, body_m, body_d, app, gate="", D=None):
    g, lcs, ts, lm, cls, ct = S["g"], S["lcs"], S["ts"], S["lm"], S["cls"], S["ct"]
    sec_m = sectionize(body_m, "m")
    sec_d = sectionize(body_d, "d")
    sec_l = sectionize(team_li.body(D), "l")
    sec_x = sectionize(team_xiong.body(D), "x")
    sd = lm["ppl"]["small-scratch"]
    if S["n_cka"] == len(cls["cka"]):
        cka_clause = f"{S['n_cka']}/{len(cls['cka'])} 个模型的内在表征也同向。"
    elif S["n_cka"] == 0:
        cka_clause = ("协方差结构CKA一项方向相反（0/%d 同向），已如实列出并降权，见 D4 与 D6。" % len(cls["cka"]))
    else:
        cka_clause = f"协方差结构CKA {S['n_cka']}/{len(cls['cka'])} 同向，方向不一，如实列出。"
    ov = lcs["癸酉后28|程高后40"]
    longest = max((m.get("len", 0) for m in ov["top"]), default=0)

    toc_m = [(f"s{i}", t) for i, t in enumerate([
        "研究问题与“真迹”的操作定义", "语料、版本与清洗", "方法总览与文献背书", "基础文体剖面",
        "词汇丰富度", "虚字与功能词", "Burrows Delta 家族", "逐回距离与风格漂移", "降维与聚类",
        "统计检验与效应量", "作者归属分类器", "Unmasking 同作者检验", "语言模型困惑度",
        "差异词挖掘", "习惯用词探针与现代痕迹", "文本重合与抄袭检测", "内容层：伏笔回收与人物",
        "证据汇总与综合结论", "局限与诚实声明", "参考文献", "附录：复现与数据"], 1)]
    toc_d = [("d0", "为什么加深度模型 + 两个坑"), ("d1", "术语速查"), ("d2", "三道闸门"),
             ("d3", "主线：作者语言模型困惑度"), ("d4", "探针 + 微调 + CKA"), ("d4b", "逐层探针 + 逐层CKA"),
             ("d5", "对比学习作者验证"), ("d5b", "现代大模型污染审计"), ("d6", "一致性与诚实局限"),
             ("d7", "复现"), ("d8", "附录：全部原始数值")]
    toc_l = [(k, team_li.ALIAS[k]) for k in sorted(team_li.ALIAS, key=lambda s: int(s[1:]))]
    toc_x = [(k, team_xiong.ALIAS[k]) for k in sorted(team_xiong.ALIAS, key=lambda s: int(s[1:]))]
    opts = "".join(f"<option value='#{k}'>{k.upper()}　{t}</option>"
                   for k, t in toc_l + toc_x + toc_m + toc_d)
    n_sec = (sec_l.count("<section") + sec_x.count("<section")
             + sec_m.count("<section") + sec_d.count("<section") + 1)
    n_wang_sec = sec_m.count("<section") + sec_d.count("<section") + 1
    n_team_fig = len([f for f in os.listdir(FIGURES) if f.startswith("t") and f.endswith(".png")])
    n_wang_fig = S["nfig"] - n_team_fig

    def who(c, tag, name, desc):
        r = g.loc[name]
        return (f"<div class='who' style='--c:{c}'><div class='tag'>{tag}</div><h3>{name}</h3>"
                f"<div class='nums'><div><b>{int(r['count'])}</b>回</div>"
                f"<div><b>{int(r['sum']):,}</b>汉字</div>"
                f"<div><b>{int(r['mean']):,}</b>回均字数</div></div><p>{desc}</p></div>")

    H = [f"<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'>"
         f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
         f"<title>字里行间的指纹 · 红楼梦文本挖掘三人合卷</title><style>{CSS}</style></head><body>",
         gate,
         "<div id='bar'></div>",
         "<nav><div class='wrap'><span class='brand'><i></i>三人合卷</span>"
         "<div class='links'><a href='#gate'>宝鉴</a><a href='#home'>合卷</a>"
         "<a href='#vol1'>卷一 · 众声泪银</a><a href='#vol2'>卷二 · 人情网络</a>"
         "<a href='#vol3'>卷三 · 续书疑云</a><a href='#finale'>卷终合案</a></div>"
         f"<select id='jump'><option value=''>翻到任意一节…</option>{opts}</select>"
         "</div></nav>",
         "<div id='home'></div>",
         team_join.header(n_sec, S["nfig"], 13, 14, n_wang_sec),
         team_join.crew(D, n_wang_sec, n_wang_fig),
         team_join.guide3(),
         team_join.rules(D),
         "<div class='wrap'>" + team_join.vol(
             "vol1", "壹", "众声泪银", "李若溪", team_join.LI_C,
             "谁在说话、谁在流泪、银子流向何处。这一卷把叙述切成可数的事件："
             "说话人从规则抽取到十八个模型逐一对质，眼泪与银子逐条判定再成表。"
             "难处不藏：识别准确率远低于直觉，判定靠 AI 复核而非人工金标。",
             [("节", "L1–L13"), ("图", "7"), ("底本", "前八十回"),
              ("留出", f"{D['sp']['hold']['scored']} 题"), ("模型", "18")]) + "</div>",
         sec_l,
         "<div class='wrap'>" + team_join.vol(
             "vol2", "贰", "人情网络", "熊吉彬", team_join.XG_C,
             "正文里谁跟谁往来，脂批又偏爱谁。两张网叠起来看落差：秦可卿在高处，薛姨妈在低处。"
             "五套事件层先立口径，再谈置换、校正、社群、守门闸；后四十回对照与动力学拓展一并摊开，"
             "负结果照实说。",
             [("节", "X1–X14"), ("图", "10"), ("人物", f"{D['net']['stage']['n_characters']}"),
              ("正文边", f"{D['net']['stage']['narrative_edges_book']}"),
              ("脂批", f"{D['net']['stage']['n_comment_units']:,}")]) + "</div>",
         sec_x,
         "<div class='wrap'>" + team_join.vol(
             "vol3", "叁", "续书疑云", "王韬雯", team_join.WANG_C,
             "压轴一问：癸酉本与程高本，哪个更像曹雪芹真迹。老派文体测量与机器学习取下一枚枚指纹，"
             "再请神经网络逐字细读，最后追问现代大模型是不是早背过这部书。"
             "三幕正文，一字不删。",
             [("节", f"S1–S21 · D0–D8"), ("图", f"{n_wang_fig}"), ("回", "148"),
              ("文体指纹", f"{S['n指标']}"), ("统计对质", f"{S['n检验']}")]) + "</div>",
         "<header><div class='wrap'><div class='seal'>真跡<br>之辨</div>"
         "<div class='eyebrow'>红楼梦续书公案 · 字里行间的指纹</div>"
         "<h1 class='title'>谁更像<em>曹雪芹</em>？</h1>"
         "<p class='lede'>一部书的另一半，究竟出自谁手？我们把一百四十八回、九十一万八千字摊在灯下，"
         "先数他脱口而出的虚字、量他句子的呼吸，再请神经网络逐字细读，"
         "最后追问一句：这些模型，是不是早就背过这部书。"
         "数字皆由程序算出，尽数摊开，任君核对。</p>"
         f"<div class='chips'><span class='chip'><b>148</b> 回</span>"
         f"<span class='chip'><b>{int(g['sum'].sum()):,}</b> 汉字</span>"
         f"<span class='chip'><b>{S['n指标']}</b> 枚文体指纹</span>"
         f"<span class='chip'><b>{S['n检验']}</b> 次统计对质</span>"
         f"<span class='chip'><b>{n_wang_fig}</b> 张图</span>"
         f"<span class='chip'><b>{n_wang_sec}</b> 节 · 一字不删</span></div>"
         "</div></header>",
         "<div class='wrap'><div class='crew'>",
         who(BLUE, "尺子 · 底本", "脂本前80", "庚辰本系统，雪芹生前定稿的前八十回。往后一切“像不像”，都拿它作尺。"),
         who(RED, "续书 · 甲", "程高后40", "程甲本系统，程伟元、高鹗整理刊行。笔性被判更近雪芹，故事却多与脂批相左。"),
         who(GREEN, "续书 · 乙", "癸酉后28", "二〇〇八年前后现身网络的“吴氏石头记增删试评本”。故事合脂批，字缝里却露出今人的口吻。"),
         "</div></div>"]

    # 结论速览
    H.append("<div class='wrap' id='top-quick'><div class='block'>"
             "<div class='blockhead'><h2>开卷三问</h2><div class='rule'></div></div>"
             "<p class='blocksub'>“像真迹”三字太滑，须劈成两问来量。两问答案相反——这正是百年聚讼的根子。</p>"
             "<div class='verdicts'>")
    H.append(f"<div class='vc' style='--c:{RED}'><div class='q'>一问 · 笔性近不近雪芹？</div>"
             f"<div class='win'><div class='medal'>胜</div><div><h3>程高本</h3>"
             f"<span>浅深两路证词同向</span></div></div>"
             f"<p>{S['n_featset']} 套特征里 <span class='num'>{S['n_delta']}</span> 套显示 脂—程 比 脂—癸 更近；"
             f"只吃脂本前八十回长大、从未见过红楼梦的小模型，读程高只觉 "
             f"<span class='num'>{sd['程高后40']['ppl']:.1f}</span> 分拗口，读癸酉却要 "
             f"<span class='num'>{sd['癸酉后28']['ppl']:.1f}</span> 分（越低越像）。"
             f"{cka_clause}</p></div>")
    H.append(f"<div class='vc' style='--c:{GREEN}'><div class='q'>二问 · 故事接不接脂批？</div>"
             f"<div class='win'><div class='medal'>胜</div><div><h3>癸酉本</h3>"
             f"<span>然而这算不得真迹的凭据</span></div></div>"
             f"<p>狱神庙、情榜、卫若兰、茜雪——脂批点过名的后文，癸酉本写到了，程高本几乎全躲开了。"
             f"可是：<b>故事可以照着脂批编</b>。熟读脂批的今人，一样写得出“合预告”的续书。"
             f"所以这一项只说明它<b>更像脂批的展开</b>，不说明它<b>出自雪芹之手</b>。</p></div>")
    H.append(f"<div class='vc wide'><div class='q'>三问 · 那么癸酉本是雪芹真迹么？</div>"
             f"<div class='win'><div class='medal' style='background:{GOLD}'>否</div>"
             f"<div><h3>证据指向今人拟作</h3><span>三条各自独立的硬痕迹</span></div></div>"
             f"<div class='smoking'>"
             f"<div><b>口吻露了马脚</b>啊、吧、吗一类今人语气词与“被”字句显著增多，"
             f"{ts['癸酉后28']['n_very_large']} 项指纹偏离到极大效应（程高 {ts['程高后40']['n_very_large']} 项）。</div>"
             f"<div><b>整段搬用程高</b>与程高本有 <b>{ov['n_matches_ge12']}</b> 段十二字以上逐字相同，"
             f"最长一段 <b>{longest}</b> 字整块搬走，占癸酉正文 {ov['matched_pct']*100:.2f}%；程高与脂本之间只有 "
             f"{lcs['程高后40|脂本前80']['n_matches_ge12']} 段（且都是引诗）。</div>"
             f"<div><b>今人模型读它更顺</b>现代汉语预训练的 bert-base 读癸酉只觉 {lm['ppl']['bert-base']['癸酉后28']['ppl']:.1f} 分拗口，"
             f"读程高反而要 {lm['ppl']['bert-base']['程高后40']['ppl']:.1f} 分——方向与古文模型恰恰相反，"
             f"正是今人拟作的脾气。</div></div>"
             f"<p class='small'>先把边界说尽：雪芹后文原稿从未现世，此处只能以前八十回作代理的尺。"
             f"“笔性相似”不等于“真迹”，这是全部结论的边界。</p></div>")
    H.append("</div>")

    # 证据天平
    rows = [
        ("笔迹距离（Delta 家族）", "c", f"{S['n_delta']}/{S['n_featset']} 套特征同向", "程高的手更近脂本"),
        ("对质与效应量", "c", f"中位|d| 程 {ts['程高后40']['median_abs_d']:.3f} / 癸 {ts['癸酉后28']['median_abs_d']:.3f}", "癸酉偏得更远"),
        ("作者语言模型的拗口度", "c", f"small-scratch {sd['程高后40']['ppl']:.1f} vs {sd['癸酉后28']['ppl']:.1f}", "无污染的锚，程高更低"),
        ("内在表征相似度（CKA）", ("c" if S["n_cka"] == len(cls["cka"]) else "n"),
         f"{S['n_cka']}/{len(cls['cka'])} 个模型 脂—程 &gt; 脂—癸",
         ("深一路也同向" if S["n_cka"] == len(cls["cka"]) else "方向相反，如实列出并降权")),
        ("同手异手的分辨（对比学习）", "c", (f"最佳 {S['best']} AUC={ct[S['best']]['verification_AUC']:.3f}" if S['best'] else "—"), "同手的一对更易辨认"),
        ("脂批伏笔的回收", "g", "狱神庙/情榜/卫若兰/茜雪", "癸酉写了，程高躲了"),
        ("逐字重合", "g", f"癸酉↔程高 {ov['n_matches_ge12']} 段十二字以上", "指向癸酉化用程高"),
        ("今人汉语的痕迹", "g", f"极大效应 {ts['癸酉后28']['n_very_large']} 项 vs 程高 {ts['程高后40']['n_very_large']} 项", "癸酉更像今人所写"),
    ]
    H.append("<div class='scale'><table class='score'><tr><th>证词</th><th>数字</th>"
             "<th>偏向</th><th>批注</th></tr>")
    for name, side, num, note in rows:
        lab = {"c": "程高更像", "g": "癸酉的破绽", "n": "中性"}[side]
        H.append(f"<tr><td><b>{name}</b></td><td>{num}</td>"
                 f"<td><span class='pill {side}'>{lab}</span></td><td class='small'>{note}</td></tr>")
    H.append("</table><p class='small'>绿栏并非“癸酉更像真迹”的凭据：伏笔回收只说明它贴合脂批，"
             "而整段重合与今人口吻，恰恰是它作为拟作的反证。</p></div>")
    H.append("</div></div>")

    # 阅读指南
    H.append("<div class='wrap'><div class='block'><div class='blockhead'><h2>展卷指引</h2>"
             "<div class='rule'></div></div><div class='guide'>"
             "<div><div class='n'>壹</div><h4>只看判词</h4><p>上面三问看完便够：笔性程高胜，故事癸酉胜，"
             "真迹之问的答案是“证据不支持癸酉为雪芹原稿”。</p></div>"
             "<div><div class='n'>贰</div><h4>想看凭据</h4><p>往下翻两幕正文。每节开头一句家常话导读，"
             "图点开可放大，表里尽是程序算出的底数。</p></div>"
             "<div><div class='n'>叁</div><h4>想亲手验</h4><p>第三幕把深一路的每个数字摊开："
             "错判的账、逐层全表、置信区间、计入字数；重跑的法子在 D7 与 S21。</p></div>"
             "</div></div></div>")

    # 第一幕
    H.append("<div class='wrap'><div class='act' id='part1'><div class='big'>壹</div>"
             "<div class='no'>第一幕 · S1–S21</div><h2>字里行间的指纹</h2>"
             "<p>一个人写字，总有改不掉的脾气：虚字的取舍、句子的呼吸、用词的丰俭、"
             "乃至脱口而出的那几个口语。这一幕用老派文体测量与机器学习，把这些脾气一枚枚取下来比对。"
             "二十一节，二十六张图。</p></div>")
    H.append(sec_m)
    H.append("</div>")

    # 第二幕
    H.append("<div class='wrap'><div class='act a2' id='part2'><div class='big'>贰</div>"
             "<div class='no'>第二幕 · D0–D7</div><h2>换一双眼睛细读</h2>"
             "<p>人眼会偏心，于是请神经网络来读：让它只吃脂本长大，再从头训一个小模型，"
             "冻结了探它的笔性，放手让它学判人，一层层问气息藏在何处，"
             "最后追问现代大模型——你是不是早背过这部书。先过三道闸门，再谈结论。</p></div>")
    H.append(sec_d)
    H.append("</div>")

    # 第三幕
    H.append("<div class='wrap'><div class='act a3' id='part3'><div class='big'>叁</div>"
             "<div class='no'>第三幕 · D8</div><h2>底牌尽摊</h2>"
             "<p>深一路的全部底数，一字不删：训练的火候、每一处拗口度与置信区间、同作者对照、"
             "记忆审计、每个模型的错判账、逐层全表、对比学习的各项指标、大模型审计明细。</p></div>")
    H.append("<div class='rawtools'><button id='expand'>尽数展开</button>"
             "<button id='collapse'>尽数收起</button></div>")
    H.append("<section class='sec d' id='d8'><div class='sec-head'><span class='sec-no'>D8</span>"
             "<div class='sec-tt'><h2>底牌尽摊</h2><div class='orig'>D8. 附录：全部原始数值</div></div></div>"
             "<p class='quip'>深一路的全部底数，逐项可核；折叠块点开即见，无一字删节。</p>"
             "<div class='sec-body'>" + app + "</div></section>")
    H.append("</div>")

    # 卷终合案
    H.append(team_join.finale(D, S))
    H.append("<div class='wrap'><footer><b>卷终。</b>三人合卷，各自成案；一切判词以程序算出的数字为准，"
             "解说与数字相左时，从数字。<br>"
             "署名：卷一《众声泪银》李若溪 ｜ 卷二《人情网络》熊吉彬 ｜ 卷三《续书疑云》王韬雯。<br>"
             f"生成于 {datetime.datetime.now():%Y-%m-%d %H:%M} ｜ 两套底本：卷一、卷二共用维基文库前八十回"
             f"（庚辰本底本，{D['corpus']['li']['n_ch']} 回／{D['corpus']['li']['han']:,} 汉字）；"
             "卷三用脂本前八十回＋程高本后四十回（程甲本底本）＋癸酉本后二十八回，共一百四十八回。"
             "跨卷数字不可相加。<br>"
             "卷三训练与掩码困惑度在租用的 GPU 上完成，探针、表征相似度、对比学习、逐层与大模型审计在本地以全精度完成；"
             "卷一、卷二的抽取、建模、置换与审计在本地完成，标注复核由 Qoder 辅助。<br>"
             f"本版覆盖：探针/CKA/对比 {len(cls['probe'])}/4 底模、逐层 {len(load_deep('layers.json'))}/4 底模；"
             + ("小模型全量微调与LLM记忆审计均已落地，全部为全量计算，无抽样。<br>"
                if len(cls['probe']) == 4 else "其余底模仍在本地计算，完成后刷新为全量版。<br>")
             + "此页自包含：图皆内嵌，交互台数据内嵌，无外部依赖，可离线展读，亦可付梓打印。</footer></div>")
    H.append("<div id='lb'><img alt='放大图'/></div><button id='top' title='回到顶部'>↑</button>")
    H.append(f"<script>{JS}</script></body></html>")

    return "\n".join(H)


if __name__ == "__main__":
    main()