---
phase: 47-findling-1-7-2
plan: 07
subsystem: backend/worker/reconcile, backend/nc/files
tags: [issue-64, tdd, reconcile, team-folders, doc-keys, presence-check]
requires:
  - "47-01: Vertrag MountResult.discarded_storages (frozenset[int]), Fall 5 genau ein Lösch-Auftrag"
  - "47-02: Store.gone_in_range(..., root_id, listed_roots) mit json_each"
  - "47-06: Walk je Mount, Mount-Zeile mit checked=0, _Tally.unchanged"
provides:
  - "Gruppierung storage_id -> listed_roots je Runde (_scopes_of, _Scope)"
  - "Wurzelfilter nur auf geteilten Storages, Einzel-Storages mit der SQL von 1.7.1"
  - "Gegenprobe über FileList.doc_keys in Bändern von DOC_KEY_BAND vor jedem Lösch-Auftrag auf geteilten Storages (_present_check)"
  - "E-47-11: MountResult.discarded_storages, Block nur des betroffenen Storage, Zähler blocked= in der Rundenzeile"
  - "Zähler checked in Mount- und Rundenzeile, RoundResult.checked und RoundResult.blocked"
affects: [47-08, 47-09, 47-15]
tech-stack:
  added: []
  patterns: ["Rundenweiter Zustand je Storage als kleines Objekt (_Scope) statt neuer Parameterlisten", "Deduplizierung der Gegenprobe je Runde über die beantworteten IDs"]
key-files:
  created:
    - backend/tests/test_reconcile_shared_candidates.py
  modified:
    - backend/src/findling/worker/reconcile.py
    - backend/src/findling/nc/files.py
    - backend/tests/test_files_client.py
    - backend/tests/test_reconcile_mount_bookmarks.py
decisions:
  - "47-07: Blockiert ist ein Storage genau dann, wenn discarded_storages seine ID enthält und er gelistet ist; ein Storage ohne gelisteten Mount wird nicht gelaufen und zählt nicht in blocked"
  - "47-07: Eine ID, die die Antwort weder in keys noch in absent nennt, wird nie Lösch-Auftrag und beendet die Runde nicht; sie bleibt Kandidat und wird erneut gefragt"
  - "47-07: Fehlt die Antwort für ein Band, entsteht für die ganze Seite kein Auftrag (auch nicht aus beantworteten Bändern), Runde endet unavailable"
  - "47-07: Muster D (root_id umschreiben) bleibt weg; Messgröße doc-keys-Aufrufe je Runde folgt in 47-15"
  - "47-07: Rundenzeile endet mit checked=<n> blocked=<n>, der missing-Parser in scripts/ci/shared_storage_64.sh bleibt gültig"
metrics:
  duration: "ca. 55 min"
  completed: 2026-12-02
  tasks: 2
  files: 5
---

# Phase 47 Plan 07: Wurzelfilter und Gegenprobe vor Lösch-Aufträgen Summary

Auf einem Storage mit mehreren gelisteten Mounts schlägt ein Mount nur noch Dateien der eigenen Wurzel und nicht gelisteter Wurzeln zum Löschen vor, und ein Lösch-Auftrag entsteht nur für IDs, die die doc-keys-Route als absent meldet. Einzel-Storages laufen exakt wie 1.7.1. Eine unvollständige Mount-Liste blockiert nur den Storage, dessen verworfener Eintrag lesbar ist.

## Tasks

| Task | Name | Commit | Dateien |
|------|------|--------|---------|
| 1 | RED: Grenzfälle Kandidaten und Gegenprobe | 151fe0ae | backend/tests/test_reconcile_shared_candidates.py, backend/tests/test_files_client.py |
| 2 | GREEN: Gruppierung, Wurzelfilter, Gegenprobe, discarded-Regel | 5cb181a9 | backend/src/findling/worker/reconcile.py, backend/src/findling/nc/files.py, backend/tests/test_reconcile_mount_bookmarks.py, backend/tests/test_reconcile_shared_candidates.py, backend/tests/test_files_client.py |

Beide Commits als street1983nk <k.cherif@outlook.de>, ohne KI-/Session-Zeilen, ohne closes/fixes/resolves. Kein Push, kein Tag, kein Docker.

## RED (Task 1)

Scratchpad: `C:/Users/Student/AppData/Local/Temp/claude/f797e4cbc4775e2e/1c324769-44e5-4ce3-b3c6-d6b1dab6704f/scratchpad/`

- `pytest-47-07-red.txt`: `17 failed, 1 passed`, exit=1
- `pytest-47-07-red-files.txt` (test_files_client.py): `2 failed, 26 passed`, exit=1
- Gates beim RED-Commit (`47-07-red-{ruff,fmt,pyright,vulture}.txt`): `All checks passed!`, `269 files already formatted`, `0 errors, 0 warnings, 0 informations`, vulture leer, je exit=0. Neue Namen standen im RED nur über `cast("Any", ...)`, damit pyright grün war; im GREEN direkt typisiert.

| Test | RED | Rotgrund |
|------|-----|----------|
| test_the_last_page_of_the_highest_root_reads_no_other_team_folder | rot | `assert [10010, 10020, ...] == []` (Fremd-Löschungen auf der letzten Seite von Mount 110); Aufbau-Probe davor grün (Zeilen von 9 anderen Ordnern hinter after) |
| test_an_unlisted_root_that_nextcloud_still_has_is_kept | rot | `the file of the unlisted root was never asked about` |
| test_an_unlisted_root_that_nextcloud_names_absent_is_one_delete_order | rot | `assert [10010, ..., 10055, ...] == [10055]` |
| test_an_id_the_answer_leaves_out_is_never_a_delete_order | rot | `assert [] == [10031, 10032]` (nie gefragt) |
| test_no_answer_ends_the_round_in_front_of_the_page[route_missing/format/none] | rot (3) | `assert 'walked' == 'unavailable'` |
| test_more_than_one_band_of_candidates_is_asked_band_by_band | rot | `assert [] == [200, 50]` |
| test_a_band_without_an_answer_orders_nothing_and_ends_the_round | rot | `assert [] == [200, 50]` |
| test_a_readable_discarded_shared_storage_blocks_its_own_candidates_only | rot | `TypeError: ... unexpected keyword argument 'discarded_storages'` (neues Feld, im Plan vorgesehen) |
| test_an_unreadable_discarded_entry_changes_nothing | rot | `assert [10000, 10001, ...] == [10001, 70003]` |
| test_a_discarded_entry_that_stays_for_five_rounds | rot | `TypeError` wie oben |
| test_a_file_that_leaves_before_its_page_and_returns_later_is_no_deletion | rot | `assert 10110 in []` (keine Gegenprobe) |
| test_a_file_that_moves_back_behind_the_walk_is_no_deletion | rot | `assert 10260 in []` |
| test_a_file_in_the_trash_of_a_team_folder_is_one_delete_order | rot | `assert [10010, ...] == [10137]` |
| test_checked_counts_the_asked_ids_of_each_mount | rot | `assert 0 == 2` (Zeile mit `missing=29 checked=0`) |
| test_checked_is_zero_on_a_quiet_instance | rot | Mount-Zeilen mit `missing=27` |
| test_a_single_storage_never_asks_and_deletes_like_171 | grün | Kontrolle: Einzel-Storage löscht eigene und fremde Wurzel ohne Frage, wie 1.7.1 |
| test_files_client: test_a_discarded_mount_entry_names_its_storage_where_it_can_be_read | rot | `AttributeError: 'MountResult' object has no attribute 'discarded_storages'` |
| test_files_client: test_a_whole_mount_list_names_no_discarded_storage | rot | wie oben |

## GREEN (Task 2)

### Umsetzung

- **nc/files.py:** `MountResult.discarded_storages: frozenset[int]` (Default leer). `mounts()` sammelt für jeden verworfenen Eintrag die Storage-ID über `_storage_of`, nur wenn sie als positive Ganzzahl lesbar ist (gleiche Regel `_positive_int` wie für gültige Einträge, also nie `True`, 0, negativ). Die Logzeile bleibt ein reiner Zähler (B6).
- **reconcile.py, Gruppierung:** `_scopes_of(found)` bildet einmal je Runde `storage_id -> _Scope(listed_roots, blocked)`. `blocked` heißt: `discarded_storages` enthält die ID. `_Tally(blocked=...)` zählt die blockierten gelisteten Storages. Die Schleife bleibt `for mount in found.mounts` (AST-Probe in test_phase36_audit.py).
- **_missing_of:** Unvollständige Seite oder blockierter Storage: `[]`. Einzel-Storage (ein gelisteter Mount) ruft `gone_in_range` exakt wie 1.7.1 (ohne root_id, ohne Gegenprobe). Geteilter Storage ruft `gone_in_range(root_id=mount.root_id, listed_roots=...)` und lässt die in dieser Runde schon beantworteten IDs weg.
- **_present_check:** fragt die Kandidaten in Bändern von `DOC_KEY_BAND` (200). `None`, `route_missing` oder `format_mismatch` in irgendeinem Band ergibt `None`: der Walk ruft `_back_off()` und endet `ROUND_UNAVAILABLE`, bevor stale oder missing der Seite übergeben werden und bevor das Lesezeichen wandert (T-03-1201). Lösch-Auftrag nur für `absent ∩ gefragt − keys`. Unbeantwortete IDs werden nie Auftrag und nicht als erledigt vermerkt. Beantwortete IDs kommen in `scope.settled`: eine Datei unter einer nicht gelisteten Wurzel ist Kandidat jedes Mounts des Storage und wird so nur einmal gefragt und höchstens einmal beauftragt (Fall 5).
- **Zähler:** `checked` in `_Tally`, Mount-Zeile (statt fest 0) und Rundenzeile; `RoundResult.checked` und `RoundResult.blocked`. Rundenzeile: `reconcile round %s, mounts=%d slices=%d seen=%d unchanged=%d stale=%d missing=%d given_up=%d checked=%d blocked=%d`. Neue Warnung bei fehlender Antwort: nur Zahl, storage, root (B6, P7). Hashwerte und Datei-IDs werden nie geloggt.
- **KIND_DELETE** verlässt den Abgleich weiter nur über `_hand_over` (S5-Probe in test_phase36_audit.py grün).
- **xfail entfernt:** `test_the_first_walk_after_the_upgrade_on_three_team_folders_finds_only_unchanged_files` lief nach dem GREEN als XPASS(strict) rot (`pytest-47-07-green1.txt`); Markierung wie in 47-06 vorgesehen entfernt, Test jetzt grün. Damit ist der in 47-02 offene Beleg zur IDX-13-Abweichung für geteilte Storages erbracht.

### Ursachenanalyse (B10)

1. **Fremd-Löschungen (#64):** `gone_in_range` fragte "bekannte Dateien dieses Storage im Bereich, die die Seite nicht trägt". Die Seite eines Mounts trägt aber nur Dateien unter seiner Wurzel. Auf der letzten Seite ist der Bereich nach oben offen, also galten alle bekannten Dateien der anderen Team Folder desselben Storage als gelöscht. Der Fehler liegt in der Frage, nicht in der SQL: Storage und Mount waren gleichgesetzt.
2. **Warum kein reiner root_id-Filter (Anti-Pattern):** Ereignisse über eine Freigabe schreiben die Knoten-ID der Freigabe als root_id. Mit `root_id = ?` wäre eine solche Zeile für keinen Mount mehr Kandidat, und eine Löschung ohne Ereignis bliebe für immer im Index (IDX-05-Rückschritt, P2). Deshalb bleiben nicht gelistete Wurzeln Kandidaten, und die Gegenprobe fängt ab, was davon noch lebt. Positivkontrolle "reiner Wurzelfilter" unten: 5 Tests rot.
3. **Warum Gegenprobe nur auf geteilten Storages:** Auf einem Einzel-Storage war die Frage von 1.7.1 richtig, und Home-Storages mit Freigabe-Wurzeln sollen sich nicht ändern. Eine Gegenprobe dort wäre ein zusätzlicher Aufruf ohne Nutzen und eine neue Abhängigkeit von der Route.
4. **Warum Block bei lesbarem verworfenen Eintrag (P5):** Ein verworfener Eintrag kann der zweite Team Folder eines Storage sein, der sonst wie ein Einzel-Storage aussieht. Dann liefe die SQL von 1.7.1 und mit ihr die Fremd-Löschung. Nach E-47-11 blockiert nur dieser Storage; nicht lesbare IDs ändern nichts.
5. **Muster D weggelassen:** root_id aus einer Seite umzuschreiben, würde bei überlappenden Mounts pendeln und Schreibzugriffe erzeugen. Die Gegenprobe macht ein Verschieben bereits sicher. Die Kosten (doc-keys-Aufrufe je Runde) misst 47-15 über `checked=` in Mount- und Rundenzeile.

### Gates und Tests

Alle in backend/, Ausgaben im Scratchpad (Pfad oben):

- `47-07-ruff.txt`: `All checks passed!`, exit=0
- `47-07-fmt.txt`: `269 files already formatted`, exit=0
- `47-07-pyright.txt`: `0 errors, 0 warnings, 0 informations`, exit=0
- `47-07-vulture.txt`: leer, exit=0
- `pytest-47-07.txt` (Plan-Verify: test_reconcile_shared_storage, test_reconcile_shared_candidates, test_reconcile_mount_bookmarks, test_reconcile, test_reconcile_vanished, test_files_client; enthält den Log-Grep-Test T-03-1205 `test_the_reconcile_log_carries_no_path_and_no_name`): `229 passed`, exit=0
- `pytest-47-07-neighbours.txt` (test_backup_pause, test_catchup, test_phase31_audit, test_phase36_audit, test_phase40_audit, test_phase41_audit, test_store_vanished, test_store_reconcile_mounts, test_shared_storage_steps, test_poller, test_doc_keys): `715 passed, 8 skipped`, exit=0. Keine Warnungen. Skips sind die bekannten Plattform- und Timing-Skips.
- `pytest-47-07-neighbours2.txt` (test_phase30_audit, test_phase43_audit, test_phase43_audit_roots, test_main_lifespan, test_status_endpoint, test_lifecycle, test_upgrade_seed_steps, test_recheck): `439 passed`, exit=0
- `pytest-47-07-measurement.txt`: `2 failed, 570 passed`, exit=1. Rot nur die zwei bekannten Pin-Tests (`..._tree_hash_of_the_python_package`, `..._tree_hash_of_the_php_half`), bekannt rot bis 47-11.
- `pytest-47-07-shared-final.txt`: beide Dateien `32 passed`, exit=0

**Bestandstests:** nur die vorgesehene Entfernung der xfail-Markierung in test_reconcile_mount_bookmarks.py. Keine Zusicherung aus 47-01 bis 47-06 geändert.

### Stand test_reconcile_shared_storage.py nach 47-07 (14 Fälle)

Quelle `pytest-47-07-shared-final.txt`, exit=0.

| Fall | Test | nach 47-06 | nach 47-07 |
|---|---|---|---|
| 1 | test_ten_team_folders_on_one_storage_produce_no_delete_job | rot | grün |
| 1 (unchanged) | test_every_walked_mount_writes_its_counter_line | grün | grün |
| 2 | test_the_bookmark_belongs_to_the_mount_and_not_to_the_storage | grün | grün |
| 3 | test_a_real_deletion_in_one_team_folder_is_one_delete_job | rot | grün |
| 4 | test_a_file_moved_between_team_folders_is_no_deletion | rot | grün |
| 5 | test_a_deleted_file_under_an_unlisted_root_is_still_deleted_once | rot | grün |
| 6 | test_no_answer_about_document_keys_deletes_nothing_and_keeps_the_bookmark | rot | grün |
| 7 | test_a_single_storage_with_one_mount_deletes_like_before | grün | grün |
| 8 | test_a_living_row_with_many_attempts_is_left_alone | rot | grün |
| 9 | test_opening_a_171_database_adds_reconcile_mounts_and_keeps_the_old_row | grün | grün |
| 10 | test_the_bookmark_statement_of_171_still_runs_after_the_upgrade | grün | grün |
| 11a | test_a_discarded_entry_of_a_shared_storage_blocks_its_deletions_only | rot | grün |
| 11b | test_a_discarded_entry_without_a_readable_storage_behaves_like_171 | rot | grün |
| 12 | test_the_second_cycle_on_a_quiet_instance_finds_nothing | rot | grün |

### Positivkontrollen (B8)

**1. Stand v1.7.1** (`47-07-red-v171.txt`): `git worktree add <scratchpad>/findling-v171 v1.7.1` (a3c94c16), beide Testdateien hineinkopiert, Lauf mit dem Interpreter der Repo-venv und `PYTHONPATH=<worktree>/backend/src`; die Datei belegt `findling from ...\findling-v171\backend\src\findling\worker\reconcile.py`. Ergebnis `30 failed, 2 passed`, exit=1. test_reconcile_shared_storage.py ist an v1.7.1 weiter 12 rot, 2 grün (Fälle 7 und 10), genau wie in 47-01. Von test_reconcile_shared_candidates.py ist an v1.7.1 alles rot; die Kontrolle `test_a_single_storage_never_asks_and_deletes_like_171` nur wegen der fehlenden Mount-Zeile (`no single mount line for 7/701: []`), ihre Lösch- und Frage-Zusicherungen davor halten auch an 1.7.1. Danach Testdateien gelöscht, `git worktree remove` ohne --force, exit=0.

**2. Sabotagen** (`47-07-positive-controls.txt`, Skript `sabotage_47_07.py` im Scratchpad): je eine Änderung in reconcile.py, Lauf beider Dateien, danach Rückkopie, `restored identical: True`.

| Sabotage | Ergebnis |
|---|---|
| reiner Wurzelfilter (Anti-Pattern) | 5 failed, u. a. Fall 5 und `..._names_absent_is_one_delete_order`, exit=1 |
| keine Gegenprobe | 15 failed, u. a. Fälle 4, 5, 6 und beide Verschiebe-Tests, exit=1 |
| unbeantwortete ID gilt als absent | 1 failed: `test_an_id_the_answer_leaves_out_is_never_a_delete_order`, exit=1 |
| keine Antwort wie leere Antwort | 5 failed: alle drei Zustände, Bandausfall, Fall 6, exit=1 |
| Block E-47-11 ignoriert | 3 failed: 11a, lesbarer Block, Dauerfall, exit=1 |
| keine Deduplizierung je Runde | 3 failed: Fall 5 und zwei Kandidaten-Tests, exit=1 |
| eine Frage statt Bänder | 1 failed: `test_a_band_without_an_answer_orders_nothing_and_ends_the_round`, exit=1 |

Zur letzten Zeile: Der Bandgrößen-Test allein bemerkt diese Sabotage nicht. Nach der Sabotage fragt der erste Mount 200, und der zweite Mount fragt die übrigen 50, weil sie nicht als erledigt vermerkt sind. Die Bandgrenze selbst hält trotzdem. Der Bandausfall-Test fängt die Sabotage.

## Abweichungen vom Plan

**1. [Plan-Präzisierung] Bandausfall sperrt die ganze Seite, nicht nur das Band.** Der Plan sagt "ein fehlendes Band verhindert alle Aufträge dieses Bandes und beendet die Runde". Umgesetzt ist die strengere Form: Fehlt ein Band, entsteht für die ganze Seite kein Auftrag. Grund: Die Runde endet ohnehin vor dem Lesezeichen, die Folgerunde fragt die Seite neu. Teilaufträge aus einer halb beantworteten Seite brächten nichts, wären aber ein zweiter Zustand, den man prüfen müsste. FileList.doc_keys verhält sich schon so (ein Band ohne Antwort ergibt None für alle).

**2. [Rule 2] Gegenprobe in Bändern auch im Abgleich.** FileList.doc_keys bandet intern schon. Der Abgleich bandet zusätzlich selbst, damit die Bandregel am Abgleich prüfbar ist und nicht an einer Eigenschaft der Client-Schicht hängt. Kosten: keine, ein Band je Client-Aufruf.

**3. Unbeantwortete ID beendet die Runde nicht.** Laut Plan endet die Runde nur bei "None oder einem Zustand ohne Antwort". Eine einzelne ausgelassene ID wird nie Auftrag und bleibt Kandidat. Die Runde läuft weiter (Test `..._leaves_out_...` prüft `walked`).

**4. Rundenzeile mit checked= zusätzlich zu blocked=.** Der Plan nennt nur blocked=. checked= steht auch in der Rundenzeile, weil eine durch Halt beendete Runde keine Mount-Zeile schreibt und die Zahl der Gegenproben sonst verloren wäre (Messgröße für 47-15). Reihenfolge `... given_up=%d checked=%d blocked=%d`. Der sed-Parser für missing= in shared_storage_64.sh bleibt gültig.

**5. blocked zählt nur gelistete Storages.** Ein verworfener Eintrag eines Storage ohne gelisteten Mount blockiert nichts Begehbares und zählt nicht.

## Restrisiko (aus der Forschung, unverändert)

`getByFileIds` sieht jede Filecache-Zeile, auch außerhalb indexierter Mounts. Eine Datei, die aus einem Team Folder z. B. nach `appdata_*` wandert, gilt als vorhanden und wird nicht gelöscht. Über die Oberfläche praktisch nicht erreichbar. Sicherheitsrichtung: behalten statt löschen.

## Docker

Kein Docker-Fenster in diesem Plan.

## Known Stubs

Keine. `checked` ist jetzt verdrahtet.

## Threat Flags

Keine neue Angriffsfläche: Die doc-keys-Route existiert seit 1.6.3 und ist ExApp-geschützt. T-47-16: Nur absent löscht, unbeantwortet nie, keine Antwort beendet die Runde; Tests je Zustand und Sabotagen. T-47-17: Dauerfall über fünf Runden, Block nur des betroffenen Storage, Zähler blocked=. T-47-18: Neue Warnung nur mit Zahl, storage, root; Log-Grep-Test grün. T-47-19: Nicht gelistete Wurzeln bleiben Kandidaten (Fall 5, Sabotage "reiner Wurzelfilter").

## Requirements

IDX-12 erfüllt (Code und Python-Nachweis, an v1.7.1 rot, jetzt grün) und als erledigt markiert. PRUEF-07 nicht markiert: Testaufbau in CI und lokal mit Nextcloud folgt in späteren Plänen. IDX-13 gehört nicht zu diesem Plan; der Beleg für geteilte Storages steht jetzt (xfail entfernt, Test grün).

## TDD Gate Compliance

RED `test(47-07): ...` 151fe0ae, danach GREEN `feat(47-07): ...` 5cb181a9. Kein REFACTOR-Commit.

## Self-Check: PASSED

- FOUND: backend/tests/test_reconcile_shared_candidates.py
- FOUND: backend/src/findling/worker/reconcile.py enthält "doc_keys" und "listed_roots"
- FOUND: 151fe0ae, 5cb181a9
- Keine U+2013/U+2014 in SUMMARY und geänderten Dateien
