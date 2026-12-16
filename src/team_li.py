# -*- coding: utf-8 -*-
"""卷一 · 李若溪《众声与泪银》：猜说话人、眼泪地图、银子账本。
正文与数字全部由 team_data 现读；交互台以本站样式重绘，不嵌组员原页。"""
import os, csv, collections
import team_data as T
from team_ui import esc, jdump
from report import img
from deep_report import tbl

QUIP = {
    "l1": "这一卷不问笔性，问三件更贴地的事：这句话是谁说的、这滴泪落在哪里、这笔钱花向何处。",
    "l2": "三人共用同一部底本。先把字数、回数、配入的回目说清楚，后面的比较才站得住。",
    "l3": "引号里的话未必是对白，是对白未必找得到说话人。链路每一步都留下被舍去的数目。",
    "l4": "十八条路一条条试过：浅的深的、冻的放的、单路的融合的。表里不留情面。",
    "l5": "留出五百八十八条，只算一次。命中多少、错给谁、区间多宽，一并摊开。",
    "l6": "模型有个脾气：拿不准就把话算给宝玉。这一节把这个黑洞量给你看。",
    "l7": "五百八十八条逐题摆开：真值是谁、三路模型各自的前五名是谁，中没中一眼可见。",
    "l8": "哭字命中五百三十一处，逐处回原文判定，最后留下二百四十六条人物落泪事件。",
    "l9": "谁哭得最多、哪一回最凶、哭在何处、为何而哭。描述统计，不做因果。",
    "l10": "十八个示意节点按小说空间分三组。点地点、筛人物章回，引文与原文索引就在下面。",
    "l11": "钱字命中五百六十六处，规则舍去二百六十六，复核三百零一处，立账二百零九项。",
    "l12": "只有二十三笔能核到确切金额：一千九百六十三两六钱白银，另加铜钱。不是全府总支出。",
    "l13": "把这一卷的边界说尽：复核是 AI 做的，地图是示意不是地理，账本不是全府的账。",
}
ALIAS = {
    "l1": "这一卷问什么", "l2": "同一部底本", "l3": "从引号到对白", "l4": "十八条路",
    "l5": "留出五百八十八", "l6": "宝玉黑洞", "l7": "逐题对照台", "l8": "泪痕的链路",
    "l9": "谁在哭，哪回最凶", "l10": "泪痕示意图", "l11": "银钱的链路与十三类",
    "l12": "二十三笔可核金额", "l13": "这一卷的边界",
}


def _trial():
    return T.jload(os.path.join(T.TE, "抽取与试标统计.json"))


def _verdict():
    p = os.path.join(T.MO, "支出金额判定.tsv")
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def _sweep_max():
    out = {}
    for f, lab in (("优化参数_tfidf.csv", "TF-IDF"), ("优化参数_bge.csv", "BGE")):
        rows = T.crows(os.path.join(T.SP, "模型实验_v1", f))
        out[lab] = (len(rows), max(float(r["top5"]) for r in rows))
    return out


# ---------------------------------------------------------------- 交互台一：泪痕
def tears_lab(te):
    data = dict(events=te["events"], groups=te["groups"],
                n_scenes=te["n_scenes"], n_mapped=te["n_mapped"])
    js = """
(function(){
  var D=JSON.parse(document.getElementById('tm-data').textContent);
  var GC={'园内':'#2E5A63','府中及近处':'#B8863B','府外':'#B5342A'};
  var box=document.getElementById('tm-groups'),list=document.getElementById('tm-list');
  var selNode=null,selWho='',selCh='';
  var cnt={};D.events.forEach(function(e){if(e.node)cnt[e.node]=(cnt[e.node]||0)+1;});
  var unmapped=D.events.filter(function(e){return !e.node;}).length;
  function nodeBtn(g,n){
    var b=document.createElement('button');b.className='tm-node'+(cnt[n]?'':' zero');
    b.innerHTML=esc(n)+'<i>'+(cnt[n]||0)+'</i>';
    b.onclick=function(){selNode=(selNode===n?null:n);paint();};
    b.dataset.node=n;return b;
  }
  Object.keys(D.groups).forEach(function(g){
    var d=document.createElement('div');d.className='tm-g';d.style.setProperty('--gc',GC[g]);
    d.innerHTML='<h5>'+esc(g)+'</h5>';
    var w=document.createElement('div');w.className='tm-nodes';
    D.groups[g].forEach(function(n){w.appendChild(nodeBtn(g,n));});
    d.appendChild(w);box.appendChild(d);
  });
  var ub=document.createElement('button');ub.className='tm-node';ub.style.setProperty('--gc','#6B7280');
  ub.innerHTML='未上图（无示意节点）<i>'+unmapped+'</i>';
  ub.onclick=function(){selNode=(selNode==='__none__'?null:'__none__');paint();};
  ub.dataset.node='__none__';
  document.getElementById('tm-unmapped').appendChild(ub);
  var whoSel=document.getElementById('tm-who'),chSel=document.getElementById('tm-ch');
  var whos=Array.from(new Set(D.events.map(function(e){return e.who;}))).sort();
  whos.forEach(function(w){var o=document.createElement('option');o.value=w;o.textContent=w;whoSel.appendChild(o);});
  for(var c=1;c<=80;c++){var o=document.createElement('option');o.value=c;o.textContent='第'+c+'回';chSel.appendChild(o);}
  whoSel.onchange=function(){selWho=this.value;paint();};
  chSel.onchange=function(){selCh=this.value;paint();};
  document.getElementById('tm-reset').onclick=function(){selNode=null;selWho='';selCh='';whoSel.value='';chSel.value='';paint();};
  function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/[「」『』“”‘’]/g,'');}
  function paint(){
    box.querySelectorAll('.tm-node').forEach(function(b){b.classList.toggle('on',b.dataset.node===selNode);});
    var evs=D.events.filter(function(e){
      if(selNode==='__none__'&&e.node)return false;
      if(selNode&&selNode!=='__none__'&&e.node!==selNode)return false;
      if(selWho&&e.who!==selWho)return false;
      if(selCh&&e.ch!==+selCh)return false;
      return true;});
    document.getElementById('tm-count').textContent=evs.length;
    if(!evs.length){list.innerHTML='<div class="tm-empty">这一筛法下没有事件。换个地点或章回试试。</div>';return;}
    list.innerHTML=evs.map(function(e){
      return '<div class="tm-ev"><div class="top"><span class="ch">第'+e.ch+'回</span>'
        +'<span class="who">'+esc(e.who)+'</span>'
        +'<span class="tag">'+esc(e.node||'未上图')+'</span>'
        +'<span class="tag">'+esc(e.place)+'</span>'
        +'<span class="tag">'+esc(e.cause)+'</span></div>'
        +'<p class="judge">'+esc(e.judge)+'</p>'
        +'<p class="quote">'+esc(e.quote)+'</p>'
        +'<p class="src">事件 '+esc(e.id)+' ｜ 场景 '+esc(e.scene)+' ｜ 原文索引 '+esc(e.src)+'</p></div>';
    }).join('');
  }
  paint();
})();
"""
    return (
        "<div class='lab' id='lab-tears'>"
        "<div class='lab-head'><h4>泪痕示意图 · 交互台</h4>"
        "<span class='hint'>点地点按钮筛选，或用人物／章回下拉。计数随筛选实时变化；引文照录底本繁体。</span></div>"
        f"<div class='lab-stat'><span><b>{len(te['events'])}</b> 人物事件</span>"
        f"<span><b>{te['n_scenes']}</b> 场景</span>"
        f"<span><b>{te['n_mapped']}</b> 可上图</span>"
        f"<span><b>{te['n_nodes']}</b> 示意节点</span>"
        f"<span>当前筛出 <b id='tm-count'>0</b> 条</span></div>"
        "<div class='lab-ctl'><label>人物</label><select id='tm-who'><option value=''>全部人物</option></select>"
        "<label>章回</label><select id='tm-ch'><option value=''>全部章回</option></select>"
        "<button id='tm-reset'>重置</button></div>"
        "<div class='lab-body'><div class='tm-groups' id='tm-groups'></div>"
        "<div class='tm-nodes' id='tm-unmapped' style='margin-top:12px'></div>"
        "<div class='tm-list' id='tm-list'></div></div>"
        "<div class='lab-note'>地点为小说空间示意分组，不代表方向、距离或建筑布局；"
        "未上图事件仍保留在列表中。判定与引文出自组员逐处复核表，AI 复核不等于全文无漏检。</div>"
        f"<script type='application/json' id='tm-data'>{jdump(data)}</script>"
        f"<script>{js}</script></div>")


# ---------------------------------------------------------------- 交互台二：逐题
def speaker_lab(sp):
    data = dict(items=sp["pred"], metrics=sp["hold"]["metrics"], scored=sp["hold"]["scored"])
    js = """
(function(){
  var D=JSON.parse(document.getElementById('sp-data').textContent);
  var PAGE=40,page=0,filtered=D.items;
  var chSel=document.getElementById('sp-ch'),whoSel=document.getElementById('sp-who'),
      onlyWrong=document.getElementById('sp-wrong'),q=document.getElementById('sp-q');
  var chs=Array.from(new Set(D.items.map(function(e){return e.ch;}))).sort(function(a,b){return a-b;});
  chs.forEach(function(c){var o=document.createElement('option');o.value=c;o.textContent='第'+c+'回';chSel.appendChild(o);});
  var whos=Array.from(new Set(D.items.map(function(e){return e.who;}))).sort();
  whos.forEach(function(w){var o=document.createElement('option');o.value=w;o.textContent=w;whoSel.appendChild(o);});
  function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/[「」『』“”‘’]/g,'');}
  function apply(){
    filtered=D.items.filter(function(e){
      if(chSel.value&&e.ch!==+chSel.value)return false;
      if(whoSel.value&&e.who!==whoSel.value)return false;
      if(onlyWrong.checked&&e.tfidf[0]===e.who)return false;
      if(q.value&&e.text.indexOf(q.value)<0&&e.id.indexOf(q.value)<0)return false;
      return true;});
    page=0;paint();
  }
  [chSel,whoSel].forEach(function(s){s.onchange=apply;});
  onlyWrong.onchange=apply;q.oninput=apply;
  document.getElementById('sp-reset').onclick=function(){chSel.value='';whoSel.value='';q.value='';onlyWrong.checked=false;apply();};
  document.getElementById('sp-prev').onclick=function(){if(page>0){page--;paint();}};
  document.getElementById('sp-next').onclick=function(){if((page+1)*PAGE<filtered.length){page++;paint();}};
  function chips(arr,who){
    return arr.map(function(n,i){
      var c='sp-chip'+(i===0?' r1':'')+(n===who?' hit':'');
      return '<span class="'+c+'">'+(i+1)+'·'+esc(n)+'</span>';}).join('');
  }
  function paint(){
    var n=filtered.length,pages=Math.max(1,Math.ceil(n/PAGE));
    if(page>=pages)page=pages-1;
    var slice=filtered.slice(page*PAGE,(page+1)*PAGE);
    document.getElementById('sp-count').textContent=n;
    document.getElementById('sp-page').textContent='第 '+(page+1)+' / '+pages+' 页';
    document.getElementById('sp-prev').disabled=page===0;
    document.getElementById('sp-next').disabled=(page+1)*PAGE>=n;
    document.getElementById('sp-list').innerHTML=slice.map(function(e){
      var ok=e.tfidf[0]===e.who;
      var in5=e.tfidf.indexOf(e.who)>=0;
      return '<div class="sp-item"><div class="top"><span class="ch">第'+e.ch+'回</span>'
        +'<span class="truth">真值 '+esc(e.who)+'</span>'
        +'<span class="'+(ok?'ok':'no')+'">TF-IDF 首选'+(ok?'中':'错')+'</span>'
        +'<span class="'+(in5?'ok':'no')+'">前五'+(in5?'含真值':'不含')+'</span>'
        +'<span>'+esc(e.id)+'</span></div>'
        +'<p class="text">'+esc(e.text)+'</p>'
        +'<div class="sp-row"><span class="mn">频次基线</span><span class="sp-chips">'+chips(e.freq,e.who)+'</span></div>'
        +'<div class="sp-row"><span class="mn">TF-IDF＋LR</span><span class="sp-chips">'+chips(e.tfidf,e.who)+'</span></div>'
        +'<div class="sp-row"><span class="mn">＋常用表达</span><span class="sp-chips">'+chips(e.expr,e.who)+'</span></div></div>';
    }).join('')||'<div class="tm-empty">这一筛法下没有题目。</div>';
  }
  apply();
})();
"""
    m = sp["hold"]["metrics"]["TFIDF"]
    return (
        "<div class='lab' id='lab-speaker'>"
        "<div class='lab-head'><h4>说话人逐题对照台</h4>"
        "<span class='hint'>留出计分题全数在此。真值朱砂标出；三路模型各自前五名，命中真值者黛青填底，首选命中者朱砂填底。</span></div>"
        f"<div class='lab-stat'><span>计分 <b>{sp['hold']['scored']}</b> 条</span>"
        f"<span>TF-IDF Top-1 <b>{m['top1']*100:.2f}%</b></span>"
        f"<span>Top-5 <b>{m['top5']*100:.2f}%</b></span>"
        f"<span>首选宝玉 <b>{m['baoyu_guesses']}</b> 次</span>"
        f"<span>当前筛出 <b id='sp-count'>0</b> 条</span></div>"
        "<div class='lab-ctl'><label>章回</label><select id='sp-ch'><option value=''>全部</option></select>"
        "<label>真值人物</label><select id='sp-who'><option value=''>全部</option></select>"
        "<label><input type='checkbox' id='sp-wrong'/> 只看 TF-IDF 首选错判</label>"
        "<input type='text' id='sp-q' placeholder='搜原文或题号…'/>"
        "<button id='sp-reset'>重置</button></div>"
        "<div class='lab-body'><div id='sp-list'></div></div>"
        "<div class='sp-pager'><button id='sp-prev'>上一页</button><span id='sp-page'></span>"
        "<button id='sp-next'>下一页</button></div>"
        "<div class='lab-note'>对白照录底本繁体；模型输入只有对白本身，不含上下文。"
        "真值标签经 AI 读上下文复核，未经组内独立人工签字。</div>"
        f"<script type='application/json' id='sp-data'>{jdump(data)}</script>"
        f"<script>{js}</script></div>")


# ---------------------------------------------------------------- 正文
def body(D):
    sp, te, mo, cp = D["sp"], D["te"], D["mo"], D["corpus"]["li"]
    ex, ru, v2, v3, split = sp["extract"], sp["rule"], sp["v2"], sp["v3"], sp["split"]
    hold, diag = sp["hold"], sp["diag"]
    trial, verdict, sweep = _trial(), _verdict(), _sweep_max()
    H = []

    H.append("<h2 id='l1'>L1. 这一卷问什么</h2>"
             "<p>卷三问的是笔性：后半部书出自谁手。这一卷把问题放低三寸，问三件贴地的事——</p>"
             "<ul><li><b>众声</b>：一句对白，究竟是谁说的？不喂上下文，只凭话本身，机器能认出几分。</li>"
             "<li><b>泪痕</b>：前八十回里谁在哭、哭了几回、哭在何处、为何而哭。把泪一处一处拾起来。</li>"
             "<li><b>银钱</b>：钱都花在哪里。把书里提到银钱的地方立成账，分清已付、拟付、常例与估价。</li></ul>"
             "<p>三件事共用一条方法：<b>规则先抽，逐处回原文判定，再统计</b>。"
             "规则负责不漏，判定负责不错；被舍去的候选一律留表备查，不悄悄扔掉。</p>"
             "<div class='key'>这一卷的结论先说：说话人识别在留出集上 Top-1 只有 "
             f"{hold['metrics']['TFIDF']['top1']*100:.2f}%，Top-5 {hold['metrics']['TFIDF']['top5']*100:.2f}%，"
             "远低于口耳相传的乐观数字；泪痕与银钱是描述统计，做得干净，但不承担因果推断。</div>")

    H.append("<h2 id='l2'>L2. 同一部底本</h2>"
             f"<p>三卷共用同一部前八十回：维基文库《紅樓夢》以庚辰本为底本的繁体正文。"
             f"实测 <b>{cp['n_ch']}</b> 回、<b>{cp['n_para']:,}</b> 段、"
             f"<b>{cp['chars']:,}</b> 字符、其中汉字 <b>{cp['han']:,}</b> 个。"
             f"组员 jsonl 自带的 n_chars 字段合计 {cp['n_chars_field']:,}，"
             "比实测字符多出的是校注与批语行，统计正文时不并入。</p>"
             "<p>两处配入须点名：第 5 回与第 67 回为配入文本（第 67 回以列藏本配入、无脂批）。"
             "凡涉及这两回的统计，皆照实保留并在表中标出，不假装底本完好。</p>"
             "<p>本站人名与标签一律转简体以便排印；<b>原文引文照录底本繁体</b>，一字不改。"
             "卷三另有程高后四十回与癸酉后二十八回，合一百四十八回，那是另一把尺，见卷三 S2。</p>")

    t = ex["totals"]
    H.append("<h2 id='l3'>L3. 从引号到对白</h2>"
             f"<p>规则扫全书引号，得候选 <b>{t['candidates']:,}</b> 处；其中引号异常 "
             f"<b>{t['anomalies']}</b> 处、可疑候选 <b>{t['suspect_candidates']}</b> 处、"
             f"跳过批语段 <b>{t['skipped_comment_paragraphs']}</b> 处。候选先过三道规则分类：</p>"
             + tbl([{"类别": k, "条数": v} for k, v in ru["classes"].items()], ["类别", "条数"])
             + f"<p>规则能直接点名说话人的有 <b>{ru['named_candidates']:,}</b> 处"
             f"（explicit_subject {ru['rules']['explicit_subject']:,}）；其余靠线索推断或存疑。"
             f"随后两轮补标：v2 补 <b>{v2['added']}</b> 条（末句主语、明确说话或受话、主语带动作），"
             f"v3 再补 <b>{v3['added']}</b> 条（同轮延续、点名说话带动作）。</p>"
             f"<p>入模候选 <b>{split['candidates']:,}</b> 条，另排除 <b>{split['excluded']}</b> 条"
             "（跨章回重复的归一化文本等）。类别门槛：至少 30 条候选且见于至少 8 回，得 "
             f"<b>{split['classes']}</b> 类。划分按<b>章回</b>而非按条：种子 {split['seed']}，"
             f"训练 {sp['n_train']} 回 {split['counts']['train']:,} 条、验证 {sp['n_dev']} 回 "
             f"{split['counts']['dev']} 条、测试 {sp['n_test']} 回 {split['counts']['test']} 条。"
             "按章回切，是为了不让同一回里相邻的对白既训又测。</p>"
             "<div class='warn'>输入只有对白本身。上下文前后各不超过一百字，只供复核时读，不喂模型。"
             "所以这一卷量的是「凭话认人」，不是「凭情节认人」。</div>")

    rows = [{"模型": m["模型"], "Macro-F1": f"{m['macro_f1']:.4f}",
             "Top-1": f"{m['top1']*100:.2f}%", "Top-5": f"{m['top5']*100:.2f}%",
             "备注": m["备注"], "出处": m["来源"]} for m in sp["models"]]
    H.append("<h2 id='l4'>L4. 十八条路</h2>"
             "<p>验证集四百二十五条上，十八条路各跑一遍。选参以 Macro-F1 为主、Top-1 为辅，"
             "两种选法各留一行，不挑好看的报。</p>"
             + tbl(rows, ["模型", "Macro-F1", "Top-1", "Top-5", "备注", "出处"])
             + img("t01_models.png", "十八条路的 Top-1 与 Top-5。朱砂虚线是 22 类随机猜测的 4.55%。")
             + "<p>读法有三：其一，<b>频次基线（一律猜宝玉）Top-1 已有 25.65%</b>，"
             "任何模型若 Top-1 不及它，便是没学到东西；其二，深度模型并未碾压浅层——"
             "BERT12 冻结、顶部两层微调、RBT3、LoRA 的 Top-1 都在 16–26% 之间徘徊；"
             "其三，三路融合的 Macro-F1 最高（0.1317），但 Top-1 仍不及温和加权的 TF-IDF。"
             "<b>融合分数不曾做概率校准</b>，SVM 的排序值是决策分数而非概率。</p>")

    m = hold["metrics"]
    ci = hold["chapter_bootstrap_95pct_top1_difference"]
    H.append("<h2 id='l5'>L5. 留出五百八十八</h2>"
             f"<p>测试章回共 {hold['candidates']} 条候选，经 AI 读上下文复核，"
             f"排除联合发言 {hold['exclusions']['joint']} 条，计分 <b>{hold['scored']}</b> 条。"
             "口径须说尽：这是<b>既定测试章回中规则已归属的候选</b>，不是这些章回的全部对白，"
             "也不是全书所有人物；复核未经组内独立人工签字。</p>"
             + tbl([{"模型": k, "Top-1 命中": f"{v['top1_hits']}/{hold['scored']}",
                     "Top-1": f"{v['top1']*100:.2f}%", "Top-5 命中": f"{v['top5_hits']}/{hold['scored']}",
                     "Top-5": f"{v['top5']*100:.2f}%", "Macro-F1": f"{v['macro_f1']:.4f}",
                     "首选宝玉": v["baoyu_guesses"]} for k, v in m.items()],
                   ["模型", "Top-1 命中", "Top-1", "Top-5 命中", "Top-5", "Macro-F1", "首选宝玉"])
             + img("t02_holdout.png", "左：留出集三种猜法。右：逐人物 Top-5 命中率，朱砂者首选命中不足一成。")
             + f"<p>配置 B（加 28 维常用表达）对配置 A 仅 +2/−0 条；按章回成组重抽样的 Top-1 差值 "
             f"95% 区间为 [{ci[0]*100:.2f}, {ci[1]*100:.2f}] 个百分点，逐题配对精确检验 p="
             f"{hold['paired_itemwise_exact_p']}。<b>区间贴着零，改善谈不上显著。</b></p>"
             + tbl([{"人物": p["人物"], "题数": p["n"],
                     "频次 Top-1": p["频次top1"], "频次 Top-5": p["频次top5"],
                     "TF-IDF Top-1": p["tfidf_top1"], "TF-IDF Top-5": p["tfidf_top5"],
                     "＋表达 Top-1": p["表达top1"], "＋表达 Top-5": p["表达top5"]}
                    for p in sp["person"]],
                   ["人物", "题数", "频次 Top-1", "频次 Top-5", "TF-IDF Top-1", "TF-IDF Top-5",
                    "＋表达 Top-1", "＋表达 Top-5"])
             + "<p>宝玉九十一题全中前五、凤姐八十一题中七十六，而黛玉三十题只中一题首选、"
             "探春二十三题首选全错。晴雯、李纨、王夫人、茗烟等十类首选与前五皆零。"
             "<b>模型认得的只是几个话多的人。</b></p>")

    o = diag["overall"]
    H.append("<h2 id='l6'>L6. 宝玉黑洞</h2>"
             f"<p>验证集 {o['n']} 题中真值为宝玉的有 "
             f"{round(sp['base']['majority']['top1']*o['n'])} 题，模型却把 <b>{diag['majority_predicted']}</b> 题的"
             f"第一名给了他；其中 179 题错，占全部 290 道错题的 61.72%。"
             f"22 类里只有 9 类曾排第一、8 类有首选命中。留出集上首选宝玉仍有 "
             f"{m['TFIDF']['baoyu_guesses']} 次（共 {hold['scored']} 题）。</p>"
             + img("t03_baoyu.png", "左：真实宝玉条数与模型首选宝玉条数之对照。右：错题流向宝玉的前十来源。")
             + tbl([{"真值": a, "误判为宝玉": n} for (a, p), n in
                    sorted([(k, v) for k, v in sp["flow"].items() if k[1] == "贾宝玉" and k[0] != "贾宝玉"],
                           key=lambda kv: -kv[1])[:10]], ["真值", "误判为宝玉"])
             + "<p>句长分档也看一眼：最短组（&lt;10 汉字）Top-1 36.99%，但同切片只猜宝玉已有 34.25%；"
             "最长组（≥30 汉字）30.43% 对 15.94%。<b>短句的高命中，大半是基线抬起来的</b>，"
             "不据此断定长度的因果效果，也不删短句。</p>"
             "<p>标签本身也查过：固定种子 4101，按句长三档各抽 6 条错题共 18 条，逐条回正文定位核对，"
             "18 条说话人标签都与原文相符。样本小且分层，不是全体标签错误率的估计。</p>"
             "<div class='warn'><b>口述与交付的出入，照实记在这里。</b>组内口述曾称「准确率稳定在五成上下、"
             "改为概率化输出后 Top-5 约七成」。交付文件中找不到这两个数字的依据：验证集参数扫描 "
             f"{sweep['TF-IDF'][0]} 组里 Top-5 最高仅 {sweep['TF-IDF'][1]*100:.2f}%，"
             f"BGE {sweep['BGE'][0]} 组最高 {sweep['BGE'][1]*100:.2f}%；留出集 Top-5 为 "
             f"{m['TFIDF']['top5']*100:.2f}%。README 明言逻辑回归概率未单独验证校准、SVM 排序值不是概率；"
             "包内 index.html 是十二道人工选题的早期原型，无模型、无概率，页脚自述未用于训练或评估。"
             "若另有概率化新版结果，须以新版文件为准刷新本节；在此之前，本站只认交付文件里的数字。</div>")

    H.append("<h2 id='l7'>L7. 逐题对照台</h2>"
             "<p>五百八十八条计分题全数摆开，不抽样。每题给出真值与三路模型各自的前五名；"
             "可按章回、真值人物筛选，或只看错判、搜原文。看中一题，便知模型在哪一字上走了眼。</p>"
             + speaker_lab(sp))

    st = te["st"]
    H.append("<h2 id='l8'>L8. 泪痕的链路</h2>"
             f"<p>正则扫「哭淚泪泣」与抽噎、呜咽、哽咽一类词，每命中取前后各一百字。"
             f"八十回中 <b>{trial['chapters_with_candidates']}</b> 回有命中，共候选 <b>{st['候选数']}</b> 处，"
             f"<b>逐处回原文判定，待复核 {st['待复核']}</b>。判定为真实人物落泪证据的 "
             f"<b>{st['候选判定']['event_evidence']}</b> 处，归并为 <b>{st['人物事件数']}</b> 条人物事件、"
             f"<b>{st['场景数']}</b> 个场景；其中 <b>{st['可定位事件数']}</b> 条能落到示意节点，"
             f"用了 <b>{st['已用节点数']}</b> 个节点。</p>"
             + tbl([{"判定": k, "处数": v} for k, v in
                    sorted(st["候选判定"].items(), key=lambda kv: -kv[1])], ["判定", "处数"])
             + "<p>被舍去的都不是「没哭」：诗句里的哭（37）、未实现的哭（21）、假哭（18）、"
             "泛论（18）、转述（12）……各归各类，留表备查。三回试标（29、30、34）先行："
             f"{trial['reviewed']} 处命中判得 {trial['pilot_status']['event_evidence']} 处证据、"
             f"{trial['pilot_events']} 条事件、{trial['pilot_scenes']} 个场景、"
             f"{trial['plottable_pilot_events']} 条可上图，口径与全量一致。</p>")

    H.append("<h2 id='l9'>L9. 谁在哭，哪回最凶</h2>"
             + img("t04_tears.png", "左：逐回泪痕。右：落泪最多的人物前十二。")
             + img("t05_tears_cause.png", "左：原因类别前十。右：示意节点前十。")
             + "<p>宝玉三十一、黛玉二十九居首；袭人十四、贾母十三、王夫人十二紧随。"
             "章回峰值在第六十九回（十五事件），其次十八回（十四）、五十七回（十三）——"
             "尤二姐之死、元妃省亲前后的悲喜、慧紫鹃情辞试忙玉，都在高处。"
             "地点以怡红院三十一居首，潇湘馆十六、尤二姐房中十一。"
             "原因以丧亲与哭灵十、省亲重逢九、争执与委屈九为多。</p>"
             + tbl([{"维度": r["维度"], "名称": r["名称"], "人物事件数": r["人物事件数"]}
                    for r in te["cls"]], ["维度", "名称", "人物事件数"])
             + "<p class='small'>此表为组员分类统计原表照录：地点、人物、章回、原因四个维度的前列名次。"
             "描述统计而已，不做「谁更伤心」的比较级结论。</p>")

    H.append("<h2 id='l10'>L10. 泪痕示意图</h2>"
             "<p>组员原页是一张按钮式示意图。本站只取它的内容与交互，样式重绘：十八个节点按小说空间分"
             "园内、府中及近处、府外三组，点地点即筛事件，人物与章回可再叠筛；每条事件附情节判断、"
             "短引文与原文索引（回-段-字符偏移）。</p>"
             + tears_lab(te))

    exm, stm = mo["ex"], mo["st"]
    H.append("<h2 id='l11'>L11. 银钱的链路与十三类</h2>"
             f"<p>正则扫中文与阿拉伯数字加「來、多、餘、有零」一类修饰，再跟兩錢文吊串貫分厘等单位；"
             f"币种靠紧邻的銀金銅錢线索判定，<b>不跨币种折算</b>（一两＝十钱只在银钱内部用）。"
             f"原始命中 <b>{exm['raw_pattern_hits']}</b> 处，规则排除 <b>{exm['excluded']}</b> 处，"
             f"留候选 <b>{exm['candidates']}</b> 处（{exm['chapters_in_input']} 回中 "
             f"{len([c for c,v in exm['by_chapter'].items() if v])} 回有候选）；"
             f"explicit {exm['by_status']['explicit']}、contextual {exm['by_status']['contextual']}、"
             f"待查 {exm['by_status']['review']}。复核三百零一处（三百候选＋找回第 39 回螃蟹单价一处）："
             f"金额 {stm['review_counts']['money']}、非金额 {stm['review_counts']['non_money']}、"
             f"截断待查 {stm['review_counts']['unresolved']}。归并重复提及 {stm['grouped_repeated_mentions']} 组后，"
             f"立账 <b>{stm['ledger_items']}</b> 项、<b>13</b> 类用途。</p>"
             + img("t06_ledger.png", "左：十三类用途的事项数，朱砂者有可核金额。右：账的状态分布。")
             + tbl([{"用途大类": r["用途大类"], "事项数": r["事项数"], "占比": r["占全部事项比例"],
                     "已付或已收": r["已付或已收"], "索要约定拟付": r["索要、约定或拟付"],
                     "常例或定额": r["常例或定额"], "估价或报价": r["估价或报价"],
                     "借贷或欠款": r["借贷或欠款"], "余额或小计": r["余额或小计"], "其他": r["其他状态"]}
                    for r in mo["purpose"]],
                   ["用途大类", "事项数", "占比", "已付或已收", "索要约定拟付", "常例或定额",
                    "估价或报价", "借贷或欠款", "余额或小计", "其他"])
             + "<p>丧葬与祭祀四十三项居首（20.57%），月钱与份例三十六项次之。"
             "<b>占比是事项条数占比，不是金额占比</b>——月钱条数多而单笔小，丧葬条数少而单笔大，"
             "下一节见金额。状态上已付或已收六十八、拟付五十七、常例三十二：书里说的钱，大半还没落地。</p>")

    H.append("<h2 id='l12'>L12. 二十三笔可核金额</h2>"
             f"<p>二百零九项中，能核到确切金额且口径干净的只 <b>{mo['n_inc']}</b> 项："
             f"白银 <b>{mo['silver']:,.1f} 两</b>，另铜钱 <b>{mo['cash']:,} 枚</b>、1 吊、2 串。"
             "其余或为约数、或为转拨、或为来款、或币种不明，一律不入合计。判定表七十二行照录：</p>"
             + tbl([{"口径": k, "行数": v} for k, v in
                    collections.Counter(r["口径"] for r in verdict).most_common()], ["口径", "行数"])
             + img("t07_money.png", "可核白银按用途分布。丧葬祭祀九百三十两居首，婚姻雇买八百两次之。")
             + tbl([{"事项ID": r["事项ID"], "回": r["章回"], "用途": r["用途"], "具体": r["具体用途"],
                     "原文金额": r["原文金额"], "状态": r["原账状态"], "给出方": r["给出方"],
                     "银两": r["银两"], "铜钱枚": r["铜钱枚"], "吊": r["铜钱吊"], "串": r["铜钱串"]}
                    for r in mo["inc"]],
                   ["事项ID", "回", "用途", "具体", "原文金额", "状态", "给出方", "银两", "铜钱枚", "吊", "串"])
             + "<p>最大几笔：四十七回贾赦八百两买嫣红；六十四回宁国府出殡已付五百两"
             "（不含总额与未付六百一十两）；五十五回旧账迁柩一百两、购地六十两、外头两人各四十、家里两人各二十；"
             "四十二回王夫人给刘姥姥两包合计一百两；六十九回贾赦赏贾琏一百两。</p>"
             "<p>原文例句照录：六回「這是二十兩銀子，暫且給這孩子做件冬衣罷」（另有一吊车资）；"
             "四十七回「終久費了八百兩銀子買了一個十七歲的女孩子來，名喚嫣紅」；"
             "五十五回「兩個家里的賞過皆二十兩，兩個外頭的皆賞過四十兩」。</p>"
             "<div class='warn'><b>这不是贾府的总支出。</b>不是全府、不是全期、不是全书；"
             "空白不等于零支出，未提及不等于没花。它只是一份「书里明写、且能核到数」的账。</div>")

    H.append("<h2 id='l13'>L13. 这一卷的边界</h2>"
             "<ul>"
             "<li><b>复核是 AI 做的。</b>说话人留出标签、泪痕判定、银钱判定皆为 AI 读上下文复核，"
             "未经组内独立人工签字；不等同于人工验收，也不保证关键词抽取覆盖全文。</li>"
             "<li><b>近重复未系统清除。</b>说话人候选中跨章回重复已排除 22 条，但同回近重复未系统清理，"
             "命中率可能被熟句抬高。</li>"
             "<li><b>概率未校准。</b>逻辑回归概率与融合分数都未做校准验证；本站不报任何「概率化输出」的成绩。</li>"
             "<li><b>地图是示意。</b>节点按小说空间分组，不代表方向、距离或建筑布局；103 条事件未上图，仍保留在表内。</li>"
             "<li><b>账本不是全府账。</b>不跨币种折算；约数、转拨、来款不入合计；空白≠零支出。</li>"
             "<li><b>65 道旧子集不单独报成绩。</b>它已包含在 588 条之内，不是独立的第二次测试；"
             "口径文档明言不得与整体成绩直接比较。</li>"
             "</ul>"
             "<p class='small'>数据与脚本俱在 team/李若溪_众声泪银/ 下：抽取、判定、复核、统计各表齐全，"
             "重跑入口见该目录 README 与交付说明。</p>")
    return "".join(H)