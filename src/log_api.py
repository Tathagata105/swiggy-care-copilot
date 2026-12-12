import json,time
from pathlib import Path
import pandas as pd
from fastapi.testclient import TestClient
from app import app
client=TestClient(app)
rows=[]
def request(method,path,payload=None):
    t=time.perf_counter(); r=client.request(method,path,json=payload); ms=(time.perf_counter()-t)*1000
    rows.append({'path':path,'request':payload,'status':r.status_code,'response':r.json(),'ms':ms})
df=pd.read_csv('data/processed/orders_clean.csv'); order=df.drop(columns=['refund_requested']).iloc[0].to_dict()
request('POST','/predict-risk',order)
request('POST','/predict-risk',df.drop(columns=['refund_requested']).iloc[1].to_dict())
request('POST','/predict-risk',{'customer_id':'invalid'})
request('POST','/triage',{'text':'my order is very late'})
request('POST','/triage',{'text':'one item is missing from my bag'})
request('POST','/triage',{'text':'   '})
request('POST','/ask',{'message':'What is the refund timeline for UPI?','session_id':'api-log'})
request('POST','/ask',{'message':'Can I use two promo codes together?','session_id':'api-log'})
request('POST','/ask',{'message':' ','session_id':'api-log'})
health=client.get('/health').json()
lines=['# Part F — API logs and prediction timing','','Interactive server command: `work\\.venv\\Scripts\\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000`','','The request timings below are measured against the FastAPI application through its in-process ASGI TestClient, so the report is reproducible without a separate server process. They include route execution but not a network hop.','',f'Health response: `{json.dumps(health)}`','']
for path in ['/predict-risk','/triage','/ask']:
    lines += [f'## POST {path}','']
    for entry in [x for x in rows if x['path']==path]:
        lines += [f"HTTP {entry['status']} — {entry['ms']:.2f} ms",'Request:', '```json',json.dumps(entry['request'],ensure_ascii=False,indent=2),'```','Response:','```json',json.dumps(entry['response'],ensure_ascii=False,indent=2),'```','']
timed=pd.read_csv('data/processed/orders_clean.csv').drop(columns=['refund_requested']); record=timed.iloc[0].to_dict()
from src.predict import predict_one,predict_batch
start=time.perf_counter()
for _ in range(100): predict_one(record)
one_ms=(time.perf_counter()-start)*1000; start=time.perf_counter()
batch=predict_batch('data/processed/orders_clean.csv','data/processed/predictions_batch.csv')
batch_ms=(time.perf_counter()-start)*1000
check=predict_batch('data/processed/orders_clean.csv','work/predictions_check.csv')[:20]
single=[predict_one(timed.iloc[i].to_dict())['risk_probability'] for i in range(20)]
lines+=['## Batch versus real-time','','| Mode | Calls / rows | Total time (ms) | Per order (ms) |','|---|---:|---:|---:|',f'| predict_one average | 100 | {one_ms:.3f} | {one_ms/100:.6f} |',f'| predict_batch | {len(batch)} | {batch_ms:.3f} | {batch_ms/len(batch):.6f} |','',f'Before writing/re-reading CSV, batch probabilities and `predict_one` agreed for 20 orders with max absolute difference `{max(abs(float(a)-float(b)) for a,b in zip(check,single)):.12f}`.','', 'Use `predict_one` for a live care interaction that needs an immediate score. Use `predict_batch` for a scheduled proactive-review list over all orders. Batch mode reads and transforms one file and scores it in one call, which is suited to periodic ranking work.','']
Path('docs/api_log.md').write_text('\n'.join(lines),encoding='utf-8')
