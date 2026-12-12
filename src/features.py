"""Deterministic feature construction; scalers belong inside the training split."""
import pandas as pd
from pathlib import Path

def build_features(df):
    x = df.copy()
    dates = x.order_date
    if pd.api.types.is_datetime64_any_dtype(dates):
        dt = dates
    else:
        date_text = dates.astype(str)
        dt = pd.to_datetime(date_text, format="%Y-%m-%d", errors="coerce")
        other_format = dt.isna()
        if other_format.any():
            dt.loc[other_format] = pd.to_datetime(
                date_text.loc[other_format], format="%d-%m-%Y", errors="raise"
            )
    x["order_month"] = dt.dt.month
    x["order_dayofweek"] = dt.dt.dayofweek
    x["is_weekend"] = dt.dt.dayofweek.ge(5).astype("int8")
    x["delay_min"] = x.actual_delivery_min - x.promised_eta_min
    x["delay_ratio"] = x.delay_min / x.promised_eta_min.replace(0, 1)
    x["value_per_item"] = x.order_value_inr / x.items_count
    x["distance_band"] = pd.cut(x.delivery_distance_km, [-float("inf"), 2, 5, 8, float("inf")], labels=["near", "local", "mid", "far"])
    x["membership_level_code"] = x.membership_level.map({"Basic": 0, "Silver": 1, "Gold": 2})
    x = pd.get_dummies(x, columns=["city_tier", "cuisine_category", "payment_mode", "weather"], dtype=int)
    return x

if __name__ == "__main__":
    from .data import read_orders, clean_orders
    Path("data/processed").mkdir(parents=True, exist_ok=True)
    clean = clean_orders(read_orders("data/raw/orders.csv"))
    clean.to_csv("data/processed/orders_clean.csv", index=False)
    build_features(clean).to_csv("data/processed/orders_features.csv", index=False)
