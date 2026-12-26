"""Find the dishwasher's runs in the raw power log and tag each one by how long it took.

    python3 tag_runs.py ../../data/raw > ../../data/run_tags.csv

A run is all power above ON_W where no pause is as long as PAUSE_MIN. The normal programme is
silent for 15 to 20 minutes before its last phase, so a shorter limit (the split-datafiles step
uses 15) cuts it in two, and both halves then look like a short run. No other pause inside a
run is over 10 minutes, and runs are hours apart, so 30 is safe on both sides.

Needs nothing but Python, so that it can run inside AppDaemon.
"""
import csv
import datetime as dt
import pathlib
import re
import sys

TIME = r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d(?:[+-]\d\d:\d\d)?) (\S+) "
LINE = re.compile(TIME + r"state: \w+ power: \S+ -> (\d+(?:\.\d+)?)$")
GAP = re.compile(TIME + r"-+ GAP -+$")  # readings are missing since the line before this one
ANY = re.compile(TIME)
NAMES = ("Diskmaskinen", "disher")
FIELDS = ["start", "end", "minutes", "kind", "whole"]
ON_W, HEAT_W = 5.0, 1000.0
PAUSE_MIN = 30
SILENT_S = 2700  # no reading for this long while the power was on: the plug hangs. 29 min is the longest seen
SPLIT_MIN = 10  # heating again after so long without power: a new run, or a door left open
# Minutes from the first to the last power, a wide margin around about 1 h, 2 h and 4 h.
KINDS = {"short": (45, 90), "normal": (100, 165), "eco": (200, 280)}


def read(folder, since: dt.date | None = None, pattern=LINE) -> list:
    """(time, watts) for the dishwasher, in order, from the day files of `since` and later."""
    first = f"disher-{since:%Y%m%d}.log" if since else ""
    out = []
    for path in sorted(pathlib.Path(folder).glob("disher-*.log")):
        if path.name < first:
            continue
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            m = pattern.match(line)
            if m and m[2] in NAMES:
                out.append((dt.datetime.fromisoformat(m[1]), float(m[3]) if pattern is LINE else 0.0))
    return sorted(out, key=lambda r: r[0])


def read_gaps(folder, since: dt.date | None = None) -> list:
    """[(from, to)] when readings may be missing: from the line before each GAP to the GAP."""
    gaps = {at for at, _ in read(folder, since, GAP)}
    lines = sorted({at for at, _ in read(folder, since, ANY)})
    return [(lines[i - 1] if i else at, at) for i, at in enumerate(lines) if at in gaps]


def runs(readings: list) -> list:
    """[(start, end, highest watts, cut)]. A reading holds until the next one.

    `cut`: it may not be one whole run. The readings stopped while the machine was working, it began
    when they came back, or it heated again after a long pause (two runs, or the door was open).
    """
    out, hung, paused = [], False, False
    for i, (at, watts) in enumerate(readings):
        if watts <= ON_W:
            continue
        end = readings[i + 1][0] if i + 1 < len(readings) else None
        stops = end is None or (end - at).total_seconds() >= SILENT_S
        if stops:
            end = at
        pause = (at - out[-1][1]).total_seconds() if out else None
        if pause is not None and pause < PAUSE_MIN * 60:
            start, _, highest, cut = out[-1]
            paused = paused or pause >= SPLIT_MIN * 60
            out[-1] = (start, end, max(highest, watts), cut or stops or (paused and watts >= HEAT_W))
        else:
            out.append((at, end, watts, stops or hung))
            paused = False
        hung = stops
    return out


def kind(minutes: float, highest: float) -> str:
    """short, normal, eco, "none" when the length fits no programme, "no heat" when no water was heated."""
    if highest < HEAT_W:
        return "no heat"
    return next((k for k, (low, high) in KINDS.items() if low <= minutes <= high), "none")


def tag(readings: list, gaps=()) -> list:
    """One row for each run. `whole` is "no" when a part of the run may be missing."""
    near = dt.timedelta(minutes=PAUSE_MIN)  # half a run ends just before a gap, or begins just after one
    out = []
    for start, end, highest, cut in runs(readings):
        whole = not cut and not any(a < end + near and b > start - near for a, b in gaps)
        minutes = (end - start).total_seconds() / 60
        out.append({"start": start.isoformat(" "), "end": end.isoformat(" "), "minutes": round(minutes, 1),
                    "kind": kind(minutes, highest), "whole": "yes" if whole else "no"})
    return out


def main(argv) -> int:
    rows = tag(read(argv[1]), read_gaps(argv[1]))
    if not rows:
        print(f"no dishwasher readings in {argv[1]}", file=sys.stderr)
        return 1
    w = csv.DictWriter(sys.stdout, FIELDS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
