"""Ticket text cleaning, TF-IDF classifier and routing interface."""
import re, joblib
from functools import lru_cache
from pathlib import Path
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
from nltk.stem import PorterStemmer
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix, f1_score
import pandas as pd

def clean_text(s):
    s=str(s).lower(); s=re.sub(r"https?://\S+|www\.\S+", " ", s); s=re.sub(r"@\w+", " ", s)
    s=re.sub(r"order\s*#?ord\d+", " ", s); s=re.sub(r"#\w+", " ", s)
    return re.findall(r"[a-z]+", re.sub(r"[^a-z\s]", " ", s))
_stemmer=PorterStemmer()
def preprocess(s): return [_stemmer.stem(w) for w in clean_text(s) if w not in ENGLISH_STOP_WORDS]
def tfidf_manual(corpus,doc_index,term):
    docs=[preprocess(t) for t in corpus]; tokens=docs[doc_index]; tf=tokens.count(term)/max(1,len(tokens)); df=sum(term in set(d) for d in docs)
    import math
    return tf*math.log(len(docs)/max(1,df))
@lru_cache(maxsize=1)
def _load_ticket_model():
    return joblib.load("models/ticket_tfidf_v1.pkl")

def classify_ticket(text):
    model=_load_ticket_model(); probs=model.predict_proba([" ".join(preprocess(text))])[0]; i=probs.argmax()
    return str(model.classes_[i]),float(probs[i])

def fit_tfidf_classifier(path="data/raw/tickets.csv"):
    df=pd.read_csv(path); x=df.ticket_text.map(lambda t:" ".join(preprocess(t))); y=df.category
    xtr,xte,ytr,yte=train_test_split(x,y,test_size=.2,random_state=42,stratify=y)
    model=Pipeline([("tfidf",TfidfVectorizer()),("classifier",LogisticRegression(max_iter=2000,random_state=42))]).fit(xtr,ytr)
    Path("models").mkdir(exist_ok=True); joblib.dump(model,"models/ticket_tfidf_v1.pkl")
    return model,xte,yte,model.predict(xte)

def train_embedding_mlp(path="data/raw/tickets.csv",epochs=100):
    import numpy as np, torch
    from torch import nn
    from sklearn.preprocessing import LabelEncoder
    from sklearn.metrics import classification_report,confusion_matrix
    from sklearn.model_selection import train_test_split
    from pathlib import Path
    torch.manual_seed(42); np.random.seed(42)
    from .rag import get_embedder
    df=pd.read_csv(path); encoder=get_embedder()
    texts=df.ticket_text.map(lambda t:" ".join(clean_text(t))).tolist()
    vectors=encoder.encode(texts,show_progress_bar=True); assert vectors.shape[1]==384
    labels=LabelEncoder().fit_transform(df.category); ixtr,ixte=train_test_split(np.arange(len(labels)),test_size=.2,random_state=42,stratify=labels)
    xtr=torch.tensor(vectors[ixtr],dtype=torch.float32); ytr=torch.tensor(labels[ixtr],dtype=torch.long)
    xte=torch.tensor(vectors[ixte],dtype=torch.float32); yte=labels[ixte]
    net=nn.Sequential(nn.Linear(384,128),nn.ReLU(),nn.Dropout(.25),nn.Linear(128,64),nn.ReLU(),nn.Linear(64,len(set(labels))))
    opt=torch.optim.Adam(net.parameters(),lr=.001,weight_decay=1e-4); loss_fn=nn.CrossEntropyLoss(); losses=[]
    for epoch in range(1,epochs+1):
        net.train(); opt.zero_grad(); logits=net(xtr); loss=loss_fn(logits,ytr); loss.backward(); opt.step()
        if epoch%10==0: losses.append({"epoch":epoch,"train_loss":float(loss.detach())})
    net.eval()
    with torch.no_grad(): pred=net(xte).argmax(dim=1).numpy()
    Path("models").mkdir(exist_ok=True); torch.save({"state_dict":net.state_dict(),"classes":LabelEncoder().fit(df.category).classes_.tolist()},"models/ticket_mlp_v1.pt")
    return losses,classification_report(yte,pred,target_names=LabelEncoder().fit(df.category).classes_,output_dict=True),confusion_matrix(yte,pred),yte,pred

if __name__=="__main__":
    model,x,y,p=fit_tfidf_classifier()
    print("macro_f1",f1_score(y,p,average="macro")); print(classification_report(y,p)); print(confusion_matrix(y,p,labels=model.classes_))
