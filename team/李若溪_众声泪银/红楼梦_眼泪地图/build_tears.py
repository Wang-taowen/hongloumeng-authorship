#!/usr/bin/env python3
"""Extract text markers and build a source-adjudicated pilot event dataset."""
import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BODY = ROOT.parent / 'corpus/正文/正文_八十回.jsonl'
MARKER = re.compile(r'抽抽噎噎|嗚嗚咽咽|呜呜咽咽|嗚咽|呜咽|哽咽|哽噎|抽噎|[哭淚泪泣]')


def write(name, rows):
    with (ROOT / name).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def main():
    chapters = [json.loads(s) for s in BODY.read_text(encoding='utf-8').splitlines()]
    assert [r['chapter'] for r in chapters] == list(range(1, 81))
    candidates = []
    for r in chapters:
        ch = r['chapter']; notes = {s.strip() for s in r.get('zhupi_lines', [])}
        for p, text in enumerate(r['paragraphs'], 1):
            if text.strip() in notes: continue
            for m in MARKER.finditer(text):
                i, j = m.span()
                candidates.append(dict(id=f'{ch:03}-{p:03}-{i}', chapter=ch, title=r['title'], paragraph=p, start=i, end=j, marker=m[0], before=text[max(0,i-100):i], after=text[j:j+100], review='pending'))
    by_id = {r['id']:r for r in candidates}
    assert len(by_id) == len(candidates)
    with (ROOT / '试标判定.tsv').open(encoding='utf-8',newline='') as f:
        annotations=list(csv.DictReader(f,delimiter='\t'))
    events=[]; assignments={}; exclusions={}; pilot={29,30,34}
    for a in annotations:
        ch=int(a['章回']); ids=[f'{ch:03}-{int(p):03}-{i}' for p,i in (s.split(':') for s in a['引文坐标'].split())]
        assert all(i in by_id for i in ids)
        if a['判定']!='real':
            assert not a['事件ID']
            for i in ids:
                assert i not in exclusions
                exclusions[i]=a['判定']
            continue
        assert a['事件ID'] and a['人物'] and a['地点证据'] in {'明示','承接上下文','未定名'}
        for i in ids: assignments.setdefault(i,[]).append(a['事件ID'])
        evidence=a['短引文']
        assert any(evidence in chapters[ch-1]['paragraphs'][by_id[i]['paragraph']-1] for i in ids), a
        plot=a['地点'] in {'清虚观','潇湘馆','怡红院','大观园·蔷薇花架'}
        events.append(dict(事件ID=a['事件ID'],场景ID=a['场景ID'],章回=ch,人物=a['人物'],地点=a['地点'],地点证据=a['地点证据'],可上示意图='是' if plot else '否',原因类别=a['原因类别'],情节与判断=a['情节与判断'],短引文=evidence,候选ID='｜'.join(ids)))
    assert len(events)==len({r['事件ID'] for r in events})
    assert set(assignments).isdisjoint(exclusions)
    assert set(assignments)|set(exclusions)=={r['id'] for r in candidates if r['chapter'] in pilot}
    for r in candidates:
        ident=r['id']; r['review']='event_evidence' if ident in assignments else exclusions.get(ident,'pending');r['event_ids']='｜'.join(assignments.get(ident,[]))
    write('哭泣候选表.csv',candidates);write('眼泪事件_三回试标.csv',events)
    counts=Counter((r['地点'],r['可上示意图']) for r in events)
    write('地点汇总_三回试标.csv',[dict(地点=k[0],人物事件数=n,可上示意图=k[1]) for k,n in counts.most_common()])
    stats=dict(chapters_scanned=len(chapters),chapters_with_candidates=len({r['chapter'] for r in candidates}),candidates=len(candidates),reviewed=sum(r['review']!='pending' for r in candidates),pending=sum(r['review']=='pending' for r in candidates),pilot_chapters=sorted(pilot),pilot_status=dict(Counter(r['review'] for r in candidates if r['chapter'] in pilot)),pilot_events=len(events),pilot_scenes=len({r['场景ID'] for r in events}),plottable_pilot_events=sum(r['可上示意图']=='是' for r in events))
    (ROOT/'抽取与试标统计.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(stats)

if __name__=='__main__': main()
