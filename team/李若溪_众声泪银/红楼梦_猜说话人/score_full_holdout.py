#!/usr/bin/env python3
"""Score the locked two-model comparison after full contextual candidate review."""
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


def main():
    split=json.loads((OUT/'章回划分.json').read_text(encoding='utf-8')); names=sorted(split['classes']); ids={n:i for i,n in enumerate(names)}
    train=read_csv(OUT/'训练.csv'); hold=read_csv(OUT/'测试候选_待复核.csv')
    judgments=[r for n in ('复核_A.csv','复核_B.csv') for r in read_csv(OUT/n)]; jid={r['id']:r for r in judgments}
    assert len(hold)==len(judgments)==len(jid)==592 and set(jid)=={r['id'] for r in hold}
    old={r['id']:r for r in read_csv(OUT/'留出集_分层复核66条.csv')}
    checks=[]; disagreements=[]
    for r in hold:
        j=jid[r['id']]; typ=j['quote_type_reviewed'].strip(); person=j['speaker_reviewed'].strip()
        if r['id'] in old:
            o=old[r['id']]; ot='joint' if o['quote_type_reviewed']=='joint_speech' else o['quote_type_reviewed']
            if (typ,person)!=(ot,o['speaker_reviewed']): disagreements.append((r['id'],typ,person,ot,o['speaker_reviewed']))
            # Preserve already frozen original adjudications; retain the second read for audit.
            typ,person=ot,o['speaker_reviewed']
        use=typ=='dialogue' and person in ids
        checks.append(dict(r,quote_type_reviewed=typ,speaker_reviewed=person,notes=j['notes'],included=int(use),prior_review=int(r['id'] in old),second_pass_type=j['quote_type_reviewed'],second_pass_speaker=j['speaker_reviewed']))
    tt=[r for r in checks if r['included']]
    assert all(r['quote_type_reviewed'] in {'dialogue','joint','non_dialogue','unresolved','out_of_scope'} for r in checks)
    assert {int(r['chapter']) for r in train}<=set(split['chapters']['train'])
    assert not (set(split['chapters']['train']) & set(split['chapters']['test']))
    assert {int(r['chapter']) for r in tt}<=set(split['chapters']['test'])
    assert {normalized_key(r['text']) for r in tt}.isdisjoint({normalized_key(r['text']) for r in train})
    assert {r['speaker_reviewed'] for r in tt}==set(names)
    csv_out('完整留出集_AI原文复核.csv',checks)
    x=[r['text'] for r in train]; z=[r['text'] for r in tt]; t=np.array([ids[r['speaker_rule']] for r in train]); y=np.array([ids[r['speaker_reviewed']] for r in tt]); c=np.bincount(t);w=c.astype(float)**-.5;w/=np.average(w,weights=c)
    tf=TfidfVectorizer(analyzer='char',ngram_range=(1,3),min_df=2,sublinear_tf=True); a=tf.fit_transform(x); b=tf.transform(z)
    f=lambda s:{k:v for k,v in features(s).items() if k.startswith('phrase:')}
    v=DictVectorizer();xa=v.fit_transform(map(f,x));xb=v.transform(map(f,z));scale=MaxAbsScaler().fit(xa);factor=np.sqrt(xa.shape[1]);assert xa.shape[1]==28
    prior=np.argsort(-c,kind='stable')[:5]; pred={'频次':np.tile(prior,(len(tt),1))}
    for name,xx,zz in [('TFIDF',a,b),('常用表达',hstack([a,scale.transform(xa)/factor],format='csr'),hstack([b,scale.transform(xb)/factor],format='csr'))]:
        m=LogisticRegression(C=1,class_weight=dict(enumerate(w)),max_iter=4000,random_state=SEED).fit(xx,t)
        pred[name]=m.classes_[np.argsort(-m.predict_proba(zz),axis=1,kind='stable')[:,:5]]
    def stat(p):
        hit=p[:,0]==y; in5=(p==y[:,None]).any(1)
        return dict(top1_hits=int(hit.sum()),top1=float(hit.mean()),top5_hits=int(in5.sum()),top5=float(in5.mean()),macro_f1=float(f1_score(y,p[:,0],labels=range(22),average='macro',zero_division=0)),baoyu_guesses=int((p[:,0]==ids['賈寶玉']).sum()))
    aa=pred['TFIDF'][:,0]==y;bb=pred['常用表达'][:,0]==y
    g=int((~aa&bb).sum());l=int((aa&~bb).sum())
    chapters=sorted({int(r['chapter']) for r in tt})
    by_ch=np.array([int(r['chapter']) for r in tt]); diff=bb.astype(int)-aa.astype(int)
    chapter_delta=np.array([diff[by_ch==ch].sum() for ch in chapters]); chapter_n=np.array([(by_ch==ch).sum() for ch in chapters]); ix=np.random.default_rng(SEED).integers(0,len(chapters),size=(5000,len(chapters)))
    ci=np.quantile(chapter_delta[ix].sum(axis=1)/chapter_n[ix].sum(axis=1),[.025,.975]).tolist()
    result=dict(review='AI contextual review; no independent human sign-off',frame='all rule-attributed holdout candidates already selected into test; not all held-out dialogue',candidates=len(checks),scored=len(tt),exclusions=dict(Counter(r['quote_type_reviewed'] if r['quote_type_reviewed']!='dialogue' else 'speaker_outside_22_or_blank' for r in checks if not r['included'])),prior_review_disagreements=disagreements,metrics={n:stat(p) for n,p in pred.items()},wrong_to_right=g,right_to_wrong=l,chapter_bootstrap_95pct_top1_difference=ci,paired_itemwise_exact_p=float(binomtest(g,g+l,.5).pvalue) if g+l else 1.)
    csv_out('完整留出集_人物成绩.csv',[dict(speaker=n,n=int((y==i).sum()),**{f'{k}_{metric}':int(((y==i)&((p[:,0]==y) if metric=='top1_hits' else (p==y[:,None]).any(1))).sum()) for k,p in pred.items() for metric in ('top1_hits','top5_hits')}) for i,n in enumerate(names)])
    csv_out('完整留出集_逐题预测.csv',[dict(id=r['id'],chapter=r['chapter'],speaker_reviewed=r['speaker_reviewed'],text=r['text'],**{k+'_top5':' | '.join(names[j] for j in p[i]) for k,p in pred.items()}) for i,r in enumerate(tt)])
    json_out('完整留出集_结果.json',result); print(result)

if __name__=='__main__':main()
