# Requirements: Milestone v1.10 Findling 1.8.0

**Defined:** 2026-12-23 (Umfang: Owner-Entscheid 22.12.2026; der Milestone-Start lief in Vertretung des abwesenden Owners, die Anforderungen gelten im dort genannten Umfang als bestätigt)
**Core Value:** Nach der Installation findet die Nextcloud-Suche den Inhalt von Dokumenten (inklusive gescannter PDFs), ohne dass der Admin irgendetwas konfigurieren muss.
**Milestone-Ziel:** Findling 1.8.0 bringt die vier schon gemergten, noch nicht veröffentlichten Änderungen (#60 Chinesisch-Suche über body_zh, #77 Pfad-Attribut der Treffer, #76 Arbeitsbestand je Art, #81 OCR für Traditionelles Chinesisch) mit vollständigen Release-Texten in den Store, dazu die Wiederherstellung aus dem Papierkorb eines Team Folders ohne Warten auf den nächtlichen Abgleich (Befund B-47-19-01), die neu gefassten zh_TW-Texte aus PR #84 und die Korrektur zu BL-F05.
**Grundlage:** Owner-Entscheid vom 22.12.2026 zum Umfang; Befund B-47-19-01 aus Phase 47 (47-VOLLTEST.md, 47-19-SUMMARY.md, Owner-Entscheid vom 10.12.2026 in 47-FREIGABEN.md: Behebung in 1.8.0); BACKLOG.md Eintrag BL-F05; Stand der Issues und PRs am 23.12.2026 lesend geprüft. Keine Domain-Recherche: kein neues Fachgebiet, und was zum Hook post_restore zu wissen ist, steht in Phase 47 und wird bei der Phasenplanung vertieft (Owner-Entscheid 22.12.2026).
**Freigabe:** Anforderungen und Roadmap am 23.12.2026 freigegeben (Entscheidung der Hauptsitzung in Vertretung, vom Owner zu bestätigen). Mit der Freigabe sind die fünf Vorschläge vom Milestone-Start aufgenommen: PRUEF-08, DOCS-05, RUECK-03, RUECK-04 und RUECK-05. REL-16 bleibt.
**Entscheid zu Phase 48 (Owner, 23.12.2026): Weg B.** Kein Listener auf den abgekündigten Hook `post_restore`; Kern ist der Befund F-1 (ein wartender Lösch-Auftrag darf eine Wiederherstellung nicht verschlucken); das Ereignis der Wiederherstellung in Team Folders kommt über groupfolders selbst, sobald dessen nächstes Release die Backports enthält. Kein Fehlerbericht an groupfolders (groupfolders #5218 ist gemeldet und behoben). Grundlage: `.planning/phases/48-wiederherstellung-in-team-folders/48-UPSTREAM-PRUEFUNG.md` und `48-RESEARCH.md`. Die Neufassungen unten (IDX-16 bis IDX-19, PRUEF-08, DOCS-05, RUECK-03, REL-16) setzen ihn um: Entscheidung der Hauptsitzung in Vertretung, vom Owner zu bestätigen.

## v1.10 Requirements

### Indexierung und Abgleich (IDX)

- [ ] **IDX-16**: Eine Datei, die ein Nutzer aus dem Papierkorb wiederherstellt, ist nach dem nächsten Poller-Durchgang wieder auffindbar, auch wenn der Lösch-Auftrag derselben Datei beim Wiederherstellen noch in der Warteschlange wartet (Befund F-1: bisher gewinnt der wartende Lösch-Auftrag, und die Datei bleibt bis zum nächtlichen Abgleich verloren). Für Team Folders gilt das mit einem groupfolders-Stand, der `NodeRestoredEvent` sendet; die Companion-App hört auf dieses Ereignis schon, einen Listener auf den abgekündigten Hook `post_restore` gibt es nicht (Weg B, Owner-Entscheid vom 23.12.2026). Beleg mit echter groupfolders-App am festen Commit der Zweigköpfe (stable33 `ee4447ac`, stable34 `df8b7e9a`, stable35 `ae94cacc`): der Zwischenzustand ist am Stand 1.7.2 nachweislich rot und am Kandidaten grün (neu gefasst am 23.12.2026)
- [ ] **IDX-17**: Im gewöhnlichen Papierkorb gibt es keinen Rückschritt gegenüber 1.7.2, und der Zwischenzustand ist auch dort behoben: die Verbesserung aus IDX-16 gilt für jeden Papierkorb. Eine Wiederherstellung erzeugt weder eine zweite Zeile in der Warteschlange noch eine zweite Extraktion derselben Datei, gemessen an der Warteschlange und am Worker und nicht aus dem Code gefolgert (neu gefasst am 23.12.2026)
- [ ] **IDX-18**: Mit dem heute veröffentlichten groupfolders (21.0.17, 22.0.8, 23.0.3: nur der Hook, kein Ereignis) verhält sich die App bei einer Wiederherstellung im Team Folder wie 1.7.2: die Datei kommt mit dem nächtlichen Abgleich zurück. Dieser Stand ist gemessen und als Grenze festgehalten; die Companion-App meldet sich an keinem abgekündigten Hook an (Wächter) und startet fehlerfrei auf Nextcloud 33, 34 und 35 und mit abgeschalteter Papierkorb-App (neu gefasst am 23.12.2026)
- [ ] **IDX-19**: Wird ein Ordner wiederhergestellt, während Lösch-Aufträge für seine Nachkommen oder ein noch nicht gelaufener Lösch-Teilbaum-Auftrag desselben Ordners warten, sind seine Dateien nach der Abarbeitung wieder auffindbar; die wartenden Aufträge werden mitbehandelt und nicht als Restrisiko liegen gelassen, ohne die Sicherheitsaussagen zu berühren (Rechteprüfung der Suche, Mount-Allowlist, Ausschlüsse, Größe). Findet die Planung dafür keinen sauberen Weg, wird es als benanntes Restrisiko mit eigenem Test für das heutige Verhalten geführt und gemeldet (aufgenommen am 23.12.2026)

### Prüfung (PRUEF)

- [ ] **PRUEF-08**: Die Probe zur Wiederherstellung läuft dauerhaft in der CI und nicht nur einmal von Hand: Grundfall und Zwischenzustand im Team Folder und im gewöhnlichen Papierkorb, der Ordnerfall, die Suche als Mitglied und als Nutzer ohne Recht (mit eigener Positivkontrolle). Sie nagelt die groupfolders-Version fest (Zweigkopf per Commit für den Stand mit Ereignis, festes Release für den Stand ohne), damit die Rot-Kontrolle nicht mit dem nächsten Release von selbst grün wird; sie ist einmal nachweislich rot gesehen, und ein Wächter hält fest, dass sie nicht übersprungen wird. Nextcloud 33, 34 und 35 sind abgedeckt, stable34 als leichter eigener Auftrag, wenn die schwere Strecke shared-storage-64 dadurch nicht länger wird (aufgenommen am 23.12.2026 aus Vorschlag V-03, am selben Tag für Weg B neu gefasst)

### Kataloge (KAT)

- [x] **KAT-05**: Die 18 neu gefassten zh_TW-Texte aus PR #84 (foolfitz) liegen auf main, als ein Squash-Commit ohne Co-Authored-By-Zeile; `php/l10n/zh_TW.json`, `php/l10n/zh_TW.js` und die Tabelle in `docs/l10n-chinese.md` stimmen überein, die Katalog-Gates sind grün, und die Baumhash-Konstante der PHP-Seite passt nach dem Merge
- [x] **KAT-06**: Vor dem Merge von PR #84 hat der Owner die geänderten Texte GEMEINSAM per Playwright unter zh_TW bei 320 und 375 px gesehen (Admin-Seite mit Statussätzen, Abhilfen und Ausschluss-Hinweisen, Ergebnisseite mit dem Dateityp-Filter und dem Link „Ähnliche Dokumente“): kein waagerechtes Scrollen, kein abgeschnittener oder mitten im Wort umbrochener Text; die Freigabe steht als eigene Zeile in der Freigaben-Datei der Phase. Das ist ein Owner-Kontrollpunkt: kein Ausführer schließt ihn allein ab, und der Merge selbst braucht die eigene Owner-Freigabe

### Suche (SRCH)

- [ ] **SRCH-05**: Eine Suchzeile mit einem ausgeschriebenen Umlaut unter einem Feldnamen, den das Schema nicht kennt (`notiz:kuendigung`), findet nichts statt aller Dokumente, die der Nutzer sehen darf (BL-F05); dieselbe Suche ohne Feld (`kuendigung`) findet weiter das Dokument mit „Kündigung“, eine getippte Ausschlusszeile (`-kuendigung`) antwortet weiter mit allen Dokumenten ohne das Wort, und die Han-Fälle aus #53 (`notiz:台灣`) bleiben unverändert

### Doku und Release-Texte (DOCS)

- [ ] **DOCS-03**: `CHANGELOG.md`, `CHANGELOG.de.md` und `CHANGELOG.fr.md` führen unter 1.8.0 dieselben Einträge im Gleichstand: Chinesisch-Suche über body_zh (#60, Schema 3 auf 4 ohne erzwungenen Umbau), Pfad-Attribut der Treffer (#77), Arbeitsbestand je Art in `occ findling:index` (#76), OCR für Traditionelles Chinesisch mit chi_tra (#81) und die Änderungen dieses Milestones (IDX-16, KAT-05, SRCH-05); heute nennt die englische Fassung nur #77 und #76, die deutsche und die französische sind unter Unreleased leer. Als Entwurf, den der Owner vor dem Release sieht und freigibt
- [ ] **DOCS-04**: Die Zeile der Suchsprachen in `README.md` (Zeile 51), `README.en.md` (Zeile 49) und `README.fr.md` (Zeile 53) nennt Chinesisch als verfügbare Suchsprache, mit dem, was der Code dazu trägt (zh ohne Stammformreduktion wie cs, Scans über chi_tra). Als Entwurf, den der Owner vor dem Release sieht und freigibt
- [ ] **DOCS-05**: `docs/reconcile.md` sagt Betreibern ehrlich und mit Versionsangabe, was bei einer Wiederherstellung gilt: mit einem groupfolders, das das Ereignis sendet (das erste Release mit den Backports #5325 bis #5327), ist die Datei nach dem nächsten Durchgang auffindbar; mit 21.0.17, 22.0.8 und 23.0.3 erst nach dem nächtlichen Abgleich. Dazu stehen dort der Zwischenzustand (eine Wiederherstellung schlägt den wartenden Lösch-Auftrag) und der Ordnerfall; jede Angabe ist am Code oder an der Messung der Phase belegt (aufgenommen am 23.12.2026 aus Vorschlag V-02, am selben Tag für Weg B neu gefasst)

### Store (STORE)

- [ ] **STORE-05**: `backend/appinfo/info.xml` nennt zh in der Beschreibung von `FINDLING_LANGUAGES` (Zeile 410) und chi_tra in der Beschreibung von `FINDLING_OCR_LANGUAGES` (Zeile 445), und der Kommentar über den OCR-Einstellungen (Zeile 427) nennt die Zahl der Sprachmodelle im Image richtig; die Angaben stimmen mit `SUPPORTED_LANGUAGES` und `OCR_LANGUAGE_ALLOWLIST` in `backend/src/findling/config.py` überein. Als Entwurf, den der Owner vor dem Release sieht und freigibt
- [ ] **STORE-06**: Das Store-Listing beider Apps für 1.8.0 (`docs/store-listing.md`, DE, EN und FR) bleibt kurz, eine Faktenliste mit Link auf die GitHub-Doku, und nennt Chinesisch nur so weit, wie README und Doku es tragen. Als Entwurf, den der Owner vor dem Release sieht und freigibt (der Store-Text reist mit dem Release und ist danach nicht editierbar)

### Rückmeldungen (RUECK)

- [ ] **RUECK-01**: Für Issue #58 (Tippfehler-tolerante Volltextsuche, Manuel-Materazzo, seit dem 21.11.2026 ohne jede Antwort) liegt ein Antwortentwurf als Datei im Planungsordner der Phase: kurz und menschlich, auf Englisch, ohne Zusage, die der Owner nicht gegeben hat. Gepostet wird nichts; den Entwurf sendet der Owner oder gibt ihn einzeln frei
- [ ] **RUECK-02**: Für Issue #61 (FlattusBlastus) liegt ein Antwortentwurf als Datei im Planungsordner der Phase: er nennt, was 1.8.0 bringt (Arbeitsbestand je Art, #76) und was offen bleibt (der Stillstand vom 22.11., die Gründe der 1473 Fehler). Gepostet wird erst NACH dem Store-Release von 1.8.0 und nur mit eigener Owner-Freigabe
- [ ] **RUECK-03**: Zu groupfolders entsteht kein Fehlerbericht: das Thema ist upstream gemeldet und behoben (groupfolders #5218, geschlossen als erledigt; PR #5287 und die Backports #5325 bis #5327), ein eigener Bericht wäre ein Duplikat. Stattdessen liegt im Planungsordner der Phase 48 eine kurze Notiz mit den Fundstellen aus `48-UPSTREAM-PRUEFUNG.md` und mit dem, was die Messung der Phase an aktuellen Versionen ergeben hat (welches Signal welche Version sendet). In nextcloud/*-Repos postet weder ein Agent noch die Hauptsitzung (aufgenommen am 23.12.2026 aus Vorschlag V-01; nach dem Zusatzauftrag des Owners „Bevor wir den Fehlerbericht senden, prüfe die Sache genau, bevor wir vermuten“ geprüft, danach als Notiz neu gefasst und nach Phase 48 gelegt)
- [ ] **RUECK-04**: Für PR #84 liegt ein Antwortentwurf an foolfitz als Datei im Planungsordner der Phase (Dank, Hinweis auf den Squash ohne Co-Authored-By-Zeile), kurz und auf Englisch. Gepostet wird nichts; den Entwurf sendet der Owner oder gibt ihn einzeln frei (aufgenommen am 23.12.2026 aus Vorschlag V-04)
- [ ] **RUECK-05**: Für Issue #53 liegt ein Antwortentwurf als Datei im Planungsordner der Phase: Chinesisch-Suche und chi_tra sind mit 1.8.0 ausgeliefert. Gepostet wird erst NACH dem Store-Release von 1.8.0 und nur mit eigener Owner-Freigabe (aufgenommen am 23.12.2026 aus Vorschlag V-05)

### Release (REL)

- [ ] **REL-10**: Vor dem Store-Release läuft der Volltest in DE, EN und FR ohne offenen Befund an Findling (Bedienproben und Breiten wie in 47-VOLLTEST.md, dazu die Fälle dieses Milestones: Wiederherstellen in einem Team Folder, Chinesisch-Suche, zh_TW-Texte)
- [ ] **REL-11**: Die READMEs aller drei Sprachen sind vor dem Release gegen den Code faktengeprüft (Sprachen, Zahl der OCR-Sprachen, Formate, Versionen, Grenzen); jede Zahl ist vorher gemessen, und alle Stellen einer Angabe sind in allen drei Fassungen gleich
- [ ] **REL-12**: Ein Umlaut-Audit aller nutzersichtbaren Texte (Kataloge, READMEs, CHANGELOG, Store-Texte, info.xml beider Apps, Doku) läuft vor der Abnahme ohne Befund: echte Umlaute in deutscher Prosa, kein ASCII-Ersatz, keine Gedankenstriche
- [ ] **REL-13**: Das GitHub-Release 1.8.0 trägt eine englische Faktenliste (was neu ist, was behoben ist, was beim Update passiert), als Entwurf vom Owner vor dem Release gesehen und freigegeben
- [ ] **REL-14**: Vor der Store-Abgabe ist die Launch-Härtung gelaufen und vom Owner abgenommen: Fehler- und Randpfade, Rechte-Grenzen, Neustart, Upgrade ab 1.7.2 inklusive Schema 3 auf 4, kaputte und bösartige Dateien, Ressourcengrenzen, Fremdinstallation auf frischer Nextcloud, Store-Vorgaben und alle Audits erneut (Security, Bugs, Performance; MEDIUM und höher behoben, LOW dokumentiert entschieden)
- [ ] **REL-15**: Jede Änderung unter `backend/src/findling` oder `php/` zieht `PACKAGE_TREE_HASH_TODAY` beziehungsweise `PHP_TREE_HASH_TODAY` im selben Commit nach; am Tag-Kopf stimmen beide Konstanten mit dem Baum überein
- [ ] **REL-16**: Findling 1.8.0 (findling und findling_backend in gleicher Version) steht im Store: secure-phase vor dem Tag mit threats_open 0, Tag auf dem CI-geprüften Kopf, Release-Threats nach dem Tag, Store-API nennt 1.8.0 für beide Apps; Push, Merge, Signatur, Tag, Store und jeder Kommentar sind je einzeln vom Owner freigegeben; vor dem Tag ist geprüft, ob groupfolders die Backports veröffentlicht hat (21.0.18, 22.0.9, 23.0.4 oder höher), das Ergebnis steht mit Datum in den Release-Notizen und in der Doku, und ist es nicht veröffentlicht, bekommt der Owner die Frage nach der Brücke über den Hook (Weg A) erneut vorgelegt (ergänzt am 23.12.2026)

## Einstufung BL-F05 (Owner-Auftrag 22.12.2026: Aufwand bewerten)

**Ergebnis: klein und klar abgegrenzt, deshalb als SRCH-05 in 1.8.0.**

- Der Fehler steht noch auf main: nachgemessen am 23.12.2026 auf 51aa3f1e mit der Fixture aus `backend/tests/test_han_variants.py` (drei Dokumente). `notiz:kuendigung` wird zu `notiz:(kuendigung OR kündigung)` und antwortet mit allen drei Dokumenten, der Parser meldet zweimal `FieldDoesNotExistError` und einmal `AllButQueryForbiddenError`; `notiz:kündigung` und `notiz:wort` (keine Gruppe) finden nichts, `name:kuendigung` (bekanntes Feld) findet nichts und meldet nichts
- Die Ursache liegt in einer Funktion eines Moduls: `_rewrite_token` bildet die Variantengruppe auch unter einem Feldpräfix (`backend/src/findling/query/rewrite.py`, Zeilen 502 bis 521), und `build_query` nimmt die Reparatur des nachsichtigen Parsers hin (Zeilen 789 bis 810)
- Der Weg ist seit PR #60 vorgezeichnet: derselbe Zweig fängt den Fall für die Han-Varianten schon ab (`_ONLY_EXCLUDING`, Zeilen 290 bis 298; zweiter Parse-Lauf ohne Varianten, Zeilen 806 bis 810) und lässt die Umlautgruppe ausdrücklich aus („what the umlaut group or two dropped terms do is what they did before“). Die Tests dazu sind die Vorlage (`backend/tests/test_han_variants.py`, Zeilen 191 bis 214, darunter `notiz:台灣` und die getippte Ausschlusszeile)
- Keine Änderung an Schema, Protokoll, PHP-Seite oder Katalogen; die drei Aufrufer von `build_query` (`api/search.py`, `api/snippets.py`, `api/diagnose.py`) erben die Korrektur; die Vorbedingung aus PROJECT.md („rewrite.py erst nach dem Merge von #60 anfassen“) ist seit dem 14.12.2026 erfüllt
- Tragweite laut Backlog gering und ohne Rechteverletzung; mit im Paket ist nur die Baumhash-Konstante (REL-15)

## Vorschläge vom Milestone-Start (am 23.12.2026 aufgenommen)

Diese fünf Punkte waren beim Milestone-Start aufgefallen und standen zunächst außerhalb des bestätigten Umfangs. Mit der Roadmap-Freigabe am 23.12.2026 sind sie aufgenommen (Entscheidung der Hauptsitzung in Vertretung, vom Owner zu bestätigen); die drei Entwürfe ausschließlich als Entwurfsdateien.

| Vorschlag | Worum es ging | Aufgenommen als | Phase |
|-----------|---------------|-----------------|-------|
| V-01 | Fehlerbericht an groupfolders: nach der Upstream-Prüfung ein Duplikat von #5218, deshalb eine Notiz statt eines Berichts | RUECK-03 | Phase 48 |
| V-02 | `docs/reconcile.md` um den Hook und Team Folders ergänzen | DOCS-05 | Phase 48 |
| V-03 | Die Probe zu IDX-16 dauerhaft in die CI-Strecke shared-storage-64 | PRUEF-08 | Phase 48 |
| V-04 | Antwortentwurf an foolfitz für PR #84 | RUECK-04 | Phase 49 |
| V-05 | Antwortentwurf für Issue #53 nach dem Store-Release | RUECK-05 | Phase 51 |

Nicht mit aufgenommen ist die seit 47-18 vermerkte Nachbesserung am Wartebudget von `shared_storage_64.sh`; sie bleibt unter Future Requirements, solange PRUEF-08 sie nicht braucht.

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

Zuordnung aus der Roadmap v1.10 vom 23.12.2026, freigegeben am 23.12.2026 (Entscheidung der Hauptsitzung in Vertretung, vom Owner zu bestätigen). REL-15 steht bei Phase 51, weil dort beide Konstanten am Tag-Kopf geprüft werden; die Regel dahinter gilt als Erfolgskriterium auch in den Phasen 48, 49 und 50, die unter php/ oder backend/src/findling ändern. Die Vorschläge V-01 bis V-05 sind nicht zugeordnet.

| Requirement | Phase | Status |
|-------------|-------|--------|
| IDX-16 | Phase 48 | Pending |
| IDX-17 | Phase 48 | Pending |
| IDX-18 | Phase 48 | Pending |
| IDX-19 | Phase 48 | Pending |
| PRUEF-08 | Phase 48 | Pending |
| DOCS-05 | Phase 48 | Pending |
| RUECK-03 | Phase 48 | Pending |
| SRCH-05 | Phase 49 | Pending |
| RUECK-01 | Phase 49 | Pending |
| RUECK-02 | Phase 49 | Pending |
| RUECK-04 | Phase 49 | Pending |
| KAT-05 | Phase 50 | Complete |
| KAT-06 | Phase 50 | Complete |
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
| RUECK-05 | Phase 51 | Pending |

**Coverage:** 25 Anforderungen, 25 zugeordnet (Phase 48: 7, Phase 49: 4, Phase 50: 2, Phase 51: 12), keine doppelt, keine ohne Phase

---
*Requirements defined: 2026-12-23 (Umfang: Owner-Entscheid 22.12.2026)*
*Last updated: 2026-12-23, Weg B für Phase 48: IDX-16 bis IDX-18, PRUEF-08, DOCS-05, RUECK-03 und REL-16 neu gefasst, IDX-19 aufgenommen, RUECK-03 nach Phase 48 gelegt; 25 Anforderungen*
