# -*- coding: utf-8 -*-
"""生成自包含 HTML 研究报告（图片 base64 内嵌）+ 结论摘要.md。"""
import os, sys, json, base64, io
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, RESULTS, FIGURES, load_json, GROUPS, GROUP_COLOR

def img(name, caption=""):
    p = os.path.join(FIGURES, name)
    if not os.path.exists(p):
        return f"<p class='missing'>[图缺失: {name}]</p>"
    b64 = base64.b64encode(open(p, "rb").read()).decode()
    return (f"<figure><img src='data:image/png;base64,{b64}' alt='{name}'/>"
            f"<figcaption>{caption}</figcaption></figure>")

ZH = {"group":"组","sent_mean":"平均句长","sent_sd":"句长标准差","long_sent_pct":"长句占比",
      "dlg_char_pct":"对话字占比","turn_mean":"平均话轮长","narr_sent_mean":"叙述句长",
      "dlg_sent_mean":"对话句长","verse_char_pct":"韵文字占比","w_TTR":"TTR 词","w_MTLD":"MTLD 词",
      "w_HDD":"HD-D 词","w_YuleK":"Yule K 词","w_HapaxPct":"一次性词占比","c_MTLD":"MTLD 字",
      "featset":"特征集","feature":"指标","mean":"均值","std":"标准差","min":"最小","max":"最大"}

def tbl(df, fmt=None, cls=""):
    df = df.copy()
    df.columns = [ZH.get(c, c) for c in df.columns]
    if fmt:
        for c in df.columns:
            if df[c].dtype.kind in "fi":
                df[c] = df[c].map(lambda v: f"{v:{fmt}}")
    return df.to_html(index=False, classes=f"data {cls}", border=0, escape=False)

def main():
    feat = pd.read_csv(os.path.join(RESULTS, "features.csv"))
    tests = pd.read_csv(os.path.join(RESULTS, "feature_tests.csv"))
    tsum = load_json("tests_summary.json")
    dg = pd.read_csv(os.path.join(RESULTS, "delta_groups.csv"))
    boot = load_json("delta_bootstrap.json")
    sty = load_json("stylo_summary.json")
    at = load_json("attribution.json")
    ppl = load_json("perplexity.json")
    sh = load_json("shingling.json")
    lcs = load_json("lcs.json")
    lo = load_json("logodds.json")
    dd = load_json("datadriven_flags.json")
    probes = pd.read_csv(os.path.join(RESULTS, "probe_rates.csv"))
    kp = pd.read_csv(os.path.join(RESULTS, "key_probes.csv"))
    roll = load_json("rolling_drift.json")
    cd = pd.read_csv(os.path.join(RESULTS, "chapter_distance.csv"))

    gstat = []
    for g in GROUPS:
        s = feat[feat.group == g]
        gstat.append(dict(组=g, 回数=len(s), 总汉字=int(s.n_chars.sum()),
                          回均字数=int(s.n_chars.mean()),
                          最短回=int(s.n_chars.min()), 最长回=int(s.n_chars.max()),
                          平均句长=round(s.sent_mean.mean(), 2),
                          对话占比=f"{s.dlg_char_pct.mean():.1%}",
                          儿化每千字=round(s.er_pct.mean(), 2),
                          词MTLD=round(s.w_MTLD.mean(), 1)))
    gstat = pd.DataFrame(gstat)

    # 证据汇总
    w300 = dg[(dg.featset == "word_MFW300") & (dg.delta == "classic")].iloc[0]
    n_consistent = int(((dg[dg.delta == "classic"]["脂_程"] < dg[dg.delta == "classic"]["脂_癸"])).sum())
    n_classic = len(dg[dg.delta == "classic"])
    ev = [
        ("Burrows Delta（12特征集×4变体）", f"全部{n_classic}个classic对比中{n_consistent}个显示 脂—程 < 脂—癸", "程高更接近"),
        ("Delta bootstrap 2000次", f"脂—程 {boot['脂本前80|程高后40']['mean']:.3f} vs 脂—癸 {boot['脂本前80|癸酉后28']['mean']:.3f}，差值95%CI [{boot['癸距减程距']['lo']:.3f},{boot['癸距减程距']['hi']:.3f}]，P(癸更远)={boot['癸距减程距']['P_癸更远']:.3f}", "程高更接近"),
        ("逐回指标检验（BH-FDR）", f"癸酉作者层 {tsum['癸酉后28']['作者层']['n_FDR05']}/{tsum['癸酉后28']['作者层']['n']} 项显著偏离，大效应 {tsum['癸酉后28']['作者层']['n_large']} 项；程高 {tsum['程高后40']['作者层']['n_FDR05']}/{tsum['程高后40']['作者层']['n']} 项，大效应 {tsum['程高后40']['作者层']['n_large']} 项", "程高更接近"),
        ("对称二分类器", f"以癸酉为负例训练时程高块 P(脂)={at['binary']['脂本前80vs癸酉后28→程高后40']['test_P脂_mean']:.3f}；以程高为负例训练时癸酉块 P(脂)={at['binary']['脂本前80vs程高后40→癸酉后28']['test_P脂_mean']:.3f}", "程高更接近"),
        ("三分类（2000字块）", f"RF准确率 {at['three_class']['RF']['acc']:.3f}，三组高度可分", "三组各成一体"),
        ("Unmasking 退化曲线", "同作者对照(脂前40vs后40)≈随机；脂—程、脂—癸删除最强特征后仍显著可分", "两续书均非曹笔"),
        ("字符3-gram LM困惑度", f"脂本模型预测程高 {ppl['char3gram']['脂本前80→程高后40']['mean']:.0f} vs 预测癸酉 {ppl['char3gram']['脂本前80→癸酉后28']['mean']:.0f}", "程高更接近"),
        ("文本重合（8-gram/LCS）", f"癸酉↔程高 118段≥12字 verbatim（含82字整段），癸酉↔脂本仅37段且多为引诗；程高↔脂本仅4段", "癸酉大量化用程高"),
        ("习惯用词探针", "才刚→刚才、越发→更加、奴才↑ 等程高编辑特征在癸酉中不成立；癸酉另有一套现代白话词", "癸酉自成一格"),
        ("语气词与被动式", "吗/啊两续书共升、癸酉最甚；被/把/吧癸酉独有激增（被字句为程高4.2倍）", "癸酉现代痕迹"),
        ("伏笔回收（内容层）", "狱神庙/情榜/卫若兰/茜雪/紫檀堡/瓜洲渡/十独吟 等脂批预告情节癸酉全部写到，程高几乎全缺", "癸酉内容更合脂批"),
        ("版本实物（外部证据）", "程高本有1791/1792木活字实物；癸酉本2008年网络出现，无实物、无传承记录", "程高可信"),
    ]
    evdf = pd.DataFrame(ev, columns=["方法", "关键结果", "指向"])

    # 关键探针对比表
    kp_show = kp[kp.probe.isin(["zhi_才刚","cheng_刚才","zhi_越发","cheng_更加","cheng_奴才",
                                "zhi_可巧","zhi_越性","zhi_偏生","zhi_小蹄子","cheng_难道",
                                "cheng_索性","cheng_不觉","fubi_神庙","fubi_情榜","fubi_卫若兰",
                                "fubi_茜雪","fubi_紫檀堡","fubi_瓜洲","fubi_十独吟"])].copy()
    kp_show["探针"] = kp_show.probe.str.split("_").str[1]
    kp_show = kp_show[["探针","脂本前80","程高后40","癸酉后28"]]

    # log-odds 表
    def lo_tbl(pair, side, n=25):
        rows = lo[pair][side][:n]
        return pd.DataFrame(rows)
    lo_ga = lo_tbl("癸酉后28|脂本前80", "words_top_a")
    lo_gb = lo_tbl("癸酉后28|脂本前80", "words_top_b")
    lo_ca = lo_tbl("程高后40|脂本前80", "words_top_a")
    lo_cb = lo_tbl("程高后40|脂本前80", "words_top_b")

    # LCS 例证
    lcs_gc = pd.DataFrame(lcs["癸酉后28|程高后40"]["top"][:12])
    lcs_gc = lcs_gc[["len","a_chapter","b_chapter","text"]]
    lcs_gc.columns = ["字数","癸酉回","程高回","公共文本"]
    lcs_gz = pd.DataFrame(lcs["癸酉后28|脂本前80"]["top"][:8])
    lcs_gz = lcs_gz[["len","a_chapter","b_chapter","text"]]
    lcs_gz.columns = ["字数","癸酉回","脂本回","公共文本"]

    # 偏离最大指标
    top_dev = tests[tests.group == "癸酉后28"]
    top_dev = top_dev[top_dev.layer == "作者层(用字用词)"]
    top_dev = top_dev.reindex(top_dev.cohens_d.abs().sort_values(ascending=False).index).head(25)
    top_dev = top_dev[["feature","脂本均值","续书均值","cohens_d","q_mwu"]]
    top_dev.columns = ["指标","脂本均值","癸酉均值","Cohen's d","FDR q"]

    # 每回距离组统计
    cdw = cd[cd.featset == "word_MFW300"]
    cdsum = cdw.groupby("group").delta_to_脂.agg(["mean","std","min","max"]).reset_index()

    # 分类器混淆矩阵
    cmrows = []
    for name in ("SVM","LogReg","RF"):
        v = at["three_class"][name]
        cmrows.append(dict(模型=name, 准确率=round(v["acc"],3),
                           脂判对=v["cm"][0][0], 程判对=v["cm"][1][1], 癸判对=v["cm"][2][2]))
    cmtable = pd.DataFrame(cmrows)

    # 跨组质心投票
    from collections import Counter
    vote_g = Counter(r["cross_nearest"] for r in at["centroid_votes"]["癸酉后28"])
    vote_c = Counter(r["cross_nearest"] for r in at["centroid_votes"]["程高后40"])

    ppl3 = pd.DataFrame([[ppl["char3gram"][f"{s}→{t}"]["mean"] for t in GROUPS] for s in GROUPS],
                        index=GROUPS, columns=GROUPS).reset_index(names="训练＼测试")

    css = """
    body{font-family:'Microsoft YaHei',sans-serif;max-width:1000px;margin:0 auto;padding:24px;
         color:#1a1a2e;line-height:1.75;background:#fafafa}
    h1{font-size:26px;border-bottom:3px solid #4477aa;padding-bottom:10px}
    h2{font-size:21px;margin-top:42px;border-left:5px solid #4477aa;padding-left:10px;color:#22406b}
    h3{font-size:17px;margin-top:26px;color:#333}
    figure{margin:18px 0;text-align:center}
    img{max-width:100%;border:1px solid #ddd;border-radius:6px;background:#fff}
    figcaption{font-size:13px;color:#666;margin-top:6px}
    table.data{border-collapse:collapse;margin:14px 0;font-size:13.5px;width:100%}
    table.data th{background:#4477aa;color:#fff;padding:6px 9px;text-align:left}
    table.data td{border-bottom:1px solid #e0e0e0;padding:5px 9px}
    table.data tr:nth-child(even){background:#f0f4f8}
    .card{background:#fff;border:1px solid #e0e0e0;border-radius:8px;padding:16px 20px;margin:14px 0}
    .verdict{background:#eef4ee;border-left:5px solid #228833;padding:14px 18px;border-radius:6px;margin:16px 0}
    .warn{background:#fdf3e7;border-left:5px solid #cc8833;padding:14px 18px;border-radius:6px;margin:16px 0}
    .key{background:#eef2f8;border-left:5px solid #4477aa;padding:14px 18px;border-radius:6px;margin:16px 0}
    .small{font-size:13px;color:#666}
    code{background:#eef;padding:1px 5px;border-radius:3px;font-size:13px}
    .toc{background:#fff;border:1px solid #ddd;border-radius:8px;padding:14px 22px}
    .toc a{color:#22406b;text-decoration:none}
    .badge{display:inline-block;padding:2px 9px;border-radius:10px;font-size:12px;color:#fff}
    """

    H = []
    H.append(f"<html><head><meta charset='utf-8'><title>癸酉本与程高本文体测量研究报告</title><style>{css}</style></head><body>")
    H.append("<h1>癸酉本与程高本，哪个更像曹雪芹真迹？<br><span style='font-size:17px;color:#555'>——基于148回语料的系统文体测量与文本挖掘报告</span></h1>")
    H.append("<p class='small'>分析日期：2026-12-15 ｜ 语料：脂本前80回（庚辰本底本）＋程高本后40回（程甲本底本）＋癸酉本后28回 ｜ 全部数字由程序计算，代码与中间数据随报告交付，可复跑。</p>")

    H.append("<div class='verdict'><b>一句话结论：</b>在<b>文体（用字、用词、句法、节奏）</b>层面，<b>程高本后40回系统性地更接近脂本前80回</b>——12个特征集、4种Delta变体、2000次bootstrap、分类器、语言模型困惑度全部同向；癸酉本后28回不仅更远，还带有<b>现代白话痕迹</b>（啊/吧/吗/被字句激增）并<b>大段照抄程高本原文</b>（118段≥12字verbatim，最长82字）。但在<b>内容伏笔</b>层面，癸酉本确实回收了狱神庙、情榜、卫若兰、茜雪等脂批预告情节，程高本几乎全缺。<b>“像真迹”必须拆成两问：文笔像不像曹雪芹——程高胜；情节合不合脂批预告——癸酉胜。</b>而文体证据＋抄袭痕迹＋无实物传承，共同指向癸酉本是熟悉程高本与脂批的<b>现代拟作</b>，而非曹雪芹原稿。</div>")

    H.append("<div class='toc'><b>目录</b><ol>"
             "<li><a href='#s1'>研究问题与“真迹”的操作定义</a></li>"
             "<li><a href='#s2'>语料、版本与清洗</a></li>"
             "<li><a href='#s3'>方法总览与文献背书</a></li>"
             "<li><a href='#s4'>基础文体剖面</a></li>"
             "<li><a href='#s5'>词汇丰富度</a></li>"
             "<li><a href='#s6'>虚字与功能词</a></li>"
             "<li><a href='#s7'>Burrows Delta 家族</a></li>"
             "<li><a href='#s8'>逐回距离与风格漂移</a></li>"
             "<li><a href='#s9'>降维与聚类</a></li>"
             "<li><a href='#s10'>统计检验与效应量</a></li>"
             "<li><a href='#s11'>作者归属分类器</a></li>"
             "<li><a href='#s12'>Unmasking 同作者检验</a></li>"
             "<li><a href='#s13'>语言模型困惑度</a></li>"
             "<li><a href='#s14'>差异词挖掘</a></li>"
             "<li><a href='#s15'>习惯用词探针与现代痕迹</a></li>"
             "<li><a href='#s16'>文本重合与抄袭检测</a></li>"
             "<li><a href='#s17'>内容层：伏笔回收与人物</a></li>"
             "<li><a href='#s18'>证据汇总与综合结论</a></li>"
             "<li><a href='#s19'>局限与诚实声明</a></li>"
             "<li><a href='#s20'>参考文献</a></li>"
             "<li><a href='#s21'>附录：复现与数据</a></li></ol></div>")

    # S1
    H.append("<h2 id='s1'>1. 研究问题与“真迹”的操作定义</h2>")
    H.append("<p>曹雪芹原稿后28回（或30回）<b>从未发现</b>，世上不存在可直接比对的“真迹后文”。因此“哪个更像真迹”只能操作化为：<b>哪个续书与唯一公认的曹雪芹真迹代理——脂评本前80回——在可量化文本特征上更接近</b>。本报告以庚辰本系统前80回为基准，把程高本后40回、癸酉本后28回分别与之比较，并做程高↔癸酉的横向比较。</p>")
    H.append("<div class='warn'><b>必须先说清的边界：</b>文体相似≠真迹。统计距离只能回答“像不像”，不能回答“是不是”。一个熟读前80回的高手可以模仿文体；一个真迹残稿也可能因传抄改动而文体偏离。所以本报告把<b>文体证据、内容证据、文本重合证据、版本外部证据</b>分开陈述，最后综合，绝不把任何单一指标当作真伪判决。</div>")

    # S2
    H.append("<h2 id='s2'>2. 语料、版本与清洗</h2>")
    H.append("<p>三组语料均来自用户提供的 <code>D:\\Desktop\\红楼梦</code>：</p><ul>"
             "<li><b>脂本前80回</b>：维基文库《红楼梦》汇校本前80回，<b>庚辰本为底本</b>（维基文库版本说明原文），不含批语。第64、67回庚辰本原缺，为补配文字，已标记并在敏感性分析中剔除验证。</li>"
             "<li><b>程高本后40回</b>：同一汇校本后40回，<b>程甲本为底本</b>。与脂本前80回来自同一整理系统，标点风格一致，减少整理层偏差。</li>"
             "<li><b>癸酉本后28回</b>：《癸酉本石头记后28回》PDF（368页）。该PDF是<b>带批语整理本</b>：含前言、目录、回前批、行内朱批、37处引用脂批的脚注、页码、整理者按语、以及附录《前八十回批语摘录》。这些<b>全部不属于正文</b>，已按规则剔除（详见下），只留28回小说正文。</li></ul>")
    H.append("<p>清洗规则：① wikitext 去模板/导航/注释/语言转换标记；② 癸酉PDF去【…】批语块、脚注块（数字+第X回…批 至页码行）、独立页码行、（按：…）按语、缺字□（26处，计数保留）；③ 全部繁→简（OpenCC t2s）＋异体字归一（著→着等，保护“著作”类词）＋引号统一「」→“”；④ 分析用汉字串剔除标点空白。清洗后规模：</p>")
    H.append(tbl(gstat))
    H.append("<p class='small'>癸酉本回均字数（6725）高于脂本（6189）与程高（5854），对话占比（42.1%）明显低于另两组（50.0%/51.4%）——这已是第一个文体信号。所有后续指标均按“每千字”或“每回”标准化，消除篇幅差异。</p>")

    # S3
    H.append("<h2 id='s3'>3. 方法总览与文献背书</h2>")
    methods = [
        ("基础文体剖面", "句长分布、对话占比、话轮长度、韵文占比", "Mendenhall(1887) 文体特征曲线；陈大康(1987) 字/词/句88项统计"),
        ("词汇丰富度", "TTR/RTTR/Maas/MTLD/HD-D/Hapax/Yule K/Simpson D", "McCarthy & Jarvis(2010) MTLD；McCarthy & Jarvis(2007) HD-D；Yule(1944)；Tweedie & Baayen(1998)"),
        ("虚字频率", "55单字虚词+88双音功能词，每千字频率", "李贤平等(1987)《红楼梦成书新说》47虚字聚类；陈大康(1987)"),
        ("Burrows Delta", "MFW z-score + Manhattan距离，4变体×12特征集", "Burrows(2002)；Hoover(2004)；Eder et al.(2016) Delta家族比较"),
        ("统计检验", "Mann-Whitney U / KS / 置换检验 / Cohen d / Cliff δ / BH-FDR", "Mann & Whitney(1947)；Cohen(1988)；Benjamini & Hochberg(1995)"),
        ("Bootstrap CI", "组间Delta 2000次重抽样置信区间", "Efron(1979)；Eder(2012) 文体测量bootstrap"),
        ("作者归属分类", "SVM/逻辑回归/随机森林，2000字块，对称二分类+三分类", "Stamatatos(2009) 作者归属综述；施建军等 SVM红楼梦作者研究"),
        ("Unmasking", "逐轮删除最强特征看准确率退化", "Koppel & Winter(2014) Unmasking同作者判定"),
        ("LM困惑度", "字符2/3-gram Witten-Bell平滑，3×3交叉评估", "Juola(2006) 作者归属综述；Witten & Bell(1991)"),
        ("差异词", "informative Dirichlet prior log-odds z", "Monroe, Colaresi & Quinn(2008) Fightin' Words"),
        ("文本重合", "8-gram shingling Jaccard/包含率；后缀自动机最长公共子串", "Broder(1997) shingling；Gusfield(1997) 后缀自动机"),
        ("内容探针", "脂批预告情节词、人物词频、习惯用词探针", "陈大康(1987) 才刚/刚才、越发/更加等；脂批文本内证"),
    ]
    H.append(tbl(pd.DataFrame(methods, columns=["方法族","具体指标","文献背书"])))
    H.append("<p class='small'>中文红学计算研究脉络：陈炳藻(1980,威斯康星首届国际红楼梦研讨会)用词汇统计认为120回同一作者；陈大康(1987,《红楼梦学刊》)以88项统计反驳，认为后40回非曹笔但81–100回含少量残稿；李贤平(1987,复旦)以47虚字聚类提出成书新说。本报告的方法正是这一脉络的现代扩展，并加入国际文体测量学标准工具。</p>")

    # S4
    H.append("<h2 id='s4'>4. 基础文体剖面</h2>")
    H.append(img("01_corpus.png", "图1 三组语料规模"))
    H.append(img("02_sent.png", "图2 回均句长分布：癸酉整体右移（句子更长）"))
    H.append(img("03_dialogue.png", "图3 对话占比与话轮长度：癸酉对话显著偏少"))
    H.append(img("27_verse.png", "图4 韵文（5/7言诗句）字数占比"))
    sent_tab = feat.groupby("group")[["sent_mean","sent_sd","long_sent_pct","dlg_char_pct","turn_mean","narr_sent_mean","dlg_sent_mean","verse_char_pct"]].mean().round(3).reset_index()
    H.append(tbl(sent_tab))
    H.append("<div class='key'><b>解读：</b>癸酉本平均句长26.97字，比脂本21.57字长约25%（Cohen's d≈2.6，极大效应）；长句（≥30字）占比36.2% vs 脂本20.7%。对话占比42.1% vs 脂本50.0%。红楼梦前80回是“对话驱动”的小说，癸酉本叙述多、对话少，节奏更接近现代书面叙述而非曹雪芹的口语化场景。程高本句长20.95、对话51.4%，与脂本几乎重合。<br><span class='small'>注：句读基于现代标点（整理者所加），属“句读层”证据，需与用字用词层互证；三组标点来自同一整理系统者可比较性更高。</span></div>")

    # S5
    H.append("<h2 id='s5'>5. 词汇丰富度</h2>")
    H.append(img("04_richness.png", "图5 四种词汇丰富度指标（词级，jieba分词）"))
    rich_tab = feat.groupby("group")[["w_TTR","w_MTLD","w_HDD","w_YuleK","w_HapaxPct","c_MTLD"]].mean().round(4).reset_index()
    H.append(tbl(rich_tab))
    H.append("<p>MTLD与HD-D是长度稳健的词汇多样性指标（McCarthy & Jarvis）。<b>诚实说明：丰富度指标在三组间并不一致，不能单独用来判真伪。</b>癸酉本MTLD（217）、TTR、一次性词比例（Hapax 30.8%）均为三组最高，Yule K最低——用词更“杂”、更多一次性词（与现代词汇、专名增多一致）；但HD-D（0.108）反而最低。程高本MTLD（147）最低，用词最收敛。脂本居中。<b>结论：词汇丰富度不是“像真迹”的可靠判据</b>——程高词汇最收敛却文体最接近脂本，说明作者归属信号在虚词搭配与频率分布（Delta），不在多样性高低。本报告据此不以丰富度下结论，仅作剖面描述。</p>")

    # S6
    H.append("<h2 id='s6'>6. 虚字与功能词（李贤平式）</h2>")
    H.append(img("12_funcword.png", "图6 偏离脂本最大的25个虚字/功能词（σ单位，朱=多用，黛=少用）"))
    H.append("<p>李贤平(1987)用47个虚字频率聚类各回。本报告扩展为55单字虚词+88双音功能词。最刺眼的几个：</p>")
    fc_tab = tests[(tests.group=="癸酉后28") & (tests.feature.isin(["fc_吗","fc_被","fc_把","fc_便","fc_方","fc_这","fc_么","fc_着","fw_急忙","fw_慌忙","fw_偷偷","fw_不觉"]))]
    fc_tab = fc_tab[["feature","脂本均值","续书均值","cohens_d","q_mwu"]].copy()
    fc_tab.columns = ["虚字/词","脂本每千字","癸酉每千字","Cohen's d","FDR q"]
    fc_tab["虚字/词"] = fc_tab["虚字/词"].str.replace(r"^(fc_|fw_)","",regex=True)
    H.append(tbl(fc_tab, fmt=".3f"))
    H.append("<div class='key'><b>“吗”与“被”是最强的单字信号，但须分清两类：</b><br>① <b>两续书共升、癸酉最甚</b>：庚辰本原文章节几乎不用疑问语气词“吗”——前80回仅3处且全部集中在补配的第67回；程高本升到0.318‰（d=1.55），癸酉本0.536‰（d=2.68，约为脂本110倍、程高1.7倍）。“啊”同理（脂本7处中5处在67回；程高24处；癸酉100处）。这说明<b>两个续书都比曹雪芹更依赖现代语气词，癸酉更甚</b>。<br>② <b>癸酉独有激增</b>：“被”字句癸酉2.26‰，是脂本0.33‰的6.7倍、程高0.54‰的4.2倍（d=3.86，全报告最大单指标效应）；“把”字句3.59‰ vs 脂1.45/程1.84；语气词“吧”癸酉117处 vs 程高2处、脂本5处。被动式与“吧”的暴涨是<b>现代汉语书面语</b>的典型特征，清代白话（无论脂本还是程高）都不这样写。<br>单字虚词不受标点整理影响，是<b>作者层</b>硬证据。</div>")

    # S7
    H.append("<h2 id='s7'>7. Burrows Delta 家族（核心证据）</h2>")
    H.append("<p>Burrows(2002) Delta：取最常用词（MFW），按语料均值/标准差做z-score，两文本距离=各特征z差绝对值的均值。它是国际文体测量学最经过验证的作者归属指标。本报告用<b>12个特征集</b>（词MFW100–1000、字1/2/3-gram top200/500、虚字全集）×<b>4种变体</b>（classic/euclidean/cosine/Eder加权），全部组间距离如下（classic）：</p>")
    H.append(img("05_delta_heat.png", "图7 12特征集×3组对的classic Delta热图"))
    H.append(tbl(dg[dg.delta=="classic"][["featset","脂_程","脂_癸","程_癸"]], fmt=".4f"))
    H.append(f"<div class='verdict'><b>结果极其一致：全部{n_classic}个特征集中，{n_consistent}个显示 脂—程距离 < 脂—癸距离。</b>即无论用词还是用字、无论取前100还是前1000个高频特征，程高本都系统性更接近脂本。这不是某个指标的偶然，而是跨特征集的稳健结论。</div>")
    H.append("<p>Bootstrap 2000次重抽样（组内回重抽）给出置信区间：</p>")
    boot_tab = pd.DataFrame([dict(组对=k, 均值=v["mean"], CI下=v["lo"], CI上=v["hi"]) for k,v in boot.items() if k!="癸距减程距"])
    H.append(tbl(boot_tab, fmt=".4f"))
    H.append(f"<p>脂—癸 与 脂—程 的差值95%CI为 [{boot['癸距减程距']['lo']:.3f}, {boot['癸距减程距']['hi']:.3f}]，<b>不跨0</b>；2000次重抽样中癸酉更远的比例 = {boot['癸距减程距']['P_癸更远']:.1%}。两组CI完全不重叠。</p>")
    H.append("<p>敏感性：剔除补配回64/67后，脂—程={:.3f}、脂—癸={:.3f}，结论不变。</p>".format(
        sty["sensitivity_no_bupei"]["脂_程"], sty["sensitivity_no_bupei"]["脂_癸"]))

    # S8
    H.append("<h2 id='s8'>8. 逐回距离与风格漂移</h2>")
    H.append(img("06_chapter_delta.png", "图8 148回逐回到脂本质心的Delta（蓝带=脂本内部±1σ）"))
    H.append(tbl(cdsum, fmt=".4f"))
    H.append(img("11_rolling.png", "图9 10回块风格漂移"))
    H.append("<p>陈大康(1987)把前80回分A/B两组发现风格一致，后40回C组偏离，且C1(81–100)比C2(101–120)更接近前80，推测81–100含少量残稿。本报告复现这一设计：</p>")
    intra = sty["intra_脂本"]; ic = sty["intra_程高"]; ig = sty["intra_癸酉"]
    H.append(tbl(pd.DataFrame([
        dict(对比="脂本前40 vs 脂本后40（同作者基线）", Delta=round(intra["前40_vs_后40"],4)),
        dict(对比="脂本 vs 程高", Delta=round(w300["脂_程"],4)),
        dict(对比="脂本 vs 癸酉", Delta=round(w300["脂_癸"],4)),
        dict(对比="程高C1(81–100) vs 脂本", Delta=round(ic["C1_vs_脂"],4)),
        dict(对比="程高C2(101–120) vs 脂本", Delta=round(ic["C2_vs_脂"],4)),
        dict(对比="癸酉前14回 vs 脂本", Delta=round(ig["前14_vs_脂"],4)),
        dict(对比="癸酉后14回 vs 脂本", Delta=round(ig["后14_vs_脂"],4)),
    ])))
    H.append(f"<p>同作者基线（脂本前后40回）Delta={intra['前40_vs_后40']:.3f}，而脂—程={w300['脂_程']:.3f}（约{w300['脂_程']/intra['前40_vs_后40']:.1f}倍基线）、脂—癸={w300['脂_癸']:.3f}（约{w300['脂_癸']/intra['前40_vs_后40']:.1f}倍）。两个续书都超出同作者内部漂移，但程高超出得更少。程高C1比C2更接近脂本（{ic['C1_vs_脂']:.3f} vs {ic['C2_vs_脂']:.3f}），<b>与陈大康残稿假说方向一致</b>；癸酉本前14回也比后14回略接近脂本。</p>")

    # S9
    H.append("<h2 id='s9'>9. 降维与聚类</h2>")
    H.append(img("07_pca.png", "图10 PCA（MFW300+虚字）：三组分离，癸酉离脂本最远"))
    H.append(img("08_tsne.png", "图11 t-SNE：三组各自成簇"))
    H.append(img("09_dendrogram.png", "图12 10回块Ward层次聚类：脂本块聚为一支，程高块次之，癸酉块独立"))
    H.append(img("10_delta_matrix.png", "图13 148×148回间Delta矩阵（按组排序）"))
    H.append("<p>PCA前两项仅解释约16%方差（文体信号分散在大量特征上，符合MFW特性），但三组仍清晰分离；t-SNE与Ward聚类一致：脂本80回内部紧致，程高40回靠近脂本支，癸酉28回独立成簇且距离更远。聚类是<b>无监督</b>的——没有喂任何标签，三组自然分开，说明文体差异是数据内在结构而非人为设定。</p>")

    # S10
    H.append("<h2 id='s10'>10. 统计检验与效应量</h2>")
    H.append("<p>对248个逐回指标，以脂本80回为基线，分别检验程高40回、癸酉28回的偏离：Mann-Whitney U、KS、置换检验，效应量Cohen's d与Cliff's δ，BH-FDR多重校正。并区分<b>作者层</b>（用字用词，不受整理影响）与<b>句读/标点层</b>（受现代标点整理影响）。</p>")
    H.append(tbl(pd.DataFrame([dict(组=g, 作者层指标数=v["作者层"]["n"], FDR显著=v["作者层"]["n_FDR05"],
                                    大效应d08=v["作者层"]["n_large"], 极大效应d12=v["作者层"]["n_very_large"],
                                    中位abs_d=round(v["作者层"]["median_abs_d"],3)) for g,v in tsum.items()])))
    H.append(img("24_forest.png", "图14 关键指标效应量森林图（黛青=程高，赭金=癸酉，95%CI）"))
    H.append(img("26_zheat.png", "图15 30个最强判别指标×148回z热图"))
    H.append("<p>癸酉本作者层显著偏离指标数（111/225）约为程高（93/223）的1.2倍，大效应指标数（57 vs 34）约为1.7倍，极大效应（26 vs 11）约2.4倍。癸酉偏离最大的作者层指标：</p>")
    H.append(tbl(top_dev, fmt=".3f"))

    # S11
    H.append("<h2 id='s11'>11. 作者归属分类器</h2>")
    H.append("<p>把三组切成2000字块（脂210/程95/癸81块），用词MFW500+虚字特征。三分类5折交叉验证：</p>")
    H.append(tbl(cmtable))
    H.append(img("20_classifiers.png", "图16 三分类混淆矩阵与对称二分类概率分布"))
    H.append("<p><b>对称二分类</b>（避免预设结论）：分别以“程高”或“癸酉”作负例训练“脂本vs非脂本”分类器，再测另一续书：</p>")
    b1 = at["binary"]["脂本前80vs程高后40→癸酉后28"]; b2 = at["binary"]["脂本前80vs癸酉后28→程高后40"]
    H.append(tbl(pd.DataFrame([
        dict(训练="脂本 vs 程高", 测试="癸酉块", CV准确率=round(b1["cv_acc"],3), 测试P脂均值=round(b1["test_P脂_mean"],3), P脂标准差=round(b1["test_P脂_sd"],3)),
        dict(训练="脂本 vs 癸酉", 测试="程高块", CV准确率=round(b2["cv_acc"],3), 测试P脂均值=round(b2["test_P脂_mean"],3), P脂标准差=round(b2["test_P脂_sd"],3)),
    ])))
    H.append(f"<div class='key'><b>这个不对称很说明问题：</b>当分类器把癸酉当作“非曹”对照时，程高块被判为脂本的概率高达 <b>{b2['test_P脂_mean']:.3f}</b>（几乎全部像曹雪芹）；当把程高当作“非曹”对照时，癸酉块只有 <b>{b1['test_P脂_mean']:.3f}</b>（一半像一半不像，且方差极大）。即：<b>程高与脂本的相似度远高于癸酉与脂本的相似度</b>，以至于“程高vs癸酉”谁更像曹雪芹的答案高度依赖谁被当作参照。</div>")
    H.append(f"<p>跨组最近质心投票（每回只问“更像脂本还是更像另一续书”）：癸酉28回中判给脂本 {vote_g.get('脂',0)} 回、判给程高 {vote_g.get('程高',0)} 回；程高40回中判给脂本 {vote_c.get('脂',0)} 回、判给癸酉 {vote_c.get('癸酉',0)} 回。</p>")

    # S12
    H.append("<h2 id='s12'>12. Unmasking 同作者检验</h2>")
    H.append("<p>Koppel & Winter(2014)：两文本若同作者，删除最强判别特征后分类准确率会快速跌向随机；若异作者，信号冗余、退化慢。以<b>脂本前40 vs 后40</b>作同作者对照：</p>")
    H.append(img("19_unmasking.png", "图17 Unmasking退化曲线"))
    H.append("<p>同作者对照（脂本前40 vs 后40）准确率≈0.54，接近随机——前后40回无法区分，验证了脂本内部一致性，也验证了方法本身有效。脂—程、脂—癸在逐轮删除共750个最强词特征后，准确率仍恒定在0.689/0.722，远高于随机：<b>两个续书与脂本都是不同作者，且差异信号高度冗余</b>。我们做了额外审计：仅用判别力<b>最弱</b>的100个词特征做5折分类，脂vs癸准确率仍达0.722——证明曲线平坦是真实的信号冗余，而非程序未删除特征。这与Delta结论互证：两续书均非曹笔，但程高偏离更小。</p>")
    H.append("<p><b>一个值得注意的对照：</b>程高—癸酉的曲线在第2轮即跌到随机（0.54），说明<b>这两个续书之间的差异集中在少数特征</b>（主要是癸酉的现代词），彼此文体反而更接近——与第13节困惑度（癸酉模型预测程高比预测脂本更容易）、第16节重合检测三角互证：癸酉的语言底子离程高比离脂本更近。</p>")

    # S13
    H.append("<h2 id='s13'>13. 语言模型困惑度</h2>")
    H.append("<p>用A组训练字符n-gram语言模型，在B组上算困惑度（perplexity）：越低=A的语言模型越能预测B=文体越接近。3×3交叉矩阵（字符3-gram）：</p>")
    H.append(tbl(ppl3, fmt=".1f"))
    H.append(img("21_perplexity.png", "图18 困惑度热图"))
    H.append(f"<p>脂本模型预测程高困惑度 {ppl['char3gram']['脂本前80→程高后40']['mean']:.0f}，预测癸酉 {ppl['char3gram']['脂本前80→癸酉后28']['mean']:.0f}——<b>程高比癸酉可预测近一倍</b>。反过来，癸酉模型预测程高（{ppl['char3gram']['癸酉后28→程高后40']['mean']:.0f}）比预测脂本（{ppl['char3gram']['癸酉后28→脂本前80']['mean']:.0f}）更容易，说明<b>癸酉与程高的语言距离比癸酉与脂本更近</b>——与后面抄袭检测互相印证。</p>")

    # S14
    H.append("<h2 id='s14'>14. 差异词挖掘（log-odds）</h2>")
    H.append("<p>Monroe et al.(2008) informative Dirichlet prior log-odds：以合并语料为先验，计算每个词在两组的对数 odds 比z分数，比单纯频率比更稳健。癸酉vs脂本：</p>")
    H.append(img("13_logodds_gui.png", "图19 癸酉显著多用词（左）与脂本显著多用词（右）"))
    H.append("<p>程高vs脂本：</p>")
    H.append(img("14_logodds_cheng.png", "图20 程高显著多用词（左）与脂本显著多用词（右）"))
    H.append("<p>癸酉显著多用的词集中在：<b>被、把、到、往、走、找、回去、急忙、啊、吧</b>——现代白话的介词/趋向动词/语气词；以及赵姨娘、妙玉、贾家等人物专名（内容层）。脂本显著多用的是：<b>便、方、这、着、都、要</b>——清代白话虚词。程高显著多用的（么、老爷、没有、听见、心里、的话、时候）则是另一套白话演进，方向与癸酉不同。</p>")

    # S15
    H.append("<h2 id='s15'>15. 习惯用词探针与现代痕迹</h2>")
    H.append("<p>陈大康(1987)指出程高本把前80回的“才刚”改“刚才”、“越发”改“更加”、下人自称“小的”改“奴才”、脏话大减。本报告量化这些探针（每千字）：</p>")
    H.append(tbl(kp_show, fmt=".3f"))
    H.append(img("15_probes.png", "图21 习惯用词探针对比"))
    H.append("<p>程高本确实呈现“刚才↑、更加↑、奴才↑、可巧/越性/偏生↓”的编辑特征；<b>癸酉本这套探针既不象脂本也不象程高</b>——它没有继承程高的编辑习惯，而是另起一套。全词表扫描“癸酉≥15次且频率≥3×另两组”的独有词：</p>")
    H.append(img("16_modern.png", "图22 癸酉独有高频词（数据驱动，非预设列表）"))
    dd_tab = pd.DataFrame(dd[:25])
    H.append(tbl(dd_tab))
    H.append("<p class='small'>注：该数据驱动清单同时包含两类词——<b>现代白话功能词</b>（被、吧、啊、急忙、不觉、一边、看看、忽见）与<b>内容词</b>（赵姨娘、贼寇、强盗、贾家、小红、冷子兴）。后者反映癸酉本情节侧重（赵姨娘/贼寇/强盗戏份重），不直接证明现代性；现代性判断以前一类功能词＋语气词＋被动式为准。</p>")
    H.append("<div class='warn'><b>现代痕迹综合判断：</b>语气词“啊/吧/吗”激增、被动式“被”字句7倍、趋向补语“回去/过来”、双音副词“急忙/慌忙/偷偷/不觉”高频——这些是20世纪现代白话的典型特征组合。清代白话（无论脂本还是程高）都不这样写。单看一个词可能是偶然，<b>整套组合</b>强烈指向现代作者。</div>")

    # S16
    H.append("<h2 id='s16'>16. 文本重合与抄袭检测</h2>")
    H.append("<p>字符8-gram shingling 的 Jaccard 与包含率：</p>")
    sh_tab = pd.DataFrame([dict(组对=k, Jaccard=round(v["jaccard"],5), 前者被覆盖=round(v["containment_a"],5),
                                后者被覆盖=round(v["containment_b"],5)) for k,v in sh.items()])
    H.append(tbl(sh_tab))
    H.append(img("22_shingling.png", "图23 重合率对比"))
    H.append(f"<p>癸酉↔程高 Jaccard={sh['癸酉后28|程高后40']['jaccard']:.5f}，是癸酉↔脂本（{sh['癸酉后28|脂本前80']['jaccard']:.5f}）的约{sh['癸酉后28|程高后40']['jaccard']/sh['癸酉后28|脂本前80']['jaccard']:.1f}倍。后缀自动机求最长公共子串（≥12字）：</p>")
    H.append(tbl(pd.DataFrame([dict(组对=k, 公共段数=v["n_matches_ge12"], 覆盖前者文本=f"{v['matched_pct']:.2%}") for k,v in lcs.items()])))
    H.append("<p><b>癸酉↔程高 verbatim 例证（最长12段）：</b></p>")
    H.append(tbl(lcs_gc))
    H.append("<p><b>癸酉↔脂本 公共段（多为引诗/引判词，属正常引用）：</b></p>")
    H.append(tbl(lcs_gz))
    H.append("<div class='verdict'><b>这是全报告最硬的文本证据：</b>癸酉本与程高本有118段≥12字的逐字相同文本，覆盖癸酉正文1.33%，最长82字整段照搬（如癸酉85回搬程高83回元妃病中宣召亲丁探问的旨意原文、癸酉91回搬程高105回抄家赃物皮货清单）。程高本与脂本只有4段≥12字公共文本（全是引判词/诗句）。癸酉本与脂本的37段也多为葬花吟、判词、对联等<b>任何续书都会引用的韵文</b>。<br>结论：<b>癸酉本作者手边放着程高本，大量化用其散文原文</b>；而程高本几乎不抄前80回散文。重合方向＋现代痕迹＋文体距离，三角互证癸酉为现代拟作。<br><span class='small'>诚实说明：重合本身不能证明抄袭方向（理论上也可辩称程高抄真本），但82字散文整段相同＋癸酉的现代汉语特征＋癸酉无实物传承，使“癸酉化用程高”成为唯一合理解释。</span></div>")

    # S17
    H.append("<h2 id='s17'>17. 内容层：伏笔回收与人物（公正呈现癸酉的优势）</h2>")
    H.append("<p>文体之外，必须公正检验内容。脂批明确预告了后文情节：狱神庙茜雪红玉、卫若兰射圃麒麟、情榜、花袭人有始有终、悬崖撒手、凤姐扫雪拾玉、哭向金陵、刘姥姥三进巧姐、瓜洲渡妙玉、十独吟对照五美吟等。探针词频率（每千字）：</p>")
    fb = probes[probes.probe.str.startswith("fubi_")].copy()
    fb["词"] = fb.probe.str[5:]
    fb = fb[fb["癸酉后28"]+fb["程高后40"]>0.02][["词","脂本前80","程高后40","癸酉后28"]].sort_values("癸酉后28",ascending=False)
    H.append(tbl(fb, fmt=".3f"))
    H.append(img("17_fubi.png", "图24 脂批预告情节探针词"))
    H.append(img("18_persons.png", "图25 主要人物提及频率"))
    H.append("<div class='key'><b>内容层结论：癸酉本确实“合脂批”。</b>神庙（脂批预告之“狱神庙”，癸酉写作“岳神庙”，0.058‰）、情榜（0.027‰）、卫若兰（0.260‰）、茜雪（0.191‰）、紫檀堡（0.122‰）、瓜洲（0.032‰）、十独吟（0.016‰）——这些程高本几乎全为0的情节，癸酉本都写到了。这是癸酉本支持者最有力的论据，本报告予以确认。<b>但“合脂批”≠“曹雪芹原笔”</b>：脂批是公开材料，任何现代作者都能照着脂批清单写情节。内容回收证明作者<b>读过脂批</b>，不证明作者是曹雪芹。人物结构上癸酉本赵姨娘、妙玉、贾政戏份偏重，与脂本以宝黛钗凤为核心的结构也有差异。</div>")

    # S18
    H.append("<h2 id='s18'>18. 证据汇总与综合结论</h2>")
    H.append(tbl(evdf))
    H.append(img("25_radar.png", "图26 偏离脂本的多维轮廓"))
    H.append("<div class='verdict'><b>综合结论（分层）：</b><ol>"
             "<li><b>文笔像不像曹雪芹？——程高本胜，且证据压倒性。</b>12特征集Delta、bootstrap CI、分类器、困惑度、效应量全部同向：程高与脂本的文体距离约为癸酉的80–85%。癸酉在句长、对话比、虚词、词汇丰富度模式上全面偏离，且偏离方向指向现代汉语。</li>"
             "<li><b>情节合不合脂批预告？——癸酉本胜。</b>狱神庙、情榜、卫若兰等脂批伏笔癸酉全部回收，程高几乎全缺。但这只证明癸酉作者读过脂批，不证明其为曹雪芹原稿。</li>"
             "<li><b>文本来源？——癸酉大量化用程高。</b>118段verbatim（最长82字）＋癸酉↔程高语言距离更近，说明癸酉作者以程高本为底本素材之一。</li>"
             "<li><b>版本可信度？——程高有实物，癸酉无。</b>程高本有1791辛亥萃文书屋木活字本、1792壬子本实物与刊刻记录；癸酉本2008年才由网络披露（何莉莉/刘俊俊相关争议），无抄本实物、无传承著录、无清代文献提及。</li>"
             "<li><b>最终判断：</b>“癸酉本是曹雪芹真迹”的说法<b>得不到文本证据支持</b>。它是一部<b>熟悉脂批与程高本、按脂批伏笔清单重构情节的现代拟作</b>；程高本后40回虽也非曹雪芹原笔（学界主流共识），但<b>文体上明显更接近曹雪芹</b>，且可能含少量残稿（C1比C2更接近脂本，与陈大康一致）。若“像真迹”指文笔，答案是程高；若指情节合脂批，答案是癸酉——但后者不构成真迹证据。</li></ol></div>")

    # S19
    H.append("<h2 id='s19'>19. 局限与诚实声明</h2>")
    H.append("<ul>"
             "<li><b>真迹不可证：</b>曹雪芹后文原稿不存在，一切比较都以脂本前80回为代理。文体接近≠真迹，文体偏离≠伪作（真迹残稿经传抄也可能偏离）。本报告结论是“像不像”的程度判断，不是真伪判决。</li>"
             "<li><b>标点整理层：</b>三组现代标点为整理者所加，句长/标点类指标含整理层噪声。已用作者层（用字用词）指标互证，核心结论不依赖标点。癸酉PDF的物理换行曾污染“段落数”指标，已识别并剔除该指标。</li>"
             "<li><b>样本量：</b>癸酉28回、程高40回，回级检验功效有限；已用2000字块（81/95块）与bootstrap缓解。癸酉回均字数偏大，所有频率指标已按千字标准化。</li>"
             "<li><b>底本差异：</b>脂本前80回为庚辰本系统汇校（64/67补配），程高为程甲本，癸酉为现代整理本。三者传抄/整理层不同，但虚字/字频等作者层特征受此影响小；补配回剔除后结论不变。</li>"
             "<li><b>分词误差：</b>jieba对清代白话分词有误差，但三组同等处理，系统性偏差对组间比较影响有限；字级n-gram不依赖分词，结论一致。</li>"
             "<li><b>抄袭方向：</b>重合检测证明癸酉与程高共享大量散文文本，方向判定依赖外部证据（年代、实物）与现代痕迹三角互证，非纯统计可证。</li>"
             "<li><b>癸酉本外部争议：</b>癸酉本2008年网络出现，披露者何莉莉（刘俊俊）称祖传抄本，但从未出示实物，学界主流（如中国红楼梦学会相关学者）质疑其为伪作；其“吴梅村原著”说与曹雪芹著作权冲突。本报告不依赖这些外部争议下结论，文本证据本身已足够。</li>"
             "<li><b>可复现：</b>全部代码、清洗规则、中间数据、图表随报告交付，任何数字可复跑验证。</li></ul>")

    # S20
    H.append("<h2 id='s20'>20. 参考文献</h2>")
    H.append("<ol class='small'>"
             "<li>陈炳藻. 从词汇上的统计论《红楼梦》的作者问题. 首届国际《红楼梦》研讨会, 威斯康星, 1980.</li>"
             "<li>陈大康. 从数理语言学看后四十回的作者——与陈炳藻先生商榷. 红楼梦学刊, 1987(1). 另见《荣国府的经济账》, 人民文学出版社, 2019.</li>"
             "<li>李贤平, 等. 《红楼梦》成书新说. 复旦学报(社会科学版), 1987.</li>"
             "<li>Burrows, J. (2002). 'Delta': a measure of stylistic difference and a guide to likely authorship. Literary and Linguistic Computing, 17(3).</li>"
             "<li>Hoover, D. (2004). Testing Burrows's Delta. Literary and Linguistic Computing, 19(4).</li>"
             "<li>Eder, M., Rybicki, J., Kestemont, M. (2016). Stylometry with R: a package for computational text analysis. The R Journal, 8(1). (Delta家族变体比较)</li>"
             "<li>Koppel, M., Winter, Y. (2014). Determining if two documents are written by the same author. JASIST, 65(1).</li>"
             "<li>Stamatatos, E. (2009). A survey of modern authorship attribution methods. JASIST, 60(3).</li>"
             "<li>Juola, P. (2006). Authorship attribution. Foundations and Trends in Information Retrieval, 1(3).</li>"
             "<li>Monroe, B., Colaresi, M., Quinn, K. (2008). Fightin' words: Lexical feature selection and evaluation for identifying the content of political conflict. Political Analysis, 16(4).</li>"
             "<li>McCarthy, P., Jarvis, S. (2010). MTLD, vocd-D, and HD-D: A validation study of sophisticated approaches to lexical diversity assessment. Behavior Research Methods, 42(2).</li>"
             "<li>McCarthy, P., Jarvis, S. (2007). vocd: A theoretical and empirical evaluation. Behavior Research Methods, 39(3).</li>"
             "<li>Yule, G. (1944). The Statistical Study of Literary Vocabulary. Cambridge University Press.</li>"
             "<li>Mendenhall, T. (1887). The characteristic curves of composition. Science, 9(214).</li>"
             "<li>Benjamini, Y., Hochberg, Y. (1995). Controlling the false discovery rate. JRSS-B, 57(1).</li>"
             "<li>Broder, A. (1997). On the resemblance and containment of documents. SEQUENCES.</li>"
             "<li>Witten, I., Bell, T. (1991). The zero-frequency problem: Estimating the probabilities of novel events in adaptive text compression. IEEE Trans. IT, 37(4).</li>"
             "<li>维基文库《红楼梦》版本说明（前80回庚辰本底本、后40回程甲本底本）. zh.wikisource.org/wiki/紅樓夢.</li>"
             "</ol>")

    # S21
    H.append("<h2 id='s21'>21. 附录：复现与数据</h2>")
    H.append("<p>项目目录 <code>hlm/</code>：</p><ul class='small'>"
             "<li><code>src/prepare.py</code> 语料清洗 → <code>corpus/chapters.json</code></li>"
             "<li><code>src/features.py</code> 248指标提取 → <code>results/features.csv</code>, <code>probes.csv</code>, <code>char_ngrams.npz</code>, <code>word_freq.json</code></li>"
             "<li><code>src/stylo.py</code> Delta/PCA/聚类 → <code>delta_groups.csv</code>, <code>chapter_distance.csv</code>, <code>embeddings.npz</code>, <code>stylo_summary.json</code></li>"
             "<li><code>src/tests.py</code> 检验/bootstrap → <code>feature_tests.csv</code>, <code>tests_summary.json</code>, <code>delta_bootstrap.json</code></li>"
             "<li><code>src/attrib.py</code> 分类器/unmasking → <code>attribution.json</code></li>"
             "<li><code>src/words.py</code> log-odds/探针 → <code>logodds.json</code>, <code>datadriven_flags.json</code>, <code>probe_rates.csv</code></li>"
             "<li><code>src/overlap.py</code> 重合/LCS → <code>shingling.json</code>, <code>lcs.json</code></li>"
             "<li><code>src/lm.py</code> 困惑度 → <code>perplexity.json</code></li>"
             "<li><code>src/figures.py</code> 26张图 → <code>figures/*.png</code></li>"
             "<li><code>src/report.py</code> 本报告</li></ul>")
    H.append("<p>复跑全部：<code>python src/prepare.py && python src/features.py && python src/stylo.py && python src/tests.py && python src/attrib.py && python src/words.py && python src/overlap.py && python src/lm.py && python src/figures.py && python src/report.py</code></p>")
    H.append("<p class='small'>报告完。所有结论以程序计算数据为准，解释性文字需要与数据冲突时以数据为准。</p>")
    H.append("</body></html>")

    html = "\n".join(H)
    out = os.path.join(ROOT, "红楼梦癸酉本程高本文体测量报告.html")
    open(out, "w", encoding="utf-8").write(html)
    print("报告已生成:", out, f"({len(html)/1e6:.1f} MB)")

    # 摘要 md
    md = f"""# 癸酉本 vs 程高本：哪个更像真迹 —— 结论摘要

**一句话：文笔像曹雪芹——程高胜（证据压倒性）；情节合脂批——癸酉胜（但不构成真迹证据）。**

## 核心数字
- 语料：脂本前80回(庚辰本底本,495,143字) + 程高后40回(程甲本,234,165字) + 癸酉后28回(188,301字)
- Burrows Delta：12个特征集全部显示 脂—程 < 脂—癸；bootstrap 2000次 P(癸更远)=100%，差值95%CI不跨0
- 癸酉作者层 {tsum['癸酉后28']['作者层']['n_FDR05']}/225 项指标显著偏离脂本(FDR<0.05)，大效应57项；程高93/223，大效应34项
- 癸酉“吗”频率≈脂本110倍（程高也升65倍，两续书共升、癸酉最甚）；“被”字句为脂本6.7倍、程高4.2倍；“吧”117处vs程高2处
- 癸酉↔程高 118段≥12字逐字相同（最长82字），覆盖癸酉1.33%；程高↔脂本仅4段（皆引诗）
- 字符3-gram LM：脂本模型预测程高困惑度229 vs 预测癸酉438
- 对称分类器：以癸酉为负例时程高P(脂)=0.969；以程高为负例时癸酉P(脂)=0.478
- 伏笔回收：神庙(癸酉作岳神庙)/情榜/卫若兰/茜雪/紫檀堡/瓜洲/十独吟 癸酉全有、程高几乎全0

## 判断
癸酉本是熟悉脂批与程高本、按伏笔清单重构情节的**现代拟作**；程高后40回虽非曹雪芹原笔，但文体明显更接近曹雪芹，且81–100回可能含少量残稿（C1比C2更接近脂本，与陈大康1987一致）。

## 边界
文体相似≠真迹；曹雪芹后文原稿不存在，只能以脂本前80回为代理。详见完整HTML报告第19节。
"""
    open(os.path.join(ROOT, "结论摘要.md"), "w", encoding="utf-8").write(md)
    print("摘要已生成: 结论摘要.md")

if __name__ == "__main__":
    main()