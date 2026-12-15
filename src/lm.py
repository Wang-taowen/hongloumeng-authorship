# -*- coding: utf-8 -*-
"""语言模型困惑度交叉评估：
  用 A 组训练字符 2/3-gram 语言模型（Witten-Bell 平滑），
  在 B 组每回上算 perplexity。3×3 交叉矩阵。
  思路背书: 作者归属中的 LM 困惑度方法 (Juola 2006 综述; Stamatatos 2009)。
  困惑度越低 = 该组语言模型越能"预测"目标文本 = 文体越接近。
"""
import os, sys, math, json
import numpy as np
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_chapters, han_only, RESULTS, save_json, GROUPS

class CharLM:
    def __init__(self, n=3):
        self.n = n
        self.ctx = defaultdict(Counter)
        self.uni = Counter()
        self.N = 0
    def train(self, text):
        n = self.n
        pad = "^" * (n-1)
        t = pad + text + "$"
        for i in range(n-1, len(t)):
            c = t[i-n+1:i]
            self.ctx[c][t[i]] += 1
            self.uni[t[i]] += 1
            self.N += 1
    def logprob(self, text):
        n = self.n
        pad = "^" * (n-1)
        t = pad + text + "$"
        V = len(self.uni)
        lp = 0.0
        for i in range(n-1, len(t)):
            c = t[i-n+1:i]
            w = t[i]
            cnt = self.ctx.get(c)
            if cnt:
                ctotal = sum(cnt.values())
                T = len(cnt)  # 该上下文后出现过的不同字符数
                # Witten-Bell: P = c/(N+T) + T/(N+T) * P_backoff
                pw = cnt.get(w, 0)
                p = pw / (ctotal + T)
                if p == 0:
                    p = T / (ctotal + T) * (self.uni.get(w, 0) + 1) / (self.N + V)
            else:
                p = (self.uni.get(w, 0) + 1) / (self.N + V)
            lp += math.log(max(p, 1e-12))
        return lp

def main():
    chapters = load_chapters()
    gtext = {g: "".join(han_only(c["text"]) for c in chapters if c["group"] == g)
             for g in GROUPS}
    out = {}
    for n in (2, 3):
        lms = {g: CharLM(n) for g in GROUPS}
        for g in GROUPS:
            lms[g].train(gtext[g])
        mat = {}
        for tg in GROUPS:
            for c in [c for c in chapters if c["group"] == tg]:
                t = han_only(c["text"])
                for sg in GROUPS:
                    lp = lms[sg].logprob(t)
                    ppl = math.exp(-lp / (len(t)+1))
                    mat.setdefault(f"{sg}→{tg}", []).append(ppl)
        out[f"char{n}gram"] = {k: dict(mean=float(np.mean(v)), sd=float(np.std(v)),
                                       per_chapter=v) for k, v in mat.items()}
    save_json(out, "perplexity.json")
    for n in (2, 3):
        print(f"\n字符{n}-gram 困惑度（训练→测试，组均值）:")
        print(f"{'训练\\测试':<10}" + "".join(f"{g:>12}" for g in GROUPS))
        for sg in GROUPS:
            row = [out[f"char{n}gram"][f"{sg}→{tg}"]["mean"] for tg in GROUPS]
            print(f"{sg:<10}" + "".join(f"{v:>12.2f}" for v in row))

if __name__ == "__main__":
    main()