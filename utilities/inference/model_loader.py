# Copyright 2026 the_louie
# Load the trained dishwasher classifier from disk for live inference.

from pathlib import Path
from typing import Any

import joblib


def load_prediction_model(model_path: Path) -> Any:
    """
    Load the trained model from a joblib file. Raises clear errors if the file is missing or invalid.
    Does not run any terminal commands. Returns the model object (e.g. RandomForestClassifier).
    """
    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(f"Model file not found: {path}")
    if not path.is_file():
        raise ValueError(f"Model path is not a file: {path}")
    try:
        model = joblib.load(path)
    except Exception as e:
        raise ValueError(f"Invalid or corrupted model artifact at {path}: {e}") from e
    return model
