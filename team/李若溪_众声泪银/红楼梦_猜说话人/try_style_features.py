#!/usr/bin/env python3
"""Compare text-only stylometric features with frozen TF-IDF validation baseline."""
import re
from collections import Counter

import numpy as np
from scipy.sparse import hstack, csr_matrix
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import MaxAbsScaler
from sklearn.linear_model import LogisticRegression
from finetune_fuse import data, metrics
from run_baselines import OUT,SEED,read_csv,csv_out,json_out

ADDRESS='老祖宗 老太太 太太 姨媽 姨娘 姑媽 舅母 奶奶 二奶奶 大嫂子 二嫂子 鳳姐姐 寶姐姐 林妹妹 寶兄弟 二哥哥 三姑娘 姐姐 妹妹 哥哥 兄弟 姑娘 爺 祖母 老爺 姥姥'.split()
MODAL='罷 吧 呢 麼 么 嗎 吗 呀 啊 哦 哩 嘛 了 矣 也 耳 哉 乎'.split()
PHRASES='難道 豈不 怎麼 怎樣 何苦 何必 可不是 可見 只怕 橫豎 究竟 原來 依我說 我看 你瞧 你聽 聽說 不許 不必 別 快些 且慢 倒不如 少不得 若是 倘或 明兒 今兒'.split()
PRONOUN='咱們 你們 他們 我們 我 你 他 她'.split()
CLAUSE=re.compile(r'[，,。！？；：、!?;:\n]+')
HAN=re.compile(r'[\u3400-\u9fff]')
REPEAT=re.compile(r'([\u3400-\u9fff])\1+')
ADDRESS_RE=re.compile('|'.join(sorted(ADDRESS,key=len,reverse=True)))
PRONOUN_RE=re.compile('|'.join(sorted(PRONOUN,key=len,reverse=True)))


def features(text):
    def log(n):return float(np.log1p(n))
    chars=HAN.findall(text); n=len(chars); clauses=[s.strip() for s in CLAUSE.split(text) if HAN.search(s)]
    d={'shape:length':log(n),'shape:clauses':log(len(clauses)), 'shape:avg_clause':log(n/max(1,len(clauses))),
       'shape:adjacent_repeat':log(len(REPEAT.findall(text))), 'shape:distinct_ratio':len(set(chars))/max(1,n),
       'shape:repeat_clause':log(len(clauses)-len(set(clauses)))}
    for mark,label in [('？?','question'),('！!','exclamation'),('，,','comma'),('。','period'),('……','ellipsis')]:
        count=sum(text.count(c) for c in set(mark)); d['shape:'+label]=log(count); d['shape:has_'+label]=float(count>0)
    for prefix,words,extract in [('address',ADDRESS,ADDRESS_RE.findall),('pronoun',PRONOUN,PRONOUN_RE.findall)]:
        occurrences=Counter(extract(text))
        for word in words:d[f'{prefix}:{word}']=log(occurrences[word]);
        d[f'{prefix}:total']=log(sum(occurrences.values()))
    for word in PHRASES:d['phrase:'+word]=log(text.count(word))
    cleaned=[re.sub(r'[^\u3400-\u9fff]+$','',s) for s in clauses]
    for particle in MODAL:
        d['modal:clause_'+particle]=log(sum(s.endswith(particle) for s in cleaned))
        d['modal:last_'+particle]=float(bool(cleaned) and cleaned[-1].endswith(particle))
    return d


def main():
    tr,dev,t,y,labels=data()
    tf=TfidfVectorizer(analyzer='char',ngram_range=(1,3),min_df=2,sublinear_tf=True)
    tr_x=tf.fit_transform(tr); dv_x=tf.transform(dev)
    c=np.bincount(t); w=c.astype(float)**-.5; w/=np.average(w,weights=c)
    def score(x,z):
        m=LogisticRegression(C=1,class_weight=dict(enumerate(w)),max_iter=4000,random_state=SEED)
        return m.fit(x,t).predict_proba(z)
    def run_style(columns=None):
        def fe(s):return {k:v for k,v in features(s).items() if columns is None or k.split(':',1)[0] in columns}
        v=DictVectorizer();a=v.fit_transform(map(fe,tr)); b=v.transform(map(fe,dev)); scale=MaxAbsScaler().fit(a)
        # Fixed family normalization, chosen without looking at labels.
        aa=csr_matrix(scale.transform(a)/np.sqrt(a.shape[1])); bb=csr_matrix(scale.transform(b)/np.sqrt(a.shape[1]));return aa,bb,a.shape[1]
    trials=[]; predictions={}
    def evaluate(name,x,z,style_weight,dimensions):
        p=score(x,z); pred=p.argmax(1); label_ids={n:i for i,n in enumerate(labels)}
        details=dict(config=name,style_weight=style_weight,style_dims=dimensions,**metrics(p,y),baoyu_guesses=int((pred==label_ids['賈寶玉']).sum()),**{s:int(((y==label_ids[s])&(pred==y)).sum()) for s in ('薛寶釵','林黛玉','賈探春')})
        trials.append(details); predictions[name]=p;return details
    base=evaluate('tfidf',tr_x,dv_x,0,0); assert base['top1']==135/425 and base['top5']==273/425
    a,b,n=run_style();evaluate('style_only',a,b,1,n)
    for weight in (.5,1.,2.,4.):evaluate(f'tfidf_style_{weight:g}',hstack([tr_x,weight*a],format='csr'),hstack([dv_x,weight*b],format='csr'),weight,n)
    for name,families in [('shape_modal',{'shape','modal'}),('address_pronoun',{'address','pronoun'}),('phrases',{'phrase'})]:
        a,b,n=run_style(families);evaluate('tfidf_'+name,hstack([tr_x,a],format='csr'),hstack([dv_x,b],format='csr'),1,n)
    keep=[r for r in trials if r['config'] not in ('tfidf','style_only')]; best=max(keep,key=lambda r:(r['top1'],r['macro_f1'],r['top5'])); best_macro=max(keep,key=lambda r:(r['macro_f1'],r['top1'],r['top5']))
    a=predictions['tfidf'].argmax(1); b=predictions[best['config']].argmax(1)
    rows=read_csv(OUT/'验证.csv')
    out=[dict(id=r['id'],chapter=r['chapter'],speaker_rule=labels[y[i]],baseline=labels[a[i]],style=labels[b[i]],baseline_correct=int(a[i]==y[i]),style_correct=int(b[i]==y[i])) for i,r in enumerate(rows)]
    csv_out('语言特征_验证对照.csv',trials);csv_out('语言特征_逐题对照.csv',out)
    summary=dict(train=len(tr),dev=len(dev),inputs='dialogue text only',test='not accessed',fixed='char 1–3 TF-IDF; C=1; alpha=.5',baseline=base,best_combined_top1=best,best_combined_macro=best_macro,gains=int(((a!=y)&(b==y)).sum()),losses=int(((a==y)&(b!=y)).sum()))
    json_out('语言特征_结果.json',summary);print(summary);print(trials)

if __name__=='__main__':main()
