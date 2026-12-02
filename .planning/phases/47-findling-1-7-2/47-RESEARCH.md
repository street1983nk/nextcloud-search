# Phase 47: Findling 1.7.2 (Hotfix #64) - Research

**Researched:** 2026-12-02
**Domain:** ETag-Abgleich (Reconcile) bei mehreren Mounts auf einem Nextcloud-Storage (Team Folders im Root-Jail-Modus), state.db-Migration, Selbstheilung, Testaufbau, Dauerlauf, Release
**Confidence:** HIGH für Ursache und Codepfade (alles am Code mit Datei:Zeile belegt), MEDIUM für den Testaufbau mit Root-Jail-Team-Folders auf NC 33 bis 35 (am groupfolders-Code belegt, aber noch nicht praktisch erprobt), MEDIUM für die Schwellen des Dauerlaufs (Vorschläge, Owner legt fest)

## Summary

Die Analyse aus Issue #64 stimmt am Code: `Reconcile._walk` fragt die Seite je Mount mit `storage=mount.storage_id, root=mount.overridden_root` ab (backend/src/findling/worker/reconcile.py:713-718), `_missing_of` übergibt an `store.gone_in_range` aber nur `mount.storage_id` (reconcile.py:1007-1013), und `_GONE_IN_RANGE_SQL` kennt keine Wurzel (backend/src/findling/store/repo.py:765-772). Auf der letzten Seite eines Mounts gilt die Obergrenze nicht (`? = 1 OR file_id <= ?`), also werden alle lebenden Zeilen der anderen Team Folders desselben Storage hinter `after` zu Lösch-Aufträgen. Das Lesezeichen (`reconcile`-Tabelle, PRIMARY KEY storage_id, backend/src/findling/store/schema.sql:122-127) teilen sich alle Mounts eines Storage; `reconcile_state` zählt jede Zeile mit `after_file_id > 0` als unterbrochenen Lauf (repo.py:795-797), und `_is_due` macht den Abgleich dann bei jedem Tick fällig (reconcile.py:1217-1219). Zusammen mit dem Ruhe-Tor, das bei vollem Queue-Bestand mitten im Lauf abbricht, ergibt das die Schleife beim Melder.

Wichtigster neuer Befund für die Planung: **Ein frisch angelegter Team Folder auf NC 33 bis 35 liegt NICHT im geteilten Storage.** groupfolders 21, 22 und 23 setzen in `FolderManager::createFolder` fest `$seperateStorage = true` (groupfolders v23.0.2 lib/Folder/FolderManager.php:936-947, v22.0.0 Z. 800-802, v21.0.0 Z. ~701), nur Ordner aus groupfolders 20 und älter (NC 32) laufen im Root-Jail-Modus unter `__groupfolders/<id>` auf dem Speicher des Datenverzeichnisses (lib/Mount/FolderStorageManager.php:203-245; `useSeparateStorage()` ist `options['separate-storage'] ?? false`, lib/Folder/FolderDefinition.php:29-30). Deshalb hat die bestehende CI mit `install-groupfolders: 'true'` (integration.yml:3358, 4816) den Fehler nie gesehen, und ein Testaufbau muss die 10 Ordner gezielt in den Root-Jail-Modus bringen.

Zweiter wichtiger Befund: **`files.root_id` ist nicht verlässlich die Wurzel des Mounts.** Ereignisse über eine Freigabe tragen `SharedMount::getStorageRootId()`, also die Datei-ID des freigegebenen Knotens (nextcloud/server stable35 apps/files_sharing/lib/SharedMount.php:156-158), und der Poller schreibt `root_id=job.root_id` bei jedem Urteil (poller.py:3056, `_RECORD_SQL` repo.py:434). Ein reiner Filter `root_id = mount.root_id` würde echte Löschungen solcher Dateien nie mehr finden (Rückschritt bei IDX-05). Empfohlen wird deshalb: Wurzelfilter nur für Storages mit mehreren gelisteten Mounts, Kandidaten = eigene Wurzel plus fremde, nicht gelistete Wurzeln, und vor jedem Lösch-Auftrag auf einem geteilten Storage eine Gegenprobe über die vorhandene Route `GET /reconcile/doc-keys` (meldet `absent` für Datei-IDs ohne Filecache-Zeile oder im Papierkorb, php/lib/Service/DocKeyService.php:174-213). Kein neuer PHP-Endpunkt nötig.

**Primary recommendation:** Neue Tabelle `reconcile_mounts` mit Schlüssel (storage_id, root_id) als additive Migration (IF NOT EXISTS, alte Tabelle bleibt unberührt, downgrade-sicher), Wurzelfilter plus `doc-keys`-Gegenprobe nur auf geteilten Storages, einzelne Storages verhalten sich exakt wie 1.7.1; Owner-Entscheid zur Formulierung "ohne Neuextraktion" in IDX-14, weil bereits vollzogene Tombstones technisch eine Neuextraktion brauchen.

<user_constraints>
## User Constraints

Es gibt für Phase 47 keine CONTEXT.md (Verzeichnis war leer). Verbindlich sind die Owner-Regeln aus CLAUDE.md und der Projekt-Erinnerung, soweit sie diese Phase betreffen:

### Locked (Owner-Regeln, wörtlich oder sinngemäß aus den Regeldateien)
- Nie faul bei echten Tests, nie Happy Path; echte Daten, echte Aufbauten, Wächter für stille Fehler, 24h-Dauerlauf vor Store, Ursachenanalyse je Fix (REGEL 29.11.).
- Risiko immer nachgehen: jedes offene Risiko belegen (Messung/Test), nie nur dokumentieren (REGEL 29.11.).
- Nicht vermuten, prüfen; Gegencheck mit Positivkontrolle; Gegenprobe nie mit dem Muster der Umsetzung.
- Security hat höchste Priorität: secure-phase zu jedem Phasenabschluss, offene Threats blockieren (REGEL 15.11.).
- Sorgfalt vor Tempo, kein Release unter Zeitdruck, LOW-Befunde sauber beheben (REGEL 20.11./22.11.).
- Vor JEDEM Push, Merge oder Kommentar den Owner fragen, auch im Auto Mode (REGEL 05.11.).
- Fix-Antworten in Issues erst NACH Store-Release (Dauerregel 29.10.). Achtung: REL-09 verlangt einen Testbuild beim Melder VOR dem Store, das braucht eine ausdrückliche Ausnahme-Freigabe des Owners für genau diesen Kommentar.
- Commits nur als street1983nk <k.cherif@outlook.de>, keine Claude-Session-Zeilen, kein "closes #N" o. ä. in Commit-Texten (REGEL 04.11.).
- Vor jedem Store-Release Volltest DE/EN/FR, Sprachfehler No-Go; Umlaut-Audit aller nutzersichtbaren Texte; README-Faktencheck aller Sprachen; CHANGELOG EN/DE/FR.
- Docker nie gleichzeitig (seriell), parallel nur bei genug RAM (unter ~4 GB seriell); Messungen auf AWS nur nach Owner-Frage.
- pytest-Gesamtlauf in Datei mit echtem Exit-Code, nie durch tail; Box-Messungen immer mit timeout, `python -u`, Mengenvergleich.
- Agenten nie `python -`/`python -c`; GitHub-API sparsam.
- Python-Gates: ruff-Vollsatz, pyright basic, vulture lokal grün vor Commit.
- Findling: nie Inhalte vom Server schicken (REGEL 02.11.); Logzeilen nur Zähler, keine Pfade (T-03-1205).
- Code Englisch, deutsche Prosa mit echten Umlauten, keine Em-/En-Dashes, keine Emojis.

### Claude's Discretion
- Technische Form der Behebung (Tabelle, SQL, Gegenprobe), solange IDX-12 bis IDX-15 erfüllt sind.

### Deferred Ideas (OUT OF SCOPE)
- Neue Funktionen; Phase ist Hotfix.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| IDX-12 | gone_in_range filtert nach storage_id UND root_id, keine Lösch-Aufträge für andere Team Folders, auch nicht auf der letzten Seite | Abschnitt "Ursache am Code", Muster A und C; Achtung: reiner root_id-Filter ist wegen Freigabe-Wurzeln falsch, Gegenprobe über doc-keys nötig |
| IDX-13 | Lesezeichen je (storage_id, root_id) per Migration ohne Datenverlust; hängender Eintrag blockiert nicht | Abschnitt "state.db und Migration", Muster B |
| IDX-14 | Selbstheilung ohne Handgriff, keine Neuextraktion wo Etag passt, attempts führen nicht zu given_up, gedrosselt | Abschnitt "Selbstheilung"; Konflikt: Tombstones haben ihr Indexdokument verloren (poller.py:2311), Owner-Entscheid E-47-01 |
| IDX-15 | Prüfliste aller nur nach storage_id geschlüsselten Stellen | Abschnitt "Prüfliste IDX-15" (23 Stellen mit Einstufung) |
| PRUEF-07 | 10 Team Folders auf einem Storage lokal und in CI, Test rot an 1.7.1, grün am Kandidaten, Wächter | Abschnitt "Testaufbau"; groupfolders 21+ legt getrennte Storages an, Umbau in Root-Jail nötig |
| MESS-11 | 24-h-Dauerlauf mit vorab festgelegten Schwellen | Abschnitt "24-h-Dauerlauf"; vorhandene Werkzeuge scripts/ops/rss_sampler.sh, rss_digest.py; neue Zählerzeile `unchanged` je Mount nötig |
| REL-09 | Release nach Testbuild beim Melder, Volltest, Audits, CI-Upgrade inkl. Migration, secure-phase | Abschnitt "Release-Ablauf"; Vorbild 46-05 bis 46-12, RC-Vorbild 43-10 und rc-version-proof.yml |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Mount-Liste (storage_id, root_id, overridden_root) | PHP-Companion (StorageService::getMounts) | Nextcloud oc_mounts (IFileAccess::getDistinctMounts) | Nur PHP sieht oc_mounts; Container bekommt Zahlen |
| Dateiseite eines Mounts | PHP-Companion (filesSlice, getFileSlice) | Nextcloud Filecache | Pfadpräfix der Mount-Wurzel, `getByAncestorInStorage` |
| Vergleich, Lesezeichen, Kandidaten für Löschung | Backend (worker/reconcile.py, store/repo.py) | state.db | Einziger Ort mit dem Wissensstand des Index |
| Gegenprobe "existiert die Datei noch" | PHP-Companion (doc-keys-Route, DocKeyService::docKeysFor) | Backend fragt | Nur PHP sieht oc_filecache; Route existiert seit 1.6.3 |
| Lösch-/Inhaltsaufträge | PHP-Queue (QueueMapper::requeueAs) | Poller führt aus | Ein Index-Writer, Löschpfad nur einmal |
| Nenner der Abdeckung (scan stats) | PHP-Companion (ScanStatsService) | Admin-Seite | Je Storage geschlüsselt, Befund siehe Prüfliste |

## Ursache am Code (Belege)

| Schritt | Beleg | Wirkung bei 10 Mounts auf Storage 1 |
|---|---|---|
| Mount-Liste je (storage_id, root_id) | NC stable35 lib/private/Files/Cache/FileAccess.php:200-258 (`selectDistinct(['root_id','storage_id','mount_provider_class'])`, overridden_root = root_id außer bei Home-Mounts); php/lib/Service/StorageService.php:343-359; php/lib/Controller/ReconcileController.php:140-152 | 10 Mounts, je eigener root_id, gleicher storage_id |
| Seite je Mount-Unterbaum | reconcile.py:713-718 `files.page(storage=..., root=mount.overridden_root, ...)`; NC FileAccess.php:108-131 (`path LIKE '<root>/%' AND storage = ?`) | Seite enthält nur Dateien des eigenen Team Folders |
| Fehlende nur nach Storage | reconcile.py:996-1013 `_missing_of` → `store.gone_in_range(mount.storage_id, after, upto, final=..., present=...)`; repo.py:765-772 | Alle lebenden Zeilen anderer Ordner im Bereich gelten als gelöscht |
| Letzte Seite offen nach oben | repo.py:750-772 (`(? = 1 OR file_id <= ?)`), reconcile.py:234-246 (Kommentar: "gone_in_range runs open ended over the rest of the mount") | Auf der letzten Seite alle Zeilen hinter `after` |
| Lösch-Auftrag gewinnt in der Queue | php/lib/Db/QueueMapper.php:178-185 (`KIND_DELETE => 3`), 616-653 (requeueAs schaltet keine delete-Zeile um) | Später gesendeter content-Auftrag hebt das Löschen nicht auf |
| Poller löscht aus dem Index | poller.py:2287-2314 `_forget`: `drop_document`, `forget_acl`, `tombstone` | Dokument und Vektoren weg, Zeile mit deleted_at |
| Tombstone gilt als unbekannt | repo.py:1545-1575 `known_etags` (`WHERE deleted_at IS NULL`), reconcile.py:879-941 | Walk des anderen Ordners: stale, content, volle Neuextraktion |
| Unverändert greift nicht | repo.py:592-596 `_IS_UNCHANGED_SQL` verlangt `deleted_at IS NULL` | unchanged = 0, indexed hoch |
| Geteiltes Lesezeichen | schema.sql:122-127 (`storage_id INTEGER PRIMARY KEY`), reconcile.py:683-684, 744-758; repo.py:774-790 | Mount B setzt an der Stelle von Mount A fort, hängende Zeile |
| Hängende Zeile macht jeden Tick fällig | repo.py:795-797 (`SUM(CASE WHEN after_file_id > 0 ...)`), reconcile.py:1217-1220 | Abgleich jede 300 s fällig (RECONCILE_TICK_SECONDS, reconcile.py:204) |
| attempts steigt bei jedem Urteil | repo.py:445-453 (`ELSE files.attempts + 1`) | attempts ~1.290 beim Melder |

## Prüfliste IDX-15 (nur nach storage_id geschlüsselte Stellen)

Einstufung: **kritisch** = falsche Löschung, Schleife oder Datenverlust; **mittel** = falsche Zahl/Anzeige oder verpasste Arbeit; **unkritisch** = mit Begründung korrekt.

| # | Stelle | Datei:Zeile | Schlüssel | Einstufung | Empfehlung |
|---|---|---|---|---|---|
| 1 | `_GONE_IN_RANGE_SQL` / `Store.gone_in_range` | repo.py:765-772, 1515-1543 | storage_id | **kritisch** (#64) | Muster A + C |
| 2 | `_missing_of` | reconcile.py:996-1013 | storage_id | **kritisch** | Wurzel und Mount-Gruppe übergeben |
| 3 | `reconcile`-Tabelle, `reconcile_cursor`, `set_reconcile_cursor` | schema.sql:122-127; repo.py:774-790, 1687-1716; reconcile.py:683, 746, 758 | storage_id | **kritisch** (geteiltes Lesezeichen, hängende Zeile) | Muster B |
| 4 | `reconcile_state` | repo.py:795-797, 1718 | über alle Zeilen | **kritisch** (Folge von 3) | auf neue Tabelle |
| 5 | `rewind_reconcile_walk` | repo.py:585-590, 1682-1685; reconcile.py:594-596 | Tabelle | mittel | auf neue Tabelle umstellen |
| 6 | `forget_storage` / `drop_orphan_bookmarks` | repo.py:813-827, 1822-1857 | storage_id | **mittel bis kritisch**: ein gelöschter Team Folder auf einem weiter gelisteten Storage hinterließe ein unvollendetes Lesezeichen (Fall F4 erneut, _is_due dauerhaft fällig) | Paare (storage, root), die nicht gelistet sind, bei vollständiger Liste verwerfen; nicht gelistete Storages wie bisher (lebend = behalten) |
| 7 | `mounts`-Spiegeltabelle, `record_mount`, `mount_rows` | schema.sql:132-138; repo.py:739-747, 1503-1511, 2014-2022 | storage_id | unkritisch: in backend/src kein Aufrufer (nur tests/test_store_repo.py, test_reconcile_vanished.py, test_store_vanished.py) | Begründung dokumentieren |
| 8 | `_LIVING_STORAGES_SQL`, `living_file_ids`, Storage-Sweep | repo.py:802-803, 1730-1736; reconcile.py:1041-1118 | storage_id | unkritisch: Sweep gilt nur für ganz verschwundene Storages; Storage 1 bleibt gelistet | Begründung; Rest eines gelöschten Team Folders deckt Muster C (fremde Wurzel, Gegenprobe absent) |
| 9 | `vanished_storages` | schema.sql:169-172; repo.py:807-811 | storage_id | unkritisch (Storage-Ebene ist richtig) | |
| 10 | `_compare` / `give_up(storage_id, root_id=mount.root_id)` | reconcile.py:927-938; repo.py:638-651 | schreibt root_id des Mounts | unkritisch | |
| 11 | `_RECORD_SQL` überschreibt root_id mit job.root_id | repo.py:425-435; poller.py:3055-3056 | root_id aus dem Job | **mittel**: über Freigaben kommt die Knoten-ID der Freigabe (SharedMount.php:156-158), bei requeueAs-Zeilen die Wurzel des Leser-Knotens (QueueService.php:822-829) | Keine Änderung am Schreibpfad nötig, wenn Muster C fremde Wurzeln abdeckt; optional Relabel (Muster D) |
| 12 | `coverage_counts`, `living_rows_in_storages`, `indexed_in_storages`, `embedded_in_storages` | repo.py:541-551, 1948-1978, 2301-2340, 2382-2500; api/coverage.py:334-410; api/status.py:895 | storage_id | unkritisch: zählt Dokumente des Storage, also die Vereinigung aller Team Folders, das ist der richtige Zähler | |
| 13 | `ScanStatsService` (begin/add/finish/replaceStorage, forStorage, summed) | php/lib/Service/ScanStatsService.php:97-120, 167-218, 229-262, 289-325, 639-660; Aufrufer StorageCrawlJob.php:384, 535, 579, 606, 684 | storage_id | **mittel**: jede Crawl-Kette eines Team Folders setzt bei last_file_id 0 die Zeile des ganzen Storage auf 0 (beginStorage), jede Recount-Kette überschreibt sie mit den Zahlen nur ihres Ordners (replaceStorage). Nenner der Abdeckung und filesSeen sind auf geteilten Storages falsch; mountsTotal zählt Zeilen (Storages), nicht Mounts | Owner-Entscheid E-47-04: in 1.7.2 beheben (PHP-Migration, Spalte root_id in den Schlüssel) oder als bekannter Anzeigefehler dokumentieren |
| 14 | `SchedulerJob`, `ScanRecountJob` planen je Mount | php/lib/BackgroundJobs/SchedulerJob.php:50-58; ScanRecountJob.php:117-132 | (storage, root, overridden_root) im Argument | unkritisch | |
| 15 | `StorageCrawlJob` Cursor | StorageCrawlJob.php:241, 371-464, 735-745 | Argument je Mount | unkritisch (Cursor liegt im Job-Argument je Mount) | |
| 16 | `ExclusionSweepJob` | php/lib/BackgroundJobs/ExclusionSweepJob.php:200-235 (Kommentar: "every Team Folder of an instance lives on one storage"), 246-299 | (storage, overridden_root) | unkritisch, schon richtig | |
| 17 | `ExclusionService::mountRelativePathInStorage` | php/lib/Service/ExclusionService.php:1282-1310 | tiefste passende Wurzel je Storage | unkritisch | |
| 18 | `StorageService::isIndexedStorage`, `excludedStorageIds`, `classifyAbsent` | StorageService.php:392-470, 594, 645 | storage_id | unkritisch (Provider- und Existenzfragen sind Storage-Eigenschaften) | |
| 19 | `FileEventListener`, `GroupEventListener`, `ShareEventListener`, `SubtreeExpandJob` | FileEventListener.php:309-326, 393-490; GroupEventListener.php:247-284; ShareEventListener.php:144-212; SubtreeExpandJob.php:123-243 | (storage, root aus getStorageRootId) | unkritisch für #64; Quelle der "fremden Wurzeln" aus #11 | |
| 20 | `QueueService::describe` Nullauffüllung | php/lib/Service/QueueService.php:822-829 | Mount des Leser-Knotens | unkritisch, Quelle fremder Wurzeln | |
| 21 | Queue-Tabelle Index `findling_q_stor` | php/lib/Migration/Version001000Date20260816000000.php:94 | (storage_id, root_id) | unkritisch | |
| 22 | `FileStateService::countByReason(PerStorage)` | php/lib/Service/FileStateService.php:679-770 | fc.storage | unkritisch (Storage-Summe) | |
| 23 | `DocKeyService` Schlüssel | DocKeyService.php:119-213 | Pfad im Filecache, Storage nur für Share-Identität | unkritisch; Team Folder im Root-Jail haben eindeutige Pfade `__groupfolders/<id>/...` | |

Gate-Vorschlag für IDX-15: ein statischer Test (Muster wie backend/tests/test_exclusion_path_space.py), der jede SQL-Konstante in repo.py mit `storage_id = ?` und jede Methode der ScanStatsService mit `eq('storage_id'` gegen eine Positivliste aus dieser Tabelle prüft, damit eine neue Stelle nicht ungeprüft dazukommt.

## Architecture Patterns

### Datenfluss des Abgleichs nach der Behebung

```
tick (300 s) ──> Ruhe-Tor (queue.stats) ──> fällig? (reconcile_mounts: unfertig je Mount, MAX finished_at)
      │
      v
files.mounts()  ── PHP getMounts ── oc_mounts (storage_id, root_id, overridden_root)
      │
      ├─ gruppieren: storage_id -> {root_id ...}     (geteilt = mehr als ein Mount)
      v
für jeden Mount (storage, root):
   Lesezeichen reconcile_mounts(storage, root) ──> files.page(storage, overridden_root, after)
      │                                                  │
      │                                   _compare: known_etags ──> stale (content) / unchanged (Zähler)
      │                                                  │
      │                         Kandidaten fehlend:
      │                           einzelner Storage:  wie 1.7.1 (storage_id, Bereich)
      │                           geteilter Storage:  storage_id UND (root_id = root ODER root_id nicht gelistet)
      │                                                  │
      │                                   Gegenprobe files.doc_keys(Kandidaten) ── PHP DocKeyService
      │                                        absent -> delete-Auftrag
      │                                        vorhanden -> kein Auftrag (optional: root_id umschreiben)
      │                                        keine Antwort -> kein Auftrag, Runde endet (T-03-1201)
      v
   requeue (Bänder zu 200) ──> Lesezeichen (storage, root) weiter / fertig
```

### Muster A: Wurzelfilter nur auf geteilten Storages
**Was:** `gone_in_range(storage_id, after, upto, *, final, present, root_id=None, listed_roots=())`. Ohne `root_id` (Storage mit genau einem gelisteten Mount) exakt die SQL von 1.7.1, damit Home-Storages mit Freigabe-Wurzeln (Zeile 11 der Prüfliste) unverändert bleiben. Mit `root_id`: zusätzlich `AND (root_id = ? OR root_id NOT IN (<gelistete Wurzeln dieses Storage>))`.
**Warum nicht immer `root_id = ?`:** Freigabe-Ereignisse schreiben die Knoten-ID der Freigabe als root_id (SharedMount.php:156-158, poller.py:3056); solche Zeilen wären für keinen Mount mehr Kandidat, eine echte Löschung ohne Ereignis bliebe für immer im Index (IDX-05-Rückschritt).
**Gruppierung:** in `run_once` aus `found.mounts` (reconcile.py:615-649) einmal je Runde `storage_id -> frozenset(root_id)` bilden und an `_walk` geben.

### Muster B: Lesezeichen je (storage_id, root_id) in neuer Tabelle
**Was:** `CREATE TABLE IF NOT EXISTS reconcile_mounts (storage_id INTEGER NOT NULL, root_id INTEGER NOT NULL, after_file_id INTEGER NOT NULL DEFAULT 0, started_at INTEGER, finished_at INTEGER, PRIMARY KEY (storage_id, root_id)) WITHOUT ROWID;` in schema.sql. Alle Lesezeichen-Methoden (`reconcile_cursor`, `set_reconcile_cursor`, `reconcile_state`, `rewind_reconcile_walk`, `forget_storage`, `drop_orphan_bookmarks`) und `ReconcileCursor` bekommen `root_id`.
**Warum eine neue Tabelle statt Umbau von `reconcile`:** SQLite kann den PRIMARY KEY nicht per ALTER ändern; ein Umbau (neu anlegen, kopieren, umbenennen) bräche einen Downgrade auf 1.7.1, denn dessen `ON CONFLICT(storage_id)` (repo.py:781-790) braucht einen eindeutigen Index auf storage_id und liefe sonst bei jedem Tick in einen Fehler. Die neue Tabelle ist additiv wie `file_errors` und `vanished_storages` (schema.sql:146-172), braucht nach der Begründung in repo.py:60-72 keinen neuen `STORE_SCHEMA_MARK` und keinen Reindex.
**Was mit der alten Tabelle passiert:** 1.7.2 liest und schreibt sie nicht mehr; ihre Zeilen bleiben stehen (Downgrade-Pfad unverändert, die hängende Zeile beim Melder blockiert 1.7.2 nicht, weil sie nicht gelesen wird). Optional (Discretion): einmal unter einem Meta-Merker die Zeilen mit `after_file_id > 0` auf 0 setzen, damit ein späterer Downgrade nicht in der alten Schleife startet; das ändert für 1.7.2 nichts.
**Übernahme der Positionen:** keine. Die alte Position je Storage gehört keinem bestimmten Mount, und laut Modulkommentar (reconcile.py:15-22, schema.sql:107-121) kostet ein verlorenes Lesezeichen eine Wiederholung und nie Arbeit. Folge: die neue Tabelle ist leer, `reconcile_state().last_finished_at` ist None, der erste Abgleich ist sofort fällig (reconcile.py:1236-1239), gebremst nur vom Ruhe-Tor. Das ist für die Selbstheilung erwünscht.

### Muster C: Gegenprobe über die doc-keys-Route vor Lösch-Aufträgen auf geteilten Storages
**Was:** Kandidaten aus Muster A gehen vor dem `KIND_DELETE` durch `FileList.doc_keys(ids)` (nc/files.py:476-515). Nur IDs in `absent` werden Lösch-Aufträge. `None`, `route_missing` oder `format_mismatch` heißt: keine Antwort, keine Löschung, Runde endet wie bei `page.unavailable` (reconcile.py:719-724), Lesezeichen bleibt.
**Warum diese Route:** sie existiert seit 1.6.3, ist ExApp-geschützt (ReconcileController.php:245-283, `#[ExAppRequired]`), liefert nur IDs und Hashwerte (keine Pfade, T-43-46), und `absent` heißt genau "keine Filecache-Zeile oder im Papierkorb" (DocKeyService.php:88-94, 184-196; TRASH_PREFIXES enthält `__groupfolders/trash/`). Damit bleibt auch ein Verschieben über eine Team-Folder-Grenze (gleiche file_id, gleicher Storage) ohne Lösch-Auftrag.
**Grenze:** `getByFileIds` sieht jede Filecache-Zeile, auch außerhalb indexierter Mounts. Eine Datei, die aus einem Team Folder z. B. nach `appdata_*` wandert, gälte als vorhanden. Praktisch nicht erreichbar über die Oberfläche; im Bericht als Restrisiko führen.
**Kosten:** im Ruhezustand null Kandidaten, also null Aufrufe; Band 200 (DOC_KEY_BAND, nc/files.py:68).

### Muster D (Discretion): root_id umschreiben, wenn eine Seite die Datei trägt
Eine Seite des Mounts (s, r) trägt Datei x, die gespeicherte Zeile hat root_id ≠ r: `UPDATE files SET root_id = ? WHERE file_id IN (...) AND root_id <> ? AND deleted_at IS NULL`. Schreibt nur Abweichungen, im Ruhezustand null Schreibzugriffe. Senkt die Zahl der Gegenproben für Dateien mit Freigabe-Wurzel. Bei überlappenden Mounts (zwei Wurzeln, ein Unterbaum) pendelt der Wert; deshalb nur mit Muster C zusammen sicher. Empfehlung: weglassen, solange die Gegenprobe-Kosten im Dauerlauf klein bleiben (Messgröße "doc-keys-Aufrufe je Runde").

### Muster E: Zähler `unchanged` je Mount in der Logzeile
Heute schreibt die Runde nur `mounts, slices, seen, stale, missing, given_up` (reconcile.py:1272-1281); "unchanged" gibt es nur in der Poller-Zeile `pass finished` (poller.py:1535-1541), und die erscheint im Ruhezustand gar nicht, weil nichts übergeben wird. PRUEF-07 und MESS-11 fordern "unchanged > 0 je Abgleich jedes Mounts". Empfehlung: `_compare` zählt `unchanged` (bekannt, Etag gleich, nicht stale), `_Tally` und `RoundResult` bekommen das Feld, und je abgeschlossenem Mount eine Info-Zeile nur mit Zahlen, z. B. `reconcile mount done, storage=%d root=%d seen=%d unchanged=%d stale=%d missing=%d checked=%d`. Storage- und Wurzel-IDs stehen schon heute in Logzeilen des Sweeps (reconcile.py:1108-1117), Datei-IDs und Pfade nie (T-03-1205; der vorhandene Log-Grep-Test muss weiter grün sein).

### Anti-Patterns
- **Reiner `root_id = ?`-Filter für alle Storages:** bricht eventlose Löschungen von Dateien, die über Freigaben bearbeitet wurden (siehe Muster A).
- **PRIMARY KEY der Tabelle `reconcile` umbauen:** Downgrade-Bruch (Muster B).
- **Positionen aus der alten Tabelle auf alle Mounts kopieren:** die Position gehört dem Mount, der zuletzt schrieb; andere Mounts würden Dateien unterhalb überspringen, genau der heutige Fehler.
- **Gegenprobe beim Poller statt beim Abgleich:** Lösch-Aufträge für vorhandene Dateien sind legitim (ExclusionSweepJob.php:291-299, Sweep abgewählter Storages reconcile.py:1093-1104); eine Präsenz-Sperre im Poller würde diese brechen.

## state.db und Migration (IDX-13)

| Frage | Befund |
|---|---|
| Schema-Version | `SCHEMA_VERSION = "2"` unter dem Meta-Schlüssel `store_schema_version` (repo.py:72-83); additive Tabellen haben ihn nie erhöht (repo.py:55-71) |
| Mechanik | `open_store` führt bei jedem Öffnen schema.sql aus (alles IF NOT EXISTS), davor gezielte ALTERs wie `_add_doc_key_column` unter `BEGIN IMMEDIATE` (repo.py:2222-2252); zwei Verbindungen (Poller, Reconcile) öffnen dieselbe Datei, deshalb jede Migration idempotent und in einer Transaktion |
| Einmal-Merker | Muster `_renew_refusal_streaks_once`: Meta-Schlüssel lesen, Zeilen ändern, Merker schreiben in einer Transaktion (repo.py:1669-1680) |
| Neue Tabelle | `reconcile_mounts` per IF NOT EXISTS, O(1), keine Datenkopie, unabhängig von der Größe der state.db |
| Optionaler Index | Für Muster A reicht `files_storage` (schema.sql:62); ein `CREATE INDEX IF NOT EXISTS files_storage_root ON files (storage_id, root_id)` kostet beim ersten Öffnen einen Tabellendurchlauf (Sekunden bei 100k Zeilen, ASSUMED); nur nehmen, wenn die Messung es verlangt |
| Downgrade 1.7.2 → 1.7.1 | 1.7.1 kennt die neue Tabelle nicht und ignoriert sie; die alte Tabelle ist unverändert; 1.7.1 läuft wieder in #64 (erwartet, dokumentieren) |
| Hängende Zeile (after_file_id=283449, finished_at NULL) | Wird von 1.7.2 nicht gelesen; blockiert nichts |
| Unfertiger Mount in der neuen Tabelle | Wird fortgesetzt, nicht blockiert; verschwindet der Mount, verwirft `drop_orphan_bookmarks` (neu: je Paar) die Zeile |

## Selbstheilung (IDX-14)

| Zustand beim Update | Was 1.7.2 ohne Zusatzmaßnahme tut | Neuextraktion? |
|---|---|---|
| Lebende Zeile, Etag passt, kein Auftrag offen | Erster Walk: bekannt, unchanged, nichts | nein |
| Lebende Zeile, Lösch-Auftrag aus 1.7.1 noch in oc_findling_queue | Poller führt ihn aus (delete wird nie herabgestuft, QueueMapper.php:178-185, 616-653), Tombstone, Dokument aus Index (poller.py:2311-2313); nächster Walk: stale, content | **ja**, einmalig |
| Tombstone (deleted_at gesetzt), Datei vorhanden | Walk: unbekannt, stale, content; `_IS_UNCHANGED_SQL` verlangt `deleted_at IS NULL` (repo.py:592-596), Dokument und Vektoren fehlen im Index | **ja**, einmalig und unvermeidbar ohne Textspeicher |
| attempts hoch (~1.290) | Kein Container-Pfad macht aus attempts ein given_up: attempts zählt nur für den Wiederholungsdeckel von gateway_error/policy_blocked/unreadable (repo.py:1601-1631, reconcile.py:148, 891); die Neuaufnahme ab 1 gilt, wenn der Vorzustand keine Ablehnung war (repo.py:445-452). Anzeige in diagnose (api/diagnose.py:325) | nein; Test pinnen |
| failed(repeatedly_stuck) aus der Schleife | Mögliche Quellen: PHP MAX_DELIVERIES=3 (QueueService.php:64, 293-297), der OCR-Rückfallschutz #25 F3 im Prozessspeicher (poller.py:166-181, 1958-1967, 2225-2241; dritte Übergabe derselben Bytes, wenn ein Lösch-Auftrag die OCR-Zeile verdrängt hat), und `give_up` im Abgleich für unbekannt+abgeschrieben (reconcile.py:927-940). Bleibt abgeschrieben, bis sich die Bytes ändern | Owner-Entscheid E-47-03 |

**Konflikt mit der Formulierung von IDX-14:** "ohne dass unveränderte Dateien erneut extrahiert werden müssen, wo das Etag passt" ist für Zeilen, deren Lösch-Auftrag schon ausgeführt wurde, technisch nicht erfüllbar: der Poller hat das Dokument aus tantivy und dem Vektorbestand genommen. Erfüllbar ist: (a) lebende Zeilen mit passendem Etag werden nicht angefasst, (b) Tombstones und noch offene Fehl-Löschungen werden genau einmal neu extrahiert, (c) danach steht die Schleife. Vorschlag für den Owner (E-47-01): Anforderung so präzisieren.

**Optional, um (b) zu verkleinern (E-47-02):** ein Repair-Schritt der PHP-App beim Update auf 1.7.2 (Muster `php/lib/Repair/`), der offene `KIND_DELETE`-Zeilen entfernt, deren Datei noch eine Filecache-Zeile unter `__groupfolders/<id>/` (nicht trash) auf einem Storage mit mehr als einem Team-Folder-Mount hat. Ein zu Unrecht verworfener Ausschluss-Löschauftrag käme über D-33-01 (reconcile.py:900-905) in der nächsten Runde zurück. Mehr PHP-Fläche, eigene Tests, eigener Threat; Nutzen nur auf betroffenen Instanzen (Melder pausiert, Queue vermutlich voll).

**Drosselung:** Das Zurückholen läuft über denselben Weg wie jede Arbeit: Walk Seite für Seite (RECONCILE_SLICE 500), Pause 1 s je Seite (reconcile.py:232), Ruhe-Tor vor jeder Seite (reconcile.py:700-708, RECONCILE_QUIET_MAX 100), Rückfallsicherung nach 2 Intervallen (reconcile.py:220, 568-580). Kein eigener Pfad nötig; Beleg im Upgrade-Test über die Zahl der Seiten und die Ruhe-Tor-Zeilen.

## Testaufbau (PRUEF-07)

### Team Folders auf einem Storage: Fakten
- groupfolders 21 (NC 33), 22 (NC 34), 23 (NC 35) legen neue Ordner mit `separate-storage => true` an (Belege oben); `occ groupfolders:create` hat keine Option dagegen (groupfolders v23.0.2 lib/Command/Create.php:30-32: nur `--bucket`, `--acl-no-default-permission`).
- Ordner ohne `options` oder mit `separate-storage: false` laufen im Root-Jail: Storage des Datenverzeichnisses (beim Melder `local::/var/www/html/data/`, id 1), Wurzel `__groupfolders/<id>` (FolderStorageManager.php:203-245). Papierkorb und Versionen liegen auf demselben Storage unter `__groupfolders/trash/<id>` und `__groupfolders/versions/<id>`.
- `GroupMountPoint` bekommt `rootId: $folder->rootId` (groupfolders lib/Mount/MountProvider.php:155-162), damit ist `getStorageRootId()` = `oc_group_folders.root_id` = `oc_mounts.root_id`; Team-Folder-Mount-Points haben die Form `/<user>/files/<Ordner>/` und kommen durch den Filter `onlyUserFilesMounts` (FileAccess.php:204-213), overridden_root = root_id.
- Die CI-Fallback-Tabelle für groupfolders kennt stable35 nicht (setup-test-nc/action.yml:347-354: nur stable32 bis 34); für einen stable35-Lauf muss ein v23.x-Tag dazu.

### Weg in den Root-Jail auf NC 33 bis 35 (Empfehlung, MEDIUM, vor dem Bau einmal praktisch belegen)
1. `occ groupfolders:create T01` bis `T10` (plus ein 11. Ordner mit eigenem Storage als Kontrolle, wie beim Melder).
2. Ein kleines PHP-Skript (in scripts/ci/, gestartet mit `php <datei>` im Server-Verzeichnis, `require 'lib/base.php'`) ruft je Ordner `\OCP\Server::get(\OCA\GroupFolders\Mount\FolderStorageManager::class)->initRootAndStorageForFolder($id, false, [])` und schreibt `storage_id`, `root_id` und `options = '{"separate-storage":false}'` in `oc_group_folders`. Kein `php -r` mit Inline-Code nötig; die Datei liegt im Repo.
3. `occ groupfolders:group` je Ordner, Testnutzer anlegen, Mount-Cache auffrischen (`occ files:scan --all` richtet die Dateisysteme der Nutzer ein und schreibt oc_mounts neu).
4. Prüf-SQL als Wächter, sonst ist der Test wertlos: `SELECT storage_id, COUNT(DISTINCT root_id) FROM oc_mounts WHERE mount_provider_class = 'OCA\GroupFolders\Mount\MountProvider' GROUP BY storage_id` muss genau einen Storage mit 10 Wurzeln zeigen, und `ReconcileController::mounts` (GET /reconcile/mounts) muss 10 Einträge mit gleicher storageId liefern.
5. Dateien per WebDAV in die Ordner laden (Ereigniskette echt), Erstindexierung abwarten.

Alternative (realistischer, teurer): NC 32 mit groupfolders 20 aufsetzen, Ordner anlegen, auf NC 33 aktualisieren. NC 32 liegt außerhalb des App-Fensters (min-version 33); nur für einen einmaligen lokalen Gegenbeweis sinnvoll.

### Python-Tests (rot an 1.7.1, grün am Kandidaten)
- Neue Datei `backend/tests/test_reconcile_shared_storage.py` mit einem Fake, der Seiten je (storage, root) aus einer Dateimenge baut (nicht die global gescriptete Seitenliste von `_FakeFiles`, tests/test_reconcile.py:166-182), plus `doc_keys`-Fake. Nur öffentliche API verwenden (`Reconcile(...).run_once`, `open_store`, `Store.record`), damit dieselbe Datei gegen den Quellstand v1.7.1 laufen kann.
- Fälle: (1) 10 Mounts auf Storage 3, je 3 Dateien, alle bekannt: eine Runde, kein `KIND_DELETE`, `unchanged` je Mount = 3 (an 1.7.1 rot: Lösch-Aufträge auf der letzten Seite). (2) Abbruch durch Ruhe-Tor mitten in Mount 5: nächste Runde beginnt Mount 1 bei 0 und Mount 5 an seiner Stelle (an 1.7.1 rot). (3) Echte Löschung in Ordner 4 (Datei fehlt auf der Seite, doc_keys meldet absent): genau ein Lösch-Auftrag. (4) Verschieben von Ordner 2 nach 7 (gleiche file_id): kein Lösch-Auftrag. (5) Datei mit Freigabe-Wurzel als root_id, ohne Ereignis gelöscht: Lösch-Auftrag (Schutz vor dem Anti-Pattern). (6) doc_keys antwortet None: kein Lösch-Auftrag, Lesezeichen bleibt. (7) Einzelner Storage: SQL und Verhalten wie 1.7.1 (Positivkontrolle). (8) attempts=1290 bei lebender, indexierter Zeile: keine give_up-Zeile. (9) Migration: alte Tabelle mit hängender Zeile, `open_store` legt `reconcile_mounts` an, alte Zeile unverändert, `_is_due` nur wegen leerer neuer Tabelle fällig. (10) Downgrade-Probe: nach 1.7.2-Öffnen läuft `_SET_RECONCILE_CURSOR_SQL` von 1.7.1 auf der alten Tabelle ohne Fehler.
- Rot-Nachweis: `git worktree add <scratch>/findling-v171 v1.7.1`, Testdatei hineinkopieren, `uv run pytest tests/test_reconcile_shared_storage.py > lauf.txt 2>&1; echo $?` (Ausgabe in Datei, echter Exit-Code). Erwartet rot bei (1), (2), (5) nur am Kandidaten relevant.
- Store-Tests in `test_store_repo.py`: gone_in_range mit und ohne Wurzel, `reconcile_mounts`-Methoden, drop_orphan je Paar.

### CI-Aufbau
- deploy-harp.yml hat 508.633 Byte, die Grenze im Gate ist 512.000 (backend/tests/test_workflow_size.py:1-35). Kein Platz für einen neuen Abschnitt. Empfehlung: neuer Job in integration.yml (282.926 Byte) oder eigener Workflow, Logik in `scripts/ci/shared_storage_64.sh` plus PHP-Hilfsskript, Gate-Tests wie test_upgrade_seed_steps.py.
- Matrix: mindestens stable35 (Melder NC 35.0.3, groupfolders 23.0.2) und stable33 (Fensterboden).

## Upgrade-Strecke ab 1.7.1 (REL-09, Kriterium 3)

| Vorhanden | Beleg |
|---|---|
| Store-Upgrade in deploy-harp ab `UPGRADE_FROM_TAG: v1.5.0` | deploy-harp.yml:208, Schritte "Store upgrade 0" bis "5" ab Z. 3603 bis 6335; Schritt 1 ausgelagert nach scripts/ci/upgrade_from_release_assets.sh |
| Companion-Update in einem Prozess ab FROM_TAGS | php.yml:662-663, scripts/ci/update_in_process_proof.sh:65 (`FROM_TAGS` endet bei v1.7.0; für 1.7.2 v1.7.1 anhängen, Gate test_update_in_process_proof.py) |
| RC-Probe für Testbuilds | .github/workflows/rc-version-proof.yml (Kopf Z. 1-35: Testbuild 1.6.3-rc.1 für den Melder von #25, Versionsvergleich rc < Release) |

**Ergänzung für 1.7.2 (Empfehlung):** eigener Job "upgrade from 1.7.1 with the state of #64":
1. Beide Hälften aus den Release-Assets v1.7.1 (Muster upgrade_from_release_assets.sh, Tag als Parameter, nicht UPGRADE_FROM_TAG verändern, denn an v1.5.0 hängen 17 Zusicherungen in "Store upgrade 5").
2. 10 Root-Jail-Ordner wie oben, Dateien laden, Erstindexierung abwarten.
3. Zustand säen, deterministisch: (a) einen echten 1.7.1-Abgleich laufen lassen (`FINDLING_RECONCILE_MIN_INTERVAL_HOURS=1`, Untergrenze 1 laut config.py:1292-1310) und belegen, dass er Lösch-Aufträge für fremde Ordner erzeugt (Positivkontrolle am alten Stand); (b) danach gezielt per SQL: einige Zeilen tombstonen, attempts auf 1290, alte `reconcile`-Zeile `after_file_id>0, finished_at NULL`, offene `KIND_DELETE`-Zeilen in `oc_findling_queue` für vorhandene Dateien.
4. Update auf den Kandidaten, dann Zusicherungen: jede gesäte Datei per Suche auffindbar; keine Zeile `failed(repeatedly_stuck)` neu; Zahl `indexed` in den Poller-Zeilen nach dem Update höchstens Tombstones plus offene Fehl-Löschungen (lebende Zeilen mit passendem Etag nie); zweiter Abgleich: missing=0, stale=0, unchanged>0 je Mount; Ruhe-Tor-Zeilen belegen die Drosselung; alte Tabelle unverändert.

## 24-h-Dauerlauf (MESS-11)

### Vorhandene Werkzeuge
| Werkzeug | Zweck | Beleg |
|---|---|---|
| scripts/ops/rss_sampler.sh | anon/file/current/peak aus der cgroup je Container, CSV mit Präfix `findling-rss` | Kopfkommentar Z. 1-40 |
| scripts/ops/rss_digest.py | Summen je Zeitpunkt, Maximum, Phasen | Kopf Z. 1-25 |
| scripts/ops/cpu_sampler.sh, proc_anon_sampler.sh | CPU und anon je Prozess | Verzeichnis scripts/ops |
| scripts/ops/aws_box.sh, hetzner_box.sh | Messbox (m7g.large, 4 GB Deckel) | aws_box.sh Z. 1-30; nur nach Owner-Frage |
| Logzeilen | Poller `pass finished, ... indexed= ... unchanged=` (poller.py:1535), Runde `reconcile round ..., missing= ...` (reconcile.py:1273) | |

### Messgrößen und Schwellen-Vorschlag (vorab im Messbericht festlegen, Owner bestätigt)
| Größe | Quelle | Vorschlag Schwelle (ASSUMED) |
|---|---|---|
| Lösch-Aufträge je Runde ohne echte Löschung | Runde `missing=` | 0 in jeder Runde |
| Tombstones | `SELECT COUNT(*) FROM files WHERE deleted_at IS NOT NULL` vor/nach | Zuwachs = Zahl echter Löschungen im Lauf |
| indexed je Poller-Pass im Ruhezustand | `pass finished` | 0 außer echten Änderungen |
| unchanged je Mount und Runde | neue Zeile aus Muster E | > 0 für jeden der 10 Mounts in jeder Runde |
| Abrufvolumen | Netz-RX des Backend-Containers (cgroup/`/proc/<pid>/net/dev` im Container) | Ruhestunde unter wenigen MB je Runde (nur Metadaten-Seiten) |
| Schreibrate | cgroup io.stat wbytes des Backends, state.db-Größe | im Mittel nahe 0 (unter 10 KB/s), kein Anstieg der Dateigröße ohne Änderungen |
| RSS (anon) | rss_sampler.sh | Ende minus Wert 1 h nach Start unter 5 Prozent, keine monotone Steigung |
| doc-keys-Aufrufe je Runde | neue Zählerzeile | 0 im Ruhezustand |

- Kadenz: `FINDLING_RECONCILE_MIN_INTERVAL_HOURS=1` ergibt wegen der Stundenregel (reconcile.py:1236-1247) etwa alle 2 h eine Runde, also rund 12 Runden in 24 h; Standard 24 h ergäbe nur 1 bis 2 und belegt nichts.
- Positivkontrolle (Owner-Regel): dieselbe Instanz einige Stunden mit 1.7.1, Schleife sichtbar (missing>0, indexed hoch), dann 1.7.2.
- Echte Änderungen im Lauf einplanen (anlegen, ändern, löschen, wiederherstellen in einem Team Folder, Verschieben zwischen zwei Ordnern), sonst ist "nur bei echten Änderungen" nicht belegt.
- RSS-Wachstum beim Melder (1,5 auf 3,7 GB in 12 Tagen) ist nicht erklärt. Kandidaten: Dauerextraktion (Fragmentierung, Writer), `_ocr_handovers` (poller.py:719-729, wächst mit Dateien zwischen den Spuren). Risiko-Regel: im Dauerlauf mit 1.7.1-Positivkontrolle das Wachstum messen und belegen, dass es mit 1.7.2 verschwindet; sonst eigener Befund.
- Ort: lokal Docker Desktop (16 GB gesamt, am 02.12. ~6,9 GB frei, Docker Desktop gestoppt) nur seriell und ohne parallele Container; 24 h blockieren die Maschine für andere Docker-Arbeit. Alternative AWS-Box nach Owner-Frage (E-47-05). Ablage `docs/measurements/2026-12-dauerlauf-teamfolders/` mit Rohdaten und Bericht.

## Release-Ablauf (REL-09), Unterschiede zu 1.7.1

Vorbild Phase 46 (46-05 bis 46-12, Muster 45-12 bis 45-16): Version 1.7.2 an allen Lockstep-Stellen (php/appinfo/info.xml:131, backend/appinfo/info.xml:148 und image-tag :249, Links blob/v1.7.x, Kommentar "the tree carries" in deploy-harp.yml), FROM_TAGS um v1.7.1, CHANGELOG `## [1.7.2]` EN/DE/FR inhaltsgleich (test_changelog_translations.py), README-Faktencheck, Volltest DE/EN/FR (Playwright drei Breiten hell/dunkel, nur wenn sichtbare Texte sich ändern; sonst Volltest der Suche und Admin-Seite mit Team Folders), Umlaut-Audit, Audit Security/Bug/Performance, secure-phase vor dem Tag mit threats_open 0, `ci_head`/`audited_head`-Regel (46-CONTEXT D-46-19), Signatur-Probe, Tag, store-submit.yml, Store-API höchstens alle 10 Minuten.

Anders als 1.7.1:
- **Migration:** 46 hatte eine STOPP-Prüfung "keine Migration". 1.7.2 hat eine state.db-Migration (neue Tabelle) und, falls E-47-04 "beheben", eine PHP-Migration für scan stats. Die Upgrade-Strecke muss sie zeigen.
- **Testbuild beim Melder:** Muster 43-10 und rc-version-proof.yml: `1.7.2-rc.1` für Backend-Image und Companion-Archiv, Probe, dass 1.7.2 danach als Update erscheint. Der Melder nutzt "manual-install" des Backends; die Anleitung muss das Image-Tag nennen. Kommentar im Issue nur mit Owner-Freigabe (Ausnahme zur Dauerregel 29.10.).
- **Dauerlauf:** 24 h vor dem Store (MESS-11).

## Don't Hand-Roll

| Problem | Nicht bauen | Stattdessen | Warum |
|---|---|---|---|
| Existenzprüfung von Datei-IDs | neuer PHP-Endpunkt | `GET /reconcile/doc-keys` (`absent`) | vorhanden, ExApp-geschützt, getestet, banded, kein Pfad |
| Einmalige Datenkorrektur in state.db | Logik beim Start ohne Merker | Meta-Merker in Transaktion wie `_renew_refusal_streaks_once` | Zwei Verbindungen öffnen gleichzeitig |
| Lesezeichen-Umbau | ALTER/Umbau der Tabelle `reconcile` | neue Tabelle IF NOT EXISTS | Downgrade-Sicherheit |
| Release-Assets laden | eigenes curl-Skript | Muster scripts/ci/upgrade_from_release_assets.sh | gleiche URL-Form wie der Store |
| RSS messen | `docker stats` | scripts/ops/rss_sampler.sh | anon statt page cache (Kopfkommentar) |
| RC-Testbuild | eigener Ablauf | rc-version-proof.yml und Muster 43-10 | Versionsvergleich rc < Release belegt |

## Common Pitfalls

### P1: Testaufbau zeigt den Fehler nicht
Frisch angelegte Team Folders auf NC 33 bis 35 haben eigene Storages. Ohne den Root-Jail-Umbau ist jeder Test grün an 1.7.1. Wächter: SQL auf oc_mounts (10 Wurzeln, 1 Storage) und Rot-Lauf an v1.7.1 als Pflichtschritt.

### P2: Wurzelfilter verliert Löschungen
Siehe Muster A. Wächter: Testfall (5) mit Freigabe-Wurzel.

### P3: Neuextraktion trotz Fix
Offene Lösch-Aufträge aus 1.7.1 werden nach dem Update ausgeführt. Erwartung im Upgrade-Test als obere Grenze, nicht als 0 formulieren (oder E-47-02).

### P4: Lesezeichen verwaist bei gelöschtem Team Folder
Ein Paar (storage, root), das nicht mehr gelistet ist, aber `after_file_id > 0` hat, macht den Abgleich dauerhaft fällig (Fall F4, repo.py:816-827). drop_orphan je Paar, nur bei vollständiger Mount-Liste (`found.mounts` nicht leer und `not found.discarded`, reconcile.py:630).

### P5: Mount-Gruppierung aus unvollständiger Liste
Ist die Mount-Liste unvollständig (`discarded`), kann ein geteilter Storage wie ein einzelner aussehen und die Storage-SQL von 1.7.1 löst wieder Fremdlöschungen aus. Bei `discarded` für betroffene Storages keine Löschkandidaten erzeugen, oder die Gegenprobe immer verwenden, sobald ein Storage in irgendeiner Runde als geteilt galt (Discretion; Empfehlung: bei `discarded` keine Lösch-Aufträge, nur stale).

### P6: Workflow-Größe
deploy-harp.yml steht 3,4 KB unter der Grenze; neue Schritte in Skripte oder andere Datei.

### P7: Ausgaben und Logs
Neue Logzeilen nur Zähler und Storage-/Wurzel-IDs, nie Datei-IDs oder Pfade; doc-keys-Antworten enthalten Hashwerte, die nicht geloggt werden.

### P8: Overlapping Mounts
Externe Admin-Mounts mit Unterordnern derselben Quelle: SMB/SFTP/Local tragen die Wurzel in der Storage-ID (StorageService.php:239-255 mit Verweis auf files_external SMB.php:137-142 und SFTP.php:157-167, stable34), also eigene Storages. Geteilte Storages entstehen praktisch nur durch Root-Jail-Team-Folders und ggf. Objektspeicher als Primärspeicher; Muster C deckt Überlappung trotzdem ab.

## Code Examples

```sql
-- Kandidaten fehlend auf einem geteilten Storage (Muster A), Platzhalter für die gelisteten Wurzeln
SELECT file_id FROM files
 WHERE storage_id = ?
   AND (root_id = ? OR root_id NOT IN (SELECT value FROM json_each(?)))
   AND file_id > ?
   AND (? = 1 OR file_id <= ?)
   AND deleted_at IS NULL
 ORDER BY file_id;
```
(json_each wird in repo.py schon genutzt, `_LIVING_IN_STORAGES_SQL` Z. 541-543.)

```sql
-- Lesezeichen je Mount (Muster B)
CREATE TABLE IF NOT EXISTS reconcile_mounts (
    storage_id    INTEGER NOT NULL,
    root_id       INTEGER NOT NULL,
    after_file_id INTEGER NOT NULL DEFAULT 0,
    started_at    INTEGER,
    finished_at   INTEGER,
    PRIMARY KEY (storage_id, root_id)
) WITHOUT ROWID;

INSERT INTO reconcile_mounts (storage_id, root_id, after_file_id, started_at, finished_at)
VALUES (?, ?, ?, ?, ?)
ON CONFLICT(storage_id, root_id) DO UPDATE SET
    after_file_id = excluded.after_file_id,
    started_at    = CASE WHEN reconcile_mounts.after_file_id = 0
                         THEN excluded.started_at ELSE reconcile_mounts.started_at END,
    finished_at   = excluded.finished_at;
```

## Standard Stack

Keine neuen Pakete. Python 3.13 + uv (backend/uv.lock), pytest, ruff, pyright, vulture; PHP 8.2+ mit phpunit/psalm (vorhanden). Nextcloud-Fenster 33 bis 35, groupfolders 21/22/23.

## Package Legitimacy Audit

Keine neuen externen Pakete in dieser Phase. slopcheck nicht nötig. **Removed:** keine. **Flagged:** keine.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Docker Desktop (WSL2) | lokale Test-Nextcloud, Dauerlauf | installiert, gestoppt | Distribution docker-desktop v2 | CI oder AWS nach Owner-Frage |
| RAM | Docker lokal | 16 GB gesamt, ~6,9 GB frei am 02.12. | | seriell, nichts parallel |
| uv / Python 3.13 | pytest, Gates | laut Projekt vorhanden | | |
| gh CLI | Lesen von groupfolders-Quellen, CI-Läufe | ja | | |
| lokales Image | scripts/dev/compose.yaml | nextcloud:34.0.3-apache | NC 34 | Melder hat NC 35; für NC 35 Image-Tag anheben |

## Security Domain

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | nein (keine neue Route) | |
| V4 Access Control | ja | doc-keys-Route bleibt `#[ExAppRequired]` + `rejectForeignCaller` (ReconcileController.php:245-255, 491-518); Suche filtert weiter in PHP |
| V5 Input Validation | ja | Datei-IDs als positive Ganzzahlen, Bandgrenze 200 (fileIdList); neue SQL nur mit Platzhaltern |
| V7 Logging | ja | nur Zähler/Storage-/Wurzel-IDs (T-03-1205, T-36-17) |
| V8 Data Protection | ja | keine Inhalte nach außen; doc-keys liefert Hashwerte, kein Pfad |

| Pattern | STRIDE | Mitigation |
|---------|--------|-----------|
| Falsche Löschung durch unvollständige Antwort | Tampering/DoS | keine Löschung ohne `absent`; `None` beendet die Runde |
| Dauerschleife als Ressourcenerschöpfung | DoS | Fix, Wächter im Test, Dauerlauf |
| Migration verliert Lesezeichen | Integrity | Verlust kostet nur Wiederholung (Modulkommentar), Downgrade-Probe |
| Repair-Schritt (falls E-47-02) löscht falsche Queue-Zeilen | Tampering | nur KIND_DELETE mit Filecache-Zeile unter `__groupfolders/<id>/`, eigener Test, eigener Threat |
| Testbuild-Kommentar verrät Interna | Information Disclosure | Text vom Owner freigegeben, keine Pfade |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Root-Jail-Umbau per `initRootAndStorageForFolder($id, false, [])` plus `occ files:scan --all` liefert in oc_mounts 10 Wurzeln auf einem Storage | Testaufbau | Test zeigt den Fehler nicht; Wächter-SQL fängt das ab |
| A2 | Schwellen des Dauerlaufs (5 Prozent RSS, 10 KB/s, wenige MB je Runde) | 24-h-Dauerlauf | zu streng oder zu lasch; Owner legt vorab fest |
| A3 | Index `files_storage_root` kostet Sekunden bei 100k Zeilen | Migration | längerer erster Start; nur bei Bedarf |
| A4 | Geteilte Storages entstehen außer Root-Jail-Team-Folders praktisch nur bei Objektspeicher | Pitfalls P8 | weitere Fälle; Muster C deckt sie ab |
| A5 | RSS-Wachstum beim Melder kommt von der Schleife | 24-h-Dauerlauf | eigener Speicherfehler bleibt; Positivkontrolle klärt |

## Open Questions (Owner-Entscheide vor dem Planen; Stand nach 47-CONTEXT.md)

1. **E-47-01 Formulierung IDX-14:** **RESOLVED** (47-CONTEXT.md E-47-01: präzisiert wie empfohlen). Tombstones und schon ausgeführte Fehl-Löschungen brauchen eine einmalige Neuextraktion (Dokument ist aus dem Index). Präzisieren auf "lebende Zeilen mit passendem Etag werden nie neu extrahiert, Tombstones genau einmal, danach Ruhe"? Empfehlung: ja.
2. **E-47-02 Repair-Schritt für offene Fehl-Löschungen in oc_findling_queue:** **RESOLVED** (47-CONTEXT.md E-47-02: kein Repair-Schritt). bauen (weniger Neuextraktion beim Melder, mehr PHP-Fläche) oder nicht (Empfehlung: nicht bauen, einmalige Neuextraktion gedrosselt in Kauf nehmen; Melder hat ~3.900 Dokumente).
3. **E-47-03 Zweite Chance für failed(repeatedly_stuck) aus der Schleife:** **RESOLVED** (47-CONTEXT.md E-47-03: einmal erneut anbieten, nur geteilte Storages, Merker). einmal unter Merker erneut anbieten (alle repeatedly_stuck, nicht unterscheidbar welche aus #64) oder belassen bis zur nächsten Änderung. Empfehlung: einmalig erneut anbieten, nur auf Storages, die beim ersten 1.7.2-Abgleich als geteilt erkannt werden; Mechanik wie Catch-up D-31-02 (reconcile.py:919-922) braucht dafür das lokale Löschen der Verdikt-Zeile oder eine eigene Markierung.
4. **E-47-04 Nenner der Abdeckung (ScanStatsService je Storage):** **RESOLVED** (47-CONTEXT.md E-47-04: in 1.7.2 beheben; ergänzt durch E-47-10). in 1.7.2 mit PHP-Migration beheben oder als bekannten Anzeigefehler dokumentieren. Empfehlung: beheben, wenn klein (Spalte root_id in Schlüssel und Aufrufer in StorageCrawlJob), sonst 1.7.3; die Anzeige beim Melder ist heute sicher falsch.
5. **E-47-05 Ort des 24-h-Dauerlaufs:** **RESOLVED** (47-CONTEXT.md E-47-05: lokal; ergänzt durch E-47-08). lokal (Docker seriell, blockiert 24 h) oder AWS-Box (Owner-Frage nötig).
6. **E-47-06 Testbuild-Kommentar im Issue #64:** **Gated in 47-13** (eigener Owner-Entscheid dort). Ausnahme zur Dauerregel "Fix-Antworten erst nach Store-Release" ausdrücklich freigeben; Textentwurf vom Owner.
7. **E-47-07 Rückfrage an den Melder (über Owner):** **Gated in 47-13** (eigener Owner-Entscheid dort). Anteil Tombstones vs. offene Lösch-Aufträge und Zahl `failed(repeatedly_stuck)` (z. B. Ausgabe von `occ findling:index` / Diagnose) vor dem Testbuild, um E-47-02/03 zu entscheiden.

## Sources

### Primary (HIGH)
- Repo-Code: backend/src/findling/worker/reconcile.py, store/repo.py, store/schema.sql, nc/files.py, worker/poller.py, config.py; php/lib/Service/StorageService.php, ScanStatsService.php, DocKeyService.php, QueueService.php, ExclusionService.php; php/lib/Controller/ReconcileController.php; php/lib/Db/QueueMapper.php; php/lib/BackgroundJobs/*.php; php/lib/Listener/*.php; .github/actions/setup-test-nc/action.yml; .github/workflows/deploy-harp.yml, integration.yml, php.yml, rc-version-proof.yml; backend/tests/test_reconcile.py, test_workflow_size.py; scripts/ops, scripts/ci
- nextcloud/groupfolders Tags v21.0.0, v22.0.0, v23.0.2 (über `gh api`): lib/Folder/FolderManager.php, lib/Folder/FolderDefinition.php, lib/Mount/FolderStorageManager.php, lib/Mount/MountProvider.php, lib/Command/Create.php, appinfo/info.xml (NC-Fenster 33/34/35)
- nextcloud/server stable35: lib/private/Files/Cache/FileAccess.php, lib/private/Files/Mount/MountPoint.php, apps/files_sharing/lib/SharedMount.php, lib/private/Files/Config/UserMountCache.php
- .planning/phases/46-findling-1-7-1/46-CONTEXT.md, 46-0x-PLAN.md (Release-Muster)

### Secondary / Tertiary
- WebSearch ohne verwertbares Ergebnis zu groupfolders-Interna; alle Aussagen dazu stammen aus dem Quellcode.

## Metadata

**Confidence breakdown:**
- Ursache und Prüfliste: HIGH, jede Zeile am Code belegt
- Lösungsmuster: HIGH für A/B, MEDIUM für C (Route vorhanden und semantisch passend, Verhalten bei großen Kandidatenmengen nicht gemessen)
- Testaufbau Root-Jail: MEDIUM (Code belegt, praktisch zu verifizieren, A1)
- Dauerlauf-Schwellen: MEDIUM/ASSUMED
- Release-Ablauf: HIGH (Vorbild 46)

**Research date:** 2026-12-02
**Valid until:** 2027-01-02 (groupfolders/NC-Stände prüfen, falls NC 36 erscheint)
