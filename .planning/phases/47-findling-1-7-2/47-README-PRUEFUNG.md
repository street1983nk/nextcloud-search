# README-Faktencheck vor 1.7.2 (47-17, Owner-Regel 12.11.)

Stand: 2026-12-09, lokaler Kopf mit dem Bump aus 47-16 (php und backend `<version>1.7.2</version>`, `<image-tag>1.7.2</image-tag>`, `nextcloud min-version="33" max-version="35"`). Geprüft: README.md (DE), README.en.md (EN), README.fr.md (FR), jede Aussage zu Team Folders, Groupfolders, Abdeckung, Version, Anforderungen, Sprachen und Dateitypen gegen den Kandidaten.

Grundbefund, der die Prüfung trägt: der Produktcode hat sich seit v1.7.1 an genau fünf Dateien bewegt, alle im Container.

```
$ git diff --stat v1.7.1..HEAD -- backend/src/findling php/lib php/templates
 backend/src/findling/extract/pdf.py      |  44 ++-
 backend/src/findling/nc/files.py         |  20 +-
 backend/src/findling/store/repo.py       | 155 +++++++++--
 backend/src/findling/store/schema.sql    |  34 +++
 backend/src/findling/worker/reconcile.py | 449 +++++++++++++++++++++++++++++--
 5 files changed, 650 insertions(+), 52 deletions(-)
```

Unter `php/` ist kein Produktcode berührt: `php/lib`, `php/templates`, `php/src` und `php/l10n` sind seit v1.7.1 unverändert (`git diff --name-only v1.7.1..HEAD -- php/` nennt nur `appinfo/info.xml`, `composer.json`, `composer.lock` und die vier Dateien unter `php/tools/`; der composer-Teil ist ein phpunit-Bump 11.5.57 auf 11.5.58 unter `require-dev`, also Testwerkzeug). Damit hat sich keine Oberfläche, kein Schalter, kein Hilfetext und keine Sprachliste geändert. 1.7.2 ist ein Hotfix am Abgleich (#64) plus der PDF-Fix von Akjo4712 (#67, PR #75). Messzahlen und Architektur sind seit 1.7.0 unverändert und wurden nicht neu gemessen.

| Datei | Zeile | Aussage | Beleg | Ergebnis |
|---|---|---|---|---|
| README.md | 26 bis 51 | Fähigkeitsliste, darunter Ausschlüsse, Leistungsprofile, Suchmodell, neun Oberflächensprachen, Suchsprachen | php-Produktcode seit v1.7.1 unberührt; `ls php/l10n/*.json` = 9 Dateien, ohne de_DE und mit en als Quelle neun Sprachen | stimmt |
| README.md | 29 bis 32 | Texterkennung in zehn Sprachen, voreingestellt DE, EN, FR | OCR-Code (`backend/src/findling/extract/ocr.py`, `ocr_quality.py`, Sprachliste in `config.py`) seit v1.7.1 unberührt, der Diff oben nennt keine dieser Dateien | stimmt |
| README.md | 38 | Ordner oder Muster wie *.photoslibrary ausschließen | Regelfelder unverändert (`php/lib`, `php/templates`, `php/src` unberührt) | stimmt |
| README.md | 43 bis 49 | drei Punkte "ab 1.7.0" (externe Speicher einzeln, freie Plätze, Traditionelles Chinesisch) | unverändert seit 1.7.0 | stimmt |
| README.md | 65 bis 67 | Dateitypen: PDF (auch gescannt), Office, OpenDocument, Text, Mails, ZIP, Bilder per Texterkennung | Liste unverändert; der PDF-Fix erweitert keine Typliste, er nimmt nur ein falsches Urteil zurück (Eigentümerkennwort) | stimmt |
| README.md | 73 | Nextcloud 33 bis 35 mit AppAPI | `nextcloud min-version="33" max-version="35"` in beiden info.xml | stimmt |
| README.md | 74 bis 90 | RAM, Messwerte, CPU, Leistungsprofile | keine Code- oder Profiländerung seit 1.7.0; die Messwerte nennen Datum und Quelle | stimmt |
| README.md | 106 bis 108 | Unterschiedliche Major- oder Minor-Version: Suche antwortet mit nichts | 1.7.1 und 1.7.2 teilen Major und Minor, der Fall greift beim Patch nicht | stimmt |
| README.md | 127 bis 128, 132 bis 137 | Index liegt im App-Volume, nichts verlässt die Instanz, Dateien werden nie verändert | der PDF-Fix liest nur, er entsperrt nichts und schreibt keine Datei zurück (`extract/pdf.py`: pdfium wird mit leerem Kennwort gefragt) | stimmt |
| README.en.md | 24 bis 50, 63 bis 71 | dieselben Punkte auf Englisch, "from 1.7.0" | wie DE, Zeile für Zeile gegengelesen | stimmt |
| README.fr.md | 26 bis 56, 67 bis 76 | dieselben Punkte auf Französisch, "à partir de 1.7.0" | wie DE, Zeile für Zeile gegengelesen | stimmt |
| alle drei | ganz | keine Aussage zu Team Folders auf einem gemeinsamen Speicher und keine zur Abdeckung geteilter Speicher | `grep -iE "team.?folder|groupfolder|abdeckung|coverage|couverture"` über die drei READMEs: kein Treffer außer den Zeilen oben | stimmt, es gibt nichts zu berichtigen |

Ergebnis: **keine falsche und keine veraltete Aussage in den drei READMEs.** Der Hotfix #64 stellt ein Verhalten her, das die READMEs ohnehin versprechen (die Suche findet die Dateien der Instanz), und nennt keine neue Fähigkeit. Nach der Owner-Regel "kurze Faktenliste" gehört er deshalb ins CHANGELOG, nicht in die READMEs. Der PDF-Fix nimmt ein falsches Urteil für einen Randfall zurück; die Typliste der READMEs nannte ihn nie.

## Vorschläge (nur mit Freigabe README 47-17)

1. **READMEs: keine Änderung.** Belegt oben, Zeile für Zeile.
2. **docs/formats.md (optional, keine README):** Die Datei hat keinen eigenen PDF-Abschnitt und nennt das Urteil `skipped(encrypted)` nur für ZIP, DOC und XLS. Ein Satz, dass ein PDF mit ausschließlich Eigentümerkennwort ab 1.7.2 gelesen wird und ein PDF mit Benutzerkennwort weiter übersprungen bleibt, würde die Lücke schließen. Die Aussage ist heute nicht falsch, sie fehlt.
3. **docs/admin-page.md (optional, keine README):** Der Abschnitt zur Abdeckung (Zeilen 143 bis 190) erklärt den Nenner über Storages und Einbindungen, sagt aber nicht, dass mehrere Team Folders auf EINEM Speicher im Nenner als eine Zeile stehen. Das ist der Stand von 1.7.1 und bleibt nach E-47-12 so; der Issue-Entwurf dazu liegt in 47-ISSUES-SPAETER.md, Punkt 1. Ein Satz an dieser Stelle würde die bekannte Grenze benennen, statt sie dem Leser zu überlassen.

Beide optionalen Punkte sind Doku, nicht Release-Text, und können ohne Weiteres auch nach 1.7.2 kommen.
