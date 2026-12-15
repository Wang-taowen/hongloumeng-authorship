# -*- coding: utf-8 -*-
"""备选B：对比学习作者验证嵌入（深度版 unmasking 思路）。
冻结backbone块向量 + 可训投影MLP，三元组损失：anchor=脂块, positive=另一脂块, negative=程/癸块。
防泄露：脂本块按回分层留出20%作测试，训练只见80%脂块；测试脂块从未参与训练。
验证：测试脂块 vs 训练脂块(同作者,标签1) 与 vs 程/癸(异作者,标签0) 的余弦→AUC。
同作者校准：脂前40 vs 脂后40 余弦应高于 脂 vs 续书。
"""
import os, sys, time
import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import roc_auc_score
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deep_common import seed_all, save_deep, DEVICE, RESULTS
from common import load_chapters, GROUPS
from attrib import make_blocks

class Proj(nn.Module):
    def __init__(self, d, h=256, o=128):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(d,h), nn.ReLU(), nn.Linear(h,o))
    def forward(self, x):
        return nn.functional.normalize(self.net(x), dim=1)

def cos(a, b):
    a = a/np.linalg.norm(a,axis=1,keepdims=True); b = b/np.linalg.norm(b,axis=1,keepdims=True)
    return (a*b).sum(1)

def run_one(E, labels, meta, tag, steps=400, bs=32):
    seed_all(0)
    z = np.where(labels=="脂本前80")[0]
    ch = np.array([m[1] for m in meta])
    # 按回分层留出20%脂块
    rng = np.random.RandomState(0); test_z=[]; train_z=[]
    for c in sorted(set(ch[z])):
        idx = z[ch[z]==c]; rng.shuffle(idx)
        k = max(1, int(len(idx)*0.2))
        test_z += list(idx[:k]); train_z += list(idx[k:])
    train_z=np.array(train_z); test_z=np.array(test_z)
    c_idx = np.where(labels=="程高后40")[0]; g_idx = np.where(labels=="癸酉后28")[0]
    # 负样本也按块留出20%：训练只用80%程/癸块，评估只用留出的20%，消除in-sample乐观
    def split_neg(idx):
        idx = idx.copy(); rng.shuffle(idx)
        k = max(1, int(len(idx)*0.2))
        return idx[k:], idx[:k]
    c_tr, c_te = split_neg(c_idx); g_tr, g_te = split_neg(g_idx)
    neg = np.concatenate([c_tr, g_tr])

    d = E.shape[1]
    proj = Proj(d).to(DEVICE)
    opt = torch.optim.AdamW(proj.parameters(), lr=1e-3, weight_decay=1e-4)
    lossf = nn.TripletMarginLoss(margin=0.3)
    Et = torch.tensor(E, dtype=torch.float32, device=DEVICE)
    proj.train(); losses=[]
    for s in range(steps):
        a = train_z[rng.randint(len(train_z), size=bs)]
        p = train_z[rng.randint(len(train_z), size=bs)]
        n = neg[rng.randint(len(neg), size=bs)]
        za, zp, zn = proj(Et[a]), proj(Et[p]), proj(Et[n])
        loss = lossf(za, zp, zn)
        opt.zero_grad(); loss.backward(); opt.step(); losses.append(loss.item())
    proj.eval()
    with torch.no_grad():
        Z = proj(Et).cpu().numpy()
    # 测试脂块 vs 训练脂块(同作者) / vs 程 / vs 癸
    rng2 = np.random.RandomState(1)
    def sample_pairs(idxA, idxB, n=2000):
        a = idxA[rng2.randint(len(idxA), size=n)]; b = idxB[rng2.randint(len(idxB), size=n)]
        return cos(Z[a], Z[b])
    same = sample_pairs(test_z, train_z)
    diff_c = sample_pairs(test_z, c_te)
    diff_g = sample_pairs(test_z, g_te)
    ins_c = sample_pairs(test_z, c_tr)
    ins_g = sample_pairs(test_z, g_tr)
    y = np.concatenate([np.ones(len(same)), np.zeros(len(diff_c)+len(diff_g))])
    sc = np.concatenate([same, diff_c, diff_g])
    auc = roc_auc_score(y, sc)
    rb = np.random.default_rng(0); nb = len(y)
    aucs = [roc_auc_score(y[rb.integers(0,nb,nb)], sc[rb.integers(0,nb,nb)]) for _ in range(1000)]
    # 同作者校准：脂前40 vs 脂后40
    z40 = z[ch[z]<=40]; z40b = z[ch[z]>40]
    cal = sample_pairs(z40, z40b)
    return dict(
        train_loss=round(float(np.mean(losses[-50:])),4),
        n_test_z=len(test_z), n_train_z=len(train_z),
        n_test_neg=len(c_te)+len(g_te), n_train_neg=len(neg),
        cos_脂脂_同作者=round(float(same.mean()),4),
        cos_脂程=round(float(diff_c.mean()),4),
        cos_脂癸=round(float(diff_g.mean()),4),
        cos_脂程_insample=round(float(ins_c.mean()),4),
        cos_脂癸_insample=round(float(ins_g.mean()),4),
        cos_脂前40_脂后40=round(float(cal.mean()),4),
        verification_AUC=round(float(auc),4),
        verification_AUC_ci=[round(float(np.quantile(aucs,0.025)),4), round(float(np.quantile(aucs,0.975)),4)],
        auc_脂vs程=round(float(roc_auc_score(np.concatenate([np.ones(len(same)),np.zeros(len(diff_c))]), np.concatenate([same,diff_c]))),4),
        auc_脂vs癸=round(float(roc_auc_score(np.concatenate([np.ones(len(same)),np.zeros(len(diff_g))]), np.concatenate([same,diff_g]))),4),
    )

def main():
    ch = load_chapters(); blocks, labels, meta = make_blocks(ch)
    out={}
    for name in ["guwen-dapt","small-scratch","guwen-base","bert-base"]:
        p = os.path.join(RESULTS,"deep",f"emb_{name}.npy")
        if not os.path.exists(p):
            print("skip missing emb", name); continue
        E = np.load(p)
        t=time.time()
        out[name] = run_one(E, labels, meta, name)
        print(f"CONTRAST {name}: AUC={out[name]['verification_AUC']} "
              f"脂脂={out[name]['cos_脂脂_同作者']} 脂程={out[name]['cos_脂程']} 脂癸={out[name]['cos_脂癸']} "
              f"({time.time()-t:.0f}s)", flush=True)
    save_deep(out, "contrast.json")
    print("CONTRAST DONE", flush=True)

if __name__ == "__main__":
    main()