#!/usr/bin/env python3
"""Extract monetary amount candidates, preserving coordinates and ambiguity."""
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE=Path(__file__).resolve().parent
BODY=HERE.parent/'corpus/正文/正文_八十回.jsonl'
N=r'[零〇一二三四五六七八九十廿卄卅百千萬万億亿兩两俩壹貳贰參叁肆伍陸陆柒捌玖拾佰仟半幾几\d]+'
MOD=r'(?:來|来|多|餘|余|有零)'
U=r'[兩两錢钱文吊串貫贯分厘釐]'
# Start with a two-form only when followed by a magnitude (兩百) or a unit (兩錢).
START_N=rf'(?:[兩两](?=[百千萬万億亿佰仟]){N}|[兩两俩]|' + N.replace('兩两俩','') + r')'
RX=re.compile(rf'(?P<num>{START_N})(?:{MOD})?(?P<unit>{U})(?:{MOD})?')
CONT=re.compile(rf'{START_N}(?:{MOD})?(?P<unit>{U})(?:{MOD})?')
METAL=r'(?:白銀|白银|銀子|银子|銀錠|银锭|紋銀|纹银|銀|银|金子|黃金|黄金|金)'
POST=re.compile(rf'^\s*(?P<m>{METAL}|銅錢|铜钱|制錢|制钱|大錢|青錢|錢|钱)')
PRE=re.compile(rf'(?:{METAL}|銅錢|铜钱|制錢|制钱|大錢|錢|钱)(?:共是|合是|共|約|约|合|足|也有|只有|不過|不过|還有|还有|是|道|的|有|值|用了|給了|给了|計|计|重|為|为)?[：:，,\s]*$')
FIN=re.compile(r'銀[子兩錢]|银[子两钱]|月錢|月钱|月銀|月银|銀錢|银钱|銅錢|铜钱|銀子|银子|銀兩|银两|欠帳|欠賬|欠债|本錢|本钱|放債|典當|典当|利銀|利钱|賞錢|赏钱|賞銀|赏银|花費|花费|掏錢|掏钱')
ACTION=re.compile(r'(?:給了?|给了?|賞了?|赏了?|拿了?|借了?|欠了?|花了?|使了?|用了?|值|賠|赔|貼|贴|支了?|領了?|领了?|湊了?|凑了?|出|折|贖|赎|短|捐|送了?|還了?|还了?|每人|每月|一月|共|合計|合计|少說些也有|月例)(?:[他她我你]|人|也|才|又|有|不過|不过|大約|大约|足|少說|少说|約|约|了){0,5}$')
AFTER_MONEY=re.compile(r'^\s*(?:的?月[錢钱銀银例]|的?利[錢钱銀银]|的?利息|的?利子|的?賞[錢钱]|的?本[錢钱]|一個月|每月|一月)')
NOT_MONEY=re.compile(r'^\s*(?:人參|人参|參末|參鬚|甘草|白朮|熟地|歸身|茯苓|雲苓|燕窩|燕窝|茉莉|石青|石綠|顏料|肉桂|黑鉛|冰片|花蕊|龍腦|硃砂|朱砂|藥末|藥粉|藥材|药材|茶葉|麝香|重量|重的?|斤|克|滴|隻|只|件|日|回|句|首|匹|個|个|頁|页|事|樣|样|點|点|杯|步|歲|岁|條|条|頭|头|門|门|塊|块|人|遍|處|处|次|種|种|時|时)')
MEASURE=re.compile(r'斤[，,、\s]*$|(?:人參|人参|白朮|製附子|熟地|歸身|茯苓|雲苓|甘草|桔梗|石青|石綠|管黃|廣花|蛤粉|霜|雨水|雪|膠|脂紅|梅花蕊|兒茶|麝香|胡黃連|藥末|藥粉)[，,、\s]*$')
NON_FINANCE_IDIOM=re.compile(r'^一文不值|^兩兩(?=出|相|並|并)|^[三一二四五六七八九]兩(?=[劑剂間间首遭題题])')
BREAK=re.compile(r'[。！？；\n]')
UNITS=str.maketrans('两钱贯釐','兩錢貫厘')
WEIGHT={'兩':0,'錢':1,'分':2,'厘':3}
CASH={'貫':0,'吊':0,'串':0,'文':1}


def spans(text):
    i=0
    while True:
        m=RX.search(text,i)
        if not m:return
        start,end=m.span(); first=m['unit'].translate(UNITS); order=WEIGHT if first in WEIGHT else CASH
        components=[first]
        if first not in ('分','厘','文'):
            while (q:=CONT.match(text,end)) and (u:=q['unit'].translate(UNITS)) in order and order[u]>order[components[-1]]:
                end=q.end();components.append(u)
        # Include explicit 半 after a unit ('一兩半') when it cannot start another quantity.
        if re.match(rf'半(?!{U})',text[end:]):end+=1
        yield start,end,components
        i=end


def classify(before,after,units,raw):
    left=before.rstrip(); right=after.lstrip(); u=units[0]; m=POST.match(right)
    if m and m['m'] in ('錢','钱') and re.match(r'[錢钱][的]?(?:串子|眼|樣子)',right):m=None
    m2=PRE.search(left)
    if NON_FINANCE_IDIOM.match(raw+right) or (raw=='半文' and re.search(r'一文不值$',left)) or (raw=='一文' and right.startswith('契')):
        return 'excluded_likely','non_money','idiom_or_non_cash_classifier'
    if m or m2:
        marker=m['m'] if m else m2.group()
        if '金' in marker and not re.match(r'^金銀|^金银',right):kind='gold_weight' if u in WEIGHT else 'needs_review'
        elif '銀' in marker or '银' in marker:kind='silver_weight' if u in WEIGHT else 'needs_review'
        elif u in CASH or (u=='錢' and not len(units)>1):kind='cash_candidate'
        else:kind='needs_review'
        return 'explicit',kind,marker.strip()
    if NOT_MONEY.match(right) or MEASURE.search(left):return 'excluded_likely','non_money','count_or_material_cue'
    if u in ('分','厘'):
        return 'excluded_likely','non_money','standalone_small_unit_without_currency'
    if u in ('文','吊','串','貫') or u=='錢':
        if u=='錢' and re.search(r'[百千萬万仟佰\d]',raw):return 'contextual','cash_candidate','large_qian_count'
        if u in ('吊','貫','文') and (FIN.search(left[-42:]+' '+right[:20]) or ACTION.search(left[-14:])):return 'contextual','cash_candidate','cash_unit_and_context'
        if u in ('錢','串') and (FIN.search(left[-36:]+' '+right[:18]) and ACTION.search(left[-14:])):return 'contextual','needs_review','ambiguous_unit_with_finance_cue'
        return 'review','needs_review','unit_ambiguous'
    if AFTER_MONEY.match(right) or (ACTION.search(left[-18:]) and FIN.search(left[-55:]+' '+right[:38])):
        return 'contextual','silver_candidate','finance_context'
    return 'review','needs_review','tael_may_be_weight_or_currency'


def main():
    chapters=[json.loads(x) for x in BODY.read_text(encoding='utf-8').splitlines() if x.strip()]; assert [r['chapter'] for r in chapters]==list(range(1,81))
    rows=[]; excluded=[]; skipped=0
    for r in chapters:
        notes={s.strip() for s in r.get('zhupi_lines',[])}
        for p,text in enumerate(r['paragraphs'],1):
            if text.strip() in notes:skipped+=1;continue
            for i,j,units in spans(text):
                raw=text[i:j]; left=BREAK.split(text[max(0,i-100):i])[-1]; right=BREAK.split(text[j:j+100])[0]
                level,kind,cue=classify(left,right,units,raw)
                entry=dict(id=f'{r["chapter"]:03}-{p:03}-{i}',chapter=r['chapter'],paragraph=p,start=i,end=j,amount_raw=raw,units='|'.join(units),currency_rule=kind,candidate_status=level,rule_evidence=cue,context_before=text[max(0,i-100):i],context_after=text[j:j+100],review_amount='',review_currency='',review_event='',review_status='',review_notes='')
                (excluded if level=='excluded_likely' else rows).append(entry)
    assert len({r['id'] for r in rows+excluded})==len(rows)+len(excluded)
    for r in rows+excluded:assert chapters[r['chapter']-1]['paragraphs'][r['paragraph']-1][r['start']:r['end']]==r['amount_raw']
    for n,group in [('金额候选表.csv',rows),('规则排除_备查.csv',excluded)]:
        with (HERE/n).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(group[0]));w.writeheader();w.writerows(group)
    summary=dict(chapters_in_input=80,skipped_criticism_paragraphs=skipped,raw_pattern_hits=len(rows)+len(excluded),candidates=len(rows),excluded=len(excluded),by_status=dict(Counter(r['candidate_status'] for r in rows)),by_currency_rule=dict(Counter(r['currency_rule'] for r in rows)),by_chapter={ch:dict(Counter(r['candidate_status'] for r in rows if r['chapter']==ch)) for ch in range(1,81)})
    (HERE/'抽取统计.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print({k:v for k,v in summary.items() if k!='by_chapter'})

if __name__=='__main__':main()
