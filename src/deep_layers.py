# -*- coding: utf-8 -*-
"""A：逐层探针 + 逐层CKA。看作者信号在Transformer哪一层涌现/消失。
每层：冻结该层隐藏表征→逻辑回归三分类5折acc；以及 脂-程 / 脂-癸 线性CKA。
层0为嵌入层，其余为各Transformer块输出。"""
import os, sys, time
import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import accuracy_score
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deep_common import (seed_all, get_tok, load_mlm, small_mlm,
                         embed_blocks_layers, group_cka, save_deep, DEVICE, MODELS, RESULTS)
from common import load_chapters, GROUPS
from attrib import make_blocks

def main():
    seed_all(0)
    ch = load_chapters()
    blocks, labels, meta = make_blocks(ch)
    tok_g = get_tok("guwenbert-base"); tok_b = get_tok("bert-base-chinese")
    backbones = {}
    backbones["guwen-base"] = (load_mlm("guwenbert-base"), tok_g)
    backbones["guwen-dapt"] = (load_mlm("guwen-dapt-lm"), tok_g)
    backbones["bert-base"] = (load_mlm("bert-base-chinese"), tok_b)
    sm = small_mlm(tok_b)
    sm.load_state_dict(torch.load(os.path.join(MODELS, "small_scratch.pt"), map_location=DEVICE))
    backbones["small-scratch"] = (sm, tok_b)
    idx = {g: np.where(labels == g)[0] for g in GROUPS}
    out = {}
    for name, (model, tok) in backbones.items():
        t = time.time()
        cache = os.path.join(RESULTS, "deep", f"emb_layers_{name}.npy")
        if os.path.exists(cache):
            E = np.load(cache)
        else:
            E = embed_blocks_layers(model, blocks, tok)   # (n_layers, n_blocks, dim)
            np.save(cache, E)
            np.save(os.path.join(RESULTS, "deep", f"emb_{name}.npy"), E[-1])
        per = {}
        for li in range(E.shape[0]):
            X = StandardScaler().fit_transform(E[li])
            skf = StratifiedKFold(5, shuffle=True, random_state=42)
            pred = cross_val_predict(LogisticRegression(C=1.0, max_iter=2000), X, labels, cv=skf)
            per[str(li)] = {
                "acc": round(float(accuracy_score(labels, pred)), 3),
                "cka_脂程": round(group_cka(E[li][idx["脂本前80"]], E[li][idx["程高后40"]]), 4),
                "cka_脂癸": round(group_cka(E[li][idx["脂本前80"]], E[li][idx["癸酉后28"]]), 4),
            }
        out[name] = per
        best = max(per.items(), key=lambda kv: kv[1]["acc"])
        print(f"LAYERS {name}: {E.shape[0]}层 最佳层{best[0]} acc={best[1]['acc']} ({time.time()-t:.0f}s)", flush=True)
        save_deep(out, "layers_partial.json")
    save_deep(out, "layers.json")
    print("LAYERS DONE", flush=True)

if __name__ == "__main__":
    main()