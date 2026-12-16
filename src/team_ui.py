# -*- coding: utf-8 -*-
"""三人合卷的交互台共用样式与小工具。方框、楷体、朱砂黛青赭金，与全站一致。"""
import json, html


def esc(x):
    return html.escape(str(x), quote=True)


def jdump(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


CSS = """
/* ---- 合卷卷首 ---- */
.vol{margin:78px 0 30px;padding:32px 34px 28px;background:var(--card);border:1px solid var(--line);
border-left:6px solid var(--vc);border-radius:0;position:relative;overflow:hidden;
box-shadow:0 6px 18px rgba(34,38,46,.05)}
.vol .no{font-size:13px;letter-spacing:4px;color:var(--vc);font-weight:700}
.vol h2{font-family:KaiTi,'楷体',STKaiti,serif;font-size:35px;margin:8px 0 4px;letter-spacing:2px;color:var(--ink)}
.vol .by{font-size:15px;color:var(--muted)}
.vol .by b{color:var(--ink);font-size:17px;letter-spacing:1px}
.vol p{margin:12px 0 0;color:#4B5563;font-size:14.8px;max-width:880px}
.vol .big{position:absolute;right:26px;top:-24px;font-family:KaiTi,'楷体',serif;font-size:132px;
color:rgba(34,38,46,.055);line-height:1;pointer-events:none}
.vol .vnums{display:flex;flex-wrap:wrap;gap:10px;margin-top:14px}
.vol .vnums span{background:var(--soft);border:1px solid var(--line);padding:5px 12px;font-size:13px;color:#4B5563}
.vol .vnums b{color:var(--vc);font-size:14.5px}
.sec.l .sec-no{background:#2E5A63}
.sec.x .sec-no{background:#B8863B}

/* ---- 交互台共用 ---- */
.lab{background:var(--card);border:1px solid var(--line);border-radius:0;margin:20px 0;
box-shadow:0 4px 14px rgba(34,38,46,.04)}
.lab-head{display:flex;flex-wrap:wrap;align-items:center;gap:12px;padding:16px 20px;
border-bottom:1px solid var(--line);background:var(--soft)}
.lab-head h4{margin:0;font-family:KaiTi,'楷体',serif;font-size:20px;letter-spacing:1px}
.lab-head .hint{font-size:13px;color:var(--muted);flex:1;min-width:200px}
.lab-ctl{display:flex;flex-wrap:wrap;gap:10px;align-items:center;padding:14px 20px;border-bottom:1px dashed var(--line)}
.lab-ctl label{font-size:13px;color:var(--muted)}
.lab-ctl select,.lab-ctl input[type=text]{padding:6px 10px;border:1px solid var(--line);border-radius:0;
background:#fff;color:var(--ink);font-family:inherit;font-size:13.5px;max-width:220px}
.lab-ctl button{padding:7px 14px;border:1px solid var(--line);background:#fff;border-radius:0;cursor:pointer;
font-family:inherit;font-size:13.5px;color:var(--ink)}
.lab-ctl button:hover{background:var(--soft)}
.lab-ctl button.on{background:var(--ink);color:#fff;border-color:var(--ink)}
.lab-body{padding:18px 20px}
.lab-note{padding:12px 20px;border-top:1px dashed var(--line);font-size:13px;color:var(--muted)}
.lab-stat{display:flex;flex-wrap:wrap;gap:8px;padding:0 20px 14px}
.lab-stat span{background:var(--soft);border:1px solid var(--line);padding:4px 11px;font-size:12.8px;color:#4B5563}
.lab-stat b{color:#B5342A}

/* 泪痕示意图 */
.tm-groups{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.tm-g{border:1px solid var(--line);border-top:4px solid var(--gc);padding:12px 12px 10px;background:#fff}
.tm-g h5{margin:0 0 10px;font-size:14.5px;color:var(--gc);letter-spacing:1px}
.tm-nodes{display:flex;flex-wrap:wrap;gap:7px}
.tm-node{border:1px solid var(--line);background:#fff;border-radius:0;cursor:pointer;padding:5px 9px;
font-family:inherit;font-size:13px;color:var(--ink);display:inline-flex;align-items:center;gap:6px}
.tm-node i{font-style:normal;font-size:11.5px;color:#fff;background:var(--gc);padding:0 6px;line-height:17px}
.tm-node:hover{background:var(--soft)}
.tm-node.on{background:var(--ink);color:#fff;border-color:var(--ink)}
.tm-node.on i{background:var(--gold)}
.tm-node.zero{opacity:.42}
.tm-list{margin-top:16px;max-height:560px;overflow:auto;border:1px solid var(--line)}
.tm-ev{padding:12px 16px;border-bottom:1px solid #EFEAE1;background:#fff}
.tm-ev:nth-child(even){background:#FAF7F2}
.tm-ev:last-child{border-bottom:none}
.tm-ev .top{display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:13px;color:var(--muted)}
.tm-ev .ch{background:#2A3140;color:#F2EEE6;padding:1px 8px;font-size:12px}
.tm-ev .who{color:#B5342A;font-weight:700;font-size:14.5px}
.tm-ev .tag{border:1px solid var(--line);padding:0 7px;font-size:12px;background:var(--soft)}
.tm-ev .judge{margin:7px 0 0;font-size:14px;color:#3F4753}
.tm-ev .quote{margin:6px 0 0;font-size:13.6px;color:#5A6270;border-left:3px solid var(--gold);padding-left:10px}
.tm-ev .src{margin:6px 0 0;font-size:12px;color:#9AA1AC}
.tm-empty{padding:26px;text-align:center;color:var(--muted);font-size:14px}

/* 说话人逐题对照 */
.sp-pager{display:flex;gap:10px;align-items:center;justify-content:flex-end;padding:12px 20px;border-top:1px dashed var(--line)}
.sp-pager button{padding:6px 14px;border:1px solid var(--line);background:#fff;border-radius:0;cursor:pointer;font-family:inherit;font-size:13.5px}
.sp-pager button:disabled{opacity:.4;cursor:default}
.sp-pager span{font-size:13px;color:var(--muted)}
.sp-item{border:1px solid var(--line);background:#fff;margin:0 0 12px;padding:14px 16px}
.sp-item .top{display:flex;flex-wrap:wrap;gap:9px;align-items:center;font-size:13px;color:var(--muted)}
.sp-item .ch{background:#2A3140;color:#F2EEE6;padding:1px 8px;font-size:12px}
.sp-item .truth{background:#B5342A;color:#fff;padding:1px 9px;font-size:12.5px;font-weight:700}
.sp-item .ok{color:#2E5A63;font-weight:700}
.sp-item .no{color:#B5342A;font-weight:700}
.sp-item .text{margin:9px 0 10px;font-size:15px;color:var(--ink);line-height:1.85}
.sp-row{display:flex;gap:10px;align-items:flex-start;margin:5px 0;font-size:13px}
.sp-row .mn{flex:none;width:112px;color:var(--muted);padding-top:3px}
.sp-chips{display:flex;flex-wrap:wrap;gap:6px}
.sp-chip{border:1px solid var(--line);background:#fff;padding:2px 9px;font-size:12.8px;color:#4B5563}
.sp-chip.r1{font-weight:700;color:var(--ink)}
.sp-chip.hit{background:#2E5A63;border-color:#2E5A63;color:#fff}
.sp-chip.hit.r1{background:#B5342A;border-color:#B5342A}

/* 人情网络台 */
.nw-wrap{display:grid;grid-template-columns:1fr 330px;gap:16px}
.nw-stage{border:1px solid var(--line);background:#fff;position:relative}
.nw-stage svg{display:block;width:100%;height:auto}
.nw-side{display:flex;flex-direction:column;gap:12px}
.nw-card{border:1px solid var(--line);background:#fff;padding:14px 16px}
.nw-card h5{margin:0 0 8px;font-family:KaiTi,'楷体',serif;font-size:18px;letter-spacing:1px}
.nw-card .kv{display:flex;justify-content:space-between;gap:10px;font-size:13.2px;padding:3px 0;border-bottom:1px dashed #EFEAE1}
.nw-card .kv:last-child{border-bottom:none}
.nw-card .kv span{color:var(--muted)}
.nw-card .kv b{color:var(--ink);font-weight:700;text-align:right}
.nw-card .q{font-size:13px;color:#5A6270;border-left:3px solid var(--gold);padding-left:9px;margin:8px 0 0;line-height:1.75}
.nw-card .empty{font-size:13.5px;color:var(--muted)}
.nw-legend{display:flex;flex-wrap:wrap;gap:8px;padding:10px 14px;border-top:1px dashed var(--line);font-size:12.5px;color:var(--muted)}
.nw-legend i{display:inline-block;width:11px;height:11px;margin-right:5px;vertical-align:-1px}
.nw-bar{height:12px;background:linear-gradient(90deg,#2E5A63,#FBF7F0,#B5342A);border:1px solid var(--line);margin:6px 0 4px}
.nw-tip{position:absolute;pointer-events:none;background:rgba(34,38,46,.94);color:#F4EFE4;font-size:12.5px;
padding:5px 9px;border-radius:0;display:none;z-index:5;max-width:240px;line-height:1.6}
@media(max-width:900px){.tm-groups{grid-template-columns:1fr}.nw-wrap{grid-template-columns:1fr}}
"""