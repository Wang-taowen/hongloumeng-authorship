#!/usr/bin/env python3
"""Reproduce the two human-readable checks from frozen manual judgments."""
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE/'数据准备'
BODY = HERE.parent/'corpus/正文/正文_八十回.jsonl'
PEOPLE = ('王熙鳳','林黛玉','賈寶玉')
# Rows were read with original context; freeze the checked IDs, not only the seed.
EXACT = '''025-011-286 067-017-1768 054-014-361 006-017-467 003-010-43 011-007-5 067-017-1944 021-019-146
020-009-440 045-008-193 028-033-303 045-013-303 026-015-183 062-025-615 025-011-461 042-011-879
063-028-533 027-016-5 049-007-397 020-010-117 079-001-470 037-007-60 070-003-188 051-034-701
076-056-73 039-009-195 019-012-507 063-006-98 002-020-87 060-004-188 034-016-980 047-014-70 055-006-483 031-007-1143 054-007-326 057-004-32 039-002-168 030-015-90 026-010-144 070-029-82'''.split()
# Explicit reference judgments, in original quotation order. * marks non-dialogue.
PARAGRAPHS = {
 (9,9): '7 茗煙 100 李貴 124 賈寶玉 178 茗煙 236 李貴',
 (18,3): '21 眾奶娘丫鬟們 37 賈母 111 林黛玉 141 賈寶玉 172 林黛玉 198 *擬聲 212 賈寶玉 234 林黛玉',
 (29,7): '25 張道士 125 *稱號 136 *官署名 149 *稱號 166 *稱號 211 賈珍',
 (36,11): '51 賈寶玉 147 襲人 185 *心理活動',
 (48,5): '111 薛姨媽 129 薛寶釵 188 薛姨媽 253 薛寶釵',
 (57,2): '53 賈寶玉 69 紫鵑 80 賈寶玉 98 紫鵑 117 賈寶玉 174 賈寶玉 217 紫鵑',
 (66,5): '272 *刻字 284 *刻字',
 (76,3): '33 收拾杯盤的媳婦（具名不明） 75 眾人 126 管家伙的媳婦 180 翠縷 203 管家伙的媳婦 233 翠縷 263 管家伙的媳婦 297 翠縷 386 管家伙的媳婦',
}
# Non-random diagnostic witnessed while doing the precision check.
BROKEN = '”好妹妹，我一時該死，你別告訴去。我再要敢，嘴上就長個疔，爛了舌頭。”'


def write(name, rows):
    with (DATA/name).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    with (DATA/'对白规则标注表.csv').open(encoding='utf-8-sig',newline='') as f:
        all_rows = list(csv.DictReader(f))
    with BODY.open(encoding='utf-8') as f:
        body = {r['chapter']:r['paragraphs'] for line in f for r in [json.loads(line)]}
    byid = {r['id']:r for r in all_rows}
    bypara = defaultdict(list)
    for r in all_rows:
        bypara[int(r['chapter']),int(r['paragraph'])].append(r)
    rng = random.Random(2641)
    expected = ['王熙鳳']*8 + ['林黛玉']*8 + ['賈寶玉']*8 + '妙玉 劉姥姥 襲人 芳官 賈雨村 蕊官 薛蟠 薛蟠 賈探春 史湘雲 賈母 雪雁 平兒 麝月 襲人 薛寶琴'.split()
    sample = [r for n in PEOPLE for r in rng.sample([r for r in all_rows if r['speaker_rule']==n],8)]
    sample += rng.sample([r for r in all_rows if r['speaker_rule'] and r['speaker_rule'] not in PEOPLE],16)
    assert [r['id'] for r in sample] == EXACT, 'rule output changed; do not reuse sample statistics'
    precision = [dict(r, speaker_reviewed=human, quote_type_reviewed='dialogue',review_status='assistant_checked',correct=int(r['speaker_rule']==human)) for r,human in zip(sample,expected)]
    write('说话人抽查40条.csv',precision)
    rng = random.Random(3517)
    coverage = []
    for lo in range(1,81,10):
        pool = [(ch,i,s) for ch in range(lo,lo+10) for i,s in enumerate(body[ch],1) if 120<=len(s)<=480 and '\n' not in s and any(c in s for c in ('道','說','問','笑','答'))]
        ch,pid,text = rng.choice(pool)
        fields = PARAGRAPHS[ch,pid].split()
        offsets = dict(zip(fields[::2],fields[1::2]))
        group = bypara[ch,pid]
        assert set(offsets)=={r['start'] for r in group}
        for r in group:
            ref = offsets[r['start']]
            is_spoken = not ref.startswith('*')
            coverage.append(dict(id=r['id'],chapter=ch,paragraph=pid,start=r['start'],end=r['end'],raw_quote=r['raw_quote'],quote_type_reviewed='dialogue' if is_spoken else 'non_dialogue',speaker_reviewed=ref if is_spoken else '',note=ref[1:] if not is_spoken else '',extracted=1,quote_type_rule=r['quote_type_rule'],speaker_rule=r['speaker_rule'],full_paragraph=text))
    write('完整段落漏标抽查.csv',coverage)
    texts = body[26][14]
    start = texts.index(BROKEN)
    end = start+len(BROKEN)
    assert not any(int(r['start'])<end and int(r['end'])>start for r in bypara[26,15])
    write('异常引号漏抽实例.csv',[dict(chapter=26,paragraph=15,start=start,end=end,raw_quote=BROKEN,speaker_reviewed='賈寶玉',note='开引号误作右双引号；额外诊断例，不入八段统计',full_paragraph=texts)])
    spoken = [r for r in coverage if r['quote_type_reviewed']=='dialogue']
    print('precision',sum(r['correct'] for r in precision),'/',len(precision))
    print('coverage',len(spoken),'extracted',sum(r['extracted'] for r in spoken),'likely',sum(r['quote_type_rule']=='likely_dialogue' for r in spoken),'speaker',sum(r['speaker_rule']==r['speaker_reviewed'] for r in spoken))
    print('non-dialogue',len(coverage)-len(spoken))


if __name__ == '__main__':
    main()
