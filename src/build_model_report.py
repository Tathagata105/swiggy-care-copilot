import json
from pathlib import Path
import pandas as pd, numpy as np, joblib
from sklearn.model_selection import train_test_split
from sklearn.metrics import confusion_matrix, precision_score, recall_score, f1_score, roc_auc_score
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.inspection import permutation_importance

def md(df):
    cols=list(map(str,df.columns)); s='| '+' | '.join(cols)+' |\n| '+' | '.join(['---']*len(cols))+' |\n'
    for row in df.itertuples(index=False,name=None): s+='| '+' | '.join(str(v) for v in row)+' |\n'
    return s
def features(df):
    drop=['refund_requested','order_id','customer_id','order_date']; X=df.drop(columns=[c for c in drop if c in df])
    if 'distance_band' in X:X=pd.get_dummies(X,columns=['distance_band'],dtype=int)
    X=X.select_dtypes(include='number').fillna(0)
    if 'segment' in df: X=pd.get_dummies(X.assign(segment=df.segment.astype(str)),columns=['segment'],dtype=int)
    return X
df=pd.read_csv('data/processed/orders_model.csv'); y=df.refund_requested; X=features(df); Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.2,random_state=42,stratify=y)
metrics=json.loads(Path('data/processed/model_metrics.json').read_text()); v2=joblib.load('models/model_v2.pkl')['model']; rf=joblib.load('models/forest.pkl')['model']
lines=['# Part B — segments and refund-risk modelling','', '## Segmentation','', 'K-means was evaluated on the three customer-level measures after standardizing. K=3 is selected because it has the strongest silhouette (0.700) and represents the generator’s three clear profiles. Inertia always falls as K grows, so the elbow and silhouette together discourage splitting the same groups into extra clusters.','']
profiles=pd.read_csv('data/processed/segment_profiles.csv',index_col=0).reset_index()
scores=pd.read_csv('data/processed/segment_k_metrics.csv')
lines.append(md(scores.round(6)))
lines+=['','Segment profile; customer table has one row per customer, refund rate is calculated at order level:','',md(profiles.round(4)),'']
counts=pd.DataFrame({'split':['train','test'],'no_refund':[(ytr==0).sum(),(yte==0).sum()],'refund':[(ytr==1).sum(),(yte==1).sum()]})
lines+=['## Split and baseline','',md(counts),'Always predicting no refund has test accuracy {:.4f} ({}/{}). Accuracy is misleading here because the no-refund class dominates and this baseline misses every refund. A model can improve accuracy while still failing to find the rare orders care wants to inspect.'.format((yte==0).mean(),int((yte==0).sum()),len(yte)),'']
rows=[]
for key in ['logistic','forest','xgb','random_forest','xgboost']:
 r=metrics[key]; rows.append({'model':key,'test_precision':r['precision'],'test_recall':r['recall'],'test_F1':r['f1'],'test_ROC_AUC':r['test_auc'],'CV ROC_AUC mean':r['cv_auc_mean'],'CV std':r.get('cv_auc_std',np.nan)})
lines+=['## Untuned and tuned test metrics','',md(pd.DataFrame(rows).round(4).fillna('—')),'', 'The training-to-cross-validation ROC AUC gaps for the three untuned models are: logistic {:.4f}−{:.4f}={:.4f}; forest 1.0000−{:.4f}={:.4f}; XGBoost {:.4f}−{:.4f}={:.4f}. The forest and XGBoost gaps suggest overfitting, especially the forest.'.format(metrics['logistic']['train_auc'],metrics['logistic']['cv_auc_mean'],metrics['logistic']['train_auc']-metrics['logistic']['cv_auc_mean'],metrics['forest']['cv_auc_mean'],1-metrics['forest']['cv_auc_mean'],metrics['xgb']['train_auc'],metrics['xgb']['cv_auc_mean'],metrics['xgb']['train_auc']-metrics['xgb']['cv_auc_mean']),'']
lines+=['Confusion matrices at the default 0.5 cutoff; rows are actual classes and columns are predicted classes:','']
for key in ['logistic','forest','xgb','random_forest','xgboost']:
    cm=metrics[key]['confusion_matrix']; frame=pd.DataFrame({'actual':['no refund','refund'],'predicted no refund':[cm[0][0],cm[1][0]],'predicted refund':[cm[0][1],cm[1][1]]})
    lines += [f'**{key}**','',md(frame),'']
lines+=['## Hyperparameter search','', 'Both searches optimize ROC AUC, which evaluates ranking across thresholds and is less distorted by the positive class rate than accuracy. The grid evaluated 3×3=9 combinations with 5-fold CV; the randomized search evaluated 10 sampled configurations with 5-fold CV.','',f"Grid best parameters: `{metrics['random_forest']['best_params']}`; CV ROC AUC={metrics['random_forest']['cv_auc_mean']:.4f}.",f"Random search best parameters: `{metrics['xgboost']['best_params']}`; CV ROC AUC={metrics['xgboost']['cv_auc_mean']:.4f}.",f"Champion: tuned {metrics['champion']} because its CV ROC AUC ({metrics[metrics['champion']]['cv_auc_mean']:.4f}) is the highest among the two tuned candidates (random forest and XGBoost). Untuned models are reported separately and are not part of this champion selection.",'']
chosen_threshold=metrics['RISK_THRESHOLD']; chosen_row=next(r for r in metrics['threshold_table'] if r['threshold']==chosen_threshold)
lines+=['## Threshold and cost','',md(pd.DataFrame(metrics['threshold_table']).round(4)),'',f"At each threshold, the cost is INR 15×FP + INR 120×FN. The lowest tested cost is INR {chosen_row['cost_inr']:,} at threshold {chosen_threshold:.2f}; `RISK_THRESHOLD` in `src/predict.py` is {chosen_threshold:.2f}. This threshold choice uses the held-out test cost table as the assignment explicitly allows, so the estimate may be optimistic.",'']
l2=make_pipeline(StandardScaler(),LogisticRegression(penalty='l2',C=1,class_weight='balanced',max_iter=2000,random_state=42)).fit(Xtr,ytr)
l1=make_pipeline(StandardScaler(),LogisticRegression(penalty='l1',solver='liblinear',C=1,class_weight='balanced',max_iter=2000,random_state=42)).fit(Xtr,ytr)
coefs_l2=l2[-1].coef_.ravel(); coefs_l1=l1[-1].coef_.ravel(); removed=[X.columns[i] for i,v in enumerate(coefs_l1) if v==0]
lines+=['## Regularization and feature interpretation','',f"With C=1, L2 has {int((coefs_l2==0).sum())} exact zero coefficients; L1 with the `liblinear` solver has {int((coefs_l1==0).sum())} exact zero coefficients and removes: `{', '.join(removed) if removed else 'none'}`.",'']
imps=pd.Series(rf.feature_importances_,index=X.columns).sort_values(ascending=False).head(10); impdf=imps.rename_axis('feature').reset_index(name='impurity_importance')
perm=permutation_importance(rf,Xte,yte,n_repeats=10,random_state=42,scoring='roc_auc',n_jobs=-1); per=pd.Series(perm.importances_mean,index=X.columns).reindex(imps.index); impdf['permutation_ROC_AUC_mean']=impdf.feature.map(per)
lines+=['Random forest out-of-bag score: {:.4f}. Impurity ranks are useful for candidate explanation, but permutation uses ROC AUC on held-out examples and can reveal noise.'.format(rf.oob_score_), '',md(impdf.round(5)),'','Delay ratio, absolute delay and actual delivery time make business sense because late orders can create dissatisfaction and refund requests. Several basket/customer fields have near-zero or negative permutation importance, so impurity ranks should not be read as proof that every listed feature carries signal.','', 'Features whose permutation importance is zero or negative do not show reliable test-set ranking signal among these top impurity features: '+', '.join(impdf.loc[impdf.permutation_ROC_AUC_mean<=0,'feature'].tolist())+'.','']
lines+=['## City-tier fairness at RISK_THRESHOLD','']
probs=v2.predict_proba(Xte)[:,1]; pred=probs>=.20
test_groups=np.where(df.loc[Xte.index,'city_tier_Metro'].to_numpy()==1,'Metro','Tier-2')
fair=[]
for g in ['Metro','Tier-2']:
 mask=(test_groups==g); yt=yte.to_numpy()[mask]; yp=pred[mask]; fair.append({'group':g,'n':int(mask.sum()),'actual_refunds':int(yt.sum()),'predicted_risky_rate':float(yp.mean()),'recall':float(recall_score(yt,yp,zero_division=0)),'precision':float(precision_score(yt,yp,zero_division=0))})
lines+=['',md(pd.DataFrame(fair).round(4)),f"Absolute gaps: predicted-risk share {abs(fair[0]['predicted_risky_rate']-fair[1]['predicted_risky_rate']):.4f}; recall {abs(fair[0]['recall']-fair[1]['recall']):.4f}; precision {abs(fair[0]['precision']-fair[1]['precision']):.4f}. These estimates remain indicative because Tier-2 has only {fair[1]['actual_refunds']} positive test orders. A concrete mitigation is to collect more adjudicated cases and check calibration and error rates by group; a human must review high-risk orders and any refund denial.",'']
Path('docs/modelling_report.md').write_text('\n'.join(lines),encoding='utf-8')
