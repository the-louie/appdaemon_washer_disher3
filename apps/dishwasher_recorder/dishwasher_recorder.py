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
import datetime as dt
import pathlib

import appdaemon.plugins.hass.hassapi as hass
import tag_runs

MAX_W = 10000
GAP = "---------- GAP -----------"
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
        self.write_failed = self.tag_failed = False
        self.unfinished = True  # a run may have been going on at the restart
        self.on_power(self.entity, "state", None, self.get_state(self.entity), {})
        self.listen_state(self.on_power, self.entity)
        self.run_every(self.look, "now+10", LOOK_EVERY_S)
        self.log(f"[REC001] recording {self.entity} to {self.folder}")

    def write(self, text):
        now = self.get_now()
        try:
            with open(self.folder / f"disher-{now:%Y%m%d}.log", "a", encoding="utf-8") as f:
                f.write(f"{now.isoformat(' ', 'seconds')} disher {text}\n")
            self.write_failed = False
            return True
        except OSError as err:
            if not self.write_failed:  # once, not at every reading
                self.log(f"[REC002] can't write the reading: {err}", level="ERROR")
            self.write_failed = True
            return False

    def on_power(self, entity, attribute, old, new, kwargs):
        power = watts(new)
        if power is None:
            if self.power is not None:
                self.write(GAP)
                self.log(f"[REC003] no reading from {self.entity}: {new}", level="WARNING")
            self.power = None
            return
        if power == self.power:
            return
        if self.power is None:  # just started, or readings are missing
            self.write(GAP)
        before = power if self.power is None else self.power
        saved = self.write(f"state: {'active' if power > tag_runs.ON_W else 'idle'} power: {before} -> {power}")
        self.power = power if saved else None
        if power > tag_runs.ON_W:
            self.unfinished = True

    def look(self, kwargs):
        """Tag the runs that have been over for long enough."""
        if not self.unfinished:
            return
        try:
            done = self.tagged_until()
            since = done.date() if done else None
            runs = tag_runs.tag(tag_runs.read(self.folder, since), tag_runs.read_gaps(self.folder, since))
            new = [r for r in runs if done is None or dt.datetime.fromisoformat(r["end"]) > done]
            over = self.get_now() - dt.timedelta(minutes=tag_runs.PAUSE_MIN)
            finished = [r for r in new if dt.datetime.fromisoformat(r["end"]) <= over]
            self.append(finished)
        except (OSError, ValueError, TypeError, KeyError) as err:  # a file cut off or edited wrong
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
        if not rows:
            return
        new = not self.tags.exists()
        with open(self.tags, "a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, tag_runs.FIELDS, lineterminator="\n")
            if new:
                w.writeheader()
            w.writerows(rows)
