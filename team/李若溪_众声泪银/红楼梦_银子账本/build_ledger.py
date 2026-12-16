#!/usr/bin/env python3
"""Join reviewed amount mentions and consolidate explicitly linked events."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE=Path(__file__).resolve().parent
STATES={'paid','proposed','allowance','valuation','debt','balance','other'}
ZH={'paid':'已付或已收','proposed':'索要、约定或拟付','allowance':'常例或定额','valuation':'估价、折价或报价','debt':'借贷、欠款或利息','balance':'余额、存量或小计','other':'其他金额提及'}


def read(name):
    with (HERE/name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def write(name,rows):
    with (HERE/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def main():
    source=read('金额候选表.csv')
    reviews=read('重点场景复核.csv')
    idx={r['id']:{k:v.strip() for k,v in r.items()} for r in reviews}
    assert len(source)==300 and len(idx)==len(reviews) and set(idx)<={r['id'] for r in source}
    remaining=[r for r in source if r['id'] not in idx]
    fingerprint=hashlib.sha256('\n'.join(r['id'] for r in remaining).encode()).hexdigest()
    assert fingerprint=='4d2f93a7f348bb8c260cf0eb8136b06c0bab0d64c29862b3b79b24d28e56c9d0', 'candidate order changed'
    currencies=dict(s='silver',c='copper_cash',m='gold_silver',g='gold')
    status=dict(p='paid',q='proposed',a='allowance',v='valuation',d='debt',b='balance',o='other')
    for line in (HERE/'余项复核记录.txt').read_text(encoding='utf-8').splitlines():
        if not line.strip() or line.startswith('#'):continue
        fields=line.split('|')
        if len(fields)==9 and not fields[-2]: del fields[-2]
        assert len(fields)<=8,line
        key,cc,st,p,fr,to,event,note=(fields+['']*8)[:8]
        bounds=list(map(int,key.split('-')))
        for i in range(bounds[0],bounds[-1]+1):
            row=remaining[i]; ident=row['id']; assert ident not in idx
            idx[ident]=dict(id=ident,review='money' if cc in currencies else 'non_money',currency=currencies.get(cc,''),state=status.get(st,''),purpose=p if cc in currencies else '',from_party=fr.strip(),to_party=to.strip(),event_id=f'ch{int(row["chapter"]):03}-{event}' if event else '',notes=note or (p if cc=='n' else '按该处原文上下文判定'))
    assert len(idx)==len(source)
    supplemental=read('排除表补录.csv'); screened={r['id']:r for r in read('规则排除_备查.csv')}
    for r in supplemental:
        assert r['id'] not in idx and r['id'] in screened
        idx[r['id']]=r;source.append(screened[r['id']])
    source.sort(key=lambda r:(int(r['chapter']),int(r['paragraph']),int(r['start'])))
    merged=[]; groups=defaultdict(list)
    for row in source:
        r=idx.get(row['id'],dict(review='pending',currency='',state='',purpose='',from_party='',to_party='',event_id='',notes='')).copy()
        assert r['review'] in {'money','non_money','unresolved','pending'},r
        if r['review']=='money':
            assert r['state'] in STATES and r['currency'],r
            r['event_id']=r['event_id'] or 'E-'+row['id']
        else:
            assert not r['event_id'],r
        item=dict(id=row['id'],chapter=row['chapter'],paragraph=row['paragraph'],start=row['start'],end=row['end'],amount_raw=row['amount_raw'],units=row['units'],review=r['review'],currency=r['currency'],state=r['state'],state_zh=ZH.get(r['state'],''),purpose=r['purpose'],from_party=r['from_party'],to_party=r['to_party'],event_id=r['event_id'],notes=r['notes'],context_before=row['context_before'],context_after=row['context_after'])
        merged.append(item)
        if item['review']=='money':groups[item['event_id']].append(item)
    links={r['source_id']:r for r in read('事项关联.csv')}
    assert set(links)<={r['id'] for r in merged}
    for r in merged:
        link=links.get(r['id'],{})
        r.update(relation=link.get('relation',''),link_id=link.get('link_id',''),relation_note=link.get('relation_note',''))
    # Explicit cross-chapter links for conflicting accounts: one incident with
    # multiple reported amounts, not one payment per mention.
    groups=defaultdict(list)
    for r in merged:
        if r['review']=='money':
            if r['relation'] in ('conflicting_reports','cross_chapter_repeat'): r['event_id']='X-'+r['link_id']
            groups[r['event_id']].append(r)
    ledger=[]; conflict=[]
    for eid,rs in groups.items():
        def distinct(k):return list(dict.fromkeys(r[k] for r in rs if r[k]))
        assert len(distinct('chapter'))==1 or eid.startswith('X-'),(eid,distinct('chapter'))
        states=distinct('state'); currencies=distinct('currency'); amounts=distinct('amount_raw')
        # A single transfer may be mentioned first as an offer and later as completed.
        if len(states)==1: state=states[0]
        elif set(states)=={'paid','proposed'}:state='paid'
        elif set(states)=={'debt','proposed'}:state='debt'
        else:
            state='other';conflict.append(eid)
        assert len(currencies)==1,(eid,currencies)
        ledger.append(dict(event_id=eid,chapter=rs[0]['chapter'],all_chapters='｜'.join(distinct('chapter')),amount_raw='｜'.join(amounts),currency=currencies[0],state=state,state_zh=ZH[state],mentions=len(rs),purpose='｜'.join(distinct('purpose')),from_party='｜'.join(distinct('from_party')),to_party='｜'.join(distinct('to_party')),source_ids='｜'.join(distinct('id')),mention_states='｜'.join(states),relation='｜'.join(distinct('relation')),link_id='｜'.join(distinct('link_id')),relation_note='｜'.join(distinct('relation_note')),notes='｜'.join(distinct('notes'))))
    assert sum(r['mentions'] for r in ledger)==sum(r['review']=='money' for r in merged)
    write('金额提及复核表.csv',merged);write('账本事项表.csv',ledger)
    summary=dict(review_scope='AI contextual review of all 300 rule-selected candidates plus one recovered amount; not exhaustive extraction and no independent human review', review_counts=dict(Counter(r['review'] for r in merged)),ledger_items=len(ledger),grouped_repeated_mentions=sum(x['mentions']-1 for x in ledger),by_state=dict(Counter(r['state'] for r in ledger)),by_currency=dict(Counter(r['currency'] for r in ledger)),multi_mention_items=sum(r['mentions']>1 for r in ledger),mixed_state_items=conflict)
    (HERE/'账本统计.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(summary)

if __name__=='__main__':main()
