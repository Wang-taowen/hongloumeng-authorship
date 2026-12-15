# -*- coding: utf-8 -*-
"""作者归属实验：
  A. 三分类（脂/程/癸）2000字块 SVM/逻辑回归/随机森林 + 分层交叉验证混淆矩阵
  B. 对称二分类：脂vs程 训练→测癸酉；脂vs癸 训练→测程高（避免预设结论）
  C. 最近质心归属：每续书回判给 脂本质心 或 程高质心（Delta）
  D. Unmasking 退化曲线 (Koppel & Winter 2014)：同作者对照=脂前40vs脂后40
"""
import os, sys, io, json
import numpy as np
import pandas as pd
import jieba
from sklearn.svm import LinearSVC
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import confusion_matrix, accuracy_score
from sklearn.preprocessing import StandardScaler
from common import load_chapters, han_only, RESULTS, save_json, GROUPS, load_json
from stylo import build_word_matrix, zscore

jieba.setLogLevel(60)
BLOCK = 2000

def make_blocks(chapters):
    blocks, labels, meta = [], [], []
    for c in chapters:
        han = han_only(c["text"])
        for s in range(0, len(han) - BLOCK + 1, BLOCK):
            blocks.append(han[s:s+BLOCK])
            labels.append(c["group"])
            meta.append((c["id"], c["chapter"], s))
    return blocks, np.array(labels), meta

def word_features(blocks, keys=None, kidx=None):
    if keys is None:
        vocab = {}
        for b in blocks:
            for w in jieba.lcut(b):
                vocab[w] = vocab.get(w, 0) + 1
        keys = sorted(vocab, key=lambda w: -vocab[w])[:500]
        kidx = {k: i for i, k in enumerate(keys)}
    X = np.zeros((len(blocks), len(keys)))
    for r, b in enumerate(blocks):
        ws = [w for w in jieba.lcut(b) if w in kidx]
        for w in ws:
            X[r, kidx[w]] += 1
        X[r] /= max(1, len(ws))
    return X, keys, kidx

def func_features(blocks):
    from features import FUNC_CHARS, FUNC_WORDS
    X = np.zeros((len(blocks), len(FUNC_CHARS) + len(FUNC_WORDS)))
    for r, b in enumerate(blocks):
        for i, w in enumerate(FUNC_CHARS):
            X[r, i] = b.count(w)
        for j, w in enumerate(FUNC_WORDS):
            X[r, len(FUNC_CHARS)+j] = b.count(w)
        X[r] /= len(b) / 1000
    return X

def unmasking(Xa, Xb, keys, rounds=15, drop=50, seed=0):
    """Koppel & Winter (2014) unmasking：逐轮删除SVM权重最大的特征，
    记录交叉验证准确率退化曲线。同作者对退化慢，异作者对退化快。"""
    X = np.vstack([Xa, Xb])
    y = np.array([0]*len(Xa) + [1]*len(Xb))
    active = list(range(X.shape[1]))
    curve = []
    for it in range(rounds):
        if len(active) < 30: break
        Xs = X[:, active]
        clf = LinearSVC(C=1.0, max_iter=20000)
        skf = StratifiedKFold(5, shuffle=True, random_state=seed)
        accs = []
        for tr, te in skf.split(Xs, y):
            clf.fit(Xs[tr], y[tr])
            accs.append(clf.score(Xs[te], y[te]))
        curve.append(float(np.mean(accs)))
        clf.fit(Xs, y)
        w = np.abs(clf.coef_[0])
        kill = set(np.argsort(-w)[:drop])
        active = [a for i, a in enumerate(active) if i not in kill]
    return curve

def main():
    chapters = load_chapters()
    blocks, labels, meta = make_blocks(chapters)
    Xw, keys, kidx = word_features(blocks)
    Xf = func_features(blocks)
    X = np.hstack([Xw, Xf])
    out = {"n_blocks": {g: int((labels == g).sum()) for g in GROUPS}}

    # ---- A. 三分类 ----
    cm_res = {}
    for name, clf in [("SVM", LinearSVC(C=1.0, max_iter=8000)),
                      ("LogReg", LogisticRegression(C=1.0, max_iter=3000)),
                      ("RF", RandomForestClassifier(n_estimators=300, random_state=0, n_jobs=-1))]:
        skf = StratifiedKFold(5, shuffle=True, random_state=42)
        pred = cross_val_predict(clf, X, labels, cv=skf, n_jobs=1)
        cm = confusion_matrix(labels, pred, labels=GROUPS)
        cm_res[name] = dict(acc=float(accuracy_score(labels, pred)),
                            cm=cm.tolist(), labels=GROUPS)
    out["three_class"] = cm_res

    # ---- B. 对称二分类 ----
    bi = {}
    for train_a, train_b, test_g in [("脂本前80","程高后40","癸酉后28"),
                                     ("脂本前80","癸酉后28","程高后40")]:
        mtr = (labels == train_a) | (labels == train_b)
        mte = labels == test_g
        scaler = StandardScaler().fit(X[mtr])
        Xtr, Xte = scaler.transform(X[mtr]), scaler.transform(X[mte])
        ytr = (labels[mtr] == train_a).astype(int)
        clf = LogisticRegression(C=1.0, max_iter=3000)
        skf = StratifiedKFold(5, shuffle=True, random_state=42)
        cvacc = float(np.mean([clf.fit(Xtr[tr], ytr[tr]).score(Xtr[te], ytr[te])
                               for tr, te in skf.split(Xtr, ytr)]))
        clf.fit(Xtr, ytr)
        p = clf.predict_proba(Xte)[:, 1]   # P(脂本)
        # 训练组自身的留出概率（对照）
        p_tr = cross_val_predict(LogisticRegression(C=1.0, max_iter=3000),
                                 Xtr, ytr, cv=skf, method="predict_proba")[:, 1]
        bi[f"{train_a}vs{train_b}→{test_g}"] = dict(
            cv_acc=cvacc,
            test_P脂_mean=float(p.mean()), test_P脂_sd=float(p.std()),
            test_P脂_min=float(p.min()), test_P脂_max=float(p.max()),
            trainA_P脂_mean=float(p_tr[ytr == 1].mean()),
            trainB_P脂_mean=float(p_tr[ytr == 0].mean()),
            per_block=[dict(id=meta[i][0], chapter=int(meta[i][1]), p=float(p[j]))
                       for j, i in enumerate(np.where(mte)[0])])
    out["binary"] = bi

    # ---- C. 最近质心归属（回级，word_MFW300 classic Delta）----
    wf = load_json("word_freq.json")
    M, wkeys, ids = build_word_matrix(chapters, wf)
    Z = zscore(M[:, :300])
    ga = np.array([c["group"] for c in chapters])
    cent = {g: Z[ga == g].mean(axis=0) for g in GROUPS}
    votes = {}
    for g in ("程高后40", "癸酉后28"):
        rows = []
        for i in np.where(ga == g)[0]:
            d_zhi = np.abs(Z[i]-cent["脂本前80"]).mean()
            d_cheng = np.abs(Z[i]-cent["程高后40"]).mean()
            d_gui = np.abs(Z[i]-cent["癸酉后28"]).mean()
            # 跨组归属：排除自身组质心，只问"更像脂本还是更像另一续书"
            other = "程高后40" if g == "癸酉后28" else "癸酉后28"
            d_other = d_cheng if other == "程高后40" else d_gui
            rows.append(dict(id=ids[i], chapter=int(chapters[i]["chapter"]),
                             d_脂=float(d_zhi), d_程=float(d_cheng), d_癸=float(d_gui),
                             cross_nearest="脂" if d_zhi < d_other else other[:2]))
        votes[g] = rows
    out["centroid_votes"] = votes

    # ---- D. Unmasking ----
    # 块级词频 top1000 特征（特征池越大，退化曲线越有分辨力）
    vocab = {}
    for b in blocks:
        for w in jieba.lcut(b):
            vocab[w] = vocab.get(w, 0) + 1
    keys1000 = sorted(vocab, key=lambda w: -vocab[w])[:1000]
    kidx1000 = {k: i for i, k in enumerate(keys1000)}
    Xw1000 = np.zeros((len(blocks), 1000))
    for r, b in enumerate(blocks):
        ws = [w for w in jieba.lcut(b) if w in kidx1000]
        for w in ws:
            Xw1000[r, kidx1000[w]] += 1
        Xw1000[r] /= max(1, len(ws))
    pairs = [("脂本前80","程高后40"), ("脂本前80","癸酉后28"), ("程高后40","癸酉后28")]
    curves = {}
    for a, b in pairs:
        curves[f"{a}|{b}"] = unmasking(Xw1000[labels == a], Xw1000[labels == b], keys1000)
    z80 = labels == "脂本前80"
    ch80 = np.array([m[1] for m in meta])
    a_mask = z80 & (ch80 <= 40); b_mask = z80 & (ch80 > 40)
    curves["脂前40|脂后40(同作者对照)"] = unmasking(Xw1000[a_mask], Xw1000[b_mask], keys1000)
    out["unmasking"] = curves
    save_json(out, "attribution.json")
    print("块数:", out["n_blocks"])
    for k, v in cm_res.items():
        print(k, "acc=", round(v["acc"], 3), "cm=", v["cm"])
    for k, v in bi.items():
        print(k, {kk: round(vv, 3) for kk, vv in v.items() if not isinstance(vv, list)})
    for g, rows in votes.items():
        from collections import Counter
        print(g, "跨组最近质心:", Counter(r["cross_nearest"] for r in rows))
    for k, v in curves.items():
        print("unmasking", k, [round(x, 3) for x in v])

if __name__ == "__main__":
    main()