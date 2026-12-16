#!/usr/bin/env python3
"""All-layer Q/V LoRA for Chinese BERT; frozen chapter split, dev only."""
import argparse
import json
import math
from collections import Counter

import numpy as np
import torch
from torch import nn
from transformers import AutoModel, AutoTokenizer, get_linear_schedule_with_warmup
from finetune_fuse import metrics
from run_baselines import HERE,OUT,SEED,read_csv
from train_roberta import batches

REV='8f23c25b06e129b6c986331a13d8d025a92cf0ea'

class LoRA(nn.Module):
    def __init__(self, base, rank=8):
        super().__init__(); self.base=base; self.scale=16/rank
        self.down=nn.Linear(base.in_features,rank,bias=False)
        self.up=nn.Linear(rank,base.out_features,bias=False)
        nn.init.kaiming_uniform_(self.down.weight,a=math.sqrt(5)); nn.init.zeros_(self.up.weight)
    def forward(self,x): return self.base(x)+self.scale*self.up(self.down(x))


def main(device,epochs):
    tr,dev=[read_csv(OUT/n) for n in ('训练.csv','验证.csv')]
    assert (len(tr),len(dev))==(2195,425) and not {r['chapter'] for r in tr}&{r['chapter'] for r in dev}
    labels=sorted({r['speaker_rule'] for r in tr}); ids={s:i for i,s in enumerate(labels)}
    assert len(labels)==22
    yt=torch.tensor([ids[r['speaker_rule']] for r in tr]); y=np.array([ids[r['speaker_rule']] for r in dev])
    torch.manual_seed(SEED); torch.set_num_threads(4); rng=np.random.default_rng(SEED)
    base=HERE/'.bert12'; tok=AutoTokenizer.from_pretrained(base,local_files_only=True)
    model=AutoModel.from_pretrained(base,local_files_only=True,attn_implementation='sdpa'); assert len(model.encoder.layer)==12
    model.requires_grad_(False)
    for layer in model.encoder.layer:
        attn=layer.attention.self
        attn.query=LoRA(attn.query); attn.value=LoRA(attn.value)
    model.to(device).eval()  # deterministic backbone dropout; gradients still reach adapters
    head=nn.Sequential(nn.Dropout(.1),nn.Linear(768,22)).to(device)
    nn.init.normal_(head[1].weight,std=.02); nn.init.zeros_(head[1].bias)
    adapters={n:p for n,p in model.named_parameters() if p.requires_grad}
    assert len(adapters)==48 and sum(p.numel() for p in adapters.values())==294912
    params=list(adapters.values())+list(head.parameters()); total=sum(p.numel() for p in params)
    opt=torch.optim.AdamW([{'params':list(adapters.values()),'lr':2e-4},{'params':head.parameters(),'lr':5e-4}],weight_decay=.01)
    batch=16; steps=epochs*math.ceil(len(tr)/batch); scheduler=get_linear_schedule_with_warmup(opt,steps//10,steps)
    cnt=np.bincount(yt.numpy()); weights=cnt.astype('float32')**-.25; weights/=np.average(weights,weights=cnt); weights=torch.tensor(weights,device=device)
    tokens=[tok([r['text'] for r in rows],truncation=True,max_length=128)['input_ids'] for rows in (tr,dev)]
    lens=[len(s) for s in tokens[0]]
    out=OUT/'BERT12_LoRA';out.mkdir(exist_ok=False)
    def forward(seq,ix):
        n=max(len(seq[i]) for i in ix); pad=tok.pad_token_id
        a=torch.tensor([seq[i]+[pad]*(n-len(seq[i])) for i in ix],device=device)
        mask=torch.arange(n,device=device)[None,:]<torch.tensor([len(seq[i]) for i in ix],device=device)[:,None]
        h=model(a,attention_mask=mask.long()).last_hidden_state
        return head((h*mask.unsqueeze(-1)).sum(1)/mask.sum(1,keepdim=True))
    log=[]; best=None
    config=dict(model='google-bert/bert-base-chinese',revision=REV,adapted_layers=12,targets=['query','value'],rank=8,lora_alpha=16,trainable_parameters=total,train=len(tr),dev=len(dev),seed=SEED,train_epochs=epochs,weight_exponent=.25,batch_size=batch,device=device,adapter_lr=2e-4,head_lr=5e-4,max_tokens=128,pooling='masked mean',test='not accessed')
    for epoch in range(1,epochs+1):
        head.train(); losses=[]
        for step,ix in enumerate(batches(lens,batch,rng),1):
            opt.zero_grad(set_to_none=True); logits=forward(tokens[0],ix); loss=nn.functional.cross_entropy(logits,yt[ix].to(device),weight=weights);loss.backward()
            if epoch==step==1: assert all(p.grad is not None for p in adapters.values())
            nn.utils.clip_grad_norm_(params,1.); opt.step(); scheduler.step(); losses.append(loss.detach())
            if step%35==0:print('epoch',epoch,'batch',step,'loss',float(loss.detach().cpu()),flush=True)
        head.eval(); pp=[]
        with torch.no_grad():
            for i in range(0,len(dev),batch):pp.append(forward(tokens[1],range(i,min(i+batch,len(dev)))).softmax(-1).cpu().numpy())
        p=np.concatenate(pp); pred=p.argmax(1)
        r=dict(epoch=epoch,loss=float(torch.stack(losses).mean().cpu()),**metrics(p,y),predicted_baoyu=int((pred==ids['賈寶玉']).sum()),recalled={s:int(((y==ids[s])&(pred==y)).sum()) for s in ('薛寶釵','林黛玉','賈探春')})
        log.append(r); print(r,flush=True)
        score=lambda row:(row['top1'],row['macro_f1'],row['top5'])
        if best is None or score(r)>score(best):
            best=r; np.savez_compressed(out/'验证概率.npz',prob=p,labels=labels,ids=[r['id'] for r in dev]); torch.save({'adapters':{k:v.detach().cpu() for k,v in adapters.items()},'head':{k:v.detach().cpu() for k,v in head.state_dict().items()},'labels':labels,'config':config},out/'最佳LoRA参数.pt')
        summary=dict(config=config,best_top1=best,best_macro=max(log,key=lambda row:(row['macro_f1'],row['top1'],row['top5'])),by_epoch=log)
        (out/'结果.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--device',default='mps');p.add_argument('--epochs',type=int,default=4);a=p.parse_args();main(a.device,a.epochs)
