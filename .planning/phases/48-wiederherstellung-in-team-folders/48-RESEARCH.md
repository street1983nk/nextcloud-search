# Phase 48: Wiederherstellung in Team Folders - Research

> **Entscheid vom 23.12.2026 (Owner): Weg B.** Geplant wird ohne Listener auf den Hook `post_restore`; Kern ist der Befund F-1. Die Abschnitte zu Weg A stammen aus der Zeit vor dem Entscheid und gelten nicht mehr; maßgeblich für die Entscheidungen ist `48-CONTEXT.md` in der Fassung nach dem Entscheid. Alle übrigen Abschnitte (gemeinsame Befunde, F-1, Weg B, Gates, Baumhash, Probe, Doku, Security, Validation) gelten.

> **Berichtigt am 23.12.2026 für Weg B.** Die Liste „User Constraints“ und die Tabelle „Phase Requirements“ sind aus `48-CONTEXT.md` und `REQUIREMENTS.md` in der Fassung nach dem Entscheid neu übernommen. Die Abschnitte zu Weg A bleiben als Hintergrund für die Wiedervorlage am Release-Tor der Phase 51 stehen und sind als verworfen gekennzeichnet: sie sind kein Bauauftrag. Im übrigen Text stehen die Entscheidungsnummern noch in der Zählung vor dem Entscheid; die Zuordnung zur heutigen Zählung in `48-CONTEXT.md`:
>
> | Im Text dieser Datei (alt) | Heute in 48-CONTEXT.md |
> |---|---|
> | D-01, D-02 (Listener auf den Hook) | entfallen; D-01 heißt jetzt Weg B, D-02 ist der Kern F-1 |
> | D-03 (keine zweite Zeile, keine zweite Extraktion) | D-03 |
> | D-04 (ohne Signal wie 1.7.2) | D-04 |
> | D-05 (Rechteprüfung, Negativprobe) | D-07 |
> | D-06 (Pfad als Eingabe von außen) | D-08 (nur ein lebend aufgelöster Knoten hebt eine Lösch-Zeile) |
> | D-07 (Bedrohungsmodell) | D-09 |
> | D-08 (Probe mit echter groupfolders-App) | D-10 |
> | D-09 (Zwischenzustand aus 47-19) | D-11 |
> | D-10 (Probe dauerhaft in der CI) | D-12 |
> | D-11 (Rot vor Grün) | D-13 |
> | D-12 (Doku) | D-15 |
> | D-13 (Baumhash) | D-17 |
> | D-14 (Gates) | D-18, ohne benannte Ausnahme |
> | D-15 (keine Außenwirkung ohne Freigabe) | D-19 |
> | D-16 (Docker seriell, Worktree) | D-20 |
> | D-17 (Commits) | D-21 |
> | D-18 (Tausch mit Phase 50) | steht nur noch in der Roadmap |
> | D-19 (Signal je Version messen) | D-14 |
> | D-20 (Upstream-Prüfung, Anhalten) | erledigt mit dem Entscheid |
> | A-03 (Rotlauf an 1.7.2) | A-05 |
> | A-04 (Paarungen 33/21, 34/22, 35/23) | bestätigt, keine eigene Nummer mehr |
> | A5 im Assumptions Log (Release-Pakete) | A-04 |
> | A6 im Assumptions Log (Zweigkopf ohne Frontend) | A-03 |
>
> Neu und in dieser Datei noch ohne eigene Nummer: D-05 (Ordner, IDX-19; Stoff unter „F-1“, Punkt „Restrisiko Ordner“) und D-06 (F-1 zuerst messen; Stoff unter „F-1“, Absatz „Folge“, und unter „Die Probe“, Teil (b) und (e)).

**Researched:** 2026-12-23
**Domain:** Nextcloud-Legacy-Hooks (`OC_Hook`), `NodeRestoredEvent`, groupfolders-Papierkorb, Warteschlange der Companion-App, CI-Strecke shared-storage-64
**Confidence:** HIGH für alle Quelltextbefunde (Upstream und Repo, je mit Datei und Zeile gelesen); MEDIUM für den Zuschnitt der CI-Probe (Entwurf, noch nicht gelaufen)

**Stand der Planung:** Weg B ist entschieden (Owner, 23.12.2026). Der Halt aus der Zeit vor dem Entscheid ist aufgehoben, die Planung läuft. Diese Datei wurde für beide Wege geschrieben; für die Planung gelten die gemeinsamen Befunde, „F-1“, „Doppelte Auslösung“, „Weg B“, „Gates“, „Die Baumhash-Regel“, „Die Probe“, „docs/reconcile.md“, „Security Domain“ und „Validation Architecture“, jeweils ohne die Zeilen, die nur Weg A betreffen.

<user_constraints>
## User Constraints (from CONTEXT.md)

> Neu übernommen am 23.12.2026 aus `48-CONTEXT.md` in der Fassung nach dem Entscheid für Weg B. Die frühere Liste (D-01 als Listener auf den Hook `post_restore`) ist entfernt. Weicht etwas ab, gilt `48-CONTEXT.md`.

### Locked Decisions

#### Weg (Owner)

- **D-01:** Weg B. Es gibt keinen Listener auf den abgekündigten Hook `post_restore` und keinen Aufruf von `connectHook`. Das Ereignis der Wiederherstellung in Team Folders kommt über groupfolders selbst, sobald dessen nächstes Release die Backports enthält; die Companion-App hört auf `NodeRestoredEvent` schon (`php/lib/AppInfo/Application.php`, Zeile 85). Quelle: Owner-Entscheid vom 23.12.2026 („Ok Go Empfehlung“ zur Empfehlung Weg B); 48-UPSTREAM-PRUEFUNG.md, Abschnitte „Folgen für Phase 48“ und „Urteil“. Der frühere Entscheid vom 10.12.2026 (Behebung in 1.8.0 über den Hook, 47-FREIGABEN.md) ist damit im Weg ersetzt, im Ziel nicht.
- **D-02:** Kern der Phase ist F-1: ein wartender Lösch-Auftrag darf eine Wiederherstellung nicht verschlucken. Heute gewinnt `delete` (`KIND_RANK` in `php/lib/Db/QueueMapper.php`: delete Rang 3, content Rang 2, „delete absorbs everything“), der Worker schreibt den Grabstein, und die Datei bleibt bis zum nächtlichen Abgleich verloren. Nach der Phase gewinnt die Wiederherstellung, und zwar nur sie: für Abgleich, Ausschluss und echtes Löschen gilt die bisherige Rangfolge unverändert weiter. Quelle: Owner-Entscheid vom 23.12.2026 (Weg B, Kern F-1); 48-RESEARCH.md, Abschnitt „F-1“.
- **D-03:** F-1 gilt für jeden Papierkorb, auch für den gewöhnlichen: die Verbesserung soll gelten. Dort gibt es keinen Rückschritt gegenüber 1.7.2, und der Zwischenzustand ist auch dort behoben. Eine Wiederherstellung erzeugt weder eine zweite Zeile in der Warteschlange noch eine zweite Extraktion derselben Datei; das wird an Warteschlange und Worker gemessen und nicht aus dem Code gefolgert. Quelle: Entscheidung der Hauptsitzung in Vertretung vom 23.12.2026, vom Owner zu bestätigen; IDX-17.
- **D-04:** Mit dem heute veröffentlichten groupfolders (21.0.17, 22.0.8, 23.0.3: nur der Hook, kein Ereignis) verhält sich der Kandidat bei einer Wiederherstellung im Team Folder wie 1.7.2: die Datei kommt mit dem nächtlichen Abgleich zurück. Das wird gemessen und als Grenze festgehalten. Die Companion-App startet fehlerfrei auf Nextcloud 33, 34 und 35 und mit abgeschalteter Papierkorb-App, und ein Wächter hält fest, dass unter php/ kein `connectHook` steht. Quelle: Entscheidung der Hauptsitzung in Vertretung vom 23.12.2026, vom Owner zu bestätigen; IDX-18.
- **D-05:** Ordner: wird ein Ordner wiederhergestellt, während Lösch-Aufträge für seine Nachkommen oder ein noch nicht gelaufener Lösch-Teilbaum-Auftrag desselben Ordners warten, werden diese mitbehandelt und nicht als Restrisiko liegen gelassen, sofern es dafür einen Weg gibt, der die Sicherheitsaussagen hält (Rechteprüfung der Suche unberührt, Mount-Allowlist, Ausschlüsse, Größe). Findet die Planung keinen sauberen Weg, wird es als benanntes Restrisiko mit eigenem Test für das heutige Verhalten geführt und der Hauptsitzung gemeldet. Quelle: Entscheidung der Hauptsitzung in Vertretung vom 23.12.2026, vom Owner zu bestätigen; IDX-19.

#### Reihenfolge (Hauptsitzung in Vertretung)

- **D-06:** F-1 ist bisher Codelesung. Der erste Plan der Phase stellt den Fall nach, bevor irgendetwas geändert wird: am Stand 1.7.2, im gewöhnlichen Papierkorb, die Warteschlange zwischen Löschen und Wiederherstellen NICHT geleert; erwartet ist rot (die Datei bleibt verloren, an der Warteschlange steht die Zeile als `delete`). Erst danach kommt die Behebung. Trägt die Messung die Lesung nicht, hält die Ausführung an und meldet es; das ist ein eigener Kontrollpunkt. Quelle: Entscheidung der Hauptsitzung in Vertretung vom 23.12.2026, vom Owner zu bestätigen.

#### Sicherheit (Owner-Regel, höchste Priorität)

- **D-07:** Die Rechteprüfung der Suche wird durch die Wiederherstellung nie umgangen. Ein Nutzer ohne Recht auf den Team Folder findet die wiederhergestellte Datei nicht; diese Negativprobe ist Pflicht, und sie hat ihre eigene Positivkontrolle (derselbe Nutzer findet seine eigene Datei, das Mitglied findet die wiederhergestellte). Quelle: Erfolgskriterium 2 der Phase 48; Owner-Regel „Security höchste Prio, offene Threats blockieren“.
- **D-08:** Die Wiederherstellung hebt einen wartenden Lösch-Auftrag nur für einen Knoten, den die Dateischicht von Nextcloud als lebend aufgelöst hat (das Ziel des Ereignisses), und sie durchläuft dieselben Wächter wie jede andere Einreihung: Mount-Allowlist, Ausschlüsse, Größengrenze. Ein Ziel, das sich nicht auflösen lässt (`NonExistingFile`, `NonExistingFolder`), führt zu keiner Arbeit und zu keinem Fehler beim Nutzer. Im Protokoll steht der Typ des Fehlers, nie ein Pfad. Quelle: 48-RESEARCH.md, Abschnitte „F-1“ und „Das Ziel des groupfolders-Ereignisses“; vorhandenes Muster im `catch` von `FileEventListener::handle`.
- **D-09:** Jeder Plan trägt ein Bedrohungsmodell; offene Threats blockieren den Abschluss. Quelle: Owner-Regel; Dauerregel in STATE.md.

#### Nachweis (Owner-Regeln „nie Happy Path“ und „echte Messung“)

- **D-10:** Die Probe im Team Folder läuft mit echter groupfolders-App an einem festen Commit der Zweigköpfe, die das Ereignis senden (stable33 `ee4447ac`, stable34 `df8b7e9a`, stable35 `ae94cacc`): ein Mitglied findet die wiederhergestellte Datei nach dem nächsten Poller-Durchgang über die Suchschnittstelle, ohne Abgleich. Der Zwischenzustand mit wartendem Lösch-Auftrag ist an 1.7.2 rot und am Kandidaten grün. Quelle: Entscheidung der Hauptsitzung in Vertretung vom 23.12.2026, vom Owner zu bestätigen; IDX-16.
- **D-11:** Der Zwischenzustand aus 47-19 wird mit Zeitpunkten aus dem Worker belegt und zweimal mit Abstand beurteilt, erst nachdem die Zeile aus der Warteschlange verschwunden ist: in dieser Lage zeigt die Suche kurz einen Scheintreffer, der nicht als Grün zählen darf. Quelle: 47-19-SUMMARY.md, Abschnitt „Ein Zwischenzustand“; 48-RESEARCH.md, Abschnitt „Die Probe“.
- **D-12:** Die Probe läuft dauerhaft in der CI und nicht nur einmal von Hand. Sie nagelt die groupfolders-Version fest (Zweigkopf per Commit für den Stand mit Ereignis, festes Release für den Stand ohne), damit die Rot-Kontrolle nicht mit dem nächsten Release von selbst grün wird; sie ist nicht überspringbar (kein skipif, das in CI schläft, dazu ein Wächter). Nextcloud 33, 34 und 35 sind abgedeckt; stable34 kommt als leichter eigener Auftrag dazu, wenn die schwere Strecke shared-storage-64 dadurch nicht länger wird. Quelle: PRUEF-08; Entscheidung der Hauptsitzung in Vertretung vom 23.12.2026, vom Owner zu bestätigen.
- **D-13:** Jede Kontrolle ist einmal rot gesehen, bevor ihr Grün zählt; keine Prüfung nur des guten Wegs. Quelle: Owner-Regel vom 29.11.2026 (oberste Regel).
- **D-14:** Die Ausführung hält fest, welches Signal welche groupfolders-Version bei einer Wiederherstellung sendet, so dass es ohne Findling nachvollziehbar ist (Version, Fundstelle im installierten Quelltext, Zeitpunkt). Das fließt in die Notiz zu RUECK-03 und in die Doku. Quelle: Zusatzauftrag des Owners vom 23.12.2026 („Bevor wir den Fehlerbericht senden, prüfe die Sache genau, bevor wir vermuten“).

#### Doku und Notiz

- **D-15:** docs/reconcile.md sagt Betreibern ehrlich und mit Versionsangabe, was gilt: mit einem groupfolders, das das Ereignis sendet, nach dem nächsten Durchgang; mit 21.0.17, 22.0.8 und 23.0.3 erst nach dem nächtlichen Abgleich. Dazu der Zwischenzustand und der Ordnerfall. Jede Angabe ist am Code oder an der Messung dieser Phase belegt. Quelle: DOCS-05; Entscheidung der Hauptsitzung in Vertretung vom 23.12.2026, vom Owner zu bestätigen.
- **D-16:** Zu groupfolders entsteht kein Fehlerbericht: groupfolders #5218 ist gemeldet und behoben, ein eigener Bericht wäre ein Duplikat. Im Planungsordner dieser Phase liegt stattdessen eine kurze Notiz mit den Fundstellen aus 48-UPSTREAM-PRUEFUNG.md und dem Ergebnis der Messung. Quelle: Owner-Entscheid vom 23.12.2026 (Weg B); RUECK-03.

#### Gates und Ablauf (Owner-Regeln)

- **D-17:** Jeder Commit, der etwas unter php/ ändert, zieht `PHP_TREE_HASH_TODAY` im selben Commit nach, und `PHP_FILES_TODAY`, wenn eine Datei hinzukommt; jede Änderung unter backend/src/findling zieht `PACKAGE_TREE_HASH_TODAY` nach. Die Konstante wird auf dem Stand berechnet, auf dem der Ausführer arbeitet, nie aus dem Plan übernommen. Quelle: Dauerregel in STATE.md; REL-15.
- **D-18:** Die PHP-Gates (Psalm mit Taint-Analyse gegen OCP 33, 34 und 35, php-cs-fixer, Routen-Attribut-Gate) und die Python-Gates (ruff-Vollregelsatz, pyright basic mit `PYRIGHT_PYTHON_FORCE_VERSION=latest`, vulture) sind lokal grün vor jedem Commit. Kein `@psalm-suppress`. Quelle: Qualitätsgates in PROJECT.md; 48-RESEARCH.md, Abschnitt „Gates“.
- **D-19:** Kein Push, kein Merge, kein Workflow-Dispatch, kein Rerun und kein Kommentar ohne eigene Owner-Freigabe; jede Freigabe ist ein eigener Kontrollpunkt im Plan mit eigener Zeile in der Freigaben-Datei der Phase, unmittelbar vor der Ausführung. In nextcloud/*-Repos postet weder ein Agent noch die Hauptsitzung. Quelle: Freigabe-Granularität in 47-CONTEXT.md (Owner-Regel, bestätigt).
- **D-20:** Docker läuft nur, wenn kein anderer Strang es gerade benutzt, seriell und mit mindestens 4 GiB frei; das steht in jedem Plan, der Docker braucht, als Vorbedingung, und die Ausführung klärt es mit der Hauptsitzung. Ausführer arbeiten im eigenen Worktree. Quelle: Dauerregel in STATE.md; Vorgabe der Hauptsitzung vom 23.12.2026.
- **D-21 [informational]:** Commits als street1983nk ohne KI- und Session-Zeilen, englische Betreffzeilen in der Form des Repos, nie ein close/fix/resolve-Wort direkt vor einer Issue-Nummer. Quelle: Dauerregel in STATE.md.
- **D-22 [informational]:** Ob groupfolders die Backports veröffentlicht hat, prüft das Release-Tor der Phase 51 vor dem Tag; ist es dann nicht veröffentlicht, bekommt der Owner die Frage nach der Brücke über den Hook (Weg A) erneut vorgelegt. Quelle: Entscheidung der Hauptsitzung in Vertretung vom 23.12.2026, vom Owner zu bestätigen; REL-16.
- **D-23 [informational]:** Die lokale Instanz `findling-harp-nextcloud` steht seit dem 23.12.2026 auf Findling 1.7.2 und groupfolders 22.0.8, also auf dem Stand mit dem alten Verhalten (nur Hook); sie ist für die Messung zu D-04 und D-06 brauchbar. Docker war am 23.12.2026 laut Hauptsitzung wieder frei; D-20 gilt trotzdem vor jedem Lauf. Quelle: Hinweis der Hauptsitzung vom 23.12.2026.

#### Annahmen (aus der Forschung, noch nicht gemessen; die Ausführung bestätigt oder widerlegt sie)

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

### Deferred Ideas (OUT OF SCOPE)

- Brücke über den Hook `post_restore` für Instanzen mit altem groupfolders (Weg A): verworfen am 23.12.2026; wird dem Owner am Release-Tor der Phase 51 erneut vorgelegt, falls groupfolders die Backports bis dahin nicht veröffentlicht hat
- Fehlerbericht an groupfolders: entfällt, Duplikat von #5218
- CHANGELOG-Eintrag zur Wiederherstellung in EN, DE und FR: DOCS-03 in Phase 51
- Nachbesserung am Wartebudget von `shared_storage_64.sh` für die alten Phasen der Strecke: bleibt unter Future Requirements; die neue Probe zählt von Anfang an nach Jobzeilen und Zeit
</user_constraints>

<phase_requirements>
## Phase Requirements

Wortlaut der Anforderungen: `REQUIREMENTS.md` in der Fassung vom 23.12.2026 (Weg B). Die Tabelle nennt, wo diese Datei den Stoff dazu hat.

| ID | Description | Research Support |
|----|-------------|------------------|
| IDX-16 | Wiederhergestellte Datei nach dem nächsten Poller-Durchgang auffindbar, auch mit wartendem Lösch-Auftrag (F-1); im Team Folder mit einem groupfolders, das `NodeRestoredEvent` sendet; kein Listener auf `post_restore` | „F-1“ (Ursache und Behebung in php/), „Das Ziel des groupfolders-Ereignisses“, „Weg B“, „Rot und Grün unter Weg B“. F-1 ist Codelesung und wird zuerst gemessen (D-06) |
| IDX-17 | Gewöhnlicher Papierkorb: kein Rückschritt gegen 1.7.2, Zwischenzustand auch dort behoben, keine zweite Zeile, keine zweite Extraktion, gemessen | „Doppelte Auslösung“ (Messweg über Warteschlange, `oc_jobs`, `attempts` und `indexedAt` aus GET /diagnose), „Die Probe“, Teil (e) |
| IDX-18 | Mit groupfolders 21.0.17, 22.0.8, 23.0.3 wie 1.7.2 (Abgleich), gemessen und als Grenze festgehalten; kein abgekündigter Hook (Wächter); Start auf 33, 34, 35 und ohne Papierkorb-App | „Signale je Version“, „Rot und Grün unter Weg B“ (Zeile „Kandidat B, Release“), „Die Probe“, Teil (f); Muster für den Wächter in `48-PATTERNS.md` |
| IDX-19 | Wiederhergestellter Ordner mit wartenden Lösch-Aufträgen der Nachkommen oder wartendem Lösch-Teilbaum-Auftrag; sonst benanntes Restrisiko mit Test | „F-1“, Punkte „Alle Wiederherstellungswege“ und „Restrisiko Ordner“; „Die Probe“, Teil (d); offen ist der Weg über `IJobList` (`48-PATTERNS.md`, „No Analog Found“) |
| PRUEF-08 | Probe dauerhaft in der CI, groupfolders festgenagelt (Zweigkopf per Commit, Release fest), einmal rot gesehen, Wächter gegen Überspringen, Negativprobe mit Positivkontrolle, 33, 34 und 35 | „Die Probe in shared-storage-64“, „groupfolders vom Branch-Kopf installieren“, „Rotlauf: Wege und Kosten“, „Fallen“ |
| DOCS-05 | docs/reconcile.md mit Versionsangabe, Zwischenzustand und Ordnerfall, jede Angabe belegt | „docs/reconcile.md“, „Doku unter Weg B“; nur die deutsche Seite existiert |
| RUECK-03 | Notiz im Planungsordner statt eines Fehlerberichts, mit Fundstellen und gemessenem Signal je Version | „Signale je Version“, Signal-Detektor unter „Die Probe“; Fundstellen in `48-UPSTREAM-PRUEFUNG.md` |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- Code, Bezeichner und Kommentare im Code auf Englisch; diese Datei auf Deutsch; keine Gedankenstriche; echte Umlaute nur in deutscher Prosa, nie in Code, URLs oder YAML.
- Qualitätsgates lokal grün vor jedem Commit: ruff-Vollregelsatz, pyright basic, vulture, CI-Gates. [CITED: CLAUDE.md, Constraints]
- Berechtigungsdurchgriff strikt; Endfilterung in PHP über `getUserFolder()->getFirstNodeById()`; Nutzerrechte nie im Python-Index nachbauen. [CITED: CLAUDE.md, „What NOT to Use“]
- Nach jeder Phase Security-, Bug- und Performance-Audit (Owner-Regel 15.08.2026).
- Änderungen nur über GSD-Pläne dieser Phase.
- Aus der Nutzer-Grundregel: Docker nur seriell und mit mindestens 4 GiB frei; nie `python -c`; jeder Push, Merge, Dispatch und Kommentar mit eigener Owner-Freigabe; in nextcloud/*-Repos postet Claude nie.

## Summary

Die veröffentlichten groupfolders-Versionen 21.0.17, 22.0.8 und 23.0.3 (alle vom 04.12.2026) stellen über `moveFromStorage()` und `renameFromStorage()` wieder her und senden danach nur den Hook `\OCP\Util::emitHook('\OCA\Files_Trashbin\Trashbin', 'post_restore', ['filePath' => ..., 'trashPath' => ...])`; `filePath` ist relativ zum Dateiordner des wiederherstellenden Nutzers und enthält den Mount-Punkt des Team Folders [VERIFIED: groupfolders v21.0.17, v22.0.8, v23.0.3, lib/Trash/TrashBackend.php]. Die Köpfe von stable33, stable34 und stable35 senden zusätzlich `BeforeNodeRestoredEvent` und `NodeRestoredEvent` und behalten den Hook; groupfolders master (für Nextcloud 36) sendet nur noch das Ereignis [VERIFIED: eigener `git fetch --depth 1` der drei Branch-Köpfe, inhaltsgleich mit den Abrufen unter scratchpad/upstream/check/; master af643f44]. Nach 48-UPSTREAM-PRUEFUNG.md ist das als groupfolders #5218 gemeldet und mit PR #5287 sowie den Backports #5325 bis #5327 behoben, aber in keinem Release [CITED: 48-UPSTREAM-PRUEFUNG.md, Frage 2 und 5; Tracker nicht selbst gelesen].

**F-1, gilt für beide Wege:** Weder ein Hook-Listener noch das Ereignis aus groupfolders heilt den Zwischenzustand aus 47-19 (Kriterium 2). Liegt die Lösch-Zeile derselben Datei noch in der Warteschlange, verschluckt der Konfliktzweig des QueueMapper die Inhaltsaufgabe, weil `delete` in `KIND_RANK` den höchsten Rang hat und nie herabgestuft wird; der Worker löscht danach das Dokument der wiederhergestellten Datei und setzt den Grabstein [VERIFIED: php/lib/Db/QueueMapper.php:178-185, 272-323; QueueService.php:765-771; worker/poller.py:2287-2314]. Derselbe Fehler steckt heute im gewöhnlichen Papierkorb von 1.7.2 und in Teilbaum-Jobs wiederhergestellter Ordner. Die Behebung (eine eigene Einreihung „wiederhergestellt“, die eine wartende `delete`-Zeile auf `content` hebt) liegt in php/ und ist unter A und B gleich.

**Weg A** braucht die Anmeldung in `register()` (geprüft für 33, 34, 35: `remote.php` bootet Apps ohne `<types>` nie, `register()` läuft in jedem Request), die Emitter-Zeichenkette mit führendem Backslash (exakter Vergleich in `OC_Hook` auf 33 bis 35) und einen Schutz, weil `OC_Hook::connect` auf Server master für `post_restore` eine `RuntimeException` wirft. **Weg B** braucht keinen Produktcode für das Signal: der vorhandene `NodeRestoredEvent`-Zweig verarbeitet das Ziel der stable-Branches richtig, auch den Fall `NonExistingFile`/`NonExistingFolder` (dann keine Arbeit, Abgleich trägt). Für den Nachweis muss die CI-Strecke groupfolders vom Branch-Kopf statt aus dem Store installieren können; für einen reinen WebDAV- und occ-Test braucht groupfolders keine Composer-Laufzeitabhängigkeit, das Frontend wird nur für die Weboberfläche gebaut.

**Primary recommendation (Fassung für Weg B):** Zuerst F-1 messen, bevor etwas geändert wird (D-06): am Stand 1.7.2 im gewöhnlichen Papierkorb, die Warteschlange zwischen Löschen und Wiederherstellen nicht geleert, erwartet rot. Trägt die Messung die Lesung, F-1 in php/ beheben und am Zwischenzustand messen; die Probe so bauen, dass sie mit beiden groupfolders-Ständen (Release, Zweigkopf) fährt und die Signale der installierten Version im Quelltext zählt. Einen Hook-Listener gibt es nicht.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Signal der Wiederherstellung empfangen (Hook oder Ereignis) | Nextcloud-Prozess, Companion-App (php/lib/Listener) | , | Nur im Request der Wiederherstellung gibt es Signal, Sitzung und Dateischicht |
| Arbeit einreihen, Vorrang gegen wartende `delete`-Zeile | Datenbank über QueueMapper (php/lib/Db) | QueueService | Die Datenbank entscheidet über den eindeutigen Index auf `file_id`; dort liegt F-1 |
| Teilbaum eines Ordners auflösen | Hintergrundjob (SubtreeExpandJob, Cron) | , | Unbeschränkte Arbeit gehört nicht in den Klick |
| Extraktion, Index, Grabstein | Container (Poller) | , | unverändert; Inhaltsaufgabe nach Grabstein funktioniert schon |
| Rechteprüfung beim Suchen | Companion-App (SearchService::readableFile) | Vorfilter im Container | Wiederherstellung berührt sie nicht; die Negativprobe belegt es |
| Rückfallebene ohne Signal | Container (Abgleich, Stunde 2 UTC) | , | unverändert aus 1.7.2 |

## Gemeinsame Befunde: Signale je Version

### groupfolders, Team-Folder-Papierkorb

| Stand | Paarung (`appinfo/info.xml`) | Hook `post_restore` | `NodeRestoredEvent` |
|-------|------------------------------|---------------------|---------------------|
| v21.0.17 (aa561d79) | `<version>21.0.17</version>`, `<nextcloud min-version="33" max-version="33" />` (Zeilen 24, 44) | `TrashBackend.php:200-207` | nein |
| v22.0.8 (c44d24dc) | `<version>22.0.8</version>`, `<nextcloud min-version="34" max-version="34" />` | `:201-208` | nein |
| v23.0.3 (666bce38) | `<version>23.0.3</version>`, `<nextcloud min-version="35" max-version="35" />` | `:201-208` | nein |
| origin/stable33 (ee4447ac, 21.12.2026) | `info.xml` noch `21.0.17`, 33 bis 33 | Zeilen 226-233 | Zeile 245 (`BeforeNodeRestoredEvent` 208) |
| origin/stable34 (df8b7e9a, 21.12.2026) | noch `22.0.8`, 34 bis 34 | 227-234 | 246 (Before 209) |
| origin/stable35 (ae94cacc, 21.12.2026) | noch `23.0.3`, 35 bis 35 | 227-234 | 246 (Before 209) |
| master (af643f44) | `24.0.0-dev.0`, `min-version="36" max-version="36"` | nein | 239 (Before 210) |

[VERIFIED: Klone und eigener Abruf der Branch-Köpfe; A-04 bestätigt]

Wörtlich, groupfolders v22.0.8, `lib/Trash/TrashBackend.php:200-208`:

```php
		$this->trashManager->removeItem($folderId, $item->getName(), $item->getDeletedTime());
		\OCP\Util::emitHook(
			'\OCA\Files_Trashbin\Trashbin',
			'post_restore',
			[
				'filePath' => '/' . $item->getGroupFolderMountPoint() . '/' . $originalLocation,
				'trashPath' => $item->getPath(),
			],
		);
```

Aus `restoreItem()` derselben Datei (Zeilen 124-208):
- **Bezugsraum von `filePath`:** `$userFolder = $this->rootFolder->getUserFolder($user->getUID());` (130) mit `$user = $item->getUser();`, `$targetFolder = $userFolder->get($item->getGroupFolderMountPoint());` (148). Also `getUserFolder($uid)->get($filePath)` trifft die wiederhergestellte Datei. [VERIFIED]
- **Ordner:** ein Signal für den Ordner, keins für die Kinder. [VERIFIED]
- **Namenskonflikt:** Zusatz ` (1)`, ` (2)` (Zeile 175 `$target .= ' (' . $i . ')';`); `filePath` trägt den neuen Namen, weil dieselbe Variable `$originalLocation` Ziel und Hook bestimmt. Fehlt der Elternordner, Wurzel des Team Folders (Zeile 171). Nebenbefund: zwischen `dirname` und Dateiname fehlt der Schrägstrich (Zeilen 179-184), ein Konflikt in einem Unterordner landet unter verschmolzenem Namen in der Wurzel; Hook und Ereignis nennen diesen Ort richtig. [VERIFIED: Codelesung, nicht gemessen]
- **Dateikennung bleibt:** `Cache::moveFromCache` aktualisiert `path` und bei Speicherwechsel `storage` der vorhandenen Zeilen (server v34.0.3 lib/private/Files/Cache/Cache.php:726-781). Lösch-Zeile und Wiederherstellung betreffen dieselbe `file_id`. [VERIFIED]
- **Nutzerkontext:** Aufrufer im Server sind WebDAV `AbstractTrash::restore()` (Sabre/AbstractTrash.php:94-95) in der Sitzung des angemeldeten Nutzers, `occ trashbin:restore` nach `$this->userSession->setUser($user);` (Command/RestoreAllFiles.php:157) und `SyncLivePhotosListener` (Zeile 102) im selben Request; in allen drei ist der Sitzungsnutzer gesetzt und gleich dem Nutzer des Eintrags. [VERIFIED: server v34.0.3; Aufrufer außerhalb des Servers: ASSUMED keine]
- **Andere Signale der veröffentlichten Versionen:** keine; kein `View`-Aufruf, also kein Rename-, Touch- oder Write-Hook. Das Löschen läuft über `View::unlink()` und den Speicher-Wrapper, der `MoveToTrashEvent` sendet (apps/files_trashbin/lib/Storage.php:94, 115-116). [VERIFIED]

### Das Ziel des groupfolders-Ereignisses (stable-Köpfe, wichtig für Weg B)

Wörtlich, `git show origin/stable34:lib/Trash/TrashBackend.php`, Zeilen 199-247:

```php
		$run = true; // legacy pass-by-ref variable
		$targetPath = $targetFolder->getPath() . '/' . $originalLocation;
		$view = Server::get(View::class);
		$targetNode = $node instanceof Folder
			? new NonExistingFolder($this->rootFolder, $view, $targetPath)
			: new NonExistingFile($this->rootFolder, $view, $targetPath);
		if (class_exists(BeforeNodeRestoredEvent::class)) {
			try {
				$this->eventDispatcher->dispatchTyped(new BeforeNodeRestoredEvent($node, $targetNode, $run));
			} catch (AbortedEventException) {
				return;
			}
		}
		...
		\OCP\Util::emitHook(
			'\OCA\Files_Trashbin\Trashbin',
			'post_restore',
			...
		// Typed event as dispatched by the server trashbin. The hook above is kept for existing listeners.
		if (class_exists(NodeRestoredEvent::class)) {
			...
			try {
				$targetNode = $targetFolder->get($originalLocation);
			} catch (NotFoundException|NotPermittedException) {
				// $targetNode is a NonExistingFolder or NonExistingFile
			}
			$this->eventDispatcher->dispatchTyped(new NodeRestoredEvent($node, $targetNode));
		}
```

- **Regelfall:** `$targetFolder->get($originalLocation)` im Ordner des wiederherstellenden Nutzers liefert den echten Knoten mit dem Mount des Team Folders. Findlings Zweig `$this->queueRestore($event->getTarget());` (FileEventListener.php:147) bekommt also genau, was der gewöhnliche Papierkorb liefert: Datei nach `queue()` mit allen Wächtern (Mount-Erlaubnisliste `isIndexedStorage`, Mimetype-Liste, Ausschlussregeln, Größe), Ordner nach `expandFolder()` und `SubtreeExpandJob` mit `kind=content`. [VERIFIED: Codelesung beider Seiten]
- **Nachschlagen scheitert:** das Ziel bleibt `NonExistingFile` oder `NonExistingFolder` ohne FileInfo. Für die Datei: `queue()` prüft `instanceof File` (wahr, `NonExistingFile extends File`), ruft dann `getMimetype()`; `NonExistingFile::getMimeType()` wirft `NotFoundException`, wenn kein FileInfo da ist (server v34.0.3 lib/private/Files/Node/NonExistingFile.php:141-148; PHP-Methodennamen sind von Groß- und Kleinschreibung unabhängig). Für den Ordner: `expandFolder()` ruft `getMountPoint()`, `Node::getMountPoint()` geht über `getFileInfo(false)` (Node.php:379-381). Die Ausnahme fängt `handle()` und loggt nur den Klassennamen (FileEventListener.php:150-156). Ergebnis: keine Arbeit, kein Fehler beim Nutzer, die Datei kommt über den Abgleich. Das entspricht D-06 und D-04. [VERIFIED für die Datei; für den Ordner, ob `getFileInfo(false)` ohne FileInfo wirft oder über die View doch eine Info findet, ist nicht bis zu Ende gelesen: ASSUMED wirft oder liefert den echten Mount, beides ist sicher, weil danach nur Kennungen gelesen werden]
- **Reihenfolge:** Hook (Zeile 227) vor Ereignis (246), beide im selben Request. [VERIFIED]
- **`BeforeNodeRestoredEvent`:** Findling hört nicht darauf (Application.php:77-88), richtig so.

### Server, gewöhnlicher Papierkorb (`apps/files_trashbin/lib/Trashbin.php`)

| Version | `restore()` | `$view->touch` | Hook | `NodeRestoredEvent` |
|---------|-------------|----------------|------|---------------------|
| v33.0.12 | 525 | 591 | 593 | 597 |
| v34.0.3, v34.0.7 | 531 | 601 | 603 | 607 |
| v35.0.4 | 529 | 599 | 601 | 605 |
| master (a8eaa3f0) | umgebaut | `$targetNode->touch($mtime)` 474 | **keiner** | 481, dazu `NodeRenamedEvent` 480 |

[VERIFIED] `filePath` ist `$targetPath = Filesystem::normalizePath('/' . $location . '/' . $uniqueFilename);` (v34.0.3 Zeile 570), relativ zum Dateiordner von `OC_User::getUser()` (532). Namenskonflikt: ` (restored)` übersetzt (Zeile 1159). **Drei Signale je Datei:** `$view->touch()` in der auf `/<uid>/files` umgesetzten View löst über `View::runHooks` `post_touch` aus (View.php:1278-1281, 1340-1366), `HookConnector` macht `NodeTouchedEvent` daraus (HookConnector.php:62-63, 138-143), Findling reiht dafür `content` ein (FileEventListener.php:97-100); dann Hook, dann Ereignis. Das `rename` aus `files_trashbin/files/...` löst keinen Rename-Hook aus (`shouldEmitHooks($source)`, View.php:772-788, 1311-1332). [VERIFIED: Codelesung; dass `Filesystem::getRoot()` im DAV-Restore `/<uid>/files` ist, ist nicht gemessen: ASSUMED, die Probe misst es]

## F-1: Die wartende Lösch-Zeile verschluckt jede Wiederherstellung (beide Wege)

Arten und Rang, wörtlich (php/lib/Db/QueueMapper.php:56-61 und 178-185):

```php
	public const KIND_ACL = 'acl';
	public const KIND_DELETE = 'delete';
	public const KIND_METADATA = 'metadata';
	public const KIND_CONTENT = 'content';
	public const KIND_OCR = 'ocr';
	public const KIND_EMBED = 'embed';
	...
	private const KIND_RANK = [
		self::KIND_ACL => 0,
		self::KIND_EMBED => 0,
		self::KIND_METADATA => 1,
		self::KIND_CONTENT => 2,
		self::KIND_OCR => 2,
		self::KIND_DELETE => 3,
	];
```

Docblock (155-156): „Upgrade always, downgrade never. delete absorbs everything, because a file that is gone has nothing left to extract.“ `enqueue()` (217-248) versucht `insertIgnoreConflict`, bei vorhandener Zeile `refreshExisting()` (272-323): Art nur heben, wenn die vorhandene einen kleineren Rang hat (273-293), dann `is_update`, `size`, `locked_at`, `dirty` auffrischen (frei, 303-313) oder bei beanspruchter Zeile `dirty = true` (315-322); `storage_id` und `root_id` bleiben. [VERIFIED]

| Vorhandene Zeile | eingehend `content` (Wiederherstellung) |
|------------------|------------------------------------------|
| keine | neue Zeile `content` |
| `acl`, `embed`, `metadata` | gehoben auf `content` |
| `content`, `ocr` | Art bleibt, aufgefrischt |
| `delete`, frei | **bleibt `delete`** |
| `delete`, beansprucht | **bleibt `delete`**, `dirty`; `acknowledge()` (527-553) gibt sie frei mit Art `delete` zurück, der Worker löscht ein zweites Mal |

Im Container: `describe()` gibt für `KIND_DELETE` nur `fileId`, `storageId`, `kind` aus, ohne Knoten (QueueService.php:765-771); der Poller ruft `_forget` (poller.py:1748-1750), das `drop_document`, `forget_acl` und `tombstone` schreibt (2287-2314). Eine spätere Inhaltsaufgabe hebt den Grabstein: `is_unchanged` verlangt `deleted_at IS NULL` (repo.py:612-616), `record()` setzt `deleted_at = NULL` (repo.py:480-487). [VERIFIED]

**Folge:** Im Zwischenzustand gewinnt `delete`, egal ob Hook (A) oder Ereignis (B) die Inhaltsaufgabe bringt. Das ist genau 47-19: gelöscht 07:28:51, wiederhergestellt 07:29:36, Lösch-Zeile verarbeitet 07:30:02, danach blieb der Treffer weg. [VERIFIED: Codelesung; gemessen ist nur der Endzustand in 47-19, die Probe muss die Ursache an der Warteschlange zeigen] Die vorhandenen Tests sehen es nicht: `QueueMapperTest.php` prüft nur `requeueAs`; Szenario 7 in integration.yml leert die Warteschlange zwischen Löschen und Wiederherstellen (`drain "${EVENT_DEADLINE}"`); `realchange` wartet über `one_round`; die Messung in docs/reconcile.md:475-480 lief mit geleerter Warteschlange. [VERIFIED]

**Behebung (in beiden Wegen gleich, Empfehlung):**
- Eigene Einreihung, etwa `QueueMapper::enqueueRestored()` und `QueueService::enqueueRestoredFile()`: bei Konflikt Art auf `content` heben, **auch aus `delete`**, `storage_id` und `root_id` aus dem wiederhergestellten Knoten setzen, dann die Auffrischung wie `refreshExisting`. `KIND_RANK` und `enqueue()` bleiben, damit „delete absorbs everything“ für Abgleich, Ausschluss und Löschen gilt.
- Sicher, weil der Aufrufer einen lebenden Knoten aufgelöst hat. Freie `delete`-Zeile wird `content`: der Container hat nie gelöscht, Schnellausfahrt (`is_unchanged`, `replace_acl`, `refresh_meta`, poller.py:1880-1897), keine zweite Extraktion. Beanspruchte `delete`-Zeile wird `content` und `dirty`: der Container löscht noch, die Quittung gibt eine freie `content`-Zeile zurück, der nächste Durchgang extrahiert und hebt den Grabstein. Nebenwirkung: `revocableFileIds` liest die Art zur Quittungszeit („extraction kinds only“, QueueService.php:546-578) und kann ein altes `failed`-Urteil einen Durchgang früher zurücknehmen; harmlos, im Plan benennen. [VERIFIED]
- Alle Wiederherstellungswege nutzen sie: `queueRestore()` (für Ereignis und, unter A, Hook) und `SubtreeExpandJob` mit `kind=content`; dieser Job wird nur von der Wiederherstellung mit `content` geplant (Docblock `EXPANDABLE_KINDS`, SubtreeExpandJob.php:93-100; Erzeuger: FileEventListener.php:296 `KIND_CONTENT`, GroupEventListener.php:285 und ShareEventListener.php:193 `KIND_ACL`, ExclusionService.php:1082 `KIND_DELETE`). [VERIFIED]
- Restrisiko Ordner: ein noch nicht gelaufener Lösch-Teilbaum-Job desselben Ordners kann nach dem Inhalts-Job laufen und Nachkommen wieder auf `delete` setzen; bei mehr als 250 Nachkommen verschränken sich die Bänder (`BATCH_SIZE = 250`, `INTERVAL = 5`, SubtreeExpandJob.php:50, 65). Optionen: wartende Lösch-Teilbaum-Jobs derselben `storage_id` und `ancestor_id` vor dem Planen entfernen, oder als Restrisiko benennen. Ob ein Lösch-Teilbaum im Team Folder Nachkommen findet, hängt am Speicher des groupfolders-Papierkorbs; in shared-storage-64 liegt er auf demselben Speicher (`__groupfolders/trash/%` in `LIVING_SHARED`, shared_storage_64.sh:346). [ASSUMED für getrennte Speicher; Messung an der Warteschlange]
- Unter Weg A und B gleichermaßen ändert sich damit auch der gewöhnliche Papierkorb im Zwischenzustand (heute verloren, danach gefunden). Das ist eine Verbesserung gegen 1.7.2; ob sie zu Kriterium 3 („wirkt weiter wie in 1.7.2“) passt, bestätigt der Owner. [Aufgenommen am 23.12.2026 als D-03 und IDX-17: Entscheidung der Hauptsitzung in Vertretung, vom Owner zu bestätigen.]

## Doppelte Auslösung (IDX-17, beide Wege)

- **Datei:** alle Signale eines Requests (gewöhnlicher Papierkorb: Touch, Hook, Ereignis; groupfolders-Branch-Kopf: Hook, Ereignis) kommen vor dem nächsten Claim, weil der Worker asynchron läuft. Der eindeutige Index lässt eine Zeile zu (QueueMapper.php:204-209). Eine zweite Extraktion gäbe es nur bei einem Claim genau zwischen zwei Aufrufen (dann `dirty`). [VERIFIED: Codelesung]
- **Ordner:** `IJobList::add` mit identischem Argument fügt nur ein, wenn `has()` falsch ist, sonst aktualisiert es (server v34.0.3 lib/private/BackgroundJob/JobList.php:46-78). Ein Job. [VERIFIED]
- **Unter Weg B** gibt es mit dem Branch-Kopf zwei Auslöser weniger als unter A (das Ereignis allein, der Hook bleibt unbeachtet); im gewöhnlichen Papierkorb bleibt es bei Touch und Ereignis wie in 1.7.2.
- **Messweg (D-03):** Backend anhalten, wiederherstellen, zählen: `SELECT COUNT(*) FROM oc_findling_queue WHERE file_id = <id>` gleich 1 und Art `content`; `SELECT COUNT(*) FROM oc_jobs WHERE class = 'OCA\Findling\BackgroundJobs\SubtreeExpandJob' AND argument LIKE '%"ancestor_id":<id>%'` gleich 1; Backend starten; `attempts` aus GET /diagnose vorher und nachher (Extraktion erhöht über `record()`, Schnellausfahrt nicht); `pass finished, claimed=... indexed=...` zwischen zwei Marken summieren. Kontrolle der Kontrolle: zwei echte Schreibvorgänge auf eine Datei müssen zwei Extraktionen zählen. [VERIFIED: Felder `attempts`, `indexedAt`, `deletedAt` in backend/src/findling/api/diagnose.py:98-110]

## Weg A: Brücke über den Hook

> **Verworfen (Owner-Entscheid vom 23.12.2026, Weg B).** Dieser Abschnitt mit allen Unterabschnitten bis „Was Weg A der Probe zusätzlich abverlangt“ ist kein Bauauftrag: kein `connectHook`, kein Slot, keine benannte Ausnahme, kein `test_restore_hook.py`. Er bleibt als Hintergrund stehen, weil das Release-Tor der Phase 51 dem Owner die Frage erneut vorlegt, falls groupfolders die Backports bis dahin nicht veröffentlicht hat (REL-16, D-22).

### Die Schnittstelle

`lib/public/Util.php`, wörtlich gleich in v33.0.12 (413-429), v34.0.3 (392-408), v35.0.4 (397-413) und master (426-442):

```php
	 * @since 4.0.0
	 * @deprecated 21.0.0 use \OCP\EventDispatcher\IEventDispatcher::addListener
	 */
	public static function connectHook($signalClass, $signalName, $slotClass, $slotName) {
		return \OC_Hook::connect($signalClass, $signalName, $slotClass, $slotName);
	}
```

Die OCP-Pakete der Psalm-Matrix tragen sie ebenso: `nextcloud-deps/ocp` v33.0.9 (`OCP/Util.php:425-427`), v34.0.6 (404-406), v35.0.4 (409-411). [VERIFIED: gh api, lesend] Der genannte Ersatz `addListener` hilft auf den veröffentlichten groupfolders-Versionen nicht, sie senden kein typisiertes Ereignis.

### Wie der Server Hooks verteilt

`lib/private/legacy/OC_Hook.php`, v34.0.3, wörtlich (31-57 und 71-103, Kommentare gekürzt):

```php
	public static function connect($signalClass, $signalName, $slotClass, $slotName) {
		if (!array_key_exists($signalClass, self::$registered)) {
			self::$registered[$signalClass] = [];
		}
		if (!array_key_exists($signalName, self::$registered[$signalClass])) {
			self::$registered[$signalClass][$signalName] = [];
		}
		// don't connect hooks twice
		foreach (self::$registered[$signalClass][$signalName] as $hook) {
			if ($hook['class'] === $slotClass && $hook['name'] === $slotName) {
				return false;
			}
		}
		self::$registered[$signalClass][$signalName][] = [
			'class' => $slotClass,
			'name' => $slotName
		];
		return true;
	}

	public static function emit($signalClass, $signalName, $params = []) {
		if (!array_key_exists($signalClass, self::$registered)) {
			return false;
		}
		if (!array_key_exists($signalName, self::$registered[$signalClass])) {
			return false;
		}
		foreach (self::$registered[$signalClass][$signalName] as $i) {
			try {
				call_user_func([ $i['class'], $i['name'] ], $params);
			} catch (Throwable $e) {
				// a failing hook handler must not break the operation that emitted
				// the signal, this includes Errors like TypeError
				self::$thrownExceptions[] = $e;
				Server::get(LoggerInterface::class)->error($e->getMessage(), ['exception' => $e]);
				if ($e instanceof HintException) {
					throw $e;
				}
				if ($e instanceof ServerNotAvailableException) {
					throw $e;
				}
			}
		}
		return true;
	}
```

v33.0.12 unterscheidet sich nur in voll qualifizierten Namen, v35.0.4 nur um `self::$thrownExceptions = [];` in `clear()`. [VERIFIED: diff]

Folgerungen:
1. **Exakter Vergleich auf 33 bis 35:** Emitter `'\OCA\Files_Trashbin\Trashbin'` mit führendem Backslash. `Trashbin::class` ergäbe die Zeichenkette ohne Backslash und träfe nie. Erst master entfernt den Backslash in `connect` und `emit` (master OC_Hook.php:73-75, 124-126). [VERIFIED]
2. **Fehler im Slot:** werden gefangen und mit `$e->getMessage()` als `error` geloggt; die Meldung einer Dateischicht-Ausnahme trägt den Pfad (`NotPermittedException('Invalid path "' . $path . '"')`, server v34.0.3 Node/Folder.php:61). Der Slot muss alles selbst fangen; eine `HintException` würde die Wiederherstellung abbrechen. [VERIFIED]
3. **Statischer Slot:** `call_user_func` mit Klassenzeichenkette ruft statisch; Doppelanmeldung über `===` erkannt. [VERIFIED]
4. **Server master:** `connect()` prüft eine Erlaubnisliste (`private static array $allowList`, Zeile 21) und wirft sonst `throw new \RuntimeException("The signal $signalClass::$signalName is no longer emitted in server. Listening to it is NOOP.");` (Zeile 82); `post_restore` steht nicht darauf. [VERIFIED: server master a8eaa3f0]

### register() oder boot(): Prüfung der Aussage aus 48-UPSTREAM-PRUEFUNG.md

Die Aussage „ein Listener in `boot()` hört eine Wiederherstellung über WebDAV nicht, `register()` läuft für jede aktive App in jedem Request“ habe ich selbst am Quelltext für 33, 34 und 35 nachgelesen und **stimme ihr zu** (am Code, nicht gemessen):

| | v33.0.12 | v34.0.3 | v35.0.4 | master |
|-|----------|---------|---------|--------|
| `runInitialRegistration()` je Request | lib/base.php:744 | lib/base.php:750 | lib/OC.php:828 | lib/OC.php:863 |
| iteriert `getEnabledApps()` | Coordinator.php:48-55 (v34) | dito | Coordinator.php:47-48 | |
| `remote.php` lädt nur Typen | 134-136, Dienst-App 146 | 135-137, 147 | 141-143, 153 | 141-143, 153 |
| `loadApp` bootet | AppManager.php:536 | :497 | :546 | :556 |

[VERIFIED: `git show HEAD:<datei>` je Klon] `php/appinfo/info.xml` hat keinen `<types>`-Block, also lädt `remote.php` Findling nie, `boot()` läuft im WebDAV-Restore nicht. Die Konsole lädt alle Apps (base.php:1128 `$appManager->loadApps();` in v34), deshalb beweist `occ trashbin:restore` nichts über den WebDAV-Weg; die Probe muss über WebDAV wiederherstellen (heute schon so in `realchange`). Wirft `register()`, protokolliert der Coordinator `emergency` und überspringt den Rest dieser App, Registrierungen davor bleiben (Coordinator.php:96-121, v34). Daraus: Anmeldung als **letzte** Anweisung in `register()`, im eigenen `try { } catch (\Throwable)`.

### Erkennen, ob es den Weg gibt
- **Anmelden und das Ergebnis hinnehmen** (empfohlen): 33 bis 35 geben `true` oder beim Duplikat `false`, master wirft; `try/catch (\Throwable)` deckt das und eine fehlende Methode. Eine Anmeldung an einen Emitter, der nie sendet, ist harmlos (nur Zeichenketten gespeichert, keine Klasse geladen). [VERIFIED]
- `method_exists(\OCP\Util::class, 'connectHook')`: immer wahr, sagt nichts. [VERIFIED]
- Ob der Hook kommt, ist zur Anmeldezeit nicht erkennbar; nur die Probe misst es. [VERIFIED: kein OCP-API fragt Emitter ab]
- `\OC_Hook::getHooks()` ist „For unit tests ONLY“ (OC_Hook.php:122-128), gut für den PHPUnit-Wächter. [VERIFIED]
- Protokoll beim Scheitern höchstens `debug`, nur Klassenname; `register()` läuft in jedem Request. [ASSUMED: Empfehlung]

### Vom Pfad zum Knoten, sicher (D-06)
1. `IUserSession::getUser()`; ohne Sitzungsnutzer keine Arbeit, Abgleich trägt.
2. `IRootFolder::getUserFolder($uid)->get($filePath)`: `Folder::get` ruft `getFullPath()` mit `PathHelper::normalizePath` (NUL entfernt, Backslash zu Schrägstrich, doppelte Schrägstriche, PathHelper.php:36-56) und `Filesystem::isValidPath` (lehnt `/../` und abschließendes `/..` ab, Filesystem.php:400-409), sonst `NotPermittedException` (Folder.php:58-64). Das Ergebnis liegt immer unter `/<uid>/files`. [VERIFIED: server v34.0.3]
3. Nicht auflösbar: keine Arbeit, nur Klassenname im Log.
4. Knoten an `queueRestore()`; alle Wächter greifen.
5. Kein Nutzerwechsel; `setVolatileActiveUser` ist per Test auf `Service/ReaderContext.php` beschränkt (backend/tests/test_php_acl_boundary.py). `getUserFolder()->get()` löst einen Pfad auf, keine Kennung; das Register dieses Tests ist nicht berührt. [VERIFIED]

### COMP-03
`Application.php:61-65` und der Klassen-Docblock von `FileEventListener` (30-44) binden den Weg in die Warteschlange an eine Klasse (COMP-03: „ein einziger Ereignisweg, keine Doppel-Pfade“, .planning/milestones/v1.0-REQUIREMENTS.md:14). Empfehlung: Slot in `FileEventListener`, Arbeit über dieselbe `queueRestore()`. [VERIFIED]

### Entwurf der Registrierung und des Slots

```php
// php/lib/AppInfo/Application.php, letzte Anweisung von register(). Entwurf.
// Zeichenketten wörtlich aus groupfolders v22.0.8 TrashBackend.php:202-203 und server v34.0.3 Trashbin.php:603.
		try {
			\OCP\Util::connectHook('\OCA\Files_Trashbin\Trashbin', 'post_restore', FileEventListener::class, 'onPostRestore');
		} catch (\Throwable) {
		}
```

```php
// php/lib/Listener/FileEventListener.php. Entwurf; 'filePath' wörtlich aus TrashBackend.php:205.
	public static function onPostRestore(mixed $params): void {
		try {
			\OCP\Server::get(self::class)->restoredPath($params);
		} catch (\Throwable) {
			// Nothing may reach OC_Hook::emit: it logs the message, and the
			// message of a filesystem error carries the path.
		}
	}

	public function restoredPath(mixed $params): void {
		$path = is_array($params) ? ($params['filePath'] ?? null) : null;
		if (!is_string($path) || $path === '') {
			return;
		}
		$user = $this->userSession->getUser();
		if ($user === null) {
			return;
		}
		try {
			$node = $this->rootFolder->getUserFolder($user->getUID())->get($path);
		} catch (\Throwable $e) {
			$this->logger->warning('Findling: a restored path could not be resolved', [
				'error' => get_class($e),
			]);
			return;
		}
		$this->queueRestore($node);
	}
```

Namen `onPostRestore`, `restoredPath` sind Vorschläge [ASSUMED]. `\OCP\Server::get` ist im Repo schon in Gebrauch (ExAppService.php:924). `getContainer` steht in `BANNED_NAMES` (php/tests/RouteSecurity/AppSurface.php:55-63). Neue Konstruktorparameter ändern den Aufbau in `FileEventListenerTest.php:103-111`. `test_phase33_audit.py` prüft für `FileEventListener.php` (in `PHASE_CLASSES`, Zeile 886) Log-Variablen wie `$path`, `$name`, `$argument` (`FORBIDDEN_LOG_VARIABLES`, 897-916); die genaue Reichweite vor dem Commit am Test prüfen. [VERIFIED: Listen; ASSUMED: Reichweite]

### Benannte Ausnahme, einzig unter Weg A
- Psalm verwirft im Taint-Modus jede Meldung, die nicht mit `Tainted` beginnt: `if ($codebase->taint_flow_graph && !$is_tainted) { return false; }` (vimeo/psalm 6.21.4, src/Psalm/IssueBuffer.php:270-274), ein `DeprecatedMethod` erreicht den Bericht nie. [VERIFIED: gh api] `@psalm-suppress` ist in den analysierten Dateien verboten (`test_the_analysed_php_files_suppress_nothing`, backend/tests/test_php_static_gates.py:285-361). Kein PHP-Gate muss also eine Ausnahme tragen.
- Die Ausnahme im Hausstil (Vorbild backend/tests/test_audit_exceptions.py): Docblock an der einen Stelle (IDX-18, `@deprecated 21.0.0`, warum, ab welchen Ständen sie entfällt, Owner-Kennung nach Art der E-IDs) und ein Python-Wächter, etwa `backend/tests/test_restore_hook.py`: über php/lib ohne Kommentare und Zeichenketten genau ein `connectHook`, nur in `AppInfo/Application.php`, in `register(`, in einem `try`, mit den Literalen `'\OCA\Files_Trashbin\Trashbin'` und `'post_restore'`, kein `emitHook`; Positivkontrolle mit gestageter zweiter Aufrufstelle. Dazu in `RouteSecurityTest` ein Fall, der `\OC_Hook::getHooks()` vor und nach `register()` vergleicht und genau den einen Eintrag verlangt, und eine bewusste Zeile in `php/tests/app-surface.json`. [ASSUMED: Entwurf]

### Was Weg A der Probe zusätzlich abverlangt
- Rot an 1.7.2 mit groupfolders-Release (nur Hook), grün am Kandidaten mit demselben groupfolders.
- Doppelte Auslösung mit dem Branch-Kopf (Hook und Ereignis) schon jetzt messen, nicht erst nach dem Release.
- WebDAV-Weg, nicht occ.
- Unit-Test, dass ein werfendes `connectHook` die übrigen Registrierungen nicht kostet (z. B. die Anmeldung über eine kleine statische Hilfsmethode mit austauschbarem Aufruf testen, oder `register()` zweimal und nach `\OC_Hook::clear()` rufen). [ASSUMED: Testform]

## Weg B: kein Hook-Listener, Ereignis aus groupfolders

### Was im Produkt bleibt und was sich ändert
- Kein neuer Signalweg: `\OCA\Files_Trashbin\Events\NodeRestoredEvent::class` ist registriert (Application.php:85), der Zweig ruft `queueRestore($event->getTarget())` (FileEventListener.php:138-149). Das Ziel der stable-Köpfe ist im Regelfall der echte Knoten, im Fehlerfall ein `NonExisting*`, das ohne Arbeit endet (siehe oben). [VERIFIED]
- Keine abgekündigte Schnittstelle, keine Ausnahme, nichts, was auf Nextcloud 36 brechen kann.
- F-1 muss trotzdem in php/ (QueueMapper, QueueService, SubtreeExpandJob), sonst bleibt Kriterium 2 rot, auch mit dem neuen groupfolders.
- IDX-16 und D-01 sind heute als Hook-Listener formuliert; unter B müssten Anforderung und Entscheidung neu gefasst werden (Owner). [Erledigt am 23.12.2026: IDX-16 und D-01 sind für Weg B neu gefasst.]

### Wie die CI groupfolders heute installiert
- Workflow-Eingabe `install-groupfolders: 'true'` an der Composite-Action `./findling-harness/.github/actions/setup-test-nc` (shared-storage-64.yml:113-120). [VERIFIED]
- Die Action, Schritt „Install the Team folders app“: `./occ app:install groupfolders --force` aus dem App Store; nur wenn das scheitert, ein fester Release-Tarball aus `nextcloud-releases/groupfolders` (stable32 `v20.1.18`, stable33 `v21.0.15`, stable34 `v22.0.6`, stable35 `v23.0.2`), entpackt nach `apps/` (action.yml:354-379). Der Store liefert heute für 33.0.12 `21.0.17`, 34.0.7 `22.0.8`, 35.0.4 `23.0.3` [CITED: 48-UPSTREAM-PRUEFUNG.md, Frage 2]. Die Strecke fährt also heute den Hook-only-Stand und wechselt mit dem nächsten Release ohne Zutun auf Hook und Ereignis.

### groupfolders vom Branch-Kopf installieren, solange kein Release den Fix trägt
- Laufzeitabhängigkeiten: `composer.json` von stable35 hat unter `require` nur `bamarni/composer-bin-plugin` (ein Composer-Plugin für Entwicklungswerkzeuge), keinen `autoload`-Block für `OCA\GroupFolders` (nur `autoload-dev` für `OCP\\`), und `lib/AppInfo/Application.php` lädt keinen `vendor`-Autoloader (grep ohne Treffer). Nextcloud bindet `lib/` einer App ohne Composer-Autoloader über `OC_App::registerAutoloading` ein (Coordinator.php:78 ruft es). Ein `git`-Stand ohne `composer install` reicht also für die PHP-Seite. [VERIFIED: `git show origin/stable35:composer.json`, `:lib/AppInfo/Application.php`; dass `registerAutoloading` ohne Composer-Datei auf `lib/` zeigt: ASSUMED aus dem Namen, nicht gelesen]
- Frontend: `krankerl.toml` baut beim Packen nur `npm ci` und `npm run build`; das Makefile erzeugt `build/main.js`. Ohne Bau fehlen die Skripte der Weboberfläche von groupfolders. WebDAV, `occ groupfolders:*` und der Papierkorb über DAV brauchen sie nicht; ob `occ app:enable` oder ein Seitenaufruf an fehlenden Skripten scheitert, ist nicht geprüft. Die Strecke nutzt nur occ und WebDAV (shared_storage_64.sh). [VERIFIED: Dateien; ASSUMED: Verhalten ohne Bau, im ersten CI-Lauf belegen]
- Einbau-Vorschlag: neue Eingabe der Action, etwa `groupfolders-ref` (leer gleich Store wie heute), die `nextcloud/groupfolders` per `actions/checkout` mit fester Commit-SHA (`ee4447ac...` für stable33, `df8b7e9a...` für stable34, `ae94cacc...` für stable35), `persist-credentials: false` und `path` unter `apps/groupfolders` holt und dann `occ app:enable groupfolders` ruft. Feste SHA statt Branch-Name, damit der Beleg reproduzierbar bleibt und kein fremder neuer Stand ungeprüft in die Strecke läuft; workflow-lint (zizmor, actionlint) prüft die Pins. [ASSUMED: Entwurf; SHAs VERIFIED aus `git rev-parse origin/stable3x`]
- Version: der Branch-Kopf trägt dieselbe `<version>` wie das letzte Release; `occ app:enable` sieht also keine neue Version, Migrationen sind die des Releases plus allem, was seither in `lib/Migration` kam. [ASSUMED: nicht verglichen]
- Sobald ein Release den Fix trägt, entfällt der Umweg; dann reicht der Store, und der Pin auf das alte Release dient der Rotkontrolle.

### Rot und Grün unter Weg B
- **Rot:** groupfolders-Release (Hook only) mit dem Kandidaten: Team-Folder-Wiederherstellung bleibt ohne Abgleich verloren. Das ist der erwartete Zustand für Nutzer alter groupfolders-Versionen; die Probe hält ihn fest (D-11), statt ihn zu beheben.
- **Grün:** groupfolders-Branch-Kopf mit dem Kandidaten: gefunden nach dem nächsten Durchgang.
- **F-1 rot und grün:** Branch-Kopf mit 1.7.2 im Zwischenzustand rot (Lösch-Zeile verschluckt das Ereignis), mit dem Kandidaten grün.
- Ein Rot von Findling am Stand 1.7.2 für den Grundfall gibt es unter B nicht mehr, weil 1.7.2 das Ereignis schon verarbeitet; Kriterium 1 („am Stand 1.7.2 nachweislich rot und am Kandidaten grün“) müsste neu gefasst werden (Rot an groupfolders-Release, Grün an groupfolders mit Ereignis). Owner-Entscheidung. [Erledigt am 23.12.2026: die Kriterien 1 und 2 der Roadmap sind so gefasst.]

### Doku unter Weg B
docs/reconcile.md müsste die Mindestversion nennen: „ab dem ersten groupfolders-Release nach 21.0.17, 22.0.8 und 23.0.3, das die Backports #5325, #5326, #5327 trägt“; die Versionsnummern stehen erst mit dem Release fest (voraussichtlich 21.0.18, 22.0.9, 23.0.4, [ASSUMED]). Darunter: die Wiederherstellung im Team Folder kommt über den nächtlichen Abgleich zurück (Stunde 2 UTC, höchstens einmal je 24 Stunden, `RECONCILE_HOUR = 2`, `RECONCILE_MIN_INTERVAL_HOURS = 24`, backend/src/findling/config.py:682, 686). [VERIFIED: Konstanten]

## Standard Stack

Keine neue Abhängigkeit, weder PHP noch Python, unter keinem der beiden Wege. Bausteine: OCP (`IUserSession`, `IRootFolder`, `IJobList`, `\OCP\Server::get`, unter A `\OCP\Util::connectHook`) und vorhandener Code.

| Baustein | Version im Fenster | Zweck |
|----------|--------------------|-------|
| OCP | 33.0.9, 34.0.6, 35.0.4 (Psalm-Matrix, php.yml:334-337) | Schnittstellen |
| Psalm | 6.21.4 (php/tools/psalm/composer.lock) | Taint-Gate, unverändert |
| nextcloud/coding-standard | aus php/tools/php-cs-fixer | Stil-Gate, unverändert |
| PHPUnit gegen server stable34 | php.yml `SERVER_VERSION: stable34`, `MINIMUM_TESTS: 28` (438, 454) | Unit-Tests |

## Package Legitimacy Audit

Diese Phase installiert keine Pakete. Unter Weg B kommt in der CI ein Git-Stand von nextcloud/groupfolders hinzu; das ist kein Paket aus einem Register, sondern Code des Upstream-Repos, zu pinnen auf Commit-SHA.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| keines | | | | | | |

**Packages removed due to [SLOP] verdict:** keine
**Packages flagged as suspicious [SUS]:** keine

## Architecture Patterns

### System Architecture Diagram

```
Nutzer (WebDAV MOVE trashbin/<uid>/restore, Weboberfläche, occ trashbin:restore)
   |
   v
files_trashbin TrashManager::restoreItem
   |-- gewöhnlicher Papierkorb (Server 33 bis 35)
   |      touch -> NodeTouchedEvent -------------------------------+
   |      Hook post_restore ---------------+ (nur Weg A hört)      |
   |      NodeRestoredEvent ---------------|-------------+         |
   |-- groupfolders                        |             |         |
          Release 21.0.17/22.0.8/23.0.3: Hook only       |         |
          Branch-Köpfe: Hook + Ereignis ---+-------------+         |
          master (NC 36): Ereignis only -----------------+         |
                                           |             |         |
              Weg A: OC_Hook -> statischer Slot          |         |
              Sitzungsnutzer? getUserFolder()->get()     |         |
                                           v             v         v
                              FileEventListener::queueRestore / queue
                              (Mount, Mimetype, Ausschluss, Größe)
                                 Datei                     Ordner
                                   v                         v
                  QueueMapper::enqueueRestored      IJobList::add SubtreeExpandJob
                  (F-1: hebt delete -> content)     (kind=content, dedupliziert)
                                   |<------------------------+ Cron, Bänder 250
                                   v
                         oc_findling_queue (eine Zeile je file_id)
                                   v
                         Poller: Extraktion oder Schnellausfahrt, Grabstein gehoben
                                   v
                         Suche: SearchService::readableFile (je Treffer)
```

### Betroffene Dateien

Unter Weg B entfallen die Zeilen mit „nur Weg A“ (`Application.php`, `app-surface.json`, `RouteSecurity`, `test_restore_hook.py`) und der Slot in `FileEventListener.php`. Dazu kommen ein Wächter „kein `connectHook` unter php/“ (D-04) und im Planungsordner die Notiz zu RUECK-03 und die Freigaben-Datei; die Zuordnung steht in `48-PATTERNS.md`.

```
php/lib/Db/QueueMapper.php                   # beide Wege: enqueueRestored
php/lib/Service/QueueService.php             # beide Wege: enqueueRestoredFile
php/lib/Listener/FileEventListener.php       # beide Wege: queueRestore nutzt enqueueRestored; Weg A: Slot
php/lib/BackgroundJobs/SubtreeExpandJob.php  # beide Wege: kind=content über enqueueRestoredFile
php/lib/AppInfo/Application.php              # nur Weg A: eine geschützte Zeile, letzte in register()
php/tests/Unit/*                             # Tests; jede neue Datei erhöht PHP_FILES_TODAY
php/tests/app-surface.json, RouteSecurity    # nur Weg A
scripts/ci/shared_storage_64.sh              # beide Wege: Phase restore
.github/actions/setup-test-nc/action.yml     # beide Wege: groupfolders festhalten; Weg B zwingend: Branch-Kopf
.github/workflows/shared-storage-64.yml      # Eingaben, Matrix
backend/tests/test_shared_storage_steps.py   # Wächter
backend/tests/test_restore_hook.py (neu)     # nur Weg A
backend/tests/test_measurement_scripts.py    # PHP_TREE_HASH_TODAY, PHP_FILES_TODAY
docs/reconcile.md                            # DOCS-05
```

### Anti-Patterns to Avoid
- `Trashbin::class` als Emitter (Weg A): trifft auf 33 bis 35 nie.
- Anmeldung in `boot()` (Weg A): fehlt in jedem WebDAV-Request.
- Instanz als Slot in `register()` (Weg A): baute den Listener in jedem Request.
- `@psalm-suppress`: überflüssig und verboten.
- `KIND_RANK` ändern: beträfe Abgleich und Ausschluss; der Vorrang gegen `delete` gehört nur zum Aufrufer mit lebendem Knoten.
- Pfad oder Meldung loggen: nur `get_class($e)`.
- groupfolders-Branch per Name statt SHA in die CI (Weg B).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Pfad prüfen | eigene Regex | `getUserFolder($uid)->get($path)` | `normalizePath` und `isValidPath` gelten für jede Dateioperation |
| Teilbaum | Schleife im Listener | `SubtreeExpandJob` (`BATCH_SIZE = 250`, `MAX_SECONDS = 30`, `INTERVAL = 5`) | Bänder, Obergrenze, Cursor |
| Doppelte Jobs | eigene Sperre | `IJobList::add` | dedupliziert (JobList.php:58-76) |
| Doppelte Zeilen | Vorab-SELECT | eindeutiger Index, `insertIgnoreConflict` | Rennen entscheidet die Datenbank |
| Rechteprüfung | Prüfung im Listener | `SearchService::readableFile` | eine Stelle, per Test gezählt |

**Key insight:** Die Wiederherstellung ist kein neuer Weg, sondern ein Eingang in den vorhandenen. Neu ist nur, dass eine Wiederherstellung eine wartende Löschung schlagen darf, und (Weg A) die Anmeldung.

## Gates (beide Wege)

- **Psalm-Taint:** `scripts/ci/psalm_taint_gate.sh` zählt jede SARIF-Meldung; im Taint-Modus nur `Tainted*` (siehe oben). Lokal `scripts/dev/php_gates_docker.sh psalm` (docs/testing.md:66). [VERIFIED]
- **php-cs-fixer:** Regelsatz nextcloud/coding-standard ohne Überschreibung (`no_unused_imports`, `ordered_imports` alphabetisch, Tabs). Lokal nur `scripts/dev/php_gates_docker.sh cs` auf dem LF-Spiegel, nie auf dem CRLF-Arbeitsbaum (docs/testing.md:98-101). [VERIFIED]
- **Routen-Gate, App-Oberfläche:** keine neue Route. `app-surface.json` hält jeden `IRegistrationContext`-Aufruf von `register()`; unter Weg A ruft `RouteSecurityTest` (recordRegistrations, 668-674) dabei die echte `connectHook` des Server-Checkouts. [VERIFIED]
- **Weitere Wächter, die die berührten Dateien lesen:** `test_exclusion_path_space.py` (`FileEventListener.php`, `isExcluded` auf `mountRelativePath`), `test_phase33_audit.py` (Log-Variablen in `FileEventListener.php`, `SubtreeExpandJob.php`, `QueueService.php`), `test_php_acl_boundary.py`, `test_php_static_gates.py`, `test_shared_storage_steps.py` (Matrix `{"stable33": "8.2", "stable35": "8.3"}`, `expect` mit `["fixed", "loop"]`, Text von `phase_realchange`, Push-Pfade). [VERIFIED]
- **PHPUnit lokal:** `scripts/dev/phpunit_docker.sh`, `--filter ...` (docs/testing.md:634-635), Docker. `FileEventListenerTest` baut echte `SettingsService` und `ExclusionService` über gemockten `IAppConfig` (60-127); `QueueMapperTest` simuliert die Tabelle (16-60) und lässt sich für `enqueueRestored` erweitern (freie und beanspruchte `delete`-Zeile, `ocr` bleibt, `acl` wird gehoben, `storage_id`/`root_id` gesetzt). [VERIFIED]

## Die Baumhash-Regel

- `PHP_FILES_TODAY = 148`, `PHP_TREE_HASH_TODAY = "65b995f85849af675d29f33a339a8693082f32a6ae1429603c62f6bc5be80041"` (backend/tests/test_measurement_scripts.py:1655-1656); `PACKAGE_FILES_TODAY = 83`, `PACKAGE_TREE_HASH_TODAY = "c027d6bbf57124fc31d0e3b7231b8eb7747fc1f181b19d8e2629aa6c54263c45"` (3294-3295); geprüft in `test_the_recipe_reproduces_the_tree_hash_of_the_php_half` (3466-3488, `run_the_recipe(REPO_ROOT / "php", "**/*.php")`). [VERIFIED]
- Rezept `docs/measurements/2026-09-vergleichsmessung-m7g/skripte/40b-baumhash.py <root> '<glob>'`: sha256 über die nach POSIX-Pfad sortierte Folge aus Pfad, NUL, sha256 des Inhalts mit CRLF zu LF, Zeilenende; Ausgabe `dateien: N`, `baumhash: H`. [VERIFIED]
- **Falle:** lokal liegt `php/tools/php-cs-fixer/vendor/`; `find php -name "*.php"` zählt 232, ohne `vendor` 148. Nur auf einem Spiegel ohne ignorierte Dateien rechnen. [VERIFIED]
- Befehl im Muster der Phasen 43 und 47 (Rezept plus `find | LC_ALL=C sort | tr -d '\r' | sha256sum`, Positivkontrolle über `git archive HEAD` vor dem Schritt, 43-03-SUMMARY.md:63):

```bash
T=$(mktemp -d)
git ls-files --cached --others --exclude-standard php | tar -cf - -T - | tar -xf - -C "$T"
uv run --project backend python docs/measurements/2026-09-vergleichsmessung-m7g/skripte/40b-baumhash.py "$T/php" '**/*.php'
```
[ASSUMED: genaue Shell-Zeile]
- `PHP_FILES_TODAY` wandert bei jeder neuen `.php`-Datei, auch unter `php/tests`. `PACKAGE_TREE_HASH_TODAY` nur bei Änderungen unter `backend/src/findling`; beide Wege ändern dort nichts. Mit Phase 50 (D-18) rechnet, wer zuletzt merged, neu.

## Die Probe in shared-storage-64 (PRUEF-08, beide Wege)

### Ist-Stand
- Matrix `stable33` (PHP 8.2), `stable35` (8.3), kein stable34; Eingaben `findling_ref`, `expect` (`fixed`, `loop`), `upgrade_to`; Push mit Pfadfilter; Skripte vom laufenden Commit, App-Hälften von `findling_ref`; Backend als Host-Prozess mit `FINDLING_RECONCILE_ENABLED: 'false'` (shared-storage-64.yml:26-132). [VERIFIED]
- Skript: Phasen `setup guard upload reconcile evaluate realchange` (shared_storage_64.sh:105); Nutzer `ss64-ci-a`, `ss64-ci-b`, beide in der Gruppe, kein Nutzer ohne Recht; `hits()` fragt `/ocs/v2.php/search/providers/findling/search` (279-285); `diag()` liest `state`, `deletedAt` (238-257); `one_round()` (485-507); `wait_found()` (785-799); `realchange` nur bei `EXPECT=fixed`, sonst Logzeile „skipped“ (803-807). [VERIFIED]
- Protokoll ohne Zeitstempel: `logging.basicConfig(level=log_level().upper())` (backend/src/findling/main.py:1073). Poller-Rückzug 15 bis 120 s (config.py:311-312). [VERIFIED]

### Entwurf einer Phase `restore`

Nach `upload`, vor `reconcile`, Backend im Modus `quiet`, mit eigener Pflicht-Erwartung `RESTORE_EXPECT`, ohne Verzweigung nach `EXPECT`, nie übersprungen. Unter A und B gleich gebaut; welche Kombination welches Ergebnis erwarten muss, legt die Tabelle am Ende fest.

| Teil | Schritte | Messpunkte |
|------|----------|------------|
| (a) Grundfall Team Folder, ohne Abgleich | Datei in T05 hochladen, indiziert abwarten; per WebDAV löschen; warten, bis `deletedAt > 0`; per WebDAV-MOVE wiederherstellen; bis zu N Durchgänge warten | Zeile in `oc_findling_queue` und Art; danach `state`, `deletedAt`, `indexedAt`; Treffer für beide Mitglieder |
| (b) Zwischenzustand 47-19 | `backend_stop`; löschen; an der Tabelle `kind = 'delete'` sehen; wiederherstellen; Art lesen; `backend_start quiet`; warten, bis die Zeile weg ist und zwei Durchgänge danach liefen; urteilen, nach weiteren 150 s noch einmal | Art vor dem Start (`delete` gleich verschluckt, `content` gleich behoben); `deletedAt` mit Zeitpunkt nach der Wiederherstellung gleich verloren |
| (c) Negativprobe | dritter Nutzer `ss64-ci-x` ohne Gruppe mit eigener Datei und eigenem Marker | Fremder: Team-Folder-Marker 0, eigener Marker 1 (die Suche des Fremden funktioniert, das Nein ist nicht leer); Mitglied: 1 |
| (d) Ordner | `T06/restore-dir/` mit drei Dateien; löschen; Lösch-Teilbaum abarbeiten; wiederherstellen; `occ background-job:worker 'OCA\Findling\BackgroundJobs\SubtreeExpandJob'` bis `oc_jobs` leer ist | drei Zeilen `content`, drei Treffer |
| (e) gewöhnlicher Papierkorb | Datei und Ordner im Home von Mitglied a, wie (a) und (b) | eine Zeile, ein Job, `attempts` genau +1; (a) ist an jedem Stand grün (Positivkontrolle wie 1.7.2) |
| (f) Versionen, ohne Papierkorb | Matrix 33, 34, 35; zum Schluss `occ app:disable files_trashbin`, Datei anlegen und löschen, Treffer kommt und geht, `data/nextcloud.log` ohne `Error during app service registration` und ohne Findling-Fehler; wieder aktivieren | Start fehlerfrei |
| (g) nicht überspringbar | Phase in der Standardliste; feste Abschlusszeile mit `RESTORE_EXPECT`; Python-Wächter: Phase in der Liste, Pflichtprüfung der Erwartung, keine `skip`-Zeile, Workflow reicht die Eingabe durch; Positivkontrolle über gestagete Skriptkopie ohne Phase | |

Bausteine:
- **Kein Abgleich:** zwischen den Marken der Phase darf `reconcile round walked` nicht vorkommen. [VERIFIED: Muster aus `one_round`]
- **Scheintreffer:** im Zwischenzustand zeigt die Suche das alte Dokument; `wait_found` wäre dort schon zufrieden. Erst urteilen, wenn die Zeile weg ist **und** nach der Wiederherstellung ein `pass finished` mit `claimed>=1` steht; zweimal mit Abstand größer 120 s. [VERIFIED: 47-19-SUMMARY.md, poller.py]
- **Zeitstempel:** `deletedAt` und `indexedAt` aus GET /diagnose schreibt der Worker; dazu die Wanduhr an jeder Marke. `diag()` um `indexedAt` und `attempts` erweitern. Für Zeitstempel je Protokollzeile die Ausgabe von `backend_start` durch einen Filter leiten; die übrigen Phasen greppen ohne Zeilenanker (`sed -n 's/.*pass finished, ...'`), vor dem Umbau Zeile für Zeile prüfen. [VERIFIED: Muster]
- **Signal-Detektor (D-19):** vor der Probe `grep -c "'post_restore'" apps/groupfolders/lib/Trash/TrashBackend.php`, `grep -c 'new NodeRestoredEvent' apps/groupfolders/lib/Trash/TrashBackend.php` und die Version aus `occ app:list` ausgeben; passt die erwartete Kombination nicht, bricht die Probe mit klarer Meldung ab. Damit steht ohne Findling fest, welches Signal welche Version sendet. [VERIFIED: Zeichenketten aus den vier Ständen]
- **groupfolders festhalten:** für die Release-Seite fester Tarball (Muster action.yml:375-377; dass 21.0.17, 22.0.8, 23.0.3 unter `nextcloud-releases/groupfolders` liegen: ASSUMED), für die Ereignis-Seite Branch-Kopf per SHA (Weg B zwingend, Weg A für die Messung der Doppelauslösung).
- **Hintergrundjobs:** Wartebudget nach Jobzeilen und Zeit, nicht nach Aufrufen (Schwäche von `run_crawl`, 47-18-SUMMARY.md:88); SQLite-Sperre mit Wiederholung wie in `occ()`. [VERIFIED]
- **Neustart:** Umschalter nur ohne `armed.marker` (shared_storage_64.sh:441-452), sonst 412-Fenster (CI-Lauf 46949839221). [VERIFIED]

### Erwartungen je Kombination

Unter Weg B entfallen die beiden Zeilen „Kandidat A“. Es gelten die Zeilen für v1.7.2 (mit Release und mit Zweigkopf) und für „Kandidat B“ (mit Zweigkopf: Grün; mit Release: die dokumentierte Grenze aus D-04).

| findling | groupfolders | (a) Grundfall TF | (b) Zwischenzustand TF | (e) gew. Papierkorb (a)/(b) | Rolle |
|----------|--------------|------------------|------------------------|-----------------------------|-------|
| v1.7.2 | Release (Hook only) | verloren | verloren | gefunden / verloren | Rot für A; Ist-Zustand |
| Kandidat A | Release | gefunden | gefunden | gefunden / gefunden | Grün für A |
| Kandidat A | Branch-Kopf (Hook + Ereignis) | gefunden, eine Zeile | gefunden | wie oben | Doppelauslösung unter A |
| v1.7.2 | Branch-Kopf | gefunden | verloren | gefunden / verloren | Rot für F-1 unter B |
| Kandidat B | Branch-Kopf | gefunden | gefunden | gefunden / gefunden | Grün für B |
| Kandidat B | Release | verloren | verloren | gefunden / gefunden | Grenze unter B, dokumentiert; Rückfall per `one_round` zeigen |

[ASSUMED: Erwartungen aus der Codelesung; genau diese Tabelle soll die Probe bestätigen oder widerlegen]

### Rotlauf: Wege und Kosten

| Weg | Wie | Kosten | Bewertung |
|-----|-----|--------|-----------|
| `findling_ref=v1.7.2` | Dispatch mit `findling_ref=v1.7.2`, `expect=fixed`, Restore-Erwartung passend zur Tabelle; Muster der Positivkontrolle an v1.7.1 | ein Lauf je Bein, bis 120 min je Bein, eine Freigabe | empfohlen; `git diff v1.7.1 v1.7.2 -- php/lib` leer, seit v1.7.2 keine Änderung an `FileEventListener`, `Application`, `enqueue`/`refreshExisting` (QueueMapper erst ab Zeile 889 geändert) [VERIFIED: git diff] |
| Schalter im Produkt | Konfigurationswert gegen den Listener | Code nur für Tests | nicht empfohlen |
| Upgrade-Muster | Release-Assets v1.7.2 (`findling.tar.gz`, `.sig`, `findling_backend.tar.gz` liegen am Release), Rot, Upgrade, Grün | bis 150 min je Bein | gründlichster Beleg, als Zusatz |

Am Rotlauf zusätzlich `one_round` und `wait_found`: die nächtliche Selbstheilung holt die Datei zurück (D-04).

### Fallen
1. **Pfadfilter:** ein Push ohne passenden Pfad löst nicht aus (47-18). Neue Pfade aufnehmen (die Action-Datei, falls geändert) und den Beleg per Dispatch planen. [VERIFIED: 47-18-SUMMARY.md:20, 32]
2. **Wartebudget zählt Aufrufe:** neue Phase von Anfang an nach Jobzeilen.
3. **groupfolders aus dem Store** wechselt mit dem nächsten Release von selbst.
4. **Docker lokal seriell:** gerade laufen `findling-harp-proxy` und `findling-harp-nextcloud` (`docker ps` in dieser Sitzung); vor jedem lokalen Lauf mit der Hauptsitzung klären (D-16).
5. **Matrix ohne stable34:** IDX-18 verlangt 33, 34, 35; stable34 aufnehmen (Wächter `test_the_matrix_runs_the_floor_and_the_version_of_the_reporter` geht mit) oder leichter eigener Job nur für Start und Papierkorb aus.
6. **Push bricht Lauf ab:** shared-storage-64.yml trägt keine `concurrency`-Gruppe (gelesen); trotzdem vor jedem Push prüfen.

## docs/reconcile.md (DOCS-05)

- Abschnitt `## Die Wiederherstellung aus dem Papierkorb: was sofort passiert`, docs/reconcile.md:451-488: nennt nur `NodeRestoredEvent`, Teilbaum-Job und die Messung vom 03.09.2026 mit geleerter Warteschlange. [VERIFIED]
- Keine englische oder französische Fassung (`docs/reconcile*` ist nur `reconcile.md`). [VERIFIED]
- Gemeinsam für beide Wege: Zwischenzustand (Wiederherstellung schlägt wartende Löschung, gemessen mit Zeitstempeln); Ordner nach dem nächsten Cron-Lauf des Teilbaum-Jobs und dann dem Poller; gewöhnlicher Papierkorb ohne doppelte Arbeit (gemessen); Rückfall Abgleich Stunde 2 UTC, höchstens einmal je 24 Stunden; die Tabelle vom 03.09.2026 ergänzen, nicht umschreiben.
- Weg A: groupfolders bis 21.0.17, 22.0.8, 23.0.3 sendet nur `post_restore`, Findling hört darauf; neuere senden zusätzlich oder nur das Ereignis, beides führt in dieselbe Einreihung; auf einer Instanz, die den Hook nicht sendet oder nicht annimmt (Nextcloud 36), trägt das Ereignis oder der Abgleich.
- Weg B: Mindestversion von groupfolders (erstes Release mit den Backports), darunter Abgleich als Weg zurück.

## Security Domain

Unter Weg B entfallen die Bedrohungen, die nur Weg A betreffen (T-1 bis T-4, T-6, T-8, T-11, T-12), und in der ASVS-Tabelle die Zeile V5 zu `filePath`. Es gelten T-5, T-7, T-9, T-10 und T-13.

`security_enforcement` nicht gesetzt, gilt als an; ASVS Level 1, Block bei hoch.

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | nein | |
| V3 Session Management | nein (A liest nur `getUser()`) | |
| V4 Access Control | ja | `SearchService::readableFile` (740-742), `readableNode` (753-758), Vorfilter aus dem Mount-Cache, kein Nutzerwechsel |
| V5 Input Validation | ja unter A | `filePath` nur über `getUserFolder($uid)->get()`, `is_string`, nicht leer |
| V7 Logging | ja | nur `get_class($e)` |
| V11 Business Logic | ja | Vorrang gegen `delete` nur mit lebendem Knoten |
| V12 Files and Resources | ja | Teilbaum in Bändern, ein Job je Ordner |

| # | Bedrohung | STRIDE | Weg | Vorhanden | Plan muss liefern |
|---|-----------|--------|-----|-----------|-------------------|
| T-1 | Pfadüberschreitung in `filePath` | Tampering | A | `normalizePath`, `isValidPath` | Auflösung nur über die Dateischicht; Test mit `'/../x'`, NUL |
| T-2 | Pfad eines anderen Nutzers | Information Disclosure | A | Auflösung unter `/<uid>/files` | Test |
| T-3 | Kein Sitzungsnutzer | Elevation | A | | früher Ausstieg |
| T-4 | Sitzungsnutzer ungleich Nutzer des Eintrags | Spoofing | A | Indexierung gibt keine Sicht frei | als niedrig benennen |
| T-5 | Wiederhergestellte Datei für Nutzer ohne Recht auffindbar | Information Disclosure | A, B | Rechteprüfung je Treffer, auf eine Stelle gezählt | Negativprobe mit eigener Positivkontrolle; Shell-Kontrolle mit gestubbter Antwort macht die Probe rot |
| T-6 | Pfad im Nextcloud-Protokoll über `OC_Hook::emit` | Information Disclosure | A | Muster in `handle()` | Slot fängt alles; Test mit Logger, der jede Meldung mit `/` ablehnt |
| T-7 | Riesiger Ordner | DoS | A, B | `SubtreeExpandJob`, Dedup | nichts im Klick |
| T-8 | Fremde App sendet den Hook mit beliebigem Pfad | Spoofing | A | wie T-1, T-2 | niedrig: Wirkung wie ein Touch |
| T-9 | Vorrang gegen `delete` lässt Dokument im Index, obwohl Datei wieder weg | Tampering | A, B | Rechteprüfung filtert, späteres `delete` hebt wieder, Abgleich räumt | Test Wiederherstellen dann Löschen (Löschen gewinnt) |
| T-10 | Wiederherstellung hebelt Ausschluss aus | Tampering | A, B | `queue()` fragt Ausschlüsse (444-456), `describe()` macht ausgeschlossene Inhaltsaufgaben zu Löschaufträgen | Test |
| T-11 | Anmeldung wirft und kostet andere Registrierungen | DoS | A | Coordinator fängt | zuletzt und im `try` |
| T-12 | `HintException` aus dem Slot bricht die Wiederherstellung ab | DoS | A | `emit` wirft sie weiter | Slot wirft nie |
| T-13 | Unsignierter groupfolders-Stand aus Git in der CI | Tampering (Lieferkette der Prüfstrecke) | B | Release-Tarball heute ungesigniert geprüft | feste Commit-SHA, `persist-credentials: false`, nur in CI, nie im Produkt |

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Docker Desktop | PHPUnit, Psalm, php-cs-fixer, Harness | ja, belegt durch zwei laufende Container | 29.5.2, VM 6,2 GB | nur seriell nach Absprache |
| PHP auf dem Host | Gates | nein | | über `scripts/dev/*_docker.sh` |
| uv | Python-Gates, Baumhash | ja | 0.11.7 | |
| git | Diff, Spiegel | ja | 2.54.0 | |
| jq | Gate-Skripte, Strecke | ja | 1.8.1 | |
| sqlite3 | Strecke lokal | nein | | CI; lokal über `NCSQL`/`STATEDB` |
| gh | nur lesend | ja | 2.92.0 | |

Nur in CI: die Probe mit echter groupfolders-App, die Matrix 33, 34, 35. Lokal: PHPUnit, Psalm, php-cs-fixer (Docker, seriell), Python-Wächter und Baumhash (uv). Jeder Dispatch und jeder Push ist ein eigener Owner-Kontrollpunkt.

## Validation Architecture

Unter Weg B entfallen die Zeilen mit Weg „A“ (Hook mit Datei- und Ordnerpfad, `connectHook` zuletzt und im `try`, `register()` meldet den einen Hook an). An ihre Stelle tritt für IDX-18 ein Wächter, dass unter php/ kein `connectHook` steht (D-04), mit eigener Positivkontrolle. Für IDX-19 (Ordner mit wartenden Lösch-Aufträgen) und für die Messung von F-1 vor der Behebung (D-06) fehlen hier eigene Zeilen; die Planung ergänzt sie.

`workflow.nyquist_validation` steht auf `false`; der Abschnitt steht hier, weil der Auftrag ihn verlangt.

| Property | Value |
|----------|-------|
| Framework | PHPUnit gegen server stable34; pytest über uv |
| Config file | php/phpunit.xml, backend/pyproject.toml |
| Quick run | `scripts/dev/phpunit_docker.sh --filter QueueMapper`; `cd backend && uv run pytest -q tests/test_shared_storage_steps.py` |
| Full suite | `scripts/dev/phpunit_docker.sh`; `cd backend && uv run pytest -q > <scratchpad>/pytest.txt 2>&1; echo "exit=$?"` |

| Req ID | Behavior | Weg | Test Type | Command | File |
|--------|----------|-----|-----------|---------|------|
| IDX-16 / SC2 | `enqueueRestored`: freie und beanspruchte `delete` werden `content`; `ocr` bleibt; Kennungen gesetzt; `enqueue` lässt `delete` stehen | A, B | unit | `--filter QueueMapper` | erweitern QueueMapperTest.php |
| IDX-16 | `queueRestore` und `SubtreeExpandJob` (`content`) nutzen `enqueueRestored`; `NonExistingFile` als Ereignisziel ohne Arbeit und ohne Pfad im Log | A, B | unit | `--filter FileEventListener`, `--filter SubtreeExpandJob` | erweitern |
| IDX-16 | Hook mit Datei- und Ordnerpfad; `'/../x'`, NUL, leer, kein Nutzer, Nicht-Array | A | unit | `--filter FileEventListener` | erweitern |
| IDX-16, PRUEF-08 | Kombinationstabelle oben | A, B | e2e CI | Dispatch shared-storage-64 | neu: Phase `restore` |
| IDX-17 | eine Zeile, ein Job, `attempts` +1 | A, B | e2e CI | wie oben, Teil (e) | neu |
| IDX-18 | genau ein `connectHook`, zuletzt, im `try`, richtige Literale; `boot()` leer | A | static | `uv run pytest -q tests/test_restore_hook.py` | neu |
| IDX-18 | `register()` meldet genau den einen Hook an | A | unit | `--filter RouteSecurity` | erweitern |
| IDX-18 | Start auf 33, 34, 35 und ohne Papierkorb | A, B | e2e CI | Matrix oder leichter Job | neu |
| IDX-18 | Psalm, php-cs-fixer | A, B | gate | `scripts/dev/php_gates_docker.sh psalm` und `cs` | vorhanden |
| PRUEF-08 | Phase nicht überspringbar, Negativprobe vorhanden | A, B | static | `uv run pytest -q tests/test_shared_storage_steps.py` | erweitern |
| SC7 | Baumhash | A, B | static | `-k tree_hash` auf Spiegel | vorhanden |

**Sampling:** je Commit gefilterter PHPUnit-Lauf, betroffene Wächter, ruff, pyright, vulture, Baumhash; je Welle volle Suiten und PHP-Gates; Phasentor die CI-Läufe mit Freigabe.
**Wave 0 Gaps:** Phase `restore` und Wächter; `diag()` mit `indexedAt`, `attempts`; dritter Nutzer; groupfolders-Pin in der Action; unter Weg B statt `test_restore_hook.py` der Wächter „kein `connectHook` unter php/“.

## Assumptions A-01 bis A-04

| Annahme | Urteil | Beleg |
|---------|--------|-------|
| A-01 nur php/ | **bestätigt mit Erweiterung**, für beide Wege: Container unverändert (repo.py:480-487, 612-616); aber neben dem Signal braucht es F-1 im QueueMapper und in `SubtreeExpandJob`; keine Migration (Spalten vorhanden, QueueMapper.php:229-237). Außerhalb von php/ ändern sich scripts/ci, Action, Workflow, backend/tests, docs; `PACKAGE_TREE_HASH_TODAY` bleibt | QueueMapper.php:178-185, 272-323 |
| A-02 keine Oberfläche | **bestätigt** | keine nutzersichtbare Zeichenkette |
| A-03 Rotlauf an 1.7.2 | **bestätigt mit günstigerem Weg** (`findling_ref=v1.7.2`) und **Einschränkung**: rot nur mit groupfolders ohne Ereignis; unter Weg B ist 1.7.2 im Grundfall mit dem Branch-Kopf grün, rot bleibt dort nur der Zwischenzustand | git diff; Release-Assets |
| A-04 Paarungen | **bestätigt** (`min-version` gleich `max-version` 33, 34, 35); master gehört zu 36 | info.xml:24, 44 |

## Common Pitfalls

1. **Lösch-Zeile verschluckt die Wiederherstellung** (beide Wege): Art nach dem Wiederherstellen `delete`, `deletedAt` nach dem Zeitpunkt; Abhilfe F-1.
2. **Emitter ohne Backslash** (A): Slot wird nie gerufen; Literal und Wächter.
3. **Anmeldung in `boot()`** (A): WebDAV hört nichts.
4. **Pfad im Protokoll** (A): Slot fängt alles.
5. **Scheintreffer** (beide): erst nach verschwundener Zeile und Durchgang urteilen, zweimal.
6. **groupfolders-Version wandert** (beide): festhalten, Signale zählen.
7. **Baumhash über vendor** (beide): Spiegel.
8. **Konstruktor von FileEventListener** (A): Test im selben Commit.
9. **Branch-Kopf ohne Frontend** (B): nur occ und WebDAV benutzen; im ersten Lauf belegen, dass `app:enable` gelingt.

## Code Examples

```php
// php/lib/Listener/FileEventListener.php:138-156
			if ($event instanceof NodeRestoredEvent) {
				...
				$this->queueRestore($event->getTarget());
				return;
			}
		} catch (\Throwable $e) {
			// The type name and nothing else. The message of a filesystem
			// exception carries the path of the file it failed on.
			$this->logger->warning('Findling: an event could not be turned into queued work', [
				'error' => get_class($e),
			]);
		}
```

```php
// php/lib/Listener/FileEventListener.php:290-297
	private function queueRestore(Node $node): void {
		if (!$node instanceof Folder) {
			$this->queue($node, true);
			return;
		}

		$this->expandFolder($node, QueueMapper::KIND_CONTENT);
	}
```

```bash
# scripts/ci/shared_storage_64.sh:279-285
hits() {  # $1 user, $2 term; the number of findling entries, "error" on failure
	${CURL} -sfS -G -u "$1:${PASS}" \
		-H 'OCS-APIRequest: true' -H 'Accept: application/json' \
		--data-urlencode "term=$2" --data-urlencode 'limit=100' \
		"${NC_URL}/ocs/v2.php/search/providers/findling/search" \
		| jq -r '.ocs.data.entries | length' | tr -d '\r' || printf 'error'
}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Hook `post_restore` | `NodeRestoredEvent` (`@since 28.0.0`, apps/files_trashbin/lib/Events/NodeRestoredEvent.php) | Server: Ereignis seit 28, Hook in master entfernt; groupfolders: Ereignis auf stable-Köpfen ab 10.12.2026 [CITED: 48-UPSTREAM-PRUEFUNG.md] und master | Hook ist nur noch Brücke |
| `OC_Hook::connect` nimmt jedes Signal | master: Erlaubnisliste, sonst `RuntimeException` | server master | Anmeldung unter A muss geschützt sein |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `Filesystem::getRoot()` ist im DAV-Restore `/<uid>/files` (drei Signale im gewöhnlichen Papierkorb) | Server-Tabelle | Signalzählung anders, Ergebnis gleich |
| A2 | Kein Aufrufer außerhalb des Servers ruft `restoreItem` ohne Sitzung | Nutzerkontext | solche Wiederherstellungen nur über den Abgleich (A) |
| A3 | `NonExistingFolder` ohne FileInfo wirft bei `getMountPoint()` oder liefert den echten Mount | Ziel des Ereignisses | beides sicher; nur Protokollzeile anders |
| A4 | Lösch-Teilbaum bei getrenntem groupfolders-Speicher | F-1 | Ordner-Zwischenzustand anders; Probe misst |
| A5 | Tarballs 21.0.17, 22.0.8, 23.0.3 unter nextcloud-releases/groupfolders | Probe | Pin anders lösen |
| A6 | groupfolders aus Git ohne Frontend lässt sich per occ aktivieren und per WebDAV bedienen | Weg B | Bau-Schritt `npm ci`, `npm run build` nötig |
| A7 | `OC_App::registerAutoloading` bindet `lib/` ohne Composer-Datei ein | Weg B | `composer dump-autoload` im Checkout nötig |
| A8 | Versionsnummern der nächsten groupfolders-Releases | Weg B Doku | Doku erst nach Release schreiben |
| A9 | Psalm findet am neuen Code keinen Taint-Fluss | Gates | Fund beheben |
| A10 | Reichweite der Log-Variablen-Prüfung | Weg A Slot | Variablennamen anpassen |
| A11 | Namen `onPostRestore`, `restoredPath`, `enqueueRestored`, `test_restore_hook.py` | Entwürfe | nur Namen |
| A12 | Shell-Zeile des Baumhash-Spiegels | Baumhash | Positivkontrolle fängt es |
| A13 | Erwartungstabelle der Kombinationen | Probe | genau das misst die Probe |
| A14 | Protokollstufe `debug` beim Scheitern der Anmeldung | Weg A | Lärm oder fehlender Hinweis |

## Open Questions (RESOLVED)

1. **Weg A oder B** (Vertretung des Owners). Unter B sind IDX-16, D-01 und Kriterium 1 neu zu fassen. [Entschieden am 23.12.2026: Weg B, Owner; die Neufassungen liegen vor.]
2. **Gehört der Zwischenzustand des gewöhnlichen Papierkorbs und der Ordner in diese Phase?** Gleiche Ursache, gleiche Behebung; Empfehlung aufnehmen, Owner bestätigt die geänderte Wirkung gegen 1.7.2. [Ja: D-03 und D-05, IDX-17 und IDX-19; Vertretung, vom Owner zu bestätigen.]
3. **Wartende Lösch-Teilbaum-Jobs eines wiederhergestellten Ordners entfernen oder als Restrisiko benennen?** [D-05: mitbehandeln, wenn es einen sauberen Weg gibt; sonst benanntes Restrisiko mit eigenem Test und Meldung an die Hauptsitzung. Gefunden: Lebensprüfung im Teilbaum-Job, 48-03-PLAN.md.]
4. **stable34 in der schweren Strecke oder leichter eigener Job?** [D-12: leichter eigener Auftrag, wenn die schwere Strecke dadurch nicht länger wird.]
5. **Unter A: Owner-Kennung für die benannte Ausnahme?** [Entfällt unter Weg B.]
6. **Wann erscheinen 21.0.18, 22.0.9, 23.0.4?** Nicht ermittelbar; bestimmt, wie lange A Nutzen stiftet und wann B ohne Branch-Kopf auskommt. [Abgefangen über D-22: das Release-Tor der Phase 51 prüft es.]

## Sources

### Primary (HIGH confidence)
- groupfolders v21.0.17, v22.0.8, v23.0.3, master (lokale Klone); origin/stable33 ee4447ac, origin/stable34 df8b7e9a, origin/stable35 ae94cacc (eigener `git fetch --depth 1`, inhaltsgleich mit scratchpad/upstream/check/TrashBackend-stable3x.php): `appinfo/info.xml`, `lib/Trash/TrashBackend.php`, `composer.json`, `lib/AppInfo/Application.php`, `krankerl.toml`, `Makefile`
- nextcloud/server v33.0.12, v34.0.3, v34.0.7, v35.0.4, master: `apps/files_trashbin/lib/{Trashbin.php, Storage.php, Command/RestoreAllFiles.php, Sabre/AbstractTrash.php, Events/NodeRestoredEvent.php}`, `lib/public/Util.php`, `lib/private/legacy/OC_Hook.php`, `lib/private/Files/{View.php, Filesystem.php, Node/Folder.php, Node/Node.php, Node/NonExistingFile.php, Node/NonExistingFolder.php, Node/HookConnector.php, Utils/PathHelper.php, Cache/Cache.php}`; per `git show`: `lib/base.php` (33, 34), `lib/OC.php` (35, master), `remote.php`, `lib/private/App/AppManager.php`, `lib/private/AppFramework/Bootstrap/Coordinator.php`, `lib/private/BackgroundJob/JobList.php`
- nextcloud-deps/ocp v33.0.9, v34.0.6, v35.0.4 `OCP/Util.php`; vimeo/psalm 6.21.4 `src/Psalm/IssueBuffer.php` (gh api, lesend)
- Repo: php/lib, php/tests, backend/src/findling, backend/tests, scripts/ci, .github/workflows/shared-storage-64.yml, php.yml, integration.yml Szenario 7, .github/actions/setup-test-nc/action.yml, docs/reconcile.md, docs/testing.md

### Secondary (MEDIUM confidence)
- 48-UPSTREAM-PRUEFUNG.md (zweite unabhängige Lesung; Tracker-Angaben #5218, #5287, #5325 bis #5327, Store-Stände übernommen, nicht selbst geprüft)
- 47-VOLLTEST.md, 47-19-SUMMARY.md, 47-18-SUMMARY.md, 43-03-SUMMARY.md

### Tertiary (LOW confidence)
- keine Websuche

## Metadata

**Confidence breakdown:**
- Signale je Version, Ziel des Ereignisses, Hook-Verteilung, register gegen boot: HIGH (Quelltext gelesen, mit zweiter Lesung übereinstimmend)
- F-1: HIGH als Codelesung, nicht gemessen
- Weg B, Installation vom Branch-Kopf: MEDIUM (Abhängigkeiten gelesen, Verhalten ohne Frontend nicht geprüft)
- Probe: MEDIUM (Entwurf)

**Research date:** 2026-12-23
**Valid until:** bis zum nächsten groupfolders-Patch-Release, dann Signale neu messen; sonst 30 Tage

## Vergleich der Wege A und B (neutral, ohne Entscheidung)

Entschieden am 23.12.2026: Weg B (Owner). Die Tabelle bleibt als Grundlage des Entscheids und für die Wiedervorlage am Release-Tor der Phase 51 stehen.

| Gesichtspunkt | Weg A: Brücke über den Hook | Weg B: nur Ereignis aus groupfolders |
|---------------|-----------------------------|--------------------------------------|
| Produktcode | F-1 plus Anmeldung in `register()`, statischer Slot, Pfadauflösung, Unit-Tests dafür | nur F-1 |
| Abgekündigte Schnittstelle | ja, eine Stelle, benannt, mit Wächter | keine |
| CI-Aufwand | Probe; Release und Branch-Kopf von groupfolders für Rot, Grün und Doppelauslösung | Probe; Branch-Kopf in die Action einbauen, solange kein Release den Fix trägt |
| Nutzer mit groupfolders 21.0.17, 22.0.8, 23.0.3 | Wiederherstellung nach dem nächsten Durchgang | wie 1.7.2: erst nach dem nächtlichen Abgleich, dokumentiert |
| Nutzer mit groupfolders-Release nach den Backports | Hook und Ereignis, eine Zeile, eine Extraktion | Ereignis, wie gewöhnlicher Papierkorb |
| Zwischenzustand 47-19 | behoben durch F-1 | behoben durch F-1 |
| Nextcloud 36 (nicht im Fenster) | Anmeldung wirft, Schutz fängt; Ereignis trägt | nichts zu tun |
| Risiko | Fehler in Slot oder Anmeldung trifft jede Wiederherstellung; Pfad als Eingabe von außen (T-1 bis T-8, T-11, T-12) | groupfolders aus Git in der CI (T-13); Abhängigkeit vom Release-Takt upstream |
| Anforderungen und Entscheidungen | wie formuliert (IDX-16, D-01) | IDX-16, D-01 und Kriterium 1 neu fassen |
| Lebensdauer | entfällt, sobald die verbreiteten Instanzen groupfolders mit Ereignis fahren | dauerhaft |
