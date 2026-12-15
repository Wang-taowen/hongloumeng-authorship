# -*- coding: utf-8 -*-
"""语料清洗：
  脂本前80回  <- 维基文库 wikitext（庚辰本底本，64/67 补配）
  程高后40回  <- 维基文库 wikitext（程甲本底本）
  癸酉后28回  <- PDF 提取文本，剔除前言/目录/批语/脚注/页码/整理者按语/附录
输出 corpus/chapters.json：每回 {id, group, chapter, title, text, paragraphs,
  dialogues, n_chars, bupei(是否补配), missing_chars(癸酉缺字数)}
"""
import os, re, json, sys, io
from common import CORPUS_RAW, CORPUS, normalize, han_only, dialogues

# ---------- wikitext 清洗 ----------
def clean_wikitext(raw):
    t = raw
    # 注释与参考文献
    t = re.sub(r"<ref[^>]*>.*?</ref>", "", t, flags=re.S)
    t = re.sub(r"<ref[^>]*/>", "", t)
    t = re.sub(r"==\s*註釋\s*==.*", "", t, flags=re.S)
    t = re.sub(r"==\s*注释\s*==.*", "", t, flags=re.S)
    t = t.replace("<references/>", "").replace("<references />", "")
    # 导航行
    t = re.sub(r"\[\[\.\./[^\]]*\]\]", "", t)
    # 模板：保留内容型
    def tpl(m):
        inner = m.group(1)
        if inner.startswith("样式:") or inner.startswith("清朝作品") or inner.startswith("PD") \
           or inner.startswith("header") or inner.startswith("Textquality"):
            return ""
        if "|" in inner:
            name, _, rest = inner.partition("|")
            if name.strip() in ("center", "~~", "c", "center block"):
                return rest
            return ""
        return ""
    t = re.sub(r"\{\{(.*?)\}\}", tpl, t, flags=re.S)
    # 语言转换标记 -{...}-
    def conv(m):
        inner = m.group(1)
        if ":" in inner and ";" in inner:
            for part in inner.split(";"):
                part = part.strip()
                if part.startswith("zh-hans:"):
                    return part[len("zh-hans:"):]
                if part.startswith("zh-cn:"):
                    return part[len("zh-cn:"):]
            return inner.split(";")[0].split(":")[-1]
        return inner
    t = re.sub(r"-\{(.*?)\}-", conv, t, flags=re.S)
    # 链接
    t = re.sub(r"\[\[[^\]|]*\|([^\]]*)\]\]", r"\1", t)
    t = re.sub(r"\[\[([^\]]*)\]\]", r"\1", t)
    # 粗斜体
    t = t.replace("'''", "").replace("''", "")
    # 分隔线
    t = re.sub(r"^-{4,}\s*$", "", t, flags=re.M)
    # 剩余 HTML 标签
    t = re.sub(r"<[^>]+>", "", t)
    return t

def extract_title(raw):
    m = re.search(r"第[一二三四五六七八九十百零\d]+回[　\s]*[^\n'{}|]*", raw)
    if m:
        s = m.group().strip()
        s = re.sub(r"[\[\]{}'|]", "", s).strip()
        return s
    return ""

def load_wikitext_group(folder, ids, group, bupei_ids=()):
    out = []
    for cid in ids:
        path = os.path.join(folder, f"chapter_{cid:03d}.wikitext")
        raw = open(path, encoding="utf-8").read()
        title = extract_title(raw)
        t = clean_wikitext(raw)
        t = normalize(t)
        # 去掉标题行本身（正文统计不含回目）
        lines = [l for l in t.split("\n")]
        body_lines = []
        for l in lines:
            ls = l.strip().replace("　", "")
            if re.match(r"^第[一二三四五六七八九十百零]+回", ls) and len(ls) < 60:
                continue
            if ls in ("回目录", "上一回", "下一回", "回目錄") or \
               re.fullmatch(r"(回目录|上一回|下一回)[　\s]*(回目录|上一回|下一回)*", ls):
                continue
            body_lines.append(l)
        t = "\n".join(body_lines)
        t = re.sub(r"\n{3,}", "\n\n", t).strip()
        paragraphs = [p.strip() for p in t.split("\n") if han_only(p)]
        text = "\n".join(paragraphs)
        out.append(dict(id=f"{group[:2]}{cid:03d}", group=group, chapter=cid,
                        title=title, text=text, n_chars=len(han_only(text)),
                        bupei=cid in bupei_ids, missing_chars=0))
    return out

# ---------- 癸酉本清洗 ----------
CN_NUM = "一二三四五六七八九十百零"
def clean_guiyou(raw):
    start = raw.index("第八十一回", 1000)          # 跳过目录
    end = raw.rindex("癸酉本石头记前八十回批语摘录")  # 附录起点
    body = raw[start:end]
    # 1) 去掉所有【…】批语块（跨行）
    body = re.sub(r"【[^】]*】", "", body, flags=re.S)
    # 2) 去掉脚注块：从 "数字+第X回…" 行到独立页码行（含）或下一回目行（不含）
    lines = body.split("\n")
    kept, i, n_fn = [], 0, 0
    while i < len(lines):
        l = lines[i]
        if re.match(rf"^\d+第[{CN_NUM}]+回", l):
            n_fn += 1
            i += 1
            while i < len(lines):
                if re.fullmatch(r"\d{1,3}", lines[i].strip()):
                    i += 1
                    break
                if re.match(rf"^第[{CN_NUM}]+回", lines[i]):
                    break
                i += 1
            continue
        kept.append(l)
        i += 1
    body = "\n".join(kept)
    # 3) 独立页码行
    body = re.sub(r"^\s*\d{1,3}\s*$", "", body, flags=re.M)
    # 4) 整理者按语与缺字符（缺字数按回统计）
    body = re.sub(r"[（(]按：[^）)]*[）)]", "", body)
    # 5) 残余 ASCII 数字（脚注上标、并入回目的页码）
    body = re.sub(r"\d+", "", body)
    body = normalize(body)
    # 6) 按回目切分
    heads = list(re.finditer(rf"^第[{CN_NUM}]+回[^\n]*$", body, flags=re.M))
    chapters = []
    for k, m in enumerate(heads):
        seg = body[m.end(): heads[k+1].start() if k+1 < len(heads) else len(body)]
        title = m.group().strip()
        nmiss = seg.count("□")
        seg = seg.replace("□", "")
        paragraphs = [p.strip() for p in seg.split("\n") if han_only(p)]
        text = "\n".join(paragraphs)
        chapters.append((title, text, nmiss))
    return chapters, n_fn

def main():
    chapters = []
    g1 = load_wikitext_group(os.path.join(CORPUS_RAW, "前80回"), range(1, 81),
                             "脂本前80", bupei_ids=(64, 67))
    g2 = load_wikitext_group(os.path.join(CORPUS_RAW, "程高本后四十回", "程高本后四十回", "逐回"),
                             range(81, 121), "程高后40")
    raw = open(os.path.join(CORPUS, "guiyou_raw.txt"), encoding="utf-8").read()
    gy, n_fn = clean_guiyou(raw)
    assert len(gy) == 28, f"癸酉回目数 {len(gy)} != 28"
    g3 = []
    for k, (title, text, nmiss) in enumerate(gy):
        cid = 81 + k
        g3.append(dict(id=f"癸酉{cid:03d}", group="癸酉后28", chapter=cid,
                       title=title, text=text, n_chars=len(han_only(text)),
                       bupei=False, missing_chars=nmiss))
    chapters = g1 + g2 + g3
    for c in chapters:
        c["dialogues"] = dialogues(c["text"])
    with open(os.path.join(CORPUS, "chapters.json"), "w", encoding="utf-8") as f:
        json.dump(chapters, f, ensure_ascii=False, indent=1)
    # 摘要
    for g in ("脂本前80", "程高后40", "癸酉后28"):
        cs = [c for c in chapters if c["group"] == g]
        tot = sum(c["n_chars"] for c in cs)
        dlg = sum(len(han_only("".join(c["dialogues"]))) for c in cs)
        print(f"{g}: {len(cs)}回 汉字{tot} 对话占比{dlg/tot:.1%} "
              f"回均{tot//len(cs)}字 最短{min(c['n_chars'] for c in cs)} 最长{max(c['n_chars'] for c in cs)}")
    print("癸酉脚注块剔除:", n_fn, " 缺字□:", sum(c['missing_chars'] for c in g3))
    print("癸酉各回:", [(c['chapter'], c['n_chars']) for c in g3])
    print("癸酉81回开头:", g3[0]['text'][:120])
    print("癸酉108回结尾:", g3[-1]['text'][-120:])
    print("脂本1回开头:", g1[0]['text'][:100])
    print("程高81回开头:", g2[0]['text'][:100])

if __name__ == "__main__":
    main()