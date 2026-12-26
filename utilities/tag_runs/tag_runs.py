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

LINE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) (\S+) state: \w+ power: \S+ -> ([\d.]+)")
NAMES = ("Diskmaskinen", "disher")
ON_W, HEAT_W = 5.0, 1000.0
PAUSE_MIN = 30
SILENT_S = 1800  # no reading for this long while the power was on: the logger was away
# Minutes from the first to the last power, a wide margin around about 1 h, 2 h and 4 h.
KINDS = {"short": (45, 90), "normal": (100, 165), "eco": (200, 280)}


def read(folder) -> list:
    """(time, watts) for the dishwasher, in order."""
    out = []
    for path in sorted(pathlib.Path(folder).glob("disher-*.log")):
        for line in path.read_text(errors="replace").splitlines():
            m = LINE.match(line)
            if m and m[2] in NAMES:
                out.append((dt.datetime.fromisoformat(m[1]), float(m[3])))
    return sorted(out)


def runs(readings: list) -> list:
    """[(start, end, highest watts)]. A reading holds until the next one."""
    out = []
    for i, (at, watts) in enumerate(readings):
        if watts <= ON_W:
            continue
        end = readings[i + 1][0] if i + 1 < len(readings) else at
        if (end - at).total_seconds() > SILENT_S:
            end = at
        if out and (at - out[-1][1]).total_seconds() < PAUSE_MIN * 60:
            out[-1] = (out[-1][0], end, max(out[-1][2], watts))
        else:
            out.append((at, end, watts))
    return out


def kind(minutes: float, highest: float) -> str:
    """short, normal, eco, "none" when the length fits no programme, "no heat" when no water was heated."""
    if highest < HEAT_W:
        return "no heat"
    return next((k for k, (low, high) in KINDS.items() if low <= minutes <= high), "none")


def tag(readings: list) -> list:
    out = []
    for start, end, highest in runs(readings):
        minutes = (end - start).total_seconds() / 60
        out.append({"start": start.isoformat(" "), "end": end.isoformat(" "), "minutes": round(minutes, 1), "kind": kind(minutes, highest)})
    return out


def main(argv) -> int:
    rows = tag(read(argv[1]))
    if not rows:
        print(f"no dishwasher readings in {argv[1]}", file=sys.stderr)
        return 1
    w = csv.DictWriter(sys.stdout, ["start", "end", "minutes", "kind"], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
