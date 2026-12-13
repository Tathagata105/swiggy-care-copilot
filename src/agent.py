"""Single auditable coordinator for ticket perception, order tools, policy and memory."""
import re
from .tools import (
    ORDER_RE, get_order_details, check_delay_compensation,
    predict_refund_risk, search_policy,
)
from .text import classify_ticket
from .llm import MIN_SCORE, build_prompt, mock_llm
from .memory import Memory

ORDER_CANDIDATE_RE = re.compile(r"\bORD\d*\b", re.IGNORECASE)
LATE_WORDS = ("late", "delay", "wait", "compensation")
POLICY_WORDS = (
    "refund", "timeline", "promo", "coupon", "mobile", "number", "gold",
    "membership", "cash on delivery", "cancellation", "cancel", "fee",
    "payment", "account", "cart", "missing", "cold", "policy", "allowed",
)


def _trace_call(trace, thought, action, argument, function):
    observation = function(argument)
    trace.append({
        "thought": thought,
        "action": action,
        "action_input": argument,
        "observation": observation,
    })
    return observation


def _remember(session, message, answer):
    session.add("user", message)
    session.add("AI", answer)


def _policy_chunks(query, trace):
    result = _trace_call(
        trace,
        "Retrieve policy evidence for this care question.",
        "search_policy",
        query,
        search_policy,
    )
    hits = result.get("results", [])
    return [hit for hit in hits if float(hit.get("score", 0.0)) >= MIN_SCORE]


def _policy_answer(message, trace, history_text, first_chunks=None):
    chunks = list(first_chunks or [])
    chunks.extend(_policy_chunks(message, trace))
    # The explicit confidence boundary belongs to the agent path as well as the
    # standalone Part D answer function. Memory in history is not policy evidence.
    policy_evidence = [c for c in chunks if c.get("id") != "MEMORY"]
    if not policy_evidence:
        prompt = build_prompt(message, [], history_text)
    else:
        prompt = build_prompt(message, policy_evidence[:1], history_text)
    return mock_llm(prompt)


def run_agent(message, session=None):
    """Run Perceive → Reason → Act → Observe; return a dict containing answer and trace."""
    session = session if session is not None else Memory()
    trace = []
    raw = "" if message is None else str(message)
    text = raw.strip()
    if not text:
        return {"answer": "Please send a message so I can help.", "trace": trace}

    # Perceive each non-empty message before deciding whether it may use tools.
    category, confidence = classify_ticket(text)
    candidates = ORDER_CANDIDATE_RE.findall(text)
    invalid_ids = [value for value in candidates if not ORDER_RE.fullmatch(value)]
    if invalid_ids:
        return {
            "answer": "Please share a valid six-digit order ID so I can check.",
            "trace": trace,
        }

    # Perceive the message before selecting actions. Classification is the
    # perception result, not an Act-stage tool call; this preserves the required
    # one-tool trace for an unknown order ID.
    explicit_order_id = candidates[0].upper() if candidates else None
    facts = session.key_facts
    query = text.lower()
    is_late_question = category == "late_delivery" or any(word in query for word in LATE_WORDS)
    order_id = explicit_order_id
    remembered_order = False
    if not order_id and is_late_question:
        remembered = facts.get("order_id")
        if remembered:
            order_id = remembered
            remembered_order = True

    recalled = session.recall(text, k=2) if session.vector_memory else []
    # Require a recall cue or an explicit fact question. Phrases such as "my
    # order has not arrived" stay ordinary care requests and go through search.
    memory_request = bool(re.search(
        r"\b(?:remember|remind|recall|earlier|previous|last time)\b|"
        r"\bwhat did i (?:ask|say|tell|mention)\b|"
        r"\b(?:what|who) (?:is|was) my (?:name|city|order)\b|"
        r"\bwhich order (?:did i|i)\b|\bwho am i\b",
        query,
    ))
    history_text = (
        f"KEY FACTS\nname={facts.get('name', 'unknown')}; city={facts.get('city', 'unknown')}; "
        f"last order={facts.get('order_id', 'unknown')}\n"
        f"BUFFER VIEW\n{session.history_for_prompt()}\n"
        f"RECALLED TURNS\n{[(r['turn'], r['text'], round(r['score'], 4)) for r in recalled]}\n"
        f"PERCEIVED CATEGORY\n{category} ({confidence:.4f})"
    )

    if memory_request and not order_id:
        asks_facts = any(word in query for word in ("name", "order", "city"))
        if asks_facts:
            source = {
                "id": "MEMORY",
                "text": (
                    f"Your name is {facts.get('name', 'not in memory')}; "
                    f"your city is {facts.get('city', 'not in memory')}; "
                    f"the order you mentioned was {facts.get('order_id', 'not in memory')}."
                ),
            }
        elif recalled:
            hit = recalled[0]
            source = {
                "id": "MEMORY",
                "text": f"In conversation turn {hit['turn']}, you asked: {hit['text']}.",
            }
        else:
            source = {"id": "MEMORY", "text": "No matching earlier turn is stored in this session."}
        answer = mock_llm(build_prompt(text, [source], history_text))
        _remember(session, text, answer)
        return {"answer": answer, "trace": trace}

    if order_id:
        details = _trace_call(
            trace,
            "Look up the explicit or remembered order before answering.",
            "get_order_details",
            order_id,
            get_order_details,
        )
        if "error" in details:
            answer = "I could not find that order. Please check the ID and try again."
            _remember(session, text, answer)
            return {"answer": answer, "trace": trace}

        compensation = _trace_call(
            trace,
            "Apply the exact P01 delay thresholds to the order details.",
            "check_delay_compensation",
            order_id,
            check_delay_compensation,
        )
        risk = _trace_call(
            trace,
            "Estimate refund-request risk for care prioritisation.",
            "predict_refund_risk",
            order_id,
            predict_refund_risk,
        )
        p01_text = (
            f"Order {order_id} arrived {compensation['delay_min']} minutes after its promised ETA. "
            f"P01 compensation is INR {compensation['compensation_inr']}; "
            f"the refund-risk estimate is {risk.get('risk_probability', 0.0):.4f}."
        )
        source = {"id": "P01", "text": p01_text}

        # A question about a separate policy (for example refund timing) also
        # gets policy retrieval. A location/status request stays with order data.
        separate_policy_question = (
            category != "late_delivery"
            and any(word in query for word in POLICY_WORDS)
        )
        if separate_policy_question:
            policy_chunks = _policy_chunks(text, trace)
            context = policy_chunks[:1] or [source]
        else:
            context = [source]
        answer = mock_llm(build_prompt(text, context, history_text))
        _remember(session, text, answer)
        return {"answer": answer, "trace": trace}

    # No ID and no remembered late-order reference: search the handbook and let
    # the same score floor refuse unrelated questions instead of guessing.
    answer = _policy_answer(text, trace, history_text)
    _remember(session, text, answer)
    return {"answer": answer, "trace": trace}
