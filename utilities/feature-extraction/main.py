# Copyright 2026 the_louie
# Entry point: run feature extraction for train and verify directories using config paths and thresholds.

from batch import process_directory_to_csv
from config import (
    DEEP_CLEAN_MAX_MINS,
    FAST_MAX_MINS,
    TRAIN_DIR,
    TRAIN_FEATURES_CSV,
    VERIFY_DIR,
    VERIFY_FEATURES_CSV,
    WINDOW_MINUTES,
)


def main() -> None:
    process_directory_to_csv(
        TRAIN_DIR,
        TRAIN_FEATURES_CSV,
        fast_max_mins=FAST_MAX_MINS,
        deep_clean_max_mins=DEEP_CLEAN_MAX_MINS,
        window_minutes=WINDOW_MINUTES,
    )
    process_directory_to_csv(
        VERIFY_DIR,
        VERIFY_FEATURES_CSV,
        fast_max_mins=FAST_MAX_MINS,
        deep_clean_max_mins=DEEP_CLEAN_MAX_MINS,
        window_minutes=WINDOW_MINUTES,
    )


if __name__ == "__main__":
    main()
