---
phase: 47-findling-1-7-2
plan: 13
subsystem: community/testbuild-handover
tags: [issue-64, reporter, testbuild, comment]
requires:
  - "47-12: Testbuild 1.7.2-rc.1 komplett (Branch 7bf92413, Image f40bb6d0..., Artefakt 47039962926, Proof 47045989208)"
provides:
  - "Kommentar in #64 mit dem Testbuild: https://github.com/street1983nk/nextcloud-search/issues/64#issuecomment-7374678014 (2026-12-03, wortgleich zum Freigabetext belegt)"
  - "E-47-06 ja (einmalige Ausnahme von der Regel Fix-Antworten erst nach Store-Release), E-47-07 ja (Rückfrage nach Zahlen: Index/Tombstones, offene Lösch-Aufträge, repeatedly_stuck, RSS-Verlauf)"
affects: [47-16]
tech-stack:
  added: []
  patterns:
    - "Kommentar nur über Entwurf in 47-ANTWORTEN.md, zwei Owner-Entscheide plus eigene Post-Freigabe, Wortgleichheit per gh api belegt"
key-files:
  created:
    - .planning/phases/47-findling-1-7-2/47-ANTWORTEN.md
    - .planning/phases/47-findling-1-7-2/47-13-SUMMARY.md
  modified:
    - .planning/phases/47-findling-1-7-2/47-FREIGABEN.md
decisions:
  - "47-13: Option a (Kommentar mit Rückfrage), Wortlaut unverändert zum vorgelegten Entwurf"
offen:
  - "Melder-Rückmeldung abwarten; das Melder-Tor liegt in 47-16"
---

# 47-13: Testbuild an den Melder

Der Melder von #64 hat den Testbuild 1.7.2-rc.1 mit Installationsweg (HaRP-Update über die raw info.xml, signiertes Companion-Archiv mit SHA-256), Erwartungsbild nach dem Update, Rückweg auf 1.7.1 und der Bitte um Vorher/Nachher-Zahlen bekommen. Beide Owner-Entscheide und die Post-Freigabe sind protokolliert, der gepostete Text ist wortgleich zum freigegebenen Entwurf belegt.
