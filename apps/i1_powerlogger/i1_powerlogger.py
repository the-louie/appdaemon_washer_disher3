# Copyright 2026 the_louie
# AppDaemon app: log power sensor state changes to CSV (timestamp;entity_id;state;old_power;new_power).
# One file per run; running = power > 1 W with 60-minute hysteresis; only log changes > 1 W.

from pathlib import Path
from datetime import datetime

from appdaemon.plugins.hass.hassapi import Hass


DEFAULT_THRESHOLD_WATTS = 1.0
DEFAULT_BELOW_THRESHOLD_MINUTES = 60


class PowerLogger(Hass):
    """
    Listens to a power sensor entity; logs state changes to CSV (one file per run).
    Running when power > threshold (default 1 W); run ends after 60 minutes below threshold.
    Log format: timestamp;entity_id;state;old_power;new_power (ISO 8601 timestamp, state from sensor or fallback).
    """

    def initialize(self):
        """Read app args (entity_id, log_dir, threshold, gap, state_entity_id); register listen_state."""
        self._entity_id = self.args.get("entity_id")
        if not self._entity_id:
            self.log("entity_id not set in app args; disabling.", level="WARNING")
            return

        self._log_dir = str(self.args.get("log_dir", "logs")).strip() or "logs"
        try:
            self._threshold_watts = float(self.args.get("threshold_watts", DEFAULT_THRESHOLD_WATTS))
        except (TypeError, ValueError):
            self.log("Invalid threshold_watts; using default %.1f", DEFAULT_THRESHOLD_WATTS, level="WARNING")
            self._threshold_watts = DEFAULT_THRESHOLD_WATTS
        try:
            self._gap_minutes = float(self.args.get("below_threshold_minutes", DEFAULT_BELOW_THRESHOLD_MINUTES))
        except (TypeError, ValueError):
            self.log("Invalid below_threshold_minutes; using default %d", DEFAULT_BELOW_THRESHOLD_MINUTES, level="WARNING")
            self._gap_minutes = DEFAULT_BELOW_THRESHOLD_MINUTES
        if self._threshold_watts <= 0:
            self.log("threshold_watts must be positive; using default %.1f", DEFAULT_THRESHOLD_WATTS, level="WARNING")
            self._threshold_watts = DEFAULT_THRESHOLD_WATTS
        if self._gap_minutes <= 0:
            self.log("below_threshold_minutes must be positive; using default %d", DEFAULT_BELOW_THRESHOLD_MINUTES, level="WARNING")
            self._gap_minutes = DEFAULT_BELOW_THRESHOLD_MINUTES
        self._state_entity_id = self.args.get("state_entity_id")

        self._last_below_threshold = None
        self._run_start_time = None
        self._current_file_path = None
        self._end_run_timer = None

        self.listen_state(self._on_power_change, self._entity_id)
        self.log("PowerLogger started for entity_id %s", self._entity_id)

    def _on_power_change(self, entity, attribute, old, new, kwargs):
        """AppDaemon listen_state callback: old/new are string values. Parse to float; update run state; log line when change > threshold and in a run."""
        # Cast new to float; catch ValueError for "unavailable"/"unknown"
        try:
            new_power = float(new) if new is not None else None
        except (TypeError, ValueError):
            self.log("Non-numeric new state ignored: %s", new, level="WARNING")
            return
        if new_power is None:
            self.log("Missing new state; ignoring event.", level="WARNING")
            return

        try:
            old_power = float(old) if old is not None else None
        except (TypeError, ValueError):
            self.log("Non-numeric old state ignored: %s", old, level="WARNING")
            return

        now = self._now_aware()
        above = new_power > self._threshold_watts

        if above:
            if self._end_run_timer is not None:
                self.cancel_timer(self._end_run_timer)
                self._end_run_timer = None
            if self._last_below_threshold is not None:
                gap_elapsed = (now - self._last_below_threshold).total_seconds() / 60.0
                if gap_elapsed >= self._gap_minutes:
                    self._end_run()
            self._last_below_threshold = None
            if self._run_start_time is None:
                self._start_run(now)
        else:
            self._last_below_threshold = now
            # 60 min hysteresis: schedule run end only when below threshold; cancelled if power goes back above.
            if self._run_start_time is not None and self._end_run_timer is None:
                self._end_run_timer = self.run_in(self._on_end_run_timer, self._gap_minutes * 60)

        # Log a line only when both powers valid, change > threshold, and we are in a run
        if old_power is None:
            return  # First callback: treat new_power as baseline, do not write a line
        if self._current_file_path is None:
            return
        if abs(new_power - old_power) <= self._threshold_watts:
            return
        state_str = self._get_state_string()
        ts = now.isoformat()
        line = f"{ts};{entity};{state_str};{old_power};{new_power}\n"
        try:
            path = Path(self._current_file_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "a", encoding="utf-8") as f:
                f.write(line)
        except OSError as e:
            self.log("Log write failed: %s", e, level="WARNING")

    def _on_end_run_timer(self, kwargs):
        """Called by run_in after 60 min below threshold; ends the current run."""
        self._end_run_timer = None
        self._end_run()

    def _now_aware(self):
        """Return timezone-aware now for ISO 8601 timestamps (avoids DST/cross-TZ ambiguity)."""
        return datetime.now().astimezone()

    def _start_run(self, now):
        """Transition to running: set run start time, create log dir, store current file path (no open handle)."""
        self._run_start_time = now
        log_dir = Path(self._log_dir)
        log_dir.mkdir(parents=True, exist_ok=True)
        self._current_file_path = str(self._get_run_log_path())
        self.log("New run started; logging to %s", self._current_file_path)

    def _end_run(self):
        """Clear run state and current file path; cancel any pending end-run timer."""
        self._current_file_path = None
        self._run_start_time = None
        if self._end_run_timer is not None:
            self.cancel_timer(self._end_run_timer)
            self._end_run_timer = None

    def _get_run_log_path(self):
        """Return Path for the current run's CSV (sanitized entity_id + run start timestamp)."""
        if self._run_start_time is None:
            return None
        sanitized = (self._entity_id or "").replace(".", "_")
        ts = self._run_start_time.astimezone().strftime("%Y%m%d_%H%M%S")
        return Path(self._log_dir) / f"{sanitized}_{ts}.csv"

    def _get_state_string(self):
        """Return state string for the log column (from state_entity_id or power entity state/attributes); fallback 'unavailable'."""
        raw = None
        if self._state_entity_id:
            raw = self.get_state(self._state_entity_id)
        if raw is None or str(raw) in ("unknown", "unavailable"):
            full = self.get_state(self._entity_id, attribute="all")
            if isinstance(full, dict):
                raw = full.get("state")
                if raw is None or str(raw) in ("unknown", "unavailable"):
                    attrs = full.get("attributes") or {}
                    for key in ("run_state", "state", "status"):
                        if key in attrs and attrs[key] is not None:
                            raw = attrs[key]
                            break
        if raw is not None and str(raw) not in ("unknown", "unavailable"):
            s = str(raw).replace("\n", " ").replace("\r", " ").replace(";", ",")
            return s if s else "unavailable"
        return "unavailable"
