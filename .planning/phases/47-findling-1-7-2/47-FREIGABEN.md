# Freigaben Phase 47

Format je Zeile: `Freigabe <Gegenstand> 47-NN: <Owner-Zitat> (<JJJJ-MM-TT HH:MM>, <Kanal>) Entscheid: ja|nein` bzw. `Entscheid <Name> 47-NN: <Owner-Zitat> (<JJJJ-MM-TT HH:MM>, <Kanal>) Entscheid: <Wert>`. Zeiten in UTC. Eine Freigabe deckt genau ihren Gegenstand und verbraucht sich (B2 in 47-VORGABEN.md); sie wird unmittelbar vor genau dieser Ausführung gefragt und geschrieben, keine Sammelfreigaben.

Erste Runde: Owner-Entscheide aus 47-CONTEXT.md (47-01 Task 1). Die Entscheide tragen den Plan 47-00, weil sie vor dem ersten Plan gefallen sind.

Entscheid E-47-01 47-00: Owner-Entscheide nach 47-RESEARCH.md (2026-12-02, Claude-Code-Chat, festgehalten in 47-CONTEXT.md) Entscheid: lebende Zeilen mit passendem Etag werden nie neu extrahiert; von 1.7.1 fälschlich gelöschte Zeilen werden genau einmal gedrosselt neu extrahiert; der Upgrade-Test prüft eine obere Grenze (Zahl der gesäten Fehl-Löschungen), nicht 0
Entscheid E-47-02 47-00: Owner-Entscheide nach 47-RESEARCH.md (2026-12-02, Claude-Code-Chat, festgehalten in 47-CONTEXT.md) Entscheid: kein PHP-Repair-Schritt für offene Fehl-Lösch-Aufträge in oc_findling_queue
Entscheid E-47-03 47-00: Owner-Entscheide nach 47-RESEARCH.md (2026-12-02, Claude-Code-Chat, festgehalten in 47-CONTEXT.md) Entscheid: Dateien mit failed(repeatedly_stuck) einmal erneut anbieten, nur auf beim ersten Abgleich als geteilt erkannten Storages, mit Merker (nie zweimal), gedrosselt
Entscheid E-47-04 47-00: Owner-Entscheide nach 47-RESEARCH.md (2026-12-02, Claude-Code-Chat, festgehalten in 47-CONTEXT.md) Entscheid: Nenner der Abdeckung in 1.7.2 beheben, PHP-Migration mit root_id im Schlüssel, Aufrufer im StorageCrawlJob angepasst, mit Test (rot an 1.7.1, grün danach)
Entscheid E-47-05 47-00: Owner-Entscheide nach 47-RESEARCH.md (2026-12-02, Claude-Code-Chat, festgehalten in 47-CONTEXT.md) Entscheid: 24-h-Dauerlauf lokal mit Docker Desktop, seriell, mindestens 4 GiB frei vorher und während des Laufs, Schwellen vorab im Messbericht, Positivkontrolle mit 1.7.1 (kurzer Lauf zeigt die Schleife)
Entscheid E-47-08 47-00: Owner-Entscheide nach dem Plan-Check (2026-12-02, Claude-Code-Chat, festgehalten in 47-CONTEXT.md) Entscheid: Docker seriell, vorher mindestens 4 GiB frei messen, danach beenden, Ausführer meldet Start und Ende; eigene Owner-Freigabe nur für Start und Ende des 24-h-Dauerlaufs
Entscheid E-47-09 47-00: Owner-Entscheide nach dem Plan-Check (2026-12-02, Claude-Code-Chat, festgehalten in 47-CONTEXT.md) Entscheid: CHANGELOG 1.7.2 nennt #64 in EN/DE/FR, ohne closes/fixes/resolves-Wort
Entscheid E-47-10 47-00: Owner-Entscheide nach dem Plan-Check (2026-12-02, Claude-Code-Chat, festgehalten in 47-CONTEXT.md) Entscheid: neue Tabelle je (storage_id, root_id) zulässig; bis der erste Zähllauf eines Storage fertig ist, zeigt die Admin-Seite die bisherigen Zahlen; Tests: Nenner nach der Neuzählung gleich Summe der Mounts, Downgrade auf 1.7.1 zeigt weiter sinnvolle Zahlen
Entscheid E-47-11 47-00: Owner-Entscheide nach dem Plan-Check (2026-12-02, Claude-Code-Chat, festgehalten in 47-CONTEXT.md) Entscheid: bei unvollständiger Mount-Liste keine Lösch-Kandidaten nur für den betroffenen geteilten Storage; Einzel-Storages exakt wie 1.7.1; Storage-ID nicht lesbar: Verhalten wie 1.7.1; Test für den Dauerfall, Zähler blocked= in der Rundenzeile, Doku in docs/reconcile.md
Entscheid Freigabe-Granularität 47-00: Owner-Regel, bestätigt nach dem Plan-Check (2026-12-02, Claude-Code-Chat, festgehalten in 47-CONTEXT.md) Entscheid: jeder Push, Workflow-Dispatch, Rerun, Release-Edit, Tag, Store-Upload und Kommentar bekommt eine eigene Freigabezeile unmittelbar vor der Ausführung; keine Sammelfreigaben, kein "von Freigabe X gedeckt"
Offen: E-47-06 (Kommentar mit Testbuild in #64) und E-47-07 (Rückfrage an den Melder), je eigener Owner-Entscheid in 47-13.
Entscheid Bestandstests 47-02: A (Owner 02.12.2026) (2026-12-02 10:13, Claude-Code-Chat über den Koordinator) Entscheid: A, Task 2 von 47-02 passt die 7 Bestandstest-Dateien an (test_reconcile.py, test_reconcile_vanished.py, test_catchup.py, test_phase31_audit.py, test_backup_pause.py: root_id des Test-Mounts; test_store_vanished.py, test_phase40_audit.py: Lesungen der alten Tabelle auf reconcile_mounts, gleiche Zusicherung je Paar, drop_orphan_bookmarks mit Paaren), keine Aussage abgeschwächt, die 4 zusätzlichen Dateien im Verify
Entscheid Nachzug 47-03b: Tabellenliste, CI-Zählskripte, Deinstallationstest jetzt; Hash-Pins einmalig vor dem Push in 47-11 (Owner 02.12.2026)

Entscheid Ordnergrenze 47-08: Befund aus 47-06 (Ruhe-Tor an Mount-Grenze, restliche Mounts warten einen Zyklus) wird in 47-08 behoben, Marke "Zyklus begonnen" im Store, testgetrieben mit der Probe aus 47-06 (Owner 02.12.2026)
Entscheid Catchup-Digest 47-08: REOFFER_STUCK_MARK im Digest von test_catchup ausgenommen wie SWEEP_MARK, Dateizeilen bleiben byte-gleich (Owner 02.12.2026)

Entscheid E-47-12 47-00: Rückschnitt auf den Kern (2026-12-02, Claude-Code-Chat über den Koordinator, festgehalten in 47-RUECKSCHNITT.md) Entscheid: ScanStats je Mount (47-03, 47-03b) raus, als Issue; `_is_done_for_now` (47-06) und Zyklusmarke `reconcile_cycle_begun_at` (47-08) raus, Zyklusverhalten exakt wie 1.7.1 (nur über reconcile_mounts); ersetzt E-47-04, E-47-10 und "Entscheid Ordnergrenze 47-08"
Entscheid E-47-13 47-00: Zweitangebot bleibt (2026-12-02, Claude-Code-Chat über den Koordinator, festgehalten in 47-RUECKSCHNITT.md) Entscheid: Zweitangebot repeatedly_stuck bleibt (E-47-03), Befund V-RS-01 (`_close_reoffer` prüft `finished_at` statt `started_at`) wird per TDD behoben
Entscheid E-47-14 47-00: Umfang eingefroren (2026-12-02, Claude-Code-Chat über den Koordinator, festgehalten in 47-RUECKSCHNITT.md) Entscheid: nach dem Rückschnitt nur noch die Schritte aus 47-RUECKSCHNITT.md; neue Befunde nur als Issue, außer Rückschritt gegenüber 1.7.1 oder Security
Entscheid Reword 437b9766 47-11: kein Reword, "hotfix #64" ist kein GitHub-Schlüsselwort (2026-12-02 16:49, Claude-Code-Chat über den Koordinator) Entscheid: nein
Freigabe Push 47-11: Go, git -C C:/Users/Student/nextcloud-search push origin main, 73 Commits bis 22a2b868, kein Tag, kein Store (2026-12-02 16:49, Claude-Code-Chat über den Koordinator) Entscheid: ja

Freigabe Rerun 46928982430 47-11: ja, nur fehlgeschlagene Jobs, erst wenn GitHub Actions wieder operational ist (Owner 02.12.2026)
Freigabe Rerun 46928982875 47-11: ja, nur fehlgeschlagene Jobs, erst wenn GitHub Actions wieder operational ist (Owner 02.12.2026)
Entscheid Shared storage 64 47-11: Ursache zuerst lokal im Docker-Fenster mit vollem ExApp-Log belegen (Teil 47-14 lokal grün), dann Fix im Testaufbau testgetrieben mit neuer Push-Frage (Owner 02.12.2026)

Freigabe Push 47-11 Fix: ja, 5 Commits (e930acf6, 440fc0f9 und 3 Doku), erst wenn GitHub Actions wieder operational ist; die alten Reruns entfallen, der Push löst Integration und Resilience neu aus (Owner 02.12.2026)
Freigabe Dispatch shared-storage-loop 47-11: Go (2026-12-03 01:50, Claude-Code-Chat) Entscheid: ja
Entscheid Dispatch shared-storage-fixed 47-11: entfällt, Push 18632d39 löste den Workflow mit EXPECT=fixed aus, Lauf 46964435525 success alle vier Matrix-Jobs (2026-12-03, Claude-Code-Chat) Entscheid: entfällt
Freigabe Dispatch coverage-e2e 47-11: Go (2026-12-03 02:41, Claude-Code-Chat) Entscheid: ja
Freigabe Push main 47-12: Go (2026-12-03 03:42, Claude-Code-Chat) Entscheid: ja
Freigabe Push rc 47-12: Go (2026-12-03 03:43, Claude-Code-Chat) Entscheid: ja
Freigabe Dispatch docker-rc 47-12: Go (2026-12-03 04:30, Claude-Code-Chat) Entscheid: ja; docker.yml auf Ref rc/1.7.2-rc.1, baut :f40bb6d0... amd64+arm64, :dev zeigt vorübergehend auf diesen Build, Rücksetzen per späterem Dispatch auf main mit eigener Freigabe
Freigabe Push rc-infoxml 47-12: Go (2026-12-03 05:02, Claude-Code-Chat) Entscheid: ja; Commit 7bf92413 (image-tag f40bb6d0...) auf rc/1.7.2-rc.1, Branch-Gates werden erwartbar rot (Store-Wächter, dokumentiert)
Freigabe Dispatch release-rc 47-12: Go (2026-12-03 05:02, Claude-Code-Chat) Entscheid: ja; release.yml auf Ref rc/1.7.2-rc.1, create_release=false, Archiv nur als Artefakt
Freigabe Environment-Regel rc 47-12: Ok (2026-12-03 05:05, Claude-Code-Chat) Entscheid: ja; Branch-Regel rc/1.7.2-rc.1 vorübergehend im Environment release, Dispatch release.yml create_release=false, Regel danach sofort entfernen mit Beleg
Freigabe Dispatch rc-version-proof 47-12: Go (2026-12-03 05:54, Claude-Code-Chat) Entscheid: ja; rc_version=1.7.2-rc.1, rc_ref=rc/1.7.2-rc.1, archive_run_id=47039962926, image_sha=f40bb6d0614a6f6468b10291cee965751aa23f79, from_* leer
Freigabe Push main 47-12 Doku: Ok go (2026-12-03 06:17, Claude-Code-Chat) Entscheid: ja; 4 docs-Commits bis 8ca65560 plus diese Zeile
Freigabe Dispatch docker-main 47-12: Ok go (2026-12-03 06:17, Claude-Code-Chat) Entscheid: ja; docker.yml auf main, setzt :dev auf den main-Stand zurueck
Entscheid E-47-06 47-13: Ok (2026-12-03 06:39, Claude-Code-Chat; Entwurf wörtlich vorgelegt, Option a) Entscheid: ja, Ausnahme für genau diesen Kommentar
Entscheid E-47-07 47-13: Ok (2026-12-03 06:39, Claude-Code-Chat; Option a) Entscheid: ja, Rückfrage im selben Kommentar
Freigabe Kommentar 64 47-13: Ja posten (2026-12-03 10:03, Claude-Code-Chat) Entscheid: ja
Entscheid Schwellen 47-14: Ok go (2026-12-03 11:16, Claude-Code-Chat; Empfehlung Option a, Schwellen wie im Bericht-Kopf) Entscheid: a, unverändert übernommen
Entscheid Startfenster 47-14: Ok go (2026-12-03 11:16, Claude-Code-Chat; Sofortstart empfohlen, Maschine rund 30 bis 36 h fuer andere Docker-Arbeit gesperrt) Entscheid: Start jetzt
Freigabe Start 24-h-Dauerlauf 47-15: Ok go (2026-12-03 11:17, Claude-Code-Chat; Entscheide Schwellen a und Start jetzt unmittelbar davor) Entscheid: ja
Freigabe Ende 24-h-Dauerlauf 47-15: "Ja, Freigabe erteilt" (2026-12-04 19:06, Claude-Code-Session) Entscheid: ja
Freigabe Push main (Doku 47-13 bis 47-15): "Ja, pushen" (2026-12-04 19:16, Claude-Code-Session) Entscheid: ja
Entscheid Melder-Tor 47-16: "Go" (2026-12-09, Claude-Code-Session; Melder hverlin hat auf den Testbuild-Kommentar vom 03.12. bis 09.12. nicht geantwortet, sechs Tage, letzte Aeusserung 29.11. vor dem Testbuild; beide Wege vorgelegt) Entscheid: Owner-Freigabe
Freigabe Version 47-16: "Ja" (2026-12-09, Claude-Code-Session; Diff der drei Versionsstellen und FROM_TAGS vorgelegt) Entscheid: ja
Freigabe Storetext 47-16: "Ja" (2026-12-09, Claude-Code-Session; nur die sechs Doku-Links blob/v1.7.1 nach blob/v1.7.2, sonst byte-gleich zu v1.7.1) Entscheid: ja
Freigabe Changelog 47-17: "Wie vorgelegt" (2026-12-09, Claude-Code-Session; Entwurf in drei Sprachen vorgelegt, je vier Punkte, zwei zu #64 und zwei zum PDF-Fix) Entscheid: ja
Entscheid Tag-Datum 47-17: "2026-12-10" (2026-12-09, Claude-Code-Session; Überschrift [1.7.2] in allen drei Changelogs trägt dieses Datum) Entscheid: 2026-12-10
Freigabe README 47-17: "Beide Sätze nachziehen" (2026-12-09, Claude-Code-Session; Faktencheck fand keine falsche Aussage, READMEs bleiben unverändert, die zwei optionalen Doku-Lücken werden geschlossen) Entscheid: ja
Freigabe Push 47-18: "Ja" (2026-12-09, Claude-Code-Session; unmittelbar vor dem Push, sieben Commits vorgelegt, B11 geprüft, Audit-Nachtrag ohne offenen Befund) Entscheid: ja
Freigabe Dispatch shared-storage-64 47-18: "Ja" (2026-12-09, Claude-Code-Session; unmittelbar vor dem Dispatch, expect=fixed am Kopf 4010cbe0, weil der Push den Workflow wegen seines paths-Filters nicht ausgelöst hat) Entscheid: ja
Freigabe Rerun 48368177688 47-18: "Nur den roten Job erneut" (2026-12-09, Claude-Code-Session; unmittelbar vor dem Rerun, nur Job 148532782674 upgrade-from-1-7-1 stable33, Ursache SQLite-Sperre im Aufbau der Positivkontrolle am Code von 1.7.1) Entscheid: ja
Freigabe Dispatch coverage-e2e 47-18: "Ja" (2026-12-09, Claude-Code-Session; unmittelbar vor dem Dispatch, am Kopf 4010cbe0, sieben Matrix-Jobs) Entscheid: ja

Entscheid Befund B-47-19-01 47-19: "1.7.2 wie geplant, Behebung in 1.8.0" (2026-12-10, Claude-Code-Session; Ursache bis zum Quelltext geklärt, der Hook post_restore als Behebungsweg belegt, drei Wege vorgelegt) Entscheid: Behebung in 1.8.0
Abnahme Volltest 47-19: "Ja" (2026-12-10, Claude-Code-Session; gemeinsame Abnahme per Playwright auf der Dev-Instanz, FR-Admin-Seite bei 320 px hell und dunkel, Live-Probe P-DEL in T04, Live-Probe P-RIGHTS mit dem Nutzer ohne Recht auf T05, Befund B-47-19-01 zuvor geklärt) Entscheid: ja
Entscheid Tag-Datum 47-20: "Fall 1" (2026-12-10, Claude-Code-Session; Datum 2026-12-10 steht in allen drei Changelogs und ist der heutige Tag, Code-Diff a0fce075..HEAD und 4010cbe0..HEAD außerhalb .planning leer, rc-Branch nicht in der Historie, kein Tag v1.7.2) Entscheid: Fall 1, Tag-Kopf = ci_head 4010cbe0
Freigabe Push 47-20: "Go" (2026-12-10, Claude-Code-Session; unmittelbar vor dem Push, sechs Commits vorgelegt, alle nur unter .planning, Code-Diff gegen origin/main leer, B11 geprüft und leer) Entscheid: ja
Entscheid Dispatch python-gates 47-20: entfällt, Fall 1 (2026-12-10, Claude-Code-Session; der Tag-Kopf ist ci_head 4010cbe0, an dem die volle Suite bereits lief; es entsteht kein neuer Kopf, der zu prüfen wäre) Entscheid: entfällt
Freigabe Signatur 47-20: "Ja" (2026-12-10, Claude-Code-Session; unmittelbar vor dem Dispatch, release.yml mit create_release=false auf main 152cde97, dessen Code byte-gleich zum Tag-Kopf 4010cbe0 ist; nutzt die Release-Schlüssel, erzeugt kein Release und keinen Tag) Entscheid: ja
Entscheid secure-phase 47-21: "Ja" (2026-12-10, Claude-Code-Session; alle 46 IDs T-47-01 bis T-47-46 am Tag-Kopf 4010cbe0 nachgeprüft, 46 grün, threats_open 0, T-47-11 bleibt akzeptiert, T-47-47 bis T-47-52 nach dem Release nachzuprüfen) Entscheid: bestätigt
Freigabe Tag 47-22: "Ja, Claude führt aus" (2026-12-10, Claude-Code-Session; unmittelbar vor dem Tag, Vorprüfung mit elf grünen Punkten vorgelegt, Tag-Kopf 4010cbe0, Signatur-Probe grün, threats_open 0, kein Tag und kein Release v1.7.2) Entscheid: ja
Freigabe Store 47-22: "Hauptsache wir releasen" (2026-12-10, Claude-Code-Session; unmittelbar vor dem Dispatch, Reihenfolge vom Owner an Claude delegiert; Belege des Release-Laufs vorgelegt, alle acht Workflows am Tag success, beide Archive Verified OK, Release immutable, Image für amd64 und arm64) Entscheid: ja
Freigabe ReleaseEdit 47-22: "Ist nicht nötig" (2026-12-10, Claude-Code-Session; der Owner hat 1.7.2 im Store gesehen, die automatisch erzeugte Release-Notiz bleibt stehen) Entscheid: nein
Freigabe ReleaseEdit 47-22 (zweite Vorlage): "Go für Release Notiz" (2026-12-10, Claude-Code-Session; unmittelbar vor dem Edit, Wortlaut vorgelegt: CHANGELOG [1.7.2] englisch plus Full-Changelog-Zeile; ersetzt den vorigen Entscheid nein derselben Sitzung) Entscheid: ja
Freigabe Kommentar #64 47-22: "Ja" (2026-12-10, Claude-Code-Session; unmittelbar vor dem Posten, Wortlaut vorgelegt: 1.7.2 im Store, Testbuild überholt, Indexierung kann wieder laufen, Selbstheilung ohne Handgriff; danach Schließen als completed) Entscheid: ja
Freigabe Dispatch deploy-harp-release 47-22: "Ja" (2026-12-10, Claude-Code-Session; unmittelbar vor dem Dispatch, nach grünem Release-Lauf und Store-Einreichung; installiert beide Hälften aus dem Release-Archiv statt sie zu bauen) Entscheid: ja
Freigabe Rerun 48527230985 47-22: "Ja" (2026-12-10, Claude-Code-Session; unmittelbar vor dem Rerun, nur der rote Job deploy-harp stable33/8.2; Ursache DNS-Zeitüberschreitung auf dem Runner beim HEAD an ghcr.io, nicht ein fehlendes Image: drei Geschwisterjobs zogen dasselbe Image ohne Zugangsdaten) Entscheid: ja
Freigabe Push 47-22: "Ja" (2026-12-10, Claude-Code-Session; unmittelbar vor dem Push, 13 Commits vorgelegt, nur .planning und docs/store-listing.md, kein Code, B11 geprüft und leer) Entscheid: ja
Freigabe Kommentar 64-Release 47-23: entfällt, in 47-22 vorgezogen (2026-12-10, Claude-Code-Session; der Owner beauftragte das Schließen der erledigten Issues, der Abschlusskommentar wurde daraufhin unter eigener Zeile „Freigabe Kommentar #64 47-22“ gepostet und das Issue geschlossen) Entscheid: entfällt
Freigabe Push 47-23: "Ja" (2026-12-10, Claude-Code-Session; unmittelbar vor dem Push, Abschlussbelege der Phase: Nachtrag Release-Threats, Anforderungen auf Complete, ROADMAP, STATE, PROJECT, zwei Summaries; nur .planning, kein Code, B11 geprüft und leer) Entscheid: ja
