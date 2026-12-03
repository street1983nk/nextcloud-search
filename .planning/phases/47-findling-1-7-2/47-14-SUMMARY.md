---
phase: 47-findling-1-7-2
plan: 14
subsystem: backend/measurement/soak-preparation
tags: [issue-64, pruef-07, soak, thresholds, docker]
requires:
  - "47-12: Kandidat (Image f40bb6d0..., Companion 1.7.2-rc.1 auf rc-Branch 7bf92413)"
provides:
  - "PRUEF-07 lokal grün am Kandidaten: shared_storage_64.sh EXPECT=fixed, alle 6 Phasen exit=0, 2 Runden missing=0, 0 Lösch-Aufträge und 0 Tombstones auf lebenden Dateien, realchange (Löschen/Wiederherstellen/Verschieben) korrekt; Beleg 47-REPRO.md Abschnitt 'EXPECT=fixed am Kandidaten'"
  - "Soak-Werkzeuge: scripts/ops/teamfolder_soak.sh (RSS, Netz-RX, io.stat, state.db-Größe, Rundenzeilen, Tombstones stündlich, freier Hostspeicher), scripts/ops/soak_digest.py (met/missed je Schwelle), 10 neue Tests inkl. B8-Positivkontrolle"
  - "Bericht-Kopf VOR dem Lauf committet: Schwellen T1-T8, Heilphase H1-H3 (Höchstdauer 6 h, 24-h-Fenster beginnt erst nach Endkriterium), Kadenz 1 h, Änderungsplan W+4/8/12/16/20h, Positivkontrolle 1.7.1 zuerst (docs/measurements/2026-12-dauerlauf-teamfolders/README.md)"
  - "Owner-Entscheide: Schwellen unverändert (a), Startfenster sofort (Maschine ~30-36 h gesperrt)"
affects: [47-15, 47-16]
tech-stack:
  added: []
  patterns:
    - "Schwellen und Heilphase vor dem Lauf einfrieren; jede spätere Änderung macht den Lauf ungültig"
    - "Frisches benanntes Docker-Volume gehört root: chown 1000:1000 vor dem Backend-Start, sonst kann uid 1000 state.db/armed.marker nicht schreiben (wichtig für 47-15)"
key-files:
  created:
    - scripts/ops/teamfolder_soak.sh
    - scripts/ops/soak_digest.py
    - docs/measurements/2026-12-dauerlauf-teamfolders/README.md
  modified:
    - backend/tests/test_measurement_scripts.py
    - .planning/phases/47-findling-1-7-2/47-REPRO.md
    - .planning/phases/47-findling-1-7-2/47-FREIGABEN.md
decisions:
  - "47-14: Positivkontrolle 1.7.1 nicht separat lokal wiederholt; sie ist Teil des Dauerlaufs (47-15) auf derselben Instanz, Rot-Belege aus 47-05 und CI-Lauf 47014896710 liegen vor"
  - "47-14: Digest-Ausgabe met/missed statt deutscher Wörter (B5: keine Umlaute in Code)"
metrics:
  gates: "pytest test_measurement_scripts.py 582 passed; ruff+format+pyright(latest)+vulture grün; Docker-Fenster 10:22:55-10:47:33 UTC, >=4 GiB vor Start (6,9 GiB), Aufräumen belegt"
abweichungen:
  - "B12 einmalig verletzt: ein python-Heredoc-Hilfsaufruf (eine ruff-Korrektur), danach Edit-Tool"
  - "ruff format schrieb einmal CRLF; zurückgesetzt, neuer Gate-Test carriage_returns_in fängt das"
  - "beb4fcd5 zweimal lokal amendiert (nur Ausführbit, nichts war gepusht)"
  - "Notiz (E-47-14): verwaister Worktree findling-v171 in git worktree list, nicht angefasst"
offen:
  - "Push main (beb4fcd5, f5a45e80, 7ea6842a + Folge-Doku) mit eigener Freigabe"
  - "47-15: Start- und Ende-Freigabezeilen des 24-h-Laufs"
---

# 47-14: Dauerlauf-Vorbereitung und lokaler Kandidaten-Nachweis

Der Kandidat besteht den lokalen Team-Folder-Nachweis (keine Fremd-Löschung, echte Änderungen korrekt), die Messwerkzeuge für den 24-h-Dauerlauf stehen mit eigenen Tests, und der Bericht-Kopf mit allen Schwellen, der Heilphase und dem Änderungsplan wurde vor dem Lauf eingefroren und vom Owner unverändert bestätigt. Startfenster: sofort.
