---
phase: 47-findling-1-7-2
plan: 06
subsystem: backend/worker/reconcile
tags: [issue-64, tdd, reconcile, bookmarks, team-folders, counters]
requires:
  - "47-01: Vertrag Logzeile 'reconcile mount done, storage=%d root=%d seen=%d unchanged=%d stale=%d missing=%d checked=%d'"
  - "47-02: reconcile_mounts, reconcile_cursor/set_reconcile_cursor mit root_id, drop_orphan_bookmarks(Paare)"
provides:
  - "Walk je Mount: ein im laufenden Zyklus fertiger Mount wird nicht erneut gelaufen (Reconcile._is_done_for_now über _cadence_due des eigenen finished_at)"
  - "drop_orphan_bookmarks bei jeder vollständigen Mount-Liste (nicht mehr nur im Sweep-Takt), nie bei discarded > 0"
  - "Zähler unchanged in _Tally und RoundResult, Mount-Logzeile je zu Ende gelaufenem Mount (checked=0 bis 47-07), Rundenzeile mit unchanged"
affects: [47-07, 47-08, 47-09, 47-15]
tech-stack:
  added: []
  patterns: ["Zähler über einen optionalen _Tally-Parameter statt neuem Rückgabewert, damit alle Aufrufer von _compare unverändert bleiben", "Fakes eines anderen Testmoduls per Import statt Kopie (bestehendes Muster im Repo)"]
key-files:
  created:
    - backend/tests/test_reconcile_mount_bookmarks.py
  modified:
    - backend/src/findling/worker/reconcile.py
decisions:
  - "47-06: Ein fertiger Mount gilt im laufenden Zyklus als erledigt, solange _cadence_due(finished_at) dieses Mounts False ist; Catch-up-Runden fragen das nicht"
  - "47-06: drop_orphan_bookmarks läuft bei jeder vollständigen Liste vor dem Sweep, unabhängig von dessen Takt"
  - "47-06: _compare zählt unchanged in einen optionalen tally statt einer dritten Rückgabe (test_poller.py und test_reconcile.py bleiben unberührt)"
  - "47-06: Test 'IDX-13-Abweichung auf drei Team Foldern' als xfail(strict=True) bis 47-07; Einzel-Storage-Variante grün"
metrics:
  duration: "ca. 55 min"
  completed: 2026-12-02
  tasks: 2
  files: 2
---

# Phase 47 Plan 06: Lesezeichen je Mount im Walk, Zähler unchanged Summary

Der Abgleich setzt jeden Mount eines geteilten Storage an seinem eigenen Lesezeichen fort und lässt im laufenden Zyklus fertige Mounts liegen. Ein verwaistes Paar fällt bei jeder vollständigen Mount-Liste weg. Jeder zu Ende gelaufene Mount schreibt eine Zählerzeile mit dem neuen Zähler unchanged.

## Tasks

| Task | Name | Commit | Dateien |
|------|------|--------|---------|
| 1 | RED: Lesezeichen je Mount, Fälligkeit, verwaiste Paare, unchanged | f4f22917 | backend/tests/test_reconcile_mount_bookmarks.py |
| 2 | GREEN: Walk je Mount, Verwerfen, unchanged, Mount-Zeile | 63f22e4e | backend/src/findling/worker/reconcile.py, backend/tests/test_reconcile_mount_bookmarks.py |

Beide Commits als street1983nk <k.cherif@outlook.de>, ohne KI-/Session-Zeilen, ohne closes/fixes/resolves. Kein Push, kein Tag, kein Docker.

## RED (Task 1)

Datei `C:/Users/Student/AppData/Local/Temp/claude/f797e4cbc4775e2e/1c324769-44e5-4ce3-b3c6-d6b1dab6704f/scratchpad/pytest-47-06-red-final.txt` (nach dem Import-Sortieren durch ruff; der erste Lauf `pytest-47-06-red.txt` ist inhaltlich gleich):

```
5 failed, 5 passed, 1 xfailed in 0.57s
exit=1
```

| Test | RED | Rotgrund bzw. Begründung |
|------|-----|--------------------------|
| test_a_stop_in_mount_five_resumes_there_and_leaves_one_to_four_alone | rot | `AssertionError: root 101 was walked again inside the same cycle` |
| test_an_unfinished_pair_of_a_deleted_team_folder_goes_on_a_complete_list | rot | `assert (3, 107) not in {...}`: drop_orphan lief nur im Sweep-Takt |
| test_three_unchanged_and_one_moved_file_are_counted_apart | rot | `AttributeError: 'RoundResult' object has no attribute 'unchanged'` (über `cast(Any)`, damit pyright beim RED grün war; im GREEN direkt typisiert) |
| test_no_line_of_the_round_carries_a_file_id | rot | `no mount line, the grep below would hold for nothing` (die Prüfung auf Datei-IDs ist nur mit vorhandener Zeile aussagekräftig) |
| test_the_first_walk_after_the_upgrade_finds_only_unchanged_files | rot | `assert [] == ['reconcile mount done, storage=7 root=701 seen=3 unchanged=3 stale=0 missing=0 checked=0']` |
| test_the_next_cycle_walks_every_mount_from_the_front_again | grün | Kontrolle: fertige Mounts werden im neuen Zyklus wieder gelaufen; muss vorher und nachher grün sein |
| test_a_hanging_row_of_the_old_table_makes_the_walk_due_once_only | grün | Wächter: schon durch 47-02 erfüllt (Fälligkeit liest nur reconcile_mounts); Positivkontrolle im Test (hängende Zeile in reconcile_mounts macht fällig) |
| test_an_unfinished_pair_stays_while_the_list_is_short_of_an_entry | grün | Wächter P5, am alten Stand trivial erfüllt; durch Sabotage 1 belegt (siehe unten) |
| test_the_first_walk_after_the_upgrade_finds_a_moved_file | grün | Positivkontrolle zur IDX-13-Abweichung (genau ein content-Auftrag) |
| test_the_first_walk_after_the_upgrade_on_three_team_folders_finds_a_moved_file | grün | Positivkontrolle der geteilten Variante |
| test_the_first_walk_after_the_upgrade_on_three_team_folders_finds_only_unchanged_files | xfail (strict) | siehe Abweichung 1 |

Gates beim RED-Commit (`47-06-red-{ruff,fmt,pyright,vulture}.txt`): `All checks passed!`, `268 files already formatted`, `0 errors, 0 warnings, 0 informations`, vulture leer, je exit=0.

## GREEN (Task 2)

### Umsetzung in reconcile.py

- **Lesezeichen je Mount:** `_walk` liest es mit `(mount.storage_id, mount.root_id)` (seit 47-02). Neu ist `_is_done_for_now(after, finished_at)`: ein Mount mit Lesezeichen 0 und finished_at wird übersprungen, solange `_cadence_due(finished_at)` für ihn False ist. Diese Regel ist die Zyklusregel selbst. Ein neuer Zyklus beginnt erst, wenn das jüngste finished_at aller Mounts fällig ist, und jedes ältere ist dann auch fällig. So hält die Regel einen Mount des Vorzyklus nie für einen des laufenden. Catch-up-Runden fragen die Regel nicht (sie laufen jeden Mount). Ein Halt, der länger als ein Zyklus dauert, kostet eine Wiederholung, nie eine übersprungene Datei.
- **Fälligkeit:** `_is_due` liest weiter nur `reconcile_state()` aus reconcile_mounts. Die Methode war nach 47-02 schon auf die neue Tabelle umgestellt und bleibt unverändert.
- **Verwaiste Paare (P4, P5):** `drop_orphan_bookmarks(Paare aus found.mounts)` läuft jetzt bei jeder Liste, die nicht leer ist und `discarded == 0` hat, bei freiem Backup-Tor, vor dem Sweep und unabhängig von dessen Takt. Der Sweep selbst steht unverändert unter seiner alten Bedingung. Den Wortlaut der Bedingung habe ich inline gelassen, damit die AST- und Quelltextproben aus test_phase36_audit.py und test_reconcile_vanished.py unverändert greifen.
- **unchanged:** `_compare(..., tally: _Tally | None = None)` zählt bekannte Dateien (Mitgliedschaft in known, nicht Wertvergleich) mit gleichem Etag, die kein Zweig zu Arbeit macht. `_Tally.unchanged` und `RoundResult.unchanged` sind neu (Default 0).
- **Mount-Zeile:** je Mount, der `page.final` erreicht, genau eine Info-Zeile im Vertrag aus 47-01, mit `checked=0` (Gegenprobe folgt in 47-07). Sie enthält nur Zähler, Storage-ID und Wurzel-ID (B6).
- **Rundenzeile:** `reconcile round %s, mounts=%d slices=%d seen=%d unchanged=%d stale=%d missing=%d given_up=%d`. Der Parser in scripts/ci/shared_storage_64.sh liest nur `missing=` per sed und bleibt gültig.
- **Kommentare:** Der Modulkommentar hat einen neuen Absatz "One bookmark per mount, not per storage (issue #64)", der Kommentar am Tick nennt reconcile_mounts. docs/reconcile.md ist unverändert (47-09).

### Ursachenanalyse (B10)

1. **Wiederholung fertiger Mounts:** Ein fertiger Mount steht mit after=0 und finished_at da. Der Walk startete jeden Mount bei `cursor.after_file_id` und unterschied "fertig" nicht von "nie gelaufen". Bei einem Halt in Mount 5 lief die Folgerunde deshalb Mount 1 bis 4 erneut von vorn. Bei geteilten Storages und dem Ruhe-Tor kann sich das bei jeder Wiederaufnahme wiederholen.
2. **Hängendes Paar macht jeden Tick fällig:** drop_orphan_bookmarks lief seit 47-02 nur im Zweig des fälligen Sweeps. Ein mitten im Walk gelöschter Team Folder hinterlässt ein Paar mit after > 0. `reconcile_state().unfinished` war damit bis zum nächsten Sweep, also bis zu einem Tag lang, größer als 0, und der Walk war in jedem Tick fällig.
3. **unchanged fehlte:** Der Zweig `stored == row.etag` zählte nichts. Ein ruhiger zweiter Zyklus (Erwartung "nur unchanged") war deshalb im Log nicht von einem Walk zu unterscheiden, der nichts gesehen hat.

### Gates und Tests

Alle in backend/, Ausgaben im Scratchpad `C:/Users/Student/AppData/Local/Temp/claude/f797e4cbc4775e2e/1c324769-44e5-4ce3-b3c6-d6b1dab6704f/scratchpad/`:

- `47-06-ruff3.txt`: `All checks passed!`, exit=0
- `47-06-fmt3.txt`: `268 files already formatted`, exit=0
- `47-06-pyright3.txt`: `0 errors, 0 warnings, 0 informations`, exit=0
- `47-06-vulture3.txt`: leer, exit=0
- `pytest-47-06-final.txt` (Plan-Verify: test_reconcile_mount_bookmarks, test_reconcile, test_reconcile_vanished): `168 passed, 1 xfailed`, exit=0
- `pytest-47-06-loggrep-final.txt` (T-03-1205, `test_the_reconcile_log_carries_no_path_and_no_name`): `1 passed`, exit=0
- `pytest-47-06-neighbours-final.txt` (zusätzlich wegen berührter Pfade: test_backup_pause, test_catchup, test_phase31_audit, test_phase36_audit, test_phase40_audit, test_store_vanished, test_store_reconcile_mounts, test_shared_storage_steps, test_poller): `588 passed, 8 skipped`, exit=0. Keine Warnungen. Die Skips sind die bekannten Plattform- und Timing-Skips (bash/FIFO, FINDLING_TIMING).

Zwischenstand: Ein früherer Lauf (`pytest-47-06-neighbours.txt`, exit=1) war rot in `test_phase36_audit.py::test_the_sweep_is_reached_only_behind_a_clean_list`, weil ich die Bedingung zuerst in eine Variable `complete` gezogen hatte. Die AST-Probe verlangt den Wortlaut im if des Sweeps. Lösung: Bedingung wieder inline, kein Testeingriff.

**Bestandstests:** keiner geändert. test_reconcile.py brauchte keine Anpassung, weil die Rückgabe von `_compare` unverändert ein Paar ist und keine Bestandsprüfung die Rundenzeile wörtlich bis `given_up` liest.

### Positivkontrollen (B8)

`47-06-positive-controls.txt`: je eine Sabotage in reconcile.py, Lauf von test_reconcile_mount_bookmarks.py, danach Rückkopie der guten Datei (`cmp` ohne Unterschied):

| Sabotage | Ergebnis |
|---|---|
| Verwerfen auch bei `discarded > 0` (Guard ohne discarded) | 1 failed: `test_an_unfinished_pair_stays_while_the_list_is_short_of_an_entry`, exit=1 |
| Fertiger Mount bleibt für immer erledigt (`return True` statt Kadenz) | 1 failed: `test_the_next_cycle_walks_every_mount_from_the_front_again`, exit=1 |
| unchanged zählt nichts | 2 failed: `..._counted_apart`, `..._finds_only_unchanged_files`, exit=1 |

Die übrigen neuen Regeln (Überspringen fertiger Mounts, Verwerfen außerhalb des Sweep-Takts, Mount-Zeile) belegt der RED-Lauf am Stand vor diesem Plan.

### Stand test_reconcile_shared_storage.py nach 47-06

`pytest-47-06-shared-final.txt`: `9 failed, 5 passed`, exit=1.

| Fall | Test | Stand | Grund |
|---|---|---|---|
| 1 | test_ten_team_folders_on_one_storage_produce_no_delete_job | rot | Fremd-Löschungen auf der letzten Seite (Wurzelfilter, 47-07) |
| 1 (unchanged) | test_every_walked_mount_writes_its_counter_line | **jetzt grün** | Mount-Zeile mit unchanged=3 |
| 2 | test_the_bookmark_belongs_to_the_mount_and_not_to_the_storage | grün | seit 47-02, weiter grün |
| 3 | test_a_real_deletion_in_one_team_folder_is_one_delete_job | rot | Fremd-Löschungen (47-07) |
| 4 | test_a_file_moved_between_team_folders_is_no_deletion | rot | Fremd-Löschungen (47-07) |
| 5 | test_a_deleted_file_under_an_unlisted_root_is_still_deleted_once | rot | Fremd-Löschungen, Deduplizierung (47-07) |
| 6 | test_no_answer_about_document_keys_deletes_nothing_and_keeps_the_bookmark | rot | Gegenprobe doc_keys fehlt (47-07) |
| 7 | test_a_single_storage_with_one_mount_deletes_like_before | grün | Kontrolle |
| 8 | test_a_living_row_with_many_attempts_is_left_alone | rot | Lösch-Aufträge aus Fremd-Löschungen (47-07) |
| 9 | test_opening_a_171_database_adds_reconcile_mounts_and_keeps_the_old_row | grün | seit 47-02 |
| 10 | test_the_bookmark_statement_of_171_still_runs_after_the_upgrade | grün | Downgrade-Probe |
| 11a | test_a_discarded_entry_of_a_shared_storage_blocks_its_deletions_only | rot | `discarded_storages` fehlt (47-07) |
| 11b | test_a_discarded_entry_without_a_readable_storage_behaves_like_171 | rot | Fremd-Löschungen (47-07) |
| 12 | test_the_second_cycle_on_a_quiet_instance_finds_nothing | **rot** | `assert 270 == 0` bei `second.missing`; siehe Abweichung 2 |

## Abweichungen vom Plan

**1. [Rule 3, Reihenfolge der Pläne] IDX-13-Abweichungstest auf drei Team Foldern als `xfail(strict=True)`**
- **Befund:** Der Plan verlangt "state.db mit 3 Mounts auf Storage 3 ... meldet je Mount nur unchanged (stale 0, missing 0, keine Queue-Aufträge)". Auf einem geteilten Storage liest die letzte Seite jedes Team Folders die Dateien der anderen als fehlend, solange gone_in_range ohne Wurzelfilter läuft. Das löst erst 47-07. Der Test kann in 47-06 nicht grün werden, das Plan-Verify verlangt die Datei aber mit exit=0.
- **Lösung:** zwei Tests. (a) Dieselbe Aussage auf einem Storage mit einem Mount (alte Position 283449 über den Datei-IDs, erster Walk ab 0, nur unchanged, kein Auftrag, kein Tombstone) ist grün, mit eigener Positivkontrolle. (b) Die wörtliche Variante mit drei Team Foldern steht als `xfail(strict=True)` mit Verweis auf 47-07. Strict heißt: Sobald 47-07 sie grün macht, wird der Lauf rot (XPASS), bis 47-07 die Markierung entfernt. Ihre Positivkontrolle (genau ein content-Auftrag) ist schon jetzt grün.
- **Für 47-07:** die Markierung an `test_the_first_walk_after_the_upgrade_on_three_team_folders_finds_only_unchanged_files` entfernen. Damit ist auch der in 47-02 offene Beleg zur IDX-13-Abweichung für geteilte Storages erbracht.
- **Commits:** f4f22917, 63f22e4e

**2. [Planfehler, gemeldet] Fall 12 ist nach 47-06 nicht grün**
- Der Plan nennt Fälle 2, 9, 10 und 12 als grün nach 47-06. Fall 12 prüft `second.missing == 0` und `stale=0 missing=0` je Mount-Zeile. missing entsteht aus derselben Fremd-Löschung wie in Fall 1, also erst mit dem Wurzelfilter aus 47-07 lösbar. Der Rotgrund ist unverändert `assert 270 == 0` (10 Mounts x 27 fremde Dateien). Der unchanged-Teil von Fall 12 ist jetzt erfüllt: Der Test erreicht die Mount-Zeilen nur deshalb nicht, weil die Zusicherung zu missing davor scheitert. 47-07 verlangt ohnehin alle 12 Fälle grün.

**3. [Owner-Regel Bestandstests] unchanged über einen tally-Parameter statt über eine dritte Rückgabe von `_compare`**
- Der Plan sagt "_compare zählt unchanged ... und gibt es zurück". Eine dritte Rückgabe hätte test_poller.py (Z. 6598) geändert, das der Plan nicht nennt, und dazu sechs Aufrufe in test_reconcile.py. Der optionale Parameter `tally` liefert denselben Zähler, ohne einen Bestandstest anzufassen.

**4. Fakes importiert statt kopiert** (der Plan lässt beides zu): `from test_reconcile_shared_storage import ...`. Das ist ein bestehendes Muster im Repo (z. B. test_extract_archive.py). Eine Kopie wäre eine zweite Stelle, an der die Seitensemantik des Fakes auseinanderlaufen kann. Importiert sind nur Hilfen, keine `test_`-Funktionen, es wird also nichts doppelt gesammelt.

## Befund außerhalb des Plans (gemeldet, nicht behoben)

**Halt genau an einer Mount-Grenze lässt die übrigen Mounts einen ganzen Zyklus warten.** Das ist mit einer Probe belegt: `47-06-probe-boundary.txt`, exit=0, temporäre Testdatei, nicht committet und wieder gelöscht. Zehn Team Folder mit je einer Seite, das Ruhe-Tor schließt nach Mount 5. Ergebnis: `walked in round 1: [101..105]`, `ReconcileState(last_finished_at=1800000000, unfinished=0)`, Folgerunde `not_due`.

- **Ursache:** `unfinished` zählt nur Paare mit after > 0. Ein Halt vor der ersten Seite eines Mounts hinterlässt kein solches Paar, und das jüngste finished_at ist frisch. Mount 6 bis 10 warten deshalb bis zum nächsten Zyklus, und der beginnt wieder bei Mount 1.
- **Abgrenzung:** v1.7.1 verhält sich genauso, die Lücke ist also kein Rückschritt aus 47-06. Bei vielen kleinen Team Foldern (je eine Seite) ist aber jeder Halt ein Halt an einer Grenze. Auf einer dauerhaft belebten Instanz könnten spätere Mounts dadurch lange nicht drankommen.
- **Warum nicht hier behoben:** Eine saubere Lösung braucht eine Store-Semantik "Zyklus begonnen", etwa eine Marke beim Start eines Mounts oder einen Zyklusbeginn in meta. Das liegt außerhalb der Dateien dieses Plans und verändert die Fälligkeitsregel. Owner-Entscheid nötig: Fix in 47-07 oder 47-08, oder bewusst wie 1.7.1.

## Docker

Kein Docker-Fenster in diesem Plan.

## Known Stubs

`checked=0` in der Mount-Zeile ist absichtlich fest. Der Zähler der Gegenprobe entsteht in 47-07 (laut Plan und Vertrag aus 47-01).

## Threat Flags

Keine neue Angriffsfläche. T-47-14: Die Mount-Zeile enthält nur Zähler und die beiden Mount-IDs. Das belegen `test_no_line_of_the_round_carries_a_file_id` (Datei-IDs 900001 ff. und Pfade fehlen im Log, Zeile vorhanden) und der Log-Grep-Test. T-47-15: Verwerfen je Paar bei vollständiger Liste, Fälligkeit nur über reconcile_mounts, Tests mit Positivkontrolle (Sabotage 1).

## Requirements

IDX-13 und PRUEF-07 sind nicht als erledigt markiert. Für IDX-13 fehlt der Beleg der Abweichung auf geteilten Storages (xfail bis 47-07), PRUEF-07 hat spätere Teile.

## TDD Gate Compliance

RED `test(47-06): ...` f4f22917, danach GREEN `feat(47-06): ...` 63f22e4e. Kein REFACTOR-Commit.

## Self-Check: PASSED

- FOUND: backend/tests/test_reconcile_mount_bookmarks.py
- FOUND: backend/src/findling/worker/reconcile.py enthält "reconcile mount done"
- FOUND: f4f22917, 63f22e4e
