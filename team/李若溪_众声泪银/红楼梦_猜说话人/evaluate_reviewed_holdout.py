#!/usr/bin/env python3
"""Frozen two-model comparison on a manually adjudicated holdout subset."""
import json
from collections import Counter
import numpy as np
from scipy.sparse import hstack
from scipy.stats import binomtest
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.preprocessing import MaxAbsScaler
from run_baselines import OUT,SEED,read_csv,csv_out,json_out,normalized_key
from try_style_features import features

# Three candidates per rule-labelled character, seed 1803, judged against
# unlabelled source context before predictions. Joint speech is excluded.
REVIEW = {
 '史湘雲':'032-002-287 056-012-201 032-002-556',
 '尤氏':'043-008-592 043-008-125 010-007-39',
 '平兒':'056-002-171 042-004-186 063-025-66',
 '晴雯':'030-015-104 063-001-299 063-001-212',
 '李紈':'042-012-738 056-003-322 063-022-173',
 '林黛玉':'042-012-601 030-008-18 042-011-879',
 '王夫人':'003-010-99 043-002-250 032-008-55',
 '王熙鳳':'067-017-1545 027-012-132 072-003-1960',
 '紫鵑':'030-002-25 030-002-202 030-002-63',
 '茗煙':'043-011-434 043-010-215 043-011-216',
 '薛姨媽':'067-003-275 067-002-123',
 '薛寶釵':'067-009-131 032-008-396 032-006-424',
 '薛蟠':'067-004-373 067-004-234 067-003-86',
 '襲人':'063-024-117 067-014-277 063-024-246',
 '賈寶玉':'063-027-72 030-006-160 017-026-503',
 '賈探春':'056-006-350 027-015-95 056-003-64',
 '賈政':'017-026-432 017-025-162 017-026-53',
 '賈母':'043-016-306 003-022-175 003-011-63',
 '賈珍':'017-017-301 010-014-202 010-006-193',
 '賈璉':'072-003-1554 072-003-1517 072-003-1981',
 '鴛鴦':'072-002-1229 072-002-1120 072-002-1289',
 '麝月':'063-003-476 056-015-131 063-002-855',
}
EXCLUDED={'067-004-302':'原文明示「薛姨媽同寶釵因問」；非單一說話人'}


def main():
    split=json.loads((OUT/'章回划分.json').read_text(encoding='utf-8')); train=read_csv(OUT/'训练.csv'); hold={r['id']:r for r in read_csv(OUT/'测试候选_待复核.csv')}; reviewed=[]
    for s,group in REVIEW.items():
        for ident in group.split(): reviewed.append(dict(hold[ident],speaker_reviewed=s,quote_type_reviewed='dialogue',notes='原文上下文复核：单一说话人'))
    selected=reviewed+[dict(hold[i],quote_type_reviewed='joint_speech',notes=note) for i,note in EXCLUDED.items()]
    assert len(selected)==len({r['id'] for r in selected})==66 and len(reviewed)==65
    assert {int(r['chapter']) for r in reviewed}<=set(split['chapters']['test'])
    assert not {normalized_key(r['text']) for r in reviewed}&{normalized_key(r['text']) for r in train}
    # Write adjudications before scoring, never replace the original blank sheet.
    csv_out('留出集_分层复核66条.csv',selected)
    classes=sorted(REVIEW); ids={s:i for i,s in enumerate(classes)}
    tr=[r['text'] for r in train]; tt=[r['text'] for r in reviewed]; t=np.array([ids[r['speaker_rule']] for r in train]); y=np.array([ids[r['speaker_reviewed']] for r in reviewed]); c=np.bincount(t); w=c.astype(float)**-.5;w/=np.average(w,weights=c)
    vec=TfidfVectorizer(analyzer='char',ngram_range=(1,3),min_df=2,sublinear_tf=True); a=vec.fit_transform(tr); b=vec.transform(tt)
    f=lambda s:{k:v for k,v in features(s).items() if k.startswith('phrase:')}; dic=DictVectorizer(); sa=dic.fit_transform(map(f,tr)); sb=dic.transform(map(f,tt)); sc=MaxAbsScaler().fit(sa); scale=np.sqrt(sa.shape[1]); assert sa.shape[1]==28
    prior=np.argsort(-c,kind='stable')[:5]; tops={'frequency':np.tile(prior,(len(y),1))}
    for name,x,z in [('tfidf',a,b),('tfidf_phrases',hstack([a,sc.transform(sa)/scale],format='csr'),hstack([b,sc.transform(sb)/scale],format='csr'))]:
        model=LogisticRegression(C=1,class_weight=dict(enumerate(w)),max_iter=4000,random_state=SEED).fit(x,t); p=model.predict_proba(z); tops[name]=model.classes_[np.argsort(-p,axis=1,kind='stable')[:,:5]]
    def stat(top):return dict(n=len(y),top1_hits=int((top[:,0]==y).sum()),top1=float((top[:,0]==y).mean()),top5_hits=int((top==y[:,None]).any(axis=1).sum()),top5=float((top==y[:,None]).any(axis=1).mean()),macro_f1=float(f1_score(y,top[:,0],labels=range(22),average='macro',zero_division=0)))
    a=tops['tfidf'][:,0]==y;b=tops['tfidf_phrases'][:,0]==y;g=int((~a&b).sum());l=int((a&~b).sum())
    pairs=[]
    for i,r in enumerate(reviewed):pairs.append(dict(id=r['id'],chapter=r['chapter'],speaker_reviewed=r['speaker_reviewed'],text=r['text'],**{n+'_top5':' | '.join(classes[j] for j in p[i]) for n,p in tops.items()},base_correct=int(a[i]),phrase_correct=int(b[i])))
    csv_out('留出集_两模型逐题对照.csv',pairs)
    by_ch=Counter(r['chapter'] for r in reviewed); result=dict(frame='592 preselected rule-attributed holdout candidates; 3 per rule class; not natural-frequency estimate',reviewed=66,excluded=1,scored=65,chapters=dict(by_ch),metrics={n:stat(p) for n,p in tops.items()},wrong_to_right=g,right_to_wrong=l,paired_exact_p=float(binomtest(g,g+l,.5).pvalue) if g+l else 1.)
    json_out('留出集_分层复核测试结果.json',result);print(result)

if __name__=='__main__':main()
