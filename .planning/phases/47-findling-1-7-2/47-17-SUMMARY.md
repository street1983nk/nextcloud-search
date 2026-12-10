---
phase: 47-findling-1-7-2
plan: 17
subsystem: release/texts
tags: [issue-64, issue-67, rel-09, changelog, readme, faktencheck, l10n]
requires:
  - "47-16: Version 1.7.2 an allen drei Lockstep-Stellen, Melder-Tor offen"
  - "46-05: Muster des README-Faktenchecks und der getrennten Textfreigaben"
provides:
  - "CHANGELOG [1.7.2] in EN, DE und FR, inhaltsgleich, nur '### Fixed', je vier Punkte: zwei zu #64 und zwei zum PDF-Fix aus PR #75, den DE und FR noch nicht trugen"
  - "Überschriftdatum 2026-12-10 als Entscheid Tag-Datum 47-17 festgehalten"
  - "Linkzeile [1.7.2] auf compare/v1.7.1...v1.7.2 in CHANGELOG.md"
  - "README-Faktencheck aller drei Sprachen in 47-README-PRUEFUNG.md: keine falsche und keine veraltete Aussage, READMEs unverändert"
  - "Die zwei Doku-Lücken des Berichts geschlossen: formats.md erklärt das PDF mit ausschließlich Eigentümerkennwort, admin-page.md benennt die bekannte Grenze des Abdeckungs-Nenners"
affects: [47-18, 47-19, 47-20, 47-22]
tech-stack:
  added: []
  patterns:
    - "Faktencheck über den Diff statt über Textgefühl: `git diff --stat v1.7.1..HEAD -- backend/src/findling php/lib php/templates` nennt fünf Dateien, php/ ist unberührt, also kann sich keine Aussage über Oberfläche, Schalter oder Sprachlisten geändert haben"
key-files:
  created:
    - .planning/phases/47-findling-1-7-2/47-README-PRUEFUNG.md
    - .planning/phases/47-findling-1-7-2/47-17-SUMMARY.md
  modified:
    - CHANGELOG.md
    - CHANGELOG.de.md
    - CHANGELOG.fr.md
    - docs/formats.md
    - docs/admin-page.md
    - .planning/phases/47-findling-1-7-2/47-FREIGABEN.md
decisions:
  - "47-17: Changelog wörtlich wie vorgelegt (Owner 'Wie vorgelegt', 09.12.), vier Punkte je Sprache. Die beiden PDF-Punkte wandern mit, weil CHANGELOG.de.md und CHANGELOG.fr.md sie noch nicht trugen und test_translated_sections_carry_every_item gleiche Punktzahl verlangt."
  - "47-17: Tag-Datum 2026-12-10 (Owner), nicht der 09.12. aus dem Entwurf von 47-16; die Überschrift trägt in allen drei Sprachen dieses Datum."
  - "47-17: READMEs bleiben unverändert, weil der Bericht keine falsche Aussage findet. Owner hat zugleich die zwei optionalen Doku-Sätze freigegeben ('Beide Sätze nachziehen')."
  - "47-17: Kein Changelog-Punkt zur Abdeckung (E-47-12). Die Grenze steht stattdessen in der Admin-Doku, wo der Leser die Zahl sieht."
metrics:
  tests: "11 passed (test_changelog_translations, test_update_in_process_proof) und 724 passed / 108 skipped über die fünf Gates, die formats.md oder admin-page.md lesen (admin_ui_contract, phase33_audit, phase34_audit, poller, queue_client), beide exit=0"
  commits: "32630635 (Faktencheck), 0bb01b70 (Changelog), 7227affe (Doku)"
abweichungen:
  - "Der Plan weist Task 1 nur den Prüfbericht zu; der CHANGELOG-Entwurf wurde wie vorgesehen erst im Checkpoint vorgelegt, aber der Entwurf lag dabei fertig in drei Sprachen vor, nicht als Stichpunktliste."
  - "Zusätzlich zu den Plan-Dateien sind docs/formats.md und docs/admin-page.md geändert. Der Plan nennt in Task 3 nur admin-page.md als mögliche Ergänzung; formats.md kam als zweite Lücke aus dem Faktencheck und ist mit derselben Freigabe gedeckt."
offen:
  - "Alle drei Commits sind lokal, Push ist 47-18"
  - "Die Issue-Entwürfe in 47-ISSUES-SPAETER.md bleiben unveröffentlicht (eigene Freigabe je Issue, B2/B7)"
---

# 47-17: Release-Texte 1.7.2

Der CHANGELOG trägt 1.7.2 in drei Sprachen mit genau denselben vier Punkten, die READMEs sind in allen drei Sprachen gegen den Kandidaten geprüft und bleiben unverändert, und die zwei Lücken, die der Bericht dabei gefunden hat, sind in der Doku geschlossen. Jeder Text hat seine eigene Freigabezeile.

## Was der Faktencheck getragen hat

Nicht Textgefühl, sondern der Diff: seit v1.7.1 hat sich der Produktcode an fünf Dateien bewegt, alle im Container (`extract/pdf.py`, `nc/files.py`, `store/repo.py`, `store/schema.sql`, `worker/reconcile.py`), und unter `php/` ist kein Produktcode berührt (`php/lib`, `php/templates`, `php/src`, `php/l10n` unverändert; geändert sind nur `appinfo/info.xml`, der phpunit-Bump in `composer.json`/`composer.lock` unter `require-dev` und die Werkzeugstände unter `php/tools/`). Damit kann sich keine Aussage über Oberfläche, Schalter, Hilfetexte oder Sprachlisten geändert haben, und genau diese Aussagen füllen die Fähigkeitsliste der READMEs. Geprüft wurde zusätzlich Zeile für Zeile, Ergebnis in der Tabelle von 47-README-PRUEFUNG.md.

Die beiden Lücken waren keine Fehler, sondern Fehlstellen: `docs/formats.md` hatte keinen PDF-Abschnitt und nannte `skipped(encrypted)` nur für ZIP, DOC und XLS, und `docs/admin-page.md` erklärte den Nenner über Storages und Einbindungen, ohne zu sagen, dass mehrere Team Folders auf einem gemeinsamen Speicher darin als eine Zeile stehen.

## Freigabezeilen dieses Plans

```
Freigabe Changelog 47-17: "Wie vorgelegt" ... Entscheid: ja
Entscheid Tag-Datum 47-17: "2026-12-10" ... Entscheid: 2026-12-10
Freigabe README 47-17: "Beide Sätze nachziehen" ... Entscheid: ja
```

## Self-Check: PASSED

- `## [1.7.2] - 2026-12-10` als neueste Überschrift in allen drei Changelogs: ok
- je vier Listenpunkte in EN, DE und FR (Gate test_translated_sections_carry_every_item): ok
- `#64` in allen drei Dateien, kein closes/fixes/resolves/schließt/corrige vor einer Nummer: ok
- Linkzeile `compare/v1.7.1...v1.7.2` in CHANGELOG.md: ok
- keine Gedankenstriche und keine Tabs in den Changelogs, den READMEs und den zwei Doku-Dateien: ok
- Umlaut-Audit der neuen deutschen Texte (Changelog-Abschnitt und Admin-Doku-Absatz): kein Befund
- 11 Tests der Plan-Gates und 724 Tests der fünf Gates, die die zwei Doku-Dateien lesen, exit=0
- Arbeitsbaum sauber, kein Push
