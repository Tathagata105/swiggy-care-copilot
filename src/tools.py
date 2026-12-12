"""Narrow, validated tools used by the care agent."""
import re
import pandas as pd

ORDER_RE = re.compile(r"ORD\d{6}", re.IGNORECASE)


def get_order_details(order_id):
    """Return a cleaned order row plus delay_min, or an error for an invalid/missing ID."""
    value = str(order_id).strip()
    if not ORDER_RE.fullmatch(value):
        return {"error": "malformed order ID"}
    value = value.upper()
    df = pd.read_csv("data/processed/orders_clean.csv")
    row = df.loc[df.order_id == value]
    if row.empty:
        return {"error": "order not found"}
    details = row.iloc[0].to_dict()
    details["delay_min"] = int(details["actual_delivery_min"] - details["promised_eta_min"])
    return details


def check_delay_compensation(order_id):
    """Apply P01 and return delay_min, compensation_inr, and the policy_id."""
    order = get_order_details(order_id)
    if "error" in order:
        return order
    delay = max(0, int(order["delay_min"]))
    compensation = 100 if delay >= 60 else 50 if delay >= 30 else 0
    return {
        "order_id": order["order_id"],
        "delay_min": delay,
        "compensation_inr": compensation,
        "policy_id": "P01",
    }


def predict_refund_risk(order_id):
    """Return refund-risk probability, threshold, and decision for a valid order ID."""
    from .predict import predict_one
    row = get_order_details(order_id)
    if "error" in row:
        return row
    return predict_one(row)


def search_policy(query):
    """Return up to three semantically ranked policy sections with scores."""
    from .rag import retrieve
    hits = retrieve(query, 3)
    return {"results": [{"id": x["id"], "text": x["text"], "score": x["score"]} for x in hits]}
