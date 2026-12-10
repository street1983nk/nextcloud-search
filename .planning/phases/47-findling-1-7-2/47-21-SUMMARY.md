---
phase: 47-findling-1-7-2
plan: 21
subsystem: security
tags: [rel-09, secure-phase, threats, asvs, tag-kopf]
requires:
  - "47-20: Tag-Kopf 4010cbe0 und Signatur-Probe"
  - "47-19: Volltest abgenommen, B-47-19-01 geklärt"
provides:
  - "47-SECURITY.md mit status verified und threats_open 0, jede ID T-47-01 bis T-47-46 genau einmal"
  - "Nachtrag '## Threats vor dem Tag' in 47-AUDIT.md mit einer eigenen Probe je ID am Tag-Kopf"
  - "T-47-47 bis T-47-52 als nach dem Release nachzuprüfen registriert"
  - "Owner-Bestätigung der secure-phase, der Tag darf folgen"
  - "REL-09 Teil 'secure-phase vor dem Tag' erfüllt"
affects: [47-22, 47-23]
tech-stack:
  added: []
  patterns:
    - "Die Probe prüft die Eigenschaft, nicht den Test, der sie herstellt. Einen Unit-Test erneut laufen zu lassen beweist nur, dass er noch läuft; ein Blick auf die Stelle im ausgelieferten Code beweist, dass die Eigenschaft da ist."
    - "Eine rote Probe ist zuerst ein Verdacht gegen die Probe. Vier von fünf roten Proben lagen hier an der Formulierung: falsches Wort, falsche Datei, zu grobes Muster. Erst nachsehen, dann urteilen."
    - "Am Tag-Kopf prüft man in einem eigenen Worktree, nicht im Arbeitsbaum: der Arbeitsbaum trägt schon Dokumente, die nach dem Tag-Kopf entstanden sind."
key-files:
  created:
    - .planning/phases/47-findling-1-7-2/47-SECURITY.md
    - .planning/phases/47-findling-1-7-2/47-21-SUMMARY.md
  modified:
    - .planning/phases/47-findling-1-7-2/47-AUDIT.md
    - .planning/phases/47-findling-1-7-2/47-FREIGABEN.md
    - .planning/STATE.md
    - .planning/ROADMAP.md
decisions:
  - "47-21: secure-phase bestätigt (Owner 'Ja'). 46 von 46 Threats grün, threats_open 0, der Tag darf folgen."
  - "47-21: T-47-11 bleibt akzeptiert. Das Root-Jail-Skript verändert Zeilen von oc_group_folders, läuft aber nur in CI und Wegwerf-Instanz und nie aus App-Code; ohne diesen Aufbau gibt es keinen geteilten Storage mit mehreren Wurzeln und damit keinen Nachweis für #64."
  - "47-21: /gsd:secure-phase wurde nicht als Subagent gestartet, sondern die Prüfung von Hand gefahren und 47-SECURITY.md im Format von 46-SECURITY.md geschrieben. Begründung: die Belege entstehen hier aus Proben am Tag-Kopf, die ich selbst ausführen und im Zweifel berichtigen muss; das Ergebnis erfüllt dieselben must_haves."
metrics:
  threats: "46 geprüft, 46 grün, 0 offen; 1 akzeptiert (T-47-11); 6 registriert für nach dem Release"
  proben: "je ID eine eigene Probe am Tag-Kopf: Stellen im Code, Zählungen über 47-FREIGABEN.md, Diffs, Lauf-IDs"
  rote_proben: "5 im ersten Durchgang, davon 4 an der Formulierung der Probe und 1 am falschen Skript; kein Mangel an der Sache"
abweichungen:
  - "Der Plan nennt '/gsd:secure-phase 47 ausführen'. Die Prüfung lief stattdessen von Hand, weil jede Probe am Tag-Kopf eigene Ausführung und Nachbesserung verlangte. Die must_haves sind erfüllt, die automatisierte Prüfung des Plans meldet ok."
  - "Fünf Proben waren im ersten Durchgang rot und mussten berichtigt werden. Ihre Ursachen stehen im Nachtrag, damit das Ergebnis nicht glatter aussieht, als es zustande kam."
offen:
  - "Vier Commits sind lokal; der nächste Push braucht eine eigene Freigabe"
  - "47-22: Tag, Release, Store-Einreichung, Store-API-Beleg"
  - "T-47-47 bis T-47-52 nach dem Release nachzuprüfen"
---

# 47-21: secure-phase vor dem Tag

Der Tag darf folgen. Alle 46 Threat-IDs der Phase sind am Tag-Kopf nachgeprüft, keiner ist offen.

## Wie geprüft wurde

Der Tag-Kopf 4010cbe0 liegt in einem eigenen Worktree, nicht im Arbeitsbaum, denn der trägt schon die Dokumente, die nach ihm entstanden sind. Code-Belege kommen aus diesem Worktree, Prozessbelege aus den Dokumenten des Hauptbaums.

Jede Probe zielt auf die Eigenschaft selbst, nicht auf den Test, der sie herstellt. Für T-47-05, die SQL-Einschleusung, heißt das zum Beispiel: nicht den Taint-Lauf wiederholen, sondern nachsehen, womit der Code arbeitet. Das Ergebnis ist stärker als erwartet: der PHP-Pfad baut überhaupt kein SQL, er ruft Nextclouds `IFileAccess::getByAncestorInStorage` mit typisierten int. Im Container laufen alle Wurzellisten über `json_each(?)`, und die einzigen f-Strings im SQL setzen `PRAGMA busy_timeout` aus einer Modulkonstante.

## Fünf rote Proben, kein roter Befund

Im ersten Durchgang waren fünf Proben rot. Alle fünf lagen an der Probe:

- T-47-02: gesucht nach `file_id`, der Schnitt heißt dort `after` und `limit`.
- T-47-05: gesucht nach Parameterbindung im Controller, die Platzhalter liegen im Container.
- T-47-08: gesucht in `php.yml`, die Dialekt-Matrix steht in `integration.yml`.
- T-47-12: pauschal nach Pfadmustern gesucht; die Treffer sind Strukturangaben einer Wegwerf-Instanz und der Platzhalter `0.0.0.0:0`.
- T-47-25: im falschen Skript gesucht; die Saat zählt `upgrade_64_from_1_7_1.sh` mit `PLAN_TOMB=6` und `PLAN_STUCK=3` und bricht ab, wenn nicht alle neun Lösch-Aufträge ausgeführt wurden.

Sie stehen im Nachtrag mit ihrer Ursache, damit das Ergebnis nicht glatter wirkt, als es zustande kam.

## Was bewusst stehen bleibt

T-47-11, das Root-Jail-Skript. Es schreibt in `oc_group_folders`, und das ist der einzige Weg, auf dem ein geteilter Storage mit mehreren Wurzeln entsteht, also die Lage aus #64. Es wird nur aus der CI und aus einer lokalen Wegwerf-Instanz aufgerufen, nie aus App-Code, und seine erste Kommentarzeile warnt davor. Das Risiko bleibt akzeptiert.

## Self-Check: PASSED

- `47-SECURITY.md` mit `status: verified` und `threats_open: 0`: ok
- Jede ID T-47-01 bis T-47-46 genau einmal im Register: ok
- Nachtrag `## Threats vor dem Tag` in 47-AUDIT.md mit Probe und Ergebnis je ID: ok
- `status_47_21: passed` im Audit: ok
- T-47-47 bis T-47-52 als nach dem Release nachzuprüfen geführt: ok
- Zeile `Entscheid secure-phase 47-21: ... Entscheid: bestätigt`: ok
- STATE.md auf 21 von 23, ROADMAP 47-19 bis 47-21 abgehakt: ok
- Worktree des Tag-Kopfs wieder entfernt: ok
- Keine Gedankenstriche, Umlaute durchgehend, Zeilenenden erhalten: ok
