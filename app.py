"""Local FastAPI surface for risk scoring, triage and policy support."""
from pathlib import Path
from typing import Any
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import pandas as pd
from src.predict import predict_one, RISK_THRESHOLD
from src.text import classify_ticket
from src.agent import run_agent
from src.memory import Memory

app=FastAPI(title="Swiggy Care Copilot",version="0.1.0")
sessions: dict[str,Memory]={}
class RiskInput(BaseModel):
    customer_id: str
    order_date: str
    order_hour: int
    city: str
    city_tier: str
    cuisine_category: str
    membership_level: str
    payment_mode: str
    weather: str
    items_count: int
    order_value_inr: float
    delivery_distance_km: float
    promised_eta_min: int
    actual_delivery_min: int
    restaurant_rating: float
    customer_age: float
    customer_tenure_days: int
    orders_last_90d: int
    avg_order_value_inr: float
    order_id: str | None = None
    is_high_value_order: bool | None = None
class TriageInput(BaseModel):
    text: str=Field(min_length=1)
class AskInput(BaseModel):
    message: str=Field(min_length=1)
    session_id: str=Field(min_length=1)

@app.get("/health")
def health(): return {"status":"ok","model_version":"v2"}
@app.post("/predict-risk")
def predict_risk(body:RiskInput):
    try:
        result=predict_one(body.model_dump()); return {**result,"RISK_THRESHOLD":RISK_THRESHOLD}
    except Exception as e: raise HTTPException(422,str(e))
@app.post("/triage")
def triage(body:TriageInput):
    try:
        if not body.text.strip(): raise ValueError("text must not be blank")
        category,confidence=classify_ticket(body.text); return {"category":category,"confidence":confidence}
    except Exception as e: raise HTTPException(422,str(e))
@app.post("/ask")
def ask(body:AskInput):
    try:
        if not body.message.strip() or not body.session_id.strip(): raise ValueError("message and session_id must not be blank")
        memory=sessions.setdefault(body.session_id,Memory()); answer,trace=run_agent(body.message,memory); return {"answer":answer,"trace":trace}
    except Exception as e: raise HTTPException(422,str(e))
