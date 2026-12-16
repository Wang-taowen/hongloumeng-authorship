#!/usr/bin/env python3
"""Frozen 12-layer BERT encoder, fixed LR, original vs targeted training data."""
import argparse
from collections import Counter
import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer
from sklearn.linear_model import LogisticRegression
from finetune_fuse import metrics
from run_baselines import OUT,HERE,SEED,read_csv,json_out,csv_out


def main(device):
    orig=read_csv(OUT/'训练.csv'); tr=read_csv(OUT/'训练_定向补标版.csv'); dev=read_csv(OUT/'验证.csv')
    assert tr[:len(orig)]==orig and not {r['chapter'] for r in tr}&{r['chapter'] for r in dev}
    tok=AutoTokenizer.from_pretrained(HERE/'.bert12',local_files_only=True)
    model=AutoModel.from_pretrained(HERE/'.bert12',local_files_only=True).eval().to(device)
    assert model.config.num_hidden_layers==12
    torch.set_num_threads(5)
    rows=tr+dev; labels=sorted({r['speaker_rule'] for r in tr}); to_id={n:i for i,n in enumerate(labels)}
    z=np.array([to_id[r['speaker_rule']] for r in rows]); y=z[len(tr):]
    cache=OUT/'BERT12_冻结向量.npz'; ids=[r['id'] for r in rows]
    if cache.exists():
        with np.load(cache,allow_pickle=False) as f:
            assert list(f['ids'])==ids
            xs={k:f[k] for k in ('cls','mean')}
    else:
        xs={k:np.empty((len(rows),768),dtype=np.float32) for k in ('cls','mean')}
        ordered=sorted(range(len(rows)),key=lambda j:len(rows[j]['text']))
        with torch.inference_mode():
            for start in range(0,len(rows),24):
                ix=ordered[start:start+24]
                inputs=tok([rows[i]['text'] for i in ix],padding=True,truncation=True,max_length=128,return_tensors='pt').to(device)
                h=model(**inputs).last_hidden_state
                mask=inputs['attention_mask'].unsqueeze(-1)
                for name,v in [('cls',h[:,0]),('mean',(h*mask).sum(1)/mask.sum(1).clamp(min=1))]:
                    xs[name][ix]=torch.nn.functional.normalize(v,dim=1).cpu().numpy()
                if start%480==0: print('encoded',min(start+len(ix),len(rows)),flush=True)
        np.savez_compressed(cache,ids=ids,**xs)
    stats=[]
    for key,x in xs.items():
        for name,n in [('原训练',len(orig)),('定向补标',len(tr))]:
            ytr=z[:n]; cnt=np.bincount(ytr); w=cnt.astype(float)**-.5; w/=np.average(w,weights=cnt)
            m=LogisticRegression(C=16,class_weight=dict(enumerate(w)),max_iter=4000,random_state=SEED)
            p=m.fit(x[:n],ytr).predict_proba(x[len(tr):]); top=p.argmax(1)
            stats.append(dict(pooling=key,variant=name,train=n,**metrics(p,y),predicted_baoyu=int((top==to_id['賈寶玉']).sum()),**{s:int(((y==to_id[s])&(top==y)).sum()) for s in ('薛寶釵','林黛玉','賈探春')}))
    csv_out('BERT12冻结编码_验证对照.csv',stats)
    json_out('BERT12冻结编码_结果.json',dict(model='google-bert/bert-base-chinese',revision='8f23c25b06e129b6c986331a13d8d025a92cf0ea',mode='frozen encoder, no fine-tuning',clip_tokens=128,C=16,alpha=.5,device=device,dev=len(dev),test='not accessed',results=stats))
    print(stats,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--device',default='mps');main(p.parse_args().device)
