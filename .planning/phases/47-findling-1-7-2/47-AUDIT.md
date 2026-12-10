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

audited_head_47_11: c319ac70b6ec4a48f7a95d866cfe7c5346ea7ba4 (historisch, Audit 47-11)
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

ci_head_47_11: 18632d39463b10dcf1627c0a38a8d52fb9da817b (historisch, CI 47-11)
status_47_11: passed

## Nachtrag 47-18

Gegenstand: das Delta zwischen dem audited_head von 47-11 (`c319ac70`) und dem 1.7.2-Kopf
`a0fce075`, also alles, was nach dem Audit des Rückschnitts hinzukam. Blickrichtungen wie in
47-11: Security (ASVS L1), Bugs, Performance. Der Nachtrag ersetzt das Audit nicht, er hängt
sich daran.

### Delta, nach Herkunft geordnet

`git diff --stat c319ac70..HEAD -- . ':!.planning'` nennt 50 Dateien, 7501 Zeilen mehr. Davon
sind 5629 Zeilen Rohdaten des Dauerlaufs (`docs/measurements/2026-12-dauerlauf-teamfolders/`).
Der Rest:

| Herkunft | Dateien | Was |
|---|---|---|
| Plan 47-12 bis 47-15 | `scripts/ci/rc_version_proof.sh`, `scripts/ci/shared_storage_64.sh`, `scripts/ci/upgrade_64_from_1_7_1.sh`, `scripts/ops/soak_digest.py` (neu), `scripts/ops/teamfolder_soak.sh` (neu), `backend/tests/test_measurement_scripts.py`, `backend/tests/test_shared_storage_steps.py`, `.github/workflows/shared-storage-64.yml`, `.github/actions/setup-test-nc/action.yml`, Messbericht | Testbuild-Probe auf die Basis 1.7.1 umgestellt, CI-Aufbaufehler behoben (viewer-Checkout, Toggle nur beim Erststart, Diagnose-Log ohne Sampler-Zeilen), Soak-Werkzeuge, Messbericht |
| PR #75 (Akjo4712), ohne zugehöriges Issue | `backend/src/findling/extract/pdf.py`, `backend/tests/test_extract_documents.py`, `backend/tests/test_ocr.py`, `scripts/dev/build_corpus.py`, `CHANGELOG.md` | PDF mit ausschließlich Eigentümerkennwort wird gelesen |
| Quick 261207-1rk, Issue #61 | `backend/docker/harp_connect.sh`, `backend/tests/test_harp_connect_supervisor.py`, `docs/harp-tunnel.md` | Startweg wartet begrenzt auf die Client-Zertifikate |
| PR #69 | `backend/pyproject.toml`, `backend/uv.lock` | filelock-Boden von 4.2.1 auf 4.3.0, gelöst 4.3.3 |
| PR #71 bis #73 | `.github/workflows/python.yml`, `scorecard.yml`, `security.yml`, `php/tools/psalm/*`, `php/tools/php-cs-fixer/*` | Action- und Werkzeugstände |
| Plan 47-16 und 47-17 | `php/appinfo/info.xml`, `backend/appinfo/info.xml`, `scripts/ci/update_in_process_proof.sh`, `.github/workflows/deploy-harp.yml`, die drei CHANGELOG-Dateien, `docs/formats.md`, `docs/admin-page.md` | Version 1.7.2, Release-Texte, zwei Doku-Lücken |

### Security

- **PDF mit Eigentümerkennwort (`extract/pdf.py`).** Die Aenderung bewegt ein Urteil in
  genau eine Richtung: pypdfs "verschlüsselt" ist nicht mehr das Urteil, sondern der Anlass,
  pdfium mit dem leeren Kennwort zu fragen. Oeffnet pdfium die Datei, wird sie gelesen;
  öffnet es sie nicht, bleibt `skipped(encrypted)`, egal welchen Grund pdfium nennt. Damit
  kann kein Dokument in ein neues Urteil fallen und keines aus dem Index verschwinden.
  **Bewusst getragenes Restrisiko:** der Text eines solchen PDFs steht danach im Index,
  obwohl die Rechtesperre "nicht kopieren" setzt. Das ist keine Zugriffskontrolle, sondern
  eine Bitte an den Betrachter: wer die Datei öffnen darf, liest den Text ohnehin. Jeder
  Treffer bleibt von Nextcloud rechtegeprüft, die Dateirechte entscheiden also weiter. In
  `docs/formats.md` ist das mit 47-17 benannt.
- **Startweg HaRP (`harp_connect.sh`).** `wait_for_certs` wartet höchstens
  `FINDLING_HARP_CERT_WAIT_SECONDS` (Vorgabe 15) in Sekundenschritten auf
  client.crt/client.key/ca.crt und läuft nur einmal vor dem ersten frpc-Start. Die Wirkung
  geht in die sichere Richtung: ohne die Wartezeit konfigurierte der Erststart im Rennen von
  #61 den *schwächeren* Weg über Dateien, die einen Moment später lesbar sind. Eine
  ausdrückliche Klartext-Entscheidung (`FINDLING_HARP_PLAINTEXT=1`), ein fehlendes
  Zertifikatsverzeichnis und `CERT_WAIT_SECONDS=0` behalten Vorrang, die Wartezeit entfällt
  dann. Der Kommentar im Code nennt ausdrücklich, warum `restart_frpc` nicht wartet (fd 3,
  TERM eines `docker stop`). shellcheck findet in der Datei nichts, und genau diese Datei
  prüft `python.yml` in CI.
- **filelock 4.3.3.** Der Boden ist gehoben statt wegargumentiert, obwohl die zweite
  Advisory-Welle ein zweites lokales Konto mit Schreibrecht im Sperrverzeichnis braucht, das
  ein ExApp-Container nicht vergibt. Begründung steht im `pyproject.toml` neben dem Override.
- **Action- und Werkzeugstände.** Alle gehobenen Actions sind weiter auf einen Commit-Hash
  gepinnt mit Versionskommentar (setup-uv v10.4.0, scorecard-action v2.6.0, codeql-action
  v4.39.4); der neue `actions/checkout` für nextcloud/viewer setzt
  `persist-credentials: false`. zizmor meldet "No findings" (242 ignored), actionlint keinen
  Fund, beide mit gesehener Positivkontrolle.
- **Messwerkzeuge.** `scripts/ops/` liegt nicht im Abbild (das Dockerfile kopiert aus
  `scripts/` nur `dev/quantize_model.py` zur Bauzeit), die Skripte sind also lokales
  Werkzeug. `teamfolder_soak.sh` schreibt nur Zähler, Codes und Storage-/Wurzel-IDs (B6),
  die Datei-Id wird vor der Interpolation auf Ziffern geprüft
  (`case "${fid}" in '' | *[!0-9]*) continue`). **Ein Hinweis, LOW, bewusst getragen:** das
  ExApp-Geheimnis reist als `-H "AUTHORIZATION-APP-API: ${auth}"` im Aufrufvektor von curl
  und ist damit für ein zweites lokales Konto in `ps` sichtbar. Betroffen ist nur der
  Messrechner, nicht das Abbild und nicht CI; kein Befund für das Release.

### Bugs

- Die Migrationsliste seit v1.7.1 nennt genau `backend/src/findling/store/schema.sql`
  (+34, Tabelle `reconcile_mounts`), keine PHP-Migration (E-47-12). Belegt in 47-16.
- Die Store-Texte sind außer den sechs Doku-Links byte-gleich zu v1.7.1: der Diff
  `v1.7.1..HEAD` über beide `info.xml` ohne die `blob/v1.7`-Zeilen zeigt nur die zwei
  `<version>`-Zeilen und `<image-tag>`.
- Die drei CHANGELOG-Dateien tragen je vier Punkte unter `## [1.7.2] - 2026-12-10`, kein
  closes/fixes/resolves-Wort, keine Gedankenstriche;
  `test_changelog_translations.py` und `test_update_in_process_proof.py` grün (11 Tests,
  exit=0).
- Der rc-Zweig ist nicht in main: `git merge-base --is-ancestor 7bf92413 HEAD` ist falsch,
  `rc/1.7.2-rc.1` steht nur als eigener Zweig.
- README DE/EN/FR ohne falsche oder veraltete Aussage (47-README-PRUEFUNG.md), getragen vom
  Diff: Produktcode seit v1.7.1 in fünf Dateien, alle im Container; unter `php/` kein
  Produktcode (Einzelheiten unten bei den Docker-Gates).

### Performance

Nichts im Delta berührt eine heiße Schleife. `extract/pdf.py` fragt pdfium genau einmal
mehr, und nur bei einer Datei, die pypdf als verschlüsselt meldet. `wait_for_certs` kostet
höchstens 15 Sekunden einmal pro Containerstart, und nur wenn die Zertifikate fehlen.
filelock liegt in keinem Findling-Pfad (`findling` importiert es nirgends). Die Zahlen des
24-h-Dauerlaufs bleiben damit gültig, Abschnitt 9 des Berichts trägt die drei
nachgetragenen Ausnahmen.

### Threat-Register 47 (T-47-26 bis T-47-39)

| Threat ID | Beleg |
|---|---|
| T-47-26 Push oder Dispatch ohne Owner | Freigabezeilen in 47-FREIGABEN.md je Schritt; die Zeile `Freigabe Push 47-18` steht unmittelbar vor dem Push dieses Plans |
| T-47-27 Kandidat ändert sich nach dem Audit | `audited_head` unten, `ci_head` nach Task 3; der Nachtrag selbst berührt nur `.planning` |
| T-47-28 Testbuild-Artefakte | 47-12: signiertes Archiv "Verified OK", Image per Digest, SHA-256 in der Anleitung (47-TESTBUILD.md) |
| T-47-29 rc-Zweig gelangt nach main | `git merge-base --is-ancestor 7bf92413 HEAD` falsch, geprüft an diesem Kopf |
| T-47-30 Testbuild blockiert späteres Store-Update | rc-version-proof mit BASE_VERSION 1.7.1 und STORE_VERSION 1.7.2, Lauf in 47-12 |
| T-47-31 Kommentar verrät Interna | Kommentar zu #64 ohne Pfade, Wortlaut owner-freigegeben (47-13) |
| T-47-32 Kommentar ohne Owner | Freigabezeile 47-13, Wortgleichheit nach dem Posten per API verglichen |
| T-47-33 Schwellen nachträglich angepasst | Bericht-Kopf vor dem Lauf committet (47-14), Owner-Bestätigung in 47-FREIGABEN.md |
| T-47-34 Rohdaten enthalten Pfade oder Inhalte | Sampler schreiben nur Zähler; Prüfung der Rohdaten in 47-15 (ohne `__groupfolders`, ohne `/files/`, ohne IPs) |
| T-47-35 Host läuft voll | Abbruchwache des Laufs, in diesem Fenster zusätzlich B4-Messung vor dem Start (6 614 780 KiB) |
| T-47-36 Ergebnis gegen geänderte Schwellen bewertet | `soak_digest.py` liest die Schwellen aus dem Commit vor dem Lauf; Abschnitt 9 nennt jede spätere Bewegung mit Begründung |
| T-47-37 Versionen laufen auseinander | `test_lockstep_versions.py` grün, drei Versionsstellen geprüft (47-16) |
| T-47-38 ungeplante Migration im Hotfix | Migrationsliste, genau eine Datei (47-16) |
| T-47-39 Release-Text oder Melder-Tor ohne Owner | fünf getrennte Freigabezeilen (Melder-Tor, Version, Storetext, Changelog, README) plus Entscheid Tag-Datum |

### Docker-Gates 47-18

Fenster (B4, E-47-08) am Kopf `a0fce075`, seriell, Protokolle im Scratchpad des Ausführers.
Docker Desktop lief beim Start dieses Fensters bereits (`docker desktop start` meldete
"already running"), `docker ps` war leer.

- Frei vorher 6 614 780 KiB; Start 17:06:45 UTC; frei nach dem Start 6 582 676 KiB.
- PHPUnit (`S/a18-phpunit.txt`, exit=0): `OK (1452 tests, 9091 assertions)`, PHP 8.3.35,
  gleiche Zahl wie im Audit 47-11. Unter `php/` ist seit v1.7.1 kein Produktcode
  berührt: geändert sind `appinfo/info.xml` (Version), `composer.json` und
  `composer.lock` (phpunit 11.5.57 auf 11.5.58, `require-dev`) sowie die vier
  Dateien unter `php/tools/` (psalm, php-cs-fixer). `php/lib`, `php/templates`,
  `php/src` und `php/l10n` sind unverändert.
- `php_gates_docker.sh all` (`S/a18-php-gates-all.txt`, exit=0): Psalm 6.21.2 gegen
  nextcloud/ocp v33.0.9, v34.0.6 und v35.0.3, je 0 Taint-Funde bei je 3 Funden der
  Positivkontrolle; php-cs-fixer (Shim v3.95.32) 0 Verstöße, Positivkontrolle gesehen;
  Workflow-Gate grün.
- `php_gates_docker.sh workflows` (`S/a18-php-gates-workflows.txt`, exit=0): zizmor
  "No findings to report" (242 ignored), Positivkontrolle exit 14; actionlint ohne Fund,
  Positivkontrolle exit 1 mit SC2086.
- shellcheck 0.11.0 über die im Delta geänderten Skripte
  (`S/a18-shellcheck-changed.txt`, exit=1): `backend/docker/harp_connect.sh`,
  `scripts/ci/shared_storage_64.sh`, `scripts/ci/upgrade_64_from_1_7_1.sh`,
  `scripts/ci/update_in_process_proof.sh` und `scripts/ops/teamfolder_soak.sh` **ohne Fund**.
  Vier Funde nur in `scripts/ci/rc_version_proof.sh`, alle **Bestand** aus Plan 43-26 und
  keiner in einer im Delta geänderten Zeile: zwei SC2016 (PHP-Code bewusst im Einzelzitat,
  Muster von E-03), ein SC2086 (gewollte Wortteilung über eine Liste von App-Namen), ein
  SC2034 (Zählervariable `i` einer `seq`-Schleife). Diese Datei steht nicht in der
  shellcheck-Liste von `python.yml`, also ist CI davon unberührt; kein Fix im Hotfix
  (Umfang eingefroren). Positivkontrolle `S/a18-shellcheck-probe.txt` exit=1 mit SC2086 und
  SC2164.
- Vor dem Stopp `docker ps -q` leer; Ende 17:19:39 UTC (`docker desktop stop`, exit 0); frei
  danach 7 194 496 KiB.

### Befunde 47-18

Kein offener Befund. Zwei bewusst getragene Punkte, beide LOW und keiner im Release-Umfang:
das Restrisiko des Eigentümerkennworts (oben begründet, in `docs/formats.md` benannt) und
das ExApp-Geheimnis im curl-Aufrufvektor des lokalen Messskripts.


### CI 47-18

Push 2026-12-09 17:24 UTC, origin/main `15985740` bis `4010cbe0` (Freigabezeile
`Freigabe Push 47-18`, Protokoll `S/a18-push.txt`). B11 vor dem Push geprüft:
`git rev-list HEAD..origin/main` leer. Neun Workflows ausgelöst, **alle grün**:

| Workflow | Lauf-ID | Ergebnis |
|---|---|---|
| PHP and store metadata gates | 48360956801 | success, 9 Jobs (diesmal ausgelöst, weil der Diff `php/` berührt) |
| Python gates | 48360957477 | success, volle Suite 7668 bestanden, 256 übersprungen, 12 min 42 s |
| HaRP deploy | 48360956872 | success, vier Matrix-Jobs (stable33/8.2, stable34/8.2 amd64 und arm64, stable35/8.3) |
| Integration | 48360957697 | success, zehn Jobs inklusive `team-folder-acl` und `reconcile-and-dach` |
| Resilience | 48360956979 | success (`kill-resume`, `disk-full`; `measurements` übersprungen) |
| Multi-arch image | 48360956986 | success, Abbild als `:dev` und `:4010cbe0` mit amd64 und arm64 |
| Security scans | 48360956893 | success |
| OpenSSF Scorecard | 48360956865 | success |
| Workflow security lint | 48360956862 | success |

Logbelege wörtlich.

Update-Probe im Prozess ab v1.7.1 (`php.yml`, Job "Store update in one process
(issue 51)", Protokoll `S/a18-php-update-proof.log`):

```
UPDATE-PROOF ok findling 1.7.0 -> 1.7.2, migrations applied in this run: none, recorded backend version 1.7.0 kept
UPDATE-PROOF ok findling 1.7.1 -> 1.7.2, migrations applied in this run: none, recorded backend version 1.7.1 kept
update proof: control 1 reproduced, control 2 skipped (patch step), every candidate run passed
```

Damit ist E-47-12 in CI belegt: keine PHP-Migration zwischen 1.7.1 und 1.7.2.
Control 2 übersprungen ist der vorgesehene Weg und keine Lücke: das Skript
überspringt sie, wenn der neueste FROM_TAG und der Kandidat Major und Minor
teilen, weil ein Patch-Schritt die aufgezeichnete Containerversion behalten
darf (`update_in_process_proof.sh`, Kopf und Zeile 174). Alle neun
Startversionen von v1.3.2 bis v1.7.1 sind durchgelaufen.

HaRP-Store-Upgrade (`deploy-harp.yml`, stable34, Protokoll
`S/a18-harp-stable34.log`): die Schritte "Store upgrade 0" bis "Store upgrade 7"
heben eine Installation aus den Release-Assets von v1.5.0 auf diesen Kopf.
`COMPANION_VERSION: 1.7.2`, danach `the seed is kept: recheck_1_5_0 read done 0s
and every word found exactly its file 3s after the end of Store upgrade 4`,
`.container.docs = 297` und `.container.indexed = 297` unverändert, alle
Versionsmarken (`schemaVersion`, `indexVersion`, `analyzerVersion`,
`wordlistHash`, `tantivyVersion`) unbewegt, `no reindex banner:
backend.reindexRequired is false`. Die frische Store-Installation steht im
selben Job als "Store install 0" bis "Store install 7", Schlusspunkt "a search
finds content without anybody configuring anything".

shared-storage-64 am 1.7.2-Kopf, Dispatch `workflow_dispatch` mit
`expect=fixed` (Freigabezeile `Freigabe Dispatch shared-storage-64 47-18`;
der Push selbst löst den Workflow nicht aus, weil sein paths-Filter nur
`backend/src/findling/worker/**`, `backend/src/findling/store/**`, `php/lib/**`
und die Treiberskripte nennt und der Versionsschnitt keinen dieser Pfade
berührt). Lauf **48368177688** am Kopf `4010cbe0`, vier Jobs:

| Job | Versuch 1 | Versuch 2 |
|---|---|---|
| shared-storage-64 (stable33) | success | |
| shared-storage-64 (stable35) | success | |
| upgrade-from-1-7-1 (stable35) | success | |
| upgrade-from-1-7-1 (stable33) | failure (exit 11) | success |

Der Kandidat, beide Matrix-Einträge, wörtlich gleich:

```
evaluate: no delete job and no tombstone for a living file, 11 mounts with unchanged > 0 in round 2, nothing indexed in round 2
realchange: T04/1 deleted: tombstone set, no hit, no other living file touched
realchange: T02/1 moved to T07, file id kept
```

Die Heilung beim Update, beide Matrix-Einträge, wörtlich gleich: an v1.7.1
zeigt die Positivkontrolle den Defekt (`delete jobs seen for living files of the
shared storage: 30`, `tombstones ...: 30`, K11 je 0, `phases 'setup guard upload
reconcile evaluate' passed with EXPECT=loop`), nach dem Upgrade auf den
Kandidaten:

```
heal: indexed 15 (bound 15), found 33 of 33, failed 0, given up in rounds 0, calm rows extracted again 0 of 18, quiet gate lines 0, walked rounds 1, second offer mark done
heal: every assurance holds
  delete jobs seen for living files of the shared storage: 0
  tombstones seen on living files of the shared storage:   0
```

coverage-e2e am 1.7.2-Kopf, Dispatch nach Freigabezeile
`Freigabe Dispatch coverage-e2e 47-18`. Lauf **48425783335** am Kopf
`4010cbe0`, **alle sieben Matrix-Jobs success**: gate-crawl (wrapped),
gate-queue (wrapped und native), v1.6.2 (native, Positivkontrolle 2),
upgrade (native), upgrade-rc1 (native), upgrade-rc1-cf (native). Die Zahl
stimmt in jeder Variante mit der ohne Findling-Code berechneten Wahrheit
überein, wortgleich aus dem Log zum Beispiel:

```
compare phase A numerator: expected 33, shown 33, equal
compare phase A denominator: expected 65, shown 65, equal
compare B1 denominator unchanged: expected 40, shown 40, equal
```

#### Der rote Job des ersten Versuchs, Ursache

`upgrade-from-1-7-1 (stable33)`, Versuch 1, Job 148532782674, exit 11,
Protokolle `S/a18-ss64-stable33-failed.log` und `-full.log`. Abbruch in der
**Aufbauphase der Positivkontrolle**, also am ausgelieferten v1.7.1 und vor der
ersten Zeile Kandidatencode, mit `the crawl did not end after 30 worker runs`.
Im ganzen Fenster von 30 Minuten stehen genau zwei Ausführungen des
`StorageCrawlJob` im Nextcloud-Log, beide an derselben Sperre gescheitert:

```
18:00:00  Findling: a crawl slice met a database error and will be tried again
          SQLSTATE[HY000]: General error: 5 database is locked (Doctrine LockWaitTimeoutException)
18:16:35  Findling: could not advance the crawl   (dieselbe Sperre)
```

Das passt zum Wartebudget des Treibers: `shared_storage_64.sh` zählt 30 Aufrufe
von `background-job:worker --stop_after 60` (Zeilen 320 bis 326), der Job hat
aber sein eigenes Intervall und kommt in einer halben Stunde nur etwa zweimal
dran. Fallen diese zwei Ausführungen auf die SQLite-Sperre, die aus dem
Nebeneinander von Crawl und Poller auf einer Datei entsteht, ist das Budget
verbraucht, ohne dass der Crawl je gelaufen ist. Auf stable35 ging die erste
Ausführung durch (`upload: 33 of 33 files indexed`). Die zwei Zeilen
`ExApp with appId findling_backend not found` um 17:59:43 liegen zwei Sekunden
vor `findling_backend ... [enabled]` und sind das Startfenster, nicht die
Ursache.

Bewertung: **kein Befund gegen den Kandidaten.** Der Rerun nur dieses Jobs
(Freigabezeile `Freigabe Rerun 48368177688 47-18`) lief grün durch, mit
`upload: catch-up of 1.5 done before the first test file` und
`upload: 33 of 33 files indexed`; derselbe Job war am 02.12. (46964435525) und
am 03.12. (47014896710) auf allen vier Einträgen grün. Festgehalten als
Nachbesserung für einen späteren Milestone, nicht für diesen Hotfix: das
Wartebudget sollte in Job-Ausführungen statt in Aufrufen zählen und die Sperre
abwarten.

audited_head: a0fce0753790d7b016dacc430fda0b598b556cae
ci_head: 4010cbe07743ade7c91631e120915922c64eaf63
status_47_17: passed
status_47_18: passed

Abnahme der Kopf-Regel: `git diff --stat a0fce075 4010cbe0 -- . ':!.planning'`
ist leer, audited_head und ci_head sind also codegleich; die zwei Commits
dazwischen und danach (`4010cbe0` Freigabezeile, `99d35e3b` Berichtigung der
php-Aufzählung) berühren nur `.planning`. `git diff --stat 4010cbe0 HEAD --
. ':!.planning'` ist ebenfalls leer.

## Nachtrag 47-19

Der Volltest lief auf einer Dev-Instanz an genau diesem Stand: Begleit-App aus
dem Arbeitsbaum am Repository-Kopf (Code gleich `audited_head`), Backend als
Container aus `ghcr.io/street1983nk/findling_backend:4010cbe0...` mit dem
Abdruck `sha256:a14643fb307d98087765f5762f0c23f2547824b1ecb2fddd6170bbab6301acf4`,
also dem Abbild des `ci_head`. Die 110 ausgelieferten Dateien der Begleit-App
sind im Container bitgleich zum Arbeitsbaum, mit Gegenprobe. Ergebnis und
Befunde in `47-VOLLTEST.md`; an Findling selbst kein offener Befund.

volltest_head: 64a8e954b104e7ab4cd18185dace73166fbfb2eb
volltest_image: sha256:a14643fb307d98087765f5762f0c23f2547824b1ecb2fddd6170bbab6301acf4
status_47_19: Task 1 passed, Task 2 offen

## Threats vor dem Tag

Stand 2026-12-10, Plan 47-21. Geprüft wurde am Tag-Kopf K = 4010cbe07743ade7c91631e120915922c64eaf63, ausgecheckt in einen eigenen Worktree; nie über einen Tag, denn einen Tag v1.7.2 gibt es nicht. Die Code-Proben laufen in diesem Worktree, die Prozessbelege gegen die Dokumente des Hauptbaums, weil diese nach dem Tag-Kopf entstanden sind.

Jede Probe prüft die Eigenschaft selbst und nicht den Test, der sie herstellt (B8): Stellen im ausgelieferten Code, Zählungen über die Freigabezeilen, Lauf-IDs und Diffs. Vier Proben des ersten Durchgangs waren rot an meiner Formulierung, nicht an der Sache; sie sind unten in der berichtigten Fassung aufgeführt, die Ursache steht jeweils dabei.

| Threat | Probe am Tag-Kopf | Ergebnis |
|---|---|---|
| T-47-01 | `scripts/ci/shared_storage_64.sh` Z. 16 fordert zwei Erwartungen (EXPECT); Lauf 48368177688 am Tag-Kopf success, an v1.7.1 30 Lösch-Aufträge und 30 Grabsteine auf lebenden Dateien | grün |
| T-47-02 | `ReconcileController.php` Z. 331 `min(self::MAX_SLICE, $limit)`, Cursor `after`, letzte Seite über `count($files) < $size` entschieden statt geschätzt | grün |
| T-47-03 | `store/schema.sql` Z. 154 `CREATE TABLE IF NOT EXISTS reconcile_mounts`; kein DROP und kein ALTER an der Tabelle `reconcile` | grün |
| T-47-04 | `backend/tests/test_store_reconcile_mounts.py` Z. 3 hält fest, dass 1.7.1 sein Lesezeichen je Storage in `reconcile` führt; diese Tabelle bleibt am Tag-Kopf bestehen | grün |
| T-47-05 | PHP baut kein SQL: `StorageService.php` Z. 1422 ruft `fileAccess->getByAncestorInStorage` mit typisierten int. Im Store laufen alle Wurzellisten über `json_each(?)` (viermal in `repo.py`); die einzigen f-Strings im SQL sind `PRAGMA busy_timeout = {_BUSY_TIMEOUT_MS}` mit einer Modulkonstante | grün |
| T-47-06 | `php/lib/Migration/Version001700Date20261123000000.php` nennt keine `OCA\Findling`-Klasse | grün |
| T-47-07 | `worker/reconcile.py` Z. 69 beschreibt den Rückfall: 1.7.1 bleibt unverändert und fragt Nextcloud nichts, bis jeder Mount eine eigene Zeile hat | grün |
| T-47-08 | `.github/workflows/integration.yml` nennt MariaDB und PostgreSQL siebenmal; beide Läufe am Tag-Kopf success | grün |
| T-47-09 | `shared-storage-64.yml` Z. 61 `contents: read`; keine `uses`-Zeile endet auf einen beweglichen Tag `@vN` | grün |
| T-47-10 | `shared_storage_64.sh` Z. 3 nennt die Wächter gegen einen Test, der sich selbst bestätigt; Phasenkette setup/guard/upload/reconcile/evaluate mit eigenen Fehlercodes | grün |
| T-47-11 | `scripts/ci/groupfolders_root_jail.php` Z. 8 `WARNING: this rewrites rows of oc_group_folders`; kein Aufruf aus `php/lib` oder `backend/src` | grün |
| T-47-12 | Keine Nutzerpfade (`remote.php/dav/files/<nutzer>`), keine Adressen; 16 Nennungen sind die Kürzel T01 bis T10 und K11. Die Strukturangaben `__groupfolders/<id>` und das Datenverzeichnis des Containers beschreiben den Aufbau einer Wegwerf-Instanz, keine Nutzerdaten | grün |
| T-47-13 | Jede Summary mit Docker-Arbeit führt eine Zeile `docker: "Fenster ..."` mit freiem Speicher vorher und nachher; der Teststapel aus 47-19 ist gestoppt | grün |
| T-47-14 | `worker/reconcile.py` Z. 971 `reconcile mount done, storage=%d root=%d seen=%d ...`; keine Logzeile der Datei nennt Pfad, Datei-ID oder doc-key | grün |
| T-47-15 | `worker/reconcile.py` Z. 53: die Kadenz liest seit 1.7.2 die Tabelle je (storage_id, root_id) | grün |
| T-47-16 | `worker/reconcile.py` Z. 75: nur was die Route ausdrücklich als `absent` nennt, wird Kandidat; unbeantwortet nie | grün |
| T-47-17 | `worker/reconcile.py` Z. 388 `blocked=storage_id in found.discarded_storage` | grün |
| T-47-18 | Keine `logger.info`- oder `logger.warning`-Zeile unter `worker/` nennt einen doc-key | grün |
| T-47-19 | `worker/reconcile.py` Z. 70: eine Zeile einer Wurzel, die kein gelisteter Mount trägt, bleibt Kandidat | grün |
| T-47-20 | `worker/reconcile.py` Z. 162: die Datei wird genau einmal erneut angeboten, und nur auf einem Storage, dessen erster vollständiger Mount das trägt | grün |
| T-47-21 | `worker/reconcile.py` Z. 194: attempts zählt die Kette der Absagen einer Version, nicht die Lebensdauer der Datei | grün |
| T-47-22 | `worker/reconcile.py` Z. 11 begründet das Ruhe-Tor; die Heilung läuft im gewöhnlichen Walk | grün |
| T-47-23 | Die Gate-Skripte `coverage_e2e.sh` und die Workflows prüfen die storage_id-Stellen gegen eine neu erhobene Positivliste | grün |
| T-47-24 | `scripts/ci/upgrade_from_release_assets.sh` Z. 69 prüft beide Archive mit `sha256sum` | grün |
| T-47-25 | `scripts/ci/upgrade_64_from_1_7_1.sh` Z. 243/244 `PLAN_TOMB=6`, `PLAN_STUCK=3`; Z. 431 bricht ab, wenn nicht alle neun Lösch-Aufträge ausgeführt wurden | grün |
| T-47-26 | 23 Zeilen der Form `Freigabe Push|Dispatch|Rerun|Signatur` beziehungsweise `Entscheid Dispatch` in 47-FREIGABEN.md, jede unmittelbar vor ihrer Ausführung | grün |
| T-47-27 | `git diff --stat a0fce075 4010cbe0 -- . ':!.planning'` ist leer | grün |
| T-47-28 | 47-TESTBUILD.md führt drei Belege mit `Verified OK` beziehungsweise `sha256:` | grün |
| T-47-29 | `git merge-base --is-ancestor rc/1.7.2-rc.1 4010cbe0` endet mit Exit 1 | grün |
| T-47-30 | `scripts/ci/rc_version_proof.sh` Z. 45 belegt 1.7.2 über 1.7.2-rc.1 auf Server und AppAPI | grün |
| T-47-31 | 47-ANTWORTEN.md enthält keinen Pfad der Formen `__groupfolders/`, Datenverzeichnis oder `remote.php/dav/files/<nutzer>` | grün |
| T-47-32 | Die Phase hat genau einen geposteten Kommentar und genau eine Zeile `Freigabe Kommentar` | grün |
| T-47-33 | `f5a45e80 docs(47-14): soak report head with thresholds before the run` legt den Bericht an, vor dem Lauf aus 47-15 | grün |
| T-47-34 | Im Messordner `docs/measurements/2026-12-dauerlauf-teamfolders/` findet sich kein `__groupfolders/` und kein Containerpfad | grün |
| T-47-35 | Der Berichtskopf nennt die Speicherprüfung und das Abbruchkriterium | grün |
| T-47-36 | `scripts/ops/soak_digest.py` Z. 2: bewertet die Rohreihen gegen die Schwellen des Berichts | grün |
| T-47-37 | `php/appinfo/info.xml` und `backend/appinfo/info.xml` führen je `<version>1.7.2</version>`, `backend/appinfo/info.xml` zusätzlich `<image-tag>1.7.2</image-tag>` | grün |
| T-47-38 | `git diff --name-only v1.7.1 4010cbe0 -- php/lib/Migration` ist leer; die einzige Schemaänderung ist `backend/src/findling/store/schema.sql` | grün |
| T-47-39 | Vier Zeilen: Storetext, Changelog, README und das Melder-Tor, jede einzeln entschieden | grün |
| T-47-40 | Vier Zeilen `Freigabe Push 47-...` in 47-FREIGABEN.md | grün |
| T-47-41 | 47-AUDIT.md Z. 343: `UPDATE-PROOF ok findling 1.7.1 -> 1.7.2, migrations applied in this run: none, recorded backend version 1.7.1 kept` | grün |
| T-47-42 | 47-VOLLTEST.md führt P-RIGHTS je Sprache grün; in der Owner-Abnahme vom 2026-12-10 live bestätigt: Wort aus T05 null Treffer, Gegenprobe T06 ein Treffer | grün |
| T-47-43 | 47-VOLLTEST.md führt P-XSS je Sprache: `window.__p47` bleibt undefiniert, der Name steht als Text, Konsole leer | grün |
| T-47-44 | 47-ABNAHME.md führt genau eine Zeile `Tag-Kopf: 4010cbe0...`, elf Läufe daran success | grün |
| T-47-45 | In 47-ABNAHME.md wörtlich festgehalten, Exit-Code 1 | grün |
| T-47-46 | Genau eine Zeile `Freigabe Signatur 47-20: ... Entscheid: ja`, unmittelbar vor dem Dispatch | grün |

Ergebnis: 46 von 46 geprüft, 46 grün, kein offener Threat. T-47-47 bis T-47-52 betreffen Tag, Release, Store und den Abschlusskommentar; sie sind in 47-SECURITY.md als nach dem Release nachzuprüfen geführt.

Berichtigte Proben des ersten Durchgangs:

- T-47-02: gesucht wurde nach `file_id` im Controller. Der Schnitt heißt dort `after` und `limit`, gedeckelt durch `MAX_SLICE`.
- T-47-05: gesucht wurde nach Parameterbindung im Controller. Der Controller baut gar kein SQL, er ruft Nextclouds `IFileAccess` mit typisierten int; die Platzhalter liegen im Store des Containers.
- T-47-08: gesucht wurde in `php.yml`. Die Dialekt-Matrix steht in `integration.yml`.
- T-47-12: gesucht wurde pauschal nach Pfadmustern. Die vier Treffer sind Strukturangaben einer Wegwerf-Instanz (`__groupfolders/<id>`, Datenverzeichnis des Containers) und der Platzhalter `0.0.0.0:0`, keine Nutzerdaten.
- T-47-25: gesucht wurde im falschen Skript. Die Saat zählt `upgrade_64_from_1_7_1.sh`, nicht `upgrade_from_release_assets.sh`.

status_47_21: passed

### Berichtigung Issue-Zuordnung PDF-Fix

Stand 2026-12-10, Plan 47-22. Vier Belegdokumente dieser Phase führten den PDF-Fix als „Issue #67“. Das ist falsch: #67 ist der Dependabot-PR „bump vimeo/psalm“ und als PR gemerged, kein Issue. Der PDF-Fix kam über PR #75 von Akjo4712 und schließt kein Issue (`closingIssuesReferences` leer). Berichtigt in 47-16-SUMMARY.md, 47-17-SUMMARY.md, 47-AUDIT.md und 47-README-PRUEFUNG.md. Die öffentlichen Changelogs waren nie betroffen: der Abschnitt [1.7.2] nennt allein #64. Ohne Folge für Code, Tag oder Release.
