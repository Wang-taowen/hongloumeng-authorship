#!/usr/bin/env python3
"""Conservative v3: named actions and tightly bounded, non-chained continuations."""
import csv
import json
import random
import re
from collections import Counter

from classify_quotes import ADV, BODY, DATA, VERB
from fill_speakers import FillRules, dump


class ContextRules:
    def __init__(self):
        self.base = FillRules().base
        person = '(?:'+'|'.join(map(re.escape,sorted(self.base.people,key=lambda s:(-len(s),s))))+')'
        target = rf'(?:{person}|他兩個|他二人|他們|她們|他|她|眾人|大家)'
        act = (rf'(?:看了|瞧了瞧|聽見這話|聽了[^，,]{{0,6}}|起身|忙起身|站起來|走進來|走來|'
               rf'披衣起來|嘻嘻的|含笑|磕頭有聲|紅了臉|咬著牙|屈指算一算|'
               rf'(?:攙著|抱住|拉住|推著){target}|(?:一把)?(?:抱住|拉住){target}|把剪子一撂)')
        speech = rf'(?:{VERB}|笑問(?:道)?|哭告|歎|嘆|笑回(?:道)?|勸|罵|告道)'
        address = rf'(?:(?:向|對|朝|問|哭告|勸|叫|告訴){target}(?:等)?{ADV}{{0,4}}{speech}?|{speech})'
        # The action must precede the speech predicate; nothing arbitrary can
        # take over the subject between the two.
        self.named = re.compile(rf'^(?:(?:又)?(?:只|忽|但)?(?:聽見|聽|聞|見)|這|那)?(?P<alias>{person}){ADV}{{0,5}}(?:{act}[，,]?{ADV}{{0,5}}){{0,2}}{address}[：:]$')
        self.continuation = re.compile(r'^(?:因|便|遂|乃)?(?:又|接著|接着|接連)(?:忙|復|复|笑|歎|嘆|哭|悄悄)?(?:說道|說|道|問道|問|答道|答|歎道|嘆道|囑咐(?:他)?(?:道)?)[：:]$')
        self.dream = re.compile(r'夢中|恍惚|夢見|想見|心中想')
        self.last_ambiguous = re.compile(r'[「“『‘]')

    def guess(self, row, previous, paragraph):
        clue = row['attribution_evidence'].strip()
        m = self.named.fullmatch(clue)
        if m and not self.dream.search(clue):
            alias = m['alias']
            if alias in ('寶玉','宝玉') and (row['chapter']=='56' or re.search(r'甄[家府]|甄寶玉|甄宝玉',paragraph)):
                return '', '', '', ''
            return self.base.people[alias], alias, 'v3_named_speech_with_action', clue
        if not previous or not previous['speaker_rule'] or previous['quote_status']!='paired':
            return '', '', '', ''
        end, start = int(previous['end']), int(row['start'])
        bridge = paragraph[end:start].strip()
        if not self.continuation.fullmatch(bridge):
            return '', '', '', ''
        # Do not inherit v2/v3 guesses, thoughts or an embedded quote. A
        # contiguous continuation cue is required, not merely a nearby name.
        if previous['decision_rule']!='explicit_subject' or previous['supplement_rule'] or self.last_ambiguous.search(previous['inner_text']):
            return '', '', '', ''
        evidence = f"{previous['id']}（{previous['attribution_evidence']}）随后紧接「{bridge}」"
        return previous['speaker_rule'], previous['speaker_alias_rule'], 'v3_same_turn_continuation', evidence


def main():
    with (DATA/'对白规则标注表_v2.csv').open(encoding='utf-8-sig',newline='') as f:
        reader = csv.DictReader(f)
        original = list(reader)
        cols = reader.fieldnames + ['speaker_rule_v2','context_rule','context_evidence']
    with BODY.open(encoding='utf-8') as f:
        body = {r['chapter']:r['paragraphs'] for line in f for r in [json.loads(line)]}
    rules = ContextRules()
    all_rows, added = [], []
    prior = None
    for row in original:
        ch,pid = int(row['chapter']),int(row['paragraph'])
        text = body[ch][pid-1]
        assert text[int(row['start']):int(row['end'])]==row['raw_quote']
        r = dict(row,speaker_rule_v2=row['speaker_rule'],context_rule='',context_evidence='')
        if row['quote_type_rule']=='likely_dialogue' and not (row['speaker_rule'] or row['speaker_reviewed']) and row['decision_rule']=='speech_cue_subject_unresolved':
            previous = prior if prior and (prior['chapter'],prior['paragraph'])==(row['chapter'],row['paragraph']) else None
            speaker,alias,method,evidence = rules.guess(row,previous,text)
            if speaker:
                r.update(speaker_rule=speaker,speaker_alias_rule=alias,context_rule=method,context_evidence=evidence)
                added.append(r)
        all_rows.append(r)
        prior = row
    dump(DATA/'对白规则标注表_v3.csv',all_rows,cols)
    dump(DATA/'新增说话人候选_v3.csv',added,cols)
    count = Counter(r['context_rule'] for r in added)
    stat = dict(rows=len(original),likely_dialogue=sum(r['quote_type_rule']=='likely_dialogue' for r in original),
                blank_before=sum(not r['speaker_rule'] for r in original),blank_after=sum(not r['speaker_rule'] for r in all_rows),
                likely_blank_before=sum(r['quote_type_rule']=='likely_dialogue' and not r['speaker_rule'] for r in original),
                likely_blank_after=sum(r['quote_type_rule']=='likely_dialogue' and not r['speaker_rule'] for r in all_rows),
                added=len(added),by_rule=dict(count),added_by_speaker=dict(Counter(r['speaker_rule'] for r in added).most_common()),
                total_by_speaker=dict(Counter(r['speaker_rule'] for r in all_rows if r['speaker_rule']).most_common()))
    (DATA/'上下文补标统计_v3.json').write_text(json.dumps(stat,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print({k:v for k,v in stat.items() if not k.endswith('_by_speaker')})
    rng = random.Random(2603)
    for method in count:
        pool = [r for r in added if r['context_rule']==method]
        for r in rng.sample(pool,min(len(pool),15)):
            print(r['id'],r['speaker_rule'],r['context_evidence'],r['inner_text'][:75],r['right_context'][:28])


if __name__=='__main__':
    main()
