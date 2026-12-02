---
phase: 47-findling-1-7-2
plan: 05
subsystem: CI-Testaufbau lokal (scripts/ci/shared_storage_64.sh, 47-REPRO.md)
tags: [issue-64, pruef-07, team-folders, root-jail, reproduktion, docker]
requires:
  - "47-04: scripts/ci/shared_storage_64.sh, scripts/ci/groupfolders_root_jail.php, Gate-Test"
provides:
  - "47-REPRO.md: A1 belegt, Rot-Nachweis #64 an v1.7.1 mit Zahlen je Runde, Umgebung, Docker-Fenster"
  - "Treiber: Ordnersuche über mountPoint (groupfolders 22), run_crawl ohne MSYS-Pfadumschreibung"
affects: [47-06, 47-11, 47-15]
tech-stack:
  added: []
  patterns:
    - "Lokaler Harness: NCSQL als PHP/PDO im Container (nur lesend), STATEDB als Python-Datei, BACKEND_CTL mit Listener-PID statt lokalisiertem netstat-Status"
    - "Rot-Nachweis an beiden Hälften des Tags (Worktree), Treiber vom HEAD, wie im Workflow (findling-harness / findling-src)"
key-files:
  created:
    - .planning/phases/47-findling-1-7-2/47-REPRO.md
  modified:
    - scripts/ci/shared_storage_64.sh
    - backend/tests/test_shared_storage_steps.py
decisions:
  - "47-05: Rot-Nachweis mit beiden Hälften am Tag v1.7.1 statt HEAD, weil der Backend-Code am HEAD seit 47-02 nicht mehr gleich v1.7.1 ist (Lesezeichen je Mount)"
  - "47-05: Der freie Speicher fiel beim Stack-Start durch den Seitencache der WSL-VM unter 1 GiB; Arbeit angehalten, Cache in der VM geleert (4,17 GB frei), erst dann weiter; während der Läufe nie unter 4,7 GB"
metrics:
  duration: "ca. 30 min"
  completed: 2026-12-02
  tasks: 3
  files: 3
---

# Phase 47 Plan 05: Lokale Reproduktion von #64 Summary

A1 ist auf Nextcloud 34.0.3 mit groupfolders 22.0.7 praktisch belegt (ein Storage mit 10 Team-Folder-Wurzeln, Kontrolle mit 1, GET /mounts mit 10), und der Fehler von #64 ist an v1.7.1 lokal echt reproduziert: Runde 1 meldet missing=270 und löscht alle 30 lebenden Dateien des geteilten Storage aus dem Index, Runde 2 indexiert dieselben 30 neu, Runden 3 und 4 wiederholen es zeilengleich; die Kontrolle K11 bleibt bei 0.

## Tasks

| Task | Name | Commit | Dateien |
|------|------|--------|---------|
| 1 | Lokale Instanz, Root-Jail, Wächter (A1) | e56e7334 | scripts/ci/shared_storage_64.sh, backend/tests/test_shared_storage_steps.py, 47-REPRO.md |
| 2 | Lokaler Rot-Nachweis an 1.7.1 (EXPECT=loop) | f4537190 | scripts/ci/shared_storage_64.sh, 47-REPRO.md |
| 3 | Docker beenden und Beleg | ead8e0c8 | 47-REPRO.md |

## Ergebnis

- **A1:** `storage|roots 1|10` und `15|1` aus oc_mounts, GET /mounts `{"storageId":1,"mounts":10,"roots":10}`; Gegenprobe mit eigenem SQL (oc_storages, oc_group_folders, Wurzelpfade `__groupfolders/1` bis `/10` auf dem Storage des Datenverzeichnisses, 0 Unterordner in T01). Der Root-Jail-Umbau im CLI-Prozess lief beim ersten Versuch; kein Ausweichen auf NC 32 nötig.
- **Wächter am echten Aufbau rot:** ein zwölfter Ordner im Root-Jail ergibt `1|11` und exit=1.
- **EXPECT=loop an 1.7.1:** 30 Lösch-Aufträge und 30 Tombstones auf lebenden Dateien des geteilten Storage, K11 0 und 0; Rundenzeilen und Ursache (reconcile.py:1007-1013 und repo.py:765-772 in v1.7.1, kein root_id-Filter in `_GONE_IN_RANGE_SQL`) in 47-REPRO.md.

## Belege (Dateien im Scratchpad, bleiben liegen)

Pfad: `C:/Users/Student/AppData/Local/Temp/claude/f797e4cbc4775e2e/1c324769-44e5-4ce3-b3c6-d6b1dab6704f/scratchpad/`

| Datei | Inhalt | exit |
|---|---|---|
| setup-guard-47-05-1.txt | setup und guard, erster Lauf | exit=0 |
| guard-47-05.txt | Task-1-Verify PHASES=guard | exit=0 |
| a1-evidence-47-05.txt | Gegenprobe A1 mit eigenem SQL und GET /mounts | exit=0 |
| gf-list-47-05.json | echte Ausgabe `groupfolders:list --output=json` (Befund mountPoint) | exit=0 (Aufruf) |
| pytest-47-05-red.txt | neuer Test gegen das alte Skript, 1 failed (rot gewollt) | exit=1 |
| pytest-47-05-green.txt | test_shared_storage_steps.py nach dem Fix, 26 passed | exit=0 |
| gates-47-05-t1.txt | ruff, ruff format, pyright (0 errors), vulture | exit=0 viermal |
| shellcheck-47-05.txt | shellcheck --severity=style, SC2016 auf FOLDER_ID_JQ | exit=1 |
| shellcheck-47-05-green.txt | nach Kommentar-Ausnahme | exit=0 |
| pytest-47-05-green2.txt | Gate-Test nach der shellcheck-Korrektur, 26 passed | exit=0 |
| loop-run-47-05-1.txt | erster Versuch upload: curl exit 23 (MSYS_NO_PATHCONV global gesetzt, /dev/null unauffindbar) | exit=23 |
| loop-run-47-05-2.txt | zweiter Versuch, abgebrochen (Backend-Stopp griff nicht, Wortliste fehlte), von Hand beendet | ohne exit-Zeile (kill) |
| loop-run-47-05-3.txt | upload, reconcile, evaluate an v1.7.1 | exit=0 |
| loop-rounds-47-05.txt | Backend-Zeilen der Runden 1 bis 4 | exit=0 |
| tombs-after-round2-47-05.txt | alle 33 Dateien nach Runde 2 wieder indexed, deletedAt=0 | exit=0 |
| loop-run-47-05-4.txt | Runden 3 und 4, Auswertung gleichlautend | exit=0 |
| loop-47-05.txt | Task-2-Verify PHASES=evaluate | exit=0 |
| guard-negative-47-05.txt | Gegenprobe Wächter mit elfter Wurzel | exit=1 (gewollt) |
| shellcheck-47-05-t2.txt, pytest-47-05-t2.txt | nach der run_crawl-Korrektur, 26 passed | exit=0, exit=0 |
| ss64/docker-window.txt, ss64/memwatch.txt | Speicher vor, während, nach dem Docker-Fenster | |

Docker-Fenster (B4): Start 11:57:46 UTC mit 7 661 220 KiB frei; nach dem Stack-Start 1 038 740 bis 1 475 496 KiB (Seitencache der WSL-VM, vmmemWSL 5 386 MB), Arbeit angehalten, `drop_caches` in der VM docker-desktop, danach 4 173 632 KiB; während der Läufe mindestens 4 766 204 KiB (24 Messungen alle 30 s); Ende 12:22:33 UTC nach `docker compose down -v` und `docker desktop stop` mit 6 437 476 KiB frei.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Ordnersuche des Setups fand keinen bestehenden Team Folder**
- **Gefunden:** Task 1, Gegenprobe von `groupfolders:list --output=json` nach dem Setup
- **Ursache:** groupfolders 22.0.7 liefert eine Liste mit `mountPoint`; der Treiber fragte nur `mount_point`. Im ersten Lauf unsichtbar (leere Liste); ein zweiter Setup-Lauf hätte alle elf Ordner neu angelegt.
- **Fix:** Filter als `FOLDER_ID_JQ` (mountPoint oder mount_point); Gate-Test mit echten Einträgen, rot gegen das alte Skript, grün danach, Positivkontrolle mit dem alten Filter.
- **Commit:** e56e7334

**2. [Rule 1 - Bug] run_crawl unter Git-Bash still übersprungen**
- **Gefunden:** Task 2, beim Aufbau des Harness
- **Ursache:** `run_crawl` rief `${OCC}` ohne `MSYS_NO_PATHCONV=1`; `-w /var/www/html` wird umgeschrieben, `docker exec` scheitert, `|| true` verschluckt es. Auf Linux wirkungslos, lokal hätte der Crawl nie stattgefunden.
- **Fix:** beide Aufrufe mit `MSYS_NO_PATHCONV=1` wie `occ()`; shellcheck und Gate-Test grün.
- **Commit:** f4537190

**3. [Rule 3 - Blockierend] Plan-Annahme "Backend-Code am HEAD gleich v1.7.1" falsch**
- **Befund:** `git diff v1.7.1 HEAD` zeigt Änderungen an reconcile.py (Lesezeichen je Mount, 47-02) und repo.py; die PHP-Hälfte hat Migration und Zählerumbau (47-03).
- **Weg:** beide Hälften aus einem Worktree am Tag v1.7.1 (B8), Treiber vom HEAD, genau wie der Workflow mit `findling_ref=v1.7.1`. Importpfad des Backends auf den Worktree belegt.

**4. [Rule 3] Harness-Hilfen nur im Scratchpad**
- NCSQL (PHP/PDO, nur lesend, PHP-8.5-Konstanten `Pdo\Sqlite`), STATEDB (Python-Datei), BACKEND_CTL; Stopp über den Listener an `0.0.0.0:0`, weil die netstat-Statusspalte lokalisiert ist (erster Versuch fand nichts, WinError 10048, alter Prozess antwortete weiter); Wortliste `de-full.txt` mit Digest aus `.dev/storage/dict`, weil `/usr/share/dict/ngerman` unter Windows fehlt (sonst `FileNotFoundError` in jedem Indexlauf); `custom_apps` im frischen Container gehörte root, `chown www-data` für die Store-Installation von groupfolders; eigener Containername per Override, weil ein alter gestoppter `findling-nextcloud` des Owners existiert (unberührt).

**5. Speicher unter 1 GiB beim Stack-Start**
- 12:01:54 UTC 1 038 740 KiB frei. Angehalten, Ursache gemessen (vmmemWSL 5,4 GB Seitencache, Container 283 MiB), Cache in der VM geleert, 4,17 GB frei, dann weiter. Während der Läufe nie unter 4,7 GB.

### Zusätzlich (Rule 2, nie Happy Path)

- Runden 3 und 4 auf derselben Instanz: belegt, dass sich das Paar Löschen/Neuindexieren wiederholt, statt es aus zwei Runden zu folgern.
- Wächter gegen eine echte falsche Instanz (elfte Wurzel) rot, nicht nur gegen Stubs.

## Offen für Folgepläne

- EXPECT=fixed (47-06 ff.) und realchange sind lokal noch nicht gelaufen; die Namensform der Papierkorb-Einträge im trashbin-DAV bleibt unerprobt (nur realchange braucht sie).
- Der geteilte Cursor der Tabelle `reconcile` wirkt in diesem Aufbau (3 Dateien je Ordner, eine Seite je Mount) nicht sichtbar; die Zahlen entstehen allein aus dem fehlenden Wurzelfilter.
- Bilder der Skeleton-Dateien scheitern lokal mangels Tesseract (nur Home-Storages, vor dem ersten Testupload abgearbeitet); in CI und im Image gibt es Tesseract.

## Status-Dateien

- `gsd-sdk query state.advance-plan` scheiterte ("Cannot parse Current Plan"), STATE.md daher von Hand nachgezogen (Position, Metrik, Kontext, Sitzung); `update-progress` und `roadmap.update-plan-progress` liefen (6/23).
- `requirements.mark-complete PRUEF-07` hat PRUEF-07 auf erledigt gesetzt; zurückgenommen, weil nur der lokale Rot-Teil erfüllt ist (Grün folgt in 47-11 und 47-15).

## Known Stubs

Keine.

## Threat Flags

Keine neue Fläche. T-47-12: 47-REPRO.md enthält nur Zahlen, Storage- und Wurzel-IDs, Ordnerkürzel und Testdateinamen; T-47-13: ein Stack, Speicher vor, während und nach gemessen, Docker beendet.

## Self-Check: PASSED

- FOUND: .planning/phases/47-findling-1-7-2/47-REPRO.md (Abschnitte A1, EXPECT=loop an 1.7.1, Umgebung), scripts/ci/shared_storage_64.sh (100755)
- FOUND: e56e7334, f4537190, ead8e0c8
