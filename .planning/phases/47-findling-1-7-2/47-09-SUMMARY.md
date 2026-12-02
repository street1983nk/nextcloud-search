---
phase: 47-findling-1-7-2
plan: 09
subsystem: Prüfliste IDX-15, backend/tests (Gate), docs/reconcile.md
tags: [issue-64, idx-15, audit, gate, docs, reconcile]
requires:
  - "47-02: reconcile_mounts, Wurzelfilter im Store, Abweichung IDX-13 (an die Prüfliste übergeben)"
  - "47-03, 47-03b: Zähler je Mount (findling_scan_mounts), Rückfall E-47-10, CI-Nachzug"
  - "47-06: Walk je Mount, Beleg 'nur unchanged' nach dem Update"
  - "47-07: Gegenprobe doc-keys, E-47-11 mit blocked=, checked="
  - "47-08: reoffer_stuck_1_7_2, reconcile_cycle_begun_at"
provides:
  - ".planning/phases/47-findling-1-7-2/47-PRUEFLISTE.md: 31 Zeilen (23 der Recherche neu nachgeprüft, 7 neu gefunden, 1 Abweichung IDX-13), keine kritische oder mittlere Stelle offen"
  - "backend/tests/test_storage_key_audit.py: Gate über repo.py (AST, auch inline), schema.sql und php/lib, Fingerabdruck (owner, rooted), Positivliste ACCEPTED mit Verweis auf die Prüfliste, 8 Selbsttests"
  - "docs/reconcile.md: Abschnitt 'Ein Lesezeichen je Mount (#64, 1.7.2)', Nachlauf und Protokoll nachgezogen"
affects: [47-11, 47-15, 47-23]
tech-stack:
  added: []
  patterns: ["Fingerabdruck (owner, rooted) statt reiner Name: eine Abfrage, die ihren Wurzelschlüssel verliert, macht den Gate rot", "veraltete Einträge der Positivliste sind ebenfalls rot"]
key-files:
  created:
    - .planning/phases/47-findling-1-7-2/47-PRUEFLISTE.md
    - backend/tests/test_storage_key_audit.py
  modified:
    - docs/reconcile.md
decisions:
  - "47-09: Der Gate prüft jedes String-Literal in repo.py (nicht nur Modulkonstanten), damit auch inline gebaute SQL wie clear_vanished erfasst ist"
  - "47-09: docs/reconcile.md ist deutsch, die Ergänzung deshalb deutsch mit Umlauten (Plan sagte 'englisch wie die bestehende Datei'; die Datei ist deutsch, Owner-Regel: Sprache der Datei beibehalten)"
  - "47-09: IDX-15 bleibt offen, weil 47-11 und 47-23 es ebenfalls führen"
metrics:
  duration: "ca. 60 min"
  completed: 2026-12-02
  tasks: 2
  files: 3
---

# Phase 47 Plan 09: Prüfliste IDX-15, Gate gegen ungeprüfte storage_id-Stellen, Doku Summary

Die Prüfliste aller nur nach storage_id geschlüsselten Stellen ist am Kandidaten neu erhoben (31 Zeilen, keine kritische oder mittlere Stelle offen). Ein statischer Gate hält sie geschlossen. docs/reconcile.md beschreibt den Abgleich je Mount.

## Commits

| Task | Commit | Inhalt |
|---|---|---|
| 1 | 226d8033 | docs(47-09): storage key audit of backend and companion |
| 2a | b1ae7db3 | test(47-09): gate against unchecked storage keyed queries |
| 2b | 96f506d6 | docs(47-09): reconcile per mount |

Alle als street1983nk <k.cherif@outlook.de>, ohne KI-, Session- oder Co-Author-Zeilen, ohne closes/fixes/resolves. Kein Push, kein Tag, kein Kommentar, kein Dispatch. Keine Datei gelöscht.

Scratchpad `S` = `C:/Users/Student/AppData/Local/Temp/claude/f797e4cbc4775e2e/1c324769-44e5-4ce3-b3c6-d6b1dab6704f/scratchpad`.

## Task 1: Prüfliste

Eigene Suche (B8): `S/47-09-grep-py.txt` (140 Treffer, exit=0) und `S/47-09-grep-php.txt` (369 Treffer, exit=0) vollständig gelesen, dazu Suchen, die der grep nicht trifft (Filecache-Spalte `fc.storage`, `ON CONFLICT(storage_id)`, Tabellen mit storage_id als Primärschlüssel, Tantivy-Feld, Ausfallregel des Pollers). Gegenprobe mit einem zweiten Verfahren: der AST-Scanner des Gates (`S/47-09-findings2.txt`, 31 Stellen, `exit=0`, Audit leer); jede seiner Stellen steht in einer Zeile.

Ergebnis:
- **Die 23 Stellen der Recherche** stehen unter derselben Nummer mit Zeilen des Kandidaten. Einstufungen unverändert. Behoben: #1 bis #6 (47-02, 47-06, 47-07), #11 (Muster C, 47-07), #13 (47-03/47-03b, Owner E-47-04). Unkritisch mit Begründung: #7 bis #10, #12, #14 bis #23. Erweitert: #6 (`_FORGET_MOUNT_RECONCILE_SQL`), #12 (status.py leaveOut), #18 (`deselected`, Überlappungsfall), #20 (`requeueAs`), #22 (`phpOnlyRows`, `heldWithoutVerdict`), #23 (`resolveHashed`).
- **Neu gefunden (#24 bis #30):** ScanStatsService `legacyRowsOf`/`mountRowsOf`/`bandRows`, SearchService `reduceIds`, Ausfallregel `GATEWAY_OUTAGE_MIN_STORAGES` des Pollers, Merker `reoffer_stuck_1_7_2`, Marke `reconcile_cycle_begun_at`, Tantivy-Feld `storage_id`, `Version001603::hasScanRow`. Mittel ist nur #28 (Ordnergrenze), behoben in 47-08; alle übrigen unkritisch mit Begründung.
- **#31 Abweichung IDX-13** (aus 47-02 übergeben): alte Lesezeichen nicht übernommen, Beleg `test_the_first_walk_after_the_upgrade_finds_only_unchanged_files` und die Variante auf drei Team Folders (47-06, seit 47-07 grün).
- **ScanStats (Stelle 13):** Stand aus 47-03 und 47-03b übernommen, mit Testnamen und dem Restrisiko Übergangsfenster (Messung in 47-10).

Verify des Plans: `ok`, 31 nummerierte Zeilen, keine Gedankenstriche.

Kein Stopp nötig: keine neu gefundene kritische oder mittlere Stelle ist offen. Zwei Hinweise ohne Handlungsbedarf, beide in der Prüfliste begründet: Ein ausgeschlossener Local-Admin-Mount auf das Datenverzeichnis teilt die Storage-ID des groupfolders-Root-Jails und bleibt dann gelistet (#18, Regel T-45-08 von 45-02, Fehlerrichtung "indexieren"). Die Ausfallregel des Pollers zählt Team Folder eines Storage als einen Storage (#26, Owner-Entscheid E-40-07-02, Fehlerrichtung "keine Eskalation", failed(gateway_error) wird wieder angeboten).

## Task 2: Gate und Doku

### Gate `backend/tests/test_storage_key_audit.py`

- **Quellen:** repo.py per AST (jedes String-Literal in Modulkonstanten und Methoden, f-Strings eingeschlossen, Docstrings ausgenommen), schema.sql (Tabellen mit `storage_id INTEGER PRIMARY KEY`), alle Dateien unter php/lib (`expr()->...('storage_id'` oder `'fc.storage'`, auch über einen Zeilenumbruch; `setPrimaryKey`/`addIndex` nur auf storage_id; Kommentarzeilen ausgenommen; benannt nach Datei und Methode).
- **Fingerabdruck** `Finding(owner, rooted)`: `rooted` sagt, ob dieselbe Abfrage (Python, Schema) oder Methode (PHP) root_id nennt. Ein Upsert-SET (`storage_id = excluded.storage_id`) zählt nicht.
- **Positivliste** `ACCEPTED`: 31 Einträge, jeder mit `"47-PRUEFLISTE #n"`. Rot wird der Gate bei einer neuen Stelle (Meldung nennt die Stelle und die Prüfliste) und bei einem Eintrag, der nichts mehr trifft.
- **Selbsttests im Gate (Positivkontrolle):** neue Konstante `_NEW_SQL` mit `WHERE storage_id = ?`, dieselbe Abfrage inline in einer Methode, Abfrage mit verlorenem Wurzelschlüssel (`_RECONCILE_CURSOR_SQL` wie 1.7.1), neue PHP-Prädikate (`eq('storage_id'` über zwei Zeilen, `in('fc.storage'`), PHP-Primärschlüssel nur auf storage_id, neue Tabelle nur nach storage_id, veralteter Eintrag; dazu eine saubere Probe (Docstring, Upsert-SET, Kommentar), die still bleiben muss.

**Gegenprobe am Stand v1.7.1 (B8)**, `S/47-09-v171-control.txt`, `exit=1`, 14 Meldungen: der Gate meldet an v1.7.1 genau die #64-Klasse, `ScanStatsService::beginStorage`, `add`, `finishStorage`, `replaceStorage`, `forStorage`, `rowsOf` und `_RECONCILE_CURSOR_SQL`/`_SET_RECONCILE_CURSOR_SQL` ohne Wurzel; dazu die in 1.7.2 neuen Einträge als fehlend. Quellen per `git archive v1.7.1 backend/src/findling/store php/lib` in `S/v171-src-4709` (ein `git worktree add` scheiterte an "Filename too long" unter docs/measurements; das halbe Verzeichnis entfernt, `git worktree prune`, Liste danach ohne Rest).

**Sabotagen des Gates**, `S/47-09-positive-controls.txt`, danach Rückkopie, `restored identical: True`:

| Sabotage | Ergebnis |
|---|---|
| A: Python-Scan meldet nichts | 6 failed, exit=1 |
| B: PHP-Scan meldet nichts | 4 failed, exit=1 |
| C: veraltete Einträge werden nicht gemeldet | 2 failed, exit=1 |
| D2: rooted immer wahr | 4 failed, exit=1 |

Ein erster Versuch D griff nicht (sed-Muster passte nicht, Lauf 11 passed, im Protokoll sichtbar); D2 ist dieselbe Sabotage mit passendem Muster.

### docs/reconcile.md

Die Datei ist deutsch; die Ergänzung ist deshalb deutsch mit Umlauten (siehe Abweichung 1). Neuer Abschnitt "Ein Lesezeichen je Mount (#64, 1.7.2)" mit: Ursache #64; Lesezeichen je Mount in `reconcile_mounts`, alte Tabelle bleibt für den Downgrade; alte Lesezeichen nicht übernommen (einmalige Wiederholung nur mit unchanged, Abweichung vom Wortlaut IDX-13); Meta-Schlüssel `reconcile_cycle_begun_at` (Ordnergrenze, 47-08); Wurzelfilter nur auf geteilten Speichern; Gegenprobe über doc-keys (Bänder, absent, unbeantwortet, fehlende Antwort); E-47-11 (nur der betroffene geteilte Speicher ohne Löschkandidaten, Einzelspeicher und nicht lesbare ID wie 1.7.1, Dauerfall, `blocked=`); Selbstheilung mit oberer Grenze und einmaligem Zweitangebot über `reoffer_stuck_1_7_2`. Nachgezogen: Schritt 2 des Ablaufs (`reconcile_mounts`), Schritt 2 des Nachlaufs (Paare, jede vollständige Liste), Abschnitt Protokoll (Mount-Zeile mit `unchanged` und `checked`, Rundenzeile mit `checked=` und `blocked=`, Zeilen des Zweitangebots). Keine Gedankenstriche (`grep` 0). Kein Test liest die Datei (nur ein Kommentar in integration.yml).

### Gates und Tests

- `S/47-09-ruff.txt`: `All checks passed!`, exit=0
- `S/47-09-fmt.txt`: `272 files already formatted`, exit=0
- `S/47-09-pyright.txt`: `0 errors, 0 warnings, 0 informations`, exit=0
- `S/47-09-vulture.txt`: leer, exit=0
- `S/pytest-47-09.txt` (Plan-Verify): `11 passed in 0.13s`, `exit=0`
- Erster Ruff-Lauf der Datei (`S/47-09-ruff-file.txt`, exit=1): E501, zwei S608 auf Textproben, ISC004; behoben durch zerlegte Proben und `"".join` statt `+` (die Proben sind Text für den Scanner, keine laufende SQL). Danach `S/47-09-ruff-file2.txt` exit=0.

Kein PHP-Code geändert, deshalb kein phpunit und kein Docker-Fenster. Bestandstests nicht geändert.

## Abweichungen vom Plan

**1. [CLAUDE.md/Owner-Regel] docs/reconcile.md deutsch statt englisch.** Der Plan nennt die Datei englisch; sie ist durchgehend deutsch. Owner-Regel: Sprache der Datei beibehalten, deutsche Prosa mit echten Umlauten.

**2. [Rule 2] Gate breiter als im Plan.** Statt nur Modulkonstanten prüft er jedes String-Literal in repo.py (sonst bliebe inline gebautes SQL wie `clear_vanished` unsichtbar), dazu schema.sql und alle PHP-Dateien statt nur der Dateien der Prüfliste. Der Fingerabdruck `rooted` ist dazugekommen, weil ein reiner Namensvergleich am Stand 1.7.1 die alte Cursor-Abfrage nicht gemeldet hätte (gleicher Name, ohne Wurzel).

**3. Zusätzlich zum Auftrag in der Doku:** `checked=` und die Mount-Zeile beschrieben, wie im Auftrag verlangt; dazu `reoffer_stuck_1_7_2` und `reconcile_cycle_begun_at`.

## Known Stubs

Keine.

## Threat Flags

Keine neue Angriffsfläche. T-47-23 ist umgesetzt: Gate mit Positivliste, Selbsttests und Gegenprobe an v1.7.1; Prüfliste neu erhoben statt abgeschrieben.

## Requirements

IDX-15: Prüfliste und Gate stehen, aber nicht als erledigt markiert, weil 47-11 und 47-23 IDX-15 ebenfalls führen.

## Self-Check: PASSED

- FOUND: .planning/phases/47-findling-1-7-2/47-PRUEFLISTE.md
- FOUND: backend/tests/test_storage_key_audit.py
- FOUND: docs/reconcile.md enthält reconcile_mounts, doc-keys, blocked=, checked=, reoffer_stuck_1_7_2, reconcile_cycle_begun_at
- FOUND: 226d8033, b1ae7db3, 96f506d6
