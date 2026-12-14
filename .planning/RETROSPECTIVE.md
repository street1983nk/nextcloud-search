# Project Retrospective

*A living document updated after each milestone. Lessons feed forward into future planning.*

## Milestone: v1.1, Qualitaet und Effizienz

**Shipped:** 2026-09-11
**Phases:** 5 | **Plans:** 37 | **Commits:** 265

### What Was Built

- Gemeinsame Embedding-Engine: Grundlast 691,8 auf 103,2 MB, belegt statt behauptet (Vergleichsmessung auf identischer Zielhardware, korpus-gleich und baumhash-gleich nachgewiesen)
- Deutsche Komposita ueber split_compound mit lizenzgeklaerter wngerman-Wortliste; CI-Sprachfaelle, die ohne den Splitter rot werden (Wegbeweis statt Ergebnisbeweis)
- Eigene Ergebnisseite mit Paginierung hinter der bestehenden Berechtigungsgrenze, dreisprachig EN/DE/FR (174 Katalogschluessel, vier Katalog-Gates)
- Vergleichsmessbericht in 19 Abschnitten mit eigenem Abschnitt "Was dieser Lauf nicht besser gemacht hat" (13 benannte Verschlechterungen)
- Store-Release 1.1.0 mit Ende-zu-Ende-Upgrade-Beweis 1.0.3 auf 1.1.0 in CI; Box abgebaut, Korpus als EBS-Snapshot

### What Worked

- Bestandsaufnahme vor Neubau: Phasen 7 und 8 begannen mit dem Beleg dessen, was v1.0/06.1 schon gebaut hatte; Phase 8 wurde dadurch fast reine Beweisarbeit statt Umbau
- Checkpoint-Plaene mit Owner-Deckel fuer jede Box-Anfahrt (Stunden + USD): beide Anfahrten blieben unter dem Deckel, keine Kostenueberraschung
- Wellen ohne Box-Zeit vor die Anfahrt ziehen (Werkzeugluecken, Skriptset, Ablaufplan als Datei mit Urteilszeile): der 19-h-Lauf lief nachts allein durch
- "Rot-Faehigkeit belegen" als Standard: Gates und Tests wurden per Mutation am echten Baum bewiesen, bevor sie zaehlten
- Haertung jenseits des Happy Path fand erneut echte Produktfehler, die kein Test fand (stumme Suche nach Minor-Upgrade; "Deutsch (Sie)" fiel auf Englisch zurueck)

### What Was Inefficient

- Die Volllauf-Laufzeit stieg um 40,9 Prozent und die Ursachenanalyse musste auf v1.2 vertagt werden; die Messphase haette eine Zulauf-Beobachtung von Anfang an einplanen sollen (vorrat=0 in 62/325 Lesungen erst nachtraeglich gefunden)
- DI-10-02 (Sprachfall-Messung gegen Fremdbestand) wurde zweimal angefasst und ist trotzdem nicht geschlossen: die Route deckelt jede Antwort bei 26, die Schwelle liegt bei 64; das Skript kann seine eigene Messfrage auf dieser Topologie nicht beantworten
- Der Vorfall vom 11.09. (Executor committete 4x mit fremder Git-Identitaet) kostete eine filter-branch-Bereinigung samt Force-Push; die Regel stand in Memory, aber nicht im Executor-Prompt
- Drei Debug-Sessions blieben formal offen, obwohl die Fixe laengst gemerged waren; Sessions werden nach dem Fix nicht als resolved gestempelt

### Patterns Established

- Jeder Minor-Versionssprung braucht eine PHP-Migration (Muster Version001100Date20260911000000), sonst sucht die Bestandsinstallation stumm ins Leere
- Eine Messzahl steht an genau drei Stellen (README.en.md + beide info.xml) und ein Gate haelt die Wortlaute zusammen
- Store-Tag nie verschieben; kaputte Store-Version in-place reparieren (Update-Endpunkt, 200 = Erfolg) und zusaetzlich eine neue Version nachschieben, damit Bestandsinstallationen das Update sehen
- Owner-Muttersprachler-Gate fuer FR als blockierender Checkpoint in zwei Teilen (Katalog, dann Store-Texte)
- Box-Arbeit: einmal anfahren, Deckel nennen, Rohdaten committen vor dem Lauf, Snapshot vor Abbau, Nichtexistenz-Nachweise nach Abbau
- Pre-commit-Hook sperrt fremde Git-Identitaeten in beiden Repos; die Regel gehoert zusaetzlich woertlich in jeden Executor-Prompt

### Key Lessons

1. Messberichte gewinnen ihre Glaubwuerdigkeit aus dem Abschnitt ueber das, was schlechter wurde; der Owner nahm den Bericht ohne Beanstandung ab, gerade weil die 13 Verschlechterungen benannt waren
2. Ein Erfolgskriterium mit dem Wortlaut "keine Regression" ehrlich als "teilweise belegt" fuehren ist billiger als es schoenzurechnen; die offene Haelfte wurde sauber an v1.2 uebergeben
3. Werkzeuge, die Ausfaelle als Erfolge zaehlen (Lastwerkzeug, Stufe 16), entwerten ganze Messreihen; Zaehler immer gegen eine unabhaengige Quelle aufrechnen (Nextcloud-Protokoll)
4. CI-Beweise schlagen Box-Beweise, wo beides geht: der Upgrade-Beweis lief komplett in deploy-harp, die Box war nur noch fuer die zwei Werkzeug-Fixe noetig

### Cost Observations

- Modellmix: Executor/Planner/Researcher opus, Checker/Verifier sonnet (model_profile quality)
- AWS-Kosten des Milestones: ~3,83 USD Box-Laufzeit (31,05 h Phase 10 + 1,97 h Phase 11) + Snapshot ~2,9 USD/Monat laufend
- 4 Kalendertage fuer 37 Plaene; die teuerste Einzelposition war der 26h41min-Volllauf (detached, eine Nacht)

## Milestone: v1.2, Messbeleg und Ausbau

**Shipped:** 2026-09-21
**Phases:** 5 (12-16) | **Plans:** 63 | **Commits:** 317

### What Was Built

- Dateityp-Filter (sechs Typgruppen), Zeitraumfilter und Datums-Sortierung auf der Ergebnisseite: im Backend genau eine Occur.Must-Klausel, Sortierung als rein lexikalischer Modus (Score 0.0), in PHP ein readonly-Wertobjekt; Rechtegrenze in Zahl, Reihenfolge und Ort unveraendert
- Modell-Entladung im Leerlauf hinter TTL-Schalter (ab Werk aus): beide Speicherhalter zusammen, sechster Diagnosezustand "unloaded" dreisprachig, erste Suche nach Entladung antwortet lexikalisch unter der 1,5-s-Decke
- Eine bezahlte Box-Anfahrt lieferte alle offenen Messbelege (Wirkungsbeleg-Volllauf 19 h 20 min, vier Laststufen-Verdikte, Sprachfaelle, Wiederaufwaerm-Kosten in vier Auspraegungen) und vollzog dabei das Runbook zum ersten Mal
- 6 OCR-Sprachen (Positivliste von neun, Standard deu+eng+fra), stable35-Fenster-Entscheid am Stichtag vollzogen
- Store-Release 1.2.0 mit Ende-zu-Ende-Upgrade-Beweis 1.1.0 auf 1.2.0 in CI; Tag auf f827145 mit 7/7 gruenen Tag-Laeufen, Submission 2x HTTP 201

### What Worked

- Messgroessen VOR dem Bau festschreiben: MEM-02 wurde an "Rueckkehr zur Grundlast nach einem Indexlauf" gemessen statt an "Grundlast minus X", und ein Gate verbietet die bequemere Groesse im Quelltext, auch im Kommentar
- Fristgebundene Entscheide in die ERSTE Phase verankern, mit beiden Zweigen vorab fertig ausformuliert: der stable35-Entscheid war am Stichtag reiner Checklisten-Vollzug
- Owner-Deckel erneut eingehalten: 25,75 h / 2,98 USD verbraucht gegen freigegebene 46 h / 5,40 USD; die Anfahrt endete an Ablesestellen, nicht am Geld
- Vorbehalte, die mit dem Haken nicht verschwinden: jede Traceability-Zeile traegt ihren benannten Rest (z.B. Store-Rendering nicht nachgesehen, Haken haengt am zweiten Dispatch), nichts wurde stillschweigend rund gemacht
- Phase 16 mit 14 Plaenen in acht Wellen an einem Tag, weil jede Welle ihre Gates lokal gruen abschloss, bevor die naechste startete

### What Was Inefficient

- Die Token-Rotation vor der Einreichung feuerte doppelt, der erste Dispatch endete mit HTTP 401 (L-16-05); die Marke haette vor dem Setzen gegen die Schnittstelle geprueft werden muessen, was danach als Muster etabliert wurde (leerer Aufruf: 400 = gueltig, 401 = ueberholt)
- Der erste Fix des Flake-Stamms single-flight-zeit trug nicht (M-16-01); erst der zweite Fix ist unter Tag-Last gruen. Ein Flake-Fix ist erst belegt, wenn der Stamm unter echter Parallel-Last erneut gruen war
- Die Annahme, GitHub wende den paths-Filter auf Tag-Pushes an, stand in zwei Workflow-Kommentaren und ist falsch (L-16-04, mit zwei Laufnummern widerlegt); Kommentarfix wartet auf den naechsten Workflow-Plan
- Drei Debug-Sessions blieben ZUM ZWEITEN MAL formal offen, obwohl die Fixe laengst gemerged waren; erst der Milestone-Close hat sie gestempelt. Der Stempel gehoert an den Fix-Commit, nicht ans Milestone-Ende
- Die Sprachfall-Messung ohne Fremdbestand war auf der Box topologisch unmoeglich (der Korpus-Snapshot IST der Fremdbestand); die Nacherfuellung lief als Auflage A4 ueber den arm64-CI-Ast. Die Messfrage haette vor der Anfahrt gegen die Topologie geprueft werden koennen

### Patterns Established

- Messgroesse vor dem Bau festschreiben und die bequemere Groesse per Gate im Quelltext verbieten
- Abbild-Wechsel auf der Box per Digest statt ueber den wandernden :dev-Zeiger; der Baumhash entscheidet, nicht der Digest; --rm-data darf im Quelltext nicht ohne seine Zaehlung unmittelbar darueber stehen
- Zugangsmarken vor dem Setzen gegen die Schnittstelle pruefen (leerer Aufruf der Release-Route: 400 = gueltig, 401 = ueberholt)
- Fristgebundene Entscheide als eigener Plan in der ersten Phase, beide Zweige vorab ausformuliert
- Auflagen einer Abnahme im Wortlaut als Auftraege an die Folgephase notieren, nie als erledigt fuehren

### Key Lessons

1. Ein Haken in der Traceability-Tabelle darf einen Vorbehalt tragen, aber nie einen verstecken: die v1.2-Tabelle nennt bei vier Requirements den Rest, der mit dem Haken nicht verschwindet, und der Owner nahm genau deshalb ohne Rueckfragen ab
2. Sekundenketten mit externem Zustand (Token-Rotation, Store-Submission) brauchen eine Gegenprobe VOR der teuren Aktion, nicht danach
3. Eine Messfrage gehoert vor der Anfahrt gegen die Topologie geprueft: "ohne Fremdbestand messen" war auf einer Box, deren Korpus der Fremdbestand ist, keine Messung, sondern ein Widerspruch
4. Debug-Sessions beim Merge des Fixes auf resolved stempeln; das ist jetzt zweimal (v1.1 und v1.2) liegengeblieben und beide Male erst beim Close aufgefallen

### Cost Observations

- Modellmix: model_profile quality (Executor/Planner/Researcher opus, Checker/Verifier sonnet)
- AWS-Kosten des Milestones: 2,9831 USD Box-Laufzeit (25,75 h, eine Anfahrt) + Snapshot ~2,9 USD/Monat laufend (Owner-Entscheid: behalten)
- 8 Kalendertage fuer 63 Plaene (14.09. bis 21.09.); Phase 16 mit 14 Plaenen an einem Tag

---

## Milestone: v1.3, Sprachausbau

**Shipped:** 2026-09-27
**Phases:** 7 (17-23) | **Plans:** 69 | **Commits:** 475

### What Was Built

- Lexikalische Suche in vier neuen Sprachen (es/it/nl/pt): Analyseketten messend abgenommen, sechs Koerperfelder immer im Schema, Befuellung nach FINDLING_LANGUAGES, Werkseinstellung de,en unberuehrt
- Re-Analyse-Umbau (index/rebuild.py): Sprachwechsel ohne Download/OCR/Neu-Einbettung, wiederaufnahmefaehig, Platzpruefung vorab, atomarer Tausch; CI-Beweis in beide Richtungen (UPGRADE_FROM_TAG=v1.2.0, spanische Kette 0-0-1)
- Frageseite erst nach bewiesenem Umbauweg: Feldplan aus den gespeicherten Marken des Index, Boosts unterhalb body_en (Grenze 0,81 gemessen), Anti-Feature Spracherkennung als Quelltext-Waechter
- Fuenf neue UI-Kataloge (es/it/nl/pt_PT/pt_BR, je 202 Schluessel) plus Pluralschluessel-Fix der Bestandskataloge; niederlaendische Komposita via wdutch/OpenTaal mit eigener Digest-Marke
- Messanfahrt BL-F03: alle offenen v1.2-Zahlen plus Indexgroesse/Umbau-Wandzeit plus BL-F04-Basiszahlen aus einer Anfahrt; dismax auf Messbasis verworfen
- Release 1.3.0: Kaltstart-Fix (973 ms MIT Treffern statt 0), fastembed raus, gone-Reparatur-Migration, Grenzliste in Store-Text und Doku, Audit 0C/0H, Submission 2x HTTP 201, secure-phase SECURED 46/46

### What Worked

- Die Sicherheitsbedingung als Phasenreihenfolge (17 Schema-Entscheide, 18 Umbau bewiesen, 19 Frageseite erst danach): der Totalausfall-Pfad des Zwischenzustands war zu keinem Zeitpunkt erreichbar
- Owner-Tor als eigene erste Phase: alle acht Grundsatzentscheide schriftlich, bevor Code sie implizit traf; die Milestone-Richtung stand ab Tag eins
- Messend abnehmen statt uebernehmen: ascii_fold-Position je Sprache, Rangprobe-Grenze 0,81, Pluralregeln aus den Kerndateien gelesen; zwei Research-Widersprueche so aufgeloest statt geerbt
- Parametrisierung durch die zweite neue Sprache bewiesen (Gate-Diffs 39/55/56 Zufuegungen, 0 Loeschungen Logik)
- Ganze Phasen in einer Session per auto_advance-Kette (Phase 23: 9 Plaene, 7 Wellen, inkl. Owner-Stopps und Einreichung)
- Kostendeckel erneut gehalten (Plan 15,95 h / 2,83 USD gegen Deckel 24 h / 3,76 USD), Nachanfahrt 22-13 als benannte Nachfreigabe D-02 statt stiller Ueberziehung

### What Was Inefficient

- Eine gemeinsam genutzte Beweisdatei (info-citest.xml) wurde fuer eine Strecke geaendert und riss drei D-04-Zusicherungen einer anderen (Lauf 36072411846); Leser einer geteilten Datei werden gesucht (grep), nicht erinnert
- Die Kaltstartmessung der Anfahrt lieferte zuerst eine leere Antwort (kalt 0 Treffer): eine Latenzzahl ohne Trefferpflicht misst nichts; kostete die Nachanfahrt 22-13
- Zwei Phase-23-Tests saeten die Store-Datei mit 0644, der Strict-Opener verweigerte nur auf POSIX (lokal Windows gruen, CI rot); Regel: wer den Store direkt saet UND strict oeffnet, setzt die Datei vorher auf 0600
- phase.complete verfaelscht STATE.md-Frontmatter und laesst ROADMAP-Zusatznotizen stehen; in dieser Phase erneut von Hand nachgezogen (bekannter SDK-Schaden, dritter Vorfall)
- Debug-Sessions upgrade5/upgrade6 blieben ZUM DRITTEN MAL bis zum Milestone-Close offen, obwohl der bestaetigende deploy-harp-Lauf laengst gruen war

### Patterns Established

- Zwischenzustands-Risiken als Phasengrenze modellieren (Schema/Umbau getrennt von Query-Freischaltung), nicht als Task-Reihenfolge innerhalb einer Phase
- Ein CI-Sprachbeweis liest seine Erwartung aus dem Katalog, nicht aus der YAML; Abwesenheit des englischen Quellsatzes ist die eigentliche Zusicherung
- Migration je Minor-Sprung plus Reparaturlauf fuer Altschaeden im selben Upgrade (gone-Reparatur, D-04)
- Kaltstart-Messungen tragen Trefferpflicht (Einwort-Begriff, lexikalisch beantwortbar)
- Store-Saat in Tests: Datei vor dem Strict-Open auf 0600

### Key Lessons

1. Ein Fenster, in dem ein Zwischenzustand gefaehrlich ist, gehoert in die Phasenstruktur; die Reihenfolge 17-18-19 war der Grund, warum der riskanteste Pfad des Milestones nie erreichbar war
2. Wer eine gemeinsam genutzte Beweisdatei aendert, sucht ihre Leser mit grep statt sich zu erinnern; ein Lauf kann auf drei von vier Aesten gruen sein und trotzdem die tragende Zusage reissen
3. Eine Messzahl ohne Trefferpflicht (Kaltstart, Leerbegriff) ist keine Zahl; die Pflicht gehoert ins Messwerkzeug, nicht in die Auswertung
4. Debug-Sessions beim Merge des Fixes auf resolved stempeln; drittes Mal in Folge erst beim Close passiert, der Stempel gehoert an den Fix-Commit

### Cost Observations

- Modellmix: model_profile quality (Executor/Planner/Researcher opus, Checker/Verifier sonnet)
- AWS-Kosten: eine Anfahrt unter Deckel (Plan 15,95 h / 2,83 USD, Deckel 24 h / 3,76 USD) plus Nachanfahrt 22-13 (D-02, ~0,24 USD); Snapshot ~2,85 USD/Monat laufend (Behalten-Entscheid)
- 5 Kalendertage fuer 69 Plaene (23.09. bis 27.09.), 475 Commits; Phase 23 komplett in einer Session

---

## Milestone: v1.4, Leistungsprofile

**Shipped:** 2026-10-06
**Phases:** 6 | **Plans:** 78 | **Commits:** 651

### What Was Built

- Leistungsprofile als Opt-in-Anteilsformel (Sparsam bleibt Default, Wert fuer Wert gepinnt): N OCR-Slots mit Speicherwaechter, parallele Einbettungsspur, Modellwahl int8/fp32, Settings-Flaeche mit Vorab-Pruefung
- Abnahme-Anfahrt mit 18-Zellen-Matrix (ARM+x86) am gebauten Produkt, Kosten 34,64/59,43 USD, danach Vollabbau auf 0; Slotkosten 250 MiB per Owner-Wort, Vollindex-Term spaeter zur Laufzeit verdrahtet
- Alle fuenf #18-Fehlurteilsklassen geliefert (Sidecars, TIFF-Varianten inkl. Pillow-Upstream-Issue, JPEG-Deckel-Decode, OLE/CFB, Kurz-Downloads) plus Fehlerklasse je Datei und selbsttaetige Altbestands-Nachpruefung hinter dem Companion-Signal
- Upgrade-Strecke 1.3.2 auf 1.4.0 mit echter Saat in CI; Store-Release 1.4.0 (2x HTTP 201), sechs oeffentliche Antworten am Release-Tag

### What Worked

- Ein einzelnes, gut gefuehrtes Community-Issue (#18) als halber Release-Treiber: die gemeinsame Diagnose mit dem Melder lieferte Klassen, Zahlen und oeffentliche Zusagen, die die Phase praezise schnitten
- Checkpoint-Disziplin bei Pushes: jedes Owner-Wort einzeln, woertlich dokumentiert; ein Executor verweigerte zu Recht einen ungedeckten Nachpush (Lehre aus T-28-69 verankert)
- Live-Abnahme per echter Testdateien (CFB aus dem Test-Helfer, SampleFormat-3-TIFF) auf der Dev-Instanz statt gestellter Daten; der K6-Versionswaechter wurde dabei nebenbei live belegt
- Serielle src-Wellen gegen die Baumhash-Ratsche: 6 src-Plaene nacheinander, je mit eigener Messung, kein einziger Pin-Konflikt
- Plan-Checker fing vor der Ausfuehrung einen echten K6-Fehler (skipped-Rueckfall auf corrupt waere im PHP-Spiegel verloren gegangen)

### What Did Not Work / Lessons

- CI-Zusicherungen gegen Altversionen muessen am Altverhalten gemessen werden, nicht an Annahmen: drei rote Laeufe (Sprachmarke de,en statt leer; Schemamarke hebt sich nicht; eigener Auditbericht fiel durchs Docs-Gate) kamen alle aus dem Pruefgeruest, keiner aus dem Produkt
- Executoren, die nach dem letzten Fix die Vollsuite nicht erneut fahren, brauchen den Post-Merge-Vollauf als Netz (zweimal noetig gewesen)
- /tmp mit Windows-Python bleibt eine Falle (dritter Vorfall); explizite Pfade verwenden
- Der Store-Submission-Plan verlangte das Wort "einreichen", die Freigabefrage nannte aber nur die Sache; Wort-Formulierungen in Plaenen und Checkpoint-Fragen von Anfang an gleich ziehen

## Milestone: v1.5, Umsteiger-Release

**Shipped:** 2026-10-28 (1.5.0 eingereicht 2026-10-21)
**Phases:** 7 | **Plans:** 79 | **Commits:** 402

### What Was Built

- Tschechisch als siebte Suchsprache (Schema 3, cs ohne Stemmer, OCR-Option ces), Re-Analyse-Umbau in beide Richtungen in CI bewiesen
- Sechs neue Dateitypen in reinem Python (DOC via FIB/Clx, XLS mit CFB-Vorpruefung, EML mit Boundary-Vorzaehlung, ZIP mit Ebenen-Budget, HEIC/HEIF mit Speicherschaetzung) plus Nachholweg recheck_1_5_0
- Typ- und Ordnerfilter in der Unified Search ohne zweites Rechtemodell; Ausschlussmuster als geschlossene Sprache mit bitparallelem Matcher
- Dreisprachige Umstiegs-Seite vom fulltextsearch-Framework mit Admin-Banner; Aehnliche-Dokumente-Ansicht; granite-Messbericht mit Verdikt gegen den Wechsel
- Launch-Haertung mit deterministischem Angriffs-Korpus (64 Faelle, 7 Familien, blocked_malicious durch die ganze Kette), M-32-02-Karenz, Store-Release 1.5.0 (2x HTTP 201)

### What Worked

- Schema-Buendelung in Phase 30 (alle Marken-/Schemaaenderungen in EINEM Schritt) hielt: keine spaetere v1.5-Phase musste das Schema anfassen, der Umbau fiel genau einmal
- Der Angriffs-Korpus als xfail(strict)-Treppe: 36-07 baute die Faelle rot ein, 36-08/36-09 machten sie planweise gruen; kein Fall ging verloren
- Owner-Tore als Wortlaut-Plaene (33-WORTLAUT, 34-WORTLAUT, 36-WORTLAUT) vor dem Bau: alle Abnahmen liefen ohne Textkorrektur durch
- Messregel vor der Messung (Ordnerbudget, SIMILAR_CEILING, granite-Verdikt): kein nachtraegliches Zurechtbiegen der Schwellen
- Review-Verifier-Kette am Milestone-Ende fand und fixte zwei echte Warnings (amplification-Substring-Match, irrefuehrende Reconcile-Prosa) nach dem Release, vor dem Close

### What Did Not Work / Lessons

- Docker auf der Entwicklerbox haengt seit Ende Oktober komplett (docker run antwortet nie): 26 Audit-Tests der Phasen 33/34 laufen nur noch in CI; die Tests skippen nicht, weil der Daemon dem Version-Probe noch antwortet. Skip-Probe sollte einen echten Kurzlauf machen
- Volle Suite (6400+ Tests) unter RAM-Druck: zwei Laeufe vom Reaper gekillt, zwei Tests kippten unter Volllast und bestanden isoliert 5x; Last-Flakes von echten Fehlern zu trennen kostete einen eigenen Pruefgang
- Verifikation der mittleren Phasen (31-33) blieb bis zum Milestone-Close liegen (Status "verification pending" ueber Wochen); Phasen-Verifier direkt nach Phasenende fahren, nicht gesammelt am Schluss
- Die automatische Accomplishment-Extraktion des Milestone-CLI liefert Abweichungszeilen statt One-Linern; der MILESTONES.md-Eintrag muss weiterhin von Hand geschrieben werden

## Milestone: v1.6, Store-Sichtbarkeit und Betriebs-Feinschliff

**Shipped:** 2026-11-16 (1.6.0 eingereicht 2026-10-29, zuletzt 1.6.5; geschlossen 2026-11-21)
**Phases:** 7 | **Plans:** 63 | **Commits:** 468

### What Was Built

- Store-Sichtbarkeit ("Findling Search", discussion-Link, Cross-Promo-Satz) nach einer gebündelten Remote-Owner-Runde
- Zertifikatsrotation ohne Re-Register und ohne Container-Neustart (Tunnel-Wächter vor frpc, CI-Probe mit echter CA-Neuausstellung)
- Ausschluss-Anzeige, Dedup Weg C, Doku-Hygiene; Backup-Pause-Schalter mit Backup-Doku; PHP-Sicherheits-Gates mit dem Server-Router als Orakel
- Löschlauf unabhängig vom Quiet-Gate und Zählung pro Dokument über die Freigabe-Identität; sechs Store-Releases 1.6.0 bis 1.6.5

### What Worked

- Eine Remote-Owner-Runde mit Empfehlung je Punkt ("wie empfohlen") trug den ganzen Milestone-Start trotz Reise des Owners
- Verifikationslücke Phase 40 nicht weggeredet, sondern per Nachaudit geschlossen; die Befunde reisten mit 1.6.2
- Orakel statt Nachbildung: das Routen-Gate fragt den Reflector des Servers und fand dadurch Schreibweisen-Fälle
- Abnahmetest mit physischer Wahrheit (Inode auf dem Samba-Host) statt Speicher-IDs; Melder-Fälle (mbozem) direkt als Topologie nachgebaut

### What Did Not Work / Lessons

- Der Milestone wuchs nach dem Kernrelease 1.6.0 um drei Phasen und drei Nachtrags-Releases; ein Milestone-Schnitt direkt nach 1.6.0 wäre klarer gewesen
- 1.6.3 der Begleit-App brach das Update (#51, Migration nannte eine App-Klasse); Lehre: Migrationen nennen keine App-Klassen, CI-Job "Store update in one process"
- Phase 43 lief bis 29 Pläne mit abgelösten und gestrichenen Plänen; rc-Testbuilds an Melder brauchen eine feste Abbruchregel
- Kein Milestone-Audit; Nachweise liegen verstreut in Phasen-VERIFICATIONs, Nachaudit und Store-Belegen

## Milestone: v1.7, Findling 1.7.0

**Shipped:** 2026-11-26 (im Store bestätigt 2026-11-27; geschlossen 2026-11-27)
**Phases:** 2 | **Plans:** 37 | **Commits:** 240

### What Was Built

- PHP-Sicherheits-Gates (Psalm-Taint, php-cs-fixer, zizmor, actionlint) je mit Positivkontrolle, eingelöst aus Phase 42 Kriterium 3
- Ausschluss je externem Speicher mit freien Plätzen und Platzhalter-Hinweisen (#45); Traditional Chinese aus zwei Fork-PRs (#56, #57)
- Lesen unter dem Wasserzeichen als Besitzer ohne Umgehung einer Sperre, eigener Grund policy_blocked (#59)
- Abgleich ohne Bremse durch Nachzählung und lange Warteschlange, Rückfallsicherung gegen kreisende Dateien (#25); kurze Store-Texte

### What Worked

- Secure-phase VOR dem Tag als blockierender Checkpoint (E4), Release-Threats getrennt nach dem Tag nachgeprüft: kein Threat musste nach dem Release nachgebessert werden
- Eigene Freigabezeile je Schritt (Signatur, Tag, Store, Push, je Kommentar) machte die Belegkette lückenlos und jeden Schritt einzeln stoppbar
- Melder-Fälle zuerst auf echter Instanz nachgebaut (Wasserzeichen-Modi M1 bis M5, Live-Proben #25) statt gegen Annahmen zu fixen
- Der zweite Volltest nach den späten Fixes fand noch echte Befunde (V-45-10-07), bevor der Tag gesetzt war

### What Did Not Work / Lessons

- Phase 45 wuchs von 16 auf 27 Pläne, weil #59 und #25 (F1 bis F3) mitten im Release dazukamen; ein Schnitt nach dem Kernumfang hätte das Release früher gemacht
- CI läuft nur auf gepushten Köpfen: der Tag-Kopf war der CI-geprüfte Doku-Commit (22f98ef2), nicht der Code-Commit; Pläne sollten den Tag-Kopf von Anfang an so definieren
- F3 ("JPG-Schleife") wurde vorsorglich eingedämmt, die Melder-Logs zeigten später echten OCR-Rückstand; vor einer Eindämmung lohnt die Datenabfrage, auch wenn die Sicherung harmlos ist
- Wenig RAM auf der Entwicklerbox (Full-pytest und Docker gekillt) kostete Wiederholläufe; Docker strikt seriell bleibt Pflicht
## Milestone: v1.8, Findling 1.7.1

**Shipped:** 2026-11-28 (im Store bestätigt 2026-11-28; geschlossen 2026-11-28)
**Phases:** 1 | **Plans:** 12 | **Commits:** 82

### What Was Built

- Fünf kleine Fixes der Admin-Seite und der Unified Search (Hilfesatz, Enter, 320 px, Beispiele in Meldungen, #63) und zwei CI-Härtungen

### What Worked

- Der Release-Ablauf aus 1.7.0 (Vorprüfung Tag, getrennte Freigaben, Belegkette) ließ sich fast unverändert für ein Patch-Release nutzen
- Ein unabhängiger Security-Auditor fand zwei Beleglücken vor dem Tag; beide wurden mit echten Belegen geschlossen statt akzeptiert

### What Did Not Work / Lessons

- Freigabezeilen nachträglich mit geschätzter Uhrzeit eintragen erzeugt eine Beleglücke (T-46-18); Zeile immer vor der Aktion mit echter Zeit
- Store-API `apps.json` leitet mit 302 weiter: ohne `curl -L` kostet das zwei der drei erlaubten Abfragen; ExApps stehen in `appapi_apps.json`
- Nextcloud liefert `l10n/*.json` nicht per HTTP aus; Hash einer 404-Seite sah wie eine Abweichung aus
- Plan-Prüfungen gegen den echten Namen der Freigabezeilen testen (46-12 Task 1 suchte 46-00 statt 46-01)

## Milestone: v1.9, Findling 1.7.2

**Shipped:** 2026-12-10 (im Store bestätigt 10.12. 10:39 UTC; geschlossen 2026-12-10)
**Phases:** 1 | **Plans:** 23 | **Commits:** 163

### What Was Built

- Hotfix zu Issue #64: Abgleich je Mount-Wurzel (storage_id, root_id) über die neue Tabelle reconcile_mounts, Selbstheilung nach dem Update, Testaufbau mit 10 Team Folders auf einem Storage als CI-Strecke, 24-h-Dauerlauf mit Messbericht

### What Worked

- Das Melder-Tor (Testbuild 1.7.2-rc.1 beim Melder, Rückmeldung oder ausdrückliche Owner-Freigabe als Erfolgskriterium) verhinderte einen vorschnellen Store-Release; der am 09.12. begonnene Versionsschnitt von Hand wurde erkannt und vollständig zurückgenommen, 47-16 lief danach regulär
- Der Rückschnitt auf den Kern (E-47-12/14, eigenes Dokument 47-RUECKSCHNITT.md) hielt den Hotfix schmal: keine PHP-Migration, kein SCHEMA_VERSION-Sprung, Downgrade bleibt möglich
- Die harte Gültigkeitsregel des Messberichts stoppte 47-16 beim filelock-Bump, genau wie beabsichtigt: der Entscheid über Wiederholungslauf oder begründete Ausnahme lag beim Owner, nicht beim Ausführer
- Debug-Session ss64 (CI-Testaufbau) sauber bis zur Wurzel getrieben: beide Fehler lagen im Testaufbau (grep -q unter pipefail, sudo durch privates Home), keiner im Produkt

### What Did Not Work / Lessons

- Aus CHANGELOG Unreleased auf den Release-Umfang schließen ist falsch: 1.7.2 sah wie ein Zwei-Commit-Bugfix aus, war aber der laufende Milestone v1.9 mit 131 Commits; erst STATE.md und ROADMAP lesen, dann Empfehlungen geben
- Issues nie ohne Owner-Freigabe eröffnen, auch nicht im eigenen Repo (#74); Befunde gehören ins Backlog (BL-F05)
- Belegdokumente gegen die Quelle prüfen: vier Dokumente führten den PDF-Fix als "Issue #67", tatsächlich war es PR #75 und #67 ein Dependabot-PR
- deploy-harp liest einen fehlgeschlagenen HEAD an die Registry als "Tag existiert nicht" (am 10.12. war es eine DNS-Zeitüberschreitung, der Rerun war grün); Fehlerbehandlung trennen
- Ein Push auf einen Dependabot-Branch (PR #70, THIRD-PARTY.md-Reparatur) heißt, dass Dependabot ihn nicht mehr selbst aktualisiert

## Cross-Milestone Trends

### Process Evolution

| Milestone | Phases | Plans | Key Change |
|-----------|--------|-------|------------|
| v1.0 | 7 (1-6 + 06.1) | 103 | Launch-Haertungsphase 06.1 als Muster etabliert; Audit-Gate je Phase |
| v1.1 | 5 (7-11) | 37 | Erste Phase mit CONTEXT.md (discuss-phase); Checkpoint-Plaene mit Kostendeckel; Bestandsaufnahme vor Neubau |
| v1.2 | 5 (12-16) | 63 | Messgroessen vor dem Bau festgeschrieben (Gate gegen die bequemere Groesse); fristgebundener Entscheid in Phase 1 verankert; eine Anfahrt fuer alle Belege |
| v1.3 | 7 (17-23) | 69 | Sicherheitsbedingung als Phasenreihenfolge (17-18-19); Owner-Tor als eigene erste Phase; auto_advance-Ketten (ganze Phasen in einer Session); secure-phase je Milestone-Abschluss |
| v1.4 | 6 (24-29) | 78 | Community-Issue (#18) als Release-Treiber; Checkpoint-Woertlichkeit; serielle src-Wellen gegen die Baumhash-Ratsche |
| v1.5 | 7 (30-36) | 79 | Schema-Buendelung in der ersten Phase; Angriffs-Korpus als xfail(strict)-Treppe; Wortlaut-Plaene vor dem Bau; Review+Verifier nach Release, vor Close |
| v1.6 | 7 (37-43) | 63 | Remote-Owner-Runde mit Empfehlung je Punkt; Nachaudit bei Verifikationslücke; Orakel-Gates gegen den Server; Nachtrags-Releases ohne Phase |
| v1.7 | 2 (44-45) | 37 | secure-phase vor dem Tag, Release-Threats nach dem Tag; Freigabezeile je Schritt und je Kommentar; Melder-Fälle live nachgebaut |
| v1.8 | 1 (46) | 12 | Patch-Release im Muster von 1.7.0; unabhängiger Auditor vor dem Tag; Docker-Fenster nur für fehlende Belege |
| v1.9 | 1 (47) | 23 | Melder-Tor als Erfolgskriterium vor dem Store; Rückschnitt-Dokument friert den Umfang ein; Messbericht mit Gültigkeitsregel, die Abhängigkeits-Bumps bindet; handgemachter Versionsschnitt erkannt und zurückgenommen |

### Cumulative Quality

| Milestone | Tests | Bemerkung |
|-----------|-------|-----------|
| v1.0 | ~1.750 Python + PHP-Suite | 51.961 Docs auf Zielhardware, 0 failed |
| v1.1 | ~2.000 Python + 185 PHP | 52.111 Docs ohne OOM; 6 CI-Workflows inkl. Fremdinstallation + Upgrade |
| v1.2 | 2.491 Python + PHP-Suite | 7/7 Tag-Laeufe gruen; Entladung belegt (377,5 MB Rueckkehr zur Grundlast); Audit 0 CRIT / 0 HIGH |
| v1.3 | ~3.000 Python + PHP-Suite | 7/7 Tag-Laeufe gruen; Audit 0 CRIT / 0 HIGH; secure-phase SECURED 46/46; CI 6/6 inkl. HaRP |
| v1.4 | ~5.000 Python + 666 PHP | Audit 0 CRIT / 0 HIGH (F-29-01 vor Release gefixt); secure-phase 28 = 71/71, 29 = 65/65; Submission 2x HTTP 201 |
| v1.5 | 6.177 Python + 846 PHP | Audit 36: 0 CRIT/HIGH/MEDIUM; Code-Review 0 Critical; Verifier 5/5; 8 CI-Workflows gruen; Submission 2x HTTP 201 mit Gegenprobe |
| v1.6 | PHP-Suite 1197 Tests (Phase 43) + Python-Suite | Audit 40 0 CRIT/HIGH/MEDIUM plus Nachaudit; Verifier 41/42 passed; sieben Tag-Läufe grün bei 1.6.0 und 1.6.2; Store-Belege je Release in docs/store-listing.md |
| v1.7 | PHP-Suite + Python-Suite, neue PHP-Gates (Psalm-Taint 3 OCP, php-cs-fixer, zizmor, actionlint) | sieben CI-Gates grün auf dem Tag-Kopf; secure-phase 91 IDs threats_open 0; zweiter Volltest DE/EN/FR; Store-Belege in docs/store-listing.md |
| v1.8 | PHP-Suite + Python-Suite unverändert, Gates für Hilfesatz, Enter, 320 px und Kataloge | acht CI-Gates grün auf dem Tag-Kopf; secure-phase 29 IDs threats_open 0; Volltest DE/EN/FR; Store-Belege in docs/store-listing.md |
| v1.9 | neue CI-Strecken shared-storage-64 und Upgrade ab 1.7.1 mit gesätem #64-Zustand | elf grüne Läufe auf dem Tag-Kopf; secure-phase 52 IDs threats_open 0; Volltest DE/EN/FR; 24-h-Dauerlauf mit Positivkontrolle; Store-Belege in docs/store-listing.md |

### Top Lessons (Verified Across Milestones)

1. Die Haertungsphase jenseits des Happy Path findet in jedem Milestone echte Produktfehler, die die Testsuite nicht fand (v1.0: 06.1-Befunde; v1.1: stumme Suche nach Minor-Upgrade, Sprachfallback; v1.2: ueberholte Zugangsmarke, nicht tragender Flake-Fix)
2. Owner-Checkpoints mit hartem Deckel (Kosten, Wortlaute, Einreichung) verhindern teure Alleingaenge, ohne die Autonomie der Wellen zu bremsen
3. Beweis-Tests, deren Rot-Faehigkeit per Mutation belegt ist, sind die einzigen, deren Gruen etwas bedeutet
4. Debug-Sessions gehoeren beim Merge des Fixes auf resolved gestempelt, nicht beim Milestone-Close (in v1.1, v1.2 und v1.3 liegengeblieben)
5. Die Haertungsphase fand auch in v1.3 echte Produktfehler (Kaltstart-Leerantwort im Produktpfad, Reload-Bug F-23-01 seit Phase 14); das Muster traegt ueber vier Milestones
