# -*- coding: utf-8 -*-
"""深度模型补充分析公共工具。
CPU/GPU 由 HLM_DEVICE 切换；transformers 4.57，用底层 torch+AutoModel，避开 Trainer API 差异。
三道闸门：① 无泄露（语言模型只用脂本前80训练）② 同作者对照（脂前40→脂后40）③ 记忆审计（原文vs打乱）。
"""
import os, sys, json, math, random
import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_chapters, han_only, RESULTS, GROUPS, save_json, load_json
from attrib import make_blocks

torch.set_num_threads(16)
torch.backends.cuda.matmul.allow_tf32 = True
torch.backends.cudnn.allow_tf32 = True
torch.backends.cudnn.benchmark = True
DEVICE = torch.device(os.environ.get("HLM_DEVICE", "cpu"))
if DEVICE.type == "cuda":
    torch.set_num_threads(8)
MODELS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
DEEP = os.path.join(RESULTS, "deep")
os.makedirs(DEEP, exist_ok=True)

def seed_all(s=0):
    random.seed(s); np.random.seed(s); torch.manual_seed(s)

def get_tok(name):
    from transformers import AutoTokenizer
    return AutoTokenizer.from_pretrained(os.path.join(MODELS, name), local_files_only=True)

def load_mlm(name):
    from transformers import AutoModelForMaskedLM
    m = AutoModelForMaskedLM.from_pretrained(os.path.join(MODELS, name), local_files_only=True)
    return m.to(DEVICE).eval()

def small_config(tok, hidden=256, layers=4, heads=8):
    from transformers import BertConfig
    return BertConfig(vocab_size=tok.vocab_size, hidden_size=hidden,
                      num_hidden_layers=layers, num_attention_heads=heads,
                      intermediate_size=hidden*4, max_position_embeddings=512,
                      type_vocab_size=2)

def small_mlm(tok, **kw):
    from transformers import BertForMaskedLM
    return BertForMaskedLM(small_config(tok, **kw)).to(DEVICE)

def han_windows(chapters, groups, tok, win=126, max_chars=None):
    """把指定组的汉字串切成 win 个内容token的窗口（+CLS/SEP=win+2）。"""
    wins = []
    for c in chapters:
        if c["group"] not in groups: continue
        han = han_only(c["text"])
        if max_chars: han = han[:max_chars]
        ids = tok.encode(han, add_special_tokens=False)
        for s in range(0, len(ids)-win+1, win):
            wins.append(ids[s:s+win])
    return wins

class MLMDataset(Dataset):
    def __init__(self, windows, tok, mask_prob=0.15):
        self.w = windows; self.mp = mask_prob
        self.cls = tok.cls_token_id; self.sep = tok.sep_token_id
        self.mask = tok.mask_token_id; self.V = tok.vocab_size
    def __len__(self): return len(self.w)
    def __getitem__(self, i):
        ids = self.w[i]
        input_ids = torch.tensor([self.cls]+ids+[self.sep], dtype=torch.long)
        labels = torch.full_like(input_ids, -100)
        n_mask = max(1, int(len(ids)*self.mp))
        pos = torch.randperm(len(ids))[:n_mask] + 1
        for p in pos:
            labels[p] = input_ids[p]
            r = torch.rand(1).item()
            if r < 0.8: input_ids[p] = self.mask
            elif r < 0.9: input_ids[p] = torch.randint(0, self.V, (1,)).item()
        return input_ids, labels

def train_mlm(model, windows, tok, steps=800, bs=8, lr=5e-5, log_every=100, tag=""):
    model.train()
    ds = MLMDataset(windows, tok)
    dl = DataLoader(ds, batch_size=bs, shuffle=True, drop_last=True)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    it = iter(dl); losses=[]; step=0
    while step < steps:
        try: x, y = next(it)
        except StopIteration:
            it = iter(dl); x, y = next(it)
        x, y = x.to(DEVICE), y.to(DEVICE)
        out = model(input_ids=x, labels=y)
        loss = out.loss
        opt.zero_grad(); loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step(); step += 1
        losses.append(loss.item())
        if step % log_every == 0:
            print(f"  [{tag}] step {step}/{steps} loss={np.mean(losses[-log_every:]):.3f}", flush=True)
    model.eval()
    return float(np.mean(losses[-100:]))

@torch.no_grad()
def masked_ppl(model, windows, tok, max_win=120, mask_each=True, bs=64, tag=""):
    """掩码伪困惑度 (Salazar et al. 2020)：逐个遮住内容token，算平均NLL→exp。
    为控CPU成本，最多取 max_win 个窗口，每窗最多48个被遮位置。"""
    model.eval()
    cls, sep, mask = tok.cls_token_id, tok.sep_token_id, tok.mask_token_id
    wins = windows[:max_win]
    nlls=[]; cnt=0
    for w in wins:
        L = len(w)
        positions = list(range(L)) if mask_each else random.sample(range(L), min(16, L))
        positions = positions[:48]
        for s in range(0, len(positions), bs):
            chunk = positions[s:s+bs]
            ids = torch.tensor([[cls]+w+[sep]]*len(chunk), dtype=torch.long)
            lab = torch.full_like(ids, -100)
            for r, p in enumerate(chunk):
                ids[r, p+1] = mask
                lab[r, p+1] = w[p]
            out = model(input_ids=ids.to(DEVICE), labels=lab.to(DEVICE))
            n_valid = (lab != -100).sum().item()
            nlls.append(out.loss.item()*n_valid); cnt += n_valid
        if cnt > 6000: break
    ppl = math.exp(sum(nlls)/max(1, cnt))
    return ppl, cnt

@torch.no_grad()
def ppl_per_window(model, windows, tok, bs=256):
    """全文逐词掩码伪困惑度：每个窗口的每个内容token都遮一次，不抽样、不设上限。
    返回 (ppl, 每窗口平均NLL数组, 总token数)。GPU 上可负担全量。"""
    model.eval()
    cls, sep, mask = tok.cls_token_id, tok.sep_token_id, tok.mask_token_id
    per_win=[]; total=0
    for w in windows:
        L = len(w)
        if L == 0: continue
        base = [cls]+w+[sep]
        nll_sum=0.0
        for s in range(0, L, bs):
            chunk = list(range(s, min(s+bs, L)))
            ids = torch.tensor([base]*len(chunk), dtype=torch.long)
            lab = torch.full_like(ids, -100)
            for r, p in enumerate(chunk):
                ids[r, p+1] = mask
                lab[r, p+1] = w[p]
            out = model(input_ids=ids.to(DEVICE), labels=lab.to(DEVICE))
            n_valid = (lab != -100).sum().item()
            nll_sum += out.loss.item()*n_valid
        per_win.append(nll_sum/L); total += L
    per_win = np.array(per_win)
    ppl = float(np.exp(per_win.mean())) if len(per_win) else float("nan")
    return ppl, per_win, total

def bootstrap_ci(per_win, n_boot=2000, seed=0, alpha=0.05):
    """对窗口级平均NLL做bootstrap，返回PPL的置信区间。"""
    rng = np.random.default_rng(seed)
    n = len(per_win)
    if n == 0: return (float("nan"), float("nan"))
    idx = rng.integers(0, n, size=(n_boot, n))
    means = per_win[idx].mean(1)
    lo, hi = np.quantile(means, [alpha/2, 1-alpha/2])
    return (float(np.exp(lo)), float(np.exp(hi)))

@torch.no_grad()
def embed_blocks(model, blocks, tok, chunk=480, bs=16):
    """冻结 backbone，2000字块按chunk切分全文取last_hidden内容token均值，再跨chunk平均→块向量。"""
    model.eval()
    vecs=[]
    for b in blocks:
        ids = tok.encode(b, add_special_tokens=False)
        chunks = [ids[s:s+chunk] for s in range(0, len(ids), chunk)] or [[]]
        cv=[]
        for s in range(0, len(chunks), bs):
            bc = chunks[s:s+bs]
            seqs = [[tok.cls_token_id]+c+[tok.sep_token_id] for c in bc]
            maxlen = max(len(x) for x in seqs)
            input_ids = torch.full((len(seqs), maxlen), tok.pad_token_id, dtype=torch.long)
            attn = torch.zeros_like(input_ids)
            for r, x in enumerate(seqs):
                input_ids[r, :len(x)] = torch.tensor(x); attn[r, :len(x)] = 1
            out = model(input_ids=input_ids.to(DEVICE), attention_mask=attn.to(DEVICE),
                        output_hidden_states=True)
            h = out.hidden_states[-1]
            m = attn.unsqueeze(-1).to(DEVICE).float()
            m[:, 0, :] = 0; m[range(len(seqs)), [len(x)-1 for x in seqs], :] = 0  # 去CLS/SEP
            v = (h*m).sum(1)/m.sum(1).clamp(min=1)
            cv.append(v.cpu().numpy())
        vecs.append(np.vstack(cv).mean(0))
    return np.vstack(vecs)

@torch.no_grad()
def embed_blocks_layers(model, blocks, tok, chunk=480, bs=16):
    """逐层块向量：返回 (n_layers, n_blocks, dim)，层0为嵌入层。全文切段不丢字。"""
    model.eval()
    vecs = []
    for b in blocks:
        ids = tok.encode(b, add_special_tokens=False)
        chunks = [ids[s:s+chunk] for s in range(0, len(ids), chunk)] or [[]]
        acc = None
        for s in range(0, len(chunks), bs):
            bc = chunks[s:s+bs]
            seqs = [[tok.cls_token_id]+c+[tok.sep_token_id] for c in bc]
            maxlen = max(len(x) for x in seqs)
            input_ids = torch.full((len(seqs), maxlen), tok.pad_token_id, dtype=torch.long)
            attn = torch.zeros_like(input_ids)
            for r, x in enumerate(seqs):
                input_ids[r, :len(x)] = torch.tensor(x); attn[r, :len(x)] = 1
            out = model(input_ids=input_ids.to(DEVICE), attention_mask=attn.to(DEVICE),
                        output_hidden_states=True)
            m = attn.unsqueeze(-1).to(DEVICE).float()
            m[:, 0, :] = 0; m[range(len(seqs)), [len(x)-1 for x in seqs], :] = 0
            denom = m.sum(1).clamp(min=1)
            per = torch.stack([(h*m).sum(1)/denom for h in out.hidden_states], 0)
            per = per.sum(1)                      # (n_layers, dim)：本批chunk求和
            acc = per if acc is None else acc + per
        vecs.append(acc / len(chunks))            # 跨chunk平均，与embed_blocks口径一致
    return torch.stack(vecs, 1).cpu().numpy()     # (n_layers, n_blocks, dim)

def linear_cka(X, Y):
    """线性CKA (Kornblith et al. 2019)，要求两组样本数相同（逐样本配对）。"""
    X = X - X.mean(0); Y = Y - Y.mean(0)
    hsic = np.linalg.norm(X.T @ Y, 'fro')**2
    nx = np.linalg.norm(X.T @ X, 'fro'); ny = np.linalg.norm(Y.T @ Y, 'fro')
    return float(hsic/(nx*ny)) if nx*ny > 0 else 0.0

def group_cka(X, Y):
    """协方差结构CKA：两组块数不等(210/95/81)且无自然配对，故比较特征协方差矩阵
    Cx=XᵀX/n, Cy=YᵀY/m 的线性CKA。对正交变换不变，不依赖任意配对，取值[0,1]。"""
    X = X - X.mean(0); Y = Y - Y.mean(0)
    Cx = X.T @ X / len(X); Cy = Y.T @ Y / len(Y)
    num = np.linalg.norm(Cx @ Cy, 'fro')**2
    den = np.linalg.norm(Cx @ Cx, 'fro') * np.linalg.norm(Cy @ Cy, 'fro')
    return float(num/den) if den > 0 else 0.0

def save_deep(obj, name):
    save_json(obj, os.path.join("deep", name))

def load_deep(name):
    return load_json(os.path.join("deep", name))