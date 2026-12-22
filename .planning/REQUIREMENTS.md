# Requirements: Milestone v1.10 Findling 1.8.0

**Defined:** 2026-12-23 (Umfang: Owner-Entscheid 22.12.2026; der Milestone-Start lief in Vertretung des abwesenden Owners, die Anforderungen gelten im dort genannten Umfang als bestätigt)
**Core Value:** Nach der Installation findet die Nextcloud-Suche den Inhalt von Dokumenten (inklusive gescannter PDFs), ohne dass der Admin irgendetwas konfigurieren muss.
**Milestone-Ziel:** Findling 1.8.0 bringt die vier schon gemergten, noch nicht veröffentlichten Änderungen (#60 Chinesisch-Suche über body_zh, #77 Pfad-Attribut der Treffer, #76 Arbeitsbestand je Art, #81 OCR für Traditionelles Chinesisch) mit vollständigen Release-Texten in den Store, dazu die Wiederherstellung aus dem Papierkorb eines Team Folders ohne Warten auf den nächtlichen Abgleich (Befund B-47-19-01), die neu gefassten zh_TW-Texte aus PR #84 und die Korrektur zu BL-F05.
**Grundlage:** Owner-Entscheid vom 22.12.2026 zum Umfang; Befund B-47-19-01 aus Phase 47 (47-VOLLTEST.md, 47-19-SUMMARY.md, Owner-Entscheid vom 10.12.2026 in 47-FREIGABEN.md: Behebung in 1.8.0); BACKLOG.md Eintrag BL-F05; Stand der Issues und PRs am 23.12.2026 lesend geprüft. Keine Domain-Recherche: kein neues Fachgebiet, und was zum Hook post_restore zu wissen ist, steht in Phase 47 und wird bei der Phasenplanung vertieft (Owner-Entscheid 22.12.2026).

## v1.10 Requirements

### Indexierung und Abgleich (IDX)

- [ ] **IDX-16**: Eine Datei, die ein Nutzer aus dem Papierkorb eines Team Folders wiederherstellt, ist nach dem nächsten Poller-Durchgang wieder auffindbar und nicht erst nach dem nächtlichen Abgleich: die Companion-App hört zusätzlich zu `NodeRestoredEvent` auf den Hook `post_restore` (`\OCA\Files_Trashbin\Trashbin`, wiederhergestellter Pfad in `filePath`) und reiht dieselbe Arbeit ein wie beim Ereignis (Datei: Inhaltsaufgabe; Ordner: Teilbaum-Job mit dem Ordner als Wurzel und `kind=content`); eine Probe mit echter groupfolders-App zeigt den Befund am Stand 1.7.2 (rot) und die Behebung am Kandidaten (grün)
- [ ] **IDX-17**: Der gewöhnliche Papierkorb sendet Hook und Ereignis für dieselbe Wiederherstellung; die doppelte Auslösung erzeugt weder eine zweite Zeile in der Warteschlange noch eine zweite Extraktion derselben Datei, gemessen an der Warteschlange und am Worker-Protokoll und nicht nur aus dem Konfliktzweig des QueueMapper gefolgert; Löschen und Wiederherstellen im gewöhnlichen Papierkorb wirkt weiter wie in 1.7.2 (Positivkontrolle)
- [ ] **IDX-18**: Der Hook ist seit Nextcloud 21 abgekündigt: fehlt die Schnittstelle auf einer Instanz oder wird der Hook nicht mehr gesendet, startet die Companion-App fehlerfrei und verhält sich wie 1.7.2 (die nächtliche Selbstheilung holt die Datei zurück); geprüft gegen Nextcloud 33, 34 und 35 und mit abgeschalteter Papierkorb-App; die PHP-Gates (Psalm mit Taint-Analyse, php-cs-fixer, Routen-Attribut-Gate) bleiben grün, eine für die abgekündigte Schnittstelle nötige Ausnahme ist benannt und auf diese eine Stelle begrenzt

### Kataloge (KAT)

- [ ] **KAT-05**: Die 18 neu gefassten zh_TW-Texte aus PR #84 (foolfitz) liegen auf main, als ein Squash-Commit ohne Co-Authored-By-Zeile; `php/l10n/zh_TW.json`, `php/l10n/zh_TW.js` und die Tabelle in `docs/l10n-chinese.md` stimmen überein, die Katalog-Gates sind grün, und die Baumhash-Konstante der PHP-Seite passt nach dem Merge
- [ ] **KAT-06**: Vor dem Merge von PR #84 hat der Owner die geänderten Texte GEMEINSAM per Playwright unter zh_TW bei 320 und 375 px gesehen (Admin-Seite mit Statussätzen, Abhilfen und Ausschluss-Hinweisen, Ergebnisseite mit dem Dateityp-Filter und dem Link „Ähnliche Dokumente“): kein waagerechtes Scrollen, kein abgeschnittener oder mitten im Wort umbrochener Text; die Freigabe steht als eigene Zeile in der Freigaben-Datei der Phase. Das ist ein Owner-Kontrollpunkt: kein Ausführer schließt ihn allein ab, und der Merge selbst braucht die eigene Owner-Freigabe

### Suche (SRCH)

- [ ] **SRCH-05**: Eine Suchzeile mit einem ausgeschriebenen Umlaut unter einem Feldnamen, den das Schema nicht kennt (`notiz:kuendigung`), findet nichts statt aller Dokumente, die der Nutzer sehen darf (BL-F05); dieselbe Suche ohne Feld (`kuendigung`) findet weiter das Dokument mit „Kündigung“, eine getippte Ausschlusszeile (`-kuendigung`) antwortet weiter mit allen Dokumenten ohne das Wort, und die Han-Fälle aus #53 (`notiz:台灣`) bleiben unverändert

### Doku und Release-Texte (DOCS)

- [ ] **DOCS-03**: `CHANGELOG.md`, `CHANGELOG.de.md` und `CHANGELOG.fr.md` führen unter 1.8.0 dieselben Einträge im Gleichstand: Chinesisch-Suche über body_zh (#60, Schema 3 auf 4 ohne erzwungenen Umbau), Pfad-Attribut der Treffer (#77), Arbeitsbestand je Art in `occ findling:index` (#76), OCR für Traditionelles Chinesisch mit chi_tra (#81) und die Änderungen dieses Milestones (IDX-16, KAT-05, SRCH-05); heute nennt die englische Fassung nur #77 und #76, die deutsche und die französische sind unter Unreleased leer. Als Entwurf, den der Owner vor dem Release sieht und freigibt
- [ ] **DOCS-04**: Die Zeile der Suchsprachen in `README.md` (Zeile 51), `README.en.md` (Zeile 49) und `README.fr.md` (Zeile 53) nennt Chinesisch als verfügbare Suchsprache, mit dem, was der Code dazu trägt (zh ohne Stammformreduktion wie cs, Scans über chi_tra). Als Entwurf, den der Owner vor dem Release sieht und freigibt

### Store (STORE)

- [ ] **STORE-05**: `backend/appinfo/info.xml` nennt zh in der Beschreibung von `FINDLING_LANGUAGES` (Zeile 410) und chi_tra in der Beschreibung von `FINDLING_OCR_LANGUAGES` (Zeile 445), und der Kommentar über den OCR-Einstellungen (Zeile 427) nennt die Zahl der Sprachmodelle im Image richtig; die Angaben stimmen mit `SUPPORTED_LANGUAGES` und `OCR_LANGUAGE_ALLOWLIST` in `backend/src/findling/config.py` überein. Als Entwurf, den der Owner vor dem Release sieht und freigibt
- [ ] **STORE-06**: Das Store-Listing beider Apps für 1.8.0 (`docs/store-listing.md`, DE, EN und FR) bleibt kurz, eine Faktenliste mit Link auf die GitHub-Doku, und nennt Chinesisch nur so weit, wie README und Doku es tragen. Als Entwurf, den der Owner vor dem Release sieht und freigibt (der Store-Text reist mit dem Release und ist danach nicht editierbar)

### Rückmeldungen (RUECK)

- [ ] **RUECK-01**: Für Issue #58 (Tippfehler-tolerante Volltextsuche, Manuel-Materazzo, seit dem 21.11.2026 ohne jede Antwort) liegt ein Antwortentwurf als Datei im Planungsordner der Phase: kurz und menschlich, auf Englisch, ohne Zusage, die der Owner nicht gegeben hat. Gepostet wird nichts; den Entwurf sendet der Owner oder gibt ihn einzeln frei
- [ ] **RUECK-02**: Für Issue #61 (FlattusBlastus) liegt ein Antwortentwurf als Datei im Planungsordner der Phase: er nennt, was 1.8.0 bringt (Arbeitsbestand je Art, #76) und was offen bleibt (der Stillstand vom 22.11., die Gründe der 1473 Fehler). Gepostet wird erst NACH dem Store-Release von 1.8.0 und nur mit eigener Owner-Freigabe

### Release (REL)

- [ ] **REL-10**: Vor dem Store-Release läuft der Volltest in DE, EN und FR ohne offenen Befund an Findling (Bedienproben und Breiten wie in 47-VOLLTEST.md, dazu die Fälle dieses Milestones: Wiederherstellen in einem Team Folder, Chinesisch-Suche, zh_TW-Texte)
- [ ] **REL-11**: Die READMEs aller drei Sprachen sind vor dem Release gegen den Code faktengeprüft (Sprachen, Zahl der OCR-Sprachen, Formate, Versionen, Grenzen); jede Zahl ist vorher gemessen, und alle Stellen einer Angabe sind in allen drei Fassungen gleich
- [ ] **REL-12**: Ein Umlaut-Audit aller nutzersichtbaren Texte (Kataloge, READMEs, CHANGELOG, Store-Texte, info.xml beider Apps, Doku) läuft vor der Abnahme ohne Befund: echte Umlaute in deutscher Prosa, kein ASCII-Ersatz, keine Gedankenstriche
- [ ] **REL-13**: Das GitHub-Release 1.8.0 trägt eine englische Faktenliste (was neu ist, was behoben ist, was beim Update passiert), als Entwurf vom Owner vor dem Release gesehen und freigegeben
- [ ] **REL-14**: Vor der Store-Abgabe ist die Launch-Härtung gelaufen und vom Owner abgenommen: Fehler- und Randpfade, Rechte-Grenzen, Neustart, Upgrade ab 1.7.2 inklusive Schema 3 auf 4, kaputte und bösartige Dateien, Ressourcengrenzen, Fremdinstallation auf frischer Nextcloud, Store-Vorgaben und alle Audits erneut (Security, Bugs, Performance; MEDIUM und höher behoben, LOW dokumentiert entschieden)
- [ ] **REL-15**: Jede Änderung unter `backend/src/findling` oder `php/` zieht `PACKAGE_TREE_HASH_TODAY` beziehungsweise `PHP_TREE_HASH_TODAY` im selben Commit nach; am Tag-Kopf stimmen beide Konstanten mit dem Baum überein
- [ ] **REL-16**: Findling 1.8.0 (findling und findling_backend in gleicher Version) steht im Store: secure-phase vor dem Tag mit threats_open 0, Tag auf dem CI-geprüften Kopf, Release-Threats nach dem Tag, Store-API nennt 1.8.0 für beide Apps; Push, Merge, Signatur, Tag, Store und jeder Kommentar sind je einzeln vom Owner freigegeben

## Einstufung BL-F05 (Owner-Auftrag 22.12.2026: Aufwand bewerten)

**Ergebnis: klein und klar abgegrenzt, deshalb als SRCH-05 in 1.8.0.**

- Der Fehler steht noch auf main: nachgemessen am 23.12.2026 auf 51aa3f1e mit der Fixture aus `backend/tests/test_han_variants.py` (drei Dokumente). `notiz:kuendigung` wird zu `notiz:(kuendigung OR kündigung)` und antwortet mit allen drei Dokumenten, der Parser meldet zweimal `FieldDoesNotExistError` und einmal `AllButQueryForbiddenError`; `notiz:kündigung` und `notiz:wort` (keine Gruppe) finden nichts, `name:kuendigung` (bekanntes Feld) findet nichts und meldet nichts
- Die Ursache liegt in einer Funktion eines Moduls: `_rewrite_token` bildet die Variantengruppe auch unter einem Feldpräfix (`backend/src/findling/query/rewrite.py`, Zeilen 502 bis 521), und `build_query` nimmt die Reparatur des nachsichtigen Parsers hin (Zeilen 789 bis 810)
- Der Weg ist seit PR #60 vorgezeichnet: derselbe Zweig fängt den Fall für die Han-Varianten schon ab (`_ONLY_EXCLUDING`, Zeilen 290 bis 298; zweiter Parse-Lauf ohne Varianten, Zeilen 806 bis 810) und lässt die Umlautgruppe ausdrücklich aus („what the umlaut group or two dropped terms do is what they did before“). Die Tests dazu sind die Vorlage (`backend/tests/test_han_variants.py`, Zeilen 191 bis 214, darunter `notiz:台灣` und die getippte Ausschlusszeile)
- Keine Änderung an Schema, Protokoll, PHP-Seite oder Katalogen; die drei Aufrufer von `build_query` (`api/search.py`, `api/snippets.py`, `api/diagnose.py`) erben die Korrektur; die Vorbedingung aus PROJECT.md („rewrite.py erst nach dem Merge von #60 anfassen“) ist seit dem 14.12.2026 erfüllt
- Tragweite laut Backlog gering und ohne Rechteverletzung; mit im Paket ist nur die Baumhash-Konstante (REL-15)

## Vorschläge außerhalb des bestätigten Umfangs (NICHT aufgenommen, Owner entscheidet)

Diese Punkte sind beim Milestone-Start aufgefallen. Sie stehen in keiner Phase und zählen nicht zur Abdeckung, bis der Owner sie aufnimmt.

- **V-01**: Fehlerbericht an groupfolders (die Wiederherstellung löst kein `NodeRestoredEvent` aus) als Entwurfsdatei; laut 47-19 geht der Bericht vom Owner aus, ob er schon gesendet ist, steht in keiner Datei
- **V-02**: `docs/reconcile.md`, Abschnitt „Die Wiederherstellung aus dem Papierkorb“, beschreibt nur den Weg über `NodeRestoredEvent`; nach IDX-16 um den Hook und um Team Folders ergänzen
- **V-03**: Die Probe zu IDX-16 dauerhaft in die CI-Strecke shared-storage-64 aufnehmen statt sie einmal zu messen; dabei die seit 47-18 vermerkte Nachbesserung am Wartebudget von `shared_storage_64.sh` miterledigen
- **V-04**: Antwortentwurf an foolfitz für PR #84 (Dank, Hinweis auf den Squash ohne Co-Authored-By-Zeile), vom Owner zu senden
- **V-05**: Antwortentwurf für Issue #53 nach dem Store-Release (Chinesisch-Suche und chi_tra sind mit 1.8.0 ausgeliefert), vom Owner zu senden

## Future Requirements

- Fundstellen-Ansicht: erstes Feature nach 1.8.0 (Owner-Entscheid 21.12.2026, .planning/BACKLOG-fundstellen-ansicht-2026-12-21.md)
- Tippfehler-tolerante Volltextsuche (#58): Wunsch, kein Bauentscheid
- Nenner der Abdeckung bei geteilten Storages (#25, E-47-12); Dedup Weg B (D-39-02)
- Merkliste aus deferred-items.md der Phase 40 (Satz D bei Häufung, Endverdikt gateway_error, Kaltstart-Satz G1, Tombstones in indexed): am 23.12.2026 gesichtet, bleibt in der Wiedervorlage
- Nachbesserungen ohne Eile: deploy-harp trennt einen HEAD-Fehler nicht von „Tag existiert nicht“; `shared_storage_64.sh` zählt Aufrufe statt Job-Ausführungen beim Wartebudget

## Out of Scope

- Fundstellen-Ansicht: ausdrücklich erst nach 1.8.0 (Owner-Entscheid 21. und 22.12.2026)
- Pro-Schiene (Findling Pro): nichts davon in 1.8.0 (Owner-Entscheid 22.12.2026)
- Eine Tippfehler-Toleranz bauen: in 1.8.0 entsteht zu #58 nur der Antwortentwurf
- Änderungen an groupfolders oder am Nextcloud-Server: Findling hört auf das Signal, das es gibt
- Ein weiterer Schema-Sprung: 1.8.0 trägt Schema 4 aus PR #60 und nichts darüber hinaus
- Aufklärung des Stillstands vom 22.11. aus #61: hängt an Daten des Melders, die nicht vorliegen

## Traceability

Zuordnung aus der Roadmap v1.10 vom 23.12.2026 (Vorschlag bis zur Freigabe durch die Vertretung des Owners). REL-15 steht bei Phase 51, weil dort beide Konstanten am Tag-Kopf geprüft werden; die Regel dahinter gilt als Erfolgskriterium auch in den Phasen 48, 49 und 50, die unter php/ oder backend/src/findling ändern. Die Vorschläge V-01 bis V-05 sind nicht zugeordnet.

| Requirement | Phase | Status |
|-------------|-------|--------|
| IDX-16 | Phase 48 | Pending |
| IDX-17 | Phase 48 | Pending |
| IDX-18 | Phase 48 | Pending |
| SRCH-05 | Phase 49 | Pending |
| RUECK-01 | Phase 49 | Pending |
| RUECK-02 | Phase 49 | Pending |
| KAT-05 | Phase 50 | Pending |
| KAT-06 | Phase 50 | Pending |
| DOCS-03 | Phase 51 | Pending |
| DOCS-04 | Phase 51 | Pending |
| STORE-05 | Phase 51 | Pending |
| STORE-06 | Phase 51 | Pending |
| REL-10 | Phase 51 | Pending |
| REL-11 | Phase 51 | Pending |
| REL-12 | Phase 51 | Pending |
| REL-13 | Phase 51 | Pending |
| REL-14 | Phase 51 | Pending |
| REL-15 | Phase 51 | Pending |
| REL-16 | Phase 51 | Pending |

**Coverage:** 19 Anforderungen, 19 zugeordnet (Phase 48: 3, Phase 49: 3, Phase 50: 2, Phase 51: 11), keine doppelt, keine ohne Phase

---
*Requirements defined: 2026-12-23 (Umfang: Owner-Entscheid 22.12.2026)*
*Last updated: 2026-12-23, Traceability nach der Roadmap v1.10 (Phasen 48 bis 51) gefüllt*
