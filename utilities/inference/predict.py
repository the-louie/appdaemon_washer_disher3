# Copyright 2026 the_louie
# Predict program label and estimated finish time from live features and run start time.

import logging
from typing import Any, Tuple

import pandas as pd

from utilities.inference.config import DEFAULT_DURATION_MINUTES, PROGRAM_DURATION_MINUTES

LOG = logging.getLogger(__name__)


def predict_finish_time(
    model: Any,
    live_features: pd.DataFrame,
    run_start_time: pd.Timestamp,
) -> Tuple[str, pd.Timestamp]:
    """
    Predict program label from live_features, look up duration, compute estimated_finish = run_start_time + duration.
    Returns (predicted_label, estimated_finish). Uses DEFAULT_DURATION_MINUTES and logs when label is unknown.
    Timestamps are timezone-naive (system local); estimated_finish is suitable for local display and notifications.
    """
    pred = model.predict(live_features)
    predicted_label = str(pred[0]) if pred.size else "unknown"

    duration_minutes = PROGRAM_DURATION_MINUTES.get(predicted_label, DEFAULT_DURATION_MINUTES)
    if predicted_label not in PROGRAM_DURATION_MINUTES:
        LOG.warning("Unknown program label %r; using default duration %s minutes", predicted_label, DEFAULT_DURATION_MINUTES)

    if not isinstance(run_start_time, pd.Timestamp):
        run_start_time = pd.Timestamp(run_start_time)

    estimated_finish = run_start_time + pd.Timedelta(minutes=duration_minutes)
    return (predicted_label, estimated_finish)
