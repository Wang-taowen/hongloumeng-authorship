#!/usr/bin/env python3
"""Rebuild the best Top-1 configuration; diagnose frozen development data only."""
import random
from collections import Counter, defaultdict
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from run_baselines import OUT,SOURCE,SEED,read_csv,csv_out,json_out


def main():
    tr,dev=[read_csv(OUT/n) for n in ('训练.csv','验证.csv')]
    ch={r['chapter'] for r in tr}|{r['chapter'] for r in dev}
    source={r['id']:r for r in read_csv(SOURCE) if r['chapter'] in ch}
    counts=Counter(r['speaker_rule'] for r in tr); majority=counts.most_common(1)[0][0]
    v=TfidfVectorizer(analyzer='char',ngram_range=(1,3),min_df=2,sublinear_tf=True)
    w={s:n**-.5 for s,n in counts.items()}; norm=sum(counts[s]*w[s] for s in w)/len(tr)
    m=LogisticRegression(C=1,class_weight={s:a/norm for s,a in w.items()},max_iter=4000,random_state=SEED)
    m.fit(v.fit_transform([r['text'] for r in tr]),[r['speaker_rule'] for r in tr]); x=v.transform([r['text'] for r in dev]); p=m.predict_proba(x)
    vocabulary=v.get_feature_names_out(); rows=[]
    for i,(r,z) in enumerate(zip(dev,p)):
        order=np.argsort(-z,kind='stable'); top=m.classes_[order]; pred=top[0]; true=r['speaker_rule']; a=source[r['id']]
        n=sum('\u3400'<=c<='\u9fff' for c in r['text']); j=int(np.where(m.classes_==true)[0][0]); xx=x[i]; delta=xx.data*(m.coef_[order[0],xx.indices]-m.coef_[j,xx.indices]); cues=[str(vocabulary[xx.indices[k]]) for k in np.argsort(-delta)[:5] if delta[k]>0]
        rows.append(dict(**r,predicted=pred,correct=int(pred==true),true_rank=int(np.where(top==true)[0][0])+1,top5=' | '.join(top[:5]),top1_score=float(z[order[0]]),margin=float(z[order[0]]-z[order[1]]),han_chars=n,length='<10' if n<10 else '10–29' if n<30 else '≥30',features_favoring_prediction=' | '.join(cues),left=a['left_context'],right=a['right_context'],evidence=a['attribution_evidence'],reviewed_speaker='',review_note=''))
    assert sum(r['correct'] for r in rows)==135 and sum(r['true_rank']<=5 for r in rows)==273
    def stats(a):
        return dict(n=len(a),correct=sum(r['correct'] for r in a),top1=sum(r['correct'] for r in a)/len(a),top5=sum(r['true_rank']<=5 for r in a)/len(a),prior_top1=sum(r['speaker_rule']==majority for r in a)/len(a))
    chars=[]
    for s,n in counts.most_common():
        t=[r for r in tr if r['speaker_rule']==s]; a=[r for r in rows if r['speaker_rule']==s]; cc=Counter(r['chapter'] for r in t); wrong=Counter(r['predicted'] for r in a if not r['correct'])
        chars.append(dict(speaker=s,train=n,train_chapters=len(cc),max_chapter_fraction=max(cc.values())/n,dev_predicted=sum(r['predicted']==s for r in rows),**stats(a),most_confused_with=wrong.most_common(1)[0][0] if wrong else ''))
    mistakes=[r for r in rows if not r['correct']]; pairs=Counter((r['speaker_rule'],r['predicted']) for r in mistakes)
    rng=random.Random(4101); sample=[]
    for length in ('<10','10–29','≥30'):
        sample+=rng.sample([r for r in mistakes if r['length']==length],6)
    csv_out('错题诊断_逐题.csv',rows); csv_out('错题诊断_人物.csv',chars)
    csv_out('错题诊断_混淆.csv',[dict(actual=s,predicted=p,count=n) for (s,p),n in pairs.most_common()]); csv_out('错题诊断_分层抽查18条.csv',sample)
    summary=dict(overall=stats(rows),majority=majority,majority_predicted=sum(r['predicted']==majority for r in rows),by_length={k:stats([r for r in rows if r['length']==k]) for k in ('<10','10–29','≥30')},by_rule={k:stats([r for r in rows if r['rule_layer']==k]) for k in sorted({r['rule_layer'] for r in rows})},top_confusions=pairs.most_common(12))
    json_out('错题诊断_统计.json',summary)
    print(summary); print([(r['speaker'],r['n'],r['correct'],r['dev_predicted'],r['train'],r['train_chapters']) for r in chars]);
    for r in sample: print(r['id'],r['speaker_rule'],r['predicted'],r['text'][:130],r['evidence'][-110:],r['features_favoring_prediction'])


if __name__=='__main__': main()
