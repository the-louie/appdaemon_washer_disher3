"""Record every run of the dishwasher and tag it by its length. Sends nothing to anybody.

Each change of power goes to a day file, `disher-YYYYMMDD.log`, in the format that
tag_runs.py reads. The tags are always worked out from the files, never from memory, so a
restart in the middle of a run loses only the readings of those seconds. Such a run gets
`whole: no`, as does a run where the plug was away for a while.

`run_tags.csv` gets one line for each finished run, and a line is never changed: it can be
corrected by hand. Delete the file to have it made again from the day files.

    dishwasher_recorder:
      module: dishwasher_recorder
      class: DishwasherRecorder
      power_entity: sensor.dishwasher_power
      data_dir: /conf/dishwasher
"""
import csv
import io
import os
import datetime as dt
import pathlib

import appdaemon.plugins.hass.hassapi as hass
import tag_runs

MAX_W = 10000
GAP = "---------- GAP -----------"
ALIVE = "alive"  # during a run: the recorder was here, so nothing is missing up to now
LOG_AGAIN_S = 3600
LOOK_EVERY_S = 300
KEYS = {"power_entity", "data_dir"}


def watts(value) -> float | None:
    """The reading, or None when there is none to trust."""
    try:
        power = float(value)
    except (TypeError, ValueError):
        return None
    return power if 0 <= power <= MAX_W else None  # also false for nan and inf


class DishwasherRecorder(hass.Hass):
    def initialize(self):
        missing = [k for k in sorted(KEYS) if not isinstance(self.args.get(k), str) or not self.args[k].strip()]
        if missing:
            raise ValueError(f"needs {', '.join(missing)}")
        self.entity = self.args["power_entity"]
        if not self.entity_exists(self.entity):
            raise ValueError(f"{self.entity} is not in Home Assistant")
        self.folder = pathlib.Path(self.args["data_dir"])
        self.folder.mkdir(parents=True, exist_ok=True)
        self.tags = self.folder / "run_tags.csv"
        self.power = None  # the last saved reading, None when the next one comes after a gap
        self.missed = False  # a reading was lost and no GAP line says so yet
        self.write_failed = self.tag_failed = False
        self.said = {}
        self.unfinished = True  # a run may have been going on at the restart
        self.write_gap()  # also when the plug is away just now: we don't know what we missed
        self.on_power(self.entity, "state", None, self.get_state(self.entity), {})
        self.listen_state(self.on_power, self.entity)
        self.run_every(self.look, "now+10", LOOK_EVERY_S)
        self.log(f"[REC001] recording {self.entity} to {self.folder}")

    def say(self, code, text, level):
        """At most once an hour for each code, so that something that comes and goes doesn't fill the log."""
        now = self.get_now()
        if code not in self.said or (now - self.said[code]).total_seconds() >= LOG_AGAIN_S:
            self.said[code] = now
            self.log(f"[{code}] {text}", level=level)

    def write_gap(self):
        self.missed = not self.write(GAP)
        return not self.missed

    def write(self, text):
        now = self.get_now()
        line = f"{now.isoformat(' ', 'seconds')} disher {text}\n".encode()
        try:
            with open(self.folder / f"disher-{now:%Y%m%d}.log", "a+b") as f:
                if f.seek(0, os.SEEK_END):
                    f.seek(-1, os.SEEK_END)
                    if f.read(1) != b"\n":  # the last line was cut off, by a full disk or a crash
                        line = b"\n" + line
                f.write(line)
            self.write_failed = False
            return True
        except OSError as err:
            if not self.write_failed:  # once, not at every reading
                self.say("REC002", f"can't write the reading: {err}", "ERROR")
            self.write_failed = True
            return False

    def on_power(self, entity, attribute, old, new, kwargs):
        power = watts(new)
        if power is None:
            if self.power is not None:
                self.write_gap()
            self.say("REC003", f"no reading from {self.entity}: {new}", "WARNING")
            self.power = None
            return
        power = round(power, 3) + 0.0  # so that it is read back: no -0.0 and no 1e-05
        if power == self.power:
            return
        if power > tag_runs.ON_W:
            self.unfinished = True
        if self.power is None and not self.write_gap():  # just started, or readings are missing
            return
        before = power if self.power is None else self.power
        saved = self.write(f"state: {'active' if power > tag_runs.ON_W else 'idle'} power: {before} -> {power}")
        self.power = power if saved else None
        self.missed = not saved

    def look(self, kwargs):
        """Tag the runs that have been over for long enough."""
        if not self.unfinished:
            return
        if self.missed:  # say so before anything is tagged, the machine may be off and silent by now
            if not self.write_gap():
                return
            self.on_power(self.entity, "state", None, self.get_state(self.entity), {})
        if self.power is not None:
            self.write(ALIVE)
        try:
            done = self.tagged_until()
            since = done.date() if done else None
            readings = tag_runs.read(self.folder, since)
            runs = tag_runs.tag(readings, tag_runs.read_gaps(self.folder, since))
            new = [r for r in runs if done is None or dt.datetime.fromisoformat(r["end"]) > done]
            # The power was on when we last heard: a later reading can still belong to the same run.
            on = bool(readings) and readings[-1][1] > tag_runs.ON_W
            wait = tag_runs.SILENT_S if on else tag_runs.PAUSE_MIN * 60
            over = self.get_now().astimezone(dt.UTC) - dt.timedelta(seconds=wait)
            finished = [r for r in new if dt.datetime.fromisoformat(r["end"]) <= over]
            self.append(finished)
        except (OSError, ValueError, TypeError, KeyError, csv.Error) as err:  # a file cut off or edited wrong
            if not self.tag_failed:  # once, not at every look
                self.log(f"[REC004] can't tag, look at {self.tags}: {err!r}", level="ERROR")
            self.tag_failed = True
            return
        self.tag_failed = False
        self.unfinished = len(finished) < len(new)
        for r in finished:
            self.log("[REC005] a run of {minutes} min from {start}: {kind}, whole: {whole}".format(**r))

    def tagged_until(self) -> dt.datetime | None:
        """When the last tagged run ended."""
        if not self.tags.exists():
            return None
        with open(self.tags, encoding="utf-8", newline="") as f:
            ends = [dt.datetime.fromisoformat(row["end"]) for row in csv.DictReader(f)]
        return max(ends, default=None)

    def append(self, rows):
        """The whole file is written anew and then put in place, so a full disk leaves the old one as it was."""
        if not rows:
            return
        old = self.tags.read_text(encoding="utf-8") if self.tags.exists() else ""
        out = io.StringIO()
        w = csv.DictWriter(out, tag_runs.FIELDS, lineterminator="\n")
        if not old.strip():
            old = ""
            w.writeheader()
        elif not old.endswith("\n"):  # some editors leave it out
            old += "\n"
        w.writerows(rows)
        new = self.tags.with_suffix(".new")
        with open(new, "w", encoding="utf-8") as f:
            f.write(old + out.getvalue())
        os.replace(new, self.tags)
