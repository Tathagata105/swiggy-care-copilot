# Part A — exploratory findings

EDA calculations use the deduplicated, imputed 4,000-row `orders_clean.csv` table, so repeated raw source rows do not inflate group counts or refund totals.

## Five-number summaries

| field | min | 25% | 50% | 75% | max |
| --- | --- | --- | --- | --- | --- |
| order_value_inr | 95.0 | 245.0 | 311.0 | 429.0 | 8874.0 |
| delivery_distance_km | 0.4 | 2.4 | 3.7 | 5.4 | 14.0 |
| actual_delivery_min | 13.0 | 39.0 | 49.0 | 59.0 | 290.0 |
| restaurant_rating | 2.5 | 3.8 | 4.1 | 4.4 | 5.0 |


## 1.5×IQR outlier counts

| field | column | lower_fence | upper_fence | outlier_count |
| --- | --- | --- | --- | --- |
| 0 | order_value_inr | -31.0 | 705.0 | 410 |
| 1 | delivery_distance_km | -2.1 | 9.9 | 105 |
| 2 | actual_delivery_min | 9.0 | 89.0 | 105 |
| 3 | restaurant_rating | 2.9 | 5.3 | 23 |


## Numeric correlations with refund_requested

| field | correlation | abs_corr |
| --- | --- | --- |
| actual_delivery_min | 0.3323 | 0.3323 |
| restaurant_rating | -0.12 | 0.12 |
| order_hour | 0.0784 | 0.0784 |
| items_count | 0.0503 | 0.0503 |
| avg_order_value_inr | 0.0366 | 0.0366 |
| orders_last_90d | -0.0364 | 0.0364 |
| is_high_value_order | 0.022 | 0.022 |
| customer_tenure_days | -0.0175 | 0.0175 |
| delivery_distance_km | 0.0161 | 0.0161 |
| promised_eta_min | 0.0143 | 0.0143 |
| customer_age | -0.0072 | 0.0072 |
| order_value_inr | 0.0032 | 0.0032 |


## Refund rate by group

### city_tier

| field | count | refunds | refund_rate |
| --- | --- | --- | --- |
| Metro | 3183 | 320 | 10.053 |
| Tier-2 | 817 | 107 | 13.097 |


### payment_mode

| field | count | refunds | refund_rate |
| --- | --- | --- | --- |
| Card | 743 | 80 | 10.767 |
| Cash on Delivery | 694 | 84 | 12.104 |
| UPI | 2157 | 217 | 10.06 |
| Wallet | 406 | 46 | 11.33 |


### weather

| field | count | refunds | refund_rate |
| --- | --- | --- | --- |
| Clear | 3230 | 314 | 9.721 |
| Rain | 770 | 113 | 14.675 |


The most skewed of the four columns is `order_value_inr`, because the generator deliberately injects eight very large order values and the right tail is long.
