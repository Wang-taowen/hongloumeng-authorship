#!/usr/bin/env python3
"""Classify quotation candidates with conservative rules; never write human labels."""
import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE/'数据准备'
BODY = ROOT/'corpus/正文/正文_八十回.jsonl'
ALIASES = ROOT/'front80_revised_review/hongloumeng_wikisource/kb/aliases.csv'
BOUNDARY = re.compile(r'[。！？!?；;」”』’\n]')
SHORT_BOUNDARY = re.compile(r'[，,]')
ADV = r'(?:便|就|忙|悄|又|才|方|遂|乃|只|先|接著|接着|接連|連忙|仍|還|亦|也|都|一齊|齊|因|悄悄的|悄悄地|悄悄|低聲|大聲|高聲|輕聲|冷冷的|帶笑|陪笑|含笑|微笑|冷笑|苦笑|笑著|笑着|笑|哭著|哭着|哭|啐|歎|嘆|搶著|應聲|點頭|搖頭|回答|回|開口|正色|急|忍不住)'
VERB = r'(?:說道|说话道|說話道|笑道|問道|答道|回道|叫道|喝道|嚷道|罵道|哭道|勸道|嘆道|歎道|說|说|問|问|答|喊|叫|嚷|吩咐|回話|回覆|道|啐)'
EXTRA_LEAD = re.compile(r'(?:又歎|又嘆|傳報|便命|就命|問他|問她|問道|(?:吩咐|罵|勸|問|回)(?:了)?(?:丫頭|小丫頭|婆子|小廝|他|她|探春|賈母))[：:]$')
TIME = r'(?:(?:夜間人定後|次日|一時|半日|晚間)[，,]\s*)?'
SAFE_ACTION = r'(?:已寬衣臥下之時|忙上前|走上前|轉過身來|點了點頭)'
LEAD = re.compile(VERB + r'[：:，,。]?\s*$')
NON_DIALOGUE = (
    ('thought', re.compile(r'(?:心[中下裏里](?:暗|乃|便|自|想了想)?(?:想|思|忖|盤算|暗道)|心(?:中|下|裏|里)想道|暗想|暗忖|自思|尋思|思忖|心下(?:納罕|嘀咕)|轉念(?:想|道)|想道|想到)[說道]*[：:，,]?\s*$')),
    ('inscription', re.compile(r'(?:寫著|寫着|題著|題着|鐫著|鐫着|刻著|刻着|書著|書着|(?:匾|額|聯|石上|紙上)[^，,。！？；]{0,12}(?:寫|題|書|刻|鐫)(?:道|云|曰)?)[：:，,]?\s*$')),
    ('poetry', re.compile(r'(?:吟(?:詩|道|曰|云|咏|詠)|詩云|詩曰|詩道|唱道|唱曰|詞曰|詞云|曲云|曲曰|賦得)[：:，,]?\s*$')),
    ('letter', re.compile(r'(?:書信|信上|信裏|信里|書上|柬上|帖子上)(?:明)?(?:寫(?:道|著|着)?|說(?:道)?|云|曰|道)[：:，,]?\s*$')),
)
GENERIC = r'(?:眾人|眾姊妹|大家|二人|兩人|有人|丫鬟們|婆子們|小廝們|眾丫鬟|眾婆子|眾小廝)'
PREFIX = r'(?:(?:只見|但見|忽見|又見|便見|只聽|忽聽|但聽|又聽|一時|此時|彼時|這時|當下|當時|忽然|這裏|這裡|這里|那裏|那裡|那里|這|那)\s*)?'
REACTION = r'(?:聽了|聽說|聞言|聽罷|想了想|看了看|見狀|見問|點點頭|搖搖頭)'
CONNECTOR = r'(?:[，,]\s*)?'
RECIPIENT = r'(?:向|對|同|跟|朝|與|和)'


class Rules:
    def __init__(self, aliases):
        mapping = defaultdict(set)
        with aliases.open(encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                # Keep object aliases in the ambiguity check too.
                mapping[r['alias']].add((r['type'], r['canonical']))
        self.people = {a: next(iter(v))[1] for a, v in mapping.items()
                       if len(v) == 1 and next(iter(v))[0] == 'Person'}
        p = '|'.join(map(re.escape, sorted(self.people, key=lambda a: (-len(a), a))))
        token = rf'(?:{p})'
        target = rf'(?:{token}|他|她|大家|眾人)'
        self.explicit = re.compile(
            rf'^{TIME}{PREFIX}(?P<alias>{token})\s*(?:(?:{REACTION}|{SAFE_ACTION}){CONNECTOR})?'
            rf'{ADV}{{0,5}}(?:{RECIPIENT}{target}{ADV}{{0,5}})?{VERB}[：:，,。]?\s*$')
        self.group = re.compile(rf'^{PREFIX}{GENERIC}{ADV}{{0,5}}{VERB}[：:，,。]?\s*$')
        # Do not drop a preceding recipient/active subject just to match a name
        # after a comma. The full-clause pattern already allows a small set of
        # subject-preserving reactions followed by a comma.
        self.metatext = re.compile(r'(?:之說|[二兩三四五六七八九十幾個个]字|一詞|字樣|一語|[一兩二三]句[話话詩诗])')

    def classify(self, row, text):
        start, end = int(row['start']), int(row['end'])
        left = text[:start]
        clause = BOUNDARY.split(left)[-1].strip()
        # Dashes, opening list marks etc. are not assumed to indicate speech.
        tail = SHORT_BOUNDARY.split(clause)[-1].strip()
        if row['quote_status'] != 'paired':
            return 'uncertain', '', '', 'malformed_quotes', clause
        if not row['inner_text'].strip():
            return 'non_dialogue', '', '', 'empty', clause
        for kind, pat in NON_DIALOGUE:
            if pat.search(clause):
                return 'non_dialogue', '', '', kind, clause
        if LEAD.search(tail) or (EXTRA_LEAD.search(tail) and not re.search(r'(?:回目|書名|題目)', tail)):
            m = self.explicit.fullmatch(clause)
            if m:
                alias = m['alias']
                if alias in ('寶玉', '宝玉') and (int(row['chapter']) == 56 or re.search(r'甄[家府]|甄寶玉|甄宝玉', text)):
                    return 'likely_dialogue', '', alias, 'ambiguous_baoyu', clause
                return 'likely_dialogue', self.people[alias], alias, 'explicit_subject', clause
            if self.group.fullmatch(clause):
                return 'likely_dialogue', '', '', 'collective_or_indefinite', clause
            return 'likely_dialogue', '', '', 'speech_cue_subject_unresolved', clause
        if self.metatext.match(text[end:].lstrip()):
            return 'non_dialogue', '', '', 'quoted_term_or_text', clause
        return 'uncertain', '', '', 'no_clear_cue', clause


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--quotes', type=Path, default=DATA/'引语候选表.csv')
    cli.add_argument('--body', type=Path, default=BODY)
    cli.add_argument('--aliases', type=Path, default=ALIASES)
    cli.add_argument('--output', type=Path, default=DATA)
    a = cli.parse_args()
    with a.body.open(encoding='utf-8') as f:
        body = {r['chapter']: r['paragraphs'] for line in f if line.strip() for r in [json.loads(line)]}
    a.output.mkdir(parents=True, exist_ok=True)
    rules = Rules(a.aliases)
    classes, methods, people = Counter(), Counter(), Counter()
    chapters = defaultdict(Counter)
    extras = ['quote_type_rule','speaker_alias_rule','decision_rule','attribution_evidence','quote_type_reviewed']
    with a.quotes.open(encoding='utf-8-sig',newline='') as inp, \
         (a.output/'对白规则标注表.csv').open('w',encoding='utf-8-sig',newline='') as out, \
         (a.output/'有说话人候选.csv').open('w',encoding='utf-8-sig',newline='') as named:
        reader = csv.DictReader(inp)
        writer = csv.DictWriter(out, reader.fieldnames + extras)
        shortlist = csv.DictWriter(named, reader.fieldnames + extras)
        for w in (writer, shortlist):
            w.writeheader()
        for row in reader:
            ch = int(row['chapter'])
            text = body[ch][int(row['paragraph'])-1]
            assert text[int(row['start']):int(row['end'])] == row['raw_quote'], row['id']
            kind, speaker, alias, method, evidence = rules.classify(row, text)
            classes[kind] += 1
            methods[method] += 1
            chapters[ch][kind] += 1
            row.update(quote_type_rule=kind, speaker_rule=speaker, speaker_alias_rule=alias, decision_rule=method,
                       attribution_evidence=evidence, quote_type_reviewed='')
            writer.writerow(row)
            if speaker:
                shortlist.writerow(row)
                people[speaker] += 1
                chapters[ch]['with_candidate_speaker'] += 1
    result = {'classes': dict(classes), 'rules': dict(methods), 'named_candidates': sum(people.values()),
              'speaker_counts': dict(people.most_common()), 'chapters': dict(sorted(chapters.items()))}
    (a.output/'对白规则统计.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(dict(classes)); print(dict(methods)); print('named:',sum(people.values()),'characters:',len(people)); print(people.most_common(12))


if __name__ == '__main__':
    main()
