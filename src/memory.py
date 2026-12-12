"""Conversation buffer, extracted facts and vector recall."""
MAX_CONTEXT_TOKENS=150
class Memory:
    def __init__(self): self.buffer=[]; self.key_facts={}; self.vector_memory=[]; self._embedder=None
    def _get_embedder(self):
        if self._embedder is None:
            from .rag import get_embedder
            self._embedder=get_embedder()
        return self._embedder
    def add(self,role,text,embedder=None):
        self.buffer.append({"role":role,"text":text})
        if role=="user":
            import re
            # Keep the phrase case-insensitive but require a proper-name token;
            # this avoids treating "I am late" as a name.
            m=re.search(r"(?i:\b(?:i am|my name is))\s+([A-Z][a-z]{1,29})\b",text)
            if m:self.key_facts["name"]=m.group(1)
            m=re.search(r"(?i:\bfrom)\s+([A-Z][a-z]{1,29})\b",text)
            if m:self.key_facts["city"]=m.group(1)
            m=re.search(r"ORD\d{6}",text,re.I)
            if m:self.key_facts["order_id"]=m.group().upper()
            embedder=embedder or self._get_embedder()
            self.vector_memory.append({"turn":sum(x["role"]=="user" for x in self.buffer),"text":text,"vector":embedder.encode([text])[0]})
    def history_for_prompt(self):
        kept=[]; n=0
        for t in reversed(self.buffer):
            size=len(t["text"].split())
            if n+size>MAX_CONTEXT_TOKENS:break
            kept.append(t);n+=size
        return list(reversed(kept))
    def recall(self,query,k=2,embedder=None):
        if not self.vector_memory:return []
        embedder=embedder or self._get_embedder()
        from .rag import cosine_sim
        q=embedder.encode([query])[0]; return sorted([{**m,"score":cosine_sim(q,m["vector"])} for m in self.vector_memory],key=lambda x:x["score"],reverse=True)[:k]
