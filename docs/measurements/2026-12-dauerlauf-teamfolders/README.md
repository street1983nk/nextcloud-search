# Messung: 24-h-Dauerlauf mit Team Folders auf einem Storage (MESS-11, Plan 47-14/47-15)

Stand: 2026-12-03, Kopf VOR dem Lauf geschrieben und committet (E-47-05, T-47-33).
Die Abschnitte "Ergebnis" und "Bewertung" bleiben bis nach dem Lauf leer.

## 1. Ziel (MESS-11)

Beleg, dass der Kandidat 1.7.2 im Aufbau des Melders von #64 (zehn Team Folders
im Root-Jail auf einem Storage) über 24 Stunden ruhig bleibt: keine
Fremd-Löschungen, keine Neuindexierung ohne echte Änderung, kein wachsender
Speicher, keine wachsende state.db. Die Schwellen stehen in diesem Kopf fest,
bevor der Lauf beginnt; der Owner bestätigt sie als "Entscheid Schwellen 47-14"
in 47-FREIGABEN.md. Jede nachträgliche Änderung einer Schwelle macht den Lauf
ungültig.

## 2. Aufbau

| Was | Wert |
|---|---|
| Nextcloud | 34.0.3 (`nextcloud:34.0.3-apache`, SQLite), Docker Desktop, Compose-Projekt findling-ss64 |
| groupfolders | aus dem Store (47-05: 22.0.7; die beim Lauf installierte Fassung wird hier nachgetragen) |
| Ordner | T01 bis T10 im Root-Jail auf dem Storage des Datenverzeichnisses, K11 als Kontrolle mit eigenem Storage, je 3 Textdateien (33 gesamt), Aufbau und Wächter wie `scripts/ci/shared_storage_64.sh` |
| Backend-Image | `ghcr.io/street1983nk/findling_backend:f40bb6d0614a6f6468b10291cee965751aa23f79` (Index-Digest sha256:e6bfa10004a85cd707aead04ef27a7eac709ac80f3a9c4ed0b0f059b60119035), manual-install wie beim Melder |
| Companion | findling 1.7.2-rc.1 (Branch rc/1.7.2-rc.1, Kopf 7bf92413) |
| Host | 16 GB RAM, Windows 11, Docker Desktop (WSL2); vor dem Start mindestens 4 GiB frei (B4), Überwachung des freien Speichers über den ganzen Lauf |
| Werkzeuge | `scripts/ops/teamfolder_soak.sh` (Sammler, RSS über `scripts/ops/rss_sampler.sh`), `scripts/ops/soak_digest.py` (Auswertung gegen die Schwellen unten; Ausgabe je Schwelle "met" oder "missed", englisch, weil Code keine Umlaute trägt) |

## 3. Kadenz

`FINDLING_RECONCILE_MIN_INTERVAL_HOURS=1`; wegen der Stundenregel des Abgleichs
ergibt das etwa alle 2 Stunden eine Runde, also rund 12 Runden in 24 Stunden.
Messtakte: RSS 60 s, Netz-RX, io.stat und state.db-Größe 60 s, Logzeilen
fortlaufend (nur die drei Zeilentypen "reconcile round", "reconcile mount done",
"pass finished"), Tombstone-Zahl stündlich über den Diagnoseweg, freier
Host-Speicher 60 s. Rohdaten ohne Pfade und ohne Inhalte.

## 4. Schwellen (vorab festgelegt, Owner bestätigt sie vor dem Lauf)

Vorschlag aus 47-RESEARCH.md Abschnitt "24-h-Dauerlauf" (dort ASSUMED). Die
Auswertung ist `soak_digest.py`; die Konstanten dort verweisen auf diese
Tabelle. Parameter des Änderungsplans unten: `--planned-deletes 1`,
`--planned-indexed 4`, `--mounts 10`, `--change-rounds 5`.

| Größe | Quelle | Schwelle | Begründung |
|---|---|---|---|
| T1 Lösch-Aufträge (missing) | Zeile `reconcile round`, Summe im Fenster | höchstens 1 (die geplante echte Löschung), sonst 0 je Runde | missing ohne echte Löschung ist genau der Fehler aus #64 |
| T2 Tombstones | stündliche Zählung über den Diagnoseweg | Zuwachs höchstens 1 (die geplante Löschung; die Wiederherstellung baut ihn wieder ab) | ein Tombstone auf einer lebenden Datei ist eine Fremd-Löschung |
| T3 indexed | Zeile `pass finished`, Summe im Fenster | höchstens 4 (anlegen, ändern, wiederherstellen je 1, verschieben höchstens 1) | Neuindexierung im Ruhezustand wäre die Schleife |
| T4 unchanged je Mount | Zeile `reconcile mount done` | in jeder Runde alle 10 geteilten Mounts mit unchanged > 0 | belegt, dass jede Runde wirklich jeden Mount abgleicht |
| T5 Netz-RX je Runde | /proc/net/dev des Backend-Containers | höchstens 5 MB je Ruherunde (die 5 Änderungsrunden ausgenommen) | im Ruhezustand nur Metadaten-Seiten |
| T6 Schreibrate und state.db | cgroup io.stat wbytes, Dateigröße | im Mittel unter 10 KB/s; state.db wächst höchstens 5 Prozent | Dauerschreiben wäre ein stiller Fehler |
| T7 RSS (anon) | `rss_sampler.sh` | Ende minus Wert 1 h nach Fensterbeginn unter 5 Prozent; Stundenmittel nicht streng monoton steigend | der Melder sah 1,5 auf 3,7 GB in 12 Tagen |
| T8 doc-keys (checked) | Zeile `reconcile round`, Feld checked | höchstens 1 (nur vor der geplanten echten Löschung) | die Gegenprobe darf im Ruhezustand nichts abfragen |

## 5. Plan echter Änderungen (feste Zeiten relativ zum Fensterbeginn W)

Ohne echte Änderungen wäre "indexed nur bei echten Änderungen" nicht belegt.
Alle Änderungen über WebDAV als Mitglied a, Uhrzeiten werden beim Lauf als UTC
nachgetragen:

| Zeitpunkt | Änderung | Erwartung |
|---|---|---|
| W + 4 h | neue Datei `doc-4.txt` in T03 anlegen | 1 indexed in der nächsten Runde |
| W + 8 h | Inhalt von T05/doc-2.txt ändern | 1 indexed (stale) |
| W + 12 h | T04/doc-1.txt löschen | 1 missing, 1 Lösch-Auftrag, 1 Tombstone |
| W + 16 h | T04/doc-1.txt aus dem Papierkorb wiederherstellen | 1 indexed, Tombstone fällt |
| W + 20 h | T02/doc-1.txt nach T07 verschieben | Datei-ID bleibt, höchstens 1 indexed, kein Lösch-Auftrag |

## 6. Positivkontrolle (1.7.1 vor dem Kandidaten)

Dieselbe Instanz läuft zuerst einige Stunden (mindestens zwei Abgleichsrunden)
mit beiden Hälften 1.7.1. Erwartung: die Schleife ist sichtbar (missing > 0,
indexed hoch, Tombstones auf lebenden Dateien), und der RSS-Verlauf wird
mitgeschrieben. Damit ist belegt, dass der Aufbau den Fehler zeigt und ein
ruhiger Kandidat etwas beweist (Owner-Regel Gegenprobe; lokaler Rot-Nachweis an
1.7.1 bereits in 47-REPRO.md, CI-Nachweis Lauf 47014896710).

Gegenprüfung RSS-Wachstum beim Melder: das Wachstum (1,5 auf 3,7 GB in 12
Tagen) ist nicht erklärt. In der Positivkontrolle wird der RSS-Verlauf unter
1.7.1 gemessen; verschwindet das Wachstum unter 1.7.2 nicht, ist das ein
eigener Befund (Issue), kein Grund, den Lauf zu schönen. Eine Rückmeldung des
Melders aus 47-13 lag beim Schreiben dieses Kopfs noch nicht vor; trifft sie
vor dem Lauf ein, wird sie hier nachgetragen.

## 7. Heilphase nach dem Wechsel 1.7.1 auf den Kandidaten

Der Wechsel geschieht wie beim Melder: Companion-Update auf 1.7.2-rc.1 plus
Backend-Containerwechsel auf das Kandidaten-Image. Unmittelbar vor dem Wechsel
werden gezählt und hier notiert: Tombstones, offene Fehl-Lösch-Aufträge in
oc_findling_queue, Dateien mit failed(repeatedly_stuck).

Eigene Schwellen der Heilphase (Auswertung `soak_digest.py --phase heal`):

| Größe | Schwelle |
|---|---|
| H1 indexed gesamt | höchstens Tombstones + offene Fehl-Löschungen + repeatedly_stuck zum Wechselzeitpunkt (`--heal-budget`, Zahl wird hier nachgetragen) |
| H2 given_up | 0 in jeder Runde (keine Datei given_up) |
| H3 Endkriterium | zwei aufeinanderfolgende Abgleichsrunden mit missing 0, stale 0 und unchanged > 0 für jeden der 10 Mounts; dazu gehören die Ruhe-Tor-Zeilen (`reconcile mount done` mit unchanged > 0) jedes Mounts |

Höchstdauer der Heilphase: 6 Stunden. Ist das Endkriterium dann nicht erreicht,
endet der Lauf als Befund. Das 24-h-Messfenster (Abschnitt 4) beginnt erst mit
dem Endkriterium der Heilphase; `--window-start` der Auswertung ist genau
dieser Zeitpunkt.

Warum Update einer betroffenen Instanz statt einer frischen Instanz aus einem
Snapshot: es ist derselbe Weg wie beim Melder, Heilung und Ruhe sind getrennt
messbar, und unter Docker Desktop ist kein Volumen-Snapshot nötig. Die Heilung
ist zusätzlich in CI belegt (47-10, upgrade_64_from_1_7_1.sh).

## 8. Abbruchkriterien

- Freier Host-Speicher unter 2 GiB (Überwachung über hostmem.csv): Lauf
  abbrechen, Befund festhalten.
- Neustart eines Containers (Nextcloud oder Backend) während des Fensters:
  Lauf ungültig, Ursache klären, neuer Lauf.

## 9. Gültigkeit nach dem Lauf

Jede spätere Änderung unter `backend/src/findling/worker/`,
`backend/src/findling/store/`, `backend/src/findling/nc/`, im Poller, unter
`php/lib/` (nach dem Rückschnitt E-47-12 gleich v1.7.1) oder an Abhängigkeiten
(`backend/uv.lock`, composer.lock der App) erfordert einen neuen Lauf.
Änderungen nur an Versionen, CHANGELOG, README, docs, Tests oder CI-Dateien
erfordern keinen neuen Lauf, werden aber in diesem Abschnitt mit Commit und
Begründung nachgetragen (Prüfung in 47-18 und 47-20).

| Commit | Art | Begründung, warum kein neuer Lauf |
|---|---|---|
| (noch keiner) | | |

## 10. Ergebnis

Nach dem Lauf.

## 11. Bewertung

Nach dem Lauf.
