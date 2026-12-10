---
phase: 47-findling-1-7-2
plan: 23
subsystem: release/abschluss
tags: [rel-09, threats, phasenabschluss, milestone-v1.9]
requires:
  - "47-22: Tag, Release, Store-Einreichung, Belegkette"
  - "47-21: secure-phase, T-47-01 bis T-47-46 belegt"
provides:
  - "Nachtrag Release-Threats: T-47-47 bis T-47-52 nach dem Release geschlossen, threats_open bleibt 0"
  - "Alle 52 Threat-IDs der Phase belegt, akzeptiert bleibt allein T-47-11"
  - "Alle sieben Anforderungen der Phase auf Complete mit Belegverweis"
  - "Phase 47 abgeschlossen, Milestone v1.9 inhaltlich fertig"
affects: []
tech-stack:
  added: []
  patterns:
    - "Eine Lücke im Protokoll offenlegen statt sie zu glätten: der erste Kommentar in #64 hat keine Freigabezeile, weil er vor dem ersten Commit des Protokolls entstand. Das gehört in den Nachtrag, nicht unter den Tisch."
    - "Ein Prüfbefehl, der nicht mehr zutrifft, wird nicht passend gemacht. Das Issue wieder zu öffnen, nur damit eine verify-Zeile grün wird, hätte die Anweisung des Owners umgekehrt."
key-files:
  created:
    - .planning/phases/47-findling-1-7-2/47-23-SUMMARY.md
  modified:
    - .planning/phases/47-findling-1-7-2/47-SECURITY.md
    - .planning/phases/47-findling-1-7-2/47-ANTWORTEN.md
    - .planning/phases/47-findling-1-7-2/47-FREIGABEN.md
    - .planning/REQUIREMENTS.md
    - .planning/ROADMAP.md
    - .planning/STATE.md
    - .planning/PROJECT.md
decisions:
  - "47-23: Task 1 entfällt, weil der Owner am 10.12. das Schließen der erledigten Issues beauftragte; Kommentar und Schließen sind in 47-22 unter eigener Freigabezeile erfolgt. Der ältere Entscheid vom 27.11. (erledigte Issues später schließen) ist damit überholt."
  - "47-23: Die im Plan erwogene Bitte um eine Store-Bewertung wurde nicht gestellt. Sie wäre ein zweiter Kommentar an denselben Melder ohne eigenen Anlass gewesen."
metrics:
  threats: "52 von 52 belegt, 0 offen, 1 akzeptiert (T-47-11)"
  anforderungen: "7 von 7 Complete"
  plaene: "23 von 23, davon 47-03 und 47-03b zurückgenommen (E-47-12)"
abweichungen:
  - "Task 1 wurde in 47-22 vorgezogen und das Issue dort geschlossen. Die automatisierte Prüfung des Plans verlangt state=OPEN und trifft deshalb nicht mehr zu; das Issue wurde nicht wieder geöffnet, um sie zu erfüllen."
  - "Für Task 1 gab es keinen Entwurfsabschnitt in 47-ANTWORTEN.md; der tatsächlich gepostete Wortlaut ist dort unter '## Gepostet Abschluss 64' nachgetragen."
offen:
  - "Push der Abschlussbelege (Task 3), braucht eine eigene Freigabe"
  - "/gsd:complete-milestone v1.9 durch den Owner"
  - "#59 offen, Rückfrage beim Melder sinnvoll"
  - "Härtung: deploy-harp liest einen fehlgeschlagenen HEAD an die Registry als fehlenden Tag"
---

# 47-23: Release-Threats und Abschluss der Phase

Findling 1.7.2 steht im Store, und damit ist jede Zusage dieser Phase eingelöst. Dieser Plan schließt die sechs Threats, die vor dem Release noch nicht prüfbar waren, und führt den Planungsstand nach.

## Die sechs Release-Threats

Jede Probe wurde eigens gefahren. Der Tag zeigt auf denselben Commit wie die Zeile `Tag-Kopf:` im Abnahmedokument. Das Release ist unveränderlich und trägt zu jedem Archiv eine Signatur. Das Image-Manifest nennt frisch abgefragt beide Architekturen mit denselben Digests wie die Belegkette. Eine Store-Abfrage nennt 1.7.2 für beide Ids. Das Testbuild-Artefakt läuft am 02.01.2027 ab und ist im Abschlusskommentar ausdrücklich als überholt benannt.

Bei T-47-51 ist eine Lücke offenzulegen: In #64 stehen drei Kommentare von uns. Der vom 03.12. und der vom 10.12. haben je ihre Freigabezeile, mit deckungsgleichem Zeitstempel. Der vom 29.11. hat keine, denn er entstand drei Tage vor dem ersten Commit dieses Protokolls. Er liegt außerhalb des Geltungsbereichs der Vorgaben, nicht in ihrer Verletzung.

## Warum Task 1 hier entfällt

Der Plan sah den Abschlusskommentar für diesen Schritt vor und wollte das Issue ausdrücklich offen lassen, nach einem Owner-Entscheid vom 27.11. Am 10.12. wies der Owner an, die erledigten Issues zu schließen. Der neuere Auftrag geht vor, also wurden Kommentar und Schließung in 47-22 erledigt, unter eigener Freigabezeile und mit wortgleichem Abgleich.

Die automatisierte Prüfung dieses Tasks verlangt `state=OPEN` und trifft damit nicht mehr zu. Das Issue wieder zu öffnen, nur um eine Prüfzeile grün zu bekommen, hätte die Anweisung des Owners umgekehrt; die Abweichung steht stattdessen hier und in 47-ANTWORTEN.md.

## Self-Check: PASSED

- `## Nachtrag Release-Threats` mit je einer Probe für T-47-47 bis T-47-52: ok
- `threats_open: 0`, `status: verified`, `status_47_23: passed`: ok
- Alle sieben Anforderungen `| <ID> | Phase 47 | Complete |` mit Belegabsatz: ok
- ROADMAP: Phase 47 und alle Pläne abgehakt, Milestone als inhaltlich fertig: ok
- STATE: 23 von 23, `milestone-content-complete`, nächster Schritt benannt: ok
- PROJECT: 1.7.2 als ausgeliefert, 1.7.1 als davor: ok
- Zeilenenden erhalten, keine Gedankenstriche, Umlaute durchgehend: ok
