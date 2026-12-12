# Model registry

| Version | File | Training data | Model type | Key hyperparameters | Test ROC AUC | Test F1 | Date |
|---|---|---|---|---|---:|---:|---|
| v1 | model_v1.pkl | data/processed/orders_model.csv | logistic baseline | StandardScaler + LogisticRegression(class_weight=balanced, max_iter=2000) | 0.7976 | 0.3692 | 2026-12-13 |
| v2 | model_v2.pkl | data/processed/orders_model.csv | tuned xgboost | {"learning_rate": 0.03, "max_depth": 3, "n_estimators": 250, "subsample": 1.0} | 0.7689 | 0.3364 | 2026-12-13 |
