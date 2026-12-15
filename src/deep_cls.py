# -*- coding: utf-8 -*-
"""备选A：Transformer 作者分类 + 线性探针 + CKA 表征相似度。
  线性探针：冻结backbone取块向量→逻辑回归三分类5折（防过拟合）。
  全量微调：小Transformer分类头在2000字块上三分类5折（演示fine-tune范式）。
  CKA：三组隐藏表征相似度 (Kornblith 2019)，看程高是否比癸酉更靠近脂本。
"""
import os, sys, time, json
import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import confusion_matrix, accuracy_score
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deep_common import (seed_all, get_tok, load_mlm, small_mlm, embed_blocks,
                         group_cka, save_deep, DEVICE, MODELS, RESULTS)
from common import load_chapters, GROUPS
from attrib import make_blocks

def probe(E, labels):
    X = StandardScaler().fit_transform(E)
    skf = StratifiedKFold(5, shuffle=True, random_state=42)
    pred = cross_val_predict(LogisticRegression(C=1.0, max_iter=2000), X, labels, cv=skf)
    return dict(acc=round(float(accuracy_score(labels, pred)),3),
                cm=confusion_matrix(labels, pred, labels=GROUPS).tolist())

def finetune_small(blocks, labels, tok, epochs=2, bs=32, chunk=480):
    """全量微调小Transformer：块切成≤chunk的段（不丢字），段带块标签训练；
    评估时对一块内所有段的logits取平均再判类（多实例学习），保证用到全文。"""
    from transformers import BertForSequenceClassification
    cfg = small_mlm(tok).config; cfg.num_labels = 3
    chunks = []; owner = []
    for bi, b in enumerate(blocks):
        ids = tok.encode(b, add_special_tokens=False)
        cs = [ids[s:s+chunk] for s in range(0, len(ids), chunk)] or [[]]
        for c in cs:
            chunks.append(c); owner.append(bi)
    owner = np.array(owner)
    y = np.array([GROUPS.index(g) for g in labels])
    skf = StratifiedKFold(5, shuffle=True, random_state=42)
    preds = np.zeros(len(labels), dtype=int)
    def batch(idx):
        seqs = [[tok.cls_token_id]+chunks[i]+[tok.sep_token_id] for i in idx]
        ml = max(len(x) for x in seqs)
        ii = torch.full((len(seqs), ml), tok.pad_token_id, dtype=torch.long)
        am = torch.zeros_like(ii)
        for r, x in enumerate(seqs):
            ii[r,:len(x)]=torch.tensor(x); am[r,:len(x)]=1
        return ii.to(DEVICE), am.to(DEVICE)
    for tr, te in skf.split(np.zeros(len(labels)), y):
        tr_chunks = np.where(np.isin(owner, tr))[0]
        te_chunks = np.where(np.isin(owner, te))[0]
        model = BertForSequenceClassification(cfg).to(DEVICE)
        opt = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=0.01)
        model.train()
        for ep in range(epochs):
            order = np.random.permutation(tr_chunks)
            for s in range(0, len(order), bs):
                idx = order[s:s+bs]
                ii, am = batch(idx)
                lab = torch.tensor(y[owner[idx]], dtype=torch.long).to(DEVICE)
                out = model(input_ids=ii, attention_mask=am, labels=lab)
                opt.zero_grad(); out.loss.backward(); opt.step()
        model.eval()
        logits_sum = np.zeros((len(labels), 3)); cnt = np.zeros(len(labels))
        with torch.no_grad():
            for s in range(0, len(te_chunks), bs):
                idx = te_chunks[s:s+bs]
                ii, am = batch(idx)
                lg = model(input_ids=ii, attention_mask=am).logits.cpu().numpy()
                for r, bi in enumerate(owner[idx]):
                    logits_sum[bi] += lg[r]; cnt[bi] += 1
        preds[te] = (logits_sum[te]/cnt[te, None]).argmax(1)
    acc = float(accuracy_score(y, preds))
    rng = np.random.default_rng(0); n = len(labels)
    boots = [accuracy_score(y[rng.integers(0,n,n)], preds[rng.integers(0,n,n)]) for _ in range(1000)]
    return dict(acc=round(acc,3), acc_ci=[round(float(np.quantile(boots,0.025)),3), round(float(np.quantile(boots,0.975)),3)],
                cm=confusion_matrix(y, preds, labels=list(range(len(GROUPS)))).tolist())

def main():
    seed_all(0)
    ch = load_chapters()
    blocks, labels, meta = make_blocks(ch)
    print("块数:", {g:int((labels==g).sum()) for g in GROUPS}, flush=True)
    tok_g = get_tok("guwenbert-base"); tok_b = get_tok("bert-base-chinese")

    out = {"probe": {}, "cka": {}, "embed_dim": {}}
    Emb = {}
    idx = {g: np.where(labels==g)[0] for g in GROUPS}
    for name in ["guwen-base", "guwen-dapt", "bert-base", "small-scratch"]:
        t=time.time()
        cache = os.path.join(RESULTS, "deep", f"emb_{name}.npy")
        if os.path.exists(cache):
            E = np.load(cache)
            print(f"EMB {name} 复用缓存 {E.shape}", flush=True)
        else:
            if name == "guwen-base": model, tok = load_mlm("guwenbert-base"), tok_g
            elif name == "guwen-dapt": model, tok = load_mlm("guwen-dapt-lm"), tok_g
            elif name == "bert-base": model, tok = load_mlm("bert-base-chinese"), tok_b
            else:
                model = small_mlm(tok_b)
                model.load_state_dict(torch.load(os.path.join(MODELS,"small_scratch.pt"), map_location=DEVICE))
                tok = tok_b
            E = embed_blocks(model, blocks, tok)
            np.save(cache, E)
            del model
        Emb[name] = E
        out["embed_dim"][name] = int(E.shape[1])
        out["probe"][name] = probe(E, labels)
        print(f"PROBE {name} acc={out['probe'][name]['acc']} ({time.time()-t:.0f}s)", flush=True)
        out["cka"][name] = {
            "脂_程": round(group_cka(E[idx["脂本前80"]], E[idx["程高后40"]]),4),
            "脂_癸": round(group_cka(E[idx["脂本前80"]], E[idx["癸酉后28"]]),4),
            "程_癸": round(group_cka(E[idx["程高后40"]], E[idx["癸酉后28"]]),4),
        }
        print(f"CKA {name} {out['cka'][name]}", flush=True)
        save_deep(out, "cls_partial.json")

    save_deep(out, "cls_partial.json")
    print("PROBE_CKA_SAVED", flush=True)
    t=time.time()
    ft_cache = os.path.join(RESULTS, "deep", "finetune_small.json")
    if os.path.exists(ft_cache):
        out["finetune_small"] = json.load(open(ft_cache, encoding="utf-8"))
        print("FINETUNE 复用并行结果", flush=True)
    else:
        out["finetune_small"] = finetune_small(blocks, labels, tok_b)
        json.dump(out["finetune_small"], open(ft_cache, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"FINETUNE small acc={out['finetune_small']['acc']} ({time.time()-t:.0f}s)", flush=True)
    save_deep(out, "cls.json")
    print("CLS DONE", flush=True)

if __name__ == "__main__":
    main()