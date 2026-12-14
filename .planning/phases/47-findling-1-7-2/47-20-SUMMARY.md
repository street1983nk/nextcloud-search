---
phase: 47-findling-1-7-2
plan: 20
subsystem: release
tags: [rel-09, tag-kopf, signatur, release, ci]
requires:
  - "47-19: Volltest DE/EN/FR abgenommen"
  - "47-18: ci_head 4010cbe0, elf Läufe success"
  - "47-15: Messbericht des 24-Stunden-Laufs"
provides:
  - "Tag-Kopf 4010cbe07743ade7c91631e120915922c64eaf63 festgelegt und belegt (Fall 1)"
  - "47-ABNAHME.md mit Läufen, Diffs, rc-Prüfung, Gültigkeit des Messberichts und Bedingungen"
  - "Signatur-Probe grün vor dem Tag: beide Archive gebaut und signiert, zweimal Verified OK"
  - "Belegdokumente der Pläne 47-16 bis 47-19 sind öffentlich (origin/main 152cde97)"
affects: [47-21, 47-22, 47-23]
tech-stack:
  added: []
  patterns:
    - "Die Signatur vor dem Tag beweisen, nicht danach: ein roter Release-Lauf auf einem gesetzten Tag ist teuer, weil der Tag unveränderlich ist. create_release=false trennt Probe und Veröffentlichung."
    - "Ein Dispatch nimmt einen Branch als Ref, keinen SHA. Statt den Tag-Kopf direkt zu fahren, wird auf main gefahren und die Bytegleichheit zum Tag-Kopf nachgewiesen."
key-files:
  created:
    - .planning/phases/47-findling-1-7-2/47-ABNAHME.md
    - .planning/phases/47-findling-1-7-2/47-20-SUMMARY.md
  modified:
    - .planning/phases/47-findling-1-7-2/47-FREIGABEN.md
    - .planning/STATE.md
decisions:
  - "47-20: Fall 1 (Owner 'Fall 1'). Das Datum 2026-12-10 steht in allen drei Changelogs und ist der Tag des Tags, also wird ci_head 4010cbe0 der Tag-Kopf und es braucht weder eine neue Datumszeile noch einen zusätzlichen Gates-Lauf."
  - "47-20: Push der Belegdokumente freigegeben (Owner 'Go'), sechs Commits, alle nur unter .planning."
  - "47-20: Dispatch python-gates entfällt begründet, weil Fall 1 keinen neuen Kopf erzeugt."
  - "47-20: Signatur-Probe freigegeben (Owner 'Ja'), release.yml mit create_release=false."
metrics:
  ci_tag_kopf: "elf Läufe auf 4010cbe0, elfmal success (volle Python-Suite, PHP- und Store-Gates, HaRP deploy, Integration, Resilience, Multi-arch, Security scans, Scorecard, Workflow security lint, shared-storage-64, coverage-e2e)"
  ci_belege: "auf 152cde97 Security scans 48501712980 und OpenSSF Scorecard 48501712936, beide success; die übrigen greifen wegen des paths-Filters nicht"
  signatur: "Lauf 48508539380 success, findling.tar.gz 811 412 Byte, findling_backend.tar.gz 53 611 Byte, Limit 20 971 520, zweimal Verified OK"
  diffs: "audited_head..Tag-Kopf leer, Tag-Kopf..origin/main leer (ohne .planning), Pfade der Gültigkeitsregel seit f40bb6d0 leer"
abweichungen:
  - "Zweimal wurde ein Python-Aufruf gestartet, der auf stdin wartet (`python -` als Heredoc und `uv run python -u -`). Beide hingen sofort und wurden gestoppt, ohne Wirkung auf Dateien. B12 verbietet genau das; die Arbeit lief danach wieder über Skriptdateien im Scratchpad."
  - "NEXT.md trug gemischte Zeilenenden: der Block der vorigen Sitzung war LF, der Rest CRLF. Beim Fortschreiben wurde die Datei wieder durchgehend CRLF."
offen:
  - "Die Commits 5ed838a7 und 532df634 sind lokal; der nächste Push braucht eine eigene Freigabe"
  - "47-21 secure-phase, danach 47-22 Tag und Release"
  - "B-47-19-01: Listener auf post_restore für 1.8.0, Fehlerbericht an groupfolders (Owner sendet)"
---

# 47-20: Tag-Kopf und Signatur-Probe

Der Release hat jetzt genau einen Commit, auf den sich alles bezieht: 4010cbe07743ade7c91631e120915922c64eaf63. An ihm sind elf Workflows gelaufen, elfmal success, und seit dem Audit ist am Code nichts dazugekommen.

## Warum Fall 1

Das Datum von [1.7.2] steht in allen drei Changelogs auf 2026-12-10, und das ist der heutige Tag. Damit entfällt die neue Datumszeile, der Tag-Kopf bleibt der ci_head, und es braucht keinen zusätzlichen Gates-Lauf. Der Owner hat Fall 1 bestätigt.

Die sechs Belegcommits der Pläne 47-16 bis 47-19 wurden nach eigener Freigabe gepusht. Sie liegen ausschließlich unter .planning, der Code von origin/main ist byte-gleich zum Tag-Kopf. Auf dem Belege-Kopf liefen Security scans und OpenSSF Scorecard, beide grün; die übrigen Workflows greifen dort nicht, weil ihr paths-Filter bei reinen .planning-Änderungen nicht anschlägt.

## Was die Signatur-Probe zeigt

Der Lauf 48508539380 hat beide Hälften gebaut und signiert, ohne ein Release anzulegen:

```
appinfo/signature.json was written and is not empty
dist/findling.tar.gz is 811412 bytes, the store limit is 20971520
Verified OK
dist/findling_backend.tar.gz is 53611 bytes, the store limit is 20971520
Verified OK
dist/findling.tar.gz: carries appinfo/signature.json, as the integrity check of the instance requires
dist/findling_backend.tar.gz: carries no code signature, which is correct for a container half
```

Weder ein Release noch ein Tag v1.7.2 existiert. Genau das ist der Zweck: die Signatur steht fest, bevor der Tag unveränderlich wird. Erst der Tag-Push in 47-22 erzeugt die Veröffentlichung.

## Self-Check: PASSED

- Genau eine Zeile `Tag-Kopf: <40 Hex>` in 47-ABNAHME.md: ok
- `git merge-base --is-ancestor rc/1.7.2-rc.1 4010cbe0` mit Exit 1: ok
- Code-Diff audited_head..Tag-Kopf und Tag-Kopf..origin/main außerhalb .planning leer: ok
- Gültigkeitsregel des Messberichts geprüft, kein betroffener Pfad geändert: ok
- Vier Freigabe- und Entscheidzeilen dieses Plans, jede unmittelbar vor ihrer Ausführung: ok
- Zweimal `Verified OK`, kein Release und kein Tag v1.7.2: ok
- Höchstens ein CI-Warter gleichzeitig, kein paralleles Watch: ok
- Zeilenenden erhalten, keine Gedankenstriche, Umlaute durchgehend: ok
