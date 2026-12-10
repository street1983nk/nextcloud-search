# Abnahme 1.7.2

Stand: 2026-12-10, Plan 47-20. Muster 46-08 und 46-09.

Fall: 1
Tag-Kopf: 4010cbe07743ade7c91631e120915922c64eaf63

Begründung Fall 1: Das Datum von [1.7.2] steht in CHANGELOG.md (Z. 9), CHANGELOG.de.md (Z. 10) und CHANGELOG.fr.md (Z. 11) auf 2026-12-10 und ist gleich dem Tag des Tags (Entscheid Tag-Datum 47-17, bestätigt als Entscheid Tag-Datum 47-20). Keine neue Datumszeile, der Tag-Kopf ist der ci_head aus 47-AUDIT.md.

Läufe (alle headSha 4010cbe07743ade7c91631e120915922c64eaf63, success):

- 48360957477 Python gates (push)
- 48360956801 PHP and store metadata gates (push)
- 48360956872 HaRP deploy (push)
- 48360957697 Integration (push)
- 48360956979 Resilience (push)
- 48360956986 Multi-arch image (push)
- 48360956893 Security scans (push)
- 48360956865 OpenSSF Scorecard (push)
- 48360956862 Workflow security lint (push)
- 48368177688 Shared storage 64 (workflow_dispatch, eigens freigegeben, weil der paths-Filter beim Versionsschnitt nicht greift)
- 48425783335 Coverage end to end (workflow_dispatch, eigens freigegeben)

Elf Läufe, elfmal success. Kein Workflow fehlt.

audited_head: a0fce0753790d7b016dacc430fda0b598b556cae
ci_head: 4010cbe07743ade7c91631e120915922c64eaf63

Diff audited_head..Tag-Kopf, Code ohne .planning:

```
$ git diff --stat a0fce075 4010cbe0 -- . ':!.planning'
```

Leer. Seit dem Audit ist am Code nichts dazugekommen.

Diff Tag-Kopf..origin/main, Code ohne .planning:

```
$ git diff --stat 4010cbe0 152cde97 -- . ':!.planning'
```

Leer. Die sechs Belegcommits und die Freigabezeilen dieses Plans liegen ausschließlich unter .planning; der Code von origin/main ist byte-gleich zum Tag-Kopf.

rc-Branch nicht in der Historie:

```
$ git merge-base --is-ancestor rc/1.7.2-rc.1 4010cbe0
$ echo $?
1
```

Gültigkeit des Messberichts: Die Regel aus Abschnitt 9 verlangt einen neuen Lauf, sobald sich nach dem gemessenen Kandidaten etwas unter `backend/src/findling/worker`, `backend/src/findling/store`, `backend/src/findling/nc`, im Poller, unter `php/lib` oder an den Abhängigkeiten ändert. Geprüft gegen den gemessenen Kandidaten f40bb6d0:

```
$ git diff --stat f40bb6d0 4010cbe0 -- backend/src/findling/worker backend/src/findling/store \
    backend/src/findling/nc php/lib uv.lock php/composer.lock
```

Leer. Der Messbericht aus 47-15 gilt für den Tag-Kopf unverändert, ein neuer Lauf ist nicht nötig.

CI des Belege-Pushs (Kopf 152cde97, reine .planning-Änderung): Security scans 48501712980 success, OpenSSF Scorecard 48501712936 success. Die übrigen Workflows laufen dort nicht, weil ihr paths-Filter bei .planning nicht greift; für den Tag-Kopf sind sie oben belegt.

Kein Tag und kein Release:

```
$ git ls-remote --tags origin v1.7.2
```

Leer.

Bedingungen:

- status_47_11: passed (47-AUDIT.md)
- status_47_17: passed (47-AUDIT.md)
- status_47_18: passed (47-AUDIT.md)
- status_47_19: Task 1 passed, Task 2 abgenommen (Abnahme Volltest 47-19, Entscheid ja)
- Entscheid Melder-Tor 47-16: Owner-Freigabe
- Freigabe Version 47-16: ja (1.7.2 für findling und findling_backend)
- Freigabe Storetext 47-16: ja
- Freigabe Changelog 47-17: ja (je vier Punkte in EN, DE, FR)
- Entscheid Tag-Datum 47-17: 2026-12-10
- Freigabe README 47-17: ja
- Freigabe Push 47-18: ja
- Freigabe Dispatch shared-storage-64 47-18: ja
- Freigabe Rerun 48368177688 47-18: ja
- Freigabe Dispatch coverage-e2e 47-18: ja
- Entscheid Befund B-47-19-01 47-19: Behebung in 1.8.0
- Abnahme Volltest 47-19: ja
- Entscheid Tag-Datum 47-20: Fall 1
- Freigabe Push 47-20: ja (nur Belegdokumente unter .planning, Code von origin/main bleibt gleich Tag-Kopf)
- Entscheid Dispatch python-gates 47-20: entfällt, Fall 1

Offene Befunde an Findling selbst: keine. B-47-19-01 ist geklärt und per Owner-Entscheid auf 1.8.0 gelegt, B-47-19-02 stammt aus Nextclouds text-App.

## Signatur-Probe

Nach `Freigabe Signatur 47-20`: `gh workflow run release.yml --ref main -f create_release=false`, Lauf 48508539380, success. Der Dispatch lief auf `main`, weil `workflow_dispatch` einen Branch als Ref nimmt; der Code von origin/main ist byte-gleich zum Tag-Kopf (`git diff --quiet 4010cbe0 152cde97 -- . ':!.planning'` rc 0), die Probe prüft also genau die Bytes, die der Tag tragen wird.

Probe-headSha: 152cde97977038d45c3fbe104fa3396baaa8e3ee

- `appinfo/signature.json was written and is not empty` (Code-Signatur der Companion-App)
- `dist/findling.tar.gz is 811412 bytes, the store limit is 20971520`, Release-Signatur: `Verified OK`
- `dist/findling_backend.tar.gz is 53611 bytes, the store limit is 20971520`, Release-Signatur: `Verified OK`
- `dist/findling.tar.gz: carries appinfo/signature.json, as the integrity check of the instance requires`
- `dist/findling_backend.tar.gz: carries no code signature, which is correct for a container half`
- `php/appinfo/info.xml is 18490 bytes, the store limit is 524288`
- `backend/appinfo/info.xml is 35054 bytes, the store limit is 524288`
- Kein Release v1.7.2 (`gh release view v1.7.2` ohne Treffer), kein Tag v1.7.2 auf origin (`git ls-remote --tags origin v1.7.2` leer)

`create_release` stand auf dem Vorgabewert false. Der Schalter ist die Trennung zwischen Probe und Veröffentlichung: ein Release entsteht erst durch den Tag-Push in 47-22. Begründung im Kopf von release.yml als T-05-77.
