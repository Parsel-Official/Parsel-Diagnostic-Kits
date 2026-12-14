#!/usr/bin/env python3
"""Reproduce the selected grouped-holdout qPCR XGBoost models (research only)."""
import argparse, io, json, zipfile, warnings
from pathlib import Path
import joblib, numpy as np, pandas as pd
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import (roc_auc_score, average_precision_score, balanced_accuracy_score,
    confusion_matrix, mean_absolute_error, mean_squared_error, r2_score)
from xgboost import XGBClassifier, XGBRegressor

CYCLES=[f"Cyc{i}" for i in range(1,41)]
CLF={"n_estimators":600,"max_depth":4,"learning_rate":0.04,"min_child_weight":2,
     "subsample":0.85,"colsample_bytree":0.85,"reg_lambda":3.0}
REG={"n_estimators":700,"max_depth":4,"learning_rate":0.025,"min_child_weight":2,
     "subsample":0.85,"colsample_bytree":0.85,"reg_lambda":3.0}

def read_member(zf, name):
    member=next(n for n in zf.namelist() if Path(n).name==name)
    return pd.read_csv(io.BytesIO(zf.read(member)))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--archive",type=Path,required=True)
    ap.add_argument("--output",type=Path,default=Path("artifacts/qpcr_xgb_tuned"))
    a=ap.parse_args(); a.output.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(a.archive) as zf:
        raw=read_member(zf,"raw_training.csv")
        labels=read_member(zf,"qpcr_training_data.csv")
    wells=[c for c in raw.columns if c not in {"cycle","card","dye"}]
    curves=[]
    for (card,dye),g in raw.groupby(["card","dye"],sort=False):
        g=g.sort_values("cycle")
        if len(g)!=40: raise ValueError(f"Expected 40 cycles for {card}/{dye}")
        values=g[wells].to_numpy(np.float32).T
        with warnings.catch_warnings():
            warnings.simplefilter("ignore",RuntimeWarning)
            values=values-np.nanmin(values,axis=1,keepdims=True)+1
        d=pd.DataFrame(values,columns=CYCLES)
        d["card"]=card; d["dye"]=dye; d["position"]=wells
        curves.append(d)
    d=labels.merge(pd.concat(curves,ignore_index=True),
        on=["card","dye","position"],validate="one_to_one",indicator=True)
    if not (d["_merge"]=="both").all(): raise ValueError("Unmatched wells")
    d=d.drop(columns="_merge").dropna(subset=["truth"]).copy()
    X=d[CYCLES].to_numpy(np.float32); y=d.truth.astype(int).to_numpy()
    groups=d.card.to_numpy()
    tr,te=next(GroupShuffleSplit(n_splits=1,test_size=.20,random_state=42).split(X,y,groups))
    if set(groups[tr]) & set(groups[te]): raise AssertionError("Card leakage")
    clf=XGBClassifier(**CLF,objective="binary:logistic",eval_metric="logloss",
        tree_method="hist",n_jobs=4,random_state=42)
    clf.fit(X[tr],y[tr],verbose=False); p=clf.predict_proba(X[te])[:,1]
    pred=(p>=.5).astype(int); tn,fp,fn,tp=confusion_matrix(y[te],pred,labels=[0,1]).ravel()
    ct=pd.to_numeric(d.ct,errors="coerce").to_numpy(np.float32)
    pos_tr=tr[y[tr]==1]; pos_te=te[y[te]==1]
    reg=XGBRegressor(**REG,objective="reg:squarederror",tree_method="hist",
        n_jobs=4,random_state=42)
    reg.fit(X[pos_tr],ct[pos_tr],verbose=False); cp=reg.predict(X[pos_te])
    e=np.abs(ct[pos_te]-cp)
    hold=d.iloc[te][["card","dye","position","truth","ct"]].copy()
    hold["probability"]=p; hold["prediction_threshold_0_5"]=pred
    hold.to_csv(a.output/"holdout_predictions.csv",index=False)
    joblib.dump(clf,a.output/"truth_xgboost_tuned.joblib",compress=3)
    joblib.dump(reg,a.output/"ct_xgboost_tuned.joblib",compress=3)
    result={"classifier":{"roc_auc":float(roc_auc_score(y[te],p)),
      "pr_auc":float(average_precision_score(y[te],p)),
      "balanced_accuracy":float(balanced_accuracy_score(y[te],pred)),
      "sensitivity":float(tp/(tp+fn)),"specificity":float(tn/(tn+fp)),
      "precision":float(tp/(tp+fp)),"tn":int(tn),"fp":int(fp),"fn":int(fn),"tp":int(tp)},
      "ct_regression":{"mae":float(mean_absolute_error(ct[pos_te],cp)),
      "rmse":float(mean_squared_error(ct[pos_te],cp)**.5),"r2":float(r2_score(ct[pos_te],cp)),
      "within_1_cycle":float(np.mean(e<=1)),"within_2_cycles":float(np.mean(e<=2))},
      "split":{"train_wells":int(len(tr)),"holdout_wells":int(len(te)),
      "train_cards":len(set(groups[tr])),"holdout_cards":len(set(groups[te])),"card_overlap":0}}
    (a.output/"metrics_reproduced.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
