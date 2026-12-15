# -*- coding: utf-8 -*-
"""开卷动画「风月宝鉴」：深夜书房 → 拭雾 → 翻面 → 墨字粒子 → 文体指纹主图 → 水墨展卷。
自包含：Canvas + SVG + CSS，无外部依赖；数据全部来自 hero.build_data()。"""
import json

UI_TEXT = (
    "深夜书房一鉴照两面風月寶鑑镜里是美人背白骨移近拭雾点击翻面 skip"
    "跳过动画直看结论展卷文体指纹基准线曹雪芹前八十回黛青程高本后四十回赭金癸酉本"
    "越远越偏离越近越贴近悬停任一指标看数值与出处脂本前80回口径每千字全书合计块均"
    "2000字块均值标准差倍偏离程度出处虚字之便乎被吗语气词句法平均句长对话占比词汇丰富度"
    "MTLDHDDYuleK用词集中度指数次千字字句族真迹之辨续书疑云字里行间的指纹"
    "粒子取自前八十回真实字频共个汉字出现次墨色文字重组为下图点击任意处或按空格继续"
    "正在重组墨字请稍候基准曹雪芹前八十回文体指纹程高后四十回癸酉后二十八回"
    "偏离基准标准差倍数值口径出处红楼梦庚辰本程甲本吴氏石头记增删试评本"
    "BurrowsDeltaStamatatosMcCarthyJarvisMTLDHD-DYuleTweedieBaayenS6S15S4"
    "0123456789.,%|·—～-（）()《》「」『』、。！？：；…abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
)


def scene(data, fontcss):
    D = json.dumps(data, ensure_ascii=False)
    verse = "".join(f"<span>{l}</span>" for l in data["lines"])
    return (
        "<style>" + fontcss + HERO_CSS + "</style>"
        "<section id='gate' aria-label='开卷动画：风月宝鉴'>"
        "<svg width='0' height='0' style='position:absolute' aria-hidden='true'>"
        "<filter id='gRough'><feTurbulence type='fractalNoise' baseFrequency='0.012 0.02' numOctaves='3' seed='7'/>"
        "<feDisplacementMap in='SourceGraphic' scale='26'/></filter>"
        "<filter id='gGrain'><feTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' seed='3'/>"
        "<feColorMatrix type='saturate' values='0'/></filter>"
        "<linearGradient id='gGold' x1='0' y1='0' x2='1' y2='1'>"
        "<stop offset='0' stop-color='#F0D89A'/><stop offset='.45' stop-color='#C9A227'/>"
        "<stop offset='.72' stop-color='#8C6B1F'/><stop offset='1' stop-color='#E4C87E'/></linearGradient>"
        "<radialGradient id='gBronze'><stop offset='0' stop-color='#3A3A44'/>"
        "<stop offset='.7' stop-color='#23242C'/><stop offset='1' stop-color='#15161C'/></radialGradient>"
        "<radialGradient id='gMoon'><stop offset='0' stop-color='#F3EAD8' stop-opacity='.5'/>"
        "<stop offset='1' stop-color='#F3EAD8' stop-opacity='0'/></radialGradient>"
        "</svg>"
        "<div class='g-dark'><div class='g-grain'></div><div class='g-moon'></div>"
        "<div class='g-lattice'></div><div class='g-desk'></div></div>"
        "<div class='g-paper'><div class='g-grain'></div><div class='g-blot b1'></div>"
        "<div class='g-blot b2'></div><div class='g-blot b3'></div></div>"
        "<canvas id='gDust'></canvas>"
        "<div class='g-stage'>"
        "<div class='g-candle' id='gCandle'><div class='g-glow'></div><div class='g-halo'></div>"
        "<div class='g-flame'><i class='f1'></i><i class='f2'></i><i class='f3'></i></div>"
        "<div class='g-wick'></div><div class='g-wax'></div><div class='g-dish'></div></div>"
        "<div class='g-mirror' id='gMirror'><div class='g-m3d' id='gM3d'>"
        "<div class='g-front'>"
        + FRAME_SVG +
        "<div class='g-face'><div class='g-verse'>" + verse + "</div>"
        "<canvas id='gFog'></canvas><div class='g-sheen'></div>"
        "<div class='g-hint'>移近拭雾 · 点击翻面</div></div>"
        "<div class='g-tag'>風月寶鑑</div></div>"
        "<div class='g-back'>" + BEAUTY_SVG + "<div class='g-backword'>反面</div></div>"
        "</div></div>"
        "<div class='g-title' id='gTitle'><div class='g-eyebrow'>深夜书房 · 一鉴照两面</div>"
        "<h1>風月寶鑑</h1>"
        "<p>镜里是美人，镜背是白骨。<br>这一面照见的，是续书者的手。</p>"
        "<div class='g-cue' id='gCue'>鼠标移近，拭开雾气；点击镜面，翻到反面。</div></div>"
        "</div>"
        "<canvas id='gInk'></canvas>"
        "<div class='g-vhead' id='gVhead'><div class='g-eyebrow'>墨字重组 · 前八十回真实字频</div>"
        "<h2>文体指纹 · 谁更贴近曹雪芹</h2>"
        "<div class='g-legend'><span class='lg base'><i></i>朱砂基准 · 曹雪芹前八十回</span>"
        "<span class='lg c'><i></i>黛青 · 程高本后四十回</span>"
        "<span class='lg g'><i></i>赭金 · 癸酉本后二十八回</span></div>"
        "<p class='g-note'>线离朱砂基准越近，笔性越贴近雪芹。悬停任一指标，看数值与出处。</p></div>"
        "<div id='gTip' role='tooltip'></div>"
        "<div class='g-actions'><button id='gSkip' class='g-btn ghost'>跳过动画 · 直看结论</button>"
        "<button id='gOpen' class='g-btn'>展卷</button></div>"
        "<div id='gWash'><i></i><i></i><i></i></div>"
        "</section>"
        "<script>" + HERO_JS.replace("__DATA__", D) + "</script>"
    )


FRAME_SVG = """
<svg class='g-frame' viewBox='0 0 400 400' aria-hidden='true'>
<rect x='8' y='8' width='384' height='384' fill='url(#gBronze)' stroke='url(#gGold)' stroke-width='7'/>
<rect x='24' y='24' width='352' height='352' fill='none' stroke='url(#gGold)' stroke-width='2.2' opacity='.85'/>
<rect x='37' y='37' width='326' height='326' fill='none' stroke='#C9A227' stroke-width='.9' opacity='.5'/>
<rect x='50' y='50' width='300' height='300' fill='#0E1015' opacity='.5'/>
<g fill='none' stroke='url(#gGold)' stroke-width='2.4' stroke-linecap='round'>
<g id='gScroll'>
<path d='M200 26 C 214 40, 214 54, 200 62 C 186 54, 186 40, 200 26 Z'/>
<path d='M200 62 C 224 70, 236 86, 232 104 C 214 100, 202 86, 200 62'/>
<path d='M200 62 C 176 70, 164 86, 168 104 C 186 100, 198 86, 200 62'/>
<path d='M232 104 C 246 112, 250 126, 244 136'/>
<path d='M168 104 C 154 112, 150 126, 156 136'/>
<circle cx='200' cy='44' r='3.4' fill='#E4C87E' stroke='none'/>
</g>
<use href='#gScroll' transform='rotate(45 200 200)'/><use href='#gScroll' transform='rotate(90 200 200)'/>
<use href='#gScroll' transform='rotate(135 200 200)'/><use href='#gScroll' transform='rotate(180 200 200)'/>
<use href='#gScroll' transform='rotate(225 200 200)'/><use href='#gScroll' transform='rotate(270 200 200)'/>
<use href='#gScroll' transform='rotate(315 200 200)'/>
</g>
<g fill='none' stroke='#C9A227' stroke-width='1.1' opacity='.55'>
<path d='M104 300 q 22 -14 44 0 q 22 14 44 0'/><path d='M208 300 q 22 -14 44 0 q 22 14 44 0'/>
<path d='M104 100 q 22 14 44 0 q 22 -14 44 0'/><path d='M208 100 q 22 14 44 0 q 22 -14 44 0'/>
</g>
</svg>
"""

BEAUTY_SVG = """
<svg class='g-beauty' viewBox='0 0 300 300' aria-hidden='true'>
<g fill='none' stroke='#2B2B33' stroke-linecap='round' stroke-linejoin='round'>
<path d='M150 62 C 132 62, 122 76, 124 92 C 126 108, 138 118, 150 118 C 162 118, 174 108, 176 92 C 178 76, 168 62, 150 62 Z' fill='#2B2B33' opacity='.88' stroke='none'/>
<path d='M138 60 C 132 44, 146 34, 158 40 C 170 46, 168 60, 160 64' stroke-width='7' opacity='.85'/>
<path d='M164 46 l 16 -10' stroke='#C9A227' stroke-width='3'/>
<circle cx='182' cy='34' r='3.6' fill='#C9A227' stroke='none'/>
<path d='M150 118 C 148 132, 146 140, 140 150' stroke-width='6' opacity='.8'/>
<path d='M140 150 C 112 162, 96 196, 92 244 C 118 254, 182 254, 208 244 C 204 196, 188 162, 160 150 C 154 140, 152 132, 150 118'
 stroke-width='5' fill='#2B2B33' fill-opacity='.16'/>
<path d='M104 200 C 128 212, 172 212, 196 200' stroke-width='2.4' opacity='.5'/>
<path d='M96 232 C 126 244, 174 244, 204 232' stroke-width='2.4' opacity='.4'/>
<path d='M126 168 C 108 186, 100 210, 100 232' stroke-width='2.2' opacity='.45'/>
<path d='M174 168 C 192 186, 200 210, 200 232' stroke-width='2.2' opacity='.45'/>
</g>
<g fill='#2B2B33' opacity='.2'>
<ellipse cx='150' cy='262' rx='72' ry='9'/>
</g>
</svg>
"""

HERO_CSS = """
#gate,#gate *{box-sizing:border-box}
#gate{position:relative;min-height:100vh;overflow:hidden;background:#12141A;color:#F3EAD8;
font-family:'HeroSerif','Noto Serif SC','Source Han Serif SC',STSong,'KaiTi',serif;
isolation:isolate}
#gate .g-grain{position:absolute;inset:0;filter:url(#gGrain);opacity:.055;pointer-events:none;mix-blend-mode:overlay}
.g-dark{position:absolute;inset:0;background:
radial-gradient(120% 90% at 22% 78%,rgba(201,162,39,.16),transparent 55%),
radial-gradient(90% 70% at 78% 12%,rgba(90,120,140,.14),transparent 60%),
linear-gradient(160deg,#191C24 0%,#12141A 55%,#0E1015 100%);
transition:opacity 1.1s ease}
.g-moon{position:absolute;right:6%;top:4%;width:340px;height:340px;border-radius:50%;
background:url(#gMoon);background:radial-gradient(circle,rgba(243,234,216,.16),transparent 68%);filter:blur(2px)}
.g-lattice{position:absolute;right:4%;top:6%;width:270px;height:330px;opacity:.12;
background-image:linear-gradient(#C9A227 1.4px,transparent 1.4px),linear-gradient(90deg,#C9A227 1.4px,transparent 1.4px);
background-size:46px 46px;border:2px solid rgba(201,162,39,.5);border-radius:0;
mask-image:radial-gradient(circle at 50% 40%,#000 40%,transparent 78%)}
.g-desk{position:absolute;left:0;right:0;bottom:0;height:24vh;
background:linear-gradient(180deg,rgba(46,36,26,0),rgba(38,29,21,.85) 42%,rgba(24,19,14,.95));
border-top:1px solid rgba(201,162,39,.14)}
.g-paper{position:absolute;inset:0;opacity:0;pointer-events:none;transition:opacity 1.2s ease;
background:radial-gradient(circle at 18% 12%,rgba(201,162,39,.09),transparent 46%),
radial-gradient(circle at 84% 26%,rgba(58,110,165,.07),transparent 50%),#FBF7F0}
.g-blot{position:absolute;border-radius:50%;background:rgba(34,38,46,.1);filter:blur(26px) url(#gRough);
transform:scale(0);transition:transform 1.5s cubic-bezier(.2,.7,.2,1),opacity 1.5s}
.g-blot.b1{left:8%;top:18%;width:340px;height:300px}
.g-blot.b2{right:6%;bottom:12%;width:420px;height:340px;background:rgba(181,52,42,.08)}
.g-blot.b3{left:44%;top:52%;width:300px;height:260px;background:rgba(201,162,39,.09)}
#gate.paper .g-paper{opacity:1}
#gate.paper .g-dark{opacity:0}
#gate.paper .g-blot{transform:scale(1)}
#gate.paper{color:#22262E}
#gDust,#gInk{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
#gInk{pointer-events:none;z-index:6}
#gate.vizon #gInk{pointer-events:auto}
#gate.vizon .g-stage{pointer-events:none}
#gate.instant *,#gate.instant{transition:none !important;animation:none !important}
.g-stage{position:relative;z-index:4;min-height:100vh;display:flex;align-items:center;justify-content:center;
gap:clamp(20px,5vw,86px);padding:96px 26px 120px;flex-wrap:wrap}
/* 烛 */
.g-candle{position:relative;width:120px;height:300px;flex:none;transition:opacity .8s}
.g-wax{position:absolute;bottom:26px;left:44px;width:32px;height:132px;border-radius:8px 8px 4px 4px;
background:linear-gradient(90deg,#8C6B4A,#E8D6B4 38%,#C9AE86 72%,#7A5C3E);box-shadow:0 0 24px rgba(201,162,39,.2)}
.g-dish{position:absolute;bottom:12px;left:22px;width:76px;height:18px;border-radius:50%;
background:linear-gradient(180deg,#C9A227,#6E5320);box-shadow:0 8px 22px rgba(0,0,0,.5)}
.g-wick{position:absolute;bottom:156px;left:58px;width:3px;height:12px;background:#2B2118;border-radius:2px}
.g-flame{position:absolute;bottom:164px;left:44px;width:32px;height:64px;transform-origin:50% 100%;
animation:gFlick 2.6s ease-in-out infinite}
.g-flame i{position:absolute;left:50%;bottom:0;transform:translateX(-50%);border-radius:50% 50% 46% 46%/64% 64% 36% 36%;
filter:blur(.4px)}
.g-flame .f1{width:26px;height:56px;background:radial-gradient(circle at 50% 78%,#FFF3C4 0%,#F5C542 34%,#E07B23 66%,rgba(224,123,35,0) 100%);
animation:gF1 1.7s ease-in-out infinite;opacity:.92}
.g-flame .f2{width:15px;height:34px;background:radial-gradient(circle at 50% 80%,#FFFDF0 0%,#FFE9A8 46%,rgba(255,233,168,0) 100%);
animation:gF2 1.15s ease-in-out infinite}
.g-flame .f3{width:7px;height:14px;bottom:2px;background:radial-gradient(circle,#9CC7E8,rgba(156,199,232,0));opacity:.7}
.g-glow{position:absolute;bottom:120px;left:-96px;width:312px;height:312px;border-radius:50%;
background:radial-gradient(circle,rgba(245,197,66,.3),rgba(224,123,35,.12) 42%,transparent 70%);
animation:gBreath 3.4s ease-in-out infinite;pointer-events:none}
.g-halo{position:absolute;bottom:-6px;left:-70px;width:260px;height:60px;border-radius:50%;
background:radial-gradient(ellipse,rgba(245,197,66,.24),transparent 70%);animation:gBreath 3.4s ease-in-out infinite}
@keyframes gFlick{0%,100%{transform:rotate(-1.6deg) scaleY(1)}25%{transform:rotate(1.8deg) scaleY(1.06)}
50%{transform:rotate(-.8deg) scaleY(.96)}75%{transform:rotate(2.2deg) scaleY(1.04)}}
@keyframes gF1{0%,100%{height:56px;width:26px}50%{height:62px;width:23px}}
@keyframes gF2{0%,100%{height:34px;opacity:.95}50%{height:28px;opacity:.8}}
@keyframes gBreath{0%,100%{opacity:.78;transform:scale(1)}50%{opacity:1;transform:scale(1.07)}}
/* 镜 */
.g-mirror{position:relative;width:min(400px,74vw);aspect-ratio:1;flex:none;perspective:1400px;cursor:pointer;
transition:opacity .7s ease,transform .7s ease}
.g-m3d{position:relative;width:100%;height:100%;transform-style:preserve-3d;
transition:transform 1.15s cubic-bezier(.55,.06,.24,1)}
.g-mirror.flipped .g-m3d{transform:rotateY(180deg)}
.g-mirror.gone{opacity:0;transform:scale(.94)}
.g-front,.g-back{position:absolute;inset:0;backface-visibility:hidden;border-radius:0}
.g-back{transform:rotateY(180deg);background:radial-gradient(circle at 42% 34%,#F3EAD8,#D8CDB6 62%,#B9AE97);
display:flex;align-items:center;justify-content:center;box-shadow:inset 0 0 60px rgba(43,43,51,.35)}
.g-frame{position:absolute;inset:0;width:100%;height:100%;filter:drop-shadow(0 18px 40px rgba(0,0,0,.55))}
.g-face{position:absolute;left:12.5%;top:12.5%;width:75%;height:75%;border-radius:0;overflow:hidden;
background:radial-gradient(circle at 38% 30%,#2A2E38,#171A21 62%,#0D0F14)}
.g-verse{position:absolute;inset:0;display:flex;flex-direction:row-reverse;justify-content:center;gap:14px;
padding:16% 12%;writing-mode:vertical-rl;font-size:clamp(13px,1.5vw,17px);letter-spacing:5px;
color:rgba(243,234,216,.66);text-shadow:0 0 12px rgba(201,162,39,.22);line-height:1.5}
.g-verse span{opacity:.85}
#gFog{position:absolute;inset:0;width:100%;height:100%}
.g-sheen{position:absolute;inset:0;border-radius:0;pointer-events:none;
background:linear-gradient(128deg,rgba(243,234,216,.16) 0%,transparent 34%,transparent 66%,rgba(201,162,39,.1) 100%);
animation:gSheen 5.2s ease-in-out infinite}
@keyframes gSheen{0%,100%{opacity:.5}50%{opacity:.95}}
.g-hint{position:absolute;left:0;right:0;bottom:9%;text-align:center;font-size:12.5px;letter-spacing:2px;
color:rgba(243,234,216,.62);pointer-events:none;transition:opacity .5s}
.g-tag{position:absolute;left:0;right:0;bottom:-2px;text-align:center;font-size:15px;letter-spacing:8px;
color:#C9A227;text-shadow:0 2px 10px rgba(0,0,0,.6)}
.g-beauty{width:78%;height:78%;opacity:.9}
.g-backword{position:absolute;right:14%;top:16%;writing-mode:vertical-rl;font-size:15px;letter-spacing:6px;color:#6B6252}
/* 标题 */
.g-title{max-width:430px;transition:opacity .8s,transform .8s}
.g-eyebrow{font-size:13px;letter-spacing:5px;color:#C9A227;margin-bottom:14px}
.g-title h1{font-size:clamp(46px,7vw,78px);margin:0 0 18px;letter-spacing:10px;font-weight:700;
color:#F3EAD8;text-shadow:0 6px 30px rgba(0,0,0,.5)}
.g-title p{font-size:16.5px;line-height:2.1;color:rgba(243,234,216,.8);margin:0 0 20px;letter-spacing:1px}
.g-cue{font-size:13.5px;color:rgba(201,162,39,.9);letter-spacing:1.5px;border-left:2px solid rgba(201,162,39,.5);
padding-left:12px;animation:gCue 3s ease-in-out infinite}
@keyframes gCue{0%,100%{opacity:.6}50%{opacity:1}}
#gate.paper .g-title,#gate.paper .g-candle{opacity:0;pointer-events:none}
/* 主图 */
.g-vhead{position:absolute;z-index:7;left:0;right:0;top:clamp(20px,5vh,54px);text-align:center;
opacity:0;transform:translateY(12px);transition:opacity .9s,transform .9s;pointer-events:none;padding:0 20px}
.g-vhead.on{opacity:1;transform:none}
.g-vhead h2{font-size:clamp(24px,3.4vw,36px);margin:6px 0 12px;letter-spacing:3px;font-weight:700}
.g-legend{display:flex;gap:18px;justify-content:center;flex-wrap:wrap;font-size:13.5px;color:#5A6270}
.g-legend .lg{display:inline-flex;align-items:center;gap:7px}
.g-legend i{width:22px;height:3px;border-radius:0;display:inline-block}
.lg.base i{background:#B5342A}.lg.c i{background:#2E5A63}.lg.g i{background:#B8863B}
.g-note{font-size:13px;color:#8A8578;margin:10px 0 0;letter-spacing:.6px}
#gTip{position:absolute;z-index:9;max-width:340px;background:rgba(255,255,255,.97);color:#22262E;
border:1px solid #E6E1D8;border-left:4px solid #B5342A;border-radius:0;padding:12px 15px;font-size:13.4px;
line-height:1.85;box-shadow:0 12px 34px rgba(34,38,46,.16);opacity:0;pointer-events:none;transition:opacity .18s;
font-family:'HeroSerif','KaiTi',serif}
#gTip.on{opacity:1}
#gTip h4{margin:0 0 6px;font-size:15.5px;letter-spacing:1px}
#gTip .tr{display:flex;justify-content:space-between;gap:14px}
#gTip .tr b{font-weight:700}
#gTip .cite{margin-top:8px;padding-top:7px;border-top:1px dashed #E6E1D8;color:#6B7280;font-size:12.4px}
.g-actions{position:absolute;z-index:8;left:0;right:0;bottom:clamp(18px,4vh,40px);display:flex;gap:14px;
justify-content:center;flex-wrap:wrap}
.g-btn{font-family:inherit;font-size:15px;letter-spacing:3px;padding:11px 30px;border-radius:0;cursor:pointer;
border:1px solid #C9A227;background:linear-gradient(120deg,#C9A227,#A8861F);color:#1B1E26;font-weight:700;
box-shadow:0 8px 24px rgba(201,162,39,.24);transition:.25s}
.g-btn:hover{transform:translateY(-2px);box-shadow:0 12px 30px rgba(201,162,39,.34)}
.g-btn.ghost{background:transparent;color:inherit;border-color:currentColor;opacity:.62;font-weight:400;box-shadow:none}
.g-btn.ghost:hover{opacity:1}
#gOpen{display:none}
#gOpen.on{display:inline-block}
/* 水墨转场 */
#gWash{position:absolute;inset:0;z-index:12;pointer-events:none;opacity:0}
#gWash i{position:absolute;border-radius:0;background:#22262E;filter:blur(18px) url(#gRough);
transform:scale(0);opacity:.9}
#gWash i:nth-child(1){left:20%;top:30%;width:60vw;height:60vw}
#gWash i:nth-child(2){right:10%;bottom:10%;width:46vw;height:46vw;background:#B5342A;opacity:.5}
#gWash i:nth-child(3){left:40%;top:10%;width:38vw;height:38vw;background:#C9A227;opacity:.4}
#gWash.go{opacity:1;transition:opacity .3s}
#gWash.go i{transform:scale(2.6);transition:transform 1.05s cubic-bezier(.3,.6,.2,1),opacity 1.05s}
#gWash.fade{opacity:0;transition:opacity .7s}
@media (max-width:860px){.g-stage{gap:26px;padding-top:78px}.g-candle{transform:scale(.72);height:220px}
.g-title{max-width:100%;text-align:center}.g-cue{border-left:0;padding-left:0}}
@media (prefers-reduced-motion:reduce){.g-flame,.g-flame i,.g-glow,.g-halo,.g-sheen,.g-cue{animation:none}
.g-m3d,.g-dark,.g-paper,.g-blot{transition-duration:.01s}}
@media print{#gate{min-height:auto;page-break-after:always}.g-actions,#gDust{display:none}}
"""

HERO_JS = """
(function(){
var D=__DATA__;
var gate=document.getElementById('gate'),dust=document.getElementById('gDust'),ink=document.getElementById('gInk');
var mirror=document.getElementById('gMirror'),m3d=document.getElementById('gM3d'),fog=document.getElementById('gFog');
var tip=document.getElementById('gTip'),vhead=document.getElementById('gVhead'),openBtn=document.getElementById('gOpen');
var skip=document.getElementById('gSkip'),wash=document.getElementById('gWash'),cue=document.getElementById('gCue');
var reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
var dctx=dust.getContext('2d'),ctx=ink.getContext('2d'),fctx=fog.getContext('2d');
var W=0,H=0,DPR=Math.min(devicePixelRatio||1,2),phase='idle',motes=[],parts=[],viz=null,hover=-1,t0=performance.now();
var COL={base:'#B5342A',c:'#2E5A63',g:'#B8863B',ink:'#2B2B33',paper:'#FBF7F0',muted:'#8A8578'};
var GROUPS=['脂本前80','程高后40','癸酉后28'];
function size(){var r=gate.getBoundingClientRect();W=r.width;H=Math.max(r.height,innerHeight);
 [dust,ink].forEach(function(c){c.width=W*DPR;c.height=H*DPR;c.style.width=W+'px';c.style.height=H+'px';});
 dctx.setTransform(DPR,0,0,DPR,0,0);ctx.setTransform(DPR,0,0,DPR,0,0);
 var fr=fog.getBoundingClientRect();fog.width=Math.max(2,fr.width*DPR);fog.height=Math.max(2,fr.height*DPR);
 fctx.setTransform(DPR,0,0,DPR,0,0);paintFog();layout();}
function paintFog(){var w=fog.width/DPR,h=fog.height/DPR;fctx.clearRect(0,0,w,h);
 fctx.globalCompositeOperation='source-over';
 var g=fctx.createRadialGradient(w*.42,h*.36,10,w*.5,h*.5,w*.62);
 g.addColorStop(0,'rgba(226,222,210,.8)');g.addColorStop(.6,'rgba(206,203,192,.76)');g.addColorStop(1,'rgba(178,176,166,.88)');
 fctx.fillStyle=g;fctx.fillRect(0,0,w,h);
 for(var i=0;i<260;i++){var x=Math.random()*w,y=Math.random()*h,r=Math.random()*26+6;
  fctx.fillStyle='rgba(255,255,255,'+(Math.random()*.05)+')';fctx.beginPath();fctx.arc(x,y,r,0,7);fctx.fill();}
 fctx.fillStyle='rgba(120,120,116,.06)';
 for(var j=0;j<90;j++){fctx.beginPath();fctx.arc(Math.random()*w,Math.random()*h,Math.random()*40+10,0,7);fctx.fill();}}
function wipe(x,y,r){fctx.globalCompositeOperation='destination-out';
 var g=fctx.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,'rgba(0,0,0,.95)');g.addColorStop(.55,'rgba(0,0,0,.55)');
 g.addColorStop(1,'rgba(0,0,0,0)');fctx.fillStyle=g;fctx.beginPath();fctx.arc(x,y,r,0,7);fctx.fill();
 fctx.globalCompositeOperation='source-over';}
/* 微尘 */
function initMotes(){motes=[];for(var i=0;i<78;i++)motes.push({x:Math.random()*W,y:Math.random()*H,
 r:Math.random()*1.7+.4,vx:(Math.random()-.5)*.13,vy:-(Math.random()*.16+.03),a:Math.random()*.5+.12,p:Math.random()*6.28});}
function drawMotes(t){dctx.clearRect(0,0,W,H);if(gate.classList.contains('paper'))return;
 for(var i=0;i<motes.length;i++){var m=motes[i];m.x+=m.vx+Math.sin(t/2600+m.p)*.08;m.y+=m.vy;
  if(m.y<-6){m.y=H+6;m.x=Math.random()*W}if(m.x<-6)m.x=W+6;if(m.x>W+6)m.x=-6;
  var a=m.a*(.6+.4*Math.sin(t/900+m.p));dctx.beginPath();dctx.arc(m.x,m.y,m.r,0,7);
  dctx.fillStyle='rgba(240,216,154,'+a.toFixed(3)+')';dctx.fill();}}
/* 主图布局 */
function layout(){var rows=D.rows,n=rows.length;
 var padTop=Math.min(252,H*.30),padBot=142,labelW=Math.min(168,W*.2);
 var plotL=labelW+34,plotR=W-40,cx=(plotL+plotR)/2;
 var rowH=Math.max(38,Math.min(62,(H-padTop-padBot)/n));
 var unit=Math.min(46,(plotR-cx)/3.6);
 var pts={c:[],g:[]};
 rows.forEach(function(r,i){var y=padTop+rowH*(i+.5);
  var f=function(z){return Math.sqrt(Math.min(Math.abs(z),12))*unit};
  pts.c.push({x:cx-f(r.z['程高后40']),y:y});pts.g.push({x:cx+f(r.z['癸酉后28']),y:y});});
 viz={rows:rows,n:n,cx:cx,padTop:padTop,rowH:rowH,plotL:plotL,plotR:plotR,labelW:labelW,pts:pts,
  y0:padTop,y1:padTop+rowH*n};}
function thread(ps){ctx.beginPath();ctx.moveTo(ps[0].x,ps[0].y);
 for(var i=0;i<ps.length-1;i++){var a=ps[i],b=ps[i+1],mx=(a.x+b.x)/2;
  ctx.bezierCurveTo(mx,a.y,mx,b.y,b.x,b.y);}ctx.stroke();}
function drawViz(alpha){if(!viz)return;var v=viz;ctx.save();ctx.globalAlpha=alpha;
 ctx.lineCap='round';ctx.lineJoin='round';
 /* 宣纸底线 */
 ctx.strokeStyle='rgba(34,38,46,.07)';ctx.lineWidth=1;
 for(var i=0;i<v.n;i++){var y=v.padTop+v.rowH*(i+.5);ctx.beginPath();ctx.moveTo(v.plotL,y);ctx.lineTo(v.plotR,y);ctx.stroke();}
 /* 朱砂基准 */
 ctx.strokeStyle=COL.base;ctx.lineWidth=3.4;ctx.shadowColor='rgba(181,52,42,.28)';ctx.shadowBlur=10;
 ctx.beginPath();ctx.moveTo(v.cx,v.y0-16);ctx.lineTo(v.cx,v.y1+16);ctx.stroke();ctx.shadowBlur=0;
 ctx.fillStyle=COL.base;ctx.beginPath();ctx.arc(v.cx,v.y0-16,4.6,0,7);ctx.fill();
 ctx.beginPath();ctx.arc(v.cx,v.y1+16,4.6,0,7);ctx.fill();
 /* 两条线程 */
 [['c',COL.c],['g',COL.g]].forEach(function(p){var ps=v.pts[p[0]];
  ctx.strokeStyle=p[1];ctx.lineWidth=2.6;ctx.globalAlpha=alpha*.92;thread(ps);
  ctx.globalAlpha=alpha;ps.forEach(function(q,i){var hot=(hover===i);
   ctx.beginPath();ctx.arc(q.x,q.y,hot?6.4:4.2,0,7);ctx.fillStyle=p[1];ctx.fill();
   if(hot){ctx.beginPath();ctx.arc(q.x,q.y,11,0,7);ctx.strokeStyle=p[1];ctx.lineWidth=1.2;ctx.globalAlpha=alpha*.45;ctx.stroke();ctx.globalAlpha=alpha;}
   ctx.fillStyle='rgba(34,38,46,.62)';ctx.font='12px HeroSerif, KaiTi, serif';ctx.textAlign=p[0]==='c'?'right':'left';
   ctx.fillText(fmt(v.rows[i],p[0]==='c'?'程高后40':'癸酉后28'),q.x+(p[0]==='c'?-10:10),q.y+4);});});
 /* 指标名 */
 ctx.textAlign='right';ctx.font='15px HeroSerif, KaiTi, serif';
 v.rows.forEach(function(r,i){var y=v.padTop+v.rowH*(i+.5);
  ctx.fillStyle=(hover===i)?COL.base:'rgba(34,38,46,.86)';
  ctx.fillText(r.label,v.labelW,y+5);
  ctx.fillStyle='rgba(181,52,42,.78)';ctx.font='11.5px HeroSerif, KaiTi, serif';
  ctx.fillText('基准 '+fmt(r,'脂本前80')+' · '+r.unit,v.labelW,y+21);ctx.font='15px HeroSerif, KaiTi, serif';});
 /* 基准标注 */
 ctx.textAlign='center';ctx.fillStyle=COL.base;ctx.font='700 14px HeroSerif, KaiTi, serif';
 ctx.fillText('曹雪芹前八十回 · 基准',v.cx,v.y1+30);
 ctx.fillStyle='rgba(138,133,120,.9)';ctx.font='12px HeroSerif, KaiTi, serif';
 ctx.fillText('← 黛青 程高后四十回',v.cx-(v.plotR-v.plotL)*.24,v.y1+50);
 ctx.fillText('赭金 癸酉后二十八回 →',v.cx+(v.plotR-v.plotL)*.24,v.y1+50);
 ctx.restore();}
function fmt(r,g){var v=r.val[g];return (r.nd===3?v.toFixed(3):r.nd===2?v.toFixed(2):v.toFixed(1));}
/* 粒子 */
function pickChar(){var r=Math.random(),acc=0;for(var i=0;i<D.chars.length;i++){acc+=D.chars[i].w*2.6;
 if(r<=acc)return D.chars[i].c;}return D.chars[(Math.random()*D.chars.length)|0].c;}
function spawn(){var b=mirror.getBoundingClientRect(),gr=gate.getBoundingClientRect();
 var x0=b.left-gr.left,y0=b.top-gr.top,n=reduce?0:1100;parts=[];
 for(var i=0;i<n;i++){var a=Math.random()*6.283,rr=Math.sqrt(Math.random())*b.width*.42;
  var x=x0+b.width/2+Math.cos(a)*rr,y=y0+b.height/2+Math.sin(a)*rr;
  var sp=Math.random()*3.4+1.1;
  parts.push({c:pickChar(),x:x,y:y,vx:Math.cos(a)*sp,vy:Math.sin(a)*sp-.4,
   s:Math.random()*9+11,rot:(Math.random()-.5)*.7,vr:(Math.random()-.5)*.05,
   a:Math.random()*.4+.55,tx:0,ty:0,d:Math.random()*.35});}}
function targets(){if(!viz)return;var v=viz,tg=[];
 var sample=function(ps){for(var i=0;i<ps.length-1;i++){var a=ps[i],b=ps[i+1];
  for(var k=0;k<26;k++){var t=k/26,mx=(a.x+b.x)/2;
   var x=(1-t)*(1-t)*(1-t)*a.x+3*(1-t)*(1-t)*t*mx+3*(1-t)*t*t*mx+t*t*t*b.x;
   var y=(1-t)*(1-t)*(1-t)*a.y+3*(1-t)*(1-t)*t*a.y+3*(1-t)*t*t*b.y+t*t*t*b.y;tg.push([x,y]);}}
  tg.push([ps[ps.length-1].x,ps[ps.length-1].y]);};
 sample(v.pts.c);sample(v.pts.g);
 for(var y=v.y0-16;y<=v.y1+16;y+=5)tg.push([v.cx+(Math.random()-.5)*2.4,y]);
 v.rows.forEach(function(r,i){var y=v.padTop+v.rowH*(i+.5);
  for(var k=0;k<10;k++)tg.push([Math.max(8,v.labelW-8-k*9),y+(Math.random()-.5)*8]);});
 return tg;}
var gatherT=0,scatterT=0,vizA=0;
function stepParts(dt,t){var tg=phase==='gather'?targetsCached:null;
 for(var i=0;i<parts.length;i++){var p=parts[i];
  if(phase==='scatter'){p.x+=p.vx*dt*.06;p.y+=p.vy*dt*.06;p.vx*=.985;p.vy=p.vy*.985+.012;p.rot+=p.vr*dt*.06;}
  else if(phase==='gather'&&tg){var q=tg[i%tg.length],k=Math.min(1,Math.max(0,(t-gatherT)/1500-p.d));
   var e=1-Math.pow(1-k,3);p.x=p.sx+(q[0]-p.sx)*e;p.y=p.sy+(q[1]-p.sy)*e;p.rot*=.94;p.a=.55+.4*e;}
  ctx.save();ctx.translate(p.x,p.y);ctx.rotate(p.rot);ctx.globalAlpha=Math.max(0,p.a*(phase==='draw'?1-vizA:1));
  ctx.fillStyle=COL.ink;ctx.font=p.s.toFixed(1)+'px HeroSerif, KaiTi, serif';ctx.textAlign='center';
  ctx.fillText(p.c,0,0);ctx.restore();}}
var targetsCached=null;
function loop(t){var dt=Math.min(48,t-t0);t0=t;drawMotes(t);
 if(phase==='idle'){fctx.globalCompositeOperation='source-over';fctx.fillStyle='rgba(214,211,200,.0015)';
  var w=fog.width/DPR,h=fog.height/DPR;fctx.fillRect(0,0,w,h);}
 if(phase==='scatter'||phase==='gather'||phase==='draw'){ctx.clearRect(0,0,W,H);
  if(phase==='draw'){vizA=Math.min(1,(t-drawT)/900);drawViz(vizA);if(vizA>=1){phase='viz';parts=[];gate.classList.add('vizon');vhead.classList.add('on');openBtn.classList.add('on');skip.style.display='none';}}
  stepParts(dt,t);
  if(phase==='scatter'&&t-scatterT>950){phase='gather';gatherT=t;targetsCached=targets();
   parts.forEach(function(p){p.sx=p.x;p.sy=p.y;});}
  if(phase==='gather'&&t-gatherT>2050){phase='draw';drawT=t;}}
 if(phase==='viz'){ctx.clearRect(0,0,W,H);drawViz(1);}
 requestAnimationFrame(loop);}
var drawT=0;
/* 交互 */
fog.parentElement.addEventListener('pointermove',function(e){if(phase!=='idle')return;
 var b=fog.getBoundingClientRect();wipe(e.clientX-b.left,e.clientY-b.top,64);
 if(cue)cue.textContent='雾气已拭开一角 · 点击镜面，翻到反面';});
mirror.addEventListener('click',function(){if(phase!=='idle')return;flip();});
mirror.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();flip();}});
mirror.setAttribute('tabindex','0');mirror.setAttribute('role','button');
mirror.setAttribute('aria-label','风月宝鉴：点击翻面，墨字重组为文体指纹主图');
function flip(){phase='flip';mirror.classList.add('flipped');if(cue)cue.textContent='镜背美人，正在碎成墨字…';
 setTimeout(function(){mirror.classList.add('gone');spawn();
  if(reduce){gate.classList.add('paper');finish();return;}
  phase='scatter';scatterT=performance.now();
  setTimeout(function(){gate.classList.add('paper');},700);},reduce?60:1180);}
function finish(){phase='viz';vizA=1;gate.classList.add('vizon');ctx.clearRect(0,0,W,H);drawViz(1);
 vhead.classList.add('on');openBtn.classList.add('on');skip.style.display='none';
 document.getElementById('gTitle').style.opacity=0;}
ink.addEventListener('pointermove',function(e){if(phase!=='viz'||!viz)return;
 var b=ink.getBoundingClientRect(),y=e.clientY-b.top,x=e.clientX-b.left;
 var i=Math.floor((y-viz.padTop)/viz.rowH);
 if(i<0||i>=viz.n||x<viz.labelW-30){hover=-1;tip.classList.remove('on');return;}
 hover=i;var r=viz.rows[i];
 tip.innerHTML='<h4>'+r.label+'</h4>'+GROUPS.map(function(g){
  var z=r.z[g],col=g==='脂本前80'?COL.base:(g==='程高后40'?COL.c:COL.g);
  return '<div class="tr"><span style="color:'+col+'">'+g+'</span><b>'+fmt(r,g)+' '+r.unit+'</b></div>'+
   (g==='脂本前80'?'':'<div class="tr" style="color:#8A8578;font-size:12.2px"><span>偏离基准</span><span>'+
   (z>0?'+':'')+z.toFixed(2)+' 个标准差</span></div>');}).join('')+
  '<div class="cite">口径：'+(r.kind==='block'?'2000字块均值':(r.kind==='sent'?'按句数加权':'全书合计，每千字'))+
  '<br>出处：'+r.cite+'</div>';
 var tw=340,tx=Math.min(Math.max(12,x+18),W-tw-12),ty=Math.min(Math.max(12,y-40),H-220);
 tip.style.left=tx+'px';tip.style.top=ty+'px';tip.classList.add('on');});
ink.addEventListener('pointerleave',function(){hover=-1;tip.classList.remove('on');});
function openBook(){wash.classList.add('go');
 setTimeout(function(){wash.classList.add('fade');
  var el=document.getElementById('top-quick');if(el)el.scrollIntoView({behavior:reduce?'auto':'smooth',block:'start'});
  setTimeout(function(){wash.classList.remove('go');wash.classList.remove('fade');},800);},reduce?20:760);}
openBtn.addEventListener('click',openBook);
skip.addEventListener('click',function(){if(phase==='idle'||phase==='flip'){mirror.classList.add('gone');
  gate.classList.add('paper');finish();}openBook();});
addEventListener('resize',function(){size();initMotes();if(phase==='viz')drawViz(1);});
addEventListener('keydown',function(e){if(e.key===' '&&phase==='idle'&&document.activeElement===document.body){e.preventDefault();flip();}});
size();initMotes();requestAnimationFrame(loop);
if(location.hash==='#body'){gate.style.display='none';}
if(location.hash==='#deep'){gate.style.display='none';
 setTimeout(function(){var el=document.getElementById('d0');if(el)el.scrollIntoView();},300);}
if(location.hash==='#viz'){gate.classList.add('instant');mirror.classList.add('gone');gate.classList.add('paper');finish();}
if(location.hash==='#flip'){setTimeout(flip,60);}
if(location.hash==='#tip'){gate.classList.add('instant');mirror.classList.add('gone');gate.classList.add('paper');finish();
  var yy=viz.padTop+viz.rowH*4.5,xx=viz.cx+70;
  ink.dispatchEvent(new PointerEvent('pointermove',{clientX:xx,clientY:yy,bubbles:true}));}
})();
"""