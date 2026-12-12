"""Evaluate the frozen CIFAKE baseline on the held-out test split."""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path, PurePosixPath
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import torch
from torch.utils.data import DataLoader
from sklearn.metrics import (accuracy_score, precision_recall_fscore_support, confusion_matrix, roc_auc_score, roc_curve, classification_report)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from tqdm import tqdm
from ml.baseline import ARCH, LABELS, LightweightCNN, ManifestDataset, read_splits


def test_rows(directory):
    directory = Path(directory)
    _, fingerprint = read_splits(directory)
    paths, hashes = set(), set()
    for split in ('train', 'validation', 'test'):
        rows = []
        with (directory / f'{split}.csv').open(encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                p = PurePosixPath(r['path']); label = int(r['label']); h = r['pixel_sha256']
                source = 'test' if split == 'test' else 'train'
                if (label not in LABELS or r['class_name'] != LABELS[label] or r['split'] != split or r['source_split'] != source or p.is_absolute() or '..' in p.parts or '\\' in r['path'] or ':' in r['path'] or len(p.parts) < 3 or p.parts[:2] != (source, 'REAL' if label == 0 else 'FAKE')):
                    raise ValueError('Invalid manifest row')
                if len(h) != 64 or any(c not in '0123456789abcdef' for c in h) or h in hashes or str(p).casefold() in paths:
                    raise ValueError('Invalid or duplicate manifest entry')
                hashes.add(h); paths.add(str(p).casefold()); rows.append((str(p), label))
    if {y for _, y in rows} != {0, 1}:
        raise ValueError('Missing test class')
    return rows, fingerprint


def metrics(y, scores):
    y = np.asarray(y); scores = np.asarray(scores)
    pred = (scores > .5).astype(int)
    p,r,f,_ = precision_recall_fscore_support(y,pred,average='binary',zero_division=0)
    return {'accuracy':float(accuracy_score(y,pred)), 'precision_ai':float(p), 'recall_ai':float(r), 'f1_ai':float(f), 'roc_auc':float(roc_auc_score(y,scores)), 'confusion_matrix':confusion_matrix(y,pred,labels=[0,1]).tolist(), 'classification_report':classification_report(y,pred,labels=[0,1],target_names=list(LABELS.values()),output_dict=True,zero_division=0)}


def evaluate(a):
    rows, fingerprint = test_rows(a.manifests)
    checkpoint = torch.load(a.model,map_location='cpu',weights_only=True)
    if checkpoint.get('architecture') != ARCH or checkpoint.get('smoke') is not False or checkpoint.get('manifest_sha256') != fingerprint or checkpoint.get('labels') != LABELS or checkpoint.get('input') != {'size':32,'color':'RGB','layout':'CHW','range':[0,1]}:
        raise ValueError('Incompatible checkpoint or manifest; smoke models forbidden')
    device = torch.device(a.device)
    model = LightweightCNN(); model.load_state_dict(checkpoint['model_state']); model.to(device).eval()
    loader = DataLoader(ManifestDataset(a.data,rows),batch_size=a.batch_size,num_workers=0,shuffle=False)
    scores=[]; labels=[]
    with torch.inference_mode():
        for x,y in tqdm(loader,desc='Held-out test',unit='batch'):
            s=model(x.to(device)).softmax(1)[:,1].cpu().numpy()
            if not np.isfinite(s).all(): raise ValueError('Non-finite prediction')
            scores.extend(s.tolist()); labels.extend(y.tolist())
    result=metrics(labels,scores); result.update(samples=len(rows),best_epoch=checkpoint['best_epoch'],model_sha256=hashlib.sha256(a.model.read_bytes()).hexdigest(),test_manifest_sha256=hashlib.sha256((a.manifests/'test.csv').read_bytes()).hexdigest(),threshold=.5,positive_class='AI_GENERATED')
    out=a.output.resolve()
    if out.is_relative_to(a.data.resolve()) or out.is_relative_to(a.manifests.resolve()): raise ValueError('Unsafe output directory')
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()): raise ValueError('Output directory not empty; choose a new one')
    with (out/'predictions.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['path','actual','predicted','ai_score','confidence','error'])
        for (path,y),s in zip(rows,scores):
            p=int(s>.5); w.writerow([path,y,p,s,max(s,1-s),'FP' if p>y else 'FN' if p<y else ''])
    cm=np.array(result['confusion_matrix']); fig,ax=plt.subplots(); ax.imshow(cm,cmap='Blues'); ax.set(xticks=[0,1],yticks=[0,1],xticklabels=list(LABELS.values()),yticklabels=list(LABELS.values()),xlabel='Predicted',ylabel='Actual',title='Confusion matrix')
    for i in range(2):
        for j in range(2): ax.text(j,i,str(cm[i,j]),ha='center',va='center',color='white' if cm[i,j]>cm.max()/2 else 'black')
    fig.tight_layout(); fig.savefig(out/'confusion_matrix.png'); plt.close(fig)
    fpr,tpr,_=roc_curve(labels,scores); fig,ax=plt.subplots(); ax.plot(fpr,tpr,label=f'AUC={result["roc_auc"]:.4f}'); ax.plot([0,1],[0,1],'--'); ax.set(xlabel='False positive rate',ylabel='True positive rate',title='ROC curve'); ax.legend(); fig.savefig(out/'roc_curve.png'); plt.close(fig)
    fig,ax=plt.subplots(); s=np.asarray(scores); y=np.asarray(labels); ax.hist([s[y==0],s[y==1]],bins=20,label=list(LABELS.values()),alpha=.7); ax.set(xlabel='AI softmax score',ylabel='Count'); ax.legend(); fig.savefig(out/'confidence_distribution.png'); plt.close(fig)
    (out/'evaluation_report.json').write_text(json.dumps(result,indent=2),encoding='utf-8'); print(json.dumps(result,indent=2)); print('Evaluation: PASS')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name,default in [('data','datasets/raw/cifake'),('manifests','datasets/processed/cifake'),('model','models/cifake_cnn_v1/best.pt'),('output','models/cifake_cnn_v1/evaluation')]: p.add_argument('--'+name,type=Path,default=ROOT/default)
    p.add_argument('--device',choices=['cuda','cpu'],default='cuda'); p.add_argument('--batch-size',type=int,default=64)
    evaluate(p.parse_args())
