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
| groupfolders | aus dem Store, beim Lauf installiert: 22.0.7 (wie 47-05) |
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

### Gemessen am 03.12.2026 (nachgetragen nach dem Lauf)

Die Companion-Hälfte der Positivkontrolle kam aus dem App Store (signiertes
Release 1.7.1, von `occ app:enable findling` installiert), das Backend als
Container aus `ghcr.io/street1983nk/findling_backend:1.7.1`; also exakt der
Stand des Melders. Drei Abgleichsrunden an 1.7.1 auf dieser Instanz, Runden 1
und 2 fällig gemacht wie im Treiber (finished_at um 3 h gealtert), Runde 3 in
natürlicher Kadenz 2 h später:

| Runde | Zeit (UTC) | Rundenzeile | Poller |
|---|---|---|---|
| 1 | 03.12. 11:42:08 | missing=270 stale=0 | claimed=30 indexed=0 committed=30 (30 Lösch-Aufträge ausgeführt) |
| 2 | 03.12. 11:43:11 | missing=0 stale=30 | claimed=30 indexed=30 (alle 30 neu extrahiert) |
| 3 | 03.12. 13:43:13 | missing=270 stale=0 | claimed=30 indexed=0 committed=30 (erneut 30 Lösch-Aufträge) |

Auswertung des Treibers (EXPECT=loop), wörtlich:

```
evaluate (EXPECT=loop):
  delete jobs seen for living files of the shared storage: 30
  tombstones seen on living files of the shared storage:   30
  delete jobs seen for living files of K11:                0
  tombstones seen on living files of K11:                  0
  round 1: missing=270 indexed=0 (sums of the round and pass lines)
  round 2: missing=0 indexed=30 (sums of the round and pass lines)
evaluate: the defect of #64 is shown (30 delete jobs, 30 tombstones on living files)
exit=0
```

Die Schleife ist also sichtbar (missing > 0 ohne echte Löschung, indexed hoch,
30 Tombstones auf lebenden Dateien), auch in natürlicher Kadenz (Runde 3), und
die Kontrolle K11 bleibt unberührt. RSS unter 1.7.1 über die letzten 2 h der
Positivkontrolle (rohdaten/pc-rss-backend.csv): anon fiel von 175 MB (nach der
Neuindexierung der Runde 2) auf 88 MB, max_anon 183 MB, keine OOM-Ereignisse.
Das 12-Tage-Wachstum des Melders zeigt sich in diesem kurzen Fenster nicht;
die Gegenprüfung trägt daher der Kandidatenlauf (T7, unten). Zahlen des
Melders aus 47-13 lagen bis zum Laufende nicht vor.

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

### Gemessen am 03.12.2026 (nachgetragen nach dem Lauf)

Wechsel unmittelbar nach der natürlichen Lösch-Runde 3 der Positivkontrolle,
also im beschädigten Zustand. Zählung um 13:43:55 UTC: Tombstones auf lebenden
Dateien 30 (Diagnoseweg über alle 33 Testdateien und state.db stimmen
überein), offene Fehl-Lösch-Aufträge in oc_findling_queue 0 (der Poller hatte
sie bereits ausgeführt), Dateien mit failed(repeatedly_stuck) 0. `--heal-budget`
also 30. Wechselweg wie beim Melder: Companion-Update auf 1.7.2-rc.1 (App-Ordner
ersetzt, `occ upgrade`, keine neue Migration), Backend-Containerwechsel auf das
Kandidaten-Image, Neuregistrierung über den manual-install-Weg. Beim Wechsel
(Backend gestoppt) wurden die Abgleichs-Lesezeichen einmalig um 3 h gealtert,
derselbe Mechanismus wie im Treiber, damit die Heilrunde nicht auf die Uhr
wartet; danach lief alles in natürlicher Kadenz. Start des Kandidaten
(Beginn der Heilphase): 13:44:54 UTC.

| Runde | Zeit (UTC) | Rundenzeile | Poller |
|---|---|---|---|
| H-1 | 03.12. 13:44:57 | unchanged=151 stale=30 missing=0 checked=0 | claimed=30 indexed=30 (genau die 30 fälschlich Gelöschten, einmal) |
| H-2 | 03.12. 15:44:58 | unchanged=181 stale=0 missing=0 checked=0 | keine Zeile (nichts beansprucht) |
| H-3 | 03.12. 17:44:59 | unchanged=181 stale=0 missing=0 checked=0 | keine Zeile |

`soak_digest.py --phase heal --heal-budget 30 --mounts 10
--window-start 2026-12-03T17:45:00Z`, Ausgabe wörtlich:

```
H1 indexed budget: met (indexed=30, bound 30)
H2 given_up: met (given_up=0, bound 0)
H3 end criterion: met (two calm rounds (missing 0, stale 0, unchanged on every mount) reached: 2026-12-03T17:44:59Z)
soak_digest: 3 of 3 thresholds met (docs/measurements/2026-12-dauerlauf-teamfolders/README.md)
exit=0
```

Dauer der Heilphase: 13:44:54 bis 17:44:59 UTC, also 4 h 0 min (Höchstdauer
6 h eingehalten). Das Endkriterium ist mit den Runden H-2 und H-3 erreicht;
der Beginn des 24-h-Fensters und damit `--window-start` der Auswertung ist
2026-12-03T17:45:00Z (die erste volle Sekunde nach der Runde H-3, damit die
Heilspanne alle drei Heilrunden trägt und das Fenster keine davon).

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
| `e393e565` | Abhängigkeit: filelock 4.2.4 auf 4.3.3, Override-Boden `>=4.2.1` auf `>=4.3.0` | **Ausnahme, vom Owner am 09.12.2026 entschieden.** Nach der Regel oben fordert eine Änderung an Abhängigkeiten einen neuen Lauf. Statt des Laufs wurde die Reichweite belegt: `backend/src/findling/` importiert filelock an keiner Stelle (Suche über das ganze Paket, null Treffer), und zur Laufzeit hängen nur `huggingface-hub` und `nc-py-api` daran (geprüft über den `dependencies`-Abschnitt in `backend/uv.lock`, nicht über Namensnähe). Bei huggingface-hub sichert es den Modell-Download und dessen Cache, also den Startweg und nicht den Ruhezustand, den dieser Bericht misst. Keine der acht Schwellen (fehlende Dateien, Tombstones, indexed, unchanged je Mount, Netz, Schreibrate, RSS, doc-keys) führt über eine Sperrdatei. Anlass der Hebung war die Advisory-Welle CVE-2026-144333 bis -144405. |
| `e393e565` | Container-Start: `backend/docker/harp_connect.sh`, 53 Zeilen dazu | Wartet beim Start auf die Client-Zertifikate, statt auf einen Tunnel ohne Clientzertifikat zurückzufallen. Läuft genau einmal vor dem Start der Anwendung und berührt keinen Pfad, den eine Abgleichsrunde nimmt. Die Datei liegt in keiner der beiden Listen der Regel; hier nachgetragen, weil sie Laufzeitverhalten des Containers ist und nicht Doku, Test oder CI. |
| `bce93f6d` | Produktcode: `backend/src/findling/extract/pdf.py`, +37/-7 | Issue #67, PR #75: ein PDF, das **nur** ein Eigentümerkennwort trägt, wird mit seinem Text indexiert statt als verschlüsselt übersprungen. Die Änderung ist eng geschnitten: ein PDF, das zum Öffnen ein Benutzerkennwort braucht, bleibt übersprungen. Im Integrationskorpus behalten die beiden vorhandenen verschlüsselten Dateien (`07-password-protected.pdf`, `38-aes256-verschluesselt.pdf`) ihr Urteil `skipped(encrypted)`; beim Review des PR wurde gemessen, dass sich über dieselben sieben Prüfzellen genau zwei bewegen, nämlich die beiden neu hinzugefügten Eigentümer-Dateien. Der Korpus dieses Dauerlaufs enthält keine Datei mit ausschließlich Eigentümerkennwort, also bleibt die Schwelle T3 (`indexed=4`) unberührt. `extract/` steht in keiner der beiden Listen der Regel; hier nachgetragen, weil es Produktcode ist. |

Nicht aufgeführt sind Änderungen, welche die Regel ausdrücklich freistellt: `.planning/`,
`docs/`, `.github/`, `backend/tests/`, `php/tests/`, die Werkzeugstände unter `php/tools/`
sowie die Mess- und Bauskripte unter `scripts/`. `worker/`, `store/`, `nc/`, der Poller und
`php/lib/` sind seit dem gemessenen Kandidaten unberührt (geprüft mit `git diff --stat`).

## Ergebnis

24-h-Fenster: 2026-12-03 17:45:00 bis 2026-12-04 17:45:00 UTC, Sampler bis
17:52:21 UTC. 12 Abgleichsrunden im Fenster, alle 2 h (19:45, 21:45, 23:45,
01:45, 02:45, 04:45, 06:45, 08:46, 10:46, 12:46, 14:46, 16:46; die Runde
02:45 kam 1 h nach 01:45, weil die W+8h-Änderung sie fällig machte). Kein
Container-Neustart im ganzen Lauf (docker inspect: RestartCount 0, StartedAt
unverändert seit 03.12. 13:44:55 bzw. 11:28:44; Wächterprotokoll leer).

`soak_digest.py <messordner> --phase window --window-start 2026-12-03T17:45:00Z
--planned-deletes 1 --planned-indexed 4 --mounts 10 --change-rounds 5`,
Ausgabe wörtlich (rohdaten/digest-47-15.txt):

```
T1 missing: met (missing=0 over 12 rounds, bound 1)
T2 tombstones: met (growth=1 from 0, bound 1)
T3 indexed: met (indexed=4, bound 4)
T4 unchanged per mount: met (weakest round carries 14 mounts with unchanged>0, needs 10)
T5 network RX per round: met (worst quiet round 0.9 MB, bound 5 MB)
T6 write rate and state.db: met (rate=0.44 KB/s (bound 10), state.db +0.0 percent (bound 5))
T7 RSS anon: met (growth=-24.5 percent (bound 5), hourly means strictly rising: no)
T8 doc-keys checked: met (checked=0, bound 1)
soak_digest: 8 of 8 thresholds met (docs/measurements/2026-12-dauerlauf-teamfolders/README.md)
exit=0
```

### Schwellen im Einzelnen

| Schwelle | Wert im Fenster | Urteil |
|---|---|---|
| T1 Lösch-Aufträge (missing) | 0 über 12 Runden (Schranke 1; die echte Löschung kam über den Ereignisweg, nicht als missing) | erfüllt |
| T2 Tombstones | Zuwachs 1 (die geplante Löschung, fiel mit der Wiederherstellung wieder auf 0) | erfüllt |
| T3 indexed | 4 (anlegen 1, ändern 1, wiederherstellen 1, verschieben 1; Schranke 4) | erfüllt |
| T4 unchanged je Mount | schwächste Runde 14 Mounts mit unchanged > 0 (gefordert die 10 geteilten) | erfüllt |
| T5 Netz-RX je Ruherunde | schlechteste Ruherunde 0,9 MB (Schranke 5 MB) | erfüllt |
| T6 Schreibrate und state.db | 0,44 KB/s im Mittel; state.db konstant 139 264 B (+0,0 Prozent) | erfüllt |
| T7 RSS (anon) | Ende 52 MB gegen 69 MB eine Stunde nach Fensterbeginn (-24,5 Prozent), Stundenmittel nicht steigend; max_anon 186 MB, keine OOM-Ereignisse | erfüllt |
| T8 doc-keys (checked) | 0 (Schranke 1) | erfüllt |

Heilphase (Abschnitt 7): H1 indexed 30 von Budget 30, H2 given_up 0, H3
Endkriterium um 17:44:59 UTC erreicht, Dauer 4 h 0 min; 3 von 3 erfüllt
(rohdaten/digest-heal-47-15.txt).

Positivkontrolle neben Kandidat, dieselbe Instanz, dieselben 33 Dateien:

| Größe | 1.7.1 (Positivkontrolle) | 1.7.2-Kandidat (24 h) |
|---|---|---|
| missing je fällige Runde | 270 | 0 |
| Lösch-Aufträge auf lebende Dateien | 30 je Lösch-Runde | 0 |
| Tombstones auf lebenden Dateien | 30 nach jeder Lösch-Runde | 0 |
| indexed ohne echte Änderung | 30 je Folge-Runde | 0 |
| Kontrolle K11 | 0 Lösch-Aufträge, 0 Tombstones | 0, 0 |

### Protokoll der echten Änderungen (UTC)

| Plan | Ausgeführt | Wirkung im Index |
|---|---|---|
| W+4h anlegen in T03 | 03.12. 22:31 (als probe-manual.txt, +49 min, siehe Vorkommnisse) | 1 indexed 22:31:14 |
| W+8h ändern T05/doc-2.txt | 04.12. 02:21 (+37 min, siehe Vorkommnisse) | 1 indexed 02:23:06 |
| W+12h löschen T04/doc-1.txt | 04.12. 05:45:00 (geplant) | Lösch-Auftrag ausgeführt 05:45:39, Tombstone 1, Treffer weg |
| W+16h wiederherstellen T04/doc-1.txt | 04.12. 09:45 (geplant) | Runde 10:46 nahm die Datei als stale auf, 1 indexed 10:46:41, Tombstone fiel auf 0 |
| W+20h verschieben T02/doc-1.txt nach T07 | 04.12. 13:44:51 (geplant, HTTP 201) | Datei-ID blieb, 1 indexed 13:46:30, kein Lösch-Auftrag |

### Vorkommnisse (ohne Schwellenwirkung, vollständig dokumentiert)

- Um die Zeitpunkte 21:45, 01:45, 05:45 und 09:45 UTC verlor der Messrechner
  wiederholt die Antworten der WebDAV-Aufrufe des Änderungsplans (curl-Code
  000 über bis zu 12 Minuten), während die Instanz selbst ungestört lief
  (Runden und Ereigniszustellung pünktlich). Löschen und Wiederherstellen
  kamen dabei serverseitig beim jeweils ersten Versuch an (belegt über
  Papierkorb-Zeitstempel d1796363100 = 05:45:00 und PROPFIND), nur die
  Antworten gingen verloren. Das Anlegen wurde um 22:31 (anderer Dateiname
  probe-manual.txt), das Ändern um 02:21 nachgeholt; es entstand keine
  doppelte Änderung (T03/doc-4.txt existiert nicht, nur eine
  Papierkorb-Instanz, Rundenzeilen seen 181/182 konsistent). Das Budget von
  4 geplanten indexed blieb unverändert und wurde exakt getroffen.
- Host-Standby von 07:10:21 bis 08:16:32 UTC (66 min Lücke in allen Reihen;
  ausgefallene Messpunkte sind fehlende Zeilen, nie Nullen). Kein
  Container-Neustart dadurch (RestartCount 0), die Runden liefen danach im
  2-h-Takt weiter (06:45, 08:46). Für den Rest des Laufs hielt ein
  Wachhalte-Prozess (SetThreadExecutionState, keine Systemeinstellung) das
  System wach. Das Fenster blieb bei 24 h Wanduhrzeit.
- Freier Host-Speicher: Minimum im Lauf 2 318 568 KiB (2,21 GiB), die
  Abbruchwache bei 2 GiB griff nie; 1 565 Netz-/IO-Proben, 24
  Tombstone-Zählungen im Fenster, 1 601 RSS-Proben.

## Bewertung

Die Messlatte des Kopfs ist vollständig getroffen: die Positivkontrolle an
1.7.1 zeigt die Schleife von #64 auf dieser Instanz in drei Runden (auch in
natürlicher Kadenz), der Kandidat heilt die 30 Fehl-Löschungen in genau einer
gedrosselten Runde (H1 exakt am Budget) und bleibt danach 24 Stunden ruhig:
alle 8 Fensterschwellen erfüllt, echte Änderungen wirken korrekt und
vollständig (anlegen, ändern, löschen, wiederherstellen, verschieben), kein
RSS-Wachstum (T7 negativ), keine Schreiblast im Ruhezustand. Das vom Melder
berichtete 12-Tage-RSS-Wachstum unter 1.7.1 ist im 24-h-Maßstab unter dem
Kandidaten nicht vorhanden; eine längere Vergleichsreihe beim Melder bleibt
der Rückmeldung in #64 überlassen. MESS-11 ist damit belegt; der Store-Weg
hängt an der noch ausstehenden Ende-Freigabe des Owners (E-47-08) und den
Folgeplänen.

## Gültigkeit

Gemessen wurde der Kandidat aus 47-TESTBUILD.md: Backend-Image
`ghcr.io/street1983nk/findling_backend:f40bb6d0614a6f6468b10291cee965751aa23f79`
(Index-Digest sha256:e6bfa10004a85cd707aead04ef27a7eac709ac80f3a9c4ed0b0f059b60119035),
Companion 1.7.2-rc.1 vom rc-Branch-Kopf 7bf92413; Positivkontrolle am
Store-Release 1.7.1. Es gilt die Regel aus Abschnitt 9: jede spätere Änderung
unter backend/src/findling/{worker,store,nc}, im Poller, unter php/lib oder an
den Abhängigkeiten erfordert einen neuen Lauf; reine Doku-, Test-, Versions-
und CI-Änderungen werden in der Tabelle in Abschnitt 9 mit Begründung
nachgetragen. Zwischen dem Commit des eingefrorenen Kopfs und diesem Ergebnis
gab es keine Code-Änderung am Kandidaten.
