#!/usr/bin/env python3
"""Fill blank likely-dialogue speaker labels; preserve the v1 files and labels."""
import csv
import json
import random
import re
from collections import Counter, defaultdict
from classify_quotes import ALIASES, BODY, DATA, ADV, VERB, PREFIX, Rules

V1 = DATA/'对白规则标注表.csv'
OUT = DATA/'对白规则标注表_v2.csv'
ADDED = DATA/'新增说话人候选_v2.csv'
REPORT = DATA/'补标统计_v2.json'


class FillRules:
    def __init__(self):
        self.base = Rules(ALIASES)
        names = '|'.join(map(re.escape, sorted(self.base.people,key=lambda a:(-len(a),a))))
        person = rf'(?:{names})'
        target = rf'(?:{person}|他們|她們|他|她|眾人|大家)'
        subject = rf'{PREFIX}(?P<alias>{person})'
        # Every compatible intermediate chunk starts with a closed-list action;
        # do not carry a subject over a free-form clause or a full stop.
        actions = (r'聽了(?:這話|這篇話|如此說)?|聽說(?:了)?|聽見(?:這話|此話)|聞言|'
                   r'一聽|見狀|見問|見[^，,]{0,12}如此|仍不明白|登時撂下臉來|'
                   r'趕上來|赶上來|走過來|走進來|走了進來|起身|站起來|站住|'
                   r'轉身|回頭|側身|伸手|搖頭|點頭|點點頭|搖搖頭|含淚|'
                   r'唬了一跳|唬的|嚇得|拍手|跺腳|一面躲|卻不答應|不肯|'
                   r'不得已|想了一想|想了想|不得不|忙不迭')
        action = rf'(?:{ADV}{{0,4}}(?:{actions}){ADV}{{0,2}})'
        speech = rf'(?:{VERB}|告道|勸|罵|囑咐|低問|悄問(?:道)?|吩咐(?:了)?|傳報)'
        act_obj = rf'(?:推|拉|叫|喚|問|勸|罵|吩咐(?:了)?|囑咐|告訴|回){target}(?:等)?'
        pred = (rf'{ADV}{{0,7}}(?:回頭|转頭|轉頭|趕上|赶上|走來|上前|含淚|得意|忙答|低著頭|搖著頭兒)?'
                rf'{ADV}{{0,5}}(?:(?:向|朝|對){target}(?:等)?{ADV}{{0,5}})?'
                rf'(?:{speech}|{act_obj}(?:{VERB})?)[：:]')
        self.composed = re.compile(rf'^{subject}(?:{action}[，,]\s*){{1,3}}{pred}$')
        self.direct = re.compile(rf'^{subject}{pred}$')
        self.safe_previous = re.compile(r'^[\u3400-\u9fff]{2,}')
        self.bad_bridge = re.compile(r'(?:原來|只道|聽見|聽說|想著|聽得|以為|心想|說是|又說|說起|傳說|曰|欲|要|囑咐|吩咐|所言|曾|夢|讓|叫|命|使|勸|請|問|向|對|與|和)\s*$')
        self.reported = re.compile(r'(?:聽(?:見|說|得)|心(?:想|道)|想道|原話|轉述|替.{0,6}傳話|想起|猜是|料是|(?:叫|命|讓|央|求|使|勸|請)[^，,]{0,18}(?:說|問|回))')

    def guess(self, r, paragraph):
        s = r['attribution_evidence']
        m = self.composed.fullmatch(s)
        reason = 'v2_explicit_subject_with_action'
        if not m:
            m = self.direct.fullmatch(s)
            reason = 'v2_explicit_speech_or_recipient'
        if not m and re.search(r'[，,]',s):
            before, tail = re.split(r'[，,]',s)[-2:]
            # A new subject directly followed by a speech cue after a comma.
            # Exclude reported, mental, or causative clauses nearby.
            if (len(before.strip()) >= 4 and self.safe_previous.match(before.strip()) and not self.bad_bridge.search(before.strip())
                    and not self.reported.search(s.rsplit('，',1)[0])
                    and not re.search(r'^(?:他|她|這|那)?(?:一面|二人|兩個|眾人|大家)', tail.strip())):
                m = self.base.explicit.fullmatch(tail.strip()) or self.direct.fullmatch(tail.strip())
                reason = 'v2_explicit_subject_in_final_clause'
        if not m:
            return '', '', ''
        alias = m['alias']
        if alias in ('寶玉','宝玉') and (r['chapter']=='56' or re.search(r'甄[家府]|甄寶玉|甄宝玉',paragraph)):
            return '', '', ''
        return self.base.people[alias], alias, reason


def dump(path, rows, columns):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w = csv.DictWriter(f,fieldnames=columns)
        w.writeheader()
        w.writerows(rows)


def main():
    with V1.open(encoding='utf-8-sig',newline='') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        columns = reader.fieldnames + ['speaker_rule_v1','supplement_rule']
    with BODY.open(encoding='utf-8') as f:
        body = {r['chapter']:r['paragraphs'] for line in f for r in [json.loads(line)]}
    rules = FillRules()
    new = []
    likely = sum(r['quote_type_rule']=='likely_dialogue' for r in rows)
    empty_before = sum(not r['speaker_rule'] for r in rows)
    for r in rows:
        r['speaker_rule_v1'] = r['speaker_rule']
        r['supplement_rule'] = ''
        if r['quote_type_rule']!='likely_dialogue' or r['speaker_rule'] or r['speaker_reviewed']:
            continue
        paragraph = body[int(r['chapter'])][int(r['paragraph'])-1]
        assert paragraph[int(r['start']):int(r['end'])] == r['raw_quote']
        speaker, alias, reason = rules.guess(r,paragraph)
        if speaker:
            r.update(speaker_rule=speaker,speaker_alias_rule=alias,supplement_rule=reason)
            new.append(r)
    dump(OUT,rows,columns)
    dump(ADDED,new,columns)
    empty_likely = sum(r['quote_type_rule']=='likely_dialogue' and not r['speaker_rule'] for r in rows)
    result = dict(rows=len(rows),likely_dialogue=likely,blank_before=empty_before,
                  blank_after=sum(not r['speaker_rule'] for r in rows),
                  likely_blank_before=empty_likely+len(new),likely_blank_after=empty_likely,
                  added=len(new),by_rule=dict(Counter(r['supplement_rule'] for r in new)),
                  added_by_speaker=dict(Counter(r['speaker_rule'] for r in new).most_common()),
                  total_by_speaker=dict(Counter(r['speaker_rule'] for r in rows if r['speaker_rule']).most_common()))
    REPORT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('added_by_speaker','total_by_speaker')})
    # Deterministic review sample for inspection; deliberately not human labels.
    for r in random.Random(394).sample(new,min(30,len(new))):
        print(r['id'], r['speaker_rule'], r['attribution_evidence'], r['inner_text'][:42])


if __name__=='__main__':
    main()
