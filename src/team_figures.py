# -*- coding: utf-8 -*-
"""三人合卷新增图表：李若溪卷（众声/泪痕/银钱）＋熊吉彬卷（人情网络）。
配色、字体、网格与全站统一（theme.py）；数字全部由 team_data 现读。
"""
import os, sys, json, collections
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import FIGURES
import theme
import team_data as T

theme.apply()
ZHU, DAI, ZHE, LIU, MO, QIAN = "#B5342A", "#2E5A63", "#B8863B", "#C9A227", "#2B2B33", "#7C9AA0"
SEQ6 = [ZHU, DAI, ZHE, LIU, MO, QIAN]


def save(fig, name):
    fig.savefig(os.path.join(FIGURES, name))
    plt.close(fig)
    print("fig:", name, flush=True)


def barh(ax, labels, vals, color=DAI, fmt="{:.0f}", pad=0.02):
    y = np.arange(len(labels))
    ax.barh(y, vals, color=color, height=.68)
    ax.set_yticks(y); ax.set_yticklabels(labels)
    ax.invert_yaxis()
    theme.clean(ax, grid_axis="x")
    ax.grid(axis="y", visible=False)
    mx = max(vals) if len(vals) else 1
    for i, v in enumerate(vals):
        ax.text(v + mx * pad, i, fmt.format(v), va="center", fontsize=9.5, color=MO)
    ax.set_xlim(0, mx * 1.18)
    return ax


# ============================================================ 李若溪 · 众声
def fig_models(sp):
    ms = sp["models"]
    names = [m["模型"] for m in ms]
    t1 = [m["top1"] * 100 for m in ms]
    t5 = [m["top5"] * 100 for m in ms]
    fig, ax = plt.subplots(figsize=(10.4, 8.6))
    y = np.arange(len(ms))
    ax.barh(y - .19, t5, height=.36, color=QIAN, label="Top-5 命中")
    ax.barh(y + .19, t1, height=.36, color=DAI, label="Top-1 命中")
    ax.set_yticks(y); ax.set_yticklabels(names, fontsize=10)
    ax.invert_yaxis(); theme.clean(ax, grid_axis="x"); ax.grid(axis="y", visible=False)
    for i, (a, b) in enumerate(zip(t1, t5)):
        ax.text(b + .8, i - .19, f"{b:.2f}", va="center", fontsize=8.6, color=MO)
        ax.text(a + .8, i + .19, f"{a:.2f}", va="center", fontsize=8.6, color=DAI)
    ax.axvline(100 / 22, color=ZHU, ls="--", lw=1.2)
    ax.text(100 / 22 + .6, len(ms) - .4, "22类随机猜测 4.55%", color=ZHU, fontsize=9)
    ax.set_xlim(0, 78); ax.set_xlabel("验证集 425 条对白上的命中率（%）")
    ax.set_title("十八条路都试过：说话人识别的模型对照", color=DAI)
    ax.legend(loc="upper right", fontsize=10)
    save(fig, "t01_models.png")


def fig_holdout(sp):
    h = sp["hold"]["metrics"]
    fig, axes = plt.subplots(1, 2, figsize=(11.6, 4.6), gridspec_kw={"width_ratios": [1, 1.5]})
    ax = axes[0]
    keys = ["频次", "TFIDF", "常用表达"]
    labs = ["一律猜宝玉", "TF-IDF＋逻辑回归", "＋28维常用表达"]
    x = np.arange(3)
    ax.bar(x - .19, [h[k]["top1"] * 100 for k in keys], .36, color=DAI, label="Top-1")
    ax.bar(x + .19, [h[k]["top5"] * 100 for k in keys], .36, color=QIAN, label="Top-5")
    for i, k in enumerate(keys):
        ax.text(i - .19, h[k]["top1"] * 100 + 1, f"{h[k]['top1']*100:.2f}", ha="center", fontsize=9, color=DAI)
        ax.text(i + .19, h[k]["top5"] * 100 + 1, f"{h[k]['top5']*100:.2f}", ha="center", fontsize=9, color=MO)
    ax.set_xticks(x); ax.set_xticklabels(labs, fontsize=9.5)
    ax.set_ylim(0, 70); ax.set_ylabel("命中率（%）")
    ax.set_title(f"留出 {sp['hold']['scored']} 条：三种猜法", color=DAI)
    theme.clean(ax); ax.legend(fontsize=9.5)

    ax = axes[1]
    per = [p for p in sp["person"] if p["n"] >= 5]
    per.sort(key=lambda p: -(p["tfidf_top5"] / p["n"]))
    labs = [f"{p['人物']}（{p['n']}条）" for p in per]
    vals = [p["tfidf_top5"] / p["n"] * 100 for p in per]
    cols = [ZHU if p["tfidf_top1"] / p["n"] < .1 else DAI for p in per]
    y = np.arange(len(per))
    ax.barh(y, vals, color=cols, height=.66)
    ax.set_yticks(y); ax.set_yticklabels(labs, fontsize=9.5); ax.invert_yaxis()
    theme.clean(ax, grid_axis="x"); ax.grid(axis="y", visible=False)
    for i, p in enumerate(per):
        ax.text(vals[i] + 1.5, i, f"前五 {p['tfidf_top5']}/{p['n']}　首选 {p['tfidf_top1']}",
                va="center", fontsize=8.8, color=MO)
    ax.set_xlim(0, 132); ax.set_xlabel("真值落在前五名的比例（%）")
    ax.set_title("逐人物：谁认得出，谁认不出", color=DAI)
    save(fig, "t02_holdout.png")


def fig_baoyu(sp):
    fig, axes = plt.subplots(1, 2, figsize=(11.6, 4.5), gridspec_kw={"width_ratios": [1, 1.35]})
    ax = axes[0]
    d = sp["diag"]
    # 频次基线一律猜宝玉，其 Top-1 命中数即验证集中真值为宝玉的条数
    truth = round(sp["base"]["majority"]["top1"] * d["overall"]["n"])
    labs = ["验证集里\n真实是宝玉", "模型首选宝玉\n（验证425）", "模型首选宝玉\n（留出588）"]
    vals = [truth, d["majority_predicted"], sp["hold"]["metrics"]["TFIDF"]["baoyu_guesses"]]
    bars = ax.bar(labs, vals, color=[ZHU, DAI, QIAN], width=.56)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 6, str(v), ha="center", fontsize=11, color=MO)
    ax.set_ylim(0, 460); ax.set_ylabel("条数")
    ax.set_title("宝玉黑洞：模型把话都算给他", color=ZHU)
    theme.clean(ax)
    ax.tick_params(axis="x", labelsize=9.5)

    ax = axes[1]
    flow = [(a, n) for (a, p), n in sp["flow"].items() if p == "贾宝玉" and a != "贾宝玉"]
    flow.sort(key=lambda x: -x[1])
    flow = flow[:10]
    barh(ax, [a for a, _ in flow], [n for _, n in flow], color=ZHU,
         fmt="{:.0f} 条误判给宝玉")
    ax.set_xlabel("验证集错题数")
    ax.set_title("错的话都流向了谁", color=ZHU)
    save(fig, "t03_baoyu.png")


# ============================================================ 李若溪 · 泪痕
def fig_tears(te):
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.4), gridspec_kw={"width_ratios": [1.7, 1]})
    ax = axes[0]
    chs = list(range(1, 81))
    vals = [te["by_ch"].get(c, 0) for c in chs]
    ax.bar(chs, vals, color=DAI, width=.78)
    peaks = sorted(te["by_ch"].items(), key=lambda kv: -kv[1])[:6]
    for c, v in peaks:
        ax.text(c, v + .25, f"{c}回\n{v}", ha="center", fontsize=8.6, color=ZHU)
    ax.set_xlim(0, 81); ax.set_ylim(0, max(vals) + 3.4)
    ax.set_xlabel("回目"); ax.set_ylabel("人物落泪事件数")
    ax.set_title(f"前八十回逐回泪痕：{sum(vals)} 条事件，{te['n_scenes']} 个场景", color=DAI)
    theme.clean(ax)
    ax.set_xticks([1, 10, 20, 30, 40, 50, 60, 70, 80])

    ax = axes[1]
    who = te["by_who"].most_common(12)
    barh(ax, [w for w, _ in who], [n for _, n in who], color=ZHE, fmt="{:.0f}")
    ax.set_xlabel("落泪事件数")
    ax.set_title("谁哭得最多", color=ZHE)
    save(fig, "t04_tears.png")


def fig_tears_cause(te):
    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.3))
    ax = axes[0]
    cause = te["by_cause"].most_common(10)
    barh(ax, [c for c, _ in cause], [n for _, n in cause], color=DAI, fmt="{:.0f}")
    ax.set_xlabel("事件数"); ax.set_title("为什么哭（原因类别前十）", color=DAI)
    ax = axes[1]
    node = te["by_node"].most_common(10)
    barh(ax, [c for c, _ in node], [n for _, n in node], color=ZHE, fmt="{:.0f}")
    ax.set_xlabel("事件数"); ax.set_title("哭在何处（示意节点前十）", color=ZHE)
    save(fig, "t05_tears_cause.png")


# ============================================================ 李若溪 · 银钱
def fig_ledger(mo):
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.0), gridspec_kw={"width_ratios": [1.25, 1]})
    ax = axes[0]
    rows = mo["purpose"]
    labs = [r["用途大类"] for r in rows]
    vals = [int(r["事项数"]) for r in rows]
    inc = {r["用途"]: int(r["纳入事项数"]) for r in mo["amount"]}
    cols = [ZHU if inc.get(r["用途大类"], 0) > 0 else QIAN for r in rows]
    y = np.arange(len(rows))
    ax.barh(y, vals, color=cols, height=.68)
    ax.set_yticks(y); ax.set_yticklabels(labs, fontsize=10); ax.invert_yaxis()
    theme.clean(ax, grid_axis="x"); ax.grid(axis="y", visible=False)
    for i, r in enumerate(rows):
        ax.text(vals[i] + .7, i, f"{vals[i]} 项 · {r['占全部事项比例']}", va="center", fontsize=9, color=MO)
    ax.set_xlim(0, 58); ax.set_xlabel("事项数（共 209 项）")
    ax.set_title("钱都花在哪里：十三类用途", color=ZHE)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=ZHU, label="有可核金额"), Patch(color=QIAN, label="无可核金额")],
              loc="lower right", fontsize=9.5)

    ax = axes[1]
    st = mo["st"]["by_state"]
    zh = {"paid": "已付或已收", "proposed": "索要约定拟付", "allowance": "常例或定额",
          "valuation": "估价或报价", "balance": "余额或小计", "debt": "借贷或欠款", "other": "其他状态"}
    items = sorted(st.items(), key=lambda kv: -kv[1])
    barh(ax, [zh.get(k, k) for k, _ in items], [v for _, v in items], color=DAI, fmt="{:.0f}")
    ax.set_xlabel("事项数"); ax.set_title("这些钱是什么状态", color=DAI)
    save(fig, "t06_ledger.png")


def fig_money(mo):
    fig, ax = plt.subplots(figsize=(9.6, 4.4))
    rows = [r for r in mo["amount"] if float(r["银两"] or 0) > 0]
    rows.sort(key=lambda r: -float(r["银两"]))
    labs = [f"{r['用途']}（{r['纳入事项数']}项）" for r in rows]
    vals = [float(r["银两"]) for r in rows]
    barh(ax, labs, vals, color=ZHE, fmt="{:,.1f} 两")
    ax.set_xlabel("可核白银（两）")
    ax.set_title(f"二十三笔可核金额，合计 {mo['silver']:,.1f} 两", color=ZHE)
    save(fig, "t07_money.png")


# ============================================================ 熊吉彬 · 人情网络
def fig_forest(net):
    rows = net["person"]
    fig, ax = plt.subplots(figsize=(9.8, 8.4))
    y = np.arange(len(rows))
    for i, r in enumerate(rows):
        c = ZHU if r["NCAG"] > 0 else DAI
        ax.plot([r["lo"], r["hi"]], [i, i], color=c, lw=1.6, alpha=.55)
        ax.plot(r["NCAG"], i, "o", color=c, ms=6)
        ax.text(105, i, f"{r['NCAG']:+.1f}", va="center", fontsize=9, color=c)
    ax.set_yticks(y); ax.set_yticklabels([r["人物"] for r in rows], fontsize=10)
    ax.invert_yaxis(); ax.axvline(0, color=MO, lw=1)
    ax.set_xlim(-100, 118); ax.set_xlabel("NCAG ＝ 批语关注百分位 减 正文互动百分位")
    ax.set_title("三十人逐个称量：脂批偏爱与正文互动的落差（点为估值，线为95%自助区间）", color=ZHE)
    theme.clean(ax, grid_axis="x"); ax.grid(axis="y", visible=False)
    ax.text(-98, -1.2, "← 正文热闹、批语冷落", color=DAI, fontsize=9.5)
    ax.text(20, -1.2, "批语偏爱、正文冷清 →", color=ZHU, fontsize=9.5)
    save(fig, "t08_ncag_forest.png")


def fig_scatter(net):
    rows = net["person"]
    fig, ax = plt.subplots(figsize=(7.6, 6.8))
    x = [r["P_N"] for r in rows]; y = [r["P_C"] for r in rows]
    ax.plot([0, 100], [0, 100], color=MO, ls="--", lw=1)
    cols = [ZHU if r["NCAG"] > 0 else DAI for r in rows]
    ax.scatter(x, y, c=cols, s=52, zorder=3, edgecolor="#fff", linewidth=.8)
    mark = {"秦可卿", "薛姨妈", "香菱", "尤氏", "李纨", "贾宝玉", "王熙凤", "贾环"}
    for r in rows:
        if r["人物"] in mark:
            ax.annotate(r["人物"], (r["P_N"], r["P_C"]), textcoords="offset points",
                        xytext=(7, 5), fontsize=10, color=MO)
    ax.set_xlabel("正文互动百分位 P_N"); ax.set_ylabel("脂批关注百分位 P_C")
    ax.set_xlim(-4, 104); ax.set_ylim(-4, 104)
    rho = net["e2"]["spearman_N_C_observed"]
    ax.set_title(f"两个视角同向但不重合（Spearman ρ={rho:.4f}）", color=ZHE)
    theme.clean(ax, grid_axis="both")
    save(fig, "t09_ncag_scatter.png")


def fig_perm(net):
    p1 = T.jload(os.path.join(T.XRES, "e2", "permutation_distributions.json"))
    p2 = T.jload(os.path.join(T.XRES, "wide", "permutation_distributions_wide.json"))
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.2))
    for ax, p, summ, lab in ((axes[0], p1, net["e2"], "核心三十人"),
                             (axes[1], p2, net["nsum"], "宽口径六十七人")):
        null = np.array(p["null_spearman"], dtype=float)
        ax.hist(null, bins=34, color=QIAN, edgecolor="#fff", linewidth=.5)
        obs = summ["spearman_N_C_observed"]
        ax.axvline(obs, color=ZHU, lw=2)
        ax.text(obs - .02, ax.get_ylim()[1] * .82, f"观测 ρ={obs:.4f}",
                rotation=90, va="top", ha="right", color=ZHU, fontsize=10)
        ax.set_xlabel("置换零分布下的 Spearman ρ"); ax.set_ylabel("次数")
        ax.set_title(f"{lab}：{summ['n_perm']} 次置换，p={summ['p_two_sided']:.4f}", color=ZHE)
        theme.clean(ax)
    save(fig, "t10_permutation.png")


def fig_communities(net):
    pay = net["payload"]
    chars, edges = pay["chars"], pay["edges"]
    order = list(net["roster"].keys())          # 按群规模排序的原始社群标签
    cidx = {c: i for i, c in enumerate(order)}
    fig, ax = plt.subplots(figsize=(10.6, 9.2))
    deg = collections.Counter()
    for e in edges:
        deg[e["s"]] += e["w"]; deg[e["t"]] += e["w"]
    for e in edges:
        a, b = chars[e["s"]], chars[e["t"]]
        same = a["comm"] == b["comm"]
        ax.plot([a["x"], b["x"]], [a["y"], b["y"]],
                color="#D8D2C6" if same else ZHE, lw=.5 + min(e["w"], 300) / 300 * 1.9,
                alpha=.55 if same else .8, zorder=1)
    for c in chars:
        col = SEQ6[cidx[c["comm"]] % len(SEQ6)]
        size = 30 + (deg[c["i"]] ** .5) * 3.4
        ax.scatter(c["x"], c["y"], s=size, color=col, zorder=3,
                   edgecolor="#fff", linewidth=1.1,
                   marker="o" if c["tier"] == "core" else "s")
        if c["tier"] == "core":
            ax.annotate(c["name"], (c["x"], c["y"]), textcoords="offset points",
                        xytext=(6, 5), fontsize=9.6, color=MO, zorder=4,
                        path_effects=[pe.withStroke(linewidth=2.6, foreground="white")])
    xs = [c["x"] for c in chars]; ys = [c["y"] for c in chars]
    px = (max(xs) - min(xs)) * .09; py = (max(ys) - min(ys)) * .09
    ax.set_xlim(min(xs) - px, max(xs) + px); ax.set_ylim(min(ys) - py, max(ys) + py)
    ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title("正文叙事互动网络：v3.1 共识社群六群（圆为核心三十人，方为扩展五十人）",
                 color=ZHE, fontsize=12.5)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=SEQ6[i % 6], label=f"群{i+1}（{len(net['roster'][c])}人）")
                       for i, c in enumerate(order)],
              loc="lower left", fontsize=9.5, ncol=2)
    save(fig, "t11_communities.png")


def fig_dual(net):
    rows = net["person"]
    fig, ax = plt.subplots(figsize=(9.2, 8.2))
    y = np.arange(len(rows))
    for i, r in enumerate(rows):
        c = ZHU if r["NCAG"] > 0 else DAI
        ax.plot([r["P_N"], r["P_C"]], [i, i], color=c, lw=1.5, alpha=.6)
        ax.plot(r["P_N"], i, "o", color=DAI, ms=5.5)
        ax.plot(r["P_C"], i, "s", color=ZHU, ms=5.5)
    ax.set_yticks(y); ax.set_yticklabels([r["人物"] for r in rows], fontsize=10)
    ax.invert_yaxis(); ax.set_xlim(-4, 104)
    ax.set_xlabel("百分位（同一人，两个视角）")
    ax.set_title("双视角对照：圆＝正文互动，方＝脂批关注", color=ZHE)
    theme.clean(ax, grid_axis="x"); ax.grid(axis="y", visible=False)
    save(fig, "t12_dual.png")


def fig_continuation(net):
    cc = net["cchar"]
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.0))
    ax = axes[0]
    rows = [r for r in cc if r["庚辰_1_80_rank"] and r["程本_81_120_rank"]]
    rows = [r for r in rows if int(r["庚辰_1_80_degree"] or 0) >= 30]
    rows.sort(key=lambda r: -abs(int(r["rank_change_81_120_vs_1_80"])))
    rows = rows[:12]
    labs = [T.s(r["character"]) for r in rows]
    vals = [-int(r["rank_change_81_120_vs_1_80"]) for r in rows]
    cols = [ZHU if v > 0 else DAI for v in vals]
    y = np.arange(len(rows))
    ax.barh(y, vals, color=cols, height=.66)
    ax.set_yticks(y); ax.set_yticklabels(labs, fontsize=10); ax.invert_yaxis()
    ax.axvline(0, color=MO, lw=1)
    theme.clean(ax, grid_axis="x"); ax.grid(axis="y", visible=False)
    for i, v in enumerate(vals):
        ax.text(v + (1.2 if v > 0 else -1.2), i, f"{v:+d}", va="center",
                ha="left" if v > 0 else "right", fontsize=9, color=MO)
    ax.set_xlabel("名次上升（正）／下降（负）")
    ax.set_title("后四十回里，谁升谁降", color=ZHE)

    ax = axes[1]
    ris = net["cont"]["edge_risers_common"][:8]
    labs = [f"{T.s(a)}—{T.s(b)}" for a, b in (r["pair"] for r in ris)]
    vals = [r["ratio_per_chapter"] for r in ris]
    barh(ax, labs, vals, color=ZHU, fmt="×{:.0f}")
    ax.set_xlabel("每回边权放大倍数（81–120 相对 1–80）")
    ax.set_title("哪些关系被续书放大", color=ZHU)
    save(fig, "t13_continuation.png")


def fig_time(net):
    pc = T.crows(os.path.join(T.XRES, "e3", "per_chapter_summary.csv"))
    gs = T.crows(os.path.join(T.XRES, "e3", "granularity_spearman.csv"))
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.3), gridspec_kw={"width_ratios": [1.6, 1]})
    ax = axes[0]
    chs = [int(r["chapter"]) for r in pc]
    ne = [int(r["n_edges"]) for r in pc]
    ax.bar(chs, ne, color=QIAN, width=.78, label="逐回边数")
    ax.set_xlabel("回目"); ax.set_ylabel("边数"); ax.set_ylim(0, max(ne) * 1.25)
    ax2 = ax.twinx()
    ax2.plot(chs, [float(r["density_fixed30"]) for r in pc], color=ZHU, lw=1.8, label="密度")
    ax2.set_ylabel("密度（固定三十人）", color=ZHU); ax2.tick_params(colors=ZHU)
    ax2.spines["top"].set_visible(False)
    imax = int(np.argmax(ne))
    ax.text(chs[imax], ne[imax] + 1, f"第{chs[imax]}回 {ne[imax]}边", ha="center", fontsize=9, color=ZHE)
    ax.set_title("逐回网络的疏密", color=ZHE)
    theme.clean(ax)
    ax.set_xticks([1, 10, 20, 30, 40, 50, 60, 70, 80])

    ax = axes[1]
    vals = [float(r["spearman"]) for r in gs]
    ax.bar(np.arange(len(vals)), vals, color=DAI, width=.66)
    ax.axhline(float(np.mean(vals)), color=ZHU, ls="--", lw=1.4)
    ax.text(len(vals) - .4, float(np.mean(vals)) + .02, f"均值 {np.mean(vals):.4f}",
            ha="right", color=ZHU, fontsize=9.5)
    ax.set_xlabel("五回窗序号"); ax.set_ylabel("与十回窗的秩相关 ρ")
    ax.set_ylim(0, 1.02)
    ax.set_title("时间粒度敏感性", color=DAI)
    theme.clean(ax)
    save(fig, "t14_time.png")


def fig_audit(net):
    hv = net["human"]["candidate_vs_human"]["all"]
    au = net["caudit"]["summary"]
    fig, axes = plt.subplots(1, 2, figsize=(12.0, 4.4))
    ax = axes[0]
    order = [("pilot_llm", "试点 LLM"), ("pre_annotation_truth", "预标注参照"),
             ("production_v3", "生产合并 v3"), ("rule_v3", "规则层"), ("v2", "v2 旧层")]
    labs, vals = [], []
    for k, lab in order:
        if k in hv:
            labs.append(lab); vals.append(hv[k]["exact_rate"] * 100)
    barh(ax, labs, vals, color=DAI, fmt="{:.2f}%")
    ax.set_xlim(0, 108); ax.set_xlabel("与人工判定精确匹配率（%）")
    ax.set_title("118 条人工回交：哪一层最像人", color=DAI)

    ax = axes[1]
    labs = ["v3.1 全量复核", "v3.0 重放"]
    vals = [au["v31_rate"] * 100, au["v30_rate"] * 100]
    los = [au["v31_ci95"][0] * 100, au["v30_ci95"][0] * 100]
    his = [au["v31_ci95"][1] * 100, au["v30_ci95"][1] * 100]
    x = np.arange(2)
    ax.bar(x, vals, color=[ZHU, QIAN], width=.5)
    ax.errorbar(x, vals, yerr=[np.array(vals) - np.array(los), np.array(his) - np.array(vals)],
                fmt="none", ecolor=MO, capsize=6, lw=1.4)
    for i, v in enumerate(vals):
        ax.text(i, his[i] + 1.6, f"{v:.2f}%\n[{los[i]:.2f}, {his[i]:.2f}]",
                ha="center", fontsize=9.5, color=MO)
    ax.set_xticks(x); ax.set_xticklabels(labs)
    ax.set_ylim(0, 112); ax.set_ylabel("与盲审参照一致率（%）")
    ax.set_title(f"随机盲审 200 条（可评 {au['n_clear_evaluable']} 条）", color=ZHE)
    theme.clean(ax)
    save(fig, "t15_audit.png")


def fig_layers(net):
    vs = net["layers"]["version_stability"]
    names = ["甲戌本", "庚辰本", "蒙府本", "其他/稀见"]
    M = np.full((4, 4), np.nan)
    for i in range(4):
        M[i, i] = 1.0
    for k, v in vs.items():
        a, b = [x.strip() for x in k.split("vs")]
        if a in names and b in names:
            i, j = names.index(a), names.index(b)
            M[i, j] = M[j, i] = v["spearman_ncag"]
    fig, axes = plt.subplots(1, 2, figsize=(11.6, 4.5), gridspec_kw={"width_ratios": [1, 1.15]})
    ax = axes[0]
    im = ax.imshow(M, cmap="hlm_gold", vmin=0, vmax=1)
    ax.set_xticks(range(4)); ax.set_yticks(range(4))
    ax.set_xticklabels(names, fontsize=10); ax.set_yticklabels(names, fontsize=10)
    for i in range(4):
        for j in range(4):
            if not np.isnan(M[i, j]):
                ax.text(j, i, f"{M[i,j]:.2f}", ha="center", va="center", fontsize=10,
                        color="#fff" if M[i, j] > .6 else MO)
    ax.set_title("脂批版本层之间的 NCAG 秩相关", color=ZHE)
    fig.colorbar(im, ax=ax, shrink=.82, label="Spearman ρ")
    ax.grid(False)

    ax = axes[1]
    vl = net["layers"]["version_layers"]
    labs = [f"{k}（{v['n_chapters']}回）" for k, v in vl.items()]
    vals = [v["n_comments"] for v in vl.values()]
    barh(ax, labs, vals, color=DAI, fmt="{:.0f} 条")
    ax.set_xlabel("批语条数"); ax.set_title("四个版本层的批语量", color=DAI)
    save(fig, "t16_layers.png")


def fig_mgks(net):
    bt = net["mgks"]["validation"]["backtests"]
    keys = ["split50", "split60", "split70"]
    keys = [k for k in keys if k in bt]
    fig, ax = plt.subplots(figsize=(9.4, 4.4))
    x = np.arange(len(keys)); w = .26
    meth = [("DMD", ZHU, " rank-16 DMD"), ("persistence", QIAN, "上一状态延续"), ("mean", DAI, "训练段均值")]
    for i, (m, c, lab) in enumerate(meth):
        vals = [bt[k][m]["all"]["rmse"] for k in keys]
        ax.bar(x + (i - 1) * w, vals, w, color=c, label=lab)
        for j, v in enumerate(vals):
            ax.text(x[j] + (i - 1) * w, v + .015, f"{v:.3f}", ha="center", fontsize=9, color=MO)
    ax.set_xticks(x)
    ax.set_xticklabels([bt[k]["name"].replace("train", "训练").replace("_test", "→测试") for k in keys],
                       fontsize=10)
    ax.set_ylabel("严格回测 RMSE（越低越好）"); ax.set_ylim(0, 1.42)
    ax.set_title("负结果照实说：三段回测里，训练段均值全胜 DMD", color=ZHU)
    theme.clean(ax); ax.legend(fontsize=9.8)
    save(fig, "t17_mgks.png")


def main():
    D = T.load_all()
    sp, te, mo, net = D["sp"], D["te"], D["mo"], D["net"]
    fig_models(sp); fig_holdout(sp); fig_baoyu(sp)
    fig_tears(te); fig_tears_cause(te)
    fig_ledger(mo); fig_money(mo)
    fig_forest(net); fig_scatter(net); fig_perm(net); fig_communities(net); fig_dual(net)
    fig_continuation(net); fig_time(net); fig_audit(net); fig_layers(net); fig_mgks(net)
    print("TEAM FIGURES DONE", flush=True)


if __name__ == "__main__":
    main()