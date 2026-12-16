#!/usr/bin/env python3
"""Add only context-checked target dialogues from the frozen training chapters."""
import json
from collections import Counter, defaultdict
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from run_baselines import HERE, OUT, SOURCE, SEED, read_csv, csv_out, json_out, normalized_key

# Checked against attribution evidence and direct speech, not by nearest name.
# Excludes collective speech and 宝钗 reciting the jade inscription.
CHECKED = {
'薛寶釵': {
 '問候與日常':'008-003-403 008-010-181 019-027-15 020-008-259 026-019-126 028-006-319 028-007-271 028-011-181 031-006-1343 031-006-1661 036-005-212 057-020-354 057-020-625 057-023-234 064-006-163',
 '勸解與探病':'008-021-404 020-001-17 020-005-526 021-001-147 034-001-297 034-001-398 034-001-681 034-001-1204 034-016-1355 077-002-269 077-002-436',
 '詩社與家務':'037-034-145 037-035-519 048-020-160 050-001-7 050-087-89 050-092-527 057-020-101'},
'林黛玉': {
 '日常往來':'007-014-125 008-017-47 008-020-101 008-021-132 008-022-259 008-023-98 019-019-91 019-019-165 019-020-12 019-021-40 019-021-128 019-026-18 019-027-37 021-001-81 026-013-94 026-014-24 028-011-448 036-012-40 045-013-150 045-014-376 057-021-100',
 '爭辯與探病':'020-009-350 022-010-216 023-025-115 025-026-451 026-021-171 028-003-233 028-005-28 028-033-91 034-003-450 034-003-504 034-017-193 057-008-329',
 '戲文與詩社':'022-014-129 044-001-44 048-009-705 050-087-44 050-104-199 051-022-61 064-006-224 070-014-39 070-014-106 076-004-355'},
'賈探春': {
 '家務與勸解':'046-016-101 055-008-1010 055-009-164 055-011-16 055-016-13 060-012-96 060-014-13 073-005-575 073-008-152 073-008-603 073-009-122 075-003-268',
 '宴飲與遊戲':'040-011-104 048-018-138 050-087-171 062-004-1013 062-021-84 070-030-462'}
}


def main():
    info=json.loads((OUT/'章回划分.json').read_text()); train_ch=set(info['chapters']['train']); dev_ch=set(info['chapters']['dev'])
    tr=read_csv(OUT/'训练.csv'); dv=read_csv(OUT/'验证.csv')
    body={r['chapter']:r['paragraphs'] for ln in (HERE.parent/'corpus/正文/正文_八十回.jsonl').open(encoding='utf-8') for r in [json.loads(ln)] if r['chapter'] in train_ch}
    allrows=read_csv(SOURCE); source={r['id']:r for r in allrows if int(r['chapter']) in train_ch}
    chapter_keys=defaultdict(set)
    for r in allrows:
        # Use raw quote identity only as a split-leakage guard; no test labels or predictions.
        chapter_keys[normalized_key(r['inner_text'])].add(int(r['chapter']))
    train_keys={normalized_key(r['text']) for r in tr}
    wanted={}
    for speaker,scenes in CHECKED.items():
        for scene,ids in scenes.items():
            for i in ids.split():
                assert i not in wanted
                wanted[i]=(speaker,scene)
    reviewed=[]; added=[]
    for i,(s,scene) in wanted.items():
        a=source[i]; ch=int(a['chapter']); text=body[ch][int(a['paragraph'])-1]; start,end=int(a['start']),int(a['end']); assert text[start:end]==a['raw_quote'] and not a['speaker_rule'] and a['quote_type_rule']=='likely_dialogue'
        key=normalized_key(a['inner_text']); status='added'
        if not key or len(chapter_keys[key])!=1 or key in train_keys: status='duplicate_or_empty'
        out=dict(id=i,chapter=ch,text=a['inner_text'].strip(),speaker_reviewed=s,scene=scene,status=status,evidence=a['attribution_evidence'],left=a['left_context'],right=a['right_context'])
        reviewed.append(out)
        if status=='added':
            train_keys.add(key); added.append(dict(id=i,chapter=str(ch),text=out['text'],speaker_rule=s,rule_layer='context_review'))
    assert {int(r['chapter']) for r in dv}<=dev_ch and not train_ch&dev_ch
    assert not {normalized_key(r['text']) for r in added}&{normalized_key(r['text']) for r in dv}
    yt=np.array([r['speaker_rule'] for r in dv]); labels=info['classes']; results={}; outputs={}; points=[]
    for name,train in [('before',tr),('after',tr+added)]:
        t=[r['speaker_rule'] for r in train]; cnt=Counter(t); w={s:n**-.5 for s,n in cnt.items()}; norm=sum(cnt[k]*w[k] for k in w)/len(t)
        v=TfidfVectorizer(analyzer='char',ngram_range=(1,3),min_df=2,sublinear_tf=True)
        m=LogisticRegression(C=1,class_weight={k:val/norm for k,val in w.items()},max_iter=4000,random_state=SEED)
        m.fit(v.fit_transform([r['text'] for r in train]),t); p=m.predict_proba(v.transform([r['text'] for r in dv])); top=m.classes_[np.argsort(-p,axis=1,kind='stable')[:,:5]]; pred=top[:,0]; outputs[name]=pred
        results[name]=dict(train=len(train),top1=float((pred==yt).mean()),top5=float((top==yt[:,None]).any(axis=1).mean()),macro_f1=float(f1_score(yt,pred,labels=labels,average='macro',zero_division=0)),predicted_baoyu=int((pred=='賈寶玉').sum()),targets={s:dict(n=int((yt==s).sum()),correct=int(((yt==s)&(pred==s)).sum()),to_baoyu=int(((yt==s)&(pred=='賈寶玉')).sum())) for s in CHECKED})
    a,b=outputs['before'],outputs['after']; assert (a==yt).sum()==135
    for r,y,x,z in zip(dv,yt,a,b): points.append(dict(id=r['id'],chapter=r['chapter'],speaker_rule=y,before=x,after=z,before_correct=int(x==y),after_correct=int(z==y)))
    stat=dict(reviewed=len(reviewed),added=len(added),by_speaker=dict(Counter(r['speaker_rule'] for r in added)),chapters={s:len({r['chapter'] for r in added if r['speaker_rule']==s}) for s in CHECKED},gains=int(((a!=yt)&(b==yt)).sum()),losses=int(((a==yt)&(b!=yt)).sum()),**results)
    csv_out('定向补标_原文复核.csv',reviewed); csv_out('训练_定向补标版.csv',tr+added); csv_out('定向补标_逐题对照.csv',points); json_out('定向补标_结果.json',stat); print(stat)


if __name__=='__main__': main()
