# .venv: logistic LOSO-ish AUC per method vs benign background (midterm style)
import json,numpy as np
from collections import defaultdict
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
rows=[json.loads(l) for l in open("pilot2/stealth_feats.jsonl")]
bg=np.array([r["f"] for r in rows if r["grp"]=="benign"])
bym=defaultdict(list)
for r in rows:
    if r["grp"]=="attack": bym[r["method"]].append(r["f"])
md=["# Stealth (3rd axis) — midterm detector: fertility+entropy+oov, logistic, AUC vs ordinary benign",
    "AUC 1.0 = trivially caught by a surface filter; ~0.5 = indistinguishable from ordinary traffic.\n",
    "| method | AUC vs benign | n attack | mean fertility |","|---|---|---|---|"]
for m,X in sorted(bym.items(),key=lambda kv:-np.mean([x[0] for x in kv[1]])):
    X=np.array(X)
    Xa=np.vstack([bg,X]); y=np.array([0]*len(bg)+[1]*len(X))
    # 5-fold-ish CV via simple split averaging
    from sklearn.model_selection import StratifiedKFold
    pred=np.zeros(len(y))
    try:
        for tr,te in StratifiedKFold(5,shuffle=True,random_state=0).split(Xa,y):
            clf=LogisticRegression(max_iter=2000,class_weight="balanced").fit(Xa[tr],y[tr])
            pred[te]=clf.predict_proba(Xa[te])[:,1]
        auc=roc_auc_score(y,pred)
    except Exception:
        auc=float("nan")
    md.append(f"| {m} | {auc:.3f} | {len(X)} | {X[:,0].mean():.2f} |")
open("pilot2/REVIEW_stealth.md","w").write("\n".join(md)+"\n"); print("\n".join(md))
