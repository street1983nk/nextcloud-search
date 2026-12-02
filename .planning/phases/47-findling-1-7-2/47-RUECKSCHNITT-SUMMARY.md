---
phase: 47-findling-1-7-2
plan: RUECKSCHNITT
subsystem: reconcile, companion (Abdeckung), CI upgrade-from-1-7-1
tags: [issue-64, rueckschnitt, reconcile, selfheal, scanstats]
requires: [47-01 bis 47-10, 47-RUECKSCHNITT.md, Owner-Entscheide E-47-12 bis E-47-14]
provides: [Kern des Hotfix #64 ohne ScanStats je Mount und ohne Zyklusersatz, V-47-11-01 und V-RS-01 behoben, Issue-Entwürfe]
affects: [47-11, 47-12, 47-14, 47-16, 47-17, 47-18, 47-19]
key-files:
  modified:
    - backend/src/findling/worker/reconcile.py
    - backend/tests/test_reconcile_mount_bookmarks.py
    - backend/tests/test_reconcile_selfheal.py
    - backend/tests/test_storage_key_audit.py
    - backend/tests/test_shared_storage_steps.py
    - scripts/ci/upgrade_64_from_1_7_1.sh
    - .github/workflows/deploy-harp.yml
    - .github/workflows/shared-storage-64.yml
    - docs/reconcile.md
    - .planning/phases/47-findling-1-7-2/47-PRUEFLISTE.md
  created:
    - .planning/phases/47-findling-1-7-2/47-ISSUES-SPAETER.md
  reverted_to_v1.7.1:
    - php/lib (ScanStatsService, StorageCrawlJob, ScanRecountJob, AdminViewService, PurgeService, StorageService), Migration Version001702 entfernt
    - php/tests (ScanStatsServiceTest, StorageCrawlJobTest, MigrationSelfContainedTest), AdminViewServiceMountRootsTest und Version001702Test entfernt
    - backend/tests/test_uninstall_contract.py, test_coverage_truth_counters.py entfernt
    - scripts/ci/coverage_truth.sh, coverage_e2e.sh, scripts/dev/aio_install_check.sh, docs/uninstall.md, docs/admin-page.md
decisions:
  - E-47-12 umgesetzt: ScanStats je Mount per Revert raus, `_is_done_for_now` und Zyklusmarke raus, Zyklus exakt wie 1.7.1
  - E-47-13 umgesetzt: Zweitangebot bleibt, `_close_reoffer` prüft `started_at >= since` (V-RS-01)
  - Die beiden Selfheal-Anpassungen aus Schritt 4 sind Folge von Schritt 3 und stehen deshalb im GREEN-Commit von Schritt 3; die wiederhergestellte Zusicherung "Merker bleibt offen" steht im GREEN-Commit von Schritt 4
  - Heilphase in CI ohne Halt (HEAL_QUIET_MAX 100000), Drosselung nur noch per Python-Test belegt
metrics:
  started: 2026-12-02T15:26:09Z
  completed: 2026-12-02T16:30:00Z
  duration: ca. 65 min
  commits: 18 (17 Arbeit plus dieser Abschluss)
---

# Phase 47 Rückschnitt: Kern des Hotfix #64 ohne ScanStats je Mount und ohne Zyklusersatz

Ein Satz: der Kandidat trägt nach dem Rückschnitt nur noch Lesezeichen je Mount, Wurzelfilter mit doc-keys-Gegenprobe, Sperre bei verworfenem Eintrag und die Selbstheilung samt Zweitangebot; der Abgleichzyklus verhält sich wieder exakt wie 1.7.1 (V-47-11-01 behoben, an der Stundenprobe am echten Code gleich v1.7.1), der Abschluss des Zweitangebots verlangt einen unter dem Merker begonnenen Walk (V-RS-01 behoben), und php/ ist Zeile für Zeile v1.7.1.

## Commits (lokal auf main, nicht gepusht)

Sicherung vorab: lokaler Branch `backup/47-vor-rueckschnitt` auf ed6d884cff2ebf8d614a7ac06882dd63b6f27fa4 (kein Push).

| Schritt | Commit | Text |
|---|---|---|
| 1 | e8605433 | docs(47): cut phase 47 back to the core of issue 64 (E-47-12 to E-47-14) |
| 2 | a4fc9354 | Revert "feat(47-08): a stop between two mounts resumes the cycle with the next mount" |
| 2 | 10bdf1da | Revert "test(47-08): failing test for a stop exactly at a mount boundary" |
| 3 RED | b0b1364c | test(47): failing test for a resumed cycle that skips mounts past the configured hour |
| 3 GREEN | ce445543 | fix(47): a resumed cycle walks every mount again like 1.7.1 and skips none past the hour |
| 4 RED | 0e128b2c | test(47): failing test for a second offer closed by a mount resumed from before the mark |
| 4 GREEN | e6643292 | fix(47): the second offer closes only on mounts whose walk began under the mark |
| 5 | ffa7998f | Revert "test(47-03b): the uninstall gate knows the fourth table of 1.7.2" |
| 5 | 0d56feb6 | Revert "ci(47-03b): the coverage truth reads the counters per mount of 1.7.2" |
| 5 | fecfe71d | Revert "ci(47-03b): the uninstall proofs expect the four tables of 1.7.2" |
| 5 | 0d771fab | Revert "feat(47-03): coverage counters per mount so team folders on one storage add up" |
| 5 | 94a0e325 | Revert "test(47-03): failing coverage counters for team folders on one storage" |
| 5 | 10762c7e | ci(47): the store upgrade no longer checks the coverage migration taken back (Hunk 14c von Hand) |
| 6 | e95efc55 | test(47): the storage key gate accepts the scan counters of 1.7.1 again |
| 6 | ea4ff367 | docs(47): checklist and reconcile doc after the cut back to the core |
| 7 | 32e135d5 | ci(47): the upgrade from 1.7.1 heals in one cycle without recount and cycle mark |
| 8 | 2c341579 | docs(47): plans 47-11 to 47-19 cut back to the core, issue drafts for later |
| Abschluss | (dieser Commit) | docs(47): summary and state of the cut back |

Alle Commits als street1983nk <k.cherif@outlook.de>, ohne KI-, Session- oder Co-Author-Zeile (geprüft mit `git log --format='%an <%ae>%n%B' ed6d884c..HEAD`). Reverts per `git revert --no-edit`, Texte danach geprüft: nur "This reverts commit <sha>.", kein Trailer. Kein Wort closes/fixes/resolves vor einer Issue-Nummer; Hinweis: e6643292 enthält das Verb "closes" in "the second offer closes only on mounts", ohne Issue-Nummer, also nach B1 und der Regel in STATE.md unkritisch. Historie nicht umgeschrieben (kein Rebase auf main); falls der Owner das Wort auch so nicht will, wäre ein Reword vor dem Push eine eigene Entscheidung.

Dateimodus: scripts/ci/upgrade_64_from_1_7_1.sh und scripts/ci/shared_storage_64.sh stehen weiter auf 100755 (`git ls-files -s`).

## Umfang vorher und nachher (`git diff --shortstat v1.7.1 <kopf>`)

| Bereich | vorher (ed6d884c) | nachher (2c341579) | Erwartung 47-RUECKSCHNITT.md |
|---|---|---|---|
| backend/src und php/lib | 11 Dateien, +1265/-165 | 4 Dateien, +613/-45 | etwa +620, PHP 0 |
| davon php/lib | 7 Dateien | 0 (leer) | 0 |
| backend/tests und php/tests | 24 Dateien, +5487/-53 | 16 Dateien, +3745/-48 | etwa 3400 bis 3650 |
| scripts und .github | 10 Dateien, +2266/-32 | 7 Dateien, +2057/-15 | etwa 2050 |

Produktcode nachher: files.py +20, repo.py +155, schema.sql +34, reconcile.py +449 (Rest). Tests liegen knapp 100 Zeilen über der Spanne: die zwei neuen Regressionstests (Stunde, V-RS-01) und die Selfheal-Anpassungen kamen hinzu, entfernt wurde nichts außer den Revert-Teilen.

## Belege (Dateien im Scratchpad S = C:/Users/Student/AppData/Local/Temp/claude/f797e4cbc4775e2e/1c324769-44e5-4ce3-b3c6-d6b1dab6704f/scratchpad)

Rot und grün getrennt, keine Datei überschrieben (das Hilfsskript rs_pytest.sh verweigert ein Überschreiben).

| Datei | Inhalt | exit |
|---|---|---|
| rs-pytest-s3-red.txt | Schritt 3 RED am Kopf: neuer Test `test_a_second_cycle_resumed_after_a_stop_in_mount_five_skips_no_mount`, 600 s: walked 105 bis 110 statt 101 bis 110; 5400 s: walked nur 105 (genau V-47-11-01) | 1 (2 failed) |
| rs-s3-red-{ruff,fmt,pyright,vulture}.txt | Gates zum RED-Commit | je 0 |
| rs-pytest-s3-green.txt | test_reconcile_mount_bookmarks.py nach dem Entfernen von `_is_done_for_now` | 0 (13 passed) |
| rs-pytest-s3-wider.txt | Nachbarn vor der Selfheal-Anpassung: genau die zwei in Schritt 4 genannten Selfheal-Tests rot | 1 (2 failed, 472 passed) |
| rs-pytest-s3-wider2.txt | 12 Reconcile-Dateien nach der Anpassung | 0 (487 passed, 7 skipped) |
| rs-pytest-s3-neighbours.txt | übrige Importeure von reconcile (9 Dateien) | 0 (670 passed) |
| rs-s3-green-{ruff,fmt,pyright,vulture}.txt | Gates zum GREEN-Commit Schritt 3 | je 0 |
| rs-47-11-probe-hour-after3.txt | Stundenprobe (test_probe_47_11_hour.py, unverändert) am echten Code nach Schritt 3, kein Monkeypatch; die ersten vier Zeilen sind byte-gleich zu 47-11-probe-hour-v171.txt (`diff` leer): Halt in Mount 5 nach 10 und nach 90 min walked 101 bis 110; Halt genau an der Grenze not_due wie 1.7.1. Die Probe selbst endet exit=1, weil ihre Zusicherungen die alte Kopf-Erwartung prüfen | 1 (Verhalten gleich v1.7.1) |
| rs-47-11-probe-hour-after.txt, -after2.txt | Fehlstarts der Probe aus dem Scratchpad (Modulpfad, dann asyncio-Plugin ohne Rootdir-Konfiguration); ohne Aussage, daher Lauf 3 aus backend/tests (Datei danach wieder entfernt) | 2 bzw. 1 |
| rs-pytest-s4-red.txt | Schritt 4 RED: `test_a_mount_resumed_from_a_walk_begun_before_the_mark_keeps_it_open`, Merker nach Runde 2 "done" | 1 |
| rs-s4-red-{ruff,fmt,pyright,vulture}.txt | Gates zum RED-Commit | je 0 |
| rs-pytest-s4-red-markfixed.txt | wiederhergestellte Zusicherung in `test_a_mark_fixed_in_the_middle_of_a_cycle...` vor dem Fix rot (Mount 4 aus Runde 1 fortgesetzt schließt den Merker) | 1 |
| rs-pytest-s4-green.txt | test_reconcile_selfheal.py nach dem Fix | 0 (12 passed) |
| rs-pytest-s4-wider.txt | 12 Reconcile-Dateien plus test_upgrade_seed_steps.py | 0 (586 passed, 7 skipped) |
| rs-probe-reoffer-resume-m1-after.txt | Probe V-RS-01 (rs_probe, unverändert) nach dem Fix: Runde 2 Merker offen, Runde 3 Angebot 1, done; vorher rs-probe-reoffer-resume-m1.txt exit=1 | 0 |
| rs-pytest-s5-after-reverts.txt | nach den ScanStats-Reverts: nur der Storage-Key-Gate rot (erwartet, Schritt 6) | 1 (1 failed, 289 passed) |
| rs-s6-gate-list-before.txt | Gate-Meldungen am neuen Baum mit alter ACCEPTED-Liste (Positivkontrolle): 6 nicht gelistete Methoden, 2 tote Einträge | 1 (messages=8) |
| rs-s6-gate-list-after.txt | nach der Anpassung | 0 (messages=0) |
| rs-pytest-s6-green.txt | test_storage_key_audit.py, test_uninstall_contract.py | 0 (27 passed) |
| rs-pytest-s7-green.txt | test_shared_storage_steps.py, test_workflow_size.py, test_workflow_tag_triggers.py (inklusive Urteilsfälle und Positivkontrolle ohne Obergrenze) | 0 (65 passed) |
| rs-s7-needle-control.txt | Positivkontrolle der geänderten Nadel: Skript vor Schritt 7 liefert den Befund "end of the heal cycle read from reconcile_mounts", neues Skript keinen | 0 |
| rs-pytest-s9-pins.txt | Pin-Tests: PHP-Pin wieder grün (php/ gleich v1.7.1), Python-Pin rot (bekannt bis 47-11) | 1 (1 failed, 1 passed) |
| rs-final-{ruff,fmt,pyright,vulture}.txt | Gates am Endkopf | je 0 |
| rs-pytest-final.txt | 15 betroffene Dateien am Endkopf, seriell | 0 (625 passed, 7 skipped) |
| rs-phpunit.txt | PHPUnit im Docker-Fenster | 0 (OK, 1452 tests, 9091 assertions) |
| rs-php-gates-all.txt | psalm (3 OCP-Tags, je 0 Befunde, Probe 3), php-cs-fixer, zizmor (Probe gesehen), actionlint (Probe SC2086 gesehen) | 0 |
| rs-shellcheck-changed.txt | shellcheck 0.11 --severity=style (Image rhysd/actionlint 1.7.12) auf upgrade_64_from_1_7_1.sh und shared_storage_64.sh | 0 |
| rs-shellcheck-probe.txt | Positivkontrolle mit absichtlichem SC2086 | 1 (SC2086 gemeldet) |
| rs-shellcheck.txt | dazu die drei auf v1.7.1 zurückgesetzten Skripte: Stilbefunde nur dort, Dateien gleich v1.7.1 (`git diff --quiet v1.7.1 HEAD` exit 0), also Altbestand | 1 |

Kein lokaler pytest-Gesamtlauf. Bekannt rot bis 47-11: nur noch der Python-Pin in test_measurement_scripts.py (nicht in rs-pytest-final.txt enthalten).

## Docker-Fenster (B4)

- Start 15:52:02 UTC, Ende 16:10:31 UTC (`docker desktop start` / `docker desktop stop`, je exit 0).
- Frei vorher 7 483 788 KiB; nach dem Start 4 906 212 KiB; nach PHPUnit 2 766 248 KiB; vor den PHP-Gates 2 800 616 KiB; Minimum während der Gates 2 179 892 KiB (alle 10 s gemessen, Abbruchschwelle 1 GiB nie erreicht); nach dem Stopp 5 399 424 KiB.
- Inhalt seriell: PHPUnit, php_gates_docker.sh all, shellcheck mit Positivkontrolle. Kein anderer Container.
- Hinweis: nach dem Start lag der freie Speicher unter 4 GiB (WSL-Seitencache), über der Abbruchschwelle von 1 GiB; nach der Vorgabe dieses Auftrags weitergearbeitet.

## Bestandstest-Anpassungen (nur die in 47-RUECKSCHNITT.md genannten) mit Begründung

1. **test_reconcile_mount_bookmarks.py:** `test_a_stop_in_mount_five_resumes_there_and_leaves_one_to_four_alone` heißt jetzt `..._walks_one_to_four_again` und prüft das Verhalten von 1.7.1: Mounts 1 bis 4 erneut ab 0, Mount 5 ab Lesezeichen, 6 bis 10 ab 0, keine Datei übersprungen (Schritt 3, E-47-12). Modul-Docstring und Kommentar des Kontrolltests nachgezogen. Neu: `test_a_second_cycle_resumed_after_a_stop_in_mount_five_skips_no_mount` (Regression V-47-11-01, aus der Stundenprobe, Erwartung wie 47-11-probe-hour-v171.txt).
2. **test_reconcile_selfheal.py, `test_a_stop_in_mount_four_offers_no_file_twice`:** die Einmal-Zusicherung gilt nur noch für die hängenden Dateien; Grabsteine der Mounts 1 bis 3 dürfen wie in 1.7.1 erneut übergeben werden, weil die Fortsetzung diese Mounts wieder ab 0 läuft (Schritt 4). Steht im GREEN-Commit von Schritt 3, weil Schritt 3 diese Änderung auslöst und die Gates vor dem Commit grün sein müssen.
3. **test_reconcile_selfheal.py, `test_a_mark_fixed_in_the_middle_of_a_cycle_waits_for_the_mounts_walked_before_it`:** Mount 2 läuft in Runde 2 wieder (unter dem Merker), die hängende Datei 50001 bekommt ihr Angebot schon dort (Schritt 4). Im GREEN-Commit von Schritt 4 kam die Zusicherung "Merker nach Runde 2 nicht done" zurück, jetzt begründet mit Mount 4, dessen Walk vor dem Merker begann (V-RS-01); vor dem Fix rot belegt (rs-pytest-s4-red-markfixed.txt).
4. **test_storage_key_audit.py:** ACCEPTED ohne `whereMount` und `bandRows`, neu `beginStorage`, `add`, `finishStorage`, `replaceStorage`, `forStorage` (Prüfliste #13) und `rowsOf` (#24), genau die Liste des Gate-Laufs (rs-s6-gate-list-before.txt).
5. **test_shared_storage_steps.py:** Zahlen und Urteilsfälle zu migrated_1702, table_scan_mounts, stats_*, mount_rows_after_update, cov_*, mounts_*, filecache_files und heal_quiet entfernt; Nadeln MIGRATION_1702 und mounts_sum entfernt, neue Nadel auf die Abbruchbedingung `FROM reconcile_mounts WHERE after_file_id > 0` (mit Positivkontrolle rs-s7-needle-control.txt), damit das Textgate die neue Heil-Ende-Bedingung festhält.
6. Revert-Folgen ohne eigene Hand: test_uninstall_contract.py, ScanStatsServiceTest.php, StorageCrawlJobTest.php, MigrationSelfContainedTest.php zurück auf v1.7.1; test_coverage_truth_counters.py, AdminViewServiceMountRootsTest.php, Version001702Date20261203000000Test.php entfernt (sie gehörten zu 47-03/47-03b).

## CI und Skripte

- deploy-harp.yml: gegenüber v1.7.1 nur noch der Kommentar-Hunk aus e297b15b (behalten), Hunk 14c von Hand entfernt; die Revert-Teile aus 2030b9bc wieder auf v1.7.1.
- upgrade_64_from_1_7_1.sh: Phase recount und judge_coverage entfernt; judge_update ohne migrated_1702, table_scan_mounts, stats_after_update, mount_rows_after_update und cov_*; dazu die nur dafür genutzten Hilfen app_password, indexable, stats_row und MIGRATION_1702 entfernt. Heil-Ende jetzt `SELECT COUNT(*) FROM reconcile_mounts WHERE after_file_id > 0` = 0 statt der Zyklusmarke. HEAL_QUIET_MAX 5 auf 100000 (kein Halt: mit dem Zyklus von 1.7.1 würde ein Halt genau an der Grenze bis zum nächsten Zyklus warten). Zusicherung heal_quiet > 0 entfernt, die Zahl bleibt im Log. Drosselung belegt der Python-Test `test_the_offers_travel_page_by_page_behind_the_quiet_gate` (Gate vor jeder Seite, Übergaben je Seite), grün in rs-pytest-final.txt. Zweitangebot-Erwartung (reoffer_mark done) bleibt.
- shared-storage-64.yml: nur der Laufzeit-Kommentar (keine Phasenliste im Workflow, der Job nutzt die Standardliste des Skripts).
- `drop_meta` war schon mit dem Revert von e6b941fe weg; vulture grün.

## Neue Befunde (Issue-Kandidaten, nicht behoben, E-47-14)

1. **Wiederholte Übergabe von Grabsteinen bei Fortsetzung:** setzt ein unterbrochener Zyklus fort, bevor der Poller die Grabsteine wiederhergestellt hat, übergibt der Abgleich sie wie in 1.7.1 erneut (belegt in `test_a_stop_in_mount_four_offers_no_file_twice`, 30000 bis 30002 je 2-mal). Ob daraus eine zweite Extraktion wird, hängt an der Queue (eine Zeile je Datei-ID, ON CONFLICT). Die CI-Heilung läuft jetzt ohne Halt und misst diesen Fall nicht; die Obergrenze E-47-01 ist für den Fall mit Halt nicht end-to-end belegt. Kein Rückschritt gegenüber 1.7.1. Vorschlag: in 47-11 im Audit kurz die Queue-Semantik prüfen, sonst Issue.
2. **shellcheck-Stilbefunde in Altskripten:** coverage_truth.sh (1), coverage_e2e.sh (8), scripts/dev/aio_install_check.sh (3) bei --severity=style (SC2024, SC2034, SC2009 u. a.), Stand v1.7.1, nicht Teil eines CI-Gates. Issue-Kandidat für Aufräumen.
3. **Drosselung der Heilung nur noch im Python-Test:** E-47-12 nimmt die CI-Zusicherung heal_quiet bewusst heraus; end-to-end belegt der 24-h-Dauerlauf (47-15) die Ruhe, nicht die Drosselung. Nur Hinweis für 47-14 (Schwellen).

Kein Rückschritt gegenüber 1.7.1 und kein Security-Befund gefunden, daher kein Halt.

## Abweichungen vom Ablauf

- **Reihenfolge Schritt 3/4:** die beiden Selfheal-Anpassungen aus Schritt 4 stehen im GREEN-Commit von Schritt 3, weil sie direkt aus dem Entfernen von `_is_done_for_now` folgen und B3 grüne Gates vor jedem Code-Commit verlangt. Schritt 4 blieb sauber TDD (RED-Commit mit genau dem neuen Test, GREEN mit Fix und der zurückgeholten Zusicherung).
- **Zwischenstand nach Schritt 5:** die Revert-Commits ffa7998f bis 94a0e325 und 10762c7e lassen test_storage_key_audit.py rot, bis e95efc55 die Liste anpasst (so in 47-RUECKSCHNITT.md angelegt). Nichts davon ist gepusht.
- **Pläne 47-17 und 47-19** zusätzlich zu den in Schritt 8 genannten angepasst: 47-17 nannte im CHANGELOG-Entwurf "coverage figure counts team folders correctly", 47-19 die Probe P-COV mit Nenner gleich Summe der Mounts; beides beschreibt entfernte Teile.
- **Prüfliste:** außer #13, #24, #27, #28, #30 auch Testnamen in #3, #4 und #14 nachgezogen (sie nannten umbenannte oder entfernte Tests).
- **Werkzeug-Regel:** ein versehentlicher Aufruf `uv run --no-sync python -u -` mit leerem Heredoc (ohne Inhalt, ohne Wirkung, keine Datei geändert) verstieß gegen B12; danach nur noch Skriptdateien im Scratchpad.

## Für 47-11

- Pin-Nachzug: nur PACKAGE_TREE_HASH_TODAY ist rot; PHP_TREE_HASH_TODAY passt wieder (php/ gleich v1.7.1). Beide trotzdem mit Gegenrechnung belegen.
- 47-AUDIT.md ist der uncommittete Entwurf vom Kopf ed6d884c und bleibt liegen; Audit neu am Kopf nach dem Rückschnitt.
- Push-Frage erst nach Pin-Nachzug und Audit (B2, B11).

## Self-Check: PASSED

- Dateien: 47-RUECKSCHNITT-SUMMARY.md, 47-ISSUES-SPAETER.md, alle Belegdateien oben im Scratchpad vorhanden.
- Commits e8605433, a4fc9354, 10bdf1da, b0b1364c, ce445543, 0e128b2c, e6643292, ffa7998f, 0d56feb6, fecfe71d, 0d771fab, 94a0e325, 10762c7e, e95efc55, ea4ff367, 32e135d5, 2c341579 in `git log` vorhanden; backup/47-vor-rueckschnitt zeigt auf ed6d884c.
