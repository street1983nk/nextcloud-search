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
