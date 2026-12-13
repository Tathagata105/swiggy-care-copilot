# Part F — API logs and prediction timing

Interactive server command: `work\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000`

The request timings below are measured against the FastAPI application through its in-process ASGI TestClient, so the report is reproducible without a separate server process. They include route execution but not a network hop.

Health response: `{"status": "ok", "model_version": "v2"}`

## POST /predict-risk

HTTP 200 — 337.65 ms
Request:
```json
{
  "order_id": "ORD001627",
  "customer_id": "C0878",
  "order_date": "2026-03-16",
  "order_hour": 22,
  "city": "Mumbai",
  "city_tier": "Metro",
  "cuisine_category": "Biryani",
  "membership_level": "Silver",
  "payment_mode": "UPI",
  "weather": "Clear",
  "items_count": 4,
  "order_value_inr": 864,
  "delivery_distance_km": 3.0,
  "promised_eta_min": 33,
  "actual_delivery_min": 57,
  "restaurant_rating": 3.4,
  "customer_age": 29.0,
  "customer_tenure_days": 654,
  "orders_last_90d": 4,
  "avg_order_value_inr": 766,
  "is_high_value_order": 1
}
```
Response:
```json
{
  "risk_probability": 0.28716906905174255,
  "threshold": 0.2,
  "is_risky": true,
  "RISK_THRESHOLD": 0.2
}
```

HTTP 200 — 36.98 ms
Request:
```json
{
  "order_id": "ORD001259",
  "customer_id": "C0788",
  "order_date": "2026-06-17",
  "order_hour": 14,
  "city": "Jaipur",
  "city_tier": "Tier-2",
  "cuisine_category": "North Indian",
  "membership_level": "Gold",
  "payment_mode": "UPI",
  "weather": "Clear",
  "items_count": 4,
  "order_value_inr": 276,
  "delivery_distance_km": 6.5,
  "promised_eta_min": 44,
  "actual_delivery_min": 55,
  "restaurant_rating": 4.1,
  "customer_age": 21.0,
  "customer_tenure_days": 633,
  "orders_last_90d": 21,
  "avg_order_value_inr": 337,
  "is_high_value_order": 0
}
```
Response:
```json
{
  "risk_probability": 0.033671483397483826,
  "threshold": 0.2,
  "is_risky": false,
  "RISK_THRESHOLD": 0.2
}
```

HTTP 422 — 4.17 ms
Request:
```json
{
  "customer_id": "invalid"
}
```
Response:
```json
{
  "detail": [
    {
      "type": "missing",
      "loc": [
        "body",
        "order_date"
      ],
      "msg": "Field required",
      "input": {
        "customer_id": "invalid"
      }
    },
    {
      "type": "missing",
      "loc": [
        "body",
        "order_hour"
      ],
      "msg": "Field required",
      "input": {
        "customer_id": "invalid"
      }
    },
    {
      "type": "missing",
      "loc": [
        "body",
        "city"
      ],
      "msg": "Field required",
      "input": {
        "customer_id": "invalid"
      }
    },
    {
      "type": "missing",
      "loc": [
        "body",
        "city_tier"
      ],
      "msg": "Field required",
      "input": {
        "customer_id": "invalid"
      }
    },
    {
      "type": "missing",
      "loc": [
        "body",
        "cuisine_category"
      ],
      "msg": "Field required",
      "input": {
        "customer_id": "invalid"
      }
    },
    {
      "type": "missing",
      "loc": [
        "body",
        "membership_level"
      ],
      "msg": "Field required",
      "input": {
        "customer_id": "invalid"
      }
    },
    {
      "type": "missing",
      "loc": [
        "body",
        "payment_mode"
      ],
      "msg": "Field required",
      "input": {
        "customer_id": "invalid"
      }
    },
    {
      "type": "missing",
      "loc": [
        "body",
        "weather"
      ],
      "msg": "Field required",
      "input": {
        "customer_id": "invalid"
      }
    },
    {
      "type": "missing",
      "loc": [
        "body",
        "items_count"
      ],
      "msg": "Field required",
      "input": {
        "customer_id": "invalid"
      }
    },
    {
      "type": "missing",
      "loc": [
        "body",
        "order_value_inr"
      ],
      "msg": "Field required",
      "input": {
        "customer_id": "invalid"
      }
    },
    {
      "type": "missing",
      "loc": [
        "body",
        "delivery_distance_km"
      ],
      "msg": "Field required",
      "input": {
        "customer_id": "invalid"
      }
    },
    {
      "type": "missing",
      "loc": [
        "body",
        "promised_eta_min"
      ],
      "msg": "Field required",
      "input": {
        "customer_id": "invalid"
      }
    },
    {
      "type": "missing",
      "loc": [
        "body",
        "actual_delivery_min"
      ],
      "msg": "Field required",
      "input": {
        "customer_id": "invalid"
      }
    },
    {
      "type": "missing",
      "loc": [
        "body",
        "restaurant_rating"
      ],
      "msg": "Field required",
      "input": {
        "customer_id": "invalid"
      }
    },
    {
      "type": "missing",
      "loc": [
        "body",
        "customer_age"
      ],
      "msg": "Field required",
      "input": {
        "customer_id": "invalid"
      }
    },
    {
      "type": "missing",
      "loc": [
        "body",
        "customer_tenure_days"
      ],
      "msg": "Field required",
      "input": {
        "customer_id": "invalid"
      }
    },
    {
      "type": "missing",
      "loc": [
        "body",
        "orders_last_90d"
      ],
      "msg": "Field required",
      "input": {
        "customer_id": "invalid"
      }
    },
    {
      "type": "missing",
      "loc": [
        "body",
        "avg_order_value_inr"
      ],
      "msg": "Field required",
      "input": {
        "customer_id": "invalid"
      }
    }
  ]
}
```

## POST /triage

HTTP 200 — 15.31 ms
Request:
```json
{
  "text": "my order is very late"
}
```
Response:
```json
{
  "category": "late_delivery",
  "confidence": 0.4412614407502195
}
```

HTTP 200 — 4.96 ms
Request:
```json
{
  "text": "one item is missing from my bag"
}
```
Response:
```json
{
  "category": "wrong_or_missing_item",
  "confidence": 0.8379647783177605
}
```

HTTP 422 — 4.23 ms
Request:
```json
{
  "text": "   "
}
```
Response:
```json
{
  "detail": "text must not be blank"
}
```

## POST /ask

HTTP 200 — 14414.99 ms
Request:
```json
{
  "message": "What is the refund timeline for UPI?",
  "session_id": "api-log"
}
```
Response:
```json
{
  "answer": "Approved refunds go back to the original payment method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was placed. [P02]",
  "trace": [
    {
      "thought": "Retrieve policy evidence for this care question.",
      "action": "search_policy",
      "action_input": "What is the refund timeline for UPI?",
      "observation": {
        "results": [
          {
            "id": "P02",
            "text": "## P02 - Refund Timelines\nApproved refunds go back to the original payment method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was placed.",
            "score": 0.5941741143062987
          },
          {
            "id": "P12",
            "text": "## P12 - Escalation\nA ticket that stays unresolved for 48 hours is escalated to a senior care executive, who must respond within 24 hours. Orders flagged as high refund risk are reviewed by a human before any automatic rejection.",
            "score": 0.3936609180592494
          },
          {
            "id": "P05",
            "text": "## P05 - Failed Payments with Amount Deducted\nIf money is deducted but the order is not confirmed, the amount is reversed automatically within 48 hours. If the reversal has not appeared after 48 hours, the customer should contact care with the transaction reference.",
            "score": 0.355540604605784
          }
        ]
      }
    }
  ]
}
```

HTTP 200 — 47.55 ms
Request:
```json
{
  "message": "Can I use two promo codes together?",
  "session_id": "api-log"
}
```
Response:
```json
{
  "answer": "Only one promo code can be applied to an order. Expired or minimum-value-not-met codes are rejected at checkout. Discounts are not combinable with wallet cashback offers. [P08]",
  "trace": [
    {
      "thought": "Retrieve policy evidence for this care question.",
      "action": "search_policy",
      "action_input": "Can I use two promo codes together?",
      "observation": {
        "results": [
          {
            "id": "P08",
            "text": "## P08 - Promo Codes and Discounts\nOnly one promo code can be applied to an order. Expired or minimum-value-not-met codes are rejected at checkout. Discounts are not combinable with wallet cashback offers.",
            "score": 0.6195631703328173
          },
          {
            "id": "P06",
            "text": "## P06 - Cash on Delivery Rules\nCash on Delivery is available only for orders up to 2000 INR. Orders above 2000 INR must be paid online. Customers with repeated refused deliveries may lose the cash option.",
            "score": 0.25052703819647293
          },
          {
            "id": "P09",
            "text": "## P09 - Account and Mobile Number Changes\nThe registered mobile number can be changed from the account settings after verifying a one-time password sent to the existing number. Accounts locked after repeated failed sign-in attempts are unlocked after identity verification.",
            "score": 0.23060319147225147
          }
        ]
      }
    }
  ]
}
```

HTTP 422 — 3.94 ms
Request:
```json
{
  "message": " ",
  "session_id": "api-log"
}
```
Response:
```json
{
  "detail": "message and session_id must not be blank"
}
```

## Batch versus real-time

| Mode | Calls / rows | Total time (ms) | Per order (ms) |
|---|---:|---:|---:|
| predict_one average | 100 | 2502.186 | 25.021863 |
| predict_batch | 4000 | 574.327 | 0.143582 |

Before writing/re-reading CSV, batch probabilities and `predict_one` agreed for 20 orders with max absolute difference `0.000000000000`.

Use `predict_one` for a live care interaction that needs an immediate score. Use `predict_batch` for a scheduled proactive-review list over all orders. Batch mode reads and transforms one file and scores it in one call, which is suited to periodic ranking work.

