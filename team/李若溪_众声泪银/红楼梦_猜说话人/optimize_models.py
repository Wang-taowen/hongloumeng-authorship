#!/usr/bin/env python3
"""Tune on the frozen dev set only; test data is never loaded."""
import argparse
import hashlib
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.svm import LinearSVC

from run_baselines import HERE, OUT, SEED, read_csv, csv_out, json_out

REVISION = '75c43b069aac4d136ba6bc1122f995fedcfd2781'


def encode(texts, folder):
    import onnxruntime as ort
    from tokenizers import Tokenizer
    opt = ort.SessionOptions()
    opt.intra_op_num_threads = 4
    opt.inter_op_num_threads = 1
    session = ort.InferenceSession(str(folder/'model_quantized.onnx'),sess_options=opt,providers=['CPUExecutionProvider'])
    tokenizer = Tokenizer.from_file(str(folder/'tokenizer.json'))
    tokenizer.enable_truncation(max_length=256)
    tokenizer.enable_padding(pad_id=tokenizer.token_to_id('[PAD]'))
    inputs = [x.name for x in session.get_inputs()]
    outputs = session.get_outputs()
    name = next((x.name for x in outputs if x.name=='last_hidden_state'), outputs[0].name)
    vectors = []
    for i in range(0,len(texts),16):
        batch = tokenizer.encode_batch(texts[i:i+16])
        lookup = {k:np.asarray([getattr(x,attr) for x in batch],dtype=np.int64) for k,attr in [('input_ids','ids'),('attention_mask','attention_mask'),('token_type_ids','type_ids')]}
        h = session.run([name],{k:lookup[k] for k in inputs})[0]
        if h.ndim!=3 or h.shape[-1]!=512:
            raise ValueError(f'unexpected bge hidden shape {h.shape}')
        v = h[:,0,:]  # BGE model card: CLS pooling, normalized.
        vectors.append(v / np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9))
    result = np.concatenate(vectors)
    assert result.shape==(len(texts),512) and np.isfinite(result).all()
    return result


def run(mode, folder):
    tr = read_csv(OUT/'训练.csv'); dev = read_csv(OUT/'验证.csv')
    assert len(tr)==2195 and len(dev)==425 and not ({r['chapter'] for r in tr}&{r['chapter'] for r in dev})
    xt = [r['text'] for r in tr]; xd = [r['text'] for r in dev]
    yt = [r['speaker_rule'] for r in tr]; yd = np.array([r['speaker_rule'] for r in dev])
    counts = Counter(yt); labels = sorted(counts)
    assert len(labels)==22 and set(labels)==set(yd)
    trials = []; best = {}; best_acc = {}; model_meta = {}

    def evaluate(xt,xd,name,feature,cs):
        for alpha in (0.,.25,.5,.75,1.):
            # Match sklearn's balanced weights at alpha=1, normalize expected weight to 1.
            weights = {key:(len(yt)/(len(labels)*counts[key]))**alpha for key in labels}
            norm = sum(counts[k]*weights[k] for k in labels)/len(yt)
            weights = {k:v/norm for k,v in weights.items()}
            for c in cs:
                model = (LinearSVC if name=='tfidf_svm' else LogisticRegression)(C=c,class_weight=weights,max_iter=4000,random_state=SEED)
                model.fit(xt,yt)
                scores = model.decision_function(xd) if name=='tfidf_svm' else model.predict_proba(xd)
                top = model.classes_[np.argsort(-scores,axis=1,kind='stable')[:,:5]]
                assert np.isfinite(scores).all() and len(top)==len(dev)
                r = dict(model=name,features=feature,C=c,alpha=alpha,macro_f1=float(f1_score(yd,top[:,0],labels=labels,average='macro',zero_division=0)),top1=float(accuracy_score(yd,top[:,0])),top5=float(np.mean((top==yd[:,None]).any(axis=1))))
                trials.append(r)
                rank = (r['macro_f1'],r['top1'],r['top5']); rank_acc = (r['top1'],r['macro_f1'],r['top5'])
                if name not in best or rank>best[name][0]: best[name] = rank,r,top,scores,model.classes_
                if name not in best_acc or rank_acc>best_acc[name][0]: best_acc[name] = rank_acc,r

    if mode=='tfidf':
        for grams in ((1,2),(1,3),(2,4)):
            tfidf = TfidfVectorizer(analyzer='char',ngram_range=grams,min_df=2,sublinear_tf=True)
            x = tfidf.fit_transform(xt); z = tfidf.transform(xd)
            for model in ('tfidf_logreg','tfidf_svm'):
                evaluate(x,z,model,f'char_{grams[0]}-{grams[1]}',(.25,1.,4.,16.))
    else:
        x = encode(xt+xd,folder)
        evaluate(x[:len(xt)],x[len(xt):],'bge_logreg','bge_cls_512_quantized',(.25,1.,4.,16.,64.))
        model_meta = dict(revision=REVISION,sha256={n:hashlib.sha256((folder/n).read_bytes()).hexdigest() for n in ('model_quantized.onnx','tokenizer.json')},tokens=256,pooling='CLS + L2')
    summary = dict(train=len(tr),dev=len(dev),classes=len(labels),labels='v3 rule labels; test not accessed',model_meta=model_meta,by_model={})
    for name,(_,metric,top,scores,classes) in best.items():
        ci = {n:i for i,n in enumerate(classes)}
        csv_out(f'优化预测_{name}.csv',[dict(id=r['id'],chapter=r['chapter'],speaker_rule=t,top5=' | '.join(names),top5_scores=' | '.join(f'{scores[i,ci[n]]:.6f}' for n in names),correct=int(names[0]==t)) for i,(r,t,names) in enumerate(zip(dev,yd,top))])
        def sliced(mask):
            return dict(n=int(mask.sum()),top1=float(np.mean(top[mask,0]==yd[mask])),top5=float(np.mean((top[mask]==yd[mask,None]).any(axis=1))))
        length = np.array([sum('\u3400'<=c<='\u9fff' for c in txt) for txt in xd])
        summary['by_model'][name] = dict(best_macro=metric,best_top1=best_acc[name][1],by_length={'<10':sliced(length<10),'10–29':sliced((length>=10)&(length<30)),'>=30':sliced(length>=30)})
    csv_out(f'优化参数_{mode}.csv',trials)
    json_out(f'优化结果_{mode}.json',summary)
    print(summary['by_model'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('mode',choices=('tfidf','bge')); p.add_argument('--model-dir',type=Path,default=HERE/'.bge'); a=p.parse_args(); run(a.mode,a.model_dir)
