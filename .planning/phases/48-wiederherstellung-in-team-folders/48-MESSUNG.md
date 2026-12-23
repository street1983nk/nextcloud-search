# Phase 48: Messprotokoll F-1 (Plan 48-01)

Werkzeug: `scripts/ci/restore_probe.sh` (Runden signal, setup, base, waiting, verdict) auf der eigenen Wegwerf-Topologie `findling-p48` aus `scripts/dev/restore_probe_local.sh`. Ausgaben nur Zellnamen, Zahlen und Zeitpunkte. Alle Zeiten UTC; die Unix-Zeitpunkte stammen von der Uhr des Nextcloud-Containers, die Protokollzeitstempel aus `docker logs -t` des Backend-Containers (dieselbe Docker-VM).

## Aufbau

| Punkt | Wert |
|---|---|
| Nextcloud | 34.0.3 (Abbild `nextcloud:34.0.3-apache`, Digest `sha256:b97df9e0e1ee3c8c6cc009cb3f12ddce915d624d543b3bb93882025fe323a407`), SQLite, Container `findling-p48-nextcloud`, 127.0.0.1:18096 |
| Findling Backend | Abbild `ghcr.io/street1983nk/findling_backend:1.7.2`, Digest `sha256:b6c14588078ecc195902d360ea560bc7f6f62824139a46d01f8f9b3dda88c4e8`, Container `findling-p48-backend`, 127.0.0.1:18035, `FINDLING_EMBED_ENABLED=false`, Abgleich aus (quiet) |
| Findling PHP-Hälfte | Tag v1.7.2, Commit `4010cbe07743ade7c91631e120915922c64eaf63`, per `git archive` nach `custom_apps/findling` |
| Identitätsnachweis 1.7.2 | sha256 von `QueueMapper.php` im Container `44a3b57538c3f2b0477147c6e5e078d008b965f16fd6a295f4e5d3297b78fed6`, gleich `git show v1.7.2:php/lib/Db/QueueMapper.php`; `occ app:list` zeigt findling 1.7.2 und app_api 34.0.0; GET /diagnose des Backends antwortet (Urteile unten) |
| groupfolders | Release v22.0.8 (Tarball aus nextcloud-releases/groupfolders, sha256 `627c5f0f360c036d2c51ec5cec6a15b800b151338beba215e2ef76334832a01b`), nur der Hook, kein Ereignis |
| Freier Speicher vor dem Start | 6 459 072 KiB (Vorbedingung mindestens 4 194 304 KiB); nach dem Start der beiden Container 4 452 032 KiB |
| Zeiten | Aufbau 09:01:46 bis 09:02:39 UTC am 2026-12-23; Messlauf 09:35:58 bis 09:45:03 UTC |
| Docker | seriell, kein fremder Container lief (alle fremden im Zustand exited); Inventar der fremden Container, Volumes und Netze vor dem ersten Schritt festgehalten, Abgleich nach dem Abbau in Task 2 |

Hinweis zur Messhygiene: der erste Lauf (09:03 bis 09:34 UTC) endete in der Runde setup mit exit 3, weil der SQL-Helfer der Topologie unter PHP 8.5 Deprecation-Warnungen auf stdout druckte und damit jeden Zählerwert verfälschte; er hat nichts gemessen. Nach der Härtung des Helfers (Warnungen nach stderr, Deprecations aus) und der Härtung des Urteils gegen die Antwort „kein Urteil" von GET /diagnose lief der Lauf oben vollständig durch. Kein Urteil dieser Datei stammt aus dem abgebrochenen Lauf.

## F-1 im gewöhnlichen Papierkorb

Stand 1.7.2, groupfolders-Release (für den gewöhnlichen Papierkorb ohne Belang), `RESTORE_EXPECT=swallowed GF_STATE=release CELLS=home-file`. Runde signal: Hook `post_restore` in `lib/Trash/TrashBackend.php` Zeile 203, `new NodeRestoredEvent` nicht vorhanden, Version 22.0.8, wie für GF_STATE=release verlangt.

verdicts.tsv (Spalten: Runde, Zelle, kind vor dem Wiederherstellen, kind danach, Zeilen danach, Zeitpunkt gelöscht, Zeitpunkt wiederhergestellt, deletedAt, Urteil 1, Urteil 2):

| Runde | Zelle | kind vorher | kind nachher | Zeilen | gelöscht | wiederhergestellt | deletedAt | Urteil 1 | Urteil 2 |
|---|---|---|---|---|---|---|---|---|---|
| base | home-file | none | content | 1 | 1798018770 (09:39:30) | 1798018788 (09:39:48) | 0 | found | found |
| waiting | home-file | delete | delete | 1 | 1798018947 (09:42:27) | 1798018952 (09:42:32) | 1798018956 (09:42:36) | lost | lost |

- **Runde base (Kontrolle, D-13, geleerte Warteschlange):** nach dem Löschen war die Lösch-Zeile abgearbeitet und der Grabstein stand (deletedAt 1798018777, 0 Treffer). Das Wiederherstellen erzeugte eine Zeile `content`; nach deren Abarbeitung war die Datei wieder `indexed`, deletedAt 0, genau 1 Treffer, zweimal mit 131 s Abstand (Urteile 09:40:09 und 09:42:20 UTC). Der Weg selbst funktioniert also.
- **Runde waiting (F-1):** Backend angehalten, gelöscht; die Zeile stand als `delete` in `oc_findling_queue`. Wiederhergestellt; die Zeile blieb `delete`, genau 1 Zeile: der wartende Lösch-Auftrag hat die Wiederherstellung verschluckt (KIND_RANK, „delete absorbs everything"). Backend gestartet; der Worker arbeitete die Zeile als Löschung ab und schrieb den Grabstein NACH dem Wiederherstellen (deletedAt 1798018956 = 09:42:36, Wiederherstellung 09:42:32). Beide Urteile lost (09:42:50 und 09:45:01 UTC, Abstand 131 s), 0 Treffer. **F-1 trägt im gewöhnlichen Papierkorb.**
- Zwischen den Marken der Runden stand kein `reconcile round walked` im Protokoll (Zählung 0): kein Abgleich hat mitgespielt.
- Gegenprobe der Auswertung (D-13): dieselben Urteile gegen `RESTORE_EXPECT=fixed` enden mit Exitcode 1 und nennen genau `deviation: waiting home-file expected=found measured=lost`.
- Ein Lauf ohne `RESTORE_EXPECT` endet mit Exitcode 2 (geprüft).

Zeilen `pass finished` aus `docker logs -t` des Backends (Auszug der Messfenster):

```
2026-12-23T09:39:37.942649053Z pass finished, claimed=1 indexed=0 ... committed=1   (Runde base: Löschung abgearbeitet)
2026-12-23T09:39:53.231253218Z pass finished, claimed=1 indexed=1 ... committed=1   (Runde base: content nach dem Wiederherstellen extrahiert)
2026-12-23T09:42:36.659310825Z pass finished, claimed=1 indexed=0 ... committed=1   (Runde waiting: die wartende delete-Zeile gewinnt, Grabstein)
```

## F-1 im Team Folder

Frischer Aufbau (down, dann up) mit groupfolders am Commit `df8b7e9a31004c808d35388ac8b1ba7a9dd3ede3` (Zweigkopf stable34 vom 21.12.2026, sendet das Ereignis). `RESTORE_EXPECT=swallowed GF_STATE=event CELLS="home-file team-file"`, Aufbau 10:07:00 bis 10:07:59 UTC, Messlauf bis 10:21:01 UTC am 2026-12-23. Freier Speicher vor dem Start 4 898 852 KiB, nach dem Start 4 209 460 KiB. Abbilder und QueueMapper-Nachweis wie im Aufbau oben (gleiche Digests, gleicher sha256). Runde signal: Hook Zeile 229, `new NodeRestoredEvent` Zeile 246, Version 22.0.8, wie für GF_STATE=event verlangt.

verdicts.tsv (Spalten wie oben):

| Runde | Zelle | kind vorher | kind nachher | Zeilen | gelöscht | wiederhergestellt | deletedAt | Urteil 1 | Urteil 2 |
|---|---|---|---|---|---|---|---|---|---|
| base | home-file | none | content | 1 | 1798020911 (10:15:11) | 1798020936 (10:15:36) | 0 | found | found |
| base | team-file | none | content | 1 | 1798020912 | 1798020938 (10:15:38) | 0 | found | found |
| waiting | home-file | delete | delete | 1 | 1798021100 | 1798021104 (10:18:24) | 1798021111 (10:18:31) | lost | lost |
| waiting | team-file | delete | delete | 1 | 1798021101 | 1798021107 (10:18:27) | 1798021111 (10:18:31) | lost | lost |

- **base team-file (Kontrolle, D-13):** das Ereignis kommt an: nach dem Wiederherstellen stand eine Zeile `content`, der Worker extrahierte (`pass finished` 10:15:40, claimed=2 indexed=2), beide Mitglieder je genau 1 Treffer, deletedAt 0, zweimal mit 131 s Abstand. Der Weg mit dem Zweigkopf funktioniert also von Ende zu Ende.
- **waiting team-file (F-1, D-06, D-10):** Backend angehalten, gelöscht (Zeile `delete`), wiederhergestellt; die Zeile blieb `delete` (genau 1 Zeile): die wartende Lösch-Zeile verschluckte auch das angekommene Ereignis. Nach dem Start arbeitete der Worker sie als Löschung ab (`pass finished` 10:18:31, claimed=2 indexed=0) und schrieb den Grabstein NACH dem Wiederherstellen (deletedAt 10:18:31, Wiederherstellung 10:18:27). Beide Urteile lost, 0 Treffer bei beiden Mitgliedern. **F-1 trägt im Team Folder mit Ereignis.** Nur dieser Lauf zählt als Beleg für F-1 im Team Folder; der Lauf mit 22.0.8 unten zählt nicht, weil dort kein Ereignis ankommt.
- Kein `reconcile round walked` zwischen den Marken; Gegenprobe: dieselben Urteile gegen `RESTORE_EXPECT=fixed` enden mit Exitcode 1 und nennen genau `waiting home-file` und `waiting team-file`.

## Grenze mit dem veröffentlichten groupfolders

Frischer Aufbau mit groupfolders Release v22.0.8 (nur der Hook). `RESTORE_EXPECT=swallowed GF_STATE=release CELLS="home-file team-file"`, Aufbau 09:50:14 bis 09:51:12 UTC, Messlauf bis 10:06:20 UTC. Freier Speicher vor dem Start 6 347 612 KiB, nach dem Start 4 542 672 KiB.

verdicts.tsv:

| Runde | Zelle | kind vorher | kind nachher | Zeilen | gelöscht | wiederhergestellt | deletedAt | Urteil 1 | Urteil 2 |
|---|---|---|---|---|---|---|---|---|---|
| base | home-file | none | content | 1 | 1798019917 (09:58:37) | 1798019931 (09:58:51) | 0 | found | found |
| base | team-file | none | none | 0 | 1798019917 | 1798019934 (09:58:54) | 1798019920 (09:58:40) | lost | lost |
| waiting | home-file | delete | delete | 1 | 1798020219 | 1798020223 | 1798020229 (10:03:49) | lost | lost |
| waiting | team-file | delete | delete | 1 | 1798020220 | 1798020226 | 1798020229 (10:03:49) | lost | lost |

- **base team-file (D-04, Ist-Zustand):** nach dem Wiederherstellen entstand KEINE Zeile (Zeilen danach 0); das ist der Beleg, dass mit 22.0.8 kein Ereignis ankommt. Der Grabstein stammt vom Löschen (09:58:40, vor dem Wiederherstellen 09:58:54) und bleibt; beide Mitglieder 0 Treffer, zweimal. Die Datei bleibt auch bei geleerter Warteschlange bis zum nächtlichen Abgleich verloren; das ist die dokumentierte Grenze aus D-04.
- base home-file found (Positivkontrolle im selben Lauf), waiting in beiden Zellen lost mit delete/delete und Grabstein nach dem Wiederherstellen.
- Gegenprobe: dieselben Urteile gegen `RESTORE_EXPECT=fixed` enden mit Exitcode 1 und nennen genau `waiting home-file` (base team-file bleibt mit dem Release auch am Kandidaten lost und weicht darum nicht ab).

## Signale je Version

Ohne Findling nachvollziehbar (D-14): Fundstellen von `'post_restore'` (Hook) und `new NodeRestoredEvent(` in `lib/Trash/TrashBackend.php` des bezogenen Standes, Version aus `appinfo/info.xml`, Abrufzeit UTC am 2026-12-23. Tarballs aus `nextcloud-releases/groupfolders`, Commits aus `nextcloud/groupfolders` per `git fetch --depth 1` mit Abgleich von FETCH_HEAD.

| Stand | Version | Kennung | Hook (Zeile) | Ereignis (Zeile) | Abrufzeit |
|---|---|---|---|---|---|
| Tarball v21.0.17 | 21.0.17 | sha256 `195d5740e36dc9639252ecf4f92d6cf01eeab54e7e050c975fb72918007ad170` | 202 | keines | 09:02:07 |
| Tarball v22.0.8 | 22.0.8 | sha256 `627c5f0f360c036d2c51ec5cec6a15b800b151338beba215e2ef76334832a01b` | 203 | keines | 09:02:09 |
| Tarball v23.0.3 | 23.0.3 | sha256 `51311ad40b97d7c12495b865a5e2da7c83d690ecb1cceaa0cd0633be43c076e3` | 203 | keines | 09:02:10 |
| Commit stable33 | 21.0.17 | `ee4447ac20f78ed572fd37e0856129f5648783f5` | 228 | 245 | 09:02:28 |
| Commit stable34 | 22.0.8 | `df8b7e9a31004c808d35388ac8b1ba7a9dd3ede3` | 229 | 246 | 09:02:30 |
| Commit stable35 | 23.0.3 | `ae94cacc8ca51f97d7d264a8372981aefbfbbab4` | 229 | 246 | 09:02:31 |

Die installierte Probe bestätigt dieselben Signale in der Runde signal (Release: Hook 203, kein Ereignis; Commit stable34: Hook 229, Ereignis 246).

**A-03 (belegt):** groupfolders lässt sich vom Zweigkopf-Commit ohne gebautes Frontend aktivieren; `occ app:enable -f groupfolders` gelang am Stand df8b7e9a, und die Strecke (occ, WebDAV, Suche) lief vollständig durch, ein npm-Bau war nicht nötig.
**A-04 (belegt):** die drei Release-Stände 21.0.17, 22.0.8 und 23.0.3 liegen als `groupfolders-vX.Y.Z.tar.gz` unter `nextcloud-releases/groupfolders`; die sha256-Werte stehen in der Tabelle und sind die Werte, die 48-04 festnagelt.

## Ausgangszustand

D-20: Docker lief seriell; vor jedem Aufbau stand die Speicherprobe auf mindestens 4 194 304 KiB frei (gemessen 6 459 072, 6 347 612 und 4 898 852 KiB vor den drei Aufbauten; nach dem letzten Abbau 4 523 084 KiB). Angelegt und entfernt wurden nur Dinge mit dem Namen findling-p48 (Netz `findling-p48`, Container `findling-p48-nextcloud`, `findling-p48-backend`, `findling-p48-query`, Volumes `findling-p48-nc`, `findling-p48-state`). Die sortierte Liste aller fremden Container (Name, Startzeit, Zustand), Volumes und Netze wurde vor dem ersten Schritt (09:00 UTC, 87 Zeilen, alle fremden Container exited) und nach dem letzten Abbau (10:21:45 UTC) erhoben; `diff` zeigt keine Zeile Unterschied, und `docker ps -a`, `docker volume ls` und `docker network ls` zeigen keinen findling-p48-Rest.
