# Phase 48: Wiederherstellung in Team Folders - Kontext

**Zusammengetragen:** 2026-12-23
**Status:** Bereit für die Planung
**Herkunft:** Kein discuss-phase mit Rückfragen (der Owner ist abwesend; Entscheidung der Hauptsitzung in Vertretung vom 23.12.2026, vom Owner zu bestätigen). Die Entscheidungen der Phase stehen schon in Phase 47 (47-VOLLTEST.md, 47-19-SUMMARY.md, 47-FREIGABEN.md), in STATE.md (Befund B-47-19-01), in REQUIREMENTS.md und in der freigegebenen Roadmap; sie sind hier zusammengetragen. Jede Zeile nennt ihre Quelle. Was keine Quelle hat, steht unten getrennt als Annahme mit Beleg.

<domain>
## Phase Boundary

Eine Datei oder ein Ordner, den ein Nutzer aus dem Papierkorb eines Team Folders wiederherstellt, ist nach dem nächsten Poller-Durchgang wieder auffindbar und nicht erst nach dem nächtlichen Abgleich. Der Weg ist ein Listener der Companion-App auf den abgekündigten Hook `post_restore`. Der gewöhnliche Papierkorb arbeitet dabei nicht doppelt, und eine Instanz, auf der der Hook fehlt, steht nicht schlechter da als mit 1.7.2. Dazu gehören die Probe als fester Teil der CI-Strecke shared-storage-64 und der Abschnitt in docs/reconcile.md.

Anforderungen: IDX-16, IDX-17, IDX-18, PRUEF-08, DOCS-05.

Nicht in dieser Phase: der Fehlerbericht an groupfolders (RUECK-03, Phase 49, nur Entwurfsdatei), der CHANGELOG-Eintrag (DOCS-03, Phase 51), jede Änderung an groupfolders oder am Server, jede Oberfläche.

</domain>

<decisions>
## Implementation Decisions

### Weg der Behebung (Owner)

- **D-01:** Die Behebung läuft über einen Listener auf den Hook `post_restore` (`\OCA\Files_Trashbin\Trashbin`, wiederhergestellter Pfad in `filePath`). Quelle: Owner-Entscheid vom 10.12.2026 in 47-FREIGABEN.md („1.7.2 wie geplant, Behebung in 1.8.0“, der Hook als Behebungsweg belegt); Befund B-47-19-01 in 47-VOLLTEST.md; Umfang 1.8.0 laut Owner-Entscheid vom 22.12.2026.
- **D-02:** Der Listener reiht dieselbe Arbeit ein wie der vorhandene Zweig für `NodeRestoredEvent` (`FileEventListener::queueRestore`): eine Datei als Inhaltsaufgabe, einen Ordner als Teilbaum-Job mit dem Ordner als Wurzel und `kind=content`. Quelle: IDX-16 in REQUIREMENTS.md; docs/reconcile.md, Abschnitt „Die Wiederherstellung aus dem Papierkorb“.
- **D-03:** Der gewöhnliche Papierkorb sendet Hook und Ereignis für dieselbe Wiederherstellung. Dass daraus weder eine zweite Zeile in der Warteschlange noch eine zweite Extraktion wird, ist an der Warteschlange und am Worker-Protokoll zu messen und nicht aus dem Konfliktzweig des QueueMapper zu folgern; Löschen und Wiederherstellen im gewöhnlichen Papierkorb wirkt weiter wie in 1.7.2 (Positivkontrolle). Quelle: IDX-17.
- **D-04:** Fehlt die Hook-Schnittstelle auf einer Instanz oder kommt der Hook nicht, startet die Companion-App fehlerfrei und verhält sich wie 1.7.2: die nächtliche Selbstheilung holt die Datei zurück. Geprüft gegen Nextcloud 33, 34 und 35 und mit abgeschalteter Papierkorb-App. Quelle: IDX-18.

### Sicherheit (Owner-Regel, höchste Priorität)

- **D-05:** Die Rechteprüfung der Suche wird durch die Wiederherstellung nie umgangen. Ein Nutzer ohne Recht auf den Team Folder findet die wiederhergestellte Datei nicht; diese Negativprobe ist Pflicht und einmal rot gesehen (Kontrolle der Kontrolle: derselbe Aufbau findet die Datei als Mitglied). Quelle: Erfolgskriterium 1 der Phase 48 in ROADMAP.md, bestätigt mit der Roadmap-Freigabe vom 23.12.2026 (Entscheidung der Hauptsitzung in Vertretung, vom Owner zu bestätigen); Owner-Regel „Security höchste Prio, offene Threats blockieren“.
- **D-06:** Der Hook liefert einen Pfad von außen. Der Listener behandelt ihn als nicht vertrauenswürdige Eingabe: er löst ihn über die Dateischicht von Nextcloud zu einem Knoten auf und stellt nur ein, was diese Auflösung ergibt; ein Pfad, der sich nicht auflösen lässt, führt zu keiner Arbeit und zu keinem Fehler beim Nutzer. Im Protokoll steht der Typ des Fehlers, nie der Pfad. Quelle: vorhandenes Muster im `catch` von `FileEventListener::handle` (nur der Klassenname wird geloggt); Owner-Regel Security.
- **D-07:** Jeder Plan trägt ein Bedrohungsmodell; offene Threats blockieren den Abschluss. Quelle: Owner-Regel; Dauerregel in STATE.md (secure-phase vor dem Tag).

### Nachweis (Owner-Regeln „nie Happy Path“ und „echte Messung“)

- **D-08:** Die Probe läuft mit echter groupfolders-App: am Stand 1.7.2 nachweislich rot (die wiederhergestellte Datei bleibt ohne Abgleich unauffindbar), am Kandidaten grün, gemessen als Nutzer über die Suchschnittstelle. Quelle: IDX-16; Erfolgskriterium 1.
- **D-09:** Der Zwischenzustand aus 47-19 gehört zur Probe: die Lösch-Zeile derselben Datei ist beim Wiederherstellen noch nicht verarbeitet, und am Ende ist die Datei trotzdem auffindbar und bleibt es, belegt mit Zeitstempeln aus dem Worker-Protokoll. Quelle: Erfolgskriterium 2, bestätigt mit der Roadmap-Freigabe vom 23.12.2026 (Entscheidung der Hauptsitzung in Vertretung, vom Owner zu bestätigen); 47-19-SUMMARY.md, Abschnitt „Ein Zwischenzustand“.
- **D-10:** Die Probe läuft dauerhaft in der CI-Strecke shared-storage-64 und nicht nur einmal von Hand; sie ist dort einmal rot gesehen, wird nicht übersprungen (kein skipif, das in CI schläft), und die Negativprobe ohne Recht gehört zur Strecke. Die Strecke stellt heute schon in T04 wieder her, wartet aber über einen Abgleich auf den Treffer und ist deshalb an 1.7.2 grün; die neue Probe darf den Abgleich nicht zu Hilfe nehmen. Quelle: PRUEF-08 (aufgenommen am 23.12.2026, Entscheidung der Hauptsitzung in Vertretung, vom Owner zu bestätigen); scripts/ci/shared_storage_64.sh, Phase `realchange`.
- **D-11:** Jede Kontrolle ist einmal rot gesehen, bevor ihr Grün zählt; keine Prüfung nur des guten Wegs. Quelle: Owner-Regel vom 29.11.2026 (oberste Regel).

### Doku

- **D-12:** docs/reconcile.md beschreibt im Abschnitt zur Wiederherstellung aus dem Papierkorb, was nach einer Wiederherstellung in einem Team Folder geschieht und was auf einer Instanz gilt, auf der der Hook fehlt; jede Angabe ist am Code oder an der Messung dieser Phase belegt. Quelle: DOCS-05 (aufgenommen am 23.12.2026, Entscheidung der Hauptsitzung in Vertretung, vom Owner zu bestätigen).

### Gates und Ablauf (Owner-Regeln)

- **D-13:** Jeder Commit, der etwas unter php/ ändert, zieht `PHP_TREE_HASH_TODAY` im selben Commit nach, und `PHP_FILES_TODAY`, wenn eine Datei hinzukommt; jede Änderung unter backend/src/findling zieht `PACKAGE_TREE_HASH_TODAY` nach. Quelle: Dauerregel in STATE.md; REL-15; Erfolgskriterium 7.
- **D-14:** Die PHP-Gates (Psalm mit Taint-Analyse gegen OCP 33, 34 und 35, php-cs-fixer, Routen-Attribut-Gate) und die Python-Gates (ruff-Vollregelsatz, pyright basic mit `PYRIGHT_PYTHON_FORCE_VERSION=latest`, vulture) sind lokal grün vor jedem Commit. Eine Ausnahme, die die abgekündigte Schnittstelle nötig macht, ist benannt und auf diese eine Stelle begrenzt, keine pauschale Unterdrückung. Quelle: IDX-18; Qualitätsgates in PROJECT.md.
- **D-15:** Kein Push, kein Merge, kein Workflow-Dispatch, kein Rerun und kein Kommentar ohne eigene Owner-Freigabe; jede Freigabe ist ein eigener Kontrollpunkt im Plan mit eigener Zeile in der Freigaben-Datei der Phase, unmittelbar vor der Ausführung. In nextcloud/*-Repos postet weder ein Agent noch die Hauptsitzung. Quelle: Freigabe-Granularität in 47-CONTEXT.md (Owner-Regel, bestätigt); Owner-Regeln vom 05.11. und 09.11.2026.
- **D-16:** Docker läuft nur, wenn kein anderer Strang es gerade benutzt, seriell und mit mindestens 4 GiB frei; das steht in jedem Plan, der Docker braucht, als Vorbedingung, und die Ausführung klärt es mit der Hauptsitzung. Ausführer arbeiten im eigenen Worktree. Quelle: Dauerregel in STATE.md; Vorgabe der Hauptsitzung vom 23.12.2026.
- **D-17 [informational]:** Commits als street1983nk ohne KI- und Session-Zeilen, englische Betreffzeilen in der Form des Repos, nie ein close/fix/resolve-Wort direkt vor einer Issue-Nummer. Quelle: Dauerregel in STATE.md.
- **D-18 [informational]:** Die Phase darf mit Phase 50 tauschen, sobald der Owner für die Sichtprüfung von PR #84 da ist; beide verschieben `PHP_TREE_HASH_TODAY`, die Konstante wird dann auf dem jeweils letzten Stand berechnet. Quelle: Roadmap-Freigabe vom 23.12.2026.

### Upstream (Zusatzauftrag des Owners vom 23.12.2026: „Bevor wir den Fehlerbericht senden, prüfe die Sache genau, bevor wir vermuten“)

- **D-19:** Die Ausführung dieser Phase misst das Verhalten an aktuellen Versionen (das neueste groupfolders je Nextcloud 33, 34 und 35) und hält es so fest, dass es ohne Findling nachvollziehbar ist: welches Signal bei einer Wiederherstellung im Team Folder kommt und welches nicht, mit Version und Zeitpunkt. Diese Messung ist neben der Upstream-Prüfung die zweite Vorbedingung für den Entwurf zu RUECK-03 (Phase 49): erst messen, dann Entwurf. Quelle: Zusatzauftrag des Owners vom 23.12.2026; RUECK-03 in REQUIREMENTS.md.
- **D-20 [informational]:** Die Upstream-Prüfung selbst steht in `48-UPSTREAM-PRUEFUNG.md` (Teil der Forschung dieser Phase, nur aus Primärquellen mit Repo, Tag oder Commit, Datei, Zeile und wörtlichem Zitat). Ergibt sie, dass der Hook im Team-Folder-Weg gar nicht kommt oder dass ein neueres groupfolders das Ereignis schon sendet, ändert das den Zuschnitt der Phase: dann hält die Planung an und berichtet zuerst. Der Satz aus 47-19 „streng genommen ist das ein Fehler dort“ ist eine Wertung und kein Beleg; er gilt nicht als entschieden. Quelle: Zusatzauftrag des Owners vom 23.12.2026.

### Annahmen (selbst getroffen, mit Beleg; die Forschung bestätigt oder widerlegt sie)

- **A-01:** Die Änderung liegt allein in der Companion-App (php/); Backend, Protokoll, Schema und Kataloge bleiben unverändert, es gibt keine neue Route und keine Migration. Beleg: der Zweig für `NodeRestoredEvent` in `php/lib/Listener/FileEventListener.php` stellt schon heute über `queueRestore` und den `QueueService` ein, und 47-VOLLTEST.md hält fest, dass der Container die eingereihte Inhaltsaufgabe verarbeitet (`claimed=1 indexed=1`). Widerlegt die Forschung das, gilt die Forschung.
- **A-02:** Es braucht keine Oberfläche und keinen neuen Katalogtext; deshalb kein UI-SPEC. Beleg: die Anforderungen nennen kein sichtbares Element, die Wirkung zeigt sich in der vorhandenen Suche.
- **A-03:** Die Probe am Stand 1.7.2 lässt sich wie in Phase 47 über den Release-Stand der Companion-App fahren (Vorbild: Job `upgrade-from-1-7-1` in .github/workflows/shared-storage-64.yml und scripts/ci/upgrade_64_from_1_7_1.sh). Beleg: `php/lib` war zwischen v1.7.1 und v1.7.2 unverändert (47-VOLLTEST.md), der Fehler steckt also in beiden Ständen gleich.
- **A-04:** Die drei Paarungen sind Nextcloud 33 mit groupfolders 21, 34 mit 22 und 35 mit 23. Beleg: Kopfkommentar von .github/workflows/shared-storage-64.yml („groupfolders 21 to 23“, „Nextcloud 35.0.3, groupfolders 23.0.2“) und 47-VOLLTEST.md („groupfolders 22.0.8 auf Nextcloud 34.0.3“). Die genauen Fundstellen des Hooks je Version liefert die Forschung aus dem Quelltext.

### Claude's Discretion

- Ob der Listener in `FileEventListener` wohnt oder in einer eigenen Klasse, und wie die Registrierung in `Application.php` aussieht.
- Wie die App erkennt, ob die Hook-Schnittstelle vorhanden ist (die Forschung nennt die belegbaren Wege).
- Zuschnitt und Reihenfolge der Pläne, solange Rot vor Grün steht und die Owner-Kontrollpunkte eigene Schritte sind.

</decisions>

<specifics>
## Specific Ideas

- Gemessen am 10.12.2026 in der gemeinsamen Abnahme (47-VOLLTEST.md): gelöscht 07:28:51, wiederhergestellt 07:29:36, die Lösch-Zeile verarbeitet 07:30:02. In diesen gut zwanzig Sekunden stand der Treffer scheinbar wieder da, weil die Suche ihre Treffer gegen den Dateibaum filtert, solange das Dokument im Index steht; danach blieb er weg. Die Probe muss diesen Fall treffen und darf sich von dem kurzen Scheintreffer nicht täuschen lassen.
- Die Selbstheilung von 1.7.2 läuft in der Stunde 2 UTC (`RECONCILE_HOUR = 2`) und höchstens einmal je 24 Stunden (`RECONCILE_MIN_INTERVAL_HOURS = 24`). Das ist die Rückfallebene, die D-04 meint, und die Probe darf sie nicht versehentlich auslösen.
- Der gewöhnliche Papierkorb sendet den Hook in `files_trashbin/lib/Trashbin.php` (Zeile 603 am gemessenen Stand) und zusätzlich das Ereignis (Zeile 607).

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Befund und Entscheid
- `.planning/phases/47-findling-1-7-2/47-VOLLTEST.md`: Abschnitt „Befunde“, Zeile B-47-19-01 (Ursache bis zum Quelltext, gemessene Zeiten), Abschnitt „Owner-Abnahme“
- `.planning/phases/47-findling-1-7-2/47-19-SUMMARY.md`: „B-47-19-01, zu Ende geklärt“ und „Ein Zwischenzustand, der fast in die Irre geführt hätte“
- `.planning/phases/47-findling-1-7-2/47-FREIGABEN.md`: Zeile „Entscheid Befund B-47-19-01 47-19“ (Owner-Entscheid vom 10.12.2026) und das Format der Freigabezeilen
- `.planning/REQUIREMENTS.md`: IDX-16, IDX-17, IDX-18, PRUEF-08, DOCS-05
- `.planning/ROADMAP.md`: Phase 48 mit sieben Erfolgskriterien
- `.planning/phases/48-wiederherstellung-in-team-folders/48-UPSTREAM-PRUEFUNG.md`: was am Quelltext von groupfolders und Server je Version belegt ist, was schon upstream gemeldet ist, und das Urteil (entsteht in der Forschung dieser Phase)

### Code der Companion-App
- `php/lib/AppInfo/Application.php`: Registrierung der Datei-Ereignisse (um Zeile 70 bis 88), mit dem Kommentar zu Ereignisklassen einer abgeschalteten App
- `php/lib/Listener/FileEventListener.php`: `handle`, der Zweig für `NodeRestoredEvent`, `queueRestore`, `expandFolder`, `queue`
- `php/lib/Db/QueueMapper.php`: `enqueue` und der ausgeschriebene Konfliktzweig

### Prüfstrecke und Gates
- `.github/workflows/shared-storage-64.yml` und `scripts/ci/shared_storage_64.sh` (Phase `realchange`: Löschen und Wiederherstellen in T04), `scripts/ci/groupfolders_root_jail.php`, `scripts/ci/upgrade_64_from_1_7_1.sh`
- `scripts/ci/psalm_taint_gate.sh`, `scripts/ci/php_cs_gate.sh`, `php/tests/RouteSecurity/`
- `backend/tests/test_measurement_scripts.py`: `PHP_TREE_HASH_TODAY`, `PHP_FILES_TODAY`, `PACKAGE_TREE_HASH_TODAY`

### Doku
- `docs/reconcile.md`: Abschnitt „Die Wiederherstellung aus dem Papierkorb: was sofort passiert“

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `FileEventListener::queueRestore(Node $node)`: stellt eine Datei als Inhaltsaufgabe ein und plant für einen Ordner den Teilbaum-Job; genau die Arbeit, die der Hook auslösen soll
- `QueueMapper::enqueue`: idempotent über die Datei-ID, mit ausgeschriebenem Konfliktzweig; trägt die doppelte Auslösung, was D-03 trotzdem messen lässt
- Die CI-Strecke shared-storage-64: zehn Team Folders auf einem Storage, zwei Mitglieder, Hilfen `dav`, `hits`, `diag`, `one_round`, `wait_found`

### Established Patterns
- Ereignisklassen einer womöglich abgeschalteten App werden als Zeichenkette registriert, ohne die Klasse zu laden (Kommentar in `Application.php`)
- Fehler in einem Listener erreichen den Nutzer nie; geloggt wird der Klassenname der Ausnahme, nie ein Pfad
- Rot vor Grün: jede Strecke hat einen Lauf am alten Stand als Positivkontrolle (Phase 47, `EXPECT`-Schalter der Strecke)

### Integration Points
- `Application::register` beziehungsweise `boot` für die Anmeldung am Hook
- `FileEventListener` für die Arbeit selbst
- `scripts/ci/shared_storage_64.sh` für die dauerhafte Probe

</code_context>

<deferred>
## Deferred Ideas

- Fehlerbericht an groupfolders, dass die Wiederherstellung kein `NodeRestoredEvent` auslöst: RUECK-03 in Phase 49, nur als Entwurfsdatei; den Bericht sendet allein der Owner
- CHANGELOG-Eintrag zur Wiederherstellung in EN, DE und FR: DOCS-03 in Phase 51
- Nachbesserung am Wartebudget von `shared_storage_64.sh` (zählt Aufrufe statt Job-Ausführungen): bleibt unter Future Requirements, solange PRUEF-08 sie nicht braucht

</deferred>

---

*Phase: 48-wiederherstellung-in-team-folders*
*Context gathered: 2026-12-23*
