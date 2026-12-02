---
phase: 47-findling-1-7-2
plan: 04
subsystem: CI-Testaufbau (scripts/ci, Workflow, setup-test-nc)
tags: [issue-64, pruef-07, team-folders, root-jail, ci, guard]
requires:
  - "47-01: Vertrag Logzeile 'reconcile mount done, storage=%d root=%d seen=%d unchanged=%d stale=%d missing=%d checked=%d'"
  - "47-02: Tabelle reconcile_mounts neben der alten Tabelle reconcile"
provides:
  - "scripts/ci/groupfolders_root_jail.php: Team Folders in den Root-Jail auf dem Storage des Datenverzeichnisses"
  - "scripts/ci/shared_storage_64.sh: Phasen setup, guard, upload, reconcile, evaluate, realchange; EXPECT loop|fixed; Exit-Codes je Phase"
  - ".github/workflows/shared-storage-64.yml: Matrix stable33/stable35, Eingaben findling_ref und expect"
  - "setup-test-nc: groupfolders-Fallback stable35 -> v23.0.2"
  - "backend/tests/test_shared_storage_steps.py: Gate mit laufendem Wächter, laufender Auswertung und Positivkontrolle"
affects: [47-05, 47-06, 47-11, 47-15]
tech-stack:
  added: []
  patterns:
    - "Umgebungs-Haken (OCC, NCSQL, STATEDB, EXAPP_LOG_CMD, EXAPP_URL, BACKEND_CTL, PHP_RUN, ROOT_JAIL_PHP, CURL), damit derselbe Treiber in CI und lokal läuft"
    - "Abgleichsrunde fällig machen wie coverage_e2e.sh (age_sweep_stamp): Backend stoppen, finished_at altern, neu starten"
    - "Lösch-Aufträge während der Runden stichprobenartig sammeln (Queue-Zeilen und Tombstones auf lebenden Dateien), nur Zahlen ausgeben"
key-files:
  created:
    - scripts/ci/groupfolders_root_jail.php
    - scripts/ci/shared_storage_64.sh
    - .github/workflows/shared-storage-64.yml
    - backend/tests/test_shared_storage_steps.py
  modified:
    - .github/actions/setup-test-nc/action.yml
decisions:
  - "47-04: Tombstones über die vorhandene Container-Route GET /diagnose (deletedAt als Zahl), nicht über die Admin-Diagnose der PHP-Seite, die deletedAt nicht weitergibt"
  - "47-04: EXPECT=loop gilt als gezeigt, wenn Queue-Löschzeilen ODER Tombstones auf lebenden Dateien fremder Team Folders gesehen wurden (der Poller kann schneller sein als jede Stichprobe)"
  - "47-04: Vor dem ersten Testupload wartet der Treiber den Nachhol-Zyklus von 1.5 (recheck_1_5_0=done) ab, sonst läuft auf einer frischen Instanz eine unkontrollierte Runde über die Testdateien"
  - "47-04: stable35 im neuen Workflow mit PHP 8.3 (lib/versioncheck.php von stable35 verlangt 8.3)"
metrics:
  duration: "ca. 25 min"
  completed: 2026-12-02
  tasks: 2
  files: 5
---

# Phase 47 Plan 04: Testaufbau 10 Team Folders auf einem Storage Summary

Treiber und PHP-Helfer für den Aufbau des Melders von #64 (zehn Team Folders im Root-Jail auf einem Storage, K11 als Kontrolle auf eigenem Storage), mit Wächter auf oc_mounts und GET /mounts, zwei Erwartungsmodi und einem eigenen Workflow auf stable33 und stable35; der Gate-Test führt Wächter und Auswertung mit Stubs wirklich aus und ist gegen eine Skriptkopie ohne Wächter rot.

## Tasks

| Task | Name | Commit | Dateien |
|------|------|--------|---------|
| 1 | Root-Jail-Helfer und Treiber mit Wächtern und Erwartungsmodi | db47f603 | scripts/ci/groupfolders_root_jail.php, scripts/ci/shared_storage_64.sh |
| 1 (Nachtrag) | Ausführbar-Bit und shellcheck-Befunde (Rule 1) | fb54bbc8 | scripts/ci/shared_storage_64.sh |
| 2 | Workflow, Fallback stable35, Gate-Test | 63cc594a | .github/workflows/shared-storage-64.yml, .github/actions/setup-test-nc/action.yml, backend/tests/test_shared_storage_steps.py |

## Was gebaut ist

**groupfolders_root_jail.php** (Aufruf `php <pfad> <ids>` im Server-Verzeichnis): lädt groupfolders, prüft die Signatur von `FolderStorageManager::initRootAndStorageForFolder` per Reflection auf `(int, bool, array)` (in v21.0.15, v22.0.6 und v23.0.2 gleich, Quelltext der drei Tags am 02.12. gelesen; FolderManager::createFolder setzt in v21 und v23 `separate-storage => true`), entfernt die drei leeren Verzeichnisse files, trash, versions des getrennten Layouts unter `<datadirectory>/__groupfolders/<id>` (sonst zeigte der Root-Jail sie als Unterordner), ruft `initRootAndStorageForFolder($id, false, [])`, schreibt storage_id, root_id und `{"separate-storage":false}` und liest die Zeile zurück. Ein Ordner, der schon im Root-Jail ist, wird nur gemeldet. Ausgabe je Ordner `folder=<id> storage=<s> root=<r>`; Exit 1 mit Klartext bei jedem Fehler, 2 bei falschem Aufruf (im php:8.3-Container belegt: ohne Argument, `abc`, `0` je exit 2; ohne lib/base.php exit 1).

**shared_storage_64.sh**, Phasen und Exit-Codes:

| Phase | Code | Inhalt |
|---|---|---|
| setup | 3 | zwei Nutzer, Gruppe (noch ohne Ordner), T01 bis T10 und K11 (per Mountpunkt wiedergefunden), Root-Jail für T01 bis T10, dann Gruppe an die Ordner, `occ files:scan --all` und PROPFIND je Nutzer |
| guard | 1 | `SELECT storage_id, COUNT(DISTINCT root_id) FROM oc_mounts WHERE mount_provider_class LIKE '%GroupFolders%Mount%MountProvider' GROUP BY storage_id`: genau zwei Storages, einer mit 10, einer mit 1; GET `/ocs/v2.php/apps/findling/mounts` mit AppAPI-Kopfzeilen: 10 Einträge mit 10 verschiedenen rootId auf dem geteilten Storage; sonst `::error::` und exit 1 |
| upload | 4 | Backend ohne Abgleich neu starten, Saatdatei im Home von Nutzer a, Crawl, Nachhol-Zyklus von 1.5 abwarten, je Ordner 3 Textdateien per WebDAV, warten bis alle 33 laut GET /diagnose `indexed` ohne Tombstone sind |
| reconcile | 5 | zwei Runden: Backend stoppen, finished_at in `reconcile` und `reconcile_mounts` (wo vorhanden) um 3 h altern, Start mit `FINDLING_RECONCILE_ENABLED=true`, `FINDLING_RECONCILE_MIN_INTERVAL_HOURS=1`, warten auf `reconcile round walked`, Queue leerlaufen lassen; währenddessen alle 5 bis 10 s Stichprobe |
| evaluate | 6 | Zahlen je Runde (missing, indexed), gesehene Lösch-Aufträge und Tombstones auf lebenden Dateien (geteilt und K11); K11 muss in beiden Modi 0 haben; loop: Summe geteilt > 0; fixed: 0, jede der 11 Team-Folder-Wurzeln mit `reconcile mount done ... unchanged>0` in Runde 2, indexed in Runde 2 gleich 0 |
| realchange | 7 | nur fixed: T04/1 löschen, Runde, Tombstone gesetzt und 0 Treffer für beide Mitglieder, kein anderer lebender Treffer; aus dem Papierkorb wiederherstellen und T02/1 nach T07 verschieben (Datei-ID muss gleich bleiben), Runde, kein Lösch-Auftrag für die verschobene Datei, beide wieder `indexed` ohne Tombstone und je 1 Treffer |
| Aufrufehler | 2 | EXPECT oder PHASES unbekannt |

Ausgaben: nur Zahlen, Ordnerkürzel und Dateinummern im Ordner (`T04/1`); Marker-Wörter und Datei-IDs bleiben in STATE_DIR.

**Workflow shared-storage-64.yml**: workflow_dispatch mit `findling_ref` (leer = auslösender Commit) und `expect` (choice fixed/loop, Standard fixed), push auf main mit paths-Filter (worker/**, store/**, php/lib/**, beide Skripte, der Workflow selbst); Matrix stable33/PHP 8.2 und stable35/PHP 8.3; `permissions: contents: read`; drei Checkouts mit `persist-credentials: false`: Server, `findling-harness` (auslösender Commit, liefert Skripte und die Composite Action), `findling-src` (`ref: ${{ inputs.findling_ref || github.sha }}`, liefert beide App-Hälften). Die Action kommt aus findling-harness, damit die Positivkontrolle an v1.7.1 den neuen stable35-Fallback hat; v1.7.1 enthält scripts/ci/apt_install.sh, das die Action über findling-src ruft (geprüft). `FINDLING_RECONCILE_ENABLED: 'false'` auf Job-Ebene wie in coverage-e2e.yml. deploy-harp.yml unberührt (508 679 Byte).

**setup-test-nc**: `stable35) tag='v23.0.2'`, Kommentar mit Lesedatum 02.12.2026 (Release vom 23.11.2026; Asset `groupfolders-v23.0.2.tar.gz` per API bestätigt).

## Belege (Dateien im Scratchpad, bleiben liegen)

Pfad: `C:/Users/Student/AppData/Local/Temp/claude/f797e4cbc4775e2e/1c324769-44e5-4ce3-b3c6-d6b1dab6704f/scratchpad/`

| Datei | Inhalt | exit |
|---|---|---|
| pytest-47-04-first.txt | erster Lauf test_shared_storage_steps.py, 25 passed | exit=0 |
| pytest-47-04.txt | Plan-Verify (test_shared_storage_steps.py + test_workflow_size.py), 27 passed | exit=0 |
| pytest-47-04-workflow-gates.txt | test_workflow_pins, _contexts, _tag_triggers, test_ci_apt_timeouts, test_lockstep_versions, 101 passed | exit=0 |
| gates-47-04.txt | B3 roter Lauf: ruff 2x ISC004, ruff format 1 Datei, pyright 1 Fehler (`.get(True)` auf dict[str, Any]), vulture grün | exit=1 / exit=1 / exit=1 / exit=0 |
| gates-47-04-green.txt | B3 nach Korrektur: ruff, ruff format, pyright (0 errors), vulture | exit=0 viermal |
| pytest-47-04-final.txt | Verify nach den Gate-Korrekturen, 27 passed | exit=0 |
| workflow-gate-47-04.txt | `php_gates_docker.sh workflows`: zizmor ohne Befund ab medium (Probe exit 14), actionlint ohne Befund (Probe SC2086) | exit=0 |
| shellcheck-47-04.txt | shellcheck 0.11.0 `--severity=style` (Image rhysd/actionlint 1.7.12): SC2034 `try`, SC2013 | exit=1 |
| shellcheck-47-04-green.txt | nach Korrektur | exit=0 |
| phplint-47-04.txt | `php -l` des Helfers in php:8.2-cli und php:8.3-cli | exit=0 zweimal |
| pytest-47-04-after-shellcheck.txt | Verify nach den shellcheck-Korrekturen, 27 passed | exit=0 |

Gate-Inhalt (27 Fälle mit test_workflow_size): Wächter läuft mit gestubbter Datenbank und gestubbtem curl auf der richtigen Antwort (exit 0) und auf sieben falschen (9 Wurzeln, jeder Ordner eigener Storage, zwei Storages zu 5, keine Kontrolle, /mounts mit 9, /mounts mit doppelter Wurzel, /mounts ohne JSON; je exit 1). **Positivkontrolle:** eine im Test erzeugte Kopie ohne den Block `# >>> guard` bis `# <<< guard` liefert Befunde in der Textprüfung, und alle sieben falschen Aufbauten laufen dort mit exit 0 durch, werden also als sieben Befunde gemeldet. Die Auswertung läuft auf vorbereiteten Zahlen: loop grün mit 27 Lösch-Aufträgen, grün nur mit Tombstones, **rot ohne beides** (exit 6); fixed grün ohne Befund, rot bei je einem Lösch-Auftrag, einem Tombstone, unchanged=0, indexed=3 in Runde 2; K11 mit Lösch-Auftrag in beiden Modi rot; falsches EXPECT oder PHASES exit 2. Statisch: Matrix, Eingaben, getrennte Checkouts, Action aus findling-harness, install-groupfolders, push-Pfade, Fallback stable35.

Docker-Fenster (B4): Start 2026-12-02 11:50:22 UTC, frei vorher 7 302 244 KiB (vor der Entscheidung 7 112 188 KiB); Docker Desktop lief vorher nicht, kein anderer Container; Ende 11:51:49 UTC mit `docker desktop stop`, frei direkt danach 5 384 152 KiB, eine Minute später 7 221 504 KiB. Im Fenster nur: workflow gate, shellcheck, php -l und die Fehlerpfade des Helfers.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Ausführbar-Bit fehlte im ersten Commit, zwei shellcheck-Befunde**
- **Gefunden:** Task 2 (shellcheck im Docker-Fenster, danach `git diff --cached`)
- **Ursache:** `git commit -- <pfade>` übernimmt auf Windows (core.filemode=false) den Modus aus dem Arbeitsbaum, nicht das vorher per `update-index --chmod=+x` gesetzte Bit; HEAD stand auf 100644. shellcheck: Schleifenvariable `try` unbenutzt (SC2034), `for fid in $(cut ...)` (SC2013).
- **Fix:** Commit über den Index mit 100755; `for _ in`, `while IFS=$'\t' read -r -u 3 ...` statt Wortaufteilung.
- **Commit:** fb54bbc8

**2. [Rule 1 - Bug] Route heißt nicht /reconcile/mounts**
- Der Plan nennt "GET /reconcile/mounts"; die Route ist `GET /ocs/v2.php/apps/findling/mounts` (ReconcileController.php, ApiRoute url '/mounts', ExAppRequired, EX-APP-ID muss findling_backend sein). Treiber und Gate nutzen den echten Pfad.

**3. [Rule 2 - Kritisch] Nachhol-Zyklus von 1.5 vor dem ersten Testupload**
- **Befund:** reconcile.py `run(once=True)` (Z. 470-528) und catchup.py: auf einer frischen Instanz läuft ein Abgleichszyklus auch bei `FINDLING_RECONCILE_ENABLED=false`. Liefe er über die Testdateien, entstünde an 1.7.1 eine ungezählte Runde vor den gemessenen.
- **Fix:** Phase upload legt zuerst eine Saatdatei im Home an (damit state.db existiert), fährt den Crawl, wartet auf `recheck_1_5_0=done` (Schlüssel und Wort aus `${SRC}/backend/src/findling/store/repo.py` gelesen, wie coverage_e2e.sh wait_for_catchup) und lädt erst dann.

**4. [Rule 3 - Blockierend] Zweite Runde fällig machen**
- `FINDLING_RECONCILE_MIN_INTERVAL_HOURS=1` allein macht Runde 2 erst nach einer Stunde fällig (und Runde 1 nach dem Nachhol-Zyklus ebenso). Belegter Weg aus coverage_e2e.sh (age_sweep_stamp): Backend stoppen, finished_at um 10 800 s altern (mehr als zweimal das Intervall, damit die Vorzugsstunde egal ist), neu starten. Gilt für beide Tabellen, je nachdem welche existiert.

**5. [Rule 2 - Kritisch] Tombstones über GET /diagnose des Containers**
- Die Admin-Diagnose der PHP-Seite (AdminViewService::diagnosis) gibt deletedAt nicht weiter und antwortet bei Queue- oder PHP-Urteil schon vorher. Der Treiber fragt deshalb die vorhandene Container-Route `/diagnose` (deletedAt als Zahl) mit AppAPI-Kopfzeilen über EXAPP_URL. Eine leere oder kaputte Antwort heißt "unreadable" und zählt nie als Tombstone (erste Fassung hätte ein leeres deletedAt in realchange als gesetzt gelesen).

**6. [Rule 2 - Kritisch] Lösch-Aufträge werden gesammelt, nicht einmal gezählt**
- Der Poller entfernt eine ausgeführte Queue-Zeile sofort; eine einmalige Zählung in evaluate fände an 1.7.1 vermutlich 0 und wäre wertlos rot. Der Treiber sammelt während jeder Runde und beim Leerlaufen die IDs mit Lösch-Zeile und die IDs mit Tombstone auf lebenden Dateien; evaluate zählt verschiedene IDs. Der in Phase realchange wiederhergestellte Datei-Tombstone ist als einziger erwartet und wird dort ausgenommen.

**7. [Rule 3] stable35 braucht PHP 8.3**
- `lib/versioncheck.php` von stable35 verlangt 8.3 (per API gelesen), wie der stable35-Eintrag in deploy-harp.yml. Matrix-Eintrag mit php-version '8.3'.

## Nicht hier belegt, offen für die Folgepläne

- **Unerprobt am echten Aufbau** (Plan sagt so): Root-Jail-Umbau in einem CLI-Prozess (`rootFolder->get('__groupfolders')` ohne Nutzer), Namensform der Papierkorb-Einträge (`doc-1.txt.d<zeit>`) im trashbin-DAV, Format von `groupfolders:list --output=json`. 47-05 belegt das lokal; schlägt etwas fehl, meldet der Treiber es mit eigenem Exit-Code und Klartext.
- **Lokaler Lauf (47-05) braucht die Haken**: OCC, PHP_RUN und ROOT_JAIL_PHP (nach docker cp), NCSQL, STATEDB (schreibend, bei gestopptem Backend), EXAPP_LOG_CMD, EXAPP_URL (direkt zum Backend für /diagnose) und BACKEND_CTL (`stop`, `start quiet|reconcile`). Im Kopf des Skripts beschrieben.
- **EXPECT=fixed** setzt die Zeile `reconcile mount done ... unchanged=` aus 47-06 voraus; bis dahin ist fixed rot (gewollt).
- **push-Auslöser**: der Workflow startet nach dem ersten Push auf main mit Änderungen unter worker/, store/ oder php/lib/ von selbst (plangemäß); der Lauf und der Dispatch mit `findling_ref=v1.7.1, expect=loop` brauchen in 47-11 je eine eigene Freigabezeile (B2).
- Restrisiko Gate: der Gate-Test fährt den Treiber mit Git-Bash und Stubs; die echte Datenbank- und HTTP-Seite belegt erst 47-05 bzw. 47-11.

## Known Stubs

Keine. Die Stub-Skripte existieren nur im Gate-Test (tmp_path).

## Threat Flags

Keine neue Fläche außerhalb des Threat-Modells. T-47-09: `permissions: contents: read`, alle Actions per SHA wie in den übrigen Workflows, keine Secrets (nur die Testwerte von setup-test-nc), zizmor und actionlint grün. T-47-10: Wächter mit exit 1 und loop-Modus, der ohne Befund rot ist, beides im Gate ausgeführt. T-47-11: Kopfkommentar des Helfers warnt, kein Aufruf aus App-Code.

## Self-Check: PASSED

- FOUND: scripts/ci/groupfolders_root_jail.php, scripts/ci/shared_storage_64.sh (100755 in HEAD), .github/workflows/shared-storage-64.yml, backend/tests/test_shared_storage_steps.py, .github/actions/setup-test-nc/action.yml (stable35)
- FOUND: db47f603, fb54bbc8, 63cc594a
