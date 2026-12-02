"""Issue #64, the walk half: one bookmark per mount, and the counter unchanged.

The store keeps a bookmark per (storage_id, root_id) since plan 47-02. This
file holds the walk to that: a cycle that resumes after a stop in a later
mount picks the interrupted mount up at its bookmark and walks every other
mount from the front, the way of 1.7.1 (E-47-12), a pair the
mount list no longer carries is dropped on a complete list (and only there),
so it cannot keep the walk due every tick, the cadence is read from the new
table only, and every mount that reaches its end writes one line of counters
with the new counter unchanged (pattern E of the research, the watcher of
PRUEF-07 and MESS-11).

The fakes are imported from tests/test_reconcile_shared_storage.py rather than
copied: they slice the pages out of a set of files per (storage, root) exactly
like the file query of the companion, and a second copy would be a second
place where that semantics could drift.
"""

from __future__ import annotations

import dataclasses
import logging
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any, cast

import pytest

from findling.nc.client import AsyncNextcloudApp
from findling.nc.files import Mount, MountResult
from findling.nc.queue import KIND_CONTENT, KIND_DELETE
from findling.store.repo import SWEEP_MARK, Store, open_store
from findling.worker.reconcile import ROUND_NOT_DUE, ROUND_QUEUE_BUSY, ROUND_WALKED, Reconcile
from test_reconcile_shared_storage import (
    NOW,
    ROOTS,
    SHARED,
    SINGLE,
    SINGLE_ROOT,
    _Clock,
    _MountFiles,
    _Queue,
    build,
    fid,
    meta,
    shared_setup,
    sql,
)

HOUR = 3600.0
MOUNT_DONE = "reconcile mount done"
OLD_POSITION = 283_449

# File ids that no line of the log may ever carry (T-03-1205, B6). High enough
# that no counter of these tests can reach them by accident.
PRIVATE_IDS = (900_001, 900_002, 900_003, 900_004)


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "state.db"


@pytest.fixture
def store(db_path: Path) -> Iterator[Store]:
    opened = open_store(db_path)
    yield opened
    opened.close()


@pytest.fixture
def info_log(caplog: pytest.LogCaptureFixture) -> pytest.LogCaptureFixture:
    caplog.set_level(logging.INFO, logger="findling.worker.reconcile")
    return caplog


def bookmarks(db_path: Path) -> dict[tuple[int, int], tuple[int, int | None]]:
    """Every row of reconcile_mounts as (storage, root) -> (after_file_id, finished_at)."""
    rows = sql(db_path, "SELECT storage_id, root_id, after_file_id, finished_at FROM reconcile_mounts")
    return {(int(s), int(r)): (int(a), None if f is None else int(f)) for s, r, a, f in rows}


def mount_lines(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [record.getMessage() for record in caplog.records if record.getMessage().startswith(MOUNT_DONE)]


def old_hanging_row(db_path: Path, storage: int) -> None:
    """The bookmark a 1.7.1 container left in the old table, in the middle of a walk."""
    sql(db_path, "DELETE FROM reconcile")
    sql(
        db_path,
        "INSERT INTO reconcile (storage_id, after_file_id, started_at, finished_at) VALUES (?, ?, ?, NULL)",
        (storage, OLD_POSITION, int(NOW - HOUR)),
    )


def single_mount() -> Mount:
    return Mount(storage_id=SINGLE, root_id=SINGLE_ROOT, overridden_root=SINGLE_ROOT)


# -- a stop in mount 5 of 10 -----------------------------------------------------


async def test_a_stop_in_mount_five_resumes_there_and_walks_one_to_four_again(store: Store, db_path: Path) -> None:
    # The way of 1.7.1 (E-47-12): the resume walks one to four again from the
    # front, five from its bookmark, six to ten from the front, and no file of
    # any mount is skipped.
    per_root, files = shared_setup(store)
    queue = _Queue(files)
    queue.hold_after_root = ROOTS[4]
    clock = _Clock()
    reconcile = build(store, files, queue, clock=clock, slice_size=2)

    first = await reconcile.run_once()

    assert first.state == ROUND_QUEUE_BUSY
    held = files.asks_of(ROOTS[4])
    assert len(held) == 1
    resume_at = max(held[0].served)
    marks = bookmarks(db_path)
    for root in ROOTS[:4]:
        after, finished = marks[(SHARED, root)]
        assert after == 0
        assert finished is not None, f"root {root} is not marked done"
    assert marks[(SHARED, ROOTS[4])] == (resume_at, None)
    for root in ROOTS[5:]:
        assert (SHARED, root) not in marks

    queue.hold_after_root = None
    clock.now = NOW + 600.0
    since = len(files.asks)
    second = await reconcile.run_once()

    assert second.state == ROUND_WALKED
    for root in ROOTS[:4]:
        again = files.asks_of(root, since=since)
        assert again, f"root {root} was not walked again on the resume"
        assert again[0].after == 0, f"root {root} did not start at the front"
    fifth = files.asks_of(ROOTS[4], since=since)
    assert fifth, "the interrupted mount was not resumed"
    assert fifth[0].after == resume_at
    for root in ROOTS[5:]:
        rest = files.asks_of(root, since=since)
        assert rest, f"root {root} was never walked"
        assert rest[0].after == 0
    for root, ids in per_root.items():
        served = {i for ask in files.asks_of(root) for i in ask.served}
        assert set(ids) <= served, f"root {root} skipped files"
    marks = bookmarks(db_path)
    assert all(after == 0 and finished is not None for after, finished in marks.values())
    assert len(marks) == len(ROOTS)


@pytest.mark.parametrize("resume_after", [600.0, 1.5 * HOUR])
async def test_a_second_cycle_resumed_after_a_stop_in_mount_five_skips_no_mount(
    store: Store, db_path: Path, resume_after: float
) -> None:
    # Audit 47-11, finding V-47-11-01: a rule that left the mounts finished
    # since the last cycle alone read the clock, so a resume past the
    # configured hour skipped mounts six to ten for a whole cycle. The way of
    # 1.7.1 (Rueckschnitt E-47-12): a resumed cycle walks one to four again
    # from the front, five from its bookmark, and skips no file, whatever the
    # hour of the resume.
    per_root, files = shared_setup(store)
    queue = _Queue(files)
    clock = _Clock()
    hour_now = [2]
    reconcile = Reconcile(
        store=store,
        client_factory=lambda: cast("AsyncNextcloudApp", None),
        files_factory=lambda nc: cast("Any", files),
        queue_factory=lambda nc: cast("Any", queue),
        slice_size=1,
        quiet_max=queue.quiet_max,
        hour=2,
        min_interval_hours=24,
        pause_seconds=0.0,
        clock=clock,
        hour_of=lambda: hour_now[0],
    )
    assert (await reconcile.run_once()).state == ROUND_WALKED

    # Cycle 2 a day later at 02:00; the gate closes after page one of mount 5.
    files.asks.clear()
    clock.now = NOW + 24 * HOUR + 60.0
    queue.hold_after_root = ROOTS[4]
    assert (await reconcile.run_once()).state == ROUND_QUEUE_BUSY
    held = files.asks_of(ROOTS[4])
    assert len(held) == 1
    resume_at = max(held[0].served)
    assert bookmarks(db_path)[(SHARED, ROOTS[4])] == (resume_at, None)

    # The gate opens again, within the hour or after it.
    queue.hold_after_root = None
    clock.now = NOW + 24 * HOUR + 60.0 + resume_after
    hour_now[0] = 2 + int((60.0 + resume_after) // HOUR)
    since = len(files.asks)
    resumed = await reconcile.run_once()

    assert resumed.state == ROUND_WALKED
    assert sorted({ask.root for ask in files.asks[since:]}) == list(ROOTS), "a mount was skipped in cycle 2"
    fifth = files.asks_of(ROOTS[4], since=since)
    assert fifth[0].after == resume_at, "the interrupted mount did not resume at its bookmark"
    for root in (*ROOTS[:4], *ROOTS[5:]):
        assert files.asks_of(root, since=since)[0].after == 0, f"root {root} did not start at the front"
    for root, ids in per_root.items():
        served = {i for ask in files.asks if ask.root == root for i in ask.served}
        assert set(ids) <= served, f"root {root} skipped files in cycle 2"


async def test_the_next_cycle_walks_every_mount_from_the_front_again(store: Store) -> None:
    # A whole cycle leaves every bookmark at the front; once the next cycle
    # is due, every mount is walked again from there.
    _, files = shared_setup(store)
    queue = _Queue(files)
    clock = _Clock()
    reconcile = build(store, files, queue, clock=clock, slice_size=2)
    assert (await reconcile.run_once()).state == ROUND_WALKED

    clock.now = NOW + 49 * HOUR
    since = len(files.asks)
    again = await reconcile.run_once()

    assert again.state == ROUND_WALKED
    for root in ROOTS:
        asks = files.asks_of(root, since=since)
        assert asks, f"root {root} was skipped in a new cycle"
        assert asks[0].after == 0


# -- the cadence reads the new table only ------------------------------------------


async def test_a_hanging_row_of_the_old_table_makes_the_walk_due_once_only(store: Store, db_path: Path) -> None:
    old_hanging_row(db_path, SHARED)
    _, files = shared_setup(store)
    queue = _Queue(files)
    clock = _Clock()
    reconcile = build(store, files, queue, clock=clock)

    assert reconcile._is_due(store), "a container that never walked with 1.7.2 is due"
    assert (await reconcile.run_once()).state == ROUND_WALKED

    for tick in (300.0, 600.0, 3 * HOUR):
        clock.now = NOW + tick
        assert not reconcile._is_due(store), f"due again {tick} s after a whole cycle"
        assert (await reconcile.run_once()).state == ROUND_NOT_DUE
    assert sql(db_path, "SELECT storage_id, after_file_id, finished_at FROM reconcile") == [
        (SHARED, OLD_POSITION, None)
    ]

    # Positive control: the same hanging row in the new table is due.
    sql(
        db_path,
        "UPDATE reconcile_mounts SET after_file_id = ?, finished_at = NULL WHERE storage_id = ? AND root_id = ?",
        (500, SHARED, ROOTS[0]),
    )
    assert reconcile._is_due(store)


# -- a pair the list no longer carries -----------------------------------------------


def deleted_team_folder(store: Store, *, discarded: int) -> tuple[_MountFiles, int]:
    """Ten team folders, the seventh deleted in the middle of its walk; the sweep is not due."""
    gone_root = ROOTS[6]
    _, files = shared_setup(store)
    del files.files[(SHARED, gone_root)]
    files.mount_list = MountResult(
        mounts=tuple(Mount(storage_id=SHARED, root_id=r, overridden_root=r) for r in ROOTS if r != gone_root),
        discarded=discarded,
    )
    store.set_reconcile_cursor(SHARED, gone_root, fid(6, 1), at=int(NOW - HOUR))
    store.write_meta(SWEEP_MARK, str(int(NOW - HOUR)))
    return files, gone_root


async def test_an_unfinished_pair_of_a_deleted_team_folder_goes_on_a_complete_list(store: Store, db_path: Path) -> None:
    files, gone_root = deleted_team_folder(store, discarded=0)
    queue = _Queue(files)
    clock = _Clock()
    reconcile = build(store, files, queue, clock=clock)
    assert reconcile._is_due(store)

    assert (await reconcile.run_once()).state == ROUND_WALKED

    assert (SHARED, gone_root) not in bookmarks(db_path)
    clock.now = NOW + 300.0
    assert not reconcile._is_due(store), "the pair of the deleted team folder keeps the walk due"
    assert (await reconcile.run_once()).state == ROUND_NOT_DUE


async def test_an_unfinished_pair_stays_while_the_list_is_short_of_an_entry(store: Store, db_path: Path) -> None:
    # P5: a refused entry may be exactly that team folder, so its pair is kept.
    files, gone_root = deleted_team_folder(store, discarded=1)
    queue = _Queue(files)

    await build(store, files, queue).run_once()

    assert bookmarks(db_path)[(SHARED, gone_root)] == (fid(6, 1), None)


# -- the counter unchanged and the line per mount ---------------------------------------


async def test_three_unchanged_and_one_moved_file_are_counted_apart(
    store: Store, info_log: pytest.LogCaptureFixture
) -> None:
    moved = PRIVATE_IDS[3]
    for i in PRIVATE_IDS:
        record = meta(i, storage=SINGLE, root=SINGLE_ROOT)
        if i == moved:
            record = dataclasses.replace(record, etag="an older version")
        store.record(i, record, "indexed", content_hash=f"h{i}")
    files = _MountFiles(
        files={(SINGLE, SINGLE_ROOT): list(PRIVATE_IDS)}, mount_list=MountResult(mounts=(single_mount(),))
    )
    queue = _Queue(files)

    result = await build(store, files, queue).run_once()

    assert result.state == ROUND_WALKED
    assert result.unchanged == 3
    assert result.stale == 1
    assert queue.kinds_of(KIND_CONTENT) == [moved]
    lines = mount_lines(info_log)
    assert len(lines) == 1, lines
    assert re.fullmatch(
        rf"{MOUNT_DONE}, storage={SINGLE} root={SINGLE_ROOT} seen=4 unchanged=3 stale=1 missing=0 checked=0", lines[0]
    ), lines[0]
    rounds = [r.getMessage() for r in info_log.records if r.getMessage().startswith("reconcile round walked")]
    assert len(rounds) == 1
    assert " unchanged=3 " in rounds[0], rounds[0]


async def test_no_line_of_the_round_carries_a_file_id(store: Store, info_log: pytest.LogCaptureFixture) -> None:
    for i in PRIVATE_IDS:
        store.record(i, meta(i, storage=SINGLE, root=SINGLE_ROOT), "indexed", content_hash=f"h{i}")
    gone = PRIVATE_IDS[0]
    files = _MountFiles(
        files={(SINGLE, SINGLE_ROOT): list(PRIVATE_IDS[1:])}, mount_list=MountResult(mounts=(single_mount(),))
    )
    queue = _Queue(files)

    await build(store, files, queue).run_once()

    assert queue.kinds_of(KIND_DELETE) == [gone]
    assert mount_lines(info_log), "no mount line, the grep below would hold for nothing"
    text = "\n".join(record.getMessage() for record in info_log.records)
    for i in PRIVATE_IDS:
        assert str(i) not in text, "a file id reached the log"
    assert "files/doc-" not in text, "a path reached the log"


# -- the deviation from IDX-13: the old position is not taken over --------------------


async def test_the_first_walk_after_the_upgrade_finds_only_unchanged_files(
    store: Store, db_path: Path, info_log: pytest.LogCaptureFixture
) -> None:
    # 47-02 does not take over the position of the old table: one position per
    # storage belongs to the mount that wrote it last. The price is one walk
    # from the front, and this is the proof that it costs reading only: no
    # stale, no missing, no job, no tombstone. The file ids lie below the old
    # position on purpose, so a position taken over would skip all of them.
    kept = [70_001, 70_002, 70_003]
    for i in kept:
        store.record(i, meta(i, storage=SINGLE, root=SINGLE_ROOT), "indexed", content_hash=f"h{i}")
    old_hanging_row(db_path, SINGLE)
    assert bookmarks(db_path) == {}
    files = _MountFiles(files={(SINGLE, SINGLE_ROOT): list(kept)}, mount_list=MountResult(mounts=(single_mount(),)))
    queue = _Queue(files)

    result = await build(store, files, queue).run_once()

    assert result.state == ROUND_WALKED
    assert files.asks[0].after == 0, "the position of the old table was taken over"
    assert queue.requeues == []
    assert sql(db_path, "SELECT COUNT(*) FROM files WHERE deleted_at IS NOT NULL") == [(0,)]
    assert mount_lines(info_log) == [
        f"{MOUNT_DONE}, storage={SINGLE} root={SINGLE_ROOT} seen=3 unchanged=3 stale=0 missing=0 checked=0"
    ]


async def test_the_first_walk_after_the_upgrade_finds_a_moved_file(store: Store, db_path: Path) -> None:
    # Positive control of the test above: the same database with one file of
    # a new version gives exactly one content job.
    kept = [70_001, 70_002, 70_003]
    for i in kept:
        record = meta(i, storage=SINGLE, root=SINGLE_ROOT)
        if i == kept[1]:
            record = dataclasses.replace(record, etag="an older version")
        store.record(i, record, "indexed", content_hash=f"h{i}")
    old_hanging_row(db_path, SINGLE)
    files = _MountFiles(files={(SINGLE, SINGLE_ROOT): list(kept)}, mount_list=MountResult(mounts=(single_mount(),)))
    queue = _Queue(files)

    await build(store, files, queue).run_once()

    assert queue.requeues == [([kept[1]], KIND_CONTENT)]


def three_team_folders_after_the_upgrade(store: Store, db_path: Path, *, moved: int | None = None) -> _MountFiles:
    """Three mounts on storage 3, every file known, the old table hanging at OLD_POSITION."""
    roots = ROOTS[:3]
    for index, root in enumerate(roots):
        for k in range(3):
            i = fid(index, k)
            record = meta(i, storage=SHARED, root=root)
            if i == moved:
                record = dataclasses.replace(record, etag="an older version")
            store.record(i, record, "indexed", content_hash=f"h{i}")
    old_hanging_row(db_path, SHARED)
    return _MountFiles(
        files={(SHARED, root): [fid(index, k) for k in range(3)] for index, root in enumerate(roots)},
        mount_list=MountResult(mounts=tuple(Mount(storage_id=SHARED, root_id=r, overridden_root=r) for r in roots)),
    )


async def test_the_first_walk_after_the_upgrade_on_three_team_folders_finds_only_unchanged_files(
    store: Store, db_path: Path, info_log: pytest.LogCaptureFixture
) -> None:
    files = three_team_folders_after_the_upgrade(store, db_path)
    queue = _Queue(files)

    result = await build(store, files, queue).run_once()

    assert result.state == ROUND_WALKED
    for root in ROOTS[:3]:
        assert files.asks_of(root)[0].after == 0
    assert queue.requeues == []
    assert sql(db_path, "SELECT COUNT(*) FROM files WHERE deleted_at IS NOT NULL") == [(0,)]
    lines = mount_lines(info_log)
    for root in ROOTS[:3]:
        assert f"{MOUNT_DONE}, storage={SHARED} root={root} seen=3 unchanged=3 stale=0 missing=0 checked=0" in lines


async def test_the_first_walk_after_the_upgrade_on_three_team_folders_finds_a_moved_file(
    store: Store, db_path: Path
) -> None:
    moved = fid(1, 2)
    files = three_team_folders_after_the_upgrade(store, db_path, moved=moved)
    queue = _Queue(files)

    await build(store, files, queue).run_once()

    assert queue.kinds_of(KIND_CONTENT) == [moved]
