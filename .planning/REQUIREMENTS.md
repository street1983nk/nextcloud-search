# Requirements: Milestone v1.9 Findling 1.7.2

**Defined:** 2026-12-02 (Owner-Go 02.12.2026)
**Core Value:** Nach der Installation findet die Nextcloud-Suche den Inhalt von Dokumenten (inklusive gescannter PDFs), ohne dass der Admin irgendetwas konfigurieren muss.
**Milestone-Ziel:** Mehrere Team Folders auf demselben Nextcloud-Storage werden einmal indexiert und bleiben auffindbar, ohne Lösch-und-Neuindexier-Schleife (Issue #64 von hverlin); nach Testbuild beim Melder, 24-h-Dauerlauf, Volltest DE/EN/FR und secure-phase in den Store.
**Grundlage:** Issue #64 (Melderanalyse mit Zahlen aus state.db, Code-Pfade in v1.7.1), Bestätigung der Ursache am Code durch den Owner am 29.11.2026; keine Domain-Recherche.

## v1.9 Requirements

### Indexierung und Abgleich (IDX)

- [x] **IDX-12**: Der Abgleich eines Mounts hält nur Dateien unter der Wurzel dieses Mounts für gelöscht: die Prüfung auf fehlende Dateien (gone_in_range) filtert nach storage_id UND root_id; Dateien eines anderen Team Folders auf demselben Storage bekommen keinen Lösch-Auftrag, auch nicht auf der letzten Seite des Durchgangs
- [ ] **IDX-13**: Das Lesezeichen des Abgleichs gilt je (storage_id, root_id) statt je storage_id, über eine Migration ohne Datenverlust; nach dem Update setzt jeder Mount eines geteilten Storage an seiner eigenen Stelle fort, und ein hängender Eintrag eines geteilten Storage (finished_at NULL) blockiert den Abgleich nicht mehr
- [ ] **IDX-14**: Nach dem Update auf 1.7.2 heilt sich eine von #64 betroffene Instanz ohne Handgriff des Admins: zu Unrecht als gelöscht markierte Zeilen werden wieder suchbar; lebende Zeilen mit passendem Etag werden nie neu extrahiert, von 1.7.1 schon gelöschte (Tombstones, ausgeführte Fehl-Löschungen) genau einmal, danach Ruhe; in der Schleife als failed(repeatedly_stuck) abgeschriebene Dateien auf geteilten Storages werden einmal erneut angeboten (Merker, Zweitangebot bleibt nach E-47-13), auch wenn ein Zyklus unterbrochen und fortgesetzt wird; hochgezählte attempts führen nicht zu given_up, und das Zurückholen läuft gedrosselt wie ein normaler Abgleich (präzisiert nach Owner-Entscheid E-47-01/E-47-03, 02.12.2026; neu gefasst nach E-47-13, 02.12.2026)
- [ ] **IDX-15**: Alle Stellen in Backend und PHP-Companion (inklusive StorageCrawlJob), die Dateien, Lesezeichen, Zähler oder Ausschlüsse nur nach storage_id schlüsseln, sind gegen geteilte Storages mit mehreren Wurzeln geprüft; jede betroffene Stelle ist behoben oder mit Begründung als unkritisch dokumentiert; einzige bewusst offene Stelle ist der Nenner der Abdeckung (ScanStatsService je Storage, Prüfliste #13, mittel): sie wird nach E-47-12 als Issue geführt und nicht in 1.7.2 behoben (neu gefasst 02.12.2026)

### Prüfung (PRUEF)

- [ ] **PRUEF-07**: Ein reproduzierbarer Testaufbau legt 10 Team Folders auf einem Storage an (lokal und in CI); ein Test zeigt den Fehler von #64 am Stand 1.7.1 (rot) und die Behebung (grün); Wächter im Test: nach dem Erstindexieren meldet jeder weitere Abgleich unchanged > 0, indexed = 0 und erzeugt keinen Tombstone ohne echtes Löschen; echtes Löschen und Wiederherstellen in einem Team Folder wirkt weiter korrekt

### Messung (MESS)

- [x] **MESS-11**: Ein 24-h-Dauerlauf auf einer Nextcloud mit mehreren Team Folders auf einem Storage (Groupfolders) belegt: keine Schleife (indexed und Tombstones nur bei echten Änderungen, unchanged > 0 je Abgleich), Abrufvolumen von Nextcloud und Schreibrate im Ruhezustand nahe null, RSS des Backends stabil ohne Wachstum über den Lauf; Messbericht unter docs/measurements/

### Release (REL)

- [ ] **REL-09**: Findling 1.7.2 (beide Apps) steht im Store nach Testbuild beim Melder von #64 (Rückmeldung abgewartet oder vom Owner ausdrücklich freigegeben), Volltest DE/EN/FR, Umlaut-Audit, README-Faktencheck aller Sprachen, CHANGELOG EN/DE/FR, Upgrade ab 1.7.1 inklusive Migration in CI und secure-phase vor dem Tag; Push, Signatur, Tag, Store und jeder Kommentar je mit eigener Owner-Freigabe; der Tag sitzt auf dem CI-geprüften Kopf

## Future Requirements

- Findling 1.8.0: body_zh (#53, PR #60 von foolfitz), Schema 3 auf 4, danach OCR chi_tra und Messbericht
- Rückmeldungen #45, #59, #25: Schließen nach Bestätigung der Melder, nur mit Owner-Freigabe
- Dedup Weg B (D-39-02)

## Out of Scope

- Neue Funktionen in 1.7.2: Hotfix ohne Funktionszuwachs
- Änderungen an Groupfolders selbst oder an Nextcloud: der Fehler liegt in Findling
- Automatisches Fortsetzen der beim Melder pausierten Indexierung: der Admin hebt die Pause selbst auf (occ findling:resume bzw. Admin-Seite)

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| IDX-12 | Phase 47 | Complete |
| IDX-13 | Phase 47 | Complete |
| IDX-14 | Phase 47 | Complete |
| IDX-15 | Phase 47 | Complete |
| PRUEF-07 | Phase 47 | Complete |
| MESS-11 | Phase 47 | Complete |
| REL-09 | Phase 47 | Complete |


**Belege Phase 47 (Stand 2026-12-10, Findling 1.7.2 im Store):**

- IDX-12 bis IDX-15: Abgleich je (storage_id, root_id), Selbstheilung und Drosselung; belegt in CI (shared-storage-64 Lauf 48368177688, coverage-e2e 48425783335) und im Bedienweg (47-VOLLTEST.md).
- PRUEF-07: Prüfliste der storage_id-Stellen, 47-AUDIT.md; der eine bewusst offene Punkt ist der Nenner der Abdeckung (E-47-12, Issue #25).
- MESS-11: 24-Stunden-Dauerlauf mit Team Folders auf einem Storage, docs/measurements/2026-12-dauerlauf-teamfolders/.
- REL-09: Tag v1.7.2 auf dem CI-geprüften Kopf, Release immutable, beide Hälften im Store; Belegkette in docs/store-listing.md unter „# Release 1.7.2 (10.12.2026)“.
**Coverage:** 7/7 Anforderungen der Phase 47 zugeordnet, keine ohne Phase, keine doppelt

---
*Last updated: 2026-12-10, Phase 47 abgeschlossen, alle sieben Anforderungen Complete, Findling 1.7.2 im Store*
