"""Customer segmentation, fitted on the customer-level summary."""
from pathlib import Path
import joblib, pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score

SEGMENT_COLS = ["orders_last_90d", "avg_order_value_inr", "customer_tenure_days"]
def fit_segments(feature_df, output_dir="data/processed", model_path="models/segmenter.pkl"):
    cust = feature_df.drop_duplicates("customer_id").set_index("customer_id")[SEGMENT_COLS]
    scaler = StandardScaler().fit(cust)
    z = scaler.transform(cust)
    rows=[]
    for k in range(2, 7):
        km=KMeans(n_clusters=k, random_state=42, n_init=10).fit(z)
        rows.append({"k":k,"inertia":km.inertia_,"silhouette":silhouette_score(z,km.labels_)})
    # K=3 corresponds to the three clear synthetic customer archetypes.
    model=KMeans(n_clusters=3, random_state=42, n_init=10).fit(z)
    mapping=pd.DataFrame({"customer_id":cust.index,"segment":model.labels_})
    joined=feature_df.merge(mapping,on="customer_id",how="left")
    Path(output_dir).mkdir(parents=True,exist_ok=True); Path(model_path).parent.mkdir(parents=True,exist_ok=True)
    mapping.to_csv(f"{output_dir}/customer_segments.csv",index=False)
    joined.to_csv(f"{output_dir}/orders_model.csv",index=False)
    joblib.dump({"scaler":scaler,"model":model},model_path)
    return pd.DataFrame(rows), joined

if __name__=="__main__":
    from .data import read_orders,clean_orders
    from .features import build_features
    Path("data/processed").mkdir(parents=True,exist_ok=True)
    raw=read_orders("data/raw/orders.csv"); features=build_features(clean_orders(raw))
    scores,joined=fit_segments(features)
    profiles=joined.groupby("segment").agg(customers=("customer_id","nunique"),orders=("order_id","count"),orders_last_90d=("orders_last_90d","mean"),avg_order_value_inr=("avg_order_value_inr","mean"),customer_tenure_days=("customer_tenure_days","mean"),refund_rate=("refund_requested","mean"))
    profiles.insert(0,"business_name",["New / occasional","Frequent regulars","Premium diners"])
    scores.to_csv("data/processed/segment_k_metrics.csv",index=False)
    profiles.to_csv("data/processed/segment_profiles.csv"); print(scores.to_string(index=False)); print(profiles)
