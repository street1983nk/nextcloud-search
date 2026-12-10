---
phase: 47-findling-1-7-2
plan: 22
subsystem: release
tags: [rel-09, tag, release, store, issues]
requires:
  - "47-21: secure-phase bestätigt, threats_open 0"
  - "47-20: Tag-Kopf 4010cbe0 und Signatur-Probe"
provides:
  - "Tag v1.7.2 annotiert auf dem CI-geprüften Kopf, gepusht"
  - "Release v1.7.2 immutable mit neun Assets, beide Archive signiert und geprüft"
  - "Image ghcr.io/street1983nk/findling_backend:1.7.2 für linux/amd64 und linux/arm64"
  - "Beide Hälften im Nextcloud App Store, Store-API nennt 1.7.2"
  - "Fremdinstallation aus dem Release auf vier Matrix-Zellen belegt"
  - "Belegkette '# Release 1.7.2 (10.12.2026)' in docs/store-listing.md"
  - "REL-09 erfüllt"
affects: [47-23]
tech-stack:
  added: []
  patterns:
    - "Vor eigenen Proben in die Belegkette der Vorgängerversion sehen. Der ExApp-Endpunkt appapi_apps.json stand seit 1.7.1 dokumentiert; ich habe stattdessen Endpunkte geraten und daraus falsch geschlossen, es gebe keinen."
    - "Eine Fehlermeldung des eigenen Skripts ist eine Behauptung, keine Diagnose. 'the tag does not exist in the registry' kam hier aus einer DNS-Zeitüberschreitung; erst die vollständige Fehlerzeile trennte beides."
    - "Eine Store-API, die zweimal byte-gleich antwortet, antwortet aus dem Cache. Cache-Control und ein Zufallsparameter sind der Unterschied zwischen 'noch nicht da' und 'nicht sichtbar'."
key-files:
  created:
    - .planning/phases/47-findling-1-7-2/47-22-SUMMARY.md
  modified:
    - docs/store-listing.md
    - .planning/phases/47-findling-1-7-2/47-ABNAHME.md
    - .planning/phases/47-findling-1-7-2/47-FREIGABEN.md
    - .planning/STATE.md
    - .planning/ROADMAP.md
decisions:
  - "47-22: Tag gesetzt (Owner 'Ja, Claude führt aus'), annotiert auf 4010cbe0."
  - "47-22: Store-Einreichung freigegeben (Owner 'Hauptsache wir releasen'), Reihenfolge an Claude delegiert; Claude hat die vier restlichen Tag-Workflows abgewartet und erst dann eingereicht."
  - "47-22: Release-Notiz zuerst abgelehnt ('ist nicht nötig'), kurz darauf freigegeben ('Go für Release Notiz'). Beide Entscheide stehen als eigene Zeilen im Protokoll, der erste wurde nicht überschrieben."
  - "47-22: Rerun nur des roten Jobs (Owner 'Ja'), nicht des ganzen Laufs, nachdem die Ursache als DNS-Zeitüberschreitung des Runners belegt war."
  - "47-22: Issues #64, #63 und #45 geschlossen (Owner-Auftrag), #64 mit freigegebenem Abschlusskommentar an den Melder. #59 bleibt offen, weil der Melder die Behebung nie bestätigt hat."
metrics:
  tag: "v1.7.2, Objekt 34b32aee, auf 4010cbe0; acht Tag-Läufe success"
  release: "Lauf 48516204731, findling.tar.gz 812 400 Byte, findling_backend.tar.gz 53 892 Byte, zweimal Verified OK, immutable, neun Assets"
  image: "Index sha256:b6c14588, amd64 sha256:51c75df7, arm64 sha256:1934ce9d"
  store: "store-submit 48521926930, zweimal HTTP 201; Store-API 1.7.2 für beide Hälften um 10:39 UTC"
  fremdinstallation: "deploy-harp 48527230985, 4/4 grün nach einem freigegebenen Rerun"
abweichungen:
  - "Der Abschlusskommentar an den Melder von #64 gehört nach Plan in 47-23. Er wurde hier gesetzt, weil der Owner das Schließen der Issues beauftragt hat und ein wortloses Schließen gegenüber einem Melder, der auf unsere Bitte die Indexierung pausiert hatte, schlechter Stil gewesen wäre. Eigene Freigabezeile, wortgleicher Abgleich erfolgt."
  - "Ein Job der Fremdinstallation war rot (DNS-Zeitüberschreitung auf dem Runner). Der Plan sah den grünen Erstlauf vor; der Rerun kostete eine zusätzliche Freigabezeile."
  - "Der Store-API-Abschnitt in 47-ABNAHME.md musste berichtigt werden: ich hatte geschlossen, es gebe keinen ExApp-Endpunkt, obwohl appapi_apps.json seit 1.7.1 in der Belegkette steht."
  - "Issue #74 wurde auf Owner-Hinweis geschlossen und sein Befund als BL-F05 ins Backlog übernommen. Es war in einer früheren Sitzung ohne Freigabe eröffnet worden; die Regel dagegen ist jetzt gespeichert."
offen:
  - "47-23: Abschlusskommentar der Phase, Nachtrag der Release-Threats T-47-47 bis T-47-52, Phasenabschluss"
  - "#59 offen, Rückfrage beim Melder sinnvoll"
  - "Härtung: deploy-harp liest einen fehlgeschlagenen HEAD an die Registry als fehlenden Tag; dasselbe Muster wie das Wartebudget in shared_storage_64.sh"
---

# 47-22: Tag, Release und Store

Findling 1.7.2 ist draußen. Der Tag sitzt auf dem Commit, an dem elf Workflows grün waren und an dem die secure-phase keinen offenen Threat fand; das Release trägt beide signierten Archive; beide Hälften stehen im Store.

## Die Kette in einem Satz je Glied

Der Tag ist annotiert und zeigt auf 4010cbe0. Der Tag-Push löste `release.yml` über den Tag-Trigger aus, diesmal mit Veröffentlichung statt als Probe. Beide Archive prüfen mit `Verified OK` und liegen weit unter dem Store-Limit. Das Release ist unveränderlich. Das Image trägt beide Architekturen. Die Fremdinstallation lädt die Archive aus dem Release statt sie zu bauen und findet am Ende Inhalte, ohne dass jemand etwas konfiguriert hat. Die Store-API nennt 1.7.2 für beide Ids.

## Drei Stellen, an denen ich falsch lag

**Der ExApp-Endpunkt.** Als `findling_backend` in der Plattformliste fehlte, habe ich drei Endpunkte geraten, alle 404 bekommen und daraus geschlossen, es gebe keinen. Tatsächlich steht `api/v1/appapi_apps.json` seit dem 28.11. in der Belegkette von 1.7.1, zwei Bildschirmseiten über der Stelle, an der ich die neue Kette anlegen wollte. Berichtigt, mit der Begründung im Dokument.

**Die Fehlermeldung des eigenen Skripts.** `the tag the archive names does not exist in the registry` klang nach einem fehlenden Image. Die vollständige Zeile darüber nannte eine DNS-Zeitüberschreitung auf dem Runner. Das Skript macht aus jedem fehlgeschlagenen HEAD denselben Satz; als Härtung notiert.

**Die Store-API.** Zwei Abfragen im Abstand einer Minute lieferten byte-gleiche Antworten mit 1.7.1. Das war kein Hinweis auf eine gescheiterte Einreichung, sondern Zwischenspeicherung.

## Self-Check: PASSED

- `git rev-list -n 1 v1.7.2` gleich dem Tag-Kopf aus 47-ABNAHME.md: ok
- Release immutable, zweimal `Verified OK`, beide Größen unter 20 971 520: ok
- Image für linux/amd64 und linux/arm64 mit Digest: ok
- Zweimal HTTP 201, Store-API nennt 1.7.2 für beide Hälften: ok
- Belegkette `# Release 1.7.2` mit allen neun Punkten, Prüfung des Plans meldet ok: ok
- Sechs Freigabe- und Entscheidzeilen dieses Plans, jede unmittelbar vor ihrer Ausführung: ok
- Höchstens ein CI-Warter gleichzeitig: ok
- Zeilenenden erhalten, keine Gedankenstriche, Umlaute durchgehend: ok
