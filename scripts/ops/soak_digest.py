#!/usr/bin/env python3
"""Judge the raw series of the team folder soak against the thresholds of the report.

The thresholds live as constants below, and every one of them carries the place
it is written down: docs/measurements/2026-12-dauerlauf-teamfolders/README.md,
section "Schwellen". They are fixed BEFORE the run (owner decision, E-47-05);
this file only applies them. A number whose threshold is chosen after the run
would be worthless, so changing a constant here without changing the report is
the drift this header asks a reviewer to refuse.

Input is the directory scripts/ops/teamfolder_soak.sh wrote: log-lines.txt,
tombstones.csv, net-io.csv, rss-backend.csv. Output is one line per threshold,
"met" or "missed" with the measured number, and the exit code is 0 only when
every threshold of the chosen phase is met.

Usage: soak_digest.py <directory> [options]
  --phase window|heal     which block of thresholds to judge (window)
  --window-start ISO      begin of the 24 h window, %Y-%m-%dT%H:%M:%SZ
                          (default: first timestamp of the data)
  --planned-deletes N     real deletions the change plan announces (0)
  --planned-indexed N     re-extractions the change plan announces (0)
  --mounts N              team folder mounts on the shared storage (10)
  --change-rounds N       rounds that carry planned changes, excluded from the
                          per round network threshold (0)
  --heal-budget N         upper bound of indexed during the healing phase,
                          counted at the switch (required for --phase heal)
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from itertools import pairwise
from pathlib import Path

REPORT = "docs/measurements/2026-12-dauerlauf-teamfolders/README.md"

# Threshold constants. Source of each value: REPORT, table "Schwellen".
MISSING_BEYOND_PLAN = 0  # REPORT: missing without a real deletion is 0 per round
TOMBSTONE_GROWTH_BEYOND_PLAN = 0  # REPORT: tombstone growth equals the real deletions
INDEXED_BEYOND_PLAN = 0  # REPORT: indexed at rest is 0 apart from real changes
UNCHANGED_MIN = 1  # REPORT: unchanged > 0 for every shared mount in every round
NET_RX_ROUND_MB = 5  # REPORT: network RX per quiet round stays under a few MB
WRITE_RATE_KBS = 10  # REPORT: mean write rate stays under 10 KB/s
STATE_DB_GROWTH_PCT = 5  # REPORT: state.db does not grow without changes
RSS_GROWTH_PCT = 5  # REPORT: anon at the end vs one hour after the start, under 5 percent
CHECKED_BEYOND_PLAN = 0  # REPORT: doc-keys calls (checked) at rest are 0

MB = 1024 * 1024
HOUR = 3600

ROUND_RE = re.compile(
    r"reconcile round \w+, mounts=(?P<mounts>\d+) .*?unchanged=(?P<unchanged>\d+) "
    r"stale=(?P<stale>\d+) missing=(?P<missing>\d+) given_up=(?P<given_up>\d+) "
    r"checked=(?P<checked>\d+)"
)
MOUNT_RE = re.compile(
    r"reconcile mount done, storage=\d+ root=(?P<root>\d+) seen=\d+ "
    r"unchanged=(?P<unchanged>\d+) stale=(?P<stale>\d+) missing=\d+ checked=\d+"
)
PASS_RE = re.compile(r"pass finished, claimed=\d+ indexed=(?P<indexed>\d+)")


@dataclass
class Round:
    stamp: int
    missing: int
    stale: int
    given_up: int
    checked: int
    mounts_unchanged: int  # mount done lines of this round with unchanged > 0


@dataclass
class Verdict:
    name: str
    met: bool
    detail: str

    def line(self) -> str:
        word = "met" if self.met else "missed"
        return f"{self.name}: {word} ({self.detail})"


def docker_stamp(token: str) -> int:
    """Epoch second of a docker --timestamps token (RFC 3339, nanoseconds, Z)."""
    head = token[:19]
    return int(datetime.strptime(head, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=UTC).timestamp())


def read_log(path: Path) -> tuple[list[Round], list[tuple[int, int]]]:
    """The rounds and the (stamp, indexed) of every pass line, in file order.

    A round line closes the mount done lines that came before it since the
    previous round line, which is the order the backend writes them in.
    """
    rounds: list[Round] = []
    passes: list[tuple[int, int]] = []
    open_mounts = 0
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = raw.split(" ", 1)
        if len(parts) != 2:
            continue
        try:
            stamp = docker_stamp(parts[0])
        except ValueError:
            continue
        rest = parts[1]
        if found := MOUNT_RE.search(rest):
            if int(found.group("unchanged")) > 0:
                open_mounts += 1
            continue
        if found := ROUND_RE.search(rest):
            rounds.append(
                Round(
                    stamp=stamp,
                    missing=int(found.group("missing")),
                    stale=int(found.group("stale")),
                    given_up=int(found.group("given_up")),
                    checked=int(found.group("checked")),
                    mounts_unchanged=open_mounts,
                )
            )
            open_mounts = 0
            continue
        if found := PASS_RE.search(rest):
            passes.append((stamp, int(found.group("indexed"))))
    return rounds, passes


def read_csv(path: Path, columns: int) -> list[tuple[int, ...]]:
    rows: list[tuple[int, ...]] = []
    if not path.is_file():
        return rows
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        fields = raw.split(",")
        if len(fields) != columns:
            continue
        try:
            rows.append(tuple(int(field) for field in fields))
        except ValueError:
            continue
    return rows


def read_rss(path: Path) -> list[tuple[int, int]]:
    """(stamp, anon) out of the rss_sampler.sh series."""
    rows: list[tuple[int, int]] = []
    if not path.is_file():
        return rows
    prefix = "findling-rss "
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not raw.startswith(prefix):
            continue
        rest = raw[len(prefix) :]
        if rest.startswith(("timestamp", "summary")):
            continue
        fields = rest.split(",")
        if len(fields) < 2:
            continue
        try:
            rows.append((int(fields[0]), int(fields[1])))
        except ValueError:
            continue
    return rows


def no_data(name: str, what: str) -> Verdict:
    """A series that is not there is a missed threshold, never a met one."""
    return Verdict(name, met=False, detail=f"no data: {what}")


def judge_window(directory: Path, args: argparse.Namespace) -> list[Verdict]:
    rounds, passes = read_log(directory / "log-lines.txt")
    tombstones = read_csv(directory / "tombstones.csv", 2)
    net_io = read_csv(directory / "net-io.csv", 4)
    rss = read_rss(directory / "rss-backend.csv")

    start = args.window_start
    if start is None:
        stamps = [r.stamp for r in rounds] + [row[0] for row in net_io] + [s for s, _ in rss]
        start = min(stamps) if stamps else 0
    rounds = [r for r in rounds if r.stamp >= start]
    passes = [(s, n) for s, n in passes if s >= start]
    tombstones = [row for row in tombstones if row[0] >= start]
    net_io = [row for row in net_io if row[0] >= start]
    rss = [(s, a) for s, a in rss if s >= start]

    verdicts: list[Verdict] = []

    if rounds:
        missing = sum(r.missing for r in rounds)
        bound = args.planned_deletes + MISSING_BEYOND_PLAN
        verdicts.append(
            Verdict("T1 missing", missing <= bound, f"missing={missing} over {len(rounds)} rounds, bound {bound}")
        )
    else:
        verdicts.append(no_data("T1 missing", "no round line in the window"))

    if len(tombstones) >= 2:
        first = tombstones[0][1]
        growth = max(row[1] for row in tombstones) - first
        bound = args.planned_deletes + TOMBSTONE_GROWTH_BEYOND_PLAN
        verdicts.append(Verdict("T2 tombstones", growth <= bound, f"growth={growth} from {first}, bound {bound}"))
    else:
        verdicts.append(no_data("T2 tombstones", "fewer than two tombstone counts"))

    if passes:
        indexed = sum(n for _, n in passes)
        bound = args.planned_indexed + INDEXED_BEYOND_PLAN
        verdicts.append(Verdict("T3 indexed", indexed <= bound, f"indexed={indexed}, bound {bound}"))
    else:
        verdicts.append(no_data("T3 indexed", "no pass line in the window"))

    if rounds:
        weakest = min(r.mounts_unchanged for r in rounds)
        verdicts.append(
            Verdict(
                "T4 unchanged per mount",
                weakest >= args.mounts * UNCHANGED_MIN,
                f"weakest round carries {weakest} mounts with unchanged>0, needs {args.mounts}",
            )
        )
    else:
        verdicts.append(no_data("T4 unchanged per mount", "no round line in the window"))

    if len(rounds) >= 2 and net_io:
        deltas: list[int] = []
        for before, after in pairwise(rounds):
            left = [row[1] for row in net_io if row[0] <= before.stamp]
            right = [row[1] for row in net_io if row[0] <= after.stamp]
            if left and right:
                deltas.append(right[-1] - left[-1])
        quiet = sorted(deltas)[: max(len(deltas) - args.change_rounds, 0)]
        if quiet:
            worst = max(quiet)
            verdicts.append(
                Verdict(
                    "T5 network RX per round",
                    worst <= NET_RX_ROUND_MB * MB,
                    f"worst quiet round {worst / MB:.1f} MB, bound {NET_RX_ROUND_MB} MB",
                )
            )
        else:
            verdicts.append(no_data("T5 network RX per round", "no quiet round interval"))
    else:
        verdicts.append(no_data("T5 network RX per round", "fewer than two rounds or no net samples"))

    if len(net_io) >= 2:
        span = net_io[-1][0] - net_io[0][0]
        rate = (net_io[-1][2] - net_io[0][2]) / span / 1024 if span else 0.0
        db_first, db_last = net_io[0][3], net_io[-1][3]
        growth_pct = (db_last - db_first) / db_first * 100 if db_first else 0.0
        met = rate <= WRITE_RATE_KBS and growth_pct <= STATE_DB_GROWTH_PCT
        verdicts.append(
            Verdict(
                "T6 write rate and state.db",
                met,
                f"rate={rate:.2f} KB/s (bound {WRITE_RATE_KBS}), "
                f"state.db {growth_pct:+.1f} percent (bound {STATE_DB_GROWTH_PCT})",
            )
        )
    else:
        verdicts.append(no_data("T6 write rate and state.db", "fewer than two net-io samples"))

    late = [(s, a) for s, a in rss if s >= start + HOUR]
    if late and rss:
        base = late[0][1]
        end = rss[-1][1]
        growth_pct = (end - base) / base * 100 if base else 0.0
        buckets: dict[int, list[int]] = {}
        for s, a in rss:
            buckets.setdefault((s - start) // HOUR, []).append(a)
        means = [sum(v) / len(v) for _, v in sorted(buckets.items())]
        monotone = len(means) >= 3 and all(a < b for a, b in pairwise(means))
        met = growth_pct < RSS_GROWTH_PCT and not monotone
        verdicts.append(
            Verdict(
                "T7 RSS anon",
                met,
                f"growth={growth_pct:+.1f} percent (bound {RSS_GROWTH_PCT}), "
                f"hourly means strictly rising: {'yes' if monotone else 'no'}",
            )
        )
    else:
        verdicts.append(no_data("T7 RSS anon", "no anon sample one hour after the window start"))

    if rounds:
        checked = sum(r.checked for r in rounds)
        bound = args.planned_deletes + CHECKED_BEYOND_PLAN
        verdicts.append(Verdict("T8 doc-keys checked", checked <= bound, f"checked={checked}, bound {bound}"))
    else:
        verdicts.append(no_data("T8 doc-keys checked", "no round line in the window"))

    return verdicts


def judge_heal(directory: Path, args: argparse.Namespace) -> list[Verdict]:
    """The healing phase after the switch from 1.7.1 to the candidate.

    Thresholds and the end criterion stand in REPORT, section "Heilphase". The
    heal span ends where the window begins when --window-start is given.
    """
    rounds, passes = read_log(directory / "log-lines.txt")
    if args.window_start is not None:
        rounds = [r for r in rounds if r.stamp < args.window_start]
        passes = [(s, n) for s, n in passes if s < args.window_start]
    verdicts: list[Verdict] = []

    if args.heal_budget is None:
        verdicts.append(no_data("H1 indexed budget", "--heal-budget was not given"))
    elif passes:
        indexed = sum(n for _, n in passes)
        verdicts.append(
            Verdict("H1 indexed budget", indexed <= args.heal_budget, f"indexed={indexed}, bound {args.heal_budget}")
        )
    else:
        verdicts.append(no_data("H1 indexed budget", "no pass line in the healing span"))

    if rounds:
        given_up = sum(r.given_up for r in rounds)
        verdicts.append(Verdict("H2 given_up", given_up == 0, f"given_up={given_up}, bound 0"))
        done = None
        for before, after in pairwise(rounds):
            calm = all(r.missing == 0 and r.stale == 0 and r.mounts_unchanged >= args.mounts for r in (before, after))
            if calm:
                done = after.stamp
                break
        stamp = datetime.fromtimestamp(done, UTC).strftime("%Y-%m-%dT%H:%M:%SZ") if done else "never"
        verdicts.append(
            Verdict(
                "H3 end criterion",
                done is not None,
                f"two calm rounds (missing 0, stale 0, unchanged on every mount) reached: {stamp}",
            )
        )
    else:
        verdicts.append(no_data("H2 given_up", "no round line in the healing span"))
        verdicts.append(no_data("H3 end criterion", "no round line in the healing span"))

    return verdicts


def parse_window_start(value: str) -> int:
    moment = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
    return int(moment.timestamp())


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--phase", choices=("window", "heal"), default="window")
    parser.add_argument("--window-start", type=parse_window_start, default=None)
    parser.add_argument("--planned-deletes", type=int, default=0)
    parser.add_argument("--planned-indexed", type=int, default=0)
    parser.add_argument("--mounts", type=int, default=10)
    parser.add_argument("--change-rounds", type=int, default=0)
    parser.add_argument("--heal-budget", type=int, default=None)
    args = parser.parse_args(argv[1:])

    if not args.directory.is_dir():
        print(f"soak_digest: {args.directory} is not a directory", file=sys.stderr)
        return 2

    judge = judge_window if args.phase == "window" else judge_heal
    verdicts = judge(args.directory, args)
    for verdict in verdicts:
        print(verdict.line())
    missed = sum(1 for verdict in verdicts if not verdict.met)
    print(f"soak_digest: {len(verdicts) - missed} of {len(verdicts)} thresholds met ({REPORT})")
    return 0 if missed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
