# Backlog: Fundstellen-Ansicht, hochgestuft auf das erste Feature nach 1.8.0

**Owner-Entscheid 21.12.2026.** Die am 15.12.2026 beschlossene Fundstellen-Ansicht ist nicht
laenger ein Kandidat unter mehreren, sondern das **erste Feature nach dem 1.8.0-Release**.

## Worum es geht (Stand 15.12.2026, unveraendert)

Ein Klick auf einen Treffer zeigt die Trefferseite mit markiertem Suchbegriff, wie die
iOS-Dateien-App. Bauweise als Ansatz, nicht als Plan: Positionen NICHT in den Index, sondern
on-demand. Das Backend rendert die Trefferseite als PNG, holt die Wort-Boxen einmalig (Tesseract
TSV oder hOCR bei Scans und Bildern, direkte Positionen bei Text-PDFs) und liefert Rechtecke; die
Oberflaeche ist eine kleine Fundstellen-Seite, die Rechte laufen ueber die PHP-App. Das
Overlay-Muster (Backend-PNG plus Rechtecke in PDF-Punkten) ist in der PII-App erprobt.
Nebenprodukt: ein Knopf "Text kopieren" aus dem OCR-Text.

## Warum die Hochstufung, mit Beleg

Der naechstbeste Wettbewerber hat diese Faehigkeit gerade geraeumt.

Astrolabe (`cbcoutinho/astrolabe`, AGPL-3.0) hatte in seinem Chunk-Viewer genau das, was hier
gebaut werden soll: in der Vergleichstabelle seiner eigenen ADR steht fuer den alten Viewer
"PDF (page + bbox)". Dieser Viewer wurde am **02.12.2026 entfernt**
(`adr/0001-mcp-app-viewer-replaces-chunk-viewer.md`). Nachfolger ist ein portables MCP App, und
dazu nennt dieselbe Tabelle "PDF; other files show only excerpts in a drawer", also keine
Markierung der Fundstelle mehr. Der Store-Screenshot `03-chunk-viewer-open.png` zeigt ein Feature,
das die App nicht mehr hat.

Damit ist die Fundstellen-Ansicht kein Gleichzieh-Feature, sondern eine Luecke, die sonst niemand
im Nextcloud-Umfeld besetzt.

## Nicht nachbauen

- **Den Chunk-Viewer selbst.** Sein Erfinder hat ihn verworfen, weil er Astrolabe-eigenes Vue ist
  und dem Nutzer nicht in andere Hosts folgt.
- **Den 3D-PCA-Vektorplot.** Schauwert fuer Screenshots, kein Nutzen fuer jemanden, der ein
  Dokument sucht.

## Schon gebaut, nicht erneut vorschlagen

| Gedacht als Idee | Liegt bereits vor |
|---|---|
| Aehnliche Dokumente zu einem Treffer | `backend/src/findling/api/similar.py` und `php/lib/Service/SimilarOutcome.php`, Link an jedem Treffer der Ergebnisseite (CHANGELOG) |
| Volltext und Semantik gewichtet verschmelzen | RRF mit k=60, Fenster `SEARCH_RRF_WINDOW` (`docs/embeddings.md`) |
| Textauszug zum Treffer | `/snippets`, Hervorhebung als Zeichen-Offsets statt Markup |

## Offen, ausdruecklich nicht behauptet

Ob Notes-Dateien (`.md` und `.txt` unter `/Notes`) tatsaechlich im Index landen, ist bisher nur aus
`docs/formats.md` abgeleitet und **nicht auf einer Instanz gemessen**. Astrolabe bewirbt Notizen
prominent. Bestaetigt die Messung es, ist das ein Satz im Store-Text und kein Bauauftrag.
