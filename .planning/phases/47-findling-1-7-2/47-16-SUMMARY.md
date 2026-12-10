---
phase: 47-findling-1-7-2
plan: 16
subsystem: release/version
tags: [issue-64, rel-09, bump, lockstep, migrationsliste, messbericht]
requires:
  - "47-15: 24-h-Dauerlauf des Kandidaten bestanden (8 von 8 Fensterschwellen, exit=0), Messbericht mit Abschnitt Gültigkeit"
  - "47-13: Testbuild-Kommentar im Issue #64 (issuecomment-7374678014, 2026-12-03)"
  - "46-05: Bump-Muster für den Lockstep der beiden Apps"
provides:
  - "Melder-Tor nach REL-09 geöffnet, über ausdrückliche Owner-Freigabe statt Melder-Rückmeldung (Zeile in 47-FREIGABEN.md, Begründung in 47-ANTWORTEN.md)"
  - "Der Kandidat trägt 1.7.2 an allen drei Lockstep-Stellen: php/appinfo/info.xml version, backend/appinfo/info.xml version und image-tag"
  - "Update-Probe prüft ab v1.7.1 (FROM_TAGS endet auf v1.7.1), deploy-harp.yml nennt den Baumstand 1.7.2 und bleibt unter 512 000 Byte"
  - "Migrationsliste seit v1.7.1 belegt: genau eine Datei, keine PHP-Migration"
  - "Messbericht bleibt gültig: drei begründete Ausnahmen in Abschnitt 9 statt eines neuen 24-h-Laufs, Owner-Entscheid vom 09.12.2026"
  - "Commit 6da9e5c4 lokal, kein Push"
affects: [47-17, 47-18, 47-19, 47-20]
tech-stack:
  added: []
  patterns:
    - "Reichweitenbeleg statt Wiederholungslauf: die Abhängigkeit wird über den dependencies-Abschnitt von backend/uv.lock und eine Importsuche über das ganze Paket geprüft, nicht über Namensnähe"
key-files:
  created:
    - .planning/phases/47-findling-1-7-2/47-16-SUMMARY.md
  modified:
    - php/appinfo/info.xml
    - backend/appinfo/info.xml
    - scripts/ci/update_in_process_proof.sh
    - .github/workflows/deploy-harp.yml
    - CHANGELOG.md
    - docs/measurements/2026-12-dauerlauf-teamfolders/README.md
    - .planning/phases/47-findling-1-7-2/47-FREIGABEN.md
    - .planning/phases/47-findling-1-7-2/47-ANTWORTEN.md
decisions:
  - "47-16: Melder-Tor über Owner-Freigabe geöffnet. Der Melder hverlin hat auf den Testbuild-Kommentar vom 03.12. bis zum 09.12. nicht geantwortet, sechs Tage; seine letzte Äußerung im Issue ist vom 29.11. und steht vor dem Testbuild. Die Bitte um Zahlen war unverbindlich formuliert, er schuldet keine Rückmeldung, und ein Warten auf ihn hat kein natürliches Ende."
  - "47-16: Gültigkeit des Messberichts als begründete Ausnahme nachgetragen statt neuer 24-h-Lauf (Owner-Entscheid 09.12., 'selbst testen statt 24-h-Lauf'). Ein Wiederholungslauf hätte die Maschine rund 30 bis 36 h gesperrt."
  - "47-16: Keine der acht Fensterschwellen führt über eine Sperrdatei, deshalb trägt die filelock-Hebung die Aussage des Berichts nicht."
metrics:
  tests: "308 passed, exit=0 (test_lockstep_versions, test_store_metadata, test_upgrade_seed_steps, test_update_in_process_proof, test_workflow_size)"
  store-texte: "sechs Link-Zeilen geändert (EN/DE/FR je README und migrate-from-fulltextsearch), sonst byte-gleich zu v1.7.1"
abweichungen:
  - "CHANGELOG.md hat die Überschrift '## [1.7.2] - 2026-12-09' bekommen, obwohl der Plan die Changelog-Texte erst 47-17 zuweist. Zwingend: test_the_newest_from_tag_is_the_release_before_the_candidate bindet die neueste Changelog-Überschrift an die Version aus info.xml und den neuesten FROM_TAG an die zweitneueste Überschrift. Ohne diese Zeile ist Task 2 rot. Eingebaut ist NUR die Überschrift, kein Text, CHANGELOG.de.md und CHANGELOG.fr.md sind unberührt. Reihenfolgefehler im Plan, nicht im Code."
  - "Abschnitt 9 des Messberichts trägt DREI Einträge statt eines. Seit dem gemessenen Kandidaten f40bb6d0 bewegten sich drei Stellen: filelock 4.2.4 auf 4.3.3 (e393e565, löst die Regel aus), backend/docker/harp_connect.sh +53 (Startweg, liegt in keiner der beiden Listen der Regel) und backend/src/findling/extract/pdf.py +37/-7 (bce93f6d, PR #75 von Akjo4712, liegt ebenfalls in keiner Liste). Alle drei mit eigener Begründung nachgetragen."
offen:
  - "Commit 6da9e5c4 ist lokal, Push braucht eine eigene Freigabe (vorgesehen in 47-18)"
  - "CHANGELOG-Texte EN/DE/FR zu #64 und der README-Faktencheck sind 47-17"
---

# 47-16: Melder-Tor und Versionsschnitt 1.7.2

Das Melder-Tor nach REL-09 ist offen, der Kandidat trägt 1.7.2 an allen drei Lockstep-Stellen, die Update-Probe prüft ab v1.7.1, und beide Vorprüfungen des Plans sind belegt: die Migrationsliste zeigt genau die erwartete eine Stelle, und die Gültigkeit des Messberichts ist statt über einen Wiederholungslauf über drei begründete Ausnahmen gehalten. Der Commit liegt lokal, es wurde nicht gepusht.

## Migrationsliste seit v1.7.1, wörtlich

```
$ git diff --stat v1.7.1..HEAD -- php/lib/Migration backend/src/findling/store/schema.sql backend/src/findling/store/vectors.sql backend/src/findling/index/schema.py
 backend/src/findling/store/schema.sql | 34 ++++++++++++++++++++++++++++++++++
 1 file changed, 34 insertions(+)
```

Genau eine Datei, genau wie E-47-12 es vorgibt: die neue Tabelle `reconcile_mounts`,
geschrieben mit `IF NOT EXISTS`, ohne neue `SCHEMA_VERSION` und ohne Reindex; die alte
Tabelle bleibt für den Rückweg stehen. **Keine PHP-Migration**, weil `Version001702` mit
E-47-12 zurückgenommen wurde.

## Gültigkeit des Messberichts

Gemessener Kandidat: `f40bb6d0614a6f6468b10291cee965751aa23f79`.

```
$ git diff --stat f40bb6d0..HEAD -- backend/src/findling/worker backend/src/findling/store backend/src/findling/nc php/lib
(leer)
```

Die vier Pfade, welche die Gültigkeitsregel zuerst nennt, sind seit dem Kandidaten
unberührt. Ausgelöst hat die Regel allein ihr Abhängigkeits-Halbsatz. Statt des
Wiederholungslaufs steht die Reichweite in Abschnitt 9 des Berichts: `findling`
importiert `filelock` an keiner Stelle, zur Laufzeit hängen nur `huggingface-hub` und
`nc-py-api` daran, dort sichert es Modell-Download und Cache, also den Startweg und
nicht den Ruhezustand, den der Bericht misst.

## Self-Check: PASSED

- `grep -qE "^Entscheid Melder-Tor 47-16: .+ Entscheid: (Rückmeldung|Owner-Freigabe|Befund)"` in 47-FREIGABEN.md: ok
- `grep -qE "^Freigabe Version 47-16: .+ Entscheid: (ja|nein)$"`: ok
- `grep -qE "^Freigabe Storetext 47-16: .+ Entscheid: (ja|nein)$"`: ok
- drei Versionsstellen 1.7.2, kein `blob/v1.7.1` mehr in beiden info.xml: ok
- `FROM_TAGS` endet auf `v1.7.1`, deploy-harp.yml nennt "the tree carries 1.7.2 (1.7.1 until" und ist unter 512 000 Byte: ok
- 308 Tests der fünf Gate-Dateien, exit=0 (Ausgabe im Scratchpad, pytest-47-16.txt): ok
- Commit `6da9e5c4` "chore(47-16): version 1.7.2 in both apps" vorhanden, Arbeitsbaum sauber, kein Push: ok
