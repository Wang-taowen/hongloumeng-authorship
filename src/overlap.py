# -*- coding: utf-8 -*-
"""文本重合检测：
  1) 字符 8-gram shingling 的 Jaccard / 包含率（组间）
  2) 后缀自动机求最长公共子串（癸酉↔脂本、程高↔脂本、癸酉↔程高），
     定位到回，给出例证——检验"化用原句/抄袭"程度。
"""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_chapters, han_only, RESULTS, save_json, GROUPS

def shingles(text, k=8):
    return set(text[i:i+k] for i in range(len(text)-k+1))

class SAM:
    """后缀自动机：O(n) 建，O(m) 查询最长公共子串。"""
    def __init__(self):
        self.next = [{}]
        self.link = [-1]
        self.len = [0]
        self.last = 0
    def extend(self, c):
        cur = len(self.len)
        self.len.append(self.len[self.last] + 1)
        self.next.append({})
        self.link.append(0)
        p = self.last
        while p != -1 and c not in self.next[p]:
            self.next[p][c] = cur
            p = self.link[p]
        if p == -1:
            self.link[cur] = 0
        else:
            q = self.next[p][c]
            if self.len[p] + 1 == self.len[q]:
                self.link[cur] = q
            else:
                clone = len(self.len)
                self.len.append(self.len[p] + 1)
                self.next.append(dict(self.next[q]))
                self.link.append(self.link[q])
                while p != -1 and self.next[p].get(c) == q:
                    self.next[p][c] = clone
                    p = self.link[p]
                self.link[q] = self.link[cur] = clone
        self.last = cur
    def build(self, s):
        for c in s:
            self.extend(c)
    def longest_matches(self, t, minlen=12):
        """返回 t 中所有极大匹配段 (start, length)（长度≥minlen）。"""
        v, l = 0, 0
        out = []
        i = 0
        best_end, best_len = 0, 0
        while i < len(t):
            c = t[i]
            while v and c not in self.next[v]:
                v = self.link[v]
                l = self.len[v]
            if c in self.next[v]:
                v = self.next[v][c]
                l += 1
            else:
                v, l = 0, 0
            if l >= minlen:
                # 记录以 i 结尾的匹配；只保留极大段
                if best_len and i - best_end == 1 and l == best_len + 1:
                    best_end, best_len = i, l
                else:
                    if best_len >= minlen:
                        out.append((best_end - best_len + 1, best_len))
                    best_end, best_len = i, l
            i += 1
        if best_len >= minlen:
            out.append((best_end - best_len + 1, best_len))
        return out

def main():
    chapters = load_chapters()
    gtext = {g: "".join(han_only(c["text"]) for c in chapters if c["group"] == g)
             for g in GROUPS}
    gchap = {g: [(c["chapter"], han_only(c["text"])) for c in chapters if c["group"] == g]
             for g in GROUPS}
    # 每回在组内的字符偏移
    offsets = {}
    for g in GROUPS:
        off, pos = {}, 0
        for ch, t in gchap[g]:
            off[ch] = (pos, pos + len(t)); pos += len(t)
        offsets[g] = off
    def locate(g, pos):
        for ch, (a, b) in offsets[g].items():
            if a <= pos < b: return ch
        return None

    sh = {g: shingles(gtext[g]) for g in GROUPS}
    pairs = [("癸酉后28","脂本前80"), ("程高后40","脂本前80"), ("癸酉后28","程高后40")]
    jac = {}
    for a, b in pairs:
        inter = len(sh[a] & sh[b])
        jac[f"{a}|{b}"] = dict(
            jaccard=inter / len(sh[a] | sh[b]),
            containment_a=inter / len(sh[a]),
            containment_b=inter / len(sh[b]),
            n_shared=inter, n_a=len(sh[a]), n_b=len(sh[b]))
    # 组内对照：脂本前40 vs 后40
    z80 = gtext["脂本前80"]
    h1 = shingles("".join(t for ch, t in gchap["脂本前80"] if ch <= 40))
    h2 = shingles("".join(t for ch, t in gchap["脂本前80"] if ch > 40))
    jac["脂前40|脂后40(同书对照)"] = dict(
        jaccard=len(h1 & h2)/len(h1 | h2),
        containment_a=len(h1 & h2)/len(h1), containment_b=len(h1 & h2)/len(h2),
        n_shared=len(h1 & h2), n_a=len(h1), n_b=len(h2))
    save_json(jac, "shingling.json")

    # 最长公共子串
    lcs_out = {}
    for a, b in [("癸酉后28","脂本前80"), ("程高后40","脂本前80"), ("癸酉后28","程高后40")]:
        sam = SAM(); sam.build(gtext[b])
        matches = sam.longest_matches(gtext[a], minlen=12)
        # 覆盖率用区间并集，避免重叠段重复计数
        ivs = sorted((p, p+l) for p, l in matches)
        merged = []
        for s, e in ivs:
            if merged and s <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], e)
            else:
                merged.append([s, e])
        covered = sum(e-s for s, e in merged)
        matches.sort(key=lambda x: -x[1])
        seen, top = set(), []
        for pos, ln in matches:
            txt = gtext[a][pos:pos+ln]
            if txt in seen: continue
            seen.add(txt)
            top.append(dict(len=ln, a_chapter=locate(a, pos),
                            b_chapter=locate(b, gtext[b].find(txt)),
                            text=txt))
            if len(top) >= 40: break
        lcs_out[f"{a}|{b}"] = dict(
            n_matches_ge12=len(matches),
            total_matched_chars=covered,
            matched_pct=covered/len(gtext[a]),
            top=top)
    save_json(lcs_out, "lcs.json")
    print("shingling:")
    for k, v in jac.items():
        print(f"  {k}: J={v['jaccard']:.4f} 含A={v['containment_a']:.4f} 含B={v['containment_b']:.4f}")
    for k, v in lcs_out.items():
        print(f"\n{k}: ≥12字公共段 {v['n_matches_ge12']} 个, 占A文本 {v['matched_pct']:.2%}")
        for m in v["top"][:8]:
            print(f"  [{m['len']}字] 癸/程{m['a_chapter']}回↔{m['b_chapter']}回: {m['text'][:50]}")

def sam_pos(sam, needle, hay):
    return hay.find(needle)

if __name__ == "__main__":
    main()