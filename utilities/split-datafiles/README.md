# Split datafiles — Dishwasher run extraction

Pipeline that reads daily dishwasher log files, merges them into a continuous time series, detects run boundaries by power and gap thresholds, and exports each run to a Parquet file.

## Layout

- **Input:** Daily log files in the project `data/` directory, named `disher-YYYYMMDD.log`.
- **Output:** One Parquet file per detected run in `processed_runs/` (or the path set in `config.py`).

## Dependencies

Use a virtual environment and install:

- `pandas` (2.0+)
- `pyarrow` (14.0+)

See `requirements-dev.txt` for version constraints. Python 3.10+ is recommended.

## Running

Run from the project root or from `utilities/split-datafiles`. Paths in `config.py` are relative to the config file, so `data/` and `processed_runs/` resolve to the project directory either way. Example: `python utilities/split-datafiles/main.py` from project root, or `python main.py` from `utilities/split-datafiles`.

## Output schema

Each Parquet file contains at least:

- `timestamp`: datetime (timezone-naive)
- `power_usage`: float (Watts)

Rows are the full power series for that run, including low-power dips within the run.
