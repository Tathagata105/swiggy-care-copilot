"""Deterministic mock responder; it never calls an external language model."""
import re
MIN_SCORE=0.20
def build_prompt(query,chunks,history=""):
    context="\n".join(f"[{c.get('id','MEMORY')}] {c.get('text','')}" for c in chunks)
    return f"Goal\nAnswer the user using evidence.\nContext\n{context or '[INSUFFICIENT]'}\nConstraint\nUse only context, cite its source, under 80 words.\nFormat\nAnswer: <answer> [SOURCE]\nExample\nQ: Refund for card? A: Card refunds take 5 to 7 business days. [P02]\nQ: Capital of Australia? A: No policy found for this question.\nHistory\n{history}\nQuestion\n{query}"
def mock_llm(prompt):
    ctx=re.search(r"Context\n(.*?)\nConstraint",prompt,re.S)
    if not ctx or "[INSUFFICIENT]" in ctx.group(1): return "No policy found for this question."
    first=re.split(r"\n(?=\[[^]]+\])",ctx.group(1),maxsplit=1)[0]; tag=re.match(r"\[([^]]+)\]",first)
    if not tag: return "No policy found for this question."
    raw=first.split("]",1)[-1]
    # Remove a section heading even when upstream evidence was assembled inline.
    raw=re.sub(r"##\s*P\d{2}\s*-\s*[^\n]*", "", raw)
    lines=[line.strip() for line in raw.strip().splitlines() if line.strip() and not line.lstrip().startswith("#")]
    evidence=" ".join(lines).strip()
    words=evidence.split()
    if len(words)>70:evidence=" ".join(words[:70])
    return f"{evidence.rstrip('. ')}. [{tag.group(1)}]"
def answer(query):
    from .rag import retrieve
    hits=retrieve(query,1); chunks=hits if hits and hits[0]["score"]>=MIN_SCORE else []
    return mock_llm(build_prompt(query,chunks,""))
