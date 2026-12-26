# Copyright 2026 the_louie
# AppDaemon app: monitor power sensor, detect run start, buffer first 15 min, predict program and finish time, log and notify.
# Assumes: one dishwasher, one power sensor entity; mTLS and gateway in place before enabling live stream (see docs/phase3-live-inference-security.md).

import csv
import sys
import time
from pathlib import Path

# Ensure project root is on path so we can import utilities.inference
_project_root = Path(__file__).resolve().parent.parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

import irisone_bus
import notification_policy as policy
import pandas as pd
from appdaemon.plugins.hass.hassapi import Hass

from utilities.inference.buffer import get_live_15_minute_buffer
from utilities.inference.config import MODEL_PATH
from utilities.inference.features import extract_live_features
from utilities.inference.model_loader import load_prediction_model
from utilities.inference.predict import predict_finish_time

# Defaults must match utilities/split-datafiles/config.py (STANDBY_THRESHOLD_WATTS, GAP_MINUTES) as single source of truth for run/standby semantics; overridable via app args.
DEFAULT_STANDBY_THRESHOLD_WATTS = 5.0
DEFAULT_GAP_MINUTES = 15
# Minimum minutes above threshold before we record run start (avoids false starts from brief spikes).
DEFAULT_MIN_ACTIVE_MINUTES = 1.0


class DishwasherMonitor(Hass):
    """
    Listens to a power sensor; detects run start (power > threshold); buffers first 15 minutes;
    runs feature extraction and model prediction; logs predicted program and estimated finish; optionally notifies.
    Model is loaded once at startup. Run state resets when power stays below threshold for GAP_MINUTES.
    Run start is confirmed only after power has been above threshold for min_active_minutes (hysteresis),
    so brief fluctuations do not split one run into multiple or create false run starts.
    """

    def initialize(self):
        self._run_start_time = None
        self._buffer = []
        self._predicted_this_run = False
        self._last_below_threshold = None
        self._first_above_threshold_at = None

        self._power_entity = self.args.get("power_entity")
        self._notify_service = self.args.get("notify_service")
        self._notification_channel = self.args.get("notification_channel", "appliance_alerts")
        self._standby_threshold = float(self.args.get("standby_threshold_watts", DEFAULT_STANDBY_THRESHOLD_WATTS))
        self._gap_minutes = float(self.args.get("gap_minutes", DEFAULT_GAP_MINUTES))
        self._min_active_minutes = float(self.args.get("min_active_minutes", DEFAULT_MIN_ACTIVE_MINUTES))
        _pred = str(self.args.get("prediction_log_path") or "").strip() or None
        _actual = str(self.args.get("actual_end_log_path") or "").strip() or None
        self._prediction_log_path = _pred
        self._actual_end_log_path = _actual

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

    def _on_power_change(self, entity, attribute, old_state, new_state, kwargs):
        if new_state is None or new_state in ("unknown", "unavailable"):
            return

        try:
            power = float(new_state)
        except (TypeError, ValueError):
            return

        now = self._now_ts()

        if power > self._standby_threshold:
            if self._last_below_threshold is not None:
                gap_elapsed = (now - self._last_below_threshold).total_seconds() / 60.0
                if gap_elapsed >= self._gap_minutes:
                    if self._run_start_time is not None and self._actual_end_log_path:
                        self._log_actual_end(self._run_start_time, self._last_below_threshold)
                    self._run_start_time = None
                    self._buffer = []
                    self._predicted_this_run = False
                    self._first_above_threshold_at = None

            self._last_below_threshold = None
            if self._first_above_threshold_at is None:
                self._first_above_threshold_at = now
            if self._run_start_time is None:
                active_elapsed = (now - self._first_above_threshold_at).total_seconds() / 60.0
                if active_elapsed >= self._min_active_minutes:
                    self._run_start_time = self._first_above_threshold_at
                    self._predicted_this_run = False
                    self.log("Run start detected (power above threshold for %.1f min).", self._min_active_minutes)

            self._buffer.append((now, power))

            if not self._predicted_this_run and self._run_start_time is not None:
                window_end = self._run_start_time + pd.Timedelta(minutes=15)
                if now >= window_end:
                    self.log("15-minute buffer ready; running prediction.")
                    self._run_prediction()
        else:
            if self._last_below_threshold is None:  # the pause is counted from its first reading
                self._last_below_threshold = now
            self._first_above_threshold_at = None
            if self._run_start_time is None:
                self._buffer = []
            elif not self._predicted_this_run:  # the training keeps the low readings of the first 15 minutes too
                self._buffer.append((now, power))

    def _now_ts(self) -> pd.Timestamp:
        return pd.Timestamp.now()

    def _write_prediction_log(self, run_start, label, duration_minutes, finish_ts, features_df):
        path = Path(self._prediction_log_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        write_header = not path.exists() or path.stat().st_size == 0
        row = {
            "run_start_time": run_start.strftime("%Y-%m-%d %H:%M:%S") if hasattr(run_start, "strftime") else str(run_start),
            "predicted_label": label,
            "duration_minutes": round(duration_minutes, 1),
            "predicted_finish_time": finish_ts.strftime("%Y-%m-%d %H:%M:%S") if hasattr(finish_ts, "strftime") else str(finish_ts),
            "max_power": features_df["max_power"].iloc[0] if "max_power" in features_df.columns else "",
            "mean_power": features_df["mean_power"].iloc[0] if "mean_power" in features_df.columns else "",
            "std_power": features_df["std_power"].iloc[0] if "std_power" in features_df.columns else "",
            "energy_sum": features_df["energy_sum"].iloc[0] if "energy_sum" in features_df.columns else "",
        }
        fieldnames = list(row.keys())
        try:
            with open(path, "a", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=fieldnames)
                if write_header:
                    w.writeheader()
                w.writerow(row)
        except OSError as e:
            self.log(f"Prediction log write failed: {e}", level="WARNING")

    def _log_actual_end(self, run_start, actual_end):
        path = Path(self._actual_end_log_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        write_header = not path.exists() or path.stat().st_size == 0
        run_str = run_start.strftime("%Y-%m-%d %H:%M:%S") if hasattr(run_start, "strftime") else str(run_start)
        end_str = actual_end.strftime("%Y-%m-%d %H:%M:%S") if hasattr(actual_end, "strftime") else str(actual_end)
        try:
            with open(path, "a", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                if write_header:
                    w.writerow(["run_start_time", "actual_end_time"])
                w.writerow([run_str, end_str])
        except OSError as e:
            self.log(f"Actual end log write failed: {e}", level="WARNING")

    def _notify(self, kind: str, message: str) -> None:
        """Send to the configured phone, unless its owner is known to be away.

        Every dishwasher message is NON_URGENT. Unknown presence sends.
        """
        target = irisone_bus.normalise_target(self._notify_service)
        try:
            in_home, _ = irisone_bus.presence_for_target(
                self.get_state(irisone_bus.DOMAIN), target, time.time())
        except Exception as e:
            self.log(f"[presence] lookup failed, sending anyway: {e}", level="WARNING")
            in_home = None
        send, reason = policy.should_notify(policy.NON_URGENT, in_home)
        try:
            self.fire_event(irisone_bus.GATE_EVENT, **irisone_bus.gate_event(
                self.name, kind, target, policy.NON_URGENT, send, reason))
        except Exception as e:  # the counter is evidence, not a dependency
            self.log(f"[presence] could not report gate decision: {e}", level="WARNING")
        if not send:
            self.log(f"[presence] dropped {self.name}/{kind} to {target}: {reason}")
            return
        # A channel of its own: the phone's default channel may be switched off, and
        # Android then throws the message away without a word.
        self.call_service(f"notify/{target}", message=message, data={
            "channel": self._notification_channel, "priority": "high", "ttl": 0})

    def _run_prediction(self):
        if not hasattr(self, "_model") or self._model is None or self._run_start_time is None:
            return

        # One try per run, also when it fails: this is called for every power reading.
        self._predicted_this_run = True
        try:
            live_df = get_live_15_minute_buffer(self._buffer, self._run_start_time, window_minutes=15)
            if live_df.empty:
                self.log("Buffer empty; skipping prediction.", level="WARNING")
                self._predicted_this_run = False  # nothing was tried, the next reading may
                return

            features_df = extract_live_features(live_df)
            predicted_label, estimated_finish = predict_finish_time(
                self._model, features_df, self._run_start_time
            )

            finish_str = estimated_finish.strftime("%Y-%m-%d %H:%M") if hasattr(estimated_finish, "strftime") else str(estimated_finish)
            self.log(f"Predicted program: {predicted_label}; estimated finish: {finish_str}.")

            duration_minutes = (estimated_finish - self._run_start_time).total_seconds() / 60.0
            if self._prediction_log_path:
                self._write_prediction_log(
                    self._run_start_time, predicted_label, duration_minutes, estimated_finish, features_df
                )

            if self._notify_service:
                try:
                    self._notify("program_predicted", f"Dishwasher: program {predicted_label}, finish ~{finish_str}")
                except Exception as e:
                    self.log(f"Notify failed: {e}", level="WARNING")
        except Exception as e:
            self.log(f"Prediction failed for this run: {e}", level="ERROR")
            if self._notify_service:
                try:
                    self._notify("prediction_failed", f"Dishwasher monitor: prediction failed: {e}")
                except Exception as notify_err:
                    self.log(f"Failure notify failed: {notify_err}", level="WARNING")
