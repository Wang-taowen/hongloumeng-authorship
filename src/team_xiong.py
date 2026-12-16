# -*- coding: utf-8 -*-
"""卷二 · 熊吉彬《人情网络》：正文叙事互动网络 × 脂批二部关注网络。
五套事件层口径严格分开；数字全部由 team_data 现读；交互台以本站样式重绘。"""
import os, collections
import team_data as T
from team_ui import esc, jdump
from report import img
from deep_report import tbl

QUIP = {
    "x1": "一张网看正文里谁跟谁说话、冲突、赠予、相助；另一张网看脂批里谁被点名。两张网叠起来，才见落差。",
    "x2": "同一部书，五套事件层。哪套是现行、哪套已冻结、哪套只用于续书对照，先立口径再谈数字。",
    "x3": "边不是数出来的，是称出来的：类型有权重，机会有零模型，重复有阻尼，置信有高低。",
    "x4": "主实验：三十人逐个称量批语偏爱与正文互动的落差。秦可卿在高处，薛姨妈在低处。",
    "x5": "落差会不会只是出场机会的假象？校正一遍、置换一遍、换表示再量一遍。",
    "x6": "把八十回切成窗，网络还稳不稳？五回窗与十回窗对质，相邻窗却只剩三成半。",
    "x7": "六群 consensus：谁跟谁站在一处，谁是桥，谁是弱连接。名册全列，不藏人。",
    "x8": "八十人、四百一十一条边，全数可点。点人物看自我中心网，点边看原文证据与批语共提及。",
    "x9": "后四十回换了手，网也换了形：群从七个碎成二十五个，宝黛让位给宝玉袭人。",
    "x10": "脂批不是一口井：甲戌、庚辰、蒙府各是一层。层与层之间，落差对得上几成？",
    "x11": "标注是这一卷最软的骨头：LLM 预标、人工回交、随机盲审，三道账各自摊开，含不好看的。",
    "x12": "改规则须过闸：边权秩相关与社群划分都要跟旧层对得上。v3.1 过了，v2 到 v3.1 没过。",
    "x13": "往远处望一眼：把网络当动力系统。拟合得不错，严格回测却输给均值——负结果照实说。",
    "x14": "把这一卷的边界说尽：单标注者、同族模型参照、无公开金标、规则不等于专家理解。",
}
ALIAS = {
    "x1": "两张网，一个落差", "x2": "五套事件层的口径", "x3": "边与权的称法",
    "x4": "三十人逐个称量", "x5": "校正、置换、换表示", "x6": "时间粒度",
    "x7": "六群与桥", "x8": "人情网络交互台", "x9": "后四十回对照",
    "x10": "脂批分层", "x11": "标注质量三道账", "x12": "版本守门闸",
    "x13": "把网络当动力系统", "x14": "这一卷的边界",
}


# ---------------------------------------------------------------- 交互台
def network_lab(net):
    pay = net["payload"]
    chars, edges, cedges = pay["chars"], pay["edges"], pay["cedges"]
    order = list(net["roster"].keys())
    cidx = {c: i for i, c in enumerate(order)}
    xs = [c["x"] for c in chars]; ys = [c["y"] for c in chars]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    relmap = {}
    for r in net["rel_edges"]:
        relmap[(r["source"], r["target"])] = r
        relmap[(r["target"], r["source"])] = r
    js_chars = []
    for c in chars:
        js_chars.append(dict(
            i=c["i"], name=c["name"], tier=c["tier"], comm=c["comm"], ci=cidx[c["comm"]],
            px=round(40 + (c["x"] - x0) / (x1 - x0) * 920, 1),
            py=round(40 + (c["y"] - y0) / (y1 - y0) * 780, 1),
            n=c["n"], c=c["c"], ncag=c["ncag"], corr=c["ncag_corr"],
            lo=c["lo"], hi=c["hi"], pn=c["p_n"], pc=c["p_c"], bet=c["bet"],
            appear=c["appear"], chapters=c["chapters"]))
    js_edges = []
    for e in edges:
        a, b = chars[e["s"]]["id"], chars[e["t"]]["id"]
        r = relmap.get((a, b), {})
        js_edges.append(dict(s=e["s"], t=e["t"], w=e["w"], wd=e["wd"], wc=e["wc"],
                             wg=e["wg"], wh=e["wh"], ch=e["ch"],
                             rs=float(r.get("relation_strength", 0)),
                             tw=float(r.get("type_weighted", 0)),
                             spec=float(r.get("spec01", 0)),
                             persist=int(r.get("chapters", 0)),
                             scene=int(r.get("scene_shared", 0)), ev=e["ev"]))
    data = dict(chars=js_chars, edges=js_edges, cedges=cedges,
                roster=[dict(label=k, size=len(net["roster"][k]), names=net["roster"][k]) for k in order],
                meta=pay["meta"])
    js = """
(function(){
  var D=JSON.parse(document.getElementById('nw-data').textContent);
  var SEQ=['#B5342A','#2E5A63','#B8863B','#C9A227','#2B2B33','#7C9AA0'];
  var svg=document.getElementById('nw-svg'),tip=document.getElementById('nw-tip'),
      side=document.getElementById('nw-side'),leg=document.getElementById('nw-legend');
  var view='comm',hops=1,focus=null,esel=null;
  function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/[「」『』“”‘’]/g,'');}
  function hx(c){return [parseInt(c.substr(1,2),16),parseInt(c.substr(3,2),16),parseInt(c.substr(5,2),16)];}
  function mix(a,b,t){var A=hx(a),B=hx(b);return 'rgb('+A.map(function(v,i){return Math.round(v+(B[i]-v)*t);}).join(',')+')';}
  function divcol(v){if(v==null)return '#C9C3B6';
    var g=Math.pow(Math.min(1,Math.abs(v)/70),.55);
    return v<0?mix('#FBF7F0','#2E5A63',g):mix('#FBF7F0','#B5342A',g);}
  function AE(){return view==='comment'?D.cedges:D.edges;}
  function ego(i,h){
    var seen={},front=[i];seen[i]=1;
    for(var d=0;d<h;d++){var nf=[];
      AE().forEach(function(e){
        if(seen[e.s]&&!seen[e.t]){seen[e.t]=1;nf.push(e.t);}
        if(seen[e.t]&&!seen[e.s]){seen[e.s]=1;nf.push(e.s);}});
      front=nf;}
    return seen;}
  function fill(c){return view==='dual'?divcol(c.ncag):SEQ[c.ci%6];}
  function render(){
    var E=AE(),eg=focus==null?null:ego(focus,hops),out=[];
    E.forEach(function(e,k){
      var a=D.chars[e.s],b=D.chars[e.t];
      var ineg=!eg||(eg[e.s]&&eg[e.t]);
      var cross=a.comm!==b.comm;
      var w=view==='comment'?(.5+(e.j||0)*2.6):(.5+Math.sqrt(e.w)/5.2);
      var col=view==='comment'?'#2E5A63':(cross?'#B8863B':'#D8D2C6');
      var op=ineg?(view==='comment'?.75:(cross?.8:.55)):.06;
      var sel=esel&&esel.k===view&&esel.i===k;
      out.push('<line data-e="'+k+'" x1="'+a.px+'" y1="'+a.py+'" x2="'+b.px+'" y2="'+b.py
        +'" stroke="'+(sel?'#22262E':col)+'" stroke-width="'+(sel?w+1.4:w)
        +'" opacity="'+op+'"'+(view==='comment'?' stroke-dasharray="4 3"':'')+' style="cursor:pointer"/>');
    });
    var rad=[],deg=[];
    D.chars.forEach(function(c){
      var d=0;E.forEach(function(e){if(e.s===c.i||e.t===c.i)d+=view==='comment'?(e.j||0):e.w;});
      deg[c.i]=d;
      rad[c.i]=Math.min(c.tier==='core'?5+Math.sqrt(d)/2.6:4+Math.sqrt(d)/3.4,26);
    });
    D.chars.forEach(function(c){
      var ineg=!eg||eg[c.i],r=rad[c.i];
      var op=ineg?1:.14;
      var stroke=(focus===c.i)?'#22262E':'#fff';
      if(c.tier==='core')
        out.push('<circle data-i="'+c.i+'" cx="'+c.px+'" cy="'+c.py+'" r="'+r.toFixed(1)
          +'" fill="'+fill(c)+'" stroke="'+stroke+'" stroke-width="'+(focus===c.i?2.4:1.2)
          +'" opacity="'+op+'" style="cursor:pointer"/>');
      else
        out.push('<rect data-i="'+c.i+'" x="'+(c.px-r*.8).toFixed(1)+'" y="'+(c.py-r*.8).toFixed(1)
          +'" width="'+(r*1.6).toFixed(1)+'" height="'+(r*1.6).toFixed(1)
          +'" fill="'+fill(c)+'" stroke="'+stroke+'" stroke-width="'+(focus===c.i?2.4:1.2)
          +'" opacity="'+op+'" style="cursor:pointer"/>');
    });
    /* 名字按度从大到小落位，四个候选方位避开已放的名牌，dense 处不再叠字 */
    var placed=[],ord=D.chars.map(function(c){return c.i;}).sort(function(a,b){return deg[b]-deg[a];});
    ord.forEach(function(i){
      var c=D.chars[i];
      if(!(c.tier==='core'||(eg&&eg[c.i])))return;
      var ineg=!eg||eg[c.i],r=rad[c.i],w=c.name.length*12.5+4,h=14;
      var cands=[[c.px+r+3,c.py-r-h],[c.px+r+3,c.py+r+2],
                 [c.px-r-3-w,c.py-r-h],[c.px-r-3-w,c.py+r+2],[c.px-w/2,c.py-r-h-4]];
      var pick=cands[0];
      for(var q=0;q<cands.length;q++){
        var X=cands[q][0],Y=cands[q][1],hit=false;
        for(var p=0;p<placed.length;p++){var P=placed[p];
          if(X<P[0]+P[2]&&X+w>P[0]&&Y<P[1]+P[3]&&Y+h>P[1]){hit=true;break;}}
        if(!hit){pick=cands[q];break;}
      }
      placed.push([pick[0],pick[1],w,h]);
      out.push('<text x="'+pick[0].toFixed(1)+'" y="'+(pick[1]+11.5).toFixed(1)
        +'" font-size="12.5" fill="#22262E" opacity="'+(ineg?.95:.15)
        +'" style="pointer-events:none;font-family:KaiTi,楷体,serif" stroke="#fff" stroke-width="3" paint-order="stroke">'
        +esc(c.name)+'</text>');
    });
    svg.innerHTML=out.join('');
    paintLegend();
  }
  function paintLegend(){
    if(view==='dual'){
      var stops=[];for(var i=0;i<=8;i++){stops.push(divcol(-70+i*17.5)+' '+(i*12.5)+'%');}
      leg.innerHTML='<span>NCAG</span><span style="flex:1;min-width:160px">'
        +'<span class="nw-bar" style="background:linear-gradient(90deg,'+stops.join(',')+')"></span>'
        +'<span style="display:flex;justify-content:space-between"><i style="background:none;width:auto;height:auto">-70 正文热闹</i>'
        +'<i style="background:none;width:auto;height:auto">0</i><i style="background:none;width:auto;height:auto">+70 批语偏爱</i></span></span>'
        +'<span>灰＝孤点无落差；中段色加浓</span>';
    }else if(view==='comment'){
      leg.innerHTML='<span><i style="background:#2E5A63"></i>批语共提及投影边（虚线，宽＝Jaccard）</span>'
        +'<span>点边看共同批语原文</span>';
    }else{
      leg.innerHTML=D.roster.map(function(g,i){
        return '<span><i style="background:'+SEQ[i%6]+'"></i>群'+(i+1)+'（'+g.size+'人）</span>';}).join('')
        +'<span><i style="background:#B8863B"></i>跨群边</span><span>圆＝核心三十人，方＝扩展五十人</span>';
    }
  }
  function kv(k,v){return '<div class="kv"><span>'+k+'</span><b>'+v+'</b></div>';}
  function charCard(i){
    var c=D.chars[i];
    var ci=D.roster.findIndex(function(g){return g.label===c.comm;});
    var h='<div class="nw-card"><h5>'+esc(c.name)+'</h5>'
      +kv('身份',c.tier==='core'?'核心三十人':'扩展五十人')
      +kv('社群','群'+(ci+1))
      +kv('正文事件度',c.n)
      +kv('批语提及',c.c)
      +kv('出场单元 / 活跃回',c.appear+' / '+c.chapters)
      +kv('NCAG',c.ncag==null?'—（孤点）':(c.ncag>0?'+':'')+c.ncag.toFixed(2))
      +kv('95%自助区间',c.lo==null?'—':'['+c.lo.toFixed(2)+', '+c.hi.toFixed(2)+']')
      +kv('机会校正后',c.corr==null?'—':(c.corr>0?'+':'')+c.corr.toFixed(2))
      +kv('正文 / 批语百分位',c.pn==null?'—':c.pn.toFixed(1)+' / '+c.pc.toFixed(1))
      +kv('桥接中心性',c.bet==null?'—':c.bet.toFixed(4))
      +'<p class="q">点边可看这一对的原文事件与批语共提及；跳数切换可看一跳或两跳自我中心网。</p></div>';
    side.innerHTML=h+globalCard();
  }
  function edgeCard(k){
    var e=AE()[k],a=D.chars[e.s],b=D.chars[e.t];
    var h='<div class="nw-card"><h5>'+esc(a.name)+' — '+esc(b.name)+'</h5>';
    if(view==='comment'){
      h+=kv('批语 Jaccard',e.j.toFixed(4))+kv('共同提及批语',e.sh)
        +kv('各自提及批语',e.ua+' / '+e.ub)
        +kv('回目跨度',e.span&&e.span.length?e.span[0]+'–'+e.span[e.span.length-1]:'—');
      h+=(e.ev||[]).map(function(q){return '<p class="q">第'+q.c+'回 '+esc(q.id||'')+'：'+esc(q.q)+'</p>';}).join('');
      if(e.sh===1)h+='<p class="q">仅一条共同提及：Jaccard 虽高，证据极薄，不作强关系读。</p>';
    }else{
      h+=kv('正文事件',e.w+' 条')+kv('四类构成','對話'+e.wd+'／衝突'+e.wc+'／贈予'+e.wg+'／幫助'+e.wh)
        +kv('类型加权',e.tw.toFixed(2))+kv('关系强度',e.rs.toFixed(3))
        +kv('特异性 spec01',e.spec.toFixed(3))+kv('持续回目',e.persist)
        +kv('共同场景',e.scene)
        +kv('首末回',e.ch&&e.ch.length?e.ch[0]+'–'+e.ch[e.ch.length-1]:'—');
      h+=(e.ev||[]).map(function(q){return '<p class="q">第'+q.c+'回〔'+esc(q.t)+'〕'+esc(q.q)+'</p>';}).join('');
    }
    h+='</div>';
    side.innerHTML=h+globalCard();
  }
  function globalCard(){
    var m=D.meta;
    return '<div class="nw-card"><h5>全局</h5>'
      +kv('人物',m.n_characters+'（核心'+m.n_core+'）')
      +kv('正文 person 事件',m.n_events)
      +kv('正文边 / 批语投影边',m.n_book_edges+' / '+m.n_projection_edges)
      +kv('场景超边',m.n_scenes)
      +kv('批语 / 关联边',m.n_comments+' / '+m.n_incidence)
      +kv('随机种子',m.seed)
      +'<p class="q">坐标与证据取自组员冻结载荷，本站只重绘样式，不重算网络。</p></div>';
  }
  svg.addEventListener('click',function(ev){
    var t=ev.target;
    if(t.dataset&&t.dataset.i!=null){var i=+t.dataset.i;focus=(focus===i?null:i);esel=null;
      if(focus==null){side.innerHTML=globalCard();}else charCard(focus);render();}
    else if(t.dataset&&t.dataset.e!=null){esel={k:view,i:+t.dataset.e};edgeCard(esel.i);render();}
  });
  svg.addEventListener('mousemove',function(ev){
    var t=ev.target;
    if(t.dataset&&t.dataset.i!=null){var c=D.chars[+t.dataset.i];
      tip.style.display='block';
      tip.style.left=(ev.offsetX+14)+'px';tip.style.top=(ev.offsetY+10)+'px';
      tip.innerHTML=esc(c.name)+'　正文'+c.n+'／批语'+c.c+(c.ncag==null?'':'　NCAG '+(c.ncag>0?'+':'')+c.ncag.toFixed(1));
    }else tip.style.display='none';
  });
  svg.addEventListener('mouseleave',function(){tip.style.display='none';});
  document.getElementById('nw-view').onchange=function(){view=this.value;esel=null;render();
    side.innerHTML=globalCard();};
  document.getElementById('nw-hops').onchange=function(){hops=+this.value;render();};
  document.getElementById('nw-q').oninput=function(){
    var v=this.value.trim();if(!v)return;
    var c=D.chars.find(function(x){return x.name.indexOf(v)>=0;});
    if(c){focus=c.i;esel=null;charCard(focus);render();}};
  document.getElementById('nw-reset').onclick=function(){focus=null;esel=null;
    document.getElementById('nw-q').value='';side.innerHTML=globalCard();render();};
  side.innerHTML=globalCard();render();
})();
"""
    return (
        "<div class='lab' id='lab-network'>"
        "<div class='lab-head'><h4>人情网络交互台</h4>"
        "<span class='hint'>点人物进自我中心网并看人物卡；点边看原文事件或批语共提及证据。"
        "视图可切社群配色、NCAG 双视角、批语投影。</span></div>"
        "<div class='lab-ctl'><label>视图</label>"
        "<select id='nw-view'><option value='comm'>社群配色</option>"
        "<option value='dual'>双视角（NCAG 着色）</option>"
        "<option value='comment'>批语共提及投影</option></select>"
        "<label>跳数</label><select id='nw-hops'><option value='1'>一跳</option><option value='2'>两跳</option></select>"
        "<input type='text' id='nw-q' placeholder='搜人物…'/>"
        "<button id='nw-reset'>重置</button></div>"
        "<div class='lab-body'><div class='nw-wrap'>"
        "<div class='nw-stage'><svg id='nw-svg' viewBox='0 0 1000 860' role='img' "
        "aria-label='红楼梦人物关系网络'></svg><div class='nw-tip' id='nw-tip'></div>"
        "<div class='nw-legend' id='nw-legend'></div></div>"
        "<div class='nw-side' id='nw-side'></div></div></div>"
        "<div class='lab-note'>边权与坐标为组员 v3.1 冻结层；批语投影为二部图 Jaccard 投影。"
        "单次共同提及的边在证据卡中显式警告。人名简体，引文照录繁体。</div>"
        f"<script type='application/json' id='nw-data'>{jdump(data)}</script>"
        f"<script>{js}</script></div>")


# ---------------------------------------------------------------- 正文
def body(D):
    net = D["net"]
    st, over, rel, e1, e2, e3 = net["stage"], net["over"], net["rel"], net["e1"], net["e2"], net["e3"]
    nsum, cont, layers, mgks = net["nsum"], net["cont"], net["layers"], net["mgks"]
    llm, human, ceval, caudit = net["llm"], net["human"], net["ceval"], net["caudit"]
    audit, waudit, supp = net["audit"], net["waudit"], net["supp"]
    g31, g2 = net["gate31"]["gate"], net["gate2"]["gate"]
    meta = rel["meta"]
    H = []

    H.append("<h2 id='x1'>X1. 两张网，一个落差</h2>"
             "<p>这一卷建两张网。<b>正文叙事互动网络</b>：从正文里抽对话、冲突、赠予、相助四类事件，"
             "在人物之间连边加权。<b>脂批二部关注网络</b>：批语是另一双眼睛，它点名谁、冷落谁，"
             "与正文的热闹并不一致。把批语—人物二部图投影成人物网，再与正文网对照。</p>"
             f"<p>对照的尺子叫 <b>NCAG</b>：同一人物的批语关注百分位减去正文互动百分位。"
             f"为正，是批语偏爱而正文冷清；为负，是正文热闹而批语冷落。"
             f"现行主层为 v3.1：{st['n_characters']} 人（核心 {st['n_core']}＋扩展 {st['n_extended']}）、"
             f"person 事件 {st['n_events']:,} 条、正文边 {st['narrative_edges_book']} 条；"
             f"批语 {st['n_comment_units']:,} 条、关联边 {st['n_incidence_edges']:,} 条、投影边 "
             f"{net['payload']['meta']['n_projection_edges']} 条、场景超边 {net['payload']['meta']['n_scenes']} 个。</p>"
             "<div class='key'>先说结论：两张网同向但不重合（核心三十人 Spearman ρ="
             f"{e2['spearman_N_C_observed']:.4f}）。核心层落差最大的两端是"
             f"{T.s(e2['observed_max_character'])}（+{e2['observed_max_ncag']:.2f}）与"
             f"{T.s(e2['observed_min_character'])}（{e2['observed_min_ncag']:.2f}）："
             "一个正文戏份不多而批语屡屡点破，一个正文往来频繁而批语几乎不提。</div>")

    H.append("<h2 id='x2'>X2. 五套事件层的口径</h2>"
             "<p>同一部书，规则改过几版，便有几套事件层。<b>混用即错</b>，故先立口径表。"
             "本站正文与交互台一律用 v3.1 现行层；续书对照另用统一 v3 规则层，单独标注。</p>"
             + tbl([
                 {"层": "核心三十人 · 规则层", "事件": f"{over['narrative_event_graph']['total_weight']:,}",
                  "边": over["narrative_event_graph"]["edges"], "用途": "E1–E3、图7/8、核心审计", "状态": "冻结"},
                 {"层": "宽八十人 · v2", "事件": f"{net['gate2']['event_count']['v2']:,}",
                  "边": net["gate2"]["pair_count"]["v2"], "用途": "历史对照、宽口径审计", "状态": "冻结"},
                 {"层": "宽八十人 · v3.0", "事件": f"{net['gate31']['event_count']['v3']:,}（person）",
                  "边": net["gate31"]["pair_count"]["v3"], "用途": "v3.1 的守门基线", "状态": "冻结"},
                 {"层": "宽八十人 · v3.1", "事件": f"{st['n_events']:,}（person）／{st['n_events_all']:,}（全）",
                  "边": len(net["payload"]["edges"]), "用途": "现行主层：NCAG、社群、交互台", "状态": "现行"},
                 {"层": "续书对照 · 统一 v3 规则层", "事件": "1–80：4,813／81–120：2,290",
                  "边": "435／281", "用途": "后四十回对照（X9）", "状态": "对照专用"},
             ], ["层", "事件", "边", "用途", "状态"])
             + f"<p>批语侧同样有口径：{st['n_comment_units']:,} 条批语覆盖 78 回（缺 59、67），"
             f"其中 {st['n_anchor_located']:,} 条可定位到正文单元；空锚点与未定位者不硬连边。"
             "v3.1 的受话人判定经全量 LLM 读原文复核：源规则事件 6,694 条逐条判定，"
             f"keep {net['merge']['verdict_counts']['keep']:,}／fix {net['merge']['verdict_counts']['fix']:,}"
             f"／unclear {net['merge']['verdict_counts']['unclear']}，缺失、重复、多余均为 0；"
             f"多人受话拆边 {st['llm_stats']['multi_recipient_events']} 事件→"
             f"{st['llm_stats']['multi_recipient_edges']} 边，fix 后受话人为空 {net['merge']['fix_empty']} 条。</p>")

    rd = net["interp"]["redundancy"]
    H.append("<h2 id='x3'>X3. 边与权的称法</h2>"
             "<p>对话边：引号前二十字内的人名加说话动词，与同句其他人物（至多二人）连边。"
             "类型事件：去引号后在叙述句里找类型动词，取两侧最近两人；优先级冲突＞赠予/传话＞帮助/合作。"
             "罵、嗔、喝、啐、冷笑归冲突；吩咐、囑咐、告訴、稟、回归赠予/传话。</p>"
             f"<p>权重公式照录：<code>{esc(meta['formula'])}</code></p>"
             + tbl([{"类型": k, "权重": v} for k, v in meta["type_weights"].items()], ["类型", "权重"])
             + f"<p>特异性 spec01 来自重力零模型：期望边权 e=a_i·a_j/T，α={meta['alpha']}，收缩 k={meta['shrink_k']}，"
             "spec01=0.5+0.5·tanh(shrink/2)——把「出场多所以碰面多」扣掉。同单元重复提及首条计 1、"
             f"后续按 {meta['group_damp']} 阻尼并随次数对数递增。置信度 high=1.0 共 "
             f"{rel['confidence']['dist']['1.0']:,} 条、medium=0.6 共 {rel['confidence']['dist']['0.6']:,} 条。"
             f"种子 {meta['seed']}。</p>"
             + f"<p>阻尼不是多虑：v2 层 {rd['n_events']:,} 条事件里，同单元同人物对同类型共 "
             f"{rd['n_unit_pair_type_groups']:,} 组，其中 {rd['n_multi_groups']:,} 组含多条，"
             f"涉及 {rd['events_in_multi_groups']:,} 条、占 {rd['multi_event_share']*100:.2f}%；"
             f"最大一组是第六十七回凤姐—兴儿对话 {rd['largest_groups'][0]['count']} 条。"
             "不阻尼，重复的热闹会淹掉特异。</p>"
             + "<div class='warn'>这套称法是<b>算法建模</b>，不是专家逐对理解人物关系。"
             "规则与权重之后仍可能再优化；凡引用边权，须连同层版本一起引用。</div>")

    rows = []
    for r in net["person"][:8] + net["person"][-8:]:
        rows.append({"人物": r["人物"], "正文度 N": f"{r['N']:.0f}", "批语提及 C": f"{r['C']:.0f}",
                     "P_N": f"{r['P_N']:.1f}", "P_C": f"{r['P_C']:.1f}",
                     "NCAG": f"{r['NCAG']:+.2f}", "95%CI": f"[{r['lo']:.2f}, {r['hi']:.2f}]",
                     "校正后": f"{r['corr']:+.2f}"})
    H.append("<h2 id='x4'>X4. 三十人逐个称量</h2>"
             f"<p>核心三十人上，ρ={e2['spearman_N_C_observed']:.4f}；{e2['n_perm']} 次置换中无一更极端"
             f"（p&lt;0.001），零分布均值 {e2['null_spearman_mean']:.4f}±{e2['null_spearman_sd']:.4f}。"
             f"极端值检验：最高 {T.s(e2['observed_max_character'])} +{e2['observed_max_ncag']:.2f}"
             f"（p_max={e2['p_max_ncag']}），最低 {T.s(e2['observed_min_character'])} {e2['observed_min_ncag']:.2f}"
             f"（p_min={e2['p_min_ncag']}）。端点区间为 {e2['n_bootstrap']} 次回目区块自助。</p>"
             f"<p>宽口径 {nsum['common_set_size']} 人上同向：ρ={nsum['spearman_N_C_observed']:.4f}，"
             f"{nsum['n_perm']} 次置换无一更极端（p&lt;0.001）；按正文机会校正后 p={nsum['p_corrected']}，仍显著。"
             "两层口径不同、人数不同，数字不可互换引用。</p>"
             + img("t08_ncag_forest.png", "三十人 NCAG 森林图：点为估值，线为 95% 自助区间。")
             + img("t09_ncag_scatter.png", "正文百分位对批语百分位。对角线为两视角一致处。")
             + img("t12_dual.png", "三十人双视角哑铃图：圆＝正文互动百分位，方＝脂批关注百分位；"
                   "连线朱砂＝批语偏爱，黛青＝正文热闹。线与对角线离得越远，落差越大。")
             + img("t10_permutation.png", "置换零分布与观测 ρ。左核心三十人，右宽口径六十七人。")
             + tbl(rows, ["人物", "正文度 N", "批语提及 C", "P_N", "P_C", "NCAG", "95%CI", "校正后"])
             + "<p>区间不跨零的六人：贾环、李纨、香菱、薛姨妈、尤氏、秦可卿——"
             "这六位的落差最经得起重抽样。其余诸人的区间多跨零，<b>不该逐个读成定论</b>。</p>")

    cs = net["cases"]
    crows = []
    for k, lab in [("high_positive", "正端"), ("high_negative", "负端"), ("near_zero", "零端")]:
        r = cs[k][0]
        crows.append({"端": lab, "人物": T.s(r["character"]), "正文度 N": f"{r['N']:.0f}",
                      "批语提及 C": r["C"], "NCAG": f"{r['NCAG']:+.2f}",
                      "机会校正后": f"{r['NCAG_corrected']:+.2f}",
                      "回查批语": f"{len(r['sample_comments'])} 条"})
    q1 = cs["high_positive"][0]["sample_comments"][0]
    q2 = cs["high_negative"][0]["sample_comments"][0]
    q3 = cs["near_zero"][0]["sample_comments"][0]
    H.append("<p><b>案例核验</b>（核心规则层，定向选例，种子 20261212；每条回查原文事件与批语原文）：</p>"
             + tbl(crows, ["端", "人物", "正文度 N", "批语提及 C", "NCAG", "机会校正后", "回查批语"])
             + f"<p>正端秦可卿：批语 {q1['comment_id']}（{q1['version']}·{q1['position']}）：{q1['comment']}"
             f"其正文锚点：{q1['anchor_text']}</p>"
             + f"<p>负端薛姨妈：正文度 {cs['high_negative'][0]['N']:.0f} 而批语仅 {cs['high_negative'][0]['C']} 次。"
             f"批语 {q2['comment_id']}：{q2['comment']}"
             f"而锚点落在黛玉冷笑一句：{q2['anchor_text']}"
             "<b>批语提及锚在谁的对话上，与正文互动计在谁头上，是两本账</b>——C 与 N 不可混读。</p>"
             + f"<p>零端宝玉：正文度 {cs['near_zero'][0]['N']:.0f}、批语 {cs['near_zero'][0]['C']} 次，两端皆满而落差为零。"
             f"批语 {q3['comment_id']}：{q3['comment']}"
             "零落差不是不重要，是两双眼睛同样盯着他。案例为定向选例，不作频率推断。</p>")

    H.append("<h2 id='x5'>X5. 校正、置换、换表示</h2>"
             "<p>落差会不会只是出场机会的假象？把批语提及按正文机会校正后再置换："
             f"p_corrected={e2['p_corrected']}，按回目带分层置换 p={e2['p_stratified']}／"
             f"{e2['p_stratified_corrected']}——方向仍显著。但 NCAG 与机会校正值的秩相关只有 "
             f"{e2['stability']['NCAG_vs_corrected']:.4f}，与对话边口径高达 "
             f"{e2['stability']['NCAG_vs_dialog']:.4f}、与共现口径 "
             f"{e2['stability']['NCAG_vs_cooc']:.4f}：<b>校正改掉了相当一部分人的位次</b>，"
             "原始 NCAG 不能当作已扣除机会的读数。</p>"
             + tbl([{"对照": k, "ρ": v} for k, v in e2["stability"].items()
                    if isinstance(v, float)], ["对照", "ρ"])
             + f"<p>换表示再量（E1）：共现网 {e1['representation_stats']['N1_共现边']['edges']} 边、"
             f"事件网 {e1['representation_stats']['N2_事件边']['edges']} 边、二部 "
             f"{e1['representation_stats']['C_二部']['n_edges']:,} 条关联（"
             f"{e1['representation_stats']['C_二部']['comments_with_any_mention']} 条批语有提及、"
             f"{e1['representation_stats']['C_二部']['comments_multi_person_ge3']} 条提及三人以上），"
             "直接投影与 Jaccard 投影各 170 边。主选型为事件网对二部参与（ρ=0.7506，p=2e-06）。"
             "投影方式一换，个别人位移极大：贾政 55.2→3.4、巧姐 20.7→72.4、李纨 51.7→82.8。"
             "<b>表示的选择本身就是一个假设</b>，须随结论一起交代。</p>"
             + tbl([{"表示 A": r["rep_a"], "表示 B": r["rep_b"], "ρ": r["spearman"], "p": r["p"]}
                    for r in e1["spearman"]], ["表示 A", "表示 B", "ρ", "p"])
             + f"<p>边集层面：事件网与投影网共同边仅 "
             f"{e2['edge_overlap']['narrative_vs_direct']['common']} 条，二元 Jaccard "
             f"{e2['edge_overlap']['narrative_vs_direct']['binary_jaccard']:.4f}——"
             "两张网连的不是同一批边，只是秩序相近。</p>")

    H.append("<h2 id='x6'>X6. 时间粒度</h2>"
             f"<p>逐回看：平均 {e3['chapter_edges_mean']:.2f} 边、密度均值 {e3['chapter_density_mean']:.4f}，"
             f"峰值第 40 回 {e3['chapter_density_max']:.4f}。五回窗对十回窗的秩相关均值 "
             f"{e3['granularity_spearman_mean']:.4f}（最低 {e3['granularity_spearman_min']:.3f}），"
             f"而<b>相邻</b>五回窗之间只剩 {e3['adjacent_window_spearman_mean']:.4f}——"
             "网络在短时段上并不平稳，逐回读数须带窗宽一起读。对话边与非对话边的秩序相关 "
             f"{e3['dialog_vs_non_dialog_rank_spearman']:.4f}。盲区人物 {e3['n_blind_spot_chars']} 位："
             "正文活跃而批语几乎不点，或反之。</p>"
             + img("t14_time.png", "左：逐回边数与密度。右：五回窗对十回窗的秩相关，朱砂虚线为均值。"))

    cross = sum(1 for e in net["payload"]["edges"]
                if net["payload"]["chars"][e["s"]]["comm"] != net["payload"]["chars"][e["t"]]["comm"])
    cons = rel["communities"]["relation_strength"]["consensus"]
    sig = rel["communities"]["relation_strength"]["significance"]
    H.append("<h2 id='x7'>X7. 六群与桥</h2>"
             f"<p>Louvain 跑 30 个种子取共识：{cons['n_communities']} 群，规模 {cons['sizes']}，"
             f"模块度 Q={cons['modularity']:.4f}；权重置换 {sig['n_perm']} 次 p={sig['p_weight_perm']}"
             f"（零分布 {sig['null_mean']:.4f}±{sig['null_sd']:.4f}）。两两 ARI 均值 "
             f"{cons['pairwise_ari_mean']:.4f}（最低 {cons['pairwise_ari_min']:.4f}）——"
             "<b>群的存在显著，群的边界却不稳</b>，名册只作共识读法。</p>"
             + img("t11_communities.png", "v3.1 共识社群六群。赭金线为跨群边。")
             + tbl([{"群": f"群{i+1}", "人数": len(net["roster"][k]),
                     "名册": "、".join(net["roster"][k])} for i, k in enumerate(net["roster"])],
                   ["群", "人数", "名册"])
             + f"<p>桥接中心性（核心三十人）前列：宝玉 0.6897、熙凤 0.4113、贾母 0.1552、探春 0.1355、尤氏 0.0690；"
             f"宽八十人口径下宝玉 0.6521、熙凤 0.4064、贾母 0.2334。跨群边 {cross} 条。"
             "特异性最高的几对反而不是主角：晴雯—麝月 spec01=0.877、柳湘莲—薛蟠 0.865、"
             "夏金桂—香菱 0.849——<b>弱连接的价值在特异，不在频次</b>。</p>"
             + tbl([{"口径": k, "Gini": v["gini"], "前10边占比": v["top10_share"], "前20边占比": v["top20_share"]}
                    for k, v in rel["concentration"].items()], ["口径", "Gini", "前10边占比", "前20边占比"])
             + f"<p>最强一对仍是宝玉—黛玉：原始事件 {rel['top_relation'][0]['raw_events']}、类型加权 "
             f"{rel['top_relation'][0]['type_weighted']:.2f}、关系强度 {rel['top_relation'][0]['relation_strength']:.3f}。"
             f"换成关系强度排序后跌得最狠的是宝玉—藕官（{rel['movers'][0]['rank_change']} 名）与"
             f"宝玉—刘姥姥（{rel['movers'][1]['rank_change']} 名）：热闹不等于要紧。</p>")

    ip = net["interp"]
    spn = ip["spanners_top12"][:4]
    pc = {c["name"]: c for c in net["payload"]["chars"]}
    sizes = "/".join(str(ip["communities"][k]["size"])
                     for k in sorted(ip["communities"], key=int))
    H.append(f"<p><b>两轴三附</b>（v2 五群旧读法，Q={ip['community_modularity']:.4f}，规模 {sizes}）："
             "最大两群，一为权力轴——凤姐、贾母、王夫人等当权与近侍；一为情感轴——宝黛钗湘及丫鬟诗侣。"
             "其余三群是弱残余：政房庶支、薛蟠外路、理家诗社。轴名是人的解读，不是算法输出；"
             "名册仍以上面 v3.1 六群共识为准，此处只存一种读法。</p>"
             + "<p>跨群最勤的四位："
             + "、".join(f"{T.s(r['name'])}（群外权重占 {r['external_share']*100:.2f}%）" for r in spn)
             + "——贾政的往来九成在群外，礼法场面上的桥多由他搭；李纨、探春、宝琴则是理家与诗社的穿线人。</p>"
             + "<p>还有一类<b>结构性人物</b>：戏份不多，批语却念念不忘——"
             + "、".join(f"{n}（NCAG {pc[n]['ncag']:+.2f}，正文 {pc[n]['p_n']:.1f}／批语 {pc[n]['p_c']:.1f} 百分位）"
                        for n in ["贾雨村", "甄士隐", "秦可卿", "贾元春"])
             + "。他们是全书的骨架与收束：正文里出场少，批书人眼里分量重。</p>")

    H.append("<h2 id='x8'>X8. 人情网络交互台</h2>"
             "<p>八十人、四百一十一条正文边、三百三十七条批语投影边，全数可点。"
             "点人物看一跳／两跳自我中心网与人物卡；点边看四类事件构成、关系强度与原文节选，"
             "或批语 Jaccard 与共同批语原文。双视角视图按 NCAG 着色：黛青为正文热闹批语冷落，朱砂为批语偏爱正文冷清。</p>"
             + network_lab(net))

    cmps = cont["comparisons"]
    ra, rb = cont["ranges"]["庚辰_1_80"], cont["ranges"]["程本_81_120"]
    cc = {r["character"]: r for r in net["cchar"]}
    H.append("<h2 id='x9'>X9. 后四十回对照</h2>"
             "<p>先做版本控制：庚辰本 1–80 与程本 1–80 在统一 v3 规则层下<b>逐位一致</b>"
             f"（边 {cmps[0]['n_edges_a']}/{cmps[0]['n_edges_b']}、度秩 ρ={cmps[0]['spearman_degree_all80']:.1f}、"
             f"社群 ARI={cmps[0]['community_ari']:.1f}、前50边重合 {cmps[0]['top50_edge_overlap']}/50，"
             "仅第 14 回十三处异体字）。<b>换底本解释由此排除</b>：后面的差异不是版本差异。</p>"
             + tbl([{"对照": "／".join(c["pair"]), "活跃人物": f"{c['n_nodes_active_a']}／{c['n_nodes_active_b']}",
                     "边": f"{c['n_edges_a']}／{c['n_edges_b']}", "共同边": c["n_common_edges"],
                     "度秩 ρ": c["spearman_degree_all80"], "共同边权 ρ": c["spearman_edge_weight_common"],
                     "前10度重合": c["top10_degree_overlap"], "前50边重合": c["top50_edge_overlap"],
                     "社群 ARI": c["community_ari"], "NMI": c["community_nmi"]} for c in cmps],
                   ["对照", "活跃人物", "边", "共同边", "度秩 ρ", "共同边权 ρ", "前10度重合",
                    "前50边重合", "社群 ARI", "NMI"])
             + img("t13_continuation.png", "左：后四十回名次升降前十二。右：每回边权放大倍数前八。")
             + f"<p>1–80 是 {ra['n_communities']} 群（Q={ra['modularity']:.4f}），"
             f"81–120 碎成 {rb['n_communities']} 群（Q={rb['modularity']:.4f}，"
             f"其中 {rb['sizes'].count(1)} 个孤点群）；社群 ARI 仅 "
             f"{cmps[1]['community_ari']:.4f}。最强边换了人：1–80 宝黛 "
             f"{cont['top_edges']['庚辰_1_80'][0]['weight']} 居首，81–120 宝玉—袭人 "
             f"{cont['top_edges']['程本_81_120'][0]['weight']} 压过宝黛 "
             f"{cont['top_edges']['程本_81_120'][1]['weight']}。"
             f"黛玉只在 {cc['林黛玉']['程本_81_120_active_chapters']} 回活跃"
             f"（度 {cc['林黛玉']['程本_81_120_degree']}，名次 "
             f"{cc['林黛玉']['庚辰_1_80_rank']}→{cc['林黛玉']['程本_81_120_rank']}），"
             f"宝玉 {cc['賈寶玉']['程本_81_120_active_chapters']} 回、度 "
             f"{cc['賈寶玉']['程本_81_120_degree']}。贾政从第 "
             f"{cc['賈政']['庚辰_1_80_rank']} 位升到第 {cc['賈政']['程本_81_120_rank']} 位"
             f"（度 {cc['賈政']['庚辰_1_80_degree']}→{cc['賈政']['程本_81_120_degree']}）。</p>"
             + tbl([{"回目带": k, "事件": v["n_events"], "每回": v["per_chapter"],
                     "對話": v["對話"], "衝突": v["衝突"], "贈予/傳話": v["贈予/傳話"], "幫助/合作": v["幫助/合作"]}
                    for k, v in cont["band_type_mix"].items()],
                   ["回目带", "事件", "每回", "對話", "衝突", "贈予/傳話", "幫助/合作"])
             + "<p>冲突占比从 1–20 带的 0.0318 跌到 81–100 的 0.0100；帮助占比在 101–120 升到 0.0173。"
             "<b>续书的网更「和睦」也更碎</b>：少了冲突的黏合，多了散点的人情。</p>"
             + tbl([{"关系": "—".join(T.s(x) for x in r["pair"]), "1–80 边权": r["w_1_80"],
                     "81–120 边权": r["w_81_120"], "每回放大": f"×{r['ratio_per_chapter']:.1f}"}
                    for r in cont["edge_risers_common"][:8]],
                   ["关系", "1–80 边权", "81–120 边权", "每回放大"])
             + f"<p class='small'>边界：差异含续作者文风与程甲本编辑层两重来源，不能全归续作者；"
             f"81–120 说话人候选有 OOV（便說 42、眾人 37、包勇 11 等），第 87 回覆盖率最低 "
             f"{min(cont['coverage_81_120'].values()):.3f}。此对照用统一 v3 规则层，与主层 v3.1 不混读。</p>")

    vl = layers["version_layers"]
    H.append("<h2 id='x10'>X10. 脂批分层</h2>"
             "<p>脂批不是一口井。按保存抄本分四层，各层内部再算 NCAG，看层与层是否对得上。</p>"
             + tbl([{"版本层": k, "批语": v["n_comments"], "覆盖回": v["n_chapters"],
                     "回均": v["mean_chapter"], "前20回": v["band_dist"].get("1-20", 0),
                     "21–40回": v["band_dist"].get("21-40", 0)} for k, v in vl.items()],
                   ["版本层", "批语", "覆盖回", "回均", "前20回", "21–40回"])
             + img("t16_layers.png", "左：版本层间 NCAG 秩相关矩阵。右：四层批语量。")
             + tbl([{"对照": k, "共同人物": v["n_common"], "提及率 ρ": v["spearman_rate"],
                     "NCAG ρ": v["spearman_ncag"], "前8重合 J": v["top8_jaccard"]}
                    for k, v in layers["version_stability"].items()],
                   ["对照", "共同人物", "提及率 ρ", "NCAG ρ", "前8重合 J"])
             + f"<p>最要紧的一格在同回目带控制里：21–40 带庚辰对蒙府，提及率 ρ="
             f"{layers['band_controlled']['21-40']['庚辰本 vs 蒙府本']['spearman_rate']:.3f} 而 NCAG ρ 仅 "
             f"{layers['band_controlled']['21-40']['庚辰本 vs 蒙府本']['spearman_ncag']:.3f}——"
             "<b>谁被提得多对得上，谁被偏爱却对不上</b>，这是机会校正必要性的直接证据。"
             "负端也须连版本层一起读：薛姨妈、芳官、赵姨娘的批语多落在后段批语稀疏的回目，"
             "冷遇里混着抄本保存的偶然，不全是批书人的偏心。</p>"
             + tbl([{"人物": T.s(r["name"]), "提及": r["c"], "机会": r["opp"],
                     "原 NCAG": r["ncag_orig"], "收缩后": r["ncag_bayes"], "名次变化": r["rank_change"]}
                    for r in layers["bayes_ncag"]["top10"][:5]],
                   ["人物", "提及", "机会", "原 NCAG", "收缩后", "名次变化"])
             + f"<p>Beta-Binomial 收缩（先验强度 {layers['bayes_ncag']['prior_strength']:.0f}、最少提及 "
             f"{layers['bayes_ncag']['min_count']}）把小样本的极端值往回拉：甄士隐、邢岫烟、贾雨村居收缩后前列。</p>"
             + f"<p>补批不并入：59 回戚序 2 条、67 回靖藏 4 条（其中 {supp['disputed_comments']} 条真伪有争议），"
             f"只作覆盖度说明。若并入，核心二部边 +{supp['impact']['core_added']}（{supp['impact']['core_added_share']*100:.2f}%）、"
             f"宽 +{supp['impact']['wide_added']}（{supp['impact']['wide_added_share']*100:.2f}%），影响可忽略。</p>"
             "<div class='warn'>版本字段是<b>批语保存于哪种抄本</b>，不是写作年代；甲戌本集中在前二十回，"
             "与回目位置高度混淆，故一切层间比较都须看同回目带控制结果。</div>")

    hv = human["candidate_vs_human"]["all"]
    H.append("<h2 id='x11'>X11. 标注质量三道账</h2>"
             f"<p>第一道，LLM 预标注 200 条（v2 总体 7,236、16 层设计）：成立 {llm['counts']['correct']}／"
             f"有错 {llm['counts']['wrong']}（{llm['unweighted_rate']*100:.1f}%，设计加权 "
             f"{llm['weighted_rate']*100:.2f}%）。错法：受话人错 {llm['error_types']['受话人错']}、"
             f"双方都错 {llm['error_types']['说话人+受话人都错']}、非互动 {llm['error_types']['非互动事件']}、"
             f"说话人错 {llm['error_types']['说话人错']}、类型错 {llm['error_types']['事件类型错']}。"
             f"46 条盲测校准一致率 {llm['calibration_46']['agreement']*100:.2f}%、κ="
             f"{llm['calibration_46']['kappa_binary']['k']:.4f}（7 条分歧回读 6 条支持 LLM，"
             "但回读由同一模型完成，非独立仲裁）；40 条重测一致 90%、κ=0.80，只说明稳定性。</p>"
             f"<p>第二道，118 条人工回交（2026-12-15）：118/118 全判。各候选层与人工判定的精确匹配率——</p>"
             + tbl([{"层": lab, "精确匹配": f"{hv[k]['exact']}/{hv[k]['n']}",
                     "匹配率": f"{hv[k]['exact_rate']*100:.2f}%", "F1": hv[k]["f1"]}
                    for k, lab in [("pilot_llm", "试点 LLM"), ("pre_annotation_truth", "预标注参照"),
                                   ("production_v3", "生产合并 v3"), ("rule_v3", "规则层"), ("v2", "v2 旧层")]],
                   ["层", "精确匹配", "匹配率", "F1"])
             + f"<p>needs_llm=False 的 52 条里仍有 17 条人工选了 LLM——假阴性催生了 v3.1 的全量复核。"
             f"敏感性替换 strict 从 75.42% 降到 70.95%（−4.5pp；子集非随机，不外推）。</p>"
             + img("t15_audit.png", "左：118 条人工回交各层匹配率。右：随机盲审 200 条的一致率与 Wilson 区间。")
             + f"<p>第三道，v3.1 全量复核后再验：200 条冻结评估（179 可评，LLM 参照非人工金标）"
             f"strict {ceval['summary']['strict_accuracy']*100:.2f}%／selective "
             f"{ceval['summary']['selective_accuracy']*100:.2f}%（v3.0 同批 strict "
             f"{net['ceval3']['summary']['strict_accuracy']*100:.2f}%／selective "
             f"{net['ceval3']['summary']['selective_accuracy']*100:.2f}%，v2 同批 "
             f"{ceval['summary']['v2_recipient_accuracy_same']*100:.2f}%）。"
             f"按判定规则看，无规则命中的 __none__ 6 条 strict 全为 0。"
             f"另做 200 条随机盲审（种子 {caudit['summary']['seed']}）：clear {caudit['summary']['blind_status_counts']['clear']}／"
             f"invalid {caudit['summary']['blind_status_counts']['invalid']}／unclear "
             f"{caudit['summary']['blind_status_counts']['unclear']}；v3.1 一致 "
             f"{caudit['summary']['v31_match']}/{caudit['summary']['n_clear_evaluable']}="
             f"{caudit['summary']['v31_rate']*100:.2f}%（Wilson [{caudit['summary']['v31_ci95'][0]*100:.2f}, "
             f"{caudit['summary']['v31_ci95'][1]*100:.2f}]），v3.0 重放 {caudit['summary']['v30_rate']*100:.2f}%。"
             f"<b>invalid {caudit['summary']['blind_status_counts']['invalid']}/200="
             f"{caudit['summary']['blind_status_counts']['invalid']/2:.1f}%</b>：说话人与事件成立性仍是瓶颈，"
             "v3.1 只改受话人层，未改说话人层。</p>"
             + tbl([{"审计": "核心事件精度（50 条分层）", "值": f"{audit['event_precision']['n_correct']}/{audit['event_precision']['n_sampled']}={audit['event_precision']['stratified_precision']*100:.1f}%", "加权": f"{audit['event_precision']['corpus_weighted_precision']*100:.2f}%"},
                    {"审计": "批语切分（32 条）", "值": f"{audit['comment_split']['n_correct']}/{audit['comment_split']['n_sampled']}={audit['comment_split']['accuracy']*100:.2f}%", "加权": "—"},
                    {"审计": "宽口径事件精度（46 条，v2 层）", "值": f"{waudit['event_precision_wide']['n_correct']}/{waudit['event_precision_wide']['n_sampled']}={waudit['event_precision_wide']['stratified_precision']*100:.2f}%", "加权": f"{waudit['event_precision_wide']['corpus_weighted_precision']*100:.2f}%"},
                    {"审计": "宽口径别名（100 条）", "值": f"{waudit['alias_precision_wide']['n_correct']}/100={waudit['alias_precision_wide']['precision']*100:.0f}%", "加权": f"Wilson [{waudit['alias_precision_wide']['wilson_ci'][0]*100:.2f}, {waudit['alias_precision_wide']['wilson_ci'][1]*100:.2f}]"}],
                   ["审计", "值", "加权"])
             + "<p class='small'>宽口径审计在 v2 层（7,236 事件）上做，不与 v3.1 混读。"
             "核心审计分类型：對話 0.65、衝突 0.667、贈予 0.50、幫助 0.40；"
             "庚辰本无前缀批语 3 条切分全错，「夢：正是：」残片 3 条恰被抽中并判错。</p>")

    H.append("<h2 id='x12'>X12. 版本守门闸</h2>"
             "<p>改规则不是改完就算：须与冻结旧层对质，边权秩相关 ρ≥0.8、社群 ARI/NMI≥0.7 才放行。</p>"
             + tbl([{"对照": "v3.0 → v3.1", "边权 ρ": g31["spearman_relation_strength"],
                     "ARI": g31["ari_relation_strength"], "阈值": "ρ≥0.8／ARI≥0.7",
                     "放行": "是" if g31["pass"] else "否"},
                    {"对照": "v2 → v3.1", "边权 ρ": g2["spearman_relation_strength"],
                     "ARI": g2["ari_relation_strength"], "阈值": "ρ≥0.8／ARI≥0.7",
                     "放行": "是" if g2["pass"] else "否"}],
                   ["对照", "边权 ρ", "ARI", "阈值", "放行"])
             + f"<p>v3.0→v3.1：ρ={g31['spearman_relation_strength']:.4f} 过闸，ARI={g31['ari_relation_strength']:.4f} "
             f"刚过 0.7 的闸（NMI {net['gate31']['communities']['relation_strength']['nmi']:.4f}）；"
             f"边集 Jaccard {net['gate31']['pair_count']['jaccard']:.4f}，"
             f"前20边重合 {net['gate31']['top_k_overlap']['top20_overlap']}/20、"
             f"前50边 {net['gate31']['top_k_overlap']['top50_overlap']}/50。"
             f"v2→v3.1：ρ={g2['spearman_relation_strength']:.4f} 过而 ARI={g2['ari_relation_strength']:.4f} <b>未过</b>——"
             "社群结构在 v2 到 v3.1 之间发生了实质重排，故 v2 的一切群结论不得移植到现行层。</p>"
             "<div class='warn'>澄清一处易混：interpretation_evidence 里的五群（34/25/9/8/4，Q=0.2957）"
             "与 528 边／7,236 事件是 <b>v2 冻结层</b>的旧读法；MGKS 基线另作四群（34/28/12/6），"
             "与六群共识不是同一划分。现行社群一律以 X7 的六群共识为准。</div>")

    val = mgks["validation"]
    bt = val["backtests"]
    H.append("<h2 id='x13'>X13. 把网络当动力系统</h2>"
             f"<p>拓展一层：把逐回网络状态写成 {mgks['meta']['state_dims']} 维向量"
             f"（80 人×3＋120 边对＋11 场景），{mgks['meta']['state_window']} 回滚动窗、"
             f"{mgks['meta']['n_windows']} 个窗口，做 rank-{mgks['meta']['rank']} 的 DMD／Koopman 近似。"
             f"重构 R²={val['reconstruction_r2']:.4f}，|λ|max={val['eigen_abs_max']:.4f}；"
             f"top-8 子空间漂移最大 {val['subspace_drift']['top8']['max_deg']:.2f}°、"
             f"均 {val['subspace_drift']['top8']['mean_deg']:.2f}°。</p>"
             + tbl([{"尺度": k, "超图 r": v["r"], "q": v["q"], "偏 Mantel q": v["partial_q"]}
                    for k, v in mgks["hypergraph"]["mantel"].items() if k.startswith("hyper")],
                   ["尺度", "超图 r", "q", "偏 Mantel q"])
             + f"<p>超图与团扩展在四尺度上 Mantel 均显著（q=0.0083／0.008／0.0117／0.044，9,999 次置换＋BH），"
             f"而二元扩散谱 p=0.096–0.264 全不显著；超图对团 ρ=0.9863、对二元仅 0.5303。"
             f"|ΔNCAG| 均 {mgks['hypergraph']['summary']['mean_abs_diff_hyper_vs_dyadic']:.2f}、"
             f"最大 {mgks['hypergraph']['summary']['max_abs_diff']:.2f}（甄士隐）——"
             "<b>多人同场不是两两关系的叠加</b>。</p>"
             + f"<p>反事实：第 {mgks['counterfactual']['intervention_chapter']} 回干预、望 "
             f"{mgks['counterfactual']['horizon']} 回，{mgks['counterfactual']['n_placebo']} 次安慰剂。"
             "八个人物例落在安慰剂分布的 86.5–100 分位；场景例：死亡 100%、婚配 82%、出行 68%、诗社 67.5%、"
             "宴饮 48%、疾病 36.5%、偷窃 27%、责罚 12%，省亲落在 0 分位（安慰剂比它更极端，不可识别）。"
             "回溯（≤60 训、望 61–70）："
             f"方向准确率 {mgks['retrodiction']['character_level']['direction_accuracy']*100:.1f}%"
             f"（n={mgks['retrodiction']['character_level']['direction_n']}，已出场子集 100%）、"
             f"变化 ρ={mgks['retrodiction']['character_level']['spearman_change']:.4f}；"
             f"但绝对水平 ρ={mgks['retrodiction']['character_level']['spearman_level_at70']:.4f}、"
             f"边层 {mgks['retrodiction']['edge_level']['spearman']:.3f}、"
             f"场景层 {mgks['retrodiction']['scene_level']['spearman']:.3f} 不支持。</p>"
             + img("t17_mgks.png", "三段严格回测：DMD、上一状态延续、训练段均值的 RMSE。均值三段全胜。")
             + tbl([{"回测": bt[k]["name"], "DMD": bt[k]["DMD"]["all"]["rmse"],
                     "延续": bt[k]["persistence"]["all"]["rmse"], "均值": bt[k]["mean"]["all"]["rmse"],
                     "胜者": min(["DMD", "persistence", "mean"], key=lambda m: bt[k][m]["all"]["rmse"])}
                    for k in ["split50", "split60", "split70"]],
                   ["回测", "DMD", "延续", "均值", "胜者"])
             + "<div class='verdict'><b>负结果照实说：</b>三段严格回测里训练段均值全胜 DMD；"
             "DMD 与均值的 RMSE 差异未做显著性检验。拟合 R²=0.5683 只说明「贴得上」，"
             "不说明「预测得动」。若允许全样本词表与 μσ（leaky 口径），split70 的 RMSE 会从 "
             f"{mgks['dmd']['backtest_compare']['split70']['strict_rmse']:.5f} 降到 "
             f"{mgks['dmd']['backtest_compare']['split70']['leaky_rmse']:.5f}——"
             "<b>好看的那一版是泄漏版，本站只采严格版</b>。DWGM 的 L1 学习残差与 L2 潜空间仍只是设计，"
             "不能说训练了一个世界模型。</div>")

    H.append("<h2 id='x14'>X14. 这一卷的边界</h2>"
             "<ul>"
             "<li><b>单标注者。</b>人工复核由一人完成（Qoder 辅助），无第二标注者 κ；118 条为定向抽样，不外推全体。</li>"
             "<li><b>参照同族。</b>v3.1 的冻结评估与盲审皆以 LLM 为参照，同模型族共享偏差；"
             "v3.1 person 层<b>没有新的随机人工事件精度审计</b>。</li>"
             "<li><b>无公开金标。</b>无公开逐对人物关系金标数据集；Fan&amp;Li 2022、陈蕾 2015、潘欣源 2015 仅作方法参照，"
             "Granovetter 1973 仅作理论锚点。评判标准自建，须连同口径一起读。</li>"
             "<li><b>规则≠理解。</b>边的建构与权重是算法规则，不是专家对人物关系的完全理解；之后仍可能再优化。</li>"
             "<li><b>说话人层未改。</b>盲审 invalid 18.5% 暴露的是说话人与事件成立性瓶颈，v3.1 未触及。</li>"
             "<li><b>MGKS 报告正文残留旧数字。</b>个别段落仍见 v3 时期百分比；一律以 JSON 与 v3.1 横幅为准。</li>"
             "</ul>"
             "<p class='small'>数据、脚本与二十一份报告俱在 team/熊吉彬_人情网络/ 下；"
             "五个离线 HTML 资产保留原样备查，本站交互台为同数据重绘。</p>")
    return "".join(H)