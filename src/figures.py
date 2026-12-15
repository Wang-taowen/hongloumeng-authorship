# -*- coding: utf-8 -*-
"""全部图表生成（中文标注，300dpi PNG）。"""
import os, sys, json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from scipy.cluster.hierarchy import linkage, dendrogram
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import RESULTS, FIGURES, load_json, GROUPS, load_chapters
import theme
GROUP_COLOR = theme.PALETTE
theme.apply()

def save(fig, name):
    from matplotlib.ticker import StrMethodFormatter
    for ax in fig.axes:
        if ax.name == "polar":
            continue
        lo, hi = ax.get_ylim()
        if max(abs(lo), abs(hi)) >= 10000 and ax.get_yscale() == "linear":
            ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    fig.savefig(os.path.join(FIGURES, name))
    plt.close(fig)
    print("fig:", name)

def main():
    feat = pd.read_csv(os.path.join(RESULTS, "features.csv"))
    tests = pd.read_csv(os.path.join(RESULTS, "feature_tests.csv"))
    probes = pd.read_csv(os.path.join(RESULTS, "probe_rates.csv"))
    chapters = load_chapters()
    gc = [GROUP_COLOR[g] for g in GROUPS]

    # 01 语料规模
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.2))
    tot = [feat[feat.group == g].n_chars.sum() for g in GROUPS]
    axes[0].bar(GROUPS, tot, color=gc); axes[0].set_title("总汉字数")
    for i, v in enumerate(tot): axes[0].text(i, v, f"{v:,}", ha="center", va="bottom")
    axes[1].bar(GROUPS, [len(feat[feat.group == g]) for g in GROUPS], color=gc)
    axes[1].set_title("回数")
    axes[2].bar(GROUPS, [feat[feat.group == g].n_chars.mean() for g in GROUPS], color=gc)
    axes[2].set_title("回均字数")
    save(fig, "01_corpus.png")

    # 02 句长分布
    fig, ax = plt.subplots(figsize=(7, 4))
    data = [feat[feat.group == g].sent_mean.values for g in GROUPS]
    vp = ax.violinplot(data, showmedians=True)
    for pc, c in zip(vp["bodies"], gc): pc.set_facecolor(c); pc.set_alpha(0.6)
    ax.set_xticks([1, 2, 3]); ax.set_xticklabels(GROUPS)
    ax.set_ylabel("回均句长（汉字/句）"); ax.set_title("句长分布（每回均值）")
    save(fig, "02_sent.png")

    # 03 对话
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.5))
    for ax, col, t in [(axes[0], "dlg_char_pct", "对话汉字占比"), (axes[1], "turn_mean", "平均话轮长度")]:
        d = [feat[feat.group == g][col].values for g in GROUPS]
        bp = ax.boxplot(d, tick_labels=GROUPS, patch_artist=True)
        for p, c in zip(bp["boxes"], gc): p.set_facecolor(c); p.set_alpha(0.6)
        ax.set_title(t)
    save(fig, "03_dialogue.png")

    # 04 词汇丰富度
    fig, axes = plt.subplots(2, 2, figsize=(9, 6.6))
    fig.subplots_adjust(hspace=0.52, wspace=0.28)
    for ax, col, t in [(axes[0][0], "w_MTLD", "MTLD（词）"), (axes[0][1], "w_HDD", "HD-D（词）"),
                       (axes[1][0], "w_TTR", "TTR（词）"), (axes[1][1], "w_YuleK", "Yule K（词）")]:
        d = [feat[feat.group == g][col].dropna().values for g in GROUPS]
        bp = ax.boxplot(d, tick_labels=GROUPS, patch_artist=True)
        for p, c in zip(bp["boxes"], gc): p.set_facecolor(c); p.set_alpha(0.6)
        ax.set_title(t)
    fig.suptitle("词汇丰富度（越高=用词越多样）")
    save(fig, "04_richness.png")

    # 05 Delta 组间热图
    dg = pd.read_csv(os.path.join(RESULTS, "delta_groups.csv"))
    sub = dg[dg.delta == "classic"]
    M = sub[["脂_程", "脂_癸", "程_癸"]].values
    fig, ax = plt.subplots(figsize=(7.4, 6.6))
    im = ax.imshow(M, cmap=theme.HLM_RED, aspect="auto")
    ax.grid(False)
    ax.set_xticks(range(3)); ax.set_xticklabels(["脂—程", "脂—癸", "程—癸"], fontsize=11)
    ax.set_yticks(range(len(sub))); ax.set_yticklabels(sub.featset)
    for i in range(M.shape[0]):
        for j in range(3):
            ax.text(j, i, f"{M[i,j]:.3f}", ha="center", va="center", fontsize=9.5,
                    color="white" if M[i, j] > 0.56 else theme.INK)
    ax.set_title("Classic Delta 组间距离（12特征集一致：脂—程 < 脂—癸）", fontsize=12.5)
    cb = fig.colorbar(im, shrink=0.78); cb.outline.set_visible(False)
    save(fig, "05_delta_heat.png")

    # 06 每回 Delta-to-脂
    cd = pd.read_csv(os.path.join(RESULTS, "chapter_distance.csv"))
    cd = cd[cd.featset == "word_MFW300"]
    fig, ax = plt.subplots(figsize=(12, 4))
    base = cd[cd.group == "脂本前80"]
    ax.axhspan(base.delta_to_脂.mean()-base.delta_to_脂.std(),
               base.delta_to_脂.mean()+base.delta_to_脂.std(), color="#B5342A", alpha=0.15,
               label="脂本内部 ±1σ")
    for g in GROUPS:
        s = cd[cd.group == g]
        ax.plot(s.chapter, s.delta_to_脂, "o-", ms=3, color=GROUP_COLOR[g], label=g)
    ax.axvline(80.5, color="gray", ls="--")
    ax.set_xlabel("回目"); ax.set_ylabel("到脂本质心的 Classic Delta")
    ax.set_title("148回逐回文体距离（word MFW300）"); ax.legend()
    save(fig, "06_chapter_delta.png")

    # 07/08 PCA / t-SNE
    emb = np.load(os.path.join(RESULTS, "embeddings.npz"), allow_pickle=True)
    for key, name, title in [("pca", "07_pca.png", "PCA（MFW300+虚字，z-score）"),
                             ("tsne", "08_tsne.png", "t-SNE（perplexity=25）")]:
        P = emb[key]
        fig, ax = plt.subplots(figsize=(7.5, 6))
        for g in GROUPS:
            m = emb["groups"] == g
            ax.scatter(P[m, 0], P[m, 1], s=22, c=GROUP_COLOR[g], label=g, alpha=0.8)
        for i in np.where(emb["groups"] != "脂本前80")[0]:
            ax.annotate(str(emb["chapters"][i]), (P[i, 0], P[i, 1]), fontsize=6, alpha=0.6)
        if key == "pca":
            evr = emb["evr"]
            ax.set_xlabel(f"PC1 ({evr[0]:.1%})"); ax.set_ylabel(f"PC2 ({evr[1]:.1%})")
        ax.set_title(title); ax.legend()
        save(fig, name)

    # 09 树状图
    bc = np.load(os.path.join(RESULTS, "block_cluster.npz"), allow_pickle=True)
    L = linkage(bc["B"], method="ward")
    fig, ax = plt.subplots(figsize=(9, 5))
    dn = dendrogram(L, labels=list(bc["labels"]), leaf_rotation=90, leaf_font_size=9, ax=ax)
    for lbl in ax.get_xticklabels():
        t = lbl.get_text()
        c = "#B5342A" if t.startswith("脂本") else ("#2E5A63" if t.startswith("程高") else "#B8863B")
        lbl.set_color(c)
    ax.set_title("10回块层次聚类（Ward，MFW300+虚字）")
    save(fig, "09_dendrogram.png")

    # 10 Delta 矩阵热图
    D = np.load(os.path.join(RESULTS, "D_word300.npy"))
    order = np.argsort([GROUPS.index(g) for g in emb["groups"]])
    fig, ax = plt.subplots(figsize=(8, 7))
    im = ax.imshow(D[np.ix_(order, order)], cmap=theme.HLM_DAI, aspect="auto")
    ax.grid(False)
    ax.set_title("148×148 回间 Classic Delta（按组排序：脂/程/癸）")
    ax.set_xlabel("回（组内排序）"); ax.set_ylabel("回（组内排序）")
    for b in (80, 120):
        ax.axhline(b-0.5, color="w", lw=1); ax.axvline(b-0.5, color="w", lw=1)
    fig.colorbar(im, shrink=0.7)
    save(fig, "10_delta_matrix.png")

    # 11 滚动漂移
    roll = load_json("rolling_drift.json")
    fig, ax = plt.subplots(figsize=(10, 3.8))
    for g in GROUPS:
        rs = [r for r in roll if r["group"] == g]
        ax.plot(range(len(rs)), [r["delta"] for r in rs], "o-", color=GROUP_COLOR[g], label=g)
    ax.set_xticks(range(8)); ax.set_xticklabels([r["block"] for r in roll if r["group"] == "脂本前80"], rotation=45)
    ax.set_ylabel("块到脂本质心 Delta"); ax.set_title("10回块风格漂移")
    ax.legend()
    save(fig, "11_rolling.png")

    # 12 虚字热图（判别力最强的25个）
    tt = tests[(tests.group == "癸酉后28") & (tests.feature.str.startswith(("fc_", "fw_")))]
    top = tt.reindex(tt.cohens_d.abs().sort_values(ascending=False).index).head(25).feature.tolist()
    H = []
    for f in top:
        row = []
        for g in GROUPS:
            a = feat[feat.group == "脂本前80"][f]
            v = feat[feat.group == g][f].mean()
            row.append((v - a.mean()) / (a.std() + 1e-9))
        H.append(row)
    fig, ax = plt.subplots(figsize=(5.5, 8))
    im = ax.imshow(H, cmap=theme.HLM_DIV, vmin=-3, vmax=3, aspect="auto")
    ax.grid(False)
    ax.set_xticks(range(3)); ax.set_xticklabels(GROUPS)
    ax.set_yticks(range(len(top))); ax.set_yticklabels([f[3:] for f in top], fontsize=9)
    ax.set_title("虚字/功能词偏离（相对脂本，σ单位）")
    fig.colorbar(im, shrink=0.6)
    save(fig, "12_funcword.png")

    # 13/14 log-odds
    lo = load_json("logodds.json")
    for pair, name, label in [("癸酉后28|脂本前80", "13_logodds_gui.png", "癸酉"),
                              ("程高后40|脂本前80", "14_logodds_cheng.png", "程高")]:
        d = lo[pair]
        a = d["words_top_a"][:20][::-1]; b = d["words_top_b"][:20]
        fig, axes = plt.subplots(1, 2, figsize=(11, 6))
        axes[0].barh([r["word"] for r in a], [r["z"] for r in a], color=GROUP_COLOR["癸酉后28" if label=="癸酉" else "程高后40"])
        axes[0].set_title(f"{label} 显著多用词（log-odds z）")
        axes[1].barh([r["word"] for r in b], [-r["z"] for r in b], color="#B5342A")
        axes[1].set_title("脂本 显著多用词")
        for ax in axes: ax.tick_params(labelsize=9)
        save(fig, name)

    # 15 关键探针
    kp = pd.read_csv(os.path.join(RESULTS, "key_probes.csv"))
    sel = ["zhi_才刚","cheng_刚才","zhi_越发","cheng_更加","cheng_奴才","zhi_放屁",
           "zhi_劳什子","zhi_越性","zhi_可巧","zhi_偏生","zhi_促狭","cheng_难道",
           "cheng_索性","cheng_干脆","cheng_未免","cheng_登时"]
    ks = kp[kp.probe.isin(sel)].set_index("probe").loc[sel]
    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(sel)); w = 0.27
    for i, g in enumerate(GROUPS):
        ax.bar(x + (i-1)*w, ks[g], w, color=GROUP_COLOR[g], label=g)
    ax.set_xticks(x); ax.set_xticklabels([s.split("_")[1] for s in sel], rotation=45)
    ax.set_ylabel("每千字出现次数"); ax.set_title("习惯用词探针（陈大康1987式）")
    ax.legend()
    save(fig, "15_probes.png")

    # 16 数据驱动癸酉独有高频词
    mf = load_json("datadriven_flags.json")
    if mf:
        top = mf[:20][::-1]
        fig, ax = plt.subplots(figsize=(8, 6))
        y = np.arange(len(top))
        ax.barh(y+0.25, [m["癸酉"] for m in top], 0.25, color=GROUP_COLOR["癸酉后28"], label="癸酉")
        ax.barh(y, [m["脂本"] for m in top], 0.25, color=GROUP_COLOR["脂本前80"], label="脂本")
        ax.barh(y-0.25, [m["程高"] for m in top], 0.25, color=GROUP_COLOR["程高后40"], label="程高")
        ax.set_yticks(y); ax.set_yticklabels([m["word"] for m in top])
        ax.set_xlabel("每千字"); ax.set_title("癸酉独有高频词（≥15次且≥3×另两组，全词表扫描）")
        ax.legend()
        save(fig, "16_modern.png")

    # 17 伏笔词
    fb = probes[probes.probe.str.startswith("fubi_")]
    fb = fb[fb["癸酉后28"] + fb["程高后40"] > 0.1]
    fb = fb.sort_values("癸酉后28", ascending=False).head(24)
    fig, ax = plt.subplots(figsize=(10, 6))
    x = np.arange(len(fb)); w = 0.27
    for i, g in enumerate(GROUPS):
        ax.bar(x + (i-1)*w, fb[g], w, color=GROUP_COLOR[g], label=g)
    ax.set_xticks(x); ax.set_xticklabels([s[5:] for s in fb.probe], rotation=60, fontsize=8)
    ax.set_ylabel("每千字"); ax.set_title("脂批预告后文情节的探针词")
    ax.legend()
    save(fig, "17_fubi.png")

    # 18 人物
    pp = probes[probes.probe.str.startswith("person_")].sort_values("脂本前80", ascending=False).head(20)
    fig, ax = plt.subplots(figsize=(11, 5))
    x = np.arange(len(pp)); w = 0.27
    for i, g in enumerate(GROUPS):
        ax.bar(x + (i-1)*w, pp[g], w, color=GROUP_COLOR[g], label=g)
    ax.set_xticks(x); ax.set_xticklabels([s[7:] for s in pp.probe], rotation=45)
    ax.set_ylabel("每千字"); ax.set_title("主要人物提及频率")
    ax.legend()
    save(fig, "18_persons.png")

    # 19 unmasking
    at = load_json("attribution.json")
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    styles = {"脂本前80|程高后40": ("#2E5A63", "-"), "脂本前80|癸酉后28": ("#B8863B", "-"),
              "程高后40|癸酉后28": ("#C9A227", "-"), "脂前40|脂后40(同作者对照)": ("#B5342A", "--")}
    for k, v in at["unmasking"].items():
        c, ls = styles.get(k, ("gray", "-"))
        ax.plot(range(1, len(v)+1), v, ls, marker="o", color=c, label=k)
    ax.set_xlabel("删除轮次（每轮删50个最强词特征，共1000个）"); ax.set_ylabel("5折CV准确率")
    ax.set_title("Unmasking 退化曲线（Koppel & Winter 2014）")
    ax.set_ylim(0.4, 1.02); ax.legend(fontsize=8); ax.grid(axis="x", alpha=0.3)
    save(fig, "19_unmasking.png")

    # 20 分类器
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    cm = np.array(at["three_class"]["SVM"]["cm"])
    im = axes[0].imshow(cm, cmap=theme.HLM_RED, aspect="auto")
    axes[0].grid(False)
    axes[0].set_xticks(range(3)); axes[0].set_xticklabels(GROUPS, fontsize=8)
    axes[0].set_yticks(range(3)); axes[0].set_yticklabels(GROUPS, fontsize=8)
    for i in range(3):
        for j in range(3):
            axes[0].text(j, i, str(cm[i, j]), ha="center", va="center",
                         color="white" if cm[i, j] > cm.max()/2 else "black")
    axes[0].set_xlabel("预测"); axes[0].set_ylabel("真实")
    axes[0].set_title(f"三分类SVM混淆矩阵 (acc={at['three_class']['SVM']['acc']:.3f})")
    for k, v in at["binary"].items():
        ps = [b["p"] for b in v["per_block"]]
        axes[1].hist(ps, bins=25, alpha=0.55, label=k.split("→")[1] + " P(脂)")
    axes[1].set_xlabel("P(脂本前80)"); axes[1].set_title("对称二分类：续书块的脂本概率")
    axes[1].legend(fontsize=8)
    save(fig, "20_classifiers.png")

    # 21 perplexity
    ppl = load_json("perplexity.json")
    M = np.zeros((3, 3))
    for i, sg in enumerate(GROUPS):
        for j, tg in enumerate(GROUPS):
            M[i, j] = ppl["char3gram"][f"{sg}→{tg}"]["mean"]
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    im = ax.imshow(M, cmap=theme.HLM_DAI, aspect="auto")
    ax.grid(False)
    ax.set_xticks(range(3)); ax.set_xticklabels(GROUPS, fontsize=9)
    ax.set_yticks(range(3)); ax.set_yticklabels(GROUPS, fontsize=9)
    for i in range(3):
        for j in range(3):
            ax.text(j, i, f"{M[i,j]:.1f}", ha="center", va="center")
    ax.set_xlabel("测试文本"); ax.set_ylabel("训练语料")
    ax.set_title("字符3-gram LM 困惑度（越低越接近）")
    fig.colorbar(im, shrink=0.7)
    save(fig, "21_perplexity.png")

    # 22 shingling
    sh = load_json("shingling.json")
    keys = list(sh.keys())
    fig, ax = plt.subplots(figsize=(8, 4))
    x = np.arange(len(keys))
    ax.bar(x-0.2, [sh[k]["jaccard"] for k in keys], 0.2, label="Jaccard")
    ax.bar(x, [sh[k]["containment_a"] for k in keys], 0.2, label="前者被覆盖")
    ax.bar(x+0.2, [sh[k]["containment_b"] for k in keys], 0.2, label="后者被覆盖")
    ax.set_xticks(x); ax.set_xticklabels(keys, fontsize=8, rotation=15)
    ax.set_title("字符8-gram 重合率"); ax.legend()
    save(fig, "22_shingling.png")

    # 24 forest plot
    keys_f = ["sent_mean","dlg_char_pct","er_pct","w_MTLD","w_HDD","fc_吗","fc_被",
              "fc_便","fc_方","fc_这","fw_咱们","fw_急忙","say_笑道","zanmen_ratio",
              "verse_char_pct","fc_么","long_sent_pct","fw_不觉"]
    fig, ax = plt.subplots(figsize=(8.6, 7.4))
    y = 0; lo = 0.0; hi = 0.0
    for f in keys_f:
        for g, c, mk in [("程高后40", "#2E5A63", "o"), ("癸酉后28", "#B8863B", "s")]:
            r = tests[(tests.group == g) & (tests.feature == f)]
            if len(r) == 0: continue
            r = r.iloc[0]
            d = r.cohens_d
            se = np.sqrt(1/40 + 1/80 + d*d/(2*120)) if g == "程高后40" else np.sqrt(1/28 + 1/80 + d*d/(2*108))
            ax.errorbar(d, y, xerr=1.96*se, fmt=mk, color=c, capsize=3, ms=5)
            lo = min(lo, d - 1.96*se); hi = max(hi, d + 1.96*se)
            y += 1
        ax.text(0.015, y-1.5, f, fontsize=9.5, va="center", transform=ax.get_yaxis_transform())
        y += 0.4
    ax.axvline(0, color=theme.MUTED, lw=0.9)
    ax.axvspan(-0.2, 0.2, color=theme.MUTED, alpha=0.10)
    ax.set_yticks([])
    ax.set_xlabel("Cohen's d（续书 - 脂本，95%CI）")
    ax.set_title("关键指标效应量森林图（黛青=程高，赭金=癸酉）", fontsize=12.5)
    ax.set_xlim(lo - 1.5, hi + 0.5)
    ax.grid(axis="x", color=theme.GRID, linewidth=0.8)
    save(fig, "24_forest.png")

    # 25 雷达
    dims = ["句长偏离","对话偏少","儿化偏少","虚字Delta","词汇多样性低","语气词啊吧吗"]
    def modal_rate(g):
        cs = [c for c in chapters if c["group"] == g]
        n = sum(c["n_chars"] for c in cs)
        return sum(c["text"].count(w) for c in cs for w in ("啊", "吧", "吗")) / n * 1000
    mr = {g: modal_rate(g) for g in GROUPS}
    mr_sd = np.std([modal_rate("脂本前80")]) + 0.05
    def radar_vals(g):
        sub = feat[feat.group == g]
        b = feat[feat.group == "脂本前80"]
        z_sent = abs(sub.sent_mean.mean()-b.sent_mean.mean())/b.sent_mean.std()
        z_dlg = (b.dlg_char_pct.mean()-sub.dlg_char_pct.mean())/b.dlg_char_pct.std()
        z_er = (b.er_pct.mean()-sub.er_pct.mean())/b.er_pct.std()
        cdg = pd.read_csv(os.path.join(RESULTS, "delta_groups.csv"))
        col = "脂_程" if g == "程高后40" else "脂_癸"
        z_delta = cdg[(cdg.featset == "虚字全集") & (cdg.delta == "classic")][col].iloc[0] * 5
        z_mtld = (b.w_MTLD.mean()-sub.w_MTLD.mean())/b.w_MTLD.std()
        z_mod = max(0, (mr[g] - mr["脂本前80"]) / 0.15)
        return [max(0, z_sent), max(0, z_dlg), max(0, z_er), z_delta, max(0, z_mtld), z_mod]
    ang = np.linspace(0, 2*np.pi, len(dims), endpoint=False).tolist()
    fig, ax = plt.subplots(figsize=(6.6, 6.6), subplot_kw=dict(polar=True))
    rv = {g: radar_vals(g) for g in ("程高后40", "癸酉后28")}
    rmax = max(max(v) for v in rv.values()) * 1.22
    for g in ("程高后40", "癸酉后28"):
        v = rv[g]; vc = v + v[:1]
        ax.plot(ang + ang[:1], vc, color=GROUP_COLOR[g], label=g, lw=2.2)
        ax.fill(ang + ang[:1], vc, color=GROUP_COLOR[g], alpha=0.15)
        off = 0.55 if g == "癸酉后28" else -0.75
        for a, val in zip(ang, v):
            ax.text(a, max(0.25, val + off), f"{val:.1f}", color=GROUP_COLOR[g],
                    fontsize=8.5, ha="center", va="center", fontweight="bold")
    ax.set_ylim(0, rmax); ax.set_rlabel_position(18)
    ax.set_xticks(ang); ax.set_xticklabels(dims, fontsize=10)
    ax.set_title("偏离脂本的多维轮廓（σ/标准化单位）", pad=26)
    ax.legend(loc="upper right", bbox_to_anchor=(1.32, 1.1))
    save(fig, "25_radar.png")

    # 26 z热图
    tt = tests[tests.group == "癸酉后28"]
    top = tt.reindex(tt.cohens_d.abs().sort_values(ascending=False).index).head(30).feature.tolist()
    b = feat[feat.group == "脂本前80"]
    Z = np.zeros((len(feat), len(top)))
    for j, f in enumerate(top):
        mu, sd = b[f].mean(), b[f].std() + 1e-9
        Z[:, j] = (feat[f] - mu) / sd
    fig, ax = plt.subplots(figsize=(12, 8))
    im = ax.imshow(Z.T, cmap=theme.HLM_DIV, vmin=-3, vmax=3, aspect="auto")
    ax.grid(False)
    ax.set_yticks(range(len(top))); ax.set_yticklabels(top, fontsize=7)
    ax.set_xticks([0, 40, 80, 120, 147]); ax.set_xticklabels(["1", "40", "81(程)", "101", "108(癸)"])
    for x in (79.5, 119.5): ax.axvline(x, color="k", lw=1)
    ax.set_title("30个最强判别指标 × 148回（相对脂本σ）")
    fig.colorbar(im, shrink=0.5)
    save(fig, "26_zheat.png")

    # 27 韵文
    fig, ax = plt.subplots(figsize=(6, 3.8))
    d = [feat[feat.group == g].verse_char_pct.values for g in GROUPS]
    bp = ax.boxplot(d, tick_labels=GROUPS, patch_artist=True)
    for p, c in zip(bp["boxes"], gc): p.set_facecolor(c); p.set_alpha(0.6)
    ax.set_title("韵文（5/7言诗句）字数占比")
    save(fig, "27_verse.png")

    print("ALL FIGURES DONE")

if __name__ == "__main__":
    main()