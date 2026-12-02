# Phase 47: Rückschnitt auf den Kern (Owner-Entscheid 02.12.2026)

Anlass: Drift des Hotfix #64 (Produktcode +1.265/-165 statt Kern), Rückschritt V-47-11-01 im Audit 47-11. Bewertung (nur lesend) am Kopf ed6d884c. Danach ist der Umfang EINGEFROREN: neue Befunde nur noch als Issue, außer Rückschritt gegenüber 1.7.1 oder Security.

## Owner-Entscheide

- **E-47-12 Rückschnitt:** ScanStats je Mount (47-03, 47-03b) raus, als Issue. `_is_done_for_now` (aus 47-06) und Zyklusmarke `reconcile_cycle_begun_at` (47-08 Zusatz) raus; Zyklusverhalten exakt wie 1.7.1 (nur über reconcile_mounts). Ersetzt E-47-04, E-47-10 und "Entscheid Ordnergrenze 47-08".
- **E-47-13 Zweitangebot:** bleibt (E-47-03), Befund V-RS-01 wird per TDD behoben.
- **E-47-14 Umfang eingefroren** (siehe oben).

## Kern (bleibt)

47-01 roter Beweis; 47-02 reconcile_mounts, Wurzelfilter, Lesezeichen je Paar; 47-04/47-05 Testaufbau und Repro; 47-06 NUR: drop_orphan_bookmarks bei jeder vollständigen Liste (reconcile.py ~800-802), Zähler `unchanged`, Mount-Zeile "reconcile mount done ..."; 47-07 Gruppierung, Gegenprobe doc-keys, Sperre E-47-11, checked/blocked (zwingend, belegt); 47-08 Teil 1 Selbstheilung (Grabsteine, attempts) und Zweitangebot; 47-09 Gate und Prüfliste (anpassen); 47-10 Upgrade-Strecke (anpassen).

## Schritte (Reihenfolge)

0. Lokaler Sicherungs-Branch `backup/47-vor-rueckschnitt` auf ed6d884c (kein Push).
1. Entscheide E-47-12 bis E-47-14 in 47-FREIGABEN.md und 47-CONTEXT.md; IDX-14 (Zweitangebot bleibt, Heilung ohne Handgriff) und IDX-15 (ScanStats-Stelle #13 bewusst offen mit Issue) in REQUIREMENTS.md neu formulieren; ROADMAP-Kriterien entsprechend.
2. `git revert e6b941fe`, dann `git revert 65ae4d5a` (Zyklusmarke, Test Ordnergrenze).
3. TDD: zuerst Regressionstest aus der Stundenprobe (scratchpad/test_probe_47_11_hour.py, 47-11-probe-hour-v171.txt als Erwartung: Fortsetzung nach der Stunde überspringt nichts; Halt in Mount 5 -> walked 101 bis 110) rot am Kopf; dann `_is_done_for_now` gezielt entfernen (reconcile.py Aufruf ~893-894, Methode ~1077-1096, Docstring ~55-62, Kommentar ~818-819); `test_a_stop_in_mount_five_resumes_there_and_leaves_one_to_four_alone` auf 1.7.1-Verhalten umdrehen (1 bis 4 erneut ab 0, 5 ab Lesezeichen, nichts übersprungen).
4. V-RS-01 per TDD: `_close_reoffer` (reconcile.py ~1060-1075) prüft `started_at >= since` statt `finished_at`; roter Test: Runde 1 mit verworfenem Eintrag, Halt nach Seite 1 von Mount 1, Runde 2 darf nicht `done` setzen, hängende Datei auf Seite 1 muss angeboten werden (Probe scratchpad/rs_probe, rs-probe-reoffer-resume-m1.txt). Selfheal-Tests anpassen: `test_a_stop_in_mount_four_offers_no_file_twice` (Einmal-Zusicherung nur für die hängenden Dateien, Grabsteine dürfen wie in 1.7.1 wiederholt übergeben werden), `test_a_mark_fixed_in_the_middle_of_a_cycle...` (Mount 2 läuft in Runde 2 wieder).
5. Revert ScanStats in dieser Reihenfolge: 8eaf3e8c, cf7f024b, 2030b9bc, 21ef0bfd, 58ccc96f. Danach von Hand: Hunk 14c (Migration 1702) aus deploy-harp.yml entfernen, Kommentar-Hunk aus e297b15b behalten.
6. Gate test_storage_key_audit.py: ACCEPTED anpassen (whereMount, bandRows raus; Methoden der ScanStatsService-Fassung 1.7.1 neu aufnehmen mit Prüfliste #13 "mittel, bewusst offen, Issue"; genaue Liste per Gate-Lauf). Prüfliste #13, #24, #27, #28, #30 neu. docs/reconcile.md: Satz "fertiger Mount wird nicht erneut gelaufen", Absätze "Zyklus begonnen" und "Selbstheilung".
7. CI: upgrade_64_from_1_7_1.sh: phase_recount und judge_coverage raus; in judge_update migrated_1702, table_scan_mounts, stats_after_update, mount_rows_after_update, cov_* raus; Abbruchbedingung (~595-599) auf `SELECT COUNT(*) FROM reconcile_mounts WHERE after_file_id > 0` = 0; Heilphase neu: quiet_max hoch (kein Halt), Drossel-Zusicherung heal_quiet > 0 aus CI, Drosselung per Python-Test belegt; Zweitangebot-Erwartungen bleiben. test_shared_storage_steps.py Fixtures anpassen; shared-storage-64.yml Phase recount raus. Ungenutztes (drop_meta) entfernen, vulture grün.
8. Pläne 47-11 bis 47-23 neu zuschneiden (Bezüge auf entfernte Teile in 47-12, 47-14, 47-16, 47-18 und 47-11). Issue-Entwürfe (englisch) unter .planning/phases/47-findling-1-7-2/47-ISSUES-SPAETER.md: (1) coverage denominator per mount, (2) resume of interrupted cycle / stop at mount boundary, (3) measure doc-keys checks per round. Nicht auf GitHub anlegen ohne Owner-Freigabe.
9. Gates und Belege: ruff, format, pyright, vulture; betroffene pytest-Dateien seriell mit exit; PHPUnit und php_gates im Docker-Fenster (B4); Positivkontrollen; danach weiter mit 47-11 (Pin-Nachzug, Audit neu am neuen Kopf, Push-Frage).

## Erwarteter Umfang danach

Produktcode etwa +620 Zeilen (mit Zweitangebot), PHP 0; Tests etwa 3.400 bis 3.650; CI/Skripte etwa 2.050.
