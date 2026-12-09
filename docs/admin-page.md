# Die Statusseite: welche Zahl woher kommt und was die vier Schalter tun

Diese Seite beschreibt die Verwaltungsansicht von Findling (ADM-01 bis ADM-04):
den Deckungsgrad, die Vorab-Schätzung, die Fehlerliste, die Diagnose einer
einzelnen Datei und die vier Schalter. Sie ist für zwei Leser geschrieben. Für
den Admin, der eine Zahl auf der Seite nachrechnen will, bevor er ihr glaubt, und
der wissen muss, was ein Schalter anrichtet, bevor er ihn umlegt. Und für den
Entwickler, der in einem Jahr auf eine Zahl stößt, die nicht zu einer anderen
passt, und sonst annehmen müsste, das sei ein Fehler.

Der Grund, aus dem es diese Seite überhaupt gibt, steht in
`.planning/research/PITFALLS.md`: das Vorgängerprojekt ist nicht daran
gescheitert, dass es nichts gefunden hat, sondern daran, dass niemand sagen
konnte, warum. Eine Statusanzeige, die "verbunden" meldet, während die Hälfte des
Bestands nie gelesen wurde, ist schlimmer als keine. Der Leitsatz dieser Seite
ist deshalb: sie sagt nie "nicht indexiert", wenn sie "ich weiß es gerade nicht"
meint.

## Wo die Seite liegt und wer sie sieht

Die Seite ist eine eigene Sektion in den Verwaltungseinstellungen und liegt unter
`/settings/admin/findling`. Sichtbar ist sie für angemeldete Administratoren und
für niemanden sonst.

Dieser Schutz ist eine Abwesenheit und keine Zutat: die Routen der Seite tragen
`FrontpageRoute` und ausdrücklich keines der Attribute `NoAdminRequired`,
`PublicPage` oder `NoCSRFRequired`. Erst dadurch verlangt die
`SecurityMiddleware` von Nextcloud einen angemeldeten Admin plus das
Anfrage-Token der Sitzung. Genau das hält `test_php_trust_boundary.py` fest, weil
sich eine Abwesenheit leichter versehentlich auflöst als eine Zeile Code. Der
praktische Nebeneffekt: die Seite ist von außen nicht per `curl` mit
Zugangsdaten erreichbar, weil das Token fehlt. Wer die Antwort ohne Browser
braucht, nimmt den occ-Zweitzugang weiter unten.

## Der Deckungsgrad und sein Nenner

Die Kopfzahl der Seite ist ein Bruch, und sein Nenner steht als Satz daneben,
damit die Zahl nachrechenbar ist statt geglaubt werden zu müssen.

Der Zähler ist `indexed` aus dem Container: die Zahl der Dateien, über die der
Container ein Urteil gefällt hat. Bewusst nicht seine Dokumentzahl `docs`, denn
die beiden sind zwei Quellen für denselben Sachverhalt, und dass sie
übereinstimmen, ist der Beweis dafür, dass das Schreiben in den Index
funktioniert. Beide bleiben nebeneinander sichtbar.

Der Nenner ist die indexierbare Menge, und er entsteht genau einmal, in
`AdminViewService::overview()`, als

```
indexierbar = filesSeen - overCap - excluded
```

aus der Tabelle `findling_scan_stats`, die der Crawl selbst füllt. Alle drei
Zahlen kommen also aus derselben Arbeit wie der Zähler und nie aus einer zweiten
Abfrage. Das gilt auch für die Nachzählung (siehe unten): sie ist derselbe Crawl
im Zählmodus, mit derselben Abfrage und derselben Einzelentscheidung, und keine
zweite Regel. Die Bedingungen in der Reihenfolge, in der sie greifen:

1. Die Datei liegt auf einem Mount, den die App überhaupt läuft. User-Homes
   immer, Team Folders und External Storage je nach ihrem Schalter.
2. Ihr Mimetype steht auf der Zulassungsliste
   (`StorageService::ALLOWED_MIMETYPES`, heute achtzehn Typen: PDF, die drei
   OOXML-Formate, die drei OpenDocument-Formate, Text, Markdown, CSV, HTML,
   XHTML, die beiden RTF-Schreibweisen und die vier Bildtypen). Dieser Filter
   steht in der Abfrage selbst und nicht dahinter.
3. Sie ist nicht Ende-zu-Ende verschlüsselt. Serverseitig verschlüsselte Dateien
   sind drin, weil das Inhalts-Gate sie entschlüsselt übergibt.
4. Sie liegt unter dem Größen-Cap. Was darüber liegt, zählt der Crawl als
   `overCap` und zieht es ab.
5. Sie liegt unter keinem Ausschluss, weder unter einem Präfix noch unter einem
   Muster. Was darunter liegt, zählt der Crawl als `excluded` und zieht es ab.

Die Prozentzahl wird abgerundet und bleibt bei 99 stehen, solange auch nur eine
Datei fehlt. Eine Seite, die 100 Prozent meldet und dabei Dateien übrig hat, ist
genau der Fehler, den diese Phase unmöglich machen soll. Zwei Fälle haben
ausdrücklich keine Prozentzahl, sondern einen Satz: ein Nenner von null, weil
sich durch null nicht teilen lässt, und ein stummes Backend, weil dann auch der
Zähler fehlt und "0 Prozent" gelesen würde als "nichts ist auffindbar", während
die Wahrheit "niemand hat den Index gefragt" ist.

Solange der Scan nicht jeden Mount durchlaufen hat, ist der Nenner eine untere
Schranke, und die Seite sagt das: "Vorläufige Zahl, X von Y Speicherorten sind
durchgezählt." Eine Zahl, die sich still nach oben korrigiert, sieht wie ein
Defekt aus.

### Wie der Nenner aktuell bleibt

Der Crawl zählt jeden Mount einmal. Dateien, die danach entstehen, indexiert
der Event-Listener sofort, und bis Version 1.3 wuchs damit nur der Zähler: der
Nenner blieb für die Lebenszeit der Instanz auf dem Stand des ersten Crawls
stehen. Auf dem Harness stand am 29.09.2026 "607 von 587 indexierbaren Dateien
sind durchsuchbar" bei 100 Prozent.

Seit Quick-Task 260929-kii zählt `ScanRecountJob` den Nenner nach. Der Job
prüft alle 15 Minuten, ob eine Nachzählung fällig ist. Nach Dateiereignissen auf
einem indexierten Mount ist sie das seit 1.7 höchstens alle sechs Stunden, nach
gespeicherten geänderten Regeln (Cap, Schalter, Ausschlüsse) weiterhin binnen 15
Minuten, und sonst spätestens nach 24 Stunden. Der Abstand von sechs Stunden
zählt ab dem Start der letzten Runde und ist keine Pause zwischen zwei Runden:
läuft eine Runde länger als sechs Stunden (große Instanz, viele Mounts), folgt
die nächste fast ohne Pause. Grund für den Abstand (Issue #25): jede Scheibe
einer Nachzählung belegt denselben Slice-Lock wie der Crawl, und auf einer
belebten Instanz lief die Nachzählung bei der Auslösung im 15-Minuten-Takt fast
ununterbrochen. Seit 1.7 hält eine laufende Nachzählung den Abgleich des
Containers auch nicht mehr auf; als unfertiger Crawl zählt nur noch eine
Crawl-Scheibe. Fällig heißt: er startet je
Mount eine Kette von `StorageCrawlJob` im Zählmodus. Diese Kette blättert
dieselbe Abfrage wie der Crawl, entscheidet jede Datei mit derselben Regel
(Ausschluss vor Cap), stellt nichts in die Warteschlange und schreibt kein
Urteil. Am Ende ersetzt sie die Zahlen des Mounts in einer Anweisung, statt sie
zu addieren; eine Nachzählung kann deshalb nichts doppelt zählen, egal wie oft
sie läuft. Gelöschte, verschobene, zu große und ausgeschlossene Dateien fallen so
richtig heraus, neue kommen hinzu, und ein neuer Mount (etwa ein neuer Nutzer)
bekommt seine Zeile.

Die Nachzählung läuft nie neben einem Crawl: solange irgendeine
`StorageCrawlJob`-Zeile existiert, plant der Job nichts, und eine Zeile ohne
`finished_at` (ein Crawl zählt diesen Mount gerade) wird nie überschrieben. Die
Kosten sind ein Metadaten-Durchlauf je Mount ohne einen Schreibzugriff je
Datei, auf einer ruhigen Instanz höchstens einmal am Tag.

Warum der Listener nicht einfach mitzählt: jede Ereignisart hätte ihre eigene
Abweichung (Anlegen und Schreiben derselben neuen Datei, kopierte Ordner,
Umbenennen in einen Ausschluss hinein oder heraus, Überschreiben über den Cap,
Löschen und Wiederherstellen ganzer Teilbäume, `occ files:scan` ganz ohne
Ereignis), und jede Abweichung bliebe für immer stehen. Der Listener markiert
die Instanz deshalb nur als geändert, und die Nachzählung misst.

Bestehende Installationen registrieren den Job mit dem Update auf 1.4.0, weil
Nextcloud den Block `<background-jobs>` der `info.xml` bei Installation und
Update liest.

Mounts, die aus der Mount-Liste verschwinden, regelt seit 1.5 der Abgleich
(M-32-02). Dokumente gelöschter Nutzer und gelöschter Speicher verlassen den
Index im nächsten vollständigen Abgleich. Team-Ordner und externe Speicher, die
per Findling-Schalter abgewählt sind, ebenso, ohne Karenz. Ein Speicher, der
noch existiert, aber für niemanden mehr eingebunden ist, behält seine Dokumente
30 Tage und verliert sie danach. Ist er vorher wieder eingebunden, verfällt die
Frist, und ein neues Fehlen beginnt sie von vorn. Die Einzelheiten stehen in
`docs/reconcile.md`. Die Zählzeile eines solchen Mounts löscht die Nachzählung
weiterhin nicht.

Seit Issue #25 zählen diese stehengebliebenen Zeilen aber nicht mehr in den
Nenner: `totals()` summiert nur noch über die Storages, die aktuell einen
gecrawlten Mount haben, aus derselben Quelle, die der Crawl läuft. Eingefrorene
Zählstände einer alten Mount-Konfiguration hatten den Nenner sonst für immer
aufgebläht (gemeldet mit 7 Prozent Anzeige bei real vollständiger Abdeckung).
Steht der Zähler dadurch über dem Nenner, greift der Abschnitt unten.

Eine zweite Grenze kam mit Issue #25: externe Speicher, die je Nutzer einmal
eingebunden sind und mit der Anmeldung des Nutzers verbinden, bekommen je
Einbindung eine eigene Storage-ID und einen eigenen Filecache-Baum, denn der
Anmeldename steht in der ID. Der Crawl zählt dieselbe Share deshalb einmal pro
Nutzer.

Seit 1.6 zählt die Seite solche Einbindungen je Schlüssel einmal (Plan 39-01,
Weg C der Notiz `35-DEDUP-NOTIZ.md`, Owner-Entscheid D-37-03). Der Schlüssel
ist die Storage-ID ohne den Anmeldenamen, also Backend, Host, Share und Root
nach der Platzhalter-Ersetzung. Ein Root mit `$user` ergibt deshalb je Nutzer
einen anderen Schlüssel und wird nie zusammengefasst. Je Schlüssel zählt eine
Repräsentanten-Einbindung im Nenner, seit 1.6.2 das Mitglied mit den meisten
gesehenen Dateien (bei Gleichstand das fertig durchgezählte, dann die kleinste
Storage-ID; Issue #25). Die größte Einbindung sieht am meisten von der Share,
die kleinste fertige drückte den Nenner. Der Container nennt auf Nachfrage
(`GET /status?leaveOut=...`), wie viele indexierte und eingebettete Dokumente
zu den übrigen Einbindungen gehören; diese Zahl verlässt den Zähler. Belegt
ist das ID-Format für SMB (`SMB.php:137-142`) und SFTP (`SFTP.php:157-167`, jeweils `nextcloud/server`
`stable34`); WebDAV und ownCloud werden nicht zusammengefasst, weil Host und
Root in ihrer ID nicht sicher zu trennen sind.

Der Satz zur Mehrfachzählung erscheint nur noch im Rückfall: ein Container ohne
die beiden neuen Zähler (älter als 1.6, oder der Vektorbestand ist nicht
lesbar), mehr als 1000 übrige Einbindungen, eine Storage-ID, die Nextcloud
wegen ihrer Länge als md5 gespeichert hat, oder ein Backend ohne belegtes
ID-Format. Dann rechnet die Seite wie in 1.5. Gehören zu den übrigen
Einbindungen mehr als 100 000 Dokumente, zählt der Container die Vektoren
seit 1.6.2 im Hintergrund und hält das Ergebnis fünf Minuten vor; bis die
erste Zählung fertig ist, rechnet die Seite ebenfalls wie in 1.5. Sind die
Warteschlangen leer, alle Mounts durchgezählt, der Container erreichbar und
bleibt trotzdem eine
Lücke, die die fehlgeschlagenen Dateien nicht erklären, sagt sie, dass externe
Speicher hier je Einbindung gezählt werden.

Zwei Grenzen bleiben. Die Arbeit selbst ist nicht entdoppelt: jede Kopie wird
weiter gelesen, beurteilt und unter ihrer eigenen Datei-ID indexiert (Weg B,
siehe Plan 39-04). Und sehen Nutzer derselben Share mit `check_acl`
verschiedene Teilmengen, misst die Zahl die Abdeckung der
Repräsentanten-Einbindung, also des Mitglieds mit den meisten gesehenen
Dateien.

Eine dritte bekannte Grenze betrifft mehrere Team Folders auf einem gemeinsamen Speicher,
wie groupfolders sie ab Fassung 21 im Root-Jail anlegt. Die Zählzeile liegt je
Storage (`findling_scan_stats`, Primärschlüssel `storage_id`), nicht je
Mount-Wurzel. Teilen mehrere Team Folders einen Storage, trägt diese Zeile
deshalb die Zahlen des Mounts, der zuletzt fertig gezählt wurde, und nicht die
Summe aller Mounts darauf: der Nenner fällt zu klein aus. Der Index selbst ist
davon nicht betroffen, es wird kein Dokument gelöscht und nichts läuft im
Kreis, nur die Zahl auf der Seite stimmt nicht. Das ist der Stand von 1.7.1 und
bleibt in 1.7.2 so (Owner-Entscheid E-47-12, der Hotfix bleibt klein). Der
Abgleich dagegen arbeitet seit 1.7.2 je Mount-Wurzel, weshalb die Dateien
solcher Ordner vollständig im Index bleiben (Issue #64).

### Wenn der Zähler über dem Nenner steht

Zwischen einer Änderung und der nächsten Nachzählung liegt ein Zeitfenster
(höchstens sechs Stunden plus die Laufzeit, nach gespeicherten Regeln höchstens
15 Minuten plus die Laufzeit). Darin kann `indexed` größer sein als
die indexierbare Menge. Die Seite zeigt dann keine Prozentzahl, keinen Balken
und keinen Bruch, sondern den Satz:

> %s Dateien sind durchsuchbar. Seit der letzten Zählung sind Dateien
> dazugekommen, der Anteil erscheint wieder, sobald sie mitgezählt sind.

Der Grund: eine Zahl über 100 Prozent oder ein Bruch "607 von 587" sieht wie
ein Defekt aus, und 100 Prozent behaupteten eine Vollständigkeit, die niemand
gemessen hat. Auch der Satz "das Backend antwortet nicht" wäre falsch, denn das
Backend antwortet. Die Regel "bei 99 stehen, solange eine Datei fehlt" bleibt
und gilt jetzt auch umgekehrt: nie 100, solange mehr gezählt als gemessen ist.
Die zweite Zahl (auffindbar nach Bedeutung) folgt derselben Regel, weil beide
durch dieselbe Rechnung laufen.

## Die zweite Zahl: auffindbar nach Bedeutung

Unter dem Deckungsgrad steht eine zweite Zahl, und sie hat denselben Nenner wie
die erste. Zähler ist `embedded` aus dem Container: die Zahl der Dokumente, die
einen Vektor tragen, gezählt in `vectors.db` und nirgendwo sonst. Der Container
meldet sie neben `indexed`, und sie ist darin enthalten und wird nie daneben
addiert: ein Dokument ohne Vektor ist indexiert, es ist nur noch nicht nach
Bedeutung auffindbar.

Warum die Zahl überhaupt existiert: die Einbettung läuft als zweite Spur und
füllt sich über Stunden nach, nachdem Volltext und OCR längst nutzbar sind.
Mit nur einer Zahl sähe ein Admin 100 Prozent, während eine Umschreibung nichts
findet, und nirgends stünde, warum. Der Satz auf der Seite nennt deshalb beide
Spuren:

> Die Volltextsuche deckt jedes indexierte Dokument ab. Die semantische Suche
> deckt den Anfang jedes Dokuments ab, und diese zweite Zahl füllt sich nach dem
> Erstindex nach.

Gerechnet wird sie mit `AdminViewService::coverageShare()`, und das ist genau die
Methode, die auch die erste Zahl rechnet: ein zweiter Aufruf mit einem anderen
Zähler und nie ein zweiter Rechenweg. Zwei Rechenwege für dieselbe Art Zahl
wären der Anfang der Drift, die Phase 4 mit ihrer einen Subtraktion vermieden
hat, und das Ergebnis wären zwei Zahlen, die jede für sich plausibel sind und
nicht mehr vergleichbar.

Auch hier gilt: abgerundet, und bei 99 stehend, solange ein Dokument ohne Vektor
übrig ist. Keine Prozentzahl, sondern einen Satz, gibt es in drei Fällen: kein
Nenner, stummer Container, und ein Container, der die Zahl gar nicht meldet, weil
er älter ist als diese App. Der dritte Fall ist der Grund, warum `embedded` auf
der PHP-Seite als `null` geführt wird und nicht als 0: "keine Vektoren" und
"niemand hat gefragt" sind zwei verschiedene Auskünfte, und 0 Prozent wäre eine
Aussage über eine Instanz, deren semantische Hälfte vollständig sein kann.

Ein fehlender oder unlesbarer Vektorspeicher ist ebenfalls ein Zustand und nie
ein Fehler: die Statusantwort trägt dann `embedded` gleich 0 und eine Notiz, und
jede Volltextzahl derselben Antwort bleibt gültig.

## Die Zeile darunter: in welchem Zustand die Engine steht

Unter der zweiten Zahl steht ein Satz, und er ist bewusst kein zweiter
Fortschrittsbalken: die Deckung ist eine Zahl, der Zustand der Engine ist eine
Lage. Der Container meldet ihn als `engineState`, als eines von sechs Wörtern,
und die Seite macht daraus einen Satz, der sagt, was zu tun ist.

Die Zeile hängt nicht am Nenner. Sobald der Container ein Wort meldet, steht sie
da, auch wenn noch nichts indexiert ist: gerade auf einer frischen Installation
entscheidet sie, ob Warten überhaupt etwas bringt. Der Satz über den fehlenden
Anteil bleibt dagegen am Nenner, denn ohne Nenner gibt es nichts auszurechnen.

| Meldung des Containers | Was auf der Seite steht | Was ein Admin tun kann |
|---|---|---|
| `loaded` | Das Modell liegt im Speicher, die semantische Suche antwortet. | nichts |
| `cold` | Das Modell wird beim ersten Bedarf geladen. Das ist der Normalfall. | nichts, warten. Genauer: Das Modell wird bei der ersten Suche im Hintergrund geladen; diese Suche antwortet mit Volltexttreffern. |
| `unloaded` | Das Modell wurde zum Sparen freigegeben. Die nächste Suche antwortet mit Volltexttreffern und lädt es im Hintergrund nach. | nichts, das ist der eingeschaltete Sparbetrieb. `FINDLING_EMBED_IDLE_RELEASE_SECONDS` auf 0 heißt: nach dem ersten Laden nie wieder freigeben. Auch bei 0 lädt keine Suche das Modell im Request; die erste Suche nach einem Start antwortet mit Volltexttreffern. |
| `disabled` | Die semantische Hälfte ist in den Einstellungen des Containers abgeschaltet. | `FINDLING_EMBED_ENABLED` setzen, wenn das nicht gewollt war |
| `missing` | In diesem Abbild liegt kein Modell. | ein Abbild mit Modell einsetzen |
| `waiting_for_retry` | Das Laden ist einmal gescheitert und wird in Kürze erneut versucht. | fünf Minuten warten, danach das Protokoll lesen |
| kein Feld | Dieser Container meldet den Zustand des Modells noch nicht. | die beiden Hälften auf denselben Stand bringen |

`waiting_for_retry` hat zwei Quellen und bleibt ein Wort. Gescheitert sein kann
das Laden der Gewichte, und gescheitert sein kann der Bau von Zerleger und
Aufteiler, den die zweite Spur bei der ersten Zeile bezahlt. Der Halter der
Engine sieht nur das erste davon, denn der zweite Fehlschlag passiert, bevor
überhaupt nach einer Engine gefragt wird; deshalb meldet die Spur ihren
Zeitstempel an `embed/engine.py`. Für einen Admin sind beide derselbe Satz,
nämlich warten und noch einmal nachsehen, also bekommen diese beiden Quellen
kein eigenes Wort nebeneinander. Seit dem 19.09.2026 gibt es ein sechstes Wort,
`unloaded`, aber es gehört zu einer anderen Lage: nicht zu einem Fehlschlag,
sondern zur Freigabe im Leerlauf, und die verlangt vom Admin nichts.

Die siebte Zeile ist der Container, der älter ist als diese App. Sie ist aus
demselben Grund eine eigene Lage wie `embedded` auf der PHP-Seite `null` ist und
nicht 0: "hat nichts gesagt" ist etwas anderes als "ist kalt". Eine
Aktualisierung in der falschen Reihenfolge darf auf der Seite keinen Zustand
behaupten, den niemand gemeldet hat.

### Die beiden Hälften reisen als Paar

Dieselbe siebte Zeile erscheint in einem zweiten Fall, und der sieht aus wie ein
kaputtes Backend, ohne eines zu sein: ein Container, der `unloaded` meldet, und
eine PHP-App, die dieses Wort noch nicht kennt. Die PHP-Seite verwirft jedes Wort,
das nicht in ihrer Liste steht, und zeigt dann "Dieser Container meldet den Zustand
des Modells noch nicht", obwohl der Container gerade sehr genau gemeldet hat, in
welchem Zustand er ist. Der Grund ist eine Aktualisierung in der falschen
Reihenfolge und sonst nichts. Beide Hälften tragen dieselbe Haupt- und
Nebenversion und gehören zusammen aktualisiert (REL-02); wer sie einzeln
aktualisiert, sieht diese Zeile so lange, bis die zweite Hälfte nachgezogen ist.

### Warum "0 Prozent" allein keine Auskunft über die Engine ist

Drei sehr verschiedene Lagen zeigen dieselbe zweite Zahl:

- Das Modell fehlt im Abbild. Die Zahl bleibt für immer bei 0, die Suche liefert
  weiterhin Volltexttreffer, und kein Warten ändert daran etwas.
- Das Laden oder der Bau des Zerlegers ist gescheitert und wird in 300 Sekunden
  erneut versucht. Die Zahl steht still und läuft danach von selbst weiter.
- Die zweite Spur ist einfach noch nicht so weit. Die Zahl steigt, nur langsam.

Ohne diese Zeile verlangen alle drei dieselbe Fehlersuche, und zwei von drei
Malen ist sie überflüssig. Mit ihr sind es drei verschiedene Sätze.

### Was die Auskunft kostet

Nichts, was ein Admin bezahlen müsste. Die Frage nach dem Zustand baut keine
Engine und lädt kein Modell: sie liest den Halter des Prozesses und, wenn dort
nichts steht, zweimal das Dateisystem. Das ist Absicht und mit einem Testfall
festgehalten. Die Seite fragt im Sekundentakt, solange sie offen ist, und eine
Statusantwort, die dabei das Modell lädt, würde die 118 MB melden, die sie
gerade selbst verursacht hat.

Die sechs Wörter sind eine geschlossene Menge und nennen nie einen Pfad und nie
einen Dateinamen, wie jede andere Notiz dieser Antwort auch. Ein Wort, das nicht
in der Menge steht, wird auf der PHP-Seite verworfen und nicht umgewandelt; die
Seite zeigt dann die siebte Zeile.

## Die Modellzeile: Präzision und Neueinbettung

Im Block "auffindbar nach Bedeutung" steht seit 1.4 eine weitere Zeile
(D-25-08, D-25-13), zum Beispiel:

> Modell: e5-small fp32, Neueinbettung 42 % (12.300 von 29.100)

- Der Modellname kommt aus `model.precisionActive` der Statusantwort, einem von
  zwei Wörtern (`int8`, `fp32`). Andere Werte verwirft die PHP-Seite.
- Der Teil "Neueinbettung" steht nur, solange `model.reembedRunning` wahr ist
  und ein Nenner existiert. Der Fortschritt ist `embedded` gegen `indexed`, also
  dieselben zwei Zahlen wie oben, keine dritte Rechnung.
- Meldet der Container die Felder nicht, weil er älter ist, bleibt die Zeile
  verborgen.

Die Verdikte der Präzision (`precisionVerdict`, zum Beispiel
`fp32_unavailable`) zeigt die Seite seit Phase 27 als Satz im Block
Leistungsprofil (siehe unten). Die Tabelle aller Verdikte steht in
`docs/embeddings.md`, Abschnitt 11.

## Die Wächterzeilen: Absenkung und Drosselung

Seit Phase 26 zeigt die Seite im Block Deckungsgrad bis zu zwei Zeilen des
Speicherwächters (D-26-01, D-26-02). Quelle ist der Block `guard` der
Statusantwort; Details zum Wächter in [`docs/profiles.md`](profiles.md),
Abschnitt "Speicherwächter (Phase 26)".

- **Wächter:** `Profil: gewählt Leistung, wirksam Standard (Speicher knapp,
  zweimal memory.events max)`. Steht nur, wenn der Wächter abgesenkt hat. Die
  Ursache ist eines von drei Wörtern (`memory_max_repeated`, `oom_kill`,
  `unclean_end`), die Seite übersetzt es in einen festen Katalogsatz.
- **Drosselung:** `OCR-Slots: 2 von 4, Speicher knapp`. Steht nur, solange die
  Drossel der laufenden Runde weniger Slots erlaubt als das Profil vorsieht
  (`throttled`).
- **Rückweg:** seit Phase 27 der Knopf "Erneut prüfen" im Block
  Leistungsprofil (D-27-12). Die frühere occ-Zeile mit Token ist entfallen.
- **Bestätigung:** Der Token erscheint nicht mehr auf der Seite, weder im Markup noch im
  Initial State. Die Seite bekommt nur das Flag `guardConfirmable`; PHP hängt
  den Token serverseitig an, wenn die Probe "passt" meldet.

Die PHP-Seite prüft jedes Feld gegen eine geschlossene Menge: Profilnamen,
Ursachen, Token-Form, Zähler als nicht negative Ganzzahl. Kein Wort des
Containers wird Teil eines Satzes. Ein Container vor 1.4 sendet keinen Block
`guard`, dann bleiben beide Zeilen verborgen.

## Was nicht im Nenner steht, und warum

Nicht im Nenner stehen: Ordner, Dateien eines nicht unterstützten Typs, Dateien
über dem Cap, Dateien unter einem Ausschluss, Dateien auf einem Mount, den die
beiden Ganz-oder-nichts-Schalter ausgenommen haben, Ende-zu-Ende verschlüsselte
Dateien und der Papierkorb.

Der Grund ist für alle derselbe: sonst erreicht die Zahl nie 100 Prozent und sagt
damit nichts mehr. Ein Deckungsgrad, der bei 60 Prozent stehen bleibt, weil
40 Prozent des Bestands Videos und ZIP-Dateien sind, misst nicht die Suche,
sondern die Dateitypverteilung der Instanz. Was absichtlich draußen geblieben
ist, wird deshalb nicht versteckt, sondern getrennt gezählt und als "absichtlich
ausgelassen" ausgewiesen: `overCap` plus `excluded` plus die als
`skipped(mime_not_allowed)` verzeichneten Dateien.

Eine Ausnahme ist wichtig: `skipped(no_text_layer)` gehört NICHT dazu. Dieser
Grund ist die Übergabestelle an die OCR-Spur und kein Endurteil, und ihn als
ausgelassen zu zählen würde Dateien abschreiben, die gerade auf dem Weg in den
Index sind.

## Welche Zahl aus welcher Quelle kommt

Die Seite führt zwei Sichten nebeneinander und verrechnet sie nie zu einer Zahl.
Fünf Quellen, und die Aufteilung ist eine Entscheidung und kein Zufall:

- Aus `findling_file_state`, also von der Nextcloud-Seite: `skipped`, `failed`,
  die Aufschlüsselung nach Grundcode und die Fehlerliste mit ihren
  Beispielpfaden. Das ist die Hälfte, die einen ausgeschalteten Container
  überlebt, und genau dann sucht ein Admin danach. Es ist auch die einzige
  Hälfte, deren Datei-Ids diese Seite in lesbare Pfade verwandeln kann, denn nur
  Nextcloud kennt Mounts und Besitzer.
- Aus dem Container, unter dem Schlüssel `backend`: `indexed`, `truncated`, die
  Dokumentzahl, die ACL-Zeilen, die Index- und Analyzer-Versionsmarken, der Hash
  der Wortliste, Platz und Indexgröße, der wirklich durchgesetzte Größen-Cap,
  der Durchsatz und der Zustand der Engine. Nur der Container weiß, was im
  Index steht und in welcher Lage seine zweite Hälfte ist.
- Aus `findling_queue`: `scheduled` und `running`. Bewusst nicht über die
  HTTP-Routen der Warteschlange, denn die tragen das ExApp-Attribut und sind aus
  einer Admin-Sitzung nicht erreichbar; den Arbeitsvorrat dieser Seite beim
  Container zu erfragen wäre eine zweite Antwort auf eine Frage, die die
  Datenbank direkt beantwortet.
- Aus `appconfig`: `lastJobRun`, also die Antwort auf "läuft der Cron dieser
  Instanz überhaupt", und die vier Schalter in ihrer geltenden Fassung. Diese
  Werte sind lesbar und schreibbar, auch wenn der Container aus ist.
- Aus `findling_scan_stats`: der Nenner des Deckungsgrads und die absichtlich
  ausgelassenen Dateien.

Die Statusroute `GET /status` des Containers trägt seit 1.4 zusätzlich den
Block `profile`: gewähltes, vorgeschlagenes und wirksames Profil, die beim Start
erkannte Hardware, die berechneten Werte und je Wert die Quelle (`profile` oder
`env`). Die Seite zeigt ihn seit Phase 27 im Block Leistungsprofil. Regeln und
Formel stehen in `docs/profiles.md`.

## Warum eine Differenz ein Signal ist und kein Fehler

Die beiden Sichten dürfen sich widersprechen. Wenn der Container 4 000 Dateien
als indexiert führt und die Nextcloud-Seite 120 als übersprungen, dann sind das
zwei Aussagen über zwei verschiedene Mengen, und ihre Differenz zur indexierbaren
Menge ist eine Information: sie sagt, dass Container und Nextcloud sich über
Dateien uneinig sind. Genau das muss ein Admin sehen können. Deshalb stehen die
Zahlen nebeneinander und werden nicht addiert.

Es gibt genau einen abgeleiteten Wert, `indexedDisplay`, und er wählt statt zu
verrechnen: antwortet der Container, gilt seine Zahl; schweigt er, gilt die
letzte Zahl dieser Seite, und das Banner sagt genau das. So springt keine Kachel
wegen einer gescheiterten Abfrage auf 0.

## Die sechs Stufen der Diagnose

Der Block "Look up one file" nimmt einen Pfad oder eine Datei-Id im selben Feld
und nennt Zustand, Grund, Label und Abhilfe. Der Zustand einer Datei steht in bis
zu drei Quellen und in keiner davon vollständig, deshalb ist die Antwort eine
Kette mit fester Reihenfolge und keine Zusammenfassung. Die erste Stufe, die
antwortet, gewinnt:

1. **Existiert die Datei überhaupt?** Kein Cache-Eintrag und keine Mount-Zeile
   mehr: dann ist sie gelöscht, oder es war nie eine. Beide Fälle bekommen
   dieselbe Antwort, weil drei unterscheidbare Antworten dieses Feld zu einem Weg
   machen würden, Benutzernamen der Instanz zu erraten.
2. **Bricht sie eine Regel von HEUTE?** Live berechnet, aus keiner
   Datenbankzeile: Papierkorb, nicht indexierter Speicher, Ordner statt Datei,
   nicht zugelassener Typ, über dem geltenden Cap, unter einem
   Ausschluss-Präfix oder einem Ausschlussmuster. Diese Stufe muss live sein, denn `mime_not_allowed` wird
   nie geschrieben: der Crawl filtert den Mimetype in der Abfrage und sieht eine
   unpassende Datei niemals.
3. **Steht sie im Arbeitsvorrat?** Dann wartet sie, oder sie wird gerade
   bearbeitet. Ob wartend oder laufend, entscheidet die Restsperrzeit und nicht
   eine leere Sperrspalte.
4. **Gibt es ein Urteil auf dieser Seite?** Also `skipped` oder `failed` mit
   Grund aus `findling_file_state`. Das ist die Quelle, die einen gestoppten
   Container überlebt.
5. **Gibt es ein Urteil im Container?** Nur dort existiert "ist auffindbar".
   Schweigt der Container, lautet die Antwort "Zustand gerade unbekannt, weil das
   Backend nicht antwortet", und niemals "nicht indexiert".
6. **Nichts davon?** Dann hält die Datei jede Regel ein, nichts hat sie
   beurteilt, und nichts wartet auf sie: der Crawl ist noch nicht bei ihr
   angekommen. Das ist ein Zustand mit Namen ("Noch nicht gesehen") und keine
   Abwesenheit. "Nicht indexiert, Grund unbekannt" ist der Satz, den diese App
   unmöglich machen soll.

**Was ein Fehlurteil überlebt und was nicht.** Ein `failed`-Urteil dieser Seite
gilt nur so lange, bis dieselbe Datei erfolgreich verarbeitet gemeldet wird.
Genau dann nimmt die Bestätigung der Warteschlange es zurück und löscht die
Zeile, und die Datei steht danach auf Stufe 5, also beim Container, der als
einziger "ist auffindbar" kennt. Das ist die Reparatur eines Widerspruchs, den
die Sichtprobe vor der Abgabe gezeigt hat: nach einem behobenen Extraktionsfehler
zählten die Kacheln vier Dateien als fehlgeschlagen und die Fehlergruppe riet
"Datei neu hochladen", während alle vier über ihren Inhalt zu finden waren. Diese
Seite schreibt `indexed` nie, deshalb konnte eine einmal geschriebene
`failed`-Zeile vorher von niemandem widerrufen werden, und sie wäre auch nicht
von selbst verfallen. Zurückgenommen wird ausschließlich `failed` und nur durch
eine Zeile, die wirklich extrahiert hat, also Inhalt oder OCR: eine reine
Rechte- oder Metadatenänderung derselben Datei sagt nichts über ihren Text und
darf ein echtes Fehlurteil nicht verschwinden lassen. Ein `skipped`-Urteil bleibt
bewusst stehen, denn es ist eine Entscheidung und kein Fehler, und
`skipped(no_text_layer)` ist der Vermerk über die Übergabe an die OCR-Spur.

**Was ein Grabstein bedeutet und was nicht.** Der Container markiert eine Zeile,
deren Datei den Index verlassen hat. Diese Marke darf nur in Stufe 1 als Löschung
gelesen werden, also genau dort, wo überhaupt kein Cache-Eintrag mehr gefunden
wurde; dann ist der Satz "war indexiert und ist seither gelöscht" ehrlich. Bei
einer Datei, die es noch gibt, bedeutet der Grabstein etwas ganz anderes: die
Räumung nach einem Ausschluss oder nach einem Löschereignis, das die Datei
überlebt hat. Mechanisch ist das eine Löschung im Container, semantisch keine,
denn die Datei liegt unberührt auf der Platte. Eine solche Datei ist deshalb
"Noch nicht gesehen" mit dem Hinweis, dass sie vorher im Index war, und nie
"verschwunden".

## Die Schätzung: was sie ist und was nicht

Der Block "Estimate for the first index" nennt Dateizahl, OCR-Anteil, erwartete
Dauer und Platzbedarf.

Was er **nicht** ist: ein Bestätigungs-Gate. In dieser App wartet nichts auf das
Einverständnis eines Admins, der Erstindex startet von selbst, und das ist das
Kernversprechen einer Zero-Config-Suche (D-05). Die Schätzung ist eine
Information ab Minute 1 und keine Bedingung. Das Roadmap-Kriterium sagt "vor dem
Erstindex"; D-05 ist die spätere, ausdrückliche Entscheidung und gewinnt, und die
Seite beschriftet die Zahl stattdessen als vorläufig, solange der Scan noch
läuft.

Wie sie genauer wird: sie kalibriert sich am laufenden Durchgang statt aus
Konstanten vorhergesagt zu werden. Der Container meldet über `GET /rates` die
Text- und die OCR-Rate getrennt, und die Seite rechnet die Restmenge damit hoch,
eine Division je Spur, weil eine OCR-Seite und eine Textseite um
Größenordnungen auseinanderliegen. Der OCR-Anteil bleibt bewusst ein Intervall
(Bilder als Untergrenze, Bilder plus alle PDF als Obergrenze), bis die Hälfte der
indexierbaren Dateien ein Urteil hat, denn ein gemessener Wert, der noch
klettert, ist eine untere Schranke und sieht als Zahl wie ein Defekt aus. Der
Platzbedarf entsteht aus `indexBytes` geteilt durch `docs`, mal der Dateizahl, und
er warnt gegen den freien Platz minus der Reserve von 500 MB, die der Container
sich freihält: die Warnung kommt also, solange noch etwas zu tun ist, und nicht
nachdem der Index angehalten hat.

Solange nichts gemessen ist, stehen dokumentierte Startwerte darin, und die Seite
sagt "Startwert, wird gemessen." Die OCR-Rate entsteht dann aus der gemessenen
Millisekundenzahl je Seite mal dem Seitendeckel von 30 Seiten je Dokument; der
Textwert von 3 600 Dokumenten je Stunde ist eine Annahme, die nie gemessen wurde
(Annahme A2 der Recherche). Alle Messwerte dieses Projekts stammen von einem
amd64-Laptopkern, siehe `docs/ocr.md`; die Zielhardware ist eine ARM-Box, und
deren Messlauf steht in Phase 5 aus. Die Beschriftung ist deshalb kein Beiwerk:
eine Dauer ohne sie wäre eine Zahl, die wie eine Messung aussieht.

## Das Leistungsprofil

Seit Phase 27 steht direkt vor "Rules and limits" der Block "Leistungsprofil"
(PRUEF-01, UI-01). Er ist der empfohlene Weg, Profil und Genauigkeit zu setzen.
Profile, Formel und Wächter: [`docs/profiles.md`](profiles.md). Präzision:
[`docs/embeddings.md`](embeddings.md), Abschnitt 11.

**Auskunft**

- Erkannt: Kerne und Speicher aus dem Block `profile` der Statusantwort. Ein
  Container ohne diesen Block zeigt "Dieses Backend meldet seine Hardware noch
  nicht."
- Vorschlag für diese Box (D-24-06) und Wirksam: die Stufe, die gerade gilt.
- Schrumpfung (D-24-07): "Gewählt ..., wirksam ..." als Hinweiszeile, wenn die
  Box weniger Hardware hat, als das gewählte Profil braucht.
- Wächter (D-26-01): Warnbanner mit beiden Stufen, Ursache und Knopf "Erneut
  prüfen". Der Knopf prüft das gewählte Profil samt gespeicherter Präzision;
  "passt" gilt als Bestätigung und hebt die Absenkung auf. Der Token bleibt auf
  dem Server (D-27-12).
- Präzisionsverdikt: genau ein Satz je Code aus `precisionVerdict`.
- Überstimmte Werte (D-27-14): je Wert mit Quelle `env` eine Zeile mit Wert und
  Variablenname. Reine Anzeige, kein Feld.

**Formular**

- Ein Auswahlfeld mit drei Profilen: Sparsam, Standard, Leistung. Der Vorschlag
  trägt "(Vorschlag)".
- Erstaufruf ohne gespeichertes Profil: das Feld steht auf dem Vorschlag, aber
  ohne Klick wird nichts gespeichert. Wirksam bleibt Sparsam.
- Häkchen "Genaueres Suchmodell (fp32)": nur bei Standard und Leistung sichtbar
  (D-27-01). Beim Wechsel auf Sparsam wird es verborgen; die Präzision ändert
  sich dadurch nicht (D-25-10).
- Reindex-Hinweis (D-27-03), sobald die Zielpräzision von der aktiven abweicht:
  mit Dauer nur, wenn eine Probe dieser Box eine Einbettungsrate gemessen hat,
  beschriftet als Schätzung; sonst nur die Dokumentzahl (D-27-18).
- Ohne JavaScript: alle Auskünfte und die letzte Verdikt-Karte stehen da, die
  Knöpfe wirken nicht, ein Satz sagt das.

**Übernehmen und prüfen**

- Jede Änderung nach oben läuft durch die Probe, ebenso Leistung zu Standard
  (D-27-09) und fp32 neu gesetzt.
- Schritte: Indexstaffel abwarten, Modell herunterladen, Modelldatei prüfen,
  Modell laden, OCR mit einem Slot, Speicher rechnen, OCR mit N Slots,
  aufräumen. Download und Modellschritte nur bei Ziel fp32.
- Die Indexierung pausiert während der Probe und läuft danach weiter. Die
  Suche antwortet weiter.
- Deckel: 1800 s für das Ende der laufenden Staffel (`pause_timeout`), 600 s für
  Download samt Digest (`download_slow`), 120 s für die Messung (`timeout`).
- Eine Probe gleichzeitig. Ein zweiter Start meldet "Eine Prüfung läuft
  bereits" und zeigt deren Fortschritt. Während einer Neueinbettung ist keine
  Probe möglich (`rebuilding`).
- Während der Probe sind Feld, Häkchen und alle Knöpfe gesperrt; der Stand wird
  alle 2 s abgefragt, auch aus einem zweiten Tab.

**Verdikte**

- Passt: gespeichert. Das Profil gilt ab der nächsten Indexrunde.
- Passt knapp: Speicherreserve unter 250 MiB. Nichts gespeichert.
- Passt nicht: mit genau einer Ursache aus einer geschlossenen Menge (etwa
  `memory_short`, `model_memory`, `slot_killed`, `download_failed`). Nichts
  gespeichert.
- Vor jeder Messung prüft die Probe die Vorschlags-Schwellen (D-24-06); liegt
  die Box für das Ziel darunter, endet sie ohne Messung mit `hardware_short`
  (Owner-Entscheid 03.10.2026, D-24-07).
- Gespeichert wird nur bei "passt", gebunden an die Id und das Ziel dieser
  Probe. Kein "Trotzdem übernehmen" (D-27-08).
- Knapp oder nicht: die Karte bietet die nächstniedrigere Stufe an, "Standard
  prüfen" oder "Bei Sparsam bleiben".
- fp32 bei knapp oder nicht: eine von der Probe geladene Datei wird wieder
  gelöscht. Eine vom Admin abgelegte Datei bleibt liegen (D-27-17).
- Das letzte Ergebnis bleibt nach Neuladen sichtbar, mit Datum, bis eine neue
  Probe startet (D-27-10).

**Abwärtswege ohne Probe (D-27-09)**

- Ziel Sparsam: Knopf "Übernehmen", speichert sofort.
- Nur fp32 zu int8 bei gleichem Profil: "Übernehmen", speichert sofort. Der
  Container löscht danach die fp32-Datei und bettet mit int8 neu ein (D-25-09).
- "Bei Sparsam bleiben": speichert Sparsam, auch wenn Sparsam schon gilt. Der
  Vorschlag wird danach nicht mehr vorbelegt.
- Diese Wege schreiben nur appconfig und gehen auch bei stummem Backend.

**Grenzen**

- Umgebungsvariablen überstimmen nur Einzelwerte (`FINDLING_OCR_DPI`,
  `FINDLING_OCR_MAX_PAGES`, `FINDLING_EMBED_BATCH_SIZE`,
  `FINDLING_WRITER_HEAP_BYTES`), nie Profil oder Slots (D-27-14). Die Probe
  rechnet mit genau diesen Werten.
- Das Modell-Kind der fp32-Probe braucht transient mehr Speicher als der
  Betrieb (rund 820 MiB gegen rund 367 MiB Mehrbedarf im Betrieb). Boxen knapp
  an der Grenze bestehen die fp32-Probe deshalb nicht, obwohl die Formel fp32
  zuließe. Das ist gewollt konservativ.
- Die Reindex-Dauer ist eine Schätzung und erscheint erst mit einer Messrate
  dieser Box (D-27-18).
- occ bleibt als zweiter Schreibweg und überspringt die Probe (D-27-13), siehe
  `docs/profiles.md`.

**Zugriff**

- Drei Routen: `POST /apps/findling/admin/profile/check` (Probe starten),
  `GET /apps/findling/admin/profile/check` (Stand), `POST
  /apps/findling/admin/profile` (Speichern ohne Probe).
- Nur für Admins, mit Anfrage-Token der Sitzung, wie alle Routen der Seite.
  Ein Nicht-Admin bekommt 403; die Integration prüft das live.

## Die vier Schalter

Der Block "Rules and limits" führt genau vier Schalter, und diese Kürze ist
Absicht (ADM-04, D-08).

| Schalter | Default | Wirkt ab wann | Wirkt wo |
|---|---|---|---|
| Ausschlüsse (Ordner und Muster) | zwei leere Listen; Ordner höchstens 64 Einträge mit je 256 Byte, Muster höchstens 32 mit je 60 Zeichen | nächster Lauf, plus sofortige aktive Räumung des Bestands und der Abgleich als Netz | Crawl, Ereignis-Listener, Abgleich, Diagnose (Stufe 2) |
| Größen-Cap | 50 MiB (52428800 Byte), Untergrenze 1 MiB, Obergrenze der vom Container gemeldete Wert | nächster Lauf | Crawl (aus dem Cache-Eintrag), zusätzlich im Container |
| Team Folders | AN | nächster Lauf | Mountliste des Crawls und des Abgleichs |
| External Storage | AUS; darunter seit 1.7.0 je Admin-Speicher ein Haken, voreingestellt an | nächster Lauf | Mountliste des Crawls und des Abgleichs |

Gespeichert wird PHP-seitig in `appconfig`, und der Container übernimmt die Werte
beim nächsten Lauf. Es gibt keinen Neustartzwang und kein Live-Signal an den
Container: "der nächste Lauf hält sich daran" ist die Zusage, nicht "ab sofort".

Team Folders sind AN, weil ein Team Folder der geteilte Arbeitsbereich der
Instanz selbst ist, seine Dateien wie ein Home auf lokalem Speicher liegen und
dort die Dokumente einer kleinen Organisation tatsächlich stehen. External
Storage ist AUS, weil ein entferntes Laufwerk jede Annahme über Lesedauer und
Datenmenge sprengt und niemand erwartet, dass die Installation einer App
anfängt, ein Mehr-Terabyte-Share durch HTTP zu ziehen.

### Einzelne externe Speicher ausschließen (ab 1.7.0)

Unter dem Schalter "Externen Speicher indexieren" steht die Liste "Zu
indexierende externe Speicher" (EXCL-04).

- **Welche Speicher:** nur die, die ein Admin in der App External storage
  (`files_external`) angelegt hat, je mit Einhängepunkt und Typ (etwa SMB/CIFS,
  SFTP, Lokal), der Typ in der Sprache der Seite, wie `files_external` ihn
  übersetzt. Tragen zwei Speicher denselben Einhängepunkt und Typ, steht
  ihre Konfigurations-ID dahinter. Speicher, die Nutzer selbst anlegen, stehen
  nicht in der Liste und folgen allein dem Schalter darüber.
- **Opt-out:** jeder Speicher hat einen Haken und ist voreingestellt dabei. Ein
  neu angelegter Speicher ist automatisch dabei. Gespeichert wird nur die Liste
  der ausgeschlossenen Konfigurations-IDs (`appconfig`-Schlüssel
  `excluded_external_mounts`, höchstens 1000 Einträge), mit den übrigen Regeln
  in einem Schreibvorgang: ein Fehler in einem Feld hält alles auf. Die Grenze
  gilt auch beim Lesen: von einer längeren Liste, die per `occ
  config:app:set` gesetzt wurde, gelten die ersten 1000 IDs, der Rest wird
  ignoriert und im Protokoll nur gezählt.
- **Hauptschalter aus:** die Liste ist gesperrt, kein externer Speicher wird
  indexiert, und die Auswahl bleibt gespeichert. Sie gilt wieder, sobald der
  Schalter an ist.
- **Ausschließen:** vor dem Speichern fragt die Seite inline nach, mit dem
  Einhängepunkt und ohne Zahl: "Indexierte Inhalte entfernen? Der Ausschluss
  des externen Speichers `/Projekte` entfernt außerdem seine bereits
  indexierten Dokumente aus dem Index. Die Dateien selbst bleiben unverändert
  auf dem Speicher." Nach dem Speichern fehlt der Speicher in der Mountliste,
  die Crawl und Abgleich lesen. Seine Dokumente verlassen den Index im
  nächsten vollständigen Abgleich sofort, als `deselected` und ohne die Karenz
  von 30 Tagen (siehe `docs/reconcile.md`, Abschnitt "Gelöschte, abgewählte
  und verschwundene Speicher").
- **Freigaben aus dem Speicher:** ein ausgeschlossener Speicher bleibt
  ausgeschlossen, auch wenn Nutzer Teile davon teilen. Drin bleibt er nur,
  wenn ein Mount, den Findling selbst indexiert, ihn ebenfalls trägt, etwa ein
  zweiter, nicht ausgeschlossener Admin-Speicher oder ein persönlicher externer
  Speicher mit denselben Zugangsdaten.
- **Wieder zulassen:** Haken setzen und speichern. Der Speicher wird beim
  nächsten regulären Abgleich nachindexiert; die Seite sagt das unter der
  Liste.
- **Ohne `files_external`** steht statt der Liste nur der Satz "Externer
  Speicher ist auf diesem Server nicht aktiviert.", ohne Admin-Speicher "Es
  gibt keinen von Admins angelegten externen Speicher." War `files_external`
  nie aktiviert, gibt es seine Tabelle `oc_external_mounts` nicht; eine per
  `occ` gesetzte Liste schließt dann nichts aus und hält weder Crawl noch
  Abgleich noch Dateiereignisse auf.
- **Liste nicht lesbar:** schlägt das Lesen von `oc_external_mounts` fehl,
  zeigt die Seite statt der Liste einen eigenen Satz: die Liste konnte nicht
  gelesen werden, ein Speichern der Regeln lässt jeden ausgeschlossenen
  Speicher ausgeschlossen, Neuladen der Seite zeigt die Liste wieder. Die
  gespeicherten Ausschlüsse bleiben beim Speichern unverändert (das Protokoll
  nennt nur einen Zähler).

Das Protokoll nennt dazu nur Zähler, nie Konfigurations-IDs, Einhängepunkte
oder Pfade.

### Freie Plätze in den Listen (ab 1.7.0)

Unter "Ausgeschlossene Ordner" und unter "Ausgeschlossene Muster" steht je ein
Zähler gegen die Grenze der Liste (64 Ordner, 32 Muster), etwa "Noch 12 von 64
frei". Bei einem freien Platz heißt er "Noch 1 von 64 frei. Das ist der letzte
Platz.", bei keinem "Noch 0 von 64 frei. Einen Eintrag entfernen, um einen
neuen hinzuzufügen."; diese beiden Stände sind farblich hervorgehoben, und der
Wechsel auf einen von ihnen wird einmal für Bildschirmleser angesagt. Gezählt
werden die Zeilen, die die Liste gerade zeigt, gespeichert oder nicht; der
Zähler folgt also jedem Hinzufügen und Entfernen schon vor dem Speichern.

### Ordnerfeld: `*` und `?` werden abgewiesen (ab 1.7.0)

Ein neuer Eintrag unter "Ausgeschlossene Ordner" mit `*` oder `?` wird mit dem
Code `wildcard` abgewiesen: "Ordner ohne * oder ?. Für Muster wie Sicherung* das
Feld "Ausgeschlossene Muster" nutzen." Ein solcher Eintrag, der schon
gespeichert ist (aus einer älteren Version oder per `occ`), bleibt geduldet und
wirkt weiter als wörtlicher Text. Die Seite markiert ihn: "Dieser Eintrag
enthält * oder ?, was Ordner nicht kennen; er passt daher nur auf genau diesen
Text. Ihn entfernen und unter "Ausgeschlossene Muster" eintragen."

### Team Folders mit erweiterten Berechtigungen: wer eine Datei liest

Findling liest jede Datei im Namen eines Nutzers, der sie sieht. Bei einem Team
Folder sind das alle Mitglieder, und mit erweiterten Berechtigungen (ACL) darf
nicht jedes Mitglied jede Datei lesen. Seit Issue #14 nimmt die Warteschlange
deshalb nicht mehr blind den alphabetisch ersten Nutzer, sondern fragt die
Mitglieder in dieser Reihenfolge und liest als der erste, für den die Datei
erreichbar und lesbar ist. Gefragt werden höchstens 20 Mitglieder je Datei, weil
jedes davon einen Mount-Aufbau kostet.

Kennt der Mount-Cache noch Nutzer für die Datei, darf aber keiner der gefragten
sie lesen, steht sie als `skipped(unreadable)` in der Fehlerliste ("Not readable
for the users asked") und nicht mehr als `skipped(gone)`. Das gilt auch, wenn
der ACL-Wrapper die Datei vor den gefragten Nutzern ganz verbirgt, wenn ein
Nutzer der Liste nicht mehr aufgebaut werden kann und wenn der einzige Leser
hinter den ersten 20 steht: einen Mount-Eintrag gibt es nur für eine Datei, die
noch im Datei-Cache steht, also ist sie nicht gelöscht. `skipped(gone)` bleibt
der Datei vorbehalten, für die der Mount-Cache keinen einzigen Nutzer mehr
kennt. Die Abhilfe ist eine Berechtigung im Team Folder, keine gelöschte
Datei. Wer die Datei später finden
darf, entscheidet davon unabhängig die Nachprüfung jeder Suche.

Seit 1.7.0 fragt Findling zuerst den Besitzer der Datei, dann die übrigen
Nutzer alphabetisch, höchstens 20. Die Abhilfe zu `skipped(unreadable)` sagt
das: "Die Datei ist noch vorhanden. Die erweiterten Berechtigungen des Team
Folders oder die Zugriffsrechte auf dem externen Speicher prüfen: Findling liest
eine Datei nur als Nutzer, der sie öffnen darf, und fragt zuerst ihren Besitzer,
dann ihre übrigen Nutzer in alphabetischer Reihenfolge, höchstens 20. Eine
gesperrte oder ausgelagerte Datei wird noch einige Male erneut versucht."

### Durch eine Regel blockiert (`policy_blocked`, ab 1.7.0)

Neuer Grund in der Fehlerliste (Issue #59): "Durch eine Regel blockiert", mit
der Abhilfe "Eine Regel verhindert, dass Findling die Datei als einer der
gefragten Nutzer liest, zum Beispiel ein Wasserzeichen von Nextcloud Office, das
auch für den Besitzer gilt. Der nächtliche Abgleich versucht es bis zu dreimal
erneut, eine Änderung an der Datei sofort."

Woher er kommt: Findling öffnet eine Datei ohne angemeldete Person. Lehnt die
Secure View von Nextcloud Office (Wasserzeichen) das ab, liest Findling die
Datei einmal erneut im Namen einer Person, die sie lesen darf, zuerst als
Besitzer, ohne erkennbaren Besitzer (etwa in einem Team Folder) als einer der
übrigen Nutzer, höchstens 20. Gilt das Wasserzeichen auch für diese Personen
(etwa `watermark_allTags` für eine Datei mit dem Tag oder `watermark_shareAll`
in einem Team Folder) oder
lehnt eine andere Regel das Öffnen ab, etwa eine Zugriffsregel von
files_accesscontrol, umgeht Findling die Sperre nicht: das Gateway antwortet 403
mit `X-Findling-Refusal: policy`, und die Datei steht hier. Ein Nutzer, für den
die Datei schon beim Auflösen nicht lesbar ist, wird übersprungen und nie
gelesen. Dieser Grund zählt nicht als Ausfall des Gateways. Die Warnung
`Findling: reading a file was blocked by a rule` in `nextcloud.log` nennt mit
`asked` die Zahl der gefragten Nutzer, übersprungene eingeschlossen. Hat nicht
die Secure View abgelehnt, sondern eine andere Regel, nennt sie unter `origin`
Klasse und Funktion, aus der die Ablehnung kam, etwa
`OCA\FilesAccessControl\Operation::checkFileAccess` für eine Zugriffsregel von
files_accesscontrol; nie die Meldung der Ausnahme und nie einen Pfad. Ein Lesen
im Namen einer anderen Person nennt die info-Zeile `Findling: read a file as a
reader of it after secure view refused the first open` unter `reader`, und mit
admin_audit steht dazu eine eigene Zeile in der Prüfspur (siehe
docs/privacy.md).

Platzhalter der Regelfelder (ab 1.7.0): das Ordnerfeld zeigt "Sicherungen"
(EN "Backups", FR "Sauvegardes"), das Musterfeld in jeder Sprache
`*.photoslibrary`. Ab 1.7.1 nennt der Hilfesatz der Ordnerliste in jeder
Sprache dasselbe Beispiel wie das Feld ("Beispiel: Sicherungen", FR
"Exemple : Sauvegardes"); bis 1.7.0 stand dort in jeder Sprache "Backups".

Ab 1.7.1 fügt Enter im Ordner- und im Musterfeld den Eintrag hinzu wie der
Knopf daneben, mit denselben Prüfungen und Meldungen; ein Enter, das ein Wort
einer Eingabemethode bestätigt (etwa Zhuyin für Traditionelles Chinesisch),
fügt nichts hinzu. Unter 360 px Breite steht in der Fehlerliste der Zustand als
Chip unter dem Grund statt in einer eigenen Spalte, damit der Grund die ganze
Breite hat und kein Wort mitten im Wort umbricht.

Versionen der beiden Hälften: Die Begleit-App merkt sich die Version, die der
Container zuletzt gemeldet hat, und antwortet bei abweichender Major- oder
Minor-Version mit keinem Treffer. Aufgefrischt wird diese gemerkte Version, wenn
die Admin-Seite offen ist. Wer beide Apps von Hand über eine Minor-Grenze
zurücksetzt (etwa von 1.7 auf 1.6), öffnet danach die Admin-Seite einmal; erst
dann antwortet die Suche wieder (Nextcloud selbst bietet kein Herabstufen einer
App an).

Eine Grenze, ehrlich benannt: ein Urteil `skipped(gone)` aus der Zeit vor diesem
Fix an einer vorhandenen Team-Folder-Datei war dieser Fehler, und es bleibt in
der Tabelle der Nextcloud-Seite stehen. Die Quittung des Containers nimmt nur
`failed`-Urteile zurück, übersprungene bewusst nicht (siehe
`QueueService::acknowledge`). Eine Änderung an der Datei stellt sie über den
Ereignis-Listener zwar neu in die Warteschlange, der alte Eintrag in der
Fehlerliste verschwindet dadurch aber nicht. Das ist auf einer echten Instanz
mit Team-Folder-ACL noch nicht nachgemessen.

Die Einzelabfrage nimmt Pfade in einem Team Folder oder einer Freigabe auch ohne
Nutzer davor, etwa `admins-hh/Vertrag.pdf`: aufgelöst wird über die Mounts, die
den Pfad tragen, und nur wenn sie zu genau einem Speicherstamm gehören. Ein
Home-Pfad ohne Nutzer bleibt unbeantwortet, weil jeder Nutzer einen eigenen
hat. Die Ergebniskarte zeigt den Pfad mit Nutzer davor, so wie die Abfrage ihn
zurücknimmt. Diese Schreibweise baut der Server und nicht das Skript der Seite:
eine Datei außerhalb des files-Ordners, etwa im Papierkorb oder unter den
Versionen, zeigt die Karte mit ihrem eigenen Pfad, der schon mit dem Nutzer
beginnt, und nicht mehr doppelt mit `uid/files/` davor.

Mit Nutzer davor, etwa `anna/files/admins-hh/Vertrag.pdf`, fragt die Abfrage
zuerst Annas eigenen Ordner. Verbergen die erweiterten Berechtigungen die Datei
vor ihr, versucht sie andere Mitglieder, aber nur, wenn Anna den Pfad über
denselben Mount trägt wie sie: derselbe Speicherstamm am selben Mount-Punkt.
Nur dann ist die gefundene Datei die, nach der gefragt wurde. Fehlt die Datei in
Annas Home oder ist Anna kein Mitglied, bleibt die Antwort "keine Datei", und
keine gleichnamige Datei eines anderen Nutzers tritt an ihre Stelle. Darf der
genannte Nutzer die Datei nicht öffnen, sagt die Karte das in einem eigenen
Satz; die Diagnose gilt dann der Datei selbst.

## Der Pfadraum der Ausschlüsse

Ein Eintrag unter "Ausgeschlossene Ordner" ist ein Pfad-Präfix ohne Platzhalter
(D-06), und er wird relativ zur Wurzel des Mounts verglichen, auf dem eine Datei
liegt. Regeln mit `*` und `?` stehen seit 1.5 in der zweiten Liste
"Ausgeschlossene Muster" (Abschnitt "Ausschlussmuster" unten); sie vergleicht im
selben Pfadraum.

In einem User-Home ist diese Wurzel der `files`-Ordner des Benutzers. Drei
Beispiele:

- `Ablage` schließt `Ablage/` und alles darunter aus.
- `Backups` ebenso, in jedem Home gleichzeitig.
- `.stversions` schließt die Versionsordner aus, die manche Clients anlegen.

Zwei Präzisierungen, ohne die ein Präfix falsch gesetzt wird:

Erstens: die Präfixe wirken in **allen** Homes auf einmal, nicht in einem
bestimmten. `Ablage` heißt "der Ablage-Ordner jedes Benutzers" und nicht "der
Ablage-Ordner von Alice". Einen Ausschluss für eine einzelne Person gibt es
bewusst nicht.

Zweitens: die früher notierte Lesart, Präfixe gelten **nur in User-Homes**, ist
in Plan 04-09 richtiggestellt worden und war nie das, was der Code tut. Der
Vergleich läuft in jedem Mount, den die App läuft, jeweils relativ zu dessen
Wurzel. Auf einem Team Folder oder einem externen Mount benennt derselbe Präfix
also einen Ordner an der Spitze dieses Mounts. Der Unterschied ist nicht
kosmetisch: was der Crawl auslässt, muss die Räumung entfernen und die Diagnose
erklären, sonst behält der Index Inhalte, die es laut Regeln nicht gibt.
Zusätzlich haben Team Folders und External Storage ihren eigenen
Ganz-oder-nichts-Schalter, sodass eine Instanz, die sie gar nicht indexiert haben
will, dafür keinen Präfix braucht.

Eine ausgeschlossene Datei verschwindet nicht stumm. Sie erscheint in der
Diagnose mit dem Grund `excluded`, also "Durch Regel ausgeschlossen" samt
Abhilfe, aus derselben geschlossenen Tabelle wie jeder andere Grund. Eine Zeile
je ausgeschlossener Datei wird bewusst nicht geschrieben: bei einem Ablageordner
mit zweihunderttausend Dateien wären das zweihunderttausend Zeilen für eine
Antwort, die aus vier Vergleichen folgt, und jede davon wäre in dem Moment
falsch, in dem die Regel zurückgenommen wird.

## Ausschlussmuster

Die Liste "Ausgeschlossene Muster" steht im Block "Regeln und Grenzen" direkt
unter "Ausgeschlossene Ordner" (EXCL-01). Sie ist für Regeln gedacht, die sich
nicht als ein fester Ordner schreiben lassen: Mac-Bundles, die überall im Home
liegen können, oder Build-Ordner in jeder Projektkopie. Die Präfixe der
Ordnerliste gelten unverändert weiter, Byte für Byte wie in 1.4.2; ein
Differenztest gegen den Quelltext von 1.4.2 hält das fest.

### Syntax

Es gibt genau zwei Platzhalter (D-30-01), sonst nichts: kein `**`, keine
Negation, keine Zeichenklassen, keine regulären Ausdrücke.

| Zeichen | Bedeutung | Beispiel | trifft | trifft nicht |
|---|---|---|---|---|
| `*` | beliebig viele Zeichen, auch keines, auch über Ordner hinweg | `*.photoslibrary` | `Fotos/Mediathek.photoslibrary/database/Photos.sqlite` | `Notiz.photoslibrary.txt` |
| `*` | dasselbe, vorne und hinten | `*/node_modules/*` | `node_modules/react/index.js` (oben im Home) und `Projekte/web/node_modules/x/y.js` (tief) | `Projekte/node_modules_alt/x.js` |
| `?` | genau ein Zeichen innerhalb eines Namens, nie `/` | `Scan_??.pdf` | `Scan_01.pdf` | `Scan_1.pdf`, `Scan_0/.pdf` |
| ohne führenden `*` | am Anfang des Mounts verankert | `Backups/*` | `Backups/2024/x.pdf` | `Alt/Backups/x.pdf` |

Vier Regeln entscheiden darüber, ob ein Muster trifft:

- **Vorfahre oder die Datei selbst.** Ein Muster trifft, wenn es auf den ganzen
  Pfad passt oder auf einen Vorfahren an einer `/`-Grenze. Deshalb nimmt
  `*.photoslibrary` jede Datei innerhalb des Bundles mit, und deshalb trifft es
  `Notiz.photoslibrary.txt` nicht: hinter `.photoslibrary` steht dort weder das
  Ende des Namens noch ein `/`.
- **Oben im Home.** Verglichen wird auch gegen den Pfad mit einem `/` davor.
  So greift `*/node_modules/*` auch für einen `node_modules`-Ordner direkt im
  Home oder an der Wurzel eines Team Folders, nicht nur tiefer.
- **Groß- und Kleinschreibung zählt**, wie bei den Präfixen (Owner-Entscheid vom 13.10.2026).
  `*.key` trifft `Vortrag.key`, aber nicht `Vortrag.KEY`.
- **Unicode in NFC.** Ein Muster wird beim Speichern nach NFC komponiert, so wie
  der Datei-Cache von Nextcloud Namen ablegt. Ein auf macOS getipptes `é` in
  zerlegter Form trifft damit dieselben Dateien wie das komponierte. `?` steht
  für ein Zeichen, nicht für ein Byte: `Caf?` trifft `Café`.

Beim Speichern wird jedes Muster gekürzt und vereinheitlicht wie ein Präfix:
Leerraum außen weg, doppelte `/` zusammengelegt, `/` am Anfang und am Ende weg,
ein führendes `files/` weg. `/Fotos/*.jpg/` und `Fotos/*.jpg` sind also dasselbe
Muster, und als doppelt gilt ein Eintrag nach dieser Vereinheitlichung. Die
Zeichen `( ) + $ ^ .` sind erlaubt und stehen für sich selbst.

### Pfadraum

Muster vergleichen im selben Pfadraum wie die Präfixe (Abschnitt oben): relativ
zur Wurzel des Mounts, auf dem die Datei liegt. In einem Home ist das der
`files`-Ordner des Nutzers, in einem Team Folder und auf einem externen Speicher
dessen eigene Wurzel. Ein Muster gilt in allen Homes und allen Mounts zugleich;
eines für eine einzelne Person gibt es nicht. Die Seite und die Fehlerliste
zeigen Pfade in genau dieser Form, deshalb sagt der Hilfesatz "wie ihn die Listen
dieser Seite zeigen".

### Groß geschriebene Endungen

Weil Groß- und Kleinschreibung zählt, trifft `*.key` ein Bundle nicht, dessen
Endung groß geschrieben ist (`Vortrag.KEY`). Das kommt vor, wenn Dateien von
einem anderen System oder aus einem alten Backup stammen. Wer solche Bundles
sieht, legt eine zweite Regel an, also `*.key` und `*.KEY`. Ob eine Datei
betroffen ist, zeigt die Diagnose der Einzeldatei: steht sie nach dem Speichern
nicht auf "Durch Regel ausgeschlossen", fehlt die Schreibweise.

### Typische Mac-Bundles

Ein Mac-Bundle ist auf dem Mac ein einziges Symbol, in Nextcloud aber ein Ordner
mit oft tausenden Dateien. Findling liest sie einzeln, und die meisten landen in
der Fehlerliste (Issue #22: 266.000 Einträge aus Keynote-Bundles). Bewährte
Muster:

| Muster | Was es ausschließt |
|---|---|
| `*.photoslibrary` | Fotos-Mediathek |
| `*.app` | Programme |
| `*.bundle` | Plug-ins und Ressourcenbündel |
| `*.key` | Keynote-Präsentationen |
| `*.pages` | Pages-Dokumente |
| `*.numbers` | Numbers-Tabellen |
| `*.fcpbundle` | Final-Cut-Pro-Mediatheken |

Jedes dieser Muster trifft das Bundle als Ordner samt Inhalt und ebenso eine
gleichnamige Einzeldatei.

### Grenzen

| Liste | Einträge | Länge je Eintrag |
|---|---|---|
| Ausgeschlossene Ordner | 64 | 256 Byte |
| Ausgeschlossene Muster | 32 | 60 Zeichen |

Die Präfixgrenzen sind unverändert. Die Mustergrenzen sind D-33-03, vom Owner
am 13.10.2026 bestätigt: jeder Schreibvorgang der Instanz prüft jedes
Muster einmal, und der in Plan 33-02 gemessene schlimmste Fall von 32 Mustern
zu je 60 Zeichen über einen Pfad von 4000 Zeichen liegt bei rund 6 ms je Aufruf. Der Vergleich ist linear in der
Pfadlänge, ohne reguläre Ausdrücke, und kein Muster kann ihn verlangsamen. Ein
realistisches Muster ist 15 bis 21 Zeichen lang. Gezählt werden Zeichen nach NFC,
nicht Bytes.

### Abgelehnte Eingaben

Die Seite prüft beide Listen vor jedem Schreiben, und ein einziger Fehler hält
das ganze Formular auf: "Die Regeln wurden nicht gespeichert. Es hat sich nichts
geändert." Darunter steht je Code ein eigener Satz an der Liste, zu der er
gehört. Kein Satz und keine Antwort des Servers enthält den eingegebenen Wert,
nur den Code und höchstens die Grenzzahl.

| Code | Liste | Grund |
|---|---|---|
| `empty` | beide | Der Eintrag ist leer oder besteht nur aus Leerraum und `/`. |
| `too_long` | beide | Ordner über 256 Byte, Muster über 60 Zeichen. |
| `too_many` | beide | Mehr als 64 Ordner oder mehr als 32 Muster. |
| `duplicate` | beide | Der Eintrag steht nach der Vereinheitlichung schon in der Liste. |
| `traversal` | beide | Ein Ordnername `.` oder `..` im Eintrag; er würde aus dem Pfadraum hinausführen. |
| `wildcard` | nur Ordner | Ein neuer Eintrag mit `*` oder `?` (ab 1.7.0). Satz an der Liste: "Ordner ohne * oder ?. Für Muster wie Sicherung* das Feld "Ausgeschlossene Muster" nutzen." Ein schon gespeicherter Eintrag bleibt geduldet und markiert. |
| `double_star` | nur Muster | `**` hat keine eigene Bedeutung, ein einfacher `*` gilt schon über Ordner hinweg. |
| `unsupported_character` | nur Muster | `[`, `]`, `{`, `}` oder Backslash, oder kein gültiges UTF-8. Nur `*` und `?` sind Platzhalter. |
| `negation` | nur Muster | Ein führendes `!`. Muster schließen nur aus, eine Ausnahme von einer Regel gibt es nicht. |
| `control_character` | nur Muster | Ein Steuerzeichen, etwa ein Zeilenumbruch. |
| `no_literal` | nur Muster | Nur `*`, `?` und `/`, etwa `*`, `*/*` oder `?*`; so ein Muster schlösse alles aus. |
| `no_wildcard` | nur Muster | Weder `*` noch `?`. So ein Eintrag gehört unter "Ausgeschlossene Ordner". Satz an der Liste seit 1.7.0: "Dieser Eintrag hat kein * oder ?. Ganze Ordner unter "Ausgeschlossene Ordner" eintragen, oder ein Muster wie Name* verwenden." |

Kommt eine der drei Listen (Ordner, Muster, externe Speicher) nicht als Liste
an, also als Text, Zahl, JSON-Objekt oder als Liste mit einer Lücke in den
Schlüsseln, lehnt der Server das ganze Formular ab und schreibt nichts: die
Ordner- und die Musterliste mit dem Code `empty`, die Liste der externen
Speicher mit `out_of_range`. Das geht nur über eine gebaute Anfrage, die Seite
sendet immer eine Liste. Bis 1.6.5 galt ein JSON-Objekt als Liste seiner Werte;
ab 1.7.0 wird es abgelehnt. Beim Lesen bleibt es bei der Duldung: eine Liste,
die `occ config:app:set` als Objekt gespeichert hat, gilt weiter mit ihren
Werten, und das nächste Speichern der Seite schreibt sie als Liste zurück.

Die sechs reinen Muster-Codes kann die Ordnerliste nicht auslösen. Ihre
Prüfung ist bis auf `wildcard` (ab 1.7.0, nur für neue Einträge) die von 1.4.2. Steht in `appconfig` eine Liste, die nicht über die
Seite kam (`occ config:app:set findling exclusion_patterns`), gilt dieselbe
Prüfung beim Lesen: ein unbrauchbarer Eintrag gilt nicht und erscheint nicht,
Einträge über der Grenze von 32 werden nicht angewendet, und das Protokoll nennt
nur die Zahl der verworfenen Einträge.

### Was beim Speichern passiert

Vor dem Schreiben fragt die Seite nach, wie bei neuen Ordnern, aber ohne Zahl:
"Indexierte Inhalte entfernen? Der Ausschluss von `*.key` entfernt außerdem die
bereits indexierten Dokumente, auf die dieses Muster passt, aus dem Index." Eine
Zahl gibt es für Muster nicht, weil sich ein Muster nicht billig in Ordner
auflösen lässt (PE-5).

Danach wirkt ein Muster auf drei Wegen:

1. **Neue und geänderte Dateien** unter einem Muster reiht weder der
   Ereignis-Listener noch der Crawl ein. Das gilt ab dem Speichern.
2. **Weg A, der Kehrjob.** Jede Änderung der Musterliste, nach der noch
   mindestens ein Muster steht, plant genau einen `ExclusionSweepJob`. Er beginnt in der nächsten Cron-Runde, geht in Bändern
   (1000 Dateien oder 30 Sekunden je Lauf) über jeden Mount und reiht für jede
   bereits indexierte Datei unter einem Muster einen Löschauftrag ein. Auf einer
   großen Instanz läuft er über mehrere Cron-Runden. Ändert sich die Liste
   währenddessen, endet der alte Lauf und ein neuer beginnt von vorn.
3. **Weg C, der Abgleich als Netz** (D-33-01). Spätestens beim nächsten
   Abgleichzyklus verlässt jede Datei den Index, die der Container kennt und die
   unter einer Regel liegt, geändert oder nicht. Der Takt kommt aus
   `FINDLING_RECONCILE_MIN_INTERVAL_HOURS` (Vorgabe 24 Stunden),
   `FINDLING_RECONCILE_HOUR` (Vorgabe 2 Uhr Containerzeit) und dem Ruhe-Gate
   `FINDLING_RECONCILE_QUIET_MAX`, das seit 1.7.0 höchstens zwei Intervalle lang
   hält (Rückhalt, #25), siehe `docs/reconcile.md`. Dieser Weg fängt
   ein, was Weg A nicht sieht: eine Regel, die per `occ` gesetzt wurde, einen
   Mount, der später auftaucht, einen Ordner, der innerhalb eines Mounts unter
   eine Regel umbenannt wird. Er gilt für Präfixe genauso.

In beiden Räumwegen verschwinden auch die alten Einträge dieser Dateien aus der
Fehlerliste, `skipped(no_text_layer)` eingeschlossen (Owner-Entscheid vom 13.10.2026, Issue #22).
Das gilt seit 1.5 auch für das Räumen nach einem neuen Präfix.

Die Kopfzahl zieht mit der nächsten Nachzählung nach: gespeicherte Regeln machen
sie fällig, und `ScanRecountJob` prüft das alle 15 Minuten. Bis dahin können
Nenner und "Bewusst ausgelassen" noch den alten Stand zeigen. Die Diagnose einer
Einzeldatei rechnet live und zeigt "Durch Regel ausgeschlossen" sofort nach dem
Speichern, mit der Abhilfe "Den passenden Eintrag unter "Ausgeschlossene Ordner"
oder "Ausgeschlossene Muster" entfernen."

Seit 1.6 sagt die Seite das auch selbst (Plan 39-01, L-36-06): nach dem
Speichern geänderter Regeln steht im Block "Deckungsgrad der Suche" der Hinweis "Die
Ausschlussregeln wurden geändert. Die Suche wendet sie sofort an, die Zähler
auf dieser Seite folgen, sobald sie neu ermittelt sind." Er bleibt stehen, bis
die Nachzählung nach der Änderung begonnen hat und weder ein Crawl- noch ein
Räumjob mehr in der Jobliste steht, und verschwindet dann von selbst. Dieselben
Regeln noch einmal zu speichern ist keine Änderung und zeigt ihn nicht.

Neben "Bewusst ausgelassen: 0" steht seit 1.6 ein eigener Satz (L-36-05):
"Derzeit ist nichts bewusst ausgelassen. Hier stünden Dateien, die zu groß sind,
von einem Typ, den Findling nicht liest, oder durch eine Regel ausgeschlossen,
und sie zählen nicht im Nenner darüber." Ab einer ausgelassenen Datei steht
wieder der bisherige Erklärsatz.

**Die Dateien selbst bleiben unverändert**, wie beim Räumen nach Präfixen: es
verschwinden Indexzeilen, nichts auf der Platte.

### Ein Muster entfernen

Wird ein Muster entfernt, endet ein laufender Kehrjob bei seiner nächsten
Prüfung, ohne weiter zu räumen. Die Dateien kommen über den Abgleich zurück: im
nächsten Zyklus sind sie für den Container unbekannt und liegen unter keiner
Regel mehr, also werden sie gelesen. Eine Datei, die sich vorher ändert, kommt
schon über den Ereignis-Listener zurück. Wer nicht warten will, nimmt wie bei
den Präfixen `occ findling:index --restart`, das jedes Dokument der Instanz neu
liest.

### Muster oder Ordner?

Ein fester Ordner gehört unter "Ausgeschlossene Ordner": das ist der schnellere
Vergleich, und nur dort nennt die Bestätigung eine Dokumentzahl. Ein Eintrag ohne
`*` und `?` wird in der Musterliste deshalb abgelehnt (`no_wildcard`, Owner-Entscheid
vom 13.10.2026); ein Literal-Muster wäre eine zweite Schreibweise derselben Regel und wirkte
anders als der gleichlautende Präfix. Beide Listen gelten nebeneinander: eine
Datei ist ausgeschlossen, wenn ein Präfix oder ein Muster sie trifft, und die
Präfixe werden zuerst geprüft.

### Was im Protokoll steht

Nur Zähler und Kennungen: Zahl der Muster, Zahl der geplanten Kehrjobs,
gesehene und geräumte Dateien je Lauf mit Speicher-ID und Cursor, verworfene
Einträge. Findling selbst schreibt nie ein Muster, einen Pfad oder einen
Fingerabdruck des Mustersatzes.

Zwei Zeilen des Nextcloud-Kerns sind davon ausgenommen, weil Findling sie nicht
schreibt (Audit 33-11, L-33-03): Auf Loglevel 0 (Debug) protokolliert der Kern
Abfragen samt Argumenten, darin kann ein Muster oder der Fingerabdruck stehen,
und er nennt das Argument eines Hintergrundjobs beim Start (Level 0) und bei
einem Fehler (Level 3, "Error while running background job"); beim Kehrjob ist
das der Fingerabdruck. Auf dem üblichen Loglevel 2 erscheint im Normalbetrieb
keine dieser Zeilen. Unabhängig davon trägt jede Zeile des Protokolls, auch eine
Warnung von Findling, im Feld `url` die Adresse der Anfrage, in der sie entstand,
bei einem Upload also dessen Pfad; dieses Feld setzt der Kern.

## Was beim Hinzufügen und beim Entfernen eines Ausschlusses passiert

Dieser Abschnitt beschreibt die Ordnerliste; für Muster steht dasselbe im
Abschnitt "Ausschlussmuster" oben.

**Hinzufügen.** Ein neuer Ausschluss räumt den Bestand aktiv (D-07): die Inhalte
und die ACL-Zeilen unterhalb des Präfixes verlassen den Index, damit der Index
die Regeln immer spiegelt und keine Geisterinhalte auffindbar bleiben. Weil das
eine Folge ist, die niemand versehentlich auslösen soll, nennt die Seite sie
vorher. Beim Speichern erscheint eine Inline-Bestätigung, die die Dokumentzahl
unter den neuen Präfixen nennt, gezählt bis zu einer Obergrenze von 5 000; ist
die erreicht, sagt die Seite "mindestens 5 000", weil eine exakte Zahl, auf die
niemand wartet, keine Hilfe ist. Erst nach der Bestätigung wird geschrieben.

Die Räumung selbst beginnt innerhalb einer Cron-Runde und läuft in Bändern durch
den Teilbaum jedes betroffenen Mounts. **Die Dateien selbst bleiben dabei
unverändert.** Findling schreibt nie in eine Nutzerdatei, und die Räumung ist
kein Löschen auf der Platte, sondern das Entfernen von Indexzeilen; das
Prüfsummen-Gate über das Referenzkorpus hält diese Zusage bei jedem Commit fest.

**Entfernen.** Einen Präfix zurückzunehmen heilt sich selbst, und zwar langsam.
Die Dateien werden wieder aufgezählt, aber eingesammelt werden sie vom
nächtlichen Abgleich, und der hält sich zurück, solange
`FINDLING_RECONCILE_MIN_INTERVAL_HOURS` es sagt (Default 24 Stunden). Die Seite
nennt diese Latenz, denn ohne sie würde ein Admin einen Präfix entfernen, neu
laden, nichts passieren sehen und Warten nicht von Kaputt unterscheiden können.
Wer nicht warten will, nimmt den ausgeschriebenen Ausweg:

```bash
occ findling:index --restart
```

Das reiht jeden Mount neu ein und liest damit jedes Dokument der Instanz noch
einmal. Es ist der Notausgang und nicht der Normalweg.

## Der Größen-Cap und die doppelte Durchsetzung

Der Cap wird an zwei Stellen durchgesetzt, und das ist der Grund, warum das
Eingabefeld nach oben geklemmt ist.

Die PHP-Seite kennt den Cap aus `appconfig` und wendet ihn im Crawl an, aus dem
Cache-Eintrag, noch vor dem Download. Der Container wendet ihn ein zweites Mal
an: `nc/client.py` bricht den Download bei `settings().max_file_bytes` ab, und
`extract/dispatch.py` prüft die Größe noch einmal. `settings()` liest dabei
ausschließlich Umgebungsvariablen und ist `lru_cached`, also beim Prozessstart
festgelegt.

Ein PHP-Wert oberhalb von `FINDLING_MAX_FILE_BYTES` hätte deshalb keine Wirkung,
sondern eine schlimmere Folge: die Datei würde eingereiht, der Container würde
den Download abbrechen und `skipped(too_large)` schreiben, und die Seite würde
daneben einen Cap anzeigen, unter dem die Datei angeblich liegt. Das ist genau
der Widerspruch zwischen Seite und Verhalten, den diese Phase beseitigt. Deshalb
meldet der Container seinen eigenen Deckel in der Statusantwort, die Seite merkt
sich diesen Wert (er überlebt damit einen gestoppten Container) und klemmt die
Eingabe daran.

Um darüber hinaus zu gehen, reicht die Seite nicht. `FINDLING_MAX_FILE_BYTES`
ist eine Deploy-Option, und AppAPI kann sie nach dem Deploy nicht mehr ändern;
eine App-Einstellung dafür gibt es nicht. Der Weg steht im nächsten Abschnitt.
Danach meldet der Container den neuen Deckel, die Obergrenze des Feldes wandert
mit, und der Wert lässt sich auf der Seite setzen.

<a id="limits-per-file"></a>
## Grenzen je Datei ändern

Im Block "Regeln und Grenzen" zeigt die Seite unter dem Feld "Größte zu lesende
Datei" vier Grenzen je Datei, jede mit dem Namen ihrer Deploy-Option. Die Werte
kommen aus der Statusantwort des Containers und werden auf der Seite nur
gelesen, keiner ist ein Eingabefeld. Grenzwerte in der Oberfläche editierbar zu
machen ist bewusst außerhalb des Umfangs, weil AppAPI eine Deploy-Option nach dem
Deploy nicht mehr ändert.

| Grenze | Deploy-Option | Standard | Wirkung |
|---|---|---|---|
| Größte Datei, die das Backend liest | `FINDLING_MAX_FILE_BYTES` | 52428800 (50 MB) | Größere Dateien werden schon beim Durchlaufen der Dateiliste als `skipped(too_large)` übersprungen und nie gelesen. |
| Speicher, den ein Dokument beim Lesen belegen darf | `FINDLING_EXTRACT_ADDRESS_SPACE_BYTES` | 536870912 (512 MiB) | Deckelt den Adressraum des Prozesses, der ein Dokument liest; ein Dokument darüber endet als `failed(out_of_memory)`. |
| Gelesene Zellen je Tabellendatei | `FINDLING_MAX_CELLS` | 200000 | Eine Tabelle mit mehr Zellen wird als `skipped(too_many_cells)` übersprungen, nicht teilweise indexiert. |
| Gelesene Seiten je gescanntem Dokument | `FINDLING_OCR_MAX_PAGES` | aus dem Profil: 30 Sparsam, 100 Standard, 150 Leistung | Darüber wird das Dokument mit den gelesenen Seiten indexiert und als gekürzt markiert. Ein gesetzter Wert überstimmt das Profil. |

Die Standardwerte stehen in `backend/src/findling/config.py`, die Beschreibungen
der Optionen in `backend/appinfo/info.xml`. Eine Grenze, die ein Container der
Version 1.4 noch nicht meldet (Speicher je Dokument und Zellen), bleibt auf der
Seite verborgen statt mit 0 zu erscheinen.

Eine Deploy-Option wird beim Deploy gesetzt, und AppAPI 34 übernimmt sie danach
unverändert, auch bei einem Update. Zum Ändern einer Grenze:

1. Das Backend abmelden, **ohne** `--rm-data`:

   ```bash
   occ app_api:app:unregister findling_backend
   ```

   Der Datenspeicher des Containers (`nc_app_findling_backend_data`) bleibt dabei
   erhalten, mit Index, Vektoren und Zustand. Die Begleit-App mit ihren Regeln
   bleibt ebenfalls unberührt.
2. "Findling Backend" erneut bereitstellen und dabei den neuen Wert setzen:
   entweder in der Nextcloud-Oberfläche unter "Apps" bei der Installation in den
   Deploy-Optionen, oder per `occ app_api:app:register` mit `--env`, zum Beispiel
   `--env FINDLING_MAX_CELLS=400000`.
3. Nach dem Start meldet der Container den neuen Wert, und die Seite zeigt ihn
   beim nächsten Abfragen ohne Neuladen.

Daten und Index bleiben dabei erhalten; der neue Wert gilt für die Dateien, die
danach gelesen werden. Für `FINDLING_MAX_CELLS` sagt `info.xml` ausdrücklich:
eine schon übersprungene Tabelle wird wieder gelesen, wenn sie sich ändert. Wie lange die Neuregistrierung dauert und was eine
`docker update`-Grenze dabei verliert, steht in `docs/performance.md`
(Abschnitt zur Wiederherstellung per Neuregistrierung).

## Hinweis bei parallelem fulltextsearch

Ist eine der beiden Apps `fulltextsearch` oder `files_fulltextsearch` neben
Findling aktiviert, für alle oder nur für eine Gruppe, zeigt der Block
"Deckungsgrad der Suche" einen gelben Hinweis. Die Folge: beide Systeme
durchsuchen dieselben Dateien, und Treffer aus derselben Datei können doppelt in
der Suchleiste erscheinen, einmal unter "Dateiinhalte" und einmal in der Gruppe
von fulltextsearch. Plattform-Apps wie `fulltextsearch_elasticsearch` lösen den
Hinweis allein nicht aus, weil sie nichts in die Suchleiste bringen.

Der Link "Schritte in der Dokumentation" führt auf die Umstiegs-Seite in der
Sprache des Admins ([migrate-from-fulltextsearch.md](migrate-from-fulltextsearch.md),
auf Englisch und Französisch daneben). Nach dem Deaktivieren der Apps ist der
Hinweis beim nächsten Laden der Seite weg; das Abfragen alle fünf Sekunden
schaltet ihn nicht um, weil die Apps auf der Apps-Seite gewechselt werden und
die Statusseite danach ohnehin neu geladen wird.

## Dateisperren und Hintergrundjobs (ab 1.7.0)

Die Indexierung über alle Speicher läuft in Scheiben: Cron und
`occ background-job:execute` arbeiten sie im CLI ab, die Nachschub-Route im
Webserver. Damit keine Scheibe zweimal gleichzeitig läuft, nimmt jede Scheibe
eine Dateisperre über den Sperrdienst von Nextcloud. Das trägt nur, wenn CLI und
Webserver dieselben Sperren sehen.

- **Bedingung des Hinweises:** die Dateisperren sind eingeschaltet und
  `memcache.locking` in `config.php` ist `\OC\Memcache\APCu` oder
  `\OC\Memcache\ArrayCache` (mit oder ohne führenden Backslash; ein anders
  geschriebener Name zählt nur, wenn PHP die Klasse unter ihm findet, sonst
  sperrt Nextcloud ohnehin in der Datenbank, und der Hinweis bleibt aus). APCu
  liegt im Speicher eines PHP-Prozesses bzw.
  eines FPM-Pools; Cron und Webserver teilen ihn nicht, zwei Cron-Läufe auch
  nicht. ArrayCache lebt nur für eine einzige Anfrage. Dann steht im Block
  "Deckungsgrad der Suche" direkt unter dem Hinweis zu fulltextsearch:

  "Die Dateisperren dieses Servers können Hintergrundjobs nicht
  auseinanderhalten: Sie liegen in einem lokalen Cache wie APCu, den Cron-Jobs
  und Webserver nicht teilen. Ein Teil der Indexierung kann dann zweimal
  gleichzeitig laufen. Mit Redis oder der Datenbank für die Dateisperren
  passiert das nicht."

- **Folge:** ein Teil der Indexierung kann doppelt laufen, still, ohne Meldung
  im Protokoll. Die Lücke besteht seit 1.4.0 (für die Sperre der Scheiben schon
  seit 1.2.0) und ist mit 1.7.0 nicht neu.
- **Abhilfe:** Redis, Memcached oder die Datenbank für die Dateisperren, also
  `memcache.locking` auf Redis setzen (`'memcache.locking' => '\OC\Memcache\Redis'`
  samt `redis`-Eintrag) oder den Eintrag `memcache.locking` entfernen; ohne ihn
  sperrt Nextcloud in der Datenbank. Den Hinweis zeigt die Seite beim nächsten
  Laden nicht mehr; das Abfragen alle fünf Sekunden schaltet ihn nicht um, weil
  sich der Wert nur mit `config.php` ändert.
- **Ausgeschaltete Dateisperren** (`'filelocking.enabled' => false`): dieselbe
  Folge, die Scheiben sperren gar nicht. Findling zeigt dafür keinen eigenen
  Hinweis, weil die Einrichtungsprüfung "Transactional File Locking" von
  Nextcloud (Verwaltung, Übersicht) diese Einstellung schon als Fehler meldet.
  Abhilfe dort: den Eintrag `'filelocking.enabled' => false` aus `config.php`
  entfernen, die Dateisperren also nicht ausschalten.
- **Grenze:** die Seite liest nur den Wert aus `config.php`. Fehlt die Klasse
  des Sperr-Caches nur in einer Laufzeit, etwa die PHP-Erweiterung redis nur im
  CLI, fällt diese Laufzeit still auf die Datenbank zurück, während der
  Webserver in Redis sperrt. Die Sperren sind dann ebenfalls getrennt, und die
  Seite erkennt das nicht. Prüfen lässt es sich mit `php -m` im CLI und in der
  PHP-Info des Webservers. Ist APCu im Webserver nicht verfügbar, sperrt der
  Webserver in der Datenbank; ob das CLI dann in einem eigenen APCu sperrt,
  sieht die Seite nicht und zeigt den Hinweis trotzdem.

## Hinweis bei wartendem Abgleich

Seit 1.7.0 (Issue #25, Befund F2). Unter dem Satz zum nicht antwortenden
Content-Gateway steht dann:

"Eine lange Warteschlange hält den Abgleichlauf schon länger als sein Intervall
auf. Er läuft trotzdem, sobald er doppelt so lange gewartet hat, und dieser
Hinweis bleibt, bis er alle Dateien durchgesehen hat; bis dahin können Dateien
in der Suche fehlen, die nur er findet, zum Beispiel neue Dateien auf externen
Speichern."

- **Bedingung:** der Container sendet `reconcileHeldSince`, den Zeitpunkt, ab
  dem die Ruhemarke `FINDLING_RECONCILE_QUIET_MAX` einen fälligen Abgleich
  aufhält, sobald er mindestens ein Intervall
  (`FINDLING_RECONCILE_MIN_INTERVAL_HOURS`, Vorgabe 24 Stunden) alt ist. Bei
  abgeschaltetem Abgleich, ohne Zeitpunkt und in der Backup-Pause ist das Feld
  null und der Hinweis verborgen. Ein Container vor 1.7.0 sendet das Feld nicht.
- **Was passiert:** nach zwei Intervallen läuft der Abgleich trotzdem, nie
  während eines Crawls. Der Hinweis verschwindet, sobald der Zyklus alle Mounts
  durchgesehen hat. Einzelheiten: `docs/reconcile.md`, Abschnitt "Rückhalt bei
  langer Warteschlange".
- **Abhilfe:** in der Regel nichts tun, der Rückhalt holt den Abgleich nach.
  Wer ihn früher laufen lassen will, hebt `FINDLING_RECONCILE_QUIET_MAX` bewusst
  an; der Abgleich setzt dann erst bei mehr wartenden Zeilen aus und belastet
  die Instanz neben einem Rückstand stärker.

## Backup-Pause

Unter der Zeile zum Laufzustand steht der Schalter "Indexierung pausieren"
beziehungsweise "Indexierung fortsetzen" (Issue #37).

- Schalter und `occ findling:pause` / `occ findling:resume` wirken gleich: beide
  schreiben denselben Schlüssel `findling/paused`. Der Schalter folgt dem
  gespeicherten Wunsch, die Zeile darüber dem Zustand, den das Backend meldet.
- **Pause wird vorbereitet:** der laufende Stapel endet regulär, bei OCR kann
  das bis etwa 30 Minuten dauern. In diesem Zustand noch kein Backup starten.
- **Pausiert:** das Backend schreibt nichts mehr auf sein Volume. Erst jetzt das
  Backup starten.
- **Unbekannt:** das Backend kann den Pausenwunsch noch nicht lesen und hält
  die Indexierung deshalb an.
- **Backend kennt die Pause nicht:** ein Backend vor 1.6.2 ignoriert den Wunsch.
  Beide Apps auf dieselbe Version aktualisieren.
- Die Suche läuft in der Pause weiter.
- Die Crawl-Jobs der Companion-App laufen weiter. Sie schreiben nur in die
  Nextcloud-Datenbank, nicht auf das Volume des Backends; die Warteschlange
  wächst also und wird nach dem Fortsetzen abgearbeitet.
- In der Pause blendet die Seite die Restzeit-Schätzung, den Satz zum nicht
  antwortenden Content-Gateway, den Hinweis zum wartenden Abgleich und den
  Stillstands-Satz aus. Die Zahlen der
  Nextcloud-Seite bleiben sichtbar.
- Ablauf eines Backups mit Pause: [backup.md](backup.md).

## Der occ-Zweitzugang

Für einen Support-Fall ist der wichtigste Zugang der ohne Browser, und die Seite
kann ihn nicht liefern: ihre Routen verlangen das Anfrage-Token einer echten
Browsersitzung. Dafür gibt es `occ findling:diagnose`. Das Kommando ruft dieselbe
Funktion wie die Route, `AdminViewService::diagnose()`, und hat keine eigene
Zustandslogik, es gibt also keine zweite Vorrangregel, die driften könnte.

Eine Eingabeart je Beispiel:

```bash
# als Datei-Id, so wie sie in der Fehlerliste steht
occ findling:diagnose 190

# als Pfad in der Schreibweise, die Nextcloud führt
occ findling:diagnose testuser/files/corpus/09-bescheid.pdf

# als Kurzform aus Besitzer und Pfad relativ zum files-Ordner
occ findling:diagnose testuser:corpus/09-bescheid.pdf

# als Pfad in einem Team Folder, ohne Nutzer davor
occ findling:diagnose admins-hh/Vertrag.pdf
```

Ausgegeben werden Zustand, Grundcode, Label, Abhilfe, Pfad, Besitzer, Datei-Id,
Papierkorb- und Freigabestand, der letzte Prüfzeitpunkt und ausdrücklich, ob das
Backend geantwortet hat. Eine Eingabe, die keine Datei benennt, ist eine Auskunft
und kein Fehler: das Kommando sagt es und endet mit Exit-Code 0. Nur eine leere
oder zu lange Eingabe wird mit einem statischen Satz abgewiesen, und der Wert
selbst erscheint in keiner Logzeile, denn was in diesem Feld ankommt, ist ein
Dateiname.

Weil occ keine Sitzung hat, nimmt das Kommando für den Aufruf beim Container das
erste aktivierte Mitglied der Gruppe `admin` als Identität; AppAPI signiert
seinen Header damit. Lässt sich keines ermitteln, etwa weil die Verwaltung dieser
Instanz an eine Gruppe anderen Namens delegiert ist, sagt die Ausgabe "backend
answered no" statt einen Zustand zu behaupten. Die Hälfte, die aus Nextcloud
kommt, steht trotzdem da.

Der Zweitzugang zu den Zahlen liegt auf der Container-Seite:
`backend/src/findling/tools/index_status.py`, derselbe Gedanke für die Zähler
statt für die einzelne Datei.

## Was die Seite bewusst nicht kann

Drei Dinge fehlen absichtlich, und jedes davon ist eine Entscheidung und kein
offener Punkt.

**Keinen Textauszug in der Diagnose.** Ein Snippet ist Dateiinhalt und bleibt an
SRCH-02 gebunden, wo es nur für einen Treffer gebaut wird, der den
Berechtigungs-Recheck schon überlebt hat. Diese Linie hier zu verwischen ist der
Weg, auf dem ein Verwaltungswerkzeug zu einem Inhaltsleck wird. Der Container
meldet eine Zeichenzahl, und selbst die wird nicht weitergegeben: eine Zahl
könnte man anzeigen, einen Text nicht, und der kürzeste Weg, beides
auseinanderzuhalten, ist keines von beiden zu tragen.

**Kein Alter der ältesten wartenden Zeile.** Die Tabelle `findling_queue` hat
keine Spalte `created_at`, und eine dafür nachzurüsten wäre eine Migration für
eine Zahl, die die eigentliche Frage nicht beantwortet. Wer wissen will, ob etwas
hängt, will wissen, ob die Hintergrundjobs dieser Instanz laufen, und das
beantwortet `lastJobRun` mitsamt dem Stockt-Zustand: mehr als 30 Minuten ohne
Lauf bei wartender Arbeit, also sechs verpasste Runden des
Fünf-Minuten-Systemcrons.

**Keinen Erweitert-Bereich mit zwanzig Optionen.** Die Zielgruppe sind
Selbsthoster und kleine Organisationen, und die Optionsflut ist einer der Gründe,
an denen das Vorgängerprojekt gescheitert ist. Es bleibt bei vier Schaltern.
Der Block Leistungsprofil wahrt ADM-04: ein Auswahlfeld plus ein davon
abhängiges Häkchen, kein Aufklappen, keine Einzelwerte zum Einstellen.
Alles andere ist eine Umgebungsvariable des Containers, dokumentiert dort, wo sie
gemessen wurde, und keine Zeile auf dieser Seite.

## Wo die Seite lokal zu sehen ist

Die Sichtprobe läuft gegen die Instanz aus `docs/dev-setup.md`, als `admin`
angemeldet, unter `/settings/admin/findling`.

Zum Port, weil er in den Artefakten zweimal unterschiedlich steht: die
Compose-Datei liest `FINDLING_PORT` und hat 8080 als Default, und der
Phase-1-Abschnitt von `docs/dev-setup.md` benutzt genau diesen Default. Ab dem
Phase-2-Abschnitt schreibt dasselbe Dokument ausdrücklich `FINDLING_PORT=8090`
vor, weil auf der Entwicklungsmaschine eine zweite lokale Nextcloud die 8080
hält und zwei Instanzen auf einem Port nicht laut scheitern, sondern die Anfragen
der jeweils anderen beantworten. Die laufende Entwicklungsinstanz antwortet daher
auf 8090, und die Angabe 8090 im UI-Vertrag ist richtig. Wer die
Umgebungsvariable nicht exportiert, landet auf 8080 und sucht dann eine Seite,
die auf einem anderen Port steht.
