"""A stop exactly at a mount boundary must not cost the rest of the cycle (finding of 47-06).

Ten team folders with one page each and a quiet gate that closes after the
fifth: every stop is a stop at a boundary. Before 47-08 the cadence read only
bookmarks above zero as an interrupted walk, so a cycle that stopped between
two mounts looked finished, mounts 6 to 10 waited a whole cycle, and the next
cycle began at mount 1 again (probe 47-06-probe-boundary.txt). The mark
"cycle begun" in the meta table carries the interruption: set when a walk
starts, deleted when a cycle walked every mount to its end.

The meta key is spelled out here, one test holds it against the constant.
"""

from __future__ import annotations

import importlib
from collections.abc import Iterator
from pathlib import Path

import pytest

from findling.store.repo import Store, open_store
from findling.worker.reconcile import ROUND_NOT_DUE, ROUND_QUEUE_BUSY, ROUND_WALKED
from test_reconcile_shared_storage import NOW, ROOTS, _Ask, _Clock, _Queue, build, shared_setup

HOUR = 3600.0
CYCLE_KEY = "reconcile_cycle_begun_at"


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "state.db"


@pytest.fixture
def store(db_path: Path) -> Iterator[Store]:
    opened = open_store(db_path)
    yield opened
    opened.close()


def walked(asks: list[_Ask], since: int = 0) -> list[int]:
    return [ask.root for ask in asks[since:]]


async def test_a_stop_at_a_mount_boundary_resumes_with_the_next_mount(store: Store) -> None:
    _, files = shared_setup(store)
    queue = _Queue(files)
    queue.hold_after_root = ROOTS[4]
    clock = _Clock()
    reconcile = build(store, files, queue, clock=clock)

    first = await reconcile.run_once()

    assert first.state == ROUND_QUEUE_BUSY
    assert walked(files.asks) == list(ROOTS[:5]), "the probe needs a stop exactly after mount 5"

    queue.hold_after_root = None
    clock.now = NOW + 600.0
    since = len(files.asks)
    second = await reconcile.run_once()

    assert second.state == ROUND_WALKED, "mounts 6 to 10 were left for the next cycle"
    assert walked(files.asks, since) == list(ROOTS[5:]), "the resumed cycle did not go on at mount 6"
    assert all(ask.after == 0 for ask in files.asks[since:])


async def test_a_whole_cycle_leaves_no_mark_and_the_next_tick_is_quiet(store: Store) -> None:
    # The control: the mark must not keep a finished cycle due.
    _, files = shared_setup(store)
    queue = _Queue(files)
    clock = _Clock()
    reconcile = build(store, files, queue, clock=clock)

    assert (await reconcile.run_once()).state == ROUND_WALKED
    assert CYCLE_KEY not in store.read_meta()

    for tick in (300.0, 600.0, 3 * HOUR):
        clock.now = NOW + tick
        assert not reconcile._is_due(store), f"due again {tick} s after a whole cycle"
        assert (await reconcile.run_once()).state == ROUND_NOT_DUE


async def test_the_mark_goes_once_the_interrupted_cycle_is_through(store: Store) -> None:
    _, files = shared_setup(store)
    queue = _Queue(files)
    queue.hold_after_root = ROOTS[4]
    clock = _Clock()
    reconcile = build(store, files, queue, clock=clock)
    assert (await reconcile.run_once()).state == ROUND_QUEUE_BUSY
    assert store.read_meta().get(CYCLE_KEY), "a cycle a stop ended carries no mark"

    queue.hold_after_root = None
    clock.now = NOW + 600.0
    assert (await reconcile.run_once()).state == ROUND_WALKED
    assert CYCLE_KEY not in store.read_meta()

    clock.now = NOW + 1200.0
    since = len(files.asks)
    assert (await reconcile.run_once()).state == ROUND_NOT_DUE
    assert files.asks[since:] == []


async def test_the_cycle_key_is_the_constant_of_the_reconcile() -> None:
    module = importlib.import_module("findling.worker.reconcile")
    assert getattr(module, "CYCLE_BEGUN_MARK", None) == CYCLE_KEY
