# Part B — segments and refund-risk modelling

## Segmentation

K-means was evaluated on the three customer-level measures after standardizing. K=3 is selected because it has the strongest silhouette (0.700) and represents the generator’s three clear profiles. Inertia always falls as K grows, so the elbow and silhouette together discourage splitting the same groups into extra clusters.

| k | inertia | silhouette |
| --- | --- | --- |
| 2 | 1473.633819 | 0.533694 |
| 3 | 465.906147 | 0.700049 |
| 4 | 362.447989 | 0.58247 |
| 5 | 305.30219 | 0.576987 |
| 6 | 260.356908 | 0.491843 |


Segment profile; customer table has one row per customer, refund rate is calculated at order level:

| segment | business_name | customers | orders | orders_last_90d | avg_order_value_inr | customer_tenure_days | refund_rate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | New / occasional | 366 | 675 | 2.3437 | 326.3985 | 61.7067 | 0.1141 |
| 1 | Frequent regulars | 412 | 2605 | 14.6637 | 278.5505 | 701.5839 | 0.099 |
| 2 | Premium diners | 270 | 720 | 5.3681 | 743.7986 | 499.3556 | 0.1278 |


## Split and baseline

| split | no_refund | refund |
| --- | --- | --- |
| train | 2858 | 342 |
| test | 715 | 85 |

Always predicting no refund has test accuracy 0.8938 (715/800). Accuracy is misleading here because the no-refund class dominates and this baseline misses every refund. A model can improve accuracy while still failing to find the rare orders care wants to inspect.

## Untuned and tuned test metrics

| model | test_precision | test_recall | test_F1 | test_ROC_AUC | CV ROC_AUC mean | CV std |
| --- | --- | --- | --- | --- | --- | --- |
| logistic | 0.25 | 0.7059 | 0.3692 | 0.7976 | 0.7634 | 0.0294 |
| forest | 1.0 | 0.1765 | 0.3 | 0.7412 | 0.7499 | 0.0178 |
| xgb | 0.7308 | 0.2235 | 0.3423 | 0.7481 | 0.7399 | 0.0161 |
| random_forest | 0.3434 | 0.4 | 0.3696 | 0.7754 | 0.7618 | — |
| xgboost | 0.8182 | 0.2118 | 0.3364 | 0.7689 | 0.7624 | — |


The training-to-cross-validation ROC AUC gaps for the three untuned models are: logistic 0.7928−0.7634=0.0294; forest 1.0000−0.7499=0.2501; XGBoost 0.9803−0.7399=0.2404. The forest and XGBoost gaps suggest overfitting, especially the forest.

Confusion matrices at the default 0.5 cutoff; rows are actual classes and columns are predicted classes:

**logistic**

| actual | predicted no refund | predicted refund |
| --- | --- | --- |
| no refund | 535 | 180 |
| refund | 25 | 60 |


**forest**

| actual | predicted no refund | predicted refund |
| --- | --- | --- |
| no refund | 715 | 0 |
| refund | 70 | 15 |


**xgb**

| actual | predicted no refund | predicted refund |
| --- | --- | --- |
| no refund | 708 | 7 |
| refund | 66 | 19 |


**random_forest**

| actual | predicted no refund | predicted refund |
| --- | --- | --- |
| no refund | 650 | 65 |
| refund | 51 | 34 |


**xgboost**

| actual | predicted no refund | predicted refund |
| --- | --- | --- |
| no refund | 711 | 4 |
| refund | 67 | 18 |


## Hyperparameter search

Both searches optimize ROC AUC, which evaluates ranking across thresholds and is less distorted by the positive class rate than accuracy. The grid evaluated 3×3=9 combinations with 5-fold CV; the randomized search evaluated 10 sampled configurations with 5-fold CV.

Grid best parameters: `{'max_depth': 8, 'n_estimators': 300}`; CV ROC AUC=0.7618.
Random search best parameters: `{'subsample': 1.0, 'n_estimators': 250, 'max_depth': 3, 'learning_rate': 0.03}`; CV ROC AUC=0.7624.
Champion: tuned xgboost because its CV ROC AUC (0.7624) is the highest among the two tuned candidates (random forest and XGBoost). Untuned models are reported separately and are not part of this champion selection.

## Threshold and cost

| threshold | tn | fp | fn | tp | precision | recall | f1 | cost_inr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.2 | 644 | 71 | 46 | 39 | 0.3545 | 0.4588 | 0.4 | 6585 |
| 0.3 | 695 | 20 | 56 | 29 | 0.5918 | 0.3412 | 0.4328 | 7020 |
| 0.4 | 707 | 8 | 61 | 24 | 0.75 | 0.2824 | 0.4103 | 7440 |
| 0.5 | 711 | 4 | 67 | 18 | 0.8182 | 0.2118 | 0.3364 | 8100 |


At each threshold, the cost is INR 15×FP + INR 120×FN. The lowest tested cost is INR 6,585 at threshold 0.20; `RISK_THRESHOLD` in `src/predict.py` is 0.20. This threshold choice uses the held-out test cost table as the assignment explicitly allows, so the estimate may be optimistic.

## Regularization and feature interpretation

With C=1, L2 has 0 exact zero coefficients; L1 with the `liblinear` solver has 7 exact zero coefficients and removes: `promised_eta_min, membership_level_code, cuisine_category_North Indian, payment_mode_Wallet, weather_Clear, distance_band_local, segment_1`.

Random forest out-of-bag score: 0.9022. Impurity ranks are useful for candidate explanation, but permutation uses ROC AUC on held-out examples and can reveal noise.

| feature | impurity_importance | permutation_ROC_AUC_mean |
| --- | --- | --- |
| delay_ratio | 0.11617 | 0.04444 |
| delay_min | 0.11277 | 0.02888 |
| actual_delivery_min | 0.09086 | -5e-05 |
| restaurant_rating | 0.06069 | 0.02516 |
| value_per_item | 0.05473 | -0.00141 |
| customer_tenure_days | 0.05162 | -0.00129 |
| order_value_inr | 0.05014 | -0.0065 |
| delivery_distance_km | 0.04858 | -0.01115 |
| avg_order_value_inr | 0.04776 | -0.00454 |
| promised_eta_min | 0.04509 | -0.01289 |


Delay ratio, absolute delay and actual delivery time make business sense because late orders can create dissatisfaction and refund requests. Several basket/customer fields have near-zero or negative permutation importance, so impurity ranks should not be read as proof that every listed feature carries signal.

Features whose permutation importance is zero or negative do not show reliable test-set ranking signal among these top impurity features: actual_delivery_min, value_per_item, customer_tenure_days, order_value_inr, delivery_distance_km, avg_order_value_inr, promised_eta_min.

## City-tier fairness at RISK_THRESHOLD


| group | n | actual_refunds | predicted_risky_rate | recall | precision |
| --- | --- | --- | --- | --- | --- |
| Metro | 634 | 67 | 0.123 | 0.4478 | 0.3846 |
| Tier-2 | 166 | 18 | 0.1928 | 0.5 | 0.2812 |

Absolute gaps: predicted-risk share 0.0697; recall 0.0522; precision 0.1034. These estimates remain indicative because Tier-2 has only 18 positive test orders. A concrete mitigation is to collect more adjudicated cases and check calibration and error rates by group; a human must review high-risk orders and any refund denial.
