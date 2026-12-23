# Phase 49: Feldsuche mit Umlaut und Antwortentwürfe - Musterkarte

**Erstellt:** 2026-12-23, Zeilenangaben auf HEAD `25f909cd`
**Dateien:** 10 (6 geändert, 1 Planungseintrag, 3 neu)
**Vorbilder gefunden:** 10 von 10, alle getrackt

## Einordnung

| Datei | Rolle | Datenfluss | Vorbild | Güte |
|---|---|---|---|---|
| `backend/src/findling/query/rewrite.py` | utility | transform | derselbe Zweig, Zeilen 790 bis 810 | exakt |
| `backend/tests/test_han_variants.py` | test | transform | dieselbe Datei, Zeilen 64 bis 93 und 164 bis 214 | exakt |
| `backend/tests/test_search_endpoint.py` | test | request-response | dieselbe Datei, Zeilen 71 bis 75, 126 bis 147, 554 bis 597 | exakt |
| `backend/tests/test_snippets_endpoint.py` | test | request-response | dieselbe Datei, Zeilen 92 bis 111, 252 bis 266 | exakt |
| `backend/tests/test_diagnose_endpoint.py` | test | request-response | dieselbe Datei, Zeilen 400 bis 458 | exakt |
| `backend/tests/test_measurement_scripts.py` | test (Wächter) | file-I/O | dieselbe Datei, Zeilen 3263 bis 3295 | exakt |
| `.planning/BACKLOG.md` | Planung | entfällt | BL-F05, ab Zeile 350 | exakt |
| Entwurf #58, Entwurf #61, Entwurf PR #84 (je eine `.md` im Phasenordner) | Entwurf | entfällt | `38-ENTWURF-ISSUE-33.md` (Form), `45-ANTWORTEN.md` (Ton, Verlauf) | gut |

`api/search.py`, `api/snippets.py` und `api/diagnose.py` werden nicht geändert, sie erben die Korrektur.

## Zuordnung je Datei

### `backend/src/findling/query/rewrite.py`

**Heutiger Zweig (Zeilen 790, 806 bis 810), er wird zur Schleife:**
```python
    if _only_excluding(errors):
        # ... Kommentar, Zeilen 791 bis 805 ...
        unvaried = add_umlaut_variants(residual, han=False).strip()
        if unvaried != rewritten:
            plain, plain_errors = parse(unvaried)
            if not _only_excluding(plain_errors):
                parsed, errors, rewritten = plain, plain_errors, unvaried
```
- Zielfassung: Codebeispiel in `49-RESEARCH.md`, Abschnitt 2. Reihenfolge fest: erst `han=False`, dann `residual.strip()`.
- Beibehalten: das Dreiertupel `parsed, errors, rewritten` wird gemeinsam gesetzt; gefragt wird der Parser, nichts wird vorhergesagt.
- **Kommentar mitziehen:** Zeilen 791 bis 805, falsch wird der Satz in 804 und 805 („the umlaut group or two dropped terms do is what they did before“; für „two dropped terms“ bleibt er wahr). Dazu der Docstring von `add_umlaut_variants`, Zeilen 489 bis 491.
- Kommentarstil: englisch, begründend, mit gemessenem Fall und Issue-Bezug, ohne Gedankenstriche.
- Protokoll: `LOGGER.debug("the query parser reported %d issue(s)", len(errors))` bleibt, wie es ist; keine neue Log-Zeile.

### `backend/tests/test_han_variants.py`

**Fixture (Zeilen 64 bis 79):** Schleife in einen Helfer ziehen, den beide Fixtures rufen. `CORPUS` (Zeilen 39 bis 46) nicht erweitern, sonst kippt `{5, 6}` in Zeile 214.
```python
@pytest.fixture(scope="module")
def index(tmp_path_factory: pytest.TempPathFactory) -> Index:
    built = open_index(tmp_path_factory.mktemp("zh-variants"), CONSTITUENTS)
    writer = built.writer(heap_size=15_000_000, num_threads=1)
    for file_id, body in CORPUS.items():
        document = Document()
        document.add_unsigned(FIELD_FILE_ID, file_id)
        document.add_text(FIELD_NAME, f"Akte-{file_id}.txt")
        ...
    writer.commit()
    writer.wait_merging_threads()
    built.reload()
    return built
```
- Die Fixture setzt heute kein `FIELD_EXT`. Für die Fälle mit der Gruppe pdf braucht die zweite es: `document.add_text(FIELD_EXT, "pdf")`, Vorbild `backend/tests/conftest.py:236`.
- `_hits` (Zeile 82) sucht mit `limit=10`; die sieben Dokumente der Forschung passen, mehr als zehn würden still abgeschnitten.

**Nullprobe unter einem Feld (Zeilen 191 bis 205), direkte Vorlage für die neuen Fälle:**
```python
def test_a_term_its_field_does_not_keep_finds_nothing(index: Index, line: str) -> None:
    rewritten = build_query(index, line, plan=PLAN_DE_ZH)

    assert rewritten.text == line
    assert _hits(index, rewritten) == set()
```
- Für Feldzeilen `_hits`, nicht `_found`: `_found` (Zeile 90) verlangt `errors == []`, die Feldzeile meldet aber einen Fehler.
- `titleOnly`: Zeilen 182 bis 188. Getippter Ausschluss, der beide Schreibweisen behält: Zeilen 208 bis 214, Vorlage für `-kuendigung`.
- Erwartete Treffer als feste Mengen schreiben. Jede Nullprobe bekommt an derselben Fixture `kuendigung` mit Treffern.
- Der Kopf-Docstring (Zeilen 1 bis 9) spricht nur von 臺 und 台; bleiben die Fälle hier, gehört ein Satz dazu.

### `backend/tests/test_search_endpoint.py`

**Aufruf (Zeile 71)** und **Nullprobe (Zeilen 138 bis 147):**
```python
    answer = _search(client, sign(indexed_volume.carol), limit=100)

    assert answer["candidates"] == []
```
- Neu mit `query="notiz:kuendigung"` und `indexed_volume.bob`, daneben `query="kuendigung"` mit Treffern. Für alice die Prüfung aus Zeilen 126 bis 135 (`all(file_id % 2 ...)`) an der Positivkontrolle.
- Dass keine Vektorhälfte entsteht, belegt das vorhandene Muster ab Zeile 586 ohne neuen Bestand:
```python
    model = _watch_the_load_switch(monkeypatch, seconds)

    api_search.one_round(indexed_volume.bob, OPERATOR_TERM, 20, 0, False)

    assert model.seen == []
```
- Positivkontrolle dazu: `TWO_WORD_TERM` fragt das Modell (`model.seen == [expected]`, ab Zeile 568). `_Model` und ein Bestandshelfer liegen nur in den Dateien für Ausschnitte und Diagnose, nicht hier.

### `backend/tests/test_snippets_endpoint.py`

**Positivkontrolle (Zeilen 103 bis 111)** und **Boden (Zeilen 252 bis 266):**
```python
    answer = _snippets(client, sign(indexed_volume.alice))
    assert set(answer) == {str(ALICE_FILE)}
```
```python
    answer = _snippets(client, sign(indexed_volume.alice), query=PARAPHRASE)
    assert str(ALICE_FILE) not in answer
```
- Beides in einem Test mit `kuendigung` und `notiz:kuendigung`. Schon vor der Korrektur grün: im Testkommentar und in SUMMARY als Festhalten benennen, nicht als Rot-Grün-Beleg.

### `backend/tests/test_diagnose_endpoint.py`

**Muster (Zeilen 428 bis 442 und 445 bis 458):**
```python
    _stock_chunks(indexed_volume.root, STOCKED_FILE, 1)
    monkeypatch.setattr(resources, "query_model", _Model)

    answer = _diagnose(client, sign("admin"), UNSTOCKED_FILE, query=PARAPHRASE)

    assert answer[ORIGIN] == NO_ORIGIN
```
- Rot vorher: `UNSTOCKED_FILE` mit `notiz:kuendigung` antwortet `LEXICAL`, danach `NO_ORIGIN`. Positivkontrolle: `kuendigung` bleibt `LEXICAL`.
- `STOCKED_FILE`: vorher `BOTH`, danach `SEMANTIC`. Das ist gewollt, Begründung im Docstring ab Zeile 400.

### `backend/tests/test_measurement_scripts.py`

**Absatzform (Zeilen 3263 bis 3269):**
```python
# Moved on 2026-11-23 by the repair of the Han variants (issue #53):
# query/rewrite.py parses a line once more without them when the variants are
# what makes the parser answer every document. No file came or went, so
# PACKAGE_FILES_TODAY stays at 83. The PHP pair does not move. Recomputed
# independently with find, sort, sed and sha256sum over the CRLF normalised
# tree: 1701747e... both ways, and the same pipeline over git archive HEAD
# before the step gave e6ee5d15... (positive control).
#
```
- Der neue Absatz kommt ans Ende, nach Zeile 3293 und vor `PACKAGE_FILES_TODAY` (3294), mit einer Zeile `#` davor. Positivkontrolle ist der Stand davor, heute `c027d6bb...`.
- Geändert wird nur `PACKAGE_TREE_HASH_TODAY` (3295). `PACKAGE_FILES` und `PACKAGE_TREE_HASH` (457, 458) nie anfassen.
- Messen erst, wenn `rewrite.py` samt Kommentaren und `ruff format` fertig ist: auch ein Kommentar verschiebt den Hash. Beide Rechenwege stehen in `49-RESEARCH.md`, Abschnitt 4.
- Gleicher Commit wie `rewrite.py`.

### `.planning/BACKLOG.md`

**Form von BL-F05 (ab Zeile 350):** Überschrift `## BL-F06: ...` (nächste freie Nummer), dann fett eingeleitet: Auslöser, Was passiert, Warum, Gemessen (Commit, Tabelle Suchzeile, Treffer, Parsermeldung), Tragweite, Richtung für die Behebung, Herkunft.
- Inhalt nach A-07: zwei tote Klauseln; Nebenbefund `!wort` ist kein Ausschluss.
- **Reibung:** Der Kopf der Datei (Zeilen 6 und 7) schickt Phasen-Befunde in `deferred-items.md`. A-07 nennt ausdrücklich BACKLOG.md; der Eintrag gehört dorthin, die Herkunftszeile nennt Phase 49 und A-07.
- BL-F05 selbst ist mit SRCH-05 erledigt; ob der Eintrag einen Vermerk bekommt, entscheidet der Plan.

### Drei Entwürfe

**Form:** `.planning/phases/38-zertifikatsrotation-ohne-admin-eingriff/38-ENTWURF-ISSUE-33.md`, Status in der Überschrift, Einfügetext zwischen Marken:
```markdown
# ENTWURF, Owner sendet, nicht gepostet; vor jedem "Closes #33"

Antwort auf street1983nk/nextcloud-search Issue #33 (FlattusBlastus, TrueNAS). Englisch, kurz. ...

<!-- answer -->
Thanks a lot for the full log, it pointed straight at the cause. ...
<!-- /answer -->
```
**Ton und Verlauf:** `.planning/phases/45-findling-1-7-0/45-ANTWORTEN.md`, je Vorgang „Verlauf“, „Entwurf“, „Empfehlung“. Beispiel dort zu PR #56 an foolfitz: „Thank you, merged and shipped in Findling 1.7.0, which is in the app store now“.
**Prüfzeile am Ende:** `.planning/phases/47-findling-1-7-2/47-ANTWORTEN.md`, „Prüfung: keine At-Erwähnung, keine closes/fixes/resolves-Wörter, keine internen Pfade oder IPs, keine Gedankenstriche, keine Emojis“.
**Hinweise vor dem Senden:** `47-ISSUE-ENTWURF-412.md` im selben Ordner, Abschnitt „Hinweise fuer den Post“ (Stand beim Posten erneut prüfen); für #61 gegen den Tag v1.8.0.

Aufbau je Datei: Status und Freigabeweg (D-08), Verlauf, Einfügetext zwischen den Marken, Belege mit Fundstelle, Prüfzeile. Nicht übernehmen: „Closes“ aus der Überschrift von 38, die Länge von 47.

## Gemeinsame Muster

- **Endpunkt-Tests:** Fixtures `client`, `sign`, `indexed_volume` (`backend/tests/conftest.py:712`); alice sieht ungerade Kennungen, bob alle, carol keine; der Vektorbestand ist leer (`write_vectors`, Zeile 429). Das Dateikennzeichen `pytestmark = pytest.mark.usefixtures("appapi_environment")` steht schon da.
- **Namen und Kommentare:** Testnamen als ganzer englischer Satz, der Grund als Kommentar im Test.
- **Zeilenenden:** im Repo LF, im Arbeitsbaum CRLF (`git ls-files --eol`: `i/lf w/crlf`) bei `rewrite.py`, `test_han_variants.py`, `test_search_endpoint.py`, `test_measurement_scripts.py` und `BACKLOG.md`. Vor dem Commit `git diff --stat` ansehen, der Diff darf nur die eigenen Zeilen zeigen.
- **Commits:** englische Betreffzeile nach `typ(bereich): ...`, Autor street1983nk, ohne KI- und Session-Zeilen (D-16).

## Ohne Vorbild

Keine Datei. Neu ist nur die Stufenschleife, dafür gilt das Codebeispiel der Forschung.

## Metadaten

**Durchsucht:** `backend/src/findling/query`, `backend/tests`, `.planning/phases/38` bis `47`, `.planning/BACKLOG.md`
**Stand:** 2026-12-23
