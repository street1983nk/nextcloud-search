"""The ETag reconcile: read the file list, compare, turn differences into work.

Three statements belong at the top of this file, because none of them can be
reconstructed from the code once they are gone.

**Why this exists at all.** Events are an accelerator, never a guarantee. A mass
import over ``occ``, a restore from a backup, a listener that was switched off, a
dispatcher that dropped a message: in every one of these cases nothing arrives,
and without a comparison the index stays wrong forever with no counter anywhere
moving. That is not a hypothetical. It is the failure class the predecessor of
this app died of, and it died of it quietly, which is what made it fatal. So this
round exists to be able to say: after one full cycle the index is correct even if
not a single event was ever delivered (D-02).

**Why the bookmark lives here and not in Nextcloud.** Everywhere else in this
project, progress lives in the database of Nextcloud, because a lost crawl
position is a document nobody ever indexes. This module is the one deliberate
exception to that rule. The reconcile is pure, idempotent repair: it reads,
compares and proposes work, and running it twice over the same mount produces the
same result as running it once. A lost bookmark therefore costs a repetition and
never work, which is the whole justification, and it is written down here so that
it does not later read like an oversight.

**Why nothing here writes the index.** There is exactly one index writer in the
process and it belongs to the poller; a second one is a tantivy lock conflict
that would stop the indexing task outright (T-03-1203). This round therefore
never touches the index. It hands file ids to the queue, as content jobs for what
changed and as delete jobs for what is gone, and the branches of the poller do
the work. The side effect is the one worth having: the deletion path exists once
instead of twice.

**The cadence is ours, not Nextcloud's.** A PHP background job could not wake
this container, and D-01 forbids a second wake channel, so the tick is here: at
most one full cycle per ``FINDLING_RECONCILE_MIN_INTERVAL_HOURS``, preferably in
the hour ``FINDLING_RECONCILE_HOUR``, and only while the queue is quiet (D-03).
The maintenance window of Nextcloud is not a substitute and cannot be relied on;
``docs/reconcile.md`` carries that argument together with the numbers.

**Storages that are no longer listed are swept, never guessed at.** Once per
cycle under a stamp of its own, behind a non empty mount list without a refused
entry and in front of the walk, also while the quiet gate holds the walk back
(D-43-01, issue #25), the documents of a storage Nextcloud deleted or of a
provider the admin switched off go to the queue as delete orders; a storage that merely
stopped being listed keeps them for VANISHED_STORAGE_GRACE_SECONDS (plan 36-04,
M-32-02, D-36-05, D-36-14). A storage that vanished in the middle of a walk no
longer leaves a bookmark above zero behind that held the cadence open for good
(finding F4): drop_orphan_bookmarks and forget_storage take it away.

**One bookmark per mount, not per storage (issue #64).** Team folders in the
root jail, and every other setup where several mounts share one storage, used
to share one bookmark as well: a mount resumed where another one had stopped
and skipped its own files up to there. The bookmark is kept per (storage_id,
root_id) in reconcile_mounts since 1.7.2, and the cadence reads that table
only; the table reconcile of 1.7.1 stays for a downgrade and is never read, so
a row it left hanging keeps nothing due. A cycle that a stop ended in the
middle resumes the interrupted mount at its bookmark, and a mount that already
reached its end leaves it alone until the cadence makes that mount due again
(_is_done_for_now): before this, a stop in the fifth of ten mounts walked the
first four again on every resume. A stop exactly between two mounts leaves
no bookmark above zero, so the cycle carries a mark of its own while it runs
(CYCLE_BEGUN_MARK) and the rest of the mounts follow in the next tick
instead of a cycle later. A pair the list no longer carries, a team
folder deleted in the middle of its walk, goes on every complete list, not
only on the cadence of the sweep, because until it goes it keeps the walk due
in every tick.

**A mount deletes only under its own root, and only what Nextcloud no longer
has (issue #64).** On a storage with more than one listed mount, the last page
of one team folder used to read every known file of every other team folder on
that storage as deleted. The round groups the listed roots per storage once
(_scopes_of). A storage with exactly one listed mount keeps the statement of
1.7.1 unchanged and never asks Nextcloud anything. On a shared storage a
candidate is a row of the mount's own root or of a root no listed mount
carries; the second half is not optional, because an event of a share writes
the node id of the share as root_id, and a pure root filter would keep such a
file in the index for good once it is deleted without an event (pitfall P2).
Every candidate there goes through the document key route first, and only an
id the route names absent (no filecache row, or in a trash bin) becomes a
delete order (_present_check). No answer ends the round like a page that never
arrived. A refused entry of the mount list whose storage id can be read blocks
the candidates of that storage for the round (E-47-11, pitfall P5): the
refused entry may be the second team folder of a storage that looks single.
The stored root_id is never rewritten from a page (pattern D of the research
stays out): with overlapping mounts it would swing back and forth, and the
presence check already makes a moved file safe.

**The log carries counters and nothing else.** Not a single field of the file
list reaches it (T-03-1205), and a test greps for that, because this is a rule
that gets broken while adding a helpful detail rather than on purpose.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import time
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

from findling.config import settings
from findling.nc import client as nc_client
from findling.nc.client import AsyncNextcloudApp
from findling.nc.files import DOC_KEY_BAND, FileList, FileRow, Mount, MountResult
from findling.nc.queue import KIND_CONTENT, KIND_DELETE, SKIPPED_FALLBACK_WITHOUT_SIGNAL, DocumentQueue, QueueStats
from findling.store.repo import (
    CATCHUP_DONE,
    CATCHUP_MARK,
    CATCHUP_RECONCILE,
    QUIET_HELD_MARK,
    SWEEP_MARK,
    Store,
    open_store,
)

LOGGER = logging.getLogger("findling.worker.reconcile")

# What one round came to. Strings rather than an enum for the same reason as in
# the poller: they travel to the status page of phase 4, where a closed list of
# readable names is worth more than a type.
ROUND_WALKED: Final = "walked"
ROUND_NOT_DUE: Final = "not_due"
ROUND_QUEUE_BUSY: Final = "queue_busy"
ROUND_QUEUE_UNAVAILABLE: Final = "queue_unavailable"
ROUND_UNAVAILABLE: Final = "unavailable"
ROUND_NO_STATE: Final = "no_state"
# A backup pause began while the round was walking (issue #37). The round ends
# at the next slice boundary and keeps its bookmark, like every other early end.
ROUND_HELD: Final = "held"

# The one end state of the Nextcloud side that this round has to respect instead
# of overwriting it every night (review finding IN-03 of phase 3).
#
# A queue row that is handed out and never acknowledged is written off over there
# as failed(repeatedly_stuck) and its row is removed. Nothing of that ever reached
# this container: the file stayed unknown here, so the comparison read it as
# unindexed, requeued it, and the same three deliveries and the same give-up
# happened again the next night, forever. On fifty thousand files that is
# permanent load whose cause is invisible in every counter the app has.
#
# Since 1.7.0 the backstop of the poller writes failed(repeatedly_stuck) itself
# as well (#25): such a row carries a verdict IN this container, so it rests
# over the ordinary etag comparison below, and the repaired pair of DI-05-23
# does not match it either, because that pair asks for skipped(no_text_layer)
# on this side. The file stays written off, rightly, until its bytes change.
#
# The two codes are spelled out here rather than imported from
# findling.extract.errors on purpose. This module never produces a verdict of its
# own; it recognises one that arrived over the wire, and the vocabulary of the
# wire is held against drift by tests/test_extract_errors.py, which reads all
# three lists (PHP, extract, store) and compares them in both directions.
GIVEN_UP_STATE: Final = "failed"
GIVEN_UP_REASON: Final = "repeatedly_stuck"

# The one second offer after the update to 1.7.2 (issue #64, E-47-03).
#
# On a storage with several mounts, team folders in the root jail above all,
# the walk of 1.7.1 read the files of one team folder as deleted on the last
# page of another one, and the loop of delete and content orders that followed
# ended for many files in failed(repeatedly_stuck): written off over there, and
# written off here against the etag of the page, so the rule above keeps them
# out of the index for good although nothing is wrong with their bytes. Such a
# file is offered once more, and only on a storage the first complete mount
# list of 1.7.2 shows as shared, because only there did the loop run.
#
# The value of the meta key: missing until the first round with a complete,
# non empty mount list; then a JSON object with the shared storages of that
# list ("storages"), the moment it was fixed ("since") and the files already
# offered ("offered"); REOFFER_DONE once a cycle walked every mount of those
# storages to its end after "since". "offered" is what keeps a page walked
# twice (an abort between the handover and the bookmark, a resumed cycle) from
# offering a file twice; the verdict itself is left alone, because a second
# walk would read a deleted verdict as unknown work and offer the file again.
# A file that is stuck again after its offer is written off as before and
# rests (IN-03): REOFFER_DONE never goes back. A meta key and no column, so the
# state database of 1.7.2 keeps the schema 1.7.1 opens after a downgrade.
REOFFER_STUCK_MARK: Final = "reoffer_stuck_1_7_2"
REOFFER_DONE: Final = "done"

# The mark of a cycle that began and has not walked every mount to its end
# yet (finding of plan 47-06, owner decision of 02.12.2026). The cadence read
# only bookmarks above zero as an interrupted walk, so a stop exactly between
# two mounts, before the first page of the next one, looked like a finished
# cycle: the rest of the mounts waited a whole cycle, and the next one began at
# the first mount again. With many small team folders of one page each, every
# stop is such a stop. The value is the moment the cycle began; the key is set
# when a walk starts and removed when a round walked every listed mount to its
# end, so a finished cycle leaves the meta table as it found it. A meta key
# and no column: 1.7.1 ignores it after a downgrade.
CYCLE_BEGUN_MARK: Final = "reconcile_cycle_begun_at"

# How often the reconcile hands a file over again that this container judged
# failed(gateway_error) on a version that did not move (E-40-07-03, plan 41-01,
# post audit F-40N-02).
#
# Such a file is the case of issue #36: its storage was not available when the
# poller fetched it, the gateway answered 500, and the verdict was right for
# that moment. Before 1.6.2 the branch "stored == etag" below read it as done,
# so a storage that came back the next morning never brought its files back
# into the index, while the admin page said "The next run tries again". A file
# charged by an escalation lands here as well: the poller writes the same
# verdict for it (E-40-07-04), and Nextcloud may meanwhile have written the row
# off as failed(repeatedly_stuck), which is why the Nextcloud side of the page
# does not matter for this rule.
#
# Capped, because IN-03 above forbids load that comes back every night for
# good: the poller counts the streak of refusals of one version in attempts
# (store/repo.py, record), and the file is work only while that streak is at
# most this number. One retry per cycle follows from the walk itself, so a file
# that is refused every time costs four requests per version, the first one and
# three nights. A new etag is a new version and a new streak; a refusal that
# outlasts three nights waits for the next change of the file or for
# occ findling:index --restart. The admin page names the number in words, and
# tests/test_admin_ui_contract.py binds the sentence to this constant.
#
# The same cap holds for failed(policy_blocked), a refusal by a rule (issue
# #59, owner 08:47: "wie gateway_error bis 3 Nächte" in 45-FREIGABEN.md): one
# streak with gateway_error and skipped(unreadable) on the same etag, and the
# remedy of that reason binds the same three to this constant. A watermark that
# is lifted is picked up within three nights, one that stays costs four
# requests per version.
GATEWAY_ERROR_RETRIES: Final = 3

# The verdict of this container that is not an end state, spelled out here for
# the same reason as the two codes above: this module recognises it, it never
# produces it, and the vocabulary of the wire is held against drift by
# tests/test_extract_errors.py.
#
# It is the handover point of the OCR track (D-07). A file that carries it is
# not finished, it is waiting for the second track, and the pass that produced
# it is the one that hands it over. When that pass dies between the verdict and
# the acknowledgement, the handover is lost and nothing on either side is left
# that would notice: the file has a verdict here and no queue row over there.
# Together with the give-up above it forms the pair of DI-05-23, and the branch
# in _compare is where the two are read as one finding.
HANDOVER_STATE: Final = "skipped"
HANDOVER_REASON: Final = "no_text_layer"

# The mark of the PHP half for a file an admin rule of today keeps out of the
# index, spelled out for the same reason as the codes above: this module
# recognises it and never produces it, and tests/test_extract_errors.py holds
# the vocabulary of the wire against drift.
#
# The rule itself belongs to the PHP half and only there (D-06): this container
# carries no prefix list, no pattern and compares no path, it reads two codes
# off the page. The mark is live, worked out for the version the page carries,
# and it is never written into the files table here. A stored skipped(excluded)
# against the etag would outlive a lifted rule through the branch
# ``stored == row.etag`` in _compare, and the file would stay out of the index
# for good. Without a stored row the mark simply disappears with the rule, and
# the next round reads the file as ordinary unknown work.
#
# A file this container knows (a living row, tombstones aside) and the page
# marks is work, whether its etag moved or not (D-33-01, owner 13.10.2026, which
# widens part a of the owner decision of 03.10.2026: the rule of today decides,
# also for a known unchanged file). The claim of that content order is what
# describe() on the PHP side turns into the delete order, the poller sets the
# tombstone, and the next round reads the file as unknown plus excluded and
# leaves it alone. That is the net behind the sweep of new rules: a rule set by
# occ, a mount that shows up later, a rename into an excluded folder.
EXCLUDED_STATE: Final = "skipped"
EXCLUDED_REASON: Final = "excluded"

# The substitutes a 1.4.2 container wrote towards a 1.5 companion, as the
# Nextcloud row carries them (state skipped, code out of the table). Imported
# from nc/queue.py rather than written out, because that table is what the old
# container sent, and the catch-up cycle has to match exactly that.
_SUBSTITUTE_STATE: Final = "skipped"
_SUBSTITUTES: Final = frozenset(SKIPPED_FALLBACK_WITHOUT_SIGNAL.values())

# How long the shutdown waits for a round to end before it stops waiting. Same
# budget as the poller, and for the same reason: a slice is bounded work.
RECONCILE_STOP_SECONDS: Final = 30.0

# How often the loop asks whether a cycle is due. It is not the cadence: the
# cadence is decided against the stamps in reconcile_mounts. This is only how
# finely the container notices that the configured hour has arrived.
RECONCILE_TICK_SECONDS: Final = 300.0

# How many minimum intervals a due walk waits behind the quiet mark before it
# runs anyway (issue #25, F2, plan 45-24). The quiet mark counts the scheduled
# rows of every kind, OCR and embedding included, so on a large instance a long
# backlog held the walk back for days, and what only the walk finds stayed out
# of the index: new external storages, changes on SMB without an event, the
# catch-up cycle of 1.5. At the reporter the count of office documents in the
# index went from 5,700 to 61,328 once he had raised the mark to 2000. A higher
# mark only moves the starvation (too small for a large instance, too large for
# a 4 GB box), so the bound is in time: twice the interval, 48 hours by
# default. No switch of its own (zero config); whoever shortens the interval
# with FINDLING_RECONCILE_MIN_INTERVAL_HOURS shortens this wait with it. The
# backstop never opens beside a crawl (run 8 of 28-07) and never on an
# unreadable queue, and such a cycle walks slice by slice with the same pause
# as every other one, at most one per two intervals.
BACKSTOP_FACTOR: Final = 2

# Why the gate in front of a round or a slice holds, as _gate tells it without
# writing a line. Private: only _quiet turns them into a round state and a log.
_GATE_OPEN: Final = "open"
_GATE_CRAWL: Final = "crawl"
_GATE_QUIET: Final = "quiet"
_GATE_UNREADABLE: Final = "unreadable"

# Breather between two slices of the same mount. It is what makes the round
# bearable at midday, which is the point of pitfall 5: a reconcile that is only
# tolerable at night is a reconcile an admin switches off.
SLICE_PAUSE_SECONDS: Final = 1.0

# How many file ids one requeue call may carry. The ceiling on the PHP side is
# QueueController::MAX_LIST_LENGTH, 256 since plan 03-14, and intList refuses a
# longer list outright with HTTP 400. A slice exceeds that easily: the default
# slice is 500, and the missing list of a final page is not bounded by the
# slice at all, because gone_in_range runs open ended over the rest of the
# mount there. Handing a slice over in one call therefore wedged the round for
# good (review finding CR-01): the controller answered 400, the round ended
# without moving the bookmark, and the next round read the same page and
# produced the same over-long list again, forever. 200 leaves headroom under
# the controller limit; a parity test in tests/test_reconcile.py reads the PHP
# constant and holds the two numbers together, the same way the allowlist
# parity gate does it.
REQUEUE_BAND: Final = 200

# How long a storage may be missing from the mount list before its documents
# go, counted from the first round without it (D-36-05, plan 36-04). A storage
# Nextcloud deleted or a provider the admin switched off goes at once; this is
# the grace for everything else: an external mount that is down for a week, a
# share that went away and comes back. Thirty days is long enough for any outage
# an admin would still call an outage and short enough that the documents of a
# removed storage do not hold candidate places for a quarter.
#
# Fixed on purpose and no FINDLING_* setting: a switch would be one more value
# an admin can set to zero, and zero turns every short outage into a deletion of
# a whole storage. The tests rehearse the grace by moving the stamp back in SQL.
VANISHED_STORAGE_GRACE_SECONDS: Final = 30 * 86_400

# How many storage ids the line of the sweep names per list; the counters in
# front of the lists stay exact (launch audit L-36-03). One round with 300
# deleted storages wrote all 300 ids into one line, and a stamped storage is
# named again in every due round of its 30 days. Twenty is enough to recognise
# a case on the admin's own instance and keeps the line bounded.
SWEEP_LOG_STORAGES: Final = 20

# Everything the round talks to, as a type. The defaults are the production
# wiring and a test replaces them one by one.
ClientFactory = Callable[[], AsyncNextcloudApp]
FileListFactory = Callable[[AsyncNextcloudApp], FileList]
QueueFactory = Callable[[AsyncNextcloudApp], DocumentQueue]
Clock = Callable[[], float]
HourOfDay = Callable[[], int]


@dataclass(frozen=True, slots=True)
class RoundResult:
    """What one round did, in a form the status page can render."""

    state: str
    mounts: int = 0
    seen: int = 0
    unchanged: int = 0
    stale: int = 0
    missing: int = 0
    given_up: int = 0
    slices: int = 0
    checked: int = 0
    blocked: int = 0


@dataclass(slots=True)
class _Scope:
    """What the walk of one mount knows about its storage, decided once per round (issue #64).

    ``listed_roots`` are the roots of every listed mount on the storage, so a
    storage is shared when there is more than one. ``blocked`` says that a
    refused entry of the mount list names this storage (E-47-11): no delete
    candidate of it this round. ``settled`` holds the candidates of the storage
    Nextcloud already answered for in this round; a file under a root no listed
    mount carries is a candidate of every mount of the storage, and asking for
    it once is enough, ordering it once is what case 5 of #64 demands.
    """

    listed_roots: frozenset[int]
    blocked: bool = False
    settled: set[int] = field(default_factory=set[int])

    @property
    def shared(self) -> bool:
        """True when more than one listed mount sits on this storage."""
        return len(self.listed_roots) > 1


def _scopes_of(found: MountResult) -> dict[int, _Scope]:
    """One scope per listed storage, with its listed roots and its block (E-47-11).

    A storage is blocked when a refused entry carried its id. A refused entry
    without a readable storage id blocks nothing: the round then behaves as
    1.7.1 did, which is the decision of E-47-11 and not an oversight.
    """
    roots: dict[int, set[int]] = {}
    for mount in found.mounts:
        roots.setdefault(mount.storage_id, set()).add(mount.root_id)
    return {
        storage_id: _Scope(frozenset(listed), blocked=storage_id in found.discarded_storages)
        for storage_id, listed in roots.items()
    }


@dataclass(slots=True)
class _Reoffer:
    """The one second offer of stuck files in a round (REOFFER_STUCK_MARK, E-47-03).

    ``offered`` is what the mark already carries, ``pending`` what the pages of
    this round chose and have not handed over yet; only a handover that
    reached the queue moves a file from the one to the other (_walk).
    """

    storages: frozenset[int]
    since: int
    offered: set[int] = field(default_factory=set[int])
    pending: set[int] = field(default_factory=set[int])

    def value(self) -> str:
        """The mark as it is stored in the meta table."""
        return json.dumps({"storages": sorted(self.storages), "since": self.since, "offered": sorted(self.offered)})


def _reoffer_from(raw: str) -> _Reoffer | None:
    """The stored mark read back, or None when it is no mark this code wrote."""
    try:
        value = json.loads(raw)
        storages = frozenset(int(s) for s in value["storages"])
        since = int(value["since"])
        offered = {int(i) for i in value["offered"]}
    except (ValueError, TypeError, KeyError):
        return None
    return _Reoffer(storages, since, offered)


@dataclass(slots=True)
class _Tally:
    """The counters of a round, or of one mount, while it is still running.

    ``unchanged`` counts the known files whose etag the page confirmed and that
    no rule turned into work: what a quiet instance is made of. A second cycle
    without a single change reads every file as unchanged, and that number is
    the watcher of issue #64 (PRUEF-07, MESS-11): a loop shows itself as stale
    or missing where unchanged belongs.

    ``checked`` counts the candidates asked about in Nextcloud before a delete
    order (_present_check), zero on a quiet instance and on every storage with
    a single mount. ``blocked`` is a count of the round only: storages whose
    candidates a refused entry of the mount list held back (E-47-11).
    """

    seen: int = 0
    unchanged: int = 0
    stale: int = 0
    missing: int = 0
    given_up: int = 0
    slices: int = 0
    checked: int = 0
    blocked: int = 0


def _local_hour() -> int:
    """The hour of the container clock, which is the only clock this round has."""
    return time.localtime().tm_hour


def _first_storages(storage_ids: Sequence[int]) -> str:
    """The first SWEEP_LOG_STORAGES ids of a list for the log line, and how many more there are."""
    shown = "[" + ", ".join(str(storage_id) for storage_id in storage_ids[:SWEEP_LOG_STORAGES]) + "]"
    more = len(storage_ids) - SWEEP_LOG_STORAGES
    return shown if more <= 0 else f"{shown} and {more} more"


def _catchup_requested(store: Store) -> bool:
    """True while the catch-up of 1.5 asks for its one reconcile cycle (worker/catchup.py)."""
    return store.read_meta().get(CATCHUP_MARK) == CATCHUP_RECONCILE


def _open_state() -> Store | None:
    """The state database of the running container, or None while there is none.

    Deliberately does not create it and deliberately seeds no version marks. Both
    of those belong to the poller: a state database created here would carry
    unknown analyzer marks forever, every answer would report a drift, and the
    alarm that mechanism exists for would become permanent noise (bug audit H1).

    None is a legitimate answer and not a failure. Without a state database this
    container knows no file, so there is nothing to compare and nothing that
    could be missing.
    """
    path = settings().state_db
    if not path.exists():
        return None
    store = open_store(path)
    # The same once as in the poller (plan 43-20, the mark of 1.6.3), and for
    # the case where a round opens the database before the first pass did: the
    # rows this round reads are then already renewed. The mark of 1.7.0 is not
    # asked here, it waits for a companion of generation 4, which only the
    # poller reads (plan 45-20). Behind the backup hold as well.
    store.renew_refusal_streaks()
    return store


class Reconcile:
    """The second asyncio task: repair, beside the poller and never in its way.

    ``run_once`` and ``run`` are separate for the same reason as in the poller.
    One round is testable without time, without a task and without a Nextcloud
    that keeps answering, and the acceptance criterion of IDX-04, one cycle and
    the index is correct, hangs off exactly that call.

    Nothing is opened in the constructor. The lifespan builds this object while
    the backend may still be disabled, and a container that opened a second write
    connection to the state database at that point would hold it without ever
    comparing anything.
    """

    def __init__(
        self,
        *,
        store: Store | None = None,
        client_factory: ClientFactory = nc_client.create_app_client,
        files_factory: FileListFactory = FileList,
        queue_factory: QueueFactory = DocumentQueue,
        slice_size: int | None = None,
        quiet_max: int | None = None,
        hour: int | None = None,
        min_interval_hours: int | None = None,
        pause_seconds: float = SLICE_PAUSE_SECONDS,
        tick_seconds: float = RECONCILE_TICK_SECONDS,
        clock: Clock = time.time,
        hour_of: HourOfDay = _local_hour,
    ) -> None:
        resolved = settings()
        self._store = store
        self._owns_store = store is None
        self._client_factory = client_factory
        self._files_factory = files_factory
        self._queue_factory = queue_factory
        self._slice = resolved.reconcile_slice if slice_size is None else slice_size
        self._quiet_max = resolved.reconcile_quiet_max if quiet_max is None else quiet_max
        self._hour = resolved.reconcile_hour if hour is None else hour
        self._min_interval = float(
            resolved.reconcile_min_interval_hours if min_interval_hours is None else min_interval_hours
        )
        self._pause = pause_seconds
        self._tick = tick_seconds
        self._clock = clock
        self._hour_of = hour_of

        self._client: AsyncNextcloudApp | None = None
        self._files: FileList | None = None
        self._queue: DocumentQueue | None = None
        self._cooldown = 0.0
        self._armed = asyncio.Event()
        # Whether this object already put the bookmarks back at the front for
        # the catch-up cycle of 1.5 (run_once). In memory on purpose: a restart
        # in the middle of that cycle walks it again from the front, which costs
        # a repetition of metadata and never work.
        self._catchup_rewound = False
        # Set while no backup pause holds the reconcile (issue #37, D-41-05),
        # apart from the armed flag for the reason Poller gives. Set at birth;
        # the pause coordinator clears it when it is attached.
        self._backup_release = asyncio.Event()
        self._backup_release.set()
        # Whether a round is running right now; the pause coordinator waits for
        # it to drop before it checkpoints the state database.
        self._in_flight = False
        # Whether the backstop opened the round that runs now (issue #25, F2).
        # Lowered at the start of every round; while it is up, the gate before
        # a slice holds for a crawl and an unreadable queue only.
        self._backstop = False

    # -- lifecycle -------------------------------------------------------

    @property
    def armed(self) -> bool:
        """True while the backend is enabled and the round may compare."""
        return self._armed.is_set()

    def arm(self) -> None:
        """Let the round compare again."""
        self._armed.set()

    def silence(self) -> None:
        """Stop comparing without ending the task.

        A disabled backend that keeps reading the file list is the same classic
        as an indexer that keeps polling: the container looks healthy in its own
        log while it works for an app the admin switched off.
        """
        self._armed.clear()

    def hold_for_backup(self) -> None:
        """Start no further round, and end the running one after its slice (issue #37).

        The slice in flight is finished, its findings handed over and its
        bookmark written; the next slice does not start. Whoever holds waits
        on :attr:`in_flight`.
        """
        self._backup_release.clear()

    def release_backup_hold(self) -> None:
        """Let the rounds go on. Arms nothing: a silenced reconcile stays silent."""
        self._backup_release.set()

    @property
    def backup_held(self) -> bool:
        """True while a backup pause holds this reconcile."""
        return not self._backup_release.is_set()

    @property
    def in_flight(self) -> bool:
        """True while :meth:`run` is inside a round, from its quiet gate to its last slice.

        A round is wider than a slice on purpose: the gate, the cadence check
        and the sweep write into state.db as well. A hold ends the round at the
        next slice boundary, so the wait is one slice and not a cycle.
        """
        return self._in_flight

    async def aclose(self) -> None:
        """Give back the state connection, if this object opened one."""
        if not self._owns_store:
            return
        store, self._store = self._store, None
        if store is not None:
            store.close()

    # -- the loop --------------------------------------------------------

    async def run(self, stop_event: asyncio.Event, *, once: bool = False) -> None:
        """Round after round until the stop event, silent while not armed.

        An exception inside a round is logged and does not end the task, and it
        does not touch the poller either. The search is the part a user sees, and
        a repair that failed must not take it along.

        ``once`` is the catch-up cycle of 1.5 on an instance whose admin switched
        the reconcile off (main.py). Such a task compares nothing until part A of
        the catch-up has put CATCHUP_MARK on CATCHUP_RECONCILE, then runs rounds
        until one of them has walked the whole cycle and written CATCHUP_DONE,
        and ends. It never starts an ordinary cycle: the switch of the admin
        holds again from the end of that one cycle on.
        """
        while not stop_event.is_set():
            if not self._armed.is_set():
                await _first_of(self._armed.wait(), stop_event.wait())
                continue
            if not self._backup_release.is_set():
                # A backup pause holds the reconcile (issue #37); armed is asked
                # again afterwards, so a silence during the hold stays in force.
                await _first_of(self._backup_release.wait(), stop_event.wait())
                continue
            # Raised in the same step as the hold check above, with no await in
            # between, and lowered in the finally below and nowhere else
            # (issue #37, F-41A-02). The pause coordinator waits on it, so a
            # hold that lands while the catch-up reads its mark keeps the state
            # "pausing" until the read is over and the hold was asked again.
            self._in_flight = True
            try:
                if once:
                    mark = await self._catchup_mark()
                    if mark == CATCHUP_DONE:
                        LOGGER.info("the catch-up cycle has run, the reconcile stays switched off")
                        return
                    if mark != CATCHUP_RECONCILE:
                        self._in_flight = False
                        await _pause(self._tick, stop_event)
                        continue
                    if not self._backup_release.is_set() or not self._armed.is_set():
                        # Both were asked in front of the look at the mark, and
                        # the look leaves the loop: a backup hold (F-41A-02) or
                        # a disable (F-43B-02) that landed in it holds the round.
                        continue
                await self.run_once()
            # Deliberately every exception, and only the type name is logged: a
            # traceback would carry whatever a library put into its message.
            except Exception as error:
                kind_of_failure = type(error).__name__
                LOGGER.error("reconcile round ended in an unexpected %s", kind_of_failure)
                self._back_off()
            finally:
                self._in_flight = False
            if once and await self._catchup_mark() == CATCHUP_DONE:
                LOGGER.info("the catch-up cycle has run, the reconcile stays switched off")
                return
            await _pause(self._tick + self._cooldown, stop_event)

    async def _catchup_mark(self) -> str:
        """The value of CATCHUP_MARK, empty while there is no state or it cannot be read."""
        try:
            if self._store is None:
                self._store = await asyncio.to_thread(_open_state)
            if self._store is None:
                return ""
            return (await asyncio.to_thread(self._store.read_meta)).get(CATCHUP_MARK, "")
        # Every exception, and the type name only, as in run above.
        except Exception as error:
            kind_of_failure = type(error).__name__
            LOGGER.error("the catch-up mark could not be read, an %s", kind_of_failure)
            return ""

    async def run_once(self) -> RoundResult:
        """One round: the two gates, then mount by mount, slice by slice."""
        self._backstop = False
        opened = self._open()
        if opened is None:
            # No state database, so this container knows no file. There is
            # nothing to compare and, more to the point, nothing that could be
            # missing from a page.
            return RoundResult(ROUND_NO_STATE)
        store, files, queue = opened

        # 1. The quiet gate (D-03), and it stands before everything that costs
        #    anything at all. An instance still working off its initial index or
        #    an OCR backlog must not also be walking its whole file list. A busy
        #    queue holds the walk only: the storage sweep below keeps its own
        #    cadence behind it (D-43-01, issue #25). An unreadable queue holds
        #    both, because "we do not know" is no licence to delete (D-43-02);
        #    _gate has already backed off.
        #
        #    The backstop (issue #25, F2): a walk that is due and held only by
        #    the quiet mark stamps the moment it was first held (QUIET_HELD_MARK)
        #    and walks anyway once that moment lies BACKSTOP_FACTOR intervals
        #    back. A crawl and an unreadable queue hold it like before, and a
        #    walk that is not due writes no stamp; the info line of the quiet
        #    mark stands in every tick it holds, due or not.
        reason, stats = await self._gate(queue)
        if reason == _GATE_QUIET and await asyncio.to_thread(self._is_due, store):
            since = await asyncio.to_thread(self._held_since, store)
            held = self._clock() - since
            if held >= BACKSTOP_FACTOR * self._min_interval * 3600.0:
                self._backstop = True
                reason = _GATE_OPEN
                LOGGER.warning(
                    "reconcile walks although the quiet mark holds, held for %d hours, %d rows are scheduled and the quiet mark is %d",  # noqa: E501 - one line, quoted whole by docs/reconcile.md and plan 45-20
                    int(held // 3600.0),
                    stats.scheduled,
                    self._quiet_max,
                )
        gate = self._quiet(reason, stats)
        if gate == ROUND_QUEUE_UNAVAILABLE:
            return RoundResult(gate)

        # 1b. The catch-up cycle of 1.5 (worker/catchup.py, part B), read once
        #     per round and only on the quiet path. Only a round that starts
        #     under the mark may end it, and the first such round of this object
        #     goes back to the front of every mount: a walk begun before the mark
        #     carried the catch-up rules for none of its pages, and finishing its
        #     rest would end the catch-up after half a cycle.
        catchup = False
        if gate is None:
            catchup = await asyncio.to_thread(_catchup_requested, store)
            if catchup and not self._catchup_rewound:
                await asyncio.to_thread(store.rewind_reconcile_walk)
                self._catchup_rewound = True

        # 2. The cadence of the walk and of the sweep, decided against our own
        #    clock and our own stamps, never against Nextcloud. An interrupted
        #    walk outranks the interval, because a round that was cut in half
        #    has to be finished rather than waited out for another day. The
        #    sweep has a stamp of its own (SWEEP_MARK) under the same rule, so a
        #    busy queue reads the mount list once per cycle and not every tick.
        #    A round the backstop opened (step 1) reaches this point like a
        #    quiet one, so the walk is due and runs; the bound of the quiet
        #    mark is therefore twice the interval and not open ended (#25).
        walk_due = gate is None and await asyncio.to_thread(self._is_due, store)
        sweep_due = await asyncio.to_thread(self._sweep_due, store)
        if not walk_due and not sweep_due:
            return RoundResult(gate or ROUND_NOT_DUE)

        # 3. The mount list. Unreachable is not empty: an instance without a
        #    single mount is a fresh installation, an unreachable Nextcloud means
        #    this round knows nothing and must conclude nothing.
        found = await files.mounts()
        if found.unavailable:
            self._back_off()
            return RoundResult(ROUND_UNAVAILABLE)

        # 3b. The storage sweep (plan 36-04, M-32-02, plan 43-02), in front of
        #     the walk and independent of it: it needs a whole mount list, not a
        #     whole walk. Only a list that is neither empty nor short of a
        #     refused entry counts. An empty or incomplete list looks exactly
        #     like an instance whose storages all went away, and reading it that
        #     way would empty the index (T-36-13). Such a list behind a due sweep
        #     backs off, so a list that stays refused is not read every tick
        #     (W11). The stamp follows a sweep that handed every band over; a
        #     refused band backs off, a backup pause ends it without either.
        #     The bookmarks are kept per mount (issue #64), and a pair the list
        #     no longer carries goes on every complete list, before the walk and
        #     whether the sweep is due or not: a team folder deleted in the
        #     middle of its walk leaves a pair above zero behind, and the walk
        #     would be due in every tick until the next sweep (P4). A list short
        #     of a refused entry drops nothing, the entry may be exactly that
        #     team folder (P5).
        if found.mounts and not found.discarded and self._backup_release.is_set():
            pairs = frozenset((m.storage_id, m.root_id) for m in found.mounts)
            await asyncio.to_thread(store.drop_orphan_bookmarks, pairs)
        swept: bool | None = None
        if sweep_due and found.mounts and not found.discarded and self._backup_release.is_set():
            swept = await self._sweep_vanished(store, files, queue, frozenset(m.storage_id for m in found.mounts))
            if swept is True:
                await asyncio.to_thread(store.write_meta, SWEEP_MARK, str(int(self._clock())))
                self._reset_cooldown()
            elif swept is False:
                self._back_off()
        elif sweep_due and not walk_due and (not found.mounts or found.discarded):
            self._back_off()
        if not walk_due:
            return RoundResult(gate or ROUND_NOT_DUE)

        # 4. Mount by mount. Every early end carries its own state and leaves the
        #    bookmark where the last completed slice put it, so the next round
        #    picks up there instead of at the front. A mount that reached its end
        #    in this cycle is left alone (_is_done_for_now, issue #64).
        #    The listed roots per storage are grouped once for the round, and
        #    with them the storages a refused entry blocks (issue #64, E-47-11).
        scopes = _scopes_of(found)
        tally = _Tally(blocked=sum(1 for scope in scopes.values() if scope.blocked))
        reoffer = await asyncio.to_thread(self._reoffer_of, store, found, scopes)
        # The cycle has begun, and it stays begun until a round walked every
        # listed mount to its end (CYCLE_BEGUN_MARK): a stop between two mounts
        # keeps the walk due like a stop in the middle of one.
        await asyncio.to_thread(_begin_cycle, store, int(self._clock()))
        for mount in found.mounts:
            ended = await self._walk(
                store,
                files,
                queue,
                mount,
                tally,
                scope=scopes[mount.storage_id],
                catchup_round=catchup,
                reoffer=reoffer,
            )
            if ended is not None:
                return self._report(ended, len(found.mounts), tally)

        if reoffer is not None:
            await asyncio.to_thread(self._close_reoffer, store, found, reoffer)
        await asyncio.to_thread(store.drop_meta, CYCLE_BEGUN_MARK)

        # A sweep that a refused band ended keeps its back-off through the walk.
        if swept is not False:
            self._reset_cooldown()
        # A whole cycle is through, so the wait behind the quiet mark is over
        # (issue #25, F2). Only here: a round the mark ended halfway keeps the
        # moment, or an instance that hovers around the mark would never finish.
        await asyncio.to_thread(_clear_held_since, store)
        if catchup:
            # Every mount walked to its end, all of it under the catch-up rules:
            # the catch-up is over and never comes back (FMT-06).
            await asyncio.to_thread(store.write_meta, CATCHUP_MARK, CATCHUP_DONE)
            LOGGER.info("the catch-up cycle after the upgrade is complete")
        return self._report(ROUND_WALKED, len(found.mounts), tally)

    # -- one mount -------------------------------------------------------

    async def _walk(
        self,
        store: Store,
        files: FileList,
        queue: DocumentQueue,
        mount: Mount,
        tally: _Tally,
        *,
        scope: _Scope | None = None,
        catchup_round: bool = False,
        reoffer: _Reoffer | None = None,
    ) -> str | None:
        """Walk one mount to its end. Returns a state when the round has to stop.

        ``reoffer`` is the one second offer of stuck files after the update
        (REOFFER_STUCK_MARK); None when it is over or not fixed yet.

        ``catchup_round`` says that the round began under CATCHUP_RECONCILE and
        is therefore the catch-up cycle of 1.5 (run_once); _compare needs it to
        tell that cycle apart from an ordinary round the mark overtook.

        ``scope`` is what the round knows about the storage of this mount
        (_scopes_of); without one the mount is read as the only one on its
        storage, which is the way of 1.7.1.
        """
        if scope is None:
            scope = _Scope(frozenset({mount.root_id}))
        # The bookmark of this mount and of no other one (issue #64): mounts
        # that share a storage share nothing else here.
        cursor = await asyncio.to_thread(store.reconcile_cursor, mount.storage_id, mount.root_id)
        if not catchup_round and self._is_done_for_now(cursor.after_file_id, cursor.finished_at):
            return None
        after = cursor.after_file_id
        own = _Tally()

        while True:
            # A backup pause ends the walk between two slices (issue #37). The
            # bookmark stands behind the last completed slice, so the next
            # round after the resume picks up there.
            if not self._backup_release.is_set():
                return ROUND_HELD

            # The quiet gate again, before every single slice. A round that
            # started on a calm instance and ran into the working day stops here,
            # and it may stop here because everything before this point is either
            # durable or repeatable. A round the backstop opened (issue #25, F2)
            # stops here for a crawl or an unreadable queue only, and writes no
            # line of the quiet mark; any other round the mark holds stamps the
            # moment of the wait, if none stands yet.
            reason, stats = await self._gate(queue)
            if reason == _GATE_QUIET:
                if self._backstop:
                    reason = _GATE_OPEN
                else:
                    await asyncio.to_thread(self._held_since, store)
            gate = self._quiet(reason, stats)
            if gate is not None:
                return gate

            # The page itself. root is the overridden root of the mount, which is
            # the node the file query walks: for a home mount that is the files
            # folder, which is what keeps the trash bin out of the comparison.
            page = await files.page(
                storage=mount.storage_id,
                root=mount.overridden_root,
                after=after,
                limit=self._slice,
            )
            if page.unavailable:
                # A transport failure ends the round without moving the bookmark
                # (T-03-1201). Concluding anything from a page that never arrived
                # is how a reconcile empties an index.
                self._back_off()
                return ROUND_UNAVAILABLE

            tally.slices += 1
            tally.seen += len(page.files)
            own.seen += len(page.files)
            upto = max((row.file_id for row in page.files), default=after)

            counted = _Tally()
            stale, given_up = await asyncio.to_thread(
                self._compare, store, mount, page.files, catchup_round, counted, reoffer=reoffer
            )
            missing = await asyncio.to_thread(self._missing_of, store, mount, after, upto, page, scope)
            if scope.shared and missing:
                # The presence check of a shared storage (issue #64). No
                # answer ends the round before anything of this page is
                # handed over and before the bookmark moves, exactly like a
                # page that never arrived (T-03-1201): a candidate nobody
                # confirmed is no deletion, and the next round asks again.
                checked = len(missing)
                confirmed = await self._present_check(files, mount, missing, scope)
                if confirmed is None:
                    self._back_off()
                    return ROUND_UNAVAILABLE
                missing = confirmed
                tally.checked += checked
                own.checked += checked
            tally.given_up += given_up

            # The findings travel before the bookmark does. An abort in between
            # costs one repeated slice, while the reverse order would drop the
            # findings of this slice until the next full cycle, which on the
            # default cadence is a day of a stale index.
            if not await self._hand_over(queue, stale, missing):
                self._back_off()
                return ROUND_UNAVAILABLE
            if reoffer is not None and reoffer.pending:
                # Only an offer that reached the queue is remembered, and it is
                # remembered before the bookmark moves: an abort in between
                # repeats the page, and the mark keeps the stuck files of that
                # page from a second offer (E-47-03).
                await asyncio.to_thread(self._keep_offers, store, reoffer)
            tally.stale += len(stale)
            tally.missing += len(missing)
            tally.unchanged += counted.unchanged
            own.stale += len(stale)
            own.missing += len(missing)
            own.unchanged += counted.unchanged

            if page.final:
                await asyncio.to_thread(
                    store.set_reconcile_cursor, mount.storage_id, mount.root_id, 0, finished=True, at=int(self._clock())
                )
                # One line per mount that reached its end, counters and the two
                # ids of the mount only (T-03-1205, B6). checked counts the
                # candidates asked about in Nextcloud before a delete order,
                # which only a shared storage does. A mount a stop ended
                # writes no line, the round line carries its counters.
                LOGGER.info(
                    "reconcile mount done, storage=%d root=%d seen=%d unchanged=%d stale=%d missing=%d checked=%d",
                    mount.storage_id,
                    mount.root_id,
                    own.seen,
                    own.unchanged,
                    own.stale,
                    own.missing,
                    own.checked,
                )
                return None

            if not page.files:
                # A page with no rows that does not claim to be final cannot be
                # walked past: the bookmark would not move and this loop would
                # never end. Ending the mount costs one repetition next cycle.
                LOGGER.warning("a page of the file list came back empty without being final, ending this mount")
                self._back_off()
                return ROUND_UNAVAILABLE

            await asyncio.to_thread(
                store.set_reconcile_cursor, mount.storage_id, mount.root_id, upto, at=int(self._clock())
            )
            after = upto
            await asyncio.sleep(self._pause)

    # -- the one second offer of stuck files (REOFFER_STUCK_MARK) ---------

    def _reoffer_of(self, store: Store, found: MountResult, scopes: dict[int, _Scope]) -> _Reoffer | None:
        """The second offer of this round, fixing the mark on the first complete list (E-47-03).

        The set of shared storages comes from a list that is neither empty nor
        short of a refused entry, and from nothing else: a refused entry may be
        the second team folder of a storage that looks single (P5). Such a
        round fixes nothing and offers nothing, the next complete one does. A
        first complete list without a shared storage ends the matter at once.
        A value nobody could have written ends it as well: no second offer is
        better than an offer that may come back every night (IN-03).
        """
        raw = store.read_meta().get(REOFFER_STUCK_MARK, "")
        if raw == REOFFER_DONE:
            return None
        if raw:
            reoffer = _reoffer_from(raw)
            if reoffer is None:
                LOGGER.warning("the mark of the second offer of stuck files is unreadable, no second offer")
                store.write_meta(REOFFER_STUCK_MARK, REOFFER_DONE)
            return reoffer
        if not found.mounts or found.discarded:
            return None
        shared = frozenset(storage_id for storage_id, scope in scopes.items() if scope.shared)
        if not shared:
            store.write_meta(REOFFER_STUCK_MARK, REOFFER_DONE)
            return None
        reoffer = _Reoffer(shared, int(self._clock()))
        store.write_meta(REOFFER_STUCK_MARK, reoffer.value())
        LOGGER.info("stuck files on shared storages get one second offer, storages=%d", len(shared))
        return reoffer

    @staticmethod
    def _keep_offers(store: Store, reoffer: _Reoffer) -> None:
        """Move the offers a handover delivered into the mark."""
        reoffer.offered |= reoffer.pending
        reoffer.pending.clear()
        store.write_meta(REOFFER_STUCK_MARK, reoffer.value())

    @staticmethod
    def _close_reoffer(store: Store, found: MountResult, reoffer: _Reoffer) -> None:
        """Put the mark on done once every listed mount of its storages finished after it was fixed.

        A mount that finished before ``since`` was compared without the mark,
        so a round that fixed the mark in the middle of a cycle is not enough;
        the next cycle walks that mount again and closes it then. Counters
        only in the line (T-03-1205).
        """
        for mount in found.mounts:
            if mount.storage_id not in reoffer.storages:
                continue
            finished = store.reconcile_cursor(mount.storage_id, mount.root_id).finished_at
            if finished is None or finished < reoffer.since:
                return
        store.write_meta(REOFFER_STUCK_MARK, REOFFER_DONE)
        LOGGER.info("the second offer of stuck files is complete, offered=%d", len(reoffer.offered))

    def _is_done_for_now(self, after: int, finished_at: int | None) -> bool:
        """Whether a mount reached its end in the running cycle and is left alone (issue #64).

        A mount is done when its bookmark is back at the front with a
        finished_at, and it stays done until the cadence makes it due again,
        read from its own finished_at with the very rule of the cycle
        (_cadence_due). That rule says "not due again yet" for every mount that
        finished since the last cycle ended, and "due" for every mount of the
        last cycle once a new one starts: a new cycle starts only when the
        latest finished_at of all mounts is due, and every other one is older.
        A mount with a bookmark above zero is mid-walk and resumes there, a
        mount without a finished_at was never walked. The catch-up cycle of
        1.5 does not ask this, it walks every mount (_walk).

        A stop that lasts longer than a cycle costs a repetition of the mounts
        that became due again in the meantime, never a skipped file.
        """
        if after > 0 or finished_at is None:
            return False
        return not self._cadence_due(float(finished_at))

    @staticmethod
    def _compare(
        store: Store,
        mount: Mount,
        rows: Sequence[FileRow],
        catchup_round: bool = True,
        tally: _Tally | None = None,
        *,
        reoffer: _Reoffer | None = None,
    ) -> tuple[list[int], int]:
        """Split one page into work and into verdicts, and remember the verdicts.

        A file whose stored version mark matches the page is done and costs
        nothing. Everything else used to be work outright, and that is the defect
        this method was widened for.

        A file the store does not answer for is either unknown or carries a
        tombstone, and both are ordinarily work: the second one is a restore, and
        a restore has exactly the bytes it always had, so a content comparison
        would never notice it. But one unknown file is not work, and it is the one
        Nextcloud already gave up on: a row that was handed out three times and
        never acknowledged ends over there as failed(repeatedly_stuck) and its
        queue row is removed. Nothing of that ever reached this container, so
        every cycle read the file as unindexed and requeued it, the give-up
        happened again, and on fifty thousand files that became permanent load
        with no cause visible anywhere (review finding IN-03 of phase 3).

        The verdict is written into the ``files`` table of this container against
        the etag the page carried, and that is what makes the rule hold without
        being bound to a point in time. The next cycle finds a known, unchanged
        row and stops at the first branch; a page with a different etag reaches
        the second branch as ordinary stale work, because the file has moved on
        and a verdict belongs to the version it was reached on.

        The verdict is only believed while this container knows nothing at all
        about the file. Once it holds a row, its own knowledge decides: that is
        what keeps a stale Nextcloud row from suppressing a changed file, and it
        is why a manual requeue works without touching anything here. The requeue
        delivers the file through the queue, the poller writes a real verdict, and
        from then on this comparison reads that one.

        **A file an admin rule of today excludes is not work either**, as long as
        this container knows nothing about it (owner decision of 03.10.2026, run 7
        of the 28-07 chain). The page carries every file of the mount, excluded
        or not, and such a file used to be requeued, answered with a delete order
        by describe() on the claim, tombstoned by the poller and found unknown
        again by the next quiet round; that batch broke the quiet mark, the round
        stayed unfinished and came back every tick. The PHP half now marks the row
        live as skipped(excluded) and this branch leaves it alone without storing
        anything, so a lifted rule makes the file work in the very next round. A
        file known here is stale work under the mark, under another etag and
        under the same one alike (D-33-01, owner 13.10.2026: the rule of today
        decides), and describe() turns it into the delete order that takes it
        out of the index. The branch stands before the etag comparison for that
        reason; after the tombstone the file is unknown and left alone.

        **The one exception to that last sentence, and it is the second half of
        DI-05-23.** A file that carries skipped(no_text_layer) here and
        failed(repeatedly_stuck) over there is not a file both halves are done
        with. It is a handover that was lost: the text pass wrote the verdict,
        the acknowledgement that would have created the OCR job never arrived,
        and the row was written off on the other side in the same minute. Both
        of the branches below then say "nothing to do", the first one because
        the etag matches and the second one because the page carries the
        give-up, and the scan stays out of the index for good. So the pair is
        recognised before either of them and turned back into content work,
        which is the same thing ``occ findling:index --restart`` does for it,
        one night earlier and without anybody having to know.

        **During the catch-up cycle of 1.5 a file written off over there without
        a row here is work, not a give-up** (D-31-02, blocker 1 of the plan check
        of 31-11). Most write-offs of 1.4.2 came from a stale file cache size,
        which 31-03 fixes (POL-02), and D-31-02 gives every one of them a second
        chance. A file Nextcloud wrote off after the last 1.4.2 cycle has no row
        here at all, so part A of the catch-up cannot see it, and the branch
        below would write it off here as well. While CATCHUP_MARK says
        CATCHUP_RECONCILE it is handed over instead and nothing is written. Only
        under that mark: as a standing rule it would bring IN-03 back as
        permanent load. A file that fails again is written off over there again,
        and the next ordinary cycle writes it off here as before.

        **While the catch-up is open, an ordinary round leaves such a file
        alone** (security audit 31-15, M-31-01). The poller and the reconcile
        are two tasks, so part A can end, or stand with its cursor behind a band
        that did not arrive, in the middle of an ordinary round. Written off by
        the 1.4 rule there, a file got a row that part A had already passed and
        the catch-up cycle then read as known: it lost its chance. Handed over
        there, it got a second chance in the catch-up cycle as well. So from the
        first cursor of part A until CATCHUP_DONE, a round that did not begin
        under CATCHUP_RECONCILE (``catchup_round``) neither writes such a file
        off nor hands it over; the catch-up cycle does the latter, once. Without
        the mark and after CATCHUP_DONE the rule of 1.4 holds, and part A, when
        it starts later, reads the rows that rule wrote.

        **During the same cycle the wrong upgrade order is judged again, and
        only that.** A 1.4.2 container in front of a 1.5 companion recognised
        no signal and sent the 1.3 substitute of system_file, legacy_format and
        unsupported_variant (SKIPPED_FALLBACK_WITHOUT_SIGNAL in nc/queue.py), so
        the Nextcloud row is wrong while this container holds the right code
        against the same etag. Such a file is work when this container holds one
        of the three codes AND the page carries exactly its substitute; in every
        other case, the right order above all, where both halves agree, it is
        left alone. The stored codes are asked once per page.

        **A file the gateway refused on a version that did not move is work
        again, a few times** (E-40-07-03, plan 41-01, post audit F-40N-02).
        failed(gateway_error) is a verdict about a moment, mostly a storage
        that was not available, and it is the one verdict on an unchanged etag
        that is not done: while the streak of refusals counted in ``attempts``
        is at most :data:`GATEWAY_ERROR_RETRIES`, the file is stale, whatever
        the Nextcloud side carries for it, the code out of the acknowledgement
        or repeatedly_stuck after a charged escalation. It is never written off
        here. The candidates are asked once per page, and only for rows with an
        unmoved etag; a page without such a row asks nothing. A streak 1.6.2
        spent is renewed once on the first open (plan 43-20,
        Store.renew_refusal_streaks), so such a file reaches the gateway of
        1.6.3 again and gets its verdict; the same once more for a streak 1.6.x
        spent on a refusal of the secure view (plan 45-18, issue #59), so such
        a file reaches the gateway of 1.7.0, which reads it as its owner; that
        renewal runs in the first pass of the poller that reads a companion of
        generation 4 (plan 45-20), never in front of a 1.6.x companion.
        failed(policy_blocked) is a refusal of the same kind and the same cap.

        ``tally``, when given, gets the number of known files whose etag the
        page confirmed and that no branch turned into work (unchanged, issue
        #64). Counted into a tally rather than returned, so the pair this
        method returns stays what every caller unpacks.

        **After the update to 1.7.2 a stuck file on a shared storage is work
        once** (issue #64, E-47-03, ``reoffer``): a row this container holds
        as failed(repeatedly_stuck) against the etag of the page, whose page
        row is written off as well, on a storage of the mark and not offered
        yet. It goes into ``reoffer.pending``; _walk remembers it once the
        handover reached the queue. Without ``reoffer`` the rule of IN-03
        holds unchanged.

        **The other wrong turns of #64 need no rule of their own (E-47-01).**
        A deletion 1.7.1 executed by mistake left a tombstone, and a tombstone
        is not in ``known``: the page turns it into ordinary content work, once,
        because the poller lifts the tombstone with its verdict. A living row
        whose etag matches stays unchanged whatever ``attempts`` the loop
        counted up, because attempts is read only for the capped retry of a
        refusal (gateway_retry_candidates), never here and never by a give-up.
        """
        known = store.known_etags([row.file_id for row in rows])
        # Asked once per page rather than once per row: it is a cached lookup,
        # and the branch below is on the hot path of every slice of every cycle.
        ocr_enabled = settings().ocr_enabled
        # Once per page as well, and the two questions of the catch-up cost
        # nothing outside it: no mark, no second query. The mark is read per
        # page, so a hand set CATCHUP_DONE ends the second chance at once.
        mark = store.read_meta().get(CATCHUP_MARK, "")
        catchup = catchup_round and mark == CATCHUP_RECONCILE
        held = mark not in ("", CATCHUP_DONE) and not catchup
        ours = Reconcile._substitute_candidates(store, rows, known) if catchup else {}
        unmoved = [row.file_id for row in rows if row.file_id in known and known[row.file_id] == row.etag]
        retry = store.gateway_retry_candidates(unmoved, GATEWAY_ERROR_RETRIES) if unmoved else set()
        stuck: set[int] = set()
        if reoffer is not None and mount.storage_id in reoffer.storages:
            # Asked once per page, and only for rows written off over there
            # whose etag did not move and that were not offered yet.
            unmoved_ids = set(unmoved)
            written_off_here = [
                row.file_id
                for row in rows
                if row.file_id in unmoved_ids
                and row.state == GIVEN_UP_STATE
                and row.reason == GIVEN_UP_REASON
                and row.file_id not in reoffer.offered
                and row.file_id not in reoffer.pending
            ]
            stuck = store.stuck_rows(written_off_here)
        stale: list[int] = []
        given_up = 0
        unchanged = 0
        for row in rows:
            stored = known.get(row.file_id)
            written_off = row.state == GIVEN_UP_STATE and row.reason == GIVEN_UP_REASON
            if written_off and ocr_enabled and Reconcile._is_a_stranded_handover(store, row, stored):
                stale.append(row.file_id)
                continue
            if row.state == EXCLUDED_STATE and row.reason == EXCLUDED_REASON and row.file_id in known:
                # D-33-01: a living row under a rule of today is work, whatever
                # its etag says; describe() turns the claim into the delete
                # order. Membership, not the value: a living row may hold None.
                stale.append(row.file_id)
                continue
            if stored == row.etag:
                if row.file_id in retry:
                    # The capped retry of a refusal (E-40-07-03): see the
                    # constant and the docstring.
                    stale.append(row.file_id)
                    continue
                if row.file_id in stuck and reoffer is not None:
                    # The one second offer after the update (E-47-03): see
                    # REOFFER_STUCK_MARK and the docstring.
                    reoffer.pending.add(row.file_id)
                    stale.append(row.file_id)
                    continue
                reason = ours.get(row.file_id)
                if reason is not None and SKIPPED_FALLBACK_WITHOUT_SIGNAL.get(reason) == row.reason:
                    stale.append(row.file_id)
                elif row.file_id in known:
                    # Membership, not the value: an unknown file whose page
                    # carries no etag compares equal to None and is not known.
                    unchanged += 1
                continue
            if stored is None and row.state == EXCLUDED_STATE and row.reason == EXCLUDED_REASON:
                # Nothing is written here, on purpose: see the constant.
                continue
            if stored is None and written_off and catchup:
                # The second chance of D-31-02, once: see the docstring.
                stale.append(row.file_id)
                continue
            if stored is None and written_off and held:
                # Left to the catch-up cycle, neither written off nor handed
                # over (M-31-01): see the docstring.
                continue
            if stored is None and written_off:
                store.give_up(
                    row.file_id,
                    storage_id=mount.storage_id,
                    root_id=mount.root_id,
                    mime=row.mime,
                    size=row.size,
                    mtime=row.mtime,
                    etag=row.etag,
                    state=row.state,
                    reason=row.reason,
                )
                given_up += 1
                continue
            stale.append(row.file_id)
        if tally is not None:
            tally.unchanged += unchanged
        return stale, given_up

    @staticmethod
    def _substitute_candidates(store: Store, rows: Sequence[FileRow], known: dict[int, str | None]) -> dict[int, str]:
        """The stored skipped codes of the page rows that could be a wrong upgrade order.

        Only rows with an unchanged etag whose Nextcloud row carries one of the
        substitutes are asked for, in one question for the whole page; the
        comparison with the exact substitute of the stored code is the caller's.
        """
        candidates = [
            row.file_id
            for row in rows
            if row.state == _SUBSTITUTE_STATE and row.reason in _SUBSTITUTES and known.get(row.file_id) == row.etag
        ]
        return store.known_skip_reasons(candidates)

    @staticmethod
    def _is_a_stranded_handover(store: Store, row: FileRow, stored: str | None) -> bool:
        """Whether this file is a lost handover to the OCR track (DI-05-23).

        Three conditions, and every one of them narrows a repair that must not
        become a nightly download of every scan on the instance.

        The version has to match. A file whose etag moved is ordinary stale work
        for the branch below, and a file this container does not know at all is
        the give-up of review finding IN-03, which is a real end state.

        The verdict of THIS container has to be the handover point. Only
        skipped(no_text_layer) says "the text track is done and the second one
        has not started"; failed(corrupt) next to the write-off is two halves
        agreeing that the file cannot be read, and requeueing that would be the
        permanent load of IN-03 through a new door.

        And the caller has already established that the other side wrote the row
        off, which is what makes the pair a finding rather than a scan that is
        simply queued for OCR right now.

        The cost is one row lookup per page row that is both known and written
        off over there, which is a small set on any instance: a file only enters
        it after the give-up rule reached it, and it leaves the set for good as
        soon as the OCR pass writes a verdict of its own. A batched question
        belongs in the store next to known_etags on the day that set is large,
        and this comment is the note for whoever finds it so.
        """
        if stored != row.etag:
            return False

        verdict = store.file_row(row.file_id)
        if verdict is None:  # pragma: no cover - known_etags answered, so there is a row
            return False
        return str(verdict["state"]) == HANDOVER_STATE and str(verdict["reason"] or "") == HANDOVER_REASON

    @staticmethod
    def _missing_of(
        store: Store, mount: Mount, after: int, upto: int, page: Any, scope: _Scope | None = None
    ) -> list[int]:
        """The files of this range the page does not carry, or nothing at all.

        ``complete`` is the veto and it is checked here rather than in the store,
        because it is a property of the answer and not of the database: a row the
        client had to refuse is missing from the page, and missing from the page
        is precisely the shape of a deletion (T-03-1201, and the contract stated
        in the module docstring of :mod:`findling.nc.files`).

        The scope is the second veto and the filter of issue #64. A blocked
        storage proposes nothing (E-47-11). A storage with one listed mount
        runs the statement of 1.7.1, untouched. A shared storage asks only for
        rows of this root and of roots no listed mount carries, and leaves out
        what Nextcloud already answered for in this round; these are
        candidates for the presence check and not yet delete orders.
        """
        if not page.complete:
            return []
        if scope is not None and scope.blocked:
            return []
        present = {row.file_id for row in page.files}
        if scope is None or not scope.shared:
            return store.gone_in_range(mount.storage_id, after, upto, final=page.final, present=present)
        candidates = store.gone_in_range(
            mount.storage_id,
            after,
            upto,
            final=page.final,
            present=present,
            root_id=mount.root_id,
            listed_roots=scope.listed_roots,
        )
        return [file_id for file_id in candidates if file_id not in scope.settled]

    @staticmethod
    async def _present_check(
        files: FileList, mount: Mount, candidates: Sequence[int], scope: _Scope
    ) -> list[int] | None:
        """The candidates Nextcloud names absent, or None when it gave no answer (issue #64).

        Asked band by band in DOC_KEY_BAND, the list ceiling of the route. None,
        a missing route and an answer in another format are no answer, for any
        band: then nothing of the page becomes a delete order and the caller
        ends the round. An id the answer leaves out is never a delete order; it
        stays a candidate and is asked again. Only "absent" deletes, which
        DocKeyService gives for a file without a filecache row and for one in
        a trash bin, a team folder's included. A file moved into another mount
        of the same storage keeps its filecache row and is therefore kept.

        Nothing of the answer is logged but a count and the ids of the mount:
        the answer carries content hashes (pitfall P7, T-03-1205).
        """
        answered: set[int] = set()
        absent: set[int] = set()
        for start in range(0, len(candidates), DOC_KEY_BAND):
            band = list(candidates[start : start + DOC_KEY_BAND])
            answer = await files.doc_keys(band)
            if answer is None or answer.route_missing or answer.format_mismatch:
                LOGGER.warning(
                    "no answer about %d delete candidates, storage=%d root=%d, ending the round",
                    len(band),
                    mount.storage_id,
                    mount.root_id,
                )
                return None
            asked = frozenset(band)
            kept = frozenset(answer.keys) & asked
            gone = (answer.absent & asked) - kept
            answered |= kept | gone
            absent |= gone
        scope.settled |= answered
        return [file_id for file_id in candidates if file_id in absent]

    async def _hand_over(self, queue: DocumentQueue, stale: Sequence[int], missing: Sequence[int]) -> bool:
        """Turn the findings of one slice into queue rows. False means: stop.

        Two calls and never one, because the two kinds are two different jobs:
        content re-reads the file, and the delete branch of the poller takes the
        document out of the index, forgets the permissions and sets the
        tombstone. This round writes neither of those itself.

        Each list travels in bands of REQUEUE_BAND, below the list ceiling of
        the PHP controller; the reasoning stands at the constant. A band that
        fails ends the round exactly like a failed call did before, without
        moving the bookmark, and the bands already delivered are harmless: a
        repeated slice hands the same ids over again and requeueAs refreshes
        the rows rather than duplicating them.
        """
        for file_ids, kind in ((stale, KIND_CONTENT), (missing, KIND_DELETE)):
            for start in range(0, len(file_ids), REQUEUE_BAND):
                band = list(file_ids[start : start + REQUEUE_BAND])
                result = await queue.requeue(band, kind=kind)
                if not result.ok:
                    LOGGER.warning("could not hand %d files of kind %s to the queue, ending the round", len(band), kind)
                    return False
        return True

    # -- the storage sweep -----------------------------------------------

    async def _sweep_vanished(
        self, store: Store, files: FileList, queue: DocumentQueue, listed: frozenset[int]
    ) -> bool | None:
        """Hand the documents of deleted, switched off and long vanished storages to the queue.

        Runs once per cycle under its own stamp (SWEEP_MARK), behind a whole
        mount list and in front of the walk, whether the quiet gate lets the
        walk go or not (run_once, D-43-01). A storage the list carries again
        loses its stamp (a bookmark nobody needs any more went right before
        this call in run_once, F4 and issue #64), and every
        storage with living rows the list no longer carries is asked about. Gone
        and deselected storages lose their documents at once (D-36-14); any
        other one is stamped on its first absence and loses them once the stamp
        is VANISHED_STORAGE_GRACE_SECONDS old (D-36-05). No answer to the
        question means no storage counts as gone or deselected: every absent one
        takes the stamped road, so nothing is deleted at once, but a storage
        whose stamp has already outlived the grace is still swept (WR-36-02).

        Deleting means delete orders through the queue and nothing else, in
        bands of REQUEUE_BAND through _hand_over. The bookmark and the stamp of a
        storage are forgotten only after all its bands arrived; a failed band
        ends the sweep, and the next due round asks again.

        Storage ids below one are never asked about, stamped or swept: the PHP
        half drops them from the question, so they would only ever take the
        stamped road and go after the grace (plan 43-02).

        True means every band of every storage arrived, also when nothing was
        absent; False means the queue refused a band; None means a backup pause
        (issue #37) ended the sweep between two storages, which is no failure.
        """
        known = await asyncio.to_thread(store.living_storages)
        await asyncio.to_thread(store.clear_vanished, listed)
        absent = sorted(storage_id for storage_id in known - listed if storage_id > 0)
        if not absent:
            return True

        answer = await files.gone_storages(absent)
        gone = answer.gone if answer is not None else frozenset()
        deselected = answer.deselected if answer is not None else frozenset()
        now = int(self._clock())

        stamped: list[int] = []
        removed: list[int] = []
        complete: bool | None = True
        for storage_id in absent:
            if not self._backup_release.is_set():
                # A backup pause must not wait behind every band of the sweep
                # (issue #37); the next due round sweeps the rest.
                LOGGER.info("storage sweep paused for a backup, %d storages handed over", len(removed))
                complete = None
                break
            if storage_id not in gone and storage_id not in deselected:
                first = await asyncio.to_thread(store.mark_vanished, storage_id, now)
                if now - first < VANISHED_STORAGE_GRACE_SECONDS:
                    stamped.append(storage_id)
                    continue
            file_ids = await asyncio.to_thread(store.living_file_ids, storage_id)
            if not await self._hand_over(queue, (), file_ids):
                LOGGER.warning("storage sweep stopped, %d storages handed over before the queue refused", len(removed))
                complete = False
                break
            await asyncio.to_thread(store.forget_storage, storage_id)
            removed.append(storage_id)

        # Counters and storage ids, never a path and never a file id (T-36-17),
        # and at most SWEEP_LOG_STORAGES ids per list (L-36-03).
        LOGGER.info(
            "storage sweep, absent=%d gone=%d deselected=%d stamped=%d removed=%d, removed storages %s, waiting %s",
            len(absent),
            len(gone),
            len(deselected),
            len(stamped),
            len(removed),
            _first_storages(removed),
            _first_storages(stamped),
        )
        return complete

    # -- the two gates ---------------------------------------------------

    async def _gate(self, queue: DocumentQueue) -> tuple[str, QueueStats]:
        """Why the queue holds the round or the slice, without writing a line.

        One of _GATE_OPEN, _GATE_CRAWL, _GATE_QUIET and _GATE_UNREADABLE. An
        unreadable counter outranks a crawl, and a crawl outranks the quiet
        mark; an unreadable counter backs off here already. The reason and not
        the state, because run_once and _walk decide about the backstop (issue
        #25, F2) before _quiet turns it into a state and a log line.
        """
        stats = await queue.stats()
        if not stats.ok:
            self._back_off()
            return _GATE_UNREADABLE, stats
        if stats.crawling:
            return _GATE_CRAWL, stats
        if stats.scheduled >= self._quiet_max:
            return _GATE_QUIET, stats
        return _GATE_OPEN, stats

    def _quiet(self, reason: str, stats: QueueStats) -> str | None:
        """None while the queue is calm enough, otherwise the state to report.

        An unreadable counter is not a quiet queue. Walking anyway would be the
        worst possible reading of "we do not know".

        Neither is an unfinished crawl, however empty the queue is. A worker
        faster than the cron paced crawl drains the stock below the quiet mark
        while the first index still runs, and a walk then reads every file the
        crawl has not reached as unknown and requeues it, only for the crawl to
        queue the same files again when it gets there (run 8 of 28-07: the
        whole partial corpus twice, 5000 passes ending as "unchanged"). That is
        why the backstop of issue #25 never opens beside a crawl.

        The quiet mark itself (D-03) is no longer without end. It counts the
        scheduled rows of every kind, and a long OCR backlog held the walk back
        for days on a large instance (issue #25, F2; at the reporter the office
        documents in the index went from 5,700 to 61,328 once he had raised the
        mark). A due walk that has waited BACKSTOP_FACTOR intervals behind it
        reaches this method as _GATE_OPEN (run_once and _walk decide that), so
        its round writes neither of the two info lines below. They are quoted
        by plan 45-20 and stay as they are.
        """
        if reason == _GATE_UNREADABLE:
            return ROUND_QUEUE_UNAVAILABLE
        if reason == _GATE_CRAWL:
            LOGGER.info("reconcile stands down, the crawl is unfinished")
            return ROUND_QUEUE_BUSY
        if reason == _GATE_QUIET:
            LOGGER.info(
                "reconcile stands down, %d rows are scheduled and the quiet mark is %d",
                stats.scheduled,
                self._quiet_max,
            )
            return ROUND_QUEUE_BUSY
        return None

    def _held_since(self, store: Store) -> float:
        """The moment the quiet mark first held a due walk, stamped now if none stands.

        One write per wait and not one per tick (issue #25, F2). A stamp that is
        no number or lies in the future (a clock set back) reads as now and is
        written again, so the backstop opens neither at once nor never.
        """
        now = float(int(self._clock()))
        raw = store.read_meta().get(QUIET_HELD_MARK)
        try:
            since = float(int(raw)) if raw else None
        except ValueError:
            since = None
        if since is None or since > now:
            store.write_meta(QUIET_HELD_MARK, str(int(now)))
            return now
        return since

    def _is_due(self, store: Store) -> bool:
        """Whether a cycle may start now, against our own clock and the stamps.

        Four answers in order. A catch-up cycle the upgrade to 1.5 asked for
        (CATCHUP_MARK on CATCHUP_RECONCILE, worker/catchup.py) is due at once,
        whatever the hour and the pause say: the files it finds are documents
        the instance has and nobody can find yet. The quiet gate still stands
        before it, with its backstop: a due cycle the quiet mark holds for
        BACKSTOP_FACTOR intervals runs anyway, never beside a crawl (issue #25,
        F2). That is why run_once asks this method while the quiet mark holds,
        and why only a due cycle stamps the wait. An interrupted walk is always
        due, because a
        half-finished comparison is worth less than none at all. A container that
        never ran a cycle is due at once, and the quiet gate above is what keeps
        that from colliding with an initial index. Everything else waits out the
        minimum pause and then prefers the configured hour, with one escape: at
        twice the pause it runs whatever the hour is, because a box that is only
        switched on during the day must not lose the guarantee entirely.
        """
        if _catchup_requested(store):
            return True
        state = store.reconcile_state()
        if state.unfinished or _cycle_begun(store):
            # A stop exactly between two mounts leaves no bookmark above zero;
            # CYCLE_BEGUN_MARK carries that interruption (plan 47-08).
            return True
        return self._cadence_due(state.last_finished_at)

    def _sweep_due(self, store: Store) -> bool:
        """Whether the storage sweep may run now, against its own stamp (D-43-01).

        The same cadence as the walk: due at once while it never got through,
        then the minimum pause, the preferred hour and the escape at twice the
        pause. A stamp nobody could have written reads as never.
        """
        raw = store.read_meta().get(SWEEP_MARK)
        try:
            last_at = float(int(raw)) if raw is not None else None
        except ValueError:
            last_at = None
        return self._cadence_due(last_at)

    def _cadence_due(self, last_at: float | None) -> bool:
        """The cadence rule shared by the walk and the sweep, after the last time either got through."""
        if last_at is None:
            return True

        elapsed = self._clock() - last_at
        interval = self._min_interval * 3600.0
        if elapsed < interval:
            return False
        if self._hour_of() == self._hour:
            return True
        return elapsed >= 2 * interval

    # -- plumbing --------------------------------------------------------

    def _open(self) -> tuple[Store, FileList, DocumentQueue] | None:
        """Build the client and the two shells exactly once, or report no state.

        One client for the whole round. A walk over a large instance is many
        pages, and a client per page would pay a connection setup plus, on the
        PHP side, a Nextcloud bootstrap including the signature check for every
        single one of them.
        """
        if self._store is None:
            self._store = _open_state()
        if self._store is None:
            return None
        if self._files is None or self._queue is None:
            self._client = self._client_factory()
            self._files = self._files_factory(self._client)
            self._queue = self._queue_factory(self._client)
        return self._store, self._files, self._queue

    @staticmethod
    def _report(state: str, mounts: int, tally: _Tally) -> RoundResult:
        """One log line of counters, and the same numbers as a result."""
        LOGGER.info(
            "reconcile round %s, mounts=%d slices=%d seen=%d unchanged=%d stale=%d missing=%d given_up=%d checked=%d blocked=%d",  # noqa: E501 - one line, read by scripts/ci/shared_storage_64.sh
            state,
            mounts,
            tally.slices,
            tally.seen,
            tally.unchanged,
            tally.stale,
            tally.missing,
            tally.given_up,
            tally.checked,
            tally.blocked,
        )
        return RoundResult(
            state,
            mounts=mounts,
            seen=tally.seen,
            unchanged=tally.unchanged,
            stale=tally.stale,
            missing=tally.missing,
            given_up=tally.given_up,
            slices=tally.slices,
            checked=tally.checked,
            blocked=tally.blocked,
        )

    def _back_off(self) -> None:
        """Grow the extra pause: one tick, doubling up to an hour."""
        self._cooldown = min(self._cooldown * 2, 3600.0) if self._cooldown else self._tick

    def _reset_cooldown(self) -> None:
        """A round that got through has no reason to wait longer than the tick."""
        self._cooldown = 0.0


def _begin_cycle(store: Store, now: int) -> None:
    """Set CYCLE_BEGUN_MARK unless a cycle already stands begun; the first moment wins."""
    if not store.read_meta().get(CYCLE_BEGUN_MARK):
        store.write_meta(CYCLE_BEGUN_MARK, str(now))


def _cycle_begun(store: Store) -> bool:
    """True while a cycle began and has not walked every listed mount to its end."""
    return bool(store.read_meta().get(CYCLE_BEGUN_MARK))


def _clear_held_since(store: Store) -> None:
    """End the wait behind the quiet mark after a whole cycle (issue #25, F2).

    The empty string, because the store has no delete of a meta key; written
    only when a moment stands, so an ordinary cycle costs no write.
    """
    if store.read_meta().get(QUIET_HELD_MARK):
        store.write_meta(QUIET_HELD_MARK, "")


def default_reconcile() -> Reconcile:
    """The reconcile of the running container; its resources open on the first round."""
    return Reconcile()


def default_catchup_reconcile() -> Reconcile:
    """The one time reconcile of the catch-up of 1.5 where the reconcile is off.

    The same object as :func:`default_reconcile`; a factory of its own so that
    main.py keeps it apart from the regular one and a test can replace each.
    """
    return Reconcile()


# The two helpers below are copies of the ones in worker/poller.py, and the copy
# is deliberate. They are private there, this module may not reach into the
# internals of a sibling, and making them public would be an edit to a module
# this plan does not own. Ten lines twice are cheaper than either.


async def _first_of(*waits: Awaitable[Any]) -> None:
    """Wait until the first of these finishes, then let the others go."""
    tasks = [asyncio.ensure_future(wait) for wait in waits]
    try:
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def _pause(seconds: float, stop_event: asyncio.Event) -> None:
    """Wait out the pause, or return at once when the stop event arrives."""
    if seconds <= 0:
        await asyncio.sleep(0)
        return
    with contextlib.suppress(TimeoutError):
        await asyncio.wait_for(stop_event.wait(), timeout=seconds)


__all__ = [
    "EXCLUDED_REASON",
    "EXCLUDED_STATE",
    "GIVEN_UP_REASON",
    "GIVEN_UP_STATE",
    "RECONCILE_STOP_SECONDS",
    "REQUEUE_BAND",
    "ROUND_NOT_DUE",
    "ROUND_NO_STATE",
    "ROUND_QUEUE_BUSY",
    "ROUND_QUEUE_UNAVAILABLE",
    "ROUND_UNAVAILABLE",
    "ROUND_WALKED",
    "SWEEP_LOG_STORAGES",
    "VANISHED_STORAGE_GRACE_SECONDS",
    "Reconcile",
    "RoundResult",
    "default_catchup_reconcile",
    "default_reconcile",
]
