---
phase: 48-wiederherstellung-in-team-folders
plan: "02"
subsystem: php-companion
tags: [restore, trashbin, queue, listener, tdd]

requires:
  - phase: 48-wiederherstellung-in-team-folders
    provides: "48-01: F-1 gemessen, Entscheid F-1 48-01: weiter"
provides:
  - "QueueMapper::enqueueRestored(int, int, int, int): hebt eine wartende delete-Zeile auf content (frei oder beansprucht), setzt storage_id und root_id aus dem Aufruf; KIND_RANK, enqueue() und refreshExisting() unverändert"
  - "QueueService::enqueueRestoredFile: einzeilige Durchreichung mit max(0, size)"
  - "FileEventListener::queue mit viertem Parameter restored; queueRestore schickt Dateien über den Restore-Weg, Ordner weiter über den Teilbaum-Job"
  - "Neue Unit-Faelle in QueueMapperTest (8) und FileEventListenerTest (12), alle einmal rot gesehen"
affects: [48-03, 48-05, 48-06]

actuals:
  tokens: 9600
  tasks: 2
  commits: 1
plan_head_before: 1ea7cdddec4d7d595ae34a495202dab4dec85989
plan_head_after: 8d6b261bfd6d4de27169e12b14116d05714e235a

tech-stack:
  added: []
  patterns:
    - "Simulierte Tabelle in QueueMapperTest kann jetzt lte/gt auf locked_at, delete-Anweisungen und einen afterStatement-Haken (verschwindende Zeile)"

key-files:
  created: []
  modified:
    - php/lib/Db/QueueMapper.php
    - php/lib/Service/QueueService.php
    - php/lib/Listener/FileEventListener.php
    - php/tests/Unit/QueueMapperTest.php
    - php/tests/Unit/FileEventListenerTest.php
    - backend/tests/test_measurement_scripts.py

key-decisions:
  - "Mechanismus nach Forschungsempfehlung: eigene Einreihung enqueueRestored mit Hebe-Statement vor refreshExisting; kein Vorab-SELECT, das Rennen entscheidet die Datenbank (zwei Versuche wie enqueue)"
  - "content und ocr behalten ihre Art beim Heben (gleicher Rang), acl, embed, metadata und delete werden content"

patterns-established:
  - "Restore-Schalter statt zweiter Methode in queue(): ein fuenfter Aufrufer kann nicht mit vier von fuenf Waechtern ankommen"

requirements-completed: []

coverage:
  - id: D1
    description: "D-02/D-03: enqueueRestored hebt die wartende delete-Zeile (frei und beansprucht), je Datei bleibt genau eine Zeile; Rangfolge fuer alle anderen Wege unveraendert (Kontrolle vorher und nachher gruen); umgekehrte Reihenfolge: delete gewinnt wieder"
    requirement: "IDX-17"
    verification:
      - kind: unit
        ref: "php/tests/Unit/QueueMapperTest.php (15 Tests, rot: /c/Users/Student/AppData/Local/Temp/findling-p48/48-02-red-mapper.txt exit=2, gruen: 48-02-green-mapper.txt exit=0)"
        status: pass
    human_judgment: false
  - id: D2
    description: "D-08: der Restore-Weg laeuft hinter allen fuenf Waechtern (Mimetype, Kennungen, Mount-Allowlist, Ausschluss, Groesse); NonExisting-Ziele erzeugen keine Zeile, keinen Job, keine Nutzer-Ausnahme, geloggt wird nur der Klassenname"
    requirement: "IDX-16"
    verification:
      - kind: unit
        ref: "php/tests/Unit/FileEventListenerTest.php (17 Tests, rot: 48-02-red-listener.txt exit=1 mit genau den zwei enqueueRestoredFile-Faellen, gruen: 48-02-green.txt exit=0, 64 Tests)"
        status: pass
    human_judgment: false

duration: 39min
completed: 2026-12-23
status: complete
---

# Phase 48 Plan 02: Einreihung der Wiederherstellung Summary

**Eine Wiederherstellung schlägt jetzt die wartende Lösch-Zeile derselben Datei, und nur sie: QueueMapper::enqueueRestored hebt frei wie beansprucht auf content, der Listener nimmt den Weg hinter allen fünf Wächtern, KIND_RANK und enqueue() bleiben Zeichen für Zeichen.**

## Performance

- **Duration:** 39 min
- **Started:** 2026-12-23T10:32:14Z
- **Completed:** 2026-12-23T11:11:41Z
- **Tasks:** 2/2
- **Files modified:** 6

## Accomplishments

- `enqueueRestored`: zwei Versuche wie `enqueue` (insertIgnoreConflict mit kind content, is_update 1), im Konfliktzweig zuerst EIN eigenes Hebe-Statement (kind auf content, storage_id und root_id aus dem Aufruf, nur für acl, embed, metadata, delete), danach unverändert `refreshExisting`. Beanspruchte delete-Zeile wird content+dirty und kommt über `acknowledge` als freie content-Zeile zurück; verschwindet die Zeile zwischen Heben und Auffrischen, legt der zweite Versuch sie neu an.
- Kontrollen beidseitig grün: `enqueue(content)` lässt eine delete-Zeile stehen (D-02-Kontrolle, vor und nach der Änderung), `enqueue(delete)` nach `enqueueRestored` gewinnt wieder (umgekehrte Reihenfolge), zweimal `enqueueRestored` ergibt denselben Zustand wie einmal.
- Listener: `queue()` hat den Schalter `$restored` als vierten Parameter, alle Fragen an ihrem Ort; nur die letzte Zeile verzweigt. Negativfälle je Wächter mit Positivkontrolle; NonExistingFile (getMimetype wirft) und NonExistingFolder (getMountPoint wirft) erzeugen genau eine Warnung mit Kontext `['error' => Klassenname]`, kein Pfad, kein Job.
- Baumhash im selben Commit: Positivkontrolle am Stand davor 65b995f8 (148 Dateien, gleich der Konstante), neuer Wert 96c6dafc (148 Dateien, keine Datei kam oder ging); PHP_FILES_TODAY bleibt 148.

## Messwerte und Gates

| Gate | Ergebnis | Beleg |
|---|---|---|
| PHPUnit rot Mapper | exit=2, 11 Fehler (alle enqueueRestored-Fälle), Kontrolle grün | $S/48-02-red-mapper.txt |
| PHPUnit grün Mapper | exit=0, OK 15 Tests, 56 Assertions | $S/48-02-green-mapper.txt |
| PHPUnit rot Listener | exit=1, genau 2 Failures (die enqueueRestoredFile-Fälle), 15 Kontrollen grün | $S/48-02-red-listener.txt |
| PHPUnit grün (Mapper+Listener+Service) | exit=0, OK 64 Tests, 210 Assertions, 0 übersprungen | $S/48-02-green.txt |
| Psalm Taint (OCP 33, 34, 35) | grün, 0 Findings, Probe fand 3 | $S/48-02-psalm.txt |
| php-cs-fixer | grün, 0 von 145 Dateien | $S/48-02-cs.txt |
| pytest gezielt | tree_hash 1 passed; exclusion_path_space+acl_boundary+static_gates 138 passed | Lauf 11:05 UTC |
| ruff check + format, pyright (latest), vulture | alle grün | Lauf 11:06 UTC |
| pytest Gesamtlauf | 7739 passed, 311 skipped, exit=0 (18:31 min) | $S/48-02-pytest.txt |

$S = /c/Users/Student/AppData/Local/Temp/findling-p48. Kein Test übersprungen in den PHPUnit-Läufen; die 311 pytest-Skips sind der vorbestehende Umgebungsstand (Vergleichszahl für 48-04).

## Task Commits

1. **Task 1+2 (ein Commit, wie geplant):** `8d6b261b` (fix) , fix(queue): let a restore win over the waiting deletion of the same file

## Deviations from Plan

Keine inhaltlichen Abweichungen; der Plan lief wie geschrieben. Zwei Fehler in der ersten Fassung der neuen Testfälle (PHPUnit-Mock lässt keine Zweitkonfiguration einer Methode zu; eine Arrow-Function erfasste die Warnungsliste per Wert) wurden vor der roten Messung behoben und sind Teil der Testentwicklung, nicht des Produktcodes.

## Known Limitations

- IDX-16/IDX-17 sind auf Ebene der Einreihung belegt; die Messung an der echten Instanz (Probe) liefern 48-05/48-06, der Ordnerfall 48-03. Deshalb hier keine requirements-completed.
- Die harmlose Nebenwirkung in `revocableFileIds` (eine während der Löschung gehobene Zeile kann ein altes failed-Urteil einen Durchgang früher zurücknehmen) ist im Docblock von `enqueueRestored` benannt.

## Self-Check: PASSED
