# Copyright 2026 the_louie
# Process all Parquet files in a directory and write a single feature CSV.

from pathlib import Path
from typing import List, Optional

import pandas as pd

from load_label import load_parquet, duration_and_label
from features import extract_first_window_features


def process_one_file(
    filepath: Path,
    fast_max_mins: float,
    deep_clean_max_mins: float,
    window_minutes: float,
) -> Optional[dict]:
    """
    Load Parquet, compute label from full-run duration, extract features from first window_minutes.
    Returns one feature row (dict) or None on load/label failure. Label is derived from full run, not the window.
    """
    df = load_parquet(filepath)
    if df.empty:
        return None
    result = duration_and_label(df, fast_max_mins, deep_clean_max_mins)
    if result is None:
        return None
    _, label = result
    row = extract_first_window_features(
        df, label=label, source_file=filepath.name, window_minutes=window_minutes
    )
    return row


def process_directory_to_csv(
    input_dir: Path,
    output_csv_path: Path,
    fast_max_mins: float,
    deep_clean_max_mins: float,
    window_minutes: float = 15,
) -> None:
    """
    Glob *.parquet in input_dir (no recursive), process each file (load, label, extract features),
    collect non-None rows, build DataFrame, fillna(0), and write CSV with index=False.
    source_file is included for audit. Paths and thresholds are passed in; no hardcoded values.
    """
    input_dir = Path(input_dir)
    output_csv_path = Path(output_csv_path)
    rows: List[dict] = []
    for path in sorted(input_dir.glob("*.parquet")):
        if not path.is_file():
            continue
        row = process_one_file(
            path,
            fast_max_mins=fast_max_mins,
            deep_clean_max_mins=deep_clean_max_mins,
            window_minutes=window_minutes,
        )
        if row is not None:
            rows.append(row)
    COLUMNS = ["max_power", "mean_power", "std_power", "energy_sum", "label", "source_file"]
    if not rows:
        df = pd.DataFrame(columns=COLUMNS)
    else:
        df = pd.DataFrame(rows, columns=COLUMNS)
    df = df.fillna(0)
    output_csv_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_csv_path, index=False)
