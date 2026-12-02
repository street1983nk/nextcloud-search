"""The store side of issue #64: one reconcile bookmark per mount, and a root filter.

1.7.1 kept one bookmark per storage in the table ``reconcile``. Several mounts
on one storage (team folders in the root jail) shared it, so a mount resumed
where another one had stopped. 1.7.2 keeps the bookmark per (storage, root) in
the additive table ``reconcile_mounts`` and leaves the old table alone: it is
neither read nor written any more, so the hanging row of an affected instance
blocks nothing, and a downgrade to 1.7.1 still finds the table its upsert needs.

The positions of the old table are not carried over. A position there belongs
to whichever mount wrote last, so copying it to every mount would make the
others skip files, which is the defect itself. Losing a bookmark costs one
repeated walk and never a document; that the repetition only finds unchanged
files is proven against the walk in test_reconcile_mount_bookmarks.py (47-06),
this file covers the table side.

``gone_in_range`` without a root runs the statement of 1.7.1 byte for byte. With
a root it keeps rows of that root and rows whose root no listed mount carries
(the node id of a share, which an event wrote as root_id); rows of the other
listed mounts on the same storage are never a deletion candidate of this one.

The statements of 1.7.1 below are literals copied from the tree of the tag, so
the probes hold against the old release and not against whatever the current
tree calls by that name.
"""

from __future__ import annotations

import sqlite3
import threading
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any, cast

import pytest

from findling.store import repo as repo_module
from findling.store.repo import FileMeta, Store, open_store

SHARED = 3
OTHER = 9
ROOT_A = 101
ROOT_B = 102
SHARE_ROOT = 999
NOW = 1_800_000_000

# backend/src/findling/store/repo.py of v1.7.1, _GONE_IN_RANGE_SQL, lines 765-772.
GONE_IN_RANGE_SQL_171 = """
SELECT file_id FROM files
 WHERE storage_id = ?
   AND file_id > ?
   AND (? = 1 OR file_id <= ?)
   AND deleted_at IS NULL
 ORDER BY file_id
"""

# backend/src/findling/store/repo.py of v1.7.1, _SET_RECONCILE_CURSOR_SQL, lines 781-790.
SET_CURSOR_SQL_171 = """
INSERT INTO reconcile (storage_id, after_file_id, started_at, finished_at)
VALUES (?, ?, ?, ?)
ON CONFLICT(storage_id) DO UPDATE SET
    after_file_id = excluded.after_file_id,
    started_at    = CASE WHEN reconcile.after_file_id = 0
                         THEN excluded.started_at ELSE reconcile.started_at END,
    finished_at   = excluded.finished_at
"""

# The row the reporter of #64 carried: storage 3 stuck mid-walk at 283449.
HANGING_ROW = (SHARED, 283_449, NOW - 86_400, None)


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "state.db"


@pytest.fixture
def store(db_path: Path) -> Iterator[Store]:
    opened = open_store(db_path)
    yield opened
    opened.close()


def api(store: Store) -> Any:
    """The store, untyped, for the one test that hands it values of the wrong type on purpose."""
    return cast("Any", store)


def meta(file_id: int, *, storage: int = SHARED, root: int = ROOT_A) -> FileMeta:
    return FileMeta(
        storage_id=storage,
        root_id=root,
        path=f"files/doc-{file_id}.pdf",
        title=f"doc-{file_id}.pdf",
        mime="application/pdf",
        size=1024,
        mtime=1_700_000_000,
        etag=f"e{file_id}",
    )


def seed(store: Store, file_id: int, *, storage: int = SHARED, root: int = ROOT_A) -> None:
    store.record(file_id, meta(file_id, storage=storage, root=root), "indexed", content_hash=f"h{file_id}")


def sql(path: Path, statement: str, params: Sequence[Any] = ()) -> list[tuple[Any, ...]]:
    """One statement on a connection of its own, closed at once."""
    connection = sqlite3.connect(path, autocommit=True)
    try:
        return list(connection.execute(statement, tuple(params)))
    finally:
        connection.close()


def tables(path: Path) -> set[str]:
    return {name for (name,) in sql(path, "SELECT name FROM sqlite_master WHERE type = 'table'")}


def mount_rows(path: Path) -> list[tuple[Any, ...]]:
    return sql(
        path,
        "SELECT storage_id, root_id, after_file_id, started_at, finished_at FROM reconcile_mounts "
        "ORDER BY storage_id, root_id",
    )


def old_rows(path: Path) -> list[tuple[Any, ...]]:
    return sql(path, "SELECT storage_id, after_file_id, started_at, finished_at FROM reconcile ORDER BY storage_id")


def a_171_database(path: Path, *rows: tuple[int, int, int | None, int | None]) -> None:
    """A state.db in the layout of 1.7.1: no reconcile_mounts, the old table with the given rows."""
    open_store(path).close()
    sql(path, "DROP TABLE IF EXISTS reconcile_mounts")
    sql(path, "DELETE FROM reconcile")
    for values in rows:
        sql(
            path,
            "INSERT INTO reconcile (storage_id, after_file_id, started_at, finished_at) VALUES (?, ?, ?, ?)",
            values,
        )


# -- the bookmark per mount ----------------------------------------------------------


def test_two_mounts_on_one_storage_keep_bookmarks_of_their_own(store: Store) -> None:
    store.set_reconcile_cursor(SHARED, ROOT_A, 500, at=NOW)

    first = store.reconcile_cursor(SHARED, ROOT_A)
    second = store.reconcile_cursor(SHARED, ROOT_B)

    assert (first.storage_id, first.root_id, first.after_file_id) == (SHARED, ROOT_A, 500)
    assert (second.storage_id, second.root_id, second.after_file_id) == (SHARED, ROOT_B, 0)
    assert second.started_at is None
    assert second.finished_at is None


def test_the_start_of_a_walk_survives_its_pages_and_a_new_walk_restamps_it(store: Store, db_path: Path) -> None:
    store.set_reconcile_cursor(SHARED, ROOT_A, 500, at=NOW)
    store.set_reconcile_cursor(SHARED, ROOT_A, 900, at=NOW + 60)
    store.set_reconcile_cursor(SHARED, ROOT_A, 0, finished=True, at=NOW + 120)
    store.set_reconcile_cursor(SHARED, ROOT_A, 300, at=NOW + 7200)

    assert mount_rows(db_path) == [(SHARED, ROOT_A, 300, NOW + 7200, None)]


def test_finishing_one_mount_stamps_only_that_mount(store: Store, db_path: Path) -> None:
    store.set_reconcile_cursor(SHARED, ROOT_A, 500, at=NOW)
    store.set_reconcile_cursor(SHARED, ROOT_B, 700, at=NOW)
    store.set_reconcile_cursor(SHARED, ROOT_A, 0, finished=True, at=NOW + 60)

    assert mount_rows(db_path) == [
        (SHARED, ROOT_A, 0, NOW, NOW + 60),
        (SHARED, ROOT_B, 700, NOW, None),
    ]


def test_the_bookmark_of_172_never_writes_the_old_table(store: Store, db_path: Path) -> None:
    store.set_reconcile_cursor(SHARED, ROOT_A, 500, at=NOW)
    store.set_reconcile_cursor(SHARED, ROOT_A, 0, finished=True, at=NOW + 60)

    assert old_rows(db_path) == []


def test_reconcile_state_counts_unfinished_mounts_and_the_latest_finish(store: Store) -> None:
    store.set_reconcile_cursor(SHARED, ROOT_A, 500, at=NOW)
    store.set_reconcile_cursor(SHARED, ROOT_B, 0, finished=True, at=NOW + 10)
    store.set_reconcile_cursor(OTHER, 901, 0, finished=True, at=NOW + 90)
    store.set_reconcile_cursor(OTHER, 902, 12, at=NOW)

    state = store.reconcile_state()

    assert state.unfinished == 2
    assert state.last_finished_at == NOW + 90


def test_reconcile_state_does_not_read_the_old_table(db_path: Path) -> None:
    # A hanging row and a finished row of 1.7.1: neither may make the walk due
    # for good nor claim that a cycle of 1.7.2 already went through.
    a_171_database(db_path, HANGING_ROW, (OTHER, 0, NOW - 7200, NOW - 3600))

    opened = open_store(db_path)
    try:
        state = opened.reconcile_state()
    finally:
        opened.close()

    assert state.unfinished == 0
    assert state.last_finished_at is None


def test_rewind_puts_every_mount_back_to_the_front_and_keeps_the_finish(store: Store, db_path: Path) -> None:
    # A page written after a finish clears the finish, as the upsert of 1.7.1
    # did, so a row that is mid-walk and carries a finish stamp can only be
    # written directly; it is the one that shows the rewind leaves finished_at.
    store.set_reconcile_cursor(SHARED, ROOT_A, 0, finished=True, at=NOW)
    store.set_reconcile_cursor(SHARED, ROOT_A, 500, at=NOW + 60)
    store.set_reconcile_cursor(SHARED, ROOT_B, 700, at=NOW + 60)
    store.set_reconcile_cursor(OTHER, 901, 0, finished=True, at=NOW + 30)
    sql(
        db_path,
        "INSERT INTO reconcile_mounts (storage_id, root_id, after_file_id, started_at, finished_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (OTHER, 902, 77, NOW, NOW - 10),
    )

    store.rewind_reconcile_walk()

    assert mount_rows(db_path) == [
        (SHARED, ROOT_A, 0, NOW + 60, None),
        (SHARED, ROOT_B, 0, NOW + 60, None),
        (OTHER, 901, 0, NOW + 30, NOW + 30),
        (OTHER, 902, 0, NOW, NOW - 10),
    ]
    assert store.reconcile_state().unfinished == 0


def test_rewind_leaves_the_old_table_alone(db_path: Path) -> None:
    a_171_database(db_path, HANGING_ROW)

    opened = open_store(db_path)
    try:
        opened.rewind_reconcile_walk()
    finally:
        opened.close()

    assert old_rows(db_path) == [HANGING_ROW]
    assert "reconcile_mounts" in tables(db_path)


def test_forgetting_a_storage_drops_every_mount_of_it_and_nothing_else(store: Store, db_path: Path) -> None:
    store.set_reconcile_cursor(SHARED, ROOT_A, 500, at=NOW)
    store.set_reconcile_cursor(SHARED, ROOT_B, 0, finished=True, at=NOW)
    store.set_reconcile_cursor(OTHER, 901, 12, at=NOW)

    store.forget_storage(SHARED)

    assert mount_rows(db_path) == [(OTHER, 901, 12, NOW, None)]


def test_an_unlisted_mount_of_a_listed_storage_loses_its_bookmark(store: Store, db_path: Path) -> None:
    # P4: a team folder was deleted in the middle of its walk. Its storage is
    # still listed through the other team folders, so the storage rule of 1.7.1
    # would keep the row above zero forever and the walk would stay due.
    seed(store, 10, root=ROOT_A)
    seed(store, 20, root=ROOT_B)
    store.set_reconcile_cursor(SHARED, ROOT_A, 0, finished=True, at=NOW)
    store.set_reconcile_cursor(SHARED, ROOT_B, 4711, at=NOW)
    assert store.reconcile_state().unfinished == 1

    store.drop_orphan_bookmarks(frozenset({(SHARED, ROOT_A)}))

    assert mount_rows(db_path) == [(SHARED, ROOT_A, 0, NOW, NOW)]
    assert store.reconcile_state().unfinished == 0


def test_an_unlisted_storage_keeps_the_rule_of_171(store: Store, db_path: Path) -> None:
    # Storage 5 is not listed but still has a living row: whether its documents
    # go is the sweep's decision, so its bookmarks stay. Storage 9 is neither
    # listed nor living and loses every bookmark, mirror and stamp.
    seed(store, 50, storage=5, root=501)
    store.set_reconcile_cursor(SHARED, ROOT_A, 0, finished=True, at=NOW)
    store.set_reconcile_cursor(5, 501, 12, at=NOW)
    store.set_reconcile_cursor(5, 502, 13, at=NOW)
    store.set_reconcile_cursor(OTHER, 901, 4711, at=NOW)
    store.set_reconcile_cursor(OTHER, 902, 0, finished=True, at=NOW)
    store.record_mount(OTHER, 901, 0, 5)
    store.mark_vanished(OTHER, NOW)

    store.drop_orphan_bookmarks(frozenset({(SHARED, ROOT_A)}))

    assert mount_rows(db_path) == [
        (SHARED, ROOT_A, 0, NOW, NOW),
        (5, 501, 12, NOW, None),
        (5, 502, 13, NOW, None),
    ]
    assert sql(db_path, "SELECT storage_id FROM mounts") == []
    assert sql(db_path, "SELECT storage_id FROM vanished_storages") == []


def test_dropping_orphans_never_touches_the_old_table(db_path: Path) -> None:
    a_171_database(db_path, HANGING_ROW, (OTHER, 0, NOW, NOW))

    opened = open_store(db_path)
    try:
        opened.drop_orphan_bookmarks(frozenset({(SHARED, ROOT_A)}))
    finally:
        opened.close()

    assert old_rows(db_path) == [HANGING_ROW, (OTHER, 0, NOW, NOW)]


# -- the root filter of gone_in_range -----------------------------------------------


def test_gone_in_range_without_a_root_runs_the_statement_of_171(store: Store, db_path: Path) -> None:
    assert repo_module._GONE_IN_RANGE_SQL == GONE_IN_RANGE_SQL_171
    for file_id, root in ((10, ROOT_A), (20, ROOT_B), (30, SHARE_ROOT), (40, ROOT_A)):
        seed(store, file_id, root=root)
    seed(store, 15, storage=OTHER, root=901)
    store.tombstone(40, NOW)

    gone = store.gone_in_range(SHARED, 0, 50, final=True, present=set())

    expected = [int(r[0]) for r in sql(db_path, GONE_IN_RANGE_SQL_171, (SHARED, 0, 1, 50))]
    assert gone == expected == [10, 20, 30]


def test_gone_in_range_with_a_root_keeps_its_own_and_unlisted_roots(store: Store) -> None:
    for file_id, root in ((10, ROOT_A), (20, ROOT_B), (30, SHARE_ROOT), (40, ROOT_A), (50, ROOT_B)):
        seed(store, file_id, root=root)
    seed(store, 15, storage=OTHER, root=ROOT_A)

    gone_a = store.gone_in_range(
        SHARED, 0, 60, final=True, present=set(), root_id=ROOT_A, listed_roots=(ROOT_A, ROOT_B)
    )
    gone_b = store.gone_in_range(SHARED, 0, 60, final=True, present={20}, root_id=ROOT_B, listed_roots=(ROOT_A, ROOT_B))

    assert gone_a == [10, 30, 40]
    assert gone_b == [30, 50]


def test_the_rooted_filter_keeps_the_bounds_of_171(store: Store) -> None:
    for file_id in (10, 20, 30, 40):
        seed(store, file_id, root=ROOT_A)

    page = store.gone_in_range(SHARED, 10, 30, final=False, present={20}, root_id=ROOT_A, listed_roots=(ROOT_A, ROOT_B))

    assert page == [30]


def test_the_rooted_filter_never_returns_a_tombstone(store: Store) -> None:
    seed(store, 10, root=ROOT_A)
    seed(store, 30, root=SHARE_ROOT)
    store.tombstone(10, NOW)
    store.tombstone(30, NOW)

    gone = store.gone_in_range(SHARED, 0, 50, final=True, present=set(), root_id=ROOT_A, listed_roots=(ROOT_A,))

    assert gone == []


def test_a_listed_root_of_its_own_alone_keeps_every_other_root(store: Store) -> None:
    # The mount is the only one listed on the storage: every other root is
    # unlisted and stays a candidate, exactly like the storage rule of 1.7.1.
    for file_id, root in ((10, ROOT_A), (20, ROOT_B), (30, SHARE_ROOT)):
        seed(store, file_id, root=root)

    gone = store.gone_in_range(SHARED, 0, 50, final=True, present=set(), root_id=ROOT_A, listed_roots=(ROOT_A,))

    assert gone == [10, 20, 30]


@pytest.mark.parametrize(
    ("root_id", "listed_roots"),
    [
        (ROOT_A, ()),
        (None, (ROOT_A, ROOT_B)),
    ],
)
def test_a_root_and_its_listed_roots_only_come_together(
    store: Store, root_id: int | None, listed_roots: tuple[int, ...]
) -> None:
    seed(store, 10, root=ROOT_A)

    with pytest.raises(ValueError, match="root"):
        store.gone_in_range(SHARED, 0, 50, final=True, present=set(), root_id=root_id, listed_roots=listed_roots)


@pytest.mark.parametrize(
    ("root_id", "listed_roots"),
    [
        (ROOT_A, (ROOT_A, "102) OR (1=1")),
        (ROOT_A, (ROOT_A, True)),
        ("101", (ROOT_A,)),
        (ROOT_A, (ROOT_A, 102.0)),
    ],
)
def test_the_root_list_only_takes_whole_numbers(
    store: Store, root_id: object, listed_roots: tuple[object, ...]
) -> None:
    seed(store, 10, root=ROOT_A)

    with pytest.raises(TypeError, match="integer"):
        api(store).gone_in_range(SHARED, 0, 50, final=True, present=set(), root_id=root_id, listed_roots=listed_roots)


# -- the migration and the downgrade -------------------------------------------------


def test_opening_a_171_database_adds_an_empty_table_and_keeps_the_old_row(db_path: Path) -> None:
    a_171_database(db_path, HANGING_ROW)

    open_store(db_path).close()
    open_store(db_path).close()

    assert "reconcile_mounts" in tables(db_path)
    assert mount_rows(db_path) == []
    assert old_rows(db_path) == [HANGING_ROW]
    assert sql(db_path, "SELECT value FROM meta WHERE key = 'store_schema_version'") == [("2",)]


def test_two_connections_open_a_171_database_at_the_same_time(db_path: Path) -> None:
    # The poller and the reconcile open the same file on start.
    a_171_database(db_path, HANGING_ROW)
    barrier = threading.Barrier(2)
    errors: list[BaseException] = []
    opened: list[Store] = []
    lock = threading.Lock()

    def open_one() -> None:
        barrier.wait()
        try:
            handle = open_store(db_path)
        except BaseException as exc:
            with lock:
                errors.append(exc)
            return
        with lock:
            opened.append(handle)

    threads = [threading.Thread(target=open_one) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    try:
        assert errors == []
        assert len(opened) == 2
    finally:
        for handle in opened:
            handle.close()

    assert "reconcile_mounts" in tables(db_path)
    assert mount_rows(db_path) == []
    assert old_rows(db_path) == [HANGING_ROW]


def test_after_the_upgrade_the_reconcile_counts_as_never_run(db_path: Path) -> None:
    a_171_database(db_path, (SHARED, 0, NOW - 7200, NOW - 3600))

    opened = open_store(db_path)
    try:
        state = opened.reconcile_state()
        cursor = opened.reconcile_cursor(SHARED, ROOT_A)
    finally:
        opened.close()

    assert mount_rows(db_path) == []
    assert (state.last_finished_at, state.unfinished) == (None, 0)
    assert (cursor.after_file_id, cursor.finished_at) == (0, None)


def test_the_upsert_of_171_still_runs_after_the_upgrade(db_path: Path) -> None:
    # The downgrade probe: 1.7.1 writes its bookmark with ON CONFLICT(storage_id)
    # into the old table, which needs the old primary key to stay exactly where
    # it was. What it writes must not show up in the table of 1.7.2.
    a_171_database(db_path, HANGING_ROW)
    open_store(db_path).close()

    sql(db_path, SET_CURSOR_SQL_171, (SHARED, 300_000, NOW, None))
    sql(db_path, SET_CURSOR_SQL_171, (OTHER, 0, NOW + 60, NOW + 60))

    assert old_rows(db_path) == [(SHARED, 300_000, NOW - 86_400, None), (OTHER, 0, NOW + 60, NOW + 60)]
    assert "reconcile_mounts" in tables(db_path)
    assert mount_rows(db_path) == []
