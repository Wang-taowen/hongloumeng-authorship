# -*- coding: utf-8 -*-
"""三人合卷：两位组员成果的装载层。
所有数字一律从 team/ 下组员原始交付文件现读，不在本文件写死。
李若溪＝众声（猜说话人）＋泪痕（眼泪地图）＋银钱（银子账本）；
熊吉彬＝人情网络（正文叙事互动网络＋脂批二部关注网络，NCAG）。
"""
import os, re, csv, json, collections
from opencc import OpenCC

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEAM = os.path.join(ROOT, "team")
LI = os.path.join(TEAM, "李若溪_众声泪银")
XG = os.path.join(TEAM, "熊吉彬_人情网络")
SP = os.path.join(LI, "红楼梦_猜说话人")
TE = os.path.join(LI, "红楼梦_眼泪地图")
MO = os.path.join(LI, "红楼梦_银子账本")
XRES = os.path.join(XG, "results")

_t2s = OpenCC("t2s")


def s(x):
    """人名/标签转简体，与全站一致；原文引文照录底本繁体，不转。"""
    return _t2s.convert(str(x))


def jload(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def crows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def pct(x, nd=2):
    return f"{float(x) * 100:.{nd}f}%"


def num(x, nd=2):
    """组员数据里孤点人物的 NCAG/CI 为 null，如实留空而非填零。"""
    return None if x is None else round(float(x), nd)


# ---------------------------------------------------------------- 李若溪 · 众声
def speaker():
    m = os.path.join(SP, "模型实验_v1")
    d = os.path.join(SP, "数据准备")
    hold = jload(os.path.join(m, "完整留出集_结果.json"))
    person = crows(os.path.join(m, "完整留出集_人物成绩.csv"))
    pred = crows(os.path.join(m, "完整留出集_逐题预测.csv"))
    split = jload(os.path.join(m, "章回划分.json"))
    base = jload(os.path.join(m, "轻量基线验证结果.json"))
    diag = jload(os.path.join(m, "错题诊断_统计.json"))
    conf = crows(os.path.join(m, "错题诊断_混淆.csv"))
    extract = jload(os.path.join(d, "抽取统计.json"))
    rule = jload(os.path.join(d, "对白规则统计.json"))
    v2 = jload(os.path.join(d, "补标统计_v2.json"))
    v3 = jload(os.path.join(d, "上下文补标统计_v3.json"))

    # 各模型验证集成绩：逐个从原始 json 的对应字段取，不抄报告
    models = []

    def add(name, rec, src, note=""):
        if not rec or "macro_f1" not in rec:
            return
        models.append(dict(模型=name, macro_f1=round(float(rec["macro_f1"]), 4),
                           top1=float(rec.get("top1", 0)), top5=float(rec.get("top5", 0)),
                           来源=src, 备注=note))

    add("训练频次基线", base["majority"], "轻量基线验证结果.json", "多数类：一律猜宝玉")
    for k, lab in (("logreg", "TF-IDF＋逻辑回归"), ("linear_svm", "TF-IDF＋线性SVM")):
        r = base["reports"][k]["metrics"]
        add(lab, r, "轻量基线验证结果.json", f"C={r.get('C')}，{r.get('class_weight', '')}")
    for f, lab in (("优化结果_tfidf.json", "TF-IDF"), ("优化结果_bge.json", "BGE向量")):
        o = jload(os.path.join(m, f))
        for mk, mv in o["by_model"].items():
            tag = "逻辑回归" if mk.endswith("logreg") else "线性SVM"
            n_cfg = o.get("trial_count") or len(o.get("trials", []) or [])
            add(f"{lab}·{tag}·macro最优", mv.get("best_macro"), f,
                f"{mv['best_macro'].get('features', '')}，C={mv['best_macro'].get('C')}")
            add(f"{lab}·{tag}·top1最优", mv.get("best_top1"), f,
                f"α={mv['best_top1'].get('alpha')}，以Top-1选参")
    fr = jload(os.path.join(m, "BERT12冻结编码_结果.json"))
    for r in fr["results"]:
        if r.get("variant") == "原训练":
            add(f"BERT12冻结·{r['pooling']}池化", r, "BERT12冻结编码_结果.json",
                f"训练{r['train']}条，不微调主干")
    add("BERT12顶部两层微调", jload(os.path.join(m, "BERT12顶部两层/结果.json"))["best_top1"],
        "BERT12顶部两层/结果.json", "冻结10层、放开2层，4轮")
    add("RBT3微调", jload(os.path.join(m, "RBT3微调结果.json"))["best"],
        "RBT3微调结果.json", "3层小模型，4轮")
    lo = jload(os.path.join(m, "BERT12_LoRA/结果.json"))
    add("BERT12 LoRA", lo["best_macro"], "BERT12_LoRA/结果.json",
        f"r={lo['config'].get('r')}，可训参数{lo['config'].get('trainable_params', '')}")
    lg = jload(os.path.join(m, "语言特征_结果.json"))
    add("TF-IDF＋28维常用表达", lg["best_combined_top1"], "语言特征_结果.json",
        f"对基线 +{lg['gains']}/−{lg['losses']}")
    add("两路融合 TFIDF＋BGE",
        jload(os.path.join(m, "融合验证结果_仅TFIDF和BGE.json"))["best_macro"],
        "融合验证结果_仅TFIDF和BGE.json", "分数加权")
    fu = jload(os.path.join(m, "融合验证结果.json"))
    bm = fu["best_macro"]
    add("三路融合 ＋RBT3", bm, "融合验证结果.json",
        f"权重 {bm['wa']}/{bm['wb']}/{bm['wc']}，{fu['trial_count']}组扫描")
    ag = jload(os.path.join(m, "定向补标_结果.json"))
    add("定向补标94条后", ag["after"], "定向补标_结果.json",
        f"宝钗33/黛玉43/探春18，训练{ag['after']['train']}条")

    per = []
    for r in person:
        n = int(r["n"])
        per.append(dict(人物=s(r["speaker"]), n=n,
                        频次top1=int(r["频次_top1_hits"]), 频次top5=int(r["频次_top5_hits"]),
                        tfidf_top1=int(r["TFIDF_top1_hits"]), tfidf_top5=int(r["TFIDF_top5_hits"]),
                        表达top1=int(r["常用表达_top1_hits"]), 表达top5=int(r["常用表达_top5_hits"])))
    per.sort(key=lambda x: -x["n"])

    flow = collections.Counter()
    for r in conf:
        flow[(s(r["actual"]), s(r["predicted"]))] += int(r["count"])

    items = []
    for r in pred:
        items.append(dict(id=r["id"], ch=int(r["chapter"]), who=s(r["speaker_reviewed"]),
                          text=r["text"],
                          freq=[s(x.strip()) for x in r["频次_top5"].split("|")],
                          tfidf=[s(x.strip()) for x in r["TFIDF_top5"].split("|")],
                          expr=[s(x.strip()) for x in r["常用表达_top5"].split("|")]))
    return dict(hold=hold, person=per, pred=items, split=split, base=base, diag=diag,
                flow=flow, extract=extract, rule=rule, v2=v2, v3=v3, models=models,
                n_train=len(split["chapters"]["train"]), n_dev=len(split["chapters"]["dev"]),
                n_test=len(split["chapters"]["test"]), n_class=len(split["classes"]))


# ---------------------------------------------------------------- 李若溪 · 泪痕
def tears():
    st = jload(os.path.join(TE, "眼泪地图_统计.json"))
    ev = crows(os.path.join(TE, "眼泪事件表.csv"))
    cls = crows(os.path.join(TE, "眼泪地图_分类统计.csv"))
    html = open(os.path.join(TE, "眼泪地图.html"), encoding="utf-8").read()
    m = re.search(r'<script type="application/json" id="dataset">(.*?)</script>', html, re.S)
    data = json.loads(m.group(1))
    groups = data["nodeGroups"]

    events = [dict(id=r["事件ID"], scene=r["场景ID"], ch=int(r["章回"]), who=s(r["人物"]),
                   place=r["地点"], evid=r["地点证据"], node=r["示意节点"],
                   cause=s(r["原因类别"]), judge=r["情节与判断"], quote=r["短引文"],
                   src=r["候选ID"]) for r in ev]
    by_ch = collections.Counter(e["ch"] for e in events)
    by_who = collections.Counter(e["who"] for e in events)
    by_node = collections.Counter(e["node"] for e in events if e["node"])
    by_cause = collections.Counter(e["cause"] for e in events)
    by_place = collections.Counter(e["place"] for e in events)
    return dict(st=st, events=events, groups=groups, cls=cls,
                by_ch=by_ch, by_who=by_who, by_node=by_node,
                by_cause=by_cause, by_place=by_place,
                n_scenes=len(set(e["scene"] for e in events)),
                n_mapped=sum(1 for e in events if e["node"]),
                n_nodes=len([k for k in by_node if k]))


# ---------------------------------------------------------------- 李若溪 · 银钱
def ledger():
    st = jload(os.path.join(MO, "账本统计.json"))
    ex = jload(os.path.join(MO, "抽取统计.json"))
    purpose = crows(os.path.join(MO, "钱都花在哪里_用途统计.csv"))
    amount = crows(os.path.join(MO, "钱都花在哪里_支出金额.csv"))
    detail = crows(os.path.join(MO, "支出金额_原文核账明细.csv"))
    items = crows(os.path.join(MO, "账本事项表.csv"))
    inc = [r for r in detail if r["口径"] == "纳入"]
    inc.sort(key=lambda r: -float(r["银两"] or 0))
    return dict(st=st, ex=ex, purpose=purpose, amount=amount, detail=detail,
                items=items, inc=inc,
                silver=sum(float(r["银两"] or 0) for r in inc),
                cash=sum(int(r["铜钱枚"] or 0) for r in inc),
                n_inc=len(inc))


# ---------------------------------------------------------------- 熊吉彬 · 人情网络
def network():
    R = XRES
    W = os.path.join(R, "wide")
    A = os.path.join(W, "annotation")
    bundle = jload(os.path.join(W, "mgks_bundle.json"))
    rel = jload(os.path.join(W, "relation_model", "relation_summary.json"))
    comm = jload(os.path.join(W, "relation_model", "communities_relation.json"))
    rel_edges = crows(os.path.join(W, "relation_model", "edges_relation.csv"))
    e1 = jload(os.path.join(R, "e1", "e1_summary.json"))
    e2 = jload(os.path.join(R, "e2", "e2_summary.json"))
    e3 = jload(os.path.join(R, "e3", "e3_summary.json"))
    person = crows(os.path.join(R, "e2", "results_person.csv"))
    wide_ncag = crows(os.path.join(W, "ncag_wide.csv"))
    over = jload(os.path.join(R, "network_overview.json"))
    stage = jload(os.path.join(W, "stage_summary_wide.json"))
    nsum = jload(os.path.join(W, "ncag_summary_wide.json"))
    audit = jload(os.path.join(R, "audit_metrics.json"))
    waudit = jload(os.path.join(W, "audit_wide_metrics.json"))
    cont = jload(os.path.join(R, "continuation", "continuation_summary.json"))
    cchar = crows(os.path.join(R, "continuation", "character_compare.csv"))
    ceval = jload(os.path.join(A, "recipient_eval_v31.json"))
    caudit = jload(os.path.join(A, "recipient_v31_random_audit.json"))
    human = jload(os.path.join(A, "recipient_human_review.json"))
    llm = jload(os.path.join(A, "llm_annotation_summary.json"))
    merge = jload(os.path.join(A, "recipient_v31_merge_report.json"))
    layers = jload(os.path.join(W, "comment_layers", "comment_layers.json"))
    mgks = jload(os.path.join(W, "mgks_results.json"))
    supp = jload(os.path.join(R, "supplement_summary.json"))
    interp = jload(os.path.join(W, "interpretation_evidence.json"))
    gate31 = jload(os.path.join(W, "recipient_v3_v31_compare.json"))
    gate2 = jload(os.path.join(W, "recipient_v2_v31_compare.json"))

    # 社群名册：v3.1 共识标签 × 节点表
    labels = rel["community_labels"]["relation_strength"]
    nodes = comm["nodes"]
    roster = collections.defaultdict(list)
    for nd, lb in zip(nodes, labels):
        roster[int(lb)].append(s(nd["name"]))
    roster = dict(sorted(roster.items(), key=lambda kv: -len(kv[1])))

    # 网络交互载荷：坐标/边/证据全部取自组员 bundle，不重算
    chars = bundle["characters"]
    name2i = {i: s(c["name"]) for i, c in enumerate(chars)}
    lab_by_id = {nd["id"]: int(lb) for nd, lb in zip(nodes, labels)}
    payload_chars = []
    for i, c in enumerate(chars):
        payload_chars.append(dict(
            i=i, id=c["id"], name=s(c["name"]), tier=c["tier"],
            x=round(c["x"], 4), y=round(c["y"], 4),
            comm=lab_by_id.get(c["id"], c.get("community", 0)),
            n=int(c["n"] or 0), c=int(c["c"] or 0), ncag=num(c["ncag"]),
            ncag_corr=num(c.get("ncag_corr")),
            p_n=num(c["p_n"]), p_c=num(c["p_c"]),
            lo=num(c.get("boot_lo")), hi=num(c.get("boot_hi")),
            bet=num(c.get("betweenness"), 4),
            appear=c.get("appear", 0), chapters=c.get("chapters", 0)))
    payload_edges = [dict(s=e["s"], t=e["t"], w=e["w"], wd=e.get("wd", 0),
                          wc=e.get("wc", 0), wg=e.get("wg", 0), wh=e.get("wh", 0),
                          ch=e.get("ch", []),
                          ev=[dict(c=q["c"], t=s(q["t"]), q=q["q"]) for q in e.get("ev", [])])
                     for e in bundle["edges"]]
    payload_cedges = [dict(s=e["s"], t=e["t"], j=e.get("j", 0), sh=e.get("sh", 0),
                           ua=e.get("ua", 0), ub=e.get("ub", 0), span=e.get("span", []),
                           ev=[dict(c=q.get("c", 0), id=q.get("id", ""), q=q["q"])
                               for q in e.get("ev", [])])
                      for e in bundle["comment_edges"]]
    payload = dict(chars=payload_chars, edges=payload_edges, cedges=payload_cedges,
                   meta=bundle["meta"],
                   scenes=[dict(ch=sc["chapter"], type=s(sc["type"]),
                                mem=[name2i.get(i, str(i)) for i in sc["members"]],
                                text=sc["text"]) for sc in bundle["scenes"]])

    ncag_rows = [dict(人物=s(r["character"]), N=float(r["N_event_wdegree"]),
                      C=float(r["C_mentions_total"]), P_N=float(r["P_N"]), P_C=float(r["P_C"]),
                      NCAG=float(r["NCAG"]), corr=float(r["NCAG_corrected"]),
                      lo=float(r["boot_ncag_lo"]), hi=float(r["boot_ncag_hi"]),
                      bet=float(r["N_betweenness"])) for r in person]
    ncag_rows.sort(key=lambda x: -x["NCAG"])
    wide_rows = [dict(人物=s(r["character"]), tier=r["tier"], NCAG=float(r["NCAG"]),
                      corr=float(r["NCAG_corrected"]), lo=float(r["boot_ncag_lo"]),
                      hi=float(r["boot_ncag_hi"])) for r in wide_ncag]
    wide_rows.sort(key=lambda x: -x["NCAG"])

    cases = jload(os.path.join(R, "e2", "case_details.json"))
    ceval3 = jload(os.path.join(A, "recipient_eval_v3.json"))
    return dict(bundle=bundle, rel=rel, comm=comm, rel_edges=rel_edges, roster=roster,
                e1=e1, e2=e2, e3=e3, person=ncag_rows, wide=wide_rows, over=over,
                stage=stage, nsum=nsum, audit=audit, waudit=waudit, cont=cont,
                cchar=cchar, ceval=ceval, ceval3=ceval3, caudit=caudit, human=human,
                llm=llm, merge=merge, layers=layers, mgks=mgks, supp=supp, interp=interp,
                cases=cases, gate31=gate31, gate2=gate2, payload=payload, name2i=name2i)


def corpus_counts():
    """两卷各自语料的实测字数（汉字口径与含标点口径分别给出）。"""
    out = {}
    p = os.path.join(LI, "corpus", "正文", "正文_八十回.jsonl")
    rows = [json.loads(l) for l in open(p, encoding="utf-8")]
    txt = "".join("".join(r["paragraphs"]) for r in rows)
    out["li"] = dict(n_ch=len(rows), chars=len(txt),
                     han=len(re.findall(r"[\u4e00-\u9fff]", txt)),
                     n_chars_field=sum(int(r["n_chars"]) for r in rows),
                     n_para=sum(len(r["paragraphs"]) for r in rows),
                     source=rows[0].get("source", ""))
    p2 = os.path.join(XG, "data", "text_units.jsonl")
    units = [json.loads(l) for l in open(p2, encoding="utf-8")]
    t2 = "".join(u.get("text", "") for u in units)
    out["xg"] = dict(n_units=len(units), chars=len(t2),
                     han=len(re.findall(r"[\u4e00-\u9fff]", t2)),
                     keys=list(units[0].keys()))
    return out


def load_all():
    return dict(sp=speaker(), te=tears(), mo=ledger(), net=network(), corpus=corpus_counts())


if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    D = load_all()
    sp, te, mo, net = D["sp"], D["te"], D["mo"], D["net"]
    print("语料:", json.dumps(D["corpus"], ensure_ascii=False)[:400])
    print("说话人模型数:", len(sp["models"]), "留出:", sp["hold"]["scored"],
          "人物表:", len(sp["person"]), "逐题:", len(sp["pred"]))
    print("泪痕:", te["st"]["人物事件数"], te["n_scenes"], te["n_mapped"], te["n_nodes"])
    print("银钱:", mo["st"]["ledger_items"], mo["n_inc"], mo["silver"], mo["cash"])
    print("网络:", net["stage"]["n_events"], net["stage"]["narrative_edges_book"],
          "社群:", {k: len(v) for k, v in net["roster"].items()})
    print("载荷:", len(net["payload"]["chars"]), len(net["payload"]["edges"]),
          len(net["payload"]["cedges"]))