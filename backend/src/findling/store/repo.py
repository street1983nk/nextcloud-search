"""The one module in Findling that contains SQL.

Everything the container knows about its own operating state lives here: which
file carries which verdict, which user may see which file, and which versions the
index was built with. Three properties are worth stating before the first line of
code, because each of them is an answer to a way this class of app has failed
before.

**There is no pending state and no work queue.** A file is either judged
(``indexed``, ``skipped`` or ``failed``) or it is not in the ``files`` table at
all. What is still to do lives in Nextcloud, and how far the crawl got lives in
the argument of the next background job. The obvious extension of this module
would be a ``pending`` row, and it would create a second place claiming to know
the backlog. After the first hard kill the two would disagree, and the app would
be back at the failure it was written to avoid: documents that are silently never
indexed.

**Reasons come from a closed list.** ``state`` and ``reason`` are validated
against :data:`STATE_REASONS` on every write. These values are rendered on an
admin page in phase 4, and a free text field is the shortest path to a file name
appearing in a place where no file name may appear.

**The prefilter is not a security boundary.** See :meth:`Store.prefilter_visible`.

This module deliberately does not import ``findling.config``. Every path arrives
as an argument, which keeps the store testable without an environment and lets
the callers decide where their database lives.
"""

from __future__ import annotations

import json
import logging
import re
import sqlite3
import time
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final
from uuid import uuid4

if TYPE_CHECKING:
    from findling.store.vectors import VectorSink

_LOG = logging.getLogger(__name__)

_SCHEMA_FILE: Final = Path(__file__).with_name("schema.sql")

# Bumped when schema.sql changes in a way that an existing database cannot simply
# absorb. It is a mark, not a migration: this module reports the difference and
# lets the caller decide, because "reset a subset" and "throw the index away" are
# not decisions a storage layer gets to make.
#
# Raised to "2" by phase 6, and what the jump means is worth stating because it
# is the opposite of what a schema jump usually means. Phase 6 only adds: two
# tables in a database of its own (store/vectors.sql) and one more key in the
# meta table, whose names were left open for exactly this case. Every statement
# of both schema files is IF NOT EXISTS, so an existing database absorbs the
# change on the next open, and **no reindex of the full text stock is needed**
# (D-21). That property is valuable and is kept on purpose: a rebuild of the
# tantivy index costs hours on the box this project targets, and nothing about a
# vector table justifies one.
#
# Not raised by plan 43-16 either, for the same reason. The column files.doc_key
# and its index files_storage_doc_key are additive and nullable: open_store adds
# the column to an existing table before schema.sql runs (_add_doc_key_column),
# every row keeps its verdict, and a NULL only means "not asked yet", which the
# backfill in worker/doc_keys.py answers band by band. Nothing about it needs a
# reindex, so nothing about it may claim one.
SCHEMA_VERSION: Final = "2"

# The meta key the number above is written under, and it is deliberately not
# "schema_version".
#
# That key exists and belongs to somebody else: it carries the layout of the
# *tantivy* schema (findling.config.SCHEMA_VERSION) and is one of the marks that
# invalidate the index, which is what schema.sql says over the meta table. The
# two numbers happened to be equal until phase 6, so one key served both by
# accident. Raising this one under that key would claim a new tantivy schema
# layout and force exactly the reindex the paragraph above rules out.
STORE_SCHEMA_MARK: Final = "store_schema_version"

# The mark that says which vector stock lies next to this state database: model,
# quantisation, dimensions and token cap, composed in
# :func:`findling.store.vectors.embedding_mark`.
EMBEDDING_MARK: Final = "embedding_version"

# The mark that names the language set the index on disk was built with, spelled
# here because the seed below has to skip it by name. It is defined in
# findling.index.open as LANGUAGES_MARK, which is the module that puts it into
# the set of expected marks; a literal here keeps the store from importing the
# index side, and the same literal stands in version_mismatch for index_version
# and tantivy_version for the same reason. The seed test in
# tests/test_store_repo.py fails the moment the two spellings part company.
_LANGUAGES_MARK: Final = "languages"

# The seventh mark, the Dutch constituent list body_nl was split with, and the
# value it carries when there is none (decision D-06 of phase 21). Both are
# findling.index.open.DUTCH_MARK and findling.index.wordlist_nl.DUTCH_LIST_OFF on
# the index side, and literals here for the reason given above: the store does
# not import the index side. A case in tests/test_store_repo.py holds the two
# spellings of each together.
_DUTCH_MARK: Final = "wordlist_hash_nl"
_DUTCH_LIST_OFF: Final = "off"

# What a body field in the field can be, and deliberately not what the factory
# setting is today.
#
# Up to and including 1.2.0 config._languages() filtered FINDLING_LANGUAGES
# against DEFAULT_LANGUAGES, which was ("de", "en") in every release that was
# ever published, so no installation out there can carry a body field outside
# this pair. That is a statement about the past and it stays true whatever the
# factory setting becomes: DEFAULT_LANGUAGES may move with a future release,
# this tuple may not, and importing the one into the other would quietly widen
# the exception below on the day somebody changes the default.
LEGACY_LANGUAGES: Final = ("de", "en")

# The mark that names the layout of the tantivy schema the index on disk was
# built under. It is findling.config.SCHEMA_VERSION on the index side and a
# literal here for the same reason index_version and tantivy_version are: this
# module does not import the index side, and it does not import
# findling.config at all (see the module docstring).
_SCHEMA_MARK: Final = "schema_version"

# The steps a schema mark may take without the index having to be rebuilt,
# written as (stored, expected) pairs.
#
# Plan 18-01 raised the schema from nine fields to thirteen and the mark from 1
# to 2. The mark in an existing meta table did not move with it and must not:
# it names what lies in the directory, and on an installation that upgraded
# from 1.2.0 that directory still holds nine fields, because Index.open reads
# the persisted schema back and build_schema() is never called there. The mark
# becomes a 2 when the rebuild that makes it true has run and the new directory
# is in place (findling.index.rebuild.stamp_after_swap), and at no earlier
# moment. So on every stock installation the stored 1 against the expected 2 is
# the designed intermediate state rather than a divergence, and calling it one
# sends the whole field into the reindex D-04 forbids. That is not a
# hypothetical: it happened in the CI leg "Store upgrade 5" of deploy-harp run
# 35989391950 on 2026-09-24, which is where this constant comes from.
#
# What makes the step safe is a set inclusion and not an opinion: every field
# the query builder names stands in both generations, which
# backend/tests/test_schema_generations.py holds as
# set(DEFAULT_FIELDS) <= set(FIELDS_SCHEMA_1). An index of the old layout can
# therefore answer every query this code builds.
#
# Plan 30-03 wrote down the two steps to schema 3, before schema 3 exists, on
# owner decision D-30-08 (phase 30 is the only schema step of the milestone,
# SCHEMA_VERSION 2 to 3, LEGACY_SCHEMA_STEPS ("2","3") and ("1","3")).
#
# ("2", "3"): schema 3 adds the one field body_cs and drops none, so every field
# the query builder names stands in both generations. The test file named above
# holds that as set(FIELDS_SCHEMA_1) <= set(FIELDS_SCHEMA_2) <= set(FIELDS),
# with FIELDS_SCHEMA_2 frozen as the thirteen names of 1.3.0 to 1.4.2. The empty
# body_cs of a schema 2 directory is reached only once cs is switched on, which
# is a drift of the language mark and starts the rebuild on its own.
#
# ("1", "3"): a 1.2.x installation that goes straight to 1.5 would otherwise get
# exactly the full rebuild that ("1", "2") prevents, for the same reason and with
# the same inclusion behind it.
#
# Issue #53 raised the schema from 3 to 4 for body_zh, and wrote the three steps
# to schema 4 down here in the same commit, as the line below asks.
#
# ("3", "4"): schema 4 adds the one field body_zh and drops none, so every field
# the query builder names stands in both generations. The test file named above
# holds that as set(FIELDS_SCHEMA_1) <= set(FIELDS_SCHEMA_2) <= set(FIELDS_SCHEMA_3)
# <= set(FIELDS), with FIELDS_SCHEMA_3 frozen as the fourteen names since
# 1.5.0, and asserts that the difference to FIELDS is body_zh alone. The empty
# body_zh of a schema 3 directory is reached only once zh is switched on, which
# is a drift of the language mark and starts the re-analysis rebuild on its own
# (no crawl, no OCR, no new embedding); until then the field plan of
# findling.api.resources leaves body_zh out, because the language mark does not
# name zh, and _probed would drop it for a directory without the field anyway.
#
# ("2", "4") and ("1", "4"): a 1.3.x or 1.4.x installation, or a 1.2.x one, that
# goes straight to the release with schema 4 would otherwise get exactly the
# full rebuild that ("2", "3") and ("1", "3") prevent, with the same nested
# inclusion behind it.
#
# Pairs and not a comparison of numbers, and that is the whole ratchet. A
# schema 4 that drops a field would inherit nothing from this line: whoever
# raises the mark again has to write the new pair down here and say in the same
# commit why the older layout still answers. A rule of the shape
# int(stored) < int(expected) would excuse that raise silently.
LEGACY_SCHEMA_STEPS: Final = frozenset({("1", "2"), ("2", "3"), ("1", "3"), ("3", "4"), ("2", "4"), ("1", "4")})

# Where the redelivery of the vector stock has got to, or an empty value when no
# redelivery is running.
#
# It is a meta key and not a member of the marks above, because it says nothing
# about a version: it is the position of a sweep. It is written down rather than
# kept in the poller for one reason, and it is the reason ``rebuild_pending``
# next to the index generation is written down as well: a container restarts in
# the middle of the work, and a cursor that lived only in a process would leave
# the rest of the stock unwritten with nothing anywhere saying so.
EMBEDDING_BACKLOG_MARK: Final = "embedding_backlog_at"

# Where the one time re-check of the old stock after the upgrade to 1.4.0 has
# got to (D-29-10, worker/recheck.py). An empty or missing value means it has
# not started, digits are the cursor (the last file id whose band reached the
# queue), and "done" means it is over and never comes back.
#
# A meta key of its own for the reason EMBEDDING_BACKLOG_MARK is one: it is the
# position of a sweep and not a version. Raising the index generation instead
# would have forgotten every verdict and re-read the whole instance, days of
# work on a weak box, to fix a few classes of files; this mark touches nothing
# but itself. Written down rather than kept in the process, because a container
# restarts in the middle of the work and the rest of the sweep must resume.
RECHECK_MARK: Final = "recheck_1_4_0"

# Where the one time catch-up after the upgrade to 1.5 has got to (FMT-06,
# D-31-01, worker/catchup.py). A meta key of its own for the reasons of
# RECHECK_MARK above. Its values: missing means not started; digits are the
# cursor of part A, the walk over this database; CATCHUP_RECONCILE means part A
# is over and one reconcile cycle is due at once (part B), or running; and
# CATCHUP_DONE means one such cycle has finished. A value nobody could have
# written starts part A again at zero.
CATCHUP_MARK: Final = "recheck_1_5_0"
CATCHUP_RECONCILE: Final = "reconcile"
CATCHUP_DONE: Final = "done"

# The moment the storage sweep of the reconcile last got through completely,
# whole seconds as a string, or missing while it never did (D-43-01, plan 43-02).
# A meta key of its own because the sweep keeps a cadence of its own since
# 1.6.3: it no longer follows the walk, which the quiet gate can hold back for
# days on an instance whose crawl does not end (issue #25). Written only after
# every band of every swept storage reached the queue, so a refused band or a
# backup pause leaves it alone and the next due round sweeps again.
SWEEP_MARK: Final = "storage_sweep_at"

# The moment a due walk of the reconcile was first held back by the quiet mark,
# whole seconds as a string; missing or the empty string means it is not held
# (issue #25, F2, plan 45-24). The quiet mark counts the scheduled rows of every
# kind, so a long OCR backlog held the walk back for days on a large instance.
# Once this moment lies twice the minimum interval back, the walk runs anyway,
# never beside a crawl (worker/reconcile.py, BACKSTOP_FACTOR). Written only when
# a due walk stands down because of the quiet mark, at the start of a round or
# before a slice, and only while none stands; a crawl writes nothing. Cleared
# (the empty string, there is no delete of a meta key) only after a round
# walked every mount to its end, so a short dip below the mark keeps it. A meta
# key of its own for the reasons of SWEEP_MARK above: a restart in the middle
# of the wait must not start it again.
QUIET_HELD_MARK: Final = "reconcile_quiet_held_since"

# Whether the refusal streaks 1.6.2 left behind have been renewed once (plan
# 43-20, D-43-16, run 42482017221). 1.6.2 knew no skipped(unreadable): every
# refusal of the gateway was failed(gateway_error) and lengthened the streak in
# attempts, so on a long running instance the cap of the reconcile is spent and
# such a file never reaches the gateway of 1.6.3, which would judge it
# unreadable with a remedy. Missing means not yet, RENEW_DONE means done for
# good. A meta key of its own for the reasons of RECHECK_MARK above.
REFUSAL_RENEW_MARK: Final = "refusal_streaks_1_6_3"
RENEW_DONE: Final = "done"

# The same once more for 1.7.0 (issue #59, plan 45-18): 1.6.x judged the
# refusal of the secure view of Nextcloud Office failed(gateway_error), so on an
# instance with a watermark the streak of such a file is spent and the
# reconcile never hands it to 1.7.0, which reads it as its owner. The same
# renewal under a mark of its own, so a database that ran 1.6.3 or later, and
# carries REFUSAL_RENEW_MARK already, gets it once as well. At most three more
# requests per such file and database (T-45-69).
REFUSAL_RENEW_MARK_1_7_0: Final = "refusal_streaks_1_7_0"

# The verdict generation a companion announces from 1.7.0 on (#59, the one that
# reads a file under the watermark as its owner). The renewal of 1.7.0 waits
# for it, see Store.renew_refusal_streaks (plan 45-20).
RENEW_1_7_0_MIN_GENERATION: Final = 4

# The renewal itself: attempts back to 1, the value a streak starts at in
# _RECORD_SQL, so the stored refusal counts as the first one of a new streak and
# the reconcile asks again up to its cap, exactly as after a fresh refusal. Only
# failed(gateway_error): skipped(unreadable) does not exist before 1.6.3, and
# repeatedly_stuck is a give-up with a count of its own.
_RENEW_REFUSALS_SQL: Final = """
UPDATE files SET attempts = 1
WHERE deleted_at IS NULL AND state = 'failed' AND reason = 'gateway_error' AND attempts > 1
"""

# The marks that say nothing about the tantivy index.
#
# :meth:`Store.version_mismatch` reports every divergence it finds, including
# this one, and it decides nothing; the split lives here so that the callers who
# do decide can ask one place rather than each carrying its own list. A drift of
# the embedding mark means the vectors no longer match the model this build
# runs, and the consequence of that belongs in the vector path: the vector stock
# is rebuilt, the full text stock is not touched (D-21).
VECTOR_ONLY_MARKS: Final = frozenset({EMBEDDING_MARK})

# The value a version mark carries when nobody named it. It compares unequal to
# every real version, so an index built by an analyzer that never identified
# itself shows up as a mismatch on the next start. That is the intended answer:
# an unnamed analyzer is exactly as trustworthy as a wrong one.
UNKNOWN_VERSION: Final = "unknown"

# Written once, when the database is created, and never touched again. A caller
# that knows better hands its values to open_store; anything it leaves out gets
# the placeholder above.
#
# Only one value in here is owned by this module, and it is the one under
# STORE_SCHEMA_MARK. The tantivy schema layout, the analyzer, the word list and
# the tantivy release are all facts of the index side, so a database this module
# created without being told gets the placeholder for them and reads as a
# divergence on the next comparison. That is the intended answer everywhere
# else in this file already: an unnamed version is exactly as trustworthy as a
# wrong one.
#
# One expected mark is missing from here on purpose, and the seed below skips it
# a second time so that a caller cannot hand it in either: the language mark of
# owner decision E-17-4 option a (2026-09-24). Every other mark is a fact about
# code that is already on disk, while this one would be the wish of the running
# container written down as if it were such a fact. A seeded language mark makes
# version_mismatch agree with itself: the container asks whether the index was
# built with the languages it wants, the seed has just written that it was, and
# the one installation the mark exists for, the one switching a language on at
# the upgrade, never rebuilds and stays empty in the new language (T-18-05-01).
#
# The precedent for a mark that is deliberately kept out of a set is in the tree
# twice: EMBEDDING_MARK is left out of index.open.expected_versions and added by
# api/resources.py afterwards, and stamp_after_rebuild skips index_version with
# a paragraph of its own. This is the third of that kind and not a new habit.
#
# A second expected mark is missing for the same reason since plan 21-05: the
# Dutch list mark wordlist_hash_nl. Seeding it would write the list the container
# would use today as if body_nl on disk had been split with it, and the
# installation switching Dutch on would never rebuild (threat T-21-05-01).
_DEFAULT_META: Final[Mapping[str, str]] = {
    STORE_SCHEMA_MARK: SCHEMA_VERSION,
    "schema_version": UNKNOWN_VERSION,
    "index_version": "0",
    "analyzer_version": UNKNOWN_VERSION,
    "wordlist_hash": UNKNOWN_VERSION,
    "tantivy_version": UNKNOWN_VERSION,
    EMBEDDING_MARK: UNKNOWN_VERSION,
}

# Ten seconds. The writer holds its transactions for milliseconds, so a reader
# that waits longer than this is not contending, it is looking at a stuck writer.
_BUSY_TIMEOUT_MS: Final = 10_000

# Candidates per prefilter query. SQLITE_LIMIT_VARIABLE_NUMBER is 250000 in the
# build this was measured against, so the old 999 rule does not apply and a band
# of 1000 is not needed to stay legal. It is here so that the function does not
# depend on a build option at all: the limit is compile time, our candidate lists
# are not, and splitting costs nothing measurable next to the Tantivy query that
# produced them.
_ACL_BAND: Final = 1000

# The reserved uid of a file whose real user list was too long to travel.
#
# Nextcloud caps the list at QueueService::MAX_USERS and marks the job when it
# did, because an instance wide team folder otherwise puts the complete user list
# of the instance on every single file (perf audit M5). A capped list must not be
# written as if it were the truth: the file would drop out of the prefilter for
# everybody behind the cap, and the search would hide documents from people who
# are allowed to read them.
#
# So the container writes one row with this uid instead, and the prefilter treats
# it as "this file is a candidate for anybody". That is a deliberate generosity
# and not a right: the prefilter is allowed to be wider than the truth and never
# narrower, because the only authority is the PHP recheck through
# getUserFolder()->getFirstNodeById() (COMP-04). Nothing is shown to anybody on
# the strength of this row; it merely costs the recheck a candidate it will
# usually reject.
#
# The asterisk is safe as a reserved value because Nextcloud refuses it in a user
# id, so no real account can ever collide with it.
ACL_ANY_USER: Final = "*"

# The closed list, taken from the measured taxonomy in the phase research. A file
# is judged exactly once and carries one of these pairs; there is no fourth state,
# because a file that is still to be done has no row at all.
#
# The split between skipped and failed is about meaning, not about severity:
# skipped is "we decided not to index this", failed is "we wanted to and could
# not". Only failed is an error on the status page, and only skipped/no_text_layer
# is the list phase 3 reads to learn which PDFs need OCR. Getting a file into the
# wrong bucket makes both numbers lie, which is why record refuses to guess.
#
# Adding a reason is a deliberate act: it shows up in the admin UI and needs a
# German label there. Reasons are never composed at runtime and never carry a
# path, a file name or an exception message.
STATE_REASONS: Final[Mapping[str, frozenset[str | None]]] = {
    "indexed": frozenset({None, "truncated"}),
    "skipped": frozenset(
        {
            "too_large",
            "mime_not_allowed",
            "encrypted",
            "no_text_layer",  # the bridge to phase 3: these are the OCR candidates
            "empty_text",
            "too_many_cells",
            "gone",
            "image_not_ocrable",  # a picture too small or too flat to carry text
            "excluded",  # an admin rule, not a property of the file
            "unreadable",  # a permission setting, not a deletion (#14)
            "system_file",  # a sidecar of the operating system or of Office, not a document
            "legacy_format",  # a format this image does not read, under a name it would
            "unsupported_variant",  # an honest verdict on a variant, not a broken file
            "archive_limit",  # a safety limit of the container, not a broken file
            "blocked_malicious",  # an attack signature, refused so the container keeps running
        }
    ),
    "failed": frozenset(
        {
            "empty_file",
            "corrupt",
            "xml_invalid",
            "encoding_unknown",
            "timeout",
            "out_of_memory",
            "gateway_error",
            "policy_blocked",  # a rule keeps every user asked from reading it (#59)
            "repeatedly_stuck",
            "ocr_failed",  # the engine ended with a non zero code or was killed by a signal
            "ocr_unavailable",  # no engine and no language data in this image
        }
    ),
}


# One upsert for both cases. A second attempt on the same file overwrites the
# verdict and the metadata, because the crawl may have handed over a moved or
# renamed file, and raises attempts, which is the only counter that must survive
# the overwrite.
#
# One exception since plan 41-01 (E-40-07-03, post audit F-40N-02): entering a
# streak of failed(gateway_error) sets attempts to 1. A streak is the same
# refusal on the same etag, so the counter answers the one question the
# reconcile asks of such a row, how often this version was refused, and not the
# life story of the file. Every other write counts on as before, a refusal on
# the same etag after a refusal included. No schema change: the column exists.
#
# Since plan 43-18 (D-43-16) a refusal is either pair: failed(gateway_error) or
# skipped(unreadable), the container verdict of a gateway 422. Both are one
# streak on the same etag, so a sharing violation or a file that was offline
# is asked again a few times instead of staying unreadable for good, and a
# change between 500 and 422 does not reset the cap.
#
# Since plan 45-18 (issue #59, owner 08:47) failed(policy_blocked), the verdict
# of a 403 with X-Findling-Refusal: policy, is the third pair of that streak.
_RECORD_SQL: Final = """
INSERT INTO files (file_id, storage_id, root_id, path, title, mime, size, mtime,
                   etag, content_hash, text_chars, state, reason, attempts, ocr_used,
                   indexed_at, index_version, doc_key)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?)
ON CONFLICT(file_id) DO UPDATE SET
    -- A verdict without a key keeps the stored one (R2, plan 43-16).
    doc_key       = COALESCE(excluded.doc_key, files.doc_key),
    storage_id    = excluded.storage_id,
    root_id       = excluded.root_id,
    path          = excluded.path,
    title         = excluded.title,
    mime          = excluded.mime,
    size          = excluded.size,
    mtime         = excluded.mtime,
    etag          = excluded.etag,
    content_hash  = excluded.content_hash,
    text_chars    = excluded.text_chars,
    state         = excluded.state,
    reason        = excluded.reason,
    attempts      = CASE
        WHEN ((excluded.state = 'failed' AND excluded.reason IN ('gateway_error', 'policy_blocked'))
              OR (excluded.state = 'skipped' AND excluded.reason = 'unreadable'))
             AND NOT (((files.state = 'failed' AND files.reason IN ('gateway_error', 'policy_blocked'))
                       OR (files.state = 'skipped' AND files.reason = 'unreadable'))
                      AND files.etag IS excluded.etag)
        THEN 1
        ELSE files.attempts + 1
    END,
    -- Overwritten rather than accumulated, and that is the caller's job to get
    -- right: the value describes the attempt that is being written, so a caller
    -- that re-records an existing verdict has to carry the old flag over. The
    -- poller does exactly that on the rename path, where nothing was extracted
    -- at all and the text in the index is the text OCR produced earlier.
    ocr_used      = excluded.ocr_used,
    indexed_at    = excluded.indexed_at,
    index_version = excluded.index_version,
    -- The restore from the trash bin, and the reason there is no revive method.
    -- A file that is being judged again is by definition not deleted, so the
    -- upsert lifts the tombstone rather than a second entry point that every
    -- future caller would have to remember. Without this line a restored file
    -- would carry deleted_at forever, is_unchanged would answer False on every
    -- pass, and the container would re-extract it for good.
    deleted_at    = NULL
"""

# The two halves of acl_totals, kept apart on purpose and measured rather than
# reasoned about.
#
# The form they replace was one statement, SELECT COUNT(*), COUNT(DISTINCT
# file_id) FROM acl, and its plan says USE TEMP B-TREE FOR count(DISTINCT):
# SQLite builds an ephemeral index with one entry per document, on every single
# call. The admin page polls this figure, so a 50k file instance paid for a
# temporary structure the size of its corpus several times a minute, on a box
# whose whole RAM budget is 4 GB.
#
# The replacement asks twice. The document count runs DISTINCT over the existing
# acl_file index, which delivers file_id in order, so the distinct step is a
# comparison against the previous row and costs no memory at all. Measured on
# 150000 rows over 50000 documents: 14.4 ms for the old single statement against
# 8.9 ms for these two, and no temporary b-tree in either plan.
#
# What was weighed and rejected: a counter maintained on every ACL write. It
# would make both numbers free, and it would be a second place in this container
# claiming to know them. The header of this module argues against exactly that
# for the work stock, and the argument does not get better for a statistic: after
# the first hard kill the counter and the table disagree, and the admin page then
# reports a corpus size that nothing on disk supports.
_ACL_ROWS_SQL: Final = "SELECT COUNT(*) FROM acl"
_ACL_DOCUMENTS_SQL: Final = "SELECT COUNT(*) FROM (SELECT DISTINCT file_id FROM acl)"

# deleted_at was NULL throughout phase 2 and is written by tombstone since plan
# 03-03. The condition was put here before the writer existed so that a tombstone
# could never make a deleted file look unchanged and therefore untouchable, and
# it is what lets a restored file be indexed again although its bytes never
# changed.
# The measure of an unfinished rebuild (DI-04-04). Rows of an older generation
# are the files the running code has not looked at yet, and a tombstoned row is
# a file it never will, so it must not hold the rebuild open forever.
_VERDICTS_OLDER_THAN_SQL: Final = """
SELECT COUNT(*) FROM files WHERE index_version < ? AND deleted_at IS NULL
"""

# How many living documents are in the index, and which ones they are.
#
# Both exclude tombstoned rows, and that exclusion is the whole reason they
# exist next to :meth:`Store.counts`. That method groups by state without
# looking at ``deleted_at``, because the status page wants the verdict of every
# row it ever wrote; a deleted document keeps the state ``indexed`` and loses
# its vectors in the same call. Counting it here would mean the two figures can
# never be equal again on any instance where somebody removed a file, and the
# one condition that says the vector stock is complete would be unreachable for
# ever. :meth:`Store.verdicts_older_than` leaves tombstones out for exactly this
# reason and says so in the same words.
_INDEXED_ALIVE_SQL: Final = """
SELECT COUNT(*) FROM files WHERE state = 'indexed' AND deleted_at IS NULL
"""

# The two counters behind the deduplicated coverage figure of the admin page
# (plan 39-01, Weg C of 35-DEDUP-NOTIZ). The PHP side groups the storages of one
# share that is mounted once per user and keeps one of each group in its sum; it
# names the others, and these two statements say how many living documents of
# the named storages the index holds, and how many of them carry a vector.
# Living for the same reason as _INDEXED_ALIVE_SQL above. Banded at
# _LEFT_OUT_BAND storages, well under the variable limit of SQLite, and the
# bands add up because a file belongs to exactly one storage. The vector count
# reads the plain table chunks of the attached vector database through its index
# chunks_file; EXISTS rather than COUNT(DISTINCT) over a join, so SQLite walks
# the rows of the storage once and builds no temporary b-tree for the distinct
# step (the reasoning of _ACL_DOCUMENTS_SQL above).
_LEFT_OUT_BAND: Final = 500

# The three state counters of /status, the diagnosis tool and the empty index
# check of the poller, living rows only (plan 43-03). None of the three wants a
# tombstone: a deleted file is neither indexed, skipped nor failed any more.
_COUNTS_SQL: Final = "SELECT state, COUNT(*) FROM files WHERE deleted_at IS NULL GROUP BY state"
_LIVING_IN_STORAGES_SQL: Final = (
    "SELECT COUNT(*) FROM json_each(?) j CROSS JOIN files f INDEXED BY files_storage "
    "ON f.storage_id = CAST(j.value AS INTEGER) WHERE f.deleted_at IS NULL"
)
_INDEXED_IN_STORAGES_SQL: Final = (
    "SELECT COUNT(*) FROM files WHERE state = 'indexed' AND deleted_at IS NULL AND storage_id IN ({placeholders})"
)
_EMBEDDED_IN_STORAGES_SQL: Final = (
    "SELECT COUNT(*) FROM files f WHERE f.state = 'indexed' AND f.deleted_at IS NULL "
    "AND f.storage_id IN ({placeholders}) "
    "AND EXISTS (SELECT 1 FROM vec.chunks c WHERE c.file_id = f.file_id)"
)

_INDEXED_FILE_IDS_SQL: Final = """
SELECT file_id FROM files
 WHERE state = 'indexed' AND deleted_at IS NULL AND file_id > ?
 ORDER BY file_id
 LIMIT ?
"""

# The raw reader of the re-check (D-29-10). Every living row above the cursor,
# whatever its verdict, because the choice is made in worker/recheck.py: the
# sidecar rule asks for the base name of the path, which is a question for
# Python and never one for a LIKE over the whole path (T-29-17), and this module
# imports nothing from findling.extract. Tombstones stay out: a deleted file has
# nothing left to re-check.
_RECHECK_SCAN_SQL: Final = """
SELECT file_id, state, reason, path FROM files
 WHERE deleted_at IS NULL AND file_id > ?
 ORDER BY file_id
 LIMIT ?
"""

# The sister of the query above for the catch-up of 1.5 (worker/catchup.py): the
# same walk, plus the mimetype. The selection there decides by the type the
# server determined, and a give-up row of the reconcile carries no path at all,
# so the file name alone would miss exactly the rows D-31-02 asks for.
_CATCHUP_SCAN_SQL: Final = """
SELECT file_id, state, reason, path, mime FROM files
 WHERE deleted_at IS NULL AND file_id > ?
 ORDER BY file_id
 LIMIT ?
"""

# Puts every reconcile bookmark back at the front of its mount, and nothing
# else: started_at, finished_at and every row of the files table stay. The
# catch-up cycle of 1.5 calls it once, so that the cycle it waits for covers
# every page under the catch-up rules and not only the rest of a walk that
# began before them. Only the bookmarks of 1.7.2 and later move; the table of
# 1.7.1 is kept for a downgrade and never touched (schema.sql, issue #64).
_REWIND_RECONCILE_SQL: Final = "UPDATE reconcile_mounts SET after_file_id = 0 WHERE after_file_id > 0"

_IS_UNCHANGED_SQL: Final = """
SELECT 1 FROM files
 WHERE file_id = ? AND content_hash = ? AND state = 'indexed'
   AND index_version = ? AND deleted_at IS NULL
"""

# The narrow write of the fast path. The poller acknowledges a file whose bytes
# did not change without running record(), and record() was the only writer of
# the etag: a touch, a client sync with identical bytes or any other etag move
# without a content change left the stored mark behind the live one, the nightly
# reconcile read that as stale, and the same file was downloaded in full every
# cycle, forever (review finding WR-02). This statement carries the crawl facts
# along and touches neither the verdict nor attempts, so the give-up rule keeps
# counting real attempts; deleted_at stays a condition because lifting a
# tombstone is the business of the upsert in record() alone.
_REFRESH_META_SQL: Final = """
UPDATE files SET path = ?, title = ?, mtime = ?, etag = ?, doc_key = COALESCE(?, doc_key)
 WHERE file_id = ? AND deleted_at IS NULL
"""

# The verdict the reconcile brings back from Nextcloud, written against the
# version of the file it belongs to (review finding IN-03 of phase 3).
#
# Three properties, and each one is a defect that was possible without it.
#
# The etag is the whole point. A give-up is bound to the bytes it was reached on
# and never to the file id for good: the Nextcloud row keeps saying
# repeatedly_stuck after the document was replaced, so a rule that read only that
# row would leave the new version out of the index forever. With the mark stored
# here the next page answers "unchanged" while the file stands still and "stale"
# the moment it moves, through the ordinary comparison and with no second rule.
#
# path stays empty and is never overwritten. The reconcile does not receive a
# path, by design and not by omission (T-03-1102): the whole route carries file
# ids, numbers and codes. An existing row keeps whatever the poller knew, and a
# row created here carries the empty string, which no reader of this table uses:
# the index gets its path from the queue entry and the diagnosis route hands out
# no path at all.
#
# attempts is left alone. It counts what this container tried, and this verdict
# was reached on the other side of the boundary; adding to it here would make the
# per file diagnosis claim work that never happened in this process.
#
# deleted_at is cleared for the same reason record() clears it: a file that turns
# up in a page again is present, and a tombstone left behind would keep the file
# out of known_etags, so every single cycle would write this row again.
_GIVE_UP_SQL: Final = """
INSERT INTO files (file_id, storage_id, root_id, path, title, mime, size, mtime,
                   etag, state, reason, attempts, index_version)
VALUES (?, ?, ?, '', NULL, ?, ?, ?, ?, ?, ?, 0, ?)
ON CONFLICT(file_id) DO UPDATE SET
    storage_id = excluded.storage_id,
    root_id    = excluded.root_id,
    mime       = excluded.mime,
    size       = excluded.size,
    mtime      = excluded.mtime,
    etag       = excluded.etag,
    state      = excluded.state,
    reason     = excluded.reason,
    deleted_at = NULL
"""

# The tombstone of D-10. It marks the row instead of removing it, for two
# reasons that pull in the same direction: phase 4 has to be able to report "it
# was there and it is gone", which a missing row cannot say, and a file id that
# Nextcloud hands out again must not meet the leftovers of its predecessor. The
# mark alone is enough to make the file work again, because deleted_at IS NULL
# already stands in _IS_UNCHANGED_SQL above; without that condition a deleted
# file would look unchanged and no requeue could ever touch it.
_TOMBSTONE_SQL: Final = """
UPDATE files SET deleted_at = ? WHERE file_id = ?
"""

# The error class next to a verdict (D-29-09). Written and cleared in the
# transaction of record(), so the two can never describe two different
# attempts; give_up() and reset_for_reindex() clear it for the same reason.
_RECORD_ERROR_SQL: Final = """
INSERT OR REPLACE INTO file_errors (file_id, error_class, recorded_at) VALUES (?, ?, ?)
"""
_FORGET_ERROR_SQL: Final = "DELETE FROM file_errors WHERE file_id = ?"
_FORGET_ORPHAN_ERRORS_SQL: Final = "DELETE FROM file_errors WHERE file_id NOT IN (SELECT file_id FROM files)"

# What an error class may look like before it is stored: module.qualname of a
# real class, so letters, digits, underscores and dots, and short. Anything else
# is dropped rather than cut, because a cut name is a name nobody raised, and
# the shape is what keeps a path, a message or markup out of a column an admin
# page shows (T-29-18, T-29-19).
_ERROR_CLASS_SHAPE: Final = re.compile(r"[A-Za-z0-9_.]{1,200}")

# The one shape a document key may have: sha256 in lower case hex, as the
# companion computes it over the internal path (plan 43-15). Anything else is
# dropped and never stored (T-43-49), because the column is counted and a free
# value there is a path that found its way into a place no path belongs.
_DOC_KEY_SHAPE: Final = re.compile(r"[0-9a-f]{64}")

# The sentinel of a row the companion knows no key for: no file cache row, a
# trash bin path, or an id that stayed unanswered after the bisection of the
# backfill (W12). Not NULL on purpose, because NULL is what the backfill asks
# for and what keeps the coverage counting; the verify pass asks '' rows again.
DOC_KEY_NONE: Final = ""


def valid_doc_key(value: object) -> str | None:
    """The value when it is a document key, None for everything else."""
    return value if isinstance(value, str) and _DOC_KEY_SHAPE.fullmatch(value) else None


# A key travels with a verdict and never erases one: a job of a companion that
# sends none, a give-up and a rename without a file cache row all write NULL,
# and COALESCE keeps what is there (R2). A job with a key overwrites, which is
# what carries a rename or a move to the new internal path (W4).
_SET_DOC_KEY_SQL: Final = "UPDATE files SET doc_key = ? WHERE file_id = ?"
_MISSING_DOC_KEYS_SQL: Final = (
    "SELECT file_id FROM files WHERE file_id > ? AND doc_key IS NULL AND deleted_at IS NULL ORDER BY file_id LIMIT ?"
)
_EXISTING_DOC_KEYS_SQL: Final = (
    "SELECT file_id, doc_key FROM files "
    "WHERE file_id > ? AND doc_key IS NOT NULL AND deleted_at IS NULL ORDER BY file_id LIMIT ?"
)
_DOC_KEYS_MISSING_SQL: Final = "SELECT COUNT(*) FROM files WHERE doc_key IS NULL AND deleted_at IS NULL"
_DOC_KEYS_UNRESOLVED_SQL: Final = "SELECT COUNT(*) FROM files WHERE doc_key = '' AND deleted_at IS NULL"
# The reset forgets the keys in bands of rows, each band in its own transaction,
# so that the time one writer holds the lock stops growing with the table.
# Measured on a store of 491,000 rows with random keys (real schema and
# pragmas, SSD, a second writer busy the whole time): one UPDATE over the whole
# table held the write lock for 7.7 to 9.1 s, and the second writer waited that
# long of its _BUSY_TIMEOUT_MS. In bands of 100,000 it waited 2.4 s at most and
# the reset took 9 to 10 s in all.
#
# The band is large on purpose. The keys are hashes, so a band of rows in file
# id order touches the index files_storage_doc_key all over, and every band
# writes those pages again: bands of 10,000 took 17 to 29 s and wrote 1.2 GB
# of WAL while another connection kept the checkpoint from finishing, against
# 0.3 GB for bands of 100,000 and 0.2 GB for the single UPDATE. Below 25,000
# the wait of the second writer did not get shorter either, a checkpoint
# inside a commit sets a floor of one to three seconds. A store under 100,000
# rows is one band and behaves as before. A band is a count of rows, found
# through the primary key, so gaps in the file ids cost nothing.
_RESET_DOC_KEYS_BAND: Final = 100_000
_BEFORE_ANY_FILE_ID: Final = -(2**63)
_RESET_DOC_KEYS_EDGE_SQL: Final = (
    "SELECT MAX(file_id) FROM (SELECT file_id FROM files WHERE file_id > ? ORDER BY file_id LIMIT ?)"
)
_RESET_DOC_KEYS_SQL: Final = (
    "UPDATE files SET doc_key = NULL WHERE doc_key IS NOT NULL AND file_id > ? AND file_id <= ?"
)

_RECORD_MOUNT_SQL: Final = """
INSERT INTO mounts (storage_id, root_id, cursor_file_id, files_seen, updated_at)
VALUES (?, ?, ?, ?, ?)
ON CONFLICT(storage_id) DO UPDATE SET
    root_id        = excluded.root_id,
    cursor_file_id = excluded.cursor_file_id,
    files_seen     = excluded.files_seen,
    updated_at     = excluded.updated_at
"""


# The deletion rule of the reconcile, and every line of it is a bound.
#
# The upper bound is the reason the page carries a final mark at all: without it
# every file behind the end of a page would read as deleted, and a page ends for
# reasons that have nothing to do with the instance. Only a page that says there
# is nothing behind it may drop the bound, which is what the third parameter
# switches off.
#
# The lower bound is the cursor. What lies before it was judged by an earlier
# page of the same walk, and looking at it again would turn one page into a
# verdict about a whole mount.
#
# deleted_at IS NULL is the third one. A tombstone is an answer, not a question;
# without this condition every cycle would rediscover the same deletion and
# produce a delete job for a document that left the index months ago.
_GONE_IN_RANGE_SQL: Final = """
SELECT file_id FROM files
 WHERE storage_id = ?
   AND file_id > ?
   AND (? = 1 OR file_id <= ?)
   AND deleted_at IS NULL
 ORDER BY file_id
"""

# The same rule for one mount of a storage that carries several (issue #64).
# Rows of the other listed mounts on the storage are not this mount's business:
# its page cannot carry them, so their absence says nothing. A row whose root no
# listed mount carries stays a candidate, because an event of a share writes the
# node id of the share as root_id, and a pure root filter would keep such a file
# in the index forever once it is deleted without an event. The listed roots
# arrive as one JSON array of whole numbers and are read with json_each, so the
# statement has a fixed number of placeholders and never carries a value.
_GONE_IN_RANGE_ROOTED_SQL: Final = """
SELECT file_id FROM files
 WHERE storage_id = ?
   AND (root_id = ? OR root_id NOT IN (SELECT value FROM json_each(?)))
   AND file_id > ?
   AND (? = 1 OR file_id <= ?)
   AND deleted_at IS NULL
 ORDER BY file_id
"""

# The bookmark lives per mount in reconcile_mounts since 1.7.2 (issue #64); the
# table reconcile of 1.7.1 is neither read nor written here, the reasons are in
# schema.sql.
_RECONCILE_CURSOR_SQL: Final = """
SELECT after_file_id, started_at, finished_at FROM reconcile_mounts WHERE storage_id = ? AND root_id = ?
"""

# Written once per page. The CASE is what keeps the start of a walk from being
# overwritten by every page of it: a cursor coming off zero is a new beginning, a
# cursor moving on is the same walk one page further.
_SET_RECONCILE_CURSOR_SQL: Final = """
INSERT INTO reconcile_mounts (storage_id, root_id, after_file_id, started_at, finished_at)
VALUES (?, ?, ?, ?, ?)
ON CONFLICT(storage_id, root_id) DO UPDATE SET
    after_file_id = excluded.after_file_id,
    started_at    = CASE WHEN reconcile_mounts.after_file_id = 0
                         THEN excluded.started_at ELSE reconcile_mounts.started_at END,
    finished_at   = excluded.finished_at
"""

# Two numbers that only mean something together: when the last mount finished,
# and how many mounts are standing in the middle of a walk. A walk in the middle
# outranks the interval, because an interrupted round has to be resumed rather
# than waited out for another day.
_RECONCILE_STATE_SQL: Final = """
SELECT MAX(finished_at), SUM(CASE WHEN after_file_id > 0 THEN 1 ELSE 0 END) FROM reconcile_mounts
"""

# The storage sweep of plan 36-04 (M-32-02, D-36-05, D-36-14). A living storage
# is one with at least one row that is not a tombstone; the index files_storage
# answers both questions without a scan of the table.
_LIVING_STORAGES_SQL: Final = "SELECT DISTINCT storage_id FROM files WHERE deleted_at IS NULL"
_LIVING_FILE_IDS_SQL: Final = "SELECT file_id FROM files WHERE storage_id = ? AND deleted_at IS NULL ORDER BY file_id"

# The first sighting wins and is never moved by a later round: the grace counts
# from the first round without the storage, not from the last.
_MARK_VANISHED_SQL: Final = """
INSERT INTO vanished_storages (storage_id, first_missing_at) VALUES (?, ?)
ON CONFLICT(storage_id) DO NOTHING
"""
_FIRST_MISSING_SQL: Final = "SELECT first_missing_at FROM vanished_storages WHERE storage_id = ?"

_FORGET_STORAGE_RECONCILE_SQL: Final = "DELETE FROM reconcile_mounts WHERE storage_id = ?"
_FORGET_MOUNT_RECONCILE_SQL: Final = "DELETE FROM reconcile_mounts WHERE storage_id = ? AND root_id = ?"
_FORGET_STORAGE_MOUNTS_SQL: Final = "DELETE FROM mounts WHERE storage_id = ?"
_FORGET_STORAGE_VANISHED_SQL: Final = "DELETE FROM vanished_storages WHERE storage_id = ?"

# Bookmarks and mirrors of storages that neither the list carries nor a living
# row keeps: what a storage leaves behind when it vanished in the middle of a
# walk (finding F4). Its reconcile row stood above zero for good, and _is_due
# read that as an interrupted walk in every tick.
# Per mount since 1.7.2 (issue #64): a team folder deleted in the middle of its
# walk leaves a pair behind on a storage the list still carries through the
# other team folders, and the storage rule alone would keep that pair forever.
_ORPHAN_RECONCILE_SQL: Final = "SELECT storage_id, root_id FROM reconcile_mounts"
_ORPHAN_MOUNTS_SQL: Final = "SELECT storage_id FROM mounts"
# A stamp outlives its storage the same way (IN-04 of the phase 36 review): a
# stamped storage that loses its last living row through the ordinary delete
# path and never returns to the list is cleared by neither clear_vanished nor
# forget_storage.
_ORPHAN_VANISHED_SQL: Final = "SELECT storage_id FROM vanished_storages"


def _root_list(root_id: int | None, listed_roots: Collection[int]) -> list[int]:
    """The listed roots of a storage as a sorted list of whole numbers, checked.

    A root filter without the roots of its storage, or roots without the one
    being walked, cannot say which rows belong to another mount, so either half
    alone is refused. ``type(...) is int`` and not isinstance on purpose: a bool
    is an int to Python and would reach the database as 0 or 1.
    """
    if root_id is None or not listed_roots:
        msg = "root_id and listed_roots come together: a root filter needs the roots listed on its storage"
        raise ValueError(msg)
    for value in (root_id, *listed_roots):
        if type(value) is not int:
            msg = f"root ids must be integers, got {type(value).__name__}"
            raise TypeError(msg)
    return sorted(set(listed_roots))


@dataclass(frozen=True, slots=True)
class ReconcileCursor:
    """Where the reconcile stopped on one mount, and when it last got through.

    ``after_file_id`` of zero together with a ``finished_at`` means the mount is
    done; zero without one means nobody has walked it yet. Both start the next
    walk at the front, which is exactly why losing this row costs a repetition
    and never a document.
    """

    storage_id: int
    root_id: int
    after_file_id: int = 0
    started_at: int | None = None
    finished_at: int | None = None


@dataclass(frozen=True, slots=True)
class ReconcileState:
    """The two facts the cadence is decided on, over all mounts at once."""

    last_finished_at: int | None = None
    unfinished: int = 0


@dataclass(frozen=True, slots=True)
class FileMeta:
    """What the crawl knows about a file before anybody looked inside it.

    Carried separately from the verdict because it comes from a different source:
    these values are what Nextcloud handed over with the queue entry, while state
    and reason are what this container concluded.

    ``etag`` belongs here for exactly that reason: it is Nextcloud's own version
    mark of the file, it arrives with the queue entry like the mimetype and the
    size, and the reconcile of plan 03-12 compares it to find out which files
    changed while the container was not listening. It defaults to absent because
    a caller that has no etag is honest, not broken; a delete job carries none.
    """

    storage_id: int
    root_id: int
    path: str
    title: str | None
    mime: str
    size: int
    mtime: int
    etag: str | None = None
    # The document key of the job (plan 43-16), or None when the job carried
    # none. A None never erases a stored key; see _RECORD_SQL.
    doc_key: str | None = None


def enable_wal(connection: sqlite3.Connection) -> str:
    """Ask for WAL, return the journal mode the database actually took.

    WAL is what lets the search path read while the poller writes. It needs
    shared memory, though, and on some network file systems the request falls
    back to DELETE without any error. The fallback costs concurrency and nothing
    else, so this warns and returns; a container that refused to start there
    would be the worse outcome by a wide margin.
    """
    row = connection.execute("PRAGMA journal_mode = WAL").fetchone()
    mode = str(row[0]).lower() if row else "unknown"
    if mode != "wal":
        _LOG.warning(
            "journal_mode is %r instead of wal; search and indexing will block each other. "
            "The usual cause is a file system without shared memory support.",
            mode,
        )
    return mode


def _connect(path: Path, *, read_only: bool) -> sqlite3.Connection:
    """Open one connection with the pragmas that belong to this database.

    ``autocommit=True`` means sqlite3 does not invent transactions around single
    statements; the two places that need one open it explicitly. Every pragma
    below is per connection and therefore set here rather than in schema.sql.

    ``check_same_thread=False`` is what lets the indexing worker do its writes in
    ``asyncio.to_thread`` instead of on the event loop. Blocking SQLite work in
    the loop is a ``/heartbeat`` that hangs while ``/enabled`` still answers, and
    the thread a coroutine is resumed on is not the thread it started on, so the
    default guard refuses the second call of a pass. The guard is a Python side
    assertion and not the actual safety property: CPython reports
    ``sqlite3.threadsafety == 3`` for this build, which means the underlying
    library serialises access itself. On top of that there is exactly one writer
    in the process (IDX-08), and its thread hops are awaited one after another, so
    two threads never hold this connection at the same moment. A guard test in
    ``tests/test_store_repo.py`` fails should a build ever report less than
    serialised mode.

    **What phase 6 deliberately did not add here: enable_load_extension.** The
    phase research expected this function to grow it for both connection kinds,
    because sqlite-vec is a loadable extension. It did not, and the reason is
    the shape the vector store took: the vectors live in a database of their
    own, ``vectors.db``, so this connection never has to load a shared object.
    Probe A13 established that the interpreter in the image is able to
    (``docs/measurements/2026-09-05-welle0-proben/``, section "A13: ladbare
    SQLite-Erweiterungen im Abbild"), which makes leaving it out a choice and
    not a limitation. It is the better answer for the same reason the read
    connection carries ``query_only``: the ability to load machine code into
    this process then exists in exactly one module,
    :mod:`findling.store.vectors`, where it is switched on for one known library
    and switched off again immediately afterwards (T-06-14).
    """
    connection = sqlite3.connect(path, autocommit=True, check_same_thread=False)
    connection.execute(f"PRAGMA busy_timeout = {_BUSY_TIMEOUT_MS}")
    connection.execute("PRAGMA foreign_keys = ON")
    if read_only:
        # The structural half of the read/write split. A bug in the search path
        # cannot change the operating state, whatever it tries.
        connection.execute("PRAGMA query_only = 1")
    else:
        connection.execute("PRAGMA synchronous = NORMAL")
    return connection


class Store:
    """The operating state of one Findling container.

    Instances come from :func:`open_store` or :func:`open_read_only`, never from
    this constructor directly: which connection a caller holds decides whether it
    can write, and that decision belongs at the call site that opens the file.
    """

    def __init__(self, connection: sqlite3.Connection, *, journal_mode: str) -> None:
        self._conn = connection
        self.journal_mode = journal_mode
        # The vector stock, when this container has one. None is the ordinary
        # state of an instance on which the embedding never ran, and of every
        # read only connection: see attach_vectors below.
        self._vectors: VectorSink | None = None

    def attach_vectors(self, vectors: VectorSink | None) -> None:
        """Tell this store which vector stock belongs to its documents.

        A setter and not a constructor argument, and the reason is the order in
        which the volume comes into being: :func:`open_store` is what creates
        the directory, and :func:`findling.store.vectors.open_vectors`
        deliberately refuses to create one (gate A). The vector database can
        therefore only be opened after this store exists, so handing it in at
        construction time would mean opening it before its directory is there.

        The handle is an argument in every case and is never resolved in here.
        This module imports no configuration and knows no paths; whoever wires
        the container decides whether there is a stock at all, which is what
        keeps a read only connection from ever carrying a writable one.
        """
        self._vectors = vectors

    def _forget_vectors_of(self, file_id: int) -> None:
        """Take one document out of the vector stock, if there is one at all.

        A failure is a warning and never an exception. This runs behind a write
        that already succeeded, so raising here would turn a deletion that did
        happen into a caller that believes it did not, and the redelivery would
        repeat a tombstone that is already set. What is lost instead is a stock
        of vectors nobody can reach, and the rebuild path empties it.

        The type name and never the message: a sqlite error carries the
        statement it failed on, and the statement carries a file id.
        """
        if self._vectors is None:
            return
        try:
            self._vectors.drop_vectors(file_id)
        except Exception as error:
            _LOG.warning("could not drop the vectors of a deleted document, %s", type(error).__name__)

    def _forget_all_vectors(self) -> None:
        """Empty the vector stock, if there is one. Same rule about failures."""
        if self._vectors is None:
            return
        try:
            self._vectors.forget_all()
        except Exception as error:
            _LOG.warning("could not empty the vector stock for the rebuild, %s", type(error).__name__)

    def close(self) -> None:
        """Release the connection. Idempotent, so a double close is harmless."""
        self._conn.close()

    def read_meta(self) -> dict[str, str]:
        """All version marks and provenance values as one mapping."""
        return {str(key): str(value) for key, value in self._conn.execute("SELECT key, value FROM meta")}

    def write_meta(self, key: str, value: str) -> None:
        """Set one meta value, overwriting an existing one."""
        self._conn.execute(
            "INSERT INTO meta (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )

    def version_mismatch(self, expected: Mapping[str, str]) -> list[str]:
        """Names of the marks whose stored value differs from the expected one.

        This is the counter-measure to the quietest failure mode of a search app:
        a container update brings a different word list or a different Tantivy
        release, queries are tokenised differently than the index was, and hits
        disappear with nothing anywhere saying why. A mark that was never written
        counts as diverging, because an index whose analyzer never identified
        itself cannot be shown to match the current one.

        It decides nothing. Whether the answer is a full reindex or resetting one
        storage is a policy question, and a storage layer is the wrong place for
        it.

        ``index_version`` is the one mark that is a floor rather than an equality:
        a lost index directory raises the local generation past the code's
        baseline to force a reindex, and that is a healthy state, not a drift.
        Only a stored generation BELOW the expected one means the index predates
        the current code.

        ``tantivy_version`` is the other mark that is not an equality. It stores
        the full banner, because that is what a diagnosis needs, and only the
        comparison is loosened; what decides is its ``index_format`` half alone,
        because that half says whether the files on disk can still be opened at
        all. Measured on 2026-09-23: tantivy 0.26.0 and 0.26.2 both report
        ``index_format v7``, an index written by one opens and answers under the
        other in both directions, and the tokenisation of seven chains over 224
        lines is identical between them. A patch release that keeps the format is
        therefore not a drift. The assurance this gives up, a changed
        tokenisation behind an unchanged format, is held by the chain tables and
        guard tests of phase 17 instead, in ``backend/tests/test_analyzer.py``
        and ``backend/tests/test_language_analyzers.py`` (owner decision E-17-7
        option a of 2026-09-23).

        ``schema_version``, ``languages`` and ``wordlist_hash_nl`` are the three
        remaining marks that are not equalities, and all of them are exceptions
        about the past rather than loosened comparisons. A stored schema
        generation this code can still query is no drift, neither is a language
        mark that was never written while the expectation stays inside what any
        release could have built, and neither is a Dutch list mark that was
        never written while the expectation is ``off``. The three rules and the
        reasons they are provable stand at :func:`_schema_is_legacy`,
        :func:`_languages_are_legacy` and :func:`_dutch_list_is_legacy`; all
        fall closed, and all stop applying the moment a real value is written.

        Since phase 6 the answer can also contain a mark that says nothing about
        the tantivy index at all. ``embedding_version`` diverging means the
        stored vectors were computed by another model, another quantisation or
        another chunk cap than this build uses, and the remedy for that is a
        rebuild of the vector stock and never one of the full text stock (D-21).
        This method still reports it, because it reports everything and decides
        nothing; the callers that decide separate the two sets through
        :data:`VECTOR_ONLY_MARKS`.
        """
        stored = self.read_meta()
        diverging = []
        for key, value in expected.items():
            current = stored.get(key)
            if current == value:
                continue
            if key == "index_version" and _generation_at_least(current, value):
                continue
            if key == "tantivy_version" and _index_format_matches(current, value):
                continue
            if key == _SCHEMA_MARK and _schema_is_legacy(current, value):
                continue
            if key == _LANGUAGES_MARK and _languages_are_legacy(current, value):
                continue
            if key == _DUTCH_MARK and _dutch_list_is_legacy(current, value):
                continue
            diverging.append(key)
        return diverging

    @property
    def index_version(self) -> int:
        """The index generation new verdicts are stamped with.

        Read through rather than cached, so a caller that raises the version at
        runtime does not have to reopen the store for the change to take effect.
        """
        row = self._conn.execute("SELECT value FROM meta WHERE key = 'index_version'").fetchone()
        return int(row[0]) if row else 0

    @contextmanager
    def _transaction(self) -> Iterator[None]:
        """One explicit transaction. Validation belongs before it, never inside."""
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self._conn.execute("ROLLBACK")
            raise
        self._conn.execute("COMMIT")

    def record(
        self,
        file_id: int,
        meta: FileMeta,
        state: str,
        reason: str | None = None,
        *,
        content_hash: str | None = None,
        text_chars: int = 0,
        ocr_used: bool = False,
        error_class: str | None = None,
    ) -> None:
        """Write the verdict for one file, rejecting anything outside the list.

        The pair of state and reason is checked against :data:`STATE_REASONS`
        before a transaction is opened, so a rejected write leaves no trace and no
        open transaction behind. A free text reason is refused on purpose: these
        strings reach an admin page, and the cheapest way for a file name to end
        up there is a caller that passes an exception message.

        ``attempts`` counts every write, which is the data the give-up rule after
        three tries runs on. There is no state transition to manage: a file is
        judged once per attempt, and a file that is still to be done has no row
        here at all.

        The one transition there is: failed(gateway_error) after anything other
        than failed(gateway_error) on the same etag starts ``attempts`` at 1
        (E-40-07-03, plan 41-01). From there it counts the streak of refusals
        of this version, which is what the reconcile caps its retry on
        (:meth:`gateway_retry_candidates`, GATEWAY_ERROR_RETRIES).

        ``ocr_used`` is set as soon as an OCR run happened, including the run that
        came back as skipped(empty_text). The flag says that the time was spent,
        not that it paid off, and that is the whole reason phase 4 can tell a
        document nobody looked at from one that went through the engine and
        produced nothing: without it, both are a row with no text and no
        explanation for the hour of CPU that went into the second one.

        ``error_class`` is the class of the exception behind a failure, as
        module.qualname (D-29-09), or a signature code (D-36-03) next to a
        skipped(blocked_malicious); any state may carry one. It lands in ``file_errors`` in the same
        transaction as the verdict, and a verdict without one removes the old
        row, so the class shown next to a verdict always belongs to it. A value
        outside the shape of a class name is stored as nothing rather than
        refused: the verdict is the part that must not get lost.
        """
        allowed = STATE_REASONS.get(state)
        if allowed is None:
            raise ValueError(f"unknown state {state!r}, expected one of {sorted(STATE_REASONS)}")
        if reason not in allowed:
            raise ValueError(f"reason {reason!r} does not belong to state {state!r}")
        detail = error_class if error_class is not None and _ERROR_CLASS_SHAPE.fullmatch(error_class) else None
        now = int(time.time())

        with self._transaction():
            if detail is None:
                self._conn.execute(_FORGET_ERROR_SQL, (file_id,))
            else:
                self._conn.execute(_RECORD_ERROR_SQL, (file_id, detail, now))
            self._conn.execute(
                _RECORD_SQL,
                (
                    file_id,
                    meta.storage_id,
                    meta.root_id,
                    meta.path,
                    meta.title,
                    meta.mime,
                    meta.size,
                    meta.mtime,
                    meta.etag,
                    content_hash,
                    text_chars,
                    state,
                    reason,
                    int(ocr_used),
                    now,
                    self.index_version,
                    valid_doc_key(meta.doc_key),
                ),
            )

    def error_class(self, file_id: int) -> str | None:
        """The class of the exception behind the last verdict of one file, or None.

        None as well on a database that has not been opened for writing since
        the table arrived: the read connection of the diagnosis cannot create
        it, and a missing table means nothing was recorded, not an error.
        """
        try:
            row = self._conn.execute("SELECT error_class FROM file_errors WHERE file_id = ?", (file_id,)).fetchone()
        except sqlite3.OperationalError:
            return None
        return str(row[0]) if row else None

    def file_row(self, file_id: int) -> dict[str, Any] | None:
        """The whole row for one file, or None when it has never been judged."""
        cursor = self._conn.execute("SELECT * FROM files WHERE file_id = ?", (file_id,))
        row = cursor.fetchone()
        if row is None:
            return None
        return {column[0]: value for column, value in zip(cursor.description, row, strict=True)}

    def counts(self) -> dict[str, int]:
        """Files per state, always all three keys, zeros included.

        The zeros are the point. A status output that omits an empty state makes
        "no failures" and "the counter is broken" look identical, and telling
        those two apart is the entire promise this app makes.

        Tombstones stay out (plan 43-03): a tombstone keeps its state and only
        sets deleted_at, and a deleted file that still counted as indexed kept
        the figure of /status up until its row was reused.
        """
        counters = dict.fromkeys(STATE_REASONS, 0)
        for state, total in self._conn.execute(_COUNTS_SQL):
            counters[str(state)] = int(total)
        return counters

    def reasons_by_state(self) -> dict[str, dict[str | None, int]]:
        """The breakdown phase 4 builds its error list from.

        Same rule as :meth:`counts`: every state appears, an empty one as an empty
        mapping.
        """
        breakdown: dict[str, dict[str | None, int]] = {state: {} for state in STATE_REASONS}
        for state, reason, total in self._conn.execute(
            "SELECT state, reason, COUNT(*) FROM files GROUP BY state, reason"
        ):
            breakdown.setdefault(str(state), {})[reason] = int(total)
        return breakdown

    def throughput(self, window_seconds: int, now: int) -> dict[str, int]:
        """How many documents were finished in the last window, text apart from OCR.

        The measurement the duration estimate of the admin page is built on. It
        groups and it computes nothing: every rate, every remainder and every
        fallback to a startup value is a decision of the caller, so there is no
        second arithmetic in here that could disagree with the page.

        Text and OCR are counted apart because they cost orders of magnitude
        apart. A page of OCR was measured at about two seconds on an amd64 core
        while a page of text costs nothing measurable, so one combined figure
        would be wrong for every instance whose mix of documents is not the mix
        it was measured on.

        Why the window has an index behind it. ``files_indexed_at`` exists for
        this query alone: an admin page polls every five seconds, and a bare
        ``WHERE indexed_at > ?`` over a hundred thousand rows is a full scan of
        the table each time (T-04-25). Rows without a timestamp are excluded
        rather than treated as old, because a judged file that never carried one
        is not a document this pass finished.
        """
        counted = {"text": 0, "ocr": 0}
        for used_ocr, total in self._conn.execute(
            "SELECT ocr_used, COUNT(*) FROM files "
            "WHERE state = 'indexed' AND indexed_at IS NOT NULL AND indexed_at > ? "
            "GROUP BY ocr_used",
            (now - window_seconds,),
        ):
            counted["ocr" if int(used_ocr) else "text"] += int(total)
        return {**counted, "windowSeconds": window_seconds}

    def is_unchanged(self, file_id: int, content_hash: str | None) -> bool:
        """True when this file is already indexed with this content and generation.

        The cheap exit of the indexing loop: same bytes, nothing to do, acknowledge
        the queue entry and move on. An unknown hash answers False, because "we
        cannot tell" has to cost work rather than silently skip a document.

        The generation is part of the question on purpose. Without it, raising
        ``index_version`` after an analyzer change would skip every single file
        the bump was made to rebuild.
        """
        if not content_hash:
            return False
        row = self._conn.execute(_IS_UNCHANGED_SQL, (file_id, content_hash, self.index_version)).fetchone()
        return row is not None

    def refresh_meta(self, file_id: int, meta: FileMeta) -> int:
        """Carry the crawl facts of an unchanged file along, verdict untouched.

        The fast path of the poller is the intended caller: same bytes, nothing
        to extract, and :meth:`record` would count an attempt for work that
        never happened. Without this write the stored etag stays behind the
        live one after a touch, and the reconcile re-queues and re-downloads
        the same file every cycle (the argument stands at
        :data:`_REFRESH_META_SQL`).

        Zero rows is an answer and not a failure: a tombstoned file is left
        alone, because lifting a tombstone belongs to the upsert of
        :meth:`record` alone, and a file that was never judged has nothing to
        refresh.
        """
        with self._transaction():
            cursor = self._conn.execute(
                _REFRESH_META_SQL,
                (meta.path, meta.title, meta.mtime, meta.etag, valid_doc_key(meta.doc_key), file_id),
            )
        return cursor.rowcount

    def tombstone(self, file_id: int, at: int | None = None) -> int:
        """Mark one file as deleted, return how many rows that was.

        Zero is an answer and not a failure: a file nobody ever judged has no row
        here, and a delete job carries no proof that it was ever indexed. Nothing
        else in the row is touched, so the verdict stays readable and ``attempts``
        keeps counting what it counted.

        This is deliberately not a DELETE. The reasoning sits at
        :data:`_TOMBSTONE_SQL`, together with the condition in
        :data:`_IS_UNCHANGED_SQL` that makes the mark take effect.

        **The vectors are not marked, they are removed** (D-21). The row here
        stays so that a later pass can tell "deleted" from "never seen", and
        that distinction has no counterpart in the stock: a vector says nothing
        but "this passage exists", so a tombstoned one would keep answering
        searches for a document that is gone. The general form of the rule
        stands at ``IndexBatchWriter.drop_document``, which is the same
        deletion seen from the index.

        Zero vectors is the ordinary case, not the exception. Most deleted
        documents never had one, and asking first would be a second query per
        deletion for an answer the deletion itself already gives.
        """
        with self._transaction():
            cursor = self._conn.execute(_TOMBSTONE_SQL, (int(time.time()) if at is None else at, file_id))
        self._forget_vectors_of(file_id)
        return cursor.rowcount

    def give_up(
        self,
        file_id: int,
        *,
        storage_id: int,
        root_id: int,
        mime: str,
        size: int,
        mtime: int,
        etag: str,
        state: str,
        reason: str,
    ) -> None:
        """Remember a verdict Nextcloud reached, against this version of the file.

        The second writer of the ``files`` table and the narrowest one. It exists
        because the give-up rule runs on the Nextcloud side while the comparison
        runs in here, and the two had no channel between them: a row that was
        handed out and never acknowledged ended over there as
        failed(repeatedly_stuck), the queue row was removed with it, and this
        container never heard of the file, so the nightly comparison requeued it
        and the whole cycle started again (review finding IN-03 of phase 3).

        The pair is validated exactly like :meth:`record` validates it. The values
        arrive over the wire from a trusted component, and a trusted component
        with a defect must not be able to write a free text into a column an
        admin page renders.

        Everything else this statement does and deliberately does not do is
        argued at :data:`_GIVE_UP_SQL`: the etag binds the verdict to a version,
        the path stays empty because this round never sees one, and the attempt
        counter of this container is left alone.
        """
        allowed = STATE_REASONS.get(state)
        if allowed is None:
            raise ValueError(f"unknown state {state!r}, expected one of {sorted(STATE_REASONS)}")
        if reason not in allowed:
            raise ValueError(f"reason {reason!r} does not belong to state {state!r}")

        with self._transaction():
            # The verdict of the other side carries no exception, so a class
            # left from an earlier attempt would describe a verdict that is gone.
            self._conn.execute(_FORGET_ERROR_SQL, (file_id,))
            self._conn.execute(
                _GIVE_UP_SQL,
                (file_id, storage_id, root_id, mime, size, mtime, etag, state, reason, self.index_version),
            )

    def verdicts_older_than(self, generation: int) -> int:
        """How many living files still carry a verdict of an earlier generation.

        The measure of an unfinished rebuild, and it is a count rather than a
        list because nobody acts on the identities: the crawl in Nextcloud owns
        the work, this number only answers whether the work is done. Zero means
        every file this container knows was judged by the code that is running.

        Tombstoned rows are left out, and that exclusion is what keeps the
        answer reachable. A file that was deleted while the rebuild ran will
        never be judged again, so counting it would mean the marks are never
        written on any instance where somebody deleted a document during an
        update. The reconcile turns an eventless deletion into a tombstone as
        well, so the count converges there too, one nightly run later.
        """
        row = self._conn.execute(_VERDICTS_OLDER_THAN_SQL, (generation,)).fetchone()
        return int(row[0]) if row else 0

    def indexed_alive(self) -> int:
        """How many documents this container has in the index and has not buried.

        The other half of the one condition that says the vector stock is
        complete: ``embedded == indexed`` at ``indexed > 0``, with
        :meth:`findling.store.vectors.VectorStore.document_count` counting the
        first number and this method the second. Both count documents, never
        chunks, which is the decision of plan 06-09 and stands in full at
        ``document_count``.

        Deliberately not :meth:`counts`, and the reasoning stands at
        :data:`_INDEXED_ALIVE_SQL`: that one keeps tombstoned rows, this one has
        to drop them, or the condition stops being reachable after the first
        deletion.
        """
        row = self._conn.execute(_INDEXED_ALIVE_SQL).fetchone()
        return int(row[0]) if row else 0

    def indexed_file_ids(self, *, after: int = 0, limit: int) -> list[int]:
        """One band of living indexed documents, ascending, ids above ``after``.

        The redelivery of the vector stock reads the instance through this, one
        band per idle pass, and never as one list: a model change on a box with
        fifty thousand documents would otherwise put fifty thousand ids into one
        request body, and the answer to that is a band and a cursor rather than a
        larger request.

        Ascending and above a cursor rather than an offset, because an offset
        over a table that is being written moves under the sweep and skips rows.
        The primary key is the cursor, so the sweep terminates: every band ends
        above the one before it.
        """
        rows = self._conn.execute(_INDEXED_FILE_IDS_SQL, (after, limit))
        return [int(row[0]) for row in rows]

    def recheck_scan(self, *, after: int, limit: int) -> tuple[list[tuple[int, str, str | None, str]], int | None]:
        """One block of living rows above ``after`` for the re-check, and its last id.

        Raw rows of file id, state, reason and path, ascending; the selection
        lives in worker/recheck.py (the reasoning stands at
        :data:`_RECHECK_SCAN_SQL`). The second value is the last file id read,
        or None when nothing is left above the cursor, which ends the sweep. It
        is returned separately from the rows because the caller keeps only a
        few of them and still has to move its cursor past the whole block.
        """
        rows = [
            (int(file_id), str(state), None if reason is None else str(reason), str(path))
            for file_id, state, reason, path in self._conn.execute(_RECHECK_SCAN_SQL, (after, limit))
        ]
        return rows, (rows[-1][0] if rows else None)

    def catchup_scan(self, *, after: int, limit: int) -> tuple[list[tuple[int, str, str | None, str, str]], int | None]:
        """One block of living rows above ``after`` for the catch-up of 1.5, and its last id.

        Like :meth:`recheck_scan`, with the mimetype as a fifth value (the
        reasoning stands at :data:`_CATCHUP_SCAN_SQL`); the selection lives in
        worker/catchup.py.
        """
        rows = [
            (int(file_id), str(state), None if reason is None else str(reason), str(path), str(mime))
            for file_id, state, reason, path, mime in self._conn.execute(_CATCHUP_SCAN_SQL, (after, limit))
        ]
        return rows, (rows[-1][0] if rows else None)

    def reset_for_reindex(self, index_version: int) -> int:
        """Forget every verdict older than this generation, return how many.

        Forgetting is the reset: absence means "not judged yet", and the queue
        that hands the file back lives in Nextcloud, so the next crawl picks it up
        without a state in this database standing in for it.

        Rows of a newer generation are left alone. A downgrade is not a stale
        index but an incompatible one, and that decision belongs to the caller
        holding the answer of :meth:`version_mismatch`, not here.

        **The vector stock is emptied whole, and not by generation.** It carries
        no generation of its own, so there is no half of it that could be kept,
        and there is nothing to be gained by keeping one: every verdict this
        call forgets is re-judged by the crawl that follows, and the second
        track writes the vectors again behind it. Leaving them in place would
        mean answering semantically out of a stock that may belong to another
        model, and those answers look entirely ordinary while being wrong.
        """
        with self._transaction():
            cursor = self._conn.execute("DELETE FROM files WHERE index_version < ?", (index_version,))
            self._conn.execute(_FORGET_ORPHAN_ERRORS_SQL)
        self._forget_all_vectors()
        return cursor.rowcount

    def record_mount(self, storage_id: int, root_id: int, cursor: int, files_seen: int) -> None:
        """Mirror the crawl progress of one mount for the status display.

        A mirror and nothing more. The original of the cursor is the last file id
        in the argument of the next crawl job in Nextcloud, so losing this table
        loses a number on a page and not a single document.
        """
        with self._transaction():
            self._conn.execute(_RECORD_MOUNT_SQL, (storage_id, root_id, cursor, files_seen, int(time.time())))

    # -- the reconcile ----------------------------------------------------

    def gone_in_range(
        self,
        storage_id: int,
        after: int,
        upto: int,
        *,
        final: bool,
        present: Collection[int],
        root_id: int | None = None,
        listed_roots: Collection[int] = (),
    ) -> list[int]:
        """Files this container knows in the range that the page does not carry.

        The answer is a proposal for delete jobs, never a deletion: the reconcile
        owns no index writer, so it turns these ids into queue rows and the
        delete branch of the poller does the work. The reasoning behind that sits
        in the module docstring of :mod:`findling.worker.reconcile`.

        ``upto`` is the last file id the page carried and ``final`` says whether
        anything can lie behind it. The bounds and the tombstone condition are
        argued at :data:`_GONE_IN_RANGE_SQL`; the caller adds a fourth condition
        that this layer cannot see, namely that a page which had to refuse a row
        may not be used here at all (``SliceResult.complete``).

        ``present`` is compared in Python and never reaches the database. The
        range query already returns exactly the rows in question, at most one
        page worth plus whatever went missing, so a second pass over the same ids
        in SQL would buy nothing and would need a parameter band on top.

        ``root_id`` and ``listed_roots`` come together or not at all. Without
        them the statement of 1.7.1 runs unchanged, which is right for a storage
        with exactly one listed mount. With them the answer is limited to rows
        of this root and rows whose root no listed mount carries
        (:data:`_GONE_IN_RANGE_ROOTED_SQL`, issue #64). Both are checked to be
        whole numbers before anything reaches the database: the list travels as
        one JSON parameter, and a value of another type there is a programming
        error, never something to coerce.
        """
        bound = 1 if final else 0
        if root_id is None and not listed_roots:
            rows = self._conn.execute(_GONE_IN_RANGE_SQL, (storage_id, after, bound, upto))
        else:
            roots = _root_list(root_id, listed_roots)
            rows = self._conn.execute(
                _GONE_IN_RANGE_ROOTED_SQL, (storage_id, root_id, json.dumps(roots), after, bound, upto)
            )
        return [int(row[0]) for row in rows if int(row[0]) not in present]

    def known_etags(self, file_ids: Sequence[int]) -> dict[int, str | None]:
        """The version marks this container holds for these files, tombstones aside.

        A file that is missing from the answer is one the reconcile has to hand
        to the queue: either it was never judged, or it carries a tombstone and
        turning up in a page again makes it a restore. A restore has the bytes it
        always had, so comparing its stored etag would say "unchanged" and the
        document would stay gone for good.

        Banded like :meth:`prefilter_visible`, and for the same reason: the
        parameter limit of a SQLite build is a compile time option while a page
        of the file list is not.
        """
        if not file_ids:
            # No question, no round trip. The walk hits this on the last page of
            # every mount that ends exactly on a page boundary.
            return {}

        known: dict[int, str | None] = {}
        for start in range(0, len(file_ids), _ACL_BAND):
            band = file_ids[start : start + _ACL_BAND]
            placeholders = ",".join("?" * len(band))
            rows = self._conn.execute(
                # The parameters are placeholders, all of them. Only their number
                # is interpolated, and it is a count this function computed.
                f"SELECT file_id, etag FROM files WHERE deleted_at IS NULL AND file_id IN ({placeholders})",  # noqa: S608
                tuple(band),
            )
            known.update({int(file_id): etag for file_id, etag in rows})
        return known

    def known_skip_reasons(self, file_ids: Sequence[int]) -> dict[int, str]:
        """The reason of every living skipped row among these files, tombstones aside.

        The question of the catch-up cycle of 1.5 (worker/reconcile.py,
        ``_compare``): a file this container judged skipped(system_file) may
        stand in Nextcloud under the 1.3 substitute a 1.4.2 container wrote
        towards a 1.5 companion. Asked once per page, banded like
        :meth:`known_etags` and for the same reason.
        """
        if not file_ids:
            return {}

        reasons: dict[int, str] = {}
        for start in range(0, len(file_ids), _ACL_BAND):
            band = file_ids[start : start + _ACL_BAND]
            placeholders = ",".join("?" * len(band))
            rows = self._conn.execute(
                # Placeholders only, as in known_etags above.
                "SELECT file_id, reason FROM files WHERE deleted_at IS NULL AND state = 'skipped' "  # noqa: S608
                f"AND reason IS NOT NULL AND file_id IN ({placeholders})",
                tuple(band),
            )
            reasons.update({int(file_id): str(reason) for file_id, reason in rows})
        return reasons

    def stuck_rows(self, file_ids: Sequence[int]) -> set[int]:
        """The living rows among these files that carry failed(repeatedly_stuck).

        The question of the one second offer after the update to 1.7.2 (issue
        #64, E-47-03, worker/reconcile.py ``REOFFER_STUCK_MARK``). Asked once
        per page and only for rows whose etag the page confirmed and whose
        Nextcloud side is written off as well; banded like
        :meth:`known_skip_reasons` and for the same reason.
        """
        if not file_ids:
            return set()

        stuck: set[int] = set()
        for start in range(0, len(file_ids), _ACL_BAND):
            band = file_ids[start : start + _ACL_BAND]
            placeholders = ",".join("?" * len(band))
            rows = self._conn.execute(
                # Placeholders only, as in known_etags above.
                "SELECT file_id FROM files WHERE deleted_at IS NULL "  # noqa: S608
                f"AND state = 'failed' AND reason = 'repeatedly_stuck' AND file_id IN ({placeholders})",
                tuple(band),
            )
            stuck.update(int(file_id) for (file_id,) in rows)
        return stuck

    def gateway_retry_candidates(self, file_ids: Sequence[int], limit: int) -> set[int]:
        """The living rows among these files that carry a short streak of refusals.

        The question of the capped retry of plan 41-01 (E-40-07-03, post audit
        F-40N-02, worker/reconcile.py ``_compare``): a file the gateway refused
        on a version that did not move is work again while its streak, counted
        in ``attempts`` (see :meth:`record`), is at most ``limit``. Asked once
        per page for the rows with an unmoved etag, banded like
        :meth:`known_skip_reasons` and for the same reason.

        A refusal is failed(gateway_error), skipped(unreadable), the
        container verdict of a gateway 422 (D-43-16, plan 43-18), or
        failed(policy_blocked), the verdict of a refusal by a rule (issue #59,
        plan 45-18): one streak, one cap, no other reason.
        """
        if not file_ids:
            return set()

        candidates: set[int] = set()
        # One placeholder less per band, because the limit takes one: the
        # statement never binds more than _ACL_BAND values.
        step = _ACL_BAND - 1
        for start in range(0, len(file_ids), step):
            band = file_ids[start : start + step]
            placeholders = ",".join("?" * len(band))
            rows = self._conn.execute(
                # Placeholders only, as in known_etags above.
                "SELECT file_id FROM files WHERE deleted_at IS NULL "  # noqa: S608
                "AND ((state = 'failed' AND reason IN ('gateway_error', 'policy_blocked')) "
                "OR (state = 'skipped' AND reason = 'unreadable')) "
                f"AND attempts <= ? AND file_id IN ({placeholders})",
                (limit, *band),
            )
            candidates.update(int(file_id) for (file_id,) in rows)
        return candidates

    def renew_refusal_streaks(self, *, companion_generation: int | None = None) -> int | None:
        """Give every spent refusal one new streak, once per mark (plans 43-20, 45-18).

        See :data:`REFUSAL_RENEW_MARK` (1.6.2 to 1.6.3) and
        :data:`REFUSAL_RENEW_MARK_1_7_0` (1.6.x to 1.7.0, issue #59), in that
        order. Each mark in a transaction of its own: it reads the mark, resets
        the rows and writes the mark, so the poller and the reconcile opening
        the same database at the same moment renew once and not twice, and a
        later start never touches a streak that ran up under this code. The
        number of rows that moved under the marks that ran, or None when no
        mark ran.

        The mark of 1.7.0 runs only once the companion announces generation 4
        or later (``companion_generation``, read by the poller on the profile
        answer of a pass; plan 45-20, checkpoint MEDIUM, owner f1). A 1.6.x
        companion announces 3 and still refuses a file under the watermark with
        500; renewing in front of it handed the files to that companion again,
        and three charges of one escalation spent the streak before the
        companion was updated. Waiting for 4 makes the order of the two updates
        irrelevant: whatever ran up in front of the old companion is reset by
        the renewal that follows.
        """
        renewed: int | None = None
        marks = [REFUSAL_RENEW_MARK]
        if companion_generation is not None and companion_generation >= RENEW_1_7_0_MIN_GENERATION:
            marks.append(REFUSAL_RENEW_MARK_1_7_0)
        for mark in marks:
            rows = self._renew_refusal_streaks_once(mark)
            if rows is not None:
                renewed = rows if renewed is None else renewed + rows
        return renewed

    def _renew_refusal_streaks_once(self, mark: str) -> int | None:
        """One renewal under one mark; the rows that moved, or None when the mark was there."""
        with self._transaction():
            if self._conn.execute("SELECT 1 FROM meta WHERE key = ?", (mark,)).fetchone() is not None:
                return None
            renewed = self._conn.execute(_RENEW_REFUSALS_SQL).rowcount
            self.write_meta(mark, RENEW_DONE)
        # The count and the mark and nothing else: no id, no path. The count
        # first, so the diagnosis of scripts/ci/coverage_e2e.sh, which greps
        # "after the update, rows=", keeps matching.
        _LOG.info("refusal streaks renewed once after the update, rows=%d mark=%s", renewed, mark)
        return renewed

    def rewind_reconcile_walk(self) -> None:
        """Put every reconcile bookmark back at the front (:data:`_REWIND_RECONCILE_SQL`)."""
        with self._transaction():
            self._conn.execute(_REWIND_RECONCILE_SQL)

    def reconcile_cursor(self, storage_id: int, root_id: int) -> ReconcileCursor:
        """Where the walk over this mount stopped, at the front when nobody walked it."""
        row = self._conn.execute(_RECONCILE_CURSOR_SQL, (storage_id, root_id)).fetchone()
        if row is None:
            return ReconcileCursor(storage_id=storage_id, root_id=root_id)
        return ReconcileCursor(
            storage_id=storage_id,
            root_id=root_id,
            after_file_id=int(row[0]),
            started_at=None if row[1] is None else int(row[1]),
            finished_at=None if row[2] is None else int(row[2]),
        )

    def set_reconcile_cursor(
        self,
        storage_id: int,
        root_id: int,
        after: int,
        *,
        finished: bool = False,
        at: int | None = None,
    ) -> None:
        """Write the bookmark after a page, or close the walk over this mount.

        ``finished`` is passed with ``after`` back at zero: the mount is through,
        and the next cycle starts at the front again. Nothing here is a promise
        that work happened; the queue rows this page produced were written before
        this call, so an abort in between costs one repeated page.
        """
        stamp = int(time.time()) if at is None else at
        with self._transaction():
            self._conn.execute(
                _SET_RECONCILE_CURSOR_SQL, (storage_id, root_id, after, stamp, stamp if finished else None)
            )

    def reconcile_state(self) -> ReconcileState:
        """When the last mount finished, and how many stand mid-walk."""
        row = self._conn.execute(_RECONCILE_STATE_SQL).fetchone()
        if row is None:
            return ReconcileState()
        return ReconcileState(
            last_finished_at=None if row[0] is None else int(row[0]),
            unfinished=0 if row[1] is None else int(row[1]),
        )

    # -- the storage sweep (plan 36-04, M-32-02) ----------------------------

    def living_storages(self) -> frozenset[int]:
        """Every storage id with at least one row that is not a tombstone."""
        return frozenset(int(row[0]) for row in self._conn.execute(_LIVING_STORAGES_SQL))

    def living_file_ids(self, storage_id: int) -> list[int]:
        """The living file ids of one storage, ordered, tombstones aside."""
        return [int(row[0]) for row in self._conn.execute(_LIVING_FILE_IDS_SQL, (storage_id,))]

    # -- the document key (plan 43-16, D-43-14) ------------------------------

    def set_doc_keys(self, keys: Mapping[int, str], absent: Iterable[int] = ()) -> int:
        """Write the keys the companion named and the sentinel for the ids it called absent.

        Only ids the companion named in ``absent`` (or ids the backfill set
        aside after a bisection) reach the second argument; an answer that
        left an id out never gets here (W8). A key outside the shape is
        dropped. Returns how many rows were written.
        """
        rows = [(key, file_id) for file_id, value in keys.items() if (key := valid_doc_key(value)) is not None]
        rows += [(DOC_KEY_NONE, file_id) for file_id in absent]
        if not rows:
            return 0
        with self._transaction():
            self._conn.executemany(_SET_DOC_KEY_SQL, rows)
        return len(rows)

    def missing_doc_keys(self, *, after: int, limit: int) -> list[int]:
        """Living file ids above ``after`` that carry no key yet (NULL only), ascending."""
        return [int(row[0]) for row in self._conn.execute(_MISSING_DOC_KEYS_SQL, (after, limit))]

    def existing_doc_keys(self, *, after: int, limit: int) -> list[tuple[int, str]]:
        """Living rows above ``after`` with a key or the sentinel, for the verify pass."""
        return [(int(row[0]), str(row[1])) for row in self._conn.execute(_EXISTING_DOC_KEYS_SQL, (after, limit))]

    def doc_keys_missing(self) -> int:
        """Living rows without a key (NULL); the sentinel does not count (R2)."""
        row = self._conn.execute(_DOC_KEYS_MISSING_SQL).fetchone()
        return int(row[0]) if row else 0

    def doc_keys_unresolved(self) -> int:
        """Living rows with the sentinel: the companion knew no key for them."""
        row = self._conn.execute(_DOC_KEYS_UNRESOLVED_SQL).fetchone()
        return int(row[0]) if row else 0

    def reset_doc_keys(self) -> int:
        """Forget every key, for a deliberate change of the key format only.

        In bands, each its own transaction, so that no other writer waits for
        the whole table. Stopping in the middle is harmless: the caller writes
        the generation only after this returned, and a second run forgets the
        rest.
        """
        changed = 0
        last = _BEFORE_ANY_FILE_ID
        while True:
            row = self._conn.execute(_RESET_DOC_KEYS_EDGE_SQL, (last, _RESET_DOC_KEYS_BAND)).fetchone()
            edge = None if row is None else row[0]
            if edge is None:
                return changed
            with self._transaction():
                changed += self._conn.execute(_RESET_DOC_KEYS_SQL, (last, edge)).rowcount
            last = int(edge)

    def mark_vanished(self, storage_id: int, now: int) -> int:
        """Stamp the first round without this storage and return that stamp.

        A second call leaves the stamp alone and answers with the first one,
        which is what lets the grace of D-36-05 count from the first absence.
        """
        with self._transaction():
            self._conn.execute(_MARK_VANISHED_SQL, (storage_id, now))
            row = self._conn.execute(_FIRST_MISSING_SQL, (storage_id,)).fetchone()
        return now if row is None else int(row[0])

    def clear_vanished(self, listed: Iterable[int]) -> None:
        """Drop the stamp of every listed storage: it came back, the grace restarts.

        Banded like :meth:`known_etags`, for the same parameter limit.
        """
        ids = sorted(listed)
        if not ids:
            return
        with self._transaction():
            for start in range(0, len(ids), _ACL_BAND):
                band = ids[start : start + _ACL_BAND]
                placeholders = ",".join("?" * len(band))
                self._conn.execute(
                    # Placeholders only, as in known_etags.
                    f"DELETE FROM vanished_storages WHERE storage_id IN ({placeholders})",  # noqa: S608
                    tuple(band),
                )

    def forget_storage(self, storage_id: int) -> None:
        """Drop the bookmark, the mirror and the stamp of a storage that was swept.

        Called only after its delete orders reached the queue. The file rows
        themselves stay: the delete branch of the poller turns them into
        tombstones, which is the one deletion path this project has.
        """
        with self._transaction():
            self._conn.execute(_FORGET_STORAGE_RECONCILE_SQL, (storage_id,))
            self._conn.execute(_FORGET_STORAGE_MOUNTS_SQL, (storage_id,))
            self._conn.execute(_FORGET_STORAGE_VANISHED_SQL, (storage_id,))

    def drop_orphan_bookmarks(self, listed: Iterable[tuple[int, int]]) -> None:
        """Drop reconcile, mounts and vanished_storages rows nobody carries any more.

        ``listed`` are the (storage_id, root_id) pairs of a complete mount list.
        F4 for the bookmark and the mirror, IN-04 of the phase 36 review for the
        stamp: a storage neither listed nor living loses all three. A storage
        with living rows is left alone here: whether its documents go is the
        sweep's decision, and its bookmarks and its stamp go with them. A listed
        storage keeps its stamp until clear_vanished drops it.

        On a listed storage a bookmark whose pair is not listed goes as well
        (issue #64): a team folder deleted in the middle of its walk would
        otherwise stand above zero for good and keep the walk due every tick,
        while the storage itself stays listed through the other team folders.
        """
        pairs = frozenset((int(storage_id), int(root_id)) for storage_id, root_id in listed)
        listed_storages = frozenset(storage_id for storage_id, _ in pairs)
        keep = listed_storages | self.living_storages()
        bookmarks = {(int(row[0]), int(row[1])) for row in self._conn.execute(_ORPHAN_RECONCILE_SQL)}
        mounts = {int(row[0]) for row in self._conn.execute(_ORPHAN_MOUNTS_SQL)}
        vanished = {int(row[0]) for row in self._conn.execute(_ORPHAN_VANISHED_SQL)}
        orphans_reconcile = sorted(
            pair for pair in bookmarks if pair[0] not in keep or (pair[0] in listed_storages and pair not in pairs)
        )
        orphans_mounts = sorted(mounts - keep)
        orphans_vanished = sorted(vanished - keep)
        if not orphans_reconcile and not orphans_mounts and not orphans_vanished:
            return
        with self._transaction():
            for storage_id, root_id in orphans_reconcile:
                self._conn.execute(_FORGET_MOUNT_RECONCILE_SQL, (storage_id, root_id))
            for storage_id in orphans_mounts:
                self._conn.execute(_FORGET_STORAGE_MOUNTS_SQL, (storage_id,))
            for storage_id in orphans_vanished:
                self._conn.execute(_FORGET_STORAGE_VANISHED_SQL, (storage_id,))

    def replace_acl(self, file_id: int, uids: Iterable[str]) -> None:
        """Write the permissions of one file as a whole, never as a change.

        DELETE followed by INSERT in one transaction. The crawl and the events
        both transport the target state, so a delivery that gets lost costs one
        round of staleness and repairs itself with the next one. An incremental
        variant would be wrong forever after the first lost message, and nothing
        in the system would ever notice.
        """
        rows = [(uid, file_id) for uid in dict.fromkeys(uids)]
        with self._transaction():
            self._conn.execute("DELETE FROM acl WHERE file_id = ?", (file_id,))
            self._conn.executemany("INSERT INTO acl (uid, file_id) VALUES (?, ?)", rows)

    def prefilter_visible(self, uid: str, file_ids: Sequence[int]) -> set[int]:
        """Drop candidates the user almost certainly cannot see.

        This is a speed-up, never a security boundary. It over-approximates on
        team folders with advanced permissions, because IUserMountCache resolves
        mounts and not per folder rules. The only authority is the PHP recheck
        through getUserFolder()->getFirstNodeById(), and it runs before any
        snippet exists.

        The direction is fixed: given candidates, which of them are permitted.
        Materialising every file a user may see is the inverse, and it is the
        documented anti-pattern of the app this one replaces, because its cost
        grows with the instance rather than with the query.

        The result is a set. Ordering is the caller's business and comes from the
        Tantivy score, which is why there is no ORDER BY and no join against
        ``files`` on this path.

        Two uids are asked for, not one. The second is :data:`ACL_ANY_USER`, the
        reserved row of a file whose user list was capped on the Nextcloud side;
        the reasoning sits at that constant. It widens the answer for those files
        and for no others, and the index of the table still carries the query,
        because the primary key leads with the uid and ``IN`` over two values is
        two lookups rather than a scan.
        """
        if not file_ids:
            # No candidates, no question. Worth its own branch: an empty IN list
            # is a syntax error in SQL, and the search path hits this case on
            # every query that Tantivy answers with nothing.
            return set()

        visible: set[int] = set()
        for start in range(0, len(file_ids), _ACL_BAND):
            band = file_ids[start : start + _ACL_BAND]
            placeholders = ",".join("?" * len(band))
            rows = self._conn.execute(
                # The parameters are placeholders, all of them. Only their number
                # is interpolated, and it is a count this function computed.
                f"SELECT file_id FROM acl WHERE uid IN (?, ?) AND file_id IN ({placeholders})",  # noqa: S608
                (uid, ACL_ANY_USER, *band),
            )
            visible.update(int(row[0]) for row in rows)
        return visible

    def forget_acl(self, file_id: int) -> int:
        """Drop every permission row of one file, return how many there were.

        Goes through the acl_file index. The composite primary key leads with the
        uid and cannot answer this question, so without that index a single
        deleted file would scan the whole table.
        """
        with self._transaction():
            cursor = self._conn.execute("DELETE FROM acl WHERE file_id = ?", (file_id,))
        return cursor.rowcount

    def acl_totals(self) -> tuple[int, int]:
        """Permission rows, and how many documents they belong to.

        Two numbers that only mean something together. The row count alone says
        nothing about whether this table is the size it should be, and the count
        of documents alone says nothing about the cost of the prefilter; the
        status page shows both so that the ratio is visible without anybody
        computing it.

        Two statements rather than one, and that is the point of
        :data:`_ACL_DOCUMENTS_SQL` above: the single query this replaced asked
        for COUNT(DISTINCT file_id), and SQLite answers that by materialising an
        ephemeral index with one entry per document. On the 50k file box this
        project targets, an admin page polling every few seconds paid for a
        temporary structure the size of the corpus every time.
        """
        rows = self._conn.execute(_ACL_ROWS_SQL).fetchone()
        documents = self._conn.execute(_ACL_DOCUMENTS_SQL).fetchone()
        return int(rows[0]), int(documents[0])

    def living_rows_in_storages(self, storage_ids: Sequence[int]) -> int:
        """How many living rows, whatever their verdict, the named storages hold.

        The threshold of the coverage route (plan 43-04): up to a ceiling the
        per document count runs in the request, above it in the background. One
        statement for any number of storages, the list bound as one JSON value,
        and ids below 1 never count.
        """
        ids = sorted({int(storage_id) for storage_id in storage_ids if int(storage_id) > 0})
        if not ids:
            return 0
        row = self._conn.execute(_LIVING_IN_STORAGES_SQL, (json.dumps(ids),)).fetchone()
        return int(row[0]) if row else 0

    def indexed_in_storages(self, storage_ids: Sequence[int]) -> int:
        """How many living indexed documents the named storages hold.

        The first of the two counters of plan 39-01: the admin page subtracts it
        from ``indexed`` for the storages its deduplication leaves out. Numbers
        in, one number out, nothing of a row leaves this method (T-04-06).
        """
        ids = sorted({int(storage_id) for storage_id in storage_ids})
        total = 0
        for start in range(0, len(ids), _LEFT_OUT_BAND):
            band = ids[start : start + _LEFT_OUT_BAND]
            placeholders = ",".join("?" * len(band))
            # The parameters are placeholders, all of them. Only their number
            # is formatted into the statement.
            row = self._conn.execute(_INDEXED_IN_STORAGES_SQL.format(placeholders=placeholders), band).fetchone()
            total += int(row[0]) if row else 0
        return total

    def acl_rows(self) -> int:
        """Total number of permission rows, zero while the table is empty.

        The absolute figure next to the average below, and the one an operating
        report needs: a run that indexed documents and wrote no permission row at
        all is invisible in an average, because an average over nothing is zero
        as well. Read by :mod:`findling.tools.index_status`, which reports the
        state of a volume without an authenticated header.
        """
        row = self._conn.execute("SELECT COUNT(*) FROM acl").fetchone()
        return int(row[0]) if row else 0

    def acl_rows_per_document(self) -> float:
        """Average permission rows per document, 0.0 while the table is empty.

        The figure that makes the size of this table understandable: measured at
        3.36 on a hundred thousand files and fifty users, which is where the
        12 MB estimate comes from. A value that grows far beyond it means the
        crawl is writing deltas instead of target states.
        """
        total, documents = self.acl_totals()
        return total / documents if documents else 0.0

    def trace(self, callback: Callable[[str], object] | None) -> None:
        """Report every statement this connection runs, or stop reporting.

        The prefilter has two properties that cannot be seen in its result: an
        empty candidate list never reaches the database, and a long one is split
        into bands instead of relying on the parameter limit of this SQLite
        build. Both are properties of the call pattern, so the tests observe the
        calls.
        """
        self._conn.set_trace_callback(callback)

    def mount_rows(self) -> list[dict[str, Any]]:
        """The mirrored crawl progress of every known mount."""
        rows = self._conn.execute(
            "SELECT storage_id, root_id, cursor_file_id, files_seen FROM mounts ORDER BY storage_id"
        )
        return [
            {"storage_id": storage_id, "root_id": root_id, "cursor_file_id": cursor_file_id, "files_seen": files_seen}
            for storage_id, root_id, cursor_file_id, files_seen in rows
        ]


def index_bytes(directory: Path) -> int:
    """The size of the index on disk, and 0 when it cannot be measured.

    It sits in this module because it answers the same question the counters
    above answer, namely how big the state of this container is, and because it
    obeys the same rule as everything else here: the path arrives as an
    argument, so nothing in this file has to know where a volume is mounted.

    The sum walks subdirectories. Tantivy keeps its segments below the index
    directory, so a sum over the top level alone would report a fraction of the
    real size, and the space estimate the admin page builds on it would be wrong
    in the direction that fills a volume.

    A missing directory is the ordinary state of a container that has not
    indexed anything yet, and it answers zero in silence. It used to warn, and
    that was the whole problem: this function is called on every status poll and
    on every rates poll, so a fresh container wrote the same warning into the log
    several times a minute and made every other warning of this module worth
    nothing (finding IN-01). A warning has to mean that something is wrong.

    What is really unexpected is a path that exists and is not a directory: the
    volume is then laid out in a way this container cannot use, and no amount of
    waiting will produce an index there. That case warns, and the warning names
    the type of the failure and never the path (T-04-07).
    """
    if not directory.is_dir():
        if directory.exists():
            _LOG.warning("the index path exists but is not a directory, its size is reported as zero")
        else:
            # The first minutes of every installation. Debug, because an
            # operator reading the log wants to know it and an operator watching
            # for warnings does not.
            _LOG.debug("there is no index directory yet, its size is reported as zero")
        return 0

    total = 0
    try:
        for entry in directory.rglob("*"):
            if entry.is_file():
                total += entry.stat().st_size
    except OSError as error:
        _LOG.warning("the size of the index could not be summed, an %s", type(error).__name__)
        return 0
    return total


def _generation_at_least(stored: str | None, expected: str) -> bool:
    """True when both marks are numbers and the stored generation is not behind.

    Anything that does not parse is a divergence, never a pass: an index whose
    generation cannot be read cannot be shown to match the current code.
    """
    try:
        return stored is not None and int(stored) >= int(expected)
    except ValueError:
        return False


def _index_format_matches(stored: str | None, expected: str) -> bool:
    """True when both banners name the same index format.

    The banner reads "tantivy v0.26.0, index_format v7", and only its second half
    decides whether the files on disk can still be opened. A banner without that
    half is a divergence, never a pass: a mark that cannot be read cannot be shown
    to match the current code, and an unknown state is a difference.
    """
    marker = "index_format "
    if not stored:
        return False
    here = stored.find(marker)
    there = expected.find(marker)
    if here < 0 or there < 0:
        return False
    return stored[here:] == expected[there:]


def _schema_is_legacy(stored: str | None, expected: str) -> bool:
    """True when the stored schema generation is one this code can still query.

    The third mark that is not an equality, and the one that decides whether an
    upgrade costs the field a reindex. ``findling.config.SCHEMA_VERSION`` names
    the layout ``build_schema()`` produces today, while this mark names the
    layout that lies in the directory, and on an installation that upgraded
    those two are legitimately different: ``Index.open`` reads the persisted
    schema back, so a volume that already has an index never sees the new one
    until a rebuild has written it. Reading that state as a divergence raises
    the generation on every installation in the field and orders the full crawl
    that D-04 forbids, which is what the CI leg "Store upgrade 5" of deploy-harp
    run 35989391950 recorded on 2026-09-24.

    The excuse is provable rather than convenient, exactly as the language one
    below is. Every field the query builder names stands in both generations, a
    set inclusion that ``backend/tests/test_schema_generations.py`` holds as
    ``set(DEFAULT_FIELDS) <= set(FIELDS_SCHEMA_1)``, so an index of the old
    layout answers every query this code can build. What the old layout does
    lack are the four body fields of the v1.3 languages, and those are empty
    until a language outside ``LEGACY_LANGUAGES`` is switched on, which is a
    drift of the language mark and starts the rebuild on its own.

    It falls closed in both directions that matter. A mark that was never
    written, or written as ``UNKNOWN_VERSION``, is no generation and gets no
    excuse: an index whose schema never named itself could be any schema. And
    the rule is a table of pairs rather than a comparison of numbers, so no
    future raise inherits it; see :data:`LEGACY_SCHEMA_STEPS`.
    """
    if stored is None:
        return False
    return (stored, expected) in LEGACY_SCHEMA_STEPS


def _languages_are_legacy(stored: str | None, expected: str) -> bool:
    """True when the mark was never written and the expectation fits what could have been.

    A mark that was never written counts as diverging everywhere else in this
    file, and rightly so: an unnamed analyzer could be any analyzer. This one
    mark is the exception, and the reason is provable rather than convenient. Up
    to and including 1.2.0, config._languages() filtered FINDLING_LANGUAGES
    against DEFAULT_LANGUAGES, which was ("de", "en") in every release that was
    published, so no installation in the field can carry a body field outside
    that pair, because no released build could write one. An absent mark is
    therefore compatible with any expectation that stays inside the pair, and
    with nothing else. The first stamp writes the mark, and from then on this
    branch is never taken again: a stored value is compared, never excused.

    **The one gap this leaves open, named rather than discovered later.** An
    instance running FINDLING_LANGUAGES=de that switches English on at the
    upgrade gets no drift, because "de,en" is inside the pair. That is exactly
    the behaviour of today, where there is no mark at all, so it is no
    regression, and it closes itself with the first drift of any kind. It is
    written down here, in docs/language-analyzers.md and in a case of
    tests/test_store_repo.py, so that nobody reads it as an oversight.
    """
    if stored is not None:
        return False
    return set(expected.split(",")) <= set(LEGACY_LANGUAGES)


def _dutch_list_is_legacy(stored: str | None, expected: str) -> bool:
    """True when the Dutch list mark was never written and the expectation is off.

    The same shape as the language exception above, and provable for the same
    kind of reason: no build before phase 21 split body_nl with a constituent
    list, so a directory that carries no mark was built without one, which is exactly
    what an expectation of ``off`` describes. An installation without Dutch
    therefore upgrades without a banner and without a rebuild (success criterion
    4 of phase 21, decision D-06).

    It falls closed everywhere else. An absent mark against a real list is the
    installation switching Dutch on and has to rebuild; a written value, even
    ``off`` or an empty string, is compared and never excused, so switching Dutch
    off again or a new list is a drift as well.
    """
    if stored is not None:
        return False
    return expected == _DUTCH_LIST_OFF


def open_store(path: Path | str, *, meta: Mapping[str, str] | None = None) -> Store:
    """Open the state database for writing, creating it when it is absent.

    Applies schema.sql on every call, which is free on an existing database
    because every statement is IF NOT EXISTS, and fills in the meta keys that are
    missing. Values that are already there are never overwritten: the difference
    between the stored analyzer version and the running one is the evidence
    :meth:`Store.version_mismatch` reports, and an open that silently repaired it
    would destroy that evidence before anybody looked.

    There are two of these connections in a running container since plan 03-12,
    and the second one is worth naming because it used to be one. The poller
    holds the first and does every verdict, every permission row and every
    tombstone through it. The reconcile holds the second and writes two things
    through it: its own bookmark, one small row per page of the file list, and
    since plan 05-03 the give-up verdicts a page brought back from Nextcloud
    (:meth:`Store.give_up`). Everything else it does here is a read.

    That second write is worth naming, because it is the one place where the two
    connections can meet on the same row. They only can while a file is unknown
    to this container and the poller is judging it at that very moment, and the
    outcome of a race is one repeated comparison next cycle: whichever write
    lands second is the one that stands, and both of them carry the etag of the
    version they saw. Two writers on one SQLite file are safe under WAL, which
    serialises them, and both transactions are milliseconds long, so the busy
    timeout is never approached. What would not be safe is sharing one connection
    between the two tasks: ``BEGIN IMMEDIATE`` is per connection, and two
    transactions interleaving on the same one is a different problem entirely.

    Everything else reads through :func:`open_read_only`. The reconcile cannot,
    because ``PRAGMA query_only`` would refuse its bookmark.

    Note also what the second caller must not do: create this database. Only the
    poller seeds the version marks, and a store created anywhere else would carry
    unknown marks forever. :func:`findling.worker.reconcile._open_state` opens an
    existing file and reports None for a missing one.
    """
    database = Path(path)
    database.parent.mkdir(parents=True, exist_ok=True)

    connection = _connect(database, read_only=False)
    journal_mode = enable_wal(connection)
    _add_doc_key_column(connection)
    connection.executescript(_SCHEMA_FILE.read_text(encoding="utf-8"))

    store = Store(connection, journal_mode=journal_mode)
    _seed_meta(store, meta)
    return store


def _add_doc_key_column(connection: sqlite3.Connection) -> None:
    """Give an existing files table the column doc_key, once (plan 43-16).

    Before schema.sql, because its index on (storage_id, doc_key) needs the
    column and CREATE TABLE IF NOT EXISTS never adds one to a table that is
    there. A fresh database has no table yet and gets the column from the
    script. Inside BEGIN IMMEDIATE, so the poller and the reconcile opening the
    same old file at the same moment add it once and not twice. Nothing else
    moves: no mark, no row, no reindex.
    """
    connection.execute("BEGIN IMMEDIATE")
    try:
        exists = connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'files'").fetchone()
        if exists is not None:
            columns = {str(row[1]) for row in connection.execute("PRAGMA table_info(files)")}
            if "doc_key" not in columns:
                connection.execute("ALTER TABLE files ADD COLUMN doc_key TEXT")
    except BaseException:
        connection.execute("ROLLBACK")
        raise
    connection.execute("COMMIT")


def _seed_meta(store: Store, meta: Mapping[str, str] | None) -> None:
    """Write the meta keys that are missing, touch none that are present.

    With two named exceptions, and they are the whole reason the language mark
    and the Dutch list mark are worth having. The caller hands in the marks of
    the running code, so seeding either would write what the container
    currently wishes for as if it were what the index on disk was built with.
    The comment above _DEFAULT_META spells the consequence out; both marks are
    written only where a directory is built with what they claim, and only once
    the work that makes it true is through.
    """
    stored = store.read_meta()
    seed = dict(_DEFAULT_META)
    seed.update(meta or {})
    seed.pop(_LANGUAGES_MARK, None)
    seed.pop(_DUTCH_MARK, None)
    # Provenance, generated rather than defaulted: created_at dates the database
    # in a support case, instance_id tells two copies of the same volume apart.
    seed.setdefault("created_at", str(int(time.time())))
    seed.setdefault("instance_id", uuid4().hex)

    for key, value in seed.items():
        if key not in stored:
            store.write_meta(key, value)


def open_read_only(path: Path | str) -> Store:
    """Open the state database for the search path, writes disabled.

    ``PRAGMA query_only = 1`` makes the read/write split structural instead of a
    review habit: an INSERT over this connection fails, whatever code issues it.

    A missing file raises instead of being created. sqlite would happily make an
    empty database here, and every search would then answer "nothing found"
    rather than "the state is gone", which is the difference between a bug that
    is noticed and one that is not.
    """
    database = Path(path)
    if not database.exists():
        raise FileNotFoundError(f"state database {database} does not exist")

    connection = _connect(database, read_only=True)
    row = connection.execute("PRAGMA journal_mode").fetchone()
    return Store(connection, journal_mode=str(row[0]).lower() if row else "unknown")


def embedded_in_storages(state_db: Path, vectors_db: Path, storage_ids: Sequence[int]) -> int:
    """How many living indexed documents of the named storages carry a vector.

    The second counter of plan 39-01. The vector stock is a file of its own and
    knows no storage, so the question needs both files in one statement: the
    vector database is attached read only to a connection on the state database
    and the plain table ``chunks`` is read through its index. The vec0 extension
    is not loaded for it, because ``chunks`` is an ordinary table.

    A connection of its own and not the one of :func:`open_read_only`, for one
    measured reason: SQLite reads a URI in ATTACH only on a connection that was
    opened with URIs enabled, and only a URI carries ``mode=ro``. A plain path
    would create an empty vector database where none exists, which reads as a
    second track that never started (the discipline of
    :func:`findling.store.vectors.open_vectors`). Both files are opened with
    ``mode=ro`` and ``query_only`` on top, so nothing here can write either of
    them. A missing file raises ``sqlite3.OperationalError`` and the caller
    leaves the figure out; the DETACH runs in the finally.
    """
    ids = sorted({int(storage_id) for storage_id in storage_ids})
    connection = sqlite3.connect(
        f"{Path(state_db).as_uri()}?mode=ro", uri=True, autocommit=True, check_same_thread=False
    )
    try:
        connection.execute(f"PRAGMA busy_timeout = {_BUSY_TIMEOUT_MS}")
        connection.execute("PRAGMA query_only = 1")
        connection.execute("ATTACH DATABASE ? AS vec", (f"{Path(vectors_db).as_uri()}?mode=ro",))
        try:
            total = 0
            for start in range(0, len(ids), _LEFT_OUT_BAND):
                band = ids[start : start + _LEFT_OUT_BAND]
                placeholders = ",".join("?" * len(band))
                # The parameters are placeholders, all of them. Only their
                # number is formatted into the statement.
                row = connection.execute(_EMBEDDED_IN_STORAGES_SQL.format(placeholders=placeholders), band).fetchone()
                total += int(row[0]) if row else 0
            return total
        finally:
            connection.execute("DETACH DATABASE vec")
    finally:
        connection.close()


# -- the per document coverage (plan 43-03, D-43-07, D-43-09, D-43-14) ------

# The three figures of the coverage, one expression each. They are constants of
# this module and never input: the only values a caller brings are the two JSON
# lists bound to ?1 and ?2 (T-43-07).
#
# documents: what the search can find. embedded: what the semantic search can
# find as well; without a vector stock the expression is the constant 0.
# judged: every verdict that belongs to the denominator of the admin page,
# which is everything except the three reasons the denominator takes out itself
# or that are no document any more: mime_not_allowed (the page subtracts it as
# refused), excluded (an exclusion rule, subtracted as excluded) and the
# container verdict gone. too_large stays in: a file the container refused for
# its size is a file the admin expects to find.
# unreadable is out as well since plan 43-18 (D-43-16): the container writes it
# for a gateway 422 and acknowledges it, and the PHP side counts that document
# out of oc_findling_file_state, with N1, in notReadable and in the
# denominator. Counted here too, it would stand twice in the denominator.
# failed/repeatedly_stuck is out for the same reason since 1.7.0 (#25): the
# backstop of the poller writes that pair itself now, and its acknowledgement
# carries the same reason to the PHP side, which counts the document over
# PHP_ONLY_NOT_READABLE in phpOnly and notReadable. Counted here too, it would
# stand twice in the denominator.
_COVERAGE_DOCUMENTS: Final = "f.state = 'indexed'"
_COVERAGE_EMBEDDED: Final = "f.state = 'indexed' AND EXISTS (SELECT 1 FROM vec.chunks c WHERE c.file_id = f.file_id)"
_COVERAGE_NO_VECTORS: Final = "0"
_COVERAGE_JUDGED: Final = (
    "NOT (f.state = 'skipped' AND COALESCE(f.reason, '') IN ('mime_not_allowed', 'excluded', 'gone', 'unreadable'))"
    " AND NOT (f.state = 'failed' AND COALESCE(f.reason, '') = 'repeatedly_stuck')"
)

# The sets the statement starts from. listed is the mount list without ids
# below 1, member holds the listed members of the groups with the index of their
# group (a storage named in two groups keeps the first), single every other
# listed storage. All MATERIALIZED and the join pinned to files_storage: without
# the two, the planner picks files_state and scans every indexed row once per
# group (0.15 to 0.2 s per group, 43-RESEARCH.md).
_COVERAGE_SETS: Final = """
WITH listed(storage_id) AS MATERIALIZED (
    SELECT DISTINCT CAST(value AS INTEGER) FROM json_each(?2) WHERE CAST(value AS INTEGER) > 0
),
member(storage_id, grp) AS MATERIALIZED (
    SELECT CAST(m.value AS INTEGER), MIN(CAST(g.key AS INTEGER))
      FROM json_each(?1) g, json_each(g.value) m
     WHERE CAST(m.value AS INTEGER) IN (SELECT storage_id FROM listed)
     GROUP BY CAST(m.value AS INTEGER)
),
single(storage_id) AS MATERIALIZED (
    SELECT storage_id FROM listed WHERE storage_id NOT IN (SELECT storage_id FROM member)
)
"""

# One statement, one pass over the rows of the listed storages, all figures and
# all parts at once: three statements of the same form took 2.5 s over 188 600
# rows, this one 1.1 s (43-03-SUMMARY.md).
#
# Inside a group the key is (group, doc_key): the internal path of the file in
# the share, the same for every member, where files.path is the path of the
# reader and differs for a reshare or a second mount point (A1 of
# 43-RESEARCH.md, D-43-14). A document counts for a figure when one of its rows
# does, hence MAX per key. The sentinel '' is a document of its own, keyed by
# its file id, which is unique in the table and can never meet a 64 digit hex
# key. A NULL key is never guessed: those rows gather under the key NULL, count
# for no figure and only as missing. A single storage counts rows, because
# there (storage_id, file_id) is one document already.
_COVERAGE_SQL: Final = """
{sets}
SELECT 0, grp,
       SUM(CASE WHEN k IS NULL THEN 0 ELSE d END),
       SUM(CASE WHEN k IS NULL THEN 0 ELSE e END),
       SUM(CASE WHEN k IS NULL THEN 0 ELSE j END),
       SUM(n)
  FROM (
    SELECT m.grp AS grp, CASE WHEN f.doc_key = '' THEN '#' || f.file_id ELSE f.doc_key END AS k,
           MAX({documents}) AS d, MAX({embedded}) AS e, MAX({judged}) AS j, SUM(f.doc_key IS NULL) AS n
      FROM member m CROSS JOIN files f INDEXED BY files_storage ON f.storage_id = m.storage_id
     WHERE f.deleted_at IS NULL
     GROUP BY m.grp, k
  )
 GROUP BY grp
UNION ALL
SELECT 1, s.storage_id, SUM({documents}), SUM({embedded}), SUM({judged}), 0
  FROM single s CROSS JOIN files f INDEXED BY files_storage ON f.storage_id = s.storage_id
 WHERE f.deleted_at IS NULL
 GROUP BY s.storage_id
"""


@dataclass(frozen=True)
class CoverageCounts:
    """The per document coverage of the mounted storages, numbers only (T-43-09).

    The sums are the sums of the parts. ``*_by_group`` follow the order of the
    groups of the request, ``*_by_storage`` name listed storages outside every
    group and only those with a value above zero. ``doc_keys_missing`` counts
    living rows of group members that still wait for their key; while it is
    above zero the figures leave those rows out, and the route answers counting.
    """

    documents: int
    embedded_documents: int
    judged_documents: int
    documents_by_group: tuple[int, ...]
    judged_by_group: tuple[int, ...]
    documents_by_storage: Mapping[int, int]
    judged_by_storage: Mapping[int, int]
    doc_keys_missing: int


def coverage_counts(
    state_db: Path,
    vectors_db: Path,
    mounted: Sequence[int],
    groups: Sequence[Sequence[int]],
    *,
    vectors_expected: bool = True,
) -> CoverageCounts:
    """Count every document of the mounted storages once (D-43-07, D-43-14).

    ``mounted`` is the mount list of the companion, the same list that builds
    the denominator of the admin page, and ``groups`` are its share groups (the
    storages of one share mounted once per user). Rows of storages outside
    ``mounted``, tombstones and rows of storage ids below 1 never count.

    Inside a group a document is (group, doc_key), the internal path in the
    share as the companion hashes it, and never ``files.path``: that is the path
    of the reader, and a folder reshared to a user who sorts before the owner,
    or a second mount point of the same share, gives one file two of them (A1
    of 43-RESEARCH.md). Outside a group a row is a document, because the key
    (storage_id, file_id) is unique per storage already.

    ``judged_documents`` is the lower bound of the denominator: every indexed
    document is judged, so documents <= judged holds per group, per storage and
    in the sum, and the companion takes max(its own figure, judged + its PHP
    only verdicts) per group (D-43-11). The share can therefore never pass a
    hundred per cent, whatever the views of the members are (D-43-09).

    One read only connection with the vector database attached read only (the
    discipline of :func:`embedded_in_storages`). A missing vector database costs
    the vector figure only, which is then 0.

    ``vectors_expected`` is the switch of the admin (``embed_enabled``), handed
    in by the route, because this module reads no settings. An instance that
    runs without embeddings never builds a vector database, and the admin page
    asks for these figures with every look: a warning per count would report a
    state the admin chose (audit finding F-43B-03). With embeddings on a
    missing vector database stays a warning per count; that is a defect, or the
    first moments of a fresh volume.
    """
    listed = sorted({int(storage_id) for storage_id in mounted})
    shaped = [sorted({int(member) for member in group}) for group in groups]
    parameters = (json.dumps(shaped), json.dumps(listed))
    with_vectors = Path(vectors_db).is_file()
    # Every piece formatted into the statement is a module constant, never input.
    statement = _COVERAGE_SQL.format(
        sets=_COVERAGE_SETS,
        documents=_COVERAGE_DOCUMENTS,
        embedded=_COVERAGE_EMBEDDED if with_vectors else _COVERAGE_NO_VECTORS,
        judged=_COVERAGE_JUDGED,
    )
    documents_by_group = [0] * len(shaped)
    embedded_by_group = [0] * len(shaped)
    judged_by_group = [0] * len(shaped)
    documents_by_storage: dict[int, int] = {}
    judged_by_storage: dict[int, int] = {}
    embedded_singles = 0
    missing = 0
    connection = sqlite3.connect(
        f"{Path(state_db).as_uri()}?mode=ro", uri=True, autocommit=True, check_same_thread=False
    )
    try:
        connection.execute(f"PRAGMA busy_timeout = {_BUSY_TIMEOUT_MS}")
        connection.execute("PRAGMA query_only = 1")
        if with_vectors:
            connection.execute("ATTACH DATABASE ? AS vec", (f"{Path(vectors_db).as_uri()}?mode=ro",))
        elif vectors_expected:
            _LOG.warning("coverage count without a vector stock, the vector figure is 0")
        try:
            for kind, ident, documents, embedded, judged, unkeyed in connection.execute(statement, parameters):
                part = int(ident)
                if int(kind) == 0:
                    if 0 <= part < len(shaped):
                        documents_by_group[part] = int(documents or 0)
                        embedded_by_group[part] = int(embedded or 0)
                        judged_by_group[part] = int(judged or 0)
                        missing += int(unkeyed or 0)
                    continue
                if int(documents or 0) > 0:
                    documents_by_storage[part] = int(documents)
                if int(judged or 0) > 0:
                    judged_by_storage[part] = int(judged)
                embedded_singles += int(embedded or 0)
        finally:
            if with_vectors:
                connection.execute("DETACH DATABASE vec")
    finally:
        connection.close()
    return CoverageCounts(
        documents=sum(documents_by_group) + sum(documents_by_storage.values()),
        embedded_documents=sum(embedded_by_group) + embedded_singles,
        judged_documents=sum(judged_by_group) + sum(judged_by_storage.values()),
        documents_by_group=tuple(documents_by_group),
        judged_by_group=tuple(judged_by_group),
        documents_by_storage=documents_by_storage,
        judged_by_storage=judged_by_storage,
        doc_keys_missing=missing,
    )
