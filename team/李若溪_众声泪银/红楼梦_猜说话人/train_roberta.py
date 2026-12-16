#!/usr/bin/env python3
"""Compare full Chinese RoBERTa on original and augmented training folds."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup
from finetune_fuse import metrics
from run_baselines import HERE,OUT,SEED,read_csv

REV='5c58d0b8ec1d9014354d691c538661bf00bfdb44'


def batches(lengths, size, rng):
    ids=rng.permutation(len(lengths))
    result=[]
    for start in range(0,len(ids),size*12):
        bucket=ids[start:start+size*12]
        bucket=sorted(bucket,key=lambda j:lengths[j])
        result.extend([bucket[i:i+size] for i in range(0,len(bucket),size)])
    return [result[i] for i in rng.permutation(len(result))]


def run(variant,folder,device,epochs):
    info=json.loads((OUT/'章回划分.json').read_text(encoding='utf-8'))
    orig=read_csv(OUT/'训练.csv')
    tr=orig if variant=='原训练' else read_csv(OUT/'训练_定向补标版.csv')
    dev=read_csv(OUT/'验证.csv')
    assert len(tr)==(2195 if variant=='原训练' else 2289)
    assert tr[:len(orig)]==orig
    assert {int(r['chapter']) for r in tr}<=set(info['chapters']['train']) and {int(r['chapter']) for r in dev}<=set(info['chapters']['dev'])
    labels=sorted(info['classes']); ids={n:i for i,n in enumerate(labels)}
    y=np.array([ids[r['speaker_rule']] for r in dev]); t=np.array([ids[r['speaker_rule']] for r in tr]); train_y=torch.from_numpy(t).long()
    torch.manual_seed(SEED); torch.set_num_threads(5)
    tok=AutoTokenizer.from_pretrained(folder,local_files_only=True)
    m=AutoModelForSequenceClassification.from_pretrained(folder,num_labels=22,local_files_only=True).to(device)
    assert m.config.num_hidden_layers==12
    m.config.id2label=dict(enumerate(labels)); m.config.label2id=ids
    encode=lambda rows: tok([r['text'] for r in rows],truncation=True,max_length=128).encodings
    train_enc=encode(tr); dev_enc=encode(dev)
    def collate(enc, ix):
        batch=[{'input_ids':enc[i].ids,'attention_mask':enc[i].attention_mask,'token_type_ids':enc[i].type_ids} for i in ix]
        return tok.pad(batch,padding=True,return_tensors='pt').to(device)
    cnt=np.bincount(t); w=cnt.astype(np.float32)**-.5; w/=np.average(w,weights=cnt); weights=torch.tensor(w,device=device)
    opt=torch.optim.AdamW(m.parameters(),lr=3e-5,weight_decay=.01)
    batch_size=32; rng=np.random.default_rng(SEED)
    steps=epochs*((len(tr)+batch_size-1)//batch_size)
    schedule=get_linear_schedule_with_warmup(opt,steps//10,steps)
    fallback=Path(folder).name=='.bert12'
    folderout=OUT/f'{"BERT12" if fallback else "RoBERTa"}_{variant}'; folderout.mkdir(exist_ok=False)
    weights_path=Path(folder)/('model.safetensors' if fallback else 'pytorch_model.bin')
    config=dict(revision='8f23c25b06e129b6c986331a13d8d025a92cf0ea' if fallback else REV,model='google-bert/bert-base-chinese' if fallback else 'hfl/chinese-roberta-wwm-ext',weight_sha256=hashlib.sha256(weights_path.read_bytes()).hexdigest(),train=len(tr),dev=len(dev),seed=SEED,epochs=epochs,batch_size=batch_size,device=device,alpha=.5,lr=3e-5,max_tokens=128,test='not accessed')
    results=[]; best=None; best_top1=None
    for epoch in range(1,epochs+1):
        m.train(); losses=[]
        for ix in batches([len(a.ids) for a in train_enc],batch_size,rng):
            opt.zero_grad(set_to_none=True)
            loss=torch.nn.functional.cross_entropy(m(**collate(train_enc,ix)).logits,train_y[ix].to(device),weight=weights)
            loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(),1.0); opt.step(); schedule.step(); losses.append(loss.detach())
        m.eval(); parts=[]
        with torch.no_grad():
            for i in range(0,len(dev),batch_size):
                parts.append(m(**collate(dev_enc,range(i,min(i+batch_size,len(dev))))).logits.softmax(dim=-1).cpu().numpy())
        probs=np.concatenate(parts); result=dict(epoch=epoch,train_loss=float(torch.stack(losses).mean().cpu()),**metrics(probs,y))
        top=np.argsort(-probs,axis=1,kind='stable')[:,0]
        result['targets']={s:{'n':int((y==ids[s]).sum()),'correct':int(((y==ids[s])&(top==y)).sum())} for s in ('薛寶釵','林黛玉','賈探春')}; result['predicted_baoyu']=int((top==ids['賈寶玉']).sum())
        results.append(result); print(variant,result,flush=True)
        score=lambda r:(r['macro_f1'],r['top1'],r['top5']); acu=lambda r:(r['top1'],r['macro_f1'],r['top5'])
        if best is None or score(result)>score(best):
            best=result
            if variant=='原训练':
                checkpoint=folderout/'best_macro'; m.save_pretrained(checkpoint,safe_serialization=True); tok.save_pretrained(checkpoint)
            np.savez_compressed(folderout/'验证概率_macro.npz',prob=probs,labels=labels,ids=[r['id'] for r in dev])
        if best_top1 is None or acu(result)>acu(best_top1): best_top1=result
        (folderout/'结果.json').write_text(json.dumps(dict(config=config,by_epoch=results,best_macro=best,best_top1=best_top1),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('variant',choices=['原训练','定向补标']); p.add_argument('--device',default='mps'); p.add_argument('--epochs',type=int,default=3); p.add_argument('--bert',action='store_true'); a=p.parse_args(); run(a.variant,str(HERE/('.bert12' if a.bert else '.roberta')),a.device,a.epochs)
