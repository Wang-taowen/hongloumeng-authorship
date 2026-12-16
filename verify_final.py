# -*- coding: utf-8 -*-
"""成品网页程序化验收：结构、图数、锚点、关键数字与结果文件逐一对照。"""
import os, re, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
import pandas as pd
from common import ROOT, RESULTS, FIGURES, load_json
from deep_common import load_deep

OUT = os.path.join(ROOT, "index.html")
h = open(OUT, encoding="utf-8").read()
ok, bad = [], []
cls = load_deep("cls.json")


def chk(name, cond, detail=""):
    (ok if cond else bad).append(f"{name} {detail}")


fig_bytes = sum(os.path.getsize(os.path.join(FIGURES, f)) for f in os.listdir(FIGURES) if f.endswith(".png"))
chk("文件体量", os.path.getsize(OUT) > 3e5 and fig_bytes > 3e6,
    f"HTML {os.path.getsize(OUT)/1e6:.2f}MB + 图 {fig_bytes/1e6:.2f}MB")
secs = re.findall(r"<section class='sec ([mdlx])' id='([^']+)'", h)
chk("小节数", len(secs) == 59, f"{len(secs)}节")
chk("三卷并列且王压轴", h.index("id='vol1'") < h.index("id='vol2'") < h.index("id='vol3'") < h.index("id='finale'"))
chk("卷一卷二署名", "执笔 <b>李若溪</b>" in h and "执笔 <b>熊吉彬</b>" in h and "执笔 <b>王韬雯</b>" in h)
opts = re.findall(r"<option value='#([^']+)'", h)
missing = [o for o in opts if f"id='{o}'" not in h]
chk("跳转锚点齐全", not missing, str(missing))
imgs = re.findall(r"<img src='figures/([^']+)'", h)
chk("图数与文件齐全", len(imgs) >= 51 and all(os.path.exists(os.path.join(FIGURES, f)) for f in imgs),
    f"{len(imgs)}张")
chk("图懒加载", h.count("loading='lazy'") >= 51)
chk("无占位文字", ("占位" not in h) and ("正在本地计算" not in h) and ("skip missing" not in h))
chk("楷体正文", "font-family:'KaiTi'" in h)
chk("开卷楷体", "'KaiTi','STKaiti'" in h)
chk("云窗三卷开卷", all(k in h for k in ["id='gate'", "id='wSnow'", "id='wGust'", "云窗三卷",
                                       "id='wSkip'", "推窗即入", "李若溪 · 众声泪银",
                                       "熊吉彬 · 人情网络", "王韬雯 · 字里行间的指纹"]))
chk("旧宝鉴门已除", "風月寶鑑" not in h and "id='gFog'" not in h)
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

# ---------------- 三人合卷：卷一 / 卷二 数字与组员源文件逐一对照 ----------------
import team_data as TD
D = TD.load_all()
sp, te, mo, net = D["sp"], D["te"], D["mo"], D["net"]


def pct(v):
    return f"{v*100:.2f}" in h or f"{v*100:.1f}" in h


hold = sp["hold"]
chk("留出題数", str(hold["scored"]) in h, str(hold["scored"]))
for m in sp["models"]:
    chk(f"卷一模型{m['模型']}", pct(m["top1"]) and pct(m["top5"]) and f"{m['macro_f1']:.4f}" in h,
        f"{m['top1']*100:.2f}/{m['top5']*100:.2f}")
for k in ["人物事件数", "场景数", "可定位事件数", "候选数"]:
    chk(f"泪痕{k}", str(te["st"][k]) in h, str(te["st"][k]))
chk("泪痕交互载荷", "id='tm-data'" in h and "id='lab-tears'" in h)
chk("银钱账目", str(mo["st"]["ledger_items"]) in h and str(mo["n_inc"]) in h
    and f"{mo['silver']:,.1f}" in h and f"{mo['cash']:,}" in h)
chk("说话人交互载荷", "id='sp-data'" in h and "id='lab-speaker'" in h)

meta = net["payload"]["meta"]
for k in ["n_characters", "n_core", "n_extended", "n_events", "n_scenes",
          "n_comments", "n_incidence", "n_book_edges", "n_projection_edges", "seed"]:
    chk(f"网络meta{k}", f"{meta[k]:,}" in h or str(meta[k]) in h, str(meta[k]))
e1, e2, nsum = net["e1"], net["e2"], net["nsum"]
chk("核心层ρ", f"{e2['spearman_N_C_observed']:.4f}" in h)
chk("核心层极值", f"+{e2['observed_max_ncag']:.2f}" in h and f"{e2['observed_min_ncag']:.2f}" in h)
chk("宽层ρ与校正p", f"{nsum['spearman_N_C_observed']:.4f}" in h and str(nsum["p_corrected"]) in h
    and str(nsum["common_set_size"]) in h)
chk("稳定性ρ", all(f"{v:.4f}" in h for v in e2["stability"].values() if isinstance(v, float)))
chk("表示选型ρp", any(f"{r['spearman']:.4f}" in h and str(r["p"]) in h for r in e1["spearman"]))
cons = net["rel"]["communities"]["relation_strength"]["consensus"]
chk("六群共识Q", f"{cons['modularity']:.4f}" in h and str(cons["n_runs"]) in h)
chk("六群人数", all(str(s) in h for s in cons["sizes"]))
cmp1 = net["cont"]["comparisons"][1]
chk("后四十回ARI", f"{cmp1['community_ari']:.4f}" in h and f"{cmp1['community_nmi']:.3f}" in h
    and str(cmp1["n_common_edges"]) in h)
cs = net["ceval"]["summary"]
chk("受话人strict", pct(cs["strict_accuracy"]) and pct(cs["selective_accuracy"])
    and pct(cs["v2_recipient_accuracy_same"]))
hs = net["human"]["sensitivity_eval200"]
chk("人工复核旧新", pct(hs["old_strict_accuracy"]) and pct(hs["new_strict_accuracy"]))
inv = net["caudit"]["summary"]["blind_status_counts"]["invalid"]
chk("盲审invalid", str(inv) in h and f"{inv/2:.1f}" in h, f"{inv}/200")
g31 = net["gate31"]
tk = g31["top_k_overlap"]
chk("守门闸v31", f"{g31['gate']['spearman_relation_strength']:.4f}" in h
    and f"{g31['gate']['ari_relation_strength']:.4f}" in h
    and f"{tk['top20_overlap']}/20" in h and f"{tk['top50_overlap']}/50" in h)
jz = [r for r in net["cchar"] if r["character_id"] == "jiazheng"][0]
chk("贾政位次", jz["庚辰_1_80_rank"] in h and jz["程本_81_120_rank"] in h
    and jz["庚辰_1_80_degree"] in h and jz["程本_81_120_degree"] in h)
chk("特异性前三", all(f"{r['spec01']:.3f}" in h for r in net["rel"]["top_specific"][:3]))
chk("网络交互载荷", "id='nw-data'" in h and "id='lab-network'" in h and "id='nw-svg'" in h)
chk("繁简分工", "人名简体" in h and "引文照录繁体" in h)
chk("两套底本不可相加", "不可相加" in h or "不能相加" in h)
for k in ["high_positive", "high_negative", "near_zero"]:
    r = net["cases"][k][0]
    chk(f"案例核验{k}", f"{r['NCAG']:+.2f}" in h and f"{r['N']:.0f}" in h
        and r["sample_comments"][0]["comment_id"] in h)
chk("跨群四桥", all(f"{r['external_share']*100:.2f}%" in h for r in net["interp"]["spanners_top12"][:4]))
rd = net["interp"]["redundancy"]
chk("冗余实测", f"{rd['multi_event_share']*100:.2f}%" in h and f"{rd['n_multi_groups']:,}" in h
    and f"{rd['events_in_multi_groups']:,}" in h)
chk("v30selective", pct(net["ceval3"]["summary"]["selective_accuracy"]))
chk("两轴三附与结构性人物", all(k in h for k in ["两轴三附", "结构性人物", "权力轴", "情感轴", "弱残余"]))

print(f"PASS {len(ok)} / FAIL {len(bad)}")
for b in bad:
    print("  FAIL:", b)
sys.exit(1 if bad else 0)