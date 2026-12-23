# Freigaben Phase 50

Format wie in Phase 47. Zeiten in Ortszeit (UTC+1).

Freigabe Umsetzung PR 84 50-00: "Deine Empfehlung zu 84 umsetzen, dann clearen wir" (2026-12-23 01:45, Claude-Code-Chat) Entscheid: ja, Sichtprüfung vorbereiten
Freigabe Merge PR 84 50-00: "Ok Go Empfehlung" (2026-12-23 03:10, Claude-Code-Chat, nach Vorlage der Übersicht mit 56 Bildern bei 320 und 375 px) Entscheid: ja, Squash ohne Co-Authored-By-Zeilen

## Ergebnis

- KAT-05: PR 84 liegt als ein Squash-Commit auf main (fdb6c1b7, Autor foolfitz, keine Co-Authored-By-Zeile). zh_TW.json und zh_TW.js tragen dieselben 387 Einträge (am 23.12.2026 verglichen), docs/l10n-chinese.md ist im selben Commit nachgezogen. CI auf main zu fdb6c1b7: acht Workflows grün, 33 Jobs bestanden, 2 übersprungen (laufen bei einem Push nie).
- Baumhash: PHP_TREE_HASH_TODAY nimmt nur php/**/*.php, PR 84 ändert dort keine Datei. Die Konstante bewegt sich nicht, ein Nachzug war nicht nötig; das beantwortet die offene Planungsfrage aus Kriterium 4.
- KAT-06: 56 Bilder und Messungen bei 320 und 375 px, scrollWidth überall gleich clientWidth, nichts abgeschnitten.

## Abweichungen vom Wortlaut

- Der Owner hat die Bilder gesehen und danach den Merge freigegeben; eine gemeinsame Live-Sitzung im Browser gab es nicht.
- Gezeigt sind 13 von 18 Texten, 5 davon mit nachgestelltem Zustand. Nicht gezeigt sind die Nummern 9, 10, 11, 12 und 16, sie brauchen ein laufendes Backend. Sie gehören in den Volltest vor dem Release (Phase 51).
- Phase 50 lief vor Phase 48; die Roadmap erlaubt den Tausch.
