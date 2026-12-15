# -*- coding: utf-8 -*-
"""GPU 全量（不打折）深度实验编排。
与 CPU 轻量版差异：① 训练步数加大 ② 困惑度全文逐词、不抽样 ③ 窗口级 bootstrap CI
④ 微调全文分块不丢字 ⑤ 对比学习负样本留出。用法：HLM_DEVICE=cuda python run_gpu.py
"""
import os, sys, time, random
os.environ.setdefault("HLM_DEVICE", "cuda")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
import numpy as np
import torch
from deep_common import (seed_all, get_tok, load_mlm, small_mlm, train_mlm,
                         ppl_per_window, bootstrap_ci, save_deep, DEVICE, MODELS)
from common import load_chapters, han_only
from deep_lm import windows_for

def full_ppl(model, wins, tok, bs=256):
    p, per, n = ppl_per_window(model, wins, tok, bs=bs)
    lo, hi = bootstrap_ci(per)
    return {"ppl": round(p, 2), "ci": [round(lo, 2), round(hi, 2)], "n_tokens": int(n), "n_windows": len(per)}

def main():
    seed_all(0)
    print("DEVICE:", DEVICE, torch.cuda.get_device_name(0) if DEVICE.type == "cuda" else "", flush=True)
    ch = load_chapters()
    tok_g = get_tok("guwenbert-base"); tok_b = get_tok("bert-base-chinese")
    is_z = lambda c: c["group"] == "脂本前80"
    z80 = windows_for(ch, tok_g, is_z)
    z80b = windows_for(ch, tok_b, is_z)
    z40 = windows_for(ch, tok_b, lambda c: is_z(c) and c["chapter"] <= 40)
    print(f"窗口数 脂80(guwen)={len(z80)} 脂80(bert)={len(z80b)} 脂40={len(z40)}", flush=True)

    t0 = time.time()
    guwen_dapt = load_mlm("guwenbert-base")
    loss = train_mlm(guwen_dapt, z80, tok_g, steps=4000, bs=16, lr=5e-5, log_every=500, tag="guwen-dapt")
    guwen_dapt.save_pretrained(os.path.join(MODELS, "guwen-dapt-lm"))
    tok_g.save_pretrained(os.path.join(MODELS, "guwen-dapt-lm"))
    print(f"guwen-dapt loss={loss:.3f} {time.time()-t0:.0f}s", flush=True)

    small = small_mlm(tok_b)
    loss_s = train_mlm(small, z80b, tok_b, steps=8000, bs=32, lr=3e-4, log_every=1000, tag="small-scratch")
    torch.save(small.state_dict(), os.path.join(MODELS, "small_scratch.pt"))
    ctrl = small_mlm(tok_b)
    loss_c = train_mlm(ctrl, z40, tok_b, steps=5000, bs=32, lr=3e-4, log_every=1000, tag="small-ctrl")
    torch.save(ctrl.state_dict(), os.path.join(MODELS, "small_ctrl.pt"))
    print(f"small loss={loss_s:.3f} ctrl loss={loss_c:.3f}", flush=True)

    eval_w = {g: windows_for(ch, tok_g, lambda c, g=g: c["group"] == g) for g in ["程高后40", "癸酉后28"]}
    eval_wb = {g: windows_for(ch, tok_b, lambda c, g=g: c["group"] == g) for g in ["程高后40", "癸酉后28"]}
    eval_wb["脂后40"] = windows_for(ch, tok_b, lambda c: is_z(c) and c["chapter"] > 40)

    out = {"train_loss": {"guwen_dapt": loss, "small_scratch": loss_s, "small_ctrl": loss_c},
           "ppl": {}, "control": {}, "memory_audit": {}, "device": str(DEVICE)}
    guwen_base = load_mlm("guwenbert-base"); bert_base = load_mlm("bert-base-chinese")
    for name, model, tok, ew in [("guwen-dapt", guwen_dapt, tok_g, eval_w),
                                 ("small-scratch", small, tok_b, eval_wb),
                                 ("guwen-base", guwen_base, tok_g, eval_w),
                                 ("bert-base", bert_base, tok_b, eval_wb)]:
        out["ppl"][name] = {}
        for g in ["程高后40", "癸酉后28"]:
            r = full_ppl(model, ew[g], tok)
            out["ppl"][name][g] = r
            print(f"PPL {name} -> {g}: {r['ppl']} CI{r['ci']} n={r['n_tokens']}", flush=True)

    out["control"]["small-ctrl(脂前40训)"] = {}
    for g, w in eval_wb.items():
        r = full_ppl(ctrl, w, tok_b)
        out["control"]["small-ctrl(脂前40训)"][g] = r
        print(f"CTRL -> {g}: {r['ppl']} CI{r['ci']}", flush=True)

    def shuffled(wins):
        sw = []
        for w in wins:
            x = list(w); random.shuffle(x); sw.append(x)
        return sw
    for name, model, tok, wz, wc in [("guwen-base", guwen_base, tok_g, z80, eval_w["程高后40"]),
                                     ("bert-base", bert_base, tok_b, z80b, eval_wb["程高后40"])]:
        out["memory_audit"][name] = {}
        for label, w in [("脂本原文", wz[:150]), ("脂本打乱", shuffled(wz[:150])),
                         ("程高原文", wc[:150]), ("程高打乱", shuffled(wc[:150]))]:
            p, per, n = ppl_per_window(model, w, tok, bs=256)
            out["memory_audit"][name][label] = round(p, 2)
            print(f"AUDIT {name} {label}: {p:.1f}", flush=True)
        a = out["memory_audit"][name]
        a["脂_原文打乱比"] = round(a["脂本原文"] / a["脂本打乱"], 3)
        a["程_原文打乱比"] = round(a["程高原文"] / a["程高打乱"], 3)

    save_deep(out, "lm.json")
    print("LM FULL DONE", flush=True)

    import deep_cls, deep_contrast, deep_layers, deep_llm
    deep_cls.main()
    deep_contrast.main()
    deep_layers.main()
    deep_llm.main()
    print("GPU_ALL_DONE", flush=True)

if __name__ == "__main__":
    main()