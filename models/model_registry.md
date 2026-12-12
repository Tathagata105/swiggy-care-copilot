# Model registry

| Version | File | Training data | Model type | Key hyperparameters | Test ROC AUC | Test F1 | Date |
|---|---|---|---|---|---:|---:|---|
| v1 | model_v1.pkl | `data/processed/orders_model.csv` | Logistic regression baseline | `StandardScaler`, `class_weight=balanced`, `max_iter=2000` | 0.7973 | 0.3522 | 2026-12-13 |
| v2 | model_v2.pkl | `data/processed/orders_model.csv` | Tuned XGBoost champion | `n_estimators=250`, `max_depth=3`, `learning_rate=0.03`, `subsample=1.0` | 0.7689 | 0.3364 | 2026-12-13 |
