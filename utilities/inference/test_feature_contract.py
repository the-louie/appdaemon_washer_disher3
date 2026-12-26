# Copyright 2026 the_louie
# Checks that extract_live_features output matches Phase 2 training feature contract (names, order, no extra columns).

import sys
from pathlib import Path

import pandas as pd

# The project root, so that utilities.inference is found when this is run as a script
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from utilities.inference.config import FEATURE_COLS
from utilities.inference.features import extract_live_features


def test_feature_contract():
    """Assert extract_live_features returns exactly FEATURE_COLS in order, no extra columns."""
    # Empty buffer
    out_empty = extract_live_features(pd.DataFrame())
    assert list(out_empty.columns) == FEATURE_COLS, f"Expected columns {FEATURE_COLS}, got {list(out_empty.columns)}"
    assert len(out_empty) == 1
    assert out_empty.shape[1] == len(FEATURE_COLS)

    # All-NaN power_usage
    df_nan = pd.DataFrame({"power_usage": [float("nan"), float("nan")]})
    out_nan = extract_live_features(df_nan)
    assert list(out_nan.columns) == FEATURE_COLS
    assert len(out_nan) == 1

    # Normal buffer
    df = pd.DataFrame({"power_usage": [10.0, 20.0, 15.0], "timestamp": pd.date_range("2026-01-01", periods=3, freq="5min")})
    out = extract_live_features(df)
    assert list(out.columns) == FEATURE_COLS, f"Expected columns {FEATURE_COLS}, got {list(out.columns)}"
    assert len(out) == 1
    assert out["max_power"].iloc[0] == 20.0
    assert out["mean_power"].iloc[0] == 15.0
    assert out["energy_sum"].iloc[0] == 45.0


if __name__ == "__main__":
    test_feature_contract()
    print("Feature contract check passed.")
