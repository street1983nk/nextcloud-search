# Phase 49: Feldsuche mit Umlaut und Antwortentwürfe - Kontext

**Zusammengetragen:** 2026-12-23
**Status:** Bereit für die Planung
**Herkunft:** Kein discuss-phase mit Rückfragen (der Owner ist abwesend). Die Entscheidungen stammen aus ROADMAP.md (Phase 49), REQUIREMENTS.md (SRCH-05, RUECK-01, RUECK-02, RUECK-04, „Einstufung BL-F05“), BACKLOG.md (BL-F05), STATE.md und den Owner-Regeln. Jede Zeile nennt ihre Quelle. Was nicht aus diesen Quellen folgt, steht getrennt unter „Annahme, vom Owner zu bestätigen“.

<domain>
## Phase Boundary

Eine Suchzeile mit einem ausgeschriebenen Umlaut unter einem Feldnamen, den das Schema nicht kennt (`notiz:kuendigung`), findet nichts statt aller Dokumente, die der Nutzer sehen darf. Dazu liegen im Planungsordner drei kurze englische Entwürfe zur Owner-Freigabe: zu Issue #58, zu Issue #61 und an foolfitz zu PR #84.

Anforderungen: SRCH-05, RUECK-01, RUECK-02, RUECK-04.

Nicht in dieser Phase: eine Tippfehler-Toleranz (#58), jede Änderung an Schema, Protokoll, PHP-Seite oder Katalogen, der CHANGELOG-Eintrag (DOCS-03, Phase 51), der Entwurf zu #53 (RUECK-05, Phase 51), jedes Posten.

</domain>

<decisions>
## Implementation Decisions

### Suche (SRCH-05)

- **D-01:** `notiz:kuendigung` antwortet mit null Treffern. Behoben wird es dort, wo es entsteht: in `backend/src/findling/query/rewrite.py`, im Zweig von `build_query`, der die Reparatur des nachsichtigen Parsers (`AllButQueryForbiddenError`) für die Han-Varianten schon abfängt. Quelle: SRCH-05; „Einstufung BL-F05“.
- **D-02:** Die Positivkontrollen halten unverändert: `kuendigung` ohne Feld findet das Dokument mit „Kündigung“; die getippte Ausschlusszeile `-kuendigung` antwortet weiter mit allen Dokumenten ohne das Wort, in beiden Schreibweisen; `notiz:台灣` und die übrigen Han-Fälle aus #53 antworten Treffer für Treffer wie vorher. Quelle: Erfolgskriterium 2.
- **D-03:** Rot vor Grün: der Test mit der Fixture aus `backend/tests/test_han_variants.py` ist am Stand vor der Korrektur nachweislich rot (alle Dokumente statt keins) und danach grün; die Rot-Ausgabe wird festgehalten. Quelle: Erfolgskriterium 1; Owner-Regel „nie Happy Path“.
- **D-04:** Die beiden übrigen Aufrufer von `build_query` werden eigens geprüft und nicht aus dem Code gefolgert: Ausschnitte (`api/snippets.py`) und Diagnose (`api/diagnose.py`) liefern für diese Zeile nichts. Jede dieser Nullproben hat ihre Positivkontrolle an derselben Fixture (dieselbe Route antwortet für `kuendigung` mit etwas). Quelle: Erfolgskriterium 1.
- **D-05:** Schema, Protokoll, PHP-Seite und Kataloge bleiben unverändert. Jeder Commit unter `backend/src/findling` zieht `PACKAGE_TREE_HASH_TODAY` im selben Commit nach, gemessen auf dem Stand des Ausführers. Quelle: Erfolgskriterium 3; REL-15.
- **D-06:** Die Rechteprüfung ist nicht berührt: der Fehler war ein falsches Ergebnis und kein Leck; die Korrektur darf eine Antwort nur kleiner machen, nie größer. Ein Suchtext steht nie in einer Protokollzeile oberhalb von debug. Quelle: BL-F05 („kein Leck“); Owner-Regel „Security höchste Prio“; Kommentar in `build_query`.

### Antwortentwürfe

- **D-07:** Drei Entwürfe als Dateien im Planungsordner der Phase, auf Englisch, kurz und menschlich, in Ich-Form, ohne Signatur: Issue #58, Issue #61, PR #84. Quelle: Erfolgskriterium 4; Owner-Regeln zu GitHub-Antworten.
- **D-08:** Gepostet wird in dieser Phase nichts, von niemandem. #58 sendet der Owner oder gibt ihn einzeln frei; #61 geht erst nach dem Store-Release von 1.8.0 und nur mit eigener Freigabe hinaus; PR #84 braucht ebenfalls die eigene Freigabe. Jeder Entwurf trägt diesen Status oben in der Datei, klar getrennt vom Text zum Einfügen. Quelle: Erfolgskriterium 5.
- **D-09:** Entwurf #58: keine Zusage, die der Owner nicht gegeben hat; eine Tippfehler-Toleranz wird in 1.8.0 nicht gebaut, das steht ehrlich da. Das Issue ist seit dem 21.11.2026 ohne Antwort. Quelle: RUECK-01.
- **D-10:** Entwurf #61: was 1.8.0 bringt (Arbeitsbestand je Art in `occ findling:index`, #76), und was offen bleibt (der Stillstand vom 22.11., die Gründe der 1473 Fehler). Er schließt an die Antwort des Owners vom 09.12.2026 an, die genau diese Aufteilung angekündigt hat, und wiederholt sie nicht. Quelle: RUECK-02; Verlauf von #61.
- **D-11:** Entwurf an foolfitz: Dank; PR #84 ist am 23.12.2026 per Squash gemergt (fdb6c1b7), er steht als Autor des Commits, die Co-Authored-By-Zeilen der drei Commits sind nicht mitgekommen. Dazu das Ergebnis der Sichtprüfung bei 320 und 375 px: fünf Texte brechen bei einer der Breiten eine Zeile mehr um (Nr. 1, 2, 5, 17 und 18 der Liste), nichts ist abgeschnitten und nichts läuft über; fünf Texte, die nur ein laufendes Backend zeigt, waren nicht zu sehen. Ausgeliefert wird das mit 1.8.0, ohne Datum. Quelle: RUECK-04; Commit fdb6c1b7; Auftrag der Hauptsitzung vom 23.12.2026.
- **D-12:** Jede Tatsache in einem Entwurf ist belegt (Code, Commit, Issue-Verlauf) und die Fundstelle steht in der Datei außerhalb des Einfügetextes. Kein „closes/fixes #N“. Unveröffentlichte Vorhaben (die Liste steht in den Owner-Regeln, nicht hier: das Repo ist öffentlich) kommen in keinem Entwurf vor. Quelle: Owner-Regeln; Dauerregel in STATE.md.

### Gates und Ablauf

- **D-13:** Die Python-Gates sind lokal grün vor jedem Commit: ruff-Vollregelsatz (check und format), pyright basic mit `PYRIGHT_PYTHON_FORCE_VERSION=latest`, vulture, voller pytest-Lauf in eine Datei mit echtem Exit-Code. Quelle: Qualitätsgates in PROJECT.md; Owner-Regel.
- **D-14:** Kein Docker in dieser Phase, keine PHP-Seite; sie läuft neben Phase 48. Ausführer arbeiten im eigenen Worktree. Quelle: ROADMAP.md („Beides braucht weder Docker noch die PHP-Seite“); Dauerregel.
- **D-15:** Kein Push und kein Merge ohne eigene Owner-Freigabe. Quelle: Freigabe-Granularität (Owner-Regel).
- **D-16 [informational]:** Commits als street1983nk ohne KI- und Session-Zeilen, englische Betreffzeilen in der Form des Repos. Quelle: Dauerregel in STATE.md.

### Annahmen (Annahme, vom Owner zu bestätigen)

- **A-01 (Annahme, vom Owner zu bestätigen):** Wo die Zeile mit unbekanntem Feld neben einem anderen Wort steht (`vertrag notiz:kuendigung`), gilt als Maßstab die Zeile, die heute ohne Variantengruppe entsteht (`vertrag notiz:kündigung`): dieselbe Antwort, kein neues Verhalten. Die Forschung misst beide; weichen sie voneinander ab, gehört die Angleichung dazu, eine Änderung des Maßstabs nicht.
- **A-02 (Annahme, vom Owner zu bestätigen):** Dieselbe Reparatur trifft vermutlich auch ein sehr langes deutsches Wort mit ausgeschriebenem Umlaut, das keine Kette behält (das Gegenstück zum langen Han-Namen). Ist das gemessen so, deckt die Korrektur es mit ab, weil es dieselbe Ursache ist, und ein Test hält es fest.
- **A-03 (Annahme, vom Owner zu bestätigen):** Es gibt keine Meldung an den Nutzer, dass das Feld unbekannt ist: null Treffer genügen, so wie heute bei `notiz:wort`. Ein Hinweis wäre ein neuer Katalogtext und liegt außerhalb (D-05).
- **A-04 (Annahme, vom Owner zu bestätigen):** Der Entwurf zu #58 fragt nicht nach weiterer Arbeit und nennt keinen Termin; er sagt, dass der Wunsch offen bleibt, und nennt höchstens den fachlichen offenen Punkt, den der Melder selbst nennt (auf welchem Feld unscharf gesucht würde).
- **A-05 (Annahme, vom Owner zu bestätigen):** Der Entwurf an foolfitz nennt die fünf umbrechenden Texte sachlich und bittet um nichts; ob er etwas kürzen will, bleibt ihm überlassen.

- **A-06 (Annahme, vom Owner zu bestätigen):** „Nie größer“ aus D-06 gilt für jede Zeile ohne verschachtelte doppelte Verneinung. Die Forschung hat in 120.000 Zufallszeilen 18 solche gefunden, bei denen die richtige Antwort größer ist als die heutige falsche; das wird hingenommen, im SUMMARY benannt und liegt vollständig hinter der Rechteprüfung. Quelle der Messung: 49-RESEARCH.md, Q1.
- **A-07 (Annahme, vom Owner zu bestätigen):** Zwei tote Klauseln nebeneinander (`notiz:wort notiz:sache`, `notiz:kuendigung notiz:mueller`) antworten auch nach der Korrektur mit allem, ganz ohne Zutun des Umlauts. Das ist ein eigener, älterer Fehler des nachsichtigen Parsers; er wird nicht mitbehoben, sondern als Eintrag in BACKLOG.md geführt und mit einem Test des heutigen Verhaltens festgehalten. Dorthin gehört auch der Nebenbefund, dass `!wort` für den Parser kein Ausschluss ist. Quelle: 49-RESEARCH.md, Q2; Owner-Regel „Umfang nicht ausweiten“ (als Eintrag im Backlog, nicht als Issue, STATE.md).

### Nach der Forschung geklärt (23.12.2026)

- A-01 und A-02 sind gemessen und tragen: `vertrag notiz:kuendigung` antwortet schon heute wie `vertrag notiz:kündigung`, und ein sehr langes Wort mit ausgeschriebenem Umlaut hat denselben Fehler, auch ohne Feld.
- Zu D-03 und D-04: Rot vor Grün tragen die Suche und die Diagnose. Die Nullprobe der Ausschnitte ist schon vor der Korrektur grün; der Plan verlangt dort kein Rot, sondern die Positivkontrolle, und sagt es so. „Diagnose liefert nichts“ gilt für die lexikalische Hälfte.
- Der Mechanismus ist festgelegt: Stufen, erst ohne Han-Varianten wie heute, dann die Zeile wie getippt; die erste Fassung ohne Reparatur gilt. Der Ersatz der Han-Stufe verstieße gegen D-02.

### Claude's Discretion

- Die Umsetzung der festgelegten Stufen im Einzelnen, solange D-01, D-02 und D-06 gelten und kein zweites Regelwerk über Felder und Ketten entsteht.
- Ob die Tests in `test_han_variants.py` stehen oder in einer eigenen Datei.
- Zuschnitt der Pläne; Dateinamen der Entwürfe.

</decisions>

<specifics>
## Specific Ideas

- Gemessen am 23.12.2026 auf 51aa3f1e: `notiz:kuendigung` wird zu `notiz:(kuendigung OR kündigung)`, der Parser meldet zweimal `FieldDoesNotExistError` und einmal `AllButQueryForbiddenError`, Antwort sind alle drei Dokumente. `notiz:kündigung`, `notiz:wort` und `name:kuendigung` finden nichts.
- Der Kommentar in `build_query` hält das heutige Verhalten ausdrücklich fest („what the umlaut group or two dropped terms do is what they did before“); er wird mit der Korrektur falsch und gehört angepasst. Ebenso der Docstring von `add_umlaut_variants`.
- Die Diagnose fragt auch die Vektorhälfte, ohne die Regeln der Suche (Operatoren, ein Wort) zu lesen (`api/diagnose.py`, Kommentar vor `ranked_sides`). „Diagnose liefert für diese Zeile nichts“ ist damit zuerst eine Aussage über die lexikalische Hälfte; was die Vektorhälfte für diese Zeile antwortet, klärt die Forschung, bevor ein Test es behauptet.

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

- `.planning/ROADMAP.md`: Phase 49 mit fünf Erfolgskriterien
- `.planning/REQUIREMENTS.md`: SRCH-05, RUECK-01, RUECK-02, RUECK-04, Abschnitt „Einstufung BL-F05“
- `.planning/BACKLOG.md`: BL-F05
- `backend/src/findling/query/rewrite.py`: `_ONLY_EXCLUDING`, `add_umlaut_variants`, `_rewrite_token`, `build_query`
- `backend/src/findling/api/search.py`, `api/snippets.py`, `api/diagnose.py`: die drei Aufrufer
- `backend/tests/test_han_variants.py`: Fixture und Vorlage der Fälle
- `backend/tests/test_measurement_scripts.py`: `PACKAGE_FILES_TODAY`, `PACKAGE_TREE_HASH_TODAY` und die Wächter, die `rewrite.py` lesen
- Issue #58, Issue #61 (Verlauf), PR #84, Commit fdb6c1b7

</canonical_refs>

<deferred>
## Deferred Ideas

- Tippfehler-Toleranz (#58): kein Bau in 1.8.0
- Hinweis auf der Ergebnisseite, dass ein Feldname unbekannt ist: neuer Katalogtext, nicht in 1.8.0
- CHANGELOG-Eintrag zu SRCH-05: DOCS-03 in Phase 51

</deferred>

---

*Phase: 49-feldsuche-mit-umlaut-und-antwortentwuerfe*
*Context gathered: 2026-12-23*
