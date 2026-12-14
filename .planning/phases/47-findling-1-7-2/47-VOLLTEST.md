# Volltest 47-19: Findling 1.7.2

Stand: 2026-12-10. Docker-Fenster unter B4: 03:04 bis 03:21 für den Aufbau, ab 03:21 für den Volltest; freier Speicher vor dem ersten Start 7 881 224 KiB, vor dem zweiten 8 267 584 KiB, Grenze 4 194 304 KiB eingehalten, vorher lief kein Container. Playwright 1.59.1 per Skript, Chromium headless; das Playwright-MCP war getrennt. Bilder unter `bilder/volltest/`.

## Stand

| Teil | Stand |
|---|---|
| Repository-Kopf | 64a8e954 (Code gleich audited_head a0fce075 und ci_head 4010cbe0; beide Diffs außerhalb `.planning` leer) |
| Begleit-App vorher | 1.7.1 aus einem Arbeitsbaum am Tag v1.7.1 (a3c94c16), in den Container gemountet |
| Begleit-App nachher | `php/` des Repository-Kopfs, `installed_version` 1.7.2 nach `occ upgrade` |
| Backend vorher | `ghcr.io/street1983nk/findling_backend:1.7.1` |
| Backend nachher | `ghcr.io/street1983nk/findling_backend:4010cbe07743ade7c91631e120915922c64eaf63`, Abdruck `sha256:a14643fb307d98087765f5762f0c23f2547824b1ecb2fddd6170bbab6301acf4`, bitidentisch mit `:dev` |
| Ausgelieferte Dateien | 110 Dateien der Begleit-App im Container bitgleich zum jeweiligen Arbeitsbaum, vor und nach dem Update; Gegenprobe: eine verfälschte Summe fällt auf |
| Instanz | Nextcloud 34.0.3 (SQLite), groupfolders 22.0.8, AppAPI 34.0.0 |
| Weg | Store-Installationsweg: HaRP hält den Docker-Socket, der Deploy-Daemon zieht das Abbild und erzeugt den ExApp-Container; Vorproxy für beide Richtungen geprüft, `status.php` 200 und `/exapps/app_api/v1.44/_ping` 200 |
| Aufbau | T01 bis T10 im Root-Jail auf Storage 1 mit zehn verschiedenen Wurzel-IDs, Kontrolle K11 auf Storage 16; Wächterlauf `guard` grün |
| Abweichung | Die Anmeldung an 1.7.1 lief mit `--env FINDLING_RECONCILE_ENABLED=false`, damit der Bestand ungestört entsteht; derselbe Haken, den `shared_storage_64.sh` in der CI setzt. Der Kandidat lief danach ohne jede Umgebungsvorgabe, also mit den Werkseinstellungen. |
| Abweichung | Der Erstlauf-Assistent (`firstrunwizard`) wurde abgeschaltet: sein Fenster legte sich über jede Aufnahme. |

## Der Defekt und seine Heilung im Bedienweg

Nach der Erstindexierung an 1.7.1 waren 33 von 33 Dateien über die Unified-Search-Schnittstelle auffindbar. Dann lief der einmalige Aufholzyklus:

```
INFO:findling:one catch-up cycle after the upgrade runs once
INFO:findling.worker.reconcile:reconcile round walked, mounts=15 slices=15 seen=230 stale=1 missing=270 given_up=0
INFO:findling.worker.reconcile:the catch-up cycle has run, the reconcile stays switched off
```

Danach fand die Suche die Dateien des geteilten Speichers nicht mehr:

| Stand | Dateien der zehn Team Folders (30) | Dateien der Kontrolle K11 (3) |
|---|---|---|
| nach der Erstindexierung | je 1 Treffer | je 1 Treffer |
| nach dem Aufholzyklus an 1.7.1 | je 0 Treffer | je 1 Treffer |
| nach dem Update auf 1.7.2 | je 1 Treffer | je 1 Treffer |

Die 30 ist dieselbe Zahl, die die CI als Lösch-Aufträge und als Grabsteine zählt; hier steht sie zum ersten Mal als das, was ein Nutzer sieht. Am Kandidaten läuft dieselbe Runde je Mount-Wurzel und findet nichts mehr als fehlend:

```
INFO:findling.worker.reconcile:reconcile mount done, storage=1 root=142 seen=3 unchanged=0 stale=3 missing=0 checked=0
INFO:findling.worker.reconcile:reconcile round walked, mounts=15 slices=15 seen=230 unchanged=200 stale=30 missing=0 given_up=0 checked=0 blocked=0
INFO:findling.index.writer:committed 30 documents
INFO:findling.worker.poller:pass finished, claimed=30 indexed=30 skipped=0 failed=0 unchanged=0 handed_ocr=0 handed_embed=30 requeued=30 embedded=0 committed=30 slots=1 throttled=0
```

Das Lesezeichen liegt am Kandidaten je (storage_id, root_id): `reconcile_mounts` führt 15 Zeilen, davon zehn für Storage 1 mit zehn verschiedenen `root_id`. Die alte Tabelle `reconcile` steht unverändert mit ihren fünf Zeilen daneben, wie für den Rückweg vorgesehen.

## Probentabelle

| Probe | Sprache | Erwartung | Ergebnis |
|---|---|---|---|
| P-UPD | alle | Update 1.7.1 auf 1.7.2, Begleit-App zuerst, Suche direkt danach mit Treffer vor dem ersten Aufruf der Admin-Seite, keine Drift-Warnung | grün: `Update successful`, `installed_version` 1.7.2, um 02:36:18 UTC ein Treffer mit Ausschnitt; Zeilen „report different versions" vorher 0, nachher 0 |
| P-COV | alle | Abdeckung nach dem Update gleich 1.7.1 auf demselben Aufbau, kein Rückschritt | grün: `oc_findling_scan_stats` vor und nach dem Update zeichengleich (sechs Zeilen); Storage 1 trägt `files_seen=3` statt 30, der Nenner geteilter Speicher bleibt also wie in 1.7.1 (E-47-12, Issue-Entwurf 1 in 47-ISSUES-SPAETER.md) |
| P-TF | DE, EN, FR | Suche findet Dateien aus T01 und T10, Treffer führen in den richtigen Ordner | grün je Sprache: je 1 Treffer, `attributes.fileId` gleich der erwarteten Id, Pfade `__groupfolders/1/doc-N.txt` und `__groupfolders/10/doc-N.txt` |
| P-DEL | DE, EN, FR | Löschen: kein Treffer mehr; Wiederherstellen: wieder Treffer | Löschen grün (1 auf 0) in allen drei Sprachen; Wiederherstellen bringt den Treffer nicht sofort zurück, siehe Befund B-47-19-01 |
| P-MOVE | DE, EN, FR | Verschieben zwischen zwei Team Folders: weiter genau ein Treffer | grün je Sprache: nach dem Verschieben genau 1 Treffer, dieselbe Datei-Id (364, 365, 366), Pfad jetzt `__groupfolders/3/doc-N-verschoben.txt`, und T03 trägt die Ordner-Id 3 |
| P-RIGHTS | DE, EN, FR | Nutzer ohne Gruppenrecht auf T05 sieht keine Treffer aus T05 | grün je Sprache: Mitglied 1 Treffer, Nutzer ohne Recht 0; Gegenprobe desselben Nutzers in T06 ergibt 1, er sucht also wirklich (T-47-42) |
| P-XSS | DE, EN, FR | Dateiname mit Markup nur als Text, Konsole leer | grün je Sprache: `window.__p47` bleibt undefiniert, kein `img` aus dem Namen gebaut, der Name steht als Text, Konsole leer; der Name ging mit `PUT` 201 durch, die Probe prüft also die Darstellung und nicht die Eingangskontrolle (T-47-43) |

Die Datei für P-XSS heißt `<img src=x onerror="window.__p47=1">.txt` und liegt in T06. Bilder: `de-xss.png`, `en-xss.png`, `fr-xss.png`.

## Playwright-Matrix

18 Zellen: DE, EN und FR je 1280, 375 und 320 px, hell und dunkel. Je Zelle drei Aufnahmen, Admin-Seite als Verwalter, eigene Ergebnisseite und Einheitliche Suche als Gruppenmitglied, zusammen 54 Bilder `volltest/<sprache>-<breite>-<thema>-<seite>.png`, dazu die drei Bilder der Probe P-XSS. Sprache und Thema stehen am Konto (`occ user:setting ... core lang` und `theming enabled-themes`), nicht nur im Browser.

Ergebnis, in allen 18 Zellen gleich:

| Messung | Ergebnis |
|---|---|
| waagerechtes Scrollen, Admin-Seite | 0 px |
| waagerechtes Scrollen, Ergebnisseite | 0 px |
| waagerechtes Scrollen, Einheitliche Suche | 0 px |
| Konsolenfehler auf der Admin-Seite | 0 |
| Treffer auf der Ergebnisseite | 1 |
| Dialog der Einheitlichen Suche | geöffnet, in jeder Zelle über einen gewöhnlichen Klick |
| Konsolenfehler auf der Seite der Einheitlichen Suche | 1, in allen 18 Zellen derselbe, siehe Befund B-47-19-02 |

Hell und dunkel sind in jedem der neun Paare verschiedene Bilder. Die Sprache wirkt sichtbar: Admin-Seite „Deckungsgrad der Suche", „Search coverage", „Couverture de la recherche"; Ergebnisseite „Treffer für „zsbmmargqmds"", „Results for "zsbmmargqmds"", „Résultats pour « zsbmmargqmds »"; Rubrik im Dialog „Dateiinhalte", „File contents", „Contenu des fichiers". Die französischen und deutschen Anführungszeichen stehen richtig.

## Sprachprüfung

Seit v1.7.1 hat sich kein Sprachkatalog geändert: `git diff --stat v1.7.1..HEAD -- php/l10n` ist leer. In `php/appinfo/info.xml` ändern sich nur die sechs Dokumentationslinks von `blob/v1.7.1` auf `blob/v1.7.2` und die Version. Die sichtbaren Oberflächentexte von 1.7.2 sind damit zeichengleich mit 1.7.1; die Matrix belegt ihre Darstellung in DE, EN und FR, nicht neue Texte. Die neuen Links zeigen auf ein Tag, das erst Plan 47-20 setzt.

## Umlaut-Audit

Gedankenstriche U+2013 und U+2014 in allen seit v1.7.1 hinzugefügten Zeilen außerhalb `.planning`: 0 bei 14 199 Zeilen. Gegenprobe mit einem eingebauten Gedankenstrich: der Filter findet ihn.

Vorfilter `grep -nE "(ae|oe|ue)[a-z]|ss[^a-z]"` über die hinzugefügten Zeilen:

| Datei | hinzugefügt | Treffer | Bewertung |
|---|---|---|---|
| CHANGELOG.md | 19 | 1 | „unchanged", englisch |
| CHANGELOG.de.md | 20 | 1 | „dauert", keine Ersatzschreibung |
| CHANGELOG.fr.md | 19 | 1 | „indexé", französisch |
| docs/formats.md | 22 | 4 | „question", „included", „unchanged", „password", englisch |
| docs/reconcile.md | 111 | 4 | „aussähe", „gegenüber", „dass sie angeboten", „Abschluss": gewöhnliche Doppel-s-Stellen |
| docs/store-listing.md | 58 | 3 | „success", „Antwortcodes", keine Ersatzschreibung |
| docs/admin-page.md | 12 | 0 | - |
| docs/harp-tunnel.md | 13 | 0 | - |
| php/appinfo/info.xml | 7 | 0 | - |
| backend/appinfo/info.xml | 8 | 0 | - |
| docs/measurements/2026-12-dauerlauf-teamfolders/README.md | 326 | 34 | je geprüft: „neuen", „Dauerlauf", „Abschluss", „aes", „rss_sampler", „pass lines" und gleichartige. Der einzige verdächtige Treffer `verschluesselt` ist der Name einer vorhandenen Korpusdatei, `testdata/corpus/38-aes256-verschluesselt.pdf`, in Rückstrichen zitiert; die Prosa daneben schreibt „verschlüsselt". |

Keine Ersatzschreibung und kein Gedankenstrich gefunden.

## Befunde

| ID | Sprache | Breite | Modus | Befund | Schwere | Status |
|---|---|---|---|---|---|---|
| B-47-19-01 | DE, EN, FR | alle | beide | Eine im Papierkorb eines Team Folders wiederhergestellte Datei bleibt bis zum nächsten nächtlichen Abgleich unauffindbar. Ursache, in 47-19 Task 2 im Bedienweg bis zum Quelltext geklärt (groupfolders 22.0.8 auf Nextcloud 34.0.3): `TrashBackend::restoreItem()` stellt unmittelbar auf der Speicherschicht wieder her, über `moveFromStorage()` und `getUpdater()->renameFromStorage()`, und geht an der Node-Schicht vorbei; es entsteht kein `NodeRestoredEvent`. Das Löschen kommt dagegen an, weil sein Weg über `View::unlink()` läuft und dort `NodeDeletedEvent` ausgelöst wird, `moveToTrash()` im TrashBackend ist nur eine Zwischenstation und löst selbst nichts aus. Genau ein Signal bleibt übrig: `\OCP\Util::emitHook('\OCA\Files_Trashbin\Trashbin', 'post_restore', ...)` mit dem wiederhergestellten Pfad in `filePath`. Der gewöhnliche Papierkorb sendet denselben Hook (`files_trashbin/lib/Trashbin.php` Zeile 603) und zusätzlich das Ereignis (Zeile 607), ein Listener auf den Hook trüge also beide Fälle. `\OCP\Util::connectHook` ist in 34.0.3 vorhanden, seit 21.0.0 aber abgekündigt. Doppelte Auslösung erzeugt keine Doppelzeile, der QueueMapper hält dafür einen ausgeschriebenen Konfliktzweig. Kein Rückschritt gegen 1.7.1, denn `php/lib` ist seit v1.7.1 unverändert. Die Selbstheilung von 1.7.2 repariert es (`stale=1 missing=0`, `committed 1 documents`, `claimed=1 indexed=1`), aber erst in der Stunde 2 UTC (`RECONCILE_HOUR = 2`) und höchstens einmal je 24 Stunden (`RECONCILE_MIN_INTERVAL_HOURS = 24`). Dazu ein Zwischenzustand, am 2026-12-10 in der gemeinsamen Abnahme gemessen: gelöscht 07:28:51, wiederhergestellt 07:29:36, der Worker verarbeitete die Lösch-Zeile erst 07:30:02. In diesen gut zwanzig Sekunden stand der Treffer scheinbar wieder da, weil die Suche ihre Treffer nur gegen den Dateibaum filtert, solange das Dokument im Index steht; danach blieb er weg. | mittel | geklärt, Behebung in 1.8.0 (Owner-Entscheid 2026-12-10) |
| B-47-19-02 | DE, EN, FR | alle | beide | Auf der Dateienseite, auf der die Einheitliche Suche geöffnet wird, meldet die Konsole in jeder der 18 Zellen genau einen Fehler: `[tiptap error]: The editor view is not available. Cannot access view['dom']. The editor may not be mounted yet.` Er stammt aus Nextclouds eigener text-App (`/apps/text/js/Wrapper-*.chunk.mjs`), nicht aus Findling; die Admin-Seite und die Ergebnisseite von Findling melden in allen 18 Zellen null Fehler. | gering | fremd, keine Handlung |

Offene Befunde an Findling selbst: keine.

## Owner-Abnahme

Abgenommen am 2026-12-10, gemeinsam per Playwright auf der Dev-Instanz, Entscheid ja.

Durchgegangen wurde dreierlei.

1. Die Admin-Seite in FR bei 320 px, hell und dunkel: die Überschrift bricht um, beide Kennzahlen stehen bei 86 %, der Balken bleibt im Rahmen, kein waagerechtes Scrollen, im Dunkelmodus tragen Fließtext und Prozentzahl genug Kontrast, alle Akzente sitzen (`fr-320-light-admin.png`, `fr-320-dark-admin.png`).
2. P-DEL live in T04 als `ss64-vt47-a`: vor dem Löschen genau ein Treffer mit der Textzeile, nach dem Löschen meldet die Einheitliche Suche „Aucun résultat correspondant“, nach dem Wiederherstellen liegt die Datei wieder in T04 und die Suche findet sie weiterhin nicht. Genau das ist Befund B-47-19-01 (`abnahme/p-del-1-vorher.png`, `abnahme/p-del-2-geloescht.png`, `abnahme/p-del-3-wiederhergestellt.png`).
3. P-RIGHTS live als `ss64-vt47-c`: der Nutzer sieht T01 bis T04 und T06 bis T09, T05 fehlt schon in seiner Ordnerliste; das Wort aus T05 ergibt keinen Treffer, das Wort aus T06 genau einen, er sucht also wirklich (`abnahme/p-rights-1-ordner.png`, `abnahme/p-rights-2-t05-leer.png`, `abnahme/p-rights-3-t06-treffer.png`).

In der Abnahme wurde B-47-19-01 bis zum Quelltext geklärt und seine Beschreibung oben entsprechend ersetzt: die Wiederherstellung in Team Folders geht an der Node-Schicht vorbei, übrig bleibt allein der abgekündigte Hook `post_restore`, den der gewöhnliche Papierkorb ebenfalls sendet. Owner-Entscheid dazu: 1.7.2 bleibt im geplanten Umfang, die Behebung über einen Listener auf diesen Hook kommt in 1.8.0, der Fehlerbericht an groupfolders geht vom Owner aus.

Dabei wurde ein Zwischenzustand sichtbar, der vorher nicht beschrieben war: zwischen der Wiederherstellung und der Verarbeitung der Lösch-Zeile steht der Treffer kurz wieder da. Hier waren es gut zwanzig Sekunden. Er ist im Befund festgehalten und ändert dessen Schwere nicht.
