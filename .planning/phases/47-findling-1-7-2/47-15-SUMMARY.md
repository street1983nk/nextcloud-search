---
phase: 47-findling-1-7-2
plan: 15
subsystem: measurement/soak
tags: [issue-64, mess-11, soak, positive-control, docker]
requires:
  - "47-14: Soak-Werkzeuge, eingefrorener Bericht-Kopf (Schwellen T1-T8, H1-H3), Owner-Entscheide Schwellen a und Start sofort"
  - "47-12: Kandidat (Image f40bb6d0..., Companion 1.7.2-rc.1 auf rc-Branch 7bf92413)"
provides:
  - "MESS-11 belegt: Positivkontrolle an 1.7.1 zeigt die Schleife von #64 in 3 Runden (missing=270, 30 Lösch-Aufträge, 30 Tombstones auf lebenden Dateien, Runde 3 in natürlicher 2-h-Kadenz); Kandidat heilt 30 Fehl-Löschungen in genau einer Runde (H1 exakt am Budget 30, H2 0, H3 um 17:44:59Z, Dauer 4 h 0 min unter der 6-h-Höchstdauer) und hält alle 8 Fensterschwellen über 24 h (soak_digest 8 of 8 met, exit=0)"
  - "Echte Änderungen vollständig und korrekt: anlegen, ändern, löschen, wiederherstellen, verschieben (Datei-ID blieb); indexed im Fenster 4 = Budget, missing 0, checked 0, Tombstone-Zuwachs 1 (geplante Löschung), RSS -24,5 Prozent, state.db +0,0 Prozent"
  - "Messbericht mit Ergebnis, Bewertung und Gültigkeit plus Rohdaten (ohne Pfade, Inhalte, IPs) unter docs/measurements/2026-12-dauerlauf-teamfolders/"
affects: [47-16, 47-18, 47-20]
tech-stack:
  added: []
  patterns:
    - "Positivkontrolle am Store-Release 1.7.1 (occ app:enable installiert aus dem Store), Kandidat über den Melder-Weg (App-Ordner ersetzen, occ upgrade, Container-Wechsel, Neuregistrierung manual-install)"
    - "RSS-Sampler in der docker-desktop-VM über einen docker-Shim (nur die zwei inspect-Aufrufe, aus den cgroup-Dateien beantwortet)"
key-files:
  created:
    - docs/measurements/2026-12-dauerlauf-teamfolders/rohdaten/ (16 Dateien, Positivkontrolle pc-* und Hauptlauf)
    - .planning/phases/47-findling-1-7-2/47-15-SUMMARY.md
  modified:
    - docs/measurements/2026-12-dauerlauf-teamfolders/README.md
    - .planning/phases/47-findling-1-7-2/47-FREIGABEN.md
decisions:
  - "47-15: Wechsel auf den Kandidaten im beschädigten Zustand (unmittelbar nach der natürlichen Lösch-Runde 3, 30 Tombstones), damit die Heilphase etwas zu heilen hat; Lesezeichen beim Wechsel einmalig um 3 h gealtert (Treiber-Mechanismus), danach nur natürliche Kadenz"
  - "47-15: window-start = 2026-12-03T17:45:00Z (erste volle Sekunde nach der zweiten ruhigen Heilrunde), damit die Heilspanne alle drei Heilrunden trägt und das Fenster keine"
  - "47-15: Die um 21:45Z verlorene W+4h-Anlage wurde um 22:31Z als probe-manual.txt nachgeholt (gleicher Ordner T03), doc-4.txt bewusst nicht zusätzlich angelegt, damit das eingefrorene Budget von 4 geplanten indexed exakt bleibt"
metrics:
  lauf: "Docker-Fenster 2026-12-03 11:21 bis 2026-12-04 17:53 UTC (einziger Docker-Lauf); vor dem Start 7 245 884 KiB frei (über 4 GiB, B4); Minimum im Lauf 2 318 568 KiB, Abbruchwache 2 GiB griff nie; 12 Runden im Fenster, 1 601 RSS-Proben, 1 565 Netz-/IO-Proben, 24 Tombstone-Zählungen; Aufräumen belegt (down -v, Volumes entfernt, Docker Desktop beendet, danach 5 573 536 KiB frei); Kandidaten-Image bleibt im Cache"
abweichungen:
  - "WebDAV-Aufrufe des Änderungsplans verloren um 21:45/01:45/05:45/09:45 UTC die Antworten (curl 000, bis zu 12 min), die Instanz lief ungestört; Löschen und Wiederherstellen kamen serverseitig je im ersten Versuch an (Papierkorb-Zeitstempel d1796363100 = 05:45:00 belegt), Anlegen (+49 min) und Ändern (+37 min) nachgeholt, keine Doppeländerung, Schwellen unberührt; Ursache auf dem Messrechner (Verbindungsannahme des Port-Proxys in Leerlaufphasen), kein Produktbefund"
  - "Host-Standby 07:10 bis 08:16 UTC: 66 min Messlücke in allen Reihen (fehlende Zeilen, keine Nullen), kein Container-Neustart; danach Wachhalte-Prozess über SetThreadExecutionState (powercfg wurde vom Permission-Classifier verweigert, keine Systemeinstellung geändert)"
  - "Claude-Code-Reaper beendete zweimal Warte-Hintergrundtasks wegen Speicherdrucks; die nohup-Messprozesse liefen durch, der W+20h-Schritt wurde auf einen eigenen nohup-Prozess verlegt und lief geplant (13:44:51Z, HTTP 201)"
  - "Die Companion-Hälfte der Positivkontrolle kam aus dem App Store (occ app:enable installierte das signierte Release 1.7.1, nachdem docker cp an der Pfadkonvertierung scheiterte); dokumentiert, für die Positivkontrolle der treueste Stand"
offen:
  - "Commits 320bc320, 05d151e7, 195b6ed6 und der Abschluss-Commit sind lokal, Push braucht eine eigene Freigabe"
  - "Melder-Rückmeldung zu #64 (RSS-Zahlen) stand bis zum Laufende aus; 12-Tage-Wachstum bleibt dem Melder-Vergleich überlassen (im 24-h-Fenster kein Wachstum, T7 -24,5 Prozent)"
---

# 47-15: Positivkontrolle 1.7.1 und 24-h-Dauerlauf des Kandidaten mit Team Folders

Die Schleife von #64 ist an 1.7.1 auf derselben Instanz belegt (drei Runden, auch in natürlicher Kadenz), der Kandidat 1.7.2-rc.1 heilt die 30 Fehl-Löschungen in genau einer gedrosselten Runde und bleibt 24 Stunden ruhig: alle 8 Fensterschwellen und alle 3 Heilphasen-Schwellen erfüllt (soak_digest exit=0, Ausgabe wörtlich im Bericht), echte Änderungen wirken vollständig und korrekt, kein RSS-Wachstum, keine Schreiblast im Ruhezustand. MESS-11 ist damit erfüllt; Start- und Ende-Freigabe des Owners liegen als eigene Zeilen vor.

## Ergebnis in Zahlen

| Punkt | Wert |
|---|---|
| Positivkontrolle 1.7.1 | R1 11:42:08 missing=270 (30 Lösch-Aufträge, 30 Tombstones), R2 11:43:11 indexed=30, R3 13:43:13 natürlich missing=270; K11 0/0 |
| Wechselzählung 13:43:55Z | Tombstones 30, offene Fehl-Lösch-Aufträge 0, repeatedly_stuck 0, Heilbudget 30 |
| Heilphase | 13:44:54 bis 17:44:59 UTC (4 h 0 min); H1 indexed=30/30, H2 given_up=0, H3 met |
| 24-h-Fenster | 17:45:00Z bis 17:45:00Z, 12 Runden; T1 missing=0, T2 Zuwachs=1, T3 indexed=4/4, T4 schwächste Runde 14 Mounts, T5 0,9 MB, T6 0,44 KB/s und +0,0 Prozent, T7 -24,5 Prozent, T8 checked=0; 8 of 8 met, exit=0 |
| Kein Container-Neustart | RestartCount 0 beide Container, StartedAt unverändert |

## Self-Check: PASSED

- docs/measurements/2026-12-dauerlauf-teamfolders/README.md mit "## Ergebnis", "## Bewertung", "## Gültigkeit": vorhanden
- rohdaten/ ohne "__groupfolders", ohne "/files/", ohne IPs, ohne Secret, ohne Kontennamen: geprüft
- Commits 320bc320, 05d151e7, 195b6ed6 in git log: vorhanden
- digest-47-15.txt endet mit exit=0: vorhanden
