# -*- coding: utf-8 -*-
"""开卷动画「云窗三卷」：木质方格棂窗，窗外飘雪，窗台三卷签。
点击窗闩或任意一卷：两扇向内推开，雪粒入屋，镜头穿窗而入，卷签化作顶部三卷导航。
自包含 Canvas＋CSS，无外部依赖；楷体、宣纸底、一律方框；全程不超过三秒。"""

SCENE = """
<section id='gate' aria-label='开卷动画：云窗三卷'>
<div class='w-wall' id='wWall'>
<div class='w-head'>
<div class='w-eyebrow'>红楼梦文本挖掘 · 三人合卷</div>
<h1>云窗三卷</h1>
<p class='w-cue' id='wCue'>窗外落雪。点击窗闩或任意一卷，推窗而入。</p>
</div>
<div class='w-win' id='wWin'>
<div class='w-out'><div class='w-hills h2'></div><div class='w-hills h1'></div><canvas id='wSnow'></canvas></div>
<div class='w-leaf wl'></div><div class='w-leaf wr'></div>
<div class='w-latch' id='wLatch' role='button' tabindex='0' aria-label='推开窗'>闩</div>
<div class='w-sill'>
<button class='w-tag t1' type='button'><i></i><span>李若溪 · 众声泪银</span></button>
<button class='w-tag t2' type='button'><i></i><span>熊吉彬 · 人情网络</span></button>
<button class='w-tag t3 lead' type='button'><i></i><span>王韬雯 · 字里行间的指纹</span></button>
</div>
</div>
</div>
<canvas id='wGust'></canvas>
<button id='wSkip' type='button'>推窗即入</button>
</section>
"""

CSS = """
#gate,#gate *{box-sizing:border-box}
#gate{position:relative;height:100vh;min-height:600px;overflow:hidden;background:#FBF7F0;color:#22262E;
font-family:'KaiTi','STKaiti','Kaiti SC',serif;isolation:isolate}
#gate.entered{height:0;min-height:0;opacity:0;pointer-events:none;
transition:height .55s ease .05s,min-height .55s ease .05s,opacity .4s ease}
#gate.instant,#gate.instant *{transition-duration:.01s !important;animation:none !important}
.w-wall{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;
gap:clamp(18px,3.4vh,34px);padding:56px 20px 96px;
background:repeating-linear-gradient(0deg,rgba(34,38,46,.014) 0 2px,transparent 2px 7px),
radial-gradient(120% 90% at 50% 8%,rgba(184,134,59,.06),transparent 55%),#FBF7F0;
transition:transform 1.55s cubic-bezier(.55,.06,.68,.19),opacity .5s ease 1.1s}
#gate.push .w-wall{transform:scale(3.4);opacity:0}
.w-head{text-align:center}
.w-eyebrow{font-size:13px;letter-spacing:6px;color:#B8863B;margin-bottom:10px}
.w-head h1{margin:0;font-size:clamp(34px,5vw,52px);letter-spacing:12px;font-weight:700;color:#22262E}
.w-cue{margin:12px 0 0;font-size:14px;letter-spacing:2px;color:#6B7280;animation:wCue 3s ease-in-out infinite}
@keyframes wCue{0%,100%{opacity:.55}50%{opacity:1}}
/* 窗 */
.w-win{position:relative;width:min(620px,92vw);height:min(420px,52vh);min-height:300px;
border:14px solid #22262E;box-shadow:0 24px 60px rgba(34,38,46,.22),inset 0 0 0 2px rgba(251,247,240,.14);
perspective:1200px;background:#DCE3E4}
.w-win::after{content:'';position:absolute;left:-30px;right:-30px;bottom:-28px;height:14px;background:#22262E;
box-shadow:0 10px 24px rgba(34,38,46,.25)}
.w-out{position:absolute;inset:0;overflow:hidden;background:linear-gradient(180deg,#D3DCDE 0%,#E6E9E4 62%,#F0EDE3 100%)}
.w-hills{position:absolute;left:0;right:0;bottom:0;height:38%}
.w-hills.h1{background:rgba(46,90,99,.20);clip-path:polygon(0 64%,7% 64%,7% 42%,15% 42%,15% 56%,29% 56%,29% 32%,34% 22%,39% 32%,39% 60%,54% 60%,54% 46%,65% 46%,65% 62%,79% 62%,79% 38%,85% 28%,91% 38%,91% 54%,100% 54%,100% 100%,0 100%)}
.w-hills.h2{background:rgba(46,90,99,.10);height:52%;clip-path:polygon(0 70%,12% 70%,12% 52%,24% 52%,24% 66%,42% 66%,42% 44%,50% 36%,58% 44%,58% 68%,74% 68%,74% 50%,88% 50%,88% 64%,100% 64%,100% 100%,0 100%)}
#wSnow{position:absolute;inset:0;width:100%;height:100%}
.w-leaf{position:absolute;top:0;bottom:0;width:50%;border:5px solid #22262E;backface-visibility:hidden;
background:repeating-linear-gradient(90deg,#22262E 0 5px,transparent 5px 54px),
repeating-linear-gradient(0deg,#22262E 0 5px,transparent 5px 54px),
linear-gradient(rgba(251,247,240,.40),rgba(251,247,240,.40));
transition:transform .95s cubic-bezier(.4,.1,.2,1);box-shadow:0 0 0 rgba(34,38,46,0)}
.w-leaf.wl{left:0;transform-origin:left center;border-right-width:7px}
.w-leaf.wr{right:0;transform-origin:right center;border-left-width:7px}
#gate.open .wl{transform:rotateY(-104deg);box-shadow:18px 10px 34px rgba(34,38,46,.28)}
#gate.open .wr{transform:rotateY(104deg);box-shadow:-18px 10px 34px rgba(34,38,46,.28)}
.w-latch{position:absolute;left:50%;top:30%;transform:translate(-50%,-50%);z-index:6;width:22px;height:66px;
background:#22262E;color:#FBF7F0;border:1px solid rgba(251,247,240,.5);cursor:pointer;
writing-mode:vertical-rl;font-size:13px;letter-spacing:3px;display:flex;align-items:center;justify-content:center;
transition:transform .4s ease,opacity .4s ease}
.w-latch:hover{background:#B5342A}
#gate.open .w-latch{transform:translate(-50%,46px) rotate(10deg);opacity:0;pointer-events:none}
/* 窗台三卷 */
.w-sill{position:absolute;left:50%;bottom:-14px;transform:translateX(-50%);display:flex;gap:clamp(14px,3vw,30px);
align-items:flex-end;z-index:5}
.w-tag{appearance:none;border:1px solid #22262E;border-top:6px solid var(--c);background:#FBF7F0;color:#22262E;
font-family:inherit;font-size:15px;letter-spacing:4px;padding:14px 11px 16px;cursor:pointer;
writing-mode:vertical-rl;display:flex;align-items:center;gap:10px;
box-shadow:0 8px 22px rgba(34,38,46,.18);transition:transform .3s ease,border-top-color .3s ease,opacity .7s ease}
.w-tag i{width:11px;height:11px;background:var(--c);flex:none;transition:background .3s ease}
.w-tag.t1{--c:#2E5A63;--cl:#3E7A85}
.w-tag.t2{--c:#B8863B;--cl:#D19E4F}
.w-tag.t3{--c:#B5342A;--cl:#D24A3E}
.w-tag.lead{transform:translateY(-7px) scale(1.05);z-index:2;box-shadow:0 14px 30px rgba(34,38,46,.24)}
.w-tag:hover{transform:translateY(-11px);border-top-color:var(--cl)}
.w-tag:hover i{background:var(--cl)}
.w-tag.lead:hover{transform:translateY(-15px) scale(1.05)}
#gate.push .w-tag{transform:translateY(-36px);opacity:0}
#wGust{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:8}
#wSkip{position:absolute;top:18px;right:18px;z-index:9;font-family:inherit;font-size:13px;letter-spacing:3px;
padding:8px 15px;border:1px solid #22262E;border-radius:0;background:transparent;color:#22262E;cursor:pointer;transition:.25s}
#wSkip:hover{background:#22262E;color:#FBF7F0}
@media (max-width:640px){.w-win{border-width:10px}.w-tag{font-size:13px;letter-spacing:3px;padding:10px 8px 12px}
.w-head h1{letter-spacing:8px}}
@media (prefers-reduced-motion:reduce){.w-cue{animation:none}
.w-leaf,.w-wall,.w-tag,.w-latch{transition-duration:.15s}}
@media print{#gate{display:none}}
"""

JS = """
(function(){
var gate=document.getElementById('gate'),wall=document.getElementById('wWall'),win=document.getElementById('wWin');
var snow=document.getElementById('wSnow'),gust=document.getElementById('wGust');
var latch=document.getElementById('wLatch'),skip=document.getElementById('wSkip'),cue=document.getElementById('wCue');
var reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
var sctx=snow.getContext('2d'),gctx=gust.getContext('2d');
var DPR=Math.min(devicePixelRatio||1,2),SW=0,SH=0,GW=0,GH=0;
var phase='idle',flakes=[],gusts=[],raf=0,t0=performance.now();
function size(){var r=win.getBoundingClientRect();SW=Math.max(2,r.width-0);SH=Math.max(2,r.height-0);
 snow.width=SW*DPR;snow.height=SH*DPR;sctx.setTransform(DPR,0,0,DPR,0,0);
 var g=gate.getBoundingClientRect();GW=g.width;GH=Math.max(g.height,innerHeight);
 gust.width=GW*DPR;gust.height=GH*DPR;gust.style.width=GW+'px';gust.style.height=GH+'px';
 gctx.setTransform(DPR,0,0,DPR,0,0);}
function initSnow(){flakes=[];var n=Math.min(170,Math.round(SW*SH/6200));
 for(var i=0;i<n;i++){var z=.3+Math.random()*.7;
  flakes.push({x:Math.random()*SW,y:Math.random()*SH,z:z,r:z*2.5+.6,
   vy:z*34+12,ph:Math.random()*6.28,a:z*.6+.35});}}
function drawSnow(t,dt){sctx.clearRect(0,0,SW,SH);
 var wind=Math.sin(t/2600)*14+8;
 for(var i=0;i<flakes.length;i++){var f=flakes[i];
  f.y+=f.vy*dt;f.x+=(wind*f.z+Math.sin(t/900+f.ph)*9*f.z)*dt;
  if(f.y>SH+4){f.y=-4;f.x=Math.random()*SW}
  if(f.x>SW+4)f.x=-4;if(f.x<-4)f.x=SW+4;
  sctx.beginPath();sctx.arc(f.x,f.y,f.r,0,7);
  sctx.fillStyle='rgba(255,255,255,'+f.a.toFixed(3)+')';sctx.fill();}}
function spawnGust(){var b=win.getBoundingClientRect(),g=gate.getBoundingClientRect();
 var x0=b.left-g.left,y0=b.top-g.top;gusts=[];
 for(var i=0;i<46;i++){var z=.4+Math.random()*.6;
  gusts.push({x:x0+Math.random()*b.width,y:y0+Math.random()*b.height*.8,
   vx:(Math.random()-.5)*120*z,vy:60*z+30,r:z*3+1.2,life:1,decay:.5+Math.random()*.4});}}
function drawGust(dt){gctx.clearRect(0,0,GW,GH);
 for(var i=0;i<gusts.length;i++){var p=gusts[i];if(p.life<=0)continue;
  p.x+=p.vx*dt;p.y+=p.vy*dt;p.vy+=26*dt;p.life-=p.decay*dt;
  gctx.beginPath();gctx.arc(p.x,p.y,p.r,0,7);
  gctx.fillStyle='rgba(226,234,236,'+Math.max(0,p.life*.95).toFixed(3)+')';gctx.fill();
  gctx.strokeStyle='rgba(46,90,99,'+Math.max(0,p.life*.3).toFixed(3)+')';gctx.lineWidth=.8;gctx.stroke();}}
function loop(t){var dt=Math.min(.05,(t-t0)/1000);t0=t;
 drawSnow(t,dt);drawGust(dt);raf=requestAnimationFrame(loop);}
function setOrigin(){var b=win.getBoundingClientRect(),w=wall.getBoundingClientRect();
 wall.style.transformOrigin=(b.left-w.left+b.width/2)+'px '+(b.top-w.top+b.height/2)+'px';}
function enter(fast){phase='done';if(fast)gate.classList.add('instant');
 gate.classList.add('entered');gate.setAttribute('aria-hidden','true');
 setTimeout(function(){cancelAnimationFrame(raf);raf=0;},fast?120:700);}
function open(){if(phase!=='idle')return;phase='open';gate.classList.add('open');
 cue.textContent='窗已推开 · 雪粒入屋';spawnGust();
 if(reduce){enter(true);return;}
 setTimeout(function(){if(phase!=='open')return;phase='push';setOrigin();gate.classList.add('push');},700);
 setTimeout(function(){if(phase==='push'||phase==='open')enter(false);},2350);}
function reset(){phase='idle';gate.classList.remove('open','push','entered','instant');
 gate.removeAttribute('aria-hidden');wall.style.transform='';gusts=[];
 cue.textContent='窗外落雪。点击窗闩或任意一卷，推窗而入。';
 if(!raf){t0=performance.now();raf=requestAnimationFrame(loop);}}
latch.addEventListener('click',open);
latch.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();open();}});
Array.prototype.forEach.call(gate.querySelectorAll('.w-tag'),function(t){t.addEventListener('click',open);});
skip.addEventListener('click',function(){if(phase==='done')return;
 if(phase==='idle'){gate.classList.add('open');}enter(true);});
var navGate=document.querySelector("nav a[href='#gate']");
if(navGate)navGate.addEventListener('click',function(){if(phase==='done')reset();});
addEventListener('resize',function(){size();initSnow();});
size();initSnow();
if(reduce){drawSnow(0,0);}else{raf=requestAnimationFrame(loop);}
if(location.hash==='#body'||location.hash==='#deep'){gate.style.display='none';}
if(location.hash==='#wopen'){setTimeout(open,80);}
if(location.hash==='#went'){gate.classList.add('open');enter(true);}
})();
"""


def scene():
    return "<style>" + CSS + "</style>" + SCENE + "<script>" + JS + "</script>"