# Copyright 2026 the_louie
# AppDaemon app: monitor power sensor, detect run start, buffer first 15 min, predict program and finish time, log and notify.
# Assumes: one dishwasher, one power sensor entity; mTLS and gateway in place before enabling live stream (see docs/phase3-live-inference-security.md).

import sys
from pathlib import Path

# Ensure project root is on path so we can import utilities.inference
_project_root = Path(__file__).resolve().parent.parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

import pandas as pd
from appdaemon.plugins.hass.hassapi import Hass

from utilities.inference.buffer import get_live_15_minute_buffer
from utilities.inference.config import MODEL_PATH
from utilities.inference.features import extract_live_features
from utilities.inference.model_loader import load_prediction_model
from utilities.inference.predict import predict_finish_time

# Defaults aligned with utilities/split-datafiles/config.py; overridable via app args.
DEFAULT_STANDBY_THRESHOLD_WATTS = 5.0
DEFAULT_GAP_MINUTES = 15


class DishwasherMonitor(Hass):
    """
    Listens to a power sensor; detects run start (power > threshold); buffers first 15 minutes;
    runs feature extraction and model prediction; logs predicted program and estimated finish; optionally notifies.
    Model is loaded once at startup. Run state resets when power stays below threshold for GAP_MINUTES.
    """

    def initialize(self):
        self._run_start_time = None
        self._buffer = []
        self._predicted_this_run = False
        self._last_below_threshold = None

        self._power_entity = self.args.get("power_entity")
        self._notify_service = self.args.get("notify_service")
        self._standby_threshold = float(self.args.get("standby_threshold_watts", DEFAULT_STANDBY_THRESHOLD_WATTS))
        self._gap_minutes = float(self.args.get("gap_minutes", DEFAULT_GAP_MINUTES))

        if not self._power_entity:
            self.log("power_entity not set in app args; disabling.", level="WARNING")
            return

        try:
            self._model = load_prediction_model(MODEL_PATH)
        except Exception as e:
            self.log(f"Failed to load model from {MODEL_PATH}: {e}", level="ERROR")
            return

        self.listen_state(self._on_power_change, self._power_entity)
        self.log("Dishwasher program monitor started; listening for run start and 15-min buffer.")

    def _on_power_change(self, entity, attribute, old_state, new_state):
        if new_state is None or new_state.state in ("unknown", "unavailable"):
            return

        try:
            power = float(new_state.state)
        except (TypeError, ValueError):
            return

        now = self._now_ts()

        if power > self._standby_threshold:
            if self._last_below_threshold is not None:
                gap_elapsed = (now - self._last_below_threshold).total_seconds() / 60.0
                if gap_elapsed >= self._gap_minutes:
                    self._run_start_time = None
                    self._buffer = []
                    self._predicted_this_run = False

            self._last_below_threshold = None
            if self._run_start_time is None:
                self._run_start_time = now
                self._buffer = []
                self._predicted_this_run = False
                self.log("Run start detected (power above threshold).")

            self._buffer.append((now, power))

            if not self._predicted_this_run:
                window_end = self._run_start_time + pd.Timedelta(minutes=15)
                if now >= window_end:
                    self.log("15-minute buffer ready; running prediction.")
                    self._run_prediction()
        else:
            self._last_below_threshold = now

    def _now_ts(self) -> pd.Timestamp:
        return pd.Timestamp.now()

    def _run_prediction(self):
        if not hasattr(self, "_model") or self._model is None or self._run_start_time is None:
            return

        try:
            live_df = get_live_15_minute_buffer(self._buffer, self._run_start_time, window_minutes=15)
            if live_df.empty:
                self.log("Buffer empty; skipping prediction.", level="WARNING")
                return

            features_df = extract_live_features(live_df)
            predicted_label, estimated_finish = predict_finish_time(
                self._model, features_df, self._run_start_time
            )

            self._predicted_this_run = True
            self.log(f"Predicted program: {predicted_label}; estimated finish: {estimated_finish}.")

            if self._notify_service:
                try:
                    self.call_service(
                        self._notify_service,
                        message=f"Dishwasher: program {predicted_label}, finish ~{estimated_finish}",
                    )
                except Exception as e:
                    self.log(f"Notify failed: {e}", level="WARNING")
        except Exception as e:
            self.log(f"Prediction failed for this run: {e}", level="ERROR")
