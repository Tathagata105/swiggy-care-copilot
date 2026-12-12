"""Single and batch risk inference using the champion bundle."""
from pathlib import Path
import time, joblib, pandas as pd, json
import numpy as np
from functools import lru_cache
from .features import build_features

MODEL_VERSION="v2"
def _configured_threshold():
    metrics_path=Path("data/processed/model_metrics.json")
    if metrics_path.exists():
        return float(json.loads(metrics_path.read_text(encoding="utf-8"))["RISK_THRESHOLD"])
    return 0.20

RISK_THRESHOLD=_configured_threshold()
@lru_cache(maxsize=2)
def load_model(version=MODEL_VERSION):
    if version not in {"v1","v2"}: raise ValueError("version must be 'v1' or 'v2'")
    return joblib.load(f"models/model_{version}.pkl")

def _matrix(df,bundle):
    x=build_features(df)
    try:
        segments=pd.read_csv("data/processed/customer_segments.csv")
        x=x.merge(segments,on="customer_id",how="left")
    except FileNotFoundError:
        x["segment"]=0
    x["segment"]=x.segment.fillna(-1).astype(str)
    x=pd.get_dummies(x,columns=[c for c in ["distance_band","segment"] if c in x],dtype=int)
    x=x.drop(columns=[c for c in ["refund_requested","order_id","customer_id","order_date"] if c in x])
    x=x.select_dtypes(include="number").fillna(0)
    return x.reindex(columns=bundle["columns"],fill_value=0)

def predict_one(order_dict, version=MODEL_VERSION):
    bundle=load_model(version); row=pd.DataFrame([order_dict]); p=float(bundle["model"].predict_proba(_matrix(row,bundle))[0,1])
    return {"risk_probability":p,"threshold":RISK_THRESHOLD,"is_risky":bool(p>=RISK_THRESHOLD)}

def predict_batch(input_csv, output_csv, version=MODEL_VERSION):
    bundle=load_model(version); df=pd.read_csv(input_csv); p=bundle["model"].predict_proba(_matrix(df,bundle))[:,1]
    # Check in-memory parity before emitting any output file, as a guard against
    # subtle single-row versus batch feature-alignment differences.
    sample=df.head(min(20,len(df)))
    singles=np.asarray([predict_one(row.to_dict(),version)["risk_probability"] for _,row in sample.iterrows()])
    if not np.allclose(p[:len(singles)],singles,rtol=0,atol=1e-9):
        raise RuntimeError("batch and single-record probabilities differ before CSV output")
    result=pd.DataFrame({"risk_probability":p,"risk_flag":p>=RISK_THRESHOLD})
    result.to_csv(output_csv,index=False); return p
