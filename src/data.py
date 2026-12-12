"""Loading, auditing and cleaning the synthetic order and ticket data."""
from pathlib import Path
import pandas as pd

def read_orders(path):
    return pd.read_csv(path)

def read_tickets(path):
    return pd.read_csv(path)

def audit_orders(df):
    numeric = df.select_dtypes(include="number")
    return {"shape": df.shape, "dtypes": df.dtypes.astype(str),
            "missing": df.isna().sum(), "duplicate_rows": int(df.duplicated().sum()),
            "describe": numeric.describe().T}

def clean_orders(df):
    out = df.drop_duplicates().copy()
    out["order_date"] = pd.to_datetime(out["order_date"], format="%d-%m-%Y", errors="raise")
    out["restaurant_rating"] = out["restaurant_rating"].fillna(out["restaurant_rating"].median())
    out["customer_age"] = out["customer_age"].fillna(out["customer_age"].median())
    q1, q3 = out.order_value_inr.quantile([.25, .75]); iqr = q3-q1
    out["is_high_value_order"] = ((out.order_value_inr < q1-1.5*iqr) | (out.order_value_inr > q3+1.5*iqr)).astype("int8")
    return out

def save_clean_orders(raw="data/raw/orders.csv", dest="data/processed/orders_clean.csv"):
    clean_orders(read_orders(raw)).to_csv(dest, index=False)

if __name__ == "__main__":
    Path("data/processed").mkdir(parents=True, exist_ok=True)
    print(audit_orders(read_orders("data/raw/orders.csv")))
    save_clean_orders()
