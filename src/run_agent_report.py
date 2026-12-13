"""Build the Part E report from actual agent traces and tool observations."""
from pathlib import Path
import json
import re

from src.agent import run_agent
from src.memory import Memory


turns = [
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

lines = [
    "# Part E — care agent, tools and memory",
    "",
    "## Tool return contracts",
    "",
    "`get_order_details(order_id)` returns the cleaned order fields plus `delay_min`, or `{error}` for a malformed or missing ID. `check_delay_compensation(order_id)` returns `delay_min`, `compensation_inr` and `policy_id` using P01's 30/60-minute boundaries. `predict_refund_risk(order_id)` returns probability and threshold fields or `{error}`. `search_policy(query)` returns up to three ranked sections with ID, text and score. `classify_ticket(text)` returns category and confidence during Perceive. `run_agent(message, session)` returns `{answer, trace}`.",
    "",
    "Each trace entry contains `thought`, `action`, `action_input` and `observation`. Classification is part of Perceive and is included in the working memory context; it is not exposed as a tool action.",
    "",
    "## Rule table",
    "",
    "| Rule | Behaviour |",
    "|---|---|",
    "| Empty / whitespace-only message | Polite request for a message; no tool |",
    "| Perception | Classify every non-empty message before action selection; classification is not a tool call |",
    "| Malformed order ID | Refuse before lookup; no tool |",
    "| Well-formed unknown order | One `get_order_details` call, then polite refusal |",
    "| Any well-formed order ID | Call `get_order_details`, then `check_delay_compensation`, regardless of ticket category |",
    "| Known order follow-up | Apply risk scoring as care context; P01 amount is 0 below 30 minutes, INR 50 at 30–59, and INR 100 at 60+ |",
    "| Other care question | Retrieve policy and answer only when top score is at least `MIN_SCORE` |",
    "| Memory follow-up | Use extracted key facts for name/order/city or vector recall for an earlier question |",
    "",
    "## Scripted 12-turn session",
    "",
]

mem = Memory()
for i, question in enumerate(turns, 1):
    before = mem.recall(question, k=2)
    result = run_agent(question, mem)
    answer, trace = result["answer"], result["trace"]
    view = mem.history_for_prompt()
    tokens = sum(len(item["text"].split()) for item in view)
    dropped = len(view) < len(mem.buffer)
    recalled = ", ".join(
        f"turn {item['turn']} (similarity {item['score']:.4f}): {item['text']}"
        for item in before
    ) or "none"
    lines += [
        f"### Turn {i}",
        f"**User:** {question}",
        f"**AI:** {answer}",
        f"**Tools called:** `{', '.join(item['action'] for item in trace) or 'none'}`",
        f"**Buffer view:** {tokens} whitespace-token approximation; older turns dropped: {str(dropped).lower()}",
        f"**Recalled turns before response:** {recalled}",
        "**Trace:**",
        "```json",
        json.dumps(trace, ensure_ascii=False, indent=2),
        "```",
        "",
    ]

scenarios = [
    (1, "ORD000266 was delivered so late, what do I get?", 104, 100),
    (2, "Order ORD000047 arrived late", 58, 50),
    (3, "ORD000009 reached after a long wait", 30, 50),
    (4, "ORD000001 was a bit late", 29, 0),
    (5, "ORD000002 was fine, just checking the status", 8, 0),
    (6, "ORD999999 never reached me", None, None),
    (7, "Where is ORD00026?", None, None),
]
lines += [
    "## Scenario checks",
    "",
    "| # | Message | Tools | Delay | Compensation | Policy | Matches expected |",
    "|---:|---|---|---:|---:|---|---|",
]
for number, message, expected_delay, expected_amount in scenarios:
    result = run_agent(message, Memory())
    trace = result["trace"]
    actions = [item["action"] for item in trace]
    comp = next((item["observation"] for item in trace if item["action"] == "check_delay_compensation"), None)
    delay = comp.get("delay_min") if comp else None
    amount = comp.get("compensation_inr") if comp else None
    policy = comp.get("policy_id") if comp else None
    if number == 6:
        matches = actions == ["get_order_details"] and "could not find" in result["answer"].lower()
    elif number == 7:
        matches = not actions and "valid six-digit order id" in result["answer"].lower()
    else:
        matches = (
            actions[:2] == ["get_order_details", "check_delay_compensation"]
            and delay == expected_delay and amount == expected_amount and policy == "P01"
        )
    lines.append(
        f"| {number} | {message} | {', '.join(actions) or 'none'} | "
        f"{delay if delay is not None else '—'} | "
        f"{f'INR {amount}' if amount is not None else '—'} | "
        f"{policy or '—'} | {'yes' if matches else 'NO'} |"
    )

result = run_agent("How long does a card refund take?", Memory())
trace = result["trace"]
cited = re.search(r"\[(P\d{2})\]", result["answer"])
policy_ok = bool(cited and cited.group(1) == "P02")
lines.append(
    f"| 8 | How long does a card refund take? | "
    f"{', '.join(item['action'] for item in trace)} | — | — | "
    f"{cited.group(1) if cited else 'none'} | {'yes' if policy_ok else 'NO'} |"
)

lines += ["", "## Invalid input checks", "", "| Input | Tools | Result |", "|---|---|---|"]
for message in ["", "   ", "ORD00026 malformed"]:
    result = run_agent(message, Memory())
    trace = result["trace"]
    lines.append(
        f"| `{message}` | {', '.join(item['action'] for item in trace) or 'none'} | {result['answer']} |"
    )

lines += [
    "",
    "The memory keeps every user and assistant turn in its buffer. Only `history_for_prompt()` limits the prompt view to 150 whitespace-separated words; vector recall and key facts remain available after earlier buffer entries fall outside that view.",
    "",
    "## Single-agent choice",
    "",
    "A single coordinator suits this project because its workflow is short and its rules are deterministic. Classification, order tools, retrieval and memory have clear interfaces, while each action is recorded in one trace. Separate agents would add handoffs without giving the project independent domains or permissions. If order investigation, policy compliance and language support later became separately owned domains, specialists could return structured facts and policy excerpts to the coordinator. Human review remains required for high-risk orders and refund denials.",
    "",
]
Path("docs/agent_report.md").write_text("\n".join(lines), encoding="utf-8")
