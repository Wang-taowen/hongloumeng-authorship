# -*- coding: utf-8 -*-
"""成品网页程序化验收：结构、图数、锚点、关键数字与结果文件逐一对照。"""
import os, re, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
import pandas as pd
from common import ROOT, RESULTS, FIGURES, load_json
from deep_common import load_deep

OUT = os.path.join(ROOT, "红楼梦完整研究报告.html")
h = open(OUT, encoding="utf-8").read()
ok, bad = [], []
cls = load_deep("cls.json")


def chk(name, cond, detail=""):
    (ok if cond else bad).append(f"{name} {detail}")


chk("文件体量", os.path.getsize(OUT) > 3e6, f"{os.path.getsize(OUT)/1e6:.2f}MB")
secs = re.findall(r"<section class='sec ([md])' id='([^']+)'", h)
chk("小节数", len(secs) == 32, f"{len(secs)}节")
opts = re.findall(r"<option value='#([^']+)'", h)
missing = [o for o in opts if f"id='{o}'" not in h]
chk("跳转锚点齐全", not missing, str(missing))
imgs = re.findall(r"<img src='data:image/png;base64,([^']{100,})'", h)
chk("内嵌图数", len(imgs) >= 34, f"{len(imgs)}张")
chk("无占位文字", ("占位" not in h) and ("正在本地计算" not in h) and ("skip missing" not in h))
chk("楷体正文", "font-family:'KaiTi'" in h)
chk("思源宋体子集", h.count("@font-face{font-family:'HeroSerif'") == 2)
chk("开卷动画", all(k in h for k in ["id='gate'", "id='gFog'", "id='gInk'", "風月寶鑑", "id='gWash'"]))
chk("无障碍/打印", "prefers-reduced-motion" in h and "@media print" in h)
n_raw = h.count("<details class='raw'")
chk("附录折叠块", n_raw == (10 if "finetune_small" in cls else 9), f"{n_raw}块")

dg = pd.read_csv(os.path.join(RESULTS, "delta_groups.csv"))
sub = dg[dg.delta == "classic"]
n_delta = int((sub["脂_程"] < sub["脂_癸"]).sum())
chk("Delta同向数", f"{n_delta}</span>" in h or f"{n_delta}/{len(sub)}" in h, f"{n_delta}/{len(sub)}")
lcs = load_json("lcs.json")["癸酉后28|程高后40"]
chk("重合段数", str(lcs["n_matches_ge12"]) in h, str(lcs["n_matches_ge12"]))
chk("最长搬用", str(max(m["len"] for m in lcs["top"])) in h)
chk("重合占比", f"{lcs['matched_pct']*100:.2f}%" in h)
ts = load_json("tests_summary.json")
chk("检验次数", "498" in h)
chk("极大效应", str(ts["癸酉后28"]["n_very_large"]) in h and str(ts["程高后40"]["n_very_large"]) in h)

lm = load_deep("lm.json")
sd = lm["ppl"]["small-scratch"]
chk("无污染PPL", f"{sd['程高后40']['ppl']:.1f}" in h and f"{sd['癸酉后28']['ppl']:.1f}" in h)
cls = load_deep("cls.json")
for b, d in cls["probe"].items():
    chk(f"探针{b}", str(d["acc"]) in h, str(d["acc"]))
n_cka = sum(1 for b in cls["cka"] if cls["cka"][b]["脂_程"] > cls["cka"][b]["脂_癸"])
chk("CKA同向", f"{n_cka}/{len(cls['cka'])}" in h, f"{n_cka}/{len(cls['cka'])}")
if "finetune_small" in cls:
    chk("微调acc", str(cls["finetune_small"]["acc"]) in h)
else:
    ok.append("微调acc 待并行落地（ interim 允许）")
ly = load_deep("layers.json")
chk("逐层底模数", all(b in h for b in ly), f"{len(ly)}个")
ct = load_deep("contrast.json")
chk("对比验证非空", len(ct) >= 1 and all("verification_AUC" in v for v in ct.values()), f"{len(ct)}个")
la = load_deep("llm_audit.json")
for g in la["ppl"]:
    chk(f"审计{g}", f"{la['ppl'][g]['原文打乱比']:.3f}" in h, str(la["ppl"][g]["原文打乱比"]))
chk("背诵自检", "RECITE_BATCH_SELF_CHECK" in h or "逐字一致" in h or "完全命中率" in h)

print(f"PASS {len(ok)} / FAIL {len(bad)}")
for b in bad:
    print("  FAIL:", b)
sys.exit(1 if bad else 0)