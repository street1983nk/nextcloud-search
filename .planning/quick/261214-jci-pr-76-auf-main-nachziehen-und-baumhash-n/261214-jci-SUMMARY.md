---
phase: quick-261214-jci
plan: 01
status: complete
subsystem: branch-maintenance
tags: [rebase, baumhash, pr-76, issue-61]
key-files:
  modified:
    - CHANGELOG.md
    - backend/tests/test_measurement_scripts.py
metrics:
  completed: 2026-12-14
---

# Quick 261214-jci: PR #76 auf main nachgezogen, PHP-Baumhash neu gemessen

PR-Zweig fix/work-stock-per-kind lokal als ein Commit auf origin/main 94e1920d verpflanzt, PHP_TREE_HASH_TODAY neu gemessen (65b995f8) und doppelt belegt. Nicht gepusht.

## Ergebnis

- Neuer Kopf: `97a72f5244babce90aa4a3e4e8dcc8643412655f` (vorher fc9edd47)
- `git merge-base HEAD origin/main` = 94e1920d415189987b506e640f14ec982c75c1bd, `git log origin/main..HEAD` = genau 1 Commit
- Autor street1983nk <k.cherif@outlook.de>, Committer street1983nk, Nachricht unverändert, keine Session-Zeile, keine closes-Wörter (grep Exit 1)
- `git diff origin/main --stat`: genau die acht Dateien von #76
- Patch auf php/ und docs/ zeilengleich mit fc9edd47 (diff ohne index-Zeilen leer)
- Sicherungszweig lokal: `backup/work-stock-per-kind-fc9edd47` -> fc9edd47

## Konfliktauflösung

- CHANGELOG.md: unter [Unreleased] bleibt `### Added` (Pfad-Attribut, #77) von main, darunter `### Changed` (#76). Die `### Fixed`-Einträge, die der Zweig noch unter Unreleased hatte, gehören auf main zu [1.7.2] und bleiben dort.
- backend/tests/test_measurement_scripts.py: beide main-Absätze vom 2026-12-13/14 behalten, #61-Absatz danach, Schlusssatz auf die Neumessung umgestellt. Paketpaar unverändert main-Stand: PACKAGE_FILES_TODAY = 83, PACKAGE_TREE_HASH_TODAY = 1701747e... (Konflikt dort trat gar nicht auf).
- Keine Konflikte in PHP-Dateien oder docs/ocr.md.

## Hash-Werte

| Konstante | alt (Zweig fc9edd47) | main 94e1920d | neu (97a72f52) |
|---|---|---|---|
| PHP_FILES_TODAY | 148 | 148 | 148 |
| PHP_TREE_HASH_TODAY | 83119123... | 0e688578... | 65b995f85849af675d29f33a339a8693082f32a6ae1429603c62f6bc5be80041 |
| PACKAGE_FILES_TODAY | 83 | 83 | 83 |
| PACKAGE_TREE_HASH_TODAY | 9af19b73... (Altstand) | 1701747e... | 1701747e... |

Messwerte:

| Messung | dateien | baumhash |
|---|---|---|
| Rezept 40b über Index-Export php/ (Konfliktstand) | 148 | 65b995f8... |
| Rezept 40b über git archive 94e1920d php (Kontrolle A) | 148 | 0e688578... (= main-Konstante) |
| Pipeline find/sort/sed/sha256sum über 94e1920d (Kalibrierung B) | 148 | 0e688578... |
| Pipeline find/sort/sed/sha256sum über Index-Export (Kontrolle B) | 148 | 65b995f8... (= Rezept) |
| Rezept 40b über git archive HEAD php nach dem Commit | 148 | 65b995f8... |

Pipeline-Skript bleibt unter `C:/Users/Student/AppData/Local/Temp/claude/s/842486257931/scratchpad/pipeline-baumhash.sh`.

## Abweichung vom Plan

**[Rule 3 - Messumgebung] Messung über den Index-Export statt den Arbeitsbaum**
- Schritt 6 über `../php` im Arbeitsbaum ergab `dateien: 232`. Ursache per `git status --ignored php` geprüft: der ignorierte Ordner `php/tools/php-cs-fixer/vendor/` (lokale Werkzeug-Abhängigkeiten, 84 fremde .php-Dateien), nicht versioniert, nicht in CI.
- Gemessen wurde daher über `git ls-files php | git checkout-index --stdin --prefix=...` (die 148 versionierten Dateien mit den Änderungen von #76). `diff -r` gegen den Arbeitsbaum ohne vendor: gleich. Nach dem Commit zusätzlich über `git archive HEAD php` bestätigt.
- vendor wurde nicht angefasst.

## Gates

| Gate | Ergebnis |
|---|---|
| uv run ruff check . | Exit 0, "All checks passed!" |
| uv run ruff format --check . | Exit 0, "274 files already formatted" |
| PYRIGHT_PYTHON_FORCE_VERSION=latest uv run pyright | Exit 0, 0 errors, 0 warnings |
| uv run vulture | Exit 0, keine Ausgabe |
| pytest tests/test_measurement_scripts.py im Repo | Exit 1: 1 failed, 587 passed; einziger Fehler `test_the_recipe_reproduces_the_tree_hash_of_the_php_half` mit `assert 232 == 148` (derselbe lokale vendor-Ordner) |
| pytest tests/test_measurement_scripts.py auf sauberem `git archive HEAD` | Exit 0, 588 passed, keine Warnungen |
| Gegenprobe: -k php_half auf sauberem `git archive origin/main` | Exit 0, 2 passed |

Befund (nicht repariert, außerhalb des Umfangs): Lokal schlägt der PHP-Baumhash-Test auf jedem Stand fehl, solange `php/tools/php-cs-fixer/vendor/` existiert, weil das Rezept per Glob auch ignorierte Dateien zählt. CI ist nicht betroffen (frischer Checkout).

## Nichts gepusht

- `git rev-parse origin/fix/work-stock-per-kind` = fc9edd479d4a36958dd3fb33815fa5b77b6c8d5d (unverändert)
- Push braucht Owner-Freigabe, dann `git push --force-with-lease=fix/work-stock-per-kind:fc9edd47 origin fix/work-stock-per-kind`.

## Self-Check: PASSED

- 97a72f52 existiert, Elternteil 94e1920d
- backup/work-stock-per-kind-fc9edd47 existiert
- Konfliktmarker: keine (git grep leer)
