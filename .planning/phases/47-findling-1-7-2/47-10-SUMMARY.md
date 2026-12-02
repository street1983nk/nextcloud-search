---
phase: 47-findling-1-7-2
plan: 10
subsystem: CI-Upgrade-Strecke (scripts/ci/upgrade_64_from_1_7_1.sh, shared-storage-64.yml)
tags: [issue-64, rel-09, idx-14, pruef-07, upgrade, migration, ci]
requires:
  - "47-03: Version001702, oc_findling_scan_mounts, Rückfall E-47-10"
  - "47-05: shared_storage_64.sh lokal belegt (Root-Jail, EXPECT=loop an v1.7.1)"
  - "47-08: Zweitangebot repeatedly_stuck (reoffer_stuck_1_7_2), Zyklus-Marke"
provides:
  - "scripts/ci/upgrade_64_from_1_7_1.sh: Upgrade v1.7.1 nach Kandidat mit gesätem Zustand von #64, Phasen install layout sow update heal recount settle judge"
  - "Job upgrade-from-1-7-1 in shared-storage-64.yml (stable33, stable35), Eingabe upgrade_to (v1.7.1 = Positivkontrolle, endet rot)"
  - "upgrade_from_release_assets.sh: Tag als Parameter, NC_OCC, RELEASE_BACKEND=extract; deploy-harp ruft unverändert"
  - "shared_storage_64.sh als Bibliothek ladbar (SS64_LIBRARY=1)"
  - "deploy-harp.yml Zusicherung 14c: Version001702 und oc_findling_scan_mounts"
affects: [47-11, 47-15]
tech-stack:
  added: []
  patterns:
    - "Freigegebenes Image per docker run auf dem Host-Netz plus manual_install-Daemon statt HaRP; Kandidat als Image aus dem Checkout auf denselben Daten"
    - "Zahlen je Phase in einer Datei, Urteile getrennt (Phase judge), damit das Gate die Urteile auf vorbereiteten Zahlen fährt"
key-files:
  created:
    - scripts/ci/upgrade_64_from_1_7_1.sh
  modified:
    - scripts/ci/upgrade_from_release_assets.sh
    - scripts/ci/shared_storage_64.sh
    - .github/workflows/shared-storage-64.yml
    - backend/tests/test_shared_storage_steps.py
    - .github/workflows/deploy-harp.yml
decisions:
  - "47-10: Backend 1.7.1 als freigegebenes Image ghcr.io/street1983nk/findling_backend:1.7.1 per docker run (manual_install), nicht über HaRP; Kandidat als lokal gebautes Image auf demselben Datenverzeichnis"
  - "47-10: Trägt der Kandidat noch die Version von FROM_TAG, bekommt seine Kopie auf dem Runner die nächste Patch-Version (sonst läuft keine Migration); Meldung als ::notice::"
  - "47-10: Ruhe-Tor-Beleg mit FINDLING_RECONCILE_QUIET_MAX=5 während der Heilung (Tick 300 s, Poller-Pause 15 bis 120 s)"
  - "47-10: Job läuft auch auf stable33 (Laufzeit geschätzt 60 bis 75 min je Bein, parallel, timeout 150)"
metrics:
  duration: "ca. 70 min"
  completed: 2026-12-02
  tasks: 2
  files: 6
---

# Phase 47 Plan 10: Upgrade ab 1.7.1 mit dem Zustand von #64 Summary

Eine CI-Strecke hebt eine 1.7.1-Instanz aus den Release-Assets, auf der vorher die Schleife von #64 gezeigt und deren Zustand gezählt gesät wurde, auf den Kandidaten. Ohne Handgriff prüft sie danach Heilung, obere Grenze, Migrationen beider Hälften, Abdeckung vor und nach der Neuzählung und zwei ruhige Folgerunden. Die Urteile sind lokal mit Positivkontrollen belegt. Der echte Lauf folgt in 47-11.

## Commits

| Task | Commit | Inhalt |
|------|--------|--------|
| 1 | 1ee14483 | test(47-10): upgrade from 1.7.1 with the state of issue 64 |
| 2 | 1ade055c | ci(47-10): upgrade job from 1.7.1 in the shared storage workflow |
| Zusatz (Auftrag) | e297b15b | ci(47-10): the store upgrade checks the migration of 1.7.2 |
| Fix | f7391129 | fix(47-10): the upgrade script is executable |

Alle als street1983nk <k.cherif@outlook.de>, ohne KI-, Session- oder Co-Author-Zeilen, ohne closes/fixes/resolves. Kein Push, kein Tag, kein Dispatch, kein Kommentar. Keine Datei gelöscht.

## Ablauf der Strecke (upgrade_64_from_1_7_1.sh)

1. **install:** `upgrade_from_release_assets.sh v1.7.1` mit `RELEASE_BACKEND=extract`. Das signierte Companion-Archiv ersetzt die Quellkopie von setup-test-nc, `occ integrity:check-app findling` muss leer mit exit 0 antworten (T-47-24). Das Image aus registry/image/image-tag der freigegebenen info.xml wird gezogen, sein Digest steht im Log. Es läuft per `docker run --net host` mit eigenem Datenverzeichnis und wird am manual_install-Daemon registriert.
2. **layout:** `shared_storage_64.sh` mit EXPECT=loop (setup, guard, upload, reconcile, evaluate). Rot, wenn 1.7.1 keine Lösch-Aufträge für fremde Ordner zeigt (Positivkontrolle am alten Stand).
3. **sow:** Gesät wird nach Ordner und Nummer, danach wird aus den Tabellen gezählt:
   - Tombstones: T01 bis T06 Datei 1, echte Lösch-Aufträge, ausgeführt vom freigegebenen Poller.
   - failed(repeatedly_stuck): T07 bis T09 Datei 1, erst gelöscht, dann lebend mit Etag aus oc_filecache, auf beiden Seiten.
   - Offene Lösch-Aufträge: T10/1 und T01 bis T05 Datei 2.
   - attempts 1290: T06/2 und T07/2.
   - Hängende Zeile in `reconcile`: after_file_id 283449, finished_at NULL.
   - Vor dem Stopp: die gelöschten Dateien geben 0 Treffer, die mit offenem Auftrag 1. Dazu werden Nenner und alte Zählerzeile notiert.
   - Abbruch, wenn eine Zahl vom Plan abweicht (6, 3, 3, 6, 2; T-47-25).
4. **update:** Kopie der Kandidaten-Companion, `occ upgrade`, danach installed_version, die Zeile von Version001702, oc_findling_scan_mounts, unveränderte alte Zählerzeile und keine Mount-Zeile vor der Neuzählung. Das Kandidaten-Image wird gebaut (`docker build --build-context scripts=...` wie deploy-harp) und startet auf denselben Daten. Registrierung neu, `reconcile_mounts` in state.db, alte Zeile unverändert, Nenner nicht gefallen.
5. **heal:** Kein Eingriff. Gewartet wird auf alle 33 Dateien indexed ohne Tombstone, keine Zyklus-Marke, mindestens eine Runde walked und eine leere Queue. Geprüft wird:
   - indexed aus den Zeilen "pass finished" höchstens n_tomb + n_del + n_stuck (Block `# >>> upper bound`)
   - jede Datei für beide Mitglieder per Suche gefunden
   - keine Datei failed, given_up der Runden 0
   - indexed_at der 18 ruhigen Zeilen (inklusive attempts 1290) unverändert
   - Ruhe-Tor-Zeilen > 0, Merker reoffer_stuck_1_7_2 = done, alte Zeile unverändert
6. **recount:** ScanRecountJob per `background-job:execute --force-execute`, die Recount-Ketten per Worker. Danach müssen die 10 Mounts gezählt sein, die Summe files_seen gleich der unabhängigen Zählung der Dateien unter `__groupfolders/<id>/` in oc_filecache (substr statt LIKE wegen `_`), und der Nenner der Seite darf nicht fallen.
7. **settle:** `shared_storage_64.sh` mit EXPECT=fixed (reconcile, evaluate): unchanged > 0 je Mount, kein Lösch-Auftrag und kein Tombstone auf lebenden Dateien, in Runde 2 nichts indexiert. Zusätzlich sind missing und stale in beiden Runden 0, und die alte Zeile ist am Ende unverändert.
8. **judge:** alle Urteile erneut über die Zahlen-Datei. Diese Phase fährt das Gate.

Abdeckung (E-47-04, E-47-10): Gleiche Regel wie `truth_counters` in coverage_truth.sh aus 47-03b. Bis jeder Mount einmal fertig gezählt ist, steht die alte Zeile, danach die Summe der Mounts. coverage_e2e.sh und coverage_truth.sh sind nicht geändert, die Strecke zählt den Storage unabhängig aus oc_filecache (B8).

## Zusätze aus dem Auftrag

- **deploy-harp.yml 14c:** Prüft nach `occ upgrade` die Zeile `001702Date20261203000000` in oc_migrations und die Tabelle oc_findling_scan_mounts. Größe 509 917 Byte, Grenze 512 000. `UPGRADE_FROM_TAG: v1.5.0` und der Aufruf von Store upgrade 1 sind unverändert (vom Gate geprüft).
- **Kommentar seed_probe reconcile:** Jetzt steht dort, dass 1.7.2 nach dem Update sofort einen Zyklus läuft, weil reconcile_mounts leer startet. Dieser Zyklus lässt die Stale-Datei der Order in Ruhe: Ihr Etag ist der indexierte, nur die Größe wurde per SQL verschoben und zurückgesetzt (Z. 4585). Die Probe selbst urteilt richtig, und zwar unabhängig vom Ziel. Sie hat genau eine Aufrufstelle (Z. 4465, Schritt 2b, vor Store upgrade 4 ab Z. 5673) und liest die Tabelle `reconcile` des freigegebenen 1.5.0-Containers (Z. 4020). Beleg: `S/47-10-seed-probe-sites.txt`.
- **Größe deploy-harp:** Die neue Strecke liegt komplett in eigenem Job und Skript. In deploy-harp kamen nur 14c und der Kommentar hinzu (+1 238 Byte).

## Belege (Scratchpad S = C:/Users/Student/AppData/Local/Temp/claude/f797e4cbc4775e2e/1c324769-44e5-4ce3-b3c6-d6b1dab6704f/scratchpad)

| Datei | Inhalt | exit |
|---|---|---|
| pytest-47-10-t1.txt | Bestandsgate nach Task-1-Änderungen (shared_storage_64 als Bibliothek): 28 passed | exit=0 |
| pytest-47-10.txt | Gate mit neuen Tests: 34 passed | exit=0 |
| pytest-47-10-wide.txt | 14 Testdateien rund um deploy-harp und Skripte: 1104 passed, 8 skipped, 2 failed (die bekannten Pin-Tests von test_measurement_scripts.py, bis 47-11) | exit=1 |
| pytest-47-10-final.txt | Gate am Endstand: 34 passed | exit=0 |
| 47-10-gates.txt | ruff check, ruff format, pyright (0 errors), vulture | exit=0 viermal |
| shellcheck-47-10.txt | shellcheck 0.11 (actionlint-Abbild), --severity=style: SC2034 `gone`, SC1010 `done` im neuen Skript; alter Stand der beiden geänderten Skripte ohne Meldung | exit=1, alt exit=0 |
| shellcheck-47-10-green.txt | nach Korrektur, plus Probe mit absichtlichem SC2086 gesehen | exit=0, Probe exit=1 |
| shellcheck-47-10-final.txt | Endstand nach der Unregister-Änderung | exit=0 |
| 47-10-workflow-gate.txt | php_gates_docker.sh workflows: zizmor und actionlint grün, beide Proben gesehen | exit=0 |
| 47-10-parts.txt | Aufteilung der Saat an einer künstlichen files.tsv: tomb 6, stuck 3, del 6, att 2, calm 16 | |
| 47-10-seed-probe-sites.txt | Aufrufstellen und Tabelle der Probe | |
| up64-smoke/numbers | Rauchlauf judge: gute Zahlen exit 0, heal_indexed 16 exit 1 mit ::error:: der Grenze | |

**Positivkontrollen im Gate (B8):**
- 27 Fehlzustände gegen die Urteile, jeder mit exit 1. Darunter: keine Migration, keine Tabelle je Mount, keine reconcile_mounts, eine Datei nicht gefunden, ein ruhiger Wiederaufruf, Saat 0 je Teil, Nenner gefallen, Summe der Mounts ungleich oc_filecache, stale oder missing in den Folgerunden, alte Tabelle berührt.
- Eine Skriptkopie ohne den Block der oberen Grenze lässt genau den Fall "more extracted than the upper bound" durch, alle anderen bleiben rot.
- Der echte Rot-Nachweis in CI ist der Dispatch mit `upgrade_to=v1.7.1`. Dort läuft keine 1702-Migration, es entsteht keine reconcile_mounts und es gibt keine Heilung (47-11).

## Laufzeit-Schätzung (Matrix)

Je Bein:
- Setup ca. 6 min
- Image ziehen und Kandidat bauen ca. 10 min
- layout mit zwei 1.7.1-Runden ca. 15 min (47-05 lokal)
- Heilung: das Ruhe-Tor hält den Walk 2 bis 3 Ticks zu je 300 s (siehe unten), dazu die Abarbeitung, ca. 15 bis 20 min
- recount und settle mit zwei Runden ca. 15 min

Zusammen etwa 60 bis 75 min je Bein, timeout 150 min. Die Beine laufen parallel, stable33 kostet also keine Wandzeit. Deshalb läuft der Job auf stable33 (Fensterboden) und stable35 (Melder).

## Docker (B4)

- Fenster 1: Start 13:54:41 UTC, Ende 13:56:10 UTC.
  - Frei vorher 7 698 312 KiB, nach dem Start 5 175 544 KiB.
  - Inhalt: shellcheck, Workflow-Gate, `docker pull ghcr.io/street1983nk/findling_backend:1.7.1` (Digest sha256:d8be49cee64630f9dff4af07b06215b09eda7f50ad009323277fc53d195721f6, User findling).
  - Nach dem Pull nur noch 2 756 952 KiB frei (unter 4 GiB). Weitere Docker-Arbeit angehalten: kein Container gestartet, Docker beendet.
  - Frei danach 6 723 600 KiB.
- Fenster 2: Start 14:00:00 UTC, Ende 14:00:32 UTC.
  - Frei vorher 7 670 632 KiB, nach dem Start 5 540 684 KiB.
  - Inhalt: nur der finale shellcheck.
  - Frei danach 6 535 076 KiB.
- Beide Fenster mit `docker desktop stop` beendet.

**Folge:** Der geplante lokale Probelauf entfällt. Er sollte das freigegebene Image mit `docker run` starten (Heartbeat, Schreibrecht uid 1000 im gebundenen Verzeichnis). Diese Annahmen sind nur aus init.sh, entrypoint.sh und dem Dockerfile von v1.7.1 abgeleitet; der Lauf in 47-11 belegt sie.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1] Ausführbar-Bit des neuen Skripts**
- Gefunden nach dem Commit von Task 1: `git commit -- <pfade>` nahm unter core.filemode=false den Modus des Arbeitsbaums (100644), der Index trug 100755.
- Fix: eigener Commit f7391129; `git ls-tree HEAD` zeigt 100755. Das Gate prüft `git ls-files -s`.

**2. [Rule 1] shellcheck SC2034 und SC1010**
- Eine ungenutzte Variable `gone` und ein unquotiertes `done` als Argument. Beides behoben, bevor committet wurde. Rot: shellcheck-47-10.txt, grün: shellcheck-47-10-green.txt.

**3. [Rule 2] Robustheit**
- `put` speichert leere Werte als `none`, und `is_le` sowie `is_gt` werten Nicht-Zahlen als verfehlt. So wird eine gescheiterte Messung rot statt grün.
- `grep -c` statt `grep -q` in Pipes mit occ (pipefail und abgebrochene Pipe).
- `comm` auf sortierten Listen.
- Vor dem ScanRecountJob wird eine offene Crawl-Kette abgearbeitet, sonst plant der Job nichts.
- Unregister mit Rückfall auf `--force`, weil der freigegebene Container dann schon gestoppt ist. Er darf die offenen Lösch-Aufträge nicht vorher ziehen. Danach wird geprüft, dass die Registrierung wirklich weg ist.

**4. Plan-Verify `git diff --quiet v1.7.1 -- deploy-harp.yml` nicht haltbar**
- deploy-harp.yml ist seit 47-03b geändert (Tabellenliste), und der Auftrag verlangt 14c und den Kommentar.
- Der Kern des Must-have gilt weiter: `UPGRADE_FROM_TAG: v1.5.0` und der Aufruf von upgrade_from_release_assets.sh sind unverändert, ein neuer Gate-Test prüft beides.

**5. Backend ohne HaRP, Versionsschritt auf dem Runner (Plan: "nach dem Muster von deploy-harp")**
- Muster übernommen: neues Image auf denselben Daten, unregister und register.
- Gestartet wird per `docker run` am manual_install-Daemon statt über HaRP. HaRP, Registry und Proxy kosten in deploy-harp mehrere hundert Zeilen; für #64 sind sie nicht nötig.
- Die Kandidatenversion ist heute noch 1.7.1, also wird die Companion-Kopie auf dem Runner auf 1.7.2 gehoben. Ohne diesen Schritt liefe Version001702 nicht. Das Container-Image bekommt dieselbe Zahl.

**6. Ruhe-Tor-Beleg mit gesenkter Ruhemarke**
- Mit RECONCILE_QUIET_MAX 100 entsteht bei 33 Dateien nie eine Ruhe-Tor-Zeile. Mit 1 hält jede übergebene Datei den Walk einen Tick (300 s, fest), das wären ca. 10 Ticks.
- Mit 5 sammeln sich die Übergaben von zwei bis drei Mounts, solange der Poller in seiner Pause von 15 bis 120 s schläft (POLL_COOLDOWN_START_SECONDS, kein Wecken bei Übergabe). Das gibt 2 bis 3 Halte.
- Die Marke gilt nur in der Heilung; settle läuft mit Standard.
- Restrisiko: Wacht der Poller genau in den wenigen Sekunden eines Walks auf, fehlt die Zeile, und der Lauf ist rot. Das zeigt sich in 47-11.

## Offene Punkte für 47-11 (nur am echten Lauf belegbar)

- integrity:check-app am Release-Archiv auf stable33 und stable35 leer (Muster aus deploy-harp, dort grün).
- Start des freigegebenen Images per `docker run` ohne HP_SHARED_KEY (init.sh: "no HaRP tunnel ... watching the application only"), Schreibrecht uid 1000 im gebundenen Verzeichnis, sqlite3 als Eigentümer per `sudo -n -u '#uid'`.
- `app_api:app:unregister --force` als Rückfall (Option in AppAPI angenommen, nicht lokal belegt).
- files_seen der Recount-Zeilen gleich der Dateizahl aus oc_filecache (Zählweise des Crawls bei txt-Dateien, Ordner nicht gezählt).
- deploy-harp, Store upgrade 5: Der erste Zyklus von 1.7.2 läuft jetzt direkt nach dem Update. Erwartet ist, dass er die Zusicherungen über den Bestand nicht berührt (passende Etags); belegt wird das durch den deploy-harp-Lauf in 47-11.
- Laufzeit je Bein messen und die Schätzung im Workflow-Kommentar ersetzen.

## Known Stubs

Keine.

## Threat Flags

| Flag | File | Description |
|------|------|-------------|
| threat_flag: secret-env | scripts/ci/upgrade_64_from_1_7_1.sh | APP_SECRET wird per Namen an `docker run` gegeben (nicht auf der Kommandozeile); in der Registrierungs-JSON steht das Test-Secret wie in setup-test-nc |
| threat_flag: sudo | scripts/ci/upgrade_64_from_1_7_1.sh | sqlite3 auf state.db als Eigentümer (uid des Containers) per `sudo -n -u`, nur auf dem Wegwerf-Runner |

T-47-24 (Release-Assets): integrity:check-app des signierten Archivs und Digest des gezogenen Images im Log. T-47-25 (Saat nicht erfolgt): gezählte Saat gegen den Plan, Abbruch bei Abweichung oder 0.

## Status-Dateien

Die Anforderungen IDX-14, REL-09 und PRUEF-07 bleiben offen; der CI-Beleg folgt in 47-11.

## Self-Check: PASSED

- Dateien: 47-10-SUMMARY.md, scripts/ci/upgrade_64_from_1_7_1.sh (100755 in HEAD) vorhanden
- Commits: 1ee14483, 1ade055c, e297b15b, f7391129 im Verlauf
