#!/usr/bin/env python3
"""Aggregate adjudicated outlays in original currency units, never auto-parse guesses."""
import csv
from decimal import Decimal
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parent
UNITS=('银两','铜钱枚','铜钱吊','铜钱串')

def read(filename,delimiter=','):
    with (ROOT/filename).open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f,delimiter=delimiter); rows=list(r)
        assert all(None not in row and None not in row.values() for row in rows),filename
        return rows

def write(filename, rows):
    with (ROOT/filename).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    ledger=read('按用途分类明细.csv'); raw=read('支出金额判定.tsv','\t'); j={r['id']:r for r in raw}; ids={r['event_id'] for r in ledger}
    assert len(j)==len(raw) and set(j)<=ids
    assert {r['event_id'] for r in ledger if r['state']=='paid'}<=set(j)
    rows=[]
    for r in ledger:
        d=j.get(r['event_id'])
        if d is None:continue
        us=[u for u in UNITS if d[u]]
        if d['口径']=='纳入':
            assert len(us)==1 and Decimal(d[us[0]])>0,r
            assert (us[0]=='银两' and r['currency']=='silver') or (us[0]!='银两' and r['currency']=='copper_cash'),r
        rows.append(dict(事项ID=r['event_id'],用途=r['用途大类'],章回=r['all_chapters'],具体用途=r['purpose'],原文金额=r['amount_raw'],原账状态=r['state_zh'],给出方=r['from_party'],收受方=r['to_party'],**{k:d[k] for k in ('口径',*UNITS,'说明')},来源=r['source_ids']))
    accepted=[r for r in rows if r['口径']=='纳入']
    def aggregate(label,group):
        return {'用途':label,'纳入事项数':len(group),**{u:sum((Decimal(r[u]) for r in group if r[u]),Decimal(0)) if any(r[u] for r in group) else '' for u in UNITS}}
    tab=[aggregate(kind,[r for r in accepted if r['用途']==kind]) for kind in dict.fromkeys(r['用途大类'] for r in ledger)]
    tab.sort(key=lambda r:(-Decimal(r['银两'] or 0),-r['纳入事项数'],r['用途']))
    total=aggregate('合计',accepted); tab.append(total)
    assert sum(r['纳入事项数'] for r in tab[:-1])==len(accepted)
    for u in UNITS:assert sum(Decimal(r[u] or 0) for r in tab[:-1])==total[u]
    write('钱都花在哪里_支出金额.csv',tab); write('支出金额_原文核账明细.csv',rows)
    for r in tab:print(r)
    print('审核口径：',dict(Counter(r['口径'] for r in rows)))

if __name__=='__main__':main()
