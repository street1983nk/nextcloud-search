# Phase 49: Feldsuche mit Umlaut und Antwortentwürfe - Forschung

**Erforscht:** 2026-12-23, auf HEAD `cffaacc6`
**Gebiet:** Query-Umschreibung vor dem nachsichtigen Parser (tantivy 0.26.2), drei Antwortentwürfe
**Vertrauen:** HOCH für Verhalten und Mechanismus (gemessen), HOCH für die Fakten der Entwürfe

<user_constraints>
## User Constraints (from CONTEXT.md)

Verbindlich ist der volle Wortlaut in `49-CONTEXT.md` (D-01 bis D-16, A-01 bis A-05). Hier gekürzt:

### Locked Decisions
- **D-01:** `notiz:kuendigung` antwortet mit null Treffern, behoben in `backend/src/findling/query/rewrite.py`, im Zweig von `build_query`, der die Reparatur (`AllButQueryForbiddenError`) schon abfängt.
- **D-02:** Positivkontrollen halten: `kuendigung` findet „Kündigung“; `-kuendigung` antwortet weiter mit allen Dokumenten ohne das Wort, in beiden Schreibweisen; `notiz:台灣` und die übrigen Han-Fälle Treffer für Treffer wie vorher.
- **D-03:** Rot vor Grün mit der Fixture aus `backend/tests/test_han_variants.py`; die Rot-Ausgabe wird festgehalten.
- **D-04:** Ausschnitte und Diagnose werden eigens geprüft, jede Nullprobe mit Positivkontrolle an derselben Fixture.
- **D-05:** Schema, Protokoll, PHP-Seite und Kataloge unverändert; `PACKAGE_TREE_HASH_TODAY` im selben Commit, gemessen beim Ausführer.
- **D-06:** Rechteprüfung nicht berührt; die Korrektur darf eine Antwort nur kleiner machen, nie größer. Suchtext nie oberhalb von debug.
- **D-07, D-08, D-12:** Drei Entwürfe als Dateien, Englisch, kurz, Ich-Form, ohne Signatur; nichts wird gepostet; Status oben, vom Einfügetext getrennt; Fundstellen außerhalb des Einfügetextes; kein „closes/fixes #N“; keine unveröffentlichten Vorhaben.
- **D-09:** #58 ohne Zusage, Tippfehler-Toleranz wird in 1.8.0 nicht gebaut. **D-10:** #61: was 1.8.0 bringt (#76), was offen bleibt; schließt an die Antwort vom 09.12. an. **D-11:** PR #84: Dank, Squash, Sichtprüfung, ausgeliefert mit 1.8.0 ohne Datum.
- **D-13 bis D-16:** Python-Gates lokal grün; kein Docker; eigener Worktree; kein Push oder Merge ohne Owner-Freigabe; Commits als street1983nk, englische Betreffzeilen, ohne KI- und Session-Zeilen.

### Claude's Discretion
- Mechanismus der Korrektur (zweiter Parse ohne jede Variante, stufenweise, oder leere Gruppe als „findet nichts“), solange D-01, D-02 und D-06 gelten und kein zweites Regelwerk über Felder und Ketten entsteht.
- Ort der Tests; Zuschnitt der Pläne; Dateinamen der Entwürfe.

### Deferred Ideas (OUT OF SCOPE)
- Tippfehler-Toleranz (#58); Hinweis auf ein unbekanntes Feld; CHANGELOG-Eintrag zu SRCH-05 (DOCS-03, Phase 51).
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Beschreibung | Stütze in dieser Forschung |
|----|--------------|----------------------------|
| SRCH-05 | `notiz:kuendigung` findet nichts statt aller sichtbaren Dokumente | Abschnitte 1 bis 4 |
| RUECK-01 | Entwurf zu #58 | Abschnitt 5, #58 |
| RUECK-02 | Entwurf zu #61 | Abschnitt 5, #61 |
| RUECK-04 | Entwurf an foolfitz, PR #84 | Abschnitt 5, PR #84 |
</phase_requirements>

## Summary

Der Fehler tritt genau dann auf, wenn die Zeile **keine überlebende positive Klausel** hat und eine Variantengruppe enthält. Steht ein lebendes Wort daneben (`vertrag notiz:kuendigung`), verwirft der Parser die Feldklausel still, und die Antwort ist heute schon dieselbe wie bei `notiz:kündigung`. A-01 ist damit gemessen erfüllt, eine Angleichung ist nicht nötig. A-02 ist bestätigt: ein sehr langes deutsches Wort mit `ue` antwortet heute mit allen Dokumenten, auch ohne Feld.

**Empfehlung: Stufen (Variante B).** Der vorhandene Zweig probiert erst die Zeile ohne Han-Varianten (wie heute), dann die Zeile wie getippt, und nimmt die erste, die keine Reparatur braucht. Das ändert eine Antwort nur dort, wo heute auch nach der Han-Stufe noch repariert wird. Gemessen: alle SRCH-05-Zeilen leer, alle Positivkontrollen gleich, 646 Tests aus 19 vorhandenen Dateien grün.

**Drei Funde, die der Plan kennen muss:**
1. Die Ausschnitt-Nullprobe ist **schon vor der Korrektur grün** (`{}`), sie kann nicht rot vorgeführt werden. Rot vor Grün tragen Suche und Diagnose.
2. Mit Vektorbestand antwortet die Diagnose für `notiz:kuendigung` nach der Korrektur mit `semantic`, nicht mit `none`. Das ist gewollt und genauso bei `notiz:kündigung`.
3. D-06 („nie größer“) gilt für jede flache Zeile (0 von 100.000), aber nicht wörtlich für verschachtelte doppelte Verneinungen (18 von 120.000). Siehe Frage Q1.

## Architectural Responsibility Map

| Fähigkeit | Schicht | Nebenschicht | Begründung |
|-----------|---------|--------------|------------|
| Variantengruppe und Reparatur | Backend, `query/rewrite.py` | keine | einziger Ort, der die Zeile zur Query macht |
| Suche, Ausschnitte, Diagnose | Backend, `api/*.py` | keine | erben die Korrektur, kein Code dort zu ändern |
| Rechteprüfung | Backend-Vorfilter, dann PHP | keine | liegt hinter der Query, nicht berührt |
| Entwürfe | `.planning/` | keine | kein Produktcode |

## 1. Messung: was heute gilt

Fixture: die drei Dokumente aus `test_han_variants.py` (4, 5, 6), dazu 7 „Die Kündigung ist angekommen.“, 8 „Der Vertrag gilt weiter.“, 9 „Vertrag und Kündigung liegen bei.“, 10 „Das Wort steht hier.“; 7 und 8 mit Endung pdf. Plan `PLAN_DE_ZH`. „alle“ = 4 bis 10. Fehler: NF = `FieldDoesNotExistError`, AB = `AllButQueryForbiddenError`. LANG = `Grundstuecksverkehrsgenehmigungszustaendigkeitsuebertragungsverordnungsaenderungsgesetz`. [VERIFIED: eigene Messung, tantivy 0.26.2, Python 3.13.13]

| Zeile | rewritten.text heute | Fehler | heute | nach B |
|---|---|---|---|---|
| `kuendigung` | `(kuendigung OR kündigung)` | keine | 7, 9 | 7, 9 |
| **`notiz:kuendigung`** | `notiz:(kuendigung OR kündigung)` | NF 2, AB 1 | **alle** | **leer** |
| `notiz:kündigung` | wie getippt | NF 1 | leer | leer |
| `notiz:wort` | wie getippt | NF 1 | leer | leer |
| `name:kuendigung` | `name:(… OR …)` | keine | leer | leer |
| **`+notiz:kuendigung`** | `+notiz:(… OR …)` | NF 2, AB 1 | **alle** | **leer** |
| `-notiz:kuendigung` | `-notiz:(… OR …)` | NF 2, AB 1 | alle | alle |
| `-notiz:kündigung` | wie getippt | NF 1, AB 1 | alle | alle |
| `-kuendigung` und `-kündigung` | Gruppe / wie getippt | AB 1 | 4, 5, 6, 8, 10 | gleich |
| `vertrag notiz:kuendigung` | Gruppe | NF 2 | 8, 9 | 8, 9 |
| `vertrag notiz:kündigung` | wie getippt | NF 1 | 8, 9 | 8, 9 |
| `notiz:kuendigung -wort` | Gruppe | NF 2, AB 1 | 4 bis 9 | 4 bis 9 |
| `notiz:kündigung -wort` | wie getippt | NF 1, AB 1 | 4 bis 9 | 4 bis 9 |
| `notiz:kuendigung OR vertrag` | Gruppe | NF 2 | 8, 9 | 8, 9 |
| `notiz:台灣` | wie getippt (Han-Stufe) | NF 1 | leer | leer |
| `-台灣` | `-(台灣 OR 臺灣)` | AB 1 | 5 bis 10 | gleich |
| `notiz:kuendigung notiz:台灣` | beide Gruppen | NF 4, AB 1 | alle | **alle** (Q2) |
| `notiz:wort notiz:sache` | wie getippt | NF 2, AB 1 | alle | **alle** (Q2) |
| **`notiz:台灣kuendigung`** | vier Zweige | NF 4, AB 1 | **alle** | **leer** |
| **LANG**, `+`LANG, LANG mit titleOnly | `(LANG OR LÄNG)` | AB 1 | **alle** | **leer** |
| LÄNG (getippter Umlaut) | wie getippt | keine | leer | leer |
| `vertrag` LANG | Gruppe | keine | 8, 9 | 8, 9 |
| **`( notiz:kuendigung )`** | Gruppe in Klammern | NF 2, AB 1 | **alle** | **leer** |
| **`file_id:kuendigung`, `mtime:kuendigung`** | Gruppe | andere Klasse 2, AB 1 | **alle** | **leer** |
| **`notiz:kuendigung`**, titleOnly | Gruppe | NF 2, AB 1 | **alle** | **leer** |
| **`notiz:kuendigung`**, Gruppe pdf oder `type:pdf` | Gruppe | NF 2, AB 1 | **7, 8** | **leer** |
| `kuendigung`, Gruppe pdf | Gruppe | keine | 7 | 7 |
| `vertrag notiz:kuendigung`, Gruppe pdf | Gruppe | NF 2 | 8 | 8 |

Beobachtung: `file_id:` und `mtime:` sind dem Schema bekannt und zeigen denselben Fehler (`ExpectedIntError`, `FieldNotIndexedError`). Eine Korrektur, die auf „unbekanntes Feld“ prüft, würde sie verfehlen; B fragt nur nach der Reparatur und deckt sie mit ab.

## 2. Mechanismus: vier Prototypen

Im Speicher ausgetauscht, nie im Repo. A: zweiter Parse ganz ohne Varianten. B: Stufen `han=False`, dann wie getippt. C: Reparatur ohne getippten Ausschluss heißt leere Query. D: jede Gruppe einzeln beim Parser geprobt.

| Prüfung | A | B | C | D |
|---|---|---|---|---|
| alle fett gesetzten Zeilen oben leer | ja | ja | ja | ja |
| `-kuendigung`, `-台灣`, `NOT kuendigung` wie heute | ja | ja | ja | ja |
| `-"Kündigung ist"` (heute 4, 5, 6, 8, 10) | ja | ja | **nein, leer** | ja |
| `!`+langer Han-Name `kuendigung`, `PLAN_DE` (heute 7, 9) | **nein, leer** | ja | **nein, alle** | ja |
| flacher Zufall, 60.000 Zeilen: neue Treffer | 4 | **0** | 263 | 18 |
| derselbe Lauf: anders, obwohl heute unrepariert | 22 | **0** | 263 | 17 |

**Empfehlung B.** Gründe:
- A ersetzt die Han-Stufe und ändert damit Zeilen, die heute richtig antworten (22 Fälle), ein Verstoß gegen D-02. B hängt eine Stufe an: die Han-Fälle gehen Schritt für Schritt denselben Weg wie heute.
- C braucht eine eigene Lesart von „Ausschluss“ (`_NEGATED_TOKEN` kennt `-"…"` und `(-x)` nicht), also ein zweites Regelwerk.
- D parst je Gruppe neu und erzeugt mehr neue Treffer als B.
- Verlieren Umlaut und Han gemeinsam mehr als nötig? In der flachen Suche nicht: eine reparierte Zeile hat keine lebende positive Klausel, also geht keine lebende Gruppe verloren. Bleiben Ausschlüsse übrig (`-台灣 notiz:kuendigung`), wird auch die getippte Zeile repariert, sie wird nicht genommen, und beide Schreibweisen bleiben (gemessen: 5 bis 10, wie heute).

Weitere Messungen zu B:
- Gegen den getippten Umlaut (Maßstab A-01), 40.000 flache Zeilen aus Wörtern, `-`, `+`, `OR`, Feldern: B gleich in **allen**, heute abweichend in 2.396.
- Verschachtelt mit Klammern und mehrfachem `NOT`, 120.000 Zeilen: 4.455 Antworten kleiner, **18 mit neuen Treffern**, zum Beispiel `NOT ( NOT +file_id:kuendigung ) NOT -kuendigung vertrag`: heute 4, 5, 6, 8, 10, mit B 8, 9. Dort steht das falsche „alles“ unter einer Verneinung. Die Schnittmenge aus alter und neuer Query (B+) hielte D-06 wörtlich ein, liefert dort aber eine falsche Antwort (nur 8). Siehe Q1.
- Kosten: kurze Zeile 34 auf 40 µs, 512 Zeichen (Obergrenze) voller `notiz:ue` 801 auf 882 µs.
- ruff check, ruff format und pyright über die Datei mit B: sauber. 19 Testdateien mit B im Speicher: 646 bestanden, Exit-Code 0.

### Codebeispiel (Ersatz für Zeilen 806 bis 810)

```python
        for unvaried in (add_umlaut_variants(residual, han=False).strip(), residual.strip()):
            if unvaried == rewritten:
                continue
            plain, plain_errors = parse(unvaried)
            if not _only_excluding(plain_errors):
                parsed, errors, rewritten = plain, plain_errors, unvaried
                break
```

Mit anzupassen, weil sonst falsch: der Kommentar in `build_query` (Zeilen 791 bis 805, besonders „what the umlaut group or two dropped terms do is what they did before“; „two dropped terms“ bleibt wahr) und der letzte Absatz im Docstring von `add_umlaut_variants` (Zeilen 489 bis 491). `docs/language-analyzers.md` („such a line is sent as typed and finds nothing“) bleibt richtig.

### Nicht selbst bauen
| Problem | Nicht bauen | Stattdessen |
|---|---|---|
| Kennt das Schema das Feld? | Feldliste oder Prüfung in `_rewrite_token` | den Parser fragen (`_only_excluding`) |
| Behält eine Kette das Wort? | Bytegrenzen (`MAX_TOKEN_CHARS`, `MAX_NAME_CHARS`) nachrechnen | dito |
| Ist es ein getippter Ausschluss? | eigene Grammatik | dito: die getippte Zeile wird dann ebenfalls repariert |

## 3. Die drei Aufrufer: was ein Test behaupten darf

Fixture `indexed_volume` (`backend/tests/conftest.py`): zwölf Dokumente „… die Kündigungsfrist im Vertrag N …“, alice sieht die ungeraden, bob alle, Vektorbestand leer. Helfer: `_search` in `test_search_endpoint.py`, `_snippets` in `test_snippets_endpoint.py`, `_diagnose` und `_stock_chunks` mit `_Model` in `test_diagnose_endpoint.py`. Gemessen über die echten Routen:

| Route und Lage | `kuendigung` | `notiz:kuendigung` heute | mit B | `notiz:kündigung…` |
|---|---|---|---|---|
| `/search`, bob | 12 Treffer | **12 Treffer** | 0 | 0 |
| `/snippets`, alice, Datei 1 | Text | `{}` | `{}` | `{}` |
| `/diagnose`, ohne Chunk | `lexical` | **`lexical`** | `none` | `none` |
| `/diagnose`, Datei 1 mit Chunk | `both` | **`both`** | `semantic` | `semantic` |
| `/diagnose`, Datei 2 ohne Chunk, Bestand da | `lexical` | **`lexical`** | `none` | `none` |

- **Suche:** `carried_operators` setzt `FIELD`, `lexical_only` wird wahr (`api/search.py:307`), die Vektorhälfte entsteht nicht. Null Treffer ist eine Aussage über die ganze Antwort. Den Beweis auch mit Bestand und `_Model` führen, sonst belegt er das nicht.
- **Ausschnitte:** dieselbe Regel (`api/snippets.py:226`). Die Null galt schon vorher, weil die reparierte Query keinen Begriff trägt, den der Generator markieren könnte. Der Test ist ein Festhalten mit Positivkontrolle (`kuendigung` liefert Text), **kein** Rot-Grün-Beleg; das gehört so in SUMMARY. Rot sieht man die Prüfung, indem man probeweise `kuendigung` statt der Feldzeile einsetzt.
- **Diagnose:** fragt die Vektorhälfte immer (`api/diagnose.py`, Kommentar vor `ranked_sides`, festgehalten in `test_the_one_term_rule_of_the_search_path_does_not_reach_into_the_diagnosis`). Erlaubt ist: ohne Chunk `none`, vorher `lexical`; mit Chunk nie `lexical` oder `both`. Nicht behaupten: „die Diagnose liefert nie etwas“.

**Ort der Tests:**
- `test_han_variants.py`: die Zeilen auf Ebene von `build_query`. `CORPUS` nicht erweitern, sonst kippt `test_an_exclusion_somebody_typed_keeps_both_shapes` (erwartet `{5, 6}`) und D-02 wäre an einer geänderten Erwartung gemessen. Stattdessen den Bau der Fixture in einen Helfer ziehen und eine zweite Fixture mit den deutschen Dokumenten anlegen. Der Rot-Beleg läuft zusätzlich an der alten Fixture: `notiz:kuendigung` gibt heute `{4, 5, 6}`.
- `_found` behauptet `errors == []`; für Feldzeilen gilt das nicht (NF 1), dort `_hits` nehmen.
- Je ein Fall in den drei Endpunkt-Dateien.
- Lohnende Trennfälle: `-"Kündigung ist"` (fängt C), `!台…`+` kuendigung` mit `PLAN_DE` (fängt A), `-台灣 notiz:kuendigung` (beide Schreibweisen bleiben), `file_id:kuendigung`, LANG, titleOnly, Gruppe pdf.

## 4. Wächter, Dokumente, Messrezept

| Stelle | Reagiert? |
|---|---|
| `backend/tests/test_measurement_scripts.py:3294-3295` | **ja.** `PACKAGE_FILES_TODAY = 83`, `PACKAGE_TREE_HASH_TODAY = "c027d6bb…"`, geprüft in `test_the_recipe_reproduces_the_tree_hash_of_the_python_package` |
| Kommentarblock darüber | **ja, von Hand:** neuer Absatz „Moved on <Datum> by …“ am Ende, in der Form der Nachbarn: was sich änderte, Dateizahl, PHP-Paar steht still, beide Rechenwege, Positivkontrolle auf dem Stand davor |
| `PACKAGE_TREE_HASH` (Zeile 458), Rohdaten unter `docs/measurements/` | nein, Stand des Messlaufs, nie anfassen |
| `test_no_language_detection.py` | liest `rewrite.py` als Syntaxbaum (kein `settings`, keine alten Konstanten in `build_query`); mit B grün |
| `test_analyzer.py:65` (`EXPECTED_NORMALIZE_CALLERS`), `test_query_fields_plan.py` | lesen die Datei ebenfalls; mit B grün |
| vulture (`min_confidence = 80`) | mit B bleibt `han` benutzt, nichts wird tot |
| voller Hash an anderer Stelle | im Repo nur in dieser Testdatei und als Zitat in `48-RESEARCH.md` |

**Messrezept, einmal ausgeführt** (aus `backend/`):

```bash
uv run --no-sync python ../docs/measurements/2026-09-vergleichsmessung-m7g/skripte/40b-baumhash.py src/findling "**/*.py"
# dateien: 83
# baumhash: c027d6bbf57124fc31d0e3b7231b8eb7747fc1f181b19d8e2629aa6c54263c45
```

Positivkontrolle: Wert gleich der Konstante auf HEAD. Der zweite, unabhängige Weg (aus `backend/src/findling`) gab denselben Wert:

```bash
find . -name '*.py' -type f | sed 's|^\./||' | LC_ALL=C sort | while IFS= read -r f; do printf '%s\0%s\n' "$f" "$(sed 's/\r$//' "$f" | sha256sum | cut -d' ' -f1)"; done | sha256sum
```

[VERIFIED: beide ausgeführt am 23.12.2026] Phase 48 könnte dieselbe Konstante verschieben, falls sie `backend/src/findling` anfasst: wer später zusammenführt, misst neu.

## 5. Fakten für die drei Entwürfe

**Ton des Owners** (Antworten vom 14.12. in #60, 18.12. in #81 und #82, 22.12. in #81): erste Person, Dank im ersten Satz, konkrete Zahlen und SHAs, keine Floskeln, keine Signatur. Kurze Muster: „Merged, thank you. This goes out as 1.8.0, as announced.“ und „Great, chi_tra is yours then. No rush, and thanks again.“

### Issue #58 (Manuel-Materazzo, 21.11.2026, 16:15 UTC, offen, keine Antwort)

- **„other issue“ ist #43** (Configurable embedding model). Dort schrieb der Owner am 21.11.2026 um 14:36 UTC: „Typo tolerance: yes, please open a separate issue. Tantivy has fuzzy term queries, so a fallback for terms with few hits looks doable.“ [VERIFIED: gh, Issue #43] Der Entwurf darf das weder als Zusage wiederholen noch ihm widersprechen: machbar ja, in 1.8.0 nicht enthalten.
- Heute vorhanden, gemessen an der Fixture: Stammformen (`Kündigungen` und `Verträge` finden die Grundform), ausgeschriebener Umlaut (`Kuendigung`), Zerlegung von Komposita (README.en.md: nur Deutsch und Niederländisch), semantische Hälfte für Zeilen mit **mehr als einem Wort**. Eine Ein-Wort-Zeile beantwortet der Wortindex allein (`carries_one_term`): bei einem einzelnen vertippten Wort hilft die Semantik also gar nicht. Das bestätigt seine Beobachtung.
- Heute nicht vorhanden: `Kündigugn` findet nichts. `Kundigung` findet „Kündigung“, aber nur, weil der Stemmer den Umlaut faltet, nicht aus Toleranz.
- Platzhalter in der Suchzeile: **nein.** `Kündi?ung` und `kuendig*` finden nichts, `Kündig*` findet nur, was `Kündig` auch findet; `~1` wirkt nicht; reguläre Ausdrücke sind abgeschaltet. Ein Präfix gibt es nur hinter einer Phrase aus mehreren Wörtern (`"Vertrag und Kündig"*`), eine undokumentierte Parsereigenschaft: nicht im Entwurf bewerben.
- Fachlich offener Punkt, vom Melder selbst genannt: unscharf auf dem gestemmten Feld, dem rohen Feld oder beiden. Der Index hält Kompositateile und Stämme; `docs/german-analyzer.md`: „there is no term for the whole word left to match“.

### Issue #61 (FlattusBlastus)

- Letzte Antwort des Owners: 09.12.2026, 12:49 UTC, seither nichts vom Melder. Sie kündigt an: „I am going to split that counter by kind so it stops hiding the difference.“ Genau das ist #76 (`7c26191c`, 14.12.2026), in keinem Tag enthalten, also erst mit 1.8.0.
- Ausgabe auf main [VERIFIED: php/lib/Command/IndexCommand.php, `status()` und `byKind()`]. Zahlen unten sind ein **Beispiel**, der Wortlaut ist echt; es erscheinen nur Arten über null (`acl`, `delete`, `metadata`, `content`, `ocr`, `embed`):

```text
Work stock
  scheduled            65941
    ocr                65941
  handed to the worker 0
  The lines under each total say what kind of work is waiting. A large ocr
  figure with content at nought is a finished crawl working off its scans,
  not a stalled queue; on the economy profile that runs one file at a time.
```

- Schon in 1.7.2 (er meldete mit 1.7.1): PR #69 (`e393e565`, nur in Tag v1.7.2). Beim Start wartet der Container bis zu 15 Sekunden auf lesbare Client-Zertifikate; die Zeile „client.crt, client.key or ca.crt is not readable“ kam aus diesem Wettlauf. Der Owner hatte das am 07.12. zugesagt. Der CHANGELOG von 1.7.2 nennt es nicht.
- Offen und ehrlich zu nennen: der Stillstand vom 22.11. ist seit der Neuinstallation nicht mehr nachstellbar; die Gründe der 1473 Fehler sind unbekannt, `occ findling:index` nennt sie auch in 1.8.0 nicht, die Admin-Seite schlüsselt sie auf. Beides hat der Owner am 09.12. schon erbeten: höchstens ein Satz, nicht wiederholen. Ob die 1473 nach der Neuinstallation noch bestehen, ist unbekannt.
- Nicht behaupten: dass OCR schneller wird oder der Stillstand behoben ist.

### PR #84 (foolfitz)

- Autor des Squash-Commits `fdb6c1b7` ist foolfitz (im Commit steht sein Git-Name, im Entwurf den GitHub-Namen nehmen). Gemergt am 23.12.2026, 04:13 UTC. 18 Texte, `zh_TW.js` und `zh_TW.json` mit je 387 Schlüsseln. Am PR gibt es keinen Kommentar des Owners. [VERIFIED: git log, gh]
- Die Meldung trägt **keine** Co-Authored-By-Zeile. Wichtig für die Formulierung: in den drei Commits nannte diese Zeile jeweils sein KI-Werkzeug (Claude), **keinen Menschen**. Es ging also keine Autorschaft einer Person verloren. Neutral schreiben, etwa: „the squash keeps you as the author; the Co-Authored-By lines of the three commits are not in it“.
- Gezeigt wurden 13 von 18; fünf brechen eine Zeile mehr um; nichts abgeschnitten, nichts läuft über; fünf brauchen ein laufendes Backend und waren nicht zu sehen (Commit-Meldung).
- **Zuordnung der Nummern, eindeutig**, in der Reihenfolge des Katalogs (Diff von `zh_TW.json` und `docs/l10n-chinese.md`); sie deckt sich mit den fünf Stichworten der Commit-Meldung:

| Nr. | Englischer Quelltext | Stichwort im Commit |
|---|---|---|
| 1 | Indexing is paused for a backup. Search keeps working. | pause reached |
| 2 | Pausing: the current batch finishes first. Start the backup when the status says paused. | pause being prepared |
| 5 | Little disk space left. Indexing is paused so the index stays intact. Search keeps working. | low disk space banner |
| 17 | Text | the Text filter chip |
| 18 | Indexing pauses during the check and continues afterwards. | the profile check hint |

- **Falle:** die Tabelle in seiner PR-Beschreibung ist nach Commits sortiert, dort stehen dieselben Texte auf Platz 7, 8, 11, 4 und 13. Im Entwurf deshalb die Quelltexte nennen, nie die Nummern.

## Common Pitfalls

1. **Stufen vertauschen oder die Han-Stufe streichen:** ändert Zeilen, die heute richtig sind (Variante A, 22 Fälle). Die Reihenfolge ist Teil der Korrektur.
2. **`rewritten` nicht mitziehen:** `text` und `errors` müssen zur genommenen Query gehören; ein Test prüft `rewritten.text == line`.
3. **Leere Null:** `notiz:kuendigung` mit `query is None` oder leerem Index wäre auch null. Jede Nullprobe braucht `kuendigung` mit Treffern an derselben Fixture.
4. **Gegenprobe mit dem Muster der Umsetzung:** erwartete Treffer als feste Mengen schreiben, nicht über `add_umlaut_variants` oder `_only_excluding` herleiten.
5. **`!` ist kein Ausschluss.** Gemessen: `!wort` findet wie `wort`, `!(…)` ist ein Syntaxfehler. Der Kommentar an `_NEGATED_TOKEN` („Both are negation in the parser's grammar“) ist falsch. Nicht in dieser Phase beheben, Kandidat für BACKLOG.md.
6. **CRLF:** unter Windows mit LF schreiben; das Rezept faltet CRLF, Git nicht.

## Validation Architecture

(`nyquist_validation` steht auf false; auf Wunsch des Auftrags kurz.) pytest 9.2.0, ruff 0.17.6, pyright 1.1.414, vulture 2.16, alles in `backend/`, kein neues Paket, kein Docker.

| Anforderung | Prüfung | Befehl (aus `backend/`) | Rot vorher? |
|---|---|---|---|
| SRCH-05 Kern | Tabelle aus Abschnitt 1 | `uv run --no-sync pytest -q tests/test_han_variants.py` | ja |
| SRCH-05 Suche | Route, mit und ohne Bestand | `… tests/test_search_endpoint.py` | ja |
| SRCH-05 Diagnose | `lexical` wird `none` | `… tests/test_diagnose_endpoint.py` | ja |
| SRCH-05 Ausschnitte | `{}` plus Positivkontrolle | `… tests/test_snippets_endpoint.py` | **nein**, Festhalten |
| REL-15 | Baumhash | `… tests/test_measurement_scripts.py` | ja, bis nachgezogen |
| RUECK-01, 02, 04 | Status oben, kein U+2013/U+2014, kein „closes/fixes #“, keine Signatur | Skript oder grep; Inhalt von Hand | entfällt |

Abschluss: `ruff check .`, `ruff format --check .`, `pyright` mit `PYRIGHT_PYTHON_FORCE_VERSION=latest`, `vulture src tests --min-confidence 80`, voller `pytest -q` in eine Datei mit echtem Exit-Code.

## Security Domain (ASVS L1)

V5 Eingabeprüfung trifft zu (Suchzeile, Längengrenze 512, Klammertiefe, `allow_regexes=False`: alles unverändert). V4 Zugriff: unverändert, Vorfilter und PHP-Prüfung liegen hinter der Query. V2, V3, V6: nicht berührt.

| ID | Bedrohung | STRIDE | Schwere | Maßnahme |
|---|---|---|---|---|
| T-49-01 | Antwort wird größer oder umgeht den Vorfilter | Information Disclosure | mittel | nur die Query ändert sich; Test mit alice und carol an der Route |
| T-49-02 | Suchtext gelangt ins Protokoll | Information Disclosure | mittel | keine neue Log-Zeile; bestehende bleibt debug und nennt nur die Anzahl |
| T-49-03 | Dritter Parse als Last | Denial of Service | niedrig | höchstens drei Läufe, 882 µs bei 512 Zeichen; Klammertiefe wird vorher geprüft |
| T-49-04 | Getippter Ausschluss verliert eine Schreibweise und zeigt Ausgeschlossenes | Tampering | niedrig | Tests `-kuendigung`, `-台灣 notiz:kuendigung` |
| T-49-05 | Entwurf wird versehentlich gepostet oder verrät Unveröffentlichtes | Information Disclosure | mittel | Status oben, kein gh-Schreibbefehl im Plan, Owner-Freigabe je Entwurf |

## Project Constraints (from CLAUDE.md)

Python 3.13 mit uv; Code und Kommentare englisch, Projektkommunikation deutsch mit echten Umlauten, keine Em-Dashes; ruff-Vollregelsatz, pyright basic und vulture lokal grün vor jedem Commit; kein GPU- oder Netzbezug zur Laufzeit; AGPL-3.0.

## Assumptions Log

| # | Annahme | Risiko, wenn falsch |
|---|---|---|
| A1 | [ASSUMED] Verschachtelte doppelte Verneinung über einem toten Feld tippt praktisch niemand | Q1 anders entscheiden |
| A2 | [ASSUMED] Mit dem echten Modell kann die Diagnose für `notiz:kuendigung` `semantic` melden; gemessen nur mit dem Stellvertreter `_Model` | keins für die Tests, sie nutzen `_Model` |
| A3 | [ASSUMED] 1.8.0 erscheint mit dem heutigen Wortlaut von `occ findling:index` | Entwurf #61 vor dem Senden gegen den Tag prüfen |

## Open Questions (RESOLVED)

1. **Q1: D-06 wörtlich?** In 18 von 120.000 verschachtelten Zufallszeilen bringt B Treffer, die das falsche „alles“ unter einer Verneinung vorher verdeckt hat. Alle bleiben hinter der Rechteprüfung. Empfehlung: B ohne Schnittmenge, D-06 als Aussage über Rechte und über die Zeilen von SRCH-05 lesen, die Ausnahme in SUMMARY nennen. Die Hauptsitzung bestätigt das; B+ wäre wörtlich, aber in der Sache falsch. [Geklärt: B ohne Schnittmenge, Annahme A-06 in 49-CONTEXT.md, vom Owner zu bestätigen.]
2. **Q2: zwei tote Klauseln.** `notiz:wort notiz:sache`, `notiz:kündigung notiz:müller` und `notiz:kuendigung notiz:台灣` antworten heute mit allen Dokumenten und tun es mit B weiter, **auch ganz ohne Umlaut**. Das ist nicht der Fall aus SRCH-05, und der Maßstab A-01 hält. Empfehlung: nicht ausweiten, als Eintrag in BACKLOG.md festhalten und in SUMMARY offen nennen. [Geklärt: Annahme A-07 in 49-CONTEXT.md, Eintrag BL-F06 in Plan 49-01, vom Owner zu bestätigen.]

## Sources

**Primär (HOCH):** `query/rewrite.py`, `api/search.py`, `api/snippets.py`, `api/diagnose.py`, `index/search.py`, Tests und `conftest.py` auf `cffaacc6`; `IndexCommand.php`, `QueueMapper.php`; Commits `fdb6c1b7`, `7c26191c`, `e393e565`; Issues #43, #58, #61, PR #84 (gh, lesend, 23.12.2026).
**Messskripte (flüchtig):** `C:/Users/Student/AppData/Local/Temp/claude/s/310753899420/scratchpad/r49/` (`m1.py` bis `m4.py`, `fuzz.py` bis `fuzz3.py`, `test_r49_routes.py`, `plug_b.py`, `suite_b.txt`).

**Gültig bis:** zur nächsten Änderung an `rewrite.py` oder am tantivy-Pin.
