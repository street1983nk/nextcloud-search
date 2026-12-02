"""Issue #64, the self heal: an instance the loop of 1.7.1 hit, after the update.

The state database of such an instance carries four kinds of rows that the
reconcile of 1.7.2 meets on its first cycle, and each one has its own rule
(E-47-01 and E-47-03 in 47-CONTEXT.md):

- living rows whose etag matches the page: never work again;
- tombstones of files Nextcloud still has (the deletions 1.7.1 executed by
  mistake): work exactly once, through the ordinary comparison;
- living rows whose attempts the loop drove up (1290 at the reporter): never
  work and never given up because of that number;
- failed(repeatedly_stuck) written against the etag of the page, with the
  Nextcloud side written off as well: offered once more, only on a storage
  the first complete 1.7.2 cycle found shared, and never a second time, which
  a mark in the meta table carries (REOFFER_STUCK_MARK).

The state is sown through Store.record, Store.give_up and targeted UPDATEs on
a connection of the test's own (tombstone, attempts), the pages are cut out of
a set of files per (storage, root) by the fakes of
tests/test_reconcile_shared_storage.py, and the written off verdict of the
Nextcloud side travels on the page rows like the companion sends it.

The meta key is spelled out here instead of imported, so that every test of
this file runs against the tree before the mark exists and fails for its own
reason; one test holds the literal against the constant.
"""

from __future__ import annotations

import dataclasses
import importlib
import json
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from findling.nc.files import Mount, MountResult, SliceResult
from findling.nc.queue import KIND_CONTENT, KIND_DELETE, QueueStats
from findling.store.repo import Store, open_store
from findling.worker.reconcile import ROUND_QUEUE_BUSY, ROUND_WALKED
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
    etag_of,
    meta,
    shared_mounts,
    sql,
)

HOUR = 3600.0
MARK_KEY = "reoffer_stuck_1_7_2"
STUCK = ("failed", "repeatedly_stuck")

# Where the sown rows sit: index into ROOTS -> file ids. Two living rows per
# team folder, the rest spread so that a stop after the fourth mount leaves
# offers on both sides of it.
LIVING = {index: [20_000 + 10 * index + k for k in range(2)] for index in range(len(ROOTS))}
TOMBSTONES = {index: [30_000 + index] for index in range(6)}
INFLATED = {6: [40_006], 7: [40_007]}
STUCK_SHARED = {1: [50_001], 5: [50_005], 8: [50_008]}
STUCK_SINGLE = [70_501, 70_502]
LIVING_SINGLE = [70_101]
INFLATED_ATTEMPTS = 1290


def _flat(by_index: dict[int, list[int]]) -> list[int]:
    return [i for ids in by_index.values() for i in ids]


@dataclass
class _HealFiles(_MountFiles):
    """The file query with the verdict of the Nextcloud side on the page rows.

    ``written_off`` are the files Nextcloud holds as failed(repeatedly_stuck);
    ``events`` is shared with the queue fake, so a test can read whether the
    quiet gate was asked in front of every page.
    """

    written_off: set[int] = field(default_factory=set[int])
    events: list[str] = field(default_factory=list[str])

    async def page(self, *, storage: int, root: int, after: int, limit: int) -> SliceResult:
        self.events.append("page")
        result = await super().page(storage=storage, root=root, after=after, limit=limit)
        rows = tuple(
            dataclasses.replace(r, state=STUCK[0], reason=STUCK[1]) if r.file_id in self.written_off else r
            for r in result.files
        )
        return dataclasses.replace(result, files=rows)


class _GateQueue(_Queue):
    """The queue fake of the shared tests, writing every question of the quiet gate into the events."""

    def __init__(self, files: _HealFiles) -> None:
        super().__init__(files)
        self.heal = files

    async def stats(self) -> QueueStats:
        self.heal.events.append("gate")
        return await super().stats()

    def content(self) -> Counter[int]:
        return Counter(self.kinds_of(KIND_CONTENT))


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "state.db"


@pytest.fixture
def store(db_path: Path) -> Iterator[Store]:
    opened = open_store(db_path)
    yield opened
    opened.close()


def _give_up_here(store: Store, file_id: int, *, storage: int, root: int) -> None:
    store.give_up(
        file_id,
        storage_id=storage,
        root_id=root,
        mime="application/pdf",
        size=1024,
        mtime=1_700_000_000,
        etag=etag_of(file_id),
        state=STUCK[0],
        reason=STUCK[1],
    )


def sow_issue_64(store: Store, db_path: Path, *, with_single: bool = True) -> _HealFiles:
    """The state of an instance 1.7.1 hit, and the pages Nextcloud serves for it."""
    per_root: dict[int, list[int]] = {root: [] for root in ROOTS}
    for kind in (LIVING, TOMBSTONES, INFLATED, STUCK_SHARED):
        for index, ids in kind.items():
            per_root[ROOTS[index]].extend(ids)
    for index in range(len(ROOTS)):
        root = ROOTS[index]
        for i in LIVING[index] + TOMBSTONES.get(index, []) + INFLATED.get(index, []):
            store.record(i, meta(i, storage=SHARED, root=root), "indexed", content_hash=f"h{i}")
        for i in STUCK_SHARED.get(index, []):
            _give_up_here(store, i, storage=SHARED, root=root)
    for i in _flat(TOMBSTONES):
        sql(db_path, "UPDATE files SET deleted_at = ? WHERE file_id = ?", (int(NOW - 30 * HOUR), i))
    for i in _flat(INFLATED):
        sql(db_path, "UPDATE files SET attempts = ? WHERE file_id = ?", (INFLATED_ATTEMPTS, i))

    files: dict[tuple[int, int], list[int]] = {(SHARED, root): sorted(ids) for root, ids in per_root.items()}
    mounts = list(shared_mounts())
    written_off = set(_flat(STUCK_SHARED))
    if with_single:
        for i in LIVING_SINGLE:
            store.record(i, meta(i, storage=SINGLE, root=SINGLE_ROOT), "indexed", content_hash=f"h{i}")
        for i in STUCK_SINGLE:
            _give_up_here(store, i, storage=SINGLE, root=SINGLE_ROOT)
        files[(SINGLE, SINGLE_ROOT)] = sorted(LIVING_SINGLE + STUCK_SINGLE)
        mounts.append(Mount(storage_id=SINGLE, root_id=SINGLE_ROOT, overridden_root=SINGLE_ROOT))
        written_off |= set(STUCK_SINGLE)
    return _HealFiles(files=files, mount_list=MountResult(mounts=tuple(mounts)), written_off=written_off)


def expected_offers() -> set[int]:
    """The upper bound of E-47-01 plus E-47-03: the sown wrong deletions and the stuck files of the shared storage."""
    return set(_flat(TOMBSTONES)) | set(_flat(STUCK_SHARED))


def state_of(db_path: Path, file_id: int) -> tuple[str, str | None, int, int | None]:
    rows = sql(db_path, "SELECT state, reason, attempts, deleted_at FROM files WHERE file_id = ?", (file_id,))
    assert rows, f"no row for {file_id}"
    state, reason, attempts, deleted_at = rows[0]
    return str(state), None if reason is None else str(reason), int(attempts), deleted_at


def the_poller_answers(store: Store, *, stuck_again: bool) -> None:
    """What the poller writes for the offered files: the restores indexed, the stuck ones as it judges them."""
    for index, ids in TOMBSTONES.items():
        for i in ids:
            store.record(i, meta(i, storage=SHARED, root=ROOTS[index]), "indexed", content_hash=f"h{i}")
    for index, ids in STUCK_SHARED.items():
        for i in ids:
            if stuck_again:
                store.record(i, meta(i, storage=SHARED, root=ROOTS[index]), STUCK[0], STUCK[1])
            else:
                store.record(i, meta(i, storage=SHARED, root=ROOTS[index]), "indexed", content_hash=f"h{i}")


def mark_of(store: Store) -> str | None:
    return store.read_meta().get(MARK_KEY)


# -- round 1 after the update ------------------------------------------------------


async def test_round_one_offers_the_wrong_deletions_and_the_stuck_files_of_the_shared_storage(
    store: Store, db_path: Path
) -> None:
    # RED before 47-08: the three stuck files carry a verdict here with the
    # etag of the page, the comparison reads them as unchanged.
    files = sow_issue_64(store, db_path)
    queue = _GateQueue(files)

    result = await build(store, files, queue).run_once()

    assert result.state == ROUND_WALKED
    content = queue.content()
    assert set(content) == expected_offers()
    assert sum(content.values()) <= len(expected_offers()), "more extractions than sown wrong deletions"
    assert max(content.values()) == 1
    assert queue.kinds_of(KIND_DELETE) == []
    assert not set(content) & set(STUCK_SINGLE), "a stuck file of a single storage was offered"


async def test_living_rows_and_inflated_attempts_are_never_work_and_never_given_up(store: Store, db_path: Path) -> None:
    # Already green on 47-07, kept as a watcher (E-47-01, T-47-21).
    files = sow_issue_64(store, db_path)
    queue = _GateQueue(files)
    reconcile = build(store, files, queue)

    result = await reconcile.run_once()

    assert result.state == ROUND_WALKED
    assert result.given_up == 0
    content = set(queue.content())
    assert not content & set(_flat(LIVING)), "a living row with a matching etag was extracted again"
    assert not content & set(_flat(INFLATED)), "a row with inflated attempts was handed over"
    for i in _flat(INFLATED):
        assert state_of(db_path, i) == ("indexed", None, INFLATED_ATTEMPTS, None)
    for i in _flat(LIVING):
        assert state_of(db_path, i)[0] == "indexed"


# -- round 2: rest ---------------------------------------------------------------


@pytest.mark.parametrize("stuck_again", [True, False], ids=["written-off-again", "indexed"])
async def test_the_next_cycle_offers_nothing_even_when_the_stuck_files_are_written_off_again(
    store: Store, db_path: Path, *, stuck_again: bool
) -> None:
    files = sow_issue_64(store, db_path)
    queue = _GateQueue(files)
    clock = _Clock()
    reconcile = build(store, files, queue, clock=clock)
    assert (await reconcile.run_once()).state == ROUND_WALKED
    assert set(queue.content()) == expected_offers()
    assert mark_of(store) == "done", "a whole cycle walked under the mark and the mark is not done"

    the_poller_answers(store, stuck_again=stuck_again)
    files.written_off = set(_flat(STUCK_SHARED)) | set(STUCK_SINGLE) if stuck_again else set(STUCK_SINGLE)
    before = len(queue.requeues)
    clock.now = NOW + 49 * HOUR

    again = await reconcile.run_once()

    assert again.state == ROUND_WALKED
    assert queue.requeues[before:] == [], "the second cycle handed work over again"
    assert mark_of(store) == "done"


async def test_a_stop_in_mount_four_offers_no_file_twice(store: Store, db_path: Path) -> None:
    files = sow_issue_64(store, db_path)
    queue = _GateQueue(files)
    queue.hold_after_root = ROOTS[3]
    clock = _Clock()
    reconcile = build(store, files, queue, clock=clock, slice_size=2)

    first = await reconcile.run_once()

    assert first.state == ROUND_QUEUE_BUSY
    mark = mark_of(store)
    assert mark is not None
    assert mark != "done", "the mark went to done on a cycle that a stop ended"
    assert json.loads(mark)["storages"] == [SHARED]

    queue.hold_after_root = None
    clock.now = NOW + 600.0
    second = await reconcile.run_once()

    assert second.state == ROUND_WALKED
    content = queue.content()
    assert set(content) == expected_offers()
    # The resume walks mounts 1 to 3 again from the front, the way of 1.7.1
    # (E-47-12): a tombstone there that the poller has not restored yet is
    # handed over again like in 1.7.1. The once-only promise of the mark
    # holds for the stuck files.
    twice = [i for i in _flat(STUCK_SHARED) if content[i] != 1]
    assert twice == [], f"stuck files offered other than once: {twice}"
    assert all(content[i] >= 1 for i in _flat(TOMBSTONES))
    assert mark_of(store) == "done"


async def test_a_page_walked_again_does_not_offer_a_stuck_file_twice(store: Store, db_path: Path) -> None:
    # The abort between the handover and the bookmark costs one repeated page
    # (reconcile.py, _walk). For a stuck file that repetition must not be a
    # second offer, which the per file mark carries.
    files = sow_issue_64(store, db_path)
    queue = _GateQueue(files)
    queue.hold_after_root = ROOTS[3]
    clock = _Clock()
    reconcile = build(store, files, queue, clock=clock, slice_size=2)
    assert (await reconcile.run_once()).state == ROUND_QUEUE_BUSY
    offered_before = set(queue.content())
    assert 50_001 in offered_before

    sql(
        db_path,
        "UPDATE reconcile_mounts SET after_file_id = 0, finished_at = NULL WHERE storage_id = ? AND root_id = ?",
        (SHARED, ROOTS[1]),
    )
    queue.hold_after_root = None
    clock.now = NOW + 600.0
    assert (await reconcile.run_once()).state == ROUND_WALKED

    content = queue.content()
    for index, ids in STUCK_SHARED.items():
        for i in ids:
            assert content[i] == 1, f"stuck file of mount {index} offered {content[i]} times"


# -- when the mark is fixed --------------------------------------------------------


async def test_a_first_round_with_a_refused_entry_fixes_no_mark(store: Store, db_path: Path) -> None:
    files = sow_issue_64(store, db_path)
    complete = files.mount_list
    files.mount_list = dataclasses.replace(complete, discarded=1)
    queue = _GateQueue(files)
    clock = _Clock()
    reconcile = build(store, files, queue, clock=clock)

    await reconcile.run_once()

    assert MARK_KEY not in store.read_meta(), "the set of shared storages was taken from an incomplete list"
    assert not set(queue.content()) & set(_flat(STUCK_SHARED))

    # The next cycle has the whole list: the mark is fixed there, on storage 3
    # only, and the stuck files of that storage get their one offer.
    files.mount_list = complete
    clock.now = NOW + 49 * HOUR
    before = len(queue.requeues)
    assert (await reconcile.run_once()).state == ROUND_WALKED

    offered = {i for ids, kind in queue.requeues[before:] if kind == KIND_CONTENT for i in ids}
    assert set(_flat(STUCK_SHARED)) <= offered
    assert not offered & set(STUCK_SINGLE)
    assert mark_of(store) == "done"


async def test_a_mark_fixed_in_the_middle_of_a_cycle_waits_for_the_mounts_walked_before_it(
    store: Store, db_path: Path
) -> None:
    # Round 1 has a refused entry and stops in mount 4: mounts 1 to 3 finish
    # without the mark. Round 2 has the whole list and fixes the mark; the
    # resume walks mounts 1 to 3 again from the front, the way of 1.7.1
    # (E-47-12), so mount 2 runs under the mark and its stuck file gets its
    # offer in round 2 already.
    files = sow_issue_64(store, db_path)
    complete = files.mount_list
    files.mount_list = dataclasses.replace(complete, discarded=1)
    queue = _GateQueue(files)
    queue.hold_after_root = ROOTS[3]
    clock = _Clock()
    reconcile = build(store, files, queue, clock=clock, slice_size=2)
    assert (await reconcile.run_once()).state == ROUND_QUEUE_BUSY
    assert MARK_KEY not in store.read_meta()
    assert 50_001 not in queue.content()

    files.mount_list = complete
    queue.hold_after_root = None
    clock.now = NOW + 600.0
    assert (await reconcile.run_once()).state == ROUND_WALKED
    mark = mark_of(store)
    assert mark is not None
    assert queue.content()[50_001] == 1, "mount 2 did not run again under the mark in round 2"
    # Mount 4 resumed a walk that began before the mark (V-RS-01): the mark
    # waits for the next cycle to walk it from the front.
    assert mark != "done", "the mark closed although mount 4 resumed a walk begun before it"

    clock.now = NOW + 49 * HOUR
    assert (await reconcile.run_once()).state == ROUND_WALKED

    content = queue.content()
    assert content[50_001] == 1, "the stuck file of a mount walked before the mark never got its offer"
    for i in (50_005, 50_008):
        assert content[i] == 1
    assert mark_of(store) == "done"


async def test_a_mount_resumed_from_a_walk_begun_before_the_mark_keeps_it_open(
    store: Store, db_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Finding V-RS-01 (E-47-13): round 1 has a refused entry and stops after
    # page one of mount 1, which carries a stuck file. Round 2 has the whole
    # list, fixes the mark and resumes mount 1 at its bookmark, behind the
    # stuck file. Mount 1 then finishes after the mark, but its walk began
    # before it: the stuck file was never compared under the mark, so round 2
    # must not close it, and the next cycle has to offer that file once.
    stuck_first = 19_999  # sorts first in mount 1, so it sits on page one
    monkeypatch.setitem(STUCK_SHARED, 0, [stuck_first])
    files = sow_issue_64(store, db_path)
    complete = files.mount_list
    files.mount_list = dataclasses.replace(complete, discarded=1)
    queue = _GateQueue(files)
    queue.hold_after_root = ROOTS[0]
    clock = _Clock()
    reconcile = build(store, files, queue, clock=clock, slice_size=2)
    assert (await reconcile.run_once()).state == ROUND_QUEUE_BUSY
    assert MARK_KEY not in store.read_meta()
    assert store.reconcile_cursor(SHARED, ROOTS[0]).after_file_id > stuck_first

    files.mount_list = complete
    queue.hold_after_root = None
    clock.now = NOW + 600.0
    assert (await reconcile.run_once()).state == ROUND_WALKED
    assert queue.content()[stuck_first] == 0
    mark = mark_of(store)
    assert mark is not None
    assert mark != "done", "the mark closed although mount 1 resumed a walk begun before it"

    clock.now = NOW + 49 * HOUR
    assert (await reconcile.run_once()).state == ROUND_WALKED

    content = queue.content()
    assert content[stuck_first] == 1, "the stuck file before the bookmark of the resumed mount never got its offer"
    for i in _flat(STUCK_SHARED):
        assert content[i] == 1, f"stuck file {i} offered {content[i]} times"
    assert mark_of(store) == "done"


async def test_a_fresh_installation_without_a_shared_storage_goes_straight_to_done(store: Store, db_path: Path) -> None:
    for i in LIVING_SINGLE:
        store.record(i, meta(i, storage=SINGLE, root=SINGLE_ROOT), "indexed", content_hash=f"h{i}")
    for i in STUCK_SINGLE:
        _give_up_here(store, i, storage=SINGLE, root=SINGLE_ROOT)
    files = _HealFiles(
        files={(SINGLE, SINGLE_ROOT): sorted(LIVING_SINGLE + STUCK_SINGLE)},
        mount_list=MountResult(mounts=(Mount(storage_id=SINGLE, root_id=SINGLE_ROOT, overridden_root=SINGLE_ROOT),)),
        written_off=set(STUCK_SINGLE),
    )
    queue = _GateQueue(files)

    result = await build(store, files, queue).run_once()

    assert result.state == ROUND_WALKED
    assert queue.requeues == []
    assert mark_of(store) == "done"


async def test_the_mark_key_is_the_constant_of_the_reconcile() -> None:
    module = importlib.import_module("findling.worker.reconcile")
    assert getattr(module, "REOFFER_STUCK_MARK", None) == MARK_KEY


# -- throttled like an ordinary walk ------------------------------------------------


async def test_the_offers_travel_page_by_page_behind_the_quiet_gate(store: Store, db_path: Path) -> None:
    files = sow_issue_64(store, db_path)
    queue = _GateQueue(files)

    result = await build(store, files, queue, slice_size=2).run_once()

    assert result.state == ROUND_WALKED
    content = [ids for ids, kind in queue.requeues if kind == KIND_CONTENT]
    assert set().union(*content) == expected_offers()
    assert len(content) > 1, "the offers did not spread over several pages"
    assert all(len(ids) <= 2 for ids in content), "one handover carried more than a page"
    pages = [n for n, event in enumerate(files.events) if event == "page"]
    assert len(pages) == result.slices
    for n in pages:
        assert n > 0, "the first page was asked without the quiet gate"
        assert files.events[n - 1] == "gate", f"page {pages.index(n) + 1} skipped the quiet gate"
