# -*- coding: utf-8 -*-
"""深度模型补充图表（D 系列），统一视觉主题。"""
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import RESULTS, FIGURES, GROUPS
from deep_common import load_deep
import theme
theme.apply()
P = theme.PALETTE

def save(fig, name):
    fig.savefig(os.path.join(FIGURES, name)); plt.close(fig); print("fig:", name)

def main():
    lm = load_deep("lm.json"); cls = load_deep("cls.json"); ct = load_deep("contrast.json")

    # D01 主困惑度（带95%置信区间）
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, model in zip(axes, ["guwen-dapt", "small-scratch"]):
        d = lm["ppl"][model]
        gs = ["程高后40", "癸酉后28"]; vals = [d[g]["ppl"] for g in gs]
        err = None
        if all("ci" in d[g] for g in gs):
            err = np.array([[v - d[g]["ci"][0], d[g]["ci"][1] - v]
                            for g, v in zip(gs, vals)]).T
        ax.bar(gs, vals, color=[P[g] for g in gs], width=0.55,
               yerr=err, capsize=6, error_kw=dict(ecolor=theme.INK, lw=1.4))
        for i, v in enumerate(vals):
            ax.text(i, v * 1.06, f"{v:.2f}", ha="center", va="bottom", fontweight="bold")
        ax.set_title(f"{model}\n越低 = 越像曹雪芹的语言", fontsize=12)
        ax.set_ylabel("掩码伪困惑度")
        ax.set_ylim(0, max(vals) * 1.25)
        theme.clean(ax)
    fig.suptitle("主线：用曹雪芹的语言模型去读两部续书", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    save(fig, "D01_ppl.png")

    # D02 记忆审计（对数轴，原文与打乱相差百倍）
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, name in zip(axes, ["guwen-base", "bert-base"]):
        a = lm["memory_audit"][name]
        labels = ["脂本原文", "脂本打乱", "程高原文", "程高打乱"]
        vals = [a[l] for l in labels]
        cols = [P["脂本前80"], "#D8A9A2", P["程高后40"], "#A9C4C8"]
        ax.bar(labels, vals, color=cols, width=0.6)
        ax.set_yscale("log")
        for i, v in enumerate(vals):
            ax.text(i, v * 1.15, f"{v:.1f}", ha="center", va="bottom", fontsize=9)
        ax.set_title(f"{name}　原文/打乱 = {a['脂_原文打乱比']}（脂） {a['程_原文打乱比']}（程）",
                     fontsize=11)
        ax.set_ylabel("困惑度（对数轴）")
        ax.set_ylim(min(vals) * 0.5, max(vals) * 4)
        theme.clean(ax)
    fig.suptitle("记忆审计：模型是不是早就背过原文？", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    save(fig, "D02_memory.png")

    # D03 同作者对照闸门
    ctrl = lm["control"]["small-ctrl(脂前40训)"]
    gs = ["脂后40", "程高后40", "癸酉后28"]; vals = [ctrl[g]["ppl"] for g in gs]
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    bars = ax.bar(gs, vals, color=[P["脂本前80"], P["程高后40"], P["癸酉后28"]], width=0.55)
    bars[0].set_edgecolor(theme.ACCENT); bars[0].set_linewidth(2.5)
    for i, v in enumerate(vals):
        ax.text(i, v * 1.03, f"{v:.1f}", ha="center", va="bottom", fontweight="bold")
    ax.set_title("同作者对照：只读脂本前40回训练的模型\n金框=同作者 held-out，应明显低于两部续书", fontsize=11.5)
    ax.set_ylabel("掩码伪困惑度"); ax.set_ylim(0, max(vals) * 1.2)
    theme.clean(ax)
    fig.tight_layout()
    save(fig, "D03_control.png")

    # D04 探针/微调准确率
    names = list(cls["probe"].keys())
    has_ft = "finetune_small" in cls
    accs = [cls["probe"][n]["acc"] for n in names] + ([cls["finetune_small"]["acc"]] if has_ft else [])
    labs = names + (["small 全量微调"] if has_ft else [])
    fig, ax = plt.subplots(figsize=(8.4, 4.2))
    cols = [P["脂本前80"]] * len(names) + ([theme.ACCENT] if has_ft else [])
    ax.barh(labs, accs, color=cols, height=0.6)
    ax.axvline(1 / 3, color=theme.MUTED, ls="--", lw=1.2)
    ax.text(1 / 3, len(labs) - 0.35, " 随机猜=0.333", color=theme.MUTED, fontsize=9, va="top")
    for i, v in enumerate(accs):
        ax.text(v + 0.012, i, f"{v:.3f}", va="center", fontweight="bold")
    ax.set_xlim(0, 1.12); ax.set_xlabel("三分类 5 折准确率")
    ax.set_title("冻结表征做线性探针" + (" vs 小 Transformer 全量微调" if has_ft else "（三分类 5 折）"), fontsize=12.5)
    ax.invert_yaxis(); theme.clean(ax, "x")
    fig.tight_layout()
    save(fig, "D04_probe.png")

    # D05 CKA热图
    backs = list(cls["cka"].keys()); pairs = ["脂—程", "脂—癸", "程—癸"]
    M = np.array([[cls["cka"][b][p] for p in ["脂_程", "脂_癸", "程_癸"]] for b in backs])
    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    im = ax.imshow(M, cmap=theme.HLM_DAI, aspect="auto")
    ax.set_xticks(range(3)); ax.set_xticklabels(pairs)
    ax.set_yticks(range(len(backs))); ax.set_yticklabels(backs)
    for i in range(len(backs)):
        for j in range(3):
            ax.text(j, i, f"{M[i, j]:.3f}", ha="center", va="center", fontweight="bold",
                    color="white" if M[i, j] > M.max() * 0.62 else theme.INK)
    cb = fig.colorbar(im, shrink=0.8); cb.outline.set_visible(False)
    ax.set_title("协方差结构 CKA（越高=两组隐藏表征越像）", fontsize=12)
    ax.grid(False)
    fig.tight_layout()
    save(fig, "D05_cka.png")

    # D06 对比验证 AUC + 余弦
    backs = list(ct.keys())
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    auc = [ct[b]["verification_AUC"] for b in backs]
    axes[0].barh(backs, auc, color=P["癸酉后28"], height=0.6)
    axes[0].axvline(0.5, color=theme.MUTED, ls="--", lw=1.2)
    axes[0].text(0.5, len(backs) - 0.35, " 随机=0.5", color=theme.MUTED, fontsize=9, va="top")
    for i, v in enumerate(auc):
        axes[0].text(v + 0.012, i, f"{v:.3f}", va="center", fontweight="bold")
    axes[0].set_xlim(0, 1.12); axes[0].invert_yaxis()
    axes[0].set_title("作者验证 AUC（同作者 vs 异作者）", fontsize=12)
    theme.clean(axes[0], "x")
    x = np.arange(len(backs)); w = 0.25
    keys = ["cos_脂脂_同作者", "cos_脂程", "cos_脂癸"]
    for k, key in enumerate(keys):
        axes[1].bar(x + (k - 1) * w, [ct[b][key] for b in backs], w,
                    label=key.replace("cos_", "").replace("_", " "), color=theme.SEQ[k])
    axes[1].set_xticks(x); axes[1].set_xticklabels(backs, rotation=15)
    axes[1].legend(fontsize=9); axes[1].set_title("余弦相似度：同作者应高于异作者", fontsize=12)
    theme.clean(axes[1])
    fig.tight_layout()
    save(fig, "D06_contrast.png")

    # D07 逐层探针acc + 逐层CKA
    if os.path.exists(os.path.join(RESULTS, "deep", "layers.json")):
        ly = load_deep("layers.json")
        backs = list(ly.keys())
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
        for bi, b in enumerate(backs):
            ks = sorted(ly[b].keys(), key=int)
            xs = [int(k) for k in ks]
            c = theme.SEQ[bi % len(theme.SEQ)]
            axes[0].plot(xs, [ly[b][k]["acc"] for k in ks], marker="o", ms=4, color=c, label=b)
            axes[1].plot(xs, [ly[b][k]["cka_脂程"] for k in ks], marker="o", ms=4, color=c, label=b + " 脂—程")
            axes[1].plot(xs, [ly[b][k]["cka_脂癸"] for k in ks], marker="x", ms=5, ls="--", color=c,
                         alpha=0.65, label=b + " 脂—癸")
        axes[0].set_xlabel("层（0=嵌入层）"); axes[0].set_ylabel("三分类 5 折 acc")
        axes[0].set_title("作者信号在哪一层最强？", fontsize=12); axes[0].legend(fontsize=8)
        axes[1].set_xlabel("层"); axes[1].set_ylabel("线性 CKA")
        axes[1].set_title("实线=脂—程，虚线=脂—癸", fontsize=12); axes[1].legend(fontsize=7, ncol=2)
        for ax in axes: theme.clean(ax)
        fig.suptitle("逐层探针与逐层表征相似度", fontsize=14, fontweight="bold")
        fig.tight_layout(rect=[0, 0, 1, 0.93])
        save(fig, "D07_layers.png")

    # D08 现代LLM污染审计
    if os.path.exists(os.path.join(RESULTS, "deep", "llm_audit.json")):
        la = load_deep("llm_audit.json")
        gs = list(la["ppl"].keys())
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
        x = np.arange(len(gs)); w = 0.35
        axes[0].bar(x - w / 2, [la["ppl"][g]["原文"] for g in gs], w, label="原文", color=P["脂本前80"])
        axes[0].bar(x + w / 2, [la["ppl"][g]["打乱"] for g in gs], w, label="字序打乱", color="#D8A9A2")
        axes[0].set_yscale("log")
        axes[0].set_xticks(x); axes[0].set_xticklabels(gs)
        axes[0].legend(); axes[0].set_ylabel("因果 LM 困惑度（对数轴）")
        axes[0].set_title(f"{la['model']}：原文远低于打乱 = 分布层面记忆", fontsize=12)
        theme.clean(axes[0])
        hit = [la["recite"][g]["完全命中率"] for g in gs]
        lcp = [la["recite"][g]["平均最长公共前缀占比"] for g in gs]
        axes[1].bar(x - w / 2, hit, w, label="续写完全命中率", color=P["癸酉后28"])
        axes[1].bar(x + w / 2, lcp, w, label="最长公共前缀占比", color="#E3C9A0")
        for i, (h, l) in enumerate(zip(hit, lcp)):
            axes[1].text(i - w / 2, h + 0.02, f"{h:.2f}", ha="center", fontsize=9)
            axes[1].text(i + w / 2, l + 0.02, f"{l:.2f}", ha="center", fontsize=9)
        axes[1].set_xticks(x); axes[1].set_xticklabels(gs)
        axes[1].legend(fontsize=9); axes[1].set_ylim(0, 1.12)
        axes[1].set_title("背诵测试：给前 32 字，续 64 字", fontsize=12)
        theme.clean(axes[1])
        fig.suptitle("现代大模型对红楼梦原文的记忆（污染审计）", fontsize=14, fontweight="bold")
        fig.tight_layout(rect=[0, 0, 1, 0.93])
        save(fig, "D08_llm_audit.png")

    print("DEEP FIGURES DONE")

if __name__ == "__main__":
    main()