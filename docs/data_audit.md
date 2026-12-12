# Part A — data audit and cleaning

Python 3.12.16; NumPy 2.1.3; pandas 2.2.3. Raw shape: **(4080, 21)**. Exact duplicate rows: **80**. Unique-order refunds: **427/4000 (10.675%)**.

## Column types and missing values

| Column | dtype | missing |
|---|---|---:|
| order_id | object | 0 |
| customer_id | object | 0 |
| order_date | object | 0 |
| order_hour | int64 | 0 |
| city | object | 0 |
| city_tier | object | 0 |
| cuisine_category | object | 0 |
| membership_level | object | 0 |
| payment_mode | object | 0 |
| weather | object | 0 |
| items_count | int64 | 0 |
| order_value_inr | int64 | 0 |
| delivery_distance_km | float64 | 0 |
| promised_eta_min | int64 | 0 |
| actual_delivery_min | int64 | 0 |
| restaurant_rating | float64 | 169 |
| customer_age | float64 | 195 |
| customer_tenure_days | int64 | 0 |
| orders_last_90d | int64 | 0 |
| avg_order_value_inr | int64 | 0 |
| refund_requested | int64 | 0 |

## Numeric describe

| field | count | mean | std | min | 25% | 50% | 75% | max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| order_hour | 4080.0 | 17.283 | 3.78 | 10.0 | 14.0 | 18.0 | 20.0 | 23.0 |
| items_count | 4080.0 | 3.589 | 1.584 | 1.0 | 2.0 | 3.0 | 5.0 | 9.0 |
| order_value_inr | 4080.0 | 397.344 | 370.4 | 95.0 | 244.75 | 312.0 | 430.0 | 8874.0 |
| delivery_distance_km | 4080.0 | 4.132 | 2.369 | 0.4 | 2.4 | 3.7 | 5.4 | 14.0 |
| promised_eta_min | 4080.0 | 36.512 | 9.917 | 15.0 | 29.0 | 35.0 | 42.0 | 80.0 |
| actual_delivery_min | 4080.0 | 50.958 | 18.84 | 13.0 | 39.0 | 49.0 | 59.0 | 290.0 |
| restaurant_rating | 3911.0 | 4.084 | 0.492 | 2.5 | 3.7 | 4.1 | 4.4 | 5.0 |
| customer_age | 3885.0 | 40.798 | 13.889 | 18.0 | 28.0 | 41.0 | 53.0 | 65.0 |
| customer_tenure_days | 4080.0 | 557.574 | 293.422 | 3.0 | 417.75 | 588.0 | 755.0 | 1309.0 |
| orders_last_90d | 4080.0 | 10.913 | 5.775 | 1.0 | 5.0 | 13.0 | 15.0 | 22.0 |
| avg_order_value_inr | 4080.0 | 370.72 | 184.174 | 156.0 | 262.0 | 298.5 | 355.0 | 963.0 |
| refund_requested | 4080.0 | 0.107 | 0.309 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 |


## Cleaning choices

Exact duplicate rows are removed while keeping the first copy. The date is parsed with the explicit `%d-%m-%Y` format. Missing `restaurant_rating` and `customer_age` values are filled with the respective median: the median is resistant to skew and the high-order-value tail. Outlier orders are flagged using the 1.5×IQR rule instead of removed, since high order values may be valid care cases.

Distance bins use edges `(-∞, 2, 5, 8, +∞)` km and labels near, local, mid, far. Membership uses Basic=0, Silver=1, Gold=2. Alphabetical encoding would impose an arbitrary order unrelated to membership progression. Scaling is left to the training pipeline so the test set does not influence train means or variances. Cleaning and customer segmentation statistics use all rows by assignment design, a known simplification.

Clean table: **(4000, 22)**, missing cells **0**, unique order IDs **4000**. Feature table: **(4000, 40)**.
