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

## Vorprüfung Tag

Stand 2026-12-10, Plan 47-22 Task 1. Tag-Kopf K = 4010cbe07743ade7c91631e120915922c64eaf63, origin/main = 152cde97.

| Prüfung | Ergebnis |
|---|---|
| Code von origin/main gleich K | ja, `git diff --quiet 4010cbe0 152cde97 -- . ':!.planning'` rc 0 |
| Workflows an K | elf Läufe, elfmal success (`scripts/ci/head_green.sh` mit vollem Hash) |
| Signatur-Probe | Lauf 48508539380 success auf 152cde97, Code gleich K |
| threats_open | 0 (47-SECURITY.md, `status: verified`) |
| Melder-Tor 47-16 | entschieden, eine Zeile `Entscheid Melder-Tor 47-16` |
| Tag v1.7.2 auf origin | nicht vorhanden (`git ls-remote --tags origin v1.7.2` leer) |
| Release v1.7.2 | nicht vorhanden |
| Datum von [1.7.2] | 2026-12-10, gleich dem heutigen Tag |
| Versionen an K | `php/appinfo/info.xml` 1.7.2, `backend/appinfo/info.xml` 1.7.2, `<image-tag>` 1.7.2 |
| blob/v1.7.2-Pfade | sechs verschiedene, alle mit `git cat-file -e K:<pfad>` vorhanden: README.md, README.en.md, README.fr.md und die drei Fassungen von docs/migrate-from-fulltextsearch |
| rc-Branch in der Historie von K | nein, merge-base Exit 1 |

Befehlsfertig:

```
git tag -a v1.7.2 -m "Findling 1.7.2" 4010cbe07743ade7c91631e120915922c64eaf63
git push origin v1.7.2
```

Der Tag-Push löst `release.yml` über seinen Tag-Trigger aus. Dieser Lauf baut und signiert erneut und legt diesmal das Release an.

## Tag

Nach `Freigabe Tag 47-22`:

```
git tag -a v1.7.2 -m "Findling 1.7.2" 4010cbe07743ade7c91631e120915922c64eaf63
git push origin v1.7.2
```

Tag-Objekt 34b32aee5777327538c86b46cc9f3e9eb6594d58, annotiert, `git rev-list -n 1 v1.7.2` ergibt 4010cbe07743ade7c91631e120915922c64eaf63, also genau den Tag-Kopf dieses Dokuments.

## Release-Lauf

Lauf 48516204731, `Release archives for the app store`, success, headSha 4010cbe0, event push. Dieser Lauf kam über den Tag-Trigger und hat deshalb das Release angelegt, anders als die Probe aus 47-20 mit `create_release=false`.

- `appinfo/signature.json was written and is not empty` (Code-Signatur der Companion)
- `dist/findling.tar.gz is 812400 bytes, the store limit is 20971520`, Release-Signatur: `Verified OK`
- `dist/findling_backend.tar.gz is 53892 bytes, the store limit is 20971520`, Release-Signatur: `Verified OK`
- `dist/findling.tar.gz: carries appinfo/signature.json, as the integrity check of the instance requires`
- `dist/findling_backend.tar.gz: carries no code signature, which is correct for a container half`

Die Größen liegen knapp über denen der Probe (811 412 und 53 611 Byte). Die Archive werden je Lauf neu gepackt und tragen die jeweils frische Signatur, die Zeitstempel unterscheiden sich; beide Signaturen prüfen mit `Verified OK`, und beide liegen weit unter dem Store-Limit.

Release v1.7.2: `isImmutable` true, kein Draft, kein Prerelease. Neun Assets: beide Archive, beide `.sig`, das Quellarchiv und die vier gebündelten Abhängigkeiten (libde265, libheif, pillow_heif, x265).

Image `ghcr.io/street1983nk/findling_backend:1.7.2`, Lauf 48516204740 `Multi-arch image` success:

```
MediaType: application/vnd.oci.image.index.v1+json
Digest:    sha256:b6c14588078ecc195902d360ea560bc7f6f62824139a46d01f8f9b3dda88c4e8
  linux/amd64   sha256:51c75df7bc69db2eacb03972c1a41e3fc9d1c7032e3f1e6c370128b86e5acd5a
  linux/arm64   sha256:1934ce9d8df8b99523b7f2acb5ba582dd994858406bef5888d3355183f2255a5
```

Beide Architekturen sind im Index, dazu je ein Attestations-Manifest.

Die sechs `blob/v1.7.2`-Links liefern HTTP 200: README.md, README.en.md, README.fr.md und die drei Fassungen von docs/migrate-from-fulltextsearch.

Weitere Läufe des Tags: `PHP and store metadata gates` 48516204676 success. `HaRP deploy`, `Integration`, `Python gates`, `Resilience` und `Workflow security lint` liefen zum Zeitpunkt dieser Notiz noch; sie prüfen denselben Code, der an 4010cbe0 bereits elfmal grün war.

## Store-Einreichung

Nach `Freigabe Store 47-22`: `gh workflow run store-submit.yml --ref main -f tag=v1.7.2`, Lauf 48521926930, Dispatch 10:08:50 UTC, success. Kein `register`, beide App-Ids sind seit 1.0.0 beziehungsweise 1.5.0 eingetragen.

```
release findling v1.7.2: HTTP 201
release findling_backend v1.7.2: HTTP 201
```

Vor dem Dispatch waren alle acht Workflows des Tags grün: Release archives for the app store 48516204731, Multi-arch image 48516204740, PHP and store metadata gates 48516204676, Python gates 48516204797, Integration 48516204703, Resilience 48516204902, HaRP deploy 48516204727, Workflow security lint 48516205474.

### Store-API

Abgefragt 2026-12-10, rund eine halbe Stunde nach der Einreichung.

`findling`, aus `https://apps.nextcloud.com/api/v1/platform/34.0.0/apps.json`:

```
version=1.7.2
download=https://github.com/street1983nk/nextcloud-search/releases/download/v1.7.2/findling.tar.gz
Signatur im Eintrag vorhanden: true
```

Die erste Abfrage nannte noch 1.7.1 und lieferte eine byte-gleiche Antwort wie eine Minute zuvor; die Liste kommt aus einem Cache. Mit `Cache-Control: no-cache` und einem Zufallsparameter nennt dieselbe Liste 1.7.2 (19 771 063 statt 19 765 089 Byte). Also kein Mangel der Einreichung, sondern Zwischenspeicherung an der Auslieferung.

`findling_backend` steht nicht in dieser Liste, denn `platform/<version>/apps.json` führt ExApps nicht: in derselben Antwort mit 735 Apps fehlen auch `app_api`, `context_chat_backend` und `flow`.

**Berichtigung.** Ich hatte daraus zunächst geschlossen, es gebe keinen ExApp-Endpunkt, nachdem `api/v1/ex_apps.json`, `api/v1/platform/34.0.0/ex_apps.json` und `api/v1/apps/findling_backend/releases` mit 404 antworteten. Das war falsch und vermeidbar: der richtige Endpunkt heißt `api/v1/appapi_apps.json` und stand längst in der Belegkette von 1.7.1 in `docs/store-listing.md`. Richtig ist, vor eigenen Proben in die Belege der Vorgängerversion zu sehen.

Saubere Abfrage beider Hälften, 2026-12-10:

```
10:39:50Z  api/v1/appapi_apps.json   (HTTP 200, 1 764 840 Byte)  findling_backend: 1.7.2
10:39:51Z  api/v1/apps.json mit -L   (HTTP 200, 15 859 479 Byte) findling: 1.7.2
```

Dazu die Store-Seiten, die je 1.7.2 zeigen.

Dazu die beiden Zeilen `HTTP 201` des Einreichungslaufs. Der Owner hat 1.7.2 am 2026-12-10 im Store gesehen.

## Release-Notiz

Der Owner entschied zunächst „ist nicht nötig“ und kurz darauf „Go für Release Notiz“. Beide Entscheide stehen als eigene Zeilen in 47-FREIGABEN.md; gesetzt wurde nach dem zweiten.

`gh release edit v1.7.2 --notes-file <datei>` mit dem englischen Abschnitt [1.7.2] aus CHANGELOG.md, vier Punkte unter `### Fixed`, dazu die Zeile `**Full Changelog**: .../compare/v1.7.1...v1.7.2`. Die Notiz steht mit 17 Zeilen auf der Release-Seite.

Das Release bleibt `isImmutable` true und kein Draft: die Unveränderlichkeit bindet die Assets, die Notiz ist davon nicht berührt.

## Abschluss von Issue #64

Nach `Freigabe Kommentar #64 47-22`: Kommentar gepostet (issuecomment-7583101769), Issue als completed geschlossen. Der wortgleiche Abgleich gegen den freigegebenen Entwurf zeigt nur eine zusätzliche Leerzeile am Ende, der Text ist identisch (T-47-32).

Inhalt: 1.7.2 steht im Store, der Testbuild 1.7.2-rc.1 ist überholt und soll nicht weiterverwendet werden (T-47-52), die Indexierung kann wieder laufen, die Selbstheilung braucht keinen Handgriff. Keine Pfade, keine Interna (T-47-31).

Ebenfalls geschlossen: #63 (behoben in 1.7.1) und #45 (behoben in 1.7.0), beide als completed und ohne Kommentar, da es dort keinen wartenden Melder gibt. #59 bleibt offen: der Kern ist in 1.7.0 behoben, der Melder hat das auf seiner Instanz aber nie bestätigt.
