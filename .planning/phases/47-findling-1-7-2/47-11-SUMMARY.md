---
phase: 47-findling-1-7-2
plan: 11
subsystem: ci/audit/release-pipeline
tags: [issue-64, audit, ci, shared-storage-64, coverage-e2e, positive-control]
requires:
  - "47-02 bis 47-10: Kandidatencode 1.7.2 nach Rückschnitt (E-47-12 bis E-47-14)"
provides:
  - "Audit des 1.7.2-Deltas ohne offenen Befund (47-AUDIT.md, audited_head c319ac70)"
  - "Push origin/main 0c011717 bis 22a2b868 plus Testaufbau-Fixe bis 18632d39 (alle Freigaben in 47-FREIGABEN.md)"
  - "CI-Nachweis PRUEF-07/B8: shared-storage-64 an v1.7.1 mit expect=loop rot-im-Sinne-des-Nachweises (Lauf 47014896710, je Matrix-Eintrag 30 fremde Lösch-Aufträge und 30 Tombstones, K11 = 0), am Kandidaten EXPECT=fixed grün (Lauf 46964435525, 0/0 nach Upgrade)"
  - "coverage-e2e am Kopf grün (Lauf 47021723552, 7 Matrix-Jobs)"
  - "ci_head: 18632d39463b10dcf1627c0a38a8d52fb9da817b, status_47_11: passed"
affects: [47-12, 47-13]
tech-stack:
  added: []
  patterns:
    - "Positivkontrolle als eigener Dispatch-Eingang (findling_ref + expect) statt eigenem Workflow"
    - "Backend-Neustarts brauchen keinen Disable/Enable-Toggle: Selbstbewaffnung über armed.marker; Toggle nur beim Erststart, sonst öffnet er ein 412-Fenster"
    - "stable33/34 brauchen shipped Apps (viewer) im Git-Checkout, stable35 überspringt sie über den git-Channel-Guard"
key-files:
  created:
    - .github/workflows/shared-storage-64.yml
    - scripts/ci/shared_storage_64.sh
    - scripts/ci/upgrade_64_from_1_7_1.sh
    - backend/tests/test_shared_storage_steps.py
    - .planning/debug/ss64-ci-round-and-catchup.md
  modified:
    - .github/actions/setup-test-nc/action.yml
    - .planning/phases/47-findling-1-7-2/47-AUDIT.md
    - .planning/phases/47-findling-1-7-2/47-FREIGABEN.md
decisions:
  - "47-11: GitHub-Actions-major_outage abgewartet statt blind rerun; Reruns der ersten roten Läufe entfielen, der Fix-Push löste die Workflows neu aus"
  - "47-11: Ursache der roten stable33-Jobs lokal belegt, dann testgetrieben im Testaufbau behoben (viewer-Checkout; Toggle nur ohne armed.marker); je Push eigene Owner-Freigabe"
  - "47-11: Task 4 (Dispatch expect=fixed) entfällt, der Push-Lauf 46964435525 erbrachte den Nachweis"
  - "47-11: Abweichung dokumentiert: Diff audited_head..ci_head außerhalb .planning nicht leer, aber nur Testaufbau und Tests; Produktcode byte-gleich"
metrics:
  ci-runs: "46949839221 (rot nur stable33), 46964435525 (grün komplett), 47014896710 (Positivkontrolle grün), 47021723552 (coverage-e2e grün)"
secondary-findings:
  - "AppAPI-412 'ExApp disabled' ist Instanzzustand, wird in backend/src/findling/nc/client.py (_OUTAGE_STATUS ohne 412) als dauerhaftes failed(gateway_error) ohne Requeue behandelt; Issue-Kandidat nach 1.7.2, nicht in diesem Hotfix (E-47-14)"
---

# 47-11: Audit, Push und CI-Nachweis des 1.7.2-Kandidaten

Audit des Deltas ohne offenen Befund, Push nach Owner-Freigabe, drei CI-Hürden genommen: der neue Workflow shared-storage-64 weist den Fehler aus #64 am alten Stand v1.7.1 nach (Positivkontrolle, 30 fremde Lösch-Aufträge je Matrix-Eintrag) und läuft am Kandidaten grün (0 Fehl-Löschungen, Kontrolle K11 sauber); coverage-e2e ist am selben Kopf grün. Unterwegs zwei Testaufbau-Fehler auf stable33 belegt und behoben (fehlende shipped App viewer im Checkout; Disable/Enable-Toggle nach Backend-Neustart öffnet ein 412-Fenster, jetzt nur noch beim Erststart). Kandidat für den Testbuild steht: ci_head 18632d39, status passed.
