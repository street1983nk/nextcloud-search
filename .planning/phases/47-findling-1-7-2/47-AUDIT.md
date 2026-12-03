# Audit 47: Findling 1.7.2 (Delta v1.7.1..HEAD, nach dem Rückschnitt)

Stand: 2026-12-02, Plan 47-11. Muster 46-06: Probe je Prüfpunkt, Befundtabelle, audited_head vor dem Push, ci_head nach dem grünen Lauf. Neu erhoben am Kopf nach dem Rückschnitt (E-47-12 bis E-47-14, 47-RUECKSCHNITT.md); der Entwurf vom Kopf ed6d884c ist ersetzt, übernommen sind nur Proben, die am neuen Kopf erneut liefen. Scratchpad der Belege: `S` = `C:/Users/Student/AppData/Local/Temp/claude/f797e4cbc4775e2e/1c324769-44e5-4ce3-b3c6-d6b1dab6704f/scratchpad`; jede Belegdatei `S/a11-*.txt` trägt in der ersten Zeile den Kopf, an dem sie lief, und in der letzten `exit=<n>`.

## Umfang

Auditbeginn am Kopf ca8b4806 (Rückschnitt abgeschlossen), danach nur der Pin-Commit c319ac70 (Test, siehe unten). `git diff --stat v1.7.1..HEAD -- . ':!.planning'`: 35 Dateien, +6724/-314. Produktcode im Container: `backend/src/findling/nc/files.py` (+20), `store/repo.py` (+155), `store/schema.sql` (+34), `worker/reconcile.py` (+449). php/: jede `*.php`-Datei Byte für Byte gleich v1.7.1 (`git diff --quiet v1.7.1 HEAD -- php/lib php/appinfo php/templates` exit 0; Baumhash der PHP-Hälfte gleich bdef3ea9 an v1.7.1 und am Kopf, `S/a11-pins-recompute.txt`); geändert sind nur die drei Dependabot-Stände der Entwicklungswerkzeuge (#66 phpunit, #67 psalm, #68 php-cs-fixer), die nicht im Archiv reisen. Keine Änderung an Routen, Controllern, Middleware oder API (`git diff --stat v1.7.1..HEAD -- php/appinfo php/lib backend/src/findling/api backend/src/findling/main.py` leer). Dazu CI (shared-storage-64.yml neu, deploy-harp.yml nur Kommentar, setup-test-nc ein Fallback-Tag für stable35), vier Skripte unter scripts/ci, Doku und Tests. `backend/src` ist seit e6643292 (V-RS-01) unverändert (`git diff --stat e6643292 HEAD -- backend/src` leer), Proben am Code ab diesem Commit gelten für den Kopf.

## Nachprüfung der Befunde des alten Entwurfs

| ID | Befund (alt) | Nachweis am neuen Kopf | Status |
|---|---|---|---|
| V-47-11-01 | Fortsetzung nach der konfigurierten Stunde überspringt Mounts (`_is_done_for_now`) | `_is_done_for_now` und Zyklusmarke entfernt (ce445543, a4fc9354, 10bdf1da; `grep -c "_is_done_for_now\|reconcile_cycle_begun_at" backend/src -r` 0). Stundenprobe am echten Code nach dem Fix: die ersten vier Zeilen byte-gleich zu v1.7.1 (`S/rs-47-11-probe-hour-after3.txt` gegen `S/47-11-probe-hour-v171.txt`, `diff` leer); Regressionstest `test_a_second_cycle_resumed_after_a_stop_in_mount_five_skips_no_mount` grün in `S/a11-pytest-affected.txt` | behoben |
| V-RS-01 | `_close_reoffer` schließt das Zweitangebot mit einem vor dem Merker begonnenen Walk | `_close_reoffer` prüft `started_at >= since` (e6643292); Probe `S/rs-probe-reoffer-resume-m1-after.txt` exit=0 (vorher exit=1), Test `test_a_mount_resumed_from_a_walk_begun_before_the_mark_keeps_it_open` grün in `S/a11-pytest-affected.txt` | behoben |

## Security (ASVS L1)

| Nr | Prüfpunkt | Probe | Ergebnis |
|---|---|---|---|
| 1 | V4: doc-keys-Route unverändert ExApp-geschützt, keine neue Route | Diff über appinfo, lib, api, main.py leer (siehe Umfang); der Container ruft die bestehende Route über `FileList.doc_keys` (seit 1.6.3), php/ gleich v1.7.1 | ok |
| 2 | V5: Wurzelliste nur als Platzhalter, nur ganze Zahlen | eigene Probe `S/probe_store_47_11.py head` am neuen Kopf (`S/a11-probe-store-head.txt`, exit=0): `["101"]`, `[True, 102]`, `[101.0]` je TypeError, `[]` und Liste ohne root_id je ValueError, Anweisung ohne Formatfeld mit genau sechs `?`. `stuck_rows` setzt nur `?`-Platzhalter in Bändern von `_ACL_BAND` zusammen (einzige f-String-SQL im Delta, `S/a11-static-checks.txt`) | ok |
| 3 | V5: PHP-SQL | entfällt: kein PHP-Code im Delta (Rückschnitt) | ok |
| 4 | V7 / B6: Logzeilen nur Zähler, Storage- und Wurzel-ID | alle sechs neuen Logaufrufe im Delta gelesen (`S/a11-static-checks.txt`): Mount-Zeile, Rundenzeile, drei Zeilen des Zweitangebots, Warnung "no answer about %d delete candidates, storage=%d root=%d"; nur `%d`, das einzige `%s` ist der Rundenzustand (Konstante, schon in 1.7.1); keine Datei-ID, kein Pfad, kein Hashwert. Log-Grep-Tests in test_reconcile_mount_bookmarks und test_reconcile_shared_candidates grün (`S/a11-pytest-affected.txt`) | ok |
| 5 | V8: keine Inhalte nach außen | hinzugefügte Zeilen in backend/src ohne URL und ohne HTTP-Client (`grep -ciE 'https?://\|httpx\|aiohttp\|requests\.'` 0, `S/a11-static-checks.txt`); die Gegenprobe fragt nur die eigene Nextcloud über AppAPI | ok |
| 6 | Workflow shared-storage-64.yml | `permissions: contents: read`, alle fremden Actions per 40-stelligem SHA, `persist-credentials: false` an allen sieben Checkouts, keine Secrets, Auslöser nur workflow_dispatch und push auf main mit paths (`S/a11-workflow-checks.txt`); zizmor und actionlint im Docker-Fenster unten | ok |
| 7 | Hilfsskript groupfolders_root_jail.php nur in CI | kein Bezug aus php/lib oder backend/src (`S/a11-static-checks.txt`: 0 Dateien), Dateimodus 100644, wird nur von shared_storage_64.sh in die Wegwerf-Instanz kopiert | ok |

## Bugs

| Nr | Prüfpunkt | Probe | Ergebnis |
|---|---|---|---|
| 8 | Leere Mount-Liste | run_once: `drop_orphan_bookmarks` und Sweep nur bei `found.mounts and not found.discarded`; `_reoffer_of` legt den Merker bei leerer Liste nicht fest; Walk ohne Mount endet ohne Lesezeichen. Tests in test_reconcile_shared_storage grün | ok |
| 9 | Verworfener Eintrag (discarded) | lesbare Storage-ID blockiert nur diesen Storage (`_scopes_of`), nicht lesbare nichts (E-47-11); Lesezeichen, Sweep und Zweitangebot bleiben bei unvollständiger Liste unberührt; Dauerfall-Test grün | ok |
| 10 | Letzter Mount, letzte Seite nach oben offen | Fälle 1 bis 7 aus 47-01 und `test_the_last_page_of_the_highest_root_reads_no_other_team_folder` grün | ok |
| 11 | Verwaiste Paare | `drop_orphan_bookmarks` je Paar bei jeder vollständigen Liste; test_store_reconcile_mounts grün | ok |
| 12 | Downgrade auf 1.7.1 | eigene Probe `S/probe_store_47_11.py v171` mit dem Code des Worktrees v1.7.1 (Importpfad in der Datei) auf der Datenbank des Kandidaten (`S/a11-probe-store-v171.txt`, exit=0): 1.7.1 schreibt und liest sein Lesezeichen per Upsert, `reconcile_mounts` bleibt mit beiden Paaren unberührt. Der Meta-Schlüssel `reoffer_stuck_1_7_2` ist für 1.7.1 ein unbekannter Schlüssel ohne Leser | ok |
| 13 | Gleichzeitiges Öffnen der state.db | eigene Probe (`S/a11-probe-store-head.txt`): zweites `open_store` bei offenem ersten Handle, Lesezeichen je Mount und die Zeile der alten Tabelle bleiben; die hängende Zeile der alten Tabelle zählt für die Fälligkeit nicht | ok |
| 14 | Fortsetzung eines unterbrochenen Zyklus (V-47-11-01) | siehe Nachprüfung oben: Verhalten gleich v1.7.1 | ok |
| 15 | Abschluss des Zweitangebots (V-RS-01) | siehe Nachprüfung oben | ok |
| 16 | Erneute Übergabe von Grabsteinen bei Fortsetzung (Issue-Kandidat 1 des Rückschnitts) | Bewertung unten, Befund I-47-11-01 | LOW, Issue |

### Bewertung Issue-Kandidat 1: Grabsteine bei Fortsetzung und Obergrenze E-47-01

Sachverhalt: setzt ein unterbrochener Zyklus fort, läuft der Abgleich alle übrigen Mounts wieder ab 0 (Verhalten 1.7.1, E-47-12). Ein Grabstein, den der Poller noch nicht aufgehoben hat, ist nicht in `known` und wird erneut als Inhaltsauftrag übergeben (belegt in `test_a_stop_in_mount_four_offers_no_file_twice`: 30000 bis 30002 je zweimal übergeben, die hängenden Dateien genau einmal).

Queue-Semantik (Code gelesen, php/ gleich v1.7.1):
- `_hand_over` ruft `requeue(..., kind=content)`, PHP `QueueMapper::requeueAs` (php/lib/Db/QueueMapper.php ab Zeile 616). Eine Zeile je file_id (eindeutiger Index); vorhandene Zeile: Art auf content, retries 0, Claim freigegeben (Zeile 645 bis 647), keine zweite Zeile.
- Der Poller läuft einen Durchgang nach dem anderen (`run` ruft `run_once` seriell, `_in_flight`) und schreibt das Urteil vor der Quittung (poller.py, Reihenfolge 1 bis 4 im Modulkopf). Eine erneute Übergabe während eines laufenden Durchgangs wird von dessen Quittung gelöscht (dirty false); eine Übergabe nach dem Urteil trifft im nächsten Durchgang den schnellen Pfad (`is_unchanged`, gleicher Inhaltshash): ein Download, keine zweite Extraktion.
- Nicht end-to-end belegt: eine Zeile, die schon auf der OCR- oder Embedding-Spur steht, schaltet `requeueAs` auf content zurück; ob das eine zweite Textextraktion auslöst, misst keine Probe. Die CI-Heilung läuft seit dem Rückschnitt ohne Halt (HEAL_QUIET_MAX 100000) und deckt den Fall mit Halt nicht ab. Die Obergrenze E-47-01 ist damit für den Fall ohne Halt in CI belegt (upgrade-from-1-7-1, nach dem Push), für den Fall mit Halt nur durch die Code-Lesung.

Einstufung: kein Rückschritt gegenüber 1.7.1 (1.7.1 läuft bei Fortsetzung dieselben Mounts erneut und übergibt dieselben Grabsteine, die es dort in einer Schleife ohne Ende erzeugt), kein Security-Befund (keine Rechte, keine Inhalte nach außen, keine Löschung). Schlimmster Fall: eine zusätzliche Extraktion je betroffener Datei je Fortsetzung, einmalig nach dem Update. LOW, nach E-47-14 nicht im Plan behoben, Issue-Entwurf (4) in 47-ISSUES-SPAETER.md.

## Performance

| Nr | Prüfpunkt | Probe | Ergebnis |
|---|---|---|---|
| 17 | Wurzelfilter ohne neuen Index | `S/perf_gone_47_11.py` am neuen Kopf (`S/a11-perf-gone.txt`, exit=0): 200 000 Zeilen (100 000 auf dem geteilten Storage, zehn Wurzeln, dazu ein zweiter Storage gleicher Größe). EXPLAIN QUERY PLAN beider Fassungen `SEARCH files USING INDEX files_storage (storage_id=? AND rowid>?)`, die neue zusätzlich `LIST SUBQUERY` über json_each mit Bloom-Filter. Median aus 25: mittlere Seite 2,50 ms (1.7.1) zu 2,41 ms (1.7.2), letzte Seite 0,22 zu 0,11 ms, ganzer Storage 61,3 zu 28,1 ms. Mengenkontrolle: genau die Zeilen der eigenen Wurzel (50, 50, 10 000) | ok |
| 18 | Kosten der Gegenprobe im Ruhezustand | `test_checked_is_zero_on_a_quiet_instance`, `test_a_single_storage_never_asks_and_deletes_like_171` (doc_key_calls == 0) grün; Einzel-Storage läuft die Anweisung von 1.7.1 | ok |
| 19 | Zweitangebot | ein Merker im Meta-Store, `stuck_rows` einmal je Seite und nur für abgeschriebene Zeilen mit bestätigtem Etag, nach `done` keine Abfrage mehr | ok |

## Threat-Register 47 (T-47-01 bis T-47-25)

| ID | Kategorie | Beleg | Ergebnis |
|---|---|---|---|
| T-47-01 | Repudiation | 47-01: Rot an v1.7.1 im Worktree mit exit in Datei; Stundenprobe an v1.7.1 im Worktree (`S/47-11-probe-hour-v171.txt`) | mitigated |
| T-47-02 | Tampering | Fake schneidet je (storage, root) nach file_id; Fälle 3 und 7 grün, eigene Mengenkontrolle in Punkt 17 | mitigated |
| T-47-03 | Tampering | Punkt 13 (eigene Probe am neuen Kopf) | mitigated |
| T-47-04 | Denial of Service | Punkt 12 (eigene Probe an v1.7.1 am neuen Kopf) | mitigated |
| T-47-05 | Tampering | Punkt 2 (eigene Probe am neuen Kopf) | mitigated |
| T-47-06 | Denial of Service | Migration entfernt (Rückschnitt E-47-12, 0d771fab); php/ gleich v1.7.1, keine Migration im Delta | entfällt |
| T-47-07 | Tampering | Zähler je Mount entfernt (E-47-12); ScanStatsService gleich v1.7.1, Nenner als Issue (1) | entfällt |
| T-47-08 | Denial of Service | kein Schlüsselumbau mehr auf der PHP-Seite (E-47-12); `reconcile_mounts` ist additiv in der SQLite des Containers (Punkt 12) | entfällt |
| T-47-09 | Elevation of Privilege | Punkt 6 | mitigated |
| T-47-10 | Repudiation | Wächter und EXPECT=loop im Gate; Lauf an v1.7.1 nach Freigabe (Abschnitt CI) | offen bis CI |
| T-47-11 | Tampering | accept: Helfer nur in CI und Wegwerf-Instanz, Kopfkommentar warnt, Punkt 7 | accepted |
| T-47-12 | Information Disclosure | 47-REPRO.md nur Zahlen und Kürzel (47-05) | mitigated |
| T-47-13 | Denial of Service | B4 im Docker-Fenster unten | mitigated |
| T-47-14 | Information Disclosure | Punkt 4 | mitigated |
| T-47-15 | Denial of Service | Punkt 11 | mitigated |
| T-47-16 | Tampering | nur absent löscht, keine Antwort beendet die Runde; Tests je Zustand grün | mitigated |
| T-47-17 | Tampering | Punkt 9 | mitigated |
| T-47-18 | Information Disclosure | Punkt 4 | mitigated |
| T-47-19 | Repudiation | Fall 5, nicht gelistete Wurzeln bleiben Kandidaten (`root_id NOT IN json_each`) | mitigated |
| T-47-20 | Denial of Service | Merker je Datei, REOFFER_DONE kehrt nie zurück; Abschluss nur nach Walk unter dem Merker (V-RS-01); test_reconcile_selfheal grün | mitigated |
| T-47-21 | Tampering | Test mit attempts 1290 ohne give_up-Zeile grün | mitigated |
| T-47-22 | Denial of Service | Selbstheilung nur über den normalen Walk mit Ruhe-Tor; `test_the_offers_travel_page_by_page_behind_the_quiet_gate` grün; Wiederholung bei Fortsetzung bewertet in I-47-11-01 | mitigated |
| T-47-23 | Tampering | Gate test_storage_key_audit mit Positivliste, nach dem Rückschnitt neu erhoben mit Positivkontrolle (`S/rs-s6-gate-list-before.txt` messages=8, after 0), grün in `S/a11-pytest-affected.txt` | mitigated |
| T-47-24 | Tampering | upgrade_64_from_1_7_1.sh: `occ integrity:check-app findling` am Release-Archiv muss leer sein (Zeile 322 bis 325); echter Lauf in CI | offen bis CI |
| T-47-25 | Repudiation | `judge_sow` (Zeile 461): gezählte Saat je Teil gegen den Plan, Abweichung oder 0 rot; Fehlzustände im Gate test_shared_storage_steps grün | mitigated |

## Befunde

| ID | Schwere | Befund | Beleg | Status |
|---|---|---|---|---|
| V-47-11-01 | MEDIUM (Rückschritt) | Fortsetzung nach der Stunde überspringt Mounts | siehe Nachprüfung | behoben im Rückschnitt |
| V-RS-01 | MEDIUM | Zweitangebot schließt zu früh | siehe Nachprüfung | behoben im Rückschnitt |
| I-47-11-01 | LOW | Grabsteine werden bei Fortsetzung erneut übergeben; Obergrenze E-47-01 für den Fall mit Halt nur per Code-Lesung | Bewertung oben | Issue-Entwurf (4), E-47-14, blockiert nicht |
| I-47-11-02 | INFO | shellcheck-Stilbefunde in drei Altskripten (Stand v1.7.1, kein CI-Gate) | `S/rs-shellcheck.txt` | Issue-Kandidat 2 des Rückschnitts, blockiert nicht |

Kein offener Befund ab MEDIUM, kein Rückschritt gegenüber 1.7.1, kein Security-Befund.

## Betroffene Python-Tests am Kopf

`S/a11-pytest-affected.txt` (19 Dateien: alle 16 im Delta geänderten Testdateien plus test_upgrade_seed_steps, test_workflow_size, test_workflow_tag_triggers; seriell, kein Gesamtlauf): `843 passed, 7 skipped`, exit=0, keine Warnung.

## Pin-Nachzug (Entscheid Nachzug 47-03b)

`S/a11-pins-recompute.txt` (exit=0): Rezept 40b-baumhash.py über Arbeitsbaum und `git archive` des Kopfes ca8b4806, dazu die unabhängige Kette find, `LC_ALL=C sort`, sed (CRLF zu LF), sha256sum über dasselbe Archiv.

| Hälfte | Kopf (Rezept = Kette) | v1.7.1 (Positivkontrolle, Rezept = Kette) | Pin vorher | Pin nachher |
|---|---|---|---|---|
| backend/src/findling, 83 Dateien | 41604aec | 5495490c | 5495490c | 41604aec |
| php, 148 Dateien | bdef3ea9 | bdef3ea9 | bdef3ea9 | bdef3ea9 (unverändert, php/ gleich v1.7.1) |

Commit c319ac70 `test(47-11): the python tree hash follows the 1.7.2 hotfix of issue 64` (nur backend/tests/test_measurement_scripts.py, Modus 100644). `S/a11-pytest-measurement.txt`: test_measurement_scripts.py `572 passed`, exit=0. Gates zum Commit: `S/a11-pin-ruff.txt`, `-fmt`, `-pyright`, `-vulture` je exit=0.

## Docker-Gates

Fenster (B4, E-47-08) am Kopf c319ac70, seriell, ein Skript (`S/a11_docker_window.sh`), Protokoll `S/a11-docker-window.txt`, Speicher alle 10 s in `S/a11-docker-mem.txt` (Abbruch unter 1 GiB eingebaut, nie erreicht):

- Frei vorher 7 442 948 KiB; Start 16:24:21 UTC (`docker desktop start`, exit 0); frei nach dem Start 5 212 228 KiB.
- PHPUnit (`S/a11-phpunit.txt`, exit=0): `OK (1452 tests, 9091 assertions)`, gleich dem Stand des Rückschnitts (php/ gleich v1.7.1). Frei danach 2 403 372 KiB (WSL-Seitencache, über der Abbruchgrenze).
- `php_gates_docker.sh all` (`S/a11-php-gates-all.txt`, exit=0): Psalm-Taint gegen nextcloud/ocp v33.0.9, v34.0.6, v35.0.3 je 0 Funde, Probe je 3 Funde; php-cs-fixer 0 Verstöße, Probe gesehen; Workflow-Gate grün.
- `php_gates_docker.sh workflows` (`S/a11-php-gates-workflows.txt`, exit=0): zizmor "No findings" (242 ignored), Probe exit 14; actionlint ohne Fund, Probe SC2086.
- Tiefster freier Speicher im Fenster 2 173 912 KiB; vor dem Stopp `docker ps -q` leer; Ende 16:41:25 UTC (`docker desktop stop`, exit 0); frei danach 6 501 644 KiB.

shellcheck: die geänderten Skripte sind seit dem Rückschnitt unverändert (`git diff --stat 32e135d5 HEAD -- scripts` leer), Lauf mit Positivkontrolle `S/rs-shellcheck-changed.txt` exit=0 und `S/rs-shellcheck-probe.txt` (SC2086 gemeldet) gilt.

audited_head: c319ac70b6ec4a48f7a95d866cfe7c5346ea7ba4
status_47_11: audit-done

## CI

Push 47-11 am 2026-12-02 16:49:10 UTC, origin/main 0c011717 bis 22a2b868 (Freigabezeile in 47-FREIGABEN.md, Protokoll `S/a11-push.txt`, Läufe `S/a11-ci-push.txt`). Issue #64 danach weiter offen (`gh issue view 64`: OPEN). Während des Laufs meldete githubstatus.com für Actions "major_outage" (Incident "Webhooks and Actions").

| Workflow | Lauf-ID | Ergebnis | Ursache bei Rot |
|---|---|---|---|
| Python gates | 46928982152 | success | |
| HaRP deploy | 46928982534 | success (stable33, stable34 amd64 und arm, stable35) | |
| Multi-arch image | 46928982446 | success | |
| OpenSSF Scorecard | 46928982440 | success | |
| Security scans | 46928982346 | success | |
| Workflow security lint | 46928982189 | success | |
| Integration | 46928982430 | failure (9 von 10 Jobs grün) | index-search-e2e (sqlite, ubuntu-24.04), Schritt "Install the OCR engine": apt-Installation nach 120 s abgebrochen (exit 124), danach "dpkg was interrupted" (exit 100) in Versuch 2 und 3; Infrastruktur, vor jedem Findling-Code (`S/a11-ci-46928982430-failed.txt`) |
| Resilience | 46928982875 | failure (kill-resume grün) | disk-full (stable34), Schritt "Take the embedding model out of the published image": `docker pull ghcr.io/street1983nk/findling_backend:dev` endet mit "manifests/sha256:56e6...: EOF"; Registry-Abbruch, vor jedem Findling-Code (`S/a11-ci-46928982875-failed.txt`) |
| Shared storage 64 | 46928982399 | failure, alle vier Jobs | erster Lauf dieses Workflows überhaupt; siehe unten |
| PHP and store metadata gates | nicht ausgelöst | | Netto-Diff des Pushs unter php/ ist leer (`git diff 0c011717 22a2b868 -- php` leer), paths-Filter greift nicht; erwartet |

Shared storage 64 (`S/a11-ci-46928982399-failed.txt`, Joblog stable35 `S/a11-ci-ss64-stable35-job.txt`):
- shared-storage-64 (stable33 und stable35), EXPECT=fixed am Kopf: setup, guard (10 Wurzeln auf Storage 1, 1 auf Storage 15), upload (catch-up fertig, 33 von 33 Dateien indexiert) grün; dann `round1: no 'reconcile round walked' within 1200 s` (exit 5). Der Diagnoseschritt zeigt nur die letzten 300 Zeilen des ExApp-Logs, und die bestehen vollständig aus `GET /diagnose`-Zeilen des Samplers; keine Rundenzeile, keine Warnung sichtbar. Ursache aus den vorhandenen Logs nicht bestimmbar.
- upgrade-from-1-7-1 (stable33 und stable35): Abbruch schon in der Aufbauphase am freigegebenen v1.7.1 (Release-Archiv und Image 1.7.1, Integrität sauber), Phase upload mit EXPECT=loop: `the catch-up of 1.5 did not finish within 900 s` (exit 11). Der Kandidat lief hier noch gar nicht.
- Beide Fehler sind deterministisch (je beide Matrix-Einträge gleich) und keine Flakes. Der Upgrade-Job scheitert am Code von 1.7.1, also eher am Testaufbau (Lesen der state.db bzw. Rundenerkennung im CI-Aufbau) als am Kandidaten; belegt ist das nicht.

Kein Rerun, kein Fix ohne Owner-Entscheid. ci_head steht noch nicht.

Fix-Push e930acf6+440fc0f9 (mit e0a47723 gepusht 2026-12-02 19:15 UTC, Freigabezeile in 47-FREIGABEN.md): Läufe zum Kopf e0a47723 alle grün außer Shared storage 64 (46949839221), dort nur stable33 rot:
- upgrade-from-1-7-1 (stable33): exit 13, `occ upgrade` wirft über die shipped App `viewer` (fehlt im Git-Checkout; stable33/34 haben den git-Channel-Guard von stable35 nicht). Fix: viewer-Checkout in `.github/actions/setup-test-nc/action.yml`.
- shared-storage-64 (stable33): exit 7, der Disable/Enable-Toggle nach dem Backend-Start öffnet ein Fenster, ein Poller-Claim bekam 412 vom Content-Gateway und die Datei blieb dauerhaft failed. Fix: Toggle nur noch, wenn `armed.marker` fehlt (Erststart), in `scripts/ci/shared_storage_64.sh` und `scripts/ci/upgrade_64_from_1_7_1.sh`. Ursachenbeleg lokal: `.planning/debug/ss64-ci-round-and-catchup.md`.

Fix-Push 18632d39 (2026-12-02 20:31 UTC, Freigabe über Owner-"weiter" nach Regel hi-heisst-go): alle 8 ausgelösten Workflows grün, darunter Shared storage 64 (46964435525) mit allen vier Matrix-Jobs; Multi-arch image nicht ausgelöst (paths-Filter, kein Backend-Diff). ci_head = 18632d39.

Task 3 Positivkontrolle (Freigabe "Go" 2026-12-03 01:50 UTC, Zeile in 47-FREIGABEN.md): Dispatch shared-storage-64.yml mit findling_ref=v1.7.1, expect=loop, Lauf 47014896710, Ergebnis success auf allen vier Matrix-Jobs. Fremde Lösch-Aufträge an v1.7.1 je Matrix-Eintrag: shared-storage-64 stable33 30 Jobs/30 Tombstones, stable35 30/30; upgrade-from-1-7-1 stable33 30/30, stable35 30/30 (nach Upgrade auf den Kandidaten 0/0). Kontrolle K11 überall 0. PRUEF-07/B8 in CI belegt: der Testaufbau zeigt den Fehler aus #64 am alten Stand und der Kandidat behebt ihn.

Task 5 coverage-e2e (Freigabe "Go" 2026-12-03 02:41 UTC, Zeile in 47-FREIGABEN.md): Dispatch coverage-e2e.yml am Kopf 18632d39, Lauf 47021723552, success auf allen 7 Matrix-Jobs (upgrade-rc1-cf native, gate-queue wrapped+native, upgrade-rc1 native, v1.6.2 native, upgrade native, gate-crawl wrapped).

Abweichung zur Abnahme: `git diff --stat c319ac70 18632d39 -- . ':!.planning'` ist NICHT leer (5 Dateien), aber ausschließlich Testaufbau und Tests (.github/actions/setup-test-nc, .github/workflows/shared-storage-64.yml, scripts/ci/*, backend/tests/test_shared_storage_steps.py) aus den owner-freigegebenen Fix-Pushes nach dem Audit; mit zusätzlichem Ausschluss von .github, scripts/ci und backend/tests ist der Diff leer, der Produktcode am ci_head ist mit dem audited_head byte-gleich.

ci_head: 18632d39463b10dcf1627c0a38a8d52fb9da817b
status_47_11: passed
