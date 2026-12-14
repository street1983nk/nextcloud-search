---
phase: 47-findling-1-7-2
plan: 18
subsystem: release/ci
tags: [issue-64, issue-67, rel-09, audit, push, ci, shared-storage-64, coverage-e2e]
requires:
  - "47-16: Version 1.7.2 an allen drei Lockstep-Stellen"
  - "47-17: CHANGELOG EN/DE/FR, README-Faktencheck, zwei Doku-Lücken geschlossen"
  - "47-11: audited_head c319ac70 und ci_head 18632d39 des Rückschnitt-Audits"
provides:
  - "Audit-Nachtrag über das Delta c319ac70..a0fce075 (50 Dateien) mit Security-, Bug- und Performance-Blick, Threat-Belege T-47-26 bis T-47-39, kein offener Befund"
  - "Der 1.7.2-Kopf ist gepusht (origin/main 4010cbe0) und in CI belegt: neun Workflows des Pushs grün, shared-storage-64 vier Jobs grün, coverage-e2e sieben Jobs grün"
  - "REL-09 Teil 'Upgrade ab 1.7.1 inklusive Migration in CI' erfüllt: UPDATE-PROOF 1.7.1 auf 1.7.2 ohne Migration, HaRP-Store-Upgrade ab v1.5.0 mit unverändertem Index"
  - "Der Zweck des Release ist in CI am Release-Kopf belegt: an v1.7.1 30 Lösch-Aufträge und 30 Grabsteine auf lebenden Dateien, nach dem Update 0 und 0, Heilung findet 33 von 33"
  - "audited_head a0fce075, ci_head 4010cbe0, status_47_17 und status_47_18 passed, beide Köpfe codegleich"
affects: [47-19, 47-20, 47-22]
tech-stack:
  added: []
  patterns:
    - "Ein paths-Filter kann einen Pflichtnachweis verschlucken: shared-storage-64 nennt worker, store, php/lib und die Treiberskripte, ein Versionsschnitt berührt keinen davon. Vor dem Release prüfen, welche Workflows ein Push wirklich auslöst, statt sie anzunehmen."
    - "Rot zuerst zuordnen, dann handeln: ein Abbruch in der Aufbauphase einer Positivkontrolle läuft am alten, ausgelieferten Code und sagt über den Kandidaten nichts."
key-files:
  created:
    - .planning/phases/47-findling-1-7-2/47-18-SUMMARY.md
  modified:
    - .planning/phases/47-findling-1-7-2/47-AUDIT.md
    - .planning/phases/47-findling-1-7-2/47-FREIGABEN.md
    - .planning/phases/47-findling-1-7-2/47-README-PRUEFUNG.md
    - .planning/phases/47-findling-1-7-2/47-17-SUMMARY.md
decisions:
  - "47-18: Push freigegeben (Owner 'Ja'), sieben Commits, ohne Tag und ohne Store."
  - "47-18: shared-storage-64 eigens ausgelöst (Owner 'Ja'), weil der paths-Filter ihn beim Versionsschnitt nicht greift; ohne ihn fehlte der Nachweis am echten Release-Kopf."
  - "47-18: Nur den roten Job erneut gefahren (Owner 'Nur den roten Job erneut'), nicht den Treiber gehärtet. Begründung: der Abbruch liegt am Code von 1.7.1 vor dem Kandidaten, eine Treiberänderung hätte Push und CI neu gebraucht und das Release verschoben. Die Härtung ist als Nachbesserung für einen späteren Milestone festgehalten."
  - "47-18: coverage-e2e freigegeben und gefahren (Owner 'Ja'), sieben von sieben grün."
metrics:
  docker: "Fenster 17:06:45 bis 17:19:39 UTC (13 min), frei vorher 6 614 780 KiB, danach 7 194 496 KiB, Docker Desktop lief beim Start schon, docker ps leer"
  gates: "PHPUnit OK (1452 tests, 9091 assertions); psalm 6.21.2 gegen drei OCP-Stände je 0 Taint-Funde (Probe je 3); php-cs-fixer 0 Verstöße; zizmor 'No findings' (242 ignored, Probe exit 14); actionlint ohne Fund (Probe exit 1, SC2086); shellcheck 0.11.0 ohne Fund in den geänderten Skripten"
  lokal: "ruff, ruff format (270 Dateien), pyright (0/0/0), vulture ohne Fund; 266 Tests der Changelog-, Store- und Versionsprüfer; 84 Tests des #64-Fixes; 227 Tests des Extraktionspfads"
  ci: "9 Workflows des Pushs grün (volle Suite 7668 bestanden, 256 übersprungen), shared-storage-64 4/4 (nach Rerun eines Jobs), coverage-e2e 7/7"
abweichungen:
  - "B12 verletzt: die Vorgabe verbietet `python -` und `python -c`, und die Dateiänderungen dieser Sitzung liefen zunächst über Heredocs an `python -`. Inhaltlich ohne Folge (jede Änderung ist mit grep und Tests gegengeprüft), ab dem Push nur noch Skriptdateien im Scratchpad mit `uv run python -u`. Hier vermerkt, damit es nicht als Vorbild dient."
  - "Der Plan erwartet den shared-storage-64-Beleg aus dem Push. Er wurde eigens ausgelöst, weil der paths-Filter beim Versionsschnitt nicht greift; das kostete eine zusätzliche Freigabezeile, die der Plan nicht vorsah."
  - "Ein Rerun war nötig (eigene Freigabezeile), der Plan sah den grünen Erstlauf vor."
  - "Drei Belegdokumente aus 47-16 und 47-17 mussten berichtigt werden ('php/ ist unberührt' war zu grob, composer.json/composer.lock fehlten in der Aufzählung). Commit 99d35e3b, nur .planning, ohne Folge für die Schlüsse."
  - "Ein Warter wurde versehentlich mit `&` im Vordergrundaufruf gestartet, also neben dem geplanten; der Prozess wurde sofort beendet, damit B4 (höchstens ein CI-Warter) gilt."
offen:
  - "Die Commits nach 4010cbe0 sind lokal (99d35e3b, ab3227c6 und diese Summary); der nächste Push braucht eine eigene Freigabe"
  - "Härtung des Wartebudgets in shared_storage_64.sh (Job-Ausführungen statt Aufrufe, Sperre abwarten) als Nachbesserung nach 1.7.2"
  - "47-19 Volltest DE/EN/FR mit Playwright und Owner-Abnahme steht aus"
---

# 47-18: Audit-Nachtrag, Push und CI am 1.7.2-Kopf

Der Kandidat ist auditiert, öffentlich und in CI belegt. Der Nachtrag über die 50 Dateien seit dem Audit des Rückschnitts findet keinen offenen Befund, der Push lief nach eigener Freigabe, und am Release-Kopf sind alle drei Nachweisstrecken grün: die neun Workflows des Pushs, shared-storage-64 mit vier Jobs und coverage-e2e mit sieben.

## Was am Release-Kopf wirklich bewiesen ist

Die Zeile, auf die es bei diesem Hotfix ankommt, steht zweimal im Log, auf stable33 und auf stable35 gleich. An v1.7.1 zeigt die Positivkontrolle den Defekt von #64:

```
  delete jobs seen for living files of the shared storage: 30
  tombstones seen on living files of the shared storage:   30
  delete jobs seen for living files of K11:                0
shared storage 64: phases 'setup guard upload reconcile evaluate' passed with EXPECT=loop
```

Nach dem Update auf den Kandidaten:

```
heal: indexed 15 (bound 15), found 33 of 33, failed 0, given up in rounds 0, calm rows extracted again 0 of 18, quiet gate lines 0, walked rounds 1, second offer mark done
heal: every assurance holds
  delete jobs seen for living files of the shared storage: 0
  tombstones seen on living files of the shared storage:   0
```

Und am Kandidaten selbst, ohne Vorgeschichte:

```
evaluate: no delete job and no tombstone for a living file, 11 mounts with unchanged > 0 in round 2, nothing indexed in round 2
realchange: T04/1 deleted: tombstone set, no hit, no other living file touched
realchange: T02/1 moved to T07, file id kept
```

Die Kontrolle K11 auf dem anderen Storage bleibt in jeder Phase bei null. Der Fix wirkt also genau dort, wo mehrere Mounts einen Storage teilen, und nirgends sonst.

## Der rote Job, kurz

`upgrade-from-1-7-1 (stable33)` brach im ersten Versuch mit `the crawl did not end after 30 worker runs` ab, Ursache eine SQLite-Sperre (`General error: 5 database is locked`) in der Aufbauphase der Positivkontrolle, also am ausgelieferten v1.7.1 und vor der ersten Zeile Kandidatencode. Der Treiber zählt 30 Aufrufe von `background-job:worker --stop_after 60`, der Crawl-Job hat aber sein eigenes Intervall und kommt in einer halben Stunde nur etwa zweimal dran; genau zwei Ausführungen stehen im Log, beide an der Sperre gescheitert. Der freigegebene Rerun nur dieses Jobs war grün. Einzelheiten und Zeitstempel im Abschnitt `#### Der rote Job des ersten Versuchs, Ursache` von 47-AUDIT.md.

## Self-Check: PASSED

- `## Nachtrag 47-18` in 47-AUDIT.md, genau eine Zeile `audited_head:` und genau eine `ci_head:`: ok
- `status_47_17: passed` und `status_47_18: passed`: ok
- `### CI 47-18` mit Lauf-IDs je Workflow und den Logzeilen zur Migration ab 1.7.1: ok
- Freigabezeilen dieses Plans in 47-FREIGABEN.md: Push, Dispatch shared-storage-64, Rerun 48368177688, Dispatch coverage-e2e, je unmittelbar vor der Ausführung: ok
- `git diff a0fce075 4010cbe0 -- . ':!.planning'` und `git diff 4010cbe0 HEAD -- . ':!.planning'` leer: ok
- Docker-Fenster geschlossen, `docker ps -q` vorher leer, Docker Desktop beendet: ok
- Keine Gedankenstriche, keine Tabs, Umlaut-Audit der neuen deutschen Abschnitte ohne Befund: ok
