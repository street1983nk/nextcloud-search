---
phase: 48-wiederherstellung-in-team-folders
plan: "05"
subsystem: testing
tags: [restore, probe, folders, root-jail, outsider, counts, reconcile]

requires:
  - phase: 48-wiederherstellung-in-team-folders
    provides: "48-01: restore_probe.sh (Kern), RESTORE_EXPECT/GF_STATE-Schnittstelle, Entscheid F-1 48-01: weiter"
provides:
  - "scripts/ci/restore_probe.sh mit allen Zellen (home-file, team-file, jail-file, home-folder-rows, home-folder-job, team-folder-rows, team-folder-job) und Runden (signal setup base waiting reverse large outsider counts trashoff fallback verdict)"
  - "Teilbaum-Job-Steuerung ueber oc_jobs-Kennungen (occ background-job:execute --force-execute), Ketten bis zum leeren Lauf"
  - "backend/tests/test_restore_probe_steps.py: Waechter mit eigener Erwartungstabelle, Verdict auf vorbereiteten Zahlen fuer alle vier Kombinationen, jede Abweichung rot gesehen"
affects: [48-06, 48-07, 48-08]

actuals:
  tokens: 20100
  tasks: 2
  commits: 1
plan_head_before: abb1a86bde27b3b8fa5b9d592df5391fc6cec9e4
plan_head_after: 6536b02a7c10476df4defe63ef19f034315a31a7

tech-stack:
  added: []
  patterns:
    - "Ein Urteils-Ledger (verdicts.tsv, 10 Spalten) fuer alle Runden; Sonderrunden nutzen die Spalten als Zahlen und fuellen den Rest mit Strichen"
    - "Folder-Zellen werden ueber alle drei Dateien geurteilt; drei verschiedene Antworten sind unclear"

key-files:
  created:
    - backend/tests/test_restore_probe_steps.py
  modified:
    - scripts/ci/restore_probe.sh

key-decisions:
  - "fallback laeuft als letzte Messrunde vor verdict, damit kein Abgleich in die Fenster der anderen Runden faellt; jede andere Runde prueft 'reconcile round walked' == 0 in ihrem Fenster"
  - "Der Verdict beurteilt immer die volle Matrix (Zellen-Runden ueber CELLS); eine fehlende Zeile ist ein Fehlschlag, nie ein Auslassen (D-12)"
  - "team-folder-job bei fixed/release wird nur mit 0 Zeilen nach dem ersten Lauf des alten Loesch-Jobs als found gewertet (die D-04-Praezisierung aus 48-CONTEXT)"

patterns-established:
  - "Erwartungstabelle doppelt gefuehrt: als case-Kaskade im Skript und als Python-Funktionen im Waechter, unabhaengig voneinander geschrieben"

requirements-completed: []

coverage:
  - id: D1
    description: "D-10/D-11/D-05: Zellen fuer Root-Jail, Ordner mit wartenden Zeilen und Ordner mit wartendem Loesch-Teilbaum-Job, dazu der 260-Dateien-Ordner ueber die Bandgrenze, mit fester Job-Reihenfolge ueber Kennungen"
    requirement: "PRUEF-08"
    verification:
      - kind: unit
        ref: "backend/tests/test_restore_probe_steps.py (16 Tests; rot gegen das Skript von 48-01: /c/Users/Student/AppData/Local/Temp/findling-p48/48-05-red.txt exit=1, 15 failed)"
        status: pass
    human_judgment: false
  - id: D2
    description: "D-07: Runde outsider mit beiden Positivkontrollen im selben Lauf (eigene Datei zuerst); D-03: Runde counts mit 1 Zeile, 1 Teilbaum-Job, Versuche +1 und Gegenkontrolle +2; D-13: jede falsche Zahl einzeln rot gesehen"
    requirement: "IDX-16"
    verification:
      - kind: unit
        ref: "test_the_outsider_numbers_are_judged_exactly, test_the_counts_are_judged_exactly, test_two_deviations_are_both_named (alle gruen, Verdict exit 1 mit Runde und Zelle)"
        status: pass
    human_judgment: false

duration: 115min
completed: 2026-12-23
status: complete
---

# Phase 48 Plan 05: Alle Lagen in der Probe Summary

**Die Wiederherstellungs-Probe misst jetzt jede Lage der Phase: Root-Jail, Ordner mit wartenden Lösch-Zeilen und mit wartendem Lösch-Teilbaum-Job, die umgekehrte Reihenfolge, 260 Dateien über die Bandgrenze, den Nutzer ohne Recht, Zeilen-/Job-/Versuchszähler, files_trashbin aus und den Abgleich als Netz , und ihr Wächter sieht jede falsche Zahl rot.**

## Performance

- **Duration:** 115 min (inkl. zwei Wächter-Vollläufen à ~5 min und dem pytest-Gesamtlauf von 20:05 min; eine Sitzungsunterbrechung fiel in den Gesamtlauf, der nachweislich vollständig durchlief: eine Schlusszeile, genau ein exit-Marker)
- **Started:** 2026-12-23T11:40:00Z (interleaved mit 48-04)
- **Completed:** 2026-12-23T14:12:00Z
- **Tasks:** 2/2
- **Files modified:** 2

## Accomplishments

- Vorgabelisten: `ROUNDS` = signal setup base waiting reverse large outsider counts trashoff fallback verdict; `CELLS` = die sieben Zellen des Plans. Ein Wächter vergleicht beide gegen die im Test eigenständig hingeschriebenen Listen und meldet eine Kopie ohne eine Runde oder Zelle.
- Ordner-Orchestrierung über oc_jobs: `subtree_jobs` (ancestor_id + kind per LIKE, randsicher mit `,`/`}`), `run_job` mit 240-s-Zeitgrenze, `run_chain` bis zum leeren Lauf mit DRAIN-Deckel. waiting/-rows: Kette zu Ende, exakt `3 delete`-Zeilen belegt; waiting/-job: genau ein wartender Job und 0 Zeilen belegt, nach dem Wiederherstellen erst die Kette der Wiederherstellung, dann der ERSTE Lauf des alten Lösch-Jobs gemessen (Spalte Zeilen danach), dann beide Ketten zu Ende.
- large: ein Band (250 Zeilen + genau 1 Nachfolger belegt), Wiederherstellung, feste Job-Reihenfolge, Deadline nach verbleibenden Zeilen; gezählt nur lesend über GET /diagnose, dazu vier Stichproben-Suchen (1., 250., 251., 260.), Widerspruch macht das Ergebnis unclear.
- outsider: eigene Datei ZUERST geprüft; counts: Zählung unmittelbar nach dem Wiederherstellen bei gestopptem Backend, Versuche aus GET /diagnose (`diag_attempts`), Gegenkontrolle mit zwei echten Schreibvorgängen (+2); trashoff: trap schaltet files_trashbin auch im Fehlerfall wieder ein, Suchmuster an eigener Kontrollzeile bewiesen, Fenster über NC_LOG_CMD-Haken; fallback: letzte Messrunde, ein Abgleich über age_stamps + backend_start reconcile, danach sofort wieder quiet.
- Verdict: volle Matrix, jede Abweichung als `deviation: <runde> <zelle> expected=... measured=...`; lost nur mit Grabstein JÜNGER als die Wiederherstellung (waiting und reverse); -job-Zellen tragen ihre Begründung in Zeilen/Art; fallback-Menge muss exakt der Tabellen-Verlustmenge entsprechen (eine Zelle zu viel UND zu wenig je ein Befund); weder found noch lost ist ein Fehlschlag.

## Messwerte und Gates

| Gate | Ergebnis | Beleg |
|---|---|---|
| Rot (Wächter gegen Skript von 48-01) | exit=1, 15 failed / 1 passed (grün nur die Exit-2-Pflichtprüfung aus 48-01) | $S/48-05-red.txt |
| Grün Wächter + schwere Strecke | 16 + 36 = 52 passed (7:35 min), bash -n ok, heavy track unangefasst | Lauf 13:0x UTC |
| Verdict auf vorbereiteten Zahlen | exit 0 für alle vier Kombinationen; 28 Einzel-Kipps, unclear, Split, stale-tombstone, large 259/1, outsider 3 Kipps, counts 4 Kipps, job-Zellen fixed/release, fallback zu viel/zu wenig, fehlende Zeile, Doppel-Abweichung: alle exit 1 mit Runde und Zelle | test_restore_probe_steps.py |
| Ausgabe-Hygiene | Secret und State-Pfad nicht in der Ausgabe | test_the_output_names_no_secret_and_no_state_path |
| ruff, format, pyright (latest), vulture | grün | vor dem Commit |
| pytest Gesamtlauf | 7778 passed, 311 skipped, exit=0 (20:05 min); Stand vor dem Plan 7762/311 , keine neuen Skips, kein skip/skipif in der neuen Datei | $S/48-05-pytest.txt |

$S = /c/Users/Student/AppData/Local/Temp/findling-p48. Docker war für diesen Plan nicht nötig; das Inventar blieb unverändert (Diff gegen die Aufnahme vor 48-02 leer).

## Task Commits

1. **Task 1+2 (ein Commit, wie geplant):** `6536b02a` (test) , test(48-05): cover folders, root jail, missing rights and counts in the restore probe

## Deviations from Plan

**1. [Rule 3 - Blocker] Wächter-Umgebung: eingeschränkter PATH fand jq nicht**
- **Found during:** Task 2, erster Volllauf des Wächters
- **Issue:** die Verdict-Läufe des Tests starteten bash mit einem minimalen PATH; die Bibliothek verlangt jq/base64/sha256sum und endete mit exit 2
- **Fix:** der Test vererbt den PATH des Laufs; die Hygiene-Prüfung (kein Secret, kein Pfad in der Ausgabe) blieb
- **Files modified:** backend/tests/test_restore_probe_steps.py
- **Commit:** 6536b02a

**2. [Rule 1 - Bug] Kopiertest ersetzte die Rundenliste im Header-Kommentar statt in der Default-Zeile**
- **Found during:** Task 2, Wächter-Volllauf
- **Fix:** Ersetzung gezielt auf die `${ROUNDS:-...}`-Zuweisung; zusätzlich belegt der Test, dass die Kopie sich vom Original unterscheidet
- **Files modified:** backend/tests/test_restore_probe_steps.py
- **Commit:** 6536b02a

## Known Limitations

- Der Lauf an einer echten Instanz (und damit der Beleg, dass die neuen Runden auf Nextcloud durchlaufen) ist 48-06 vorbehalten (so geplant); die fixed-Erwartungen der -job-Zellen setzen zusätzlich 48-03 voraus (Welle 3).
- `trash_delete large ...`-Zellnamen wie home-large sind bewusst keine CELLS-Mitglieder; die Sonderrunden sind nicht zellen-skaliert und laufen immer ganz.

## Self-Check: PASSED
