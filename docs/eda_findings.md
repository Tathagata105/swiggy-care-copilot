# Part A — exploratory findings

## Five-number summaries

| field | min | 25% | 50% | 75% | max |
| --- | --- | --- | --- | --- | --- |
| order_value_inr | 95.0 | 244.75 | 312.0 | 430.0 | 8874.0 |
| delivery_distance_km | 0.4 | 2.4 | 3.7 | 5.4 | 14.0 |
| actual_delivery_min | 13.0 | 39.0 | 49.0 | 59.0 | 290.0 |
| restaurant_rating | 2.5 | 3.7 | 4.1 | 4.4 | 5.0 |


## 1.5×IQR outlier counts

| field | column | lower_fence | upper_fence | outlier_count |
| --- | --- | --- | --- | --- |
| 0 | order_value_inr | -33.125 | 707.875 | 421 |
| 1 | delivery_distance_km | -2.1 | 9.9 | 106 |
| 2 | actual_delivery_min | 9.0 | 89.0 | 108 |
| 3 | restaurant_rating | 2.65 | 5.45 | 13 |


## Numeric correlations with refund_requested

| field | correlation | abs_corr |
| --- | --- | --- |
| actual_delivery_min | 0.3343 | 0.3343 |
| restaurant_rating | -0.1204 | 0.1204 |
| order_hour | 0.0769 | 0.0769 |
| items_count | 0.0512 | 0.0512 |
| orders_last_90d | -0.0337 | 0.0337 |
| avg_order_value_inr | 0.0334 | 0.0334 |
| delivery_distance_km | 0.0197 | 0.0197 |
| promised_eta_min | 0.017 | 0.017 |
| customer_tenure_days | -0.0154 | 0.0154 |
| customer_age | -0.0062 | 0.0062 |
| order_value_inr | 0.0004 | 0.0004 |


## Refund rate by group

### city_tier

| field | count | refunds | refund_rate |
| --- | --- | --- | --- |
| Metro | 3242 | 326 | 10.056 |
| Tier-2 | 838 | 110 | 13.126 |


### payment_mode

| field | count | refunds | refund_rate |
| --- | --- | --- | --- |
| Card | 758 | 83 | 10.95 |
| Cash on Delivery | 696 | 84 | 12.069 |
| UPI | 2208 | 221 | 10.009 |
| Wallet | 418 | 48 | 11.483 |


### weather

| field | count | refunds | refund_rate |
| --- | --- | --- | --- |
| Clear | 3299 | 323 | 9.791 |
| Rain | 781 | 113 | 14.469 |


The most skewed of the four columns is `order_value_inr`, because the generator deliberately injects eight very large order values and the right tail is long.
