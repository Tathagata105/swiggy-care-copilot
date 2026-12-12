from pathlib import Path
import json
from src.agent import run_agent
from src.memory import Memory
from src.tools import ORDER_RE

turns=[
"Hi, I am Aarav from Pune.",
"My order ORD000266 was very late.",
"Will I get any compensation for it?",
"Also what is the refund timeline for UPI?",
"Can I use two promo codes next time?",
"How do I change my registered mobile number?",
"Do Gold members get free delivery?",
"The app freezes on the cart page.",
"What is the cancellation fee after the restaurant accepts?",
"Is Cash on Delivery allowed for a 2500 rupee order?",
"Remind me which order I complained about and what is my name?",
"What did I ask earlier about changing my number?",
]
mem=Memory(); lines=['# Part E — care agent, tools and memory','','## Tool return contracts','','`get_order_details` returns an order dictionary or `{error}`. `predict_refund_risk` returns probability and threshold fields or `{error}`. `search_policy` returns a `results` list with policy ID, text and score. `classify_ticket` returns category and confidence. Each trace record contains `thought`, `action`, `action_input` and `observation`.','','## Rule table','','| Rule | Behaviour |','|---|---|','| Empty / whitespace-only message | Polite request for a message; no tool |','| Malformed order ID | Refuse before lookup; no tool |','| Well-formed unknown order | One order lookup, then polite refusal |','| Late-delivery compensation | Look up explicit or remembered order; use risk and P01 policy tools; exact delay boundaries are 30/60 minutes |','| Other care question | Classify routing queue, retrieve policy, answer from cited context |','| Memory follow-up | Use key facts for name/order or vector recall for a prior question |','', '## Scripted 12-turn session','']
for i,q in enumerate(turns,1):
    before=mem.recall(q,k=2)
    answer,trace=run_agent(q,mem)
    view=mem.history_for_prompt(); tokens=sum(len(t['text'].split()) for t in view); dropped=len(view)<len(mem.buffer)
    recalled=', '.join(f"turn {r['turn']} (similarity {r['score']:.4f}): {r['text']}" for r in before) or 'none'
    lines += [f'### Turn {i}',f'**User:** {q}',f'**AI:** {answer}',f"**Tools called:** `{', '.join(t['action'] for t in trace) or 'none'}`",f'**Buffer view:** {tokens} whitespace-token approximation; older turns dropped: {str(dropped).lower()}',f'**Recalled turns before response:** {recalled}','**Trace:**','```json',json.dumps(trace,ensure_ascii=False,indent=2),'```','']
scenarios=[
 (1,"ORD000266 was delivered so late, what do I get?",104,100,"P01"),
 (2,"Order ORD000047 arrived late",58,50,"P01"),
 (3,"ORD000009 reached after a long wait",30,50,"P01"),
 (4,"ORD000001 was a bit late",29,0,None),
 (5,"ORD000002 was fine, just checking the status",8,0,None),
]
lines+=['## Eight scenario checks','','| # | Message | Tools | Delay | Compensation | Policy | Matches expected |','|---:|---|---|---:|---:|---|---|']
for n,msg,delay,amount,pol in scenarios:
    ans,tr=run_agent(msg,Memory()); import re
    dm=re.search(r'(\d+) minutes late',ans); cm=re.search(r'INR (\d+)',ans); cite=re.search(r'\[(P\d{2})\]',ans); got=int(dm.group(1)) if dm else -1; credit=int(cm.group(1)) if cm else -1; cid=cite.group(1) if cite else None
    ok=(got==delay and credit==amount and (pol is None or cid==pol))
    lines.append(f"| {n} | {msg} | {', '.join(t['action'] for t in tr)} | {got if got>=0 else '—'} | INR {credit if credit>=0 else '—'} | {cid or '—'} | {ok} |")
ans,tr=run_agent("ORD999999 never reached me",Memory()); lines.append(f"| 6 | ORD999999 never reached me | {', '.join(t['action'] for t in tr)} | — | — | Not found | {'get_order_details only' if [t['action'] for t in tr]==['get_order_details'] else 'FAIL'} |")
ans,tr=run_agent("Where is ORD00026?",Memory()); lines.append(f"| 7 | Where is ORD00026? | {', '.join(t['action'] for t in tr) or 'none'} | — | — | malformed refusal | {'no tools' if not tr else 'FAIL'} |")
ans,tr=run_agent("How long does a card refund take?",Memory()); cited=re.search(r'\[(P\d{2})\]',ans); lines.append(f"| 8 | How long does a card refund take? | {', '.join(t['action'] for t in tr)} | — | — | {cited.group(1) if cited else 'none'} | {'P02 cited' if cited and cited.group(1)=='P02' else 'FAIL'} |")
lines+=['','## Invalid input checks','','| Input | Tools | Refusal |','|---|---|---|']
for msg in ['', '   ', 'ORD00026 malformed']:
    ans,tr=run_agent(msg,Memory()); lines.append(f'| `{msg}` | {", ".join(t["action"] for t in tr) or "none"} | {ans} |')
lines+=['','## Single-agent choice','','A single coordinator suits this project because its workflow is short and its rules are deterministic.','One trace shows the order lookup, risk result, classification and policy evidence in sequence.','Splitting agents now would add handoffs without giving them separate work or permissions.','I would split the system if order investigation, policy compliance and language support became independent domains with different owners.','An order specialist would pass verified facts and a risk score to the coordinator.','A policy specialist would return a policy excerpt and source ID.','A response specialist would receive the question plus those structured results.','The coordinator would preserve trace IDs across handoffs.','Human review remains required for high-risk orders and refund denials.','']
Path('docs/agent_report.md').write_text('\n'.join(lines),encoding='utf-8')
