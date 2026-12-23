---
phase: 48-wiederherstellung-in-team-folders
plan: "04"
subsystem: ci
tags: [groupfolders, pins, workflow, guards, restore]

requires:
  - phase: 48-wiederherstellung-in-team-folders
    provides: "48-01: Signale je Version mit sha256-Pins (48-MESSUNG.md), A-03 und A-04 belegt, Entscheid F-1 48-01: weiter"
provides:
  - "backend/tests/test_no_legacy_hooks.py: Waechter gegen connectHook, emitHook und OC_Hook::connect unter php/ (ohne vendor), mit Datei und Zeile"
  - "setup-test-nc: Eingabe groupfolders-pin (leer, event, release); event holt den vollen Zweigkopf-Commit und vergleicht FETCH_HEAD, release den festen Tarball mit sha256sum -c"
  - ".github/workflows/restore-probe.yml: sechs Beine (33/34/35 x event/release), dispatch findling_ref und expect (fixed, swallowed), keine concurrency-Gruppe"
  - "backend/tests/test_groupfolders_pin.py und test_restore_probe_workflow.py: Wächter mit eigenständigen Tabellen und gestageten Fehlerkopien"
affects: [48-06, 48-08]

actuals:
  tokens: 9200
  tasks: 3
  commits: 3
plan_head_before: 24f29759bb63ad7345393ee7031681ccecf0416e
plan_head_after: abb1a86b1c30d4ef21090621137b9a34f55cf868

tech-stack:
  added: []
  patterns:
    - "Findings-Funktion ueber die geladene Workflow-YAML, rot bewiesen an vier gestageten Kopien"
    - "Pin-Tabellen doppelt gefuehrt: in der Action und unabhaengig im Waechter"

key-files:
  created:
    - backend/tests/test_no_legacy_hooks.py
    - backend/tests/test_groupfolders_pin.py
    - backend/tests/test_restore_probe_workflow.py
    - .github/workflows/restore-probe.yml
  modified:
    - .github/actions/setup-test-nc/action.yml

key-decisions:
  - "Keine concurrency-Gruppe im Workflow: ein Push darf keine laufende Messung abbrechen (Lehre vom 19.12.)"
  - "Der Pruefschritt der Action weist einen Pin ohne install-groupfolders und ohne aufgezeichneten Stand ab (fail closed)"

patterns-established:
  - "groupfolders-Stand als Eingabe mit leerem Default: andere Aufrufer der Action bleiben byte-gleich auf dem Store-zuerst-Weg"

requirements-completed: []

coverage:
  - id: D1
    description: "D-01/D-04: ein spaeter eingebauter Hook-Listener macht die Python-Suite rot; drei gestagete Aufrufformen je ein Befund, Prosa kein Befund, Anti-Vakuum ueber 50 Quellen"
    requirement: "IDX-18"
    verification:
      - kind: unit
        ref: "backend/tests/test_no_legacy_hooks.py (6 Tests; rot mit Stub-Zaehler: /c/Users/Student/AppData/Local/Temp/findling-p48/48-04-red-hooks.txt exit=1, 3 failed)"
        status: pass
    human_judgment: false
  - id: D2
    description: "D-10/D-12: beide groupfolders-Staende fest (event: Commits ee4447ac/df8b7e9a/ae94cacc mit FETCH_HEAD-Vergleich; release: v21.0.17/v22.0.8/v23.0.3 mit sha256); der Workflow laeuft auf sechs Beinen, nicht ueberspringbar, ohne ROUNDS/CELLS-Einengung"
    requirement: "PRUEF-08"
    verification:
      - kind: unit
        ref: "backend/tests/test_groupfolders_pin.py (9 Tests; rot: 48-04-red-pin.txt exit=1, 6 failed) und test_restore_probe_workflow.py (5 Tests, 4 gestagete Kopien je 1 Befund)"
        status: pass
    human_judgment: false

duration: 94min
completed: 2026-12-23
status: complete
---

# Phase 48 Plan 04: Feste groupfolders-Stände und der CI-Auftrag Summary

**Die Probe ist Dauerbestand der CI: setup-test-nc installiert groupfolders auf Wunsch an einem festen Stand (Zweigkopf-Commit mit FETCH_HEAD-Vergleich oder Release-Tarball mit sha256-Prüfung), restore-probe.yml fährt sechs Beine über Nextcloud 33 bis 35, und drei Wächter halten Hook-Verbot, Pins und Workflow-Gestalt.**

## Performance

- **Duration:** 94 min (inkl. nebenläufigem pytest-Gesamtlauf von 33:43 min)
- **Started:** 2026-12-23T11:15:00Z
- **Completed:** 2026-12-23T12:49:00Z
- **Tasks:** 3/3
- **Files modified:** 5

## Accomplishments

- Wächter gegen den alten Hook-Weg: zählt `connectHook`, `emitHook` und `OC_Hook::connect` in Code ohne Kommentare und Zeichenketten (Zeilen bleiben erhalten, Befund nennt Datei:Zeile); drei gestagete Aufrufformen je genau ein Befund, Prosa keiner, Anti-Vakuum verlangt Application.php, FileEventListener.php und über 50 Quellen.
- `groupfolders-pin` in setup-test-nc: leer = heutiger Weg Wort für Wort (Store zuerst, Fallback-Tabelle unverändert, `stable35) tag='v23.0.2'` bleibt); `release` = fester Tarball ohne Store-Umweg, vor dem Entpacken `sha256sum -c` gegen den in 48-01 gemessenen Wert; `event` = leeres Repo, `git fetch --depth 1` auf den vollen Commit, `rev-parse FETCH_HEAD` verglichen, `git archive` nach apps/groupfolders; kein npm-Schritt (A-03 belegt). Prüfschritt weist unbekannte Werte, Pin ohne install-groupfolders und Pin für einen Stand ohne Aufzeichnung mit exit 1 ab.
- Workflow restore-probe.yml: Matrix genau sechs Beine (stable33/8.2, stable34/8.2, stable35/8.3 je event und release), fail-fast false, timeout 90; drei Checkouts mit persist-credentials false und gepinntem actions/checkout; Probeschritt ohne if/continue-on-error, setzt RESTORE_EXPECT/GF_STATE/OCC und weder ROUNDS noch CELLS; permissions contents: read; Push nur main mit den sechs Pfaden; KEINE concurrency-Gruppe. Der erste Lauf (Push + Dispatch) ist Kontrollpunkt in 48-08.

## Messwerte und Gates

| Gate | Ergebnis | Beleg |
|---|---|---|
| Rot Hook-Wächter (Stub-Zähler 0) | exit=1, 3 failed / 3 passed | $S/48-04-red-hooks.txt |
| Rot Pin-Wächter (unveränderte Action) | exit=1, 6 failed / 3 passed | $S/48-04-red-pin.txt |
| Workflow-Wächter + Kontext/Pins/Größe/Tags | 79 passed | Lauf 12:33 UTC |
| test_groupfolders_pin + shared_storage_steps + workflow_pins + ci_apt_timeouts | 67+1→ nach Fix 9 passed (pin), 36 passed (shared steps) | Läufe 12:20 bis 12:45 UTC |
| Schwere Strecke unangefasst | git diff gegen merge-base leer | Lauf 12:36 UTC |
| ruff, format, pyright (latest), vulture | grün je Datei | vor jedem Commit |
| pytest Gesamtlauf | 7762 passed, 311 skipped, exit=0 (33:43 min) | $S/48-04-pytest.txt; Stand vor dem Plan: 7739 passed, 311 skipped ($S/48-02-pytest.txt) , keine neuen Skips |

$S = /c/Users/Student/AppData/Local/Temp/findling-p48.

## Task Commits

1. **Task 1: Wächter gegen den alten Hook-Weg** - `4cd8574a` (test)
2. **Task 2: groupfolders an einem festen Stand** - `1a48cd94` (ci)
3. **Task 3: Workflow restore-probe und sein Wächter** - `abb1a86b` (ci)

## Deviations from Plan

**1. [Rule 1 - Bug] Mechanik-Prüfung des Pin-Wächters passte nicht zur Action-Schreibweise**
- **Found during:** Task 2, erster grüner Lauf
- **Issue:** der Wächter verlangte wörtlich `git fetch --depth 1`, die Action schreibt `git -C <dir> fetch --depth 1`
- **Fix:** Mechanik-Prüfung auf ` fetch --depth 1` plus FETCH_HEAD-Vergleichszeile geschärft; die Pin-Tabellen selbst blieben unberührt
- **Files modified:** backend/tests/test_groupfolders_pin.py
- **Commit:** 1a48cd94

Sonst lief der Plan wie geschrieben. Nichts wurde gepusht oder ausgelöst (D-19).

## Known Limitations

- Der erste echte Lauf des Workflows (und damit der Beleg, dass die sechs Beine auf dem Runner durchlaufen) braucht Push und Dispatch mit eigener Owner-Freigabe: 48-08.
- actionlint und zizmor über den neuen Workflow laufen in 48-06 (`php_gates_docker.sh workflows`, Docker).

## Self-Check: PASSED
