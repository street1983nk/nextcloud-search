---
status: resolved
trigger: "CI-Lauf 46928982399 shared-storage-64.yml: round1 ohne 'reconcile round walked' (exit 5) und upgrade-from-1-7-1 catch-up nicht in 900 s (exit 11)"
created: 2026-12-02T18:30:00+01:00
updated: 2026-12-10T12:30:00+01:00
---

## Current Focus

reasoning_checkpoint:
  hypothesis: "H1: one_round erkennt die Runde nie, weil grep -q nach dem Treffer schließt, tail weiter schreibt und pipefail den Bruch als Fehlschlag liest. H2: ctl_statedb liest state.db nie, weil sudo -u #1000 das private /home/runner nicht durchlaufen kann."
  confirming_evidence:
    - "CI: Broken pipe von tail in jedem 5-s-Takt nur in Phase reconcile; Produkt-Log des Upgrade-Jobs meldet catch-up fertig"
    - "Linux-Nachbau und Git-Bash: beide Fehler reproduziert, nach Fix grün"
  falsification_test: "Nach dem Fix weiter Timeout in round1 bzw. catch-up im Nachbau oder lokalen Lauf"
  fix_rationale: "grep -c liest das ganze Log, kein vorzeitiges Schließen; root kann jeden Pfad öffnen, Journale gehen an den Eigentümer zurück"
  blind_spots: "Rechte von /home/runner auf dem echten Runner nur über runner-images#6106 und den useradd-Standard belegt, nicht im Lauf selbst gemessen; ob nach round1 weitere Phasen (evaluate, realchange, upgrade sow/heal) in CI grün werden, zeigt erst der nächste Lauf"
status: Fix angewandt, Gates grün, lokaler Lauf am Kopf EXPECT=fixed läuft (fixed-run-1.txt)
next_action: keine, Session resolved am 10.12.2026 (CI-Nachweis siehe Resolution)

## Symptoms

expected: round1 erkennt die Runde, Upgrade-Aufbau an v1.7.1 erreicht catch-up done
actual: round1 1200 s ohne Erkennung (exit 5); upgrade: catch-up nicht in 900 s (exit 11)
errors: "round1: no 'reconcile round walked' within 1200 s"; "the catch-up of 1.5 did not finish within 900 s"; alle 5 s "tail: write error: Broken pipe"
reproduction: CI-Lauf 46928982399
started: erster CI-Lauf des neuen Workflows

## Eliminated

## Evidence

- timestamp: 2026-12-02T18:30
  checked: Joblog stable35, Phase reconcile
  found: ab 16:57:28 (0,3 s nach "backend up (reconcile)") in jedem 5-s-Takt "tail: write error: Broken pipe", später zusätzlich "tr: write error"; in Phase upload keine solche Zeile
  implication: tail schreibt in eine geschlossene Pipe; grep -q schließt nur nach einem Treffer, also stand die Rundenzeile im Log
- timestamp: 2026-12-02T18:30
  checked: backend/src/findling/worker/reconcile.py:120, 838, 1677-1690
  found: Rundenzeile "reconcile round walked, mounts=..." gibt es am Kopf weiterhin
  implication: Hypothese "Logzeile nach dem Rückschnitt anders" verworfen

- timestamp: 2026-12-02T18:45
  checked: Minimalreproduktion scratchpad/ss64dbg/repro.sh (Git-Bash), Log mit Rundenzeile zuerst und 1,2 MB danach
  found: 20 von 20 Prüfungen verfehlt, mit und ohne ignoriertes SIGPIPE; dieselben Meldungen wie in CI ("tail: error writing 'standard output': Broken pipe", "tr: write error"); kleines Log 20 von 20 erkannt
  implication: H1 bestätigt; abhängig von der Menge nach der Marke (47-05-Log: 60 500 Byte nach der Marke noch erkannt)
- timestamp: 2026-12-02T18:50
  checked: volles Log des Jobs upgrade-from-1-7-1 (stable35), Schritt "Everything the failure had to say" (gh run view --job 143631864550 --log)
  found: Container 1.7.1 schreibt "the catch-up cycle after the upgrade is complete", "reconcile round walked, mounts=14 ..." und "the catch-up cycle has run, the reconcile stays switched off"
  implication: Produkt hat den catch-up beendet; das Skript hat die Marke recheck_1_5_0=done nicht gelesen (Schlüssel in v1.7.1 repo.py:202-204 gleich)
- timestamp: 2026-12-02T18:55
  checked: upgrade_64_from_1_7_1.sh ctl_statedb (Z. 157-169), Image-Benutzer v1.7.1 backend/Dockerfile:483 (uid 1000), actions/runner-images#6106 (Maintainer: private Home-Verzeichnisse seit Ubuntu 22.04, `sudo -u` eines anderen Benutzers kommt nicht unter /home/runner, Workaround chmod o+rx ~)
  found: state.db liegt unter RUNNER_TEMP=/home/runner/work/_temp/findling-data und gehört uid 1000; ctl_statedb ruft `sudo -n -u "#1000" sqlite3`, Fehler gehen im Warte-Loop nach /dev/null (`2> /dev/null || true`)
  implication: H2 (Kandidat): sqlite3 als uid 1000 kann den Pfad nicht durchlaufen, statedb liefert nie "done"; lokal im ubuntu:24.04-Nachbau zu belegen

- timestamp: 2026-12-02T18:33
  checked: Linux-Nachbau ubuntu:24.04 (scratchpad/a11dbg-docker/nachbau-vor-fix.txt), Skripte am HEAD-Stand
  found: useradd -m legt /home/runner mit 0750 an (HOME_MODE 0750); `sudo -n -u '#1000' sqlite3` und `ctl statedb` enden mit "unable to open database file" rc=1; mit 0755 "done"; one_round mit 30 000 Sampler-Zeilen: "round1: no 'reconcile round walked' within 8 s" rc=2
  implication: H1 und H2 unter Linux bestätigt
- timestamp: 2026-12-02T18:35
  checked: derselbe Nachbau nach dem Fix (nachbau-nach-fix.txt, nachbau-write.txt)
  found: ctl statedb liefert bei 0750 "done" rc=0; one_round "round1: walked, 1 walked round line(s)" rc=0; UPDATE über ctl statedb bei gestopptem Backend rc=0, keine Restdateien, state.db bleibt uid 1000
  implication: Fix wirkt, Container behält Schreibrecht

## Resolution

root_cause: Zwei Fehler im Testaufbau, keiner im Produkt. (1) scripts/ci/shared_storage_64.sh one_round (alt Z. 484): `log_since | grep -q 'reconcile round walked'` unter `set -o pipefail`; grep -q schließt nach dem Treffer, tail schreibt die Sampler-Zeilen dahinter in die geschlossene Pipe, die Pipeline gilt als fehlgeschlagen, die Runde wird nie erkannt (CI exit 5). (2) scripts/ci/upgrade_64_from_1_7_1.sh ctl_statedb (alt Z. 157-169): `sudo -n -u "#1000" sqlite3` auf state.db unter /home/runner/work/_temp; uid 1000 kommt durch das private Home (0750) nicht durch, jeder Lesezugriff scheitert still (`2> /dev/null || true` im Warte-Loop); der catch-up von 1.7.1 war laut Container-Log fertig (CI exit 11).
fix: e930acf6 grep -c statt grep -q in one_round, Diagnoseschritt beider Jobs zeigt das ganze Backend-Log ohne GET /diagnose; 440fc0f9 ctl_statedb liest und schreibt als root, Journal-Restdateien per chown --reference an den Eigentümer.
verification: Schritt-Tests rot vor Fix (a11-dbg-pytest-red.txt exit=1), grün danach (a11-dbg-pytest-green.txt exit=0; betroffene Testdateien 181 passed, 7 skipped); Linux-Nachbau ubuntu:24.04 vor und nach Fix; lokaler Lauf am Kopf EXPECT=fixed, alle sechs Phasen grün (a11dbg-docker/fixed-run-1.txt exit=0); Gates grün. CI-Nachweis erbracht: Lauf 46964435525 (Push mit dem Fix, 02.12.) grün, Dispatch 47014896710 (03.12.) grün, Dispatch 48368177688 (09.12.) grün; damit auch der 1.7.2-Zyklus (47-15 Dauerlauf, 47-18 CI am Release-Kopf) auf dem gefixten Aufbau.
files_changed: [scripts/ci/shared_storage_64.sh, scripts/ci/upgrade_64_from_1_7_1.sh, .github/workflows/shared-storage-64.yml, backend/tests/test_shared_storage_steps.py]
