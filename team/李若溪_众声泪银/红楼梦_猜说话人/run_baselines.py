#!/usr/bin/env python3
"""Freeze a chapter-grouped split, compare light baselines on development only."""
import csv
import json
import random
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE/'数据准备/对白规则标注表_v3.csv'
OUT = HERE/'模型实验_v1'
SEED = 20261116
FOLDS = ('train','dev','test')


def read_csv(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def csv_out(name, rows):
    with (OUT/name).open('x',encoding='utf-8-sig',newline='') as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def json_out(name, data):
    with (OUT/name).open('x',encoding='utf-8') as f:
        json.dump(data,f,indent=2,ensure_ascii=False)
        f.write('\n')


def normalized_key(text):
    return ''.join(c for c in unicodedata.normalize('NFKC',text) if unicodedata.category(c)[0] in 'LN')


def prepare():
    source = read_csv(SOURCE)
    persons = defaultdict(list)
    for row in source:
        if row['speaker_rule'] and row['quote_type_rule']=='likely_dialogue':
            persons[row['speaker_rule']].append(row)
    selected = sorted(name for name, rows in persons.items() if len(rows)>=30 and len({r['chapter'] for r in rows})>=8)
    candidates = [r for n in selected for r in persons[n]]
    # Exclude every copy of an exact normalized repeat across chapters.
    # Within a chapter keep all source occurrences. Retain punctuation for training.
    keys = defaultdict(set)
    for r in candidates:
        keys[normalized_key(r['inner_text'])].add(r['chapter'])
    rows = [r for r in candidates if (k:=normalized_key(r['inner_text'])) and len(keys[k])==1]
    chcounts = defaultdict(Counter)
    for r in rows:
        chcounts[int(r['chapter'])][r['speaker_rule']] += 1
    rng = random.Random(SEED)
    target = {'train':.7,'dev':.15,'test':.15}
    totals = Counter(r['speaker_rule'] for r in rows)
    min_count = dict(train=15, dev=4, test=5)

    def objective(counts):
        deficit = sum(max(0,min_count[f]-counts[f][n]) for n in selected for f in FOLDS)
        imbalance = sum((counts[f][n]/totals[n]-target[f])**2 for n in selected for f in FOLDS)
        return deficit,imbalance

    best = None
    for _ in range(4500):
        groups = {n:[] for n in FOLDS}
        for start in range(1,81,10):
            ids = list(range(start,start+10))
            rng.shuffle(ids)
            # Exactly 56/12/12 chapters, with both holdouts spanning the book.
            if (start//10)%2==0:
                sizes = (7,1,2)
            else:
                sizes = (7,2,1)
            i=0
            for key,m in zip(FOLDS,sizes):
                groups[key].extend(ids[i:i+m]); i+=m
        counts = {f:sum((chcounts[ch] for ch in groups[f]),Counter()) for f in FOLDS}
        key=objective(counts)
        if best is None or key<best[0]:
            best=key,groups,counts
    key,groups,counts = best
    # Refine with exchanges within each decile, keeping chapter counts fixed.
    for _ in range(30):
        move = None
        winner = key
        for i,f in enumerate(FOLDS):
            for g in FOLDS[i+1:]:
                for x in groups[f]:
                    for y in groups[g]:
                        if (x-1)//10 != (y-1)//10:
                            continue
                        trial = dict(counts)
                        delta = {n:chcounts[y][n]-chcounts[x][n] for n in selected}
                        trial[f] = {n:counts[f][n]+delta[n] for n in selected}
                        trial[g] = {n:counts[g][n]-delta[n] for n in selected}
                        trial_key = objective(trial)
                        if trial_key < winner:
                            winner,move = trial_key,(f,g,x,y,trial)
        if not move:
            break
        f,g,x,y,counts = move
        groups[f].remove(x); groups[f].append(y)
        groups[g].remove(y); groups[g].append(x)
        key = winner
    if key[0]:
        raise RuntimeError(f'Could not meet per-class minimums; total deficit {key[0]}')
    for f in FOLDS:
        groups[f].sort()
    assigns={ch:f for f in FOLDS for ch in groups[f]}
    assert len(assigns)==80
    exact={f:set() for f in FOLDS}
    folds={f:[] for f in FOLDS}
    for r in rows:
        f=assigns[int(r['chapter'])]
        exact[f].add(normalized_key(r['inner_text']))
        folds[f].append(dict(id=r['id'],chapter=r['chapter'],text=r['inner_text'].strip(),speaker_rule=r['speaker_rule'],rule_layer='v3' if r['context_rule'] else 'v2' if r['supplement_rule'] else 'v1'))
    assert not (exact['train']&exact['dev'] or exact['train']&exact['test'] or exact['dev']&exact['test'])
    OUT.mkdir(exist_ok=True)
    outputs=['训练.csv','验证.csv','测试候选_待复核.csv','章回划分.json','各人物划分.csv']
    if any((OUT/f).exists() for f in outputs):
        raise FileExistsError('Split already frozen; use the existing split for future models.')
    for key,file in [('train','训练.csv'),('dev','验证.csv')]:
        csv_out(file,folds[key])
    eligible={r['id'] for r in folds['test']}
    # Show original context for adjudication. Rule labels are left off this sheet.
    test_sheet=[dict(id=r['id'],chapter=r['chapter'],paragraph=r['paragraph'],start=r['start'],end=r['end'],text=r['inner_text'],left_context=r['left_context'],right_context=r['right_context'],quote_type_reviewed='',speaker_reviewed='',notes='') for r in source if r['id'] in eligible]
    csv_out('测试候选_待复核.csv',test_sheet)
    csv_out('各人物划分.csv',[dict(speaker=n,eligible=len(persons[n]),kept=totals[n],**{f:counts[f][n] for f in FOLDS}) for n in selected])
    info=dict(seed=SEED,classes=selected,criterion='>=30 v3 candidates from >=8 chapters',chapters=groups,
              counts={f:len(folds[f]) for f in FOLDS},candidates=len(candidates),excluded=len(candidates)-len(rows),
              normalizing_duplicates='NFKC; keep letters/numbers only; exclude normalized text keys occurring in multiple chapters',
              minimum=dict(train=15,dev=4,test=5),
              test_status='reserved; review source and labels before any official scoring')
    json_out('章回划分.json',info)
    print('Frozen split:',info['counts'],'classes:',len(selected),'excluded:',info['excluded'])


def train():
    import numpy as np
    import sklearn
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.svm import LinearSVC
    from sklearn.metrics import accuracy_score, f1_score, classification_report

    info=json.loads((OUT/'章回划分.json').read_text(encoding='utf-8'))
    tr=read_csv(OUT/'训练.csv')
    dev=read_csv(OUT/'验证.csv')
    ytr=[r['speaker_rule'] for r in tr]
    yd=[r['speaker_rule'] for r in dev]
    vectorizer=TfidfVectorizer(analyzer='char',ngram_range=(1,3),min_df=2,sublinear_tf=True)
    xtr=vectorizer.fit_transform([r['text'] for r in tr]); xd=vectorizer.transform([r['text'] for r in dev])
    trials=[]
    predictions={}
    reports={}
    for family,cls in [('logreg',LogisticRegression),('linear_svm',LinearSVC)]:
        best=None
        for c in (.25,1.,4.):
            for weights in (None,'balanced'):
                model=cls(C=c,class_weight=weights,max_iter=4000,random_state=SEED)
                model.fit(xtr,ytr)
                scores=model.predict_proba(xd) if family=='logreg' else model.decision_function(xd)
                top=model.classes_[np.argsort(-scores,axis=1,kind='stable')[:,:5]]
                pred=top[:,0]
                result=dict(model=family,C=c,class_weight=weights or 'none',macro_f1=float(f1_score(yd,pred,average='macro',zero_division=0)),
                            top1=float(accuracy_score(yd,pred)),top5=float(np.mean([truth in row for truth,row in zip(yd,top)])))
                trials.append(result)
                rank=(result['macro_f1'],result['top1'],result['top5'])
                if best is None or rank>best[0]:
                    best=(rank,result,top,scores,model.classes_)
        _,result,top,scores,classes=best
        ci={n:i for i,n in enumerate(classes)}
        predictions[family]=[dict(id=r['id'],chapter=r['chapter'],speaker_rule=truth, top5=' | '.join(names),
                                   top5_scores=' | '.join(f'{scores[i,ci[n]]:.6f}' for n in names),correct=int(names[0]==truth))
                             for i,(r,truth,names) in enumerate(zip(dev,yd,top))]
        reports[family]=dict(metrics=result,per_class=classification_report(yd,top[:,0],labels=info['classes'],output_dict=True,zero_division=0))
    majority=Counter(ytr).most_common()
    name=majority[0][0]
    constant=[name]*len(yd)
    prior_top5=[k for k,_ in majority[:5]]
    majority_metrics=dict(model='training_frequency',macro_f1=float(f1_score(yd,constant,average='macro',zero_division=0)),top1=float(accuracy_score(yd,constant)),top5=float(np.mean([y in prior_top5 for y in yd])))
    overlap=Counter((a['correct'],b['correct']) for a,b in zip(predictions['logreg'],predictions['linear_svm']))
    output=dict(data='dev; v3 rule labels, not the reviewed test set',sklearn=sklearn.__version__,features='character TF-IDF 1–3 grams; fit on training only',
                majority=majority_metrics,reports=reports,top1_overlap=dict(both_right=overlap[1,1],logreg_only=overlap[1,0],svm_only=overlap[0,1],both_wrong=overlap[0,0]))
    csv_out('验证集参数对照.csv',trials)
    for model,preds in predictions.items():
        csv_out(f'验证集预测_{model}.csv',preds)
    json_out('轻量基线验证结果.json',output)
    print('Development results:',[majority_metrics]+[v['metrics'] for v in reports.values()]); print('Mistake overlap:',output['top1_overlap'])


if __name__=='__main__':
    import sys
    if sys.argv[1:]==['split']:
        prepare()
    elif sys.argv[1:]==['train']:
        train()
    else:
        raise SystemExit('usage: python run_baselines.py split|train')
