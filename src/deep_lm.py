# -*- coding: utf-8 -*-
"""主线：领域自适应“曹雪芹语言模型” + 掩码伪困惑度。
模型：
  guwen-base   古文RoBERTa原样（记忆审计基线）
  guwen-dapt   古文base 只用脂前80 继续MLM预训练（DAPT, Gururangan 2020）→ 作者LM
  bert-base    现代BERT原样（污染对照）
  small-scratch 从零小Transformer 只用脂前80 训MLM（无预训练污染锚）
  small-ctrl   从零小Transformer 只用脂前40 训MLM → 同作者对照(测脂后40)
评估：掩码伪困惑度 (Salazar 2020)，越低=越像该LM学过的语言。
闸门：① 续书对训练集严格held-out ② 同作者对照须低于跨作者 ③ 记忆审计量化base背过多少原文。
"""
import os, sys, time, json, random
import numpy as np
import torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deep_common import (seed_all, get_tok, load_mlm, small_mlm, han_windows,
                         train_mlm, masked_ppl, save_deep, DEVICE, MODELS)
from common import load_chapters, han_only, GROUPS

def windows_for(chapters, tok, pred, win=126):
    wins=[]
    for c in chapters:
        if not pred(c): continue
        ids = tok.encode(han_only(c["text"]), add_special_tokens=False)
        for s in range(0, len(ids)-win+1, win):
            wins.append(ids[s:s+win])
    return wins

def main():
    seed_all(0)
    ch = load_chapters()
    tok_g = get_tok("guwenbert-base")
    tok_b = get_tok("bert-base-chinese")
    is_z = lambda c: c["group"]=="脂本前80"
    z80 = windows_for(ch, tok_g, is_z)
    z80b = windows_for(ch, tok_b, is_z)
    z40 = windows_for(ch, tok_b, lambda c: is_z(c) and c["chapter"]<=40)
    print(f"窗口数 脂80(guwen)={len(z80)} 脂80(bert)={len(z80b)} 脂40={len(z40)}", flush=True)

    # ---- 训练 ----
    t0=time.time()
    guwen_dapt = load_mlm("guwenbert-base")
    loss = train_mlm(guwen_dapt, z80, tok_g, steps=800, bs=8, lr=5e-5, log_every=200, tag="guwen-dapt")
    guwen_dapt.save_pretrained(os.path.join(MODELS, "guwen-dapt-lm"))
    tok_g.save_pretrained(os.path.join(MODELS, "guwen-dapt-lm"))
    print(f"guwen-dapt 训练完成 loss={loss:.3f} 用时{time.time()-t0:.0f}s", flush=True)

    small = small_mlm(tok_b)
    loss_s = train_mlm(small, z80b, tok_b, steps=2000, bs=16, lr=3e-4, log_every=500, tag="small-scratch")
    torch.save(small.state_dict(), os.path.join(MODELS, "small_scratch.pt"))
    print(f"small-scratch loss={loss_s:.3f}", flush=True)

    ctrl = small_mlm(tok_b)
    loss_c = train_mlm(ctrl, z40, tok_b, steps=1500, bs=16, lr=3e-4, log_every=500, tag="small-ctrl")
    torch.save(ctrl.state_dict(), os.path.join(MODELS, "small_ctrl.pt"))
    print(f"small-ctrl loss={loss_c:.3f}", flush=True)

    # ---- 评估窗口 ----
    eval_w = {
        "程高后40": windows_for(ch, tok_g, lambda c: c["group"]=="程高后40"),
        "癸酉后28": windows_for(ch, tok_g, lambda c: c["group"]=="癸酉后28"),
    }
    eval_wb = {
        "程高后40": windows_for(ch, tok_b, lambda c: c["group"]=="程高后40"),
        "癸酉后28": windows_for(ch, tok_b, lambda c: c["group"]=="癸酉后28"),
        "脂后40": windows_for(ch, tok_b, lambda c: is_z(c) and c["chapter"]>40),
    }

    out = {"train_loss": {"guwen_dapt": loss, "small_scratch": loss_s, "small_ctrl": loss_c},
           "ppl": {}, "control": {}, "memory_audit": {}}

    # 主困惑度：guwen-dapt 与 small-scratch 预测 程/癸
    guwen_base = load_mlm("guwenbert-base")
    bert_base = load_mlm("bert-base-chinese")
    for name, model, tok, ew in [
        ("guwen-dapt", guwen_dapt, tok_g, eval_w),
        ("small-scratch", small, tok_b, eval_wb),
        ("guwen-base", guwen_base, tok_g, eval_w),
        ("bert-base", bert_base, tok_b, eval_wb),
    ]:
        out["ppl"][name] = {}
        for g, w in ew.items():
            if g not in ("程高后40","癸酉后28"): continue
            p, n = masked_ppl(model, w, tok, max_win=80, bs=64, tag=name)
            out["ppl"][name][g] = {"ppl": round(p,2), "n_tokens": n}
            print(f"PPL {name} -> {g}: {p:.1f} (n={n})", flush=True)

    # 同作者对照：small-ctrl(脂前40训) 测 脂后40 vs 程 vs 癸
    out["control"]["small-ctrl(脂前40训)"] = {}
    for g, w in eval_wb.items():
        p, n = masked_ppl(ctrl, w, tok_b, max_win=80, bs=64)
        out["control"]["small-ctrl(脂前40训)"][g] = {"ppl": round(p,2), "n_tokens": n}
        print(f"CTRL 脂前40模型 -> {g}: {p:.1f}", flush=True)

    # 记忆审计：base模型对 原文 vs 字符打乱 的困惑度比
    def shuffled(wins):
        sw=[]
        for w in wins:
            x=list(w); random.shuffle(x); sw.append(x)
        return sw
    for name, model, tok, wins_z, wins_c in [
        ("guwen-base", guwen_base, tok_g, z80, eval_w["程高后40"]),
        ("bert-base", bert_base, tok_b, z80b, eval_wb["程高后40"]),
    ]:
        out["memory_audit"][name] = {}
        for label, w in [("脂本原文", wins_z), ("脂本打乱", shuffled(wins_z)),
                         ("程高原文", wins_c), ("程高打乱", shuffled(wins_c))]:
            p, n = masked_ppl(model, w, tok, max_win=50, mask_each=False, bs=64)
            out["memory_audit"][name][label] = round(p,2)
            print(f"AUDIT {name} {label}: {p:.1f}", flush=True)
        a=out["memory_audit"][name]
        a["脂_原文打乱比"] = round(a["脂本原文"]/a["脂本打乱"],3)
        a["程_原文打乱比"] = round(a["程高原文"]/a["程高打乱"],3)

    save_deep(out, "lm.json")
    print("LM DONE", flush=True)

if __name__ == "__main__":
    main()