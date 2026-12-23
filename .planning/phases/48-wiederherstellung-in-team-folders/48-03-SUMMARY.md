---
phase: 48-wiederherstellung-in-team-folders
plan: "03"
subsystem: php-companion
tags: [restore, trashbin, subtree, background-job, exclusion, tdd]

requires:
  - phase: 48-wiederherstellung-in-team-folders
    provides: "48-02: QueueService::enqueueRestoredFile, der eine Restore-Weg der Einreihung"
provides:
  - "SubtreeExpandJob fragt vor dem Lauf und vor jedem Bandabschluss, wo sein Ordner sitzt: ein Loesch-Teilbaum eines lebenden, nicht ausgeschlossenen Ordners wird fallen gelassen oder zurueckgerollt, ein Restore-Teilbaum eines wieder weggeworfenen Ordners legt nichts an, die Raeumung eines Ausschlusses laeuft unveraendert (T-48-11)"
  - "Ein Band der Art content ruft enqueueRestoredFile mit echter Groesse: die Dateien eines wiederhergestellten Ordners schlagen ihre wartenden delete-Zeilen (D-05, IDX-19)"
  - "StorageService::pathOf(int, int): ?string ohne Zwischenspeicher als Nachschlag der Lebensfrage"
  - "test_exclusion_path_space.py haelt den Teilbaum-Job als sechste Aufrufstelle des einen Pfadraums (saubere und zwei gebrochene Textproben)"
  - "Isolationsbeleg je Dialekt: READ COMMITTED plus wartendes insertIgnoreConflict, kein Restrisiko"
affects: [48-06, 48-07, 48-08, docs-reconcile]

actuals:
  tokens: 11762
  tasks: 2
  commits: 1
plan_head_before: 54e5942e703c0932b4df5aa76a103a2fe4af3c31
plan_head_after: 8e0f805d307b226fb5488064c7cf8508e3c00fed

tech-stack:
  added: []
  patterns:
    - "Lebensfrage eines Jobs ueber pathOf (ohne Cache) und mountRelativePathInStorage auf dem einen Pfadraum; drei Zustaende weg, lebend, lebend-und-ausgeschlossen"
    - "Zweiter Nachschlag vor jedem Bandabschluss mit rollBack statt commit; $inBand-Flag verhindert das doppelte rollBack im catch"

key-files:
  created: []
  modified:
    - php/lib/BackgroundJobs/SubtreeExpandJob.php
    - php/lib/Service/StorageService.php
    - php/tests/Unit/SubtreeExpandJobTest.php
    - php/tests/Unit/StorageServiceTest.php
    - backend/tests/test_exclusion_path_space.py
    - backend/tests/test_measurement_scripts.py

key-decisions:
  - "Entscheidung je Lauf UND je Band nach der Tabelle aus dem Plan-Kontext: delete faellt nur bei lebend-und-nicht-ausgeschlossen, content nur bei weg, acl antwortet ohne Nachschlag"
  - "Der Nachschlag vor dem Bandabschluss steht VOR forgetVerdictsOfABand, damit ein zurueckgerolltes Band kein Urteil anfasst; forgetVerdictsOfABand bleibt in der Transaktion"
  - "requirements-completed bleibt leer: IDX-19 ist auf Job-Ebene belegt, die Messung an der Instanz liefern 48-06/48-08 (ready-ids: beide IDs noch durch Geschwisterplaene blockiert)"

patterns-established:
  - "Wer einen Teilbaum entwertet, fragt isExcluded auf genau dem Pfad aus mountRelativePathInStorage; der Waechter macht jede andere Bauart rot"

requirements-completed: []

coverage:
  - id: D1
    description: "D-05/IDX-19 Ordnerfall: ein Loesch-Teilbaum (auch ein Nachfolger mit Cursor 250) legt auf einem lebenden Ordner nichts mehr an und plant keinen Nachfolger; ein Restore-Teilbaum hebt jeden Nachkommen ueber enqueueRestoredFile mit echter Groesse; Randgroessen 0, 1, 250, 251 Nachkommen"
    requirement: "IDX-19"
    verification:
      - kind: unit
        ref: "php/tests/Unit/SubtreeExpandJobTest.php (21 Tests; rot: /c/Users/Student/AppData/Local/Temp/findling-p48/48-03-red.txt exit=1 mit genau den 10 Fallenlassen/Restore-Faellen, 11 Kontrollen gruen, kein ArgumentCountError; gruen: 48-03-green-subtree.txt exit=0)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Rennen zweier Cron-Laeufe (T-48-12): verliert ein Band seinen Ordner zwischen erstem und zweitem Nachschlag, rollBack genau einmal, kein commit, kein Nachfolger (beide Reihenfolgen); kommt die Wiederherstellung erst nach dem zweiten Nachschlag, schliesst das Loesch-Band ab, der eigene Restore-Teilbaum hebt alle 251 Nachkommen und der Loesch-Nachfolger legt nichts mehr an"
    requirement: "IDX-17"
    verification:
      - kind: unit
        ref: "php/tests/Unit/SubtreeExpandJobTest.php, Faelle RollsBack und AfterTheSecondLook (rot in 48-03-red.txt, gruen in 48-03-green-subtree.txt)"
        status: pass
    human_judgment: false
  - id: D3
    description: "T-48-11: die Raeumung eines Ausschlusses auf lebendem Ordner laeuft unveraendert; eine Fassung ohne die Ausschlussfrage einmal rot gesehen; der Pfadraum-Waechter haelt den Job als sechste Aufrufstelle und wird an zwei gebrochenen Textproben selbst rot"
    verification:
      - kind: unit
        ref: "Mutationsprobe: 48-03-mutation-exclusion.txt exit=1, genau testTheClearingOfAnExclusionKeepsRunningOnTheLivingFolderItCovers rot; Waechter: backend/tests/test_exclusion_path_space.py, 48-03-pytest-gezielt.txt 158 passed exit=0"
        status: pass
    human_judgment: false

duration: 63min
completed: 2026-12-23
status: complete
---

# Phase 48 Plan 03: Der Ordnerfall Summary

**Ein wiederhergestellter Ordner entgeht jetzt dem Lösch-Teilbaum, der noch wartete: der Job fragt vor dem Lauf und vor jedem Bandabschluss, wo sein Ordner sitzt, lässt Überholtes fallen oder rollt es zurück, hebt als content-Band jeden Nachkommen über enqueueRestoredFile, und die Räumung eines Ausschlusses läuft unverändert weiter.**

## Performance

- **Duration:** 63 min
- **Started:** 2026-12-23T16:00:56Z
- **Completed:** 2026-12-23T17:03:57Z
- **Tasks:** 2/2
- **Files modified:** 6

## Accomplishments

- `SubtreeExpandJob`: zwei private Methoden entscheiden nach der Tabelle aus dem Plan-Kontext. `whereTheFolderSits` gibt weg, lebend oder lebend-und-ausgeschlossen, über `pathOf` und `mountRelativePathInStorage` auf dem einen Pfadraum; alle drei Papierkorb-Formen (files_trashbin im Home, `__groupfolders/trash` im Root-Jail, `trash` auf eigenem Speicher) und ein fehlender Eintrag sind ohne eigene Präfixliste "weg". `runStillWanted` fragt nach der Argumentprüfung und vor beginTransaction sowie vor JEDEM commit (in der Schleife bei TX_BAND und am Ende); bei nein rollBack statt commit, eine info-Zeile mit storage_id, ancestor_id und kind (kein Pfad), Rückkehr ohne Nachfolger. `$inBand` verhindert das doppelte rollBack im catch. acl antwortet ohne Nachschlag.
- In der Schleife ruft kind content `enqueueRestoredFile` mit echter Größe, alle anderen Arten `enqueueFile` wie bisher; der Kommentar "never a downgrade" und der Docblock von EXPANDABLE_KINDS nennen die Ausnahme und die Tabelle. `forgetVerdictsOfABand` bleibt in der Transaktion, steht aber hinter der Frage, damit ein zurückgerolltes Band kein Urteil anfasst.
- `StorageService::pathOf`: ohne Zwischenspeicher (ein Cron-Prozess führt mehrere Jobs desselben Ordners aus, und der Pfad ist genau das, was sich dazwischen ändert), null bei Kennungen kleiner gleich 0 und fehlendem Eintrag; kein Zugriff auf rootPaths. StorageServiceTest belegt zwei Aufrufe mit dazwischen verschobenem Eintrag und die null-Fälle.
- Wächter: `scan_subtree_job` in test_exclusion_path_space.py (Punkt 9 im Kopfkommentar) meldet jeden Teilbaum-Job, der Pfade selbst vergleicht, isExcluded nie fragt oder den Pfad nicht aus `mountRelativePathInStorage` nimmt; eine saubere und zwei gebrochene Textproben im Muster von scan_sweep.
- Baumhash im selben Commit: Positivkontrolle über git archive der Basis 54e5942e ergab 96c6dafc (148 Dateien, gleich der Konstante), neuer Wert 47bd0309 (148 Dateien, keine kam oder ging).

## Isolationsbeleg (Task 1, am Server-Checkout stable32 unter ~/.cache/findling-phpunit/server)

Das Rennen aus T-48-12 setzt zweierlei voraus; beides ist belegt, für keinen Dialekt bleibt ein Restrisiko:

- **READ COMMITTED für alle Verbindungen:** `lib/private/DB/SetTransactionIsolationLevel.php` Zeile 26 setzt im postConnect `TransactionIsolationLevel::READ_COMMITTED`; das greift für jede Primärverbindung, weil `OC\DB\Connection` (`lib/private/DB/Connection.php` Zeile 56) von `PrimaryReadReplicaConnection` erbt. Der zweite Nachschlag innerhalb des offenen Bands sieht also, was seit Bandbeginn committet wurde.
- **MySQL:** `lib/private/DB/AdapterMySQL.php` Zeile 43 (Methode), Zeile 63: `INSERT` wird per preg_replace zu `INSERT IGNORE`. Gegen eine noch nicht abgeschlossene Zeile derselben file_id wartet InnoDB bei der Duplikatprüfung am eindeutigen Index auf das Ende der haltenden Transaktion (MySQL-Doku "Locks Set by Different SQL Statements": INSERT setzt bei Duplikatverdacht ein Shared Lock auf den Index-Eintrag); nach deren Commit greift IGNORE (0 Zeilen), nach Rollback wird eingefügt.
- **PostgreSQL:** `lib/private/DB/AdapterPgSql.php` Zeile 29 (Methode), Zeile 37: `ON CONFLICT DO NOTHING`. Die spekulative Einfügung wartet laut PostgreSQL-Doku (INSERT, ON CONFLICT-Klausel) auf das Ende der Transaktion, die den konfligierenden Index-Eintrag hält, und entscheidet dann DO NOTHING oder Einfügung.
- **SQLite:** `lib/private/DB/AdapterSqlite.php` Zeile 85 (Methode), Zeile 93: `ON CONFLICT DO NOTHING`. SQLite hat genau einen Schreiber je Datenbank, zwei Schreib-Transaktionen können sich nicht verschränken (busy timeout serialisiert); Doctrine bildet READ COMMITTED auf `PRAGMA read_uncommitted = 0` ab (`3rdparty/doctrine/dbal/src/Platforms/SqlitePlatform.php` Zeilen 229 bis 231), der Stand ist also strenger als gefordert.

Kommt die Wiederherstellung erst nach dem zweiten Nachschlag, trägt das zweite Netz: ihr `enqueueRestored` wartet am eindeutigen Index auf den Bandabschluss, hebt danach die committete delete-Zeile, und ihr eigener content-Teilbaum läuft hinterher; der Lösch-Nachfolger mit Cursor legt nichts mehr an. Beide Reihenfolgen sind als Unit-Fälle belegt.

## Messwerte und Gates

| Gate | Ergebnis | Beleg |
|---|---|---|
| PHPUnit rot (Task 1) | exit=1, genau 10 Failures (Fallenlassen und enqueueRestoredFile), 11 Kontrollen grün, kein ArgumentCountError | $S/48-03-red.txt |
| PHPUnit StorageServiceTest | exit=0, OK 47 Tests, 824 Assertions | $S/48-03-storage.txt |
| PHPUnit SubtreeExpandJobTest grün | exit=0, OK 21 Tests, 98 Assertions | $S/48-03-green-subtree.txt |
| Mutationsprobe ohne Ausschlussfrage | exit=1, genau der Räumungsfall rot (gestaged, nicht committet) | $S/48-03-mutation-exclusion.txt |
| PHPUnit Gesamtsuite | exit=0, OK 1513 Tests, 9341 Assertions, 0 übersprungen | $S/48-03-phpunit-all.txt |
| pytest gezielt (Pfadraum, acl-Grenze, statische Gates, Deinstallationsvertrag) | 158 passed, exit=0 | $S/48-03-pytest-gezielt.txt |
| pytest tree_hash_of_the_php_half | 1 passed, exit=0 | $S/48-03-pytest-treehash.txt |
| Psalm Taint (OCP 33.0.9, 34.0.6, 35.0.4) | grün, 0 Findings, Probe fand je 3 | $S/48-03-psalm.txt |
| php-cs-fixer | grün, 0 von 145 Dateien | $S/48-03-cs.txt |
| ruff check + format | grün, exit=0 | $S/48-03-ruff.txt |
| pyright (PYRIGHT_PYTHON_FORCE_VERSION=latest) | 0 errors, exit=0 | $S/48-03-pyright.txt |
| vulture | grün, exit=0 | $S/48-03-vulture.txt |
| pytest Gesamtlauf | 7782 passed, 311 skipped, exit=0 (17:55 min) | $S/48-03-pytest.txt |

$S = /c/Users/Student/AppData/Local/Temp/findling-p48. Die 311 Skips sind der vorbestehende Umgebungsstand (gleiche Zahl wie in 48-02); in den PHPUnit-Läufen ist nichts übersprungen. Ein erster Psalm-Lauf wurde von der eigenen 580-s-Zeitgrenze abgebrochen (exit=124, noch in der Composer-Installation) und zählt nicht als Messung; der gewertete Lauf lief mit 50 min Zeitgrenze durch.

## Task Commits

1. **Task 1+2 (ein Commit, wie geplant):** `8e0f805d` (fix), fix(queue): keep a restored folder out of the deletion that was still waiting

## Deviations from Plan

Keine inhaltlichen Abweichungen; der Plan lief wie geschrieben. Der verworfene erste Psalm-Lauf (zu knappe eigene Zeitgrenze, oben vermerkt) ist Messhygiene, keine Abweichung am Code.

## Docker

Nur --rm-Container der Repo-Skripte (phpunit_docker.sh, php_gates_docker.sh, Tokenizer-Probe des Audits); keine eigene Topologie aufgebaut. Inventar vorher gleich nachher: Container-Diff leer ($S/48-03-inventory-before.txt gegen 48-03-containers-after.txt), Volumes-Diff leer ($S/48-03-volumes-before.txt gegen 48-03-volumes-after.txt), Netze unverändert, 0 laufende Container am Ende. RAM vor den Läufen 7090 bzw. 6936 MB frei (Grenze 4096).

## Known Limitations

- IDX-19 und IDX-17 sind auf Ebene der Jobs belegt; die Messung an der echten Instanz liefert 48-06, deshalb hier keine requirements-completed (ready-ids: beide IDs durch offene Geschwisterpläne blockiert).
- Die Lage team-folder-job aus D-04 (Lösch-Teilbaum verwirft sich am lebenden Ordner auch ohne Ereignis) hängt am Zeitpunkt des Cron-Laufs und bleibt eine Verbesserung ohne Zusage; Zelle in 48-05/48-06.

## Self-Check: PASSED
