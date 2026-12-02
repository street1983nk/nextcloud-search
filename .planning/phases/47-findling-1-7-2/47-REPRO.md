# Phase 47: lokale Reproduktion von #64 (Plan 47-05, PRUEF-07)

Derselbe Treiber wie in CI: `scripts/ci/shared_storage_64.sh` (Stand HEAD), mit den Umgebungs-Haken aus 47-04 auf eine lokale Docker-Nextcloud gelenkt. Beide App-Hälften laufen am Tag v1.7.1 (Worktree im Scratchpad, siehe Abschnitt Umgebung), genau wie der CI-Workflow sie mit `findling_ref=v1.7.1` aus `findling-src` holt.

Ordnerkürzel: T01 bis T10 im Root-Jail, K11 als Kontrolle mit eigenem Storage. Zahlen, Storage- und Wurzel-IDs nur; keine Dateinamen außer den Testdateien `doc-<n>.txt` ohne echten Inhalt.

## A1

Annahme A1 der Recherche: Team Folders, die per `initRootAndStorageForFolder($id, false, [])` in den Root-Jail gelegt werden, hängen alle am Storage des Datenverzeichnisses, und `oc_mounts` führt sie als einen Storage mit vielen Wurzeln. Belegt am 02.12.2026 auf Nextcloud 34.0.3 mit groupfolders 22.0.7 (aus dem Store).

Lauf `EXPECT=loop PHASES="setup guard"`, Ausgabe wörtlich (Datei `setup-guard-47-05-1.txt`, exit=0):

```
--- phase setup (EXPECT=loop) ---
setup: 11 folders, T01 to T10 in the root jail on storage 1, K11 on storage 15
--- phase guard (EXPECT=loop) ---
guard: oc_mounts, Team Folder roots per storage:
  storage|roots 1|10
  storage|roots 15|1
guard: storage 1 carries 10 Team Folder roots, storage 15 carries 1, GET /mounts lists 10 mounts of storage 1
shared storage 64: phases 'setup guard' passed with EXPECT=loop
exit=0
```

Erneuter Wächterlauf `EXPECT=loop PHASES=guard` (Plan-Verify, Datei `guard-47-05.txt`): dieselben vier Zeilen, `exit=0`.

Gegenprobe außerhalb des Treibers (Datei `a1-evidence-47-05.txt`, exit=0), mit eigenem SQL statt des Wächter-SQL:

| Prüfung | Ergebnis |
|---|---|
| `oc_storages` numeric_id 1 | `local::/var/www/html/data/` (Storage des Datenverzeichnisses) |
| `oc_storages` 5 bis 15 | je ein getrennter Storage `__groupfolders/<id>/`, angelegt von groupfolders 22 beim Erzeugen; 5 bis 14 haben nach dem Umbau keine Zeile in `oc_mounts` mehr |
| `oc_group_folders` T01 bis T10 | storage_id 1, je eigene root_id (131 bis 141 ohne 136), options `{"separate-storage":false}` |
| `oc_group_folders` K11 | storage_id 15, root_id 129, options `{"separate-storage":true}` |
| Wurzelpfade in `oc_filecache` | T01 bis T10: `__groupfolders/1` bis `__groupfolders/10` auf Storage 1; K11: `files` auf Storage 15 |
| `oc_mounts` je Mitglied (2 Nutzer) | 10 Zeilen mit storage_id 1 und 10 verschiedenen root_id, 1 Zeile mit storage_id 15 |
| Unterordner der Wurzel T01 | 0 (die leeren Verzeichnisse files, trash, versions des getrennten Layouts sind weg) |
| GET `/ocs/v2.php/apps/findling/mounts`, gruppiert | `{"storageId":1,"mounts":10,"roots":10}`, `{"storageId":15,"mounts":1,"roots":1}`, dazu die drei Home-Storages 2, 3, 4 mit je 1 |

Damit ist A1 praktisch belegt: genau ein Storage mit 10 Team-Folder-Wurzeln (Storage 1), ein Kontroll-Storage mit 1 Wurzel (Storage 15), und die Companion-Route liefert dem Backend 10 Einträge desselben Storage mit 10 verschiedenen rootId. Der in 47-04 offene Punkt "Root-Jail-Umbau im CLI-Prozess" ist erprobt: der Umbau lief im CLI-Prozess ohne Nutzerkontext ohne Fehler, beim ersten Versuch.

**Befund und Korrektur (Format von `groupfolders:list --output=json`):** groupfolders 22.0.7 gibt eine Liste aus, der Mountpunkt steht unter `mountPoint` (Schlüssel eines echten Eintrags: acl, acl_default_no_permission, groups, groups_list, id, manage, mountPoint, options, quota, rootId, size, storageId; Datei `gf-list-47-05.json`). Der Treiber fragte nur nach `mount_point`. Im ersten Lauf fiel das nicht auf, weil die Liste leer war; ein zweiter Setup-Lauf hätte jeden Ordner neu angelegt (21 Ordner, der Wächter wäre rot gewesen, aber aus dem falschen Grund). Korrektur: der Filter steht als `FOLDER_ID_JQ` im Kopf der Setup-Phase und fragt `mountPoint` oder `mount_point`. Gate-Test `test_the_setup_finds_existing_folders_in_the_list_of_groupfolders` mit den echten Einträgen: rot gegen das alte Skript (exit=1), grün danach (26 passed, exit=0); Positivkontrolle im Test: der alte Filter findet in der Liste von groupfolders 22 nichts. Auf der lokalen Liste liefert der neue Filter für T01, T10, K11 die IDs 1, 10, 11.

**Gegenprobe des Wächters am echten Aufbau** (nach dem Rot-Nachweis unten, Datei `guard-negative-47-05.txt`): ein zwölfter Ordner X12 in den Root-Jail auf Storage 1 gelegt, der Gruppe zugeordnet, `files:scan --all` und PROPFIND je Mitglied; derselbe Wächterlauf zeigt `storage|roots 1|11` und `15|1` und endet mit `::error::guard: oc_mounts does not show one storage with 10 Team Folder roots and one with 1 ...` und exit=1. Der Wächter ist also nicht nur gegen Stubs (Gate-Test), sondern auch gegen eine echte falsche Instanz rot.

## EXPECT=loop an 1.7.1

Lauf `EXPECT=loop PHASES="upload reconcile evaluate"` auf derselben Instanz, beide Hälften v1.7.1 (Datei `loop-run-47-05-3.txt`, Start 12:12:06 UTC, Ende 12:17:23 UTC, exit=0), danach `PHASES="reconcile evaluate"` ein zweites Mal als Runden 3 und 4 (Datei `loop-run-47-05-4.txt`, 12:18:06 bis 12:20:23 UTC, exit=0) und die Plan-Verifikation `PHASES=evaluate` (Datei `loop-47-05.txt`, exit=0).

Ausgabe der Auswertung, wörtlich (`loop-run-47-05-3.txt`, gleichlautend in `loop-run-47-05-4.txt` und `loop-47-05.txt`):

```
evaluate (EXPECT=loop):
  delete jobs seen for living files of the shared storage: 30
  tombstones seen on living files of the shared storage:   30
  delete jobs seen for living files of K11:                0
  tombstones seen on living files of K11:                  0
  round 1: missing=270 indexed=0 (sums of the round and pass lines)
  round 2: missing=0 indexed=30 (sums of the round and pass lines)
evaluate: the defect of #64 is shown (30 delete jobs, 30 tombstones on living files)
shared storage 64: phases 'upload reconcile evaluate' passed with EXPECT=loop
exit=0
```

Zeilen des Backends je Runde (Datei `loop-rounds-47-05.txt`, Poller-Zeilen mit claimed=0 weggelassen):

| Runde | Start (Backend, UTC) | Zeile `reconcile round` | Zeile `pass finished` |
|---|---|---|---|
| 1 | 12:15:07 | `walked, mounts=14 slices=14 seen=181 stale=0 missing=270 given_up=0` | `claimed=30 indexed=0 ... committed=30` |
| 2 | 12:16:03 | `walked, mounts=14 slices=14 seen=181 stale=30 missing=0 given_up=0` | `claimed=30 indexed=30 ... committed=30` |
| 3 | 12:18:08 | `walked, mounts=14 slices=14 seen=181 stale=0 missing=270 given_up=0` | `claimed=30 indexed=0 ... committed=30` |
| 4 | 12:19:04 | `walked, mounts=14 slices=14 seen=181 stale=30 missing=0 given_up=0` | `claimed=30 indexed=30 ... committed=30` |

mounts=14: T01 bis T10, K11 und die drei Home-Storages (admin, Mitglied a, Mitglied b); seen=181 enthält die Skeleton-Dateien der drei Homes.

Zahlen:

- **Dateien je Ordner:** 3 (T01 bis T10 und K11, zusammen 33); vor der ersten Runde alle 33 `indexed` ohne Tombstone (Phase upload wartet genau darauf, `upload: 33 of 33 files indexed`).
- **Lösch-Aufträge für lebende Dateien fremder Ordner je Runde:** Runde 1 und 3: missing=270, das sind 10 Mounts mal 27 Dateien der jeweils neun anderen Ordner auf Storage 1; daraus 30 verschiedene Lösch-Aufträge (jede der 30 Dateien auf Storage 1, auch die des eigenen Ordners, weil jeder der neun anderen Mounts sie als fehlend meldet); der Poller führt sie aus (`claimed=30 indexed=0 committed=30`). Runde 2 und 4: missing=0, kein Lösch-Auftrag.
- **Tombstones:** vor Runde 1: 0 von 33. Nach Runde 1 (Stichproben des Treibers): 30 von 30 Dateien auf Storage 1, 0 von 3 auf K11. Nach Runde 2: 0 von 33, alle wieder `indexed` (Datei `tombs-after-round2-47-05.txt`, 11 Zeilen `3 <Ordner> indexed deletedAt=0`). Nach Runde 3 erneut 30.
- **Neuindexierung:** Runde 2 und 4: stale=30, `pass finished ... indexed=30`; jede Datei auf Storage 1 wird neu extrahiert.
- **Dauer bis zur Schleife:** die erste fällige Runde löscht, die nächste fällige Runde indexiert neu, die übernächste löscht wieder (Runde 3 gleicht Runde 1 Zeile für Zeile). Hier sind die Runden künstlich fällig gemacht (finished_at um 3 h gealtert); beim Melder wiederholt sich dasselbe Paar bei jeder fälligen Runde, also mit dem Takt von `FINDLING_RECONCILE_MIN_INTERVAL_HOURS`.
- **Kontrolle K11 (eigener Storage, im selben Lauf):** in allen vier Runden 0 Lösch-Aufträge und 0 Tombstones; die drei Dateien bleiben `indexed`. Derselbe Code ohne geteilten Storage zeigt den Fehler also nicht.

**Ursache.** Der Abgleich läuft je Mount (`storage_id`, `root_id`), vergleicht aber gegen alle Zeilen des Storage: `Reconcile._missing_of` (reconcile.py:1007-1013 in v1.7.1) fragt `store.gone_in_range(mount.storage_id, after, upto, final=..., present=...)`, und dessen SQL (`_GONE_IN_RANGE_SQL`, repo.py:765-772 in v1.7.1) filtert nur auf `storage_id`, Bereich und `deleted_at IS NULL`, nicht auf `root_id`. Die Seite eines Team Folders trägt nur dessen eigene Dateien, also gilt jede Datei der neun anderen Team Folders desselben Storage als fehlend und bekommt einen Lösch-Auftrag (missing=270 bei 10 Mounts). Der Poller setzt den Tombstone; in der nächsten Runde liefert die Seite des eigenen Mounts die Datei wieder, sie ist stale, wird neu extrahiert und der Tombstone fällt, worauf die folgende Runde sie wieder löscht. Das Lesezeichen je Storage (Tabelle `reconcile`, Schlüssel `storage_id`) kommt hinzu: alle zehn Mounts teilen sich einen Cursor (in diesem Aufbau mit 3 Dateien je Ordner bleibt jeder Mount in einer Seite, die Verschiebung wirkt hier nicht sichtbar; die Zahlen oben entstehen allein aus dem fehlenden Wurzelfilter).

## Harness lokal (Wege und Befunde)

Die Haken aus 47-04 reichen; zusätzlich nötig waren nur Hilfen im Scratchpad, nicht im Repo:

- `NCSQL`: kleines PHP-Skript im Container (PDO SQLite, nur lesend geöffnet, Ausgabe wie die sqlite3-Shell mit `|`), weil das Nextcloud-Image kein sqlite3 hat; Schreibversuch scheitert mit `attempt to write a readonly database`.
- `STATEDB`: Python-Datei mit dem gelockten Interpreter des Haupt-Checkouts (`mode=rw`, legt nie eine Datei an).
- `BACKEND_CTL`: startet das Backend aus den v1.7.1-Quellen (PYTHONPATH vor der editierbaren Installation, Importpfad belegt), stoppt es über die PID des Listeners auf Port 10035. Erster Fehlgriff: die Statusspalte von netstat ist lokalisiert (`ABHÖREN`), der Stopp fand nichts und der Neustart scheiterte mit WinError 10048, während der alte Prozess weiter auf den Heartbeat antwortete; jetzt wird der Listener an der Gegenadresse `0.0.0.0:0` erkannt.
- Die Wortliste `de-full.txt` samt Digest kommt aus `.dev/storage/dict` (das Image baut sie aus `/usr/share/dict/ngerman`, das es unter Windows nicht gibt; ohne sie endete jeder Indexlauf mit `FileNotFoundError`). Ihr Digest wird beim Laden geprüft.
- Bilder der Skeleton-Dateien scheitern lokal an der fehlenden Tesseract-Installation (`failed`), nur in den Homes, nicht auf Storage 1 oder 15; sie sind vor dem ersten Testupload abgearbeitet.

**Korrektur am Treiber (Task 2):** `run_crawl` rief `${OCC}` ohne `MSYS_NO_PATHCONV=1`. Unter Git-Bash wird dann `-w /var/www/html` zu einem Windows-Pfad umgeschrieben, `docker exec` scheitert ("Cwd must be an absolute path"), und das `|| true` des Aufrufs verschluckt es; der Crawl wäre nie gelaufen. `occ()` und die übrigen Aufrufe setzen die Variable schon; auf Linux (CI) wirkt sie nicht.

## Umgebung

| Punkt | Wert |
|---|---|
| Nextcloud | 34.0.3 (Image `nextcloud:34.0.3-apache`, SQLite, PHP 8.5.9 im Image) |
| groupfolders | 22.0.7 aus dem Store (`occ app:install groupfolders`) |
| AppAPI | 34.0.0 |
| Findling PHP-Hälfte | 1.7.1, Tag v1.7.1 (a3c94c16), eingehängt aus einem Worktree im Scratchpad |
| Findling Backend | 1.7.1, Quellen desselben Worktrees, Prozess auf dem Windows-Host (Python 3.13 der gelockten Umgebung, uv.lock seit v1.7.1 unverändert), angemeldet über `scripts/dev/register-exapp.sh` (Daemon manual_install), `FINDLING_EMBED_ENABLED=false` |
| Treiber | `scripts/ci/shared_storage_64.sh` am Stand dieses Plans (HEAD), wie in CI aus `findling-harness` |
| Stack | eigenes Compose-Projekt `findling-ss64` aus `scripts/dev/compose.yaml` des Worktrees, Containername per Override `findling-ss64-nextcloud` (ein alter, gestoppter `findling-nextcloud` des Owners blieb unberührt), frisches Volume |
| Warum v1.7.1 statt HEAD | Der Plan nahm an, der Backend-Code am HEAD sei gleich v1.7.1. Das stimmt seit 47-02 nicht mehr: `reconcile.py` liest das Lesezeichen je (storage_id, root_id) aus `reconcile_mounts`, `repo.py` hat den Wurzelfilter (noch unverdrahtet). Damit der Rot-Nachweis den ausgelieferten Stand zeigt, liefen beide Hälften am Tag v1.7.1, so wie der Workflow sie mit `findling_ref=v1.7.1` holt. |

Docker-Fenster (B4, E-47-08), seriell, kein anderer Container lief:

| Zeitpunkt (UTC) | freier Speicher |
|---|---|
| 11:57:46, vor dem Start von Docker Desktop | 7 661 220 KiB |
| 12:01:39 bis 12:02:25, Stack frisch gestartet | 1 038 740 bis 1 475 496 KiB (vmmemWSL 5 386 MB, der Container selbst 283 MiB); Arbeit angehalten |
| 12:03:25, nach `echo 3 > /proc/sys/vm/drop_caches` in der WSL-VM docker-desktop | 4 173 632 KiB (vmmemWSL 1 662 MB); erst danach weitergearbeitet |
| 12:09 bis 12:21, während der Läufe (alle 30 s, 24 Messungen) | mindestens 4 766 204 KiB, kein Abfall unter 1,5 GiB |
| 12:22:19 `docker compose down -v` (Projekt findling-ss64), 12:22:33 nach `docker desktop stop` | 6 437 476 KiB |
| 12:22:38 | 6 438 004 KiB |

Ende: 12:22:33 UTC, `docker ps` danach ohne Verbindung zum Daemon (Docker Desktop beendet). Der v1.7.1-Worktree ist danach mit `git worktree remove` entfernt.
