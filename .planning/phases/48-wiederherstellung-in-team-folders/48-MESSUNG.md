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
