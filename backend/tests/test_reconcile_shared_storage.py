"""Issue #64: many mounts on one storage, against a real state database.

Team folders in the root jail, and every other setup where Nextcloud lists
several mounts on the same storage, gave the walk of 1.7.1 one wrong idea: it
read "the files of this storage" where it meant "the files of this mount". On
the last page of one team folder every known file of every other team folder on
the same storage looked deleted, the bookmark was one per storage and therefore
shared by all of them, and the next round hid nothing of that.

Every test here builds its pages from a set of files per (storage, root), the
way the file query of the companion slices them, and never from a scripted list
of pages: a scripted list would answer whatever the test author expected, and
the defect lives exactly in the difference between what the walk asks and what
it gets. The tests use public API only, the one 1.7.1 already had, so this file
runs unchanged against the tree of v1.7.1; the two expectations that need new
names (the table reconcile_mounts, the line "reconcile mount done") are read
through sqlite_master and the log, never through a Python name.

Two tests are controls and must stay green on 1.7.1 as well: a single storage
with one mount still loses a deleted file exactly as before (case 7), and the
downgrade statement of 1.7.1 still runs (case 10).
"""

from __future__ import annotations

import logging
import re
import sqlite3
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

import pytest

from findling.nc.client import AsyncNextcloudApp
from findling.nc.files import DocKeyAnswer, FileRow, GoneResult, Mount, MountResult, SliceResult
from findling.nc.queue import KIND_CONTENT, KIND_DELETE, CallResult, QueueStats
from findling.store.repo import FileMeta, Store, open_store
from findling.worker.reconcile import ROUND_QUEUE_BUSY, ROUND_UNAVAILABLE, ROUND_WALKED, Reconcile

SHARED = 3
SINGLE = 7
SINGLE_ROOT = 701
ROOTS = tuple(range(101, 111))
SHARE_ROOT = 999

NOW = 1_800_000_000.0
HOUR = 3600.0
WIDE = 50

MOUNT_DONE = "reconcile mount done"
VALID_KEY = "a" * 64

# The upsert of the bookmark exactly as v1.7.1 ships it (backend/src/findling/
# store/repo.py, _SET_RECONCILE_CURSOR_SQL, lines 781-790 of v1.7.1). A literal
# on purpose: the downgrade probe must hold against the statement of the old
# release, not against whatever the current tree calls by that name.
SET_CURSOR_SQL_171 = """
INSERT INTO reconcile (storage_id, after_file_id, started_at, finished_at)
VALUES (?, ?, ?, ?)
ON CONFLICT(storage_id) DO UPDATE SET
    after_file_id = excluded.after_file_id,
    started_at    = CASE WHEN reconcile.after_file_id = 0
                         THEN excluded.started_at ELSE reconcile.started_at END,
    finished_at   = excluded.finished_at
"""


def fid(index: int, k: int) -> int:
    """File k of the mount at position index, interleaved across mounts like a real upload history."""
    return 10_000 + 100 * k + 10 * index


def team_files() -> dict[int, list[int]]:
    """Three files for each of the ten team folders on the shared storage."""
    return {root: [fid(index, k) for k in range(3)] for index, root in enumerate(ROOTS)}


def etag_of(file_id: int) -> str:
    return f"e{file_id}"


def meta(file_id: int, *, storage: int, root: int) -> FileMeta:
    return FileMeta(
        storage_id=storage,
        root_id=root,
        path=f"files/doc-{file_id}.pdf",
        title=f"doc-{file_id}.pdf",
        mime="application/pdf",
        size=1024,
        mtime=1_700_000_000,
        etag=etag_of(file_id),
    )


def row(file_id: int) -> FileRow:
    return FileRow(file_id=file_id, etag=etag_of(file_id), size=1024, mtime=1_700_000_000, mime="application/pdf")


def sql(path: Path, statement: str, params: Sequence[Any] = ()) -> list[tuple[Any, ...]]:
    """One statement on a connection of its own, closed at once."""
    connection = sqlite3.connect(path, autocommit=True)
    try:
        return list(connection.execute(statement, tuple(params)))
    finally:
        connection.close()


@dataclass
class _Ask:
    storage: int
    root: int
    after: int
    served: tuple[int, ...]


@dataclass
class _MountFiles:
    """The mount list and the file query, answered from a set of files per (storage, root).

    ``page`` cuts out of exactly the set of the asked mount, ordered by file id
    and starting behind ``after``, and calls the page final when nothing of the
    set follows: the semantics of FileAccess.php, the last page open upwards.
    ``doc_keys`` answers from ``absent`` (everything else has a key) or with
    None while ``no_answer`` is set, and counts its calls.
    """

    files: dict[tuple[int, int], list[int]]
    mount_list: MountResult
    absent: set[int] = field(default_factory=set)
    no_answer: bool = False
    asks: list[_Ask] = field(default_factory=list)
    doc_key_calls: int = 0
    doc_key_asked: list[int] = field(default_factory=list)

    async def mounts(self) -> MountResult:
        return self.mount_list

    async def page(self, *, storage: int, root: int, after: int, limit: int) -> SliceResult:
        ordered = sorted(i for i in self.files.get((storage, root), []) if i > after)
        served = tuple(ordered[:limit])
        self.asks.append(_Ask(storage, root, after, served))
        return SliceResult(files=tuple(row(i) for i in served), final=len(ordered) <= limit)

    async def gone_storages(self, ids: Sequence[int]) -> GoneResult | None:
        del ids
        return GoneResult()

    async def doc_keys(self, file_ids: Sequence[int]) -> DocKeyAnswer | None:
        self.doc_key_calls += 1
        asked = tuple(dict.fromkeys(file_ids))
        self.doc_key_asked.extend(asked)
        if self.no_answer:
            return None
        return DocKeyAnswer(
            asked=asked,
            keys={i: VALID_KEY for i in asked if i not in self.absent},
            absent=frozenset(i for i in asked if i in self.absent),
        )

    def asks_of(self, root: int, *, since: int = 0) -> list[_Ask]:
        return [ask for ask in self.asks[since:] if ask.root == root]


class _Queue:
    """The two queue calls of the reconcile; the gate closes once a chosen root was asked."""

    def __init__(self, files: _MountFiles | None = None, *, quiet_max: int = 100) -> None:
        self.files = files
        self.quiet_max = quiet_max
        self.hold_after_root: int | None = None
        self.requeues: list[tuple[list[int], str]] = []

    async def stats(self) -> QueueStats:
        held = (
            self.hold_after_root is not None
            and self.files is not None
            and any(ask.root == self.hold_after_root for ask in self.files.asks)
        )
        return QueueStats(scheduled=self.quiet_max if held else 0, ok=True, crawling=False)

    async def requeue(self, file_ids: Any, *, kind: str) -> CallResult:
        ids = list(file_ids)
        self.requeues.append((ids, kind))
        return CallResult(ok=True, count=len(ids))

    def kinds_of(self, kind: str) -> list[int]:
        return [i for ids, handed in self.requeues if handed == kind for i in ids]


@dataclass
class _Clock:
    now: float = NOW

    def __call__(self) -> float:
        return self.now


def build(
    store: Store, files: _MountFiles, queue: _Queue, *, clock: _Clock | None = None, slice_size: int = WIDE
) -> Reconcile:
    return Reconcile(
        store=store,
        client_factory=lambda: cast("AsyncNextcloudApp", None),
        files_factory=lambda nc: cast("Any", files),
        queue_factory=lambda nc: cast("Any", queue),
        slice_size=slice_size,
        quiet_max=queue.quiet_max,
        hour=2,
        min_interval_hours=24,
        pause_seconds=0.0,
        clock=clock or _Clock(),
        hour_of=lambda: 2,
    )


def shared_mounts() -> tuple[Mount, ...]:
    return tuple(Mount(storage_id=SHARED, root_id=root, overridden_root=root) for root in ROOTS)


def seed_team_folders(store: Store, per_root: dict[int, list[int]]) -> None:
    for root, ids in per_root.items():
        for i in ids:
            store.record(i, meta(i, storage=SHARED, root=root), "indexed", content_hash=f"h{i}")


def shared_setup(store: Store) -> tuple[dict[int, list[int]], _MountFiles]:
    """Ten team folders on one storage, every file known with its etag."""
    per_root = team_files()
    seed_team_folders(store, per_root)
    files = _MountFiles(
        files={(SHARED, root): list(ids) for root, ids in per_root.items()},
        mount_list=MountResult(mounts=shared_mounts()),
    )
    return per_root, files


def mount_done_lines(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [record.getMessage() for record in caplog.records if record.getMessage().startswith(MOUNT_DONE)]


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


# -- case 1: the loop itself ---------------------------------------------------


async def test_ten_team_folders_on_one_storage_produce_no_delete_job(
    store: Store, info_log: pytest.LogCaptureFixture
) -> None:
    _, files = shared_setup(store)
    queue = _Queue(files)

    result = await build(store, files, queue).run_once()

    assert result.state == ROUND_WALKED
    assert queue.kinds_of(KIND_DELETE) == [], "files of other team folders were read as deleted"
    assert queue.kinds_of(KIND_CONTENT) == []
    lines = mount_done_lines(info_log)
    for root in ROOTS:
        pattern = rf"{MOUNT_DONE}, storage={SHARED} root={root} seen=3 unchanged=3 stale=0 missing=0 checked=\d+"
        assert any(re.fullmatch(pattern, line) for line in lines), f"no mount line for root {root}: {lines}"


async def test_every_walked_mount_writes_its_counter_line(store: Store, info_log: pytest.LogCaptureFixture) -> None:
    # The unchanged expectation on its own, on a single storage where 1.7.1
    # walks correctly: red there only because the line does not exist yet,
    # which case 1 cannot show behind its delete assertion.
    kept = [70_001, 70_002, 70_003]
    for i in kept:
        store.record(i, meta(i, storage=SINGLE, root=SINGLE_ROOT), "indexed", content_hash=f"h{i}")
    files = _MountFiles(
        files={(SINGLE, SINGLE_ROOT): list(kept)},
        mount_list=MountResult(mounts=(Mount(storage_id=SINGLE, root_id=SINGLE_ROOT, overridden_root=SINGLE_ROOT),)),
    )
    queue = _Queue(files)

    result = await build(store, files, queue).run_once()

    assert result.state == ROUND_WALKED
    assert queue.requeues == []
    pattern = rf"{MOUNT_DONE}, storage={SINGLE} root={SINGLE_ROOT} seen=3 unchanged=3 stale=0 missing=0 checked=\d+"
    lines = mount_done_lines(info_log)
    assert any(re.fullmatch(pattern, line) for line in lines), f"no mount line: {lines}"


# -- case 2: one bookmark per mount ------------------------------------------------


async def test_the_bookmark_belongs_to_the_mount_and_not_to_the_storage(store: Store) -> None:
    per_root, files = shared_setup(store)
    queue = _Queue(files)
    queue.hold_after_root = ROOTS[4]
    reconcile = build(store, files, queue, slice_size=2)

    first = await reconcile.run_once()
    assert first.state == ROUND_QUEUE_BUSY
    held = files.asks_of(ROOTS[4])
    assert len(held) == 1
    resume_at = max(held[0].served)

    queue.hold_after_root = None
    since = len(files.asks)
    await reconcile.run_once()

    for root in ROOTS[:4]:
        again = files.asks_of(root, since=since)
        assert not again or again[0].after == 0, f"root {root} resumed at {again[0].after}, a bookmark of another mount"
    fifth = files.asks_of(ROOTS[4], since=since)
    assert fifth, "the interrupted mount was not resumed"
    assert fifth[0].after == resume_at
    for root in ROOTS[5:]:
        assert files.asks_of(root, since=since)[0].after == 0
    for root, ids in per_root.items():
        served = {i for ask in files.asks_of(root) for i in ask.served}
        assert set(ids) <= served, f"root {root} skipped files"


# -- case 3: a real deletion inside one team folder ----------------------------


async def test_a_real_deletion_in_one_team_folder_is_one_delete_job(store: Store) -> None:
    _, files = shared_setup(store)
    deleted = fid(3, 0) + 1
    store.record(deleted, meta(deleted, storage=SHARED, root=ROOTS[3]), "indexed", content_hash="gone")
    files.absent = {deleted}
    queue = _Queue(files)

    await build(store, files, queue).run_once()

    assert queue.kinds_of(KIND_DELETE) == [deleted]


# -- case 4: a move between two team folders ------------------------------------


async def test_a_file_moved_between_team_folders_is_no_deletion(store: Store) -> None:
    per_root, files = shared_setup(store)
    moved = per_root[ROOTS[1]][1]
    files.files[(SHARED, ROOTS[1])].remove(moved)
    files.files[(SHARED, ROOTS[6])].append(moved)
    queue = _Queue(files)

    await build(store, files, queue).run_once()

    assert queue.kinds_of(KIND_DELETE) == []


# -- case 5: a file under a root nobody lists ------------------------------------


async def test_a_deleted_file_under_an_unlisted_root_is_still_deleted_once(store: Store) -> None:
    _, files = shared_setup(store)
    orphan = fid(5, 0) + 5
    store.record(orphan, meta(orphan, storage=SHARED, root=SHARE_ROOT), "indexed", content_hash="share")
    files.absent = {orphan}
    queue = _Queue(files)

    await build(store, files, queue).run_once()

    assert queue.kinds_of(KIND_DELETE) == [orphan], "a pure root filter would keep this file forever"


# -- case 6: no answer about document keys ------------------------------------------


async def test_no_answer_about_document_keys_deletes_nothing_and_keeps_the_bookmark(store: Store) -> None:
    _, files = shared_setup(store)
    deleted = fid(0, 0) + 1
    store.record(deleted, meta(deleted, storage=SHARED, root=ROOTS[0]), "indexed", content_hash="gone")
    files.no_answer = True
    queue = _Queue(files)
    reconcile = build(store, files, queue, slice_size=2)

    first = await reconcile.run_once()

    assert queue.kinds_of(KIND_DELETE) == []
    assert first.state == ROUND_UNAVAILABLE
    since = len(files.asks)
    await reconcile.run_once()
    again = files.asks_of(ROOTS[0], since=since)
    assert again, "the mount was not walked again"
    assert again[0].after == 0, "the bookmark moved past a page that had no answer"


# -- case 7: the positive control, green on 1.7.1 as well ----------------------------


async def test_a_single_storage_with_one_mount_deletes_like_before(store: Store) -> None:
    kept = [70_001, 70_002, 70_003]
    deleted = 70_004
    for i in [*kept, deleted]:
        store.record(i, meta(i, storage=SINGLE, root=SINGLE_ROOT), "indexed", content_hash=f"h{i}")
    files = _MountFiles(
        files={(SINGLE, SINGLE_ROOT): list(kept)},
        mount_list=MountResult(mounts=(Mount(storage_id=SINGLE, root_id=SINGLE_ROOT, overridden_root=SINGLE_ROOT),)),
    )
    queue = _Queue(files)

    result = await build(store, files, queue).run_once()

    assert result.state == ROUND_WALKED
    assert queue.kinds_of(KIND_DELETE) == [deleted]
    assert files.doc_key_calls == 0


# -- case 8: a living row that the loop drove to a huge attempt count -------------


async def test_a_living_row_with_many_attempts_is_left_alone(store: Store, db_path: Path) -> None:
    per_root, files = shared_setup(store)
    worn = per_root[ROOTS[0]][0]
    sql(db_path, "UPDATE files SET attempts = 1290 WHERE file_id = ?", (worn,))
    queue = _Queue(files)

    result = await build(store, files, queue).run_once()

    after = store.file_row(worn)
    assert after is not None
    assert after["state"] == "indexed"
    assert after["attempts"] == 1290
    assert result.given_up == 0
    assert queue.requeues == [], "a living, unchanged row became a job"


# -- case 9: the new table next to the old one -----------------------------------


def test_opening_a_171_database_adds_reconcile_mounts_and_keeps_the_old_row(db_path: Path) -> None:
    open_store(db_path).close()
    sql(db_path, "DROP TABLE IF EXISTS reconcile_mounts")
    sql(db_path, "DELETE FROM reconcile")
    sql(
        db_path,
        "INSERT INTO reconcile (storage_id, after_file_id, started_at, finished_at) VALUES (?, ?, ?, NULL)",
        (SHARED, 283_449, int(NOW)),
    )

    open_store(db_path).close()

    tables = {name for (name,) in sql(db_path, "SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert "reconcile_mounts" in tables
    assert sql(db_path, "SELECT storage_id, after_file_id, started_at, finished_at FROM reconcile") == [
        (SHARED, 283_449, int(NOW), None)
    ]


# -- case 10: the downgrade probe, green on 1.7.1 as well ----------------------------


def test_the_bookmark_statement_of_171_still_runs_after_the_upgrade(db_path: Path) -> None:
    open_store(db_path).close()

    sql(db_path, SET_CURSOR_SQL_171, (SHARED, 500, int(NOW), None))
    sql(db_path, SET_CURSOR_SQL_171, (SHARED, 0, int(NOW) + 60, int(NOW) + 60))

    assert sql(db_path, "SELECT storage_id, after_file_id, started_at, finished_at FROM reconcile") == [
        (SHARED, 0, int(NOW), int(NOW) + 60)
    ]


# -- case 11: an incomplete mount list (E-47-11) ------------------------------------


def two_storage_setup(store: Store, mount_list: MountResult) -> tuple[_MountFiles, int, int]:
    """Two team folders on the shared storage and one single storage, one real deletion on each."""
    per_root = {ROOTS[0]: [fid(0, k) for k in range(3)], ROOTS[1]: [fid(1, k) for k in range(3)]}
    seed_team_folders(store, per_root)
    gone_shared = fid(0, 0) + 1
    store.record(gone_shared, meta(gone_shared, storage=SHARED, root=ROOTS[0]), "indexed", content_hash="g3")
    kept_single = [70_001, 70_002]
    gone_single = 70_003
    for i in [*kept_single, gone_single]:
        store.record(i, meta(i, storage=SINGLE, root=SINGLE_ROOT), "indexed", content_hash=f"h{i}")
    files = _MountFiles(
        files={
            (SHARED, ROOTS[0]): list(per_root[ROOTS[0]]),
            (SHARED, ROOTS[1]): list(per_root[ROOTS[1]]),
            (SINGLE, SINGLE_ROOT): list(kept_single),
        },
        mount_list=mount_list,
        absent={gone_shared, gone_single},
    )
    return files, gone_shared, gone_single


def two_storage_mounts() -> tuple[Mount, ...]:
    return (
        Mount(storage_id=SHARED, root_id=ROOTS[0], overridden_root=ROOTS[0]),
        Mount(storage_id=SHARED, root_id=ROOTS[1], overridden_root=ROOTS[1]),
        Mount(storage_id=SINGLE, root_id=SINGLE_ROOT, overridden_root=SINGLE_ROOT),
    )


async def test_a_discarded_entry_of_a_shared_storage_blocks_its_deletions_only(store: Store) -> None:
    # The field is new in 1.7.2; on 1.7.1 this construction fails with a
    # TypeError, which is the one red reason here that is not an assertion.
    mount_list = cast("Any", MountResult)(
        mounts=two_storage_mounts(), discarded=1, discarded_storages=frozenset({SHARED})
    )
    files, _, gone_single = two_storage_setup(store, mount_list)
    queue = _Queue(files)

    await build(store, files, queue).run_once()

    assert queue.kinds_of(KIND_DELETE) == [gone_single]


async def test_a_discarded_entry_without_a_readable_storage_behaves_like_171(store: Store) -> None:
    files, gone_shared, gone_single = two_storage_setup(store, MountResult(mounts=two_storage_mounts(), discarded=1))
    queue = _Queue(files)

    await build(store, files, queue).run_once()

    assert sorted(queue.kinds_of(KIND_DELETE)) == [gone_shared, gone_single]


# -- case 12: the quiet state after a whole cycle ---------------------------------


async def test_the_second_cycle_on_a_quiet_instance_finds_nothing(
    store: Store, db_path: Path, info_log: pytest.LogCaptureFixture
) -> None:
    _, files = shared_setup(store)
    queue = _Queue(files)
    clock = _Clock()
    reconcile = build(store, files, queue, clock=clock)

    first = await reconcile.run_once()
    assert first.state == ROUND_WALKED
    info_log.clear()
    queue.requeues.clear()
    clock.now = NOW + 49 * HOUR

    second = await reconcile.run_once()

    assert second.state == ROUND_WALKED
    assert second.stale == 0
    assert second.missing == 0
    assert queue.kinds_of(KIND_DELETE) == []
    assert sql(db_path, "SELECT COUNT(*) FROM files WHERE deleted_at IS NOT NULL") == [(0,)]
    lines = mount_done_lines(info_log)
    for root in ROOTS:
        found = [line for line in lines if f"storage={SHARED} root={root} " in line]
        assert len(found) == 1, f"no mount line for root {root}: {lines}"
        unchanged = re.search(r"unchanged=(\d+)", found[0])
        assert unchanged is not None
        assert int(unchanged.group(1)) > 0
        assert " stale=0 missing=0 " in found[0]
