"""Which programme is the dishwasher running? Told from when it heats its water in the first 30 minutes.

    known = load("../../data/heating.csv")
    guess(heating(readings, start), known)  ->  ("normal", 136), or (None, None) for "don't know"

A new run is compared with every known one, minute by minute: how long do they differ in heating?
The answer is the kind of those that differ at most NEAR_MIN, when there are at least ENOUGH of them
and all are of the same kind. Everything else is "don't know", also a programme never seen before.

NEAR_MIN is set from the 228 runs before May 2026. They fall into four groups (one short programme and
three normal ones, each with its own heating times). Inside a group a run has another one within
2 minutes; between two groups it is never under 5.

Needs nothing but Python, so that it can run inside AppDaemon.
"""
import csv
import datetime as dt
import statistics

LOOK_MIN, STEP_MIN = 30, 0.25
HEAT_W = 1000.0
NEAR_MIN = 3.0
ENOUGH = 3


def heating(readings: list, start: dt.datetime) -> str:
    """"1" for each quarter of a minute when the water was heated, else "0". A reading holds until the next one."""
    out, i, watts = "", 0, 0.0
    for step in range(int(LOOK_MIN / STEP_MIN)):
        at = start + dt.timedelta(minutes=(step + 0.5) * STEP_MIN)
        while i < len(readings) and readings[i][0] <= at:
            watts = readings[i][1]
            i += 1
        out += "1" if watts >= HEAT_W else "0"
    return out


def differ(a: str, b: str) -> float:
    """For how many minutes one heats and the other doesn't."""
    return sum(x != y for x, y in zip(a, b, strict=True)) * STEP_MIN


def guess(pattern: str, known: list) -> tuple:
    """(kind, minutes from start to finished), both None for "don't know". The minutes can be None alone."""
    near = [k for k in known if differ(pattern, k["heating"]) <= NEAR_MIN]
    if len(near) < ENOUGH or len({k["kind"] for k in near}) != 1:
        return None, None
    ends = [float(k["minutes"]) for k in near if k["minutes"]]
    return near[0]["kind"], round(statistics.median(ends)) if len(ends) >= ENOUGH else None


def load(path) -> list:
    """Known runs: kind, minutes (empty when the end wasn't seen) and heating. No dates: they tell when somebody is home."""
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))
