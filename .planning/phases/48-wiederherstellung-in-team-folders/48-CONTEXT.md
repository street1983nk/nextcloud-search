# Phase 48: Wiederherstellung in Team Folders - Kontext

**Zusammengetragen:** 2026-12-23, nach dem Entscheid für Weg B am selben Tag neu gefasst
**Status:** Bereit für die Planung
**Herkunft:** Kein discuss-phase mit Rückfragen (der Owner ist abwesend). Die Entscheidungen stammen aus Phase 47 (47-VOLLTEST.md, 47-19-SUMMARY.md, 47-FREIGABEN.md), aus STATE.md, REQUIREMENTS.md und der Roadmap, aus der Forschung dieser Phase (48-UPSTREAM-PRUEFUNG.md, 48-RESEARCH.md) und aus zwei Entscheiden vom 23.12.2026. Jede Zeile nennt ihre Quelle. „Owner“ heißt vom Owner entschieden; „Hauptsitzung in Vertretung“ heißt Entscheidung der Hauptsitzung in Vertretung, vom Owner zu bestätigen. Was keine Quelle hat, steht getrennt als Annahme mit Beleg.

<domain>
## Phase Boundary

Eine Datei oder ein Ordner, den ein Nutzer aus dem Papierkorb wiederherstellt, ist nach dem nächsten Poller-Durchgang wieder auffindbar, auch wenn der Lösch-Auftrag derselben Datei beim Wiederherstellen noch in der Warteschlange wartet (Befund F-1 aus 48-RESEARCH.md). Das gilt im gewöhnlichen Papierkorb und im Team Folder, dort mit einem groupfolders, das das Ereignis der Wiederherstellung sendet. Mit dem heute veröffentlichten groupfolders verhält sich die App wie 1.7.2, und die Doku sagt das ehrlich. Dazu gehören die Probe als fester Teil der CI, der Abschnitt in docs/reconcile.md und eine Notiz statt eines Fehlerberichts.

Anforderungen: IDX-16, IDX-17, IDX-18, IDX-19, PRUEF-08, DOCS-05, RUECK-03.

Nicht in dieser Phase: ein Listener auf den abgekündigten Hook `post_restore` (Weg A, verworfen), ein Fehlerbericht an groupfolders, der CHANGELOG-Eintrag (DOCS-03, Phase 51), jede Änderung an groupfolders oder am Server, jede Oberfläche, jede Änderung am Container, solange die Forschung recht behält.

</domain>

<decisions>
## Implementation Decisions

### Weg (Owner)

- **D-01:** Weg B. Es gibt keinen Listener auf den abgekündigten Hook `post_restore` und keinen Aufruf von `connectHook`. Das Ereignis der Wiederherstellung in Team Folders kommt über groupfolders selbst, sobald dessen nächstes Release die Backports enthält; die Companion-App hört auf `NodeRestoredEvent` schon (`php/lib/AppInfo/Application.php`, Zeile 85). Quelle: Owner-Entscheid vom 23.12.2026 („Ok Go Empfehlung“ zur Empfehlung Weg B); 48-UPSTREAM-PRUEFUNG.md, Abschnitte „Folgen für Phase 48“ und „Urteil“. Der frühere Entscheid vom 10.12.2026 (Behebung in 1.8.0 über den Hook, 47-FREIGABEN.md) ist damit im Weg ersetzt, im Ziel nicht.
- **D-02:** Kern der Phase ist F-1: ein wartender Lösch-Auftrag darf eine Wiederherstellung nicht verschlucken. Heute gewinnt `delete` (`KIND_RANK` in `php/lib/Db/QueueMapper.php`: delete Rang 3, content Rang 2, „delete absorbs everything“), der Worker schreibt den Grabstein, und die Datei bleibt bis zum nächtlichen Abgleich verloren. Nach der Phase gewinnt die Wiederherstellung, und zwar nur sie: für Abgleich, Ausschluss und echtes Löschen gilt die bisherige Rangfolge unverändert weiter. Quelle: Owner-Entscheid vom 23.12.2026 (Weg B, Kern F-1); 48-RESEARCH.md, Abschnitt „F-1“.
- **D-03:** F-1 gilt für jeden Papierkorb, auch für den gewöhnlichen: die Verbesserung soll gelten. Dort gibt es keinen Rückschritt gegenüber 1.7.2, und der Zwischenzustand ist auch dort behoben. Eine Wiederherstellung erzeugt weder eine zweite Zeile in der Warteschlange noch eine zweite Extraktion derselben Datei; das wird an Warteschlange und Worker gemessen und nicht aus dem Code gefolgert. Quelle: Entscheidung der Hauptsitzung in Vertretung vom 23.12.2026, vom Owner zu bestätigen; IDX-17.
- **D-04:** Mit dem heute veröffentlichten groupfolders (21.0.17, 22.0.8, 23.0.3: nur der Hook, kein Ereignis) verhält sich der Kandidat bei einer Wiederherstellung im Team Folder wie 1.7.2: die Datei kommt mit dem nächtlichen Abgleich zurück. Das wird gemessen und als Grenze festgehalten. Die Companion-App startet fehlerfrei auf Nextcloud 33, 34 und 35 und mit abgeschalteter Papierkorb-App, und ein Wächter hält fest, dass unter php/ kein `connectHook` steht. Quelle: Entscheidung der Hauptsitzung in Vertretung vom 23.12.2026, vom Owner zu bestätigen; IDX-18. [Präzisiert bei der Planung am 23.12.2026: eine Lage ist am Kandidaten besser als in 1.7.2. Wartet beim Wiederherstellen eines Ordners der Lösch-Teilbaum noch als Job, verwirft er sich an dem lebenden Ordner (48-03), und die Dateien waren nie weg, auch ohne Ereignis. Sie hängt am Zeitpunkt des Cron-Laufs und ist deshalb keine Zusage; Zelle team-folder-job in 48-05. Vom Owner zu bestätigen.]
- **D-05:** Ordner: wird ein Ordner wiederhergestellt, während Lösch-Aufträge für seine Nachkommen oder ein noch nicht gelaufener Lösch-Teilbaum-Auftrag desselben Ordners warten, werden diese mitbehandelt und nicht als Restrisiko liegen gelassen, sofern es dafür einen Weg gibt, der die Sicherheitsaussagen hält (Rechteprüfung der Suche unberührt, Mount-Allowlist, Ausschlüsse, Größe). Findet die Planung keinen sauberen Weg, wird es als benanntes Restrisiko mit eigenem Test für das heutige Verhalten geführt und der Hauptsitzung gemeldet. Quelle: Entscheidung der Hauptsitzung in Vertretung vom 23.12.2026, vom Owner zu bestätigen; IDX-19.

### Reihenfolge (Hauptsitzung in Vertretung)

- **D-06:** F-1 ist bisher Codelesung. Der erste Plan der Phase stellt den Fall nach, bevor irgendetwas geändert wird: am Stand 1.7.2, im gewöhnlichen Papierkorb, die Warteschlange zwischen Löschen und Wiederherstellen NICHT geleert; erwartet ist rot (die Datei bleibt verloren, an der Warteschlange steht die Zeile als `delete`). Erst danach kommt die Behebung. Trägt die Messung die Lesung nicht, hält die Ausführung an und meldet es; das ist ein eigener Kontrollpunkt. Quelle: Entscheidung der Hauptsitzung in Vertretung vom 23.12.2026, vom Owner zu bestätigen.

### Sicherheit (Owner-Regel, höchste Priorität)

- **D-07:** Die Rechteprüfung der Suche wird durch die Wiederherstellung nie umgangen. Ein Nutzer ohne Recht auf den Team Folder findet die wiederhergestellte Datei nicht; diese Negativprobe ist Pflicht, und sie hat ihre eigene Positivkontrolle (derselbe Nutzer findet seine eigene Datei, das Mitglied findet die wiederhergestellte). Quelle: Erfolgskriterium 2 der Phase 48; Owner-Regel „Security höchste Prio, offene Threats blockieren“.
- **D-08:** Die Wiederherstellung hebt einen wartenden Lösch-Auftrag nur für einen Knoten, den die Dateischicht von Nextcloud als lebend aufgelöst hat (das Ziel des Ereignisses), und sie durchläuft dieselben Wächter wie jede andere Einreihung: Mount-Allowlist, Ausschlüsse, Größengrenze. Ein Ziel, das sich nicht auflösen lässt (`NonExistingFile`, `NonExistingFolder`), führt zu keiner Arbeit und zu keinem Fehler beim Nutzer. Im Protokoll steht der Typ des Fehlers, nie ein Pfad. Quelle: 48-RESEARCH.md, Abschnitte „F-1“ und „Das Ziel des groupfolders-Ereignisses“; vorhandenes Muster im `catch` von `FileEventListener::handle`.
- **D-09:** Jeder Plan trägt ein Bedrohungsmodell; offene Threats blockieren den Abschluss. Quelle: Owner-Regel; Dauerregel in STATE.md.

### Nachweis (Owner-Regeln „nie Happy Path“ und „echte Messung“)

- **D-10:** Die Probe im Team Folder läuft mit echter groupfolders-App an einem festen Commit der Zweigköpfe, die das Ereignis senden (stable33 `ee4447ac`, stable34 `df8b7e9a`, stable35 `ae94cacc`): ein Mitglied findet die wiederhergestellte Datei nach dem nächsten Poller-Durchgang über die Suchschnittstelle, ohne Abgleich. Der Zwischenzustand mit wartendem Lösch-Auftrag ist an 1.7.2 rot und am Kandidaten grün. Quelle: Entscheidung der Hauptsitzung in Vertretung vom 23.12.2026, vom Owner zu bestätigen; IDX-16.
- **D-11:** Der Zwischenzustand aus 47-19 wird mit Zeitpunkten aus dem Worker belegt und zweimal mit Abstand beurteilt, erst nachdem die Zeile aus der Warteschlange verschwunden ist: in dieser Lage zeigt die Suche kurz einen Scheintreffer, der nicht als Grün zählen darf. Quelle: 47-19-SUMMARY.md, Abschnitt „Ein Zwischenzustand“; 48-RESEARCH.md, Abschnitt „Die Probe“.
- **D-12:** Die Probe läuft dauerhaft in der CI und nicht nur einmal von Hand. Sie nagelt die groupfolders-Version fest (Zweigkopf per Commit für den Stand mit Ereignis, festes Release für den Stand ohne), damit die Rot-Kontrolle nicht mit dem nächsten Release von selbst grün wird; sie ist nicht überspringbar (kein skipif, das in CI schläft, dazu ein Wächter). Nextcloud 33, 34 und 35 sind abgedeckt; stable34 kommt als leichter eigener Auftrag dazu, wenn die schwere Strecke shared-storage-64 dadurch nicht länger wird. Quelle: PRUEF-08; Entscheidung der Hauptsitzung in Vertretung vom 23.12.2026, vom Owner zu bestätigen.
- **D-13:** Jede Kontrolle ist einmal rot gesehen, bevor ihr Grün zählt; keine Prüfung nur des guten Wegs. Quelle: Owner-Regel vom 29.11.2026 (oberste Regel).
- **D-14:** Die Ausführung hält fest, welches Signal welche groupfolders-Version bei einer Wiederherstellung sendet, so dass es ohne Findling nachvollziehbar ist (Version, Fundstelle im installierten Quelltext, Zeitpunkt). Das fließt in die Notiz zu RUECK-03 und in die Doku. Quelle: Zusatzauftrag des Owners vom 23.12.2026 („Bevor wir den Fehlerbericht senden, prüfe die Sache genau, bevor wir vermuten“).

### Doku und Notiz

- **D-15:** docs/reconcile.md sagt Betreibern ehrlich und mit Versionsangabe, was gilt: mit einem groupfolders, das das Ereignis sendet, nach dem nächsten Durchgang; mit 21.0.17, 22.0.8 und 23.0.3 erst nach dem nächtlichen Abgleich. Dazu der Zwischenzustand und der Ordnerfall. Jede Angabe ist am Code oder an der Messung dieser Phase belegt. Quelle: DOCS-05; Entscheidung der Hauptsitzung in Vertretung vom 23.12.2026, vom Owner zu bestätigen.
- **D-16:** Zu groupfolders entsteht kein Fehlerbericht: groupfolders #5218 ist gemeldet und behoben, ein eigener Bericht wäre ein Duplikat. Im Planungsordner dieser Phase liegt stattdessen eine kurze Notiz mit den Fundstellen aus 48-UPSTREAM-PRUEFUNG.md und dem Ergebnis der Messung. Quelle: Owner-Entscheid vom 23.12.2026 (Weg B); RUECK-03.

### Gates und Ablauf (Owner-Regeln)

- **D-17:** Jeder Commit, der etwas unter php/ ändert, zieht `PHP_TREE_HASH_TODAY` im selben Commit nach, und `PHP_FILES_TODAY`, wenn eine Datei hinzukommt; jede Änderung unter backend/src/findling zieht `PACKAGE_TREE_HASH_TODAY` nach. Die Konstante wird auf dem Stand berechnet, auf dem der Ausführer arbeitet, nie aus dem Plan übernommen. Quelle: Dauerregel in STATE.md; REL-15.
- **D-18:** Die PHP-Gates (Psalm mit Taint-Analyse gegen OCP 33, 34 und 35, php-cs-fixer, Routen-Attribut-Gate) und die Python-Gates (ruff-Vollregelsatz, pyright basic mit `PYRIGHT_PYTHON_FORCE_VERSION=latest`, vulture) sind lokal grün vor jedem Commit. Kein `@psalm-suppress`. Quelle: Qualitätsgates in PROJECT.md; 48-RESEARCH.md, Abschnitt „Gates“.
- **D-19:** Kein Push, kein Merge, kein Workflow-Dispatch, kein Rerun und kein Kommentar ohne eigene Owner-Freigabe; jede Freigabe ist ein eigener Kontrollpunkt im Plan mit eigener Zeile in der Freigaben-Datei der Phase, unmittelbar vor der Ausführung. In nextcloud/*-Repos postet weder ein Agent noch die Hauptsitzung. Quelle: Freigabe-Granularität in 47-CONTEXT.md (Owner-Regel, bestätigt).
- **D-20:** Docker läuft nur, wenn kein anderer Strang es gerade benutzt, seriell und mit mindestens 4 GiB frei; das steht in jedem Plan, der Docker braucht, als Vorbedingung, und die Ausführung klärt es mit der Hauptsitzung. Ausführer arbeiten im eigenen Worktree. Quelle: Dauerregel in STATE.md; Vorgabe der Hauptsitzung vom 23.12.2026.
- **D-21 [informational]:** Commits als street1983nk ohne KI- und Session-Zeilen, englische Betreffzeilen in der Form des Repos, nie ein close/fix/resolve-Wort direkt vor einer Issue-Nummer. Quelle: Dauerregel in STATE.md.
- **D-22 [informational]:** Ob groupfolders die Backports veröffentlicht hat, prüft das Release-Tor der Phase 51 vor dem Tag; ist es dann nicht veröffentlicht, bekommt der Owner die Frage nach der Brücke über den Hook (Weg A) erneut vorgelegt. Quelle: Entscheidung der Hauptsitzung in Vertretung vom 23.12.2026, vom Owner zu bestätigen; REL-16.
- **D-23 [informational]:** Die lokale Instanz `findling-harp-nextcloud` steht seit dem 23.12.2026 auf Findling 1.7.2 und groupfolders 22.0.8, also auf dem Stand mit dem alten Verhalten (nur Hook); sie ist für die Messung zu D-04 und D-06 brauchbar. Docker war am 23.12.2026 laut Hauptsitzung wieder frei; D-20 gilt trotzdem vor jedem Lauf. Quelle: Hinweis der Hauptsitzung vom 23.12.2026.

### Annahmen (aus der Forschung, noch nicht gemessen; die Ausführung bestätigt oder widerlegt sie)

- **A-01:** Die Behebung von F-1 liegt allein in php/ (QueueMapper, QueueService, FileEventListener, SubtreeExpandJob); der Container, das Protokoll, das Schema und die Kataloge bleiben unverändert. Beleg: 48-RESEARCH.md, Abschnitt „F-1“ (Codelesung von poller.py und repo.py). D-06 prüft die Lesung zuerst.
- **A-02:** Es braucht keine Oberfläche und keinen neuen Katalogtext; deshalb kein UI-SPEC. Beleg: die Anforderungen nennen kein sichtbares Element.
- **A-03:** groupfolders lässt sich in der CI vom Zweigkopf per festem Commit installieren, ohne gebautes Frontend, weil die Strecke nur occ und WebDAV nutzt. Beleg: 48-RESEARCH.md, Abschnitt „groupfolders vom Branch-Kopf installieren“ (Dateien gelesen, Verhalten ohne Bau nicht geprüft). Der erste CI-Lauf belegt oder widerlegt es; der Plan nennt, was dann gilt.
- **A-04:** Die Release-Stände 21.0.17, 22.0.8 und 23.0.3 lassen sich als feste Pakete beziehen. Beleg: Muster in der Action `setup-test-nc`; für genau diese drei Versionen nicht geprüft.
- **A-05:** Der Rotlauf an 1.7.2 lässt sich über `findling_ref=v1.7.2` fahren. Beleg: 48-RESEARCH.md, Abschnitt „Rotlauf“ (`git diff v1.7.1 v1.7.2 -- php/lib` leer, seither keine Änderung an den betroffenen Stellen).

### Claude's Discretion

- Der Mechanismus der Behebung von F-1 (die Forschung empfiehlt eine eigene Einreihung für Wiederherstellungen, die eine wartende `delete`-Zeile auf `content` hebt und `storage_id` und `root_id` setzt, während `KIND_RANK` und `enqueue()` bleiben), solange D-02, D-03 und D-08 gelten.
- Der Weg für D-05 und ob es dafür einen sauberen gibt.
- Zuschnitt und Reihenfolge der Pläne, solange D-06 zuerst steht, Rot vor Grün steht und die Owner-Kontrollpunkte eigene Schritte sind.
- Ob die Probe eine neue Phase in `scripts/ci/shared_storage_64.sh` wird, ein eigenes Skript oder beides, und wie der leichte Auftrag für 33, 34 und 35 aussieht.

</decisions>

<specifics>
## Specific Ideas

- Gemessen am 10.12.2026 (47-VOLLTEST.md): gelöscht 07:28:51, wiederhergestellt 07:29:36, die Lösch-Zeile verarbeitet 07:30:02. In diesen gut zwanzig Sekunden stand der Treffer scheinbar wieder da, danach blieb er weg.
- Die Selbstheilung läuft in der Stunde 2 UTC (`RECONCILE_HOUR = 2`) und höchstens einmal je 24 Stunden (`RECONCILE_MIN_INTERVAL_HOURS = 24`). Das ist die Rückfallebene aus D-04, und die Probe darf sie nicht versehentlich auslösen, wo sie den Weg ohne Abgleich belegen soll.
- Die Tabelle „Erwartungen je Kombination“ in 48-RESEARCH.md ist die Hypothese, die die Probe bestätigen oder widerlegen soll (Zeilen für v1.7.2 und Kandidat B, je mit Release und Zweigkopf von groupfolders).
- Upstream: groupfolders #5218 (geschlossen als erledigt), PR #5287 (master, 07.12.2026), Backports #5325, #5326, #5327 (stable33 bis stable35, 10.12.2026), noch in keinem Release.

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Forschung dieser Phase
- `.planning/phases/48-wiederherstellung-in-team-folders/48-RESEARCH.md`: maßgeblich sind „F-1“, „Doppelte Auslösung“, „Weg B“, „Gates“, „Die Baumhash-Regel“, „Die Probe in shared-storage-64“, „docs/reconcile.md“, „Security Domain“, „Validation Architecture“. Die Abschnitte zu Weg A und die Liste der „Locked Decisions“ am Anfang stammen aus der Zeit vor dem Entscheid und gelten nicht mehr; maßgeblich ist diese Datei
- `.planning/phases/48-wiederherstellung-in-team-folders/48-UPSTREAM-PRUEFUNG.md`: was am Quelltext von groupfolders und Server je Version belegt ist, was upstream gemeldet ist, das Urteil

### Befund und Entscheide
- `.planning/phases/47-findling-1-7-2/47-VOLLTEST.md`: Abschnitt „Befunde“, Zeile B-47-19-01; Abschnitt „Owner-Abnahme“
- `.planning/phases/47-findling-1-7-2/47-19-SUMMARY.md`: „Ein Zwischenzustand, der fast in die Irre geführt hätte“
- `.planning/phases/47-findling-1-7-2/47-FREIGABEN.md`: Format der Freigabezeilen
- `.planning/REQUIREMENTS.md`: IDX-16 bis IDX-19, PRUEF-08, DOCS-05, RUECK-03
- `.planning/ROADMAP.md`: Phase 48 mit acht Erfolgskriterien

### Code der Companion-App
- `php/lib/Db/QueueMapper.php`: `KIND_RANK`, `enqueue`, `refreshExisting`, `acknowledge`
- `php/lib/Service/QueueService.php`: `enqueueFile`, `describe`, `revocableFileIds`
- `php/lib/Listener/FileEventListener.php`: `handle`, der Zweig für `NodeRestoredEvent`, `queueRestore`, `expandFolder`, `queue`
- `php/lib/BackgroundJobs/SubtreeExpandJob.php`: `EXPANDABLE_KINDS`, Bänder, Selbstplanung
- `php/lib/AppInfo/Application.php`: Registrierung der Datei-Ereignisse

### Prüfstrecke und Gates
- `.github/workflows/shared-storage-64.yml`, `scripts/ci/shared_storage_64.sh` (Phase `realchange`), `scripts/ci/groupfolders_root_jail.php`, die Composite-Action `setup-test-nc` (Schritt „Install the Team folders app“)
- `scripts/ci/psalm_taint_gate.sh`, `scripts/ci/php_cs_gate.sh`, `php/tests/RouteSecurity/`, `backend/tests/test_php_static_gates.py`
- `backend/tests/test_measurement_scripts.py`: `PHP_TREE_HASH_TODAY`, `PHP_FILES_TODAY`, `PACKAGE_TREE_HASH_TODAY`

### Doku
- `docs/reconcile.md`: Abschnitt „Die Wiederherstellung aus dem Papierkorb: was sofort passiert“ (nur diese deutsche Fassung existiert)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `FileEventListener::queueRestore(Node $node)`: der eine Ort, an dem jede Wiederherstellung eingereiht wird
- `QueueMapper::refreshExisting`: das Muster für das Auffrischen einer vorhandenen Zeile, frei oder beansprucht
- Die CI-Strecke shared-storage-64: zehn Team Folders auf einem Storage, zwei Mitglieder, Hilfen `dav`, `hits`, `diag`, `one_round`, `wait_found`

### Established Patterns
- Ereignisklassen einer womöglich abgeschalteten App werden als Zeichenkette registriert, ohne die Klasse zu laden
- Fehler in einem Listener erreichen den Nutzer nie; geloggt wird der Klassenname der Ausnahme, nie ein Pfad
- Rot vor Grün: jede Strecke hat einen Lauf am alten Stand als Positivkontrolle (Phase 47)

### Integration Points
- `queueRestore` und der Teilbaum-Job mit `kind=content` als die beiden Wege, auf denen eine Wiederherstellung in die Warteschlange kommt
- Die Action `setup-test-nc` für die festgenagelte groupfolders-Version

</code_context>

<deferred>
## Deferred Ideas

- Brücke über den Hook `post_restore` für Instanzen mit altem groupfolders (Weg A): verworfen am 23.12.2026; wird dem Owner am Release-Tor der Phase 51 erneut vorgelegt, falls groupfolders die Backports bis dahin nicht veröffentlicht hat
- Fehlerbericht an groupfolders: entfällt, Duplikat von #5218
- CHANGELOG-Eintrag zur Wiederherstellung in EN, DE und FR: DOCS-03 in Phase 51
- Nachbesserung am Wartebudget von `shared_storage_64.sh` für die alten Phasen der Strecke: bleibt unter Future Requirements; die neue Probe zählt von Anfang an nach Jobzeilen und Zeit

</deferred>

---

*Phase: 48-wiederherstellung-in-team-folders*
*Context gathered: 2026-12-23, neu gefasst nach dem Entscheid für Weg B*
