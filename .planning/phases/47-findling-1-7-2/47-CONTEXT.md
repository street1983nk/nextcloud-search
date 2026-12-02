# Phase 47: Findling 1.7.2 (Hotfix #64), Kontext

**Stand:** 2026-12-02, Owner-Entscheide nach 47-RESEARCH.md. Kein discuss-phase (Owner-Wahl), dieser Kontext ersetzt ihn.

## Phase Boundary

Hotfix ohne Funktionszuwachs: der Abgleich eines Mounts hält keine Datei eines anderen Mounts desselben Storage für gelöscht, das Lesezeichen gilt je (storage_id, root_id), eine von #64 betroffene Instanz heilt sich nach dem Update, die Abdeckungsanzeige zählt geteilte Storages richtig. Release 1.7.2 beider Apps nach Testbuild beim Melder, 24-h-Dauerlauf, Volltest DE/EN/FR und secure-phase.

## Implementation Decisions (Owner, 02.12.2026)

- **E-47-01 (IDX-14 präzisiert):** Lebende Zeilen mit passendem Etag werden nie neu extrahiert. Zeilen, die 1.7.1 schon fälschlich aus dem Index gelöscht hat (Tombstones, ausgeführte Fehl-Löschungen), werden genau einmal neu extrahiert, gedrosselt wie ein normaler Abgleich, danach Ruhe. Der Upgrade-Test formuliert die Zahl der Neuextraktionen als obere Grenze (Zahl der gesäten Fehl-Löschungen), nicht als 0.
- **E-47-02:** KEIN PHP-Repair-Schritt für offene Fehl-Lösch-Aufträge in oc_findling_queue. Sie laufen nach dem Update einmal durch; die Gegenprobe verhindert neue.
- **E-47-03:** Dateien mit failed(repeatedly_stuck) werden nach dem Update EINMAL erneut angeboten, nur auf Storages, die beim ersten Abgleich mit 1.7.2 als geteilt erkannt werden, mit Merker (nie zweimal), gedrosselt.
- **E-47-04 (ersetzt durch E-47-12):** Nenner der Abdeckung (ScanStatsService je Storage) wird in 1.7.2 behoben: PHP-Migration mit root_id im Schlüssel, Aufrufer im StorageCrawlJob angepasst, mit Test (rot an 1.7.1, grün danach).
- **E-47-05:** Der 24-h-Dauerlauf läuft LOKAL mit Docker Desktop: seriell, keine andere Docker-Arbeit in der Zeit, vorher mindestens 4 GiB frei prüfen und während des Laufs überwachen; Docker danach wieder beenden. Schwellen stehen vor dem Lauf im Messbericht. Positivkontrolle: derselbe Aufbau mit 1.7.1 zeigt die Schleife (kurzer Lauf genügt), damit der Dauerlauf mit 1.7.2 aussagekräftig ist; RSS-Wachstum beim Melder wird dabei gegengeprüft.
- Technischer Ansatz aus der Recherche übernommen: Wurzelfilter nur auf geteilten Storages (eigene Wurzel plus nicht gelistete Wurzeln), Gegenprobe über `GET /reconcile/doc-keys` (absent) vor jedem Lösch-Auftrag auf geteilten Storages, bei unvollständiger Mount-Liste (discarded) keine Lösch-Kandidaten für betroffene Storages; einzelne Storages verhalten sich exakt wie 1.7.1. Neue Tabelle `reconcile_mounts` (IF NOT EXISTS), alte Tabelle `reconcile` bleibt für den Downgrade unberührt. Neue Zählerzeile je Mount mit `unchanged` im Abgleich-Log.
- Testaufbau: 10 Team Folders gezielt im Root-Jail auf einem Storage (groupfolders 21+ legt sonst getrennte Storages an), Wächter-SQL auf oc_mounts belegt 10 Wurzeln auf einem Storage, ein 11. Ordner mit eigenem Storage als Kontrolle. CI-Erweiterung in eigenem Job/Workflow (deploy-harp.yml nahe Größengrenze), groupfolders-Fallback um stable35, FROM_TAGS um v1.7.1.

## Owner-Entscheide nach dem Plan-Check (02.12.2026)

- **E-47-08 (Docker):** Die feste Regel reicht: seriell, vorher mindestens 4 GiB frei messen, danach beenden; der Ausführer meldet Start und Ende. Eigene Owner-Freigabe nur für den 24-h-Dauerlauf (Start und Ende).
- **E-47-09 (CHANGELOG):** CHANGELOG 1.7.2 nennt #64 in EN/DE/FR, ohne closes/fixes/resolves-Wort.
- **E-47-10 (Abdeckung, ersetzt durch E-47-12):** Neue Tabelle je (storage_id, root_id) ist zulässig, aber bis der erste Zähllauf eines Storage fertig ist, zeigt die Admin-Seite die bisherigen Zahlen weiter (kein sichtbarer Rückschritt für Instanzen ohne geteilte Storages). Tests: Nenner nach der Neuzählung = Summe der Mounts; Downgrade auf 1.7.1 zeigt weiter sinnvolle Zahlen.
- **E-47-11 (discarded):** Bei unvollständiger Mount-Liste keine Lösch-Kandidaten NUR für den betroffenen geteilten Storage; Einzel-Storages exakt wie 1.7.1; ist die Storage-ID des verworfenen Eintrags nicht lesbar, Verhalten wie 1.7.1. Dazu Test für den Dauerfall (discarded über mehrere Runden), Zähler `blocked=` in der Rundenzeile, Doku in docs/reconcile.md.
- **Freigabe-Granularität (Owner-Regel, bestätigt):** jeder Push, Workflow-Dispatch, Rerun, Release-Edit, Tag, Store-Upload und Kommentar bekommt eine eigene Freigabezeile unmittelbar vor der Ausführung; keine Sammelfreigaben, kein "von Freigabe X gedeckt".

## Rückschnitt auf den Kern (Owner, 02.12.2026, Ablauf in 47-RUECKSCHNITT.md)

- **E-47-12 (Rückschnitt):** ScanStats je Mount (47-03, 47-03b) wird zurückgenommen und als Issue geführt; `_is_done_for_now` (aus 47-06) und die Zyklusmarke `reconcile_cycle_begun_at` (47-08) werden entfernt, das Zyklusverhalten ist exakt wie in 1.7.1 (nur über reconcile_mounts). Ersetzt E-47-04, E-47-10 und "Entscheid Ordnergrenze 47-08".
- **E-47-13 (Zweitangebot):** bleibt wie in E-47-03; Befund V-RS-01 (Abschluss des Merkers prüft `finished_at` statt `started_at`) wird testgetrieben behoben.
- **E-47-14 (Umfang eingefroren):** nach dem Rückschnitt nur noch die Schritte aus 47-RUECKSCHNITT.md; neue Befunde nur als Issue, außer Rückschritt gegenüber 1.7.1 oder Security.

## Noch offen (nicht jetzt, jeweils eigener Owner-Entscheid)

- **E-47-06:** Kommentar mit Testbuild in #64 ist eine Ausnahme zur Dauerregel "Fix-Antworten erst nach Store-Release"; Text und Posten nur mit Owner-Freigabe, wenn der Testbuild steht.
- **E-47-07:** Rückfrage an den Melder (Zahl Tombstones, offene Lösch-Aufträge, repeatedly_stuck) kann mit dem Testbuild-Kommentar kommen; nur mit Owner-Freigabe.

## Feste Regeln (Owner)

- Nie Happy Path: echte Aufbauten, Negativtests, Wächter für stille Fehler, Ursachenanalyse je Fix, Positivkontrolle bei jeder Gegenprobe.
- Sorgfalt vor Tempo, Security höchste Prio (secure-phase vor dem Tag), Launch-Härtung vor dem Store.
- Kein Push, Tag, Store-Upload oder Kommentar ohne eigene Owner-Freigabe je Schritt. Commits als street1983nk ohne KI-/Session-Zeilen, keine closes/fixes-Wörter.
- Docker nur seriell und mit mindestens 4 GiB frei; kein lokaler pytest-Gesamtlauf bei wenig RAM, Ausgabe in Datei mit echtem Exit-Code.
- Volltest DE/EN/FR, Umlaut-Audit, README-Faktencheck aller Sprachen, CHANGELOG EN/DE/FR.

## Canonical References

- .planning/phases/47-findling-1-7-2/47-RESEARCH.md (Prüfliste IDX-15 mit 23 Stellen, Testaufbau, Fallen P1 bis P5)
- Issue #64 (street1983nk/nextcloud-search)
- Vorbild Release: .planning/phases/46-findling-1-7-1/ (46-05 bis 46-12), RC-Vorbild 43-10 und rc-version-proof.yml

## Deferred Ideas

- Findling 1.8.0 mit PR #60 (body_zh)
