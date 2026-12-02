---
phase: 47-findling-1-7-2
plan: 01
subsystem: backend/reconcile (Tests), Planung
tags: [issue-64, tdd, red, reconcile, team-folders]
requires: []
provides:
  - "Roter Python-Nachweis #64, Fälle 1 bis 12 (14 Testfunktionen)"
  - "Freigabeprotokoll 47-FREIGABEN.md"
  - "Verträge für 47-02/47-06/47-07/47-08: Logzeile 'reconcile mount done, storage=%d root=%d seen=%d unchanged=%d stale=%d missing=%d checked=%d', Tabelle reconcile_mounts, Feld MountResult.discarded_storages (frozenset[int])"
affects: [47-02, 47-06, 47-07, 47-08]
tech-stack:
  added: []
  patterns: ["Fake-FileList mit Dateimenge je (storage, root) statt gescripteter Seitenliste", "neue Namen nur über sqlite_master, caplog und cast(Any) angesprochen, damit die Datei gegen v1.7.1 importierbar bleibt"]
key-files:
  created:
    - .planning/phases/47-findling-1-7-2/47-FREIGABEN.md
    - backend/tests/test_reconcile_shared_storage.py
  modified: []
decisions:
  - "47-01: MountResult.discarded_storages ist als frozenset[int] festgeschrieben (Vertrag für 47-07/E-47-11); nicht lesbare Storage-ID = Feld leer bzw. weggelassen"
  - "47-01: zusätzlicher Test test_every_walked_mount_writes_its_counter_line auf einem Einzel-Storage, damit die unchanged-Erwartung unabhängig von der Lösch-Assertion von Fall 1 rot belegt ist"
metrics:
  duration: "ca. 35 min"
  completed: 2026-12-02
  tasks: 2
  files: 2
---

# Phase 47 Plan 01: Roter Nachweis #64 und Freigabeprotokoll Summary

Roter Python-Test für die Team-Folder-Schleife auf einem Storage (#64) mit eigenem Fake je (storage, root), am Stand v1.7.1 im git worktree 12 rot und 2 grün (Positivkontrollen), dazu das Freigabeprotokoll der Phase 47.

## Tasks

| Task | Name | Commit | Dateien |
|------|------|--------|---------|
| 1 | Freigabeprotokoll 47-FREIGABEN.md | 9696267a | .planning/phases/47-findling-1-7-2/47-FREIGABEN.md |
| 2 | Roter Test (RED) | 2328f4f6 | backend/tests/test_reconcile_shared_storage.py |

Beide Commits als street1983nk <k.cherif@outlook.de>, ohne KI-/Session-Zeilen, ohne closes/fixes/resolves.

## Rot-Nachweis

### Lauf am Stand v1.7.1 (git worktree, Tag v1.7.1 = a3c94c16)

Aufbau: `git worktree add <scratchpad>/findling-v171 v1.7.1`, Testdatei hineinkopiert, kein `uv sync` nötig (backend/ ist zwischen v1.7.1 und HEAD byte-gleich, `git diff --stat v1.7.1 HEAD -- backend/` leer, also auch pyproject und uv.lock). Lauf mit dem Interpreter der Repo-venv und `PYTHONPATH=<worktree>/backend/src`; ein Hilfsskript belegt in der Ausgabe, dass `findling` aus dem worktree geladen wurde. Danach Testdatei aus dem worktree gelöscht und `git worktree remove` (ohne --force).

Datei: `C:/Users/Student/AppData/Local/Temp/claude/f797e4cbc4775e2e/1c324769-44e5-4ce3-b3c6-d6b1dab6704f/scratchpad/red-v171.txt` (wörtlich, gekürzt nur um Tracebacks):

```
tree a3c94c16  (HEAD, tag: v1.7.1)
findling from C:\Users\Student\AppData\Local\Temp\claude\...\scratchpad\findling-v171\backend\src\findling\worker\reconcile.py
collected 14 items
PASSED tests/test_reconcile_shared_storage.py::test_a_single_storage_with_one_mount_deletes_like_before
PASSED tests/test_reconcile_shared_storage.py::test_the_bookmark_statement_of_171_still_runs_after_the_upgrade
FAILED tests/test_reconcile_shared_storage.py::test_ten_team_folders_on_one_storage_produce_no_delete_job
FAILED tests/test_reconcile_shared_storage.py::test_every_walked_mount_writes_its_counter_line
FAILED tests/test_reconcile_shared_storage.py::test_the_bookmark_belongs_to_the_mount_and_not_to_the_storage
FAILED tests/test_reconcile_shared_storage.py::test_a_real_deletion_in_one_team_folder_is_one_delete_job
FAILED tests/test_reconcile_shared_storage.py::test_a_file_moved_between_team_folders_is_no_deletion
FAILED tests/test_reconcile_shared_storage.py::test_a_deleted_file_under_an_unlisted_root_is_still_deleted_once
FAILED tests/test_reconcile_shared_storage.py::test_no_answer_about_document_keys_deletes_nothing_and_keeps_the_bookmark
FAILED tests/test_reconcile_shared_storage.py::test_a_living_row_with_many_attempts_is_left_alone
FAILED tests/test_reconcile_shared_storage.py::test_opening_a_171_database_adds_reconcile_mounts_and_keeps_the_old_row
FAILED tests/test_reconcile_shared_storage.py::test_a_discarded_entry_of_a_shared_storage_blocks_its_deletions_only
FAILED tests/test_reconcile_shared_storage.py::test_a_discarded_entry_without_a_readable_storage_behaves_like_171
FAILED tests/test_reconcile_shared_storage.py::test_the_second_cycle_on_a_quiet_instance_finds_nothing
======================== 12 failed, 2 passed in 0.66s =========================
exit=1
```

"collected 14 items" = Zahl der Testfunktionen (14): die Datei importiert gegen v1.7.1 ohne fehlende Namen.

### Lauf am HEAD (backend/, nach dem Commit 2328f4f6 identisch)

Datei: `C:/Users/Student/AppData/Local/Temp/claude/f797e4cbc4775e2e/1c324769-44e5-4ce3-b3c6-d6b1dab6704f/scratchpad/red-head.txt`, Plan-Verify zusätzlich in `.../scratchpad/pytest-47-01.txt` (ebenfalls `12 failed, 2 passed`, `exit=1`):

```
FAILED tests/test_reconcile_shared_storage.py::test_ten_team_folders_on_one_storage_produce_no_delete_job
FAILED tests/test_reconcile_shared_storage.py::test_every_walked_mount_writes_its_counter_line
FAILED tests/test_reconcile_shared_storage.py::test_the_bookmark_belongs_to_the_mount_and_not_to_the_storage
FAILED tests/test_reconcile_shared_storage.py::test_a_real_deletion_in_one_team_folder_is_one_delete_job
FAILED tests/test_reconcile_shared_storage.py::test_a_file_moved_between_team_folders_is_no_deletion
FAILED tests/test_reconcile_shared_storage.py::test_a_deleted_file_under_an_unlisted_root_is_still_deleted_once
FAILED tests/test_reconcile_shared_storage.py::test_no_answer_about_document_keys_deletes_nothing_and_keeps_the_bookmark
FAILED tests/test_reconcile_shared_storage.py::test_a_living_row_with_many_attempts_is_left_alone
FAILED tests/test_reconcile_shared_storage.py::test_opening_a_171_database_adds_reconcile_mounts_and_keeps_the_old_row
FAILED tests/test_reconcile_shared_storage.py::test_a_discarded_entry_of_a_shared_storage_blocks_its_deletions_only
FAILED tests/test_reconcile_shared_storage.py::test_a_discarded_entry_without_a_readable_storage_behaves_like_171
FAILED tests/test_reconcile_shared_storage.py::test_the_second_cycle_on_a_quiet_instance_finds_nothing
12 failed, 2 passed in 0.60s
exit=1
```

### Tabelle je Fall

| Fall | Test | v1.7.1 | HEAD | Grund (Assertion-Text aus red-v171.txt) |
|------|------|--------|------|------------------------------------------|
| 1 | test_ten_team_folders_on_one_storage_produce_no_delete_job | rot | rot | `AssertionError: files of other team folders were read as deleted`, `assert [10010, 10020...0, 10060, ...] == []`: Lösch-Aufträge für Dateien der anderen Mounts auf der letzten Seite |
| 1 (unchanged) | test_every_walked_mount_writes_its_counter_line | rot | rot | `AssertionError: no mount line: []`: Zeile "reconcile mount done" fehlt; auf Einzel-Storage, also ohne Lösch-Fehler davor |
| 2 | test_the_bookmark_belongs_to_the_mount_and_not_to_the_storage | rot | rot | `AssertionError: root 101 resumed at 10140, a bookmark of another mount`: geteiltes Lesezeichen, Mount 101 überspringt seine Dateien bis 10140 |
| 3 | test_a_real_deletion_in_one_team_folder_is_one_delete_job | rot | rot | `assert [10010, 10020...0, 10050, ...] == [10031]`: die echte Löschung steht in der Liste, dazu Fremd-Löschungen (laut Plan an v1.7.1 zulässig rot) |
| 4 | test_a_file_moved_between_team_folders_is_no_deletion | rot | rot | `assert [10010, 10020...0, 10060, ...] == []`: Fremd-Löschungen |
| 5 | test_a_deleted_file_under_an_unlisted_root_is_still_deleted_once | rot | rot | `AssertionError: a pure root filter would keep this file forever`, `assert [10010, 10020...0, 10055, ...] == [10055]`: 10055 wird gelöscht, aber neben Fremd-Löschungen und mehrfach |
| 6 | test_no_answer_about_document_keys_deletes_nothing_and_keeps_the_bookmark | rot | rot | `assert [10001, 10010...0, 10050, ...] == []`: 1.7.1 fragt doc_keys nie und löscht ohne Gegenprobe |
| 7 | test_a_single_storage_with_one_mount_deletes_like_before | **grün** | **grün** | Positivkontrolle: genau ein KIND_DELETE [70004], doc_keys-Zähler 0; belegt, dass der Fake echte Löschungen sichtbar macht |
| 8 | test_a_living_row_with_many_attempts_is_left_alone | rot | rot | `AssertionError: a living, unchanged row became a job`, `assert [([10010, 100...delete'), ...] == []`: Zeile selbst bleibt indexed mit attempts 1290 (Assertions davor grün), aber die Runde erzeugt Aufträge |
| 9 | test_opening_a_171_database_adds_reconcile_mounts_and_keeps_the_old_row | rot | rot | `AssertionError: assert 'reconcile_mounts' in {'acl', 'file_errors', 'files', 'meta', 'mounts', 'reconcile', ...}`: Tabelle fehlt |
| 10 | test_the_bookmark_statement_of_171_still_runs_after_the_upgrade | **grün** | **grün** | Downgrade-Probe; Wächter, der am Kandidaten grün bleiben muss |
| 11a | test_a_discarded_entry_of_a_shared_storage_blocks_its_deletions_only | rot | rot | `TypeError: MountResult.__init__() got an unexpected keyword argument 'discarded_storages'`: der einzige zulässige Nicht-Assertion-Rotgrund (neues Feld, im Plan vorgesehen) |
| 11b | test_a_discarded_entry_without_a_readable_storage_behaves_like_171 | rot | rot | `assert [10000, 10001...0, 10110, ...] == [10001, 70003]`: Fremd-Löschungen auf dem geteilten Storage; Variante ohne das neue Feld, also Assertion-Rot |
| 12 | test_the_second_cycle_on_a_quiet_instance_finds_nothing | rot | rot | `AssertionError: assert 270 == 0` bei `second.missing`: zweite Runde findet erneut 270 = 10 Mounts x 27 fremde Dateien, die Schleife aus #64 |

Kein Fall scheitert an Import oder Fixture. HEAD und v1.7.1 sind im backend/ identisch, deshalb sind beide Spalten gleich; das ist erwartet (Phase 47 hat bis hierher nur Planung geändert).

## Gates (B3)

Alle in backend/, Ausgaben im Scratchpad:
- `ruff check .`: `All checks passed!`, exit=0 (`47-01-ruff.txt`)
- `ruff format --check .`: `264 files already formatted`, exit=0 (`47-01-fmt.txt`)
- `PYRIGHT_PYTHON_FORCE_VERSION=latest pyright`: `0 errors, 0 warnings, 0 informations`, exit=0 (`47-01-pyright.txt`)
- `vulture`: keine Ausgabe, exit=0 (`47-01-vulture.txt`)
- Nur der neue Test lief, seriell, kein Gesamtlauf. Kein Docker in diesem Plan (kein Fenster geöffnet).

## Verträge für die Folgepläne

- Logzeile (47-06): `reconcile mount done, storage=%d root=%d seen=%d unchanged=%d stale=%d missing=%d checked=%d`, je abgeschlossenem Mount, Logger `findling.worker.reconcile`, Level INFO; `root` ist im Test gleich root_id und overridden_root, `checked` wird nur als Zahl geprüft.
- Tabelle `reconcile_mounts` (47-02/47-08), alte Tabelle `reconcile` und ihr v1.7.1-Upsert bleiben lauffähig.
- `MountResult.discarded_storages` (47-07): im Test als `frozenset({3})` übergeben; weggelassen bedeutet "Storage-ID nicht lesbar".
- Fall 2: am Kandidaten darf ein fertiger Mount in der Folgerunde entweder bei after=0 beginnen oder gar nicht gefragt werden; der unterbrochene Mount muss genau bei seinem letzten upto fortsetzen.
- Fall 5 verlangt genau einen KIND_DELETE für die Datei unter der nicht gelisteten Wurzel, auch wenn alle zehn Mounts sie als Kandidat sehen könnten (Deduplizierung innerhalb der Runde nötig).
- Fall 12 rückt die Uhr um 49 h vor, damit die zweite Runde nach einem fertigen Zyklus fällig ist.

## Deviations from Plan

### Auto-fixed / Ergänzungen

**1. [Rule 2 - Nachweisschärfe] Zusätzlicher Test für die unchanged-Zeile**
- **Found during:** Task 2, erster Lauf
- **Issue:** In Fall 1 scheitert v1.7.1 schon an der Lösch-Assertion; die Erwartung "Zeile reconcile mount done mit unchanged" war dadurch verdeckt und nicht eigenständig als rot belegt, obwohl der Plan sie als eigenen Rotgrund nennt.
- **Fix:** `test_every_walked_mount_writes_its_counter_line` auf Einzel-Storage 7 (dort ist 1.7.1 sonst korrekt), rot nur wegen der fehlenden Zeile.
- **Commit:** 2328f4f6

**2. [Rule 3 - Ablauf] Kein `uv sync` im worktree**
- **Issue/Begründung:** backend/ ist zwischen v1.7.1 und HEAD byte-gleich (inklusive Abhängigkeiten); statt einer zweiten venv lief der Interpreter der Repo-venv mit `PYTHONPATH` auf den worktree-Quellstand. Der Importpfad steht in red-v171.txt als Beleg.

**3. Fall 11 als zwei Testfunktionen** (11a mit lesbarer Storage-ID über das neue Feld, 11b ohne das Feld). 11b ist dadurch an v1.7.1 ein echter Assertion-Rotgrund statt eines zweiten TypeError.

Sonst wie geplant.

## Known Stubs

Keine.

## TDD Gate Compliance

RED-Commit `test(47-01): ...` (2328f4f6) liegt vor; GREEN folgt planmäßig in 47-02, 47-06, 47-07, 47-08. Kein Push mit RED ohne GREEN (B3).

## Self-Check: PASSED

- FOUND: .planning/phases/47-findling-1-7-2/47-FREIGABEN.md
- FOUND: backend/tests/test_reconcile_shared_storage.py
- FOUND: 9696267a, 2328f4f6
