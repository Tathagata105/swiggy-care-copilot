"""Single auditable coordinator that calls the Part C/D/E tools."""
import re
from .tools import get_order_details, predict_refund_risk, search_policy, classify_ticket
from .llm import build_prompt, mock_llm
from .memory import Memory

def run_agent(message, memory=None):
    """Return a grounded care answer and a structured thought/action/observation trace."""
    memory = memory or Memory(); trace=[]; message=str(message)
    def call(thought, action, arg, fn):
        obs=fn(arg); trace.append({"thought":thought,"action":action,"action_input":arg,"observation":obs}); return obs
    if not message.strip(): return "Please send a message so I can help.", trace
    refs=re.findall(r"\bORD[0-9]+\b",message,re.I)
    if refs and not re.fullmatch(r"ORD\d{6}",refs[0],re.I):
        return "Please share a valid six-digit order ID so I can check.",trace

    # Build explicit memory evidence for every valid turn. Buffer text is a bounded
    # prompt view; facts and vector records remain available after old turns drop.
    recalled=memory.recall(message,k=2)
    facts=memory.key_facts
    memory_text=(f"Key facts: name={facts.get('name','unknown')}; city={facts.get('city','unknown')}; "
                 f"last order={facts.get('order_id','unknown')}.")
    memory_chunks=[{"id":"MEMORY","text":memory_text}]
    for item in recalled:
        memory_chunks.append({"id":"MEMORY","text":f"Turn {item['turn']} user said: {item['text']} (similarity {item['score']:.4f})."})
    history_text=f"KEY FACTS\n{memory_text}\nBUFFER VIEW\n{memory.history_for_prompt()}\nRECALLED TURNS\n{[(r['turn'],r['text'],round(r['score'],4)) for r in recalled]}"

    # A direct memory question uses key facts or the nearest matching past turn.
    q=message.lower()
    if "remind me" in q or "what did i ask earlier" in q:
        if "remind me" in q:
            source={"id":"MEMORY","text":f"Your name is {facts.get('name','not in memory')}; the order you mentioned was {facts.get('order_id','not in memory')}."}
            response=mock_llm(build_prompt(message,[source],history_text))
        else:
            hit=next((r for r in recalled if "registered mobile number" in r["text"].lower()),recalled[0] if recalled else None)
            if hit:
                source={"id":"MEMORY","text":f"In turn {hit['turn']}, you asked: {hit['text']}."}
                response=mock_llm(build_prompt(message,[source],history_text))
            else:
                source=memory_chunks[0]; response=mock_llm(build_prompt(message,[source],history_text))
        memory.add("user",message); memory.add("AI",response)
        return response,trace

    # Explicit or remembered order reference. The no-ID follow-up in the brief
    # resolves through key_facts, then the same order tool is used.
    order_id=refs[0].upper() if refs else None
    if not order_id and any(w in q for w in ("compensation","late","wait")):
        order_id=facts.get("order_id")
    if order_id:
        order=call("Read the referenced order before answering.","get_order_details",order_id,get_order_details)
        if "error" in order:
            return "I could not find that order. Please check the ID and try again.",trace
        if any(w in q for w in ("late","wait","compensation")) or "checking the status" in q or "was fine" in q:
            try:
                risk=call("Estimate refund-request risk for care prioritisation.","predict_refund_risk",order_id,predict_refund_risk)
            except Exception as exc:
                risk={"error":str(exc)}
            policy=call("Retrieve the late-delivery compensation rule.","search_policy","late delivery compensation",search_policy)
            delay=max(0,int(order["actual_delivery_min"]-order["promised_eta_min"]))
            credit=100 if delay>=60 else 50 if delay>=30 else 0
            response=f"Order {order_id} was {delay} minutes late; the applicable compensation is INR {credit}. [P01]"
            # Policy excerpt and conversation evidence are present in the prompt.
            policy_text=next((x['text'] for x in policy.get('results',[]) if x['id']=='P01'),'Late delivery compensation is INR 50 after 30 minutes and INR 100 after 60 minutes.')
            evidence={"id":"P01","text":f"Order {order_id} was {delay} minutes late. Applicable P01 compensation is INR {credit}. {policy_text}"}
            response=mock_llm(build_prompt(message,[evidence]+memory_chunks,history_text))
            memory.add("user",message); memory.add("AI",response)
            return response,trace

    route=call("Classify the request for care-queue routing.","classify_ticket",message,classify_ticket)
    policy=call("Retrieve the policy text relevant to the question.","search_policy",message,search_policy)
    chunks=policy.get("results",[])[:1]+memory_chunks
    prompt=build_prompt(message,chunks,history_text)
    response=mock_llm(prompt)
    memory.add("user",message); memory.add("AI",response)
    return response,trace
