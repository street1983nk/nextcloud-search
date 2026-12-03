---
phase: 47-findling-1-7-2
plan: 12
subsystem: release-pipeline/testbuild
tags: [issue-64, testbuild, rc, release-rehearsal, rc-version-proof]
requires:
  - "47-11: ci_head 18632d39, status passed, Positivkontrolle an v1.7.1"
provides:
  - "Testbuild 1.7.2-rc.1 komplett: Branch rc/1.7.2-rc.1 (Kopf 7bf92413, nie mergen), unveränderliches Image ghcr.io/street1983nk/findling_backend:f40bb6d0... (Index sha256:e6bfa100..., amd64+arm64), signiertes Companion-Archiv als Artefakt store-release von Lauf 47039962926 (findling.tar.gz SHA-256 155419ac..., läuft ab 2027-01-02)"
  - "rc-version-proof 47045989208 grün: Companion 1.7.1 -> 1.7.2-rc.1 auf stable33/34 ohne neue Migration (E-47-12), HaRP-Weg landet bei 1.7.2-rc.1 ohne --force-update, Versionsordnung 1.7.2 > 1.7.2-rc.1 > 1.7.1 auf Server und AppAPI"
  - "47-TESTBUILD.md: alle Belege plus fertige englische Melder-Anleitung (Kommentar in #64 erst in 47-13, E-47-06)"
affects: [47-13]
tech-stack:
  added: []
  patterns:
    - "Image für einen Nicht-main-Ref per workflow_dispatch von docker.yml (Trigger decken nur main und v-Tags); :dev wandert dabei mit und wird per Dispatch auf main zurückgesetzt"
    - "Environment release lässt nur main und v* zu: für einen rc-Lauf exakte Branch-Regel anlegen und sofort nach dem Lauf entfernen, mit Beleg"
    - "Store-Release-Wächter (nur X.Y.Z) sind auf einem rc-Branch erwartbar rot und bleiben unverändert"
key-files:
  created:
    - testbuild/1.7.2-rc.1/info.xml
    - .planning/phases/47-findling-1-7-2/47-TESTBUILD.md
  modified:
    - scripts/ci/rc_version_proof.sh
    - .planning/phases/47-findling-1-7-2/47-FREIGABEN.md
decisions:
  - "47-12: rc-Branch von ci_head statt audited_head (Produktcode byte-gleich belegt, Testaufbau-Delta aus freigegebenem 47-11-Push)"
  - "47-12: Branch-Gates auf rc bleiben rot (Store-Wächter), kein Wächter wird angefasst (E-47-14); maßgeblich ist rc-version-proof"
  - "47-12: Environment-Regel rc/1.7.2-rc.1 nur für den einen release-Dispatch, angelegt und entfernt mit Owner-Freigabe (Beleg in 47-TESTBUILD.md)"
metrics:
  ci-runs: "47035768278 (Image, grün), 47039693460 (release abgewiesen, Environment), 47039962926 (release-Probe, grün), 47045989208 (rc-version-proof, grün)"
offen:
  - ":dev zeigt auf den rc-Build; Rücksetzen per docker.yml-Dispatch auf main, eigene Freigabe"
  - "Doku-Commits (TESTBUILD, SUMMARY, Freigaben) lokal; Push main mit eigener Freigabe"
---

# 47-12: Testbuild 1.7.2-rc.1

Der Testbuild für den Melder von #64 steht vollständig: rc-Branch 7bf92413 (Produktcode byte-gleich zum Audit), unveränderliches Zwei-Architekturen-Image, signiertes Companion-Archiv als CI-Artefakt ohne öffentliches Release, und der rc-version-proof belegt auf stable33/34 den Update-Weg 1.7.1 -> 1.7.2-rc.1 ohne neue Migration sowie die Versionsordnung, mit der der spätere Store-Release 1.7.2 den Testbuild regulär überschreibt. Zwei Schutzmechaniken griffen unterwegs korrekt (docker.yml-Trigger, Environment release) und wurden je mit eigener Owner-Freigabe über den Dispatch-Weg bzw. eine temporäre, sofort wieder entfernte Branch-Regel umgangen.
