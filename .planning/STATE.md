---
gsd_state_version: "1.0"
milestone: v1.10
milestone_name: Findling 1.8.0 (Phasen 48-51) -- In Arbeit
current_phase: 48
current_phase_name: Wiederherstellung in Team Folders
status: ready_to_execute
stopped_at: Completed 48-03-PLAN.md
last_updated: "2026-12-23T17:06:43.543Z"
last_activity: 2026-12-23, Phasen 48 und 49 geplant und geprüft
state_head: 8e0f805d307b226fb5488064c7cf8508e3c00fed
progress:
  total_phases: 4
  completed_phases: 1
  total_plans: 10
  completed_plans: 5
  percent: 25
---

# Project State

## Project Reference

Siehe .planning/PROJECT.md (Current Milestone v1.10 Findling 1.8.0, Stand 23.12.2026) und .planning/MILESTONES.md (v1.0 bis v1.9).

**Core Value:** Nach der Installation findet die Nextcloud-Suche den Inhalt von Dokumenten (inklusive gescannter PDFs), ohne dass der Admin irgendetwas konfigurieren muss.
**Current focus:** Milestone v1.10 Findling 1.8.0 (Umfang: Owner-Entscheid 22.12.2026): Wiederherstellung in Team Folders über den Hook post_restore (B-47-19-01), PR #84 nach gemeinsamer Sichtprüfung, Release-Texte für #60, #77, #76 und #81, BL-F05, Antwortentwürfe #58 und #61, Release nach den Hausregeln

## Current Position

Phase: 48 (Wiederherstellung in Team Folders), geplant: 8 Pläne in 6 Wellen, Checker bestanden
Plan: Welle 3 abgeschlossen: 48-01 bis 48-05 fertig (48-03: Lebensprüfung im Teilbaum-Job, ein wiederhergestellter Ordner entgeht dem wartenden Lösch-Teilbaum, Räumung eines Ausschlusses unberührt, Isolationsbeleg je Dialekt ohne Restrisiko); als nächstes Welle 4: 48-06 (Messung an der Instanz, Docker)
Status: Phase 48 bereit zur Ausführung nach Weg B (Owner-Entscheid vom 23.12.2026): kein Listener auf den abgekündigten Hook post_restore, Kern ist der Befund F-1 (ein wartender Lösch-Auftrag darf eine Wiederherstellung nicht verschlucken), kein Fehlerbericht an groupfolders (Duplikat von #5218). Docker brauchen 48-01, 48-02, 48-03 und 48-06 (seriell, mind. 4 GiB frei); der Entscheid F-1 48-01 ist gefallen (weiter, 2026-12-23 10:25 UTC), 48-08 wartet auf eigene Owner-Freigaben für Push und Rotlauf. Roadmap v1.10 bleibt freigegeben, 25/25 Anforderungen zugeordnet (Entscheidung der Hauptsitzung in Vertretung, vom Owner zu bestätigen)
Last activity: 2026-12-23, Phasen 48 und 49 geplant und geprüft

## Performance Metrics

- v1.4: 6 Phasen, 78 Pläne in 10 Tagen (Referenz)
- v1.8: 1 Phase, 12 Pläne in 2 Tagen (Patch-Release)
- v1.9: 1 Phase, 23 Pläne in 9 Tagen (Hotfix mit Testaufbau, 24-h-Dauerlauf und Melder-Tor; 163 Commits)
- Ältere Werte je Plan: Git-Historie dieser Datei (Stand vor dem v1.9-Close)

**Per-Plan Metrics:**

| Plan | Duration | Tasks | Files |
|------|----------|-------|-------|
| Phase 48 P01 | 95min | 3 tasks | 4 files |
| Phase 48 P02 | 39min | 2 tasks | 6 files |
| Phase 48 P04 | 94min | 3 tasks | 5 files |
| Phase 48 P05 | 115min | 2 tasks | 2 files |
| Phase 48 P03 | 63min | 2 tasks | 6 files |

## Accumulated Context

### Roadmap Evolution

- Phase 48 auf Weg B (Owner-Entscheid vom 23.12.2026, nach der Upstream-Prüfung): kein Hook-Listener, Kern F-1, das Ereignis kommt über groupfolders selbst. Dazu (Entscheidung der Hauptsitzung in Vertretung, vom Owner zu bestätigen): IDX-16 bis IDX-18, PRUEF-08, DOCS-05 und RUECK-03 neu gefasst, IDX-19 (Ordner mit wartenden Lösch-Aufträgen) aufgenommen, RUECK-03 als Notiz in Phase 48, F-1 gilt auch im gewöhnlichen Papierkorb, der erste Plan stellt F-1 an 1.7.2 nach, stable34 als leichter eigener CI-Auftrag, die groupfolders-Version wird in der Probe festgenagelt, und das Release-Tor der Phase 51 prüft, ob groupfolders die Backports veröffentlicht hat (sonst Weg A erneut zur Entscheidung). 25 Anforderungen
- Roadmap v1.10 freigegeben am 23.12.2026 (Entscheidung der Hauptsitzung in Vertretung, vom Owner zu bestätigen): vier Phasen 48 bis 51 in Reihenfolge und Zuschnitt des Vorschlags; die zwei geschärften Kriterien der Phase 48 (Zwischenzustand aus 47-19, Negativprobe ohne Recht) und der Absatz Reihenfolge bleiben; Phase 51 bleibt eine Phase; Phase 50 darf mit 48 tauschen, sobald der Owner für die Sichtprüfung da ist; v1.10 bleibt die Milestone-Nummer; REL-16 bleibt. Aufgenommen: V-02 als DOCS-05 und V-03 als PRUEF-08 in Phase 48, V-01 als RUECK-03 und V-04 als RUECK-04 in Phase 49, V-05 als RUECK-05 in Phase 51, die drei letzten nur als Entwurfsdateien (in nextcloud/*-Repos postet nur der Owner). Die Frage, wie PHP_TREE_HASH_TODAY in den Squash von PR #84 kommt, bleibt offene Planungsfrage der Phase 50. Abdeckung 24 von 24
- Roadmap v1.10 (2026-12-23, Vorschlag, Stand vor der Freigabe mit 19 Anforderungen): Phase 48 Wiederherstellung in Team Folders (IDX-16 bis 18), Phase 49 Feldsuche mit Umlaut und Antwortentwürfe (SRCH-05, RUECK-01/02), Phase 50 zh_TW-Texte aus PR #84 (KAT-05/06), Phase 51 Findling 1.8.0 (DOCS-03/04, STORE-05/06, REL-10 bis 16). 48 und 49 hängen an nichts und dürfen nebeneinander laufen; 50 folgt auf 48, weil beide PHP_TREE_HASH_TODAY verschieben und Docker brauchen; 51 hängt an 48, 49 und 50. Owner-Kontrollpunkte: Sichtprüfung PR #84 (50), Textentwürfe und Launch-Härtung (51), je eigene Freigabe für Push, Merge, Signatur, Tag, Store und jeden Kommentar; die Antwort in #61 erst nach dem Store-Release

### Offene Punkte (über den Milestone hinaus)

- PR #60 (foolfitz, body_zh): gemergt am 14.12.2026 als 94e1920d (Schema 3 auf 4 ohne erzwungenen Umbau), auf main und noch in keinem Release; reist mit 1.8.0
- PR #76 (Arbeitsbestand je Art, zu #61): gemergt am 14.12.2026 als 7c26191c, auf main und noch in keinem Release; reist mit 1.8.0
- PR #70 (Dependabot, 8 Python-Pakete): am 14.12.2026 ohne Merge geschlossen; die Python-Gruppe kam stattdessen über PR #78 (8f8236d5, 14.12.) und PR #85 (2b22230f, 22.12.) auf main
- Issue #59: Kern in 1.7.0 behoben, Melder hat nie bestätigt; Rückfrage sinnvoll (Owner)
- Issue #61: offen; letzte Antwort des Owners am 09.12., seither keine Rückmeldung des Melders. Der Stillstand vom 22.11. ist weiter unerklärt, zwei Rückfragen stehen aus (Logs, falls er wiederkommt; Gründe der 1473 Fehler). Den Branch fix/261207-harp-cert-race gibt es nicht mehr: sein Inhalt (Start wartet auf die Client-Zertifikate) ist als PR #69 gemergt (e393e565, 07.12.) und steckt in 1.7.2; die Zählung je Art aus PR #76 liegt auf main. Nächste Antwort im Issue erst nach dem Store-Release von 1.8.0
- Issue #25 (E-47-12): Nenner der Abdeckung, bewusst offen
- Issues #43, #53, #58: Wünsche, offen und so gewollt
- Nachbesserungen ohne Eile: deploy-harp trennt HEAD-Fehler nicht von "Tag existiert nicht" (DNS-Fall 10.12.); shared_storage_64.sh zählt Aufrufe statt Job-Ausführungen beim Wartebudget (seit 47-18 vermerkt)
- Teststapel der Dev-Instanz GESTOPPT, nicht abgebaut (Volumes findling-vt47_harp-certs, findling-vt47_nextcloud, nc_app_findling_backend_data); wird für nichts mehr gebraucht, kann bei Platzbedarf weg
- Befund B-47-19-01 (groupfolders stellt an der Node-Schicht vorbei wieder her, abgekündigter Hook post_restore): Behebung per Owner-Entscheid in 1.8.0. Stand 23.12.2026 nach der Upstream-Prüfung (.planning/phases/48-wiederherstellung-in-team-folders/48-UPSTREAM-PRUEFUNG.md): in den veröffentlichten Versionen 21.0.17, 22.0.8 und 23.0.3 sendet groupfolders nur den Hook; auf master (seit 07.12., dort ohne Hook) und auf stable33 bis stable35 (seit 10.12., mit Hook) sendet es NodeRestoredEvent, auf das die Companion-App schon hört; upstream gemeldet als groupfolders #5218 (geschlossen), behoben mit PR #5287 und den Backports #5325 bis #5327, noch in keinem Release. Ein eigener Fehlerbericht wäre ein Duplikat
- Stand 23.12.2026: PR #85 bis #90 sind gemergt, offen ist allein PR #84 (foolfitz, zh_TW, 18 Texte neu gefasst). pip-audit trägt eine benannte Ausnahme für CVE-2026-137940 (Pillow), gehalten von einem Wächtertest (PR #89, 1e6c2016). Der Zeitgrenzen-Fall tiff-of-100000-ifds misst gegen eine Kontrolldatei statt gegen die Engine (PR #90, 6d9ccb3a)
- v1.7-Merkliste aus deferred-items.md der Phase 40 (Satz D bei Häufung, Endverdikt gateway_error, Kaltstart-Satz G1, Tombstones in indexed): beim new-milestone am 23.12.2026 gesichtet, nicht im Owner-Umfang von 1.8.0, bleibt in der Wiedervorlage
- `.planning/state.json` (legt gsd-core seit dem Wechsel auf 1.25.0 bei Zustandsbefehlen an): wird nicht committet. gsd-core führt die Datei als kanonische Planungsdatei (bin/lib/artifacts.cjs, templates/README.md) und schließt sie anders als milestone.lock nicht selbst über info/exclude aus; ein Beleg, dass sie als Laufzeitdatei gedacht ist, fehlt, deshalb steht sie nicht in .gitignore. Owner entscheidet
- Kill-Kriterium weiter aktiv: kündigt Nextcloud eine Elasticsearch-freie Volltextsuche mit OCR an, wird neu bewertet (quartalsweise searchvox und files_fulltextsearch_tesseract beobachten)

### Regeln (dauerhaft)

- Store-API (apps.json) höchstens alle 10 Minuten abfragen (HTTP 429 für die Owner-IP am 04.11.2026); mit curl -L (302), ExApps stehen in appapi_apps.json
- Commit-Nachrichten nie mit close/fix/resolve-Schlüsselwort direkt vor einer Issue-Nummer
- Issues nie ohne Owner-Freigabe eröffnen, auch nicht im eigenen Repo; Befunde gehören ins Backlog (Anlass #74)
- Tag im Store nie verschieben; secure-phase vor dem Tag, Release-Threats nach dem Tag
- STATE.md von Hand pflegen (gsd-sdk-Zustandsbefehle überschreiben veraltet und setzen Em-Dashes)
- Python-Writes in .planning-Testdateien mit newline="
" (CRLF-Falle); 47-FREIGABEN.md hat gemischte Zeilenenden, beim Anhängen passend anhängen
- Jede Änderung unter backend/src/findling oder php/ zieht PACKAGE_TREE_HASH_TODAY/PHP_TREE_HASH_TODAY im SELBEN Commit nach
- Docker nur seriell und mit mindestens 4 GiB frei

## Deferred Items

Items acknowledged and deferred at milestone close on 2026-12-10 (Abschluss v1.9, audit-open meldete 15 offene Punkte; die Debug-Session ss64-ci-round-and-catchup wurde vor dem Close mit CI-Nachweis auf resolved gestempelt, es bleiben 14):

| Category | Item | Status |
|----------|------|--------|
| debug | issue14-acl-unreadable | diagnosed (unverändert seit v1.5-Close; groupfolders-inShare-Heuristik, wartet auf Weg über Upstream oder Workaround) |
| quick_task | 260929-kii, 260929-s7p, 261001-vl0, 261002-93i, 261002-af9, 261002-cvf, 261003-d3y, 261003-wxg | missing (Altlasten v1.4, unverändert) |
| quick_task | 261005-vit-vollindex-term | unknown (Altlast v1.4) |
| quick_task | 261207-1rk-harp-connect-wartet-auf-die-client-zerti | missing (gehört zum nicht gepushten Branch fix/261207-harp-cert-race, Issue #61) |
| verification | 38-VERIFICATION.md | human_needed (unverändert seit v1.6-Close) |
| verification | 39-VERIFICATION.md | human_needed (unverändert seit v1.6-Close) |
| verification | 40-VERIFICATION.md | gaps_found (geschlossen über 40-NACHAUDIT.md und 41-01, Restpunkte in deferred-items.md der Phase 40) |

Items acknowledged and deferred at milestone close on 2026-10-28 (Owner-Wiedervorlage); bei den Closes v1.6 (2026-11-21), v1.7 (2026-11-27) und v1.8 (2026-11-28) unverändert 13 Einträge, erneut zur Kenntnis genommen:



| Category | Item | Status |

|----------|------|--------|

| debug | issue14-acl-unreadable | diagnosed (29.09., groupfolders-inShare-Heuristik, wartet auf Weg ueber Upstream oder Workaround) |

| quick_task | 260929-kii-deckungsgrad-nenner-waechst-mit-neuen-da | missing (Altlast v1.4) |

| quick_task | 260929-s7p-issue14-acl-reader-context | missing (Altlast v1.4) |

| quick_task | 261001-vl0-findling-28-07-zaehltor-fix-formel-auf-e | missing (Altlast v1.4) |

| quick_task | 261002-93i-findling-restart-raeumt-arbeitsvorrat-nu | missing (Altlast v1.4) |

| quick_task | 261002-af9-vorrats-tor-vor-die-bewaffnung-ziehen | missing (Altlast v1.4) |

| quick_task | 261002-cvf-zaehltor-teilkorpus-scharfe-zaehlquelle | missing (Altlast v1.4) |

| quick_task | 261003-d3y-d-24-07-nachschaerfung-p2-probe-prueft-v | missing (Altlast v1.4) |

| quick_task | 261003-wxg-reconcile-beachtet-ausschluesse-zaehltor | missing (Altlast v1.4) |

| quick_task | 261005-vit-vollindex-term | unknown (Altlast v1.4) |

| Phase 37 P01 | 25min | 3 tasks | 5 files |

| Phase 37 P02 | 20min | 2 tasks | 4 files |

| Phase 38 P01 | ca. 30 min | 2 tasks | 4 files |

| Phase 38 P02 | ca. 130 min | 3 tasks | 5 files |

| Phase 40 P05 | ca. 35 min inkl. ca. 25 min CI | 2 tasks | 4 files |

| Phase 41 P04 | 60 min | 2 tasks | 16 files |

| Phase 41 P12 | ca. 15 min (Doku) | 3 tasks | 4 files |

| Phase 41 P11 | Owner-Lauf, Abschluss ca. 10 min (Doku) | 3 tasks | 3 files |

| Phase 43 P06 | ca. 80 min | 2 tasks | 31 files |



Items acknowledged and deferred at milestone close on 2026-11-21 (Owner-Auftrag zum Abschluss von v1.6, audit-open meldete 13 offene Punkte):



| Category | Item | Status |

|----------|------|--------|

| debug | issue14-acl-unreadable | diagnosed (unverändert seit v1.5-Close) |

| quick_task | 260929-kii, 260929-s7p, 261001-vl0, 261002-93i, 261002-af9, 261002-cvf, 261003-d3y, 261003-wxg | missing (Altlasten v1.4, unverändert seit v1.5-Close) |

| quick_task | 261005-vit-vollindex-term | unknown (Altlast v1.4) |

| verification | 38-VERIFICATION.md | human_needed (4/4 verifiziert; Owner-Kommunikation, #33 am 08.11. geschlossen) |

| verification | 39-VERIFICATION.md | human_needed (5/5 verifiziert; Textabnahme und UI-Sichtung durch den Owner, kein Code-Gap) |

| verification | 40-VERIFICATION.md | gaps_found (geschlossen über 40-NACHAUDIT.md und 41-01, Restpunkte in deferred-items.md der Phase 40) |

## Quick Tasks Completed

| # | Description | Date | Commit | Status | Directory |
| --- | ------------- | ------ | -------- | -------- | ----------- |
| 261214-jci | Beschreibung: PR #76 auf main 94e1920d umgesetzt, PHP_TREE_HASH_TODAY neu (65b995f8), zwei Positivkontrollen, Gates gruen · Datum: 2026-12-14 | , | 97a72f52 auf fix/work-stock-per-kind | , | , |
| 2 | Backlog: Fundstellen-Ansicht auf erstes Feature nach 1.8.0 hochgestuft (Astrolabe hat seinen Chunk-Viewer am 02.12. entfernt) | 2026-12-21 | 1f5a65ad | , | , |
| 3 | OCR-Sprachzahl nach PR 81 in allen drei READMEs auf elf gezogen und Traditionelles Chinesisch ergaenzt | 2026-12-22 | 55771dd6 | , | , |

## Session Continuity

Last session: 2026-12-23T17:06:26.310Z
Stopped at: Completed 48-03-PLAN.md
Resume file: None

## Decisions

- [Phase 48]: Entscheid F-1 48-01: weiter; F-1 traegt in beiden Lagen (gewoehnlicher Papierkorb und Team Folder mit Ereignis), Grenze D-04 mit groupfolders 22.0.8 gemessen
- [Phase 48]: 48-02: enqueueRestored hebt wartende delete-Zeile auf content; KIND_RANK und enqueue unveraendert; Listener-Schalter restored hinter allen Waechtern
- [Phase 48]: 48-04: groupfolders-Stand als Pin-Eingabe in setup-test-nc (event per Commit, release per sha256-Tarball); restore-probe.yml ohne concurrency-Gruppe, damit kein Push eine Messung abbricht
- [Phase 48]: 48-05: Probe deckt alle sieben Zellen und elf Runden; Verdict beurteilt immer die volle Matrix, fallback laeuft als letzte Messrunde vor verdict
- [Phase 48]: 48-03: Entscheidung je Lauf und je Band nach der Kontext-Tabelle; delete faellt nur bei lebend-und-nicht-ausgeschlossen, content nur bei weg, acl ohne Nachschlag
- [Phase 48]: 48-03: Nachschlag vor dem Bandabschluss steht vor forgetVerdictsOfABand; inBand-Flag verhindert doppeltes rollBack im catch
