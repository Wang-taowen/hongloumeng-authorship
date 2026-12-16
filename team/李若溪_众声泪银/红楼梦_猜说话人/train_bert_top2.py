#!/usr/bin/env python3
"""Cache frozen BERT bottom ten layers; train top two on original training fold."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
import torch
from torch import nn
from transformers import AutoModel, AutoTokenizer, get_linear_schedule_with_warmup
from finetune_fuse import metrics
from run_baselines import HERE,OUT,SEED,read_csv
from train_roberta import batches


def main(device,epochs):
    tr,dev=[read_csv(OUT/n) for n in ('训练.csv','验证.csv')]
    assert (len(tr),len(dev))==(2195,425)
    assert not {r['chapter'] for r in tr}&{r['chapter'] for r in dev}
    out=OUT/'BERT12顶部两层';out.mkdir(exist_ok=False)
    base=HERE/'.bert12'
    torch.manual_seed(SEED);torch.set_num_threads(4)
    model=AutoModel.from_pretrained(base,local_files_only=True,attn_implementation='eager').eval().to(device)
    assert len(model.encoder.layer)==12
    tok=AutoTokenizer.from_pretrained(base,local_files_only=True)
    rows=tr+dev; labels=sorted({r['speaker_rule'] for r in tr}); ids={s:i for i,s in enumerate(labels)}
    yall=torch.tensor([ids[r['speaker_rule']] for r in rows]); y=yall[len(tr):].numpy()
    tokens=tok([r['text'] for r in rows],truncation=True,max_length=128)['input_ids']
    lengths=[len(t) for t in tokens]; order=sorted(range(len(rows)),key=lengths.__getitem__)
    cache=[None]*len(rows)
    with torch.no_grad():
        for start in range(0,len(order),24):
            ix=order[start:start+24]; n=max(lengths[i] for i in ix); a=torch.tensor([tokens[i]+[tok.pad_token_id]*(n-lengths[i]) for i in ix],device=device)
            mask=torch.arange(n,device=device)[None,:]<torch.tensor([lengths[i] for i in ix],device=device)[:,None]
            h=model.embeddings(a); add=(~mask[:,None,None,:]).to(h.dtype)*-10000.
            for layer in model.encoder.layer[:10]: h=layer(h,attention_mask=add)[0]
            h=h.to('cpu',dtype=torch.float16)
            for j,i in enumerate(ix):cache[i]=h[j,:lengths[i]].clone()
            if start%480==0:print('cached',min(start+len(ix),len(rows)),flush=True)
        # Verify cached-layer path against the public forward, before quantization.
        ix=order[-2:]; n=max(lengths[i] for i in ix); a=torch.tensor([tokens[i]+[tok.pad_token_id]*(n-lengths[i]) for i in ix],device=device)
        mask=torch.arange(n,device=device)[None,:]<torch.tensor([lengths[i] for i in ix],device=device)[:,None]
        full=model(a,attention_mask=mask.long()).last_hidden_state
        h=model.embeddings(a); add=(~mask[:,None,None,:]).to(h.dtype)*-10000.
        for layer in model.encoder.layer: h=layer(h,attention_mask=add)[0]
        assert torch.allclose(full,h,atol=2e-4,rtol=1e-4)
    top=nn.ModuleList(list(model.encoder.layer)[-2:]); del model
    head=nn.Sequential(nn.Dropout(.1),nn.Linear(768,22)).to(device)
    nn.init.normal_(head[1].weight,std=.02);nn.init.zeros_(head[1].bias)
    params=list(top.parameters())+list(head.parameters())
    opt=torch.optim.AdamW([{'params':top.parameters(),'lr':3e-5},{'params':head.parameters(),'lr':3e-4}],weight_decay=.01)
    batch=32; steps=epochs*math.ceil(len(tr)/batch); schedule=get_linear_schedule_with_warmup(opt,steps//10,steps)
    counts=np.bincount(yall[:len(tr)].numpy()); w=counts.astype('float32')**-.25;w/=np.average(w,weights=counts);weights=torch.tensor(w,device=device)
    rng=np.random.default_rng(SEED)
    def forward(ix):
        x=nn.utils.rnn.pad_sequence([cache[i] for i in ix],batch_first=True).to(device=device,dtype=torch.float32)
        mask=torch.arange(x.shape[1],device=device)[None,:]<torch.tensor([lengths[i] for i in ix],device=device)[:,None]
        add=(~mask[:,None,None,:]).to(x.dtype)*-10000.
        for layer in top: x=layer(x,attention_mask=add)[0]
        return head((x*mask.unsqueeze(-1)).sum(1)/mask.sum(1,keepdim=True))
    log=[]; best=None
    for epoch in range(1,epochs+1):
        top.train();head.train(); losses=[]
        for step,ix in enumerate(batches(lengths[:len(tr)],batch,rng),1):
            opt.zero_grad(set_to_none=True); loss=nn.functional.cross_entropy(forward(ix),yall[ix].to(device),weight=weights)
            loss.backward();nn.utils.clip_grad_norm_(params,1.);opt.step();schedule.step();losses.append(loss.detach())
            if step%35==0:print('epoch',epoch,'batch',step,flush=True)
        top.eval();head.eval(); pp=[]
        with torch.no_grad():
            for start in range(len(tr),len(rows),batch): pp.append(forward(range(start,min(start+batch,len(rows)))).softmax(-1).cpu().numpy())
        p=np.concatenate(pp); pred=p.argmax(1)
        r=dict(epoch=epoch,loss=float(torch.stack(losses).mean().cpu()),**metrics(p,y),baoyu_guesses=int((pred==ids['賈寶玉']).sum()),recalled={s:int(((y==ids[s])&(pred==y)).sum()) for s in ('薛寶釵','林黛玉','賈探春')})
        log.append(r); print(r,flush=True)
        score=lambda r:(r['top1'],r['macro_f1'],r['top5'])
        if best is None or score(r)>score(best):
            best=r; np.savez_compressed(out/'验证概率.npz',prob=p,labels=labels,ids=[r['id'] for r in dev]);torch.save(dict(top=top.state_dict(),head=head.state_dict(),labels=labels),out/'最佳训练层.pt')
        summary=dict(model='google-bert/bert-base-chinese',frozen_layers=10,trainable_layers=2,cache_dtype='float16',pooling='masked_mean',alpha=.25,base_lr=3e-5,head_lr=3e-4,train=len(tr),dev=len(dev),test='not accessed',planned_epochs=epochs,best_top1=best,epochs=log)
        (out/'结果.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--device',default='mps');p.add_argument('--epochs',type=int,default=4);a=p.parse_args();main(a.device,a.epochs)
