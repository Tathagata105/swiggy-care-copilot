"""Train and compare refund-risk models. Run after Parts A and B data prep."""
from pathlib import Path
import joblib, pandas as pd
import json
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score, GridSearchCV, RandomizedSearchCV
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, precision_recall_fscore_support, confusion_matrix, precision_score, recall_score, f1_score
from xgboost import XGBClassifier

TARGET="refund_requested"
def train_models(path="data/processed/orders_model.csv"):
    df=pd.read_csv(path); y=df[TARGET]
    drop=[TARGET,"order_id","customer_id","order_date"]
    X=pd.get_dummies(df.drop(columns=[c for c in drop if c in df]),columns=["distance_band"] if "distance_band" in df else [],dtype=int)
    X=X.select_dtypes(include="number").fillna(0)
    if "segment" in df: X=pd.get_dummies(X.assign(segment=df.segment.astype(str)),columns=["segment"],dtype=int)
    Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.2,random_state=42,stratify=y)
    cv=StratifiedKFold(5,shuffle=True,random_state=42)
    models={"logistic":make_pipeline(StandardScaler(),LogisticRegression(class_weight="balanced",max_iter=2000,random_state=42)),
            "forest":RandomForestClassifier(n_estimators=300,class_weight="balanced",oob_score=True,n_jobs=-1,random_state=42),
            "xgb":XGBClassifier(n_estimators=250,max_depth=4,learning_rate=.05,subsample=.85,colsample_bytree=.85,eval_metric="logloss",random_state=42,n_jobs=-1)}
    results={}; Path("models").mkdir(exist_ok=True); fitted={}; bundles={}
    for name,m in models.items():
        scores=cross_val_score(m,Xtr,ytr,cv=cv,scoring="roc_auc",n_jobs=-1); m.fit(Xtr,ytr)
        p=m.predict_proba(Xte)[:,1]; results[name]={"cv_auc_mean":float(scores.mean()),"cv_auc_std":float(scores.std()),"train_auc":float(roc_auc_score(ytr,m.predict_proba(Xtr)[:,1])),"test_auc":float(roc_auc_score(yte,p)),"precision":float(precision_score(yte,p>=.5,zero_division=0)),"recall":float(recall_score(yte,p>=.5,zero_division=0)),"f1":float(f1_score(yte,p>=.5,zero_division=0)),"confusion_matrix":confusion_matrix(yte,p>=.5).tolist()}
        fitted[name]=m; bundles[name]={"model":m,"columns":list(X.columns)}
        joblib.dump(bundles[name],f"models/{name}.pkl",compress=3)
    # Tune RF (3×3 grid) and XGBoost (10 fixed random draws); optimize ROC AUC.
    rf_grid=GridSearchCV(RandomForestClassifier(class_weight="balanced",oob_score=True,n_jobs=-1,random_state=42),{"n_estimators":[200,300,400],"max_depth":[None,8,14]},scoring="roc_auc",cv=cv,n_jobs=-1).fit(Xtr,ytr)
    xgb_base=XGBClassifier(eval_metric="logloss",random_state=42,n_jobs=-1)
    xgb_search=RandomizedSearchCV(xgb_base,{"n_estimators":[150,250,350],"max_depth":[3,4,5],"learning_rate":[.03,.05,.1],"subsample":[.8,1.0]},n_iter=10,scoring="roc_auc",cv=cv,random_state=42,n_jobs=-1).fit(Xtr,ytr)
    tuned={"random_forest":rf_grid.best_estimator_,"xgboost":xgb_search.best_estimator_}
    for n,m in tuned.items():
        p=m.predict_proba(Xte)[:,1]; scores=rf_grid.cv_results_["mean_test_score"][rf_grid.best_index_] if n=="random_forest" else xgb_search.best_score_
        results[n]={"cv_auc_mean":float(scores),"test_auc":roc_auc_score(yte,p),"precision":precision_score(yte,p>=.5,zero_division=0),"recall":recall_score(yte,p>=.5,zero_division=0),"f1":f1_score(yte,p>=.5,zero_division=0),"best_params":rf_grid.best_params_ if n=="random_forest" else xgb_search.best_params_,"confusion_matrix":confusion_matrix(yte,p>=.5).tolist()}
        bundles[n]={"model":m,"columns":list(X.columns)}
    champion=max(tuned,key=lambda n:results[n]["cv_auc_mean"])
    baseline=max(fitted,key=lambda n:results[n]["cv_auc_mean"])
    joblib.dump(bundles[baseline],"models/model_v1.pkl",compress=3); joblib.dump(bundles[champion],"models/model_v2.pkl",compress=3)
    results["champion"]=champion; results["baseline_v1"]=baseline
    prob=tuned[champion].predict_proba(Xte)[:,1]; threshold_rows=[]
    for t in [.2,.3,.4,.5]:
        pred=prob>=t; tn,fp,fn,tp=confusion_matrix(yte,pred).ravel(); threshold_rows.append({"threshold":t,"tn":int(tn),"fp":int(fp),"fn":int(fn),"tp":int(tp),"precision":float(precision_score(yte,pred,zero_division=0)),"recall":float(recall_score(yte,pred,zero_division=0)),"f1":float(f1_score(yte,pred,zero_division=0)),"cost_inr":int(fp*15+fn*120)})
    results["threshold_table"]=threshold_rows; results["RISK_THRESHOLD"]=min(threshold_rows,key=lambda r:r["cost_inr"])["threshold"]
    params_v1="StandardScaler + LogisticRegression(class_weight=balanced, max_iter=2000)" if baseline=="logistic" else "see baseline classifier configuration in src/train.py"
    params_v2=json.dumps(results[champion].get("best_params",{}),sort_keys=True)
    Path("models/model_registry.md").write_text("# Model registry\n\n| Version | File | Training data | Model type | Key hyperparameters | Test ROC AUC | Test F1 | Date |\n|---|---|---|---|---|---:|---:|---|\n"+f"| v1 | model_v1.pkl | {path} | {baseline} baseline | {params_v1} | {results[baseline]['test_auc']:.4f} | {results[baseline]['f1']:.4f} | 2026-12-13 |\n| v2 | model_v2.pkl | {path} | tuned {champion} | {params_v2} | {results[champion]['test_auc']:.4f} | {results[champion]['f1']:.4f} | 2026-12-13 |\n",encoding="utf-8")
    Path("data/processed/model_metrics.json").write_text(json.dumps(results,indent=2,default=float),encoding="utf-8")
    return results

if __name__=="__main__": print(train_models())
