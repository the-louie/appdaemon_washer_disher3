# Copyright 2026 the_louie
# Parses disher-YYYYMMDD.log lines into timestamp and power_usage; filters by device label.

import re
import logging
from pathlib import Path

import pandas as pd

from config import DISHWASHER_LABELS

LOG = logging.getLogger(__name__)

# Line format: YYYY-MM-DD HH:MM:SS <label> state: idle|running power: <old> -> <new>
# We use the "new" power value as power_usage at that timestamp.
_POWER_LINE = re.compile(
    r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) (\S+) state: (idle|running) power: ([\d.]+) -> ([\d.]+)$"
)


def parse_log_lines(lines, dishwasher_labels=None):
    """
    Parse log lines into rows with timestamp and power_usage. Keeps only dishwasher device lines.
    Non-power lines (e.g. ---------- STOP -----------) are skipped. Malformed lines are skipped and logged.

    Args:
        lines: Iterable of strings (log lines).
        dishwasher_labels: Set of labels to keep; default from config.

    Returns:
        DataFrame with columns: timestamp (datetime64[ns]), power_usage (float), optionally state, device_label.
    """
    if dishwasher_labels is None:
        dishwasher_labels = DISHWASHER_LABELS
    rows = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        m = _POWER_LINE.match(line)
        if not m:
            continue
        ts_str, label, state, _old, new_power = m.groups()
        if label not in dishwasher_labels:
            continue
        try:
            ts = pd.to_datetime(ts_str, format="%Y-%m-%d %H:%M:%S")
            power = float(new_power)
        except (ValueError, TypeError) as e:
            LOG.debug("Skip line %r: %s", line[:80], e)
            continue
        rows.append({"timestamp": ts, "power_usage": power, "state": state, "device_label": label})
    if not rows:
        return pd.DataFrame(columns=["timestamp", "power_usage", "state", "device_label"])
    return pd.DataFrame(rows)


def parse_log_file(filepath, dishwasher_labels=None):
    """
    Read a log file and return a DataFrame of dishwasher power rows.
    """
    path = Path(filepath)
    if not path.exists():
        return pd.DataFrame(columns=["timestamp", "power_usage", "state", "device_label"])
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return parse_log_lines(f, dishwasher_labels=dishwasher_labels)


def list_log_files(data_directory, pattern="disher-*.log"):
    """
    Discover log files in data_directory matching pattern, sorted by date from filename.

    Returns:
        List of Paths, chronologically ordered. Handles missing dates; duplicate dates keep both.
    """
    data_path = Path(data_directory)
    if not data_path.is_dir():
        return []
    files = list(data_path.glob(pattern))
    # Sort by date from filename (disher-YYYYMMDD.log), then by path for deterministic order when dates tie
    def sort_key(p):
        try:
            stem = p.stem  # disher-YYYYMMDD
            date_part = stem.split("-", 1)[-1]
            return (date_part, str(p))
        except (IndexError, AttributeError):
            return ("", str(p))

    files.sort(key=sort_key)
    return files
