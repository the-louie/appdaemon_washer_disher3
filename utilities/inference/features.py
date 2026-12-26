# Copyright 2026 the_louie
# Extract the same four features from a live buffer as used in Phase 1/2 training.

import pandas as pd

# Use same order and names as Phase 2 (utilities/train_model/train.py FEATURE_COLS).
from utilities.inference.config import FEATURE_COLS

COL_POWER = "power_usage"


def extract_live_features(live_df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute max_power, mean_power, std_power, energy_sum from power_usage in live_df.
    Returns a single-row DataFrame with columns FEATURE_COLS in training order; uses fillna(0) for robustness.
    Expects at least power_usage; buffer may be shorter than 15 minutes (uses all available data).
    Empty or all-NaN power_usage yields a row of zeros.
    """
    if live_df is None or live_df.empty:
        return pd.DataFrame({c: [0.0] for c in FEATURE_COLS}, columns=FEATURE_COLS)

    if COL_POWER not in live_df.columns:
        return pd.DataFrame({c: [0.0] for c in FEATURE_COLS}, columns=FEATURE_COLS)

    power = live_df[COL_POWER]
    row = {
        "max_power": float(power.max()) if pd.notna(power.max()) else 0.0,
        "mean_power": float(power.mean()) if pd.notna(power.mean()) else 0.0,
        "std_power": float(power.std()) if pd.notna(power.std()) else 0.0,
        "energy_sum": float(power.sum()) if pd.notna(power.sum()) else 0.0,
    }
    out = pd.DataFrame([row], columns=FEATURE_COLS)
    return out.fillna(0)
