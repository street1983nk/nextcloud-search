---
phase: 47-findling-1-7-2
plan: 03
subsystem: php (ScanStatsService, StorageCrawlJob, Migration, AdminViewService)
tags: [issue-64, tdd, coverage, scan-stats, migration, downgrade, E-47-04, E-47-10]
requires:
  - "47-01: roter Nachweis der Schleife, Vertrag 'neue Tabelle neben der alten, alte bleibt für den Downgrade lauffähig'"
provides:
  - "Tabelle findling_scan_mounts (PRIMARY KEY storage_id, root_id, Name findling_sm_id), additiv per Version001702Date20261203000000"
  - "ScanStatsService: beginMount(storageId, rootId), add(storageId, rootId, ...6 Zähler, cursor), finishMount(storageId, rootId, cursor), replaceMount(storageId, rootId, counters, cursor), forMount(storageId, rootId)"
  - "ScanStatsService::totals(ids, groups = [], mountRoots = []), groupParts(ids, groups, refused, mountRoots = []), static countingRoots(mounts, rootPath)"
  - "ScanStatsService::MOUNT_TABLE_NAME = 'findling_scan_mounts'; TABLE_NAME bleibt 'findling_scan_stats' (alte Tabelle, nur gelesen)"
  - "StorageService::knownRootPath(storageId, rootId): ?string"
affects: [47-10, 47-11, 47-15]
tech-stack:
  added: []
  patterns: ["neue Tabelle je Mount neben der alten statt Schlüsselumbau (downgrade-sicher)", "Rückfall je Storage auf die alte Zeile, bis jeder gelistete Mount fertig gezählt ist", "Überlappung: innere Wurzel fällt aus dem Nenner, unbekannter Pfad nimmt nie etwas weg"]
key-files:
  created:
    - php/lib/Migration/Version001702Date20261203000000.php
    - php/tests/Unit/Version001702Date20261203000000Test.php
    - php/tests/Unit/AdminViewServiceMountRootsTest.php
  modified:
    - php/lib/Service/ScanStatsService.php
    - php/lib/BackgroundJobs/StorageCrawlJob.php
    - php/lib/BackgroundJobs/ScanRecountJob.php
    - php/lib/Service/PurgeService.php
    - php/lib/Service/AdminViewService.php
    - php/lib/Service/StorageService.php
    - php/tests/Unit/ScanStatsServiceTest.php
    - php/tests/Unit/StorageCrawlJobTest.php
    - php/tests/Unit/MigrationSelfContainedTest.php
decisions:
  - "47-03: Zähler je (storage_id, root_id) in neuer Tabelle findling_scan_mounts; findling_scan_stats wird von 1.7.2 nie geschrieben"
  - "47-03: Rückfall (E-47-10) je Storage: alte Zeile, solange nicht jeder gelistete Mount eine Zeile mit finished_at hat; ohne alte Zeile zählt der laufende Stand"
  - "47-03: TABLE_NAME bleibt die alte Tabelle, neue Konstante MOUNT_TABLE_NAME (Version001603Date20261108000000Test:142 bindet TABLE_NAME an 'findling_scan_stats')"
  - "47-03: Mount-Liste aus dem Aufrufer (AdminViewService::overview, dieselbe getMounts-Liste), nicht aus einem zweiten getMounts in ScanStatsService"
  - "47-03: Überlappende Mounts sind nach Code-Lage möglich (Local-Adminmount auf das Datenverzeichnis teilt die Storage-ID des Root-Jails); innere Wurzel zählt nicht"
metrics:
  duration: "ca. 75 min"
  completed: 2026-12-02
  tasks: 2
  files: 12
---

# Phase 47 Plan 03: Abdeckungs-Zähler je Mount Summary

Die Zähler der Abdeckung liegen jetzt je (storage_id, root_id) in der neuen Tabelle findling_scan_mounts. Zehn Team Folders auf einem Storage ergeben so die Summe der zehn statt der Zahl des zuletzt gezählten Ordners. Bis jeder gelistete Mount eines Storage einmal fertig gezählt ist, zeigt die Seite die Zahl aus findling_scan_stats (E-47-10). Ein Downgrade auf 1.7.1 liest und schreibt die alte Tabelle unverändert weiter.

## Tasks

| Task | Name | Commit | Dateien |
|------|------|--------|---------|
| 1 | RED: Zähler je Mount, Rückfall, Downgrade, Überlappung, Aufrufer im Job | 58ccc96f | ScanStatsServiceTest.php, StorageCrawlJobTest.php |
| 2 | GREEN: Migration, ScanStatsService, StorageCrawlJob, PurgeService, Verdrahtung der Seite | 21ef0bfd | 12 Dateien (siehe key-files) |

Beide Commits sind als street1983nk <k.cherif@outlook.de> angelegt, ohne KI- oder Session-Zeilen und ohne closes/fixes/resolves. Es gab keinen Push und keinen Tag.

## API (Namen festgehalten)

- `beginMount(int $storageId, int $rootId)`
- `add(int $storageId, int $rootId, int $filesSeen, int $bytesSeen, int $ocrCandidates, int $pdfSeen, int $overCap, int $excluded, int $cursorFileId)`
- `finishMount(int $storageId, int $rootId, int $cursorFileId)`
- `replaceMount(int $storageId, int $rootId, array $counters, int $cursorFileId)`
- `forMount(int $storageId, int $rootId): ?array` (mit Schlüssel `rootId`)
- `totals(array $ids, array $groups = [], array $mountRoots = [])`, `groupParts(array $ids, array $groups, array $refused, array $mountRoots = [])`
- `static countingRoots(iterable $mounts, \Closure $rootPath): array<int, list<int>>`

Die alten Namen (beginStorage, finishStorage, replaceStorage, forStorage) sind entfallen. Es gibt keine Aliase.

StorageCrawlJob übergibt `$rootId` (Argument `root_id`, die Wurzel des Mounts, nicht `overridden_root`) an allen fünf Stellen: beginMount Z. 387, addBand/add Z. 476, 497 und 687, finishMount Z. 538, forMount Z. 582, replaceMount Z. 609.

## Rückfall-Regel (E-47-10), Weg der Mount-Liste

`AdminViewService::overview()` sammelt die Mounts aus dem einen bestehenden `getMounts()`-Aufruf. Daraus bildet `ScanStatsService::countingRoots()` die Wurzeln je Storage. Diese Wurzeln gehen an `totals()` und über `perDocumentFiguresFor()` an `groupParts()`. Ein zweites `getMounts()` gibt es nicht, und der Konstruktor von ScanStatsService bleibt unverändert. Je Storage gilt in `rowsOf()`:

- Hat jeder gelistete Mount eine Zeile mit finished_at, gilt die Summe der gelisteten Mount-Zeilen. mountsTotal zählt die gelisteten Mounts, mountsFinished die fertigen.
- Hat der Storage keine alte Zeile (frische Installation, neuer Mount), gilt der laufende Stand als Untergrenze.
- Sonst gilt die alte Zeile aus findling_scan_stats.
- Zeilen nicht gelisteter Wurzeln zählen nicht (Regel von #25, jetzt je Mount).
- Ohne Wurzeln vom Aufrufer gilt nur die alte Tabelle, also genau die Zahl von 1.7.1.

## Neuzählung nach dem Update ohne Handgriff

`Version001702Date20261203000000::postSchemaChange` folgt dem Muster von Version001500. `scan_stale_since` wird nur beim Wechsel von 0 gesetzt, `scan_recounted_at` wird vergessen. Der Test `testTheNewTableIsRecountedWithoutAnybodyDoingAnything` belegt die Kette:

1. Positivkontrolle: Ohne Migration ist eine Stunde nach der letzten Runde keine Neuzählung fällig.
2. Nach der Migration ist `scanRecountDue` wahr.
3. Der echte ScanRecountJob plant je Mount eine Recount-Kette (`[1,11]`, `[1,12]`, mode recount).
4. `replaceMount` legt für einen Mount ohne Zeile eine fertige Zeile an (`testARecountOfAMountWithoutARowInsertsAFinishedRowOfItsOwn`).

## Überlappung (T-47-07)

Entschieden mit Test. `getMounts()` stammt aus `FileAccess::getDistinctMounts` (nextcloud/server stable35, lib/private/Files/Cache/FileAccess.php:200-258, distinct über root_id, storage_id und mount_provider_class). Dort hält nichts zwei Mounts eines Storage auseinander. Ein Admin-Mount vom Typ Local auf das Datenverzeichnis hat dieselbe Storage-ID `local::<datadir>/` wie der Root-Jail von groupfolders, seine Wurzel enthält also jeden Team Folder.

`countingRoots()` behandelt diesen Fall so:

- Eine innere Wurzel fällt weg, wenn der Pfad einer anderen Wurzel leer ist (Storage-Wurzel) oder als Präfix plus `/` vor ihrem Pfad steht.
- `__groupfolders/1` gegen `__groupfolders/10` gilt nicht als Überlappung.
- Ein unbekannter Pfad (null) wird nie entfernt und nimmt nie etwas weg.
- Pfade werden nur für Storages mit mindestens zwei Wurzeln abgefragt.

Dafür gibt es die neue Methode `StorageService::knownRootPath`. `mountRootPath` taugt hier nicht, weil es für unbekannt '' liefert und '' die Storage-Wurzel bedeutet. Belegt ist die Überlappung nur nach Code-Lage, an einer echten Instanz nicht.

## Migration

Die Migration ist additiv: `hasTable`-Wächter, 11 Spalten, PRIMARY KEY (storage_id, root_id) mit dem Namen `findling_sm_id`. Die alte Tabelle wird nicht einmal genannt, der Test sichert `assertNotContains(TABLE_NAME, tablesNamed)`. Ein Umbau des Primärschlüssels unterbleibt bewusst: Er wäre ein Drop und Create unter Doctrine in drei Dialekten, und 1.7.1 braucht den alten Schlüssel für sein Upsert. Die Migration nennt keine Klasse der App (MigrationSelfContainedTest grün, die Datei steht jetzt in der Positivkontrolle). Ein Literal-Test prüft APP_ID, MOUNT_TABLE, STALE_KEY und RECOUNTED_AT_KEY gegen die Konstanten. Der Lauf auf MariaDB und PostgreSQL folgt in der CI-Matrix (47-11).

## RED (Task 1)

Freier Speicher vor Docker-Fenster 1: 6 888 284 KiB (Start 10:34 UTC).

`C:/Users/Student/AppData/Local/Temp/claude/f797e4cbc4775e2e/1c324769-44e5-4ce3-b3c6-d6b1dab6704f/scratchpad/phpunit-47-03-red.txt`:
```
Tests: 62, Assertions: 294, Errors: 18, Failures: 3.
exit=2
```
Gründe: 16 mal `Call to undefined method ScanStatsService::beginMount()`, 2 mal `countingRoots()`. In StorageCrawlJobTest 3 Failures `statement 0` mit falscher Tabelle (findling_scan_stats statt findling_scan_mounts). php-cs-fixer beim RED-Commit grün (`47-03-red-cs.txt`, exit=0). Die Bibliothek war unverändert.

Gegenprobe an v1.7.1 (B8): ein Worktree auf v1.7.1 im Scratchpad, danach entfernt. Dort lief die Datei `ScanStatsV171ProofTest.php`. Sie enthält das In-Memory-Datenbank-Double des Kandidaten-Tests, wörtlich kopiert, und dazu zwei Testmethoden. Diese nutzen die Namen von 1.7.1 (beginStorage, add und finishStorage ohne Wurzel, totals ohne Wurzeln), weil die neuen Namen dort nicht existieren. Datei `.../scratchpad/phpunit-47-03-red-v171.txt`:
```
1) ...::testTwoChainsOnOneStorageAddUp
the denominator of storage 1 is the sum of its two mounts
Failed asserting that 20 is identical to 50.
Tests: 2, Assertions: 15, Failures: 1.
exit=1
```
Rot fiel der Kerntest aus dem erwarteten Grund: Die Summe ist 20, die Zahl des zuletzt gezählten Ordners. Die Positivkontrolle Einzelstorage war grün.

## GREEN (Task 2)

Freier Speicher vor Docker-Fenster 2: 5 471 948 KiB (10:46:57 UTC). Ende des Fensters 11:04 UTC per `docker desktop stop`, danach 5 656 148 KiB frei. Hinweis: Der Versuch um 10:46, Docker per `Stop-Process` und `wsl --shutdown` zu beenden, hat Docker nicht wirklich gestoppt. Fenster 1 und 2 waren also ein durchgehendes Fenster von 10:34 bis 11:04 UTC. Die Messung von 5,47 GiB fiel bei laufendem Docker und lag über 4 GiB. Alle Docker-Läufe liefen seriell.

- `.../scratchpad/phpunit-47-03.txt` (voller Lauf): `OK (1483 tests, 9414 assertions)`, `1483 tests executed, floor 28`, `exit=0`
- `.../scratchpad/47-03-gates.txt` (`php_gates_docker.sh all`): psalm taint grün gegen ocp v33.0.9, v34.0.6 und v35.0.3. php-cs-fixer war rot wegen eines ungenutzten `use Closure;` im neuen Migrationstest, exit=1. Der Lauf brach vor dem Workflow-Teil ab; Workflows wurden nicht geändert.
- `.../scratchpad/47-03-gates-cs.txt` nach dem Entfernen des Imports: `php cs gate: 0 violations, probe seen`, `exit=0`
- `.../scratchpad/phpunit-47-03-migration.txt` nach dieser Korrektur: `OK (25 tests, 94 assertions)`, `exit=0`

Positivkontrollen (B8) in `.../scratchpad/47-03-positive-controls.txt`. Die Sabotage lief jeweils im Code, gefiltert auf ScanStatsServiceTest und AdminViewServiceMountRootsTest; danach wurde die Datei aus der Sicherung zurückgeholt und per `cmp` geprüft:

| Sabotage | Ergebnis |
|---|---|
| A: kein Rückfall auf die alte Zeile (E-47-10) | 5 Failures (4 Rückfall-Tests, 1 Verdrahtung), exit=1 |
| B: keine Überlappungsprüfung in countingRoots | 2 Failures (beide Überlappungstests), exit=1 |
| C: Seite fragt totals() ohne Wurzeln | 1 Failure (Summe der Mounts auf der Seite), exit=1 |

## Abweichungen vom Plan

**1. [Rule 3] Konstantenname:** `TABLE_NAME` bleibt `'findling_scan_stats'`, neu ist `MOUNT_TABLE_NAME`. Ein `LEGACY_TABLE_NAME` gibt es nicht. Grund: `Version001603Date20261108000000Test.php:142` hält `ScanStatsService::TABLE_NAME` gegen das Literal `findling_scan_stats`. Eine Umbenennung hätte diesen Bestandstest geändert. Inhaltlich stimmt es so, denn die Migration von 1.6.3 sucht ihr Signal in der alten Tabelle. Das Grep-Muster `LEGACY` aus key_links trifft deshalb nicht wörtlich; der Rückfall steht in `rowsOf()` und `legacyRowsOf()`.

**2. [Rule 3] Dateien außerhalb von files_modified:**
- AdminViewService: Die Wurzeln kommen aus der vorhandenen getMounts-Schleife und gehen an totals und groupParts. Der neue Parameter von perDocumentFiguresFor hat einen Standardwert, deshalb bleibt der Bestandstest AdminViewServiceTest:1520 unverändert.
- StorageService: neue Methode knownRootPath.
- ScanRecountJob: nur ein Kommentar.
- Neuer Test AdminViewServiceMountRootsTest.php für die Verdrahtung. Ohne ihn wäre die Seite ungetestet: Sabotage C fällt nur dort auf.

**3. [Rule 1] Fehler in eigenen Tests:** Das Datenbank-Double der RED-Fassung hatte zwei Fehler. `IFunctionBuilder::add` wurde falsch zerlegt (die Spalte stand an der Stelle des Deltas), und ein NULL-Parameter fiel über `??` auf den Platzhalternamen zurück. Beide fielen in der v1.7.1-Gegenprobe auf, wo auch die Positivkontrolle 0 statt 40 zeigte, und wurden vor dem RED-Commit behoben. Nach dem RED-Commit war eine eigene Erwartung falsch: die Schreibreihenfolge im Zwei-Ketten-Test, erst update ohne Treffer, dann insert. Ich habe sie im GREEN-Commit korrigiert; die Zusicherung prüft weiter, dass der Beginn in findling_scan_mounts landet. Eine Erwartung aus 47-01 oder 47-02 wurde nicht abgeschwächt.

**4. Übergangsfenster (Restrisiko, belegt nur durch Ablauf, nicht durch einen Test):** Eine Crawl-Kette, die über das Update läuft, schreibt ab dem Update eine Teilzeile (add ohne beginMount) und setzt am Ende finished_at. Sind dann alle gelisteten Mounts des Storage fertig, zeigt die Seite die Teilzahl. Das hält an, bis die Neuzählung läuft. ScanRecountJob startet erst, wenn keine StorageCrawlJob-Zeile mehr existiert; danach dauert es bis zum nächsten 15-Minuten-Lauf plus Walk. Die Migration hat die Neuzählung angefordert. Der Kommentar in `add()` nennt den Fall. Messbar wird das im Upgrade-Lauf von 47-10.

## Offene Befunde (Owner-Entscheid nötig, vor einem Push)

Die neue Tabelle hat Folgen außerhalb dieses Plans. Hier ist nichts geändert, weil der Plan diese Stellen nicht vorsieht und B-Regeln oder Owner-Regeln Bestandstests schützen:

1. **CI-Tabellenlisten:** `.github/workflows/deploy-harp.yml:2442` und `:3431` sowie `scripts/dev/aio_install_check.sh:939` erwarten genau `oc_findling_file_state oc_findling_queue oc_findling_scan_stats`. Mit 1.7.2 gibt es vier Tabellen, die Uninstall-Schritte 4 und 5 werden rot. `docs/uninstall.md:366-367` nennt die drei Tabellen.
2. **Abdeckungs-Beweis in CI:** `scripts/ci/coverage_truth.sh:364-379` liest den Nenner des Produkts aus `oc_findling_scan_stats`. Auf einer frischen 1.7.2-Instanz bleibt diese Tabelle leer, der erwartete Wert der Phase A stimmt dann nicht mehr. `scripts/ci/coverage_e2e.sh:499` verliert in seiner Ruhe-Signatur das Zähler-Signal. `docs/admin-page.md:53, 415` nennen nur die alte Tabelle.
3. **Baum-Hash-Pins in `backend/tests/test_measurement_scripts.py`** (Bestandstest). Lauf `.../scratchpad/pytest-47-03-php-gates.txt` mit 16 Python-Gates, die PHP lesen: `2 failed, 1435 passed, 114 skipped`, `exit=1`.
   - PHP-Pin: 47-03 fügt 3 Dateien hinzu (`assert 151 == 148`); der Hash muss nach dem Muster der Kommentarhistorie Z. 1600-1635 nachgezogen werden.
   - Python-Pin `PACKAGE_TREE_HASH_TODAY`: schon seit 47-02 rot (967e4c30, backend/src geändert). Er ist nicht durch 47-03 verursacht.
   - Die übrigen 14 Dateien sind grün, darunter test_uninstall_contract, test_readonly_gate, test_exclusion_path_space und test_phase43_audit.
4. `backend/tests/test_uninstall_contract.py:57` TABLE_LITERALS kennt `findling_scan_mounts` nicht. Der Test ist grün, aber der neue Name ist nicht gegen ein Literal in PurgeService geschützt.
5. `php/tests/Unit/StorageCrawlJobTest.php:335` hat noch einen veralteten Kommentar (`no beginStorage, no add, no finishStorage`) in einem Bestandstest. Er bleibt unverändert.

## Status-Dateien

- ROADMAP: 47-03 abgehakt (gsd-sdk roadmap.update-plan-progress).
- REQUIREMENTS: IDX-15 bleibt offen. gsd-sdk hatte es auf Complete gesetzt, ich habe das von Hand zurückgenommen, weil IDX-15 auch in 47-09 und 47-11 steht.
- STATE.md von Hand nachgetragen: Position, Metrik, Entscheidung, Blocker, Session. state.advance-plan meldete `Cannot parse Current Plan`, state.record-metric `phase, plan, and duration required`; add-decision, add-blocker und record-session schrieben nichts sichtbar.

## Threat Flags

Keine neue Angriffsfläche. Die neue Tabelle enthält nur Zahlen und IDs (T-04-19). Die Lesezugriffe auf oc_filecache (`knownRootPath`) laufen über IFileAccess, nur für Storages mit mehreren Mounts, und loggen nichts. Logzeilen enthalten weiterhin nur Zähler und Storage-IDs (B6).

## Self-Check: PASSED

- php/lib/Migration/Version001702Date20261203000000.php: FOUND
- php/tests/Unit/Version001702Date20261203000000Test.php: FOUND
- php/tests/Unit/AdminViewServiceMountRootsTest.php: FOUND
- Commit 58ccc96f: FOUND
- Commit 21ef0bfd: FOUND
