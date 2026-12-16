# -*- coding: utf-8 -*-
"""三人合卷的卷首、凡例与卷终合案。署名：李若溪（卷一）、熊吉彬（卷二）、王韬雯（卷三·压轴）。"""
import team_data as T
from team_ui import esc

LI_C, XG_C, WANG_C = "#2E5A63", "#B8863B", "#B5342A"


def vol(no, big, title, by, color, desc, nums):
    chips = "".join(f"<span>{k} <b>{v}</b></span>" for k, v in nums)
    return (f"<div class='vol' id='{no}' style='--vc:{color}'>"
            f"<div class='big'>{big}</div><div class='no'>{no.upper()} · {big}</div>"
            f"<h2>{title}</h2><div class='by'>执笔 <b>{by}</b></div>"
            f"<p>{desc}</p><div class='vnums'>{chips}</div></div>")


def header(n_sec, n_fig, n_li, n_xg, n_wang):
    return (
        "<header><div class='wrap'><div class='seal'>三人<br>合卷</div>"
        "<div class='eyebrow'>红楼梦文本挖掘 · 小组合卷</div>"
        "<h1 class='title'>字里行间的<em>指纹</em></h1>"
        "<p class='lede'>一部书，三副眼光。李若溪数谁在说话、谁在流泪、银子流向何处；"
        "熊吉彬把人物连成网，看正文的热闹与脂批的偏爱差在哪里；"
        "王韬雯追问另一半究竟出自谁手。三卷并列，各自成案，末尾合卷。"
        "数字皆由程序算出，尽数摊开，任君核对。</p>"
        f"<div class='chips'><span class='chip'><b>3</b> 人</span>"
        f"<span class='chip'><b>3</b> 卷</span>"
        f"<span class='chip'><b>{n_sec}</b> 节 · 一字不删</span>"
        f"<span class='chip'><b>{n_fig}</b> 张图</span>"
        f"<span class='chip'><b>{n_li}</b>＋<b>{n_xg}</b>＋<b>{n_wang}</b> 节分属三卷</span>"
        "<span class='chip'><b>2</b> 套底本</span></div>"
        "</div></header>")


def person(color, tag, name, volname, nums, desc):
    chips = "".join(f"<div><b>{v}</b>{k}</div>" for k, v in nums)
    return (f"<div class='who' style='--c:{color}'><div class='tag'>{tag}</div>"
            f"<h3>{name}</h3><div class='nums'>{chips}</div>"
            f"<p><b>{volname}</b>　{desc}</p></div>")


def crew(D, n_wang_sec, n_wang_fig):
    sp, te, mo, net = D["sp"], D["te"], D["mo"], D["net"]
    m = sp["hold"]["metrics"]["TFIDF"]
    return ("<div class='wrap'><div class='crew'>"
            + person(LI_C, "卷一 · 众声泪银", "李若溪", "谁在说、谁在哭、钱去哪了",
                     [("节", 13), ("图", 7), ("题留出", sp["hold"]["scored"])],
                     f"说话人识别 {m['top1']*100:.2f}%／前五 {m['top5']*100:.2f}%；"
                     f"眼泪 {te['st']['人物事件数']} 事件、银子 {mo['st']['ledger_items']} 项账目。"
                     "描述统计与模型实验并重，难处照实说。")
            + person(XG_C, "卷二 · 人情网络", "熊吉彬", "正文的网与脂批的网",
                     [("节", 14), ("图", 10), ("人", net["stage"]["n_characters"])],
                     f"{net['stage']['n_events']:,} 条 person 事件、{net['stage']['narrative_edges_book']} 条正文边、"
                     f"{net['stage']['n_comment_units']:,} 条脂批。NCAG 落差、六群共识、守门闸、"
                     "超图与动力学拓展，负结果一并摊开。")
            + person(WANG_C, "卷三 · 续书疑云", "王韬雯", "谁更像曹雪芹",
                     [("节", n_wang_sec), ("图", n_wang_fig), ("回", 148)],
                     "文体测量二十一节＋深度模型十一节：Delta 家族、作者语言模型、探针与微调、"
                     "对比学习、逐层表征、大模型记忆审计。笔性程高胜，故事癸酉胜，真迹之问答案为否。")
            + "</div></div>")


def guide3():
    return ("<div class='wrap'><div class='block'><div class='blockhead'><h2>三卷导读</h2>"
            "<div class='rule'></div></div>"
            "<p class='blocksub'>三卷问的不是同一件事，故不排名次、不合并打分。"
            "先看各卷答了什么，再看卷终合案里它们如何互相印证、互相限制。</p>"
            "<div class='guide'>"
            f"<div style='border-top:4px solid {LI_C}'><div class='n'>壹</div>"
            "<h4>卷一 · 众声泪银</h4>"
            "<p>问：这部书里谁在说话、谁在流泪、银子流向何处？"
            "法：规则抽取＋TF-IDF／BGE／BERT 冻结与微调＋留出集对质；眼泪与银子做事件级判定与描述统计。"
            "答：说话人识别远低于直觉，频次基线几乎全猜宝玉；眼泪与银子可成表，但判定靠 AI 复核，非人工金标。</p></div>"
            f"<div style='border-top:4px solid {XG_C}'><div class='n'>贰</div>"
            "<h4>卷二 · 人情网络</h4>"
            "<p>问：正文里谁跟谁往来，脂批又偏爱谁？两者差在哪里？"
            "法：四类事件建网＋重力零模型校正＋Louvain 共识社群＋置换与自助＋版本守门闸＋超图与 DMD 拓展。"
            "答：两网同向而不重合（核心层 ρ=0.7506），秦可卿在高处、薛姨妈在低处；后四十回网络碎化；"
            "动力学拟合得好却预测不动，负结果照实说。</p></div>"
            f"<div style='border-top:4px solid {WANG_C}'><div class='n'>叁</div>"
            "<h4>卷三 · 续书疑云</h4>"
            "<p>问：癸酉本与程高本，哪个更像雪芹真迹？"
            "法：老派文体测量与机器学习＋深度模型（作者语言模型、探针、微调、对比学习、逐层 CKA、记忆审计）。"
            "答：笔性程高更近脂本，故事癸酉更合脂批，而整段搬用与今人口吻指向癸酉为今人拟作。"
            "真迹之问的答案是：证据不支持。</p></div>"
            "</div></div></div>")


def rules(D):
    c = D["corpus"]["li"]
    net = D["net"]
    rows = [
        ("李若溪", "卷一 · 众声泪银（L1–L13）",
         "说话人识别全流程：抽取、规则归因、章回划分、十八个模型、留出集对质、错题诊断；"
         "眼泪地图：531 候选逐条判定、246 事件、158 场景；银子账本：566 候选→300 复核→209 项账目、23 笔可计金额。",
         "模型实验_v1／眼泪地图／银子账本 三目录，含 CSV、JSON、TSV 与离线 HTML"),
        ("熊吉彬", "卷二 · 人情网络（X1–X14）",
         "正文叙事互动网络与脂批二部关注网络：五套事件层、边权公式、NCAG 主实验与校正置换、"
         "时间粒度、六群共识与桥接、后四十回对照、脂批分层、标注质量三道账、版本守门闸、超图与 MGKS 动力学。",
         "results／wide／relation_model／annotation／continuation 与二十一份报告、五个离线 HTML"),
        ("王韬雯", "卷三 · 续书疑云（S1–S21、D0–D8）",
         "癸酉本与程高本的作者归属：文体指纹、Delta 家族、统计检验与效应量、分类器、Unmasking、"
         "语言模型困惑度、差异词、文本重合、伏笔回收；深度一路的探针、微调、CKA、对比学习、逐层与记忆审计。",
         "本仓库 src／results／figures，GPU 训练与本地全精度计算，全部底数见 D8"),
    ]
    tb = "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c2}</td><td class='small'>{d}</td></tr>"
                 for a, b, c2, d in rows)
    return ("<div class='wrap'><div class='block'><div class='blockhead'><h2>合卷凡例</h2>"
            "<div class='rule'></div></div>"
            "<p class='blocksub'>三卷合为一页，先立规矩，再读数字。凡例六条，条条关系到怎么读。</p>"
            "<div class='key'><b>一 · 两套底本，不可相加。</b>"
            f"卷一与卷二共用维基文库前八十回（庚辰本底本）：{c['n_ch']} 回、{c['n_para']:,} 段、"
            f"{c['chars']:,} 字符、{c['han']:,} 汉字。卷三另用脂本前八十回＋程高本后四十回＋癸酉本后二十八回，"
            "共一百四十八回。两套语料来源与清洗不同，跨卷字数、事件数一律不可直接相加或相比。</div>"
            "<div class='key'><b>二 · 繁简分工。</b>人名、标签、表头转简体以便检索；"
            "引文、批语、原文节选照录繁体，不改一字。本站可见文字不用引号，引文以左线金栏标示。</div>"
            "<div class='key'><b>三 · 口径先于数字。</b>"
            f"卷二有五套事件层（核心规则层 {net['over']['narrative_event_graph']['total_weight']:,}／"
            f"v2 {net['gate2']['event_count']['v2']:,}／v3.0 {net['gate31']['event_count']['v3']:,} person／"
            f"v3.1 {net['stage']['n_events']:,} person／续书统一 v3 规则层），混用即错，详见 X2。"
            f"卷一留出集 {D['sp']['hold']['scored']} 题为已入测试的规则归因候选，"
            "并非全部留出对话，详见 L4。凡引用数字，须连同口径一起引用。</div>"
            "<div class='key'><b>四 · AI 复核不等于人工金标。</b>"
            "卷一留出集与银子账本为 AI 上下文复核，无独立人工签核；"
            "卷二标注参照为同族 LLM，人工回交由单标注者完成（Qoder 辅助），无第二标注者 κ。"
            "三卷皆无公开逐对金标数据集，评判标准自建。这一条是三卷共同的软肋，不藏。</div>"
            "<div class='key'><b>五 · 负结果照实说。</b>"
            "卷一说话人识别的实测远低于口述预期，本站以交付文件为准并列出出入；"
            "卷二 DMD 严格回测三段皆输给训练段均值，CKA 方向不一致处降权列出；"
            "卷三协方差结构一项方向相反，如实列出。凡解说与数字相左，从数字。</div>"
            "<div class='key'><b>六 · 美学统一，内容各自负责。</b>"
            "三卷共用同一套配色、字体、方框与版式；组员原有的离线页面不内嵌、不截图，"
            "其内容与交互一律以本站样式重绘，数据仍取自组员冻结载荷，不重算、不改数。</div>"
            "<div class='tw'><table class='data'><tr><th>署名</th><th>负责</th><th>内容</th><th>交付物</th></tr>"
            + tb + "</table></div>"
            "</div></div>")


def finale(D, S):
    sp, te, mo, net = D["sp"], D["te"], D["mo"], D["net"]
    m = sp["hold"]["metrics"]["TFIDF"]
    e2, cont = net["e2"], net["cont"]
    cmp1 = cont["comparisons"][1]
    rows = [
        ("卷一 · 众声泪银", "谁在说、谁在哭、钱去哪了",
         f"说话人首选 {m['top1']*100:.2f}%、前五 {m['top5']*100:.2f}%（{sp['hold']['scored']} 题）；"
         f"眼泪 {te['st']['人物事件数']} 事件／{te['st']['场景数']} 场景／{te['st']['可定位事件数']} 可上图；"
         f"银子 {mo['st']['ledger_items']} 项、{mo['n_inc']} 笔可计金额",
         "识别之难远超直觉；描述统计可成表，判定须声明复核口径"),
        ("卷二 · 人情网络", "正文的网与脂批的网差在哪里",
         f"核心层 ρ={e2['spearman_N_C_observed']:.4f}（1000 次置换无一更极端）；"
         f"宽 v3.1 六群共识 Q={net['rel']['communities']['relation_strength']['consensus']['modularity']:.4f}；"
         f"后四十回社群 ARI={cmp1['community_ari']:.4f}",
         "落差显著但边界不稳；结构差异不能单独识别作者"),
        ("卷三 · 续书疑云", "癸酉本与程高本哪个更像真迹",
         f"{S['n_delta']}/{S['n_featset']} 套特征笔性同向；"
         f"整段重合 {S['lcs']['癸酉后28|程高后40']['n_matches_ge12']} 段；"
         f"极大效应癸 {S['ts']['癸酉后28']['n_very_large']} 项／程 {S['ts']['程高后40']['n_very_large']} 项",
         "笔性程高胜、故事癸酉胜；真迹之问证据不支持癸酉"),
    ]
    tb = "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td><td class='small'>{d}</td></tr>"
                 for a, b, c, d in rows)
    return ("<div class='wrap' id='finale'><div class='block'>"
            "<div class='blockhead'><h2>卷终合案</h2><div class='rule'></div></div>"
            "<p class='blocksub'>三卷各自成案，此处合起来看：它们互相印证了什么，又互相限制了什么。</p>"
            "<div class='tw'><table class='data'><tr><th>卷</th><th>问</th><th>核心数字</th><th>判词</th></tr>"
            + tb + "</table></div>"
            "<div class='blockhead' style='margin-top:34px'><h2>交叉印证</h2><div class='rule'></div></div>"
            "<div class='verdicts'>"
            f"<div class='vc' style='--c:{XG_C}'><div class='q'>一 · 后四十回不是同一个整体</div>"
            "<div class='win'><div class='medal'>合</div><div><h3>两卷同向</h3>"
            "<span>结构一路与笔性一路</span></div></div>"
            f"<p>卷二从关系结构看：81–120 与 1–80 的社群 ARI 仅 {cmp1['community_ari']:.4f}，"
            f"共同边 {cmp1['n_common_edges']} 条，冲突占比从 1–20 带的 0.0318 跌到 81–100 的 0.0100。"
            "卷三从笔性看：程高本更近脂本，癸酉本露今人口吻。"
            "<b>两卷问的不是同一件事，却都拒绝把后四十回当作一个整体来读</b>——"
            "续书内部有断层，续书之间更有分别。</p></div>"
            f"<div class='vc' style='--c:{LI_C}'><div class='q'>二 · 谁在说，与说给谁</div>"
            "<div class='win'><div class='medal' style='background:#6B7280'>辨</div>"
            "<div><h3>不可横向比</h3><span>两个任务，两种难度</span></div></div>"
            f"<p>卷一判谁在说：首选 {m['top1']*100:.2f}%。卷二判说给谁：v3.1 冻结评估 strict "
            f"{net['ceval']['summary']['strict_accuracy']*100:.2f}%。"
            "后者有上下文与规则可依（上一说话人、明确称呼、回合继承），前者几乎无锚。"
            "<b>两个准确率不可横向相比</b>；而卷二盲审 invalid 18.5% 恰恰说明，"
            "说话人与事件成立性仍是卷一撞上的那堵墙。</p></div>"
            f"<div class='vc' style='--c:{WANG_C}'><div class='q'>三 · 描述统计与建模的分工</div>"
            "<div class='win'><div class='medal' style='background:#B8863B'>承</div>"
            "<div><h3>事件层是共同地基</h3><span>眼泪、银子、四类互动</span></div></div>"
            f"<p>卷一的眼泪 {te['st']['人物事件数']} 事件与银子 {mo['st']['ledger_items']} 项账目，"
            "与卷二的贈予/傳話、幫助/合作两类事件，做的是同一件事：把叙述切成可数的事件。"
            "卷二给这些事件加了权重与零模型（贈予 1.4、幫助 1.8、衝突 1.5、對話 1.0），"
            "卷一则停在判定与描述。<b>前者是后者的自然延伸</b>，"
            "而卷三的文体指纹又建立在同一批汉字之上——三卷共用一个地基：先切事件，再谈数字。</p></div>"
            "</div>"
            "<div class='blockhead' style='margin-top:34px'><h2>共同的方法学教训</h2><div class='rule'></div></div>"
            "<div class='guide'>"
            "<div><div class='n'>壹</div><h4>先立口径</h4><p>五套事件层、两套底本、两种计分框。"
            "口径不先写死，数字便会被误读成互相矛盾。三卷都在正文开头立口径表。</p></div>"
            "<div><div class='n'>贰</div><h4>零模型与守门闸</h4><p>置换、自助、机会校正、版本守门闸——"
            "不是为了显得严谨，而是为了知道哪些结论经得起重抽样，哪些只是噪声。"
            "卷二 v2→v3.1 未过闸，便明说旧群结论不得移植。</p></div>"
            "<div><div class='n'>叁</div><h4>负结果也是结果</h4><p>DMD 三段皆输给均值、CKA 方向相反、"
            "说话人识别远低于预期。把这些写进正文而不是藏进附录，是这一份作业最值钱的部分。</p></div>"
            "</div>"
            "<div class='blockhead' style='margin-top:34px'><h2>共同的局限</h2><div class='rule'></div></div>"
            "<div class='warn'><b>三卷共享的软肋，一次说尽：</b>"
            "① 标注皆无独立人工金标，卷二为单标注者、参照同族 LLM；"
            "② 无公开逐对人物关系或作者归属金标数据集，评判标准自建；"
            "③ 规则抽取不等于专家理解，权重与阈值之后仍可能再优化；"
            "④ 两套语料来源不同，跨卷数字不可相加；"
            "⑤ 雪芹后文原稿从未现世，卷三的一切「像」都只是像前八十回而已；"
            "⑥ 卷二后四十回差异同时含续作者文风与程甲本编辑层，不能单独识别作者。</div>"
            "<div class='blockhead' style='margin-top:34px'><h2>重跑入口</h2><div class='rule'></div></div>"
            "<div class='tw'><table class='data'>"
            "<tr><th>卷</th><th>入口</th><th>说明</th></tr>"
            "<tr><td>卷一</td><td>team/李若溪_众声泪银/模型实验_v1/</td>"
            "<td class='small'>README 与完整留出测试口径.md 载明划分种子 20261116、计分框与复核声明；"
            "眼泪地图与银子账本各有抽取统计与判定明细。</td></tr>"
            "<tr><td>卷二</td><td>team/熊吉彬_人情网络/scripts/</td>"
            "<td class='small'>二十一份报告与 results／wide 下全部 JSON、CSV；"
            "守门闸、置换、自助、Mantel 的种子与次数皆在文件内。</td></tr>"
            "<tr><td>卷三</td><td>src/full_report.py（本仓库）</td>"
            "<td class='small'>python src/full_report.py 一键重绘全部图表并重生本页；"
            "重跑法子详见 S21 与 D7，全部底数见 D8。</td></tr>"
            "</table></div>"
            "</div></div>")