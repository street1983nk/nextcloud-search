# Phase 47: Issue-Entwürfe für später (Rückschnitt E-47-12)

Entwürfe auf Englisch, NICHT auf GitHub angelegt. Anlegen nur mit eigener Owner-Freigabe je Issue (B2, B7). Herkunft: Owner-Entscheid E-47-12 vom 02.12.2026 (47-RUECKSCHNITT.md); die Belege stehen in 47-RUECKSCHNITT-SUMMARY.md.

## (1) Coverage denominator per mount

**Title:** Coverage denominator is wrong when several team folders share one storage

**Body:**

On an instance where several mounts share one Nextcloud storage (team folders in the root jail of groupfolders 21+), the admin page shows a wrong denominator for the coverage figure.

- `ScanStatsService` keeps one counter row per storage (`findling_scan_stats`, primary key `storage_id`).
- Every crawl chain of a team folder resets that row (`beginStorage`), every recount chain replaces it (`replaceStorage`). The row ends up holding the figures of whichever mount finished last, not the sum of all mounts on the storage.
- No document is deleted and nothing loops; only the figure on the admin page is off.

Scope of a fix: counters keyed by (storage_id, root_id), a migration, the callers in `StorageCrawlJob` and the read side (`totals`, `groupParts`). Until every mount of a storage is counted through, the page has to keep showing the figures of before the update. A first implementation existed in the 1.7.2 candidate (plans 47-03 and 47-03b) and was taken back to keep the hotfix small.

Acceptance: ten team folders on one storage give a denominator equal to the number of files in the ten folders, counted independently from oc_filecache; a downgrade keeps showing sensible figures.

## (2) Resume of an interrupted reconcile cycle / stop at a mount boundary

**Title:** Reconcile: a stop exactly between two mounts leaves the rest of the cycle for the next one

**Body:**

The reconcile walks the listed mounts one after another and keeps a bookmark per (storage_id, root_id) since 1.7.2. When the quiet gate (or a backup pause) stops the walk:

- in the middle of a mount, the next round resumes that mount at its bookmark and walks every other listed mount again from the front. Nothing is skipped, but the mounts before the stop are walked twice.
- exactly between two mounts, no bookmark above zero is left. The cadence then reads the cycle as finished, and the remaining mounts wait for the next cycle (one interval, 24 hours by default).

Both are the behaviour of 1.7.1. A first attempt in the 1.7.2 candidate (`_is_done_for_now` plus a "cycle begun" meta mark) depended on the configured hour: a resume after that hour skipped mounts for a whole cycle (audit finding V-47-11-01). It was taken back.

Acceptance: a resume within or after the configured hour walks every mount that has not reached its end in the running cycle and no other one; a stop at a mount boundary continues with the next mount in the next tick; nothing is skipped in any of these cases (test with a stop in mount 5 of 10, inside and at the boundary, resumed 10 and 90 minutes later).

## (3) Measure document key checks per round

**Title:** Measure the cost of the document key check per reconcile round on shared storages

**Body:**

On a storage with more than one listed mount, every delete candidate goes through the document key route of the companion (`GET /reconcile/doc-keys`, bands of 200) before a delete order is written. In a quiet instance this costs no call; after a large deletion or move in one team folder it costs one call per band.

- The mount line and the round line carry `checked=`, but there is no measurement of how many calls a round makes on a real instance, how long they take, and how that grows with the number of team folders and candidates.
- Wanted: numbers from a real setup (ten team folders, a deletion of a few thousand files in one of them, a move between two folders), calls per round, time per call, effect on the round time and on the Nextcloud side; and a threshold that says when the check needs batching or caching.

Acceptance: a measurement report under docs/measurements/ with the setup, the numbers and the threshold; no code change unless the numbers demand one.

## (4) Repeated handover of tombstones when an interrupted cycle resumes

Herkunft: Issue-Kandidat 1 aus 47-RUECKSCHNITT-SUMMARY.md, bewertet im Audit 47-11 (47-AUDIT.md, Befund I-47-11-01, LOW, kein Rückschritt gegenüber 1.7.1, kein Security-Befund).

**Title:** Reconcile: a resumed cycle hands tombstones of issue 64 over a second time

**Body:**

After the update from 1.7.1, files that 1.7.1 deleted by mistake on a shared storage are tombstones in the state database and become content work once (E-47-01). When the quiet gate or a backup pause stops the cycle in the middle of a mount, the next round walks every other listed mount from the front again (behaviour of 1.7.1), and a tombstone the poller has not lifted yet is handed over a second time.

- The queue keeps one row per file id (`QueueMapper::requeueAs`, unique index), so no second row appears.
- `requeueAs` releases the claim of a row that is in flight and resets its retries; the poller runs one pass at a time and acknowledges after writing the verdict, so a second claim meets the fast path (same content hash, state indexed): one more download, no second extraction.
- Not measured end to end: a row already moved to the OCR or embedding track is switched back to content by `requeueAs`, which may repeat the text extraction for that file. The upgrade job in CI now heals without a stop (HEAL_QUIET_MAX 100000) and does not cover the case with a stop.

Acceptance: an upgrade test with a stop in the middle of the heal cycle (quiet mark low enough to hold it once) counts extractions per seeded file and shows at most one per file; if not, `requeueAs` keeps a claimed row of a trailing track where it is.
