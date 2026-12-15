# -*- coding: utf-8 -*-
"""开卷动画「风月宝鉴」所需的全部真实数据 + 思源宋体子集内嵌。
字频取自脂本前八十回原文；指标数值取自 results/features.csv；出处为真实文献。"""
import os, sys, io, json, base64, subprocess, tempfile
from collections import Counter
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, RESULTS, load_chapters, GROUPS

SERIF = r"C:\Windows\Fonts\NotoSerifSC-VF.ttf"
FONT_DIR = os.path.join(ROOT, "assets")

# (列名, 显示名, 家族, 口径, 单位, 小数位, 出处)
INDICATORS = [
    ("fc_之",   "之字",   "虚字", "rate", "次/千字", 2, "Burrows (2002) Delta：虚字频率是作者指纹的核心"),
    ("fc_便",   "便字",   "虚字", "rate", "次/千字", 2, "Burrows (2002)；参见本卷 S6 虚字剖面"),
    ("fc_乎",   "乎字",   "虚字", "rate", "次/千字", 3, "Burrows (2002) Delta 特征集"),
    ("fc_被",   "被字句",   "虚字", "rate", "次/千字", 2, "现代汉语被动式标记；本卷 S15 现代痕迹探针"),
    ("fc_吗",   "吗字", "虚字", "rate", "次/千字", 3, "现代白话语气词；本卷 S15"),
    ("sent_mean", "平均句长",   "句法", "sent", "字/句",   2, "Stamatatos (2009) 文体测量综述：句长分布"),
    ("dlg_char_pct", "对话占比", "句法", "rate", "%",      2, "本卷 S4 基础文体剖面（对话字数占比）"),
    ("w_MTLD",  "词汇丰富度 MTLD", "词汇", "block", "指数", 1, "McCarthy & Jarvis (2010) MTLD"),
    ("w_HDD",   "词汇丰富度 HD-D", "词汇", "block", "指数", 3, "McCarthy & Jarvis (2007) HD-D"),
    ("w_YuleK", "用词集中度 Yule K", "词汇", "block", "指数", 1, "Yule (1944)；Tweedie & Baayen (1998) 综述"),
]

MIRROR_KEYS = ["满纸荒唐言", "假作真时真亦假", "都云作者痴", "字字看来皆是血", "好便是了"]


def corpus_rates():
    ch = load_chapters()
    out = {}
    for g in GROUPS:
        txt = "".join(c["text"] for c in ch if c["group"] == g)
        han = sum(1 for c in txt if "\u4e00" <= c <= "\u9fff")
        out[g] = {"text": txt, "han": han}
    return out


def build_data():
    ch = load_chapters()
    corp = corpus_rates()
    ztxt = corp["脂本前80"]["text"]
    freq = Counter(c for c in ztxt if "\u4e00" <= c <= "\u9fff")
    top = freq.most_common(280)
    total = sum(freq.values())

    df = pd.read_csv(os.path.join(RESULTS, "features.csv"))
    rows = []
    for key, label, fam, kind, unit, nd, cite in INDICATORS:
        vals, zs = {}, {}
        base = df[df.group == "脂本前80"][key]
        sd = float(base.std())
        for g in GROUPS:
            sub = df[df.group == g]
            if kind == "rate":
                cnt = (sub[key] * sub["n_chars"] / 1000).sum()
                v = float(cnt / sub["n_chars"].sum() * 1000)
                if key == "dlg_char_pct":
                    v = float((sub[key] * sub["n_chars"]).sum() / sub["n_chars"].sum()) * 100
            elif kind == "sent":
                v = float((sub[key] * sub["n_sentences"]).sum() / sub["n_sentences"].sum())
            else:
                v = float(sub[key].mean())
            vals[g] = round(v, nd)
            zs[g] = round(float((sub[key].mean() - base.mean()) / sd), 3) if sd > 0 else 0.0
        rows.append({"key": key, "label": label, "fam": fam, "kind": kind, "unit": unit,
                     "nd": nd, "cite": cite, "val": vals, "z": zs})

    lines = []
    import re as _re
    segs = [s.strip() for s in _re.split(r"[。！？\n]", ztxt) if s.strip()]
    for k in MIRROR_KEYS:
        for s in segs:
            if k in s and 4 <= len(s) <= 26 and s not in lines:
                lines.append(s)
                break
    return {"chars": [{"c": c, "n": n, "w": round(n / total, 5)} for c, n in top],
            "rows": rows, "lines": lines[:6],
            "han": {g: corp[g]["han"] for g in GROUPS},
            "freq_total": total}


def _subset(text, weight, tag):
    os.makedirs(FONT_DIR, exist_ok=True)
    out = os.path.join(FONT_DIR, f"serif_{tag}.woff2")
    if os.path.exists(out):
        return out
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    with tempfile.TemporaryDirectory() as td:
        tf = os.path.join(td, "chars.txt")
        open(tf, "w", encoding="utf-8").write(text)
        f = TTFont(SERIF)
        instancer.instantiateVariableFont(f, {"wght": weight}, inplace=True)
        static = os.path.join(td, "static.ttf")
        f.save(static)
        f.close()
        cmd = [sys.executable, "-m", "fontTools.subset", static, f"--text-file={tf}",
               f"--output-file={out}", "--flavor=woff2", "--layout-features=*",
               "--no-hinting", "--desubroutinize"]
        r = subprocess.run(cmd, capture_output=True, text=True)
    if not os.path.exists(out):
        raise RuntimeError(r.stderr[-800:])
    return out


def font_css(data, extra=""):
    """把动画用到的字形子集化成两个静态字重，base64 内嵌，离线可用。"""
    glyphs = set("0123456789.,%|·—～-（）()《》「」『』、。！？：；… ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")
    glyphs |= set("风月宝鉴深夜书房宣纸微尘烛火拭开迷雾翻转美人倒影碎墨字粒子重组基准线曹雪芹前八十回文体指纹虚词频率平均句长词汇丰富度程高本后四十回癸酉本贴近程度悬停数值原文出处展卷跳过动画直看结论朱砂黛青赭金鎏米白族句法字虚之便乎被吗语气对话占比集中度指数次千字句字族")
    for r in data["rows"]:
        glyphs |= set(r["label"] + r["unit"] + r["cite"] + r["fam"])
        for g in GROUPS:
            glyphs |= set(str(r["val"][g]))
    for c in data["chars"]:
        glyphs.add(c["c"])
    glyphs |= set("".join(data["lines"]))
    glyphs |= set(extra)
    text = "".join(sorted(glyphs))
    css = []
    for w, tag in [(400, "r"), (700, "b")]:
        p = _subset(text, w, tag)
        b64 = base64.b64encode(open(p, "rb").read()).decode()
        css.append(f"@font-face{{font-family:'HeroSerif';font-style:normal;font-weight:{w};"
                   f"src:url(data:font/woff2;base64,{b64}) format('woff2');font-display:block}}")
    return "\n".join(css), len(text)


if __name__ == "__main__":
    d = build_data()
    css, n = font_css(d)
    print("glyphs:", n, "css KB:", len(css) // 1024)
    print("lines:", d["lines"])
    for r in d["rows"]:
        print(r["label"], r["val"], r["z"])
    json.dump(d, open(os.path.join(RESULTS, "hero_data.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)