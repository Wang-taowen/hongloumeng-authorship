#!/usr/bin/env python3
"""Extract outer quotation candidates from all 80 chapters; assign no labels."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAIRS = {'「': '」', '“': '”', '『': '』', '‘': '’'}
CLOSERS = set(PAIRS.values())
# Inner marks also occur independently (e.g. book terms); retain as candidates.


def scan(text):
    stack = []
    anomalies = []
    spans = []
    flagged = False
    for i, char in enumerate(text):
        if char in PAIRS:
            if not stack:
                flagged = False
            stack.append((i, char))
        elif char in CLOSERS:
            match = next((j for j in range(len(stack)-1, -1, -1)
                          if PAIRS[stack[j][1]] == char), None)
            if match is None:
                kind = 'unmatched_closer'
                anomalies.append((i, char, kind))
                if stack:
                    flagged = True
                continue
            if match != len(stack)-1:
                flagged = True
                anomalies.append((i, char, 'closes_outer_before_inner'))
                for pos, mark in stack[match+1:]:
                    anomalies.append((pos, mark, 'unclosed_inner'))
            start, _ = stack[match]
            del stack[match:]
            if not stack:
                spans.append((start, i+1, flagged))
    for i, mark in stack:
        anomalies.append((i, mark, 'unclosed_opener'))
    return spans, anomalies


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT/'corpus/正文/正文_八十回.jsonl')
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parent/'数据准备')
    args = parser.parse_args()
    with args.input.open(encoding='utf-8') as f:
        chapters = [json.loads(line) for line in f if line.strip()]
    if [r['chapter'] for r in chapters] != list(range(1,81)):
        parser.error('expected chapters 1–80 in source order')
    args.output.mkdir(parents=True, exist_ok=True)
    chapter_counts = []
    with (args.output/'引语候选表.csv').open('w', encoding='utf-8-sig', newline='') as qf, \
         (args.output/'引号异常表.csv').open('w', encoding='utf-8-sig', newline='') as ef:
        qw, ew = csv.writer(qf), csv.writer(ef)
        qw.writerow(['id','chapter','paragraph','start','end','raw_quote','inner_text','left_context','right_context','quote_status','speaker_rule','speaker_reviewed','review_status'])
        ew.writerow(['chapter','paragraph','offset','mark','kind','context'])
        for r in chapters:
            ch = r['chapter']
            notes = set(map(str.strip, r.get('zhupi_lines', [])))
            counts = Counter()
            for pid, text in enumerate(r['paragraphs'], 1):
                if text.strip() in notes:
                    counts['skipped_comment_paragraphs'] += 1
                    continue
                spans, errors = scan(text)
                for start, end, flagged in spans:
                    counts['candidates'] += 1
                    counts['suspect_candidates'] += int(flagged)
                    raw = text[start:end]
                    qw.writerow([f'{ch:03}-{pid:03}-{start}',ch,pid,start,end,raw,raw[1:-1],text[max(0,start-100):start],text[end:end+100],'suspect' if flagged else 'paired','','','pending'])
                for i, mark, kind in errors:
                    counts['anomalies'] += 1
                    ew.writerow([ch,pid,i,mark,kind,text[max(0,i-50):i+51]])
            chapter_counts.append({'chapter': ch, **{name:counts[name] for name in ('candidates','suspect_candidates','anomalies','skipped_comment_paragraphs')}})
    totals = {key: sum(c[key] for c in chapter_counts) for key in chapter_counts[0] if key != 'chapter'}
    (args.output/'抽取统计.json').write_text(json.dumps({'totals':totals,'chapters':chapter_counts},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(totals)


if __name__ == '__main__':
    main()
