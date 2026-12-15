# -*- coding: utf-8 -*-
"""B：现代LLM污染审计（Qwen2.5-1.5B，因果LM）。
两项全量测量：
 1 因果PPL：原文 vs 窗内字序打乱。若模型背过原文，原文PPL应显著低于打乱。
 2 背诵测试：给前32字贪心续写64字，与真实续文比 完全命中率 / 平均最长公共前缀占比。
目的：量化现代模型对红楼梦原文的记忆，坐实"base LM 的 PPL 不能直接当作者证据"。
癸酉本为现代拟作，预期记忆显著弱于脂/程，作为对照。"""
import os, sys, time, random
import numpy as np
import torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deep_common import seed_all, save_deep, DEVICE, MODELS
from common import load_chapters, han_only, GROUPS

WIN = 126
N_WIN = 150
N_REC = 30

def windows_for(ch, tok, pred, win=WIN):
    wins = []
    for c in ch:
        if not pred(c): continue
        ids = tok.encode(han_only(c["text"]), add_special_tokens=False)
        for s in range(0, len(ids) - win + 1, win):
            wins.append(ids[s:s + win])
    return wins

@torch.no_grad()
def causal_ppl(model, wins, tok, bs=32):
    """全量：每个token都计入NLL，一次前向得到整窗所有位置，不抽样。"""
    model.eval()
    nll = 0.0; cnt = 0
    for s in range(0, len(wins), bs):
        batch = wins[s:s + bs]
        ids = torch.tensor(batch, dtype=torch.long).to(DEVICE)
        out = model(input_ids=ids)
        lg = out.logits[:, :-1, :]
        tg = ids[:, 1:]
        ce = torch.nn.functional.cross_entropy(
            lg.reshape(-1, lg.size(-1)), tg.reshape(-1), reduction="none").reshape(tg.shape)
        nll += ce.sum().item(); cnt += tg.numel()
    return float(np.exp(nll / max(1, cnt))), cnt

@torch.no_grad()
def recite_seq(model, tok, pairs, gen=64):
    """逐条贪心续写（基准口径）。"""
    hits = 0; fracs = []; conts = []
    for prompt, truth in pairs:
        ids = tok.encode(prompt, add_special_tokens=False)
        input_ids = torch.tensor([ids], dtype=torch.long).to(DEVICE)
        out = model.generate(input_ids, max_new_tokens=gen, do_sample=False,
                             pad_token_id=tok.eos_token_id)
        cont = han_only(tok.decode(out[0][len(ids):], skip_special_tokens=True))
        conts.append(cont)
        th = han_only(truth)
        if cont and cont == th[:len(cont)]:
            hits += 1
        k = 0
        for a, b in zip(cont, th):
            if a == b: k += 1
            else: break
        fracs.append(k / max(1, len(th)))
    return round(hits / len(pairs), 4), round(float(np.mean(fracs)), 4), conts

@torch.no_grad()
def recite(model, tok, pairs, gen=64):
    """批量贪心续写：左padding+attention_mask，逐条结果与 recite_seq 完全一致（已自检）。
    仅为吞吐优化，不抽样、不截断、不改变解码规则。"""
    if not pairs:
        return 0.0, 0.0
    ids_list = [tok.encode(p, add_special_tokens=False) for p, _ in pairs]
    ml = max(len(x) for x in ids_list)
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    ii = torch.full((len(ids_list), ml), pad, dtype=torch.long)
    am = torch.zeros_like(ii)
    for r, x in enumerate(ids_list):
        ii[r, ml - len(x):] = torch.tensor(x); am[r, ml - len(x):] = 1
    out = model.generate(ii.to(DEVICE), attention_mask=am.to(DEVICE), max_new_tokens=gen,
                         do_sample=False, pad_token_id=tok.eos_token_id)
    conts = [han_only(tok.decode(out[r][ml:], skip_special_tokens=True)) for r in range(len(pairs))]
    hits = 0; fracs = []
    for cont, (_, truth) in zip(conts, pairs):
        th = han_only(truth)
        if cont and cont == th[:len(cont)]:
            hits += 1
        k = 0
        for a, b in zip(cont, th):
            if a == b: k += 1
            else: break
        fracs.append(k / max(1, len(th)))
    return round(hits / len(pairs), 4), round(float(np.mean(fracs)), 4)

def verify_recite(model, tok, pairs, gen=64):
    """自检：批量解码与逐条解码在同样本上必须逐字相同，否则报错终止。"""
    sub = pairs[:2]
    if not sub:
        return True
    _, _, cs = recite_seq(model, tok, sub, gen)
    ids_list = [tok.encode(p, add_special_tokens=False) for p, _ in sub]
    ml = max(len(x) for x in ids_list)
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    ii = torch.full((len(ids_list), ml), pad, dtype=torch.long)
    am = torch.zeros_like(ii)
    for r, x in enumerate(ids_list):
        ii[r, ml - len(x):] = torch.tensor(x); am[r, ml - len(x):] = 1
    with torch.no_grad():
        out = model.generate(ii.to(DEVICE), attention_mask=am.to(DEVICE), max_new_tokens=gen,
                             do_sample=False, pad_token_id=tok.eos_token_id)
    cb = [han_only(tok.decode(out[r][ml:], skip_special_tokens=True)) for r in range(len(sub))]
    ok = all(a == b for a, b in zip(cs, cb))
    print("RECITE_BATCH_SELF_CHECK:", "PASS" if ok else "FAIL", flush=True)
    if not ok:
        raise RuntimeError("批量解码与逐条解码不一致，终止以保证口径不变")
    return ok

def main():
    seed_all(0)
    from transformers import AutoTokenizer, AutoModelForCausalLM
    path = os.path.join(MODELS, "Qwen2.5-1.5B")
    tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(path, local_files_only=True).to(DEVICE)
    model = model.half() if DEVICE.type == "cuda" else model.float()
    model = model.eval()
    ch = load_chapters()
    out = {"model": "Qwen2.5-1.5B", "ppl": {}, "recite": {},
           "dtype": "float16" if DEVICE.type == "cuda" else "float32",
           "device": str(DEVICE)}
    rng = random.Random(0)
    cs0 = [c for c in ch if c["group"] == GROUPS[0]][:2]
    p0 = [(c["text"][200:232], c["text"][232:296]) for c in cs0 if len(c["text"]) > 300]
    verify_recite(model, tok, p0)
    for g in GROUPS:
        t = time.time()
        wins = windows_for(ch, tok, lambda c, g=g: c["group"] == g)[:N_WIN]
        sh = []
        for w in wins:
            x = list(w); rng.shuffle(x); sh.append(x)
        p_o, n_o = causal_ppl(model, wins, tok)
        p_s, n_s = causal_ppl(model, sh, tok)
        out["ppl"][g] = {"原文": round(p_o, 2), "打乱": round(p_s, 2),
                         "原文打乱比": round(p_o / p_s, 3), "n_tokens": n_o}
        cs = [c for c in ch if c["group"] == g][:N_REC]
        pairs = [(c["text"][200:232], c["text"][232:296]) for c in cs if len(c["text"]) > 300]
        hit, frac = recite(model, tok, pairs)
        out["recite"][g] = {"完全命中率": hit, "平均最长公共前缀占比": frac, "n": len(pairs)}
        print(f"LLM {g}: PPL原文{p_o:.1f} 打乱{p_s:.1f} 比{p_o/p_s:.3f} | 背诵命中{hit} LCP{frac} ({time.time()-t:.0f}s)", flush=True)
        save_deep(out, "llm_audit_partial.json")
    save_deep(out, "llm_audit.json")
    print("LLM AUDIT DONE", flush=True)

if __name__ == "__main__":
    main()