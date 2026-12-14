---
phase: 47-findling-1-7-2
plan: 19
subsystem: qa/volltest
tags: [issue-64, rel-09, volltest, playwright, i18n, team-folders, owner-abnahme]
requires:
  - "47-18: Release-Kopf 4010cbe0 in CI belegt, Image sha256:a14643fb"
  - "47-16: Version 1.7.2 an allen drei Lockstep-Stellen"
provides:
  - "Volltest DE/EN/FR auf einer Dev-Instanz am Store-Installationsweg (HaRP, Deploy-Daemon, Front-Proxy), sieben Proben und 18 Matrix-Zellen"
  - "Defekt #64 erstmals im Bedienweg reproduziert: an 1.7.1 null Treffer für 30 Dateien in zehn Team Folders, nach dem Update auf 1.7.2 alle 33 wieder auffindbar"
  - "Gemeinsame Owner-Abnahme per Playwright mit Entscheid ja, Belegbilder unter bilder/abnahme/"
  - "Befund B-47-19-01 bis zum Quelltext geklärt und mit Behebungsweg versehen"
  - "REL-09 Teil 'Volltest DE/EN/FR, Umlaut-Audit' erfüllt"
affects: [47-20, 47-22]
tech-stack:
  added: []
  patterns:
    - "Die Suchantwort ist die Wahrheit, nicht die Datenbank: jede Probe misst über die Unified-Search-Schnittstelle als der jeweilige Nutzer. Eine Probe, die den Ordnernamen in der Antwort sucht, prüft nichts, denn die Antwort trägt bauartbedingt /f/<id>."
    - "Ein Treffer, der nach einer Aktion kurz wieder auftaucht, ist kein Widerspruch, sondern ein Zwischenzustand: die Suche filtert gegen den Dateibaum, der Index folgt erst mit der Warteschlange. Ohne Zeitstempel aus dem Worker-Protokoll ist so etwas nicht zu deuten."
    - "Fehlt ein Ereignis, lohnt der Blick auf den alten Hook: eine App, die an der Node-Schicht vorbei arbeitet, lässt oft noch Util::emitHook übrig."
key-files:
  created:
    - .planning/phases/47-findling-1-7-2/47-19-SUMMARY.md
    - .planning/phases/47-findling-1-7-2/bilder/abnahme/ (sechs Bilder der Abnahme)
  modified:
    - .planning/phases/47-findling-1-7-2/47-VOLLTEST.md
    - .planning/phases/47-findling-1-7-2/47-FREIGABEN.md
    - .planning/STATE.md
decisions:
  - "47-19: Volltest abgenommen (Owner 'Ja'), Entscheid ja, nach gemeinsamer Durchsicht der FR-Bilder bei 320 px und zwei Live-Proben."
  - "47-19: B-47-19-01 bleibt in 1.7.2 unbehoben (Owner '1.7.2 wie geplant, Behebung in 1.8.0'). Begründung: kein Rückschritt gegen 1.7.1, die nächtliche Selbstheilung fängt den Fall ab, und der Behebungsweg läuft über eine abgekündigte Schnittstelle, die im Hotfix kurz vor dem Tag neuen Testbedarf erzeugt hätte."
  - "47-19: Der Fehlerbericht an groupfolders geht vom Owner aus, Claude postet in nextcloud/*-Repos nicht (B7)."
metrics:
  proben: "P-TF, P-DEL, P-MOVE, P-RIGHTS, P-COV, P-UPD, P-XSS je DE, EN und FR; sechs grün, P-DEL mit Befund B-47-19-01"
  matrix: "18 Zellen (DE/EN/FR je 1280, 375 und 320 px, hell und dunkel), 54 Bilder plus drei zu P-XSS; waagerechtes Scrollen überall 0 px, Konsolenfehler auf Findling-Seiten 0"
  defekt: "an 1.7.1 30 von 30 Dateien der zehn Team Folders ohne Treffer, drei Kontrolldateien je ein Treffer; nach dem Update missing=0 und 33 von 33 wieder auffindbar"
  abnahme: "drei Schritte live, sechs Belegbilder, Dauer rund zehn Minuten"
abweichungen:
  - "Die Erwartung des Plans zu P-DEL ('Wiederherstellen: Treffer zurück') trifft in Team Folders nicht zu. Der Plan nahm den gewöhnlichen Papierkorb als Maßstab; in groupfolders fehlt das Ereignis. Als Befund geführt, nicht als Fehlschlag."
  - "In der Abnahme zeigte die Oberfläche kurz einen Treffer, wo keiner erwartet war. Ursache war ein Zwischenzustand von gut zwanzig Sekunden, nicht ein Fehler; er ist jetzt im Befund beschrieben. Die vorherige Fassung des Befundes war in diesem Punkt unvollständig."
  - "Die Bilder der Abnahme liegen unter bilder/abnahme/, der Plan sah keine vor."
offen:
  - "B-47-19-01: Listener auf den Hook post_restore, für 1.8.0 einzuplanen; dazu ein Fehlerbericht an groupfolders (Owner sendet)"
  - "Die Commits nach 4010cbe0 sind lokal; der nächste Push braucht eine eigene Freigabe"
  - "Härtung des Wartebudgets in shared_storage_64.sh als Nachbesserung nach 1.7.2"
  - "47-20 Tag und Signatur-Probe steht aus, Tag-Datum 2026-12-10"
---

# 47-19: Volltest in drei Sprachen und Owner-Abnahme

Der Hotfix ist jetzt nicht nur in CI belegt, sondern im Bedienweg: auf einer Dev-Instanz, die über denselben Weg installiert wurde wie beim Nutzer, also HaRP-Proxy, Deploy-Daemon und Front-Proxy statt Handaufbau. Dort zeigte 1.7.1 den Defekt aus #64 so, wie ihn ein Admin erlebt: dreißig Dateien in zehn Team Folders auf einem Storage waren nach einer Abgleichsrunde nicht mehr auffindbar, die drei Kontrolldateien auf dem zweiten Storage blieben es. Nach dem Update auf 1.7.2 meldet der Abgleich je Mount `missing=0`, die Selbstheilung holt alle 33 zurück.

## Die Abnahme

Drei Schritte, gemeinsam mit dem Owner per Playwright gefahren.

Die französische Admin-Seite bei 320 px, hell und dunkel: Umbruch sauber, beide Kennzahlen bei 86 %, kein waagerechtes Scrollen, im Dunkelmodus genug Kontrast.

P-DEL live in T04: vor dem Löschen ein Treffer, nach dem Löschen keiner, nach dem Wiederherstellen liegt die Datei wieder im Ordner und bleibt trotzdem unauffindbar. Das ist Befund B-47-19-01, und in der Abnahme wurde er zu Ende geklärt.

P-RIGHTS live mit dem Nutzer ohne Recht auf T05: T05 fehlt schon in seiner Ordnerliste, das Wort daraus ergibt keinen Treffer, das Wort aus T06 genau einen. Damit ist T-47-42 im Bedienweg belegt und nicht nur im Skript.

## B-47-19-01, zu Ende geklärt

Die vorherige Fassung des Befundes nannte die richtige Ursache, aber nicht den ganzen Weg. Jetzt steht er vollständig da.

Das Löschen kommt bei Findling an, weil sein Weg über `View::unlink()` läuft und dort `NodeDeletedEvent` ausgelöst wird. `TrashBackend::moveToTrash()` ist nur eine Zwischenstation und löst selbst nichts aus. Das Wiederherstellen kommt nicht an, weil `TrashBackend::restoreItem()` unmittelbar auf der Speicherschicht arbeitet, über `moveFromStorage()` und `getUpdater()->renameFromStorage()`, und damit an der Node-Schicht vorbeigeht.

Übrig bleibt genau ein Signal, der abgekündigte Hook `post_restore`. Der gewöhnliche Papierkorb sendet ihn ebenfalls (`files_trashbin/lib/Trashbin.php` Zeile 603) und zusätzlich das Ereignis (Zeile 607). Ein Listener auf den Hook trüge also beide Fälle, und doppelte Auslösung schadet nicht, weil der QueueMapper einen ausgeschriebenen Konfliktzweig hält.

Gemessen an groupfolders 22.0.8 auf Nextcloud 34.0.3. Streng genommen ist das ein Fehler dort: eine App, die am Papierkorb teilnimmt, sollte das Ereignis auslösen, sonst trifft es jede indexierende App und nicht nur Findling.

## Ein Zwischenzustand, der fast in die Irre geführt hätte

In der Abnahme stand nach dem Wiederherstellen kurz wieder ein Treffer auf dem Schirm, entgegen der Erwartung. Die Auflösung lieferten die Zeitstempel des Worker-Protokolls: gelöscht 07:28:51, wiederhergestellt 07:29:36, die Lösch-Zeile verarbeitet erst 07:30:02. Die Suche filtert ihre Treffer gegen den Dateibaum; solange das Dokument noch im Index stand und die Datei wieder am Platz war, erschien sie. Kurz nach dem Bildschirmfoto war sie wieder weg. Der Befund wurde um diesen Punkt ergänzt.

## Self-Check: PASSED

- Freigabezeile `Abnahme Volltest 47-19: ... Entscheid: ja` in 47-FREIGABEN.md: ok
- Eigene Zeile für den Entscheid zu B-47-19-01: ok
- Abschnitt `## Owner-Abnahme` in 47-VOLLTEST.md gefüllt, mit Verweis auf die sechs Belegbilder: ok
- Alle sieben Proben-Kürzel, alle drei Breiten und `Umlaut` stehen in 47-VOLLTEST.md: ok
- Zeilenenden unverändert: STATE.md 402/402, 47-VOLLTEST.md 129/129, 47-FREIGABEN.md 67/67 CRLF: ok
- Keine Gedankenstriche, Umlaute durchgehend, keine Emojis: ok
- STATE.md auf 19 von 23 gesetzt, Verlaufskette eine Stufe weitergeschoben: ok
