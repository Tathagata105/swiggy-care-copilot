"""Local semantic policy retrieval using sentence-transformers."""
import re, json
from functools import lru_cache
from pathlib import Path
import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_NAME="sentence-transformers/all-MiniLM-L6-v2"
@lru_cache(maxsize=1)
def get_embedder():
    # Prefer a complete local snapshot so cached users can work offline. If it
    # is not present, fall back to the normal first-run download behaviour.
    try:
        return SentenceTransformer(MODEL_NAME,local_files_only=True)
    except Exception:
        return SentenceTransformer(MODEL_NAME)
def section_chunks(text):
    blocks=re.split(r"(?=^## P\d{2})",text,flags=re.M); return [{"id":re.search(r"P\d{2}",b).group(),"text":b.strip()} for b in blocks if re.search(r"P\d{2}",b)]
def fixed_chunks(text,size=200): return [{"id":f"fixed-{i//size:03d}","text":text[i:i+size]} for i in range(0,len(text),size)]
def cosine_sim(a,b):
    a=np.asarray(a);b=np.asarray(b); den=np.linalg.norm(a)*np.linalg.norm(b); return float(np.dot(a,b)/den) if den else 0.
def build_store(policy_path="data/raw/policies.md",store_path="data/processed/policy_store.json"):
    model=get_embedder(); chunks=section_chunks(Path(policy_path).read_text(encoding="utf-8")); vec=model.encode([c["text"] for c in chunks],normalize_embeddings=True)
    for c,v in zip(chunks,vec): c["vector"]=v.tolist()
    Path(store_path).parent.mkdir(parents=True,exist_ok=True); Path(store_path).write_text(json.dumps(chunks),encoding="utf-8"); return chunks
def retrieve(query,k=3,store=None):
    store=store or json.loads(Path("data/processed/policy_store.json").read_text(encoding="utf-8")); model=get_embedder(); q=model.encode([query],normalize_embeddings=True)[0]
    out=[{**c,"score":cosine_sim(q,c["vector"])} for c in store]; return sorted(out,key=lambda x:x["score"],reverse=True)[:k]

EVAL_QUESTIONS=[
 ("My food reached after an hour, do I get anything for the wait?","P01"),
 ("How long until the money is back in my bank account after cancelling?","P02"),
 ("They forgot to include my raita","P03"),
 ("The biryani was stone cold and soggy when it arrived","P04"),
 ("Amount debited from my UPI but the order did not go through","P05"),
 ("Can I pay by cash for a 3000 rupee order?","P06"),
 ("I changed my mind right after placing the order, any charge?","P07"),
 ("Can I use two coupons together?","P08"),
 ("I got a new SIM and need to update my registered number","P09"),
 ("The app freezes whenever I open the cart","P10"),
 ("Do Gold members pay delivery fee on small orders?","P11"),
 ("Nobody solved my issue for three days, who do I talk to?","P12"),
]
def keyword_hits(query,chunks,k=3):
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
    words=set(re.findall(r"[a-z]+",query.lower()))-ENGLISH_STOP_WORDS
    scored=sorted(((sum(w in c["text"].lower() for w in words),c) for c in chunks),key=lambda z:z[0],reverse=True)
    return [c for _,c in scored[:k]]
def evaluate_retrieval(policy_path="data/raw/policies.md"):
    text=Path(policy_path).read_text(encoding="utf-8"); sections=section_chunks(text); fixed=fixed_chunks(text)
    model=get_embedder(); secv=model.encode([c["text"] for c in sections],normalize_embeddings=True); fixv=model.encode([c["text"] for c in fixed],normalize_embeddings=True)
    for c,v in zip(sections,secv):c["vector"]=v.tolist()
    for c,v in zip(fixed,fixv):c["vector"]=v.tolist()
    Path("data/processed").mkdir(parents=True,exist_ok=True); Path("data/processed/policy_store.json").write_text(json.dumps(sections),encoding="utf-8")
    rows=[]
    for q,correct in EVAL_QUESTIONS:
        sem=retrieve(q,3,sections); fix=retrieve(q,3,fixed); kw=keyword_hits(q,sections,3)
        rows.append({"question":q,"correct":correct,"section_top1":sem[0]["id"],"section_hit3":any(x["id"]==correct for x in sem),"fixed_top1":fix[0]["id"],"fixed_hit3":any(correct in x["text"] for x in fix),"keyword_top1":kw[0]["id"],"keyword_hit3":any(x["id"]==correct for x in kw),"score":sem[0]["score"]})
    return rows,{"section_chunks":sections,"fixed_chunks":fixed}

if __name__=="__main__":
    rows,stores=evaluate_retrieval(); print("fixed_count",len(stores["fixed_chunks"])); print(json.dumps(rows,indent=2))
