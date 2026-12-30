# Die Store-Texte beider Apps, in einer Quelle

Die `info.xml` ist die Registrierung im App Store, und sie ist zweimal
vorhanden, einmal je Hälfte. Ein dreisprachiger Text, der in zwei XML-Dateien
gepflegt wird, läuft auseinander, sobald jemand nur eine der beiden anfasst.
Die Nachzieh-Regel aus D-12, nach der jede Änderung an einem Text alle drei
Sprachen mitnimmt, braucht deshalb einen Ort, an dem alle drei Fassungen
nebeneinander stehen und vergleichbar sind. Das ist diese Datei.

Die Texte unten sind die Vorlage, aus der beide `info.xml` ihre Elemente
beziehen, wortwörtlich. Wer hier etwas ändert, ändert es in der zugehörigen
`info.xml` mit; `backend/tests/test_store_metadata.py` prüft mechanisch, was
sich daran mechanisch prüfen lässt.

## Die Regeln, die für jeden Text unten gelten

| Regel | Woher sie kommt |
|---|---|
| `name` und `summary` sind höchstens 128 Zeichen lang | `l10n-string` in der Store-XSD |
| `description` hat keine Längengrenze, darf aber nicht leer sein | `l10n-text` über `non-empty-string` |
| Sprachcode ist `de`, `fr` oder gar keiner; `de_DE` ist kein gültiger Wert | die Liste in `l10n-code` |
| Diese Regel gilt für die Store-Texte in `info.xml` und **nicht** für die Übersetzungskataloge unter `php/l10n/`. Dort ist `de_DE` gültig und seit dem 09.09.2026 auch vorhanden: Nextcloud führt `de` und `de_DE` als zwei Sprachen im Nutzerprofil, und eine App ohne `de_DE` ist für jeden untranslated, der die Sie-Form gewählt hat | die zwei Listen sind zwei Dinge; Befund B der Abnahme von Phase 9 |
| Je Elementart darf ein Sprachcode nur einmal vorkommen | `uniqueNameL10n`, `uniqueSummaryL10n`, `uniqueDescriptionL10n` |
| Kein Element bleibt leer | ein leeres Element löst beim Upload einen Serverfehler aus, gemessen am Schwesterprojekt |
| Keine Backticks und keine Tabellen in einer Beschreibung | der Store rendert Markdown anders als das Repository |
| Keine Gedankenstriche, keine Emojis, echte Umlaute, echte Akzente | die Typografie-Regel dieses Projekts |
| Genau EIN Satz Querverweis auf den MCP Connector | D-12 erfüllt seit 07.09.2026: der Content-Hit-Fidelity-Test (Connector-PR #2) misst die Rechte-Treue |
| Genau ein discussion-Element je info.xml, URL des Forum-Threads 249775 | STORE-02, D-37-07 |

Die englische Fassung steht in einem Element **ohne** `lang`-Attribut. Die XSD
setzt für ein fehlendes Attribut den Vorgabewert `en` ein, ein zusätzliches
`lang="en"` wäre also ein doppelter Sprachcode und würde die Eindeutigkeit
verletzen.

## Zum Vokabular öffentlicher Artefakte

Seit Plan 06.1-13 führt dieses Repository ein Vokabular-Gate. Es steht in
`backend/tests/test_store_metadata.py` neben den übrigen Store-Zusicherungen,
und seine Reichweite ist Entscheidung E-H2 vom 06.09.2026: Die Regel gilt für
deutsche Prosa in den öffentlichen Texten, der englische Fachausdruck in einem
technischen Kommentar einer ausgelieferten Datei ist ausdrücklich ausgenommen.
Die Ausnahme steht im Kopf des Gates und wird von einem eigenen Fall belegt,
damit sie beim nächsten Streit nicht nur behauptet ist. Bis zum 04.09.2026 gab
es keine solche Prüfung; das war der Befund DI-05-32, und er ist mit E-H2
geschlossen.

Der gesperrte Projektbegriff für einen Aufbewahrungsort kommt in der deutschen
und in der französischen Fassung unten nicht vor: sie sprechen von einer
Sicherung, von komprimierten Dateien und vom Quellcode, wo eine naheliegende
Formulierung ihn benutzt hätte. Die englische Fassung bräuchte ihn als
Dateityp-Bezeichnung, kommt unten aber ebenfalls ohne aus, weil keiner der
sechs Texte einzelne Dateitypen aufzählt. Diese Datei zählt im Gate mit jeder
Zeile, nicht nur mit ihren deutschen Absätzen; welche Zählung ein Fall benutzt,
sagt er selbst.

## Die Form der Texte, Owner-Entscheid vom 07.09.2026

Die erste eingereichte Fassung (1.0.0) trug den Messbericht im Store-Text und
war damit ein Vielfaches so lang wie die Beschreibungen vergleichbarer Apps.
Der Owner hat am 07.09.2026 entschieden: Die Store-Beschreibung ist eine kurze
Faktenliste aus genau drei Blöcken, was die App kann, welche Dateitypen sie
liest, und was sie an Hardware braucht (RAM, CPU, Architekturen,
Nextcloud-Fenster). Keine Messgeschichten, keine Erzählabsätze. Die
Dateitypenliste kommt aus der Allowlist in
`backend/src/findling/extract/dispatch.py`, die Hardware-Zeilen aus den
Messungen; wer die Zahlen will, findet sie in `docs/performance.md` und
`docs/embeddings.md`.

Der gemessene Satz von Plan 06-11 lebte seit diesem Entscheid nur noch in
`README.en.md`, und das Gate `test_store_metadata.py` band ihn dort fest.
Im Store-Text stand als einzige Zahl die schlichte Hardware-Zusage (4 GB
genügen, harte 2-GB-Grenze, gemessen), und die Herkunftsregel bleibt: keine
Zahl im Text, die nicht im Quellcode belegt ist, gerundet wird nichts.

## Nachtrag vom 11.09.2026: die eine Kernzahl im Store-Text

Der Owner hat am 11.09.2026 die Fassung B des Entwurfs unten gewählt. Die
RAM-Zeile beider Hälften nennt seitdem zusätzlich die Grundlast im Leerlauf mit
103,2 MB, dreisprachig, und sonst ändert sich an den sechs Texten nichts. Die
Kurztext-Regel bleibt gewahrt, weil es bei genau einer Zahl bleibt. Der datierte
Alt-Neu-Vergleich (691,8 MB auf 103,2 MB, minus 85,1 Prozent, gemessen am
10.09.2026) steht in allen drei READMEs und nicht im Store-Text, und die
Mess-Vorbehalte stehen im Bericht und in `docs/performance.md` (D-06, D-08).

Mit derselben Entscheidung ist der Messsatz dreisprachig geworden: er steht seit
dem 11.09.2026 in `README.en.md`, `README.md` und `README.fr.md`, und
`scan_measured_sentence` hält alle drei Wortlaute fest, je ein Aufruf je Datei.
Die Gleichläufigkeit der drei READMEs ist damit eine Maschine und keine Regel
mehr.

## Nachtrag vom 21.09.2026: die Messzahl der Fassung 1.2.0 (Entscheid E1)

Entscheid E1 der Phase 16 ist gesperrt: **731,9 MB nach Nutzung ersetzt die
103,2 MB an allen neun Stellen**, also in den sechs Store-Texten und in den
drei READMEs. Die Messgröße ist dabei eine andere geworden, und das ist der
ganze Punkt dieses Nachtrags: 103,2 MB war die Grundlast im Leerlauf mit nie
geladenem Modell, 731,9 MB ist der residente Stand des Containers, nachdem
einmal eingebettet und wieder entladen wurde. Herkunft: Marke C der Messung
vom 21.09.2026, Rohdatei
`docs/measurements/2026-09-v12-messung/rohdaten/94b-grundlast-rueckkehr.txt`,
gefahren auf einer AWS `m7g.large` mit nativem arm64 gegen das ausgelieferte
v1.2-Abbild, gerechnet über `anon` aus `memory.stat`. Die Begründung des
Owners: das ist die Zahl, die ein Selfhoster auf seiner 4-GB-Box wirklich
sieht, und sie verschweigt den Bodensatz nicht.

Die Kurztext-Regel bleibt gewahrt, weil es bei genau einer Messzahl je Text
bleibt. Die 4 GB und die harte 2-GB-Grenze sind Anforderungen und keine
Messzahlen; die 103,2 kommt in keinem der sechs Texte mehr vor, statt neben
der neuen Zahl zu stehen.

**Stand dieser Datei:** Die sechs Texte unten sind die Fassung 1.4.0, vom
Owner am 06.10.2026 abgenommen (Abschnitt "Entwurf 1.4.0 (Phase 29)") und in
Plan 29-12 am 06.10.2026 wörtlich in beide `info.xml` übernommen. Vorlage und
beide `info.xml` sind damit wortgleich; ein Unterschied zwischen ihnen ist
Drift. Die Messzahl ist 730,2 MB (D-09), in den sechs Texten und in den drei
READMEs. Der Entwurf mit allen Gegenüberstellungen steht unten im Abschnitt
"Entwurf 1.4.0 (Phase 29)", der vorige im Abschnitt "Entwurf v1.3.0".

---

# App 1: `findling` (PHP-Begleit-App, Store-Bereich "Apps")

## `<name>`

| Sprache | Element | Text |
|---|---|---|
| Englisch | `<name>` | Findling Search |
| Deutsch | `<name lang="de">` | Findling Suche |
| Französisch | `<name lang="fr">` | Findling Recherche |

Seit 1.5.1 trägt der Store-Name den Zusatz der jeweiligen Sprache (Owner-Entscheid
vom 22.10.2026, Abschnitt "Release 1.5.1" unten). Der Eintrag in der Navigation
(`<navigation><name>`) heißt weiterhin "Findling", ebenso die Oberfläche. Bis
1.5.0 lautete der Name in allen drei Sprachen "Findling". Er steht
dreimal da: die Nachzieh-Regel prüft, ob eine Elementart eine Sprache
verloren hat, und eine Elementart, die nur eine Sprache führt, wäre von einer,
die zwei davon eingebüßt hat, nicht zu unterscheiden. Der eingefrorene Name
steht in `docs/store-identity.md` und wird hier nicht neu erfunden.

## `<summary>`

| Sprache | Element | Text | Länge |
|---|---|---|---|
| Englisch | `<summary>` | Zero-config full text, OCR and semantic search for your files | 61 von 128 |
| Deutsch | `<summary lang="de">` | Volltextsuche, Texterkennung und semantische Suche ohne Konfiguration | 69 von 128 |
| Französisch | `<summary lang="fr">` | Recherche plein texte, OCR et recherche sémantique sans configuration | 69 von 128 |

## `<description>` (Englisch, ohne `lang`-Attribut)

What Findling does:
- Full text search in the normal Nextcloud search bar
- OCR for scanned PDFs and images: nine languages available, German, English and French are the default
- Semantic search: finds documents through paraphrases
- Every result is permission-checked by Nextcloud
- No configuration: the first index run starts on its own
- Performance profiles: Economy by default, Standard and Performance after a pre-check of the hardware
- Search model: int8 built in, the more accurate fp32 can be downloaded once under Standard and Performance
- Privacy: everything runs locally, no telemetry, nothing leaves your server
- Search languages: German and English by default, Spanish, Italian, Dutch and Portuguese available

Known limitations:
- Spanish: año and ano are treated as the same word
- Portuguese: spellings before and after the spelling reform are not unified
- Compound words are split for German and Dutch only
- French has no full text analysis chain for document text

Together with the [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forms the retrieval layer for your own RAG: AI assistants search your document contents with exactly the rights of the asking user, and no content leaves your server.

Supported file types:
- PDF (scanned too), DOCX, PPTX, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV
- Images through OCR: JPEG, PNG, TIFF, WebP

Requirements:
- Nextcloud 33 to 35, apps: AppAPI, Findling Backend (External Apps), Findling
- RAM: 4 GB is enough, 730.2 MB resident after an index run, under a hard 2 GB limit (measured)
- CPU: 2 cores are enough, amd64 and arm64

Without any change on your side, Findling keeps running as economically as before. Anyone with more hardware can use a profile to free at most half of the box (Standard profile) or everything but one core (Performance profile).

Enterprise support and paid add-ons: request a quote at admin@infranode.dev

## `<description lang="de">`

Was Findling kann:
- Volltextsuche über die normale Nextcloud-Suchleiste
- Texterkennung für gescannte PDFs und Bilder: neun Sprachen verfügbar, voreingestellt sind Deutsch, Englisch und Französisch
- Semantische Suche: findet Dokumente auch über Umschreibungen
- Jeder Treffer wird von Nextcloud rechtegeprüft
- Keine Konfiguration: der erste Indexlauf startet von selbst
- Leistungsprofile: Sparsam voreingestellt, Standard und Leistung nach einer Vorab-Prüfung der Hardware
- Suchmodell: int8 eingebaut, das genauere fp32 unter Standard und Leistung einmalig ladbar
- Datenschutz: alles läuft lokal, keine Telemetrie, nichts verlässt den Server
- Suchsprachen: Deutsch und Englisch voreingestellt, Spanisch, Italienisch, Niederländisch und Portugiesisch verfügbar

Bekannte Grenzen:
- Spanisch: año und ano gelten als dasselbe Wort
- Portugiesisch: Schreibweisen vor und nach der Rechtschreibreform werden nicht vereinheitlicht
- Zusammengesetzte Wörter werden nur für Deutsch und Niederländisch zerlegt
- Französisch hat keine eigene Analysekette für den Dokumenttext

Zusammen mit dem [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector) ergibt Findling die Retrieval-Schicht für Ihr eigenes RAG: KI-Assistenten durchsuchen Ihre Dokumentinhalte mit genau den Rechten des fragenden Nutzers, und kein Inhalt verlässt Ihren Server.

Unterstützte Dateitypen:
- PDF (auch gescannt), DOCX, PPTX, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV
- Bilder per Texterkennung: JPEG, PNG, TIFF, WebP

Anforderungen:
- Nextcloud 33 bis 35, Apps: AppAPI, Findling Backend (External Apps), Findling
- RAM: 4 GB genügen, 730,2 MB resident nach einem Indexlauf, unter einer harten 2-GB-Grenze (gemessen)
- CPU: 2 Kerne genügen, amd64 und arm64

Ohne Zutun läuft Findling unverändert sparsam wie bisher. Wer mehr Hardware hat, gibt per Profil höchstens die Hälfte der Box frei (Profil Standard) oder alles bis auf einen Kern (Profil Leistung).

Enterprise-Support und bezahlte Add-ons: Angebot anfordern unter admin@infranode.dev

## `<description lang="fr">`

Ce que Findling sait faire :
- Recherche plein texte dans la barre de recherche normale de Nextcloud
- Reconnaissance optique pour les PDF numérisés et les images : neuf langues disponibles, allemand, anglais et français par défaut
- Recherche sémantique : trouve les documents par des périphrases
- Chaque résultat est vérifié par Nextcloud selon vos droits
- Aucune configuration : la première indexation démarre d'elle-même
- Profils de performance : Économe par défaut, Standard et Performance après une vérification préalable du matériel
- Modèle de recherche : int8 intégré, le fp32 plus précis se télécharge une fois sous Standard et Performance
- Confidentialité : tout fonctionne localement, aucune télémétrie, rien ne quitte votre serveur
- Langues de recherche : allemand et anglais par défaut, espagnol, italien, néerlandais et portugais disponibles

Limites connues :
- Espagnol : año et ano sont traités comme le même mot
- Portugais : les graphies d'avant et d'après la réforme orthographique ne sont pas unifiées
- Les mots composés ne sont découpés que pour l'allemand et le néerlandais
- Le français n'a pas de chaîne d'analyse plein texte pour le contenu des documents

Avec le [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forme la couche de récupération de votre propre RAG : les assistants IA cherchent dans le contenu de vos documents avec exactement les droits de l'utilisateur qui demande, et aucun contenu ne quitte votre serveur.

Types de fichiers pris en charge :
- PDF (numérisés aussi), DOCX, PPTX, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV
- Images par reconnaissance optique : JPEG, PNG, TIFF, WebP

Prérequis :
- Nextcloud 33 à 35, applications : AppAPI, Findling Backend (External Apps), Findling
- RAM : 4 Go suffisent, 730,2 Mo résidents après une indexation, sous une limite stricte de 2 Go (mesuré)
- CPU : 2 cœurs suffisent, amd64 et arm64

Sans aucune intervention, Findling continue de fonctionner aussi sobrement qu'avant. Avec plus de matériel, un profil libère au plus la moitié de la machine (profil Standard) ou tout sauf un cœur (profil Performance).

Support entreprise et modules payants : demande de devis à admin@infranode.dev

---

# App 2: `findling_backend` (External App, Store-Bereich "External Apps")

## `<name>`

| Sprache | Element | Text |
|---|---|---|
| Englisch | `<name>` | Findling Backend |
| Deutsch | `<name lang="de">` | Findling Backend |
| Französisch | `<name lang="fr">` | Findling Backend |

Auch hier ein Eigenname, aus demselben Grund dreimal aufgeführt. Die App-Id
`findling_backend` und dieser Name sind in `docs/store-identity.md`
eingefroren.

## `<summary>`

| Sprache | Element | Text | Länge |
|---|---|---|---|
| Englisch | `<summary>` | Search backend for Findling: text extraction, OCR and the index | 63 von 128 |
| Deutsch | `<summary lang="de">` | Suchdienst für Findling: Textauszug, Texterkennung und der Index | 64 von 128 |
| Französisch | `<summary lang="fr">` | Service de recherche pour Findling : extraction de texte, OCR et index | 70 von 128 |

## `<description>` (Englisch, ohne `lang`-Attribut)

What Findling Backend is:
- The External App behind the Findling search app: text extraction, OCR and the search index
- Runs entirely inside your own instance and does nothing without the Findling app
- Never modifies your files
- Performance profile and search model are chosen on the admin page of the Findling app
- Privacy: everything runs locally, no telemetry, nothing leaves your server
- Search languages: German and English by default, Spanish, Italian, Dutch and Portuguese available

Known limitations:
- Spanish: año and ano are treated as the same word
- Portuguese: spellings before and after the spelling reform are not unified
- Compound words are split for German and Dutch only
- French has no full text analysis chain for document text

Together with the [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forms the retrieval layer for your own RAG: AI assistants search your document contents with exactly the rights of the asking user, and no content leaves your server.

Supported file types:
- PDF (scanned too), DOCX, PPTX, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV
- Images through OCR: JPEG, PNG, TIFF, WebP

Requirements:
- Nextcloud 33 to 35, apps: AppAPI, Findling Backend (External Apps), Findling
- RAM: 4 GB is enough, 730.2 MB resident after an index run, under a hard 2 GB limit (measured)
- CPU: 2 cores are enough, amd64 and arm64

Without any change on your side, Findling keeps running as economically as before. Anyone with more hardware can use a profile to free at most half of the box (Standard profile) or everything but one core (Performance profile).

Enterprise support and paid add-ons: request a quote at admin@infranode.dev

## `<description lang="de">`

Was Findling Backend ist:
- Die External App hinter der Such-App Findling: Textauszug, Texterkennung und der Suchindex
- Läuft komplett in Ihrer eigenen Instanz und tut ohne die App Findling nichts
- Verändert nie Ihre Dateien
- Leistungsprofil und Suchmodell werden in der Verwaltung der App Findling gewählt
- Datenschutz: alles läuft lokal, keine Telemetrie, nichts verlässt den Server
- Suchsprachen: Deutsch und Englisch voreingestellt, Spanisch, Italienisch, Niederländisch und Portugiesisch verfügbar

Bekannte Grenzen:
- Spanisch: año und ano gelten als dasselbe Wort
- Portugiesisch: Schreibweisen vor und nach der Rechtschreibreform werden nicht vereinheitlicht
- Zusammengesetzte Wörter werden nur für Deutsch und Niederländisch zerlegt
- Französisch hat keine eigene Analysekette für den Dokumenttext

Zusammen mit dem [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector) ergibt Findling die Retrieval-Schicht für Ihr eigenes RAG: KI-Assistenten durchsuchen Ihre Dokumentinhalte mit genau den Rechten des fragenden Nutzers, und kein Inhalt verlässt Ihren Server.

Unterstützte Dateitypen:
- PDF (auch gescannt), DOCX, PPTX, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV
- Bilder per Texterkennung: JPEG, PNG, TIFF, WebP

Anforderungen:
- Nextcloud 33 bis 35, Apps: AppAPI, Findling Backend (External Apps), Findling
- RAM: 4 GB genügen, 730,2 MB resident nach einem Indexlauf, unter einer harten 2-GB-Grenze (gemessen)
- CPU: 2 Kerne genügen, amd64 und arm64

Ohne Zutun läuft Findling unverändert sparsam wie bisher. Wer mehr Hardware hat, gibt per Profil höchstens die Hälfte der Box frei (Profil Standard) oder alles bis auf einen Kern (Profil Leistung).

Enterprise-Support und bezahlte Add-ons: Angebot anfordern unter admin@infranode.dev

## `<description lang="fr">`

Ce qu'est Findling Backend :
- L'External App derrière l'application de recherche Findling : extraction de texte, reconnaissance optique et index
- Fonctionne entièrement dans votre propre instance et ne fait rien sans l'application Findling
- Ne modifie jamais vos fichiers
- Le profil de performance et le modèle de recherche se choisissent dans la page d'administration de l'application Findling
- Confidentialité : tout fonctionne localement, aucune télémétrie, rien ne quitte votre serveur
- Langues de recherche : allemand et anglais par défaut, espagnol, italien, néerlandais et portugais disponibles

Limites connues :
- Espagnol : año et ano sont traités comme le même mot
- Portugais : les graphies d'avant et d'après la réforme orthographique ne sont pas unifiées
- Les mots composés ne sont découpés que pour l'allemand et le néerlandais
- Le français n'a pas de chaîne d'analyse plein texte pour le contenu des documents

Avec le [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forme la couche de récupération de votre propre RAG : les assistants IA cherchent dans le contenu de vos documents avec exactement les droits de l'utilisateur qui demande, et aucun contenu ne quitte votre serveur.

Types de fichiers pris en charge :
- PDF (numérisés aussi), DOCX, PPTX, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV
- Images par reconnaissance optique : JPEG, PNG, TIFF, WebP

Prérequis :
- Nextcloud 33 à 35, applications : AppAPI, Findling Backend (External Apps), Findling
- RAM : 4 Go suffisent, 730,2 Mo résidents après une indexation, sous une limite stricte de 2 Go (mesuré)
- CPU : 2 cœurs suffisent, amd64 et arm64

Sans aucune intervention, Findling continue de fonctionner aussi sobrement qu'avant. Avec plus de matériel, un profil libère au plus la moitié de la machine (profil Standard) ou tout sauf un cœur (profil Performance).

Support entreprise et modules payants : demande de devis à admin@infranode.dev

---

## Was in den sechs Texten oben bewusst nicht steht

Dieser Abschnitt ist die Begründung und gehört nicht in eine `info.xml`. Er
nennt den ausgeschlossenen Gegenstand beim Namen, weil eine Regel, die ihren
Gegenstand verschweigt, von niemandem nachgeprüft werden kann.

- **Nur EIN Satz zum MCP Connector, und keine RAG-Wortwahl.** Der
  Querverweis ist seit 07.09.2026 erlaubt (Fidelity-Test bestanden und
  gemergt), bleibt im Store aber ein einzelner Satz in schlichter Sprache;
  das RAG-Vokabular gehört in die READMEs, nicht in den Store (Begründung
  im Connector-BACKLOG BL-01).
- **Kein Vergleich mit einer anderen Suchlösung.** Eine App, die sich über die
  Konkurrenz definiert, sagt nichts über sich selbst.
- **Kein beworbenes Tokenlimit.** Die Abdeckungsaussage steht als Anteil im
  Text; der Deckel selbst ist keine beworbene Einstellung (D-01), und eine
  Tokenzahl sagt niemandem etwas.
- **Keine gerundete Verbesserung und keine Hochrechnung.** Jede Zahl in den
  Texten ist gemessen und steht mit ihrer Messreihe in `docs/performance.md`
  oder `docs/embeddings.md`; die datierte Vergleichszahl vom 05.09.2026 ist
  Teil der zwei ehrlichen Sätze und keine zweite Zusage.

---

# Entwurf v1.1.0, abgenommen am 11.09.2026

Dieser Abschnitt war der Entwurf, den der Owner vor der Einreichung gesehen hat.
Er bleibt als Begründung stehen, weil eine Entscheidung ohne die Fassungen, die
zur Wahl standen, später nicht nachvollziehbar ist. Er gehört zu Plan 11-09 und
legte genau zwei Entscheidungen vor, Teil 2 und Teil 3, dazu die französischen
Texte als zweiten Teil des FR-Gates (D-07). Die Abnahmezeile steht am Ende
dieses Abschnitts; die sechs Texte oben sind nachgezogen.

Jede Zahl unten stammt aus `docs/measurements/2026-09-vergleichsmessung-m7g/`
und nennt ihre Rohdatei. Gemessen am 09. und 10.09.2026 auf einer AWS
`m7g.large` mit nativem arm64, 4 GB Maschinenspeicher, harte Containergrenze
2 GiB.

| Größe | Vorwert v1.0 (Lauf 06-11 vom 05.09.2026) | v1.1 (10.09.2026) | Rohdatei |
|---|---|---|---|
| indexierte Dokumente | Vorwert 51.961 | **52.111** | `rohdaten/48-vektorbestand.txt` |
| Spitze des anonymen Speichers | Vorwert 1.813 MB | **1.764,2 MB** | `rohdaten/00-ende.txt`, aus `rohdaten/96-volllauf.csv` |
| Grundlast im Leerlauf | Vorwert 691,8 MB | **103,2 MB** | `rohdaten/94-grundlast.txt` |
| harte Grenze | 2 GiB | unverändert | `rohdaten/07-oom-beweis.txt` |

Eine Einordnung, damit die 52.111 nicht als veralteter Wert gelesen wird: Plan
11-06 hat auf derselben Box später 52.137 / 44 / 6 gemessen. Die Differenz von
39 Dateien ist der Referenzkorpus des Sprachfall-Kontos, der **nach** der
Vergleichsmessung hochgeladen wurde. Der Messsatz beschreibt den Lauf, den er
beschreibt, und behält deshalb die 52.111.

## Teil 1: Der Messsatz für README.en.md

Kein Entscheid, nur zur Durchsicht. Der bestehende Satz mit zwei getauschten
Werten, die harte Grenze bleibt. Diese Stelle ist die einzige maschinell
gehaltene: `MEASURED_SENTENCE` in `backend/tests/test_store_metadata.py` wird in
derselben Änderung nachgezogen, sonst ist das Gate rot.

> On a 4-GB ARM64 box with 52,111 indexed documents and the semantic search
> active, the container peaked at 1,764 MB of resident anonymous memory, under a
> hard 2 GB limit enforced by the kernel.

Darunter genau eine Zeile mit dem Vorher-Nachher der Grundlast, mit Datum und
Verweis auf den Bericht:

> Idle base load fell from 691.8 MB in v1.0 to 103.2 MB in v1.1, minus 85.1 per
> cent (measured 2026-09-10, method and raw data in docs/performance.md).

Zur Prozentzahl, damit sie nicht später auffällt: 588,6 von 691,8 MB sind
85,1 Prozent. Der Plan nennt "minus 85 Prozent", die Herkunftsregel dieses
Projekts rundet nichts, also steht hier 85,1. Wer die glatte Zahl vorzieht, sagt
es an diesem Checkpoint.

## Teil 2: Der Store-Text, Fassung A gegen Fassung B

Die Frage in einem Satz: Trägt die `info.xml` die eine neue Kernzahl, oder steht
sie nur im README, auf das der Store-Eintrag verweist?

Der Unterschied betrifft **eine Zeile in sechs Texten**, nämlich die RAM-Zeile im
Block Anforderungen beider Hälften, dreisprachig. Alles andere bleibt in beiden
Fassungen Wort für Wort so, wie es oben steht: die Faktenliste, die Dateitypen,
der eine Satz zum MCP Connector, der Datenschutzabsatz.

Der Verweis auf das README ist in beiden Fassungen derselbe und schon vorhanden:
der `<website>`-Eintrag beider `info.xml` zeigt auf das Repository und damit auf
`README.en.md`. Eine zusätzliche Verweiszeile im Beschreibungstext wäre eine
dritte Fassung und wird hier nicht vorgeschlagen.

### Fassung A: beide `info.xml` bleiben unverändert

Die eine Kernzahl steht im README, der Store-Eintrag verweist darauf. Das ist die
auslegungsärmste Lesart des Owner-Entscheids vom 07.09.2026, nach dem die
Store-Beschreibung eine kurze Faktenliste ohne Messgeschichte ist. Der Diff
beider `info.xml` bleibt leer, und der Grund steht mit Datum in dieser Datei.

Die RAM-Zeile, wörtlich, in beiden Hälften gleich:

> Englisch: RAM: 4 GB is enough, the container runs under a hard 2 GB limit (measured)
>
> Deutsch: RAM: 4 GB genügen, der Container läuft unter einer harten 2-GB-Grenze (gemessen)
>
> Französisch: RAM : 4 Go suffisent, le conteneur reste sous une limite stricte de 2 Go (mesuré)

### Fassung B: beide `info.xml` tragen die eine Kernzahl

Die Zeile mit den Anforderungen nennt zusätzlich die Grundlast im Leerlauf,
dreisprachig, und sonst ändert sich nichts. Die Kurztext-Regel bleibt gewahrt,
weil es bei genau einer Zahl bleibt. `docs/store-listing.md` zieht als Vorlage
nach, also stehen dieselben Worte in sechs Texten und in dieser Datei.

Die RAM-Zeile, wörtlich, in beiden Hälften gleich:

> Englisch: RAM: 4 GB is enough, 103.2 MB idle, under a hard 2 GB limit (measured)
>
> Deutsch: RAM: 4 GB genügen, 103,2 MB im Leerlauf, unter einer harten 2-GB-Grenze (gemessen)
>
> Französisch: RAM : 4 Go suffisent, 103,2 Mo au repos, sous une limite stricte de 2 Go (mesuré)

## Teil 3: Wird der Messsatz dreisprachig?

Heute trägt nur `README.en.md` den vollen Messsatz. `README.md` und
`README.fr.md` tragen die qualitative Zusage, und kein Gate hält die drei READMEs
gegeneinander: ihre Gleichläufigkeit ist heute eine Regel in `CLAUDE.md` und
keine Maschine.

Der Wortlaut für alle drei Sprachen, damit hier entschieden und nicht übersetzt
wird. Englisch steht schon so da, siehe Teil 1.

> Deutsch: Auf einer 4-GB-ARM64-Box mit 52.111 indexierten Dokumenten und
> aktiver semantischer Suche lag die Spitze des Containers bei 1.764 MB
> residentem anonymem Speicher, unter einer harten 2-GB-Grenze, die der Kernel
> durchsetzt.
>
> Französisch: Sur une machine ARM64 de 4 Go avec 52 111 documents indexés et la
> recherche sémantique active, le conteneur a atteint un pic de 1 764 Mo de
> mémoire anonyme résidente, sous une limite stricte de 2 Go imposée par le
> noyau.

Die Folge, in einem Satz: Wird der Messsatz dreisprachig, bekommt
`scan_measured_sentence` drei Wortlaute statt einem, je ein Aufruf je Datei, und
die Gleichläufigkeit der drei READMEs ist danach eine Maschine statt einer Regel
in `CLAUDE.md`. Bleibt er einsprachig, ändert sich am Gate nichts, und die
beiden anderen READMEs behalten ihre qualitative Zusage.

**Unabhängig von dieser Entscheidung** bekommen alle drei READMEs die datierte
Vorher-Nachher-Zeile zur Grundlast, weil D-06 den datierten Vergleich im README
verlangt:

> Deutsch: Die Grundlast im Leerlauf ist von 691,8 MB in v1.0 auf 103,2 MB in
> v1.1 gefallen, minus 85,1 Prozent (gemessen am 10.09.2026, Methode und
> Rohdaten in docs/performance.md).
>
> Französisch: La charge de base au repos est passée de 691,8 Mo en v1.0 à
> 103,2 Mo en v1.1, moins 85,1 pour cent (mesuré le 10.09.2026, méthode et
> données brutes dans docs/performance.md).

## Zum FR-Gate, zweiter Teil (D-07)

Kein Entscheid über eine Fassung, sondern die Lesepflicht des Owners. Der erste
Teil, der Katalog aus `fr.json` und `fr.js`, ist in Plan 11-05 abgenommen. Der
zweite Teil sind die Texte, die mit dem Release nach außen gehen:

- die beiden französischen `<summary>` oben, "Recherche plein texte, OCR et
  recherche sémantique sans configuration" und "Service de recherche pour
  Findling : extraction de texte, OCR et index"
- die beiden französischen `<description>` oben, vollständig, mit dem Satz zum
  MCP Connector und dem Absatz "Confidentialité"
- die französische RAM-Zeile aus Teil 2, in der gewählten Fassung
- `README.fr.md` vollständig, besonders "Prérequis", "Confidentialité" und
  "Mesures"
- die französische Grundlast-Zeile aus Teil 3, und bei "dreisprachig" auch der
  französische Messsatz

Die Wortwahl-Entscheide aus `docs/l10n-french.md` gelten unverändert: "le
service" für das Backend, "passage" für einen Lauf, "Mo" statt "MB",
"reconnaissance optique" für OCR.

## Was in den Entwürfen der Store-Texte bewusst nicht steht (D-08)

Dieser Abschnitt nennt die ausgeschlossenen Gegenstände beim Namen, weil eine
Regel, die ihren Gegenstand verschweigt, von niemandem nachgeprüft werden kann.
Er ist selbst kein Store-Text.

- **Die zehn Sprachfälle mit ihrem Ergebnis 6 von 10.** Erstmessung ohne
  v1.0-Entsprechung, und die Nachmessung vom 10.09. zeigt, dass der Messaufbau
  und nicht die Sprachverarbeitung die vier roten Fälle erzeugt hat. Gehört in
  den Bericht, Abschnitt d der Kernaussage, und in `docs/performance.md`.
- **Die Laufzeit von 26 h 37 min.** Sie ist eine Untergrenze, weil beim Anstoß
  schon 1.653 Dateien im Index lagen. Gehört in den Bericht.
- **Vier von fünf Laststufen regressiv.** Die Zusage steht auf Stufe 8 und hält,
  aber ihre Reserve fällt von 585,0 auf 374,5 ms. Gehört in den Bericht und in
  `docs/performance.md`.
- **`memory.events max` 21.939 und der Kaltstart über der Aufrufdecke.** Zwei
  Zahlen, die ohne ihre Methode das Gegenteil dessen sagen, was sie bedeuten.
  Gehören in den Bericht.

## Gegengelesen: die RAM-Budget-Tabelle in CLAUDE.md

Die Zeile "Tokenizer und Splitter, 544 MB" läuft **nicht** gegen die neue
Grundlastaussage. Dieselbe Zeile führt im Ruhezustand den Wert "0 bei faulem
Bau" und sagt im Klartext, dass die 544 MB erst beim ersten Chunkerlauf
anfallen, faul gebaut seit Plan 07-03. Die 103,2 MB sind die Grundlast im
Leerlauf mit nie geladenem Modell, also genau der Zustand, den die Spalte
Ruhezustand beschreibt. Kein Widerspruch, keine Änderung nötig. `CLAUDE.md`
wird in diesem Plan nicht angefasst: die Datei trägt GSD-verwaltete
Abschnittsmarken.

## Die Abnahme

Textabnahme: 2026-09-11, Fassung B, Messsatz dreisprachig, FR-Gate Teil 2 von 2 abgenommen (D-06, D-07, D-08)

Einreichung freigegeben: 2026-09-11 (D-10)

Eingereicht: 2026-09-11, Tag v1.1.0 auf 891bc6d, Release-Lauf 34573687101,
Submission-Lauf 34573857157, findling HTTP 201 und findling_backend HTTP 201

Das Release trägt genau vier Assets: findling.tar.gz (282.432 Byte),
findling.tar.gz.sig, findling_backend.tar.gz (28.524 Byte) und
findling_backend.tar.gz.sig. Eingereicht wurden genau diese, weil
store-submit.yml die Release-URL übergibt und nichts ein zweites Mal baut.

Vor der Einreichung geprüft und nicht angenommen (Pitfall 10): der
Manifestindex ghcr.io/street1983nk/findling_backend:1.1.0 liegt als
application/vnd.oci.image.index.v1+json mit linux/amd64
(sha256:a2b9aef78e321d582983…) und linux/arm64 (sha256:ae58d93005dc18849c3b…)
in der Registry, anonym abgefragt.

Gegenprobe von außen: apps.nextcloud.com/apps/findling und
apps.nextcloud.com/apps/findling_backend nennen beide 1.1.0. Die große
apps.json unter ?version=34.0.0 führte kurz nach der Einreichung noch bis
1.0.3, das ist ihr Cache und kein Befund; sie wird nicht im Minutentakt
abgefragt.

Freigegeben auf dem Release-Commit 891bc6d, mit allen sechs Workflows grün
(PHP 34571130182, Python 34571130132, Multi-arch 34571130185, Integration
34571130129, Resilience 34571130176, HaRP 34571130221 mit allen vier Ästen).
Das Auditfrontmatter weist `critical: 0` und `high: 0` aus, offen sind nur
LOW-Befunde. Zwei Punkte gehen ausdrücklich mit und sind keine Blocker:
DI-10-02, weil die Vorprüfung an demselben Antwortdeckel hängt wie die Fälle,
über die sie urteilen soll, und DI-11-06, das Fenster ohne Drift-Urteil
zwischen einem Update und dem ersten Blick auf die Einstellungsseite, mit
Zieladresse v1.2. Der stable35-RE-CHECK vom 16.09.2026 bleibt eigener
Merkposten; die Einreichung wartet nach D-10 nicht darauf.

Der Owner hat beide Fassungen im Wortlaut gesehen und Fassung B gewählt, den
Messsatz dreisprachig entschieden und die französischen Texte ohne Änderung
abgenommen. Zur Prozentzahl kam kein Einwand, es bleibt bei 85,1 Prozent, und
die 52.111 bleibt die Zahl des Laufs, den der Satz beschreibt. Was damit nach
außen geht, steht oben in den sechs Texten und in den drei READMEs; danach wird
es nicht mehr angefasst, weil der Store-Text unveränderlich mit dem Release
reist.

## Nachtrag vom 11.09.2026: der Angebot-anfordern-Kontakt

Nachtrag zu den Texten oben, auf ausdrücklichen Owner-Auftrag vom 11.09.2026
und damit die einzige Änderung an der abgenommenen Fassung B, die nach der
Abnahme noch vorgenommen wurde. Der Auftrag lautete wörtlich, einen
Angebot-anfordern-Link einzubauen; entschieden wurden der Ort (Store-Text,
die drei READMEs und das Store-Flag) und die Adresse admin@infranode.dev.

Je eine Zeile steht als eigener Absatz am Ende aller sechs Store-Texte:

- EN: Enterprise support and paid add-ons: request a quote at admin@infranode.dev
- DE: Enterprise-Support und bezahlte Add-ons: Angebot anfordern unter admin@infranode.dev
- FR: Support entreprise et modules payants : demande de devis à admin@infranode.dev

Die Adresse steht als Text und nicht als mailto-Verweis: der Store rendert
zwar Markdown-Links, und ob er einen mailto-Verweis genauso sauber ausgibt,
ist nicht geprüft. Eine Adresse, die als Text dasteht, funktioniert in jedem
Fall.

Dazu ein kurzer Abschnitt in allen drei READMEs, der sagt, was geplant ist,
und nicht, was es schon gibt: Findling bleibt AGPL, die bezahlten
Zusatzmodule und der Support mit zugesagten Reaktionszeiten sind geplant und
noch nicht verfügbar. Ein Fake-Door-Text, der etwas als gebaut ausgäbe, wäre
in dem Moment gelogen, in dem jemand darauf antwortet.

Der Messsatz ist unberührt: die neue Zeile nennt keine Messgröße, und die
85,1 Prozent und die 52.111 stehen unverändert dort, wo sie standen.

Nicht im Repository zu erledigen und deshalb hier nur benannt: das Flag
"Enterprise support" im Store-Konto, für beide Findling-Apps, nach der
Einreichung zu setzen, nach dem Muster des Connectors vom 24.08.2026.

**Nachgetragen am 21.09.2026, Plan 16-11:** Diese drei Zeilen standen seit dem
11.09.2026 in beiden `info.xml`, aber nicht in den sechs Texten oben, sondern
nur hier. Die Vorlage war damit an einer Stelle kürzer als das, was
ausgeliefert ist, und wer die sechs Texte wörtlich übernommen hätte, hätte die
Zeile gelöscht. Auf Owner-Entscheid vom 21.09.2026 steht sie jetzt als eigener
Absatz am Ende aller sechs Texte oben, im Wortlaut dieses Nachtrags und ohne
eine Silbe Änderung. Der Text der Apps ändert sich dadurch nicht, die Vorlage
wird nur deckungsgleich mit dem, was seit 1.1.0 im Store steht.

Abnahme des Nachtrags: 2026-09-11, Wortlaute EN, DE und FR wie eingebaut,
Commit fb371a0 (D-07)

Der Owner hat die drei Store-Zeilen und die drei README-Abschnitte im
Wortlaut gesehen und ohne Änderung abgenommen. Damit ist auch der
französische Teil dieses Nachtrags abgenommen, in derselben Disziplin wie
das FR-Gate vom selben Tag: keine französische Zeile geht ungesehen nach
außen.

---

# Entwurf v1.2.0, Plan 16-11, dem Owner vorgelegt am 21.09.2026

Dieser Abschnitt ist der Textentwurf, den der Owner vor der Einreichung von
1.2.0 sieht. Er steht hier und nicht in einer Planungsdatei, weil der
Store-Text mit dem Release reist und danach nicht mehr editierbar ist: die
Fassungen, die zur Wahl standen, gehören neben den Text, der gewonnen hat.
Geändert wird an vier Stellen, und jede hat ihre eigene Regel.

## Teil 1: die RAM-Zeile der sechs Store-Texte

Eine Zeile, sechsmal, dreisprachig. Alles andere der sechs Texte bleibt Wort
für Wort, wie es oben steht.

Alt (1.1.0, abgenommen am 11.09.2026):

> Englisch: RAM: 4 GB is enough, 103.2 MB idle, under a hard 2 GB limit (measured)
>
> Deutsch: RAM: 4 GB genügen, 103,2 MB im Leerlauf, unter einer harten 2-GB-Grenze (gemessen)
>
> Französisch: RAM : 4 Go suffisent, 103,2 Mo au repos, sous une limite stricte de 2 Go (mesuré)

Neu (Entwurf 1.2.0, oben schon eingesetzt):

> Englisch: RAM: 4 GB is enough, 731.9 MB resident after an index run, under a hard 2 GB limit (measured)
>
> Deutsch: RAM: 4 GB genügen, 731,9 MB resident nach einem Indexlauf, unter einer harten 2-GB-Grenze (gemessen)
>
> Französisch: RAM : 4 Go suffisent, 731,9 Mo résidents après une indexation, sous une limite stricte de 2 Go (mesuré)

Das Wort "im Leerlauf" ist bewusst verschwunden und durch die Messgröße
ersetzt: "resident nach einem Indexlauf" sind vier Wörter, und sie sagen
genau, wann die Zahl gilt. Ein Selfhoster liest daran ab, dass dies nicht die
Zahl direkt nach dem Start ist, sondern die des Containers, der einmal
gearbeitet hat. Die Spitze während des Laufs ist eine dritte Größe und steht
nicht im Store-Text, sondern im Messsatz der READMEs.

## Teil 2: die Sprachzeile der drei Texte der ersten Hälfte

Das Abbild trägt seit Plan 16-10 neun OCR-Sprachen statt drei, und der
Standard bleibt bei dreien. Ein Text, der neun Sprachen so nennt, als wären
sie alle eingeschaltet, wäre falsch; einer, der weiter drei nennt, verschweigt
sechs. Der Entwurf nennt beides in einer Zeile.

Alt:

> Englisch: OCR for scanned PDFs and images: German, English, French
>
> Deutsch: Texterkennung für gescannte PDFs und Bilder: Deutsch, Englisch, Französisch
>
> Französisch: Reconnaissance optique pour les PDF numérisés et les images : allemand, anglais, français

Neu (Entwurf 1.2.0, oben schon eingesetzt):

> Englisch: OCR for scanned PDFs and images: nine languages available, German, English and French are the default
>
> Deutsch: Texterkennung für gescannte PDFs und Bilder: neun Sprachen verfügbar, voreingestellt sind Deutsch, Englisch und Französisch
>
> Französisch: Reconnaissance optique pour les PDF numérisés et les images : neuf langues disponibles, allemand, anglais et français par défaut

Die neun Namen stehen absichtlich nicht im Store-Text: neun Sprachnamen in
einer Zeile sind länger als der Block, in dem sie stehen, und die Owner-Regel
vom 07.09.2026 will eine Faktenliste. Die Zahl neun ist keine Messzahl,
sondern ein Bestand, und bricht die Ein-Zahl-Regel deshalb nicht. Wer die
Namen sucht, findet sie in den READMEs und in der Beschreibung der Einstellung
`FINDLING_OCR_LANGUAGES`, beide unten im Wortlaut.

## Teil 3: die Grundlast-Zeile der drei READMEs

Heute steht dort ein Vergleich: 691,8 MB in v1.0 auf 103,2 MB in v1.1, minus
85,1 Prozent. **Dieser Vergleich trägt die neue Zahl nicht.** 103,2 MB war die
Grundlast im Leerlauf, 731,9 MB ist der residente Stand nach einem Indexlauf
mit entladenem Modell. Eine Prozentzahl zwischen zwei verschiedenen
Messgrößen wäre falsch, und zwar in die günstige Richtung falsch: sie
verspräche einen Rückgang, der so nie gemessen wurde. Die Zeile wird deshalb
nicht nachgerechnet, sondern ersetzt.

Alt:

> Englisch: Idle base load fell from 691.8 MB in v1.0 to 103.2 MB in v1.1, minus 85.1 per cent (measured 2026-09-10, method and raw data in docs/performance.md).
>
> Deutsch: Die Grundlast im Leerlauf ist von 691,8 MB in v1.0 auf 103,2 MB in v1.1 gefallen, minus 85,1 Prozent (gemessen am 10.09.2026, Methode und Rohdaten in docs/performance.md).
>
> Französisch: La charge de base au repos est passée de 691,8 Mo en v1.0 à 103,2 Mo en v1.1, moins 85,1 pour cent (mesuré le 10.09.2026, méthode et données brutes dans docs/performance.md).

Neu (Entwurf 1.2.0, Übernahme in Plan 16-12):

> Englisch: After an index run, with the model unloaded, the container sits at 731.9 MB of resident memory (measured 2026-09-21 on an m7g.large arm64 box against the shipped v1.2 image, method and raw data in docs/performance.md).
>
> Deutsch: Nach einem Indexlauf steht der Container mit entladenem Modell bei 731,9 MB residentem Speicher (gemessen am 21.09.2026 auf einer m7g.large mit arm64 gegen das ausgelieferte v1.2-Abbild, Methode und Rohdaten in docs/performance.md).
>
> Französisch: Après une indexation, le modèle déchargé, le conteneur reste à 731,9 Mo de mémoire résidente (mesuré le 21.09.2026 sur une machine m7g.large arm64 avec l'image v1.2 livrée, méthode et données brutes dans docs/performance.md).

Jede Sprache schreibt ihre Zahlen so, wie sie Zahlen schreibt: 731.9 MB
englisch, 731,9 MB deutsch, 731,9 Mo französisch. Der alte Vergleich
verschwindet nicht aus der Welt: er bleibt in `docs/performance.md` gültig für
die Bedingungen, unter denen er entstand (Messung vom 10.09.2026, Grundlast im
Leerlauf, Modell nie geladen), und er steht unten im Änderungsprotokoll mit
Datum.

## Teil 4: der Spitzen-Satz bleibt unverändert

Der Messsatz der drei READMEs nennt 52.111 Dokumente und 1.764 MB aus der
v1.1-Anfahrt. Er wird **nicht** angefasst, und das ist eine Entscheidung und
kein Vergessen: der v1.2-Lauf hat die Spitze eines Volllaufs nicht neu
gemessen. Wer die Dokumentzahl auf die 52.137 der v1.2-Box nachzöge, ohne die
Spitze mitzunehmen, mischte zwei Läufe in einem Satz, und der Satz behauptete
danach eine Messung, die es nicht gibt. Der nächste Leser, der an dieser
Stelle ansetzt, findet hier den Grund, warum die Zahl aussieht, als sei sie
stehen geblieben. `MEASURED_SENTENCE`, `MEASURED_SENTENCE_DE` und
`MEASURED_SENTENCE_FR` in `backend/tests/test_store_metadata.py` bleiben damit
ebenfalls unberührt.

## Teil 5: die Fundstellen, Stelle für Stelle

Zwei Listen, weil zwei verschiedene Angaben wandern. Maßgeblich ist der
Wortlaut und nicht die Stelle.

**Die Messzahl 731,9 MB, neun Stellen (Entscheid E1):**

| Datei | Sprache | Was dort steht |
|---|---|---|
| `php/appinfo/info.xml` | EN | die RAM-Zeile des Blocks Requirements |
| `php/appinfo/info.xml` | DE | die RAM-Zeile des Blocks Anforderungen |
| `php/appinfo/info.xml` | FR | die RAM-Zeile des Blocks Prérequis |
| `backend/appinfo/info.xml` | EN | dieselbe Zeile, zweite Hälfte |
| `backend/appinfo/info.xml` | DE | dieselbe Zeile, zweite Hälfte |
| `backend/appinfo/info.xml` | FR | dieselbe Zeile, zweite Hälfte |
| `README.en.md` | EN | die Grundlast-Zeile im Block Requirements |
| `README.md` | DE | die Grundlast-Zeile im Block Anforderungen |
| `README.fr.md` | FR | die Grundlast-Zeile im Block Prérequis |

**Die Sprachangabe, elf Stellen (aus Plan 16-10):** die drei Sprachzeilen aus
Teil 2 in `php/appinfo/info.xml`, dieselben drei in dieser Datei, die drei
Zeilen der READMEs und zwei Stellen in `backend/appinfo/info.xml`, nämlich der
Kommentar über dem OCR-Block und die Beschreibung von
`FINDLING_OCR_LANGUAGES`. Die Store-Texte der zweiten Hälfte zählen die
Sprachen nicht auf und bleiben unberührt.

Der Wortlaut der READMEs, dort dürfen die Namen stehen:

> Englisch: OCR for scanned PDFs and images: nine languages available (German, English, French, Spanish, Italian, Dutch, Portuguese, Danish, Estonian), German, English and French switched on by default
>
> Deutsch: Texterkennung für gescannte PDFs und Bilder: neun Sprachen verfügbar (Deutsch, Englisch, Französisch, Spanisch, Italienisch, Niederländisch, Portugiesisch, Dänisch, Estnisch), voreingestellt sind Deutsch, Englisch und Französisch
>
> Französisch: Reconnaissance optique pour les PDF numérisés et les images : neuf langues disponibles (allemand, anglais, français, espagnol, italien, néerlandais, portugais, danois, estonien), allemand, anglais et français activés par défaut

Der Wortlaut der zwei Stellen in `backend/appinfo/info.xml`, englisch, weil
die Datei dort englisch ist:

> Kommentar über dem OCR-Block: the engine and nine language models are inside the image, and German, English and French are switched on.
>
> Beschreibung von `FINDLING_OCR_LANGUAGES`, der eine Satz mit der Aufzählung: Only the languages this image carries are accepted, which today are deu (German), eng (English), fra (French), spa (Spanish), ita (Italian), nld (Dutch), por (Portuguese), dan (Danish) and est (Estonian); anything else is ignored with a warning in the log and never reaches the engine.

Der Rest beider Beschreibungen bleibt unverändert, besonders der Satz, dass
die Reihenfolge zählt und die erste Sprache am schwersten wiegt.

## Teil 6: die Store-Bilder, offene Frage Q-6 der Recherche

Kein Textentscheid, aber derselbe Termin. Die drei Bilder in `store/media/`
stammen vom 07.09.2026, also aus der 1.0.0-Zeit. Seitdem hat das Produkt drei
sichtbare Änderungen bekommen: die eigene Ergebnisseite mit Navigationseintrag
(Phase 9), die Filter- und Sortierzeile (Phase 13) und den sechsten
Engine-Zustand auf der Verwaltungsseite (Phase 14). `screenshot-admin.png`
zeigt die Verwaltungsseite in ihrem damaligen Stand.

- **a) Bilder bleiben.** Kein Aufwand, aber die Verwaltungsseite im Store
  zeigt einen Stand, den 1.2 so nicht mehr hat.
- **b) Bilder werden erneuert.** Eigener Plan in Welle 6, vor der Abgabe:
  Wegwerf-Aufbau, eigens erzeugter Bestand, Playwright, Sichtprobe.

Unabhängig von der Wahl wird die Größentabelle in `store/media/README.md`
nachgezogen: sie nennt bis heute die Größen der abgelösten Dateien, und diese
Wiedervorlage steht seit dem 07.09.2026 offen.

## Die Abnahme

Textabnahme 1.2.0: **2026-09-21, abgenommen im vorgelegten Wortlaut.** Der
Owner hat die sechs Texte und die drei README-Zeilen in allen drei Sprachen
gesehen und ohne Änderung abgenommen, einschließlich der neuen Messzahl, der
weggefallenen Prozentzahl und der Sprachzeile "neun verfügbar, drei
voreingestellt".

Zu Q-6, im Wortlaut: **"Bilder bleiben."** Es gibt keinen Plan für neue
Store-Bilder in dieser Phase. Die Größentabelle in `store/media/README.md` wird
unabhängig davon in Plan 16-12 nachgezogen, weil sie die Größen der abgelösten
Dateien nennt.

Zur Enterprise-Zeile, im Wortlaut: **in die sechs Texte aufnehmen**, damit die
Vorlage deckungsgleich mit beiden `info.xml` ist. Eingearbeitet am 21.09.2026,
Wortlaut unverändert, siehe den Nachtrag weiter unten.

Die Übernahme in beide `info.xml` und die drei READMEs ist Plan 16-12 und
findet nach dieser Abnahme statt.

---

# Entwurf v1.3.0, Plan 23-03, dem Owner vorgelegt am 27.09.2026

Dieser Abschnitt ist der Textentwurf, den der Owner vor der Einreichung von
1.3.0 sieht. Die sechs Texte oben tragen bis zur Übernahme weiter die Fassung
1.2.0, und beide `info.xml` und die drei READMEs ebenso; die wörtliche
Übernahme ist Plan 23-07 und findet erst nach der Abnahme statt. Wer in diesem
Fenster einen Unterschied zwischen diesem Abschnitt und einer `info.xml`
findet, hat den erwarteten Zwischenstand vor sich und keine Drift.

Gesperrt und hier nur umgesetzt sind vier Owner-Entscheide der Phase 23: D-05
(Changelog-Zeile mit Dank an budachst, Store-Text frei von #14), D-06 (vier
Grenzen als Kurzliste im Store-Text und wortgleich in der Doku), D-09 (die eine
Messzahl ist 730,2 MB) und D-11 (eine Faktenzeile zu den Indexsprachen direkt
vor der Grenzliste). Geändert wird in den sechs Texten an genau drei Stellen:
eine neue Zeile, ein neuer Block, eine getauschte Zahl. Alles andere bleibt
Wort für Wort, wie es oben steht.

## Teil 1: die Sprachzeile (D-11)

Eine Zeile je Text, als letzter Spiegelstrich des ersten Blocks ("What Findling
does:", "What Findling Backend is:" und ihre Gegenstücke), damit sie
unmittelbar vor dem neuen Grenzblock steht. Keine Zahl, keine Kürzel. Die
Zeile nennt den Werkzustand (Deutsch und Englisch voreingestellt) und die vier
zuschaltbaren Sprachen, so wie die OCR-Zeile seit 1.2.0 "verfügbar" und
"voreingestellt" trennt.

> Englisch: Search languages: German and English by default, Spanish, Italian, Dutch and Portuguese available
>
> Deutsch: Suchsprachen: Deutsch und Englisch voreingestellt, Spanisch, Italienisch, Niederländisch und Portugiesisch verfügbar
>
> Französisch: Langues de recherche : allemand et anglais par défaut, espagnol, italien, néerlandais et portugais disponibles

Die Suchsprachen und die OCR-Sprachen sind zwei Einstellungen
(`FINDLING_LANGUAGES` und `FINDLING_OCR_LANGUAGES`, siehe
`docs/language-analyzers.md`). Die erste Hälfte trägt deshalb beide Zeilen
nebeneinander: die OCR-Zeile sagt, welche Scans gelesen werden, die Sprachzeile,
in welchen Sprachen der Text danach durchsucht wird. Französisch steht in der
OCR-Zeile und nicht in der Sprachzeile, und genau diesen Unterschied erklärt
der vierte Grenzpunkt.

## Teil 2: die Known limitations (D-06)

Ein eigener Block im Listenstil der Beschreibung, direkt nach dem ersten Block
und vor dem Satz zum MCP Connector. Genau vier Spiegelstriche in dieser
Reihenfolge, ohne MB-Angabe, ohne Backticks, ohne Tabellen.

> Englisch:
>
> Known limitations:
> - Spanish: año and ano are treated as the same word
> - Portuguese: spellings before and after the spelling reform are not unified
> - Compound words are split for German and Dutch only
> - French has no full text analysis chain for document text
>
> Deutsch:
>
> Bekannte Grenzen:
> - Spanisch: año und ano gelten als dasselbe Wort
> - Portugiesisch: Schreibweisen vor und nach der Rechtschreibreform werden nicht vereinheitlicht
> - Zusammengesetzte Wörter werden nur für Deutsch und Niederländisch zerlegt
> - Französisch hat keine eigene Analysekette für den Dokumenttext
>
> Französisch:
>
> Limites connues :
> - Espagnol : año et ano sont traités comme le même mot
> - Portugais : les graphies d'avant et d'après la réforme orthographique ne sont pas unifiées
> - Les mots composés ne sont découpés que pour l'allemand et le néerlandais
> - Le français n'a pas de chaîne d'analyse plein texte pour le contenu des documents

Die Herkunft je Punkt, damit keiner behauptet ist: (1)
`docs/language-analyzers.md`, Absatz "`año` equals `ano`, a bought recall";
(2) derselbe Text, "No Portuguese orthographic unification"; (3) "Compounds are
German and Dutch" und `docs/dutch-analyzer.md`; (4) der Absatz über die zwei
Einstellungen am Anfang derselben Datei, der sagt, dass Französisch in diesem
Bau keine Kette hat. Die englische Liste steht zeichengleich in
`docs/language-analyzers.md` unter "Known limitations (short list, HART-05)",
damit das Gate aus Plan 23-07 beide Stellen vergleichen kann.

Die französische Typografie folgt den bestehenden FR-Texten: Leerzeichen vor
dem Doppelpunkt, wie in "Ce que Findling sait faire :" und "Prérequis :".

## Teil 3: die Messzahl (D-09)

731,9 MB wird an jeder Fundstelle zu 730,2 MB: englisch 730.2 MB, deutsch
730,2 MB, französisch 730,2 Mo. Die Messgröße bleibt dieselbe wie in 1.2.0,
nur das gemessene Abbild ist ein anderes: Marke C1 der v1.3-Anfahrt vom
26.09.2026, residenter Stand nach einem Einbettungszyklus und Ruhezeit mit
entladenem Modell, gerechnet über `anon` aus `memory.stat`, AWS `m7g.large`
mit nativem arm64 (`docs/performance.md`, Abschnitt "Die v1.3-Anfahrt vom
26.09.2026", Nachtrag "der Bodensatz im zweiten Zyklus", Rohdatei
`docs/measurements/2026-09-v13-messung/rohdaten/94c-bodensatz-zyklen.txt`).

Die RAM-Zeile der sechs Texte, alt und neu:

> Alt, Englisch: RAM: 4 GB is enough, 731.9 MB resident after an index run, under a hard 2 GB limit (measured)
>
> Neu, Englisch: RAM: 4 GB is enough, 730.2 MB resident after an index run, under a hard 2 GB limit (measured)
>
> Alt, Deutsch: RAM: 4 GB genügen, 731,9 MB resident nach einem Indexlauf, unter einer harten 2-GB-Grenze (gemessen)
>
> Neu, Deutsch: RAM: 4 GB genügen, 730,2 MB resident nach einem Indexlauf, unter einer harten 2-GB-Grenze (gemessen)
>
> Alt, Französisch: RAM : 4 Go suffisent, 731,9 Mo résidents après une indexation, sous une limite stricte de 2 Go (mesuré)
>
> Neu, Französisch: RAM : 4 Go suffisent, 730,2 Mo résidents après une indexation, sous une limite stricte de 2 Go (mesuré)

Die Zeile der drei READMEs, alt und neu. Mit der Zahl wandern das Datum und
das Abbild; das Wort "ausgelieferte" fällt weg, weil das gemessene v1.3-Abbild
das Abbild der Anfahrt ist und nicht das Release-Abbild 1.3.0:

> Alt, Englisch: After an index run, with the model unloaded, the container sits at 731.9 MB of resident memory (measured 2026-09-21 on an m7g.large arm64 box against the shipped v1.2 image, method and raw data in docs/performance.md).
>
> Neu, Englisch: After an index run, with the model unloaded, the container sits at 730.2 MB of resident memory (measured 2026-09-26 on an m7g.large arm64 box against the v1.3 image, method and raw data in docs/performance.md).
>
> Alt, Deutsch: Nach einem Indexlauf steht der Container mit entladenem Modell bei 731,9 MB residentem Speicher (gemessen am 21.09.2026 auf einer m7g.large mit arm64 gegen das ausgelieferte v1.2-Abbild, Methode und Rohdaten in docs/performance.md).
>
> Neu, Deutsch: Nach einem Indexlauf steht der Container mit entladenem Modell bei 730,2 MB residentem Speicher (gemessen am 26.09.2026 auf einer m7g.large mit arm64 gegen das v1.3-Abbild, Methode und Rohdaten in docs/performance.md).
>
> Alt, Französisch: Après une indexation, le modèle déchargé, le conteneur reste à 731,9 Mo de mémoire résidente (mesuré le 21.09.2026 sur une machine m7g.large arm64 avec l'image v1.2 livrée, méthode et données brutes dans docs/performance.md).
>
> Neu, Französisch: Après une indexation, le modèle déchargé, le conteneur reste à 730,2 Mo de mémoire résidente (mesuré le 26.09.2026 sur une machine m7g.large arm64 avec l'image v1.3, méthode et données brutes dans docs/performance.md).

**Die Fundstellen, Stelle für Stelle, neun Stellen:**

| Datei | Sprache | Was dort steht |
|---|---|---|
| `php/appinfo/info.xml` | EN | die RAM-Zeile des Blocks Requirements |
| `php/appinfo/info.xml` | DE | die RAM-Zeile des Blocks Anforderungen |
| `php/appinfo/info.xml` | FR | die RAM-Zeile des Blocks Prérequis |
| `backend/appinfo/info.xml` | EN | dieselbe Zeile, zweite Hälfte |
| `backend/appinfo/info.xml` | DE | dieselbe Zeile, zweite Hälfte |
| `backend/appinfo/info.xml` | FR | dieselbe Zeile, zweite Hälfte |
| `README.en.md` | EN | die Zeile nach dem Messsatz im Block Requirements |
| `README.md` | DE | die Zeile nach dem Messsatz im Block Anforderungen |
| `README.fr.md` | FR | die Zeile nach dem Messsatz im Block Prérequis |

Dazu die Vorlage selbst, die sechs Texte oben in dieser Datei, und
`RESIDENT_FIGURE` in `backend/tests/test_store_metadata.py`, das die Zahl
mechanisch festhält; beide wechseln in Plan 23-07 mit.

Wenn ROADMAP und D-09 von "drei Stellen" sprechen, sind die drei
Artefaktgruppen gemeint: der README-Satz, die PHP-Hälfte und die
Backend-Hälfte. Jede einzelne Fundstelle in jeder der drei Gruppen wechselt,
also alle neun der Tabelle, und keine bleibt auf 731,9 MB stehen.

Der Messsatz der READMEs (52.111 Dokumente, 1.764 MB Spitze) bleibt
unverändert, aus demselben Grund wie in 1.2.0 (Teil 4 des Entwurfs v1.2.0):
auch die v1.3-Anfahrt hat die Spitze eines Volllaufs nicht neu gemessen.

## Teil 4: die sechs Texte 1.3.0 im Wortlaut

Vollständig, damit sie nebeneinander gelesen werden können. `<name>` und
`<summary>` beider Hälften bleiben unverändert und stehen deshalb nicht noch
einmal hier.

### App 1: `findling`, `<description>` (Englisch, ohne `lang`-Attribut)

What Findling does:
- Full text search in the normal Nextcloud search bar
- OCR for scanned PDFs and images: nine languages available, German, English and French are the default
- Semantic search: finds documents through paraphrases
- Every result is permission-checked by Nextcloud
- No configuration: the first index run starts on its own
- Privacy: everything runs locally, no telemetry, nothing leaves your server
- Search languages: German and English by default, Spanish, Italian, Dutch and Portuguese available

Known limitations:
- Spanish: año and ano are treated as the same word
- Portuguese: spellings before and after the spelling reform are not unified
- Compound words are split for German and Dutch only
- French has no full text analysis chain for document text

Together with the [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forms the retrieval layer for your own RAG: AI assistants search your document contents with exactly the rights of the asking user, and no content leaves your server.

Supported file types:
- PDF (scanned too), DOCX, PPTX, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV
- Images through OCR: JPEG, PNG, TIFF, WebP

Requirements:
- Nextcloud 33 to 35, apps: AppAPI, Findling Backend (External Apps), Findling
- RAM: 4 GB is enough, 730.2 MB resident after an index run, under a hard 2 GB limit (measured)
- CPU: 2 cores are enough, amd64 and arm64

Enterprise support and paid add-ons: request a quote at admin@infranode.dev

### App 1: `findling`, `<description lang="de">`

Was Findling kann:
- Volltextsuche über die normale Nextcloud-Suchleiste
- Texterkennung für gescannte PDFs und Bilder: neun Sprachen verfügbar, voreingestellt sind Deutsch, Englisch und Französisch
- Semantische Suche: findet Dokumente auch über Umschreibungen
- Jeder Treffer wird von Nextcloud rechtegeprüft
- Keine Konfiguration: der erste Indexlauf startet von selbst
- Datenschutz: alles läuft lokal, keine Telemetrie, nichts verlässt den Server
- Suchsprachen: Deutsch und Englisch voreingestellt, Spanisch, Italienisch, Niederländisch und Portugiesisch verfügbar

Bekannte Grenzen:
- Spanisch: año und ano gelten als dasselbe Wort
- Portugiesisch: Schreibweisen vor und nach der Rechtschreibreform werden nicht vereinheitlicht
- Zusammengesetzte Wörter werden nur für Deutsch und Niederländisch zerlegt
- Französisch hat keine eigene Analysekette für den Dokumenttext

Zusammen mit dem [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector) ergibt Findling die Retrieval-Schicht für Ihr eigenes RAG: KI-Assistenten durchsuchen Ihre Dokumentinhalte mit genau den Rechten des fragenden Nutzers, und kein Inhalt verlässt Ihren Server.

Unterstützte Dateitypen:
- PDF (auch gescannt), DOCX, PPTX, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV
- Bilder per Texterkennung: JPEG, PNG, TIFF, WebP

Anforderungen:
- Nextcloud 33 bis 35, Apps: AppAPI, Findling Backend (External Apps), Findling
- RAM: 4 GB genügen, 730,2 MB resident nach einem Indexlauf, unter einer harten 2-GB-Grenze (gemessen)
- CPU: 2 Kerne genügen, amd64 und arm64

Enterprise-Support und bezahlte Add-ons: Angebot anfordern unter admin@infranode.dev

### App 1: `findling`, `<description lang="fr">`

Ce que Findling sait faire :
- Recherche plein texte dans la barre de recherche normale de Nextcloud
- Reconnaissance optique pour les PDF numérisés et les images : neuf langues disponibles, allemand, anglais et français par défaut
- Recherche sémantique : trouve les documents par des périphrases
- Chaque résultat est vérifié par Nextcloud selon vos droits
- Aucune configuration : la première indexation démarre d'elle-même
- Confidentialité : tout fonctionne localement, aucune télémétrie, rien ne quitte votre serveur
- Langues de recherche : allemand et anglais par défaut, espagnol, italien, néerlandais et portugais disponibles

Limites connues :
- Espagnol : año et ano sont traités comme le même mot
- Portugais : les graphies d'avant et d'après la réforme orthographique ne sont pas unifiées
- Les mots composés ne sont découpés que pour l'allemand et le néerlandais
- Le français n'a pas de chaîne d'analyse plein texte pour le contenu des documents

Avec le [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forme la couche de récupération de votre propre RAG : les assistants IA cherchent dans le contenu de vos documents avec exactement les droits de l'utilisateur qui demande, et aucun contenu ne quitte votre serveur.

Types de fichiers pris en charge :
- PDF (numérisés aussi), DOCX, PPTX, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV
- Images par reconnaissance optique : JPEG, PNG, TIFF, WebP

Prérequis :
- Nextcloud 33 à 35, applications : AppAPI, Findling Backend (External Apps), Findling
- RAM : 4 Go suffisent, 730,2 Mo résidents après une indexation, sous une limite stricte de 2 Go (mesuré)
- CPU : 2 cœurs suffisent, amd64 et arm64

Support entreprise et modules payants : demande de devis à admin@infranode.dev

### App 2: `findling_backend`, `<description>` (Englisch, ohne `lang`-Attribut)

What Findling Backend is:
- The External App behind the Findling search app: text extraction, OCR and the search index
- Runs entirely inside your own instance and does nothing without the Findling app
- Never modifies your files
- Privacy: everything runs locally, no telemetry, nothing leaves your server
- Search languages: German and English by default, Spanish, Italian, Dutch and Portuguese available

Known limitations:
- Spanish: año and ano are treated as the same word
- Portuguese: spellings before and after the spelling reform are not unified
- Compound words are split for German and Dutch only
- French has no full text analysis chain for document text

Together with the [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forms the retrieval layer for your own RAG: AI assistants search your document contents with exactly the rights of the asking user, and no content leaves your server.

Supported file types:
- PDF (scanned too), DOCX, PPTX, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV
- Images through OCR: JPEG, PNG, TIFF, WebP

Requirements:
- Nextcloud 33 to 35, apps: AppAPI, Findling Backend (External Apps), Findling
- RAM: 4 GB is enough, 730.2 MB resident after an index run, under a hard 2 GB limit (measured)
- CPU: 2 cores are enough, amd64 and arm64

Enterprise support and paid add-ons: request a quote at admin@infranode.dev

### App 2: `findling_backend`, `<description lang="de">`

Was Findling Backend ist:
- Die External App hinter der Such-App Findling: Textauszug, Texterkennung und der Suchindex
- Läuft komplett in Ihrer eigenen Instanz und tut ohne die App Findling nichts
- Verändert nie Ihre Dateien
- Datenschutz: alles läuft lokal, keine Telemetrie, nichts verlässt den Server
- Suchsprachen: Deutsch und Englisch voreingestellt, Spanisch, Italienisch, Niederländisch und Portugiesisch verfügbar

Bekannte Grenzen:
- Spanisch: año und ano gelten als dasselbe Wort
- Portugiesisch: Schreibweisen vor und nach der Rechtschreibreform werden nicht vereinheitlicht
- Zusammengesetzte Wörter werden nur für Deutsch und Niederländisch zerlegt
- Französisch hat keine eigene Analysekette für den Dokumenttext

Zusammen mit dem [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector) ergibt Findling die Retrieval-Schicht für Ihr eigenes RAG: KI-Assistenten durchsuchen Ihre Dokumentinhalte mit genau den Rechten des fragenden Nutzers, und kein Inhalt verlässt Ihren Server.

Unterstützte Dateitypen:
- PDF (auch gescannt), DOCX, PPTX, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV
- Bilder per Texterkennung: JPEG, PNG, TIFF, WebP

Anforderungen:
- Nextcloud 33 bis 35, Apps: AppAPI, Findling Backend (External Apps), Findling
- RAM: 4 GB genügen, 730,2 MB resident nach einem Indexlauf, unter einer harten 2-GB-Grenze (gemessen)
- CPU: 2 Kerne genügen, amd64 und arm64

Enterprise-Support und bezahlte Add-ons: Angebot anfordern unter admin@infranode.dev

### App 2: `findling_backend`, `<description lang="fr">`

Ce qu'est Findling Backend :
- L'External App derrière l'application de recherche Findling : extraction de texte, reconnaissance optique et index
- Fonctionne entièrement dans votre propre instance et ne fait rien sans l'application Findling
- Ne modifie jamais vos fichiers
- Confidentialité : tout fonctionne localement, aucune télémétrie, rien ne quitte votre serveur
- Langues de recherche : allemand et anglais par défaut, espagnol, italien, néerlandais et portugais disponibles

Limites connues :
- Espagnol : año et ano sont traités comme le même mot
- Portugais : les graphies d'avant et d'après la réforme orthographique ne sont pas unifiées
- Les mots composés ne sont découpés que pour l'allemand et le néerlandais
- Le français n'a pas de chaîne d'analyse plein texte pour le contenu des documents

Avec le [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forme la couche de récupération de votre propre RAG : les assistants IA cherchent dans le contenu de vos documents avec exactement les droits de l'utilisateur qui demande, et aucun contenu ne quitte votre serveur.

Types de fichiers pris en charge :
- PDF (numérisés aussi), DOCX, PPTX, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV
- Images par reconnaissance optique : JPEG, PNG, TIFF, WebP

Prérequis :
- Nextcloud 33 à 35, applications : AppAPI, Findling Backend (External Apps), Findling
- RAM : 4 Go suffisent, 730,2 Mo résidents après une indexation, sous une limite stricte de 2 Go (mesuré)
- CPU : 2 cœurs suffisent, amd64 et arm64

Support entreprise et modules payants : demande de devis à admin@infranode.dev

## Teil 5: der Text der Umgebungsvariable `FINDLING_EMBED_IDLE_RELEASE_SECONDS`

Die Beschreibung steht in `backend/appinfo/info.xml` und reist mit dem Release
wie die Store-Texte. Nach dem Kaltstart-Fix (D-01) gilt für jeden Schalterwert:
die erste Suche nach einem Start oder einer Freigabe antwortet aus dem
Volltext, das Modell wird im Hintergrund geladen, die Semantik greift ab der
nächsten Suche. Der alte Text sagt das nur für die Freigabe und nennt 0
"off", was nach dem Fix nur noch "nie freigeben" heißt. Englisch, weil die
Datei dort englisch ist.

Alt (1.2.0):

> A whole number of seconds, and 0 is the default and means off. Any other value has to lie between 60 and 86400; anything outside that range falls back to the default. When the model has been idle for this long, the container gives up the tokenizer, the splitter and the inference session, and the memory they hold goes back to the machine. The first search afterwards answers from the full text side while the model is warmed up again in the background, so nobody waits for it. A quarter of an hour, so 900, is a reasonable value to start with.

Neu (Entwurf 1.3.0):

> A whole number of seconds, and 0 is the default and means the model is never released. Any other value has to lie between 60 and 86400; anything outside that range falls back to the default. When the model has been idle for this long, the container gives up the tokenizer, the splitter and the inference session, and the memory they hold goes back to the machine. Whatever the value, the first search after a start or a release answers from the full text side while the model is loaded in the background, so nobody waits for it, and the semantic side joins from the next search on. A quarter of an hour, so 900, is a reasonable value to start with.

`<display-name>` ("Release the model after idle seconds") und `<default>` (0)
bleiben unverändert. Der XML-Kommentar über der Variable (die Freigabe sei aus,
weil der Preis der ersten Suche nach einer Freigabe noch nicht gemessen sei)
ist kein Store-Text; ihn zieht der Plan des Kaltstart-Fixes nach, zusammen mit
`docs/admin-page.md`.

## Teil 6: die Changelog-Zeile und die Antwort in Issue #14 (D-05)

Die Changelog-Zeile für die GitHub-Release-Notiz 1.3.0, englisch, eine Zeile:

> Files in team folders (groupfolders) that were wrongly skipped as deleted are now indexed, and the update requeues the affected entries once; thanks to budachst for the report (#14).

Die Antwort in Issue #14, englisch, **nur Entwurf**: gepostet wird erst nach
dem Release (Plan 23-09) und nur mit dem Wort des Owners.

> Findling 1.3.0 contains the fix: files in team folders are no longer skipped as deleted. The update requeues every entry that was marked this way once, so nothing has to be done by hand, and the first scan afterwards takes a little longer. Thanks for the detailed report.

Der Store-Kurztext und die sechs Beschreibungen bleiben frei von #14.

## Teil 7: was bewusst nicht drin steht

Dieser Abschnitt nennt die ausgeschlossenen Gegenstände beim Namen, weil eine
Regel, die ihren Gegenstand verschweigt, von niemandem nachgeprüft werden kann.
Er ist selbst kein Store-Text.

- **Kein Wort zu #14 in den Store-Texten.** Der Fix steht in der
  Changelog-Zeile und in der Antwort im Issue (D-05). Eine Store-Beschreibung
  ist eine Faktenliste über die App und kein Änderungsverlauf.
- **Keine zweite Messzahl.** Weder die C2-Zahl des zweiten Zyklus noch der
  Bodensatz, die Spitze der Abtastreihe oder die Umbauzeit stehen in den
  Texten. Die Grenzliste trägt keine MB-Angabe, und die Sprachzeile nennt keine
  Zahl.
- **Keine Messgeschichte.** Kein Vergleich 731,9 gegen 730,2 MB im Store-Text;
  der Vergleich steht nur im Änderungsprotokoll unten.
- **Nur die vier Grenzen aus D-06.** `docs/language-analyzers.md` führt
  weitere gemessene Grenzen (Auszug ohne Fragment bei einem Treffer allein über
  ein neues Sprachfeld, die Zahlklasse mit akzentuierter Endung, unregelmäßige
  Plurale, fünf Funktionswörter). Sie bleiben in der Doku, weil D-06 die
  Kurzliste auf vier Punkte festlegt.
- **Kein Wort zum Kaltstart-Fix in den Store-Texten.** Er ändert das Verhalten
  und nicht die Faktenliste; er steht im Text der Umgebungsvariable (Teil 5).

## Die Abnahme

Textabnahme 1.3.0: **2026-09-27, im Wortlaut: "Text abgenommen".** Der Owner
hat die sechs Texte, den Text der Umgebungsvariable, die Changelog-Zeile und
den Entwurf der Antwort in Issue #14 gesehen und wie vorgelegt abgenommen.

Zu den drei Fragen des Checkpoints, je im Wortlaut der Auswahl:

- **F1, der vierte Grenzpunkt: "So lassen".** Er bleibt "French has no full
  text analysis chain for document text", in DE und FR wie oben.
- **F2, die Auszug-Grenze in `docs/language-analyzers.md`: "Ankündigung
  anpassen".** Die Grenze "A hit found through a new language field alone
  comes back without an excerpt" bleibt in der Doku und wird nicht mehr für
  den Store-Text angekündigt; die Kurzliste bleibt bei den vier Punkten aus
  D-06. Eingearbeitet am 27.09.2026.
- **F3, das gemessene Abbild: "Ja, reicht".** Die Formulierung "gegen das
  v1.3-Abbild" mit dem Messdatum 26.09.2026 bleibt; eine Nachmessung am
  Release-Abbild 1.3.0 gibt es nicht.

Die Antwort in Issue #14 bleibt ein Entwurf, bis das Release steht; gepostet
wird sie in Plan 23-09 und nur mit dem Wort des Owners. Die Übernahme in beide
`info.xml` und die drei READMEs ist Plan 23-07 und findet nach dieser Abnahme
statt.

Übernommen in Plan 23-07 am 27.09.2026: die sechs Texte aus Teil 4 zeichengleich
in beide `info.xml` und in die sechs Texte oben in dieser Datei, der Text aus
Teil 5 in `backend/appinfo/info.xml`, die README-Zeile aus Teil 3 in alle drei
READMEs. `RESIDENT_FIGURE` in `backend/tests/test_store_metadata.py` steht auf
730.2, und ein Gate hält die vier Grenzen, die Sprachzeile und die englische
Liste in `docs/language-analyzers.md` fest.

---

# Änderungsprotokoll der Messzahl in den Store-Texten

Eine ersetzte Zahl ohne Nachtrag lässt später nicht mehr erkennen, was früher
gemessen wurde und unter welchen Bedingungen es galt. Deshalb steht jede
Ablösung hier mit Datum, Plan und Messgröße, und nicht nur der jeweils letzte
Stand.

| Datum | Plan | Was sich ändert | Abgelöste Zahl und ihre Messgröße | Neue Zahl und ihre Messgröße | Grundlage |
|---|---|---|---|---|---|
| 11.09.2026 | 11-09 | die RAM-Zeile der sechs Store-Texte bekommt erstmals eine Kernzahl | keine Zahl im Text | 103,2 MB, Grundlast im Leerlauf mit nie geladenem Modell, gemessen am 10.09.2026 auf m7g.large, Rohdatei `2026-09-vergleichsmessung-m7g/rohdaten/94-grundlast.txt` | Owner-Entscheid vom 11.09.2026, Fassung B |
| 21.09.2026 | 16-11 | die RAM-Zeile der sechs Store-Texte und die Grundlast-Zeile der drei READMEs | 103,2 MB, Grundlast im Leerlauf mit nie geladenem Modell; bleibt für genau diese Bedingungen gültig und steht weiter in `docs/performance.md` | 731,9 MB, residenter Stand nach einem Indexlauf mit entladenem Modell, gemessen am 21.09.2026 auf m7g.large mit arm64 gegen das ausgelieferte v1.2-Abbild, Rohdatei `2026-09-v12-messung/rohdaten/94b-grundlast-rueckkehr.txt` (Marke C) | Entscheid E1 der Phase 16, gesperrt am 21.09.2026 |
| 27.09.2026 (Entwurf, gilt ab der Übernahme in Plan 23-07) | 23-03 | die RAM-Zeile der sechs Store-Texte und die Zeile nach dem Messsatz der drei READMEs | 731,9 MB, residenter Stand nach einem Indexlauf mit entladenem Modell, gemessen am v1.2-Abbild; bleibt für das v1.2-Abbild gültig und steht weiter in `docs/performance.md` | 730,2 MB, dieselbe Messgröße (Marke C1, `anon`, m7g.large mit arm64), gemessen am 26.09.2026 am v1.3-Abbild, Rohdatei `2026-09-v13-messung/rohdaten/94c-bodensatz-zyklen.txt`, Quelle `docs/performance.md`, Abschnitt "Die v1.3-Anfahrt vom 26.09.2026" | Entscheid D-09 der Phase 23, gesperrt am 27.09.2026 |

Drei Sätze, die zu diesem zweiten Eintrag gehören und ohne die er falsch
gelesen werden kann:

1. **Es ist kein Anstieg von 103,2 auf 731,9.** Die beiden Zahlen messen nicht
   dasselbe. Ein Container, der noch nie eingebettet hat, steht am 21.09.2026
   auf 103,9 MB (Marke A derselben Messung) und bestätigt die alte Zahl damit
   fast genau. Was der Store-Text ab 1.2.0 zeigt, ist der Zustand danach.
2. **Der Alt-Neu-Vergleich der READMEs fällt ersatzlos weg**, samt der 85,1
   Prozent. Eine Prozentzahl zwischen zwei Messgrößen wäre eine Verbesserung,
   die nie gemessen wurde. Der alte Vergleich bleibt in `docs/performance.md`
   an seinem Datum stehen.
3. **Die Spitze eines Volllaufs ist unberührt.** 52.111 Dokumente und 1.764 MB
   stammen aus der v1.1-Anfahrt, und der v1.2-Lauf hat sie nicht neu gemessen.
   Wer den Messsatz anfasst, misst vorher.

Zum dritten Eintrag, ebenfalls ein Satz, ohne den er falsch gelesen werden
kann: **1,7 MB weniger sind keine Verbesserung**, sondern zwei Abbilder in
derselben Messgröße, und die Nachanfahrt vom selben Tag hat für C1 729,3 MB
gelesen. Die Zahl wechselt, weil der Store-Text das Abbild beschreiben soll,
das er begleitet, und 731,9 MB bleibt für das v1.2-Abbild richtig.

---

## Entwurf 1.4.0 (Phase 29)

Plan 29-02, dem Owner vorgelegt am 06.10.2026. Dieser Abschnitt sammelt alle
Außentexte von 1.4.0 an einer Stelle, damit der Owner einmal liest: die sechs
Store-Beschreibungen, die README-Zeilen, die Labels der neuen Urteile, zwei
Variablentexte, die Release-Notiz, fünf Issue-Antworten und das
Pillow-Upstream-Issue. Nichts davon ist übernommen, gepostet oder
veröffentlicht. Die Übernahme in beide `info.xml`, die READMEs, die Kataloge
und `backend/appinfo/info.xml` ist Plan 29-12 und folgt erst der Abnahme; die
Release-Notiz geht mit dem Tag in Plan 29-15 hinaus; die Antworten und das
Pillow-Issue postet Plan 29-16, erst nach dem Release und nach einer erneuten
Freigabe des Owners.

Bis zur Übernahme tragen beide `info.xml`, die READMEs und die sechs Texte oben
in dieser Datei weiter die Fassung 1.3.2. Ein Unterschied zwischen diesem
Abschnitt und einer `info.xml` ist in diesem Fenster der erwartete
Zwischenstand und keine Drift.

Gesperrt und hier nur umgesetzt: D-24-04 (der Anteils-Satz, deutsch wörtlich),
die Owner-Regel vom 07.09.2026 (Faktenliste, eine Messzahl), der Owner-Entscheid
aus 28-11 ("store=kein Fall": die eine Messzahl bleibt 730,2 MB, `RESIDENT_FIGURE`
bleibt "730.2") und D-29-11 (keine Box-Feldbelege versprechen).

## Teil 1: die Anteils-Aussage (D-24-04)

Deutsch, wörtlich aus `24-CONTEXT.md` (D-24-04), zeichengleich und nicht
umformuliert:

> Ohne Zutun läuft Findling unverändert sparsam wie bisher. Wer mehr Hardware hat, gibt per Profil höchstens die Hälfte der Box frei (Profil Standard) oder alles bis auf einen Kern (Profil Leistung).

Vorschlag Englisch, zur wörtlichen Abnahme (offene Frage (a) in Teil 9). Die
Profilnamen folgen dem englischen Katalog (Economy, Standard, Performance), und
"box" folgt der englischen Verwaltungsseite ("How much of this box Findling may
use"):

> Without any change on your side, Findling keeps running as economically as before. Anyone with more hardware can use a profile to free at most half of the box (Standard profile) or everything but one core (Performance profile).

Vorschlag Französisch, zur wörtlichen Abnahme. Die Profilnamen folgen dem
französischen Katalog (Économe, Standard, Performance), und "machine" folgt
der französischen Verwaltungsseite ("cette machine"):

> Sans aucune intervention, Findling continue de fonctionner aussi sobrement qu'avant. Avec plus de matériel, un profil libère au plus la moitié de la machine (profil Standard) ou tout sauf un cœur (profil Performance).

## Teil 2: die sechs Texte 1.4.0 im Wortlaut

Geändert wird gegenüber 1.3.2 an genau drei Stellen je Text, alles andere
bleibt Wort für Wort:

1. Zwei neue Spiegelstriche im ersten Block (findling: Profile und Suchmodell;
   findling_backend: ein Spiegelstrich, wo beides gewählt wird). Sie stehen vor
   der Datenschutz-Zeile, damit die Sprachzeile wie seit 1.3.0 die letzte Zeile
   unmittelbar vor "Known limitations" bleibt.
2. Der Satz aus Teil 1 als eigener Absatz direkt nach dem Block
   "Requirements" und vor der Enterprise-Zeile, weil er von der Hardware
   handelt.
3. Sonst nichts: die RAM-Zeile mit der einen Messzahl 730.2 MB / 730,2 MB /
   730,2 Mo bleibt unverändert, ebenso die Grenzliste, der Connector-Satz und
   die Dateitypen.

Die neuen Zeilen tragen keine Zahl; "int8" und "fp32" sind Modellnamen und
keine Messwerte.

Länge gegen 1.3.2, gezählt in Zeichen je Text (Selbstprüfung unten): findling
EN 1.509 auf 1.949, DE 1.645 auf 2.040, FR 1.780 auf 2.225; findling_backend
EN 1.398 auf 1.715, DE 1.499 auf 1.781, FR 1.628 auf 1.971. Jeder Text wächst
um ein Fünftel bis gut ein Viertel, und mehr als die Hälfte davon ist der
gesperrte Satz aus Teil 1.

### App 1: `findling`, `<description>` (Englisch, ohne `lang`-Attribut)

What Findling does:
- Full text search in the normal Nextcloud search bar
- OCR for scanned PDFs and images: nine languages available, German, English and French are the default
- Semantic search: finds documents through paraphrases
- Every result is permission-checked by Nextcloud
- No configuration: the first index run starts on its own
- Performance profiles: Economy by default, Standard and Performance after a pre-check of the hardware
- Search model: int8 built in, the more accurate fp32 can be downloaded once under Standard and Performance
- Privacy: everything runs locally, no telemetry, nothing leaves your server
- Search languages: German and English by default, Spanish, Italian, Dutch and Portuguese available

Known limitations:
- Spanish: año and ano are treated as the same word
- Portuguese: spellings before and after the spelling reform are not unified
- Compound words are split for German and Dutch only
- French has no full text analysis chain for document text

Together with the [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forms the retrieval layer for your own RAG: AI assistants search your document contents with exactly the rights of the asking user, and no content leaves your server.

Supported file types:
- PDF (scanned too), DOCX, PPTX, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV
- Images through OCR: JPEG, PNG, TIFF, WebP

Requirements:
- Nextcloud 33 to 35, apps: AppAPI, Findling Backend (External Apps), Findling
- RAM: 4 GB is enough, 730.2 MB resident after an index run, under a hard 2 GB limit (measured)
- CPU: 2 cores are enough, amd64 and arm64

Without any change on your side, Findling keeps running as economically as before. Anyone with more hardware can use a profile to free at most half of the box (Standard profile) or everything but one core (Performance profile).

Enterprise support and paid add-ons: request a quote at admin@infranode.dev

### App 1: `findling`, `<description lang="de">`

Was Findling kann:
- Volltextsuche über die normale Nextcloud-Suchleiste
- Texterkennung für gescannte PDFs und Bilder: neun Sprachen verfügbar, voreingestellt sind Deutsch, Englisch und Französisch
- Semantische Suche: findet Dokumente auch über Umschreibungen
- Jeder Treffer wird von Nextcloud rechtegeprüft
- Keine Konfiguration: der erste Indexlauf startet von selbst
- Leistungsprofile: Sparsam voreingestellt, Standard und Leistung nach einer Vorab-Prüfung der Hardware
- Suchmodell: int8 eingebaut, das genauere fp32 unter Standard und Leistung einmalig ladbar
- Datenschutz: alles läuft lokal, keine Telemetrie, nichts verlässt den Server
- Suchsprachen: Deutsch und Englisch voreingestellt, Spanisch, Italienisch, Niederländisch und Portugiesisch verfügbar

Bekannte Grenzen:
- Spanisch: año und ano gelten als dasselbe Wort
- Portugiesisch: Schreibweisen vor und nach der Rechtschreibreform werden nicht vereinheitlicht
- Zusammengesetzte Wörter werden nur für Deutsch und Niederländisch zerlegt
- Französisch hat keine eigene Analysekette für den Dokumenttext

Zusammen mit dem [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector) ergibt Findling die Retrieval-Schicht für Ihr eigenes RAG: KI-Assistenten durchsuchen Ihre Dokumentinhalte mit genau den Rechten des fragenden Nutzers, und kein Inhalt verlässt Ihren Server.

Unterstützte Dateitypen:
- PDF (auch gescannt), DOCX, PPTX, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV
- Bilder per Texterkennung: JPEG, PNG, TIFF, WebP

Anforderungen:
- Nextcloud 33 bis 35, Apps: AppAPI, Findling Backend (External Apps), Findling
- RAM: 4 GB genügen, 730,2 MB resident nach einem Indexlauf, unter einer harten 2-GB-Grenze (gemessen)
- CPU: 2 Kerne genügen, amd64 und arm64

Ohne Zutun läuft Findling unverändert sparsam wie bisher. Wer mehr Hardware hat, gibt per Profil höchstens die Hälfte der Box frei (Profil Standard) oder alles bis auf einen Kern (Profil Leistung).

Enterprise-Support und bezahlte Add-ons: Angebot anfordern unter admin@infranode.dev

### App 1: `findling`, `<description lang="fr">`

Ce que Findling sait faire :
- Recherche plein texte dans la barre de recherche normale de Nextcloud
- Reconnaissance optique pour les PDF numérisés et les images : neuf langues disponibles, allemand, anglais et français par défaut
- Recherche sémantique : trouve les documents par des périphrases
- Chaque résultat est vérifié par Nextcloud selon vos droits
- Aucune configuration : la première indexation démarre d'elle-même
- Profils de performance : Économe par défaut, Standard et Performance après une vérification préalable du matériel
- Modèle de recherche : int8 intégré, le fp32 plus précis se télécharge une fois sous Standard et Performance
- Confidentialité : tout fonctionne localement, aucune télémétrie, rien ne quitte votre serveur
- Langues de recherche : allemand et anglais par défaut, espagnol, italien, néerlandais et portugais disponibles

Limites connues :
- Espagnol : año et ano sont traités comme le même mot
- Portugais : les graphies d'avant et d'après la réforme orthographique ne sont pas unifiées
- Les mots composés ne sont découpés que pour l'allemand et le néerlandais
- Le français n'a pas de chaîne d'analyse plein texte pour le contenu des documents

Avec le [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forme la couche de récupération de votre propre RAG : les assistants IA cherchent dans le contenu de vos documents avec exactement les droits de l'utilisateur qui demande, et aucun contenu ne quitte votre serveur.

Types de fichiers pris en charge :
- PDF (numérisés aussi), DOCX, PPTX, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV
- Images par reconnaissance optique : JPEG, PNG, TIFF, WebP

Prérequis :
- Nextcloud 33 à 35, applications : AppAPI, Findling Backend (External Apps), Findling
- RAM : 4 Go suffisent, 730,2 Mo résidents après une indexation, sous une limite stricte de 2 Go (mesuré)
- CPU : 2 cœurs suffisent, amd64 et arm64

Sans aucune intervention, Findling continue de fonctionner aussi sobrement qu'avant. Avec plus de matériel, un profil libère au plus la moitié de la machine (profil Standard) ou tout sauf un cœur (profil Performance).

Support entreprise et modules payants : demande de devis à admin@infranode.dev

### App 2: `findling_backend`, `<description>` (Englisch, ohne `lang`-Attribut)

What Findling Backend is:
- The External App behind the Findling search app: text extraction, OCR and the search index
- Runs entirely inside your own instance and does nothing without the Findling app
- Never modifies your files
- Performance profile and search model are chosen on the admin page of the Findling app
- Privacy: everything runs locally, no telemetry, nothing leaves your server
- Search languages: German and English by default, Spanish, Italian, Dutch and Portuguese available

Known limitations:
- Spanish: año and ano are treated as the same word
- Portuguese: spellings before and after the spelling reform are not unified
- Compound words are split for German and Dutch only
- French has no full text analysis chain for document text

Together with the [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forms the retrieval layer for your own RAG: AI assistants search your document contents with exactly the rights of the asking user, and no content leaves your server.

Supported file types:
- PDF (scanned too), DOCX, PPTX, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV
- Images through OCR: JPEG, PNG, TIFF, WebP

Requirements:
- Nextcloud 33 to 35, apps: AppAPI, Findling Backend (External Apps), Findling
- RAM: 4 GB is enough, 730.2 MB resident after an index run, under a hard 2 GB limit (measured)
- CPU: 2 cores are enough, amd64 and arm64

Without any change on your side, Findling keeps running as economically as before. Anyone with more hardware can use a profile to free at most half of the box (Standard profile) or everything but one core (Performance profile).

Enterprise support and paid add-ons: request a quote at admin@infranode.dev

### App 2: `findling_backend`, `<description lang="de">`

Was Findling Backend ist:
- Die External App hinter der Such-App Findling: Textauszug, Texterkennung und der Suchindex
- Läuft komplett in Ihrer eigenen Instanz und tut ohne die App Findling nichts
- Verändert nie Ihre Dateien
- Leistungsprofil und Suchmodell werden in der Verwaltung der App Findling gewählt
- Datenschutz: alles läuft lokal, keine Telemetrie, nichts verlässt den Server
- Suchsprachen: Deutsch und Englisch voreingestellt, Spanisch, Italienisch, Niederländisch und Portugiesisch verfügbar

Bekannte Grenzen:
- Spanisch: año und ano gelten als dasselbe Wort
- Portugiesisch: Schreibweisen vor und nach der Rechtschreibreform werden nicht vereinheitlicht
- Zusammengesetzte Wörter werden nur für Deutsch und Niederländisch zerlegt
- Französisch hat keine eigene Analysekette für den Dokumenttext

Zusammen mit dem [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector) ergibt Findling die Retrieval-Schicht für Ihr eigenes RAG: KI-Assistenten durchsuchen Ihre Dokumentinhalte mit genau den Rechten des fragenden Nutzers, und kein Inhalt verlässt Ihren Server.

Unterstützte Dateitypen:
- PDF (auch gescannt), DOCX, PPTX, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV
- Bilder per Texterkennung: JPEG, PNG, TIFF, WebP

Anforderungen:
- Nextcloud 33 bis 35, Apps: AppAPI, Findling Backend (External Apps), Findling
- RAM: 4 GB genügen, 730,2 MB resident nach einem Indexlauf, unter einer harten 2-GB-Grenze (gemessen)
- CPU: 2 Kerne genügen, amd64 und arm64

Ohne Zutun läuft Findling unverändert sparsam wie bisher. Wer mehr Hardware hat, gibt per Profil höchstens die Hälfte der Box frei (Profil Standard) oder alles bis auf einen Kern (Profil Leistung).

Enterprise-Support und bezahlte Add-ons: Angebot anfordern unter admin@infranode.dev

### App 2: `findling_backend`, `<description lang="fr">`

Ce qu'est Findling Backend :
- L'External App derrière l'application de recherche Findling : extraction de texte, reconnaissance optique et index
- Fonctionne entièrement dans votre propre instance et ne fait rien sans l'application Findling
- Ne modifie jamais vos fichiers
- Le profil de performance et le modèle de recherche se choisissent dans la page d'administration de l'application Findling
- Confidentialité : tout fonctionne localement, aucune télémétrie, rien ne quitte votre serveur
- Langues de recherche : allemand et anglais par défaut, espagnol, italien, néerlandais et portugais disponibles

Limites connues :
- Espagnol : año et ano sont traités comme le même mot
- Portugais : les graphies d'avant et d'après la réforme orthographique ne sont pas unifiées
- Les mots composés ne sont découpés que pour l'allemand et le néerlandais
- Le français n'a pas de chaîne d'analyse plein texte pour le contenu des documents

Avec le [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forme la couche de récupération de votre propre RAG : les assistants IA cherchent dans le contenu de vos documents avec exactement les droits de l'utilisateur qui demande, et aucun contenu ne quitte votre serveur.

Types de fichiers pris en charge :
- PDF (numérisés aussi), DOCX, PPTX, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV
- Images par reconnaissance optique : JPEG, PNG, TIFF, WebP

Prérequis :
- Nextcloud 33 à 35, applications : AppAPI, Findling Backend (External Apps), Findling
- RAM : 4 Go suffisent, 730,2 Mo résidents après une indexation, sous une limite stricte de 2 Go (mesuré)
- CPU : 2 cœurs suffisent, amd64 et arm64

Sans aucune intervention, Findling continue de fonctionner aussi sobrement qu'avant. Avec plus de matériel, un profil libère au plus la moitié de la machine (profil Standard) ou tout sauf un cœur (profil Performance).

Support entreprise et modules payants : demande de devis à admin@infranode.dev

## Teil 3: die README-Zeilen, die sich ändern

Nur zwei Stellen je README: zwei neue Spiegelstriche am Ende von "Was Findling
kann" (und ihren Gegenstücken) und ein neuer Spiegelstrich am Ende von
"Anforderungen" mit dem Satz aus Teil 1. Der Messsatz (52.111 Dokumente,
1.764 MB Spitze) und die Zeile mit 730,2 MB bleiben unverändert. Die Zeilen
sind hier ungebrochen; der Umbruch auf die Zeilenlänge der READMEs ist
Satzarbeit in Plan 29-12.

`README.md`, neu am Ende von "Was Findling kann":

> - Leistungsprofile: Sparsam voreingestellt, Standard und Leistung nach einer Vorab-Prüfung der Hardware
> - Suchmodell: int8 eingebaut, das genauere fp32 unter Standard und Leistung einmalig ladbar

`README.md`, neu am Ende von "Anforderungen":

> - Ohne Zutun läuft Findling unverändert sparsam wie bisher. Wer mehr Hardware hat, gibt per Profil höchstens die Hälfte der Box frei (Profil Standard) oder alles bis auf einen Kern (Profil Leistung).

`README.en.md`, neu am Ende von "What Findling does":

> - Performance profiles: Economy by default, Standard and Performance after a pre-check of the hardware
> - Search model: int8 built in, the more accurate fp32 can be downloaded once under Standard and Performance

`README.en.md`, neu am Ende von "Requirements":

> - Without any change on your side, Findling keeps running as economically as before. Anyone with more hardware can use a profile to free at most half of the box (Standard profile) or everything but one core (Performance profile).

`README.fr.md`, neu am Ende von "Ce que Findling sait faire":

> - Profils de performance : Économe par défaut, Standard et Performance après une vérification préalable du matériel
> - Modèle de recherche : int8 intégré, le fp32 plus précis se télécharge une fois sous Standard et Performance

`README.fr.md`, neu am Ende von "Prérequis":

> - Sans aucune intervention, Findling continue de fonctionner aussi sobrement qu'avant. Avec plus de matériel, un profil libère au plus la moitié de la machine (profil Standard) ou tout sauf un cœur (profil Performance).

## Teil 4: Labels und Abhilfen der neuen Urteile

Die drei neuen Codes sind seit Plan 29-01 gebaut, alle drei unter `skipped`
(siehe Teil 9 (b)). Der Wortlaut unten ist der vorläufige aus 29-01, so wie er
heute in `AdminViewService::REASON_TEXT` und den Katalogen steht; der Entwurf
schlägt ihn unverändert zur Abnahme vor. Die Abnahme gilt für Englisch und
Deutsch; die übrigen sechs Kataloge (fr, es, it, nl, pt_BR, pt_PT) folgen dem
englischen Text wie bisher.

| Code | Label EN | Label DE | Abhilfe EN | Abhilfe DE |
|---|---|---|---|---|
| `system_file` | System or helper file | System- oder Hilfsdatei | None. macOS metadata files (._) and Office lock files (~$) carry no document content. | Keine. macOS-Metadateien (._) und Office-Sperrdateien (~$) enthalten keinen Dokumentinhalt. |
| `legacy_format` | Old Office format under a new name | Altes Office-Format unter neuem Namen | Save the file again in the current Office format (.docx, .xlsx, .pptx). | Datei im aktuellen Office-Format (.docx, .xlsx, .pptx) neu speichern. |
| `unsupported_variant` | Variant of this format that cannot be read | Variante dieses Formats, die nicht gelesen werden kann | None. The file uses a variant or an encoding Findling cannot read, for example Word 95 or an unusual image encoding. | Keine. Die Datei nutzt eine Variante oder Kodierung, die Findling nicht lesen kann, zum Beispiel Word 95 oder eine ungewöhnliche Bildkodierung. |
| `mime_not_allowed` | File type not supported (unverändert) | Dateityp nicht unterstützt (unverändert) | None. Findling reads PDF, Office, OpenDocument, text, mails, ZIP files and images. | Keine. Findling liest PDF, Office, OpenDocument, Text, Mails, ZIP-Dateien und Bilder. |
| ZIP-Grenzcode (Name siehe unten) | ZIP file over the safety limits | ZIP-Datei über den Sicherheitsgrenzen | None. ZIP files that are nested too deep, too large, too densely packed or hold too many files are skipped so the container keeps running. | Keine. ZIP-Dateien, die zu tief verschachtelt, zu groß oder zu dicht gepackt sind oder zu viele Dateien enthalten, werden übersprungen, damit der Container weiterläuft. |

**Nachtrag Plan 31-02 (D-31-03): Wortlaut Entwurf Phase 31, Owner-Abnahme bei REL-05.**
Die Zeile `unsupported_variant` ist allgemein gefasst (ab 1.5 auch .doc und
.xls, die nicht gelesen werden können), die Abhilfe von `mime_not_allowed`
nennt Mails und ZIP-Dateien, und die letzte Zeile ist der neue Skip-Code für
ZIP-Dateien über den Grenzen. Dessen Codename trägt den gesperrten Wortstamm
der Vokabelregel (E-H2) und steht deshalb nicht in dieser Datei; er steht mit
denselben Sätzen in `docs/formats.md`, Abschnitt "Skip codes". Aus demselben
Grund sagen alle sichtbaren Sätze ZIP-Datei statt des gesperrten Worts; der
Code gilt nur für ZIP (Plan 31-04).

Passwortgeschützte Office-Dateien unter OOXML-Endung (Plan 29-08) bekommen das
bestehende Urteil `encrypted` mit dem bestehenden Label "Password protected"
und brauchen keinen neuen Text.

**Die neu gefasste Abhilfe von `out_of_memory`.** Heute steht dort "The next
run tries again. If it happens again, lower the size cap." Der Größen-Cap
("Largest file to read") hilft bei Bildern nicht: ein kleines JPEG mit vielen
Megapixeln braucht mehr Speicher als ein großes PDF (Research Pitfall 7). Die
Stellschraube ist der Adressraum je Dokument. Der erste Satz bleibt
unverändert, nur der zweite wechselt:

> Alt, Englisch: The next run tries again. If it happens again, lower the size cap.
>
> Neu, Englisch: The next run tries again. If it happens again, give each document more memory: deploy Findling Backend with a larger FINDLING_EXTRACT_ADDRESS_SPACE_BYTES, for example 1073741824 (1 GiB).
>
> Alt, Deutsch: Wird beim nächsten Lauf erneut versucht. Bei Wiederholung den Größen-Cap senken.
>
> Neu, Deutsch: Wird beim nächsten Lauf erneut versucht. Bei Wiederholung jedem Dokument mehr Speicher geben: Findling Backend mit einem größeren FINDLING_EXTRACT_ADDRESS_SPACE_BYTES bereitstellen, zum Beispiel 1073741824 (1 GiB).

Hinweis für die Abnahme, nicht geprüft und deshalb nicht umgeschrieben: Ob der
erste Satz "The next run tries again" für `out_of_memory` stimmt, hat dieser
Plan nicht nachgelesen. In #18 steht öffentlich, dass ein Urteil an der
Dateiversion klebt; die Nachprüfung aus 29-09 holt `out_of_memory` einmal nach
dem Upgrade zurück. Wenn der Satz falsch ist, gehört die Korrektur in 29-12 und
braucht ein Wort des Owners.

**Vorschlag aus 29-06, offen geblieben: die Fehlerklasse auf der
Verwaltungskarte.** Die Diagnose-Antwort trägt seit 29-06 das Feld
`errorClass` (nur bei `failed`), sichtbar heute nur in `occ findling:diagnose`.
Eine sichtbare Zeile auf der Karte braucht ein neues Label in 16 Katalogen.
Vorschlag, falls der Owner es in 1.4.0 will (Umsetzung dann in 29-12):

> Englisch: Error class
>
> Deutsch: Fehlerklasse
>
> Französisch: Classe d'erreur

Ohne Wort des Owners bleibt die Karte, wie sie ist, und die Fehlerklasse steht
nur in `occ findling:diagnose`.

## Teil 5: zwei Variablentexte in `backend/appinfo/info.xml`

Englisch, weil die Datei dort englisch ist. `<display-name>` und `<default>`
bleiben bei beiden unverändert.

**`FINDLING_MAX_CELLS` (D-29-03, #21).** Seit 29-03 deklariert, mit vorläufigem
Text. Vorgeschlagen ist der vorläufige Text plus ein Satz, der in #21 sonst als
Frage zurückkäme: ein neuer Wert holt eine schon übersprungene Tabelle nicht
von selbst zurück.

> Vorläufig (29-03): A whole number of cells per spreadsheet file. The default of 200000 reads ordinary workbooks and keeps a single export with a million rows from taking the machine down. A larger file is skipped with the reason too_many_cells rather than indexed in part. Anything that is not a positive whole number falls back to the default.
>
> Neu (Entwurf 1.4.0): A whole number of cells per spreadsheet file. The default of 200000 reads ordinary workbooks and keeps a single export with a million rows from taking the machine down. A larger file is skipped with the reason too_many_cells rather than indexed in part. Anything that is not a positive whole number falls back to the default. A new value applies to the files read from then on; a spreadsheet already skipped is read again when it changes.

**`FINDLING_EXTRACT_ADDRESS_SPACE_BYTES` (Research Pitfall 7).** Der Satz "Only
one document is read at a time, so the number is the peak and not a multiple"
aus 1.3.2 ist ab 1.4.0 falsch und ist seit 29-03 vorläufig ersetzt. Der Entwurf
fasst den Schluss genauer und nimmt eine zweite Änderung von 1.4.0 auf: große
JPEGs werden seit 29-07 verkleinert dekodiert und erreichen den Deckel kaum
noch.

> Alt (1.3.2): A whole number of bytes. It caps the address space of the process that reads one document, so a broken or hostile file cannot take the machine down with it. The default of 536870912 (512 MB) reads every office document and every scanned page at 300 dpi. Very large photos, around 40 megapixels and up, need more and otherwise end as failed with the reason out_of_memory; 1073741824 (1 GiB) reads them. Only one document is read at a time, so the number is the peak and not a multiple.
>
> Neu (Entwurf 1.4.0): A whole number of bytes. It caps the address space of the process that reads one document, so a broken or hostile file cannot take the machine down with it. The default of 536870912 (512 MB) reads every office document and every scanned page at 300 dpi. Very large PNG and TIFF images, around 40 megapixels and up, need more and otherwise end as failed with the reason out_of_memory; 1073741824 (1 GiB) reads them. Large JPEGs are decoded at reduced scale and rarely reach the cap. The cap holds for each reading process on its own: under Economy one document is read at a time, under Standard and Performance several are read side by side, and each of them may take this much.

Hinweis für die Abnahme: Die Schwelle "around 40 megapixels" ist die gemessene
Zahl aus 1.3.2 und stammt aus der Zeit vor dem verkleinerten JPEG-Weg; für
PNG und TIFF ist sie nicht neu gemessen. Der Entwurf schränkt sie deshalb auf
PNG und TIFF ein und sagt für JPEG nur "rarely", ohne Zahl.

## Teil 6: die Release-Notiz v1.4.0 (englisch, Faktenliste)

Owner-Regel vom 02.10.2026: GitHub-Releases mit englischer Beschreibung als
Faktenliste. Sie geht mit dem Tag in Plan 29-15 hinaus.

> Findling 1.4.0. Both apps need to be on 1.4.0.
>
> - Performance profiles: Economy (the default, unchanged behaviour), Standard and Performance. A pre-check of the hardware runs before a profile takes effect; under Standard and Performance, OCR can run in several slots, as many as the box carries.
> - Search model: int8 stays built in; the more accurate fp32 can be chosen under Standard and Performance and is then downloaded once, with a digest check.
> - Reading and OCR processes run at lowered priority and are the first candidates for the kernel's out-of-memory killer; a reading process killed from outside is retried instead of recorded as damaged (#15, #18, #19).
> - macOS AppleDouble files (`._*`) and Office lock files (`~$*`) are skipped as "System or helper file" and leave the index (#18, #22).
> - A download that arrives shorter than the file is retried instead of recorded as damaged (#18).
> - Greyscale TIFFs with an extra channel marked ExtraSamples 0 or 1 are read (#18).
> - TIFFs with SampleFormat 0 are read: uncompressed ones directly, compressed ones (LZW, Deflate) up to 32 MiB through a corrected copy in memory; larger ones get "Image variant that cannot be read" (#18).
> - Floating point TIFFs (SampleFormat 3, including Float16) get "Image variant that cannot be read" instead of "File damaged" (#18).
> - Large JPEGs are decoded at reduced scale; a header estimate turns the remaining memory cap hits into out_of_memory instead of corrupt (#18).
> - Office files with a .docx, .xlsx or .pptx name that are OLE containers are named "Password protected" or "Old Office format under a new name" (#18).
> - The exception class of the reader is stored for each failed file and shown by `occ findling:diagnose` (#18).
> - After the upgrade, files with verdicts of the fixed classes are re-checked once, with no manual cleanup (#18, #22).
> - `FINDLING_MAX_CELLS` is declared as a deploy option (#21).
> - The slot calculation accounts for the size of the index.
>
> Thanks to budachst for the reports and for the patient diagnosis work behind most of this release (#15, #18, #19, #21, #22).

Die Zeile zur Fehlerklasse nennt nur `occ findling:diagnose`; kommt die Zeile
auf der Verwaltungskarte (Teil 4) dazu, ergänzt 29-15 "and on the admin page".

## Teil 7: die Antworten in den Issues #15, #18, #19, #21, #22

Englisch, Ich-Form, kurz. **Nur Entwurf:** gepostet wird in Plan 29-16, nach
dem Release und erst nach einer erneuten Freigabe des Owners. Kein Issue wird
dabei geschlossen; wo eine Antwort das Schließen anbietet, entscheidet
budachst. Vor dem Entwurf wurde jeder Verlauf ganz gelesen (06.10.2026);
nichts, was budachst schon beantwortet hat, wird erneut gefragt, das Setup
(NC 33.0.8, groupfolders, Gruppen mit "/") ebenfalls nicht.

Zwei Korrekturen an früheren eigenen Kommentaren stehen ausdrücklich in den
Entwürfen, weil der gebaute Stand von ihnen abweicht:

- In #18 stand zweimal "profiles size the ceiling". Gebaut ist das nicht: die
  Profile bestimmen die Zahl der Slots, der Adressraum je Dokument bleibt
  `FINDLING_EXTRACT_ADDRESS_SPACE_BYTES` (`config.py`, kein Bezug in
  `profile.py`).
- In #18 stand für Gleitkomma-TIFFs "real error stored". Gebaut ist die
  Fehlerklasse nur für `failed`-Urteile (29-06); `unsupported_variant` ist
  `skipped` (29-01) und trägt keine Klasse. In #22 stand "excluded by a rule";
  gebaut ist "System or helper file" (29-05, Begründung dort: `excluded` ist
  ein Live-Zeichen der PHP-Seite und wird nie gespeichert).

### #15 (Scanning skips files/folders with funny chars/emojies)

> Findling 1.4.0 is in the store. For this issue it changes two things: a reading process that is killed or restarted from outside is retried instead of counting as a failed attempt, and the reading processes run at lowered priority.
>
> I have to be honest about the limit, though: we never found out why file 1441501 got stuck on your instance (no restart, no kernel kill, no crash in the logs), so I cannot promise that 1.4.0 fixes that file. "Stuck repeatedly" is also not part of the automatic re-check after the upgrade. The quickest test is to rename or re-upload that one PDF once after updating both apps. If it ends as "stuck repeatedly" again, the output of `occ findling:diagnose 1441501` would help me. If it gets indexed, I would close this issue, if that is fine with you.

### #18 (Files marked as corrupted, when they're not)

> Findling 1.4.0 is in the store, with the fixes from this thread:
>
> - `._*` sidecars and `~$*` lock files are skipped as "System or helper file" and leave the index. (In #22 I called this "excluded by a rule"; it got its own label instead, because "excluded" stays reserved for the folders you exclude yourself.)
> - Greyscale TIFFs with an extra channel marked ExtraSamples 0 or 1, your Golfpreis class, are now read.
> - TIFFs with SampleFormat 0 are read from 1.4.0 on: uncompressed ones directly, compressed ones (LZW, Deflate) through a corrected copy in memory; that copy is only made up to a file size of 32 MiB, and a larger compressed SampleFormat-0 TIFF gets the verdict `unsupported_variant` instead of `corrupt`. Floating point TIFFs (SampleFormat 3, including Float16) are not decoded and get `unsupported_variant` as well. Your disguised PNG is in that last group.
> - Large JPEGs are decoded at reduced scale, and a header estimate turns the remaining memory cap hits into `out_of_memory` instead of `corrupt`.
> - Office files under .docx/.xlsx/.pptx names that are OLE containers are named "Password protected" or "Old Office format under a new name".
> - A download that arrives shorter than the file is retried instead of recorded as damaged.
> - For every `failed` file, `occ findling:diagnose` now shows the exception class of the reader.
> - Already recorded verdicts of the fixed classes (`corrupt`, `out_of_memory` and every sidecar) are re-checked once after the upgrade, with no manual cleanup. The re-check starts when both apps are on 1.4.0 and runs in batches alongside the normal index work, so on your instance it will take a while.
>
> Two corrections to what I wrote earlier. First, the profiles do not size the memory ceiling per document: they decide how many documents are read side by side, and the ceiling stays `FINDLING_EXTRACT_ADDRESS_SPACE_BYTES`. For your large print images, raising it (for example to 1073741824) is still the lever for PNG and TIFF images. Second, for the floating point TIFFs no error class is stored: they get the verdict `unsupported_variant`, which is a "skipped" state, and the class is only kept for "failed" ones.
>
> Not in 1.4.0: decoding floating point TIFFs (still only something I will evaluate), a separate "truncated" verdict, and a HEIF/HEIC path for misnamed files. I have not run 1.4.0 against a corpus like yours, so if you post a fresh "failed by reason" snapshot once the re-check has run through, I will read it against this list. I will also open an issue at Pillow for the missing greyscale entries and link it here.

### #19 (Findling admin UI can't connect to backend while scanning)

> Findling 1.4.0 is in the store. The OCR and reading processes now run at lowered priority, so the status call and Nextcloud itself get the CPU first while OCR is busy; that competition for the CPU is what delayed the answers you saw. On your 8 vCPU host the admin page now also offers the Standard and Performance profiles, which run several OCR jobs side by side after a pre-check of the box; Economy stays the default. If the "cannot connect" message still shows up during OCR after the upgrade, let me know which profile is active.

### #21 (Make more config options available in admin UI)

> Findling 1.4.0 declares `FINDLING_MAX_CELLS` as a deploy option (default 200000 cells per spreadsheet), so it can now be set when Findling Backend is deployed, the same way as `FINDLING_EXTRACT_ADDRESS_SPACE_BYTES`. One thing to know: a new value applies to files read from then on; spreadsheets already skipped with "too many cells" are read again when they change. Showing these limits on the admin page is not in 1.4.0; I keep this issue open for that part.

### #22 (More options for excluding files/folders from scanning)

> Findling 1.4.0 skips macOS AppleDouble files (`._*`) automatically, and Office lock files (`~$*`) as well, with no setting. One correction to my earlier comment: they get the verdict "System or helper file", not "Excluded by a rule", because that label stays reserved for the folders you exclude yourself. Files of this kind that are already in the error list are re-checked once after the upgrade and leave it on their own. Bundles (.key and the like) are not handled specially in 1.4.0; my question above, which files from inside a bundle show up and with which reason, is still open whenever you get to it.

## Teil 8: das Pillow-Upstream-Issue (englisch)

Issue zuerst, ein PR erst nach Rückmeldung (Research, State of the Art). Die
Repro-Datei wird im Skript selbst erzeugt; keine Datei, kein Pfad und kein Name
aus #18. Das Skript ist am 06.10.2026 lokal gegen Pillow 12.3.0 gelaufen und
lieferte genau die unten zitierte Ausgabe (Speicheradressen gekürzt).
Gepostet wird in Plan 29-16 nach erneuter Freigabe.

Nicht im Issue, bewusst: die TIFF-Orientierung aus `deferred-items.md`
(Tag 274 = 6). Sie ist lokal beobachtet, aber nicht als Pillow-Fehler
nachgewiesen; ob sie ein eigenes Issue wird, entscheidet der Owner nach einer
Prüfung.

Titel:

> TIFF: greyscale with one extra sample fails to open when ExtraSamples is 0 (unspecified) or 1 (associated alpha)

Text:

> **What did you do?**
>
> Opened a contiguous 8-bit greyscale TIFF with two samples per pixel (PhotometricInterpretation 1, SamplesPerPixel 2, BitsPerSample (8, 8)) whose ExtraSamples tag is 0 (unspecified data) or 1 (associated alpha). Files of this shape come out of older scan and print tools.
>
> **What did you expect to happen?**
>
> The file opens, as it does with ExtraSamples 2 (mode `LA`). With 1 a premultiplied mode such as `La` would fit; with 0 the extra channel could be dropped or kept without alpha meaning.
>
> **What actually happened?**
>
> `PIL.UnidentifiedImageError: cannot identify image file`, raw and LZW alike.
>
> **What are your OS, Python and Pillow versions?**
>
> - OS: Windows 11 (the same failure was seen on Linux in a Debian trixie container)
> - Python: 3.13
> - Pillow: 12.3.0
>
> ```python
> import io
> import struct
>
> import PIL
> from PIL import Image
>
>
> def grey_with_extra_sample(extra_samples: int, compression: str | None) -> bytes:
>     """A 2-sample greyscale TIFF whose ExtraSamples tag (338) is set to the given value."""
>     buffer = io.BytesIO()
>     Image.new("LA", (64, 48), (128, 255)).save(buffer, "TIFF", compression=compression)
>     data = bytearray(buffer.getvalue())
>     order = {b"II": "<", b"MM": ">"}[bytes(data[:2])]
>     (ifd,) = struct.unpack(order + "I", data[4:8])
>     (count,) = struct.unpack(order + "H", data[ifd : ifd + 2])
>     for index in range(count):
>         entry = ifd + 2 + 12 * index
>         tag, kind, _ = struct.unpack(order + "HHI", data[entry : entry + 8])
>         if tag == 338:
>             assert kind == 3  # SHORT, stored inline
>             data[entry + 8 : entry + 10] = struct.pack(order + "H", extra_samples)
>             return bytes(data)
>     raise AssertionError("no ExtraSamples tag written")
>
>
> print("Pillow", PIL.__version__)
> for compression in (None, "tiff_lzw"):
>     for extra in (0, 1, 2):
>         try:
>             with Image.open(io.BytesIO(grey_with_extra_sample(extra, compression))) as image:
>                 image.load()
>                 result = f"ok, mode {image.mode}"
>         except Exception as error:
>             result = f"{type(error).__name__}: {error}"
>         print(f"compression={compression or 'raw'} ExtraSamples={extra}: {result}")
> ```
>
> Output:
>
> ```
> Pillow 12.3.0
> compression=raw ExtraSamples=0: UnidentifiedImageError: cannot identify image file <_io.BytesIO object at 0x...>
> compression=raw ExtraSamples=1: UnidentifiedImageError: cannot identify image file <_io.BytesIO object at 0x...>
> compression=raw ExtraSamples=2: ok, mode LA
> compression=tiff_lzw ExtraSamples=0: UnidentifiedImageError: cannot identify image file <_io.BytesIO object at 0x...>
> compression=tiff_lzw ExtraSamples=1: UnidentifiedImageError: cannot identify image file <_io.BytesIO object at 0x...>
> compression=tiff_lzw ExtraSamples=2: ok, mode LA
> ```
>
> `OPEN_INFO` in `TiffImagePlugin.py` has `(II|MM, 1, (1,), 1, (8, 8), (2,)) -> ("LA", "LA")` but no entry for ExtraSamples 0 or 1 with the same layout. #9514 already ignores unspecified extra samples for PlanarConfiguration 2; this is the contiguous case. Mapping 0 to `LA` would be wrong, since unspecified data is not alpha, so I would suggest a raw mode `LX` for mode `L`, analogous to the existing `PX` for palette images (unpack the grey byte, skip the extra one). For 1, `La` seems the natural target.
>
> Would a PR along these lines be welcome? I am happy to prepare one with test images if the direction is right.

Zum letzten Absatz: Die Aussage zu `PX` und zum fehlenden Eintrag ist in der
Research gegen Pillow main geprüft (`TiffImagePlugin.py`, `Unpack.c`); dass
`La` für ExtraSamples 1 der richtige Zielmodus ist, ist ein Vorschlag und nicht
gemessen. Der Satz zum Debian-Container gibt den Feldbefund aus #18 wieder,
ohne Datei oder Instanz zu nennen; wenn der Owner ihn nicht will, fällt er
ersatzlos weg.

## Teil 9: die Owner-Abnahme in einer Liste

**Offen, zur Entscheidung:**

- **(a) Die englische und die französische Fassung des D-24-04-Satzes**
  (Research Open Question 3). Vorschlag in Teil 1, wörtlich abzunehmen oder zu
  ändern. Der deutsche Satz steht fest und wird nicht berührt. Übernahme in
  29-12 in beide `info.xml` und die READMEs.

**Zur Ratifizierung, bereits gebaut** nach den Empfehlungen, die als
Owner-Vorgabe gelten (29-RESEARCH.md, Open Questions RESOLVED; CONTEXT-Ergänzung
vom 06.10.2026). Hier wird nicht neu entschieden, sondern bestätigt, was schon
im Code steht; eine Ablehnung ist möglich und hat jeweils die genannte Folge.

- **(b) `system_file`, `legacy_format` und `unsupported_variant` sind
  `skipped`, nicht `failed`.** Umgesetzt in Plan 29-01 (Codes unter
  `State.SKIPPED` in allen fünf Kopien und 16 Katalogen), genutzt von 29-05,
  29-07 und 29-08. Folge für den Admin: diese Dateien erscheinen nicht im
  Fehlerzähler, sondern bei den übersprungenen. Folge einer Ablehnung: ein
  neuer Fix-Plan vor 29-12, der die Codes nach `failed` verlegt, samt
  K6-Rückfall, Paritätstests und Katalogen.
- **(c) Die Starlette-Warnung wird per gezieltem `filterwarnings`-Eintrag
  beseitigt, nicht mit `httpx2`.** Umgesetzt in Plan 29-03 (pyproject-Filter
  plus Erstimport in conftest, `httpx2` nicht im Lock). Grund: `httpx2` ist neu
  und von slopcheck als [SUS] eingestuft, und neue Abhängigkeiten nur mit
  Grund. Folge einer Ablehnung: ein neuer Fix-Plan vor 29-12, der `httpx2` als
  Dev-Abhängigkeit nach einer Paketprüfung durch den Owner aufnimmt.
- **(d) `ocr_failed` bleibt außerhalb der Nachprüfung nach dem Upgrade.**
  Umgesetzt in Plan 29-09 (Auswahl ohne `ocr_failed`, per Test gesichert);
  Begründung im Audit 29-14: der verkleinerte JPEG-Weg ändert das Bild der
  Engine nicht, die bekommt ohnehin höchstens 3500 px. Folge einer Ablehnung:
  ein neuer Fix-Plan vor 29-12, der `ocr_failed` in `_RECHECK_FAILED` aufnimmt.
- **(e) Die Grenze von D-29-06(b), wie in Teil 7 benannt** (Ergebnis des
  Prüf-Schritts aus 29-07): TIFFs mit SampleFormat 0 werden ab 1.4.0 gelesen,
  unkomprimiert direkt und komprimiert (LZW, Deflate) über eine korrigierte
  Kopie im Arbeitsspeicher; diese Kopie wird nur bis 32 MiB Dateigröße
  angelegt, ein größeres komprimiertes SampleFormat-0-TIFF bekommt das Urteil
  `unsupported_variant` statt `corrupt`. Gleitkomma-TIFFs (SampleFormat 3,
  auch Float16) werden nicht dekodiert und bekommen ebenfalls
  `unsupported_variant`. Umgesetzt in Plan 29-07 (`_normalise_sample_format`,
  `_SF0_PATCH_MAX_BYTES`). Folge einer Ablehnung: ein neuer Fix-Plan vor 29-12,
  der entweder die 32-MiB-Grenze verschiebt (Speicherpreis: kurzzeitig zwei
  Kopien) oder komprimiertes SampleFormat 0 ganz auf `unsupported_variant`
  stellt; der Satz in Teil 6, Teil 7 und hier wechselt dann mit.

**Außerdem im Entwurf, zur Kenntnis bei der Lektüre** (keine eigene Frage,
aber jede Zeile ist eine Owner-Entscheidung, wenn er sie ändern will): die zwei
neuen Spiegelstriche je Text und ihr Platz (Teil 2), die Abhilfe von
`out_of_memory` samt dem ungeprüften ersten Satz (Teil 4), der Vorschlag
"Error class" für die Verwaltungskarte (Teil 4), die Einschränkung der
40-Megapixel-Schwelle auf PNG und TIFF (Teil 5), die zwei Korrekturen an
früheren #18-Kommentaren und die eine an #22 (Teil 7), der Debian-Satz im
Pillow-Issue (Teil 8).

### Selbstprüfung gegen die Gates (06.10.2026)

Die sechs Beschreibungen aus Teil 2 wurden in eine `info.xml`-Hülle je App
gesetzt und mit `scan_one_measured_figure` und `scan_resident_figure_of_an_info`
aus `backend/tests/test_store_metadata.py` geprüft; der ganze Abschnitt
"Entwurf 1.4.0" wurde auf U+2013 und U+2014 und auf das Emoji-Muster des Gates
geprüft.

Ergebnis: Beide Hüllen ohne Befund; jede der sechs Beschreibungen trägt genau
eine Messzahl (EN 730.2 MB, DE 730,2 MB, FR 730,2 Mo). Der D-24-04-Satz steht
in beiden deutschen Texten zeichengleich mit `24-CONTEXT.md`. Der Abschnitt
enthält kein U+2013, kein U+2014 und kein Emoji. Teil 8 nennt weder budachst
noch einen Datei-, Pfad- oder Containernamen aus #18. "SampleFormat" steht in
Teil 7 und in Teil 9. `backend/tests/test_store_metadata.py` läuft über die
ganze Datei grün (76 passed); der erste Lauf hatte das gesperrte Wort der
Vokabelregel in der #18-Antwort gefunden, es ist ersetzt.

## Die Abnahme 1.4.0

Textabnahme 1.4.0: **2026-10-06, im Wortlaut: "ok abgenommen".** Der Owner
hat den Entwurf Teil 1 bis 9 gesehen und wie vorgelegt abgenommen; das Wort
kam über den Orchestrator von Phase 29 an den Checkpoint von Plan 29-02.

- **(a) EN- und FR-Fassung des D-24-04-Satzes: wie vorgeschlagen
  abgenommen.** Englisch und Französisch stehen damit wörtlich fest, so wie in
  Teil 1; der deutsche Satz bleibt unverändert.
- **(b) bis (e): ratifiziert.** `skipped` für die drei neuen Codes (29-01), der
  `filterwarnings`-Eintrag statt `httpx2` (29-03), `ocr_failed` außerhalb der
  Nachprüfung (29-09) und die Grenze von D-29-06(b) wie in Teil 7 (29-07). Kein
  Fix-Plan vor 29-12 nötig.
- **Die drei offenen Punkte zum Lesen bleiben wie im Entwurf:** die Abhilfe von
  `out_of_memory` (Teil 4), die 40-Megapixel-Schwelle nur für PNG und TIFF
  (Teil 5) und der Satz zum Linux-Container im Pillow-Issue (Teil 8).
- Der Vorschlag "Error class" für die Verwaltungskarte (Teil 4) ist mit dem
  Entwurf abgenommen; ob 29-12 die Zeile einbaut, folgt dem Umfang von 29-12.

Änderungen des Owners am Entwurf: keine.

Die wörtliche Übernahme in beide `info.xml`, die drei READMEs, die Labels und
Kataloge und die zwei Variablentexte ist Plan 29-12. Die Release-Notiz geht
mit dem Tag in 29-15 hinaus. Die fünf Issue-Antworten und das Pillow-Issue
bleiben Entwürfe, bis 29-16 sie nach dem Release und nach einer erneuten
Freigabe des Owners postet.

---

# Entwurf v1.5.0 (Teil Phase 30)

**Owner-Abnahme offen, mit der Store-Text-Abnahme vor Release (REL-05,
Phase 36); Grundlage D-30-06.** Plan 30-08, 10.10.2026. D-30-06 erweitert die
Grenzliste von D-06 (vier Einträge) um einen fünften Eintrag zu Tschechisch.
Der Wortlaut unten ist ein Vorschlag des Planers und noch nicht vom Owner
abgenommen.

Anders als beim Entwurf 1.4.0 steht der Wortlaut schon jetzt in beiden
`info.xml` (alle sechs Beschreibungen) und zeichengleich in der Kurzliste von
`docs/language-analyzers.md`, weil die Gates `LIMITATION_COUNT = 5` und den
Abgleich Doku gegen Store-Text verlangen. Eingereicht ist nichts: die Texte
reisen erst mit dem Release 1.5.0, und das Release folgt erst der Abnahme.
Ändert der Owner den Wortlaut, ändern sich alle drei Stellen gemeinsam (dieser
Abschnitt, die Kurzliste der Doku, die sechs Beschreibungen).

## Teil 1: der fünfte Eintrag der Grenzliste

| Sprache | Wortlaut (letzter Punkt unter der Grenzliste) |
|---|---|
| en ("Known limitations:") | `- Czech: no stemming, inflected forms count as separate words` |
| de ("Bekannte Grenzen:") | `- Tschechisch: keine Stammformreduktion, gebeugte Formen gelten als eigene Wörter` |
| fr ("Limites connues :") | `- Tchèque : pas de racinisation, les formes fléchies comptent comme des mots distincts` |

Langform: `docs/language-analyzers.md`, Abschnitt "Known limits", Absatz
"Czech: no stemming, inflected forms are separate words (CZ-03)", und Abschnitt
"Czech".

## Teil 2: die Suchsprachen-Zeile (D-11), alle sechs Beschreibungen

| Sprache | Wortlaut |
|---|---|
| en | `- Search languages: German and English by default, Spanish, Italian, Dutch, Portuguese and Czech available` |
| de | `- Suchsprachen: Deutsch und Englisch voreingestellt, Spanisch, Italienisch, Niederländisch, Portugiesisch und Tschechisch verfügbar` |
| fr | `- Langues de recherche : allemand et anglais par défaut, espagnol, italien, néerlandais, portugais et tchèque disponibles` |

## Teil 3: die OCR-Zeile, nur `findling` (die Backend-Texte tragen keine)

| Sprache | Wortlaut |
|---|---|
| en | `- OCR for scanned PDFs and images: ten languages available, German, English and French are the default` |
| de | `- Texterkennung für gescannte PDFs und Bilder: zehn Sprachen verfügbar, voreingestellt sind Deutsch, Englisch und Französisch` |
| fr | `- Reconnaissance optique pour les PDF numérisés et les images : dix langues disponibles, allemand, anglais et français par défaut` |

Die drei READMEs nennen in ihrer Faktenzeile zur Texterkennung zehn Sprachen
und Tschechisch in der Klammerliste.

## Teil 4: zwei Variablentexte in `backend/appinfo/info.xml`

- `FINDLING_LANGUAGES`: "Comma separated, out of de, en, es, it, nl, pt and
  cs; cs works without stemming, so inflected forms count as separate words."
  Der Rest des Textes bleibt.
- `FINDLING_OCR_LANGUAGES`: die Liste endet auf "dan (Danish), est (Estonian)
  and ces (Czech)"; der Schlusssatz sagt jetzt "the index side is tuned for
  German and English by default" statt "only", weil der Index seit 1.3.0
  weitere Sprachen tragen kann.

Abnahme durch den Owner: offen (REL-05).

---

# Entwurf v1.5.0 (Teil Phase 31)

**Vom Owner abgenommen am 2026-10-12 (Owner-Abnahme Teil Phase 31): Teil 1
bis Teil 4; Grundlage FMT-01 bis FMT-06, D-31-04, D-31-05.** Plan 31-14,
12.10.2026. Der Wortlaut unten war ein Vorschlag des Planers, vom Ausführenden
nur gekürzt und an die Vokabelregel angepasst; der Owner hat ihn am 12.10.2026
so abgenommen ("wie du empfehlst"). REL-05 selbst bleibt offen: dazu gehören
noch die Abnahme des Teils Phase 30, die Abnahme des Store-Gesamttexts vor dem
Release, die Playwright-Runde und die Einreichung (Phase 36).

Wie beim Teil Phase 30 steht der Wortlaut schon jetzt in beiden `info.xml`
(alle sechs Beschreibungen) und in den drei READMEs, weil das Gate
`test_every_file_type_list_stands_in_the_draft_of_phase_31_character_for_character`
jede Dateitypen-Liste zeichengleich gegen Teil 1 hält. Eingereicht ist nichts:
die Texte reisen erst mit dem Release 1.5.0, und das Release folgt erst der
Abnahme. Ändert der Owner den Wortlaut, ändern sich Teil 1, die sechs
Beschreibungen und die drei READMEs gemeinsam. Die Grenzliste bleibt bei fünf
Einträgen (D-30-06), Messzahl, Anforderungen und alle übrigen Zeilen bleiben
unverändert. Details zu jedem Format stehen in `docs/formats.md`, nicht im
Store-Text.

## Teil 1: die Dateitypen-Liste, alle sechs Beschreibungen

Gleich in `findling` und `findling_backend`. Die erste Zeile jedes Blocks ist
die Überschrift in der Beschreibung.

```
Supported file types:
- PDF (scanned too), DOC, DOCX, PPTX, XLS, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV, mails (EML)
- ZIP files: the files inside, without OCR
- Images through OCR: JPEG, PNG, TIFF, WebP, HEIC
```

```
Unterstützte Dateitypen:
- PDF (auch gescannt), DOC, DOCX, PPTX, XLS, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV, Mails (EML)
- ZIP-Dateien: die enthaltenen Dateien, ohne Texterkennung
- Bilder per Texterkennung: JPEG, PNG, TIFF, WebP, HEIC
```

```
Types de fichiers pris en charge :
- PDF (numérisés aussi), DOC, DOCX, PPTX, XLS, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV, e-mails (EML)
- Fichiers ZIP : les fichiers contenus, sans OCR
- Images par reconnaissance optique : JPEG, PNG, TIFF, WebP, HEIC
```

Unterschied zum Store-Text 1.4.3 (heute im Store), je Sprache gleich gebaut:
DOC und XLS in der ersten Zeile, Mails (EML) am Ende der zweiten, die
ZIP-Zeile neu, HEIC am Ende der Bildzeile. Abweichung vom Planer-Vorschlag:
die ZIP-Zeile sagt "ZIP files", "ZIP-Dateien" und "Fichiers ZIP", weil die
Vokabelregel (E-H2) in diesem Dokument jede Schreibweise des gesperrten
Wortstamms sperrt, auch die englische und die französische (wie in Plan 31-02).

## Teil 2: die README-Zeilen

Je README nur der Absatz unter der Dateitypen-Überschrift, ungebrochen:

> `README.md`: PDF (auch gescannt), DOC, DOCX, PPTX, XLS, XLSX, ODT, ODS, ODP, HTML, RTF, TXT, Markdown, CSV, Mails (EML), ZIP-Dateien (die enthaltenen Dateien, ohne Texterkennung) sowie Bilder (JPEG, PNG, TIFF, WebP, HEIC) per Texterkennung.
>
> `README.en.md`: PDF (scanned too), DOC, DOCX, PPTX, XLS, XLSX, ODT, ODS, ODP, HTML, RTF, TXT, Markdown, CSV, mails (EML), ZIP files (the files inside, without OCR), and images (JPEG, PNG, TIFF, WebP, HEIC) through OCR.
>
> `README.fr.md`: PDF (numérisés aussi), DOC, DOCX, PPTX, XLS, XLSX, ODT, ODS, ODP, HTML, RTF, TXT, Markdown, CSV, e-mails (EML), fichiers ZIP (les fichiers contenus, sans OCR), ainsi que les images (JPEG, PNG, TIFF, WebP, HEIC) par reconnaissance optique.

Mit der Abnahme vom 12.10.2026 folgt in jeder README unter diesem Absatz ein
eigener Absatz mit genau einem Verweis auf `docs/formats.md`; der Absatz oben
bleibt unverändert:

> `README.md`: Grenzen und Details: [docs/formats.md](docs/formats.md).
>
> `README.en.md`: Limits and details: [docs/formats.md](docs/formats.md).
>
> `README.fr.md`: Limites et détails : [docs/formats.md](docs/formats.md).

## Teil 3: die Wortlaute der Urteile (aus Plan 31-02)

Unverändert aus Plan 31-02, hier noch einmal zur Abnahme gebündelt; sie stehen
so in `AdminViewService::REASON_TEXT`, in den 16 Katalogen und in
`docs/formats.md`, Abschnitt "Skip codes". Der Codename des ZIP-Grenzcodes
trägt den gesperrten Wortstamm und steht deshalb nur dort.

| Code | Label EN | Label DE | Abhilfe EN | Abhilfe DE |
|---|---|---|---|---|
| ZIP-Grenzcode (neu) | ZIP file over the safety limits | ZIP-Datei über den Sicherheitsgrenzen | None. ZIP files that are nested too deep, too large, too densely packed or hold too many files are skipped so the container keeps running. | Keine. ZIP-Dateien, die zu tief verschachtelt, zu groß oder zu dicht gepackt sind oder zu viele Dateien enthalten, werden übersprungen, damit der Container weiterläuft. |
| `unsupported_variant` (allgemeiner) | Variant of this format that cannot be read | Variante dieses Formats, die nicht gelesen werden kann | None. The file uses a variant or an encoding Findling cannot read, for example Word 95 or an unusual image encoding. | Keine. Die Datei nutzt eine Variante oder Kodierung, die Findling nicht lesen kann, zum Beispiel Word 95 oder eine ungewöhnliche Bildkodierung. |
| `mime_not_allowed` (nur Abhilfe) | File type not supported | Dateityp nicht unterstützt | None. Findling reads PDF, Office, OpenDocument, text, mails, ZIP files and images. | Keine. Findling liest PDF, Office, OpenDocument, Text, Mails, ZIP-Dateien und Bilder. |

## Teil 4: Vorschlag zur Grenzliste

Frage an den Owner: Soll "ZIP: Inhalt ohne Texterkennung, unter keinem
Typfilter" als sechster Eintrag in die Grenzliste ("Known limitations:",
"Bekannte Grenzen:", "Limites connues :")?

Empfehlung: nein, weil die Grenzliste seit D-06 die Grenzen der Sprachen
sammelt und zeichengleich gegen `docs/language-analyzers.md` geprüft wird,
während "ohne Texterkennung" schon in der ZIP-Zeile von Teil 1 steht und der
Typfilter in `docs/formats.md` und `docs/search-filters.md` erklärt ist.

Entscheid des Owners vom 12.10.2026 (wie empfohlen): nein. ZIP kommt nicht
als sechster Eintrag in die Grenzliste; sie bleibt bei fünf Einträgen
(`LIMITATION_COUNT = 5`), die sechs Beschreibungen und
`docs/language-analyzers.md` bleiben unverändert.

Abnahme durch den Owner: erteilt am 2026-10-12 für Teil 1 bis Teil 4 dieses
Abschnitts (Owner-Abnahme Teil Phase 31). REL-05 bleibt für den Gesamttext
offen.

---

# Entwurf v1.5.0 (Teil Phase 32)

**Owner-Abnahme offen, Teil von REL-05; info.xml und READMEs werden erst nach
der Abnahme geändert.** Plan 32-06, 13.10.2026. Grundlage USRCH-01 bis
USRCH-03, D-32-01 bis D-32-03. Der Wortlaut unten ist ein Vorschlag und noch
nicht vom Owner abgenommen. Eingereicht ist nichts.

## Teil 1: eine neue Zeile der Funktionsliste, alle sechs Beschreibungen

| Sprache | Wortlaut |
|---|---|
| en | `- Filter by file type or folder directly in the Nextcloud search` |
| de | `- Filter nach Dateityp oder Ordner direkt in der Nextcloud-Suche` |
| fr | `- Filtre par type de fichier ou par dossier directement dans la recherche Nextcloud` |

Keine Zahl, keine Grenze im Store-Text: die Grenzen (zwei Filter gleichzeitig
ergeben zwei Gruppen, leerer Wert, Ergebnisseite ohne Ordnerfilter) stehen in
`docs/search-filters.md`, Abschnitt "In the unified search".

## Teil 2: die README-Zeilen

Vorschlag: dieselbe Zeile in der Funktionsliste der drei READMEs, im Wortlaut
von Teil 1 (de in `README.md`, en in `README.en.md`, fr in `README.fr.md`).

Abnahme durch den Owner: offen (REL-05).

---

# Entwurf v1.5.0 (Teil Phase 33)

**Owner-Abnahme offen, Teil von REL-05; info.xml und READMEs werden erst nach
der Abnahme geändert.** Plan 33-08, 14.10.2026. Grundlage EXCL-01 bis EXCL-03,
POL-01, POL-03; D-30-01, D-33-01 bis D-33-03. Der Wortlaut unten ist ein
Vorschlag und noch nicht vom Owner abgenommen. Eingereicht ist nichts.

## Teil 1: eine neue Zeile der Funktionsliste, alle sechs Beschreibungen

Gleich in `findling` und `findling_backend`, Vorschlag für den Platz: hinter
"Keine Konfiguration: der erste Indexlauf startet von selbst".

| Sprache | Wortlaut |
|---|---|
| en | `- Exclude folders or patterns such as *.photoslibrary from the index` |
| de | `- Ordner oder Muster wie *.photoslibrary vom Index ausschließen` |
| fr | `- Exclure de l'index des dossiers ou des motifs comme *.photoslibrary` |

Keine Zahl im Store-Text. Syntax, Grenzen (32 Muster zu je 60 Zeichen, 64
Ordner zu je 256 Byte), abgelehnte Eingaben und die zwei Räumwege stehen in
`docs/admin-page.md`, Abschnitt "Ausschlussmuster".

Eine neue Zeile statt der Änderung einer vorhandenen: die sechs
Beschreibungen nennen Ausschlussregeln heute gar nicht, und das Wort
"Ausschlüsse" in der Funktionsliste der READMEs (Teil 2) meint die Suchsyntax,
also den Ausschluss eines Worts in der Anfrage, nicht die Regeln der
Verwaltungsseite.

## Teil 2: die README-Zeilen

Vorschlag: dieselbe Zeile in der Funktionsliste der drei READMEs ("Was Findling
kann", "What Findling does", "Ce que Findling sait faire"), im Wortlaut von
Teil 1 (de in `README.md`, en in `README.en.md`, fr in `README.fr.md`), am
selben Platz hinter der Zeile "Keine Konfiguration".

Unverändert bleiben `README.md:27` ("Phrasen, Ausschlüsse, Dateityp-Filter"),
`README.en.md:27` ("phrases, exclusions, a file type filter") und
`README.fr.md:28` ("phrases, exclusions, filtre par type de fichier"): die
Zeilen beschreiben die Suchsyntax und sind von Phase 33 nicht betroffen.

## Teil 3: Grenzblock und Hardware-Satz ohne Store-Zeile

Frage an den Owner: Brauchen der Grenzblock "Grenzen je Datei" (POL-01,
Issue #21) und der neu formulierte Hardware-Hinweis (POL-03) eine eigene Zeile
im Store-Text oder in den READMEs?

Empfehlung: nein, wegen der Regel "Kurze Produkttexte". Der Grenzblock zeigt
nur lesend, was schon als Deploy-Option in `backend/appinfo/info.xml`
beschrieben ist; der Weg zum Ändern steht in `docs/admin-page.md`, Abschnitt
"Grenzen je Datei ändern". Der Hardware-Hinweis ist ein Satz der
Verwaltungsseite und keine Funktion.

Davon getrennt und schon in `deferred-items.md` der Phase 33 vermerkt: die
Profilzeile der sechs Beschreibungen und `README.md:61` sagen noch "die Hälfte
der Box" ("half of the box"). Die Seite sagt seit Plan 33-07 nirgends mehr
"box"; ein Wortlaut dafür gehört zur Gesamtabnahme REL-05 in Phase 36.

Abnahme durch den Owner: offen (REL-05).

---

# Entwurf v1.5.0 (Teil Phase 34)

**Owner-Abnahme 19.10.2026; info.xml wird erst mit REL-05 geändert, die
READMEs verlinken die Seite seit Phase 34.** Plan 34-04, 19.10.2026. Grundlage
UMST-03, PE-34-7. Den Wortlaut unten hat der Owner am 19.10.2026 abgenommen
(`.planning/phases/34-umstiegsweg/34-WORTLAUT.md`, Abschnitt D), den Entwurf
als Ganzes in der Abnahme-Runde von Plan 34-05 am selben Tag. Der förmliche
Release-Schritt (info.xml) bleibt bei REL-05. Eingereicht ist nichts.

## Teil 1: eine Verweiszeile, alle sechs Beschreibungen

Gleich in `findling` und `findling_backend`, Platz: eigene Zeile hinter der
Funktionsliste, vor dem Absatz zum MCP Connector. Absolute Tag-URL auf die
Seite der jeweiligen Sprache, keine Zahl im Text.

| Sprache | Wortlaut |
|---|---|
| en | `Switching from fulltextsearch/Elasticsearch: [steps in the documentation](https://github.com/street1983nk/nextcloud-search/blob/v1.5.0/docs/migrate-from-fulltextsearch.en.md)` |
| de | `Umstieg von fulltextsearch/Elasticsearch: [Schritte in der Dokumentation](https://github.com/street1983nk/nextcloud-search/blob/v1.5.0/docs/migrate-from-fulltextsearch.md)` |
| fr | `Passer de fulltextsearch/Elasticsearch à Findling : [étapes dans la documentation](https://github.com/street1983nk/nextcloud-search/blob/v1.5.0/docs/migrate-from-fulltextsearch.fr.md)` |

Tag-Links lösen erst mit v1.5.0 auf; vor der Einreichung prüfen.

## Teil 2: die README-Zeilen

Geändert in Phase 34 nach der Wortlaut-Abnahme (O9, Variante 2): je README ein
kurzer Abschnitt direkt vor "Installation" mit relativem Link auf die Seite der
eigenen Sprache.

Abnahme durch den Owner: Wortlaut und Entwurf erteilt am 19.10.2026 (Plan
34-05); der Release-Schritt info.xml bleibt bei REL-05.

---

# Entwurf v1.5.0 (Gesamttext), abgenommen am 20.10.2026

**Owner-Abnahme 20.10.2026 (Option A, alle Empfehlungen (a)); eingespielt in
beide info.xml, die drei READMEs, CHANGELOG und `docs/embeddings.md` durch Plan
36-11 am 21.10.2026. Eingereicht ist nichts.** Grundlage: Store-Text 1.4.3, die
Teilentwürfe der Phasen 30 bis 34 oben, D-36-08 (Profilsatz nennt die Maschine,
auf der das Backend läuft) und D-36-16 (Zeile Ähnliche Dokumente). Quelle des
Wortlauts: `.planning/phases/36-haertung-und-store-einreichung-1-5-0/36-WORTLAUT.md`,
Teil B und Abschnitt E.

Die Teilentwürfe der Phasen 30 bis 34 sind in diesem Gesamttext aufgegangen; sie
bleiben oben als Historie stehen, ihre offenen Abnahmen schließen mit dieser.
Der Gesamttext trägt keine Zeile zur Sammelklasse blocked_malicious (O8 (a)),
die Grenzliste bleibt bei fünf Einträgen (O10 (a)).

## Teil 1: `findling`, en (ohne `lang`)

```
What Findling does:
- Full text search in the normal Nextcloud search bar
- Filter by file type or folder directly in the Nextcloud search
- OCR for scanned PDFs and images: ten languages available, German, English and French are the default
- Semantic search: finds documents through paraphrases
- Similar documents: a link at every hit on the results page lists files with related content
- Every result is permission-checked by Nextcloud
- No configuration: the first index run starts on its own
- Exclude folders or patterns such as *.photoslibrary from the index
- Performance profiles: Economy by default, Standard and Performance after a pre-check of the hardware
- Search model: int8 built in, the more accurate fp32 can be downloaded once under Standard and Performance
- Privacy: everything runs locally, no telemetry, nothing leaves your server
- Search languages: German and English by default, Spanish, Italian, Dutch, Portuguese and Czech available

Switching from fulltextsearch/Elasticsearch: [steps in the documentation](https://github.com/street1983nk/nextcloud-search/blob/v1.5.0/docs/migrate-from-fulltextsearch.en.md)

Known limitations:
- Spanish: año and ano are treated as the same word
- Portuguese: spellings before and after the spelling reform are not unified
- Compound words are split for German and Dutch only
- French has no full text analysis chain for document text
- Czech: no stemming, inflected forms count as separate words

Together with the [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forms the retrieval layer for your own RAG: AI assistants search your document contents with exactly the rights of the asking user, and no content leaves your server.

Supported file types:
- PDF (scanned too), DOC, DOCX, PPTX, XLS, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV, mails (EML)
- ZIP files: the files inside, without OCR
- Images through OCR: JPEG, PNG, TIFF, WebP, HEIC

Requirements:
- Nextcloud 33 to 35, apps: AppAPI, Findling Backend (External Apps), Findling
- RAM: 4 GB is enough, 730.2 MB resident after an index run, under a hard 2 GB limit (measured)
- CPU: 2 cores are enough, amd64 and arm64

Without any change on your side, Findling keeps running as economically as before. Anyone with more hardware can use a profile to free at most half of the machine the backend runs on (Standard profile) or everything but one core (Performance profile).

Enterprise support and paid add-ons: request a quote at admin@infranode.dev
```

## Teil 2: `findling`, de

```
Was Findling kann:
- Volltextsuche über die normale Nextcloud-Suchleiste
- Filter nach Dateityp oder Ordner direkt in der Nextcloud-Suche
- Texterkennung für gescannte PDFs und Bilder: zehn Sprachen verfügbar, voreingestellt sind Deutsch, Englisch und Französisch
- Semantische Suche: findet Dokumente auch über Umschreibungen
- Ähnliche Dokumente: ein Link an jedem Treffer der Ergebnisseite listet Dateien mit verwandtem Inhalt
- Jeder Treffer wird von Nextcloud rechtegeprüft
- Keine Konfiguration: der erste Indexlauf startet von selbst
- Ordner oder Muster wie *.photoslibrary vom Index ausschließen
- Leistungsprofile: Sparsam voreingestellt, Standard und Leistung nach einer Vorab-Prüfung der Hardware
- Suchmodell: int8 eingebaut, das genauere fp32 unter Standard und Leistung einmalig ladbar
- Datenschutz: alles läuft lokal, keine Telemetrie, nichts verlässt den Server
- Suchsprachen: Deutsch und Englisch voreingestellt, Spanisch, Italienisch, Niederländisch, Portugiesisch und Tschechisch verfügbar

Umstieg von fulltextsearch/Elasticsearch: [Schritte in der Dokumentation](https://github.com/street1983nk/nextcloud-search/blob/v1.5.0/docs/migrate-from-fulltextsearch.md)

Bekannte Grenzen:
- Spanisch: año und ano gelten als dasselbe Wort
- Portugiesisch: Schreibweisen vor und nach der Rechtschreibreform werden nicht vereinheitlicht
- Zusammengesetzte Wörter werden nur für Deutsch und Niederländisch zerlegt
- Französisch hat keine eigene Analysekette für den Dokumenttext
- Tschechisch: keine Stammformreduktion, gebeugte Formen gelten als eigene Wörter

Zusammen mit dem [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector) ergibt Findling die Retrieval-Schicht für Ihr eigenes RAG: KI-Assistenten durchsuchen Ihre Dokumentinhalte mit genau den Rechten des fragenden Nutzers, und kein Inhalt verlässt Ihren Server.

Unterstützte Dateitypen:
- PDF (auch gescannt), DOC, DOCX, PPTX, XLS, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV, Mails (EML)
- ZIP-Dateien: die enthaltenen Dateien, ohne Texterkennung
- Bilder per Texterkennung: JPEG, PNG, TIFF, WebP, HEIC

Anforderungen:
- Nextcloud 33 bis 35, Apps: AppAPI, Findling Backend (External Apps), Findling
- RAM: 4 GB genügen, 730,2 MB resident nach einem Indexlauf, unter einer harten 2-GB-Grenze (gemessen)
- CPU: 2 Kerne genügen, amd64 und arm64

Ohne Zutun läuft Findling unverändert sparsam wie bisher. Wer mehr Hardware hat, gibt per Profil frei: höchstens die Hälfte der Maschine, auf der das Backend läuft (Profil Standard), oder alles bis auf einen Kern (Profil Leistung).

Enterprise-Support und bezahlte Add-ons: Angebot anfordern unter admin@infranode.dev
```

## Teil 3: `findling`, fr

```
Ce que Findling sait faire :
- Recherche plein texte dans la barre de recherche normale de Nextcloud
- Filtre par type de fichier ou par dossier directement dans la recherche Nextcloud
- Reconnaissance optique pour les PDF numérisés et les images : dix langues disponibles, allemand, anglais et français par défaut
- Recherche sémantique : trouve les documents par des périphrases
- Documents similaires : un lien sur chaque résultat de la page de résultats liste les fichiers au contenu proche
- Chaque résultat est vérifié par Nextcloud selon vos droits
- Aucune configuration : la première indexation démarre d'elle-même
- Exclure de l'index des dossiers ou des motifs comme *.photoslibrary
- Profils de performance : Économe par défaut, Standard et Performance après une vérification préalable du matériel
- Modèle de recherche : int8 intégré, le fp32 plus précis se télécharge une fois sous Standard et Performance
- Confidentialité : tout fonctionne localement, aucune télémétrie, rien ne quitte votre serveur
- Langues de recherche : allemand et anglais par défaut, espagnol, italien, néerlandais, portugais et tchèque disponibles

Passer de fulltextsearch/Elasticsearch à Findling : [étapes dans la documentation](https://github.com/street1983nk/nextcloud-search/blob/v1.5.0/docs/migrate-from-fulltextsearch.fr.md)

Limites connues :
- Espagnol : año et ano sont traités comme le même mot
- Portugais : les graphies d'avant et d'après la réforme orthographique ne sont pas unifiées
- Les mots composés ne sont découpés que pour l'allemand et le néerlandais
- Le français n'a pas de chaîne d'analyse plein texte pour le contenu des documents
- Tchèque : pas de racinisation, les formes fléchies comptent comme des mots distincts

Avec le [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forme la couche de récupération de votre propre RAG : les assistants IA cherchent dans le contenu de vos documents avec exactement les droits de l'utilisateur qui demande, et aucun contenu ne quitte votre serveur.

Types de fichiers pris en charge :
- PDF (numérisés aussi), DOC, DOCX, PPTX, XLS, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV, e-mails (EML)
- Fichiers ZIP : les fichiers contenus, sans OCR
- Images par reconnaissance optique : JPEG, PNG, TIFF, WebP, HEIC

Prérequis :
- Nextcloud 33 à 35, applications : AppAPI, Findling Backend (External Apps), Findling
- RAM : 4 Go suffisent, 730,2 Mo résidents après une indexation, sous une limite stricte de 2 Go (mesuré)
- CPU : 2 cœurs suffisent, amd64 et arm64

Sans aucune intervention, Findling continue de fonctionner aussi sobrement qu'avant. Avec plus de matériel, un profil libère au plus la moitié de la machine sur laquelle tourne le service (profil Standard) ou tout sauf un cœur (profil Performance).

Support entreprise et modules payants : demande de devis à admin@infranode.dev
```

## Teil 4: `findling_backend`, en (ohne `lang`)

```
What Findling Backend is:
- The External App behind the Findling search app: text extraction, OCR and the search index
- Runs entirely inside your own instance and does nothing without the Findling app
- Never modifies your files
- Performance profile and search model are chosen on the admin page of the Findling app
- Filter by file type or folder directly in the Nextcloud search
- Similar documents: a link at every hit on the results page lists files with related content
- Exclude folders or patterns such as *.photoslibrary from the index
- Privacy: everything runs locally, no telemetry, nothing leaves your server
- Search languages: German and English by default, Spanish, Italian, Dutch, Portuguese and Czech available

Switching from fulltextsearch/Elasticsearch: [steps in the documentation](https://github.com/street1983nk/nextcloud-search/blob/v1.5.0/docs/migrate-from-fulltextsearch.en.md)

Known limitations:
- Spanish: año and ano are treated as the same word
- Portuguese: spellings before and after the spelling reform are not unified
- Compound words are split for German and Dutch only
- French has no full text analysis chain for document text
- Czech: no stemming, inflected forms count as separate words

Together with the [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forms the retrieval layer for your own RAG: AI assistants search your document contents with exactly the rights of the asking user, and no content leaves your server.

Supported file types:
- PDF (scanned too), DOC, DOCX, PPTX, XLS, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV, mails (EML)
- ZIP files: the files inside, without OCR
- Images through OCR: JPEG, PNG, TIFF, WebP, HEIC

Requirements:
- Nextcloud 33 to 35, apps: AppAPI, Findling Backend (External Apps), Findling
- RAM: 4 GB is enough, 730.2 MB resident after an index run, under a hard 2 GB limit (measured)
- CPU: 2 cores are enough, amd64 and arm64

Without any change on your side, Findling keeps running as economically as before. Anyone with more hardware can use a profile to free at most half of the machine the backend runs on (Standard profile) or everything but one core (Performance profile).

Enterprise support and paid add-ons: request a quote at admin@infranode.dev
```

## Teil 5: `findling_backend`, de

```
Was Findling Backend ist:
- Die External App hinter der Such-App Findling: Textauszug, Texterkennung und der Suchindex
- Läuft komplett in Ihrer eigenen Instanz und tut ohne die App Findling nichts
- Verändert nie Ihre Dateien
- Leistungsprofil und Suchmodell werden in der Verwaltung der App Findling gewählt
- Filter nach Dateityp oder Ordner direkt in der Nextcloud-Suche
- Ähnliche Dokumente: ein Link an jedem Treffer der Ergebnisseite listet Dateien mit verwandtem Inhalt
- Ordner oder Muster wie *.photoslibrary vom Index ausschließen
- Datenschutz: alles läuft lokal, keine Telemetrie, nichts verlässt den Server
- Suchsprachen: Deutsch und Englisch voreingestellt, Spanisch, Italienisch, Niederländisch, Portugiesisch und Tschechisch verfügbar

Umstieg von fulltextsearch/Elasticsearch: [Schritte in der Dokumentation](https://github.com/street1983nk/nextcloud-search/blob/v1.5.0/docs/migrate-from-fulltextsearch.md)

Bekannte Grenzen:
- Spanisch: año und ano gelten als dasselbe Wort
- Portugiesisch: Schreibweisen vor und nach der Rechtschreibreform werden nicht vereinheitlicht
- Zusammengesetzte Wörter werden nur für Deutsch und Niederländisch zerlegt
- Französisch hat keine eigene Analysekette für den Dokumenttext
- Tschechisch: keine Stammformreduktion, gebeugte Formen gelten als eigene Wörter

Zusammen mit dem [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector) ergibt Findling die Retrieval-Schicht für Ihr eigenes RAG: KI-Assistenten durchsuchen Ihre Dokumentinhalte mit genau den Rechten des fragenden Nutzers, und kein Inhalt verlässt Ihren Server.

Unterstützte Dateitypen:
- PDF (auch gescannt), DOC, DOCX, PPTX, XLS, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV, Mails (EML)
- ZIP-Dateien: die enthaltenen Dateien, ohne Texterkennung
- Bilder per Texterkennung: JPEG, PNG, TIFF, WebP, HEIC

Anforderungen:
- Nextcloud 33 bis 35, Apps: AppAPI, Findling Backend (External Apps), Findling
- RAM: 4 GB genügen, 730,2 MB resident nach einem Indexlauf, unter einer harten 2-GB-Grenze (gemessen)
- CPU: 2 Kerne genügen, amd64 und arm64

Ohne Zutun läuft Findling unverändert sparsam wie bisher. Wer mehr Hardware hat, gibt per Profil frei: höchstens die Hälfte der Maschine, auf der das Backend läuft (Profil Standard), oder alles bis auf einen Kern (Profil Leistung).

Enterprise-Support und bezahlte Add-ons: Angebot anfordern unter admin@infranode.dev
```

## Teil 6: `findling_backend`, fr

```
Ce qu'est Findling Backend :
- L'External App derrière l'application de recherche Findling : extraction de texte, reconnaissance optique et index
- Fonctionne entièrement dans votre propre instance et ne fait rien sans l'application Findling
- Ne modifie jamais vos fichiers
- Le profil de performance et le modèle de recherche se choisissent dans la page d'administration de l'application Findling
- Filtre par type de fichier ou par dossier directement dans la recherche Nextcloud
- Documents similaires : un lien sur chaque résultat de la page de résultats liste les fichiers au contenu proche
- Exclure de l'index des dossiers ou des motifs comme *.photoslibrary
- Confidentialité : tout fonctionne localement, aucune télémétrie, rien ne quitte votre serveur
- Langues de recherche : allemand et anglais par défaut, espagnol, italien, néerlandais, portugais et tchèque disponibles

Passer de fulltextsearch/Elasticsearch à Findling : [étapes dans la documentation](https://github.com/street1983nk/nextcloud-search/blob/v1.5.0/docs/migrate-from-fulltextsearch.fr.md)

Limites connues :
- Espagnol : año et ano sont traités comme le même mot
- Portugais : les graphies d'avant et d'après la réforme orthographique ne sont pas unifiées
- Les mots composés ne sont découpés que pour l'allemand et le néerlandais
- Le français n'a pas de chaîne d'analyse plein texte pour le contenu des documents
- Tchèque : pas de racinisation, les formes fléchies comptent comme des mots distincts

Avec le [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forme la couche de récupération de votre propre RAG : les assistants IA cherchent dans le contenu de vos documents avec exactement les droits de l'utilisateur qui demande, et aucun contenu ne quitte votre serveur.

Types de fichiers pris en charge :
- PDF (numérisés aussi), DOC, DOCX, PPTX, XLS, XLSX, ODT, ODS, ODP
- HTML, RTF, TXT, Markdown, CSV, e-mails (EML)
- Fichiers ZIP : les fichiers contenus, sans OCR
- Images par reconnaissance optique : JPEG, PNG, TIFF, WebP, HEIC

Prérequis :
- Nextcloud 33 à 35, applications : AppAPI, Findling Backend (External Apps), Findling
- RAM : 4 Go suffisent, 730,2 Mo résidents après une indexation, sous une limite stricte de 2 Go (mesuré)
- CPU : 2 cœurs suffisent, amd64 et arm64

Sans aucune intervention, Findling continue de fonctionner aussi sobrement qu'avant. Avec plus de matériel, un profil libère au plus la moitié de la machine sur laquelle tourne le service (profil Standard) ou tout sauf un cœur (profil Performance).

Support entreprise et modules payants : demande de devis à admin@infranode.dev
```

## Teil 7: die README-Zeilen

Je README drei neue Zeilen der Funktionsliste (Filter hinter der Volltextzeile,
Ähnliche Dokumente hinter der semantischen Suche, Ausschlüsse hinter "Keine
Konfiguration") mit dem Wortlaut der Store-Zeilen ihrer Sprache, dazu der
Profilsatz der Anforderungen im Wortlaut von D-36-08. Die übrigen Zeilen bleiben.

| README | Profilsatz (Anforderungen) |
|---|---|
| `README.md` | gibt per Profil frei: höchstens die Hälfte der Maschine, auf der das Backend läuft (Profil Standard), oder alles bis auf einen Kern (Profil Leistung) |
| `README.en.md` | free at most half of the machine the backend runs on (Standard profile) or everything but one core (Performance profile) |
| `README.fr.md` | un profil libère au plus la moitié de la machine sur laquelle tourne le service (profil Standard) ou tout sauf un cœur (profil Performance) |

## Teil 8: die Release-Notiz v1.5.0

```
Findling 1.5.0. Both apps need to be on 1.5.0.
- New formats: mails (EML), ZIP files, DOC, XLS and HEIC, read once after the upgrade without a full reindex.
- Czech as a search language and for OCR.
- Unified search: filter by type group or folder.
- Exclusion patterns such as *.photoslibrary on the admin page (#22); limits per file shown (#21).
- Similar documents from every hit on the results page.
- Migration guide from fulltextsearch/Elasticsearch.
- Hardening: hostile files end as blocked_malicious with a detail code; deleted users and storages leave the index.
- Source of the tag and the corresponding source packages attached to this release.
**Full Changelog**: https://github.com/street1983nk/nextcloud-search/compare/v1.4.3...v1.5.0
```

Tag-Links `blob/v1.5.0` und der Compare-Link lösen erst nach dem Tag auf;
Prüfung vor der Einreichung.

---

# Release-Checkliste v1.5.0 (REL-05): Corresponding source

Seit Plan 31-01 verteilt das Backend-Image mit dem pillow-heif-Wheel drei native
Bibliotheken als Binärdateien: x265 (GPL-2.0-or-later), libheif und libde265
(beide LGPL-3.0). Wer sie verteilt, muss den vollständigen korrespondierenden
Quelltext samt Build-Skripten bereithalten. Die vier exakten Quellpakete stehen
mit SHA-256 in THIRD-PARTY.md, Abschnitt "Corresponding source of the native
libraries in the image", und deckungsgleich in
`scripts/release/corresponding_source.py`. Ausgeführt wird dieser Punkt bei
REL-05 in Phase 36.

**Wichtig, belegt in Plan 31-01:** Das Repository veröffentlicht
unveränderliche Releases (`gh api repos/street1983nk/nextcloud-search/immutable-releases`
meldet `enabled: true`; v1.4.2 trägt `isImmutable: true`). Einem
veröffentlichten Release lässt sich kein Asset mehr hinzufügen; ein späteres
`gh release upload` endet mit HTTP 422 "Cannot upload assets to an immutable
release" (so geschehen beim ersten Anlegen von `source-1.5-dev`). Die vier
Quellpakete müssen deshalb im selben `gh release create` mitreisen, das
`release.yml` für `vX.Y.Z` ausführt (gh legt dann erst einen Entwurf an, lädt
hoch und veröffentlicht zuletzt). `release.yml` wird in Plan 31-01 nicht
geändert; die Änderung gehört zu REL-05.

- [ ] **Corresponding source in `release.yml`:** vor dem Schritt, der mit
  `gh release create` das GitHub-Release anlegt, einen Schritt einfügen, der

  ```bash
  python3 scripts/release/corresponding_source.py fetch dist/source
  ```

  ausführt (stdlib, kein Netz außer den vier HTTPS-Quellen, bricht bei
  falschem SHA-256 ab), und dem `gh release create` die vier Dateien
  `dist/source/pillow_heif-*.tar.gz`, `dist/source/x265_*.tar.gz`,
  `dist/source/libde265-*.tar.gz` und `dist/source/libheif-*.tar.gz` als
  weitere Assets mitgeben. `dist/` ist in `.gitignore`, die Quellpakete landen
  nie im Repository.
- [ ] **Prüfschritt:** die Assets frisch vom Release laden und gegen die Tabelle
  prüfen; der Punkt ist erst erledigt, wenn alle vier Zeilen "ok" melden und der
  Exitcode 0 ist:

  ```bash
  gh release download vX.Y.Z --repo street1983nk/nextcloud-search -D /tmp/check       -p 'pillow_heif-*.tar.gz' -p 'x265_*.tar.gz' -p 'libde265-*.tar.gz' -p 'libheif-*.tar.gz'
  uv run --no-project python scripts/release/corresponding_source.py --verify-only /tmp/check
  ```
- [ ] Ändert sich der pillow-heif-Pin, ändern sich die Liste im Skript und die
  Tabelle in THIRD-PARTY.md gemeinsam (Versionen und Hashes aus
  `libheif/build_libs.py` des neuen sdist und aus `LICENSES_bundled.txt` des
  neuen Wheels); `backend/tests/test_corresponding_source.py` hält beide und den
  Pin zusammen.
- [x] **Stand für 1.5.0:** x265 4.3, libheif 1.23.6 (pillow-heif 1.8.1, Plan
  36-02), libde265 bleibt 1.1.3. Gelesen aus `libheif/build_libs.py` des sdist
  1.8.1 und aus `LICENSES_bundled.txt` der Linux-Wheels (x86_64 und aarch64
  gleichlautend); SHA-256 aus eigenem Download, gegengeprüft am Digest der
  GitHub-Release-Assets. Der Stempel `RECIPE_READ_FOR_PILLOW_HEIF` im Skript
  wird rot, sobald `backend/uv.lock` eine andere pillow-heif-Version auflöst.
  Ein neuer Spiegel `source-1.5-dev.3` für das dev-Image wird hier nicht
  angelegt (Owner-Wort in Plan 36-13).
- [x] **Spiegel `source-1.5-dev.3` für das dev-Image: veröffentlicht am
  21.10.2026.** Owner-Entscheid in Plan 36-13 am 21.10.2026: "Anlegen
  (Empfohlen)", mit der Einschränkung, dass `publish --tag source-1.5-dev.3`
  erst mit dem nächsten Owner-Wort in Plan 36-14 läuft. Am 21.10.2026 lokal
  geholt (`fetch`) und mit `--verify-only` geprüft, alle vier Zeilen "ok",
  Exitcode 0: pillow_heif-1.8.1.tar.gz (521ebffb...), x265_4.3.tar.gz
  (83c53e4c...), libde265-1.1.3.tar.gz (554228bd...), libheif-1.23.6.tar.gz
  (4484346d...). Owner-Wort in Plan 36-14 am 21.10.2026: "ok". Veröffentlicht
  mit `corresponding_source.py publish --tag source-1.5-dev.3 --source-dir
  <geprüftes Verzeichnis> --target b6bd308d`:
  https://github.com/street1983nk/nextcloud-search/releases/tag/source-1.5-dev.3
  (Pre-Release, nicht latest, `isImmutable: true`, veröffentlicht
  2026-10-21T11:01:17Z, Tag auf b6bd308d, vier Assets mit 17395786, 2052112,
  324452 und 2373898 Byte). Prüfung: `gh release download source-1.5-dev.3`
  in ein frisches Verzeichnis, darauf `--verify-only`: alle vier Zeilen "ok"
  mit den Hashes oben, Exitcode 0. Damit ist `source-1.5-dev.3` der Spiegel
  für `:dev`.

`publish --tag` des Skripts legt ein Pre-Release mit den vier Quellpaketen im
selben Aufruf an (nie als latest markiert), weist ein schon veröffentlichtes
unveränderliches Release ab und weist Tags der Form `vX.Y.Z` ab; es ist für den
Spiegel des Entwicklungsimages gedacht. Der derzeitige Spiegel für
`ghcr.io/street1983nk/findling_backend:dev` ist seit dem 21.10.2026 das
Pre-Release `source-1.5-dev.3` (Plan 36-14); davor war es `source-1.5-dev.2`,
angelegt in Plan 31-01. Das erste Pre-Release
`source-1.5-dev` blieb wegen der Unveränderlichkeit ohne Assets und verweist in
seinem Text auf `source-1.5-dev.2`. Tags dieser Form starten keinen Workflow,
seit alle Workflows mit push-Trigger nur Branches und `v[0-9]+.[0-9]+.[0-9]+`
annehmen (`backend/tests/test_workflow_tag_triggers.py`).

---

# Entwurf v1.6.0 (Gesamttext), abgenommen am 29.10.2026

**Owner-Abnahme 29.10.2026 in einer Remote-Runde (alle Punkte wie empfohlen,
GO für Tag und Einreichung); Wortlaut, Datum und Kanal in
`.planning/phases/40-haertung-und-store-einreichung-1-6-0/40-ABNAHME.md`.**
Grundlage: `40-OWNER-VORLAGE.md` derselben Phase.

Namen und Beschreibungen wie 1.5.1, Doku-Links auf blob/v1.6.0, discussion-Link neu.
Store-Changelog ist CHANGELOG.md, Abschnitt [1.6.0], unverändert.
`backend/tests/test_store_metadata.py` hält diesen Abschnitt gegen
`php/l10n/de.json` und die Release-Notiz gegen den Compare-Link
(`scan_full_text_1_6_0`).

## Teil 1: die Sätze der Admin-Seite

Mehrfachzählungs-Satz (geändert, Plan 39-01):

- en: External storages mounted once per user are counted once per mount here, so the same file can stand in this figure several times.
- de: Je Nutzer einmal eingebundene externe Speicher werden hier je Einbindung gezählt, dieselbe Datei kann daher mehrfach in dieser Zahl stehen.
- fr: Les stockages externes montés une fois par utilisateur sont comptés ici une fois par montage, le même fichier peut donc figurer plusieurs fois dans ce chiffre.

Satz bei null bewusst ausgelassenen Dateien (neu, Plan 39-01):

- en: Nothing is left out on purpose right now. Files that are too large, of a type Findling does not read, or excluded by a rule would be counted here, and they are not in the denominator above.
- de: Derzeit ist nichts bewusst ausgelassen. Hier stünden Dateien, die zu groß sind, von einem Typ, den Findling nicht liest, oder durch eine Regel ausgeschlossen, und sie zählen nicht im Nenner darüber.
- fr: Rien n'est volontairement laissé de côté pour l'instant. Seraient comptés ici les fichiers trop volumineux, d'un type que Findling ne lit pas, ou exclus par une règle, et ils ne figurent pas au dénominateur ci-dessus.

Hinweis nach einer Änderung der Ausschlussregeln (neu, Plan 39-01):

- en: The exclusion rules were changed. The search applies them at once, the counters on this page follow once they have been worked out again.
- de: Die Ausschlussregeln wurden geändert. Die Suche wendet sie sofort an, die Zähler auf dieser Seite folgen, sobald sie neu ermittelt sind.
- fr: Les règles d'exclusion ont été modifiées. La recherche les applique immédiatement, les compteurs de cette page suivent dès qu'ils ont été recalculés.

Stummes Content-Gateway (neu, Plan 40-06, Issue #36):

- en: The content gateway did not answer on the last indexing pass. The affected files stay in the queue and are tried again; the search keeps answering.
- de: Das Content-Gateway hat beim letzten Indexierungslauf nicht geantwortet. Die betroffenen Dateien bleiben in der Warteschlange und werden erneut versucht; die Suche antwortet weiter.
- fr: La passerelle de contenu n'a pas répondu lors du dernier passage d'indexation. Les fichiers concernés restent dans la file d'attente et seront réessayés. La recherche continue de répondre.

## Teil 2: Release-Notiz v1.6.0

```
Findling 1.6.0. Both apps need to be on 1.6.0.
- A file the content gateway refuses no longer blocks indexing: it ends as failed (gateway_error), the rest of the pass goes on, and the log names the HTTP status (#36).
- A content gateway that does not answer is named on the admin page and in /status; an aborted pass leaves no half indexed document, and the search keeps answering on a broken mount (#36).
- /status answers at once, the language fill level is measured in the background (#19).
- Coverage counts SMB and SFTP mounts with a per-user login once per share; new hints when nothing is left out and after a change of the exclusion rules.
- The tunnel watcher reports a reissued HaRP certificate and takes over new files under /certs/frp without a new registration (docs/harp-tunnel.md).
- Discussion link in the store; security and dependency updates (filelock CVE fixes, fastapi, pypdf, striprtf).
**Full Changelog**: https://github.com/street1983nk/nextcloud-search/compare/v1.5.1...v1.6.0
```

Tag-Links `blob/v1.6.0` und der Compare-Link lösen erst nach dem Tag auf;
Prüfung vor der Einreichung (Plan 40-05).

---

# Entwurf v1.6.0 (Teil Phase 37), abgenommen am 28.10.2026

Owner-Entscheide D-37-05 bis D-37-08 vom 28.10.2026 ("wie empfohlen",
Phase 37, Plan 37-01). Neu in 1.6.0 ist nur das `discussion`-Element; Namen
und Beschreibungen bleiben die ausgelieferte Fassung 1.5.1. Eingereicht wird
erst mit 1.6.0 (Phase 40). Version 1.6.0 seit Plan 40-02 (28.10.2026); die
Doku-Links der Beschreibungen zeigen auf blob/v1.6.0, sonst bleiben Namen
und Beschreibungen die Fassung 1.5.1.
`backend/tests/test_store_metadata.py` hält diesen Abschnitt gegen beide
`info.xml` (`scan_phase_37_draft`, `scan_identity`, `scan_discussion`).

App-IDs findling und findling_backend unverändert.

Namen (D-37-05 für `findling`, D-37-06 für `findling_backend`, Byte für Byte
wie seit 1.5.1):

| App | Sprache | Element | Wert |
|---|---|---|---|
| findling | en | `<name>` | Findling Search |
| findling | de | `<name lang="de">` | Findling Suche |
| findling | fr | `<name lang="fr">` | Findling Recherche |
| findling_backend | en | `<name>` | Findling Backend |
| findling_backend | de | `<name lang="de">` | Findling Backend |
| findling_backend | fr | `<name lang="fr">` | Findling Backend |

Discussion-Link (D-37-07, STORE-02), in beiden `info.xml` genau einmal,
zwischen `<website>` und `<bugs>` wie in der Store-XSD:

https://help.nextcloud.com/t/findling-1-2-0-and-mcp-connector-0-2-1-released/249775

Gemessen am 28.10.2026 um 13:30 Uhr (12:30Z): HTTP 200, keine Weiterleitung.

Querverweis auf den MCP Connector (D-37-08 = a): der Satz bleibt in allen
sechs Beschreibungen unverändert, genau einmal je Beschreibung:

- en: Together with the [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forms the retrieval layer for your own RAG: AI assistants search your document contents with exactly the rights of the asking user, and no content leaves your server.
- de: Zusammen mit dem [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector) ergibt Findling die Retrieval-Schicht für Ihr eigenes RAG: KI-Assistenten durchsuchen Ihre Dokumentinhalte mit genau den Rechten des fragenden Nutzers, und kein Inhalt verlässt Ihren Server.
- fr: Avec le [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forme la couche de récupération de votre propre RAG : les assistants IA cherchent dans le contenu de vos documents avec exactement les droits de l'utilisateur qui demande, et aucun contenu ne quitte votre serveur.

Die Regel "Nur EIN Satz zum MCP Connector, und keine RAG-Wortwahl" weiter
oben bleibt unverändert; die Spannung zwischen ihr und dem ausgelieferten Satz
hat der Owner mit D-37-08 bewusst so belassen.

---

# Entwurf v1.6.2 (Gesamttext), abgenommen am 04.11.2026

**Owner-Abnahme 04.11.2026 in einer Runde ("Go für alles": alle Punkte wie
empfohlen, GO für Tag und Einreichung); Wortlaut, Datum und Kanal in
`.planning/phases/41-findling-1-6-2-backup-pause-schalter-37-backup-doku-25-fixes/41-ABNAHME.md`.**
Grundlage: `41-OWNER-VORLAGE.md` derselben Phase.

Namen und Beschreibungen wie 1.6.1, Doku-Links auf blob/v1.6.2, Version und
`image-tag` 1.6.2; die Companion-`info.xml` trägt zusätzlich die Befehle
`findling:pause` und `findling:resume` unter `<commands>`. Store-Changelog ist
CHANGELOG.md, Abschnitt [1.6.2], unverändert. `backend/tests/test_store_metadata.py`
hält diesen Abschnitt gegen `php/l10n/de.json` und die Release-Notiz gegen den
Compare-Link (`scan_full_text_1_6_2`).

## Teil 1: die Sätze der Admin-Seite

Hinweis zu `gateway_error` (geändert, Plan 41-01, Schlüsselwechsel):

- en: Nextcloud could not open the file, often because its storage was not available. The nightly comparison tries it again up to three times, and a change to the file tries it at once.
- de: Nextcloud konnte die Datei nicht öffnen, oft weil ihr Speicher nicht verfügbar war. Der nächtliche Abgleich versucht es bis zu dreimal erneut, eine Änderung an der Datei sofort.
- fr: Nextcloud n'a pas pu ouvrir le fichier, souvent parce que son stockage n'était pas disponible. La comparaison nocturne réessaie jusqu'à trois fois, et une modification du fichier relance aussitôt.

Schalter (neu, Plan 41-06):

- en: Pause indexing
- de: Indexierung pausieren
- fr: Mettre l'indexation en pause

Schalter (neu, Plan 41-06):

- en: Resume indexing
- de: Indexierung fortsetzen
- fr: Reprendre l'indexation

Zustand pausiert (neu, Plan 41-06):

- en: Indexing is paused for a backup. Search keeps working.
- de: Die Indexierung ist für ein Backup pausiert. Die Suche läuft weiter.
- fr: L'indexation est en pause pour une sauvegarde. La recherche continue de fonctionner.

Zustand wird pausiert (neu, Plan 41-06):

- en: Pausing: the current batch finishes first. Start the backup when the status says paused.
- de: Pause wird vorbereitet: der laufende Stapel endet zuerst. Das Backup erst starten, wenn der Status pausiert meldet.
- fr: Mise en pause : le lot en cours se termine d'abord. Lancez la sauvegarde quand le statut indique en pause.

Zustand unlesbar (neu, Plan 41-06):

- en: The pause state cannot be read yet, so indexing stays stopped.
- de: Der Pausenzustand ist noch nicht lesbar, deshalb bleibt die Indexierung angehalten.
- fr: L'état de pause n'est pas encore lisible, l'indexation reste donc arrêtée.

Backend zu alt (neu, Plan 41-06):

- en: The backend does not know the pause yet. Update both apps to the same version.
- de: Das Backend kennt die Pause noch nicht. Beide Apps auf dieselbe Version aktualisieren.
- fr: Le backend ne connaît pas encore la pause. Mettez à jour les deux applications vers la même version.

## Teil 2: Release-Notiz v1.6.2

```
Findling 1.6.2. Update both apps; the backup pause needs both on 1.6.2.
- Backup pause: occ findling:pause [--wait], occ findling:resume and a switch on the admin page. Indexing stops and everything is flushed to disk while search keeps working; the pause survives restarts (#37).
- Backup guide in German, English and French (#37).
- Coverage: the vector figure of left out storages is also counted above 100,000 documents, and the largest member represents a share group (#25).
- Files of a storage that was away come back: the nightly comparison tries a gateway_error file again up to three times, and a large unavailable storage no longer holds up the files behind it (#36).
- RTF files with emoji are indexed, and a file the index cannot take fails alone as corrupt and keeps its old version instead of stalling the queue (#44).
- HTTP 408 and 429 from a proxy count as an outage; a fill level refresh that could not start no longer stops the language line.

**Full Changelog**: https://github.com/street1983nk/nextcloud-search/compare/v1.6.1...v1.6.2
```

Tag-Links `blob/v1.6.2` und der Compare-Link lösen erst nach dem Tag auf;
Prüfung vor der Einreichung (Plan 41-11).

# Entwurf v1.6.3 (Gesamttext), abgenommen am 09.11.2026

**Owner-Abnahme 09.11.2026 (Plan 43-12): Store-Text, Release-Notiz, die
Sätze V1 und V2, der CHANGELOG-Satz zu F-43A-01 und die Außentexte wie
empfohlen; Wortlaut, Datum und Kanal in
`.planning/phases/43-findling-1-6-3-sweep-und-zaehler/43-ABNAHME.md`.**
Grundlage: `43-OWNER-VORLAGE.md` derselben Phase. Offen: Punkt W (Wurzel-Frage)
und das GO für Tag und Einreichung, beides nach der Rückmeldung von mbozem,
spätestens am 12.11.2026. Bei "W grenze" kommt vor die Full-Changelog-Zeile der
Satz "Known limitation: two configurations of the same share with different
roots still count shared files twice; this is fixed in 1.6.4."

Namen und Beschreibungen wie 1.6.2, Doku-Links auf blob/v1.6.3, Version und
`image-tag` 1.6.3; die Backend-`info.xml` trägt zusätzlich die Route
`^/coverage$` (POST, ADMIN). Store-Changelog ist CHANGELOG.md, Abschnitt
[1.6.3]. `backend/tests/test_store_metadata.py` hält diesen Abschnitt gegen
`php/l10n/de.json` und die Release-Notiz gegen den Compare-Link
(`scan_full_text_1_6_3`).

## Teil 1: die Sätze der Admin-Seite

Hinweis nach dem Update (Block H, freigegeben 07.11.2026):

- en: Since version 1.6.3, every document counts only once. Until now, external storage mounted separately for each user was counted once per mount, which is why the figures can now be lower than before. This note disappears seven days after the first complete count.
- de: Seit Version 1.6.3 zählt jedes Dokument nur einmal. Bisher wurde ein externer Speicher, der für jeden Nutzer einzeln eingebunden ist, je Einbindung gezählt, deshalb können die Zahlen jetzt niedriger sein als vorher. Dieser Hinweis verschwindet sieben Tage nach der ersten vollständigen Zählung.
- fr: Depuis la version 1.6.3, chaque document ne compte qu'une seule fois. Jusqu'ici, un stockage externe monté séparément pour chaque utilisateur était compté une fois par montage, c'est pourquoi les chiffres peuvent désormais être plus bas qu'avant. Cette note disparaît sept jours après le premier comptage complet.

Zählung läuft noch (Block Z, freigegeben 07.11.2026):

- en: The coverage is being counted document by document. On large instances this can take some time, and the search keeps working normally meanwhile. The figure appears here as soon as the count is finished.
- de: Der Deckungsgrad wird gerade pro Dokument gezählt. Auf großen Instanzen kann das einige Zeit dauern, die Suche arbeitet währenddessen normal weiter. Die Zahl erscheint hier, sobald die Zählung fertig ist.
- fr: La couverture est en cours de comptage, document par document. Sur les grandes instances, cela peut prendre un certain temps, et la recherche continue de fonctionner normalement. Le chiffre s'affiche ici dès que le comptage est terminé.

Nicht lesbare oder hängen gebliebene Dateien (Block U, freigegeben 07.11.2026, `%s` = Anzahl):

- en: %s files could not be read or got stuck repeatedly. They count as not searchable and lower the coverage figure.
- de: %s Dateien konnten nicht gelesen werden oder sind mehrfach hängen geblieben. Sie zählen als nicht durchsuchbar und senken den Deckungsgrad.
- fr: %s fichiers n'ont pas pu être lus ou sont restés bloqués à plusieurs reprises. Ils ne peuvent pas être trouvés par la recherche et font donc baisser la couverture.

Rückfall auf die Zählweise von 1.6.2 (Block L, freigegeben 07.11.2026):

- en: This instance has more storages than the count per document can handle. The figure is therefore counted per storage as in version 1.6.2, and a file mounted for several users can stand in it several times.
- de: Diese Instanz hat mehr Speicherorte, als die Zählung pro Dokument verarbeiten kann. Die Zahl wird deshalb wie in Version 1.6.2 je Speicherort gezählt, und eine Datei, die für mehrere Nutzer eingebunden ist, kann mehrfach darin stehen.
- fr: Cette instance compte plus d'espaces de stockage que le comptage par document ne peut en traiter. Le chiffre est donc compté par espace de stockage comme dans la version 1.6.2, et un fichier monté pour plusieurs utilisateurs peut y figurer plusieurs fois.

Abhilfe zu "Not readable for the users asked" (Block V1, abgenommen 09.11.2026):

- en: The file is still there. Check the advanced permissions of the Team Folder or the access rights on the external storage: Findling reads a file only as a user who may open it and asks the first 20 of its users in alphabetical order. A file that is locked or offline is tried again a few times.
- de: Die Datei ist noch vorhanden. Die erweiterten Berechtigungen des Team Folders oder die Zugriffsrechte auf dem externen Speicher prüfen: Findling liest eine Datei nur als Nutzer, der sie öffnen darf, und fragt die ersten 20 ihrer Nutzer in alphabetischer Reihenfolge. Eine gesperrte oder ausgelagerte Datei wird noch einige Male erneut versucht.
- fr: Le fichier existe toujours. Vérifiez les permissions avancées du Team Folder ou les droits d'accès sur le stockage externe : Findling ne lit un fichier qu'en tant qu'utilisateur autorisé à l'ouvrir et interroge les 20 premiers de ses utilisateurs par ordre alphabétique. Un fichier verrouillé ou hors ligne est réessayé quelques fois.

Zusatzsatz für SMB ohne php-smbclient (Block V2, abgenommen 09.11.2026):

- en: On SMB storage without the php-smbclient extension, install this extension recommended by Nextcloud, or raise the timeout option of the storage (occ files_external:config).
- de: Bei SMB-Speichern ohne die Erweiterung php-smbclient diese von Nextcloud empfohlene Erweiterung installieren, alternativ die Speicher-Option timeout erhöhen (occ files_external:config).
- fr: Sur les stockages SMB sans l'extension php-smbclient, installez cette extension recommandée par Nextcloud, ou augmentez l'option timeout du stockage (occ files_external:config).

Die Sprachen es, it, nl, pt_BR und pt_PT gehen als maschineller Entwurf unter
Vorbehalt mit (Muster 39-01).

## Teil 2: Release-Notiz v1.6.3

```
Findling 1.6.3. Update both apps; 1.6.x versions work together.
- The coverage figure counts every document once; share groups and storages that are no longer mounted no longer inflate it (#25)
- The storage sweep removes documents of deleted or unmounted storages even on busy instances (#25)
- A note on the admin page explains the lower figures after the update; files that could not be read are named with a remedy (#25)
- Locked or refused files on SMB storage no longer block a PHP worker and count as not readable

**Full Changelog**: https://github.com/street1983nk/nextcloud-search/compare/v1.6.2...v1.6.3
```

Tag-Links `blob/v1.6.3` und der Compare-Link lösen erst nach dem Tag auf;
Prüfung vor der Einreichung (Plan 43-13).

# Entwurf v1.6.3 (Gesamttext, Runde 2), abgenommen am 11.11.2026

**Owner-Abnahme 11.11.2026 in Runde 2 (Plan 43-12, "Wie empfohlen"): Store-Text
unverändert, Release-Notiz mit fünf Punkten und der Grenzzeile zu %U und %S, die
CHANGELOG-Sätze T1 bis T5, das Datum der Überschrift und die Außentexte, dazu
das GO für Tag und Einreichung; Wortlaut, Datum und Kanal in
`.planning/phases/43-findling-1-6-3-sweep-und-zaehler/43-ABNAHME.md`, Abschnitt
"Runde 2".** Grundlage: `43-OWNER-VORLAGE.md` derselben Phase, Abschnitt
"Runde 2". Der Abschnitt "Entwurf v1.6.3 (Gesamttext), abgenommen am
09.11.2026" darüber ist Runde 1 und bleibt als Geschichte stehen; für das
Release gilt dieser Abschnitt.

Was sich gegenüber Runde 1 ändert: Dieselbe Freigabe mit verschiedenen Wurzeln
(roots) oder in anderer Groß- und Kleinschreibung zählt einmal (D-43-15,
D-43-17). Die Release-Notiz bekommt dafür einen eigenen Punkt, die in Runde 1
vorgesehene Grenzzeile zu Wurzeln entfällt, neu ist die Grenzzeile zu
Samba-Pfaden mit %U oder %S.

Namen und Beschreibungen wie 1.6.2, Doku-Links auf blob/v1.6.3, Version und
`image-tag` 1.6.3; die Backend-`info.xml` trägt zusätzlich die Route
`^/coverage$` (POST, ADMIN). Seit Runde 1 hat sich kein Text in den beiden
`info.xml`, in `php/l10n`, `php/templates` und `php/js` geändert. Store-Changelog
ist CHANGELOG.md, Abschnitt [1.6.3]. `backend/tests/test_store_metadata.py` hält
diesen Abschnitt mit `scan_full_text_1_6_3`: die Sätze der Admin-Seite gegen
`php/l10n/de.json`, die Release-Notiz Zeile für Zeile gegen den abgenommenen
Wortlaut und die CHANGELOG-Sätze aus Teil 3 gegen den Abschnitt [1.6.3] der drei
CHANGELOG-Dateien.

## Teil 1: die Sätze der Admin-Seite

Unverändert seit Runde 1, hier wiederholt, damit der Abschnitt für sich steht.

Hinweis nach dem Update (Block H, freigegeben 07.11.2026):

- en: Since version 1.6.3, every document counts only once. Until now, external storage mounted separately for each user was counted once per mount, which is why the figures can now be lower than before. This note disappears seven days after the first complete count.
- de: Seit Version 1.6.3 zählt jedes Dokument nur einmal. Bisher wurde ein externer Speicher, der für jeden Nutzer einzeln eingebunden ist, je Einbindung gezählt, deshalb können die Zahlen jetzt niedriger sein als vorher. Dieser Hinweis verschwindet sieben Tage nach der ersten vollständigen Zählung.
- fr: Depuis la version 1.6.3, chaque document ne compte qu'une seule fois. Jusqu'ici, un stockage externe monté séparément pour chaque utilisateur était compté une fois par montage, c'est pourquoi les chiffres peuvent désormais être plus bas qu'avant. Cette note disparaît sept jours après le premier comptage complet.

Zählung läuft noch (Block Z, freigegeben 07.11.2026):

- en: The coverage is being counted document by document. On large instances this can take some time, and the search keeps working normally meanwhile. The figure appears here as soon as the count is finished.
- de: Der Deckungsgrad wird gerade pro Dokument gezählt. Auf großen Instanzen kann das einige Zeit dauern, die Suche arbeitet währenddessen normal weiter. Die Zahl erscheint hier, sobald die Zählung fertig ist.
- fr: La couverture est en cours de comptage, document par document. Sur les grandes instances, cela peut prendre un certain temps, et la recherche continue de fonctionner normalement. Le chiffre s'affiche ici dès que le comptage est terminé.

Nicht lesbare oder hängen gebliebene Dateien (Block U, freigegeben 07.11.2026, `%s` = Anzahl):

- en: %s files could not be read or got stuck repeatedly. They count as not searchable and lower the coverage figure.
- de: %s Dateien konnten nicht gelesen werden oder sind mehrfach hängen geblieben. Sie zählen als nicht durchsuchbar und senken den Deckungsgrad.
- fr: %s fichiers n'ont pas pu être lus ou sont restés bloqués à plusieurs reprises. Ils ne peuvent pas être trouvés par la recherche et font donc baisser la couverture.

Rückfall auf die Zählweise von 1.6.2 (Block L, freigegeben 07.11.2026):

- en: This instance has more storages than the count per document can handle. The figure is therefore counted per storage as in version 1.6.2, and a file mounted for several users can stand in it several times.
- de: Diese Instanz hat mehr Speicherorte, als die Zählung pro Dokument verarbeiten kann. Die Zahl wird deshalb wie in Version 1.6.2 je Speicherort gezählt, und eine Datei, die für mehrere Nutzer eingebunden ist, kann mehrfach darin stehen.
- fr: Cette instance compte plus d'espaces de stockage que le comptage par document ne peut en traiter. Le chiffre est donc compté par espace de stockage comme dans la version 1.6.2, et un fichier monté pour plusieurs utilisateurs peut y figurer plusieurs fois.

Abhilfe zu "Not readable for the users asked" (Block V1, abgenommen 09.11.2026):

- en: The file is still there. Check the advanced permissions of the Team Folder or the access rights on the external storage: Findling reads a file only as a user who may open it and asks the first 20 of its users in alphabetical order. A file that is locked or offline is tried again a few times.
- de: Die Datei ist noch vorhanden. Die erweiterten Berechtigungen des Team Folders oder die Zugriffsrechte auf dem externen Speicher prüfen: Findling liest eine Datei nur als Nutzer, der sie öffnen darf, und fragt die ersten 20 ihrer Nutzer in alphabetischer Reihenfolge. Eine gesperrte oder ausgelagerte Datei wird noch einige Male erneut versucht.
- fr: Le fichier existe toujours. Vérifiez les permissions avancées du Team Folder ou les droits d'accès sur le stockage externe : Findling ne lit un fichier qu'en tant qu'utilisateur autorisé à l'ouvrir et interroge les 20 premiers de ses utilisateurs par ordre alphabétique. Un fichier verrouillé ou hors ligne est réessayé quelques fois.

Zusatzsatz für SMB ohne php-smbclient (Block V2, abgenommen 09.11.2026):

- en: On SMB storage without the php-smbclient extension, install this extension recommended by Nextcloud, or raise the timeout option of the storage (occ files_external:config).
- de: Bei SMB-Speichern ohne die Erweiterung php-smbclient diese von Nextcloud empfohlene Erweiterung installieren, alternativ die Speicher-Option timeout erhöhen (occ files_external:config).
- fr: Sur les stockages SMB sans l'extension php-smbclient, installez cette extension recommandée par Nextcloud, ou augmentez l'option timeout du stockage (occ files_external:config).

Die Sprachen es, it, nl, pt_BR und pt_PT gehen als maschineller Entwurf unter
Vorbehalt mit (Muster 39-01).

## Teil 2: Release-Notiz v1.6.3

Punkt C der Runde 2, Variante (a): fünf Punkte und die Grenzzeile, ohne den
sechsten Punkt zur Wartezeit.

```
Findling 1.6.3. Update both apps; 1.6.x versions work together.
- The coverage figure counts every document once; share groups and storages that are no longer mounted no longer inflate it (#25)
- One share configured with different roots, or with the server or share name spelled in a different case, counts once (#25)
- The storage sweep removes documents of deleted or unmounted storages even on busy instances (#25)
- A note on the admin page explains the lower figures after the update; files that could not be read are named with a remedy (#25)
- Locked or refused files on SMB storage no longer block a PHP worker and count as not readable

Known limitation: a Samba share whose folder depends on the user on the server side (a path with %U or %S) still counts as one tree for all users.

**Full Changelog**: https://github.com/street1983nk/nextcloud-search/compare/v1.6.2...v1.6.3
```

Tag-Links `blob/v1.6.3` und der Compare-Link lösen erst nach dem Tag auf;
Prüfung vor der Einreichung (Plan 43-13).

## Teil 3: die neuen Sätze im CHANGELOG, Abschnitt [1.6.3]

Punkte T1 bis T5 der Runde 2, alle Variante (a). Die Sätze stehen so in
CHANGELOG.md (en), CHANGELOG.de.md (de) und CHANGELOG.fr.md (fr); dort sind sie
umbrochen, hier steht jeder in einer Zeile.

Fixed, Wurzeln und Schreibweisen (T1; D-43-15, D-43-17, OE-3 a, OE-4 a):

- en: The coverage figure counts a document once also when one share is configured with different roots, or with the server or share name spelled in a different case (#25). A Samba [homes] share is never grouped across users, and SFTP storages are grouped per login only.
- de: Die Abdeckungszahl zählt ein Dokument auch dann einmal, wenn eine Freigabe mit verschiedenen Wurzeln konfiguriert ist oder Server- oder Freigabename in anderer Groß- und Kleinschreibung stehen (#25). Eine Samba-[homes]-Freigabe wird nie über Nutzer hinweg gruppiert, SFTP-Speicher nur je Anmeldename.
- fr: Le chiffre de couverture compte un document une seule fois aussi lorsqu'un partage est configuré avec des racines différentes, ou lorsque le nom du serveur ou du partage est écrit avec une casse différente (#25). Un partage Samba [homes] n'est jamais regroupé entre utilisateurs, et les stockages SFTP ne sont regroupés que par identifiant de connexion.

Known limitations, Samba-Pfad mit %U oder %S (T2; OE-7 a):

- en: A Samba share whose folder depends on the user on the server side (a path with %U or %S) still counts as one tree for all users.
- de: Eine Samba-Freigabe, deren Ordner serverseitig vom Nutzer abhängt (ein Pfad mit %U oder %S), zählt weiterhin als ein Baum für alle Nutzer.
- fr: Un partage Samba dont le dossier dépend de l'utilisateur côté serveur (un chemin avec %U ou %S) compte toujours comme un seul arbre pour tous les utilisateurs.

Known limitations, lange Speicher-IDs ohne Zuordnung (T3; OE-2 a):

- en: Storages with an id longer than 64 characters that cannot be rebuilt from their configuration (global or user provided credentials, a login name other than the user id) are counted per storage.
- de: Speicher mit einer Id länger als 64 Zeichen, die sich nicht aus ihrer Konfiguration neu bilden lässt (globale oder vom Nutzer hinterlegte Zugangsdaten, ein Anmeldename ungleich der Nutzer-Id), werden je Speicher gezählt.
- fr: Les stockages dont l'identifiant dépasse 64 caractères et qui ne peuvent pas être reconstruits à partir de leur configuration (identifiants globaux ou fournis par l'utilisateur, un nom de connexion différent de l'identifiant utilisateur) sont comptés par stockage.

Fixed, Nachhol-Durchlauf (T4; F-43B-02):

- en: The one time catch-up cycle after an update no longer starts a round when the reconcile is switched off at that very moment.
- de: Der einmalige Nachhol-Durchlauf nach einem Update startet keine Runde mehr, wenn der Abgleich genau in diesem Augenblick ausgeschaltet wird.
- fr: Le cycle de rattrapage unique après une mise à jour ne lance plus de tour lorsque le rapprochement est désactivé à cet instant précis.

Fixed, vorübergehende Datenbanksperre (T5; F-43B-05):

- en: A passing database lock during the first index no longer ends the crawl of a storage; the slice is tried again a few seconds later, up to five times in a row.
- de: Eine vorübergehende Datenbanksperre während des ersten Index beendet den Durchlauf eines Speichers nicht mehr; der Abschnitt wird wenige Sekunden später erneut versucht, bis zu fünfmal hintereinander.
- fr: Un verrou passager de la base de données pendant le premier index ne met plus fin au parcours d'un stockage ; la tranche est retentée quelques secondes plus tard, jusqu'à cinq fois de suite.

Datum der Überschrift (T6): alle drei Dateien führen `## [1.6.3] - 2026-11-12`,
den geplanten Tag des Tags.

## Teil 4: die Außentexte

Entwürfe, englisch, vom Gate nicht gehalten. Der Owner postet beide selbst.

Forum-Post (I1, Variante a):

```
Findling 1.6.3 is in the store (update both apps together).

New in 1.6.3:
- Coverage counts every document once: per-user mounts of the same share no longer inflate the figure
- One share configured with different roots, or with the server or share name in a different case, counts once
- Documents of deleted or unmounted storages leave the index even while the crawl is busy
- A note on the admin page explains the lower figures after the update, and files that could not be read are shown with a remedy
- Locked or refused files on SMB storage no longer block a PHP worker

Changelog: https://github.com/street1983nk/nextcloud-search/releases/tag/v1.6.3
```

Antwort in #25 (I2, Variante b: mit der gemessenen Dauer des Aufbaus unter rc.1
statt der gerechneten 8 bis 9 Stunden). Sie geht erst nach dem Store-Release
hinaus, mit eigener Freigabe in Plan 43-14, und schließt das Issue nicht:

```
1.6.3 is in the app store now, update both apps together. Thanks again for the rc.1 test and the two topology posts, the fold for sub-roots and spelling is built on them.

Coming from rc.1 (or straight from 1.6.2) the document keys are rebuilt once, so the page says "being counted" again. On an instance your size that takes hours, about as long as the rc.1 backfill took (7.5 h on yours), and the search works normally meanwhile. After that you should land around 18 %.

Could you confirm the figure on the store build? I'll leave this one open until then.
```

# Entwurf v1.6.3, Stand Plan 43-08 (08.11.2026)

Entwurf für die Owner-Runde in Plan 43-12/43-13, noch nicht abgenommen.

- Version 1.6.3 in beiden `info.xml`, `image-tag` 1.6.3.
- Doku-Links der sechs Beschreibungen auf `blob/v1.6.3`.
- Namen und Beschreibungen zeichengleich zur Fassung 1.6.2 ("Entwurf v1.6.2
  (Gesamttext)", Store-Text nur ändern, wenn nötig).
- Upgrade-Beweis weiter ab v1.5.0 (`UPGRADE_FROM_TAG`), neu mit den
  Zusicherungen zur Migration `Version001603Date20261108000000`, zur
  Deckungsgrad-Route und zum Hinweis-Flag (D-43-12, D-43-14).

Neue nutzersichtbare Sätze zur Abnahme (en / de / fr), Wortlaute aus
`43-TEXTE.md` (Blöcke H, Z, U, L am 07.11.2026 freigegeben: H Variante b,
Z/U/L Variante a; Block V und der SMB-Zusatzsatz stehen zur Freigabe in der
Owner-Runde 43-12):

1. Hinweis nach dem Update (Block H, D-43-06 mit D-43-12)
   - en: Since version 1.6.3, every document counts only once. Until now, external storage mounted separately for each user was counted once per mount, which is why the figures can now be lower than before. This note disappears seven days after the first complete count.
   - de: Seit Version 1.6.3 zählt jedes Dokument nur einmal. Bisher wurde ein externer Speicher, der für jeden Nutzer einzeln eingebunden ist, je Einbindung gezählt, deshalb können die Zahlen jetzt niedriger sein als vorher. Dieser Hinweis verschwindet sieben Tage nach der ersten vollständigen Zählung.
   - fr: Depuis la version 1.6.3, chaque document ne compte qu'une seule fois. Jusqu'ici, un stockage externe monté séparément pour chaque utilisateur était compté une fois par montage, c'est pourquoi les chiffres peuvent désormais être plus bas qu'avant. Cette note disparaît sept jours après le premier comptage complet.
2. Zählung läuft noch (Block Z)
   - en: The coverage is being counted document by document. On large instances this can take some time, and the search keeps working normally meanwhile. The figure appears here as soon as the count is finished.
   - de: Der Deckungsgrad wird gerade pro Dokument gezählt. Auf großen Instanzen kann das einige Zeit dauern, die Suche arbeitet währenddessen normal weiter. Die Zahl erscheint hier, sobald die Zählung fertig ist.
   - fr: La couverture est en cours de comptage, document par document. Sur les grandes instances, cela peut prendre un certain temps, et la recherche continue de fonctionner normalement. Le chiffre s'affiche ici dès que le comptage est terminé.
3. Nicht lesbare oder hängen gebliebene Dateien (Block U, D-43-11, `%s` = Anzahl)
   - en: %s files could not be read or got stuck repeatedly. They count as not searchable and lower the coverage figure.
   - de: %s Dateien konnten nicht gelesen werden oder sind mehrfach hängen geblieben. Sie zählen als nicht durchsuchbar und senken den Deckungsgrad.
   - fr: %s fichiers n'ont pas pu être lus ou sont restés bloqués à plusieurs reprises. Ils ne peuvent pas être trouvés par la recherche et font donc baisser la couverture.
4. Rückfall auf die Zählweise von 1.6.2 (Block L, W10)
   - en: This instance has more storages than the count per document can handle. The figure is therefore counted per storage as in version 1.6.2, and a file mounted for several users can stand in it several times.
   - de: Diese Instanz hat mehr Speicherorte, als die Zählung pro Dokument verarbeiten kann. Die Zahl wird deshalb wie in Version 1.6.2 je Speicherort gezählt, und eine Datei, die für mehrere Nutzer eingebunden ist, kann mehrfach darin stehen.
   - fr: Cette instance compte plus d'espaces de stockage que le comptage par document ne peut en traiter. Le chiffre est donc compté par espace de stockage comme dans la version 1.6.2, et un fichier monté pour plusieurs utilisateurs peut y figurer plusieurs fois.
5. Abhilfe zu "Not readable for the users asked" (Block V, D-43-16, seit 43-19 in den Katalogen)
   - en: The file is still there. Check the advanced permissions of the Team Folder or the access rights on the external storage: Findling reads a file only as a user who may open it and asks the first 20 of its users in alphabetical order. A file that is locked or offline is tried again a few times.
   - de: Die Datei ist noch vorhanden. Die erweiterten Berechtigungen des Team Folders oder die Zugriffsrechte auf dem externen Speicher prüfen: Findling liest eine Datei nur als Nutzer, der sie öffnen darf, und fragt die ersten 20 ihrer Nutzer in alphabetischer Reihenfolge. Eine gesperrte oder ausgelagerte Datei wird noch einige Male erneut versucht.
   - fr: Le fichier existe toujours. Vérifiez les permissions avancées du Team Folder ou les droits d'accès sur le stockage externe : Findling ne lit un fichier qu'en tant qu'utilisateur autorisé à l'ouvrir et interroge les 20 premiers de ses utilisateurs par ordre alphabétique. Un fichier verrouillé ou hors ligne est réessayé quelques fois.
6. Zusatzsatz für SMB ohne php-smbclient (zu Block V, 43-18 Fix 2)
   - en: On SMB storage without the php-smbclient extension, install this extension recommended by Nextcloud, or raise the timeout option of the storage (occ files_external:config).
   - de: Bei SMB-Speichern ohne die Erweiterung php-smbclient diese von Nextcloud empfohlene Erweiterung installieren, alternativ die Speicher-Option timeout erhöhen (occ files_external:config).
   - fr: Sur les stockages SMB sans l'extension php-smbclient, installez cette extension recommandée par Nextcloud, ou augmentez l'option timeout du stockage (occ files_external:config).

Entwurf der Release-Notiz v1.6.3 (englisch, Faktenliste, Owner-Wort steht aus):

```
Findling 1.6.3. Update both apps; 1.6.x versions work together.
- The coverage figure counts every document once; share groups and storages that are no longer mounted no longer inflate it (#25)
- The storage sweep removes documents of deleted or unmounted storages even on busy instances (#25)
- A note on the admin page explains the lower figures after the update; files that could not be read are named with a remedy (#25)
- Locked or refused files on SMB storage no longer block a PHP worker and count as not readable
**Full Changelog**: https://github.com/street1983nk/nextcloud-search/compare/v1.6.2...v1.6.3
```

# Entwurf v1.6.4 (12.11.2026): Update-Fix ohne Änderung am Store-Text

Anlass ist Issue #51: das Update aus dem Store von 1.6.2 auf 1.6.3 brach mit
"Undefined constant" in der Migration `Version001603Date20261108000000` ab.
Owner-Auftrag vom 12.11.2026: "Das hat Priorität, bitte fixen".

- Version 1.6.4 in beiden `info.xml`, `image-tag` 1.6.4.
- Doku-Links der sechs Beschreibungen auf `blob/v1.6.4`.
- Namen und Beschreibungen zeichengleich zur Fassung 1.6.3.
- Keine neuen nutzersichtbaren Sätze in der App.
- Neu im Gate: Job "Store update in one process (issue 51)" in `php.yml`
  (Update in einem PHP-Prozess, wie der Store es ausführt, mit dem
  veröffentlichten 1.6.3 als Kontrolle, die scheitern muss), und
  `store-submit.yml` reicht einen Tag nur ein, wenn dieser Job auf dem Tag
  grün ist.

Changelog-Eintrag, Wortlaut vom Owner am 12.11.2026 freigegeben ("Ja bitte"):

- en: Updating from the app store no longer fails with "Undefined constant" in the migration to 1.6.3 (#51). If the update to 1.6.3 failed: `occ upgrade` completes it.
- de: Das Update aus dem App Store bricht nicht mehr mit "Undefined constant" in der Migration zu 1.6.3 ab (#51). Wer betroffen war: `occ upgrade` schließt das Update ab.
- fr: La mise à jour depuis l'App Store n'échoue plus avec « Undefined constant » dans la migration vers 1.6.3 (#51). Si la mise à jour vers 1.6.3 a échoué : `occ upgrade` la termine.

Entwurf der Release-Notiz v1.6.4 (englisch, Faktenliste, Owner-Wort steht aus):

```
Findling 1.6.4. Update both apps; 1.6.x versions work together.
- Updating from the app store no longer fails with "Undefined constant" in the migration to 1.6.3 (#51)
- If the update to 1.6.3 failed: occ upgrade completes it, no data or index is lost

Full changelog: https://github.com/street1983nk/nextcloud-search/compare/v1.6.3...v1.6.4
```

Tag-Links `blob/v1.6.4` und der Compare-Link lösen erst nach dem Tag auf.

# Release 1.6.4 (12.11.2026)

Update-Fix zu Issue #51, Store-Text unverändert. Changelog-Wortlaut und
Release-Notiz sind die am 12.11.2026 abgenommene Fassung oben ("Entwurf
v1.6.4"). Owner-Worte vom 12.11.2026 in der Claude-Code-Sitzung, je auf die
einzelne Frage: Fix "Das hat Priorität, bitte fixen", Antwort in #51 und
Changelog-Wortlaut "Ja bitte", Push des Branches und Release-Notiz "Go",
Merge "Ok", Tag "Ok", Store-Einreichung "Ja bitte". Tag-Push und Einreichung
hat Claude im Auftrag des Owners ausgeführt.

Belegkette:

1. Ursache am Code und live belegt: die Migration
   `Version001603Date20261108000000` las zwei Konstanten aus
   `SettingsService`, die erst mit 1.6.3 kamen; `occ app:update` führt die
   Migration im Prozess aus, der die Klassen von 1.6.2 schon geladen hat.
   `scripts/ci/update_in_process_proof.sh` stellt das nach: 1.6.2 auf das
   veröffentlichte 1.6.3 scheitert mit "Undefined constant ...
   KEY_COVERAGE_PER_DOCUMENT_HINT in Version001603Date20261108000000.php:55".
2. Ausweg für Betroffene, auf Nextcloud 33.0.10 gemessen: `occ upgrade`, oder
   `occ app:disable findling` und `occ app:enable findling`; danach 14
   Migrationen, 1.6.3, `needsDbUpgrade: false`.
3. `git rev-list -n 1 v1.6.4` = `01db26004e73e431a285cb250269f14702ad47da`,
   `git cat-file -t v1.6.4` = tag (annotiert), Tag-Objekt 4ea86cfa, Nachricht
   "Findling 1.6.4", Tagger street1983nk. Der Tag-Kopf ist der Kopf des
   Hauptzweigs, auf dem alle acht Läufe grün waren (PHP gates 43204748950,
   Python 43204748934, Integration 43204749034, Resilience 43204749284, HaRP
   deploy 43204748969, Multi-arch 43204748974, Security scans 43204749032,
   Scorecard 43204748947).
4. Tag-Läufe auf 01db2600, alle sieben success: Release (`release.yml`)
   43210900898, PHP and store metadata gates 43210900922, Python gates
   43210900695, Integration 43210900622, Resilience 43210900589, Multi-arch
   image 43210900606, HaRP deploy 43210900560.
5. Aus dem Log des PHP-Laufs 43199620716 (derselbe Commit, Branch-Lauf), Job
   "Store update in one process (issue 51)":
   - `control ok: the failure of v1.6.3 is reproduced`
   - `UPDATE-PROOF ok findling 1.6.2 -> 1.6.4, migrations applied in this run: 001603Date20261108000000`
   - `UPDATE-PROOF ok findling 1.6.3 -> 1.6.4, migrations applied in this run: none`
   Derselbe Job ist im Tag-Lauf 43210900922 success.
6. Aus dem Log des Release-Laufs 43210900898: zweimal `Verified OK`,
   `dist/findling.tar.gz is 708313 bytes, the store limit is 20971520`;
   findling_backend.tar.gz hat 49881 Bytes.
7. `gh release view v1.6.4`: `isImmutable` true, veröffentlicht
   2026-11-12T11:39:26Z, neun Assets: findling.tar.gz 708313,
   findling.tar.gz.sig 684, findling_backend.tar.gz 49881,
   findling_backend.tar.gz.sig 684, findling-1.6.4-source.tar.gz 27288182,
   pillow_heif-1.8.1.tar.gz 17395786, x265_4.3.tar.gz 2052112,
   libde265-1.1.3.tar.gz 324452, libheif-1.23.6.tar.gz 2373898. Release-Notiz
   mit `gh release edit v1.6.4 --notes-file` gesetzt und gegen den Entwurf
   verglichen.
8. Image `ghcr.io/street1983nk/findling_backend:1.6.4`: Index mit linux/amd64
   und linux/arm64, geprüft vor der Einreichung.
9. Tag-Links: `blob/v1.6.4/docs/migrate-from-fulltextsearch.md`, `.en.md` und
   `.fr.md` liefern HTTP 200.
10. Eingereicht über `store-submit.yml` (`-f tag=v1.6.4`), ein Lauf,
    43215774533, success. Der neue Schritt "The update gate of the tag is
    green" lief dabei zum ersten Mal: `php.yml run 43210900922 on v1.6.4:
    success; job 'Store update in one process (issue 51)': success`.
    Antwortcodes aus dem Log:
    - release findling v1.6.4: HTTP 201, 12:12:32Z
    - release findling_backend v1.6.4: HTTP 201, 12:12:33Z
11. Gegenprobe Store-API 2026-11-12T12:16Z: `api/v1/appapi_apps.json` id
    `findling_backend` führt 1.6.4; `api/v1/apps.json` id `findling` führte
    zu diesem Zeitpunkt noch 1.6.3 (Zwischenspeicher der Liste, wie bei
    1.6.3). Der Owner hat 1.6.4 im Store selbst gesehen (12.11.2026).

12. Die fehlerhafte Fassung 1.6.3 der Begleit-App ist aus dem Store entfernt
    (Owner, 12.11.2026, "Go"): `store-release-delete.yml` mit `app=findling`,
    `version=1.6.3`, ein Lauf, 43219137034, success, Antwort aus dem Log
    `remove findling 1.6.3: HTTP 204`. `findling_backend` 1.6.3 bleibt, der
    Fehler lag nur in der Begleit-App. Die Seite apps/findling/releases nannte 1.6.3 um 12:35Z noch
    (Zwischenspeicher der Seite);
    der Owner sieht im Store nur noch 1.6.4 (12.11.2026). Die Release-Notiz
    von v1.6.3 auf GitHub trägt oben den Hinweis "Use 1.6.4 instead".

# Entwurf v1.6.5 (16.11.2026): Sicherheits-Update ohne Änderung am Store-Text

Anlass ist CVE-2026-126360 in opentelemetry-api; der Fix e5c1da70 hebt die
Abhängigkeit im Backend-Lock von 1.45.1 auf 1.45.2 (nur `backend/uv.lock`,
keine funktionalen Änderungen). Owner-Termin vom 14.11.2026: Sicherheits-
Release 1.6.5 am Montag, 16.11.2026, Ablauf wie 1.6.4 mit Einzelfreigaben.

- Version 1.6.5 in beiden `info.xml`, `image-tag` 1.6.5.
- Doku-Links der sechs Beschreibungen auf `blob/v1.6.5`.
- Namen und Beschreibungen zeichengleich zur Fassung 1.6.4.
- Keine neuen nutzersichtbaren Sätze in der App.

Changelog-Eintrag (Entwurf, Owner-Wort steht aus):

- en: Dependency update in the backend: opentelemetry-api 1.45.1 to 1.45.2 (CVE-2026-126360). No functional changes.
- de: Abhängigkeits-Update im Backend: opentelemetry-api 1.45.1 auf 1.45.2 (CVE-2026-126360). Keine funktionalen Änderungen.
- fr: Mise à jour de dépendance dans le backend : opentelemetry-api 1.45.1 vers 1.45.2 (CVE-2026-126360). Aucun changement fonctionnel.

Entwurf der Release-Notiz v1.6.5 (englisch, Faktenliste, Owner-Wort steht aus):

```
Findling 1.6.5. Update both apps; 1.6.x versions work together.
- Security: the backend dependency opentelemetry-api is updated from 1.45.1 to 1.45.2 (CVE-2026-126360)
- No functional changes

Full changelog: https://github.com/street1983nk/nextcloud-search/compare/v1.6.4...v1.6.5
```

Tag-Links `blob/v1.6.5` und der Compare-Link lösen erst nach dem Tag auf.

# Release 1.6.5 (16.11.2026)

Sicherheits-Update (CVE-2026-126360, opentelemetry-api 1.45.1 auf 1.45.2),
Store-Text unverändert. Changelog-Wortlaut und Release-Notiz sind die am
16.11.2026 abgenommene Fassung oben ("Entwurf v1.6.5"). Owner-Worte vom
16.11.2026 in der Claude-Code-Sitzung, je auf die einzelne Frage: Push des
Release-Commits "Push (Empfohlen)", Tag samt Notiz-Wortlaut "Tag setzen
(Empfohlen)", Einreichung "Einreichen (Empfohlen)". Tag-Push und Einreichung
hat Claude im Auftrag des Owners ausgeführt.

Belegkette:

1. Fix e5c1da70 (nur backend/uv.lock, 1.45.1 auf 1.45.2) war vor dem Release
   auf main; Release-Commit 06a0d7c8 (Version 1.6.5 in beiden info.xml,
   image-tag, blob/v1.6.5-Links, Changelogs DE/EN/FR).
2. Branch-CI auf 06a0d7c8: alle 8 Läufe grün (PHP/Store-Gates, Python,
   Integration, Resilience, HaRP deploy, Multi-arch, Security scans,
   Scorecard).
3. `git rev-list -n 1 v1.6.5` = `06a0d7c8c9a33e7cce599c1c834d66a902ad0ce2`,
   `git cat-file -t v1.6.5` = tag (annotiert), Nachricht "Findling 1.6.5",
   Tagger street1983nk.
4. Tag-Läufe auf v1.6.5, alle 7 success: Release-Läufe für den App Store,
   PHP and store metadata gates, Python gates, Integration, Resilience,
   Multi-arch image, HaRP deploy.
5. `gh release view v1.6.5`: `isImmutable` true, veröffentlicht
   2026-11-16T03:18:29Z, neun Assets (findling.tar.gz + .sig,
   findling_backend.tar.gz + .sig, Quellpakete wie bei 1.6.4). Release-Notiz
   mit `gh release edit v1.6.5 --notes-file` gesetzt und wortgleich gegen den
   Entwurf verglichen.
6. Eingereicht über `store-submit.yml` (`-f tag=v1.6.5`), ein Lauf,
   43801394739, success, inkl. Update-Gate des Tags. Antwortcodes aus dem
   Log:
   - release findling v1.6.5: HTTP 201, 04:00:25Z
   - release findling_backend v1.6.5: HTTP 201, 04:00:27Z
7. Der Owner hat 1.6.5 im Store selbst gesehen (16.11.2026, "1.6.5 ist jetzt
   im Store").
13. Meldung in #51 nach dem Store-Release (Owner, "Go"):
    issuecomment-6823682720; das Issue bleibt offen, bis der Melder bestätigt.

Nicht geprüft: die Fremdinstallation aus den Release-Assets als eigener
Dispatch von `deploy-harp.yml` mit `release_tag=v1.6.4`; der HaRP-Lauf auf
dem Tag (43210900560) ist grün.

# Entwurf v1.7.0 (Store-Texte kurz), abgenommen am 26.11.2026

**Owner-Abnahme 26.11.2026 ("Ok", wie vorgelegt); eingespielt in beide
info.xml durch Plan 45-11, Task 3. Eingereicht ist nichts.** Plan 45-11, STORE-03, nach der
Abnahme der Härtung 45-10. Grundlage: D-45-13 (Entwurf kurz vor dem Release,
Einbau erst nach Freigabe), D-45-14 (Kern bleibt: Datenschutz-Satz,
Connector-Satz, Umstiegs-Link, Link auf die GitHub-Doku; Messzahl, die fünf
Grenzen, Formatliste, Share-Satz und "Similar documents" wandern in die
READMEs aller drei Sprachen) und die Owner-Regeln "Store-Texte kurz, Link auf
GitHub-Doku" und "Produkttexte = Faktenliste, Entwurf vor Release zeigen".
Vorlage für den Owner mit Längenvergleich und Diff-Auszug:
`.planning/phases/45-findling-1-7-0/45-STORE-VORLAGE.md`.

Aufbau jeder Beschreibung: ein Satz, was die App tut; Kernpunkte als Liste
(höchstens fünf); Datenschutz-Satz, Connector-Satz und Umstiegs-Link wörtlich
wie in 1.6.5 (Link auf `blob/v1.7.0`); Anforderungen; Link auf das README der
eigenen Sprache auf `blob/v1.7.0`; Enterprise-Zeile wie bisher. Namen und
Summaries bleiben unverändert.

Länge (Zeichen der Beschreibung, Store-API abgefragt am 2026-11-26T18:42:31Z):
context_chat 610 (en), files_fulltextsearch_tesseract 357 (en),
fulltextsearch 62 (en), recognize 3148 (en); Findling 1.6.5 im Store 2517 (en),
2662 (de), 2884 (fr). Entwurf findling 1279 (en), 1329 (de), 1473 (fr);
findling_backend 1212 (en), 1215 (de), 1375 (fr).

## Teil 1: `findling`, en (ohne `lang`)

```
Full text, OCR and semantic search for your Nextcloud files, in the normal search bar and without configuration.

What Findling does:
- Full text search in the normal Nextcloud search bar
- OCR for scanned PDFs and images
- Semantic search: finds documents through paraphrases
- Every result is permission-checked by Nextcloud
- No configuration: the first index run starts on its own

Privacy: everything runs locally, no telemetry, nothing leaves your server

Together with the [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forms the retrieval layer for your own RAG: AI assistants search your document contents with exactly the rights of the asking user, and no content leaves your server.

Requirements:
- Nextcloud 33 to 35, apps: AppAPI (HaRP as the deploy target), Findling Backend (External Apps), Findling
- RAM: 4 GB is enough
- CPU: 2 cores are enough, amd64 and arm64

Switching from fulltextsearch/Elasticsearch: [steps in the documentation](https://github.com/street1983nk/nextcloud-search/blob/v1.7.0/docs/migrate-from-fulltextsearch.en.md)

Documentation: [README on GitHub](https://github.com/street1983nk/nextcloud-search/blob/v1.7.0/README.en.md)

Enterprise support and paid add-ons: request a quote at admin@infranode.dev
```

## Teil 2: `findling`, de

```
Volltextsuche, Texterkennung und semantische Suche für Ihre Nextcloud-Dateien, in der normalen Suchleiste und ohne Konfiguration.

Was Findling kann:
- Volltextsuche über die normale Nextcloud-Suchleiste
- Texterkennung für gescannte PDFs und Bilder
- Semantische Suche: findet Dokumente auch über Umschreibungen
- Jeder Treffer wird von Nextcloud rechtegeprüft
- Keine Konfiguration: der erste Indexlauf startet von selbst

Datenschutz: alles läuft lokal, keine Telemetrie, nichts verlässt den Server

Zusammen mit dem [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector) ergibt Findling die Retrieval-Schicht für Ihr eigenes RAG: KI-Assistenten durchsuchen Ihre Dokumentinhalte mit genau den Rechten des fragenden Nutzers, und kein Inhalt verlässt Ihren Server.

Anforderungen:
- Nextcloud 33 bis 35, Apps: AppAPI (HaRP als Deploy-Ziel), Findling Backend (External Apps), Findling
- RAM: 4 GB genügen
- CPU: 2 Kerne genügen, amd64 und arm64

Umstieg von fulltextsearch/Elasticsearch: [Schritte in der Dokumentation](https://github.com/street1983nk/nextcloud-search/blob/v1.7.0/docs/migrate-from-fulltextsearch.md)

Dokumentation: [README auf GitHub](https://github.com/street1983nk/nextcloud-search/blob/v1.7.0/README.md)

Enterprise-Support und bezahlte Add-ons: Angebot anfordern unter admin@infranode.dev
```

## Teil 3: `findling`, fr

```
Recherche plein texte, OCR et recherche sémantique pour vos fichiers Nextcloud, dans la barre de recherche normale et sans configuration.

Ce que Findling sait faire :
- Recherche plein texte dans la barre de recherche normale de Nextcloud
- Reconnaissance optique pour les PDF numérisés et les images
- Recherche sémantique : trouve les documents par des périphrases
- Chaque résultat est vérifié par Nextcloud selon vos droits
- Aucune configuration : la première indexation démarre d'elle-même

Confidentialité : tout fonctionne localement, aucune télémétrie, rien ne quitte votre serveur

Avec le [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forme la couche de récupération de votre propre RAG : les assistants IA cherchent dans le contenu de vos documents avec exactement les droits de l'utilisateur qui demande, et aucun contenu ne quitte votre serveur.

Prérequis :
- Nextcloud 33 à 35, applications : AppAPI (HaRP comme cible de déploiement), Findling Backend (External Apps), Findling
- RAM : 4 Go suffisent
- CPU : 2 cœurs suffisent, amd64 et arm64

Passer de fulltextsearch/Elasticsearch à Findling : [étapes dans la documentation](https://github.com/street1983nk/nextcloud-search/blob/v1.7.0/docs/migrate-from-fulltextsearch.fr.md)

Documentation : [README sur GitHub](https://github.com/street1983nk/nextcloud-search/blob/v1.7.0/README.fr.md)

Support entreprise et modules payants : demande de devis à admin@infranode.dev
```

## Teil 4: `findling_backend`, en (ohne `lang`)

```
The External App behind the Findling search app: text extraction, OCR and the search index.

What Findling Backend is:
- Runs entirely inside your own instance and does nothing without the Findling app
- Never modifies your files
- Performance profile and search model are chosen on the admin page of the Findling app

Privacy: everything runs locally, no telemetry, nothing leaves your server

Together with the [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forms the retrieval layer for your own RAG: AI assistants search your document contents with exactly the rights of the asking user, and no content leaves your server.

Requirements:
- Nextcloud 33 to 35, apps: AppAPI (HaRP as the deploy target), Findling Backend (External Apps), Findling
- RAM: 4 GB is enough
- CPU: 2 cores are enough, amd64 and arm64

Switching from fulltextsearch/Elasticsearch: [steps in the documentation](https://github.com/street1983nk/nextcloud-search/blob/v1.7.0/docs/migrate-from-fulltextsearch.en.md)

Documentation: [README on GitHub](https://github.com/street1983nk/nextcloud-search/blob/v1.7.0/README.en.md)

Enterprise support and paid add-ons: request a quote at admin@infranode.dev
```

## Teil 5: `findling_backend`, de

```
Die External App hinter der Such-App Findling: Textauszug, Texterkennung und der Suchindex.

Was Findling Backend ist:
- Läuft komplett in Ihrer eigenen Instanz und tut ohne die App Findling nichts
- Verändert nie Ihre Dateien
- Leistungsprofil und Suchmodell werden in der Verwaltung der App Findling gewählt

Datenschutz: alles läuft lokal, keine Telemetrie, nichts verlässt den Server

Zusammen mit dem [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector) ergibt Findling die Retrieval-Schicht für Ihr eigenes RAG: KI-Assistenten durchsuchen Ihre Dokumentinhalte mit genau den Rechten des fragenden Nutzers, und kein Inhalt verlässt Ihren Server.

Anforderungen:
- Nextcloud 33 bis 35, Apps: AppAPI (HaRP als Deploy-Ziel), Findling Backend (External Apps), Findling
- RAM: 4 GB genügen
- CPU: 2 Kerne genügen, amd64 und arm64

Umstieg von fulltextsearch/Elasticsearch: [Schritte in der Dokumentation](https://github.com/street1983nk/nextcloud-search/blob/v1.7.0/docs/migrate-from-fulltextsearch.md)

Dokumentation: [README auf GitHub](https://github.com/street1983nk/nextcloud-search/blob/v1.7.0/README.md)

Enterprise-Support und bezahlte Add-ons: Angebot anfordern unter admin@infranode.dev
```

## Teil 6: `findling_backend`, fr

```
L'External App derrière l'application de recherche Findling : extraction de texte, reconnaissance optique et index.

Ce qu'est Findling Backend :
- Fonctionne entièrement dans votre propre instance et ne fait rien sans l'application Findling
- Ne modifie jamais vos fichiers
- Le profil de performance et le modèle de recherche se choisissent dans la page d'administration de l'application Findling

Confidentialité : tout fonctionne localement, aucune télémétrie, rien ne quitte votre serveur

Avec le [Nextcloud MCP Connector](https://apps.nextcloud.com/apps/mcp_connector), Findling forme la couche de récupération de votre propre RAG : les assistants IA cherchent dans le contenu de vos documents avec exactement les droits de l'utilisateur qui demande, et aucun contenu ne quitte votre serveur.

Prérequis :
- Nextcloud 33 à 35, applications : AppAPI (HaRP comme cible de déploiement), Findling Backend (External Apps), Findling
- RAM : 4 Go suffisent
- CPU : 2 cœurs suffisent, amd64 et arm64

Passer de fulltextsearch/Elasticsearch à Findling : [étapes dans la documentation](https://github.com/street1983nk/nextcloud-search/blob/v1.7.0/docs/migrate-from-fulltextsearch.fr.md)

Documentation : [README sur GitHub](https://github.com/street1983nk/nextcloud-search/blob/v1.7.0/README.fr.md)

Support entreprise et modules payants : demande de devis à admin@infranode.dev
```

## Liste der Verlagerungen

Was die Beschreibungen abgeben, steht seit Plan 45-07 in allen drei READMEs
(README.md, README.en.md, README.fr.md) und wird dort geprüft:

| Inhalt (bisher im Store-Text) | README-Abschnitt de / en / fr | Gate (backend/tests) |
|---|---|---|
| Filter nach Dateityp oder Ordner | Was Findling kann / What Findling does / Ce que Findling sait faire | keiner (README-Liste) |
| Texterkennung: zehn Sprachen, drei voreingestellt | wie oben | keiner (README-Liste) |
| Ähnliche Dokumente | wie oben | test_the_similar_documents_line_stands_once_in_every_readme (test_store_metadata.py), test_the_similar_documents_line_stands_in_all_six_descriptions_and_the_changelog (test_phase36_audit.py, liest die READMEs) |
| Ordner oder Muster ausschließen | wie oben | keiner (README-Liste) |
| Leistungsprofile, Suchmodell int8/fp32 | wie oben | keiner (README-Liste) |
| Suchsprachen | wie oben, letzter Punkt | test_the_language_line_stands_right_before_the_limitations_in_all_three_readmes |
| Die fünf bekannten Grenzen | Bekannte Grenzen / Known limitations / Limites connues | test_every_readme_carries_the_five_known_limitations_under_its_heading, test_the_english_known_limitations_of_the_readme_stand_verbatim_in_the_doc |
| Formatliste | Unterstützte Dateitypen / Supported file types / Types de fichiers pris en charge | test_every_readme_names_the_formats_of_1_5_in_its_file_type_section |
| Messzahl (residenter Speicher nach einem Indexlauf, 2-GB-Grenze) | Anforderungen / Requirements / Prérequis | test_the_measured_figure_stands_once_in_every_readme_in_the_spelling_of_its_language |
| Share-Satz (Profile Standard und Leistung) | Anforderungen / Requirements / Prérequis | test_the_share_sentence_stands_in_the_readme_of_its_language |

Neu im Store-Text: der einleitende Satz je App, "(HaRP als Deploy-Ziel)" in
der Anforderungszeile (Wortlaut aus den READMEs) und die Zeile
"Dokumentation" mit dem README-Link. Der Datenschutz-Satz steht als eigene
Zeile statt als Listenpunkt, Wortlaut unverändert.

# Release 1.7.3 (30.12.2026): Sicherheitsupdate

Sicherheitsupdate ohne neue Funktion: die Begleit-App prüft jede Anfrage an
die internen Routen ihres Backends strenger. Kein neuer Index, keine
Migration. Gebaut vom Zweig `release/1.7.3` ab Tag v1.7.2, nach dem Release
nach main übernommen. Store-Texte unverändert bis auf die Links blob/v1.7.3.

Belegkette:

1. `git rev-list -n 1 v1.7.3` = `7b6c4359d8d67c6ce9a8b7c93fb363bc7d6c65cb`,
   `git cat-file -t v1.7.3` = tag (annotiert, Objekt
   41ac61df06239202ca8e591822e90697d8d03a0b), Nachricht "Findling 1.7.3",
   Tag-Läufe gestartet 2026-12-30 06:12:53 UTC.
2. Tag-Läufe auf 7b6c4359: Paketbau für den App Store 52692789712,
   PHP and store metadata gates 52692789797, Python gates 52692789723,
   Integration 52692789794, Resilience 52692789758, Multi-arch image
   52692789699, HaRP deploy 52692789780, Workflow security lint 52692789871,
   alle success, der letzte fertig um 06:41:11Z.
3. Aus dem Log des Release-Laufs 52692789712: zweimal `Verified OK`
   (06:14:20Z); findling.tar.gz 813376 Bytes, findling_backend.tar.gz 54228
   Bytes, beide unter dem Store-Limit 20971520; die Companion trägt ihre
   `appinfo/signature.json`, die Container-Hälfte richtigerweise keine.
4. `gh release view v1.7.3`: `isImmutable` true, kein Draft, neun Assets.
   SHA-256 findling.tar.gz
   48a9d43b7630f5da2124f671213bb8f9e427b06d92fcecf07bd9a860ccebb10f,
   findling_backend.tar.gz
   04096e1341fda03af3897b43cc6f2ead5d14bb983be2fcf310bf8911f1ea2b2a
   (beide Pakete aus dem Release geladen und lokal geprüft).
5. Image ghcr.io/street1983nk/findling_backend:1.7.3, Index-Digest
   sha256:fc28607c1bbd6deb1d1fee0cd33680851b02e5b97147a14611cdeb70e621accc,
   linux/amd64
   sha256:8a8de437c9f748f0d20f1be567db1ad434cecac660be25a6351117f9d947c2b0,
   linux/arm64
   sha256:c94fc4d5b4955b72ff9385030af81d9b7095eaa9f28c5519093fa8c095b0c7f6,
   gebaut im Lauf 52692789699.
6. blob/v1.7.3-Links: README.md, README.en.md, README.fr.md und
   docs/migrate-from-fulltextsearch.md/.en.md/.fr.md liefern je 200.
7. Fremdinstallation (deploy-harp mit release_tag=v1.7.3): noch nicht
   gelaufen, Stand 2026-12-30.
8. store-submit.yml 52696689532 success, Antwortcodes aus dem Log:
   - release findling v1.7.3: HTTP 201, 06:41:53Z
   - release findling_backend v1.7.3: HTTP 201, 06:41:59Z
9. Gegenprobe: `api/v1/appapi_apps.json` führt für id `findling_backend`
   1.7.3 (06:50:38Z). `api/v1/apps.json` nannte für id `findling` um
   06:50:37Z noch 1.7.2; den Store hat der Owner am 30.12. selbst geprüft,
   1.7.3 ist dort.

# Release 1.7.2 (10.12.2026)

Hotfix ohne neue Funktion: mehrere Team Folders auf demselben Storage werden
einzeln abgeglichen und bleiben auffindbar, der Abgleich eines Ordners nimmt
die Dateien eines anderen nicht mehr aus dem Index (#64); eine Instanz, die in
die Schleife geraten war, heilt sich nach dem Update selbst. Dazu der PDF-Fix
aus PR #75 von Akjo4712: ein PDF mit ausschließlich Eigentümerkennwort wird
gelesen statt als verschlüsselt übersprungen. Store-Texte unverändert bis auf
die Links blob/v1.7.2. Owner-Worte vom 10.12.2026 in der Claude-Code-Sitzung,
je eigene Freigabezeile in
`.planning/phases/47-findling-1-7-2/47-FREIGABEN.md`: Tag "Ja, Claude führt
aus", Store "Hauptsache wir releasen", Release-Notiz zuerst "ist nicht nötig"
und dann "Go für Release Notiz", Fremdinstallation "Ja", Rerun des roten Jobs
"Ja", Kommentar an den Melder "Ja". Tag-Push, Einreichung, Release-Notiz,
Dispatch und Kommentar hat Claude im Auftrag des Owners ausgeführt.

Belegkette:

1. `git rev-list -n 1 v1.7.2` = `4010cbe07743ade7c91631e120915922c64eaf63`
   (Tag-Kopf aus 47-ABNAHME.md, an dem elf Workflows grün waren und
   47-SECURITY.md threats_open 0 meldet), `git cat-file -t v1.7.2` = tag
   (annotiert, Objekt 34b32aee5777327538c86b46cc9f3e9eb6594d58), Nachricht
   "Findling 1.7.2", gepusht 2026-12-10 gegen 09:36 UTC.
2. Tag-Läufe auf 4010cbe0: Paketbau für den App Store 48516204731,
   PHP and store metadata gates 48516204676, Python gates 48516204797,
   Integration 48516204703, Resilience 48516204902, Multi-arch image
   48516204740, HaRP deploy 48516204727, Workflow security lint 48516205474,
   alle success.
3. Aus dem Log des Release-Laufs 48516204731: zweimal `Verified OK`
   (09:37:07Z); findling.tar.gz 812400 Bytes, findling_backend.tar.gz 53892
   Bytes, beide unter dem Store-Limit 20971520; die Companion trägt ihre
   `appinfo/signature.json`, die Container-Hälfte richtigerweise keine.
4. `gh release view v1.7.2`: `isImmutable` true, kein Draft, neun Assets.
   SHA-256 findling.tar.gz
   8143ba8623545cf2af096d2964aba918ae2c6e99d745b6cff76b09a923d75396,
   findling_backend.tar.gz
   b6ea17e95596bfa74ab53c664c873842129526c8bf0dbcbfb5a48bc1aaed710a
   (beide Pakete aus dem Release geladen und lokal geprüft).
   Release-Notiz (englische Faktenliste plus "Full Changelog") per
   `gh release edit`, Assets unverändert.
5. Image ghcr.io/street1983nk/findling_backend:1.7.2, Index-Digest
   sha256:b6c14588078ecc195902d360ea560bc7f6f62824139a46d01f8f9b3dda88c4e8,
   linux/amd64
   sha256:51c75df7bc69db2eacb03972c1a41e3fc9d1c7032e3f1e6c370128b86e5acd5a,
   linux/arm64
   sha256:1934ce9d8df8b99523b7f2acb5ba582dd994858406bef5888d3355183f2255a5,
   gebaut im Lauf 48516204740.
6. blob/v1.7.2-Links: README.md, README.en.md, README.fr.md und
   docs/migrate-from-fulltextsearch.md/.en.md/.fr.md liefern je 200.
7. Fremdinstallation: deploy-harp 48527230985 mit release_tag=v1.7.2
   success, "Store install 1 from the release", "Store install 1 content
   proof", "Store install 3" bis "Store install 7" je viermal grün auf
   stable33, stable34, stable34 arm und stable35; das Bauen der Pakete
   übersprungen. Der erste Versuch des Jobs stable33 brach in "Store install
   4, pull the image without any credentials" ab, Ursache eine
   DNS-Zeitüberschreitung auf dem Runner (`lookup ghcr.io on 127.0.0.53:53:
   i/o timeout`), nicht ein fehlendes Image; die drei Geschwisterjobs zogen
   dasselbe Image im selben Lauf ohne Zugangsdaten. Der freigegebene Rerun
   nur dieses Jobs war grün.
8. store-submit.yml 48521926930 success, Antwortcodes aus dem Log:
   - release findling v1.7.2: HTTP 201, 10:09:06Z
   - release findling_backend v1.7.2: HTTP 201, 10:09:07Z
9. Gegenprobe Store-API (B9):
   - 10:16Z: `api/v1/platform/34.0.0/apps.json` nennt noch 1.7.1 und liefert
     eine byte-gleiche Antwort wie eine Minute zuvor, also aus einem Cache;
     mit `Cache-Control: no-cache` und Zufallsparameter nennt dieselbe Liste
     1.7.2. ExApps führt diese Liste grundsätzlich nicht, auch `app_api`,
     `context_chat_backend` und `flow` fehlen dort.
   - 10:39:50Z: `api/v1/appapi_apps.json` führt für id `findling_backend`
     1.7.2.
   - 10:39:51Z: `api/v1/apps.json` mit `-L` führt für id `findling` 1.7.2.

Store-API findling: 1.7.2 (2026-12-10 10:39:51 UTC)
Store-API findling_backend: 1.7.2 (2026-12-10 10:39:50 UTC)

# Release 1.7.1 (28.11.2026)

Patch-Release ohne neue Funktion: Hilfesatz der ausgeschlossenen Ordner mit
dem Beispiel des Feldes in jeder Sprache, Enter in beiden Regel-Feldern,
Fehlerliste unter 360 px, Meldungen zu * und ? in der Sprache der Seite, Pfad
statt leerer Zeile bei leerem Ausschnitt (#63). Store-Texte unverändert bis
auf die Links blob/v1.7.1 (E-46-06). Owner-Worte vom 28.11.2026 in der
Claude-Code-Sitzung, je eigene Freigabezeile in
`.planning/phases/46-findling-1-7-1/46-FREIGABEN.md`: Tag "Ja" (00:09),
Store-Einreichung, Release-Notiz und Dispatch "Go" (00:18). Tag-Push,
Release-Notiz, Dispatch und Einreichung hat Claude im Auftrag des Owners
ausgeführt.

Belegkette:

1. `git rev-list -n 1 v1.7.1` = `a3c94c1635b2fe13436394524ed3bb3aa05792b5`
   (Tag-Kopf, auf dem die Branch-CI grün war und 46-SECURITY.md
   threats_open 0 meldet), `git cat-file -t v1.7.1` = tag (annotiert),
   Nachricht "Findling 1.7.1", Tagger street1983nk, gepusht 2026-11-28
   00:10:58 UTC.
2. Tag-Läufe auf a3c94c16: Release-Workflow (release.yml) 46086508768,
   PHP and store metadata gates 46086508834, Python gates 46086508804,
   Integration 46086508749, Resilience 46086508785, Multi-arch image
   46086508788, Workflow security lint 46086508778, HaRP deploy 46086508783,
   alle success.
3. Aus dem Log des Release-Laufs 46086508768: zweimal `Verified OK`
   (00:11:59Z); findling.tar.gz 811833 Bytes, findling_backend.tar.gz 53307
   Bytes, beide unter dem Store-Limit 20971520.
4. `gh release view v1.7.1`: `isImmutable` true, veröffentlicht
   2026-11-28T00:12:13Z, neun Assets. SHA-256 findling.tar.gz
   77bbf272716bfe818011385c76dad59c63cc3d5b3337618ce13e7ec630bf2ba4,
   findling_backend.tar.gz
   84c5bc33f8e1ad8d011abc90d7b6016abe634ab510a4713319da4c1a910bf487.
   Release-Notiz (englische Faktenliste plus "Full Changelog") per
   `gh release edit`, Assets unverändert.
5. Image ghcr.io/street1983nk/findling_backend:1.7.1, Digest
   sha256:d8be49cee64630f9dff4af07b06215b09eda7f50ad009323277fc53d195721f6
   (per `gh api`, ohne Docker-Pull), gebaut für linux/amd64 und linux/arm64
   im Lauf 46086508788.
6. blob/v1.7.1-Links: README.md, README.en.md, README.fr.md und
   docs/migrate-from-fulltextsearch.md/.en.md/.fr.md liefern je 200.
7. Fremdinstallation: deploy-harp 46089036633 mit release_tag=v1.7.1
   success, "Store install 1 from the release" und "Store install 1 content
   proof" grün auf stable33, stable34, stable34 arm und stable35.
8. store-submit.yml 46089033695 success, Antwortcodes aus dem Log:
   - release findling v1.7.1: HTTP 201, 00:39:36Z
   - release findling_backend v1.7.1: HTTP 201, 00:39:37Z
9. Gegenprobe Store-API (B9):
   - 01:01:32Z und 01:11:51Z: `api/v1/apps.json` ohne `-L` nur 302
     (Weiterleitung auf garm2.nextcloud.com), keine Aussage.
   - 01:22:09Z: `api/v1/apps.json` mit `-L` (HTTP 200 von
     garm3.nextcloud.com) führt für id `findling` 1.7.1.
   - 01:22:29Z: `api/v1/appapi_apps.json` führt für id `findling_backend`
     1.7.1.

Store-API findling: 1.7.1 (2026-11-28 01:22:09 UTC)
Store-API findling_backend: 1.7.1 (2026-11-28 01:22:29 UTC)

# Release 1.7.0 (26.11.2026)

Ausschluss je externem Speicher (#45), Traditional Chinese (#56/#57),
Wasserzeichen und Secure View (#59), Abgleich bei langer Warteschlange (#25),
kurze Store-Texte (Fassung "Entwurf v1.7.0" oben). Owner-Worte vom 26.11.2026
in der Claude-Code-Sitzung, je eigene Freigabezeile in
`.planning/phases/45-findling-1-7-0/45-FREIGABEN.md`: Tag, Release-Notiz und
Dispatch "Go machen wir es vor 0:00" (21:05), Store-Einreichung "Ok" (21:10).
Tag-Push, Release-Notiz, Dispatch und Einreichung hat Claude im Auftrag des
Owners ausgeführt.

Belegkette:

1. `git rev-list -n 1 v1.7.0` = `22f98ef260fb12f8b55844b76d8070e64f441a4d`
   (Tag-Kopf, auf dem die Branch-CI grün war und 45-SECURITY.md
   threats_open 0 meldet), `git cat-file -t v1.7.0` = tag (annotiert),
   Nachricht "Findling 1.7.0", Tagger street1983nk, gepusht 2026-11-26
   21:05 UTC.
2. Tag-Läufe auf 22f98ef2: Release-Workflow (release.yml) 45895635994,
   PHP and store metadata gates 45895636004, Python gates 45895636062,
   Integration 45895635907, Resilience 45895635843, Multi-arch image
   45895636060, Workflow security lint 45895635893, alle success. HaRP deploy
   auf dem Tag (45895635939) ist ebenfalls success (alle vier Jobs, nach dem
   Abschluss von 45-14 nachgeprüft).
3. Aus dem Log des Release-Laufs 45895635994: zweimal `Verified OK`,
   `dist/findling.tar.gz is 808542 bytes, the store limit is 20971520`,
   `dist/findling_backend.tar.gz is 52368 bytes, the store limit is 20971520`.
4. `gh release view v1.7.0`: `isImmutable` true, veröffentlicht
   2026-11-26T21:07:28Z, neun Assets: findling.tar.gz 808542,
   findling.tar.gz.sig 684, findling_backend.tar.gz 52368,
   findling_backend.tar.gz.sig 684, findling-1.7.0-source.tar.gz 28300423,
   pillow_heif-1.8.1.tar.gz 17395786, x265_4.3.tar.gz 2052112,
   libde265-1.1.3.tar.gz 324452, libheif-1.23.6.tar.gz 2373898.
   Release-Notiz mit `gh release edit v1.7.0 --notes-file` gesetzt, Titel
   "Findling 1.7.0".
5. SHA-256 der beiden Pakete, aus dem Release geladen (`gh release download`):
   - findling.tar.gz `67f03ba492e9548cd38bdd222d4dbd4efe880f43b829cd41479688966469d409`
   - findling_backend.tar.gz `21e2c07bbc01cfe024fe0d3681a546847bcefceeade61d9de7a8ad73d2b976d3`
   Beide Werte stehen gleich im Log der Fremdinstallation (Punkt 7).
6. Image `ghcr.io/street1983nk/findling_backend:1.7.0`
   (`docker buildx imagetools inspect`, ohne Pull): Index
   `sha256:7c5ef16a3e27b20d432e713e2edc8e1b422f47a819ce170d20d07aa9f906ad09`,
   linux/amd64 `sha256:0f13e6b252a9b2eeef45afd08b7ce6a4f15c94674f93e6a6961a6c7b45ff1eec`,
   linux/arm64 `sha256:133d4a8d32069e1c2f70541d7c7fffdf456954061f058e0d831d66f47863e095`,
   dazu je ein Attestation-Manifest.
7. Fremdinstallation aus den Release-Assets: `deploy-harp.yml` mit
   `release_tag=v1.7.0`, Lauf 45896004205, alle vier Jobs success (stable33,
   stable34 amd64 und arm64, stable35). Schritt "Store install 1 from the
   release", der beide Pakete lädt statt sie zu bauen, holt
   `releases/download/v1.7.0/findling.tar.gz` und `findling_backend.tar.gz`
   (808542 und 52368 Bytes) und meldet für findling.tar.gz "carries
   appinfo/signature.json, as the integrity check of the instance requires".
8. Tag-Links: alle sechs `blob/v1.7.0`-Links aus beiden info.xml
   (README.md, README.en.md, README.fr.md, docs/migrate-from-fulltextsearch.md,
   .en.md, .fr.md) liefern HTTP 200 (2026-11-26, nach der Einreichung).
9. Eingereicht über `store-submit.yml` (`-f tag=v1.7.0`), ein Lauf,
   45898491529, success. Update-Gate des Tags: `php.yml run 45895636004 on
   v1.7.0: success; job 'Store update in one process (issue 51)': success`.
   Antwortcodes aus dem Log:
   - release findling v1.7.0: HTTP 201, 21:29:54Z
   - release findling_backend v1.7.0: HTTP 201, 21:29:56Z
10. Gegenprobe Store-API (B9: drei Abfragen, je mindestens 10 Minuten
    Abstand), Befund:
    - 2026-11-26T21:31:31Z: `api/v1/appapi_apps.json` id `findling_backend`
      führt 1.7.0 (neben 1.6.5 und älteren); `api/v1/apps.json` antwortete
      ohne `-L` nur mit 302 (Weiterleitung auf garm3.nextcloud.com).
    - 2026-11-26T21:41:40Z und 21:51:45Z: `api/v1/apps.json` (mit `-L`,
      HTTP 200 von garm3.nextcloud.com) führt für id `findling` nur 1.6.5.
    Wie bei 1.6.3 und 1.6.4 hält der Zwischenspeicher der App-Liste die neue
    Begleit-App-Version zurück, obwohl die Einreichung HTTP 201 meldete.
    Weitere Abfragen hat Claude nach B9 nicht gestellt. Der Owner meldet am
    26.11.2026 im Chat: "1.7 ist im Store" (Store-Seite apps.nextcloud.com/apps/findling).

Offen bis 45-15: Antworten in #45, #56, #57, #59 und #25, Bitte in #53,
Nachtrag der Release-Threats T-45-47 bis T-45-54, Phasenabschluss.

# Release 1.6.3 (12.11.2026)

Store-Text und Release-Notiz sind die am 11.11.2026 abgenommene Fassung oben
("Entwurf v1.6.3 (Gesamttext, Runde 2)"). Owner-GO für Tag und Einreichung in
`.planning/phases/43-findling-1-6-3-sweep-und-zaehler/43-ABNAHME.md` (Zeile
`GO: ja`, Runde 2). Tag-Push und Einreichung hat Claude im Auftrag des Owners
ausgeführt (Zeile `Auftrag Ausführung 43-13` in 43-FREIGABEN.md, Owner-Wort
"Kannst das machen ich bin nicht am Rechner").

Belegkette:

1. `git rev-list -n 1 v1.6.3` = `8b00d6100be0133fd436fd2f277736f5d9e86a9b`,
   `git cat-file -t v1.6.3` = tag (annotiert), Tag-Objekt 9220179c,
   Nachricht "Findling 1.6.3", gesetzt 2026-11-12T00:00:23+01:00. Der Tag-Kopf
   ist der in 43-ABNAHME.md festgehaltene; Code-Diff zum audited_head 2dacf753
   leer.
2. Tag-Läufe auf 8b00d610, alle sieben success: Release (`release.yml`)
   43116399950, PHP and store metadata gates 43116400115, Python gates
   43116399985, Integration 43116399951, Resilience 43116399938, Multi-arch
   image 43116399919, HaRP deploy 43116399913. Damit liefen die PHP-Gates auf
   dem Tag selbst grün (Bedingung der Owner-Ausnahme aus 43-12).
3. Aus dem Log des Release-Laufs 43116399950:
   - `dist/findling.tar.gz is 707721 bytes, the store limit is 20971520`, danach `Verified OK`
   - `dist/findling_backend.tar.gz is 49637 bytes, the store limit is 20971520`, danach `Verified OK`
4. `gh release view v1.6.3 --json isImmutable` = `{"isImmutable":true}`,
   veröffentlicht 2026-11-11T23:01:19Z, neun Assets: findling.tar.gz 707721,
   findling.tar.gz.sig 684, findling_backend.tar.gz 49637,
   findling_backend.tar.gz.sig 684, findling-1.6.3-source.tar.gz 27266854,
   pillow_heif-1.8.1.tar.gz 17395786, x265_4.3.tar.gz 2052112,
   libde265-1.1.3.tar.gz 324452, libheif-1.23.6.tar.gz 2373898.
5. Image `ghcr.io/street1983nk/findling_backend:1.6.3`: Manifest HTTP 200,
   Index sha256:5182c5a7052abed908bd1afea8b9e03cc7e7e1b99e0f26147caf251f1be38637
   mit linux/amd64 und linux/arm64, geprüft vor der Einreichung.
6. Tag-Links: `blob/v1.6.3/docs/migrate-from-fulltextsearch.md`, `.en.md` und
   `.fr.md` liefern HTTP 200.
7. Eingereicht über den Workflow "Store submission" (`store-submit.yml`,
   `-f tag=v1.6.3`), ein Lauf, 43120250685, success. Antwortcodes aus dem Log:
   - release findling v1.6.3: HTTP 201, 23:30:00Z
   - release findling_backend v1.6.3: HTTP 201, 23:30:01Z
8. Gegenprobe Store-API: 2026-11-11T23:31Z `api/v1/appapi_apps.json` id
   `findling_backend` führt 1.6.3 als neueste Fassung; `api/v1/apps.json` id
   `findling` führte um 23:31Z, 23:46Z und 23:48Z noch 1.6.2
   (Zwischenspeicher der Liste, die Seite apps/findling/releases nannte 1.6.3
   bereits) und führt um 23:52Z 1.6.3. Kein Mischbetrieb mehr ab 23:52Z.
9. Release-Notiz: mit `gh release edit v1.6.3 --notes-file` durch den
   abgenommenen Text (Punkt C, fünf Punkte, Grenzzeile, Full-Changelog-Zeile)
   ersetzt und gegen den Entwurf verglichen (Freigabe ReleaseEdit 43-13).
10. Fremdinstallation aus den Release-Assets: Dispatch `deploy-harp.yml` mit
    `release_tag=v1.6.3`, ein Lauf, 43120397524, success in allen vier Beinen
    (stable33, stable34, stable35 auf ubuntu-24.04, stable34 auf
    ubuntu-24.04-arm) (Freigabe Dispatch 43-13).

Nicht erneut geprüft: SHA-256 der Pakete und die Quellpflicht-Prüfung einzeln;
der grüne Release-Lauf 43116399950 deckt Signatur und Paketbau ab.

# Release 1.6.2 (04.11.2026)

Store-Text und Release-Notiz sind die am 04.11.2026 abgenommene Fassung oben
("Entwurf v1.6.2 (Gesamttext)"). Owner-GO für Tag und Einreichung in
`.planning/phases/41-findling-1-6-2-backup-pause-schalter-37-backup-doku-25-fixes/41-ABNAHME.md`
(Zeile `GO: ja`, 04.11.2026). Tag-Push und Einreichung hat der Owner
ausgelöst (D-41-16). Der Abschnitt ist nachgetragen (Verifikation 41), die
Belege stammen aus den Läufen und aus 41-11-SUMMARY.md.

Belegkette:

1. `git rev-list -n 1 v1.6.2` = `ba098b00f61cb57dfa8bc127c264e198e4afa313`,
   `git cat-file -t v1.6.2` = tag (annotiert), Tag-Objekt d4fb4025,
   Nachricht "Findling 1.6.2", gesetzt 2026-11-04T16:37:48Z.
2. Tag-Läufe auf ba098b00, alle sieben success: Release (`release.yml`)
   41869261561, PHP and store metadata gates 41869261491, Python gates
   41869261151, Integration 41869261583, Resilience 41869261405, Multi-arch
   image 41869261338, HaRP deploy 41869261143 (inklusive Schritt "Backup
   pause, across restarts of the backend and of Nextcloud"). Damit liefen die
   PHP-Gates auf dem Tag selbst grün.
3. Aus dem Log des Release-Laufs 41869261561:
   - `dist/findling.tar.gz is 656338 bytes, the store limit is 20971520`, danach `Verified OK`
   - `dist/findling_backend.tar.gz is 44225 bytes, the store limit is 20971520`, danach `Verified OK`
4. `gh release view v1.6.2 --json isImmutable` = `{"isImmutable":true}`,
   veröffentlicht 2026-11-04T16:38:54Z, neun Assets: findling.tar.gz 656338,
   findling.tar.gz.sig 684, findling_backend.tar.gz 44225,
   findling_backend.tar.gz.sig 684, findling-1.6.2-source.tar.gz 26495206,
   pillow_heif-1.8.1.tar.gz 17395786, x265_4.3.tar.gz 2052112,
   libde265-1.1.3.tar.gz 324452, libheif-1.23.6.tar.gz 2373898.
5. Image `ghcr.io/street1983nk/findling_backend:1.6.2`: Manifest HTTP 200 vor
   der Einreichung.
6. Eingereicht über den Workflow "Store submission" (`store-submit.yml`,
   `-f tag=v1.6.2`). Erster Lauf 41875127182 failure,
   `release findling v1.6.2: HTTP 401` mit `{"detail":"Invalid token."}`,
   keine Store-Änderung. Der Owner hat das Secret `APPSTORE_TOKEN` erneuert.
7. Wiederholung 41885026379 success, Antwortcodes aus dem Log, Schritt
   "Submit both releases":
   - release findling v1.6.2: HTTP 201, 18:13:54Z
   - release findling_backend v1.6.2: HTTP 201, 18:13:55Z
8. Gegenprobe Store-API am 04.11.2026: 18:28:43Z `api/v1/apps.json` id
   `findling` führt 1.6.2, 1.6.1, 1.6.0, 1.5.1; 18:28:59Z
   `api/v1/appapi_apps.json` id `findling_backend` führt ebenso 1.6.2 als
   neueste Fassung. Kein Mischbetrieb. Store-API höchstens alle zehn Minuten
   abfragen (sonst HTTP 429, siehe 41-11-SUMMARY.md).

Nicht erneut geprüft: SHA-256 der Pakete, Quellpflicht-Prüfung, Tag-Links per
curl, Diff der Release-Notiz; die grünen Läufe 41869261561 und 41869261143
(Fremdinstallation aus den Paketen) decken Signatur und Installation ab.

# Release 1.6.1 (02.11.2026): Sicherheitsupdate

Kein Funktionsentscheid und kein Entwurf der Beschreibungen: 1.6.1 behebt die
von pip-audit gemeldeten CVEs in pypdf (Owner-GO 02.11.2026, "nur
Sicherheit"; der Backup-Pause-Schalter wandert nach 1.6.2). Namen,
Beschreibungen und `discussion`-Link bleiben die Fassung 1.6.0; nur die
Doku-Links der sechs Beschreibungen zeigen auf `blob/v1.6.1`. `backend/src`
und jede PHP-Datei sind Byte für Byte die von 1.6.0. Der Upgrade-Beweis läuft
weiter von v1.5.0 aus (`UPGRADE_FROM_TAG`). Die Versionsprüfung der PHP-App
(`ExAppService::lockstep` und `driftOnRecord`) vergleicht nur Major und Minor, 1.6.0 und
1.6.1 laufen also gemischt.

Release-Notiz v1.6.1 (englisch, Faktenliste, Owner-Wort 02.11.2026, so ins
Release übernommen):

```
Findling 1.6.1, a security release. The fix is in the backend; 1.6.0 and 1.6.1 work together.
- Security: pypdf 6.21.4 (CVE-2026-119203 to CVE-2026-119209)
- Patch updates: striprtf 0.0.35, onnxruntime 1.31.1, semantic-text-splitter 0.33.1
- No other changes
**Full Changelog**: https://github.com/street1983nk/nextcloud-search/compare/v1.6.0...v1.6.1
```

Belegkette (02.11.2026):

1. PR #41 per Rebase auf main, Kopf `eb39b538`; sein Baum `b4bcfedf` ist
   derselbe wie der des grün geprüften PR-Kopfs `9769dc53`. Tag `v1.6.1`
   (annotiert, "Findling 1.6.1") auf `eb39b538`.
2. Release-Lauf 41409468878 (`release.yml`) success, 9 Assets, darunter
   findling.tar.gz (642916 B) und findling_backend.tar.gz (43752 B) mit
   je einer `.sig`. Beide Signaturen gegen die Zertifikate geprüft, die der
   Store selbst ausliefert (`apps.json` bzw. `appapi_apps.json`): "Verified
   OK". Beide Tarballs tragen `<version>1.6.1`, das Backend `<image-tag>1.6.1`.
3. Lauf 41409468778 ("Multi-arch image") success:
   `ghcr.io/street1983nk/findling_backend:1.6.1` ist ein OCI-Index mit
   `linux/amd64` und `linux/arm64`.
4. Release-Notiz oben im GitHub-Release (`gh release edit`), darunter die
   generierte Liste.
5. Lauf 41410450941 (`store-submit.yml`, Tag-Modus): `release findling
   v1.6.1: HTTP 201`, `release findling_backend v1.6.1: HTTP 201`. Um 08:05Z
   nennen beide Detailseiten 1.6.1; `appapi_apps.json` lag noch auf 1.6.0
   (bekannter Cache).

# Release 1.6.0 (29.10.2026)

Store-Text und Release-Notiz sind die am 29.10.2026 abgenommene Fassung oben
("Entwurf v1.6.0 (Gesamttext)"). Owner-GO für Tag und Einreichung in
`.planning/phases/40-haertung-und-store-einreichung-1-6-0/40-ABNAHME.md`
(Zeile `GO: ja`, 29.10.2026), dort auch der Tag-Kopf mit seinen grünen
Läufen vor dem Tag.

Belegkette:

1. `git rev-list -n 1 v1.6.0` = `91a0603f2b69213037c0d8ac2101121f9ba767b2`
   (der Tag-Kopf aus 40-ABNAHME.md), `git cat-file -t v1.6.0` = tag,
   Tag-Objekt 82ffcaa0, Nachricht "Findling 1.6.0", gesetzt
   2026-10-29T11:20:11Z.
2. Release-Lauf 40864595574 (`release.yml`, Job 123416042926) success.
   `gh release view v1.6.0 --json assets --jq '.assets | length'` = 9:
   findling.tar.gz, findling.tar.gz.sig, findling_backend.tar.gz,
   findling_backend.tar.gz.sig, findling-1.6.0-source.tar.gz,
   pillow_heif-1.8.1.tar.gz, x265_4.3.tar.gz, libde265-1.1.3.tar.gz,
   libheif-1.23.6.tar.gz. Release
   https://github.com/street1983nk/nextcloud-search/releases/tag/v1.6.0,
   veröffentlicht 2026-10-29T11:21:11Z, kein Draft, kein Pre-Release, latest.
3. Bytezahlen: findling.tar.gz 642813, findling_backend.tar.gz 43647 (beide
   unter 20.971.520 B), je .sig 684, findling-1.6.0-source.tar.gz 26252765,
   pillow_heif-1.8.1.tar.gz 17395786, x265_4.3.tar.gz 2052112,
   libde265-1.1.3.tar.gz 324452, libheif-1.23.6.tar.gz 2373898. Aus dem Log
   des Release-Laufs:
   - `dist/findling.tar.gz is 642813 bytes, the store limit is 20971520`, danach `Verified OK`
   - `dist/findling_backend.tar.gz is 43647 bytes, the store limit is 20971520`, danach `Verified OK`

   `gh release view v1.6.0 --json isImmutable` = `{"isImmutable":true}`;
   Gegenprobe `gh api .../releases/tags/v1.6.0 --jq .immutable` = true.
   SHA-256 der Pakete nach Download: findling.tar.gz
   890d861d3d3f45139e8926f011504de4111d2d714047dfd880e5bcb1222c3f03,
   findling_backend.tar.gz
   12f3fe9bcec822be10facfcf8695b64d368c896bb559231cd8745a7c27e6ccab.
4. Quellpflicht: `gh release download v1.6.0 -p 'pillow_heif-*' -p 'x265_*'
   -p 'libde265-*' -p 'libheif-*'` in ein frisches Verzeichnis, darauf
   `corresponding_source.py --verify-only`: alle vier Zeilen "ok" mit den
   Hashes aus THIRD-PARTY.md, Exitcode 0. `tar -tzf
   findling-1.6.0-source.tar.gz`: 3262 Einträge, alle mit Präfix
   `findling-1.6.0/`; `git get-tar-commit-id` = 91a0603f (der Tag-Commit).
5. Image `ghcr.io/street1983nk/findling_backend:1.6.0` anonym über die
   Registry-API (Token von `ghcr.io/token`, kein lokales docker): OCI-Index
   sha256:2107130e57b8be2f75b65458b873ff57ce46571eb7f98a518f52bfdcbe9e3662
   mit linux/amd64
   (sha256:5d3f0afd78c02e44ad0bd5b65c8307658fc96f8e3cb8ee35cfd98aa4d1e3a536)
   und linux/arm64
   (sha256:6a6784926bbe009fed016110726d11d189e37ac1d8cb5ecb5fafaa6f9c2737bf);
   zwei weitere Einträge unknown/unknown sind Attestierungen. Image-Lauf
   40864595511 success.
6. Release-Notiz: `gh release edit v1.6.0 --notes-file <tmp>`, Exitcode 0;
   die ersten acht Zeilen des Release-Texts sind per diff gleich dem
   Codeblock "Teil 2: Release-Notiz v1.6.0" oben, danach der generierte
   Block "What's Changed" (Dependabot-PRs #34 und #35). Die generierte Zeile
   "Full Changelog" ist entfallen, weil die Notiz die abgenommene Zeile
   trägt; der Vergleichslink v1.5.1...v1.6.0 antwortet mit 200. Das Release
   bleibt danach `isImmutable: true` mit neun Assets.
7. Tag-Links: alle URLs mit `blob/v1.6.0` oder `tree/v1.6.0` aus
   docs/store-listing.md (keine vor diesem Abschnitt), den drei READMEs
   (keine), php/templates/admin.php (keine, bleibt auf `blob/v1.5.0`) und
   beiden info.xml (je 3), sortiert eindeutig, je `curl -sIL`:
   - 200 https://github.com/street1983nk/nextcloud-search/blob/v1.6.0/docs/migrate-from-fulltextsearch.en.md
   - 200 https://github.com/street1983nk/nextcloud-search/blob/v1.6.0/docs/migrate-from-fulltextsearch.fr.md
   - 200 https://github.com/street1983nk/nextcloud-search/blob/v1.6.0/docs/migrate-from-fulltextsearch.md
8. Fremdinstallation aus den echten Release-Assets: `gh workflow run
   deploy-harp.yml --ref main -f release_tag=v1.6.0`, Lauf 40865691730
   success, alle vier Matrixzeilen grün: stable33 amd64 (123419787027),
   stable34 amd64 (123419787299), stable34 arm64 auf ubuntu-24.04-arm
   (123419787416), stable35 amd64 (123419787533). Jede Zeile meldet
   `RELEASE_TAG: v1.6.0`, lädt
   `https://github.com/street1983nk/nextcloud-search/releases/download/v1.6.0/findling.tar.gz`
   und `.../findling_backend.tar.gz` und nennt im Schritt "Store install 1
   from the release" dieselben SHA-256 wie der Download unter (3).

Tag-Läufe auf v1.6.0, alle sieben success, keine Wiederholung: Release
(`release.yml`) 40864595574, PHP and store metadata gates 40864595622,
Multi-arch image 40864595511, HaRP deploy 40864595641 (vier Matrixzeilen,
Pakete im Lauf gebaut), Python gates 40864595569, Integration 40864595676,
Resilience 40864595571. Der Beleg-Commit cb65aa61 war mit Security scans
40868095970 und OpenSSF Scorecard 40868095728 grün.

9. Owner-GO am 29.10.2026 (40-ABNAHME.md, übermittelt 11:48 durch den
   Koordinator): `GO: ja`, Punkt F wörtlich "GO"; das GO deckt Tag v1.6.0
   und die Einreichung beider Apps. APPSTORE_TOKEN nicht neu geholt
   (unverändert seit der Einreichung 1.5.1).
10. Eingereicht über den Workflow "Store submission" (`store-submit.yml`,
    `--ref main -f tag=v1.6.0`, `register` aus), Lauf 40868132102
    (workflow_dispatch, Job 123427991816), erstellt 2026-10-29T11:47:44Z,
    success, Kopf cb65aa61. Vorher kein Store-submission-Lauf seit
    39865809204 (1.5.1), also keine Doppeleinreichung.
11. Antwortcodes aus dem Log des Laufs, Schritt "Submit both releases":
    - release findling v1.6.0: HTTP 201, 11:47:55Z
    - release findling_backend v1.6.0: HTTP 201, 11:47:57Z
12. Gegenprobe von außen, 2026-10-29:
    - 11:48:25Z `curl -s https://apps.nextcloud.com/apps/findling`: 200, die
      Tabelle "Stable channel" nennt 1.6.0 für Nextcloud 35, 34 und 33, der
      Download zeigt auf `releases/download/v1.6.0/findling.tar.gz`.
    - 11:48:26Z `curl -s https://apps.nextcloud.com/apps/findling_backend`:
      200, ebenso 1.6.0 für Nextcloud 35, 34 und 33, Download
      `releases/download/v1.6.0/findling_backend.tar.gz`.
    - 11:48:27Z Katalog `api/v1/platform/34.0.3/apps.json`: findling führt
      1.6.0, 1.5.1, 1.5.0, `created` 2026-10-29T11:47:55.560497Z,
      sekundengleich mit dem ersten HTTP 201.
    - Katalog `api/v1/appapi_apps.json`, sechs Aufrufe um 11:48:43Z,
      11:49:20Z, 11:49:33Z, 11:49:55Z, 11:52:50Z und 11:53:11Z:
      findling_backend führt jedes Mal noch 1.5.1 als neueste Fassung
      (Katalog-Cache wie bei 1.4.3 und 1.5.0), während die App-Seite 1.6.0
      bereits nennt.
    - 12:05:28Z Katalog `api/v1/appapi_apps.json`: findling_backend führt
      1.6.0 als neueste Fassung (Abruf alle fünf Minuten ab 12:00:28Z, dort
      noch 1.5.1). Die Nachführung ist damit belegt.

---

# Release 1.5.1 (22.10.2026): Umbenennung

Kein Funktionsentscheid und kein Entwurf der Beschreibungen: 1.5.1 ändert nur
den Store-Namen der PHP-App `findling`. Owner-Entscheid und Abnahme der Namen
am 22.10.2026:

| Sprache | Element | bis 1.5.0 | ab 1.5.1 |
|---|---|---|---|
| Englisch | `<name>` | Findling | Findling Search |
| Deutsch | `<name lang="de">` | Findling | Findling Suche |
| Französisch | `<name lang="fr">` | Findling | Findling Recherche |

Unverändert bleiben der Navigationseintrag (`<navigation><name>Findling</name>`),
die Oberfläche, die Übersetzungen, die drei READMEs und der Name "Findling
Backend" der External App. Die sechs Beschreibungen bleiben die abgenommene
Fassung 1.5.0; nur ihre Doku-Links zeigen auf `blob/v1.5.1` statt
`blob/v1.5.0` (je drei in beiden `info.xml`). Die Links der Admin-Seite in
`php/templates/admin.php` bleiben auf `blob/v1.5.0`, weil die verlinkten
Seiten in 1.5.1 unverändert sind und kein PHP-Byte sich ändert.

Dazu kam am 22.10.2026 der Owner-Entscheid, die von pip-audit gemeldeten CVEs
in 1.5.1 zu beheben (Commit `d1f8d686`): pypdf 6.21.1 und opentelemetry-api
1.45.1, keine weitere Änderung. Der Upgrade-Beweis läuft weiter von v1.4.3
aus (`UPGRADE_FROM_TAG`), für 1.6.0 von v1.5.0.

Release-Notiz v1.5.1 (englisch, Faktenliste, Owner-Wort 23.10.2026, so ins
Release übernommen):

```
- Store name is now "Findling Search" (de: "Findling Suche", fr: "Findling Recherche")
- Security: pypdf 6.21.1 (CVE-2026-113786, -113789, -113790, -113791), opentelemetry-api 1.45.1 (CVE-2026-114603)
- No other changes

**Full Changelog**: https://github.com/street1983nk/nextcloud-search/compare/v1.5.0...v1.5.1
```

Einreichung (Owner-Freigabe 23.10.2026, nach grüner CI auf dem Tag inklusive
HaRP deploy 39861096975 auf stable33/34/35 und arm64): Store submission
39865809204, 22.10.2026 22:33Z UTC, `findling` v1.5.1 HTTP 201,
`findling_backend` v1.5.1 HTTP 201.

---

# Release 1.5.0 (21.10.2026)

Die sechs Texte und die Release-Notiz sind die am 20.10.2026 abgenommene
Fassung oben ("Entwurf v1.5.0 (Gesamttext)", Teil 8 = B4 in 36-WORTLAUT.md).
Owner-Wort zum Tag am 21.10.2026, über den Koordinator: "ok wie du
empfehlst" (Empfehlung: THIRD-PARTY.md auf `source-1.5-dev.3`, zusammen mit
dem Spiegel-Doku-Commit pushen, CI abwarten, dann v1.5.0 annotiert auf den
neuen Kopf setzen und pushen).

Belegkette:

1. `git rev-list -n 1 v1.5.0` = `6c953a76b7043bf1c549cc1e0303aa80cb4c9746`
   (annotierter Tag, `git cat-file -t v1.5.0` = tag). Vor dem Tag waren auf
   diesem Kopf Security scans 39589356178 und OpenSSF Scorecard 39589356094
   grün (nur docs/ und THIRD-PARTY.md geändert, die übrigen Workflows filtern
   diese Pfade aus; der Code-Stand 805308c4 war mit acht Läufen grün).
2. Release-Lauf 39589670677 (`release.yml`, Job 119187177861) success.
   `gh release view v1.5.0 --json assets --jq '.assets | length'` = 9:
   findling.tar.gz, findling.tar.gz.sig, findling_backend.tar.gz,
   findling_backend.tar.gz.sig, findling-1.5.0-source.tar.gz,
   pillow_heif-1.8.1.tar.gz, x265_4.3.tar.gz, libde265-1.1.3.tar.gz,
   libheif-1.23.6.tar.gz. Release
   https://github.com/street1983nk/nextcloud-search/releases/tag/v1.5.0,
   veröffentlicht 2026-10-21T11:08:40Z, kein Pre-Release, latest.
3. Bytezahlen: findling.tar.gz 627001, findling_backend.tar.gz 42597 (beide
   unter 20.971.520 B), je .sig 684, findling-1.5.0-source.tar.gz 25881295,
   pillow_heif-1.8.1.tar.gz 17395786, x265_4.3.tar.gz 2052112,
   libde265-1.1.3.tar.gz 324452, libheif-1.23.6.tar.gz 2373898. Aus dem Log
   des Release-Laufs:
   - `dist/findling.tar.gz is 627001 bytes, the store limit is 20971520`, danach `Verified OK`
   - `dist/findling_backend.tar.gz is 42597 bytes, the store limit is 20971520`, danach `Verified OK`

   `gh release view v1.5.0 --json isImmutable` = `{"isImmutable":true}`
   (die installierte gh-Version kennt das Feld, Probe an v1.4.3 ebenfalls
   true); Gegenprobe `gh api .../releases/tags/v1.5.0 --jq .immutable` = true.
   SHA-256 der Pakete nach Download: findling.tar.gz
   14e9b218e6ddf0d9a26fa5e02f68cd7756d5414c6ad0873b02601c88a53602df,
   findling_backend.tar.gz
   d9c7b28f307c0e61c09f95a62cc1e3c33ff6788d33218a10615146a23c067aae.
4. Quellpflicht: `gh release download v1.5.0 -p 'pillow_heif-*' -p 'x265_*'
   -p 'libde265-*' -p 'libheif-*'` in ein frisches Verzeichnis, darauf
   `corresponding_source.py --verify-only`: alle vier Zeilen "ok" mit den
   Hashes aus THIRD-PARTY.md, Exitcode 0. `tar -tzf
   findling-1.5.0-source.tar.gz`: 3193 Einträge, alle mit Präfix
   `findling-1.5.0/`; `git get-tar-commit-id` = 6c953a76 (der Tag-Commit).
5. `docker manifest inspect ghcr.io/street1983nk/findling_backend:1.5.0`
   ohne Login (Gegenprobe mit anonymem Registry-Token): OCI-Index
   sha256:cf805dfa058f0be24d01c37ad63ca0975f82204675ccdedc0046ad95667549d8
   mit linux/amd64
   (sha256:5b5bc09b62b2fcb5c67aeea4b06c42b549b36e16ada4c42b9efe6acc55165756)
   und linux/arm64
   (sha256:ec87abe11fad4b6ad2bc6dc4ad328d91272711ccc04b3af3bcb7974f032771b8);
   zwei weitere Einträge unknown/unknown sind Attestierungen.
6. Release-Notiz: `gh release edit v1.5.0 --notes-file <tmp>`, Exitcode 0;
   der Text beginnt mit der abgenommenen Liste B4 (wortgleich, per diff gegen
   36-WORTLAUT.md und Teil 8 oben geprüft), danach der generierte Block
   "What's Changed" (fünf Dependabot-PRs #28 bis #32). Die generierte Zeile
   "Full Changelog" (Vergleich ab v1.4.2, weil v1.4.3 auf `release/1.4.x`
   liegt) ist entfallen, weil B4 bereits die abgenommene Zeile mit v1.4.3
   trägt; der Vergleichslink v1.4.3...v1.5.0 antwortet mit 200. `gh release
   view v1.5.0 --json body --jq .body | head -10` liefert genau die zehn
   Zeilen von B4. Das Release bleibt danach `isImmutable: true` mit neun
   Assets.
7. Tag-Links: alle URLs mit `blob/v1.5.0` oder `tree/v1.5.0` aus
   docs/store-listing.md (9 Vorkommen vor diesem Abschnitt), den drei READMEs (keine) und beiden
   info.xml (je 3), sortiert eindeutig, je `curl -sIL`:
   - 200 https://github.com/street1983nk/nextcloud-search/blob/v1.5.0/docs/migrate-from-fulltextsearch.en.md
   - 200 https://github.com/street1983nk/nextcloud-search/blob/v1.5.0/docs/migrate-from-fulltextsearch.fr.md
   - 200 https://github.com/street1983nk/nextcloud-search/blob/v1.5.0/docs/migrate-from-fulltextsearch.md
8. Fremdinstallation aus den echten Release-Assets: `gh workflow run
   deploy-harp.yml --ref main -f release_tag=v1.5.0`, Lauf 39590105344
   success, alle vier Matrixzeilen grün: stable33 amd64 (119188649239),
   stable34 amd64 (119188649843), stable34 arm64 auf ubuntu-24.04-arm
   (119188649600), stable35 amd64 (119188649692). Jede Zeile meldet
   `RELEASE_TAG: v1.5.0`, lädt
   `https://github.com/street1983nk/nextcloud-search/releases/download/v1.5.0/findling.tar.gz`
   und `.../findling_backend.tar.gz` und nennt dieselben SHA-256 wie der
   Download unter (3).

Tag-Läufe auf v1.5.0, alle sieben success, keine Wiederholung: Release
(`release.yml`) 39589670677, PHP and store metadata gates
39589670945, Multi-arch image 39589670827, HaRP deploy 39589670578 (vier
Matrixzeilen), Python gates 39589670676, Integration 39589670579, Resilience
39589670752.

9. Owner-Abnahme von Store-Text und Produkt am 21.10.2026, gemeinsam per
   Playwright auf einer frischen Nextcloud 34.0.3 (http://localhost:8096,
   HaRP), Companion und Backend nur aus den Release-Assets v1.5.0, Image
   sha256:cf805dfa...49d8, echte Testdateien; die sechs Beschreibungen sind
   zeichengleich mit der abgenommenen Fassung, P1 bis P8 grün
   (`.planning/phases/36-haertung-und-store-einreichung-1-5-0/36-ABNAHME.md`).
   Urteil wörtlich: "okok".
10. Owner-Wort zur Einreichung am 21.10.2026 auf die Frage "Darf ich v1.5.0
    beider Apps einreichen (store-submit.yml)?", wörtlich: "einreichen".
    APPSTORE_TOKEN nicht neu geholt (unverändert seit der Einreichung 1.4.3).
    Eingereicht über den Workflow "Store submission" (`store-submit.yml`,
    `--ref main -f tag=v1.5.0`, `register` aus), Lauf 39598694849
    (workflow_dispatch, Job 119217379907), erstellt 2026-10-21T12:19:35Z,
    success, Kopf 6c953a76 (der Tag-Commit).
11. Antwortcodes aus dem Log des Laufs, Schritt "Submit both releases":
    - release findling v1.5.0: HTTP 201, 12:19:46Z
    - release findling_backend v1.5.0: HTTP 201, 12:19:47Z
12. Gegenprobe von außen, 2026-10-21:
    - 12:22:50Z `curl -s https://apps.nextcloud.com/apps/findling`: 200, die
      Tabelle "Stable channel" nennt 1.5.0 für Nextcloud 35, 34 und 33, der
      Download zeigt auf `releases/download/v1.5.0/findling.tar.gz`.
    - 12:22:50Z `curl -s https://apps.nextcloud.com/apps/findling_backend`:
      200, ebenso 1.5.0 für Nextcloud 35, 34 und 33, Download
      `releases/download/v1.5.0/findling_backend.tar.gz`.
    - 12:22:17Z Katalog `api/v1/platform/34.0.3/apps.json`: findling führt
      1.5.0, 1.4.3, 1.4.2, `created` 2026-10-21T12:19:46.159338Z,
      sekundengleich mit dem ersten HTTP 201.
    - Katalog `api/v1/appapi_apps.json`, sechs neue Aufrufe um 12:22:44Z,
      12:23:47Z, 12:24:01Z, 12:24:16Z, 12:25:23Z und 12:25:51Z:
      findling_backend führt jedes Mal noch 1.4.3 als neueste Fassung
      (Katalog-Cache wie bei 1.4.3), während die App-Seite 1.5.0 bereits
      nennt. Die Nachführung des Katalogs wird nachgeholt.

Offen: Push der lokalen Beleg-Commits 36-14 bis 36-16 mit eigenem
Owner-Wort.

# Release 1.4.3 (12.10.2026): Scroll-Fix ohne Textänderung

Kein Textentscheid und kein Entwurf: 1.4.3 ändert an den sechs Texten oben
kein Wort. Das Release trägt nur den Fix zu Issue #27: Die Ergebnisseite
öffnet jetzt ihr eigenes `<div id="app-content">`, das einzige Element, das
im festen, mit `overflow: clip` beschnittenen `#content` scrollen kann. Vorher
ließ sich eine Trefferliste, die länger als das Fenster ist, gar nicht
scrollen. Gebaut auf dem Zweig `release/1.4.x` ab v1.4.2, damit nichts aus
der 1.5-Arbeit auf main mitreist; der Fix selbst steht auch auf main.

Stand vor der Einreichung: Tag v1.4.3 auf 0f088d05 (Fix f22c1561), alle
sieben Workflows auf dem Tag grün, Release-Lauf 38216289322, vier Assets am
Release (zwei Pakete, zwei Signaturen), `isImmutable: true`, v1.4.3 ist
latest. Manifestindex ghcr.io/street1983nk/findling_backend:1.4.3 mit
linux/amd64 und linux/arm64, anonym abgefragt (Digest
sha256:036eb67e3e1144bc371142e18fcbfe94327b2a6edbfc0d1aea2f32d93302fc6d).
Gegenprobe per Playwright auf der HaRP-Testinstanz (Port 8096, NC 34.0.3):
`#content` mit `overflow: clip`, darin genau ein `#app-content` mit
`overflow: auto`, das Mausrad scrollt bis ganz unten.

Owner-Abnahme am 12.10.2026 gemeinsam per Playwright auf derselben Instanz,
diesmal mit dem Release-Image 1.4.3 als Backend und einer echten Trefferliste
(25 Treffer, Fensterhöhe 800 px): Das Mausrad scrollt `#app-content` bis ganz
unten (2949 von 2949 px), die Blätterleiste ist sichtbar.

Eingereicht am 12.10.2026 über den Workflow "Store submission"
(`store-submit.yml`, `--ref main -f tag=v1.4.3`, `register` aus,
Direktmodus leer), Lauf 38220544036:

- release findling v1.4.3: HTTP 201, 07:56:14Z
- release findling_backend v1.4.3: HTTP 201, 07:56:15Z

Gegenprobe der Kataloge direkt danach: Der Katalog für Plattform 34.0.0
führt findling noch mit 1.4.2 als neuester Version (Katalog-Cache); die
Gegenprobe wird nachgeholt.

# Release 1.4.2 (09.10.2026): Deckungsgrad-Fix ohne Textänderung

Kein Textentscheid und kein Entwurf: 1.4.2 ändert an den sechs Texten oben
kein Wort. Das Release trägt den Fix zu Issue #25 (der Nenner des
Deckungsgrads zählt nur noch Storages mit aktuellem Mount, und bei je Nutzer
eingebundenen Fremdspeichern benennt die Seite die Mehrfachzählung in einem
eigenen Satz, neu in allen acht Sprachen) sowie den Hygiene-Block der Woche
(SECURITY.md, Sicherheits-Scans, privacy.md, Scorecard, Best-Practices-Badge).
Owner-Wort vom 09.10.2026: "go" nach gezeigtem Stand. Die sechs Texte oben
bleiben die abgenommene Fassung 1.4.0 und reisen unverändert mit.

Eingereicht: 2026-10-09, Tag v1.4.2 auf 17363bb2, Submission-Lauf 37966034379,
findling HTTP 201 (17:24:40Z) und findling_backend HTTP 201 (17:24:41Z). Alle
sieben Workflows auf dem Tag grün, dazu die acht Läufe desselben Commits auf
main. Vier Assets am Release, zwei Pakete und zwei Signaturen.

Gegenprobe von außen, 2026-10-10: der Store war am Abend des 09.10. von hier
aus nicht erreichbar (Verbindungs-Timeout, github.com zur selben Zeit normal).
Am Morgen danach nennen beide Kataloge 1.4.2 als neueste Fassung, findling mit
`created` 17:24:40Z und findling_backend mit 17:24:41Z, sekundengleich mit den
zwei HTTP 201 des Submit-Laufs.

# Release 1.4.1 (08.10.2026): Bild-Fix ohne Textänderung

Kein Textentscheid und kein Entwurf: 1.4.1 ändert an den sechs Texten oben
kein Wort. Die vier Store-Bilder heißen seit diesem Release `*-v2.png`
(byteidentisch, nur die Namen und damit die Adressen sind neu), weil der
Bildspiegel des Stores eine Adresse nie nachholt und für `header.png` noch
die abgelöste September-Fassung auslieferte. Begründung und Beleg stehen in
`store/media/README.md`, Vermerk vom 08.10.2026. Owner-Wort vom 08.10.2026:
"ja bitte findling und findling backend bilder auch". Die sechs Texte oben
bleiben die abgenommene Fassung 1.4.0 und reisen unverändert mit.

Eingereicht: 2026-10-08, Tag v1.4.1 auf db6a2b14, Submission-Lauf 37817687639,
findling HTTP 201 (17:35:17Z) und findling_backend HTTP 201 (17:35:19Z). Alle
sieben Workflows auf dem Tag grün; der Resilience-Lauf 37809406729 hing beim
ersten Versuch über eine Stunde im Setup-Schritt des kill-resume-Jobs
(Runner-Infrastruktur, derselbe Commit war auf main nach 13 Minuten grün),
wurde abgebrochen und war im Wiederholungslauf nach 13 Minuten grün. Vier
Assets am Release, Manifestindex ghcr.io/street1983nk/findling_backend:1.4.1
mit linux/amd64 und linux/arm64, anonym abgefragt.

Gegenprobe von außen, 2026-10-08: beide Store-Seiten nennen 1.4.1 und betten
die vier -v2-Spiegeladressen ein; der Spiegel hat alle vier um 17:52Z mit den
byteidentischen Größen geholt (447925, 277061, 159786, 451825 Bytes; Latenz
nach der Submission etwa 15 Minuten). Sichtprüfung per Playwright: die
Findling-Seite zeigt das Kopfbild mit Schriftzug "Findling", die Backend-Seite
erstmals ihr eigenes mit "Findling Backend". Die alte Adresse `header.png`
antwortet auf raw.githubusercontent.com mit 404.
