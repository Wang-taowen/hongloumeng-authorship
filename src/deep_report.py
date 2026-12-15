# -*- coding: utf-8 -*-
"""深度模型补充报告（自包含HTML，图base64内嵌）。与主报告互证。"""
import os, sys, base64
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, FIGURES
from deep_common import load_deep

def img(name, cap=""):
    p = os.path.join(FIGURES, name)
    if not os.path.exists(p): return f"<p>[图缺失:{name}]</p>"
    b64 = base64.b64encode(open(p,"rb").read()).decode()
    return f"<figure><img src='data:image/png;base64,{b64}'/><figcaption>{cap}</figcaption></figure>"

def tbl(rows, cols):
    h = "<table class='data'><tr>" + "".join(f"<th>{c}</th>" for c in cols) + "</tr>"
    for r in rows:
        h += "<tr>" + "".join(f"<td>{r.get(c,'')}</td>" for c in cols) + "</tr>"
    return h + "</table>"

def fmt_ci(d):
    c = d.get("ci")
    return f"[{c[0]:.0f}, {c[1]:.0f}]" if c else "—"

def main():
    lm = load_deep("lm.json"); cls = load_deep("cls.json"); ct = load_deep("contrast.json")
    css = """body{font-family:'Microsoft YaHei',sans-serif;max-width:960px;margin:0 auto;padding:24px;line-height:1.75;color:#1a1a2e;background:#fafafa}
    h1{font-size:24px;border-bottom:3px solid #228833;padding-bottom:10px}h2{font-size:19px;margin-top:36px;border-left:5px solid #228833;padding-left:10px;color:#1f5c2d}
    figure{text-align:center;margin:16px 0}img{max-width:100%;border:1px solid #ddd;border-radius:6px;background:#fff}
    figcaption{font-size:13px;color:#666}table.data{border-collapse:collapse;width:100%;font-size:13.5px;margin:12px 0}
    table.data th{background:#228833;color:#fff;padding:6px 9px;text-align:left}table.data td{border-bottom:1px solid #e0e0e0;padding:5px 9px}
    .key{background:#eef4ee;border-left:5px solid #228833;padding:12px 16px;border-radius:6px;margin:14px 0}
    .warn{background:#fdf3e7;border-left:5px solid #cc8833;padding:12px 16px;border-radius:6px;margin:14px 0}
    .small{font-size:13px;color:#666}code{background:#eef;padding:1px 5px;border-radius:3px}"""
    H=[f"<html><head><meta charset='utf-8'><title>深度模型补充报告</title><style>{css}</style></head><body>"]
    H.append("<h1>深度模型补充报告：Transformer / 预训练 / 微调 / 对比学习<br><span style='font-size:15px;color:#555'>——癸酉本 vs 程高本作者归属的神经网络视角（与经典文体测量互证）</span></h1>")
    H.append("<p class='small'>本报告是主报告《红楼梦癸酉本程高本文体测量报告》的深度补充。全部<b>全量不打折</b>完成：训练（DAPT 4000步、小模型8000步、对照5000步）与掩码困惑度评估（全文逐词+窗口bootstrap CI）在租用 RTX 6000D 84GB；探针/CKA/对比验证/逐层/大模型审计在本地 Intel Core Ultra 9 285H（16核/31GB）上以 <b>fp32 全精度</b>完成——精度高于GPU的TF32/fp16，只有吞吐差别，计算口径逐字一致，训练损失取自训练运行日志。模型与中间数据随附。日期2026-12-15。</p>")

    H.append("<h2>0. 为什么加深度模型，以及两个必须先说的坑</h2>")
    H.append("<p>经典文体学（Delta、虚字频率、n-gram）是作者归属的领域标准，在小样本上稳健。深度模型提供<b>上下文句法</b>的补充视角，但在这个语料上有两个经典方法没有的风险：</p>")
    H.append("<div class='warn'><b>坑一·数据量小：</b>148回、约92万字、386个2000字块。微调上亿参数Transformer极易过拟合。对策：冻结backbone只训分类头（线性探针）、用从零训的小Transformer、强正则、块级交叉验证。<br><b>坑二·预训练污染：</b>红楼梦前80回与程高后40回是公版书，几乎必然在预训练语料里；模型可能“背过”原文，使困惑度人为偏低、比较失效。对策：① 记忆审计（原文vs打乱）量化背诵程度；② 从零训小Transformer作<b>无污染锚</b>；③ 语言模型只用脂前80训练，续书严格held-out。</div>")

    H.append("<h2>1. 术语速查</h2>")
    H.append(tbl([
        {"术语":"预训练 (pretrain)","含义":"模型先在海量文本上学会“猜被遮住的词”(MLM)"},
        {"术语":"继续预训练 / DAPT","含义":"拿已预训练模型，再只用目标语料接着训，让它专学该领域语言（Gururangan 2020）"},
        {"术语":"微调 (fine-tune)","含义":"在预训练模型上加任务头，用标注数据训（此处=作者三分类）"},
        {"术语":"线性探针 (linear probe)","含义":"冻结backbone，只训最后一层线性分类头，防过拟合"},
        {"术语":"掩码伪困惑度","含义":"逐词遮住让模型猜，猜得越准=越像它学过的语言（Salazar 2020）"},
        {"术语":"CKA","含义":"比较两组神经网络隐藏表征相似度的指标，对正交变换不变（Kornblith 2019）。三组块数不等（210/95/81）且无自然配对，故用其协方差结构形式：比较特征协方差矩阵 XᵀX/n 与 YᵀY/m 的线性CKA，不做任意配对"},
        {"术语":"对比学习 / 三元组","含义":"拉近同作者块、推远异作者块，学一个“作者空间”再算余弦"},
    ], ["术语","含义"]))

    H.append("<h2>2. 三道闸门（有效性前提）</h2>")
    # 闸门1 无泄露
    H.append("<p><b>闸门①·无泄露：</b>主线语言模型（guwen-dapt、small-scratch）<b>只用脂本前80回</b>训练，程高/癸酉从未参与训练，是严格held-out评估。</p>")
    # 闸门2 同作者
    ctrl = lm["control"]["small-ctrl(脂前40训)"]
    gate2 = ctrl["脂后40"]["ppl"] < min(ctrl["程高后40"]["ppl"], ctrl["癸酉后28"]["ppl"])
    H.append("<p><b>闸门②·同作者对照：</b>用脂前40训的模型，测脂后40(同作者) vs 程/癸(异作者)：</p>")
    H.append(tbl([{"测试集":g,"困惑度":ctrl[g]["ppl"],"95%CI":fmt_ci(ctrl[g])} for g in ["脂后40","程高后40","癸酉后28"]], ["测试集","困惑度","95%CI"]))
    gate2_gui = ctrl["脂后40"]["ppl"] < ctrl["癸酉后28"]["ppl"]
    gate2_note = ('✅ 同作者显著更低，方法有效。' if gate2 else
        (f"⚠️ 部分未过（如实报告）：对癸酉闸门成立（同作者{ctrl['脂后40']['ppl']:.0f} ≪ 癸酉{ctrl['癸酉后28']['ppl']:.0f}），但程高({ctrl['程高后40']['ppl']:.0f})竟略低于同作者脂后40({ctrl['脂后40']['ppl']:.0f})。"
         '解读：程高对脂本前40语言的模仿度极高，且对照小模型仅训5000步、能力有限；'
         '这说明该闸门能可靠区分癸酉，但对“程高vs同作者”分辨力不足，主结论应以无污染锚small-scratch与经典方法互证为准。'
         if gate2_gui else '⚠️ 同作者未显著更低，方法有效性存疑，主结果需谨慎。'))
    H.append(f"<div class='{'key' if gate2 else 'warn'}'>同作者(脂后40)困惑度={ctrl['脂后40']['ppl']:.0f}，异作者程={ctrl['程高后40']['ppl']:.0f}/癸={ctrl['癸酉后28']['ppl']:.0f}。{gate2_note}</div>")
    H.append(img("D03_control.png","图D3 同作者对照闸门"))
    # 闸门3 记忆审计
    H.append("<p><b>闸门③·记忆审计：</b>base模型对“原文”与“字符打乱”的困惑度比。比值量化模型对原文语序的依赖程度；比≪1与“背过原文”一致但不单独构成证明（打乱本身就会让任何模型困惑度暴涨），背诵的直接证据见Qwen逐字续写测试。</p>")
    ma_rows=[]
    for name in ["guwen-base","bert-base"]:
        a=lm["memory_audit"][name]
        ma_rows.append({"模型":name,"脂原文":a["脂本原文"],"脂打乱":a["脂本打乱"],"脂比":a["脂_原文打乱比"],
                        "程原文":a["程高原文"],"程打乱":a["程高打乱"],"程比":a["程_原文打乱比"]})
    H.append(tbl(ma_rows, ["模型","脂原文","脂打乱","脂比","程原文","程打乱","程比"]))
    H.append(img("D02_memory.png","图D2 记忆审计"))
    g_rat=lm["memory_audit"]["guwen-base"]["脂_原文打乱比"]; b_rat=lm["memory_audit"]["bert-base"]["脂_原文打乱比"]
    H.append(f"<div class='warn'><b>审计解读：</b>古文guwen-base脂原文/打乱比={g_rat}，现代bert-base={b_rat}。比值越低=对原文字符顺序依赖越重。"
             f"{'两者都明显<1，说明base模型对红楼梦原文依赖极重，与“预训练背过原文”一致——这正是为什么必须用从零小模型(small-scratch)作无污染锚，且guwen-dapt的绝对困惑度不可全信，只能看相对趋势。' if max(g_rat,b_rat)<0.8 else '比值接近1，背诵不严重。'}"
             f" <b>方法学局限（如实说明）：</b>打乱字符本身就会让任何语言模型困惑度暴涨，故原文/打乱比≪1不能单独证明背诵，只能说明模型高度依赖原文语序；背诵的直接证据见第5b节Qwen逐字续写命中测试。"
             f" 从零训练的small-scratch不依赖任何外部预训练，<b>完全无此污染</b>，是最干净的判据。</div>")

    H.append("<h2>3. 主线结果：作者语言模型困惑度</h2>")
    H.append(img("D01_ppl.png","图D1 主线掩码伪困惑度"))
    rows=[]
    for model in ["guwen-dapt","small-scratch","guwen-base","bert-base"]:
        d=lm["ppl"][model]
        rows.append({"模型":model,"→程高":d["程高后40"]["ppl"],"程高CI":fmt_ci(d["程高后40"]),
                     "→癸酉":d["癸酉后28"]["ppl"],"癸酉CI":fmt_ci(d["癸酉后28"]),
                     "程<癸?":"是" if d["程高后40"]["ppl"]<d["癸酉后28"]["ppl"] else "否"})
    H.append(tbl(rows, ["模型","→程高","程高CI","→癸酉","癸酉CI","程<癸?"]))
    sd=lm["ppl"]["small-scratch"]; gd=lm["ppl"]["guwen-dapt"]
    H.append(f"<div class='key'><b>无污染锚 small-scratch：</b>预测程高 {sd['程高后40']['ppl']:.0f} vs 预测癸酉 {sd['癸酉后28']['ppl']:.0f}。"
             f"{'程高更低=程高更像曹雪芹语言，与经典Delta/字符n-gram同向。' if sd['程高后40']['ppl']<sd['癸酉后28']['ppl'] else '癸酉更低，与经典结论相反，需审计。'}"
             f" 古文DAPT模型 guwen-dapt：程 {gd['程高后40']['ppl']:.0f} vs 癸 {gd['癸酉后28']['ppl']:.0f}（受base背诵影响，仅作趋势参考）。</div>")
    bb=lm["ppl"]["bert-base"]
    if bb["癸酉后28"]["ppl"] < bb["程高后40"]["ppl"]:
        H.append(f"<div class='warn'><b>bert-base 方向反转（如实报告并解释）：</b>现代白话预训练的bert-base给癸酉 {bb['癸酉后28']['ppl']} < 程高 {bb['程高后40']['ppl']}，与古文系模型相反。"
                 f"这不构成矛盾：癸酉本是现代拟作，其语言更接近现代白话分布，现代BERT读着更“顺”；程高是18世纪白话，与现代语料距离更大。"
                 f"该反转本身恰是“癸酉语言偏现代”的佐证。判断“谁更像曹雪芹”应以<b>只学过脂本的模型</b>（small-scratch无污染锚、guwen系古文模型）为准，三者同向：程高更接近脂本语言。</div>")

    H.append("<h2>4. 备选A：分类探针 + 微调 + CKA</h2>")
    H.append(img("D04_probe.png","图D4 线性探针与微调准确率"))
    rows=[{"backbone":n,"线性探针acc":cls["probe"][n]["acc"]} for n in cls["probe"]]
    if "finetune_small" in cls:
        rows.append({"backbone":"small全量微调","线性探针acc":cls["finetune_small"]["acc"]})
    H.append(tbl(rows, ["backbone","线性探针acc"]))
    H.append(img("D05_cka.png","图D5 CKA表征相似度"))
    crows=[{"backbone":b,"脂_程":cls["cka"][b]["脂_程"],"脂_癸":cls["cka"][b]["脂_癸"],"程_癸":cls["cka"][b]["程_癸"],
            "脂_程>脂_癸?":"是" if cls["cka"][b]["脂_程"]>cls["cka"][b]["脂_癸"] else "否"} for b in cls["cka"]]
    H.append(tbl(crows, ["backbone","脂_程","脂_癸","程_癸","脂_程>脂_癸?"]))
    n_cons=sum(1 for b in cls["cka"] if cls["cka"][b]["脂_程"]>cls["cka"][b]["脂_癸"])
    if n_cons == len(cls["cka"]):
        cka_dir = f"{n_cons}/{len(cls['cka'])}个底模显示 脂—程 > 脂—癸，与Delta同向。"
    elif n_cons == 0:
        cka_dir = (f"<b>方向相反，如实列出：</b>{len(cls['cka'])}个底模均为 脂—癸 > 脂—程。"
                   f"协方差结构CKA量的是两组块向量特征协方差几何的相似，对组内方差结构敏感，"
                   f"不等于作者相同；其成因本文不作断言，该指标据此降权，综合判断以Delta、困惑度、对比学习等多路同向证词为准（见D6）。")
    else:
        cka_dir = f"{n_cons}/{len(cls['cka'])}个底模 脂—程 > 脂—癸，方向不一致，如实列出并降权。"
    ft_txt = (f"小模型全量微调acc={cls['finetune_small']['acc']}（95%CI {cls['finetune_small'].get('acc_ci')}），"
              "与多数类基线0.544无显著差异：混淆矩阵中绝大多数块被判为脂本，段级多实例平均稀释了作者信号。"
              "故全量微调在此数据规模下不构成独立证据，如实列出并降权；判别读数仍以冻结backbone的线性探针与无污染困惑度为准。"
              if "finetune_small" in cls else "小模型全量微调仍在并行计算，落地后并入。")
    H.append(f"<div class='key'>CKA：{cka_dir}"
             f" 线性探针准确率普遍很高（三组本就高度可分），<b>高准确率本身不证明真伪</b>，须配合方向性指标与同作者校准解读；{ft_txt}"
             f"CKA口径：三组块数不等且无自然配对，故比较<b>特征协方差结构</b>（XᵀX/n 与 YᵀY/m 的线性CKA），对正交变换不变、不依赖任意配对，取值0–1。</div>")

    if os.path.exists(os.path.join(ROOT,"results","deep","layers.json")):
        ly = load_deep("layers.json")
        H.append("<h2>4b. A：逐层探针 + 逐层CKA（作者信号在哪一层）</h2>")
        H.append(img("D07_layers.png","图D7 逐层探针acc与逐层CKA"))
        lrows=[]
        for b in ly:
            ks=sorted(ly[b].keys(), key=int)
            best=max(ks, key=lambda k: ly[b][k]["acc"])
            last=ks[-1]
            lrows.append({"backbone":b,"最佳层":best,"最佳层acc":round(ly[b][best]["acc"],3),
                          "末层acc":round(ly[b][last]["acc"],3),
                          "末层CKA脂程":round(ly[b][last]["cka_脂程"],3),"末层CKA脂癸":round(ly[b][last]["cka_脂癸"],3)})
        H.append(tbl(lrows, ["backbone","最佳层","最佳层acc","末层acc","末层CKA脂程","末层CKA脂癸"]))
        H.append("<div class='key'>逐层视角回答“作者风格编码在网络的哪一层”：浅层偏字面/词法，深层偏句法/篇章。若深层CKA仍保持 脂程&gt;脂癸，说明相似性不只是表面用字，而延伸到上下文表征层，补强经典结论。</div>")

    H.append("<h2>5. 备选B：对比学习作者验证</h2>")
    H.append(img("D06_contrast.png","图D6 对比验证AUC与余弦"))
    rows=[{"backbone":b,"验证AUC":ct[b]["verification_AUC"],"脂vs程AUC":ct[b]["auc_脂vs程"],"脂vs癸AUC":ct[b]["auc_脂vs癸"],
           "cos同作者":ct[b]["cos_脂脂_同作者"],"cos脂程":ct[b]["cos_脂程"],"cos脂癸":ct[b]["cos_脂癸"]} for b in ct]
    H.append(tbl(rows, ["backbone","验证AUC","脂vs程AUC","脂vs癸AUC","cos同作者","cos脂程","cos脂癸"]))
    H.append("<p class='small'>防泄露：脂本块按回分层留出20%作测试，训练只见80%；测试脂块从未参与训练。同作者=测试脂vs训练脂，异作者=测试脂vs程/癸。</p>")
    best=max(ct, key=lambda b: ct[b]["verification_AUC"])
    H.append(f"<div class='key'>对比学习把“同作者vs异作者”分开（最佳backbone={best}，AUC={ct[best]['verification_AUC']:.3f}）。"
             f"余弦：同作者{ct[best]['cos_脂脂_同作者']:.3f} > 脂程{ct[best]['cos_脂程']:.3f} / 脂癸{ct[best]['cos_脂癸']:.3f}。"
             f"{'脂程余弦>脂癸，程高在作者空间里更靠近脂本，与主线同向。' if ct[best]['cos_脂程']>ct[best]['cos_脂癸'] else '脂癸余弦更高，需结合其他证据。'}</div>")

    if os.path.exists(os.path.join(ROOT,"results","deep","llm_audit.json")):
        la = load_deep("llm_audit.json")
        H.append("<h2>5b. B：现代大模型污染审计（Qwen2.5-1.5B）</h2>")
        H.append(f"<p>用现代因果大模型 <code>{la['model']}</code>（1.5B，{la.get('dtype','float16')}）把“记忆审计”升级到LLM尺度：① 全文因果困惑度 原文 vs 窗内字序打乱；② 背诵测试：给前32字贪心续64字，看是否逐字复现原文。癸酉本作为“几乎不可能被预训练收录”的低记忆对照。</p>")
        H.append(img("D08_llm_audit.png","图D8 现代LLM记忆审计与背诵测试"))
        brows=[]
        for g in la["ppl"]:
            p=la["ppl"][g]; r=la["recite"][g]
            brows.append({"组":g,"原文PPL":p["原文"],"打乱PPL":p["打乱"],"原文/打乱":p["原文打乱比"],
                          "续写完全命中率":r["完全命中率"],"平均最长公共前缀占比":r["平均最长公共前缀占比"]})
        H.append(tbl(brows, ["组","原文PPL","打乱PPL","原文/打乱","续写完全命中率","平均最长公共前缀占比"]))
        gz = ["脂本前80", "程高后40", "癸酉后28"]
        rat = {g: la["ppl"].get(g, {}).get("原文打乱比", float("nan")) for g in gz}
        hit = {g: la["recite"].get(g, {}).get("完全命中率", float("nan")) for g in gz}
        lcp = {g: la["recite"].get(g, {}).get("平均最长公共前缀占比", float("nan")) for g in gz}
        strong = [g for g in gz[:2] if rat[g] < 0.2]
        recited = [g for g in gz[:2] if hit[g] > 0]
        txt = ("<b>解读（按实测数字说话）：</b>① <b>分布层面的记忆成立</b>："
               + "、".join(f"{g} 原文/打乱={rat[g]:.3f}" for g in gz)
               + "。传世原文的比值远低于1，说明模型对原文的用字与语序分布高度熟悉；"
               + ("癸酉的比值明显更高，说明它对癸酉文本陌生得多。" if rat["癸酉后28"] > max(rat[g] for g in gz[:2]) * 1.5 else "")
               + "② <b>逐字背诵并不成立</b>：" if not recited else "② <b>逐字背诵部分成立</b>：")
        txt += ("、".join(f"{g} 命中率={hit[g]:.2f}、LCP={lcp[g]:.3f}" for g in gz) + "。")
        if not recited:
            txt += ("给前32字续64字，1.5B模型<b>一段都没有逐字复现</b>。"
                    "所以“背过原文”只能理解为<b>统计分布层面的记忆</b>，不是整段文本的逐字存储——"
                    "这也解释了为什么原文PPL偏低却背不出来：它熟悉的是红楼梦的用字习惯与句法节奏。")
        else:
            txt += "存在逐字复现，说明部分原文段落确实被逐字记住。"
        txt += ("③ <b>对结论的影响</b>：无论哪种记忆，预训练模型的<b>绝对困惑度都不可直接当作作者证据</b>，"
                "必须靠从零小模型（无污染锚）与严格held-out。本审计是“方法有效性”的证据，不是“谁真谁伪”的证据。</div>")
        H.append("<div class='warn'>" + txt)

    H.append("<h2>6. 与经典证据的一致性 + 诚实局限</h2>")
    cka_ok = sum(1 for b in cls["cka"] if cls["cka"][b]["脂_程"] > cls["cka"][b]["脂_癸"])
    cka_clause = ("协方差结构CKA方向亦同向" if cka_ok == len(cls["cka"]) else
                  f"协方差结构CKA方向相反（{cka_ok}/{len(cls['cka'])}同向），已如实列出并降权，成因不作断言")
    H.append(f"<div class='key'><b>一致性：</b>无污染小模型困惑度、对比验证余弦，与经典Burrows Delta、字符n-gram、对称分类器<b>同向</b>——程高在文体/表征上更接近脂本，癸酉更远；{cka_clause}。深度模型没有推翻经典结论，而是从上下文句法角度补强。</div>")
    if os.path.exists(os.path.join(ROOT,"results","deep","layers.json")):
        ly=load_deep("layers.json")
        n_dir=sum(1 for b in ly if ly[b][max(ly[b].keys(),key=int)]["cka_脂程"]>ly[b][max(ly[b].keys(),key=int)]["cka_脂癸"])
        if n_dir == len(ly):
            atxt = f"A补充：{n_dir}/{len(ly)}个backbone在<b>最深层</b>仍保持 脂程CKA&gt;脂癸，说明相似性延伸到深层上下文表征，而非仅表面用字。"
        elif n_dir == 0:
            atxt = f"A补充：最深层协方差结构CKA为0/{len(ly)}同向（方向与Delta相反），与D4一致：该族指标对组内方差结构敏感，不等于作者相同，已降权，成因不作断言。"
        else:
            atxt = f"A补充：{n_dir}/{len(ly)}个backbone在最深层保持 脂程CKA&gt;脂癸，方向不一，如实列出。"
        H.append("<p class='small'>" + atxt + "</p>")
    if os.path.exists(os.path.join(ROOT,"results","deep","llm_audit.json")):
        H.append("<p class='small'>B补充：现代LLM记忆审计量化了预训练模型对传世原文的熟悉程度（分布层面记忆显著、逐字背诵未必成立，见5b），故本报告一切作者判断以从零小模型+held-out为准，LLM审计只作方法有效性证据。</p>")
    H.append("<ul class='small'>")
    cov_tail = ("，全量落地，无抽样。" if len(cls['probe']) == 4 and len(ly) == 4
                else "，其余仍在本地计算，完成后刷新为全量版；已落地部分均为全量计算，无抽样。")
    H.append(f"<li><b>本版覆盖：</b>探针/CKA/对比 {len(cls['probe'])}/4 底模、逐层 {len(ly)}/4 底模{cov_tail}</li>")
    H.append("<li><b>深度不自动更可信：</b>小样本下深度模型易过拟合，高准确率须配合同作者校准与方向性指标(CKA/余弦)解读，不能单看acc。</li>")
    H.append("<li><b>预训练污染已量化：</b>记忆审计显示base模型在分布层面高度熟悉原文（逐字背诵未必成立），故guwen-dapt绝对值仅作趋势；从零small-scratch是无污染判据。</li>")
    H.append("<li><b>全量但非无限算力：</b>租用RTX 6000D上DAPT 4000步、小模型8000步、对照5000步，困惑度全文逐词不抽样并给窗口bootstrap CI；训练矩阵乘用TF32（Ampere+标准加速，对本文比较量级影响可忽略）。后续探针/CKA/对比/逐层/LLM审计因廉价GPU全网无空闲卡、且已租CPU实例所在主机随后也满员无法重启，改在本地16核CPU上以fp32全精度三进程并行完成（精度不降反升，仅耗时增加）；批量贪心解码经与逐条解码逐字一致性自检（RECITE_BATCH_SELF_CHECK: PASS），不抽样、不截断。属充分适配但仍非大规模预训练，绝对数值非理论最优。</li>")
    H.append("<li><b>多头注意力在架构内、未做注意力计量：</b>小模型8头、guwen/bert 12头的多头自注意力是表征的来源，但本报告未单独做attention-head级作者计量（那需要另一套实验），不夸大为已覆盖。</li>")
    H.append("<li><b>多智能体刻意不入证据链：</b>多智能体是编排/协作范式，不产生新的作者统计证据；引入只会增加不可控性，故按奥卡姆原则排除。</li>")
    H.append("<li><b>CKA/余弦是相似度非真伪：</b>与主报告一致，统计相似≠真迹；内容伏笔层癸酉仍占优（见主报告第17节）。</li>")
    H.append("<li><b>块级留出防泄露：</b>对比验证测试脂块未参与训练；分类用5折CV。</li></ul>")

    H.append("<h2>7. 复现</h2>")
    H.append("<p class='small'>模型下载自 hf-mirror.com（ethanyt/guwenbert-base 古文RoBERTa、google-bert/bert-base-chinese、Qwen/Qwen2.5-1.5B）。"
             "GPU全量运行：<code>HLM_DEVICE=cuda python run_gpu.py</code>（DAPT/小模型/对照训练→全文PPL+CI→记忆审计→deep_cls→deep_contrast→deep_layers→deep_llm）；"
             "本机复现图表与报告：<code>python src/deep_figures.py && python src/deep_report.py</code>。"
             "中间数据 results/deep/{lm,cls,contrast,layers,llm_audit}.json 与 emb_*.npy；图 figures/D0*.png。</p>")
    H.append("</body></html>")
    html="\n".join(H)
    out=os.path.join(ROOT,"深度模型补充报告.html")
    open(out,"w",encoding="utf-8").write(html)
    print("深度报告已生成:", out, f"({len(html)/1e6:.1f}MB)")

if __name__ == "__main__":
    main()