---
phase: quick-261214-jci
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - backend/tests/test_measurement_scripts.py
  - CHANGELOG.md
autonomous: true
requirements: [QUICK-261214-JCI]

must_haves:
  truths:
    - "fix/work-stock-per-kind liegt mit genau einem eigenen Commit auf origin/main 94e1920d (git merge-base HEAD origin/main == 94e1920d)"
    - "Der Commit trägt weiter Autor street1983nk <k.cherif@outlook.de>, keine Claude-Session-Zeile, kein closes/fixes/resolves #N"
    - "PHP_TREE_HASH_TODAY entspricht dem Rezept über php/ des rebasten Baums, PHP_FILES_TODAY der gemessenen Dateizahl"
    - "PACKAGE_FILES_TODAY/PACKAGE_TREE_HASH_TODAY sind exakt der main-Stand (83 / 1701747e...), weil #76 unter backend/src/findling nichts ändert"
    - "Zwei Positivkontrollen belegt: Rezept über git archive 94e1920d:php gibt 0e688578 (main-Konstante), und eine unabhängige find/sort/sha256sum-Pipeline gibt denselben neuen Hash wie das Rezept"
    - "ruff check, ruff format --check, pyright, vulture grün; pytest auf test_measurement_scripts.py grün"
    - "Nichts gepusht: origin/fix/work-stock-per-kind steht weiter auf fc9edd47"
  artifacts:
    - path: "backend/tests/test_measurement_scripts.py"
      provides: "Neue PHP-Tageskonstante mit Kommentar inkl. Positivkontrolle gegen 94e1920d"
      contains: "PHP_TREE_HASH_TODAY"
  key_links:
    - from: "backend/tests/test_measurement_scripts.py::test_the_recipe_reproduces_the_tree_hash_of_the_php_half"
      to: "docs/measurements/2026-09-v12-messung/skripte/40b-baumhash.py"
      via: "run_the_recipe(REPO_ROOT / 'php', '**/*.php')"
      pattern: "PHP_TREE_HASH_TODAY"
---

<objective>
PR #76 (Zweig fix/work-stock-per-kind, Kopf fc9edd47, Issue #61) auf den aktuellen main 94e1920d nachziehen und die PHP-Baumhash-Tageskonstante für den neuen Baum neu berechnen, mit Positivkontrolle. Nicht pushen.

Purpose: Nach #77 (37c2e579, PHP-Baum) und #60 (94e1920d, Python-Paket) ist die Konstante auf dem Zweig veraltet und kollidiert; ohne Nachziehen ist die CI von #76 rot oder der Merge stellt einen falschen Hash auf main.
Output: ein rebaster Commit auf fix/work-stock-per-kind (lokal), grüne Gates, Belegzeilen in der SUMMARY.
</objective>

<execution_context>
@$HOME/.claude/get-shit-done/workflows/execute-plan.md
@$HOME/.claude/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@./CLAUDE.md

Erhobene Fakten (Planer, 2026-12-14; nicht neu erheben, nur per rev-parse bestätigen):
- merge-base HEAD origin/main = bce93f6d. Damit ist nur EIN Commit zu verpflanzen: fc9edd47 "fix(index): the work stock names the kind it is waiting for". bce93f6d und e393e565 sind schon Vorfahren von main.
- fc9edd47 ändert: CHANGELOG.md, backend/tests/test_measurement_scripts.py (nur Kommentar + PHP_TREE_HASH_TODAY, Zeilen ~1634-1645), docs/ocr.md, php/lib/Command/IndexCommand.php, php/lib/Db/QueueMapper.php, php/lib/Service/QueueService.php, php/tests/Unit/IndexCommandTest.php, php/tests/Unit/QueueServiceTest.php.
- Von diesen Dateien hat main seit bce93f6d nur CHANGELOG.md (+17 Zeilen) und test_measurement_scripts.py geändert. Konflikte also erwartbar nur dort; PHP-Dateien und docs/ocr.md sollten sauber durchgehen.
- main-Stand der Konstanten (origin/main:backend/tests/test_measurement_scripts.py):
  - Zeile 1647/1648: PHP_FILES_TODAY = 148, PHP_TREE_HASH_TODAY = "0e688578a815d97e66bd89d9a29dc3edf83b92793401536cb1efe9c567ba49ae", darüber zwei Kommentarabsätze vom 2026-12-14 (#77 und dessen Review).
  - Zeile 3262/3263: PACKAGE_FILES_TODAY = 83, PACKAGE_TREE_HASH_TODAY = "1701747e46e13253631117c48473b01eea45f9a94017c6088d69058757f768a7".
  - Der Zweig hat noch PACKAGE_TREE_HASH_TODAY "9af19b73..." (Altstand von bce93f6d); nach dem Rebase gilt der main-Wert. Klarstellung zur Aufgabenstellung: das Paket-Rezept hasht REPO_ROOT/backend/src/findling mit "**/*.py", NICHT backend/tests. Die Testdatei selbst fließt in keinen Baumhash ein, #76 bewegt das Paketpaar also nicht.
- Zweig-Kommentar von fc9edd47 (nach den main-Absätzen einfügen, Schlusssatz aktualisieren): "Moved on 2026-12-09 by issue #61 (the work stock names the kind it is waiting for): QueueMapper gained countScheduledByKind and countRunningByKind ... No file came or went. The recipe gave 83119123; the recipe over git archive of bce93f6d, the last commit before this change, gave bdef3ea9 with 148 files (positive control)."
- Commit-Nachricht von fc9edd47, Zeile 25: "PHP_TREE_HASH_TODAY follows in this commit, with its positive control." bleibt wahr; Nachricht unverändert lassen.
- Rezept: docs/measurements/2026-09-v12-messung/skripte/40b-baumhash.py, Aufruf `python 40b-baumhash.py <root> "<glob>"`, druckt "dateien: N" und "baumhash: <hex>". Algorithmus: sha256 über, nach relativem posix-Pfad sortiert, je Datei `<relpfad>\0<sha256hex des Inhalts mit CRLF->LF>\n`.
- Tests: test_the_recipe_reproduces_the_tree_hash_of_the_php_half (~Zeile 3392) und test_the_recipe_reproduces_the_tree_hash_of_the_python_package (~Zeile 3370).
- git config user.name/email = street1983nk / k.cherif@outlook.de (Committer bleibt damit gleich).
- Scratchpad: C:/Users/Student/AppData/Local/Temp/claude/s/842486257931/scratchpad
</context>

<tasks>

<task type="auto">
  <name>Task 1: Rebase auf origin/main, Konflikte lösen, PHP-Hash neu messen und mit zwei Positivkontrollen belegen</name>
  <files>backend/tests/test_measurement_scripts.py, CHANGELOG.md</files>
  <action>
Arbeitsverzeichnis C:/Users/Student/nextcloud-search, Zweig fix/work-stock-per-kind, kein Worktree. Kein git push. Kein git fetch nötig.

1. Vorbedingungen prüfen, bei Abweichung stoppen und berichten: `git status --porcelain` zeigt nichts außer dem untracked Ordner .planning/quick/261214-jci-...; `git rev-parse HEAD` beginnt mit fc9edd47; `git rev-parse origin/main` beginnt mit 94e1920d; `git rev-list --count origin/main..HEAD` = 1.
2. Sicherungszeiger anlegen: `git branch backup/work-stock-per-kind-fc9edd47 fc9edd47` (bleibt lokal).
3. `git rebase origin/main`. Erwartete Konflikte nur in CHANGELOG.md und backend/tests/test_measurement_scripts.py. Konflikt in einer PHP-Datei oder in docs/ocr.md: `git rebase --abort`, stoppen, berichten.
4. CHANGELOG.md: beide Seiten behalten. Einträge von main (#77, #60) unverändert, den Eintrag von #76 in denselben Abschnitt, in derselben Gliederung und allen Sprachen, die der Zweig mitbringt. Keine Konfliktmarker.
5. backend/tests/test_measurement_scripts.py:
   - Paketpaar (~Zeile 3262): exakt main-Stand (83 / 1701747e...).
   - PHP-Block (~Zeile 1630 bis 1650): beide main-Absätze vom 2026-12-14 behalten, danach den #61-Absatz des Zweigs anhängen, dann PHP_FILES_TODAY und PHP_TREE_HASH_TODAY. Vorläufig den main-Wert 0e688578... stehen lassen.
6. Messung auf dem Arbeitsbaum (im Konfliktzustand sind die PHP-Änderungen von #76 bereits angewandt): `cd backend && uv run python ../docs/measurements/2026-09-v12-messung/skripte/40b-baumhash.py ../php "**/*.php"`. Erwartet "dateien: 148" (fc9edd47 fügt keine Datei hinzu). Bei anderer Zahl `git status --ignored php/` prüfen (nicht versionierte .php-Dateien verfälschen die Messung) und berichten, nicht raten.
7. Positivkontrolle A (main-Hash reproduzieren): leeres Verzeichnis <scratchpad>/main94 anlegen, `git archive 94e1920d php | tar -x -C <scratchpad>/main94`, dann das Rezept über <scratchpad>/main94/php mit "**/*.php". Muss "dateien: 148" und baumhash 0e688578a815d97e... ergeben. Abweichung: stoppen, berichten.
8. Positivkontrolle B (unabhängiges Muster, nicht das Python-Rezept): in Git Bash ein kleines Skript im Scratchpad, das für ein Wurzelverzeichnis alle Dateien per `find . -type f -name '*.php'` sammelt, das führende "./" per sed entfernt, mit `LC_ALL=C sort` sortiert und je Datei den Inhaltshash als `sed 's/\r$//' "$p" | sha256sum | cut -d' ' -f1` bildet (CRLF zu LF; nicht `tr -d '\r'`, das entfernt auch einzelne CR), dann `printf '%s\0%s\n' "$p" "$h"` ausgibt; die gesamte Ausgabe geht durch `sha256sum`. Erst über <scratchpad>/main94/php laufen lassen: muss 0e688578... geben (kontrolliert die Pipeline selbst; gibt sie es nicht, ist die Pipeline falsch, nicht das Rezept, also Pipeline korrigieren). Dann über php/ des Arbeitsbaums: muss den Rezept-Hash aus Schritt 6 ergeben, Dateizahl per `wc -l` gleich der Rezeptzahl.
9. Neuen Hash (und PHP_FILES_TODAY, falls ≠ 148) eintragen. Den #61-Kommentarabsatz englisch, ASCII, ohne Umlaute fortschreiben: Datum 2026-12-09 und Inhaltsbeschreibung bleiben; Schlusssatz ersetzen durch "Remeasured on 2026-12-14 after the rebase onto 94e1920d. The recipe gave <erste 8 Hex des neuen Hashes>; the recipe over git archive of 94e1920d, the last commit on main before this change, gave 0e688578 with 148 files (positive control)." Zeilenlänge gemäß ruff line-length in backend/pyproject.toml.
10. `git diff --check`; `git grep -nE '^(<<<<<<<|>>>>>>>)' -- CHANGELOG.md backend/tests/test_measurement_scripts.py` muss leer sein. Dann `git add CHANGELOG.md backend/tests/test_measurement_scripts.py` und `GIT_EDITOR=true git rebase --continue` (Nachricht unverändert, KEINE Claude-Session-Zeile, keine closes-Wörter).
11. <scratchpad>/main94 löschen; Skript aus Schritt 8 im Scratchpad behalten, die vier Messwerte (Rezept neu, Rezept main94, Pipeline neu, Pipeline main94) für die SUMMARY notieren.
  </action>
  <verify>
    <automated>cd /c/Users/Student/nextcloud-search && test "$(git merge-base HEAD origin/main | cut -c1-8)" = 94e1920d && test "$(git rev-list --count origin/main..HEAD)" = 1 && git log -1 --format='%an <%ae>' | grep -qx 'street1983nk <k.cherif@outlook.de>' && ! git log -1 --format=%B | grep -qiE 'claude-session|(close|fixe|resolve)[sd]? #[0-9]' && ! git grep -nE '^(<<<<<<<|>>>>>>>)' -- CHANGELOG.md backend/tests/test_measurement_scripts.py && grep -q '^PACKAGE_TREE_HASH_TODAY = "1701747e' backend/tests/test_measurement_scripts.py && ! grep -q '^PHP_TREE_HASH_TODAY = "0e688578' backend/tests/test_measurement_scripts.py && test -z "$(git status --porcelain -- php backend CHANGELOG.md docs)" && echo OK</automated>
  </verify>
  <done>Ein Commit über 94e1920d, Autor unverändert, keine Konfliktmarker, Paketpaar = main, PHP-Hash neu und durch Positivkontrolle A (0e688578 reproduziert) und B (unabhängige Pipeline = Rezept, an main94 kalibriert) belegt.</done>
</task>

<task type="auto">
  <name>Task 2: Python-Gates und gezielter pytest auf dem rebasten Stand</name>
  <files>backend/tests/test_measurement_scripts.py</files>
  <action>
Aus C:/Users/Student/nextcloud-search/backend mit uv (lokales System-Python ist defekt), Ausgaben jeweils in eine Datei im Scratchpad und den echten Exit-Code auswerten, nicht durch tail kürzen:
1. `uv run ruff check .` und `uv run ruff format --check .`
2. `PYRIGHT_PYTHON_FORCE_VERSION=latest uv run pyright` (Projektregel: Version wie CI)
3. `uv run vulture` (Konfiguration aus [tool.vulture] in pyproject.toml)
4. `uv run pytest tests/test_measurement_scripts.py -q -p no:cacheprovider > <scratchpad>/pytest-261214-jci.txt 2>&1; echo $?` , nur diese Datei, KEIN voller pytest-Lauf (RAM-Regel). Insbesondere müssen test_the_recipe_reproduces_the_tree_hash_of_the_php_half und ..._python_package grün sein. Neue Warnungen in der Ausgabe lesen und in der SUMMARY nennen.
Schlägt ein Gate nur wegen der Kommentar-/Konstantenzeilen fehl (z. B. Zeilenlänge, Format): beheben und mit `git commit --amend --no-edit` in den einen Commit falten (Autor bleibt, Nachricht unverändert). Schlägt ein Gate auf Code fehl, den dieser Rebase nicht berührt: nicht reparieren, als Befund berichten (Hotfix-Umfang nicht ausweiten).
Kein git push. Am Ende `git rev-parse origin/fix/work-stock-per-kind` muss weiter fc9edd47... sein.
  </action>
  <verify>
    <automated>cd /c/Users/Student/nextcloud-search/backend && uv run ruff check . && uv run ruff format --check . && PYRIGHT_PYTHON_FORCE_VERSION=latest uv run pyright && uv run vulture && uv run pytest tests/test_measurement_scripts.py -q -p no:cacheprovider && test "$(git rev-parse origin/fix/work-stock-per-kind | cut -c1-8)" = fc9edd47 && echo GATES-OK</automated>
  </verify>
  <done>Alle vier Gates und der gezielte pytest mit Exit 0; Remote-Zweig unverändert (nicht gepusht); SUMMARY nennt neuen Hash, beide Positivkontrollen, den neuen lokalen Commit-Hash und den Sicherungszweig backup/work-stock-per-kind-fc9edd47.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| lokaler Zweig -> origin | Push würde fremde CI und PR #76 verändern; bleibt in diesem Plan geschlossen |

## STRIDE Threat Register

| Threat ID | Category | Component | Disposition | Mitigation Plan |
|-----------|----------|-----------|-------------|-----------------|
| T-jci-01 | Tampering | Rebase-Konfliktauflösung | mitigate | Sicherungszweig backup/work-stock-per-kind-fc9edd47 vor dem Rebase; Abbruch bei unerwartetem Konflikt in PHP/docs |
| T-jci-02 | Repudiation | Baumhash-Konstante | mitigate | Zwei Positivkontrollen (Rezept reproduziert main-Hash, unabhängige Pipeline kalibriert an main94 und gleich Rezept), Belegzeile im Kommentar |
| T-jci-03 | Spoofing | Commit-Autorschaft | mitigate | Autor-Check im verify, GIT_EDITOR=true / --no-edit, keine Claude-Session-Zeile |
| T-jci-04 | Elevation | ungewollter Push | mitigate | kein push-Befehl im Plan; verify prüft origin/fix/work-stock-per-kind = fc9edd47 |
</threat_model>

<verification>
- `git log --oneline origin/main..HEAD` zeigt genau einen Commit "fix(index): the work stock names the kind it is waiting for".
- `git diff origin/main --stat` zeigt nur die acht Dateien von #76.
- Positivkontrollen A und B mit Werten in der SUMMARY.
- Gates und gezielter pytest grün.
</verification>

<success_criteria>
fix/work-stock-per-kind steht lokal als ein Commit auf 94e1920d, PHP_TREE_HASH_TODAY ist neu gemessen und doppelt belegt, Paketpaar = main, alle Gates grün, nichts gepusht. Push erfolgt erst nach Owner-Freigabe außerhalb dieses Plans (dann force-with-lease auf den PR-Zweig).
</success_criteria>

<output>
Create `.planning/quick/261214-jci-pr-76-auf-main-nachziehen-und-baumhash-n/261214-jci-SUMMARY.md` when done
</output>
