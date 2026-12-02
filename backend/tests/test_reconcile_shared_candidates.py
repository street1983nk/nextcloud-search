"""Issue #64, the delete half: root filtered candidates and the presence check.

On a storage that carries more than one listed mount, the walk of one mount
may only read files of its own root as missing, plus files whose root no listed
mount carries (an event of a share writes the node id of the share as root_id,
pattern A and pitfall P2 of the research). Every such candidate is asked about
in Nextcloud through the document key route before it becomes a delete order,
and only an id the route names as absent becomes one (pattern C). An answer
that is not there ends the round like a page that never arrived, with the
bookmark in front of the page (T-03-1201).

A storage with exactly one listed mount keeps the way of 1.7.1 to the letter:
the same statement, no presence check, the document key route never asked.

An incomplete mount list blocks the delete candidates of the one storage whose
refused entry can still be read, and of no other (E-47-11, pitfall P5). Stale
work goes on everywhere, and the round line counts the blocked storages.

The fakes come from tests/test_reconcile_shared_storage.py for the reason given
in tests/test_reconcile_mount_bookmarks.py: one place for the slice semantics.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

import pytest

from findling.nc.files import DOC_KEY_BAND, DocKeyAnswer, Mount, MountResult, SliceResult
from findling.nc.queue import KIND_CONTENT, KIND_DELETE
from findling.store.repo import Store, open_store
from findling.worker.reconcile import ROUND_NOT_DUE, ROUND_UNAVAILABLE, ROUND_WALKED
from test_reconcile_shared_storage import (
    HOUR,
    NOW,
    ROOTS,
    SHARE_ROOT,
    SHARED,
    SINGLE,
    SINGLE_ROOT,
    VALID_KEY,
    _Clock,
    _MountFiles,
    _Queue,
    build,
    fid,
    meta,
    seed_team_folders,
    shared_mounts,
    sql,
    team_files,
    two_storage_mounts,
    two_storage_setup,
)

MOUNT_DONE = "reconcile mount done"
ROUND_LINE = "reconcile round "

Answer = Callable[[tuple[int, ...]], DocKeyAnswer | None]


@dataclass
class _Probe(_MountFiles):
    """The fake of the shared storage tests, with a scripted presence answer and moves.

    ``answer`` replaces the answer built from ``absent`` when it is set, and
    sees every call with the ids of that call. ``moves`` moves a file between
    two mounts right before the first page of the named root is served, which
    is how a move inside a running round looks from the walk.
    """

    answer: Answer | None = None
    moves: dict[int, list[tuple[int, int, int]]] = field(default_factory=dict)
    band_sizes: list[int] = field(default_factory=list)

    async def page(self, *, storage: int, root: int, after: int, limit: int) -> SliceResult:
        for file_id, source, target in self.moves.pop(root, []):
            self.files[(storage, source)].remove(file_id)
            self.files[(storage, target)].append(file_id)
        return await super().page(storage=storage, root=root, after=after, limit=limit)

    async def doc_keys(self, file_ids: Any) -> DocKeyAnswer | None:
        asked = tuple(dict.fromkeys(file_ids))
        self.band_sizes.append(len(asked))
        if self.answer is None:
            return await super().doc_keys(asked)
        self.doc_key_calls += 1
        self.doc_key_asked.extend(asked)
        return self.answer(asked)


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


def probe_setup(store: Store) -> tuple[dict[int, list[int]], _Probe]:
    """Ten team folders on storage 3, three known files each, all of them on their pages."""
    per_root = team_files()
    seed_team_folders(store, per_root)
    probe = _Probe(
        files={(SHARED, root): list(ids) for root, ids in per_root.items()},
        mount_list=MountResult(mounts=shared_mounts()),
    )
    return per_root, probe


def known(store: Store, file_id: int, *, root: int, storage: int = SHARED) -> None:
    store.record(file_id, meta(file_id, storage=storage, root=root), "indexed", content_hash=f"h{file_id}")


def mount_lines(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [record.getMessage() for record in caplog.records if record.getMessage().startswith(MOUNT_DONE)]


def round_lines(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [record.getMessage() for record in caplog.records if record.getMessage().startswith(ROUND_LINE)]


def checked_of(lines: list[str], *, storage: int, root: int) -> int:
    found = [line for line in lines if f"storage={storage} root={root} " in line]
    assert len(found) == 1, f"no single mount line for {storage}/{root}: {lines}"
    match = re.search(r" checked=(\d+)$", found[0])
    assert match is not None, found[0]
    return int(match.group(1))


def bookmark(db_path: Path, storage: int, root: int) -> int:
    rows = sql(
        db_path, "SELECT after_file_id FROM reconcile_mounts WHERE storage_id = ? AND root_id = ?", (storage, root)
    )
    return 0 if not rows else int(rows[0][0])


def finished(db_path: Path, storage: int, root: int) -> int | None:
    rows = sql(
        db_path, "SELECT finished_at FROM reconcile_mounts WHERE storage_id = ? AND root_id = ?", (storage, root)
    )
    return None if not rows or rows[0][0] is None else int(rows[0][0])


def tombstones(db_path: Path) -> int:
    return int(sql(db_path, "SELECT COUNT(*) FROM files WHERE deleted_at IS NOT NULL")[0][0])


# -- the last page of the highest root --------------------------------------------


async def test_the_last_page_of_the_highest_root_reads_no_other_team_folder(store: Store, db_path: Path) -> None:
    _, probe = probe_setup(store)
    queue = _Queue(probe)
    last = ROOTS[-1]
    # Slices of two: the last page of root 110 starts behind 10190, and every
    # other team folder has a living row behind that, so the open upper end
    # of that page reaches files of nine other mounts.
    behind = sql(
        db_path,
        "SELECT COUNT(DISTINCT root_id) FROM files WHERE storage_id = ? AND root_id <> ? AND file_id > ?",
        (SHARED, last, fid(9, 1)),
    )
    assert behind == [(9,)], "the setup does not put rows of the other folders behind the last page"

    result = await build(store, probe, queue, slice_size=2).run_once()

    assert result.state == ROUND_WALKED
    assert [ask.after for ask in probe.asks_of(last)] == [0, fid(9, 1)]
    assert queue.kinds_of(KIND_DELETE) == []
    assert probe.doc_key_calls == 0, "a living row of a listed foreign root became a candidate"


# -- a root no listed mount carries ------------------------------------------------


async def test_an_unlisted_root_that_nextcloud_still_has_is_kept(store: Store) -> None:
    _, probe = probe_setup(store)
    orphan = fid(5, 0) + 5
    known(store, orphan, root=SHARE_ROOT)
    queue = _Queue(probe)

    await build(store, probe, queue).run_once()

    assert orphan in probe.doc_key_asked, "the file of the unlisted root was never asked about"
    assert queue.kinds_of(KIND_DELETE) == []


async def test_an_unlisted_root_that_nextcloud_names_absent_is_one_delete_order(store: Store) -> None:
    _, probe = probe_setup(store)
    orphan = fid(5, 0) + 5
    known(store, orphan, root=SHARE_ROOT)
    probe.absent = {orphan}
    queue = _Queue(probe)

    await build(store, probe, queue).run_once()

    assert queue.kinds_of(KIND_DELETE) == [orphan]
    assert probe.doc_key_asked == [orphan], "the candidate of an unlisted root is asked once per round"


# -- an answer that leaves an id out --------------------------------------------------


async def test_an_id_the_answer_leaves_out_is_never_a_delete_order(store: Store) -> None:
    _, probe = probe_setup(store)
    left_out = fid(3, 0) + 1
    absent = fid(3, 0) + 2
    known(store, left_out, root=ROOTS[3])
    known(store, absent, root=ROOTS[3])

    def answer(asked: tuple[int, ...]) -> DocKeyAnswer:
        return DocKeyAnswer(asked=asked, keys={}, absent=frozenset(asked) & {absent})

    probe.answer = answer
    queue = _Queue(probe)

    result = await build(store, probe, queue).run_once()

    assert sorted(probe.doc_key_asked) == [left_out, absent]
    assert queue.kinds_of(KIND_DELETE) == [absent]
    assert result.state == ROUND_WALKED


# -- no answer at all ---------------------------------------------------------------


def _route_missing(asked: tuple[int, ...]) -> DocKeyAnswer | None:
    return DocKeyAnswer(asked=asked, route_missing=True)


def _format_mismatch(asked: tuple[int, ...]) -> DocKeyAnswer | None:
    return DocKeyAnswer(asked=asked, format_mismatch=True)


def _nothing(asked: tuple[int, ...]) -> DocKeyAnswer | None:
    del asked
    return None


@pytest.mark.parametrize(
    "answer", [_route_missing, _format_mismatch, _nothing], ids=["route_missing", "format", "none"]
)
async def test_no_answer_ends_the_round_in_front_of_the_page(store: Store, db_path: Path, answer: Answer) -> None:
    _, probe = probe_setup(store)
    first = ROOTS[0]
    deleted = fid(0, 0) + 1
    known(store, deleted, root=first)
    probe.absent = {deleted}
    probe.answer = answer
    queue = _Queue(probe)
    reconcile = build(store, probe, queue, slice_size=2)

    result = await reconcile.run_once()

    assert result.state == ROUND_UNAVAILABLE
    assert probe.doc_key_asked == [deleted]
    assert queue.requeues == [], "the page that had no answer handed something over"
    assert bookmark(db_path, SHARED, first) == 0
    assert tombstones(db_path) == 0

    since = len(probe.asks)
    await reconcile.run_once()
    again = probe.asks_of(first, since=since)
    assert again, "the mount was not walked again"
    assert again[0].after == 0, "the bookmark moved past a page that had no answer"


# -- more candidates than one band ---------------------------------------------------


def many_orphans(store: Store, count: int) -> list[int]:
    orphans = [20_000 + n for n in range(count)]
    for i in orphans:
        known(store, i, root=SHARE_ROOT)
    return orphans


async def test_more_than_one_band_of_candidates_is_asked_band_by_band(store: Store) -> None:
    _, probe = probe_setup(store)
    orphans = many_orphans(store, DOC_KEY_BAND + 50)
    probe.absent = set(orphans)
    queue = _Queue(probe)

    result = await build(store, probe, queue).run_once()

    assert result.state == ROUND_WALKED
    assert probe.band_sizes == [DOC_KEY_BAND, 50]
    assert sorted(queue.kinds_of(KIND_DELETE)) == orphans


async def test_a_band_without_an_answer_orders_nothing_and_ends_the_round(store: Store, db_path: Path) -> None:
    _, probe = probe_setup(store)
    orphans = many_orphans(store, DOC_KEY_BAND + 50)
    calls: list[int] = []

    def answer(asked: tuple[int, ...]) -> DocKeyAnswer | None:
        calls.append(len(asked))
        if len(calls) == 2:
            return None
        return DocKeyAnswer(asked=asked, absent=frozenset(asked))

    probe.answer = answer
    queue = _Queue(probe)

    result = await build(store, probe, queue).run_once()

    assert calls == [DOC_KEY_BAND, 50]
    assert result.state == ROUND_UNAVAILABLE
    assert queue.kinds_of(KIND_DELETE) == [], "the answered band went out although its page had no whole answer"
    assert finished(db_path, SHARED, ROOTS[0]) is None, "the mount was marked done behind a page without an answer"
    assert tombstones(db_path) == 0
    assert len(orphans) == DOC_KEY_BAND + 50


# -- an incomplete mount list (E-47-11) ------------------------------------------------


def with_discarded(mount_list: MountResult, storages: frozenset[int] | None) -> MountResult:
    """The mount list with one refused entry; storages is its readable storage id, None when unreadable."""
    if storages is None:
        return MountResult(mounts=mount_list.mounts, discarded=1)
    return cast("Any", MountResult)(mounts=mount_list.mounts, discarded=1, discarded_storages=storages)


def two_storages(store: Store, storages: frozenset[int] | None) -> tuple[_Probe, int, int]:
    plain, gone_shared, gone_single = two_storage_setup(store, MountResult(mounts=two_storage_mounts()))
    probe = _Probe(
        files=plain.files,
        mount_list=with_discarded(plain.mount_list, storages),
        absent=set(plain.absent),
    )
    return probe, gone_shared, gone_single


def stale_on_shared(db_path: Path) -> int:
    """One file of the shared storage whose stored etag is older than its page."""
    stale = fid(1, 1)
    sql(db_path, "UPDATE files SET etag = 'old' WHERE file_id = ?", (stale,))
    return stale


async def test_a_readable_discarded_shared_storage_blocks_its_own_candidates_only(
    store: Store, db_path: Path, info_log: pytest.LogCaptureFixture
) -> None:
    probe, gone_shared, gone_single = two_storages(store, frozenset({SHARED}))
    stale = stale_on_shared(db_path)
    queue = _Queue(probe)

    result = await build(store, probe, queue).run_once()

    assert result.state == ROUND_WALKED
    assert queue.kinds_of(KIND_DELETE) == [gone_single]
    assert gone_shared not in probe.doc_key_asked
    assert probe.doc_key_calls == 0, "the single storage asked, or the blocked one did"
    assert queue.kinds_of(KIND_CONTENT) == [stale], "stale work stopped on the blocked storage"
    assert cast("Any", result).blocked == 1
    lines = round_lines(info_log)
    assert len(lines) == 1
    assert re.search(r" blocked=1$", lines[0]), lines[0]


async def test_an_unreadable_discarded_entry_changes_nothing(
    store: Store, db_path: Path, tmp_path: Path, info_log: pytest.LogCaptureFixture
) -> None:
    baseline_store = open_store(tmp_path / "baseline.db")
    try:
        baseline, _, _ = two_storages(baseline_store, None)
        baseline.mount_list = MountResult(mounts=two_storage_mounts())
        baseline_queue = _Queue(baseline)
        await build(baseline_store, baseline, baseline_queue).run_once()
    finally:
        baseline_store.close()
    info_log.clear()

    probe, gone_shared, gone_single = two_storages(store, None)
    queue = _Queue(probe)

    result = await build(store, probe, queue).run_once()

    assert sorted(queue.kinds_of(KIND_DELETE)) == sorted([gone_shared, gone_single])
    assert queue.requeues == baseline_queue.requeues
    assert cast("Any", result).blocked == 0
    lines = round_lines(info_log)
    assert len(lines) == 1
    assert re.search(r" blocked=0$", lines[0]), lines[0]
    assert tombstones(db_path) == 0


async def test_a_discarded_entry_that_stays_for_five_rounds(
    store: Store, db_path: Path, info_log: pytest.LogCaptureFixture
) -> None:
    probe, gone_shared, gone_single = two_storages(store, frozenset({SHARED}))
    queue = _Queue(probe)
    clock = _Clock()
    reconcile = build(store, probe, queue, clock=clock)

    for cycle in range(5):
        clock.now = NOW + cycle * 49 * HOUR
        stale = stale_on_shared(db_path)
        queue.requeues.clear()
        info_log.clear()

        result = await reconcile.run_once()

        assert result.state == ROUND_WALKED, cycle
        assert queue.kinds_of(KIND_DELETE) == [gone_single], cycle
        assert queue.kinds_of(KIND_CONTENT) == [stale], cycle
        assert cast("Any", result).blocked == 1, cycle
        assert re.search(r" blocked=1$", round_lines(info_log)[0]), cycle
        assert store.file_row(gone_shared) is not None
        assert tombstones(db_path) == 0, "the blocked deletion turned into a tombstone"
        clock.now += HOUR
        later = await reconcile.run_once()
        assert later.state == ROUND_NOT_DUE, f"the blocked storage keeps the walk due, cycle {cycle}"

    assert gone_shared not in probe.doc_key_asked

    # The list is whole again: the deletion that waited goes out exactly once.
    probe.mount_list = MountResult(mounts=two_storage_mounts())
    queue.requeues.clear()
    info_log.clear()
    clock.now = NOW + 5 * 49 * HOUR

    result = await reconcile.run_once()

    assert result.state == ROUND_WALKED
    assert sorted(queue.kinds_of(KIND_DELETE)) == sorted([gone_shared, gone_single])
    assert probe.doc_key_asked == [gone_shared]
    assert cast("Any", result).blocked == 0


# -- a move across the border of two team folders inside one round ----------------------


async def test_a_file_that_leaves_before_its_page_and_returns_later_is_no_deletion(store: Store, db_path: Path) -> None:
    per_root, probe = probe_setup(store)
    a, b, later = ROOTS[1], ROOTS[6], ROOTS[3]
    moving = per_root[a][1]
    # Out of A right before A is read, back into A before B is read: both
    # pages miss it.
    probe.moves = {a: [(moving, a, b)], later: [(moving, b, a)]}
    queue = _Queue(probe)

    await build(store, probe, queue).run_once()

    assert moving not in {i for ask in probe.asks for i in ask.served}, "the setup let a page carry the file"
    assert moving in probe.doc_key_asked
    assert queue.kinds_of(KIND_DELETE) == []
    assert tombstones(db_path) == 0


async def test_a_file_that_moves_back_behind_the_walk_is_no_deletion(store: Store, db_path: Path) -> None:
    per_root, probe = probe_setup(store)
    a, b = ROOTS[1], ROOTS[6]
    moving = per_root[b][2]
    # Stored under B, it moves into A after A was read and back out of B's
    # reach: B, read later, misses it on its own last page.
    probe.moves = {ROOTS[2]: [(moving, b, a)]}
    queue = _Queue(probe)

    await build(store, probe, queue).run_once()

    assert moving not in {i for ask in probe.asks for i in ask.served}, "the setup let a page carry the file"
    assert moving in probe.doc_key_asked
    assert queue.kinds_of(KIND_DELETE) == []
    assert tombstones(db_path) == 0


# -- the trash of a team folder ------------------------------------------------------------


async def test_a_file_in_the_trash_of_a_team_folder_is_one_delete_order(store: Store) -> None:
    # DocKeyService names a file under __groupfolders/trash/<id> absent, like a
    # file without a filecache row; the walk hands it to the poller once.
    _, probe = probe_setup(store)
    trashed = fid(3, 1) + 7
    known(store, trashed, root=ROOTS[3])
    probe.absent = {trashed}
    queue = _Queue(probe)

    await build(store, probe, queue).run_once()

    assert queue.kinds_of(KIND_DELETE) == [trashed]


# -- the counter checked ------------------------------------------------------------------


async def test_checked_counts_the_asked_ids_of_each_mount(store: Store, info_log: pytest.LogCaptureFixture) -> None:
    _, probe = probe_setup(store)
    gone = [fid(3, 0) + 1, fid(3, 0) + 2]
    for i in gone:
        known(store, i, root=ROOTS[3])
    probe.absent = set(gone)
    queue = _Queue(probe)

    await build(store, probe, queue).run_once()

    lines = mount_lines(info_log)
    assert checked_of(lines, storage=SHARED, root=ROOTS[3]) == 2
    assert sum(checked_of(lines, storage=SHARED, root=root) for root in ROOTS) == 2


async def test_checked_is_zero_on_a_quiet_instance(store: Store, info_log: pytest.LogCaptureFixture) -> None:
    _, probe = probe_setup(store)
    queue = _Queue(probe)

    await build(store, probe, queue).run_once()

    lines = mount_lines(info_log)
    for root in ROOTS:
        assert checked_of(lines, storage=SHARED, root=root) == 0
    assert all(" missing=0 " in line for line in lines), lines
    assert probe.doc_key_calls == 0


async def test_a_single_storage_never_asks_and_deletes_like_171(
    store: Store, info_log: pytest.LogCaptureFixture
) -> None:
    # The control on the other side: one listed mount, a deleted file under
    # its own root and one under a foreign root, both go without a question,
    # because that is what the statement of 1.7.1 did.
    kept = [70_001, 70_002]
    for i in kept:
        known(store, i, storage=SINGLE, root=SINGLE_ROOT)
    own, foreign = 70_003, 70_004
    known(store, own, storage=SINGLE, root=SINGLE_ROOT)
    known(store, foreign, storage=SINGLE, root=SHARE_ROOT)
    probe = _Probe(
        files={(SINGLE, SINGLE_ROOT): list(kept)},
        mount_list=MountResult(mounts=(Mount(storage_id=SINGLE, root_id=SINGLE_ROOT, overridden_root=SINGLE_ROOT),)),
        answer=lambda asked: DocKeyAnswer(asked=asked, keys=dict.fromkeys(asked, VALID_KEY)),
    )
    queue = _Queue(probe)

    await build(store, probe, queue).run_once()

    assert sorted(queue.kinds_of(KIND_DELETE)) == [own, foreign]
    assert probe.doc_key_calls == 0
    assert checked_of(mount_lines(info_log), storage=SINGLE, root=SINGLE_ROOT) == 0
