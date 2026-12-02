"""The counters of the coverage truth since 1.7.2 (issue #64, E-47-10, plan 47-03b).

``scripts/ci/coverage_truth.sh`` computes the denominator of phase A of the
coverage end to end proof out of the counters of the product. Up to 1.7.1
those were one row per storage in ``oc_findling_scan_stats``; since 1.7.2 the
crawl counts per mount into ``oc_findling_scan_mounts``, and the old row only
stands until the first count of a storage after the update is through. On a
fresh 1.7.2 the old table stays empty, so a truth that only read it would
expect a denominator the page never shows.

The end to end leg runs on a runner with Samba and a real Nextcloud (plan
47-11). This file runs the very query of the script, taken out of the script
by bash with ``sql`` stubbed, against small SQLite databases built here, one
per case, with the figure written down by hand from the rule. It needs bash and
nothing else: the query runs through the sqlite3 module of Python, the same
engine the sqlite3 shell of the runner is built on.

Positive controls: the rule of 1.7.1 alone (the branch the script takes when
the table per mount does not exist) misses the cases of 1.7.2, and a truth
without the fall back, without the overlap rule or without the provider filter
misses the case built for each.
"""

from __future__ import annotations

import os
import shutil
import sqlite3
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
TRUTH = REPO_ROOT / "scripts" / "ci" / "coverage_truth.sh"

HOME = "OC\\Files\\Mount\\LocalHomeMountProvider"
EXTERNAL = "OCA\\Files_External\\Config\\ConfigAdapter"
TEAM = "OCA\\GroupFolders\\Mount\\MountProvider"
SHARE = "OCA\\Files_Sharing\\MountProvider"
DONE = "2026-12-02 10:00:00"

_STUB = """
set -u
source scripts/ci/coverage_truth.sh
sql() {
  case "$1" in
    *sqlite_master*) printf '%s\\n' "${HAS_MOUNTS}" ;;
    *) printf '%s' "$1" ;;
  esac
}
expected_denominator_phase_a
"""


@dataclass
class Case:
    """One state of an instance: mounts, file cache roots, both counter tables, trees."""

    expected: int
    mounts: list[tuple[int, int, str]] = field(default_factory=list)
    paths: dict[int, str] = field(default_factory=dict)
    old: list[tuple[int, int, int, int, str | None]] = field(default_factory=list)
    per_mount: list[tuple[int, int, int, int, int, str | None]] = field(default_factory=list)
    trees: dict[int, str] = field(default_factory=dict)
    judged: list[tuple[int, int]] = field(default_factory=list)
    with_mount_table: bool = True


def _bash() -> str:
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("no bash on this machine; CI has one")
    return bash


def truth_query(*, has_mounts: bool) -> str:
    """The query expected_denominator_phase_a sends, with sql() stubbed."""
    result = subprocess.run(  # noqa: S603 - an argument list, our own script
        [_bash(), "-c", _STUB],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
        cwd=REPO_ROOT,
        env={**os.environ, "HAS_MOUNTS": "1" if has_mounts else "0"},
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.lstrip().startswith("WITH counters") or result.stdout.lstrip().startswith("WITH listed")
    return result.stdout


def build(tmp_path: Path, case: Case) -> sqlite3.Connection:
    """The Nextcloud snapshot with the state and physical databases attached."""
    nc = sqlite3.connect(tmp_path / "nc.db")
    nc.executescript(
        """
        CREATE TABLE oc_mounts (storage_id INTEGER, root_id INTEGER, mount_provider_class TEXT);
        CREATE TABLE oc_filecache (fileid INTEGER PRIMARY KEY, storage INTEGER, path TEXT);
        CREATE TABLE oc_findling_file_state (file_id INTEGER, state TEXT, reason TEXT);
        CREATE TABLE oc_findling_scan_stats (storage_id INTEGER PRIMARY KEY, files_seen INTEGER,
            over_cap INTEGER, excluded INTEGER, finished_at TEXT);
        """
    )
    if case.with_mount_table:
        nc.execute(
            "CREATE TABLE oc_findling_scan_mounts (storage_id INTEGER, root_id INTEGER, files_seen INTEGER,"
            " over_cap INTEGER, excluded INTEGER, finished_at TEXT, PRIMARY KEY (storage_id, root_id))"
        )
    nc.executemany("INSERT INTO oc_mounts VALUES (?, ?, ?)", case.mounts)
    storage_of = {root: storage for storage, root, _ in case.mounts}
    nc.executemany(
        "INSERT INTO oc_filecache VALUES (?, ?, ?)",
        [(root, storage_of[root], path) for root, path in case.paths.items()],
    )
    nc.executemany("INSERT INTO oc_findling_scan_stats VALUES (?, ?, ?, ?, ?)", case.old)
    if case.with_mount_table:
        nc.executemany("INSERT INTO oc_findling_scan_mounts VALUES (?, ?, ?, ?, ?, ?)", case.per_mount)
    nc.commit()

    st = sqlite3.connect(tmp_path / "st.db")
    st.execute("CREATE TABLE files (file_id INTEGER, storage_id INTEGER, state TEXT, reason TEXT, deleted_at TEXT)")
    st.executemany("INSERT INTO files VALUES (?, ?, 'indexed', NULL, NULL)", case.judged)
    st.commit()
    st.close()

    ph = sqlite3.connect(tmp_path / "ph.db")
    ph.executescript("CREATE TABLE sroot (storage INTEGER, tree TEXT); CREATE TABLE phys (fileid INTEGER, inode TEXT);")
    ph.executemany("INSERT INTO sroot VALUES (?, ?)", list(case.trees.items()))
    ph.commit()
    ph.close()

    nc.execute("ATTACH DATABASE ? AS st", (str(tmp_path / "st.db"),))
    nc.execute("ATTACH DATABASE ? AS ph", (str(tmp_path / "ph.db"),))
    return nc


def denominator(connection: sqlite3.Connection, query: str) -> int:
    row = connection.execute(query).fetchone()
    assert row is not None
    return int(row[0])


def _home(expected: int, **rest: object) -> Case:
    """A case on storage 1 alone, a home with its root 101."""
    case = Case(expected=expected, mounts=[(1, 101, HOME)], paths={101: ""}, trees={1: "tree-1"})
    for key, value in rest.items():
        setattr(case, key, value)
    return case


# Storage 1, a home with its root 101; storage 2, the root jail of the Team
# Folders with 201 and 202; storage 3, an admin mount of the data directory
# (root 301) holding the Team Folder 302; storage 4, a root whose path is unknown.
CASES: dict[str, Case] = {
    # A fresh 1.7.2 in the middle of its first crawl: no old row, the rows per
    # mount are the lower bound. 30 seen, 2 over the cap, 3 excluded.
    "fresh, first crawl under way": _home(25, per_mount=[(1, 101, 30, 2, 3, None)]),
    # The same, the container has judged more than the crawl has seen yet.
    "fresh, the judged documents lie above the counters": _home(
        5, per_mount=[(1, 101, 3, 0, 0, None)], judged=[(9001, 1), (9002, 1), (9003, 1), (9004, 1), (9005, 1)]
    ),
    # Updated from 1.7.1, the recount is walking: the old row stands (E-47-10).
    "update, the recount under way keeps the old row": _home(
        20, old=[(1, 20, 0, 0, DONE)], per_mount=[(1, 101, 5, 0, 0, None)]
    ),
    # The recount is through: the rows per mount.
    "update, the recount through takes the rows per mount": _home(
        50, old=[(1, 20, 0, 0, DONE)], per_mount=[(1, 101, 50, 0, 0, DONE)]
    ),
    # Issue #64: two Team Folders on one storage add up instead of the last one
    # winning. __groupfolders/1 is no prefix of __groupfolders/10.
    "two team folders on one storage add up": Case(
        expected=50,
        mounts=[(2, 201, TEAM), (2, 202, TEAM)],
        paths={201: "__groupfolders/1", 202: "__groupfolders/10"},
        old=[(2, 20, 0, 0, DONE)],
        per_mount=[(2, 201, 30, 0, 0, DONE), (2, 202, 20, 0, 0, DONE)],
        trees={2: "tree-2"},
    ),
    "one team folder still counting keeps the old row": Case(
        expected=20,
        mounts=[(2, 201, TEAM), (2, 202, TEAM)],
        paths={201: "__groupfolders/1", 202: "__groupfolders/10"},
        old=[(2, 20, 0, 0, DONE)],
        per_mount=[(2, 201, 30, 0, 0, DONE), (2, 202, 20, 0, 0, None)],
        trees={2: "tree-2"},
    ),
    "one team folder not reached yet keeps the old row": Case(
        expected=20,
        mounts=[(2, 201, TEAM), (2, 202, TEAM)],
        paths={201: "__groupfolders/1", 202: "__groupfolders/10"},
        old=[(2, 20, 0, 0, DONE)],
        per_mount=[(2, 201, 30, 0, 0, DONE)],
        trees={2: "tree-2"},
    ),
    "without an old row the folders counted so far are the lower bound": Case(
        expected=30,
        mounts=[(2, 201, TEAM), (2, 202, TEAM)],
        paths={201: "__groupfolders/1", 202: "__groupfolders/10"},
        per_mount=[(2, 201, 30, 0, 0, DONE)],
        trees={2: "tree-2"},
    ),
    # A Team Folder that is gone keeps its row, and the row counts nowhere.
    "the row of a gone team folder counts nowhere": Case(
        expected=50,
        mounts=[(2, 201, TEAM), (2, 202, TEAM)],
        paths={201: "__groupfolders/1", 202: "__groupfolders/10"},
        old=[(2, 20, 0, 0, DONE)],
        per_mount=[(2, 201, 30, 0, 0, DONE), (2, 202, 20, 0, 0, DONE), (2, 203, 70, 0, 0, DONE)],
        trees={2: "tree-2"},
    ),
    # T-47-07: an admin mount of the data directory holds the Team Folder, the
    # inner root leaves the denominator.
    "an inner root on the same storage counts once": Case(
        expected=40,
        mounts=[(3, 301, EXTERNAL), (3, 302, TEAM)],
        paths={301: "", 302: "__groupfolders/1"},
        per_mount=[(3, 301, 40, 0, 0, DONE), (3, 302, 10, 0, 0, DONE)],
        trees={3: "tree-3"},
    ),
    # A share is no mount the crawl walks: its root is not listed, so it never
    # holds the storage back from its rows per mount. The share 105 lies inside
    # the home and the overlap rule alone would drop it; the share 106 has no
    # file cache row in the snapshot (a folder deleted under its share), and
    # only the provider filter keeps it out.
    "a share of a folder does not hold the storage back": Case(
        expected=50,
        mounts=[(1, 101, HOME), (1, 105, SHARE), (1, 106, SHARE)],
        paths={101: "", 105: "files/projekt"},
        old=[(1, 20, 0, 0, DONE)],
        per_mount=[(1, 101, 50, 0, 0, DONE)],
        trees={1: "tree-1"},
    ),
    # A root without a known path is never taken out and takes nothing out.
    "a root with an unknown path is never taken out": Case(
        expected=15,
        mounts=[(4, 401, EXTERNAL), (4, 402, TEAM)],
        paths={401: ""},
        per_mount=[(4, 401, 10, 0, 0, DONE), (4, 402, 5, 0, 0, DONE)],
        trees={4: "tree-4"},
    ),
    # Two storages of one tree: the representative is the one with the most
    # files seen, here the fresh one counted per mount (15) and not the old
    # finished row (12).
    "the representative of a tree is chosen over both tables": Case(
        expected=15,
        mounts=[(5, 501, EXTERNAL), (6, 601, EXTERNAL)],
        paths={501: "", 601: ""},
        old=[(5, 12, 0, 0, DONE)],
        per_mount=[(6, 601, 15, 0, 0, None)],
        trees={5: "tree-5", 6: "tree-5"},
    ),
    # 1.6.2 and 1.7.1: no table per mount, the old row is the whole rule.
    "before 1.7.2 the old table is the whole rule": _home(20, old=[(1, 20, 0, 0, None)], with_mount_table=False),
}


@pytest.mark.parametrize("name", sorted(CASES))
def test_the_truth_follows_the_rule_of_1_7_2(tmp_path: Path, name: str) -> None:
    case = CASES[name]
    query = truth_query(has_mounts=case.with_mount_table)
    connection = build(tmp_path, case)
    try:
        assert denominator(connection, query) == case.expected
    finally:
        connection.close()


@pytest.mark.parametrize(
    "name",
    [
        "fresh, first crawl under way",
        "update, the recount through takes the rows per mount",
        "two team folders on one storage add up",
    ],
)
def test_the_rule_of_1_7_1_alone_misses_1_7_2(tmp_path: Path, name: str) -> None:
    """Positive control: the truth as it stood (old table only) expects another figure."""
    case = CASES[name]
    connection = build(tmp_path, case)
    try:
        assert denominator(connection, truth_query(has_mounts=False)) != case.expected
    finally:
        connection.close()


# Each sabotage takes one part of the rule out of the query and names the case
# that has to see it.
SABOTAGES = {
    "no fall back to the old row": (
        "OR NOT EXISTS (SELECT 1 FROM oc_findling_scan_stats AS old WHERE old.storage_id = pm.sid)",
        "OR 1",
        "update, the recount under way keeps the old row",
    ),
    "no overlap rule": ("(o.rpath = '' OR ", "(0 AND ", "an inner root on the same storage counts once"),
    "no provider filter": (
        "WHERE m.mount_provider_class IN (",
        "WHERE 1 OR m.mount_provider_class IN (",
        "a share of a folder does not hold the storage back",
    ),
    "rows of roots that are not listed count": (
        "LEFT JOIN oc_findling_scan_mounts AS sm ON sm.storage_id = c.sid AND sm.root_id = c.rid",
        "LEFT JOIN oc_findling_scan_mounts AS sm ON sm.storage_id = c.sid",
        "the row of a gone team folder counts nowhere",
    ),
}


@pytest.mark.parametrize("sabotage", sorted(SABOTAGES))
def test_each_part_of_the_rule_is_seen_by_its_case(tmp_path: Path, sabotage: str) -> None:
    """Positive control: without the part, its case answers another figure."""
    original, replacement, name = SABOTAGES[sabotage]
    query = truth_query(has_mounts=True)
    assert query.count(original) == 1, sabotage
    case = CASES[name]
    connection = build(tmp_path, case)
    try:
        assert denominator(connection, query) == case.expected
        assert denominator(connection, query.replace(original, replacement)) != case.expected
    finally:
        connection.close()
