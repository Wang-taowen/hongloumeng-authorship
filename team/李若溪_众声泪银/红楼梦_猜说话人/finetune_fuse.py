#!/usr/bin/env python3
"""Development-only RBT3 fine-tuning and probability fusion."""
import argparse
import hashlib
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score

from optimize_models import encode
from run_baselines import HERE, OUT, SEED, read_csv, csv_out, json_out

RBT_REV = '0aa0527ff4170f29e1dfd3eb6ef60dc67e1bf75c'


def data():
    tr, dev = [read_csv(OUT/n) for n in ('训练.csv','验证.csv')]
    labels = sorted({r['speaker_rule'] for r in tr})
    assert (len(tr),len(dev),len(labels)) == (2195,425,22)
    to_id = {n:i for i,n in enumerate(labels)}
    return ([r['text'] for r in tr],[r['text'] for r in dev],
            np.array([to_id[r['speaker_rule']] for r in tr]),np.array([to_id[r['speaker_rule']] for r in dev]),labels)


def metrics(p,y):
    assert p.shape==(425,22) and np.isfinite(p).all() and np.allclose(p.sum(axis=1),1,atol=1e-5)
    top = np.argsort(-p,axis=1,kind='stable')[:,:5]
    return dict(macro_f1=float(f1_score(y,top[:,0],labels=range(22),average='macro',zero_division=0)),
                top1=float((top[:,0]==y).mean()),top5=float((top==y[:,None]).any(axis=1).mean()))


def rank(r):
    return r['macro_f1'],r['top1'],r['top5']


def finetune(folder, device):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup
    x,z,t,y,labels = data()
    torch.manual_seed(SEED); torch.set_num_threads(5)
    tokenizer = AutoTokenizer.from_pretrained(str(folder),local_files_only=True)
    options = dict(truncation=True,max_length=128,padding=True,return_tensors='pt')
    model = AutoModelForSequenceClassification.from_pretrained(str(folder),num_labels=len(labels),local_files_only=True).to(device)
    train_labels = torch.from_numpy(t).long()
    weights = torch.from_numpy((np.bincount(t).astype('float32') ** -.5)); weights /= (weights * torch.bincount(train_labels)).sum()/len(t)
    weights = weights.to(device)
    opt = torch.optim.AdamW(model.parameters(),lr=4e-5,weight_decay=.01)
    batch_size=32; epochs=5
    steps=epochs*((len(x)+batch_size-1)//batch_size)
    sched=get_linear_schedule_with_warmup(opt,steps//10,steps)
    rng=np.random.default_rng(SEED)
    trials=[]; best=None
    checkpoint=OUT/'RBT3最佳权重'
    checkpoint.mkdir(exist_ok=False)
    model.config.id2label={i:n for i,n in enumerate(labels)}
    model.config.label2id={n:i for i,n in enumerate(labels)}
    tokenizer.save_pretrained(checkpoint)
    for epoch in range(1,epochs+1):
        model.train(); losses=[]; idx=rng.permutation(len(x))
        for start in range(0,len(idx),batch_size):
            ids=idx[start:start+batch_size]
            batch=tokenizer([x[j] for j in ids],**options).to(device)
            opt.zero_grad(set_to_none=True)
            scores=model(**batch).logits
            loss=torch.nn.functional.cross_entropy(scores,train_labels[ids].to(device),weight=weights)
            loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
            opt.step(); sched.step(); losses.append(loss.item())
        model.eval(); parts=[]
        with torch.no_grad():
            for i in range(0,len(z),batch_size):
                scores=model(**tokenizer(z[i:i+batch_size],**options).to(device)).logits
                parts.append(scores.softmax(dim=-1).cpu().numpy())
        p=np.concatenate(parts)
        result=dict(epoch=epoch,train_loss=float(np.mean(losses)),**metrics(p,y))
        print(result,flush=True); trials.append(result)
        if best is None or rank(result)>rank(best[0]):
            best=result,p.copy()
            model.save_pretrained(checkpoint,safe_serialization=True)
    csv_out('RBT3微调逐轮验证.csv',trials)
    np.savez_compressed(OUT/'RBT3验证概率.npz',prob=best[1],labels=np.array(labels),ids=np.array([r['id'] for r in read_csv(OUT/'验证.csv')]))
    json_out('RBT3微调结果.json',dict(revision=RBT_REV,weight_sha256=hashlib.sha256((folder/'pytorch_model.bin').read_bytes()).hexdigest(),epochs=epochs,device=device,lr=4e-5,alpha=.5,max_tokens=128,best=best[0],test='not accessed'))


def fuse(bge):
    x,z,t,y,labels=data()
    freq=np.bincount(t)
    def fit(a,b,c,alpha):
        w=freq.astype(float)**-alpha; w/=np.average(w,weights=freq)
        return LogisticRegression(C=c,class_weight=dict(enumerate(w)),max_iter=4000,random_state=SEED).fit(a,t).predict_proba(b)
    probs={}
    for n,grams,c,alpha in [('TFIDF_Top1',(1,3),1.,.5),('TFIDF_Macro',(1,2),4.,1.)]:
        v=TfidfVectorizer(analyzer='char',ngram_range=grams,min_df=2,sublinear_tf=True); probs[n]=fit(v.fit_transform(x),v.transform(z),c,alpha)
    cache=OUT/'融合固定模型概率.npz'
    ids=[r['id'] for r in read_csv(OUT/'验证.csv')]
    if cache.exists():
        with np.load(cache,allow_pickle=False) as saved:
            assert list(saved['ids'])==ids and list(saved['labels'])==labels
            probs['BGE']=saved['prob']
    else:
        e=encode(x+z,bge); probs['BGE']=fit(e[:len(x)],e[len(x):],16.,0.)
        np.savez_compressed(cache,prob=probs['BGE'],ids=np.array(ids),labels=np.array(labels))
    f=OUT/'RBT3验证概率.npz'
    if f.is_file():
        rbt=np.load(f,allow_pickle=False)
        assert list(rbt['labels'])==labels and list(rbt['ids'])==[r['id'] for r in read_csv(OUT/'验证.csv')]
        probs['RBT3']=rbt['prob']
    singles={name:metrics(p,y) for name,p in probs.items()}
    rows=[]
    def result(a,b,c,wa,wb,wc):
        p = wa*probs[a]+wb*probs[b]
        if c: p = p+wc*probs[c]
        rows.append(dict(a=a,b=b,c=c,wa=wa,wb=wb,wc=wc,**metrics(p,y)))
    for classic in ('TFIDF_Top1','TFIDF_Macro'):
        for other in sorted(set(probs)-{'TFIDF_Top1','TFIDF_Macro'}):
            for i in range(1,10): result(classic,other,'',i/10,(10-i)/10,0.)
        if 'RBT3' in probs:
            for i in range(1,9):
                for j in range(1,10-i): result(classic,'BGE','RBT3',i/10,j/10,(10-i-j)/10)
    best=max(rows,key=rank)
    best_top=max(rows,key=lambda r:(r['top1'],r['macro_f1'],r['top5']))
    feasible=[r for r in rows if r['top1']>=singles['TFIDF_Top1']['top1']]
    tradeoff=max(feasible,key=rank) if feasible else None
    suffix='' if 'RBT3' in probs else '_仅TFIDF和BGE'
    csv_out(f'融合权重验证对照{suffix}.csv',rows)
    summary=dict(singles=singles,best_macro=best,best_top1=best_top,best_at_or_above_prior_top1=tradeoff,trial_count=len(rows),test='not accessed; all weights tuned on dev')
    json_out(f'融合验证结果{suffix}.json',summary)
    print(summary,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('mode',choices=('rbt3','fuse')); p.add_argument('--device',default='cpu'); a=p.parse_args()
    if a.mode=='rbt3': finetune(HERE/'.rbt3',a.device)
    else: fuse(HERE/'.bge')
