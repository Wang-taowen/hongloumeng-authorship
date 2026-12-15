# -*- coding: utf-8 -*-
"""统计检验：每指标 Mann-Whitney U / KS / 置换检验 / 效应量(Cohen d, Cliff δ) /
BH-FDR 多重校正；组间 Delta 的 bootstrap 置信区间。
背书: Mann&Whitney(1947), Cohen(1988), Benjamini&Hochberg(1995), Efron bootstrap。
"""
import os, sys, io, json
import numpy as np
import pandas as pd
from scipy import stats
from common import RESULTS, load_json, save_json, GROUPS, load_chapters

def cliffs_delta(a, b):
    a, b = np.asarray(a), np.asarray(b)
    gt = sum((x > y) for x in a for y in b)
    lt = sum((x < y) for x in a for y in b)
    return (gt - lt) / (len(a) * len(b))

def cohens_d(a, b):
    na, nb = len(a), len(b)
    sp = np.sqrt(((na-1)*np.var(a, ddof=1) + (nb-1)*np.var(b, ddof=1)) / (na+nb-2))
    return (np.mean(a) - np.mean(b)) / sp if sp > 0 else 0.0

def perm_test(a, b, n=10000, seed=1):
    rng = np.random.default_rng(seed)
    obs = abs(np.mean(a) - np.mean(b))
    pool = np.concatenate([a, b]); na = len(a)
    cnt = 0
    for _ in range(n):
        rng.shuffle(pool)
        if abs(pool[:na].mean() - pool[na:].mean()) >= obs:
            cnt += 1
    return (cnt + 1) / (n + 1)

def bh_fdr(p):
    p = np.asarray(p); n = len(p)
    order = np.argsort(p)
    q = np.empty(n)
    prev = 1.0
    for rank in range(n, 0, -1):
        i = order[rank-1]
        val = p[i] * n / rank
        prev = min(prev, val)
        q[i] = prev
    return q

def main():
    df = pd.read_csv(os.path.join(RESULTS, "features.csv"))
    meta = {"id", "group", "chapter", "bupei", "missing_chars"}
    # 排版层特征（受底本物理行/段落格式污染，不参与作者层比较）
    FORMATTING = {"n_paragraphs"}
    feats = [c for c in df.columns if c not in meta and c not in FORMATTING]
    def layer(f):
        if f.startswith("punct_"): return "整理层(标点)"
        if f in ("sent_mean","sent_sd","sent_median","sent_skew","sent_p90",
                 "short_sent_pct","long_sent_pct","n_sentences","dlg_sent_mean",
                 "narr_sent_mean"): return "句读层(标点相关)"
        return "作者层(用字用词)"
    base = df[df.group == "脂本前80"]
    base_nb = df[(df.group == "脂本前80") & (~df.bupei)]
    rows = []
    for g in ("程高后40", "癸酉后28"):
        sub = df[df.group == g]
        for f in feats:
            a = base[f].dropna().values; b = sub[f].dropna().values
            if len(b) < 5 or np.std(a) == 0 and np.std(b) == 0:
                continue
            u, pu = stats.mannwhitneyu(a, b, alternative="two-sided")
            ks, pk = stats.ks_2samp(a, b)
            d = cohens_d(b, a)   # 续书相对脂本
            cd = cliffs_delta(b, a)
            sda = np.std(a, ddof=1)
            z = (np.mean(b) - np.mean(a)) / sda if sda > 1e-9 else np.nan
            rows.append(dict(group=g, feature=f, layer=layer(f),
                             脂本均值=np.mean(a), 续书均值=np.mean(b),
                             z=z, cohens_d=d, cliffs_delta=cd, p_mwu=pu, p_ks=pk))
    res = pd.DataFrame(rows)
    for g in ("程高后40", "癸酉后28"):
        m = res.group == g
        res.loc[m, "q_mwu"] = bh_fdr(res.loc[m, "p_mwu"].values)
        res.loc[m, "q_ks"] = bh_fdr(res.loc[m, "p_ks"].values)
    # 置换检验只对 FDR 显著的指标做（省算力）
    sig = res[(res.q_mwu < 0.05)]
    pp = {}
    for _, r in sig.iterrows():
        a = base[r.feature].dropna().values
        b = df[df.group == r.group][r.feature].dropna().values
        pp[(r.group, r.feature)] = perm_test(a, b, n=5000)
    res["p_perm"] = [pp.get((r.group, r.feature), np.nan) for _, r in res.iterrows()]
    res.to_csv(os.path.join(RESULTS, "feature_tests.csv"), index=False, encoding="utf-8-sig")

    summ = {}
    for g in ("程高后40", "癸酉后28"):
        sub = res[res.group == g]
        auth = sub[sub.layer == "作者层(用字用词)"]
        summ[g] = dict(
            n_features=len(sub),
            n_FDR05=int((sub.q_mwu < 0.05).sum()),
            n_FDR01=int((sub.q_mwu < 0.01).sum()),
            n_large_effect=int((sub.cohens_d.abs() > 0.8).sum()),
            n_very_large=int((sub.cohens_d.abs() > 1.2).sum()),
            median_abs_d=float(sub.cohens_d.abs().median()),
            mean_abs_z=float(sub.z.abs().mean()),
            作者层=dict(n=len(auth),
                       n_FDR05=int((auth.q_mwu < 0.05).sum()),
                       n_large=int((auth.cohens_d.abs() > 0.8).sum()),
                       n_very_large=int((auth.cohens_d.abs() > 1.2).sum()),
                       median_abs_d=float(auth.cohens_d.abs().median())))
    save_json(summ, "tests_summary.json")

    # ---- bootstrap CI：组间 classic Delta (word_MFW300) ----
    chapters = load_chapters()
    wf = load_json("word_freq.json")
    from stylo import build_word_matrix, zscore
    M, keys, ids = build_word_matrix(chapters, wf)
    F = M[:, :300]
    groups_arr = np.array([c["group"] for c in chapters])
    rng = np.random.default_rng(42)
    idx = {g: np.where(groups_arr == g)[0] for g in GROUPS}
    pairs = [("脂本前80","程高后40"), ("脂本前80","癸酉后28"), ("程高后40","癸酉后28")]
    B = 2000
    Z = zscore(F)  # z-score 固定于全样本，bootstrap 仅重抽组内回
    boots = {f"{a}|{b}": [] for a, b in pairs}
    for _ in range(B):
        samp = {g: rng.choice(idx[g], len(idx[g]), replace=True) for g in GROUPS}
        prof = {g: Z[samp[g]].mean(axis=0) for g in GROUPS}
        for a, b in pairs:
            boots[f"{a}|{b}"].append(float(np.abs(prof[a]-prof[b]).mean()))
    ci = {}
    for k, v in boots.items():
        ci[k] = dict(mean=float(np.mean(v)), lo=float(np.percentile(v, 2.5)),
                     hi=float(np.percentile(v, 97.5)))
    # 脂_程 vs 脂_癸 差值的 bootstrap 分布
    diff = np.array(boots["脂本前80|癸酉后28"]) - np.array(boots["脂本前80|程高后40"])
    ci["癸距减程距"] = dict(mean=float(diff.mean()), lo=float(np.percentile(diff, 2.5)),
                          hi=float(np.percentile(diff, 97.5)),
                          P_癸更远=float((diff > 0).mean()))
    save_json(ci, "delta_bootstrap.json")
    print(json.dumps(summ, ensure_ascii=False, indent=1))
    print("bootstrap:", json.dumps(ci, ensure_ascii=False, indent=1))
    top = res[res.group=="癸酉后28"].reindex(res[res.group=="癸酉后28"].cohens_d.abs().sort_values(ascending=False).index)
    print("\n癸酉偏离最大的20个指标:")
    print(top.head(20)[["feature","脂本均值","续书均值","cohens_d","q_mwu"]].round(4).to_string(index=False))

if __name__ == "__main__":
    main()