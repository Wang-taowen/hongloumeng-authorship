#!/usr/bin/env python3
"""Combine source annotations, audit coverage, and build a standalone narrative map."""
import csv
import json
import re
from collections import Counter
from pathlib import Path

from build_tears import ROOT, BODY, write

PILOT='试标判定.tsv'
BATCHES=['复核01-28.tsv','复核31-40.tsv','复核41-60.tsv','复核61-80.tsv']
# Curated nodes rather than coordinates inferred from room ownership.
NODES={
 '园内':['大观园','潇湘馆','怡红院','蘅芜苑','秋爽斋','稻香村','缀锦楼','藕香榭','紫菱洲','栊翠庵','凸碧山庄','凹晶馆','蔷薇花架','沁芳闸','沁芳亭','滴翠亭','芦雪庵','暖香坞'],
 '府中及近处':['荣国府','宁国府','梨香院','天香楼','会芳园','凤姐院','荣禧堂','贾氏家塾'],
 '府外':['清虚观','铁槛寺','水月庵','馒头庵','水仙庵','小花枝巷','城外郊野','扬州林家','甄宅','薛家']
}
# 王夫人等未定位置的房间只留文字，不归到有名房间。
ALIAS={'蘅蕪苑':'蘅芜苑','瀟湘館':'潇湘馆','怡紅院':'怡红院','秋爽齋':'秋爽斋','薔薇花架':'蔷薇花架','鐵檻寺':'铁槛寺','榮國府':'荣国府','寧國府':'宁国府','蘆雪庵':'芦雪庵','蘆雪廣':'芦雪庵','芦雪广':'芦雪庵','櫳翠庵':'栊翠庵','凸碧山莊':'凸碧山庄','凹晶館':'凹晶馆','藕香榭':'藕香榭','大觀園':'大观园','滴翠亭':'滴翠亭'}
EXACT={'大观园·蔷薇花架':'蔷薇花架','大观园·沁芳亭后桃花树下':'沁芳亭','荣国府前面':'荣国府','怡红院外路径':'怡红院','怡红院外':'怡红院','荣国府·外书房一带':'荣国府','扬州·林家':'扬州林家','甄家门前':'甄宅','水仙庵（由洛神像前至后院井台）':'水仙庵'}


def node_for(place, certainty):
    if certainty=='未定名':return ''
    for alias, name in ALIAS.items(): place=place.replace(alias,name)
    if place in EXACT:return EXACT[place]
    nodes={n for ns in NODES.values() for n in ns}
    if place in nodes:return place
    for part in re.split(r'[·／/＞>]',place):
        if part.strip() in nodes:return part.strip()
    return ''


def main():
    with (ROOT/'哭泣候选表.csv').open(encoding='utf-8-sig',newline='') as f: cand=list(csv.DictReader(f))
    source={r['id']:r for r in cand}; assert len(cand)==len(source)==531
    chapters={r['chapter']:r for r in (json.loads(line) for line in BODY.read_text(encoding='utf-8').splitlines())}
    assignments={}; excluded={}; continuations=[]; events=[]; origins={}
    for name in (PILOT,*BATCHES):
        path=ROOT/name
        if not path.exists():continue
        with path.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f,delimiter='\t'))
        for a in rows:
            if not a['章回'].strip():continue
            chapter=int(a['章回']); ids=[f'{chapter:03}-{int(p):03}-{int(i)}' for p,i in (t.split(':') for t in a['引文坐标'].split())]
            assert ids and all(i in source for i in ids),(name,a)
            for i in ids:
                assert origins.setdefault(i,name)==name,(i,name,origins[i])
                r=source[i]; para=chapters[chapter]['paragraphs'][int(r['paragraph'])-1]
                assert para[int(r['start']):int(r['end'])]==r['marker'],i
            intent=a['判定'].strip(); note=a['情节与判断'].strip()
            if intent!='real':
                assert intent and not a['事件ID'],a
                for i in ids:
                    assert i not in excluded,(i,a)
                    excluded[i]=(intent,note)
                    if intent=='continuation':continuations.append((i,note))
                continue
            eid,scene,person,place,cert,reason,evidence=(a[k].strip() for k in ('事件ID','场景ID','人物','地点','地点证据','原因类别','短引文'))
            assert all((eid,scene,person,place,reason,evidence)) and cert in {'明示','承接上下文','未定名'},(name,a)
            assert any(evidence in chapters[chapter]['paragraphs'][int(source[i]['paragraph'])-1] for i in ids),(name,eid,evidence)
            for i in ids:assignments.setdefault(i,[]).append(eid)
            events.append(dict(事件ID=eid,场景ID=scene,章回=chapter,人物=person,地点=place,地点证据=cert,示意节点=node_for(place,cert),原因类别=reason,情节与判断=note,短引文=evidence,候选ID='｜'.join(ids)))
    events.sort(key=lambda r:(r['章回'],r['事件ID']))
    by_eid={r['事件ID']:r for r in events}
    assert len(by_eid)==len(events) and set(assignments).isdisjoint(excluded)
    for i,note in continuations:
        matches=[eid for eid in by_eid if eid in note]
        if len(matches)==1:
            eid=matches[0];by_eid[eid]['候选ID']+='｜'+i
    for r in cand:
        i=r['id'];r['review']='event_evidence' if i in assignments else excluded.get(i,('pending',''))[0];r['event_ids']='｜'.join(assignments.get(i,[]));r['note']=excluded.get(i,('',''))[1]
    for i,note in continuations:
        linked=[r['事件ID'] for r in events if r['事件ID'] in note]
        if len(linked)==1:source[i]['event_ids']=linked[0]
    statuses=Counter(r['review'] for r in cand)
    stats=dict(候选数=len(cand),已复核=len(cand)-statuses['pending'],待复核=statuses['pending'],人物事件数=len(events),场景数=len({r['场景ID'] for r in events}),可定位事件数=sum(bool(r['示意节点']) for r in events),已用节点数=len({r['示意节点'] for r in events if r['示意节点']}),候选判定=dict(statuses))
    write('哭泣候选_复核总表.csv',cand);write('眼泪事件表.csv',events)
    fields=[('地点','地点'),('人物','人物'),('原因','原因类别'),('章回','章回'),('节点','示意节点')]
    dimensions=[]
    for label,key in fields:
        counters=Counter(r[key] or '未上图' for r in events)
        dimensions.extend(dict(维度=label,名称=k,人物事件数=v) for k,v in counters.most_common())
    write('眼泪地图_分类统计.csv',dimensions)
    (ROOT/'眼泪地图_统计.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    payload=dict(events=events,stats=stats,nodeGroups=NODES)
    data=json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    template=(ROOT/'map_template.html').read_text(encoding='utf-8');assert template.count('__TEARS_DATA__')==1
    (ROOT/'眼泪地图.html').write_text(template.replace('__TEARS_DATA__',data),encoding='utf-8')
    print(json.dumps(stats,ensure_ascii=False))

if __name__=='__main__':main()
