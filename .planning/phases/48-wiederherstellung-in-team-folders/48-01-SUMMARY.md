---
phase: 48-wiederherstellung-in-team-folders
plan: "01"
subsystem: testing
tags: [restore, trashbin, groupfolders, queue, docker, measurement]

requires:
  - phase: 47-findling-1-7-2
    provides: "Befund B-47-19-01 (Zwischenzustand), Harness-Haken (NCSQL, STATEDB, BACKEND_CTL), shared_storage_64.sh als Bibliothek"
provides:
  - "F-1 gemessen statt gelesen: eine wartende delete-Zeile verschluckt die Wiederherstellung, im gewöhnlichen Papierkorb UND im Team Folder mit Ereignis (groupfolders df8b7e9a)"
  - "Grenze D-04 gemessen: mit groupfolders 22.0.8 kommt im Team Folder kein Ereignis an (0 Zeilen nach dem Wiederherstellen)"
  - "scripts/ci/restore_probe.sh: Runden signal, setup, base, waiting, verdict; Zellen home-file, team-file; RESTORE_EXPECT/GF_STATE-Schnittstelle für 48-04 und 48-05"
  - "scripts/dev/restore_probe_local.sh: Wegwerf-Topologie findling-p48 (up, run, ctl, log, sql, state, inventory, down)"
  - "Signale je groupfolders-Version mit sha256-Pins für 48-04 (48-MESSUNG.md)"
  - "48-FREIGABEN.md mit Entscheid F-1 48-01: weiter"
affects: [48-02, 48-03, 48-04, 48-05, 48-06, 48-07, 48-08, docs-reconcile]

actuals:
  tokens: 14134
  tasks: 3
  commits: 3
plan_head_before: ed11b42d0a60033738ab904afeb85057f5f6d78e
plan_head_after: a330531972596cb527ed90562bc003a1f92cadb7

tech-stack:
  added: []
  patterns:
    - "Probe mit Pflicht-Erwartung (RESTORE_EXPECT) und Verdict-Runde, die nur verdicts.tsv liest und jede Abweichung nennt"
    - "Wegwerf-Topologie mit festen Namen (findling-p48), Inventarabgleich vorher gleich nachher"

key-files:
  created:
    - scripts/ci/restore_probe.sh
    - scripts/dev/restore_probe_local.sh
    - .planning/phases/48-wiederherstellung-in-team-folders/48-MESSUNG.md
    - .planning/phases/48-wiederherstellung-in-team-folders/48-FREIGABEN.md
  modified: []

key-decisions:
  - "Entscheid F-1 48-01: weiter (Hauptsitzung, 2026-12-23 10:25 UTC): F-1 trägt in beiden Lagen wie gelesen, 48-02, 48-04 und 48-05 dürfen starten"
  - "Die zwei ungeprüften Skript-Entwürfe aus einem alten Worktree wurden Zeile für Zeile gegen Plan-Schnittstelle und shared_storage_64.sh geprüft und erst nach zwei Bugfixes übernommen"

patterns-established:
  - "Urteil erst nach verschwundener Queue-Zeile und einem Durchgang mit claimed > 0, zweimal mit 130 s Abstand (D-11)"
  - "Jede Kontrolle einmal rot gesehen: Gegenprobe gegen RESTORE_EXPECT=fixed muss mit 1 enden und die Zellen nennen (D-13)"

requirements-completed: [IDX-16, IDX-17, IDX-18, PRUEF-08]

coverage:
  - id: D1
    description: "F-1 im gewöhnlichen Papierkorb an 1.7.2 gemessen: base found/found (Kontrolle), waiting lost/lost mit delete-Zeile vor und nach dem Wiederherstellen"
    requirement: "PRUEF-08"
    verification:
      - kind: e2e
        ref: "scripts/ci/restore_probe.sh (RESTORE_EXPECT=swallowed GF_STATE=release CELLS=home-file), verdicts.tsv in 48-MESSUNG.md"
        status: pass
    human_judgment: false
  - id: D2
    description: "F-1 im Team Folder mit Ereignis (df8b7e9a) gemessen und von der Grenze ohne Ereignis (22.0.8) unterschieden; Signale je Version ohne Findling belegt"
    requirement: "IDX-16"
    verification:
      - kind: e2e
        ref: "scripts/ci/restore_probe.sh (GF_STATE=event und release, CELLS=home-file team-file), 48-MESSUNG.md Abschnitte Team Folder, Grenze, Signale"
        status: pass
    human_judgment: false
  - id: D3
    description: "Kontrollpunkt Task 3: Entscheid weiter, belegt an der Messung, in 48-FREIGABEN.md"
    verification:
      - kind: other
        ref: "grep -E '^Entscheid F-1 48-01: .+ Entscheid: (weiter|halten)$' 48-FREIGABEN.md"
        status: pass
    human_judgment: true
    rationale: "Weiter oder halten ist die Entscheidung der Hauptsitzung (D-06), keine Automatik"

duration: 95min
completed: 2026-12-23
status: complete
---

# Phase 48 Plan 01: Messung F-1 Summary

**F-1 ist jetzt Messung statt Codelesung: die wartende delete-Zeile verschluckt die Wiederherstellung im gewöhnlichen Papierkorb und im Team Folder mit Ereignis; mit groupfolders 22.0.8 kommt im Team Folder gar kein Ereignis an (D-04-Grenze). Entscheid: weiter.**

## Performance

- **Duration:** 95 min (inkl. drei Docker-Aufbauten und einem verworfenen Fehllauf)
- **Started:** 2026-12-23T08:53:57Z
- **Completed:** 2026-12-23T10:28:00Z
- **Tasks:** 3/3 (Task 3 Entscheid: weiter)
- **Files modified:** 4

## Accomplishments

- Wiederherstellungs-Probe als CI-tauglicher Kern gebaut (keine Wegwerf-Messung): Runden signal, setup, base, waiting, verdict; Zellen home-file, team-file; Pflichtvariablen RESTORE_EXPECT, GF_STATE, EXAPP_SECRET (fehlend: Exit 2); verdicts.tsv mit 10 Spalten; verdict nennt ALLE Abweichungen als `deviation: <runde> <zelle> expected=... measured=...`
- Eigene Wegwerf-Topologie findling-p48 (Nextcloud 34.0.3, Backend-Image 1.7.2, SQLite), alles mit festem Namen, down entfernt genau die eigenen Dinge; Inventar fremder Container/Volumes/Netze vorher gleich nachher (diff leer)
- F-1 in beiden Lagen rot wie gelesen, alle Positivkontrollen grün, Gegenproben rot mit exakt den erwarteten Zellen; kein Abgleich in den Messfenstern
- Signale je Version (D-14): drei Tarballs (nur Hook) mit sha256, drei Zweigkopf-Commits (Hook + Ereignis) mit Zeilennummern; A-03 und A-04 belegt

## Task Commits

1. **Task 1: F-1 im gewöhnlichen Papierkorb an 1.7.2** - `88e29255` (test)
2. **Task 2: Team Folder mit und ohne Ereignis, Signale je Version** - `a49cd48a` (test)
3. **Task 3: Entscheid weiter** - `a3305319` (docs)

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] SQL-Helfer verschmutzte stdout unter PHP 8.5**
- **Found during:** Task 1, erster Messlauf (brach in Runde setup mit Exit 3 ab, 31 min ohne Messwert)
- **Issue:** PHP 8.5 im Nextcloud-Image druckt Deprecation-Warnungen zu den PDO::SQLITE_*-Konstanten auf stdout; jeder über NCSQL gelesene Zähler trug die Warnungen, `crawl_pending` wurde nie "0"
- **Fix:** p48_sql.php setzt `error_reporting(E_ALL & ~E_DEPRECATED)` und `display_errors=stderr`; nur Zeilen erreichen stdout
- **Files modified:** scripts/dev/restore_probe_local.sh
- **Commit:** 88e29255

**2. [Rule 1 - Bug] judge() las die Leerstring-Antwort von GET /diagnose als Zahl**
- **Found during:** Task 1 ("integer expected" in der Setup-Warteschleife)
- **Issue:** für eine Datei ohne Urteil antwortet /diagnose mit state "" (leer, nicht null); jq's // ersetzt nur null, die zwei Felder kollabierten zu einem Token und der Grabstein wurde als leere Zahl verglichen
- **Fix:** nicht-numerisches deletedAt wird als unreadable (kein Urteil) gewertet
- **Files modified:** scripts/ci/restore_probe.sh
- **Commit:** 88e29255

Kein Urteil stammt aus dem abgebrochenen Lauf; beide Härtungen sind in 48-MESSUNG.md (Messhygiene) vermerkt. Sonst lief der Plan wie geschrieben; die zwei unausgeführten Skript-Entwürfe aus dem alten Worktree agent-ad5edbb195f373dbf wurden als ungeprüfte Vorlage behandelt (vollständige Zeilen-Prüfung gegen Plan-Schnittstelle und Bibliothek, dann die zwei Fixes oben).

## Known Limitations

- Die Messung lief lokal auf der eigenen Topologie; die CI-Verdrahtung der Probe (Workflow, Action, Wächter) ist 48-04 und 48-05 vorbehalten (so geplant).
- IDX-16 bis IDX-18 sind mit diesem Plan nur im roten Teil belegt (Ist-Zustand); die Behebung liefern 48-02 bis 48-05.

## Self-Check: PASSED
