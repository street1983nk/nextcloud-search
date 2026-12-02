---
phase: 47-findling-1-7-2
plan: 03b
subsystem: ci, tests, docs (Nachzug zu 47-03, Tabelle findling_scan_mounts)
tags: [issue-64, coverage, uninstall, ci, E-47-10, nachzug]
requires:
  - "47-03: Tabelle findling_scan_mounts, Rückfall-Regel E-47-10, PurgeService::TABLES mit vier Konstanten"
provides:
  - "deploy-harp.yml (Uninstall 4, Store uninstall 4) und aio_install_check.sh (promise 4) erwarten vier Tabellen"
  - "coverage_truth.sh: truth_counters (CTE counters je Storage nach E-47-10), Phase-A-Nenner liest damit beide Tabellen"
  - "coverage_e2e.sh: Ruhe-Signatur mit viertem Feld aus oc_findling_scan_mounts (Summe files_seen und fertige Zeilen)"
  - "backend/tests/test_coverage_truth_counters.py: 14 handgezählte Fälle gegen die echte Abfrage des Skripts, 7 Positivkontrollen"
  - "test_uninstall_contract.py: TABLE_LITERALS mit vier Tabellen, neue Prüfung Migrationen = Gate-Liste = Purge-Liste"
  - "47-11-PLAN.md: markierter Pin-Nachzug vor audited_head und vor der Push-Frage"
affects: [47-10, 47-11]
tech-stack:
  added: []
  patterns: ["Wahrheit aus der Regel, nicht aus dem PHP-Code: Zähler je Storage als eine CTE, Zweig nach Existenz der Tabelle", "Abfrage des Skripts per bash mit gestubbtem sql() herausgezogen und im sqlite3-Modul gegen Handfälle gefahren", "Tabellen aus den Migrationen gelesen statt fest aufgezählt"]
key-files:
  created:
    - backend/tests/test_coverage_truth_counters.py
    - .planning/phases/47-findling-1-7-2/47-03b-SUMMARY.md
  modified:
    - .github/workflows/deploy-harp.yml
    - scripts/dev/aio_install_check.sh
    - docs/uninstall.md
    - scripts/ci/coverage_truth.sh
    - scripts/ci/coverage_e2e.sh
    - docs/admin-page.md
    - backend/tests/test_uninstall_contract.py
    - .planning/phases/47-findling-1-7-2/47-11-PLAN.md
    - .planning/phases/47-findling-1-7-2/47-FREIGABEN.md
    - .planning/STATE.md
decisions:
  - "Entscheid Nachzug 47-03b (Owner 02.12.2026): Tabellenliste, CI-Zählskripte, Deinstallationstest jetzt; Hash-Pins einmalig vor dem Push in 47-11"
  - "Gemessene Ausgaben in docs/uninstall.md und docs/install-check.md bleiben wörtlich (Messungen mit Datum); ergänzt ist nur ein Satz zu vier Tabellen seit 1.7.2"
  - "Die Wahrheit wählt die Regel über die Existenz von oc_findling_scan_mounts; sie wird nur für den Kopf oder für 1.6.2 vor jedem Update gerufen, nie nach dem Rückweg"
metrics:
  duration: "ca. 55 min"
  completed: 2026-12-02
  tasks: 4
  files: 10
---

# Phase 47 Plan 03b: Nachzug Tabellenliste, Abdeckungs-Wahrheit und Deinstallationstest Summary

Die CI-Nachweise und Tests kennen jetzt die vierte Tabelle `findling_scan_mounts` von 1.7.2: Deinstallations-Schritte erwarten vier Tabellen, die Abdeckungs-Wahrheit rechnet den Phase-A-Nenner nach E-47-10 aus beiden Zähltabellen, und das Deinstallations-Gate prüft, dass jede Tabelle der Migrationen im Gate und in der Räumung steht. Die Hash-Pins bleiben bis 47-11 bewusst rot.

Owner-Go 02.12.2026, kein eigener PLAN.md; der Auftrag ist der Plan.

## Commits

| Task | Commit | Inhalt |
|---|---|---|
| 1 Tabellenliste | 2030b9bc | deploy-harp.yml (2 Stellen), aio_install_check.sh, docs/uninstall.md |
| 2 CI-Zählskripte | cf7f024b | coverage_truth.sh, coverage_e2e.sh, neuer Test test_coverage_truth_counters.py, docs/admin-page.md |
| 3 Deinstallationstest | 8eaf3e8c | test_uninstall_contract.py |
| 4 Pin-Hinweis | b2e51cd8 | 47-11-PLAN.md |

Alle als street1983nk <k.cherif@outlook.de>, ohne KI-, Session- oder Co-Author-Zeilen, ohne closes/fixes/resolves. Kein Push, kein Tag, kein Kommentar, kein Dispatch. Keine Datei gelöscht.

Scratchpad `S` = `C:/Users/Student/AppData/Local/Temp/claude/f797e4cbc4775e2e/1c324769-44e5-4ce3-b3c6-d6b1dab6704f/scratchpad`.

## Task 1: Tabellenliste

Verglichen wird in allen drei Prüfstellen die per `ORDER BY name` (deploy-harp, sqlite_master) bzw. `sort` (aio_install_check) sortierte, mit Leerzeichen verbundene Liste aller `oc_findling_%`-Tabellen gegen `expected`. Neu: `oc_findling_file_state oc_findling_queue oc_findling_scan_mounts oc_findling_scan_stats` (mounts vor stats, binär und in Locale-Sortierung gleich). Die Meldung sagt "four tables". Schritt 5 (nach dem Entfernen keine Tabelle) braucht keine Änderung.

Weitere Stellen per grep (ganzes Repo außer .planning und .claude):
- `deploy-harp.yml:5701` und `:6896`, `scripts/ci/rc_version_proof.sh:302-311`: lesen bzw. säen `oc_findling_scan_stats` auf der Ausgangsversion vor dem Update als Signal der Migration von 1.6.3. Das bleibt richtig, denn die Ausgangsversion schreibt die alte Tabelle. Keine Änderung.
- `docs/install-check.md:136, 503, 513`, `docs/performance.md`, `docs/measurements/...`: gemessene Ergebnisse mit Datum, bleiben wörtlich.
- `docs/uninstall.md:366-367` ist die Messung vom 3. September 2026 (Lauf 33757405755) und bleibt wörtlich. Neu ist ein Absatz dahinter (vier Tabellen seit 1.7.2, der Job erwartet vier, `occ findling:purge` räumt alle vier), und die Beschreibung der Feststellungen 4 und 5 sagt "vier".
- `test_readonly_gate.py:236` nennt die Tabellen in einem Kommentar; Bestandstest, nicht geändert.

Größe deploy-harp.yml: 508 679 Byte, Grenze 512 000 (test_workflow_size), Luft 3 321 Byte; Zuwachs 46 Byte.

Belege:
- `S/47-03b-t1-tablelist.txt`, `exit=0`: jede der drei Stellen ist gleich der Tabellenmenge von 1.7.2 und verschieden von der von 1.7.1 (Positivkontrolle: eine Instanz mit drei Tabellen wird rot), binär und mit Locale-Sortierung; die Migrationen legen genau die vier Tabellen an.
- `S/47-03b-t1-pytest.txt` (test_workflow_size, test_guest_parity, test_instance_marker, test_uninstall_contract, test_upgrade_seed_steps, test_workflow_tag_triggers): `205 passed`, `exit=0`.
- `S/47-03b-t1-gates.txt`: ruff check 0, ruff format 0, pyright 0 errors, vulture 0.
- `S/47-03b-workflow-gate.txt` (`php_gates_docker.sh workflows`): zizmor und actionlint grün, beide Proben gesehen, `exit=0`.

## Task 2: CI-Zählskripte

**coverage_truth.sh.** Neue Funktion `truth_counters` liefert eine CTE `counters(sid, seen, cap, excl, unfinished)`, geschrieben aus der Regel (E-47-10 in 47-CONTEXT.md, Beschreibung in 47-03), nicht aus dem PHP-Code:
- Zählende Wurzeln eines Storage: verschiedene `root_id` seiner Mounts in `oc_mounts` mit den Providern, die der Crawl läuft (Homes, files_external, Team Folders; Freigaben nicht), ohne eine Wurzel, die in einer anderen desselben Storage liegt (Pfad der anderen leer oder Präfix plus `/`; unbekannter Pfad wird nie entfernt und entfernt nichts).
- Jede zählende Wurzel hat eine fertige Zeile: Summe dieser Zeilen. Sonst ohne alte Zeile: Summe der vorhandenen Zeilen als Untergrenze. Sonst die alte Zeile aus `oc_findling_scan_stats`.
- Ohne die Tabelle je Mount (Bein v1.6.2) gilt nur die alte Tabelle.
`expected_denominator_phase_a` liest seine Zähler nur noch über diese CTE; der Rest der Wahrheit (Bäume, Inodes, Vertreter, judged, PHP only) ist unverändert.

**coverage_e2e.sh.** Die Ruhe-Signatur hat ein viertes Feld `SUM(files_seen):COUNT(finished_at)` aus `oc_findling_scan_mounts`. Grund: Ein Storage springt von seiner alten Zeile auf die Summe der Mounts, sobald sein letzter Mount fertig ist, auch ohne neu gesehene Datei; das alte Feld allein sähe diesen Wechsel nicht. Vor 1.7.2 fehlt die Tabelle, das Feld bleibt "-".

**docs/admin-page.md.** Z. 53 erklärt beide Tabellen und die Rückfall-Regel, Z. 415 (Quellenliste) nennt beide.

**Frische 1.7.2-Instanz und Upgrade ab 1.7.1.** Lokal belegt über die echte Abfrage des Skripts (bash zieht sie mit gestubbtem `sql()` heraus, das sqlite3-Modul fährt sie gegen kleine Datenbanken), neue Testdatei `backend/tests/test_coverage_truth_counters.py`, 14 Fälle mit von Hand gezählter Erwartung: frische Instanz mitten im ersten Crawl (Untergrenze, cap und excluded abgezogen), judged über den Zählern, Upgrade mit laufender Neuzählung (alte Zeile bleibt), Upgrade mit fertiger Neuzählung, zwei Team Folders auf einem Storage (#64, Summe 50 statt 20; `__groupfolders/1` ist kein Präfix von `__groupfolders/10`), ein Ordner noch zählend, ein Ordner noch nicht erreicht, ohne alte Zeile Untergrenze, Zeile eines entfernten Team Folders zählt nicht, innere Wurzel zählt einmal (T-47-07), Freigabe hält den Storage nicht zurück, Wurzel mit unbekanntem Pfad, Vertreter eines Baums über beide Tabellen, vor 1.7.2 nur die alte Tabelle.

Positivkontrollen (B8):
- Regel von 1.7.1 allein (der Zweig ohne Tabelle) verfehlt drei Fälle von 1.7.2 (im Test).
- Vier Sabotagen je eines Regelteils (kein Rückfall, keine Überlappung, kein Provider-Filter, Zeilen nicht gelisteter Wurzeln zählen) machen ihren Fall rot (im Test).
- Gegen den alten Skriptstand (HEAD vor 47-03b, `S/oldtruth/`): `S/47-03b-t2-truth-oldscript.txt`, `9 failed, 5 passed`, `exit=1`. Rot sind genau die Fälle, in denen 1.7.2 anders zählt als die alte Zeile; das wäre der falsche Wert, den die alte Wahrheit auf 1.7.2 erwartet hätte.

Belege:
- Erster Lauf des neuen Tests: `1 failed, 20 passed`, `exit=1`. Die Sabotage "kein Provider-Filter" blieb grün, weil die Freigabe `files/projekt` im Fall in der Home-Wurzel lag und die Überlappungsregel sie ohnehin entfernte. Ursache: der Fall prüfte den Filter nicht unabhängig. Behoben im Test durch eine zweite Freigabe ohne Dateicache-Zeile (Ordner unter der Freigabe gelöscht), die nur der Provider-Filter fernhält. Die Ausgabe dieses ersten Laufs wurde vom Folgelauf in derselben Datei überschrieben; Zahlen hier aus dem Lauf zitiert.
- `S/47-03b-t2-truth.txt`: `21 passed`, `exit=0`.
- `S/47-03b-t2-pytest.txt` (test_coverage_truth_counters, test_coverage_e2e_rollback, test_admin_ui_contract, test_phase33_audit, test_phase34_audit): `293 passed, 133 skipped`, `exit=0`.
- `S/47-03b-t2-gates.txt`: ruff check 0, ruff format 0, pyright 0 errors, vulture 0.
- `bash -n` für coverage_truth.sh, coverage_e2e.sh, aio_install_check.sh: 0.
- shellcheck (aus dem gepinnten actionlint-Abbild, `S/47-03b-shellcheck.txt`, Einzelausgaben in `S/sc/`): alter und neuer Stand haben dieselben Hinweise (coverage_truth 1, coverage_e2e 9, aio_install_check 3, alle vorbestehend: SC2024, SC1091, SC2034, SC2009, SC2086, SC2012); keine neue Meldung. Probe mit absichtlichem SC2086 gesehen.

**Nur in CI belegbar (47-11):** dass die Wahrheit auf dem echten Runner mit Samba und Nextcloud genau die Zahl der Seite trifft (coverage-e2e, Beine gate-crawl, gate-queue, upgrade, upgrade-rc1, upgrade-rc1-cf), und das Uninstall 4 auf allen Serverversionen mit vier Tabellen grün ist. Lokal gibt es kein sqlite3-CLI und keine PHP-Laufzeit außerhalb Docker; ein Vergleich Wahrheit gegen ScanStatsService auf denselben Fällen ist lokal nicht gefahren.

Docker-Fenster (B4, E-47-08): frei vorher 7 730 208 KiB; Start 11:23:42 UTC, Ende 11:25:04 UTC (`docker desktop stop`, danach `docker info` ohne Verbindung); frei danach 5 869 880 KiB. Seriell: Workflow-Gate, dann shellcheck.

## Task 3: Deinstallationstest

`TABLE_LITERALS` trägt `findling_scan_mounts`; damit darf auch dieser Name nicht als Literal in PurgeService stehen. Neu: `created_tables` liest die Tabellen aus `createTable('...')` und `createTable(self::KONST)` der Migrationen, `purged_tables` löst die Einträge `Klasse::KONST` der Konstante `TABLES` in PurgeService über die Klassendateien unter php/lib auf, `table_findings` verlangt Migrationen = Gate-Liste = Purge-Liste. Dazu vier Selbsttests (sauberes Muster, fehlende neue Tabelle, Räumung einer fremden Tabelle, unlesbare Quelle).

- RED vor dem Literal, `S/47-03b-t3-red.txt`: `1 failed, 20 passed`, `exit=1`, Grund `the table findling_scan_mounts is created by a migration and missing from TABLE_LITERALS`.
- GREEN, `S/47-03b-t3-green.txt`: `21 passed`, `exit=0`. Gates `S/47-03b-t3-gates.txt`: alle 0.
- Positivkontrollen `S/47-03b-t3-controls.txt`, `exit=0`: heute keine Meldung; PurgeService ohne `MOUNT_TABLE_NAME` meldet "the purge leaves the table findling_scan_mounts behind"; die Literal-Liste von vorher meldet die fehlende Tabelle; gegen v1.7.1 (Migrationen und Klassen des Tags, je drei Tabellen) meldet das Gate von heute "TABLE_LITERALS names findling_scan_mounts, which no migration creates".

Ein Commit für Task 3 (Owner: ein Commit je Task); RED und GREEN sind oben mit Ausgabe belegt.

## Task 4: Hash-Pins

`backend/tests/test_measurement_scripts.py` ist nicht geändert. In 47-11-PLAN.md Task 1 steht jetzt ein markierter Schritt "PIN-NACHZUG VOR DEM PUSH (Entscheid Nachzug 47-03b)": Pins PHP und Python einmalig nachziehen wie 45-10/46-06, mit unabhängiger Gegenrechnung (Positivkontrolle), eigener test-Commit, nach dem letzten Fix-Commit und vor `audited_head` (damit der auditierte Kopf die Pins enthält). Dazu ein Abnahmekriterium und in Task 2 ein Stopp vor der Push-Frage, falls der Commit fehlt. Vorher stand der Schritt dort nicht.

Bis dahin hat test_measurement_scripts.py lokal 2 rote Tests, bekannt und gewollt: `S/47-03b-pins.txt` (`-k "tree_hash or baumhash"`): `2 failed, 24 passed`, `exit=1`, nämlich `test_the_recipe_reproduces_the_tree_hash_of_the_python_package` (seit 47-02) und `..._of_the_php_half` (seit 47-03). 47-03b ändert weder backend/src noch php/, die Pins verschieben sich durch diesen Nachzug also nicht.

## Abweichungen vom Auftrag

**1. [Rule 2] Neue Testdatei test_coverage_truth_counters.py.** Ohne sie wäre die neue Wahrheit lokal nur syntaktisch geprüft. Sie ist ein neuer Test, kein Bestandstest; läuft in CI mit, braucht nur bash.

**2. [Rule 1] Ruhe-Signatur mit Zahl der fertigen Zeilen.** Nur die Summe von files_seen hätte den Sprung von der alten Zeile auf die Summe der Mounts (E-47-10) nicht als Änderung gesehen; read_settled hätte dann eine Lesung vor dem Sprung als ruhig werten können.

**3. docs/uninstall.md nur ergänzt.** Die Zeilen 366 bis 367 sind eine datierte Messung; sie umzuschreiben hätte eine Messung verfälscht. Stattdessen ein Absatz dahinter und "vier" in den Feststellungen 4 und 5. Abschnitt 1 (gemessen mit drei Tabellen) ist unverändert.

Keine Änderung an Bestandstests außer test_uninstall_contract.py.

## Offene Punkte

- Beweis am echten Runner: coverage-e2e und deploy-harp in 47-11 (eigene Freigaben).
- Vereinfachung der Wahrheit, bekannt: Pfadvergleich der Überlappung über `root_id`, das Produkt nimmt bei Homes `overridden_root`. Wirkt nur bei einem Storage mit mindestens zwei Wurzeln, von denen eine ein Home ist; kommt in der Topologie von coverage-e2e nicht vor. Ausgeschlossene Admin-Mounts (EXCL-04) und der Schalter für External Storage sind in der Wahrheit nicht abgebildet; der Harness setzt den Schalter an und schließt nichts aus.
- `deploy-harp.yml` prüft im Upgrade-Nachweis die Migrationen 1603 und 1700 einzeln (14, 14b); eine Zeile für Version001702 gibt es nicht. Gehört zu 47-10 (Upgrade-Nachweis), hier nicht geändert.
- Pin-Nachzug in 47-11 Task 1 (siehe oben).

## Threat Flags

Keine. Geändert sind nur CI-Skripte, Tests und Doku; neue SQL liest nur Zähler und IDs der Testinstanz.

## Self-Check: PASSED

- backend/tests/test_coverage_truth_counters.py: FOUND
- .planning/phases/47-findling-1-7-2/47-03b-SUMMARY.md: FOUND
- Commits 2030b9bc, cf7f024b, 8eaf3e8c, b2e51cd8: FOUND
