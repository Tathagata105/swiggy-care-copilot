"""Validated function tools used by the care agent."""
import re, pandas as pd
from .rag import retrieve
from .text import classify_ticket
ORDER_RE=re.compile(r"\bORD\d{6}\b",re.I)
def get_order_details(order_id):
    """Return a cleaned order row or a structured error for invalid/unknown IDs."""
    if not re.fullmatch(r"ORD\d{6}",str(order_id)): return {"error":"malformed order ID"}
    order_id=str(order_id).upper()
    df=pd.read_csv("data/processed/orders_clean.csv"); row=df[df.order_id==order_id]
    if row.empty:return {"error":"order not found"}
    return row.iloc[0].to_dict()
def predict_refund_risk(order_id):
    """Score the order's refund risk and return probability plus threshold decision."""
    from .predict import predict_one
    row=get_order_details(order_id)
    if "error" in row:return row
    return predict_one(row)
def search_policy(query):
    """Retrieve up to three policy sections relevant to a care question."""
    hits=retrieve(query,3); return {"results":[{"id":x["id"],"text":x["text"],"score":x["score"]} for x in hits]}
def classify_ticket_tool(text): return classify_ticket(text)
def classify_ticket(text):
    """Classify an incoming ticket and return its predicted queue and confidence."""
    category,confidence=classify_ticket_model(text)
    return {"category":category,"confidence":confidence}

def classify_ticket_model(text):
    from .text import classify_ticket as classify
    return classify(text)
