# Part E — care agent, tools and memory

## Tool return contracts

`get_order_details` returns an order dictionary or `{error}`. `predict_refund_risk` returns probability and threshold fields or `{error}`. `search_policy` returns a `results` list with policy ID, text and score. `classify_ticket` returns category and confidence. Each trace record contains `thought`, `action`, `action_input` and `observation`.

## Rule table

| Rule | Behaviour |
|---|---|
| Empty / whitespace-only message | Polite request for a message; no tool |
| Malformed order ID | Refuse before lookup; no tool |
| Well-formed unknown order | One order lookup, then polite refusal |
| Late-delivery compensation | Look up explicit or remembered order; use risk and P01 policy tools; exact delay boundaries are 30/60 minutes |
| Other care question | Classify routing queue, retrieve policy, answer from cited context |
| Memory follow-up | Use key facts for name/order or vector recall for a prior question |

## Scripted 12-turn session

### Turn 1
**User:** Hi, I am Aarav from Pune.
**AI:** The registered mobile number can be changed from the account settings after verifying a one-time password sent to the existing number. Accounts locked after repeated failed sign-in attempts are unlocked after identity verification. [P09]
**Tools called:** `classify_ticket, search_policy`
**Buffer view:** 40 whitespace-token approximation; older turns dropped: false
**Recalled turns before response:** none
**Trace:**
```json
[
  {
    "thought": "Classify the request for care-queue routing.",
    "action": "classify_ticket",
    "action_input": "Hi, I am Aarav from Pune.",
    "observation": {
      "category": "app_or_account",
      "confidence": 0.21103134942787707
    }
  },
  {
    "thought": "Retrieve the policy text relevant to the question.",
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
**AI:** Order ORD000266 was 104 minutes late. Applicable P01 compensation is INR 100. ## P01 - Late Delivery Compensation When an order arrives 30 minutes or more after the promised ETA, the customer receives a 50 INR wallet credit. When it arrives 60 minutes or more after the promised ETA, the credit is 100 INR. Credits are added automatically within 24 hours and do not need a request. [P01]
**Tools called:** `get_order_details, predict_refund_risk, search_policy`
**Buffer view:** 114 whitespace-token approximation; older turns dropped: false
**Recalled turns before response:** turn 1 (similarity 0.1524): Hi, I am Aarav from Pune.
**Trace:**
```json
[
  {
    "thought": "Read the referenced order before answering.",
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
      "is_high_value_order": false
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
  },
  {
    "thought": "Retrieve the late-delivery compensation rule.",
    "action": "search_policy",
    "action_input": "late delivery compensation",
    "observation": {
      "results": [
        {
          "id": "P01",
          "text": "## P01 - Late Delivery Compensation\nWhen an order arrives 30 minutes or more after the promised ETA, the customer receives a 50 INR wallet credit. When it arrives 60 minutes or more after the promised ETA, the credit is 100 INR. Credits are added automatically within 24 hours and do not need a request.",
          "score": 0.6625324434565244
        },
        {
          "id": "P03",
          "text": "## P03 - Missing or Wrong Items\nA missing or incorrect item must be reported within 2 hours of delivery. Care will either refund the value of the affected item or arrange a replacement delivery, whichever the customer prefers.",
          "score": 0.4668194196643804
        },
        {
          "id": "P06",
          "text": "## P06 - Cash on Delivery Rules\nCash on Delivery is available only for orders up to 2000 INR. Orders above 2000 INR must be paid online. Customers with repeated refused deliveries may lose the cash option.",
          "score": 0.3583576874010655
        }
      ]
    }
  }
]
```

### Turn 3
**User:** Will I get any compensation for it?
**AI:** Order ORD000266 was 104 minutes late. Applicable P01 compensation is INR 100. ## P01 - Late Delivery Compensation When an order arrives 30 minutes or more after the promised ETA, the customer receives a 50 INR wallet credit. When it arrives 60 minutes or more after the promised ETA, the credit is 100 INR. Credits are added automatically within 24 hours and do not need a request. [P01]
**Tools called:** `get_order_details, predict_refund_risk, search_policy`
**Buffer view:** 149 whitespace-token approximation; older turns dropped: true
**Recalled turns before response:** turn 2 (similarity 0.1132): My order ORD000266 was very late., turn 1 (similarity 0.0451): Hi, I am Aarav from Pune.
**Trace:**
```json
[
  {
    "thought": "Read the referenced order before answering.",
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
      "is_high_value_order": false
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
  },
  {
    "thought": "Retrieve the late-delivery compensation rule.",
    "action": "search_policy",
    "action_input": "late delivery compensation",
    "observation": {
      "results": [
        {
          "id": "P01",
          "text": "## P01 - Late Delivery Compensation\nWhen an order arrives 30 minutes or more after the promised ETA, the customer receives a 50 INR wallet credit. When it arrives 60 minutes or more after the promised ETA, the credit is 100 INR. Credits are added automatically within 24 hours and do not need a request.",
          "score": 0.6625324434565244
        },
        {
          "id": "P03",
          "text": "## P03 - Missing or Wrong Items\nA missing or incorrect item must be reported within 2 hours of delivery. Care will either refund the value of the affected item or arrange a replacement delivery, whichever the customer prefers.",
          "score": 0.4668194196643804
        },
        {
          "id": "P06",
          "text": "## P06 - Cash on Delivery Rules\nCash on Delivery is available only for orders up to 2000 INR. Orders above 2000 INR must be paid online. Customers with repeated refused deliveries may lose the cash option.",
          "score": 0.3583576874010655
        }
      ]
    }
  }
]
```

### Turn 4
**User:** Also what is the refund timeline for UPI?
**AI:** Approved refunds go back to the original payment method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was placed. [P02]
**Tools called:** `classify_ticket, search_policy`
**Buffer view:** 128 whitespace-token approximation; older turns dropped: true
**Recalled turns before response:** turn 2 (similarity 0.2707): My order ORD000266 was very late., turn 3 (similarity 0.2178): Will I get any compensation for it?
**Trace:**
```json
[
  {
    "thought": "Classify the request for care-queue routing.",
    "action": "classify_ticket",
    "action_input": "Also what is the refund timeline for UPI?",
    "observation": {
      "category": "refund_status",
      "confidence": 0.596483666456136
    }
  },
  {
    "thought": "Retrieve the policy text relevant to the question.",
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
**Tools called:** `classify_ticket, search_policy`
**Buffer view:** 88 whitespace-token approximation; older turns dropped: true
**Recalled turns before response:** turn 2 (similarity 0.2399): My order ORD000266 was very late., turn 3 (similarity 0.1533): Will I get any compensation for it?
**Trace:**
```json
[
  {
    "thought": "Classify the request for care-queue routing.",
    "action": "classify_ticket",
    "action_input": "Can I use two promo codes next time?",
    "observation": {
      "category": "app_or_account",
      "confidence": 0.54378998454388
    }
  },
  {
    "thought": "Retrieve the policy text relevant to the question.",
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
**Tools called:** `classify_ticket, search_policy`
**Buffer view:** 130 whitespace-token approximation; older turns dropped: true
**Recalled turns before response:** turn 5 (similarity 0.2203): Can I use two promo codes next time?, turn 2 (similarity 0.1347): My order ORD000266 was very late.
**Trace:**
```json
[
  {
    "thought": "Classify the request for care-queue routing.",
    "action": "classify_ticket",
    "action_input": "How do I change my registered mobile number?",
    "observation": {
      "category": "app_or_account",
      "confidence": 0.6944995469710841
    }
  },
  {
    "thought": "Retrieve the policy text relevant to the question.",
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
**Tools called:** `classify_ticket, search_policy`
**Buffer view:** 115 whitespace-token approximation; older turns dropped: true
**Recalled turns before response:** turn 2 (similarity 0.1921): My order ORD000266 was very late., turn 3 (similarity 0.1879): Will I get any compensation for it?
**Trace:**
```json
[
  {
    "thought": "Classify the request for care-queue routing.",
    "action": "classify_ticket",
    "action_input": "Do Gold members get free delivery?",
    "observation": {
      "category": "wrong_or_missing_item",
      "confidence": 0.32436844592101755
    }
  },
  {
    "thought": "Retrieve the policy text relevant to the question.",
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
**Tools called:** `classify_ticket, search_policy`
**Buffer view:** 148 whitespace-token approximation; older turns dropped: true
**Recalled turns before response:** turn 2 (similarity 0.1882): My order ORD000266 was very late., turn 7 (similarity 0.1296): Do Gold members get free delivery?
**Trace:**
```json
[
  {
    "thought": "Classify the request for care-queue routing.",
    "action": "classify_ticket",
    "action_input": "The app freezes on the cart page.",
    "observation": {
      "category": "app_or_account",
      "confidence": 0.8725440273496669
    }
  },
  {
    "thought": "Retrieve the policy text relevant to the question.",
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
**Tools called:** `classify_ticket, search_policy`
**Buffer view:** 131 whitespace-token approximation; older turns dropped: true
**Recalled turns before response:** turn 4 (similarity 0.3241): Also what is the refund timeline for UPI?, turn 7 (similarity 0.3065): Do Gold members get free delivery?
**Trace:**
```json
[
  {
    "thought": "Classify the request for care-queue routing.",
    "action": "classify_ticket",
    "action_input": "What is the cancellation fee after the restaurant accepts?",
    "observation": {
      "category": "refund_status",
      "confidence": 0.8484349580061863
    }
  },
  {
    "thought": "Retrieve the policy text relevant to the question.",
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
**Tools called:** `classify_ticket, search_policy`
**Buffer view:** 134 whitespace-token approximation; older turns dropped: true
**Recalled turns before response:** turn 7 (similarity 0.4200): Do Gold members get free delivery?, turn 9 (similarity 0.2303): What is the cancellation fee after the restaurant accepts?
**Trace:**
```json
[
  {
    "thought": "Classify the request for care-queue routing.",
    "action": "classify_ticket",
    "action_input": "Is Cash on Delivery allowed for a 2500 rupee order?",
    "observation": {
      "category": "payment_failure",
      "confidence": 0.3859383340732359
    }
  },
  {
    "thought": "Retrieve the policy text relevant to the question.",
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
**AI:** Your name is Aarav; the order you mentioned was ORD000266. [MEMORY]
**Tools called:** `none`
**Buffer view:** 150 whitespace-token approximation; older turns dropped: true
**Recalled turns before response:** turn 2 (similarity 0.4922): My order ORD000266 was very late., turn 3 (similarity 0.1880): Will I get any compensation for it?
**Trace:**
```json
[]
```

### Turn 12
**User:** What did I ask earlier about changing my number?
**AI:** In turn 6, you asked: How do I change my registered mobile number?. [MEMORY]
**Tools called:** `none`
**Buffer view:** 139 whitespace-token approximation; older turns dropped: true
**Recalled turns before response:** turn 6 (similarity 0.5552): How do I change my registered mobile number?, turn 11 (similarity 0.3059): Remind me which order I complained about and what is my name?
**Trace:**
```json
[]
```

## Eight scenario checks

| # | Message | Tools | Delay | Compensation | Policy | Matches expected |
|---:|---|---|---:|---:|---|---|
| 1 | ORD000266 was delivered so late, what do I get? | get_order_details, predict_refund_risk, search_policy | 104 | INR 100 | P01 | True |
| 2 | Order ORD000047 arrived late | get_order_details, predict_refund_risk, search_policy | 58 | INR 50 | P01 | True |
| 3 | ORD000009 reached after a long wait | get_order_details, predict_refund_risk, search_policy | 30 | INR 50 | P01 | True |
| 4 | ORD000001 was a bit late | get_order_details, predict_refund_risk, search_policy | 29 | INR 0 | P01 | True |
| 5 | ORD000002 was fine, just checking the status | get_order_details, predict_refund_risk, search_policy | 8 | INR 0 | P01 | True |
| 6 | ORD999999 never reached me | get_order_details | — | — | Not found | get_order_details only |
| 7 | Where is ORD00026? | none | — | — | malformed refusal | no tools |
| 8 | How long does a card refund take? | classify_ticket, search_policy | — | — | P02 | P02 cited |

## Invalid input checks

| Input | Tools | Refusal |
|---|---|---|
| `` | none | Please send a message so I can help. |
| `   ` | none | Please send a message so I can help. |
| `ORD00026 malformed` | none | Please share a valid six-digit order ID so I can check. |

## Single-agent choice

A single coordinator suits this project because its workflow is short and its rules are deterministic.
One trace shows the order lookup, risk result, classification and policy evidence in sequence.
Splitting agents now would add handoffs without giving them separate work or permissions.
I would split the system if order investigation, policy compliance and language support became independent domains with different owners.
An order specialist would pass verified facts and a risk score to the coordinator.
A policy specialist would return a policy excerpt and source ID.
A response specialist would receive the question plus those structured results.
The coordinator would preserve trace IDs across handoffs.
Human review remains required for high-risk orders and refund denials.
