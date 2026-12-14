---
phase: quick-261214-kei
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - THIRD-PARTY.md
  - scripts/release/corresponding_source.py
  - backend/tests/test_corresponding_source.py
  - backend/src/findling/nc/client.py
autonomous: true
requirements: [QUICK-261214-KEI]

must_haves:
  truths:
    - "Die drei in CI roten Tests (test_corresponding_source.py:93, :132, test_third_party_versions.py:99) laufen lokal auf deps/pr78-mirror-pins grün"
    - "Jede Zahl, die neu in THIRD-PARTY.md oder corresponding_source.py steht (sha256, Bibliotheksversion, Commit, Lizenz), ist aus zwei unabhängigen Quellen gemessen, nicht geraten"
    - "nc-py-api 0.31.0 ist gegen die Stellen gelesen, die Findling nutzt (Async-API, ex_app-Exporte, private _session.ocs, Header-Satz), bevor NC_PY_API_VERIFIED_VERSION steigt"
    - "Genau ein neuer Commit auf deps/pr78-mirror-pins, Autor street1983nk, nichts gepusht, Remote-PR-Zweig steht weiter auf fd8b0149"
  artifacts:
    - path: "scripts/release/corresponding_source.py"
      provides: "ARCHIVES für pillow-heif 1.9.0 und RECIPE_READ_FOR_PILLOW_HEIF = 1.9.0"
      contains: "RECIPE_READ_FOR_PILLOW_HEIF: Final = \"1.9.0\""
    - path: "THIRD-PARTY.md"
      provides: "10 Versionszeilen auf den PR-78-Pins, Bibliothekstabelle und Corresponding-Source-Tabelle für 1.9.0"
      contains: "pillow_heif-1.9.0.tar.gz"
    - path: "backend/tests/test_corresponding_source.py"
      provides: "erwartete libheif/libde265/x265-Versionen aus LICENSES_bundled.txt des 1.9.0-Wheels"
  key_links:
    - from: "backend/tests/test_corresponding_source.py"
      to: "backend/uv.lock"
      via: "_locked('pillow-heif') == RECIPE_READ_FOR_PILLOW_HEIF"
      pattern: "RECIPE_READ_FOR_PILLOW_HEIF"
    - from: "backend/tests/test_third_party_versions.py"
      to: "backend/pyproject.toml"
      via: "_venv_rows gegen _pins"
      pattern: "_pins\\(\\)"
---

<objective>
PR #78 (Dependabot-Gruppe python-minor-and-patch, 11 Pins, davon 10 Laufzeit plus ruff 0.17.5 -> 0.17.6 als Dev-Pin ohne THIRD-PARTY-Zeile) ist rot, weil die gespiegelten Angaben nicht mitgezogen wurden. Dieser Plan zieht THIRD-PARTY.md, das Corresponding-Source-Skript samt Test und die nc-py-api-Prüfmarke nach, belegt alles lokal und legt genau einen Fix-Commit auf den lokalen Zweig deps/pr78-mirror-pins.

Purpose: Die Lizenzrechenschaft und die Quellenpflicht (GPL-2.0-or-later x265, LGPL-3.0 libheif/libde265) beschreiben wieder genau das, was das Image ausliefert.
Output: ein Commit auf deps/pr78-mirror-pins, nicht gepusht; Mess-Notizen in der SUMMARY.
</objective>

<execution_context>
@$HOME/.claude/get-shit-done/workflows/execute-plan.md
@$HOME/.claude/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@./CLAUDE.md
@backend/tests/test_third_party_versions.py
@backend/tests/test_corresponding_source.py
@scripts/release/corresponding_source.py
@THIRD-PARTY.md

Repo C:\Users\Student\nextcloud-search, Zweig deps/pr78-mirror-pins auf fd8b0149 (= PR-78-Kopf, = refs/heads/dependabot/uv/backend/python-minor-and-patch-49e42818ee auf origin, per git ls-remote am 14.12. gemessen). origin/main = 37528670.

Scratchpad für alle Downloads: C:/Users/Student/AppData/Local/Temp/claude/s/842486257931/scratchpad/ . Je Download-Art einen eigenen NEUEN leeren Unterordner anlegen (z. B. pr78-sdist/, pr78-wheel-x86/, pr78-wheel-arm/, pr78-libs/, pr78-ncpy/), Hilfsskripte in einem davon getrennten Ordner pr78-tools/. Python, das heruntergeladene Dateien liest, immer mit -I und Pfaden als Argument starten, nie mit dem Download-Ordner als cwd. Nie python - oder python -c mit Heredoc als Agentenaufruf (Owner-Regel 14.11.); kurze Skripte als Datei in pr78-tools/ ablegen und mit uv run --directory backend python -I <skript> <args> oder dem venv-Python starten.

<interfaces>
Stand der gespiegelten Stellen (gelesen am 14.12. auf fd8b0149):

scripts/release/corresponding_source.py
- Zeile 72: class Archive(NamedTuple) mit project, name, version, url, sha256, licence
- Zeile 85: RECIPE_READ_FOR_PILLOW_HEIF: Final = "1.8.1"
- Zeilen 87 bis 119: ARCHIVES, Reihenfolge pillow-heif, x265, libde265, libheif.
  pillow-heif: name pillow_heif-1.8.1.tar.gz, url https://files.pythonhosted.org/packages/source/p/pillow_heif/pillow_heif-1.8.1.tar.gz, sha256 521ebffb..., licence BSD-3-Clause
  x265 4.3: https://github.com/Multicorewareinc/x265/releases/download/4.3/x265_4.3.tar.gz, GPL-2.0-or-later
  libde265 1.1.3: https://github.com/strukturag/libde265/releases/download/v1.1.3/libde265-1.1.3.tar.gz, LGPL-3.0
  libheif 1.23.6: https://github.com/strukturag/libheif/releases/download/v1.23.6/libheif-1.23.6.tar.gz, LGPL-3.0
- Kommentar über Zeile 85: die drei Bibliothekszeilen sind aus libheif/build_libs.py des sdist gelesen (LIBX265_URL, LIBDE265_URL, LIBHEIF_URL).

backend/tests/test_corresponding_source.py
- Zeilen 95 bis 99: Kommentar "(pillow-heif 1.8.1)" und hart erwartete Versionen libheif 1.23.6, libde265 1.1.3, x265 4.3.
- Test 3 (Zeile 132) vergleicht uv.lock-Version von pillow-heif mit RECIPE_READ_FOR_PILLOW_HEIF.
- test_the_stamp_gate_fires_on_a_stale_stamp setzt "1.8.0", bleibt so (weiterhin veraltet).

backend/tests/test_third_party_versions.py
- Zeile 99 test_every_row_names_the_pinned_version; test_the_wheel_libraries_name_the_versions_of_the_source_list liest die Spalte Version der Zeilen libheif/libde265/x265 (erstes Wort) und vergleicht mit ARCHIVES.

THIRD-PARTY.md (Zeilennummern auf fd8b0149)
- Versionszeilen: 163 pypdf 7.0.1, 168 charset-normalizer 3.5.2, 169 lxml 6.1.3, 173 pillow-heif 1.8.1, 397 numpy 2.5.4, 398 onnxruntime 1.31.1, 400 semantic-text-splitter 0.33.2, 448 nc-py-api[app] 0.30.3, 449 fastapi 0.162.5, 450 httpx 0.28.1
- Abschnitt "### pillow-heif and the libraries in its wheels" (ab 205): Prosa "pinned 1.8.1 wheel", Prüfdatum 2026-10-20 (plan 36-02), Bibliothekstabelle mit .so-Dateinamen (libheif ...so.1.23.6, libde265 ...so.0.2.3, libx265 ...so.217), x265-Versionsstring 4.3+1-e9b8812, x265-Größe 11.4 MB arm64 / 22.9 MB amd64 entpackt, Tag-Liste libheif v1.23.6, libde265 v1.1.3, x265 4.3
- Abschnitt "### Corresponding source of the native libraries in the image" (ab 242): wheels.yml am Tag v1.8.1, Commit 0ed53791bef34eeda0182b7a26476f99445922de, Tabelle Zeilen 257 bis 260

backend/src/findling/nc/client.py
- Zeile 48 bis 49: from nc_py_api import AsyncNextcloudApp, NextcloudException; from nc_py_api.ex_app import AppAPIAuthMiddleware, anc_app, run_app, set_handlers
- Zeile 113: NC_PY_API_VERIFIED_VERSION = "0.30.3" ("the release the header layout below was read against")
- Zeile 191: _DEFAULT_AA_VERSION = "2.2.0"; Zeile 226 app_api_headers (AA-VERSION, EX-APP-ID, EX-APP-VERSION, AUTHORIZATION-APP-API, "deliberately the same set the client library puts on its own adapter")
- Zeilen 617 bis 720: sechs Aufrufe nc._session.ocs(...) (private API)

Bewusst NICHT anfassen: backend/pyproject.toml, backend/uv.lock (gehören Dependabot), docs/store-listing.md (historische Belege zu 1.5.0 mit 1.8.1 bleiben Geschichte), CLAUDE.md, .planning/STATE.md.
</interfaces>
</context>

<tasks>

<task type="auto">
  <name>Task 1: pillow-heif 1.9.0 messen und Corresponding Source nachziehen</name>
  <files>scripts/release/corresponding_source.py, backend/tests/test_corresponding_source.py, THIRD-PARTY.md</files>
  <action>
Messen (alles im Scratchpad, je Art ein eigener leerer Ordner):
1. sdist: pillow_heif-1.9.0.tar.gz von https://files.pythonhosted.org/packages/source/p/pillow_heif/pillow_heif-1.9.0.tar.gz laden (curl -fL), sha256sum bilden. Zweite Quelle: PyPI-JSON https://pypi.org/pypi/pillow-heif/1.9.0/json, Eintrag packagetype sdist, digests.sha256 und Dateiname. Beide Werte müssen gleich sein, sonst Abbruch mit Befund. Ebenfalls aus der JSON: info.license / license_expression / Classifier notieren (Lizenz der Quelle, bisher BSD-3-Clause).
2. Aus dem sdist (nur entpacken in seinen Ordner, nichts ausführen) libheif/build_libs.py lesen: LIBX265_URL, LIBDE265_URL, LIBHEIF_URL. Das ist Quelle A der drei Bibliotheksversionen.
3. Wheels: cp313 manylinux x86_64 und aarch64 von pillow-heif 1.9.0 (URLs und sha256 aus derselben PyPI-JSON) in je eigene Ordner laden, sha256 gegen die JSON prüfen, als ZIP entpacken. pillow_heif-1.9.0.dist-info/licenses/LICENSES_bundled.txt beider Wheels lesen (Quelle B), Text beider Wheels vergleichen (identisch erwartet wie bei 1.8.1, Abweichung als Befund in THIRD-PARTY.md benennen). pillow_heif.libs/ auflisten: Dateinamen der libheif-, libde265-, libx265-Objekte (für die Spalte "File in the wheel"), Größe der libx265-Datei je Architektur in MB (eine Nachkommastelle). Den in libx265 einkompilierten Versionsstring mit strings bzw. grep -a nach dem Muster wie 4.3+1-e9b8812 suchen.
4. Quelle A und Quelle B müssen dieselben drei Versionen nennen. Weichen sie ab: Abbruch, Befund in der SUMMARY, nichts raten.
5. Für jede Bibliothek, deren Version sich gegenüber libheif 1.23.6 / libde265 1.1.3 / x265 4.3 geändert hat: Archiv-URL genau so übernehmen, wie build_libs.py sie nennt (der Test verlangt, dass die URL auf /name endet und das Verzeichnis die Version trägt), Archiv laden, sha256sum bilden, als zweite Quelle den GitHub-Release-Asset-Digest per gh api repos/OWNER/REPO/releases/tags/TAG (Feld digest des Assets, falls vorhanden) oder eine veröffentlichte Prüfsumme des Upstreams heranziehen; fehlt beides, zweimal unabhängig laden (zweiter curl in einen zweiten leeren Ordner) und das als Grenze in der SUMMARY benennen. Lizenz der neuen Bibliotheksversion aus COPYING/LICENSE im Archiv gegenlesen. Unveränderte Bibliotheken: Zeile unverändert lassen, nur per sha256 des bereits bekannten Werts nichts neu laden nötig.
6. Upstream-Workflow: Commit des Tags v1.9.0 von bigcat88/pillow_heif per gh api repos/bigcat88/pillow_heif/git/ref/tags/v1.9.0 (bei annotiertem Tag dem Objekt bis zum Commit folgen) und .github/workflows/wheels.yml an diesem Commit lesen: läuft weiterhin libheif/build_libs.py als CIBW_BEFORE_ALL_LINUX? Wenn nein: Abbruch mit Befund, weil dann die Begründung "sdist trägt das Build-Rezept" nicht mehr stimmt.

Nachziehen (per D-36-15 aus dem Test-Docstring: nach Pin-Wechsel Rezept neu lesen):
- corresponding_source.py: RECIPE_READ_FOR_PILLOW_HEIF auf "1.9.0"; pillow-heif-Archive auf name pillow_heif-1.9.0.tar.gz, version 1.9.0, URL .../pillow_heif-1.9.0.tar.gz, gemessene sha256, Lizenz laut Schritt 1; geänderte Bibliothekszeilen nach Schritt 5. Reihenfolge der ARCHIVES beibehalten.
- test_corresponding_source.py: Kommentar "(pillow-heif 1.8.1)" auf 1.9.0, die drei erwarteten Versionen auf die gemessenen Werte. Sonst nichts am Test ändern.
- THIRD-PARTY.md Abschnitt pillow-heif (ab Zeile 205): "pinned 1.8.1 wheel" auf 1.9.0, Prüfsatz auf "on 2026-12-14 (quick 261214-kei)", Bibliothekstabelle (Version, x265-Versionsstring, .so-Dateinamen) auf die Messung, x265-Größen auf die gemessenen entpackten Größen aus den Wheels (Satz so formulieren, dass er Wheel-Dateigröße sagt, falls er bisher Image-Größe meinte), Tag-Liste der Upstream-Tags. Abschnitt Corresponding source: Tag v1.9.0 und gemessener Commit, die vier Tabellenzeilen 1:1 wie ARCHIVES (Name in Backticks, Version, URL, sha256 in Backticks, Lizenz).
Alles Englisch (Datei ist englisch), keine Em- oder En-Dashes, keine Umlaute im Code.
  </action>
  <verify>
    <automated>cd C:/Users/Student/nextcloud-search/backend && uv run pytest tests/test_corresponding_source.py tests/test_third_party_versions.py::test_the_wheel_libraries_name_the_versions_of_the_source_list -q</automated>
  </verify>
  <done>test_corresponding_source.py komplett grün, Bibliothekstest in test_third_party_versions.py grün; jede neue sha256 ist mit zwei Quellen in den Mess-Notizen belegt; Quelle A (build_libs.py) und Quelle B (LICENSES_bundled.txt beider Linux-Wheels) nennen dieselben drei Versionen; git grep "1\.8\.1" -- scripts THIRD-PARTY.md backend/tests liefert keinen Treffer mehr.</done>
</task>

<task type="auto">
  <name>Task 2: Neun weitere Versionszeilen, Lizenzgegenlesung und nc-py-api 0.31.0 prüfen</name>
  <files>THIRD-PARTY.md, backend/src/findling/nc/client.py</files>
  <action>
THIRD-PARTY.md: die Versionsspalte der Zeilen pypdf 7.2.0, charset-normalizer 3.5.3, lxml 6.2.1, pillow-heif 1.9.0 (falls in Task 1 nicht schon gesetzt), numpy 2.5.5, onnxruntime 1.32.0, semantic-text-splitter 0.33.6, nc-py-api[app] 0.31.0, fastapi 0.165.0, httpx 0.29.0 setzen. Werte nicht abtippen, sondern gegen git show HEAD:backend/pyproject.toml prüfen.

Lizenz gegenlesen: für jedes der 10 Pakete die PyPI-JSON https://pypi.org/pypi/NAME/VERSION/json der neuen UND der alten Version holen (in einen eigenen Scratchpad-Ordner), info.license, info.license_expression und License-Classifier vergleichen. Ändert sich etwas, die Lizenzspalte der Zeile anpassen und den Wechsel in der SUMMARY nennen; numpy zusätzlich: die Zeile nennt den Ausdruck der Wheel-Metadaten, den Ausdruck der 2.5.5 dagegen halten. lxml 6.2.1: prüfen, ob die gebündelte libxml2/libxslt-Angabe (MIT) noch stimmt (Changelog bzw. Release-Notiz der 6.2.x nach Lizenzwechsel der gebündelten Bibliotheken durchsehen).

nc-py-api 0.31.0 (Sprung, entfernt die Sync-API): 0.30.3 und 0.31.0 als Wheel oder sdist von PyPI in je einen eigenen Scratchpad-Ordner laden und gezielt vergleichen (diff -r auf die Paketquellen), mindestens: (a) nc_py_api/__init__.py exportiert weiter AsyncNextcloudApp und NextcloudException; (b) nc_py_api/ex_app exportiert weiter AppAPIAuthMiddleware, anc_app, run_app, set_handlers mit unveränderter Signatur; (c) AsyncNextcloudApp._session hat weiter eine Methode ocs mit den Parametern, die client.py in den sechs Aufrufen ab Zeile 617 nutzt; (d) der Header-Satz des Adapters (AA-VERSION, EX-APP-ID, EX-APP-VERSION, AUTHORIZATION-APP-API) und die Herkunft von AA_VERSION sind unverändert; (e) CHANGELOG-Einträge zu 0.31.0 lesen. Zusätzlich git grep im backend/src nach Sync-Namen (NextcloudApp ohne Async-Präfix, from nc_py_api import Nextcloud\b, nc_app ohne a-Präfix): Erwartung kein Treffer.
Wenn (a) bis (d) unverändert: NC_PY_API_VERIFIED_VERSION in client.py auf "0.31.0" heben (der Kommentar über der Konstante verlangt genau diese Neuprüfung bei Upgrade). Wenn etwas davon sich geändert hat: Konstante NICHT heben, nichts am Code umbauen (Umfang nicht ausweiten), Befund mit Datei und Zeile der 0.31.0-Quelle in der SUMMARY festhalten und im Abschlussbericht als Blocker für den Merge von PR #78 melden.
  </action>
  <verify>
    <automated>cd C:/Users/Student/nextcloud-search/backend && uv run pytest tests/test_third_party_versions.py -q</automated>
  </verify>
  <done>test_third_party_versions.py komplett grün; Lizenzvergleich alt gegen neu für alle 10 Pakete in den Mess-Notizen (Tabelle Paket, alt, neu, gleich/geändert); nc-py-api-Vergleich (a) bis (e) mit Ergebnis je Punkt dokumentiert; NC_PY_API_VERIFIED_VERSION steht nur dann auf 0.31.0, wenn (a) bis (d) belegt unverändert sind.</done>
</task>

<task type="auto">
  <name>Task 3: Gates, lokaler Beleg der 11 Pins, ein Commit, Remote unverändert</name>
  <files>(keine neuen; Commit über Task 1 und 2)</files>
  <action>
Gates im backend-Verzeichnis, jeweils mit echtem Exit-Code, Ausgabe in eine Datei im Scratchpad statt durch tail: uv run ruff check . ; uv run ruff format --check . ; PYRIGHT_PYTHON_FORCE_VERSION=latest uv run pyright ; uv run vulture (mit der im Repo üblichen Konfiguration bzw. dem CI-Aufruf aus .github/workflows; vorher dort nachsehen und genau den CI-Befehl nehmen). ruff und Format auch auf scripts/release/corresponding_source.py, falls der CI-Aufruf scripts/ mit abdeckt.
Pins lokal belegen: uv sync --locked (installiert die 11 Pins aus uv.lock von fd8b0149 ins venv), danach uv pip list gegen die 11 erwarteten Versionen prüfen (10 Laufzeit plus ruff 0.17.6). Import-Smoke: kleines Skript in pr78-tools/ mit uv run python -I SKRIPT, das findling.main, findling.nc.client, findling.extract, findling.embed, findling.query, findling.index, pillow_heif, pypdf, lxml.etree, charset_normalizer, numpy, onnxruntime, semantic_text_splitter, fastapi, httpx und nc_py_api importiert und je Paket __version__ bzw. importlib.metadata.version ausgibt; Exit-Code 0 und Versionen gleich den Pins. Danach gezielt (kein voller Lauf, RAM-Regel): uv run pytest tests/test_corresponding_source.py tests/test_third_party_versions.py tests/test_gateway_client.py tests/test_files_client.py tests/test_queue_client.py -q, Ausgabe in Datei, Exit-Code und neue Warnungen (insbesondere DeprecationWarning aus nc_py_api oder httpx 0.29) lesen und in der SUMMARY nennen.
Commit: git status muss genau THIRD-PARTY.md, scripts/release/corresponding_source.py, backend/tests/test_corresponding_source.py und ggf. backend/src/findling/nc/client.py als geändert zeigen, keine Downloads im Repo, pyproject.toml und uv.lock unverändert (git diff --quiet fd8b0149 -- backend/pyproject.toml backend/uv.lock). Ein Commit mit Autor und Committer street1983nk <k.cherif@outlook.de>, Betreff im Repo-Stil, z. B. "chore(deps): mirror the PR #78 pins in THIRD-PARTY.md and the corresponding source", Rumpf als englische Faktenliste (welche 10 Zeilen, pillow-heif 1.9.0 sdist sha256 und Rezept neu gelesen, Bibliotheksversionen aus build_libs.py und LICENSES_bundled.txt, ob nc-py-api-Prüfmarke gehoben wurde, welche Gates grün). KEINE Claude-Session-Zeile (Owner-Regel geht der Attribution vor), keine Wörter closes/fixes/resolves mit #N. Nicht pushen.
Beleg Remote unverändert: git ls-remote origin refs/heads/dependabot/uv/backend/python-minor-and-patch-49e42818ee muss weiter fd8b0149aecc2440f1dcc73f2fc2165db6b50045 zeigen; git log --oneline fd8b0149..HEAD zeigt genau einen Commit.
  </action>
  <verify>
    <automated>cd C:/Users/Student/nextcloud-search && git rev-list --count fd8b0149..HEAD && git diff --quiet fd8b0149 -- backend/pyproject.toml backend/uv.lock && git ls-remote origin refs/heads/dependabot/uv/backend/python-minor-and-patch-49e42818ee</automated>
  </verify>
  <done>ruff check, ruff format --check, pyright, vulture mit Exit 0; uv sync --locked ok, 11 Pins im venv belegt, Import-Smoke Exit 0; die fünf gezielten Testdateien grün; rev-list zählt 1; pyproject.toml und uv.lock unverändert; ls-remote zeigt fd8b0149aecc2440f1dcc73f2fc2165db6b50045; Commit-Autor street1983nk, keine Session-Zeile.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| PyPI / GitHub -> Scratchpad | heruntergeladene sdists, Wheels und Quellarchive sind nicht vertrauenswürdig |
| Messwert -> THIRD-PARTY.md / ARCHIVES | eine falsche sha256 oder Version würde die Quellenpflicht scheinbar erfüllen |
| lokaler Zweig -> origin | Push nur nach Owner-Freigabe |

## STRIDE Threat Register

| Threat ID | Category | Component | Disposition | Mitigation Plan |
|-----------|----------|-----------|-------------|-----------------|
| T-kei-01 | Tampering | Downloads im Scratchpad | mitigate | je Art eigener leerer Ordner, nur entpacken und lesen, nie ausführen; Python mit -I und Pfad als Argument, Skripte in getrenntem Ordner |
| T-kei-02 | Tampering | sha256 in ARCHIVES und Tabelle | mitigate | jede sha256 aus zwei unabhängigen Quellen (eigene Messung plus PyPI-JSON bzw. GitHub-Asset-Digest), Abweichung bricht ab |
| T-kei-03 | Repudiation | Bibliotheksversionen | mitigate | Quelle A build_libs.py des sdist gegen Quelle B LICENSES_bundled.txt beider Linux-Wheels, keine geratene Version |
| T-kei-04 | Elevation of Privilege | nc-py-api 0.31.0 private _session.ocs und Header-Satz | mitigate | Quellvergleich 0.30.3 gegen 0.31.0 (a bis e), Prüfmarke nur bei belegter Gleichheit; gezielte Client-Tests |
| T-kei-05 | Tampering | Remote-PR-Zweig | mitigate | kein Push, ls-remote-Beleg auf fd8b0149 am Ende |
| T-kei-SC | Tampering | uv sync der 11 Pins | accept | Pins und Hashes kommen unverändert aus dem uv.lock von Dependabot (uv prüft die Lock-Hashes), keine neuen Pakete in diesem Plan |
</threat_model>

<verification>
- pytest gezielt: tests/test_corresponding_source.py, tests/test_third_party_versions.py, tests/test_gateway_client.py, tests/test_files_client.py, tests/test_queue_client.py grün
- Gates ruff, ruff format --check, pyright (latest), vulture grün
- git grep -n "1\.8\.1\|0\.30\.3\|0\.162\.5\|7\.0\.1" -- THIRD-PARTY.md scripts backend/tests: nur noch Treffer, die bewusst Geschichte sind (in der SUMMARY einzeln begründet) oder keine
- Ein Commit, nicht gepusht, Remote auf fd8b0149
</verification>

<success_criteria>
Die drei in CI roten Tests sind lokal grün, ohne dass pyproject.toml oder uv.lock berührt wurden; alle neuen Zahlen sind doppelt belegt; der Commit liegt bereit für den Push auf den Dependabot-Zweig nach Owner-Freigabe.
</success_criteria>

<output>
Create `.planning/quick/261214-kei-pr-78-dependabot-gruppe-gespiegelte-pins/261214-kei-SUMMARY.md` when done (Mess-Notizen: sha256 mit beiden Quellen, Bibliotheksversionen A/B, Upstream-Commit v1.9.0, Lizenzvergleich 10 Pakete, nc-py-api a bis e, Gate-Exit-Codes, Commit-Hash, ls-remote-Ausgabe).
</output>
