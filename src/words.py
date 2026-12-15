# -*- coding: utf-8 -*-
"""差异词挖掘：
  log-odds ratio with informative Dirichlet prior (Monroe, Colaresi & Quinn 2008)
  三组两两对比，词级+字级；探针词表汇总；人物词频；伏笔回收。
"""
import os, sys, io, json, math
import numpy as np
import pandas as pd
from collections import Counter
from common import load_chapters, han_only, RESULTS, save_json, load_json, GROUPS
from features import ZHI_WORDS, CHENG_WORDS, MODERN_WORDS, FUBI_WORDS, PERSONS

def log_odds(counts_a, counts_b, prior, alpha0=500.0):
    """Monroe et al. 2008: 以合并语料为先验的 informative Dirichlet log-odds z。"""
    Na, Nb = sum(counts_a.values()), sum(counts_b.values())
    N0 = sum(prior.values())
    vocab = set(counts_a) | set(counts_b) | set(prior)
    rows = []
    for w in vocab:
        ai = alpha0 * prior.get(w, 0) / N0
        if ai <= 0: continue
        ya, yb = counts_a.get(w, 0) + ai, counts_b.get(w, 0) + ai
        oa = math.log(ya / (Na + alpha0 - ya))
        ob = math.log(yb / (Nb + alpha0 - yb))
        var = 1/ya + 1/yb
        z = (oa - ob) / math.sqrt(var)
        rows.append((w, z, counts_a.get(w, 0), counts_b.get(w, 0)))
    return rows

def main():
    chapters = load_chapters()
    wf = load_json("word_freq.json")
    group_words = {g: Counter() for g in GROUPS}
    group_chars = {g: Counter() for g in GROUPS}
    group_n = {g: 0 for g in GROUPS}
    for c in chapters:
        group_words[c["group"]].update(wf[c["id"]])
        group_chars[c["group"]].update(han_only(c["text"]))
        group_n[c["group"]] += c["n_chars"]
    pooled_w = sum(group_words.values(), Counter())
    pooled_c = sum(group_chars.values(), Counter())
    pairs = [("癸酉后28","脂本前80"), ("程高后40","脂本前80"), ("癸酉后28","程高后40")]
    lo_out = {}
    for a, b in pairs:
        rw = log_odds(group_words[a], group_words[b], pooled_w)
        rw.sort(key=lambda x: -x[1])
        rc = log_odds(group_chars[a], group_chars[b], pooled_c)
        rc.sort(key=lambda x: -x[1])
        lo_out[f"{a}|{b}"] = dict(
            words_top_a=[dict(word=w, z=round(z,2), n_a=na, n_b=nb) for w,z,na,nb in rw[:80]],
            words_top_b=[dict(word=w, z=round(z,2), n_a=na, n_b=nb) for w,z,na,nb in rw[-80:][::-1]],
            chars_top_a=[dict(char=w, z=round(z,2), n_a=na, n_b=nb) for w,z,na,nb in rc[:50]],
            chars_top_b=[dict(char=w, z=round(z,2), n_a=na, n_b=nb) for w,z,na,nb in rc[-50:][::-1]])
        # 全表存CSV
        pd.DataFrame(rw, columns=["word","z","n_a","n_b"]).to_csv(
            os.path.join(RESULTS, f"logodds_{a[:2]}_{b[:2]}.csv"), index=False, encoding="utf-8-sig")
    save_json(lo_out, "logodds.json")

    # ---- 探针词表：三组每千字频率 ----
    probes = pd.read_csv(os.path.join(RESULTS, "probes.csv"))
    probe_cols = [c for c in probes.columns if c not in ("id","group","chapter")]
    rows = []
    for col in probe_cols:
        r = {"probe": col}
        for g in GROUPS:
            sub = probes[probes.group == g]
            r[g] = sub[col].sum() / group_n[g] * 1000
            r[g+"_total"] = int(sub[col].sum())
        rows.append(r)
    pt = pd.DataFrame(rows)
    pt.to_csv(os.path.join(RESULTS, "probe_rates.csv"), index=False, encoding="utf-8-sig")

    # ---- 现代词甄别：癸酉频率 > 3×另两组 且 癸酉总次数≥10 ----
    modern_flag = []
    for w in MODERN_WORDS:
        col = f"modern_{w}"
        r = pt[pt.probe == col].iloc[0]
        gz, gc, gg = r["癸酉后28"], r["脂本前80"], r["程高后40"]
        if r["癸酉后28_total"] >= 10 and gz > 3*max(gc, gg, 0.01):
            modern_flag.append(dict(word=w, 癸酉=gz, 脂本=gc, 程高=gg,
                                    癸酉次数=int(r["癸酉后28_total"])))
    modern_flag.sort(key=lambda x: -x["癸酉"])
    save_json(modern_flag, "modern_flags.json")

    # ---- 数据驱动"癸酉独有高频词"：全词表扫描，癸酉≥15次且频率≥3×另两组 ----
    dd = []
    for w, na in group_words["癸酉后28"].items():
        if na < 15 or len(w) < 1: continue
        ra = na / group_n["癸酉后28"] * 1000
        rb = group_words["脂本前80"].get(w, 0) / group_n["脂本前80"] * 1000
        rc = group_words["程高后40"].get(w, 0) / group_n["程高后40"] * 1000
        if ra >= 3 * max(rb, rc, 0.005):
            dd.append(dict(word=w, 癸酉=round(ra, 3), 脂本=round(rb, 3), 程高=round(rc, 3),
                           癸酉次数=na, 脂本次数=group_words["脂本前80"].get(w, 0),
                           程高次数=group_words["程高后40"].get(w, 0)))
    dd.sort(key=lambda x: -x["癸酉次数"])
    save_json(dd, "datadriven_flags.json")
    print("数据驱动癸酉独有高频词:", len(dd))
    for m in dd[:40]:
        print(f"  {m['word']}: 癸{m['癸酉次数']}次({m['癸酉']}‰) 脂{m['脂本次数']} 程{m['程高次数']}")

    # ---- 关键探针对比表 ----
    key_probes = ["zhi_才刚","cheng_刚才","zhi_越发","cheng_更加","fw_咱们","fw_我们",
                  "cheng_奴才","zhi_放屁","zhi_扯臊","zhi_小蹄子","zhi_劳什子","zhi_越性",
                  "zhi_可巧","zhi_偏生","zhi_促狭","zhi_横竖","cheng_难道","cheng_索性",
                  "cheng_干脆","cheng_未免","cheng_不觉","cheng_登时","cheng_即刻",
                  "fubi_神庙","fubi_情榜","fubi_卫若兰","fubi_射圃","fubi_茜雪","fubi_紫檀堡",
                  "fubi_白首双星","fubi_悬崖撒手","fubi_扫雪","fubi_哭向金陵","fubi_瓜洲",
                  "fubi_十独吟","fubi_证前缘","fubi_情不情","fubi_供奉","fubi_有始有终"]
    kt = pt[pt.probe.isin(key_probes)].copy()
    kt.to_csv(os.path.join(RESULTS, "key_probes.csv"), index=False, encoding="utf-8-sig")
    print("现代词 flagged:", len(modern_flag))
    for m in modern_flag[:25]:
        print(f"  {m['word']}: 癸酉{m['癸酉']:.2f}‰({m['癸酉次数']}次) 脂本{m['脂本']:.2f}‰ 程高{m['程高']:.2f}‰")
    print("\n关键探针（每千字）:")
    print(kt[["probe","脂本前80","程高后40","癸酉后28"]].round(3).to_string(index=False))
    print("\n癸酉vs脂本 top30词:")
    for r in lo_out["癸酉后28|脂本前80"]["words_top_a"][:30]:
        print(f"  {r['word']} z={r['z']} 癸{r['n_a']} 脂{r['n_b']}")
    print("\n程高vs脂本 top30词:")
    for r in lo_out["程高后40|脂本前80"]["words_top_a"][:30]:
        print(f"  {r['word']} z={r['z']} 程{r['n_a']} 脂{r['n_b']}")

if __name__ == "__main__":
    main()