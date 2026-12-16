#!/usr/bin/env python3
"""One primary purpose per reviewed ledger item, separate from payment status."""
import csv
import hashlib
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parent
LABELS={
 '月钱与份例':'59-76,81-82,84,102-103,143-144,146-147,152-153,155,158,174,191,199-200,205',
 '赏钱与礼金':'23-26,35,54,78-80,106,123,128-129,156-157,160,182,186,188',
 '丧葬与祭祀':'9-15,18,22,36-37,45,53,56-58,101,110,124,130-141,145,166-171,183-185,206-207',
 '宴席与诗社':'33-34,85-86,91-100,104-105,113-117,162-165,187',
 '医疗与养病':'51-52,118,121,202-204',
 '衣食、器物与采买':'2,41-43,48-50,77,88,111-112,159,161',
 '亲友资助与差旅':'0-1,3-4,6,44,87,89-90',
 '教育与入塾':'5,142',
 '婚姻与雇买人口':'27-30,55,109,172-173,175,208',
 '请托与诉讼':'16-17,19-20,47,177-181,196',
 '借贷、筹资、租金与存款':'7-8,21,38-40,46,83,119-120,122,125-127,148-150,154,176,189-190,192-195',
 '赌博':'31-32,107-108,197-198,201',
 '其他（金银俗语）':'151',
}
STATES={'paid':'已付或已收','proposed':'索要、约定或拟付','allowance':'常例或定额','valuation':'估价或报价','debt':'借贷或欠款','balance':'余额或小计','other':'其他状态'}
# Especially clear remainder/cash movement examples that are not standalone consumption.
FLOW={2,33,42,100,107,108,125,154,162,164,165,169,170,171,186,192,195}


def write(name, rows):
    with (ROOT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def main():
    with (ROOT/'账本事项表.csv').open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    fingerprint=hashlib.sha256('\n'.join(r['event_id'] for r in rows).encode()).hexdigest()
    assert fingerprint=='4531ddc630e2ad23561cb483344b4889ea5a5049d607ad351cc665a61c5c958e', 'ledger order changed; recheck mappings'
    mapping={}
    for label,ranges in LABELS.items():
        for span in ranges.split(','):
            bounds=list(map(int,span.split('-')))
            for i in range(bounds[0],bounds[-1]+1):
                assert i not in mapping,(i,label)
                mapping[i]=label
    assert set(mapping)==set(range(len(rows))),set(range(len(rows)))-set(mapping)
    for i,r in enumerate(rows):
        r['用途大类']=mapping[i]
        r['金额使用提醒']='与收款、经费拨转、筹集或退款相关；不直接作为消费额' if i in FLOW else ('同一事项金额说法冲突' if r['relation']=='conflicting_reports' else '')
    tab=[]
    for label in LABELS:
        group=[r for r in rows if r['用途大类']==label]; counts=Counter(r['state'] for r in group)
        tab.append({'用途大类':label,'事项数':len(group),'占全部事项比例':f'{len(group)/len(rows):.2%}',**{zh:counts[k] for k,zh in STATES.items()}})
    tab.sort(key=lambda r:-r['事项数'])
    assert sum(r['事项数'] for r in tab)==209
    assert sum(r['已付或已收'] for r in tab)==68
    write('按用途分类明细.csv',rows);write('钱都花在哪里_用途统计.csv',tab)
    for r in tab:print(r['用途大类'],r['事项数'],r['已付或已收'],r['索要、约定或拟付'],r['常例或定额'])

if __name__=='__main__':main()
