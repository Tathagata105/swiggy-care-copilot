# Part E — care agent, tools and memory

## Tool return contracts

`get_order_details(order_id)` returns the cleaned order fields plus `delay_min`, or `{error}` for a malformed or missing ID. `check_delay_compensation(order_id)` returns `delay_min`, `compensation_inr` and `policy_id` using P01's 30/60-minute boundaries. `predict_refund_risk(order_id)` returns probability and threshold fields or `{error}`. `search_policy(query)` returns up to three ranked sections with ID, text and score. `classify_ticket(text)` returns category and confidence during Perceive. `run_agent(message, session)` returns `{answer, trace}`.

Each trace entry contains `thought`, `action`, `action_input` and `observation`. Classification is part of Perceive and is included in the working memory context; it is not exposed as a tool action.

## Rule table

| Rule | Behaviour |
|---|---|
| Empty / whitespace-only message | Polite request for a message; no tool |
| Perception | Classify every non-empty message before action selection; classification is not a tool call |
| Malformed order ID | Refuse before lookup; no tool |
| Well-formed unknown order | One `get_order_details` call, then polite refusal |
| Any well-formed order ID | Call `get_order_details`, then `check_delay_compensation`, regardless of ticket category |
| Known order follow-up | Apply risk scoring as care context; P01 amount is 0 below 30 minutes, INR 50 at 30–59, and INR 100 at 60+ |
| Other care question | Retrieve policy and answer only when top score is at least `MIN_SCORE` |
| Memory follow-up | Use extracted key facts for name/order/city or vector recall for an earlier question |

## Scripted 12-turn session

### Turn 1
**User:** Hi, I am Aarav from Pune.
**AI:** No policy found for this question.
**Tools called:** `search_policy`
**Buffer view:** 12 whitespace-token approximation; older turns dropped: false
**Recalled turns before response:** none
**Trace:**
```json
[
  {
    "thought": "Retrieve policy evidence for this care question.",
    "action": "search_policy",
    "action_input": "Hi, I am Aarav from Pune.",
    "observation": {
      "results": [
        {
          "id": "P09",
          "text": "## P09 - Account and Mobile Number Changes\nThe registered mobile number can be changed from the account settings after verifying a one-time password sent to the existing number. Accounts locked after repeated failed sign-in attempts are unlocked after identity verification.",
          "score": 0.08950586556762644
        },
        {
          "id": "P06",
          "text": "## P06 - Cash on Delivery Rules\nCash on Delivery is available only for orders up to 2000 INR. Orders above 2000 INR must be paid online. Customers with repeated refused deliveries may lose the cash option.",
          "score": 0.07812706832039135
        },
        {
          "id": "P01",
          "text": "## P01 - Late Delivery Compensation\nWhen an order arrives 30 minutes or more after the promised ETA, the customer receives a 50 INR wallet credit. When it arrives 60 minutes or more after the promised ETA, the credit is 100 INR. Credits are added automatically within 24 hours and do not need a request.",
          "score": 0.05752778488678155
        }
      ]
    }
  }
]
```

### Turn 2
**User:** My order ORD000266 was very late.
**AI:** Order ORD000266 arrived 104 minutes after its promised ETA. P01 compensation is INR 100; the refund-risk estimate is 0.7641. [P01]
**Tools called:** `get_order_details, check_delay_compensation, predict_refund_risk`
**Buffer view:** 38 whitespace-token approximation; older turns dropped: false
**Recalled turns before response:** turn 1 (similarity 0.1524): Hi, I am Aarav from Pune.
**Trace:**
```json
[
  {
    "thought": "Look up the explicit or remembered order before answering.",
    "action": "get_order_details",
    "action_input": "ORD000266",
    "observation": {
      "order_id": "ORD000266",
      "customer_id": "C0861",
      "order_date": "2026-05-08",
      "order_hour": 22,
      "city": "Bengaluru",
      "city_tier": "Metro",
      "cuisine_category": "North Indian",
      "membership_level": "Gold",
      "payment_mode": "UPI",
      "weather": "Clear",
      "items_count": 2,
      "order_value_inr": 406,
      "delivery_distance_km": 2.5,
      "promised_eta_min": 30,
      "actual_delivery_min": 134,
      "restaurant_rating": 3.7,
      "customer_age": 35.0,
      "customer_tenure_days": 899,
      "orders_last_90d": 15,
      "avg_order_value_inr": 338,
      "refund_requested": 1,
      "is_high_value_order": 0,
      "delay_min": 104
    }
  },
  {
    "thought": "Apply the exact P01 delay thresholds to the order details.",
    "action": "check_delay_compensation",
    "action_input": "ORD000266",
    "observation": {
      "order_id": "ORD000266",
      "delay_min": 104,
      "compensation_inr": 100,
      "policy_id": "P01"
    }
  },
  {
    "thought": "Estimate refund-request risk for care prioritisation.",
    "action": "predict_refund_risk",
    "action_input": "ORD000266",
    "observation": {
      "risk_probability": 0.764144778251648,
      "threshold": 0.2,
      "is_risky": true
    }
  }
]
```

### Turn 3
**User:** Will I get any compensation for it?
**AI:** Order ORD000266 arrived 104 minutes after its promised ETA. P01 compensation is INR 100; the refund-risk estimate is 0.7641. [P01]
**Tools called:** `get_order_details, check_delay_compensation, predict_refund_risk`
**Buffer view:** 65 whitespace-token approximation; older turns dropped: false
**Recalled turns before response:** turn 2 (similarity 0.1132): My order ORD000266 was very late., turn 1 (similarity 0.0451): Hi, I am Aarav from Pune.
**Trace:**
```json
[
  {
    "thought": "Look up the explicit or remembered order before answering.",
    "action": "get_order_details",
    "action_input": "ORD000266",
    "observation": {
      "order_id": "ORD000266",
      "customer_id": "C0861",
      "order_date": "2026-05-08",
      "order_hour": 22,
      "city": "Bengaluru",
      "city_tier": "Metro",
      "cuisine_category": "North Indian",
      "membership_level": "Gold",
      "payment_mode": "UPI",
      "weather": "Clear",
      "items_count": 2,
      "order_value_inr": 406,
      "delivery_distance_km": 2.5,
      "promised_eta_min": 30,
      "actual_delivery_min": 134,
      "restaurant_rating": 3.7,
      "customer_age": 35.0,
      "customer_tenure_days": 899,
      "orders_last_90d": 15,
      "avg_order_value_inr": 338,
      "refund_requested": 1,
      "is_high_value_order": 0,
      "delay_min": 104
    }
  },
  {
    "thought": "Apply the exact P01 delay thresholds to the order details.",
    "action": "check_delay_compensation",
    "action_input": "ORD000266",
    "observation": {
      "order_id": "ORD000266",
      "delay_min": 104,
      "compensation_inr": 100,
      "policy_id": "P01"
    }
  },
  {
    "thought": "Estimate refund-request risk for care prioritisation.",
    "action": "predict_refund_risk",
    "action_input": "ORD000266",
    "observation": {
      "risk_probability": 0.764144778251648,
      "threshold": 0.2,
      "is_risky": true
    }
  }
]
```

### Turn 4
**User:** Also what is the refund timeline for UPI?
**AI:** Approved refunds go back to the original payment method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was placed. [P02]
**Tools called:** `search_policy`
**Buffer view:** 118 whitespace-token approximation; older turns dropped: false
**Recalled turns before response:** turn 2 (similarity 0.2707): My order ORD000266 was very late., turn 3 (similarity 0.2178): Will I get any compensation for it?
**Trace:**
```json
[
  {
    "thought": "Retrieve policy evidence for this care question.",
    "action": "search_policy",
    "action_input": "Also what is the refund timeline for UPI?",
    "observation": {
      "results": [
        {
          "id": "P02",
          "text": "## P02 - Refund Timelines\nApproved refunds go back to the original payment method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was placed.",
          "score": 0.5638977187087961
        },
        {
          "id": "P12",
          "text": "## P12 - Escalation\nA ticket that stays unresolved for 48 hours is escalated to a senior care executive, who must respond within 24 hours. Orders flagged as high refund risk are reviewed by a human before any automatic rejection.",
          "score": 0.3720737069407863
        },
        {
          "id": "P05",
          "text": "## P05 - Failed Payments with Amount Deducted\nIf money is deducted but the order is not confirmed, the amount is reversed automatically within 48 hours. If the reversal has not appeared after 48 hours, the customer should contact care with the transaction reference.",
          "score": 0.3425653381443311
        }
      ]
    }
  }
]
```

### Turn 5
**User:** Can I use two promo codes next time?
**AI:** Only one promo code can be applied to an order. Expired or minimum-value-not-met codes are rejected at checkout. Discounts are not combinable with wallet cashback offers. [P08]
**Tools called:** `search_policy`
**Buffer view:** 147 whitespace-token approximation; older turns dropped: true
**Recalled turns before response:** turn 2 (similarity 0.2399): My order ORD000266 was very late., turn 3 (similarity 0.1533): Will I get any compensation for it?
**Trace:**
```json
[
  {
    "thought": "Retrieve policy evidence for this care question.",
    "action": "search_policy",
    "action_input": "Can I use two promo codes next time?",
    "observation": {
      "results": [
        {
          "id": "P08",
          "text": "## P08 - Promo Codes and Discounts\nOnly one promo code can be applied to an order. Expired or minimum-value-not-met codes are rejected at checkout. Discounts are not combinable with wallet cashback offers.",
          "score": 0.6415668640968628
        },
        {
          "id": "P06",
          "text": "## P06 - Cash on Delivery Rules\nCash on Delivery is available only for orders up to 2000 INR. Orders above 2000 INR must be paid online. Customers with repeated refused deliveries may lose the cash option.",
          "score": 0.2859126355626859
        },
        {
          "id": "P09",
          "text": "## P09 - Account and Mobile Number Changes\nThe registered mobile number can be changed from the account settings after verifying a one-time password sent to the existing number. Accounts locked after repeated failed sign-in attempts are unlocked after identity verification.",
          "score": 0.28170651136965996
        }
      ]
    }
  }
]
```

### Turn 6
**User:** How do I change my registered mobile number?
**AI:** The registered mobile number can be changed from the account settings after verifying a one-time password sent to the existing number. Accounts locked after repeated failed sign-in attempts are unlocked after identity verification. [P09]
**Tools called:** `search_policy`
**Buffer view:** 150 whitespace-token approximation; older turns dropped: true
**Recalled turns before response:** turn 5 (similarity 0.2203): Can I use two promo codes next time?, turn 2 (similarity 0.1347): My order ORD000266 was very late.
**Trace:**
```json
[
  {
    "thought": "Retrieve policy evidence for this care question.",
    "action": "search_policy",
    "action_input": "How do I change my registered mobile number?",
    "observation": {
      "results": [
        {
          "id": "P09",
          "text": "## P09 - Account and Mobile Number Changes\nThe registered mobile number can be changed from the account settings after verifying a one-time password sent to the existing number. Accounts locked after repeated failed sign-in attempts are unlocked after identity verification.",
          "score": 0.6367610608664686
        },
        {
          "id": "P08",
          "text": "## P08 - Promo Codes and Discounts\nOnly one promo code can be applied to an order. Expired or minimum-value-not-met codes are rejected at checkout. Discounts are not combinable with wallet cashback offers.",
          "score": 0.10508746707578175
        },
        {
          "id": "P10",
          "text": "## P10 - App Problems\nFor crashes, freezing or blank screens, customers should update the app to the latest version and clear its cache. If the problem continues, care logs a technical ticket and shares the ticket number.",
          "score": 0.09504419512252728
        }
      ]
    }
  }
]
```

### Turn 7
**User:** Do Gold members get free delivery?
**AI:** Gold members get free delivery on orders above 199 INR and priority handling of care tickets. Membership is granted to customers with 12 or more orders in the last 90 days. [P11]
**Tools called:** `search_policy`
**Buffer view:** 115 whitespace-token approximation; older turns dropped: true
**Recalled turns before response:** turn 2 (similarity 0.1921): My order ORD000266 was very late., turn 3 (similarity 0.1879): Will I get any compensation for it?
**Trace:**
```json
[
  {
    "thought": "Retrieve policy evidence for this care question.",
    "action": "search_policy",
    "action_input": "Do Gold members get free delivery?",
    "observation": {
      "results": [
        {
          "id": "P11",
          "text": "## P11 - Gold Membership Benefits\nGold members get free delivery on orders above 199 INR and priority handling of care tickets. Membership is granted to customers with 12 or more orders in the last 90 days.",
          "score": 0.7699940413451973
        },
        {
          "id": "P06",
          "text": "## P06 - Cash on Delivery Rules\nCash on Delivery is available only for orders up to 2000 INR. Orders above 2000 INR must be paid online. Customers with repeated refused deliveries may lose the cash option.",
          "score": 0.4506758878999657
        },
        {
          "id": "P01",
          "text": "## P01 - Late Delivery Compensation\nWhen an order arrives 30 minutes or more after the promised ETA, the customer receives a 50 INR wallet credit. When it arrives 60 minutes or more after the promised ETA, the credit is 100 INR. Credits are added automatically within 24 hours and do not need a request.",
          "score": 0.3081281687998746
        }
      ]
    }
  }
]
```

### Turn 8
**User:** The app freezes on the cart page.
**AI:** For crashes, freezing or blank screens, customers should update the app to the latest version and clear its cache. If the problem continues, care logs a technical ticket and shares the ticket number. [P10]
**Tools called:** `search_policy`
**Buffer view:** 148 whitespace-token approximation; older turns dropped: true
**Recalled turns before response:** turn 2 (similarity 0.1882): My order ORD000266 was very late., turn 7 (similarity 0.1296): Do Gold members get free delivery?
**Trace:**
```json
[
  {
    "thought": "Retrieve policy evidence for this care question.",
    "action": "search_policy",
    "action_input": "The app freezes on the cart page.",
    "observation": {
      "results": [
        {
          "id": "P10",
          "text": "## P10 - App Problems\nFor crashes, freezing or blank screens, customers should update the app to the latest version and clear its cache. If the problem continues, care logs a technical ticket and shares the ticket number.",
          "score": 0.5539034368446264
        },
        {
          "id": "P07",
          "text": "## P07 - Order Cancellation\nAn order can be cancelled free of charge within 60 seconds of placing it. After the restaurant accepts the order, a cancellation fee equal to 50 percent of the order value applies. Once the order is picked up it cannot be cancelled.",
          "score": 0.1575817237907633
        },
        {
          "id": "P06",
          "text": "## P06 - Cash on Delivery Rules\nCash on Delivery is available only for orders up to 2000 INR. Orders above 2000 INR must be paid online. Customers with repeated refused deliveries may lose the cash option.",
          "score": 0.14841134687159474
        }
      ]
    }
  }
]
```

### Turn 9
**User:** What is the cancellation fee after the restaurant accepts?
**AI:** An order can be cancelled free of charge within 60 seconds of placing it. After the restaurant accepts the order, a cancellation fee equal to 50 percent of the order value applies. Once the order is picked up it cannot be cancelled. [P07]
**Tools called:** `search_policy`
**Buffer view:** 131 whitespace-token approximation; older turns dropped: true
**Recalled turns before response:** turn 4 (similarity 0.3241): Also what is the refund timeline for UPI?, turn 7 (similarity 0.3065): Do Gold members get free delivery?
**Trace:**
```json
[
  {
    "thought": "Retrieve policy evidence for this care question.",
    "action": "search_policy",
    "action_input": "What is the cancellation fee after the restaurant accepts?",
    "observation": {
      "results": [
        {
          "id": "P07",
          "text": "## P07 - Order Cancellation\nAn order can be cancelled free of charge within 60 seconds of placing it. After the restaurant accepts the order, a cancellation fee equal to 50 percent of the order value applies. Once the order is picked up it cannot be cancelled.",
          "score": 0.7850709542919522
        },
        {
          "id": "P05",
          "text": "## P05 - Failed Payments with Amount Deducted\nIf money is deducted but the order is not confirmed, the amount is reversed automatically within 48 hours. If the reversal has not appeared after 48 hours, the customer should contact care with the transaction reference.",
          "score": 0.3701564593184727
        },
        {
          "id": "P04",
          "text": "## P04 - Food Quality Complaints\nComplaints about cold, stale, spilled or unhygienic food must be raised within 1 hour of delivery. Verified complaints receive a refund of up to 100 percent of the affected item value and the restaurant is flagged for review.",
          "score": 0.36112464046165504
        }
      ]
    }
  }
]
```

### Turn 10
**User:** Is Cash on Delivery allowed for a 2500 rupee order?
**AI:** Cash on Delivery is available only for orders up to 2000 INR. Orders above 2000 INR must be paid online. Customers with repeated refused deliveries may lose the cash option. [P06]
**Tools called:** `search_policy`
**Buffer view:** 134 whitespace-token approximation; older turns dropped: true
**Recalled turns before response:** turn 7 (similarity 0.4200): Do Gold members get free delivery?, turn 9 (similarity 0.2303): What is the cancellation fee after the restaurant accepts?
**Trace:**
```json
[
  {
    "thought": "Retrieve policy evidence for this care question.",
    "action": "search_policy",
    "action_input": "Is Cash on Delivery allowed for a 2500 rupee order?",
    "observation": {
      "results": [
        {
          "id": "P06",
          "text": "## P06 - Cash on Delivery Rules\nCash on Delivery is available only for orders up to 2000 INR. Orders above 2000 INR must be paid online. Customers with repeated refused deliveries may lose the cash option.",
          "score": 0.7241320227273564
        },
        {
          "id": "P08",
          "text": "## P08 - Promo Codes and Discounts\nOnly one promo code can be applied to an order. Expired or minimum-value-not-met codes are rejected at checkout. Discounts are not combinable with wallet cashback offers.",
          "score": 0.3245986301884672
        },
        {
          "id": "P11",
          "text": "## P11 - Gold Membership Benefits\nGold members get free delivery on orders above 199 INR and priority handling of care tickets. Membership is granted to customers with 12 or more orders in the last 90 days.",
          "score": 0.2580110455084458
        }
      ]
    }
  }
]
```

### Turn 11
**User:** Remind me which order I complained about and what is my name?
**AI:** Your name is Aarav; your city is Pune; the order you mentioned was ORD000266. [MEMORY]
**Tools called:** `none`
**Buffer view:** 120 whitespace-token approximation; older turns dropped: true
**Recalled turns before response:** turn 2 (similarity 0.4922): My order ORD000266 was very late., turn 3 (similarity 0.1880): Will I get any compensation for it?
**Trace:**
```json
[]
```

### Turn 12
**User:** What did I ask earlier about changing my number?
**AI:** In conversation turn 6, you asked: How do I change my registered mobile number?. [MEMORY]
**Tools called:** `none`
**Buffer view:** 144 whitespace-token approximation; older turns dropped: true
**Recalled turns before response:** turn 6 (similarity 0.5552): How do I change my registered mobile number?, turn 11 (similarity 0.3059): Remind me which order I complained about and what is my name?
**Trace:**
```json
[]
```

## Scenario checks

| # | Message | Tools | Delay | Compensation | Policy | Matches expected |
|---:|---|---|---:|---:|---|---|
| 1 | ORD000266 was delivered so late, what do I get? | get_order_details, check_delay_compensation, predict_refund_risk | 104 | INR 100 | P01 | yes |
| 2 | Order ORD000047 arrived late | get_order_details, check_delay_compensation, predict_refund_risk | 58 | INR 50 | P01 | yes |
| 3 | ORD000009 reached after a long wait | get_order_details, check_delay_compensation, predict_refund_risk | 30 | INR 50 | P01 | yes |
| 4 | ORD000001 was a bit late | get_order_details, check_delay_compensation, predict_refund_risk | 29 | INR 0 | P01 | yes |
| 5 | ORD000002 was fine, just checking the status | get_order_details, check_delay_compensation, predict_refund_risk | 8 | INR 0 | P01 | yes |
| 6 | ORD999999 never reached me | get_order_details | — | — | — | yes |
| 7 | Where is ORD00026? | none | — | — | — | yes |
| 8 | How long does a card refund take? | search_policy | — | — | P02 | yes |

## Invalid input checks

| Input | Tools | Result |
|---|---|---|
| `` | none | Please send a message so I can help. |
| `   ` | none | Please send a message so I can help. |
| `ORD00026 malformed` | none | Please share a valid six-digit order ID so I can check. |

The memory keeps every user and assistant turn in its buffer. Only `history_for_prompt()` limits the prompt view to 150 whitespace-separated words; vector recall and key facts remain available after earlier buffer entries fall outside that view.

## Single-agent choice

A single coordinator suits this project because its workflow is short and its rules are deterministic. Classification, order tools, retrieval and memory have clear interfaces, while each action is recorded in one trace. Separate agents would add handoffs without giving the project independent domains or permissions. If order investigation, policy compliance and language support later became separately owned domains, specialists could return structured facts and policy excerpts to the coordinator. Human review remains required for high-risk orders and refund denials.
