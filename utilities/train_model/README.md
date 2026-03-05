# Phase 2: Train and evaluate dishwasher program classifier

Copyright 2026 the_louie

Loads `train_features.csv` and `verify_features.csv` (from Phase 1), trains a Random Forest classifier, prints verification accuracy and per-class report, and saves the model to `models/dishwasher_rf_model.joblib` for Phase 3 inference.

The script lives in `utilities/train_model/` (dedicated directory for future Phase 3 inference rather than alongside split-datafiles).

## Paths

Configured in `config.py`: `TRAIN_FEATURES_CSV`, `VERIFY_FEATURES_CSV` (same as Phase 1 output), `MODELS_DIRECTORY`, `MODEL_FILENAME`.

## Running

From project root: `python utilities/train_model/train.py`

## Evaluation only

To evaluate the saved model on the verification set without retraining, run `python utilities/train_model/evaluate_verify.py` from project root. The script loads the model and `data/verify_features.csv`, predicts, and prints accuracy, confusion matrix, and classification report (TP/FP/FN distribution per label).

## Phase 3 contract

The saved `.joblib` model is loadable with `joblib.load()`. At inference time, pass feature vectors with **exactly these four features in this order**: `max_power`, `mean_power`, `std_power`, `energy_sum` (same as Phase 1). Do not pass raw logs or a different feature set.
