# -*- coding: utf-8 -*-
"""文体测量学核心：Burrows Delta 家族、MFW z-score、距离矩阵、
PCA / t-SNE / 层次聚类、滚动风格漂移、补配回敏感性。
方法背书: Burrows(2002), Hoover(2004), Eder et al.(2016), 李贤平(1987)。
"""
import os, json, sys, io
import numpy as np
import pandas as pd
from scipy.spatial.distance import pdist, squareform
from scipy.cluster.hierarchy import linkage, dendrogram, fcluster
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from common import load_chapters, RESULTS, save_json, load_json, GROUPS, han_only

def build_word_matrix(chapters, word_freqs):
    ids = [c["id"] for c in chapters]
    vocab = {}
    for cid in ids:
        for w, v in word_freqs[cid].items():
            vocab[w] = vocab.get(w, 0) + v
    keys = sorted(vocab, key=lambda w: -vocab[w])
    M = np.zeros((len(ids), len(keys)))
    kidx = {k: i for i, k in enumerate(keys)}
    totals = np.array([sum(word_freqs[cid].values()) for cid in ids])
    for r, cid in enumerate(ids):
        for w, v in word_freqs[cid].items():
            M[r, kidx[w]] = v / totals[r] * 1000
    return M, keys, ids

def zscore(M):
    mu = M.mean(axis=0); sd = M.std(axis=0)
    sd[sd == 0] = 1
    return (M - mu) / sd

def delta_classic(Z, a, b):
    return np.abs(Z[a] - Z[b]).mean()

def delta_matrix(Z, kind="classic"):
    n = len(Z)
    D = np.zeros((n, n))
    if kind == "classic":
        for i in range(n):
            D[i] = np.abs(Z - Z[i]).mean(axis=1)
    elif kind == "euclidean":
        D = squareform(pdist(Z, "euclidean")) / Z.shape[1]
    elif kind == "cosine":
        Zn = Z / (np.linalg.norm(Z, axis=1, keepdims=True) + 1e-12)
        D = 1 - Zn @ Zn.T
    elif kind == "eder":
        # Eder's Delta: 按频率排名加权（排名越靠前权重越大）
        nfeat = Z.shape[1]
        w = (nfeat - np.arange(nfeat) + 1) / nfeat
        for i in range(n):
            D[i] = (np.abs(Z - Z[i]) * w).mean(axis=1)
    return D

def group_profile(Z, groups_arr, g):
    return Z[groups_arr == g].mean(axis=0)

def main():
    chapters = load_chapters()
    wf = load_json("word_freq.json")
    ids = [c["id"] for c in chapters]
    groups_arr = np.array([c["group"] for c in chapters])
    chap_arr = np.array([c["chapter"] for c in chapters])
    bupei = np.array([c["bupei"] for c in chapters])
    M, keys, _ = build_word_matrix(chapters, wf)
    ng = np.load(os.path.join(RESULTS, "char_ngrams.npz"), allow_pickle=True)
    out = {}

    # ---- 多特征集 × 多 Delta 变体 的组间距离 ----
    featsets = {}
    for K in (100, 200, 300, 500, 1000):
        featsets[f"word_MFW{K}"] = M[:, :K]
    for ngram in (1, 2, 3):
        Cm = ng[f"ng{ngram}"].astype(float)
        tot = Cm.sum(axis=1, keepdims=True)
        Cr = Cm / tot * 1000
        order = np.argsort(-Cm.sum(axis=0))
        for K in (200, 500):
            featsets[f"char{ngram}_top{K}"] = Cr[:, order[:K]]
    # 虚字集（李贤平式）
    df = pd.read_csv(os.path.join(RESULTS, "features.csv"))
    fc_cols = [c for c in df.columns if c.startswith("fc_") or c.startswith("fw_")]
    featsets["虚字全集"] = df[fc_cols].values

    rows = []
    for fname, F in featsets.items():
        Z = zscore(F)
        for kind in ("classic", "euclidean", "cosine", "eder"):
            D = delta_matrix(Z, kind)
            prof = {g: group_profile(Z, groups_arr, g) for g in GROUPS}
            def gd(a, b):
                if kind == "classic": return np.abs(prof[a]-prof[b]).mean()
                if kind == "euclidean": return np.linalg.norm(prof[a]-prof[b])/Z.shape[1]
                if kind == "cosine":
                    va, vb = prof[a], prof[b]
                    return 1 - va@vb/(np.linalg.norm(va)*np.linalg.norm(vb)+1e-12)
                if kind == "eder":
                    w = (Z.shape[1]-np.arange(Z.shape[1])+1)/Z.shape[1]
                    return (np.abs(prof[a]-prof[b])*w).mean()
            rows.append(dict(featset=fname, delta=kind,
                             脂_程=gd("脂本前80","程高后40"),
                             脂_癸=gd("脂本前80","癸酉后28"),
                             程_癸=gd("程高后40","癸酉后28")))
            if fname == "word_MFW300" and kind == "classic":
                np.save(os.path.join(RESULTS, "D_word300.npy"), D)
                save_json({"ids": ids, "keys": keys[:300]}, "D_word300_meta.json")
            if fname == "char2_top500" and kind == "classic":
                np.save(os.path.join(RESULTS, "D_char2.npy"), D)
    pd.DataFrame(rows).to_csv(os.path.join(RESULTS, "delta_groups.csv"), index=False, encoding="utf-8-sig")

    # ---- 每回至脂本质心的距离（word_MFW300 classic + char2_top500）----
    per_ch = []
    for fname in ("word_MFW300", "char2_top500"):
        Z = zscore(featsets[fname])
        centroid = group_profile(Z, groups_arr, "脂本前80")
        d = np.abs(Z - centroid).mean(axis=1)
        base = d[groups_arr == "脂本前80"]
        for i, cid in enumerate(ids):
            pct = (base < d[i]).mean()
            per_ch.append(dict(id=cid, group=groups_arr[i], chapter=int(chap_arr[i]),
                               featset=fname, delta_to_脂=d[i], 脂本内百分位=pct))
    pd.DataFrame(per_ch).to_csv(os.path.join(RESULTS, "chapter_distance.csv"), index=False, encoding="utf-8-sig")

    # ---- PCA / t-SNE（word_MFW300 + 虚字 拼接）----
    Z = zscore(np.hstack([featsets["word_MFW300"], zscore(featsets["虚字全集"])]))
    pca = PCA(n_components=5).fit(Z)
    P = pca.transform(Z)
    ts = TSNE(n_components=2, perplexity=25, init="pca", random_state=42).fit_transform(Z)
    np.savez(os.path.join(RESULTS, "embeddings.npz"), pca=P, tsne=ts,
             ids=np.array(ids), groups=groups_arr, chapters=chap_arr,
             evr=pca.explained_variance_ratio_)
    out["pca_evr"] = pca.explained_variance_ratio_.tolist()

    # ---- 层次聚类：10回块 ----
    blocks, blabels, bgroups = [], [], []
    for g in GROUPS:
        idx = np.where(groups_arr == g)[0]
        for s in range(0, len(idx), 10):
            chunk = idx[s:s+10]
            blocks.append(Z[chunk].mean(axis=0))
            blabels.append(f"{g[:2]}{chap_arr[chunk[0]]}-{chap_arr[chunk[-1]]}")
            bgroups.append(g)
    B = np.array(blocks)
    L = linkage(B, method="ward")
    np.savez(os.path.join(RESULTS, "block_cluster.npz"), B=B,
             labels=np.array(blabels), groups=np.array(bgroups))
    from scipy.cluster.hierarchy import to_tree
    out["block_labels"] = blabels

    # ---- 滚动漂移：每10回块到脂本质心 ----
    centroid = group_profile(Z, groups_arr, "脂本前80")
    roll = [dict(block=blabels[i], group=bgroups[i],
                 delta=float(np.abs(B[i]-centroid).mean())) for i in range(len(B))]
    save_json(roll, "rolling_drift.json")

    # ---- 敏感性：剔除补配回64/67 ----
    keep = ~bupei
    Zk = zscore(featsets["word_MFW300"][keep])
    gk = groups_arr[keep]
    prof = {g: Zk[gk == g].mean(axis=0) for g in GROUPS}
    out["sensitivity_no_bupei"] = {
        "脂_程": float(np.abs(prof["脂本前80"]-prof["程高后40"]).mean()),
        "脂_癸": float(np.abs(prof["脂本前80"]-prof["癸酉后28"]).mean()),
        "程_癸": float(np.abs(prof["程高后40"]-prof["癸酉后28"]).mean())}
    # 前80内部一致性：前40 vs 后40（陈大康A/B组检验）
    z80 = Z[groups_arr == "脂本前80"]
    out["intra_脂本"] = {
        "前40_vs_后40": float(np.abs(z80[:40].mean(axis=0)-z80[40:].mean(axis=0)).mean()),
        "前40_vs_程高": float(np.abs(z80[:40].mean(axis=0)-group_profile(Z,groups_arr,"程高后40")).mean()),
        "后40_vs_程高": float(np.abs(z80[40:].mean(axis=0)-group_profile(Z,groups_arr,"程高后40")).mean()),
        "前40_vs_癸酉": float(np.abs(z80[:40].mean(axis=0)-group_profile(Z,groups_arr,"癸酉后28")).mean()),
        "后40_vs_癸酉": float(np.abs(z80[40:].mean(axis=0)-group_profile(Z,groups_arr,"癸酉后28")).mean())}
    # 程高内部 C1(81-100) vs C2(101-120)（陈大康残稿假说检验）
    zc = Z[groups_arr == "程高后40"]
    out["intra_程高"] = {
        "C1_vs_脂": float(np.abs(zc[:20].mean(axis=0)-centroid).mean()),
        "C2_vs_脂": float(np.abs(zc[20:].mean(axis=0)-centroid).mean()),
        "C1_vs_C2": float(np.abs(zc[:20].mean(axis=0)-zc[20:].mean(axis=0)).mean())}
    zg = Z[groups_arr == "癸酉后28"]
    out["intra_癸酉"] = {
        "前14_vs_脂": float(np.abs(zg[:14].mean(axis=0)-centroid).mean()),
        "后14_vs_脂": float(np.abs(zg[14:].mean(axis=0)-centroid).mean()),
        "前14_vs_后14": float(np.abs(zg[:14].mean(axis=0)-zg[14:].mean(axis=0)).mean())}
    save_json(out, "stylo_summary.json")
    print("组间距离表（classic Delta, word_MFW300）:")
    t = pd.DataFrame(rows)
    print(t[(t.featset=="word_MFW300")].round(4).to_string(index=False))
    print("\n每回距离（word_MFW300）组均值:")
    pc = pd.DataFrame(per_ch)
    print(pc[pc.featset=="word_MFW300"].groupby("group")["delta_to_脂"].agg(["mean","std","min","max"]).round(4))
    print("\n内部一致性:", json.dumps(out["intra_脂本"], ensure_ascii=False, indent=1))
    print("程高C1/C2:", out["intra_程高"], " 癸酉前后:", out["intra_癸酉"])
    print("PCA解释方差:", np.round(pca.explained_variance_ratio_[:5], 3))

if __name__ == "__main__":
    main()