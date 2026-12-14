---
phase: 47
slug: findling-1-7-2
status: verified
threats_open: 0
asvs_level: 1
created: 2026-12-10
---

# Phase 47: Security

> Sicherheitsvertrag der Phase: Threat-Register, akzeptierte Risiken und Audit-Trail.
> Register aus den `<threat_model>`-Blöcken von 47-01 bis 47-21 (register_authored_at_plan_time: true), jede ID genau einmal.
> Geprüfter Stand: Tag-Kopf K = 4010cbe07743ade7c91631e120915922c64eaf63 (47-ABNAHME.md), audited_head a0fce075 codegleich zu K, origin/main 152cde97 außerhalb .planning ebenfalls codegleich. Belege je ID in 47-AUDIT.md `## Threats vor dem Tag`. Alle Proben in einem Worktree auf K, nie über `git show v1.7.2`; einen Tag v1.7.2 gibt es nicht.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Nextcloud -> Container (Mount- und Dateilisten) | neue Route je (storage_id, root_id) | Storage- und Wurzel-IDs, Datei-IDs |
| Container -> Index (Lösch-Aufträge) | Grabsteine und Selbstheilung | Dokumente anderer Team Folders |
| Nutzer -> Suchergebnis | Rechte-Durchgriff je Team Folder | fremde Dateiinhalte |
| Dateiname -> Oberfläche | Markup in Namen | XSS |
| CI-Runner -> apt und Docker | Testaufbau mit root-Jail | Wirkung auf echte Instanzen |
| Executor -> Owner-Entscheide | Push, Dispatch, Signatur, Release-Texte, Kommentare | Entscheidungshoheit |
| CI-Runner -> Signaturschlüssel | Environment release | Schlüssel |
| Messbericht -> Bewertung | Schwellen vor dem Lauf | Aussagekraft der Messung |
| Tag-Kandidat | ein offener Threat am Kandidaten ginge mit dem Tag in den Store | alles oben |

---

## Threat Register

Beleg-Konvention: Datei und Zeile am Tag-Kopf K, Zählungen über 47-FREIGABEN.md, Lauf-IDs per `gh run view --json conclusion,headSha` am 2026-12-10 gegengeprüft (48360957477, 48360956801, 48360956872, 48360957697, 48360956979, 48360956986, 48360956893, 48360956865, 48360956862, 48368177688, 48425783335 je success auf K; 48508539380 Signatur-Probe success auf 152cde97). Einzelheiten je ID in 47-AUDIT.md `## Threats vor dem Tag`.

| Threat ID | Category | Component | Disposition | Mitigation | Status |
|-----------|----------|-----------|-------------|------------|--------|
| T-47-01 | Repudiation | Rot-Nachweis an v1.7.1 | mitigate | Lauf an v1.7.1 mit Exit-Code, Positivkontrolle | verified |
| T-47-02 | Tampering | Seitensemantik der Dateiliste | mitigate | Schnitt je (storage, root) nach file_id wie in Nextclouds FileAccess | verified |
| T-47-03 | Tampering | Migration verliert Lesezeichen | mitigate | additive Tabelle, alte unberührt | verified |
| T-47-04 | Denial of Service | Downgrade auf 1.7.1 | mitigate | wörtlicher v1.7.1-Upsert bleibt möglich | verified |
| T-47-05 | Tampering | SQL-Einschleusung über Wurzelliste | mitigate | nur Platzhalter, Wurzeln als JSON aus geprüften int, json_each | verified |
| T-47-06 | Denial of Service | Migration nennt eine App-Klasse (#51) | mitigate | nur Literale | verified |
| T-47-07 | Tampering | Zähler bei überlappenden Mounts | mitigate | Rückfall auf die alte Zeile bis alle Mounts fertig (E-47-10) | verified |
| T-47-08 | Denial of Service | Schlüsselumbau auf einem Dialekt | mitigate | additive Tabelle, CI-Matrix | verified |
| T-47-09 | Elevation of Privilege | shared-storage-64.yml | mitigate | contents: read, Actions per SHA, keine Secrets | verified |
| T-47-10 | Repudiation | Test grün ohne geteilten Storage | mitigate | Wächter bricht rot ab | verified |
| T-47-11 | Tampering | Root-Jail-Skript erreicht eine echte Instanz | accept | nur CI und Wegwerf-Instanz, Kopf warnt | accepted, verified |
| T-47-12 | Information Disclosure | 47-REPRO.md | mitigate | nur Zahlen und Ordnerkürzel | verified |
| T-47-13 | Denial of Service | Docker verdrängt RAM | mitigate | B4: freier Speicher vor dem Start, ein Stapel, danach beendet | verified |
| T-47-14 | Information Disclosure | neue Mount-Logzeile | mitigate | nur Zähler, Storage- und Wurzel-ID | verified |
| T-47-15 | Denial of Service | verwaistes Lesezeichen macht jeden Tick fällig | mitigate | Fälligkeit nur über reconcile_mounts | verified |
| T-47-16 | Tampering | Lösch-Auftrag aus unvollständiger Antwort | mitigate | nur absent löscht | verified |
| T-47-17 | Tampering | geteilter Storage wirkt wegen discarded wie ein einzelner | mitigate | nur der betroffene Storage, Zähler blocked= | verified |
| T-47-18 | Information Disclosure | doc-keys oder Datei-IDs im Log | mitigate | B6, nur Zähler | verified |
| T-47-19 | Repudiation | eventlose Löschung bei Freigabe-Wurzel | mitigate | nicht gelistete Wurzeln bleiben Kandidaten | verified |
| T-47-20 | Denial of Service | Zweitangebot wird zur Dauerlast | mitigate | Merker je Datei, nur geteilte Storages | verified |
| T-47-21 | Tampering | Datei endet als given_up durch attempts | mitigate | kein give_up aus attempts | verified |
| T-47-22 | Denial of Service | Selbstheilung ungedrosselt | mitigate | nur normaler Walk mit Ruhe-Tor | verified |
| T-47-23 | Tampering | ungeprüfte storage_id-Stelle | mitigate | Gate mit Positivliste und Positivkontrolle | verified |
| T-47-24 | Tampering | Release-Assets manipuliert | mitigate | gleicher Weg wie upgrade_from_release_assets.sh | verified |
| T-47-25 | Repudiation | Upgrade-Test grün ohne gesäten Zustand | mitigate | gezählte Saat, Abbruch bei Fehlmenge | verified |
| T-47-26 | Repudiation | Push oder Dispatch ohne Owner | mitigate | Freigabezeilen B2 | verified |
| T-47-27 | Tampering | Kandidat ändert sich nach dem Audit | mitigate | audited_head/ci_head-Regel | verified |
| T-47-28 | Tampering | Testbuild-Artefakte | mitigate | signiertes Archiv, Image per Digest | verified |
| T-47-29 | Tampering | rc-Branch gelangt nach main | mitigate | Branch nie mergen | verified |
| T-47-30 | Denial of Service | Testbuild blockiert späteres Store-Update | mitigate | rc-version-proof | verified |
| T-47-31 | Information Disclosure | Kommentar verrät Interna oder Pfade | mitigate | Entwurf ohne Pfade, Owner-Freigabe | verified |
| T-47-32 | Repudiation | Kommentar ohne Owner | mitigate | Freigabezeile je Kommentar | verified |
| T-47-33 | Repudiation | Schwellen nachträglich angepasst | mitigate | Berichtskopf vor dem Lauf committet | verified |
| T-47-34 | Information Disclosure | Rohdaten enthalten Pfade | mitigate | Sampler filtern auf Zähler-Zeilen | verified |
| T-47-35 | Denial of Service | Host läuft während des Laufs voll | mitigate | stündliche Speicherprüfung, Abbruch unter 2 GiB | verified |
| T-47-36 | Repudiation | Ergebnis gegen geänderte Schwellen bewertet | mitigate | soak_digest liest den Bericht unverändert | verified |
| T-47-37 | Tampering | Versionen laufen auseinander | mitigate | Lockstep-Test, alle drei Stellen | verified |
| T-47-38 | Tampering | ungeplante Migration im Hotfix | mitigate | Migrationsliste gegen die eine erwartete Stelle | verified |
| T-47-39 | Repudiation | Release-Text oder Melder-Tor ohne Owner | mitigate | getrennte Freigabezeilen je Text | verified |
| T-47-40 | Repudiation | Push ohne Owner | mitigate | Freigabezeile je Push | verified |
| T-47-41 | Tampering | Upgrade-Migration bricht auf einem Dialekt | mitigate | Logbeleg am 1.7.2-Kopf | verified |
| T-47-42 | Information Disclosure | Treffer aus Team Folder ohne Gruppenrecht | mitigate | P-RIGHTS je Sprache und live mit dem Owner | verified |
| T-47-43 | Tampering | Markup im Dateinamen | mitigate | P-XSS, Konsole leer | verified |
| T-47-44 | Tampering | Tag auf ungeprüftem Kopf | mitigate | Tag-Kopf = CI-geprüfter Kopf | verified |
| T-47-45 | Tampering | rc-Branch gelangt in den Release | mitigate | merge-base-Prüfung | verified |
| T-47-46 | Elevation of Privilege | Schlüsselnutzung ohne Owner | mitigate | eigene Signatur-Freigabe | verified |

Akzeptiertes Risiko: T-47-11. Das Root-Jail-Skript verändert Zeilen von `oc_group_folders`. Es wird nur in der CI und in einer lokalen Wegwerf-Instanz aufgerufen, nie aus App-Code, und sein Kopf warnt in der ersten Zeile. Das Risiko bleibt bewusst stehen, weil der Nachweis von #64 einen geteilten Storage mit mehreren Wurzeln braucht, den Nextcloud anders nicht herstellt.

---

## Nach dem Release nachzuprüfen

Diese sechs IDs betreffen Schritte, die zum Zeitpunkt dieser Prüfung noch nicht stattgefunden haben. Sie sind hier registriert und werden in 47-22 und 47-23 belegt.

| Threat ID | Category | Component | Nachprüfung |
|-----------|----------|-----------|-------------|
| T-47-47 | Tampering | Tag auf falschem Kopf | Nachprüfung in 47-23 gegen 47-ABNAHME.md |
| T-47-48 | Tampering | Release-Archiv ohne Signatur oder zu groß | Release-Lauf in 47-22, Nachprüfung 47-23 |
| T-47-49 | Tampering | Image ohne arm64 oder falscher Digest | imagetools inspect in 47-22 |
| T-47-50 | Repudiation | Store-Einreichung ohne Freigabe oder falsche Version | Freigabe Store und Store-API-Beleg in 47-22 |
| T-47-51 | Repudiation | Kommentar nach dem Release ohne Freigabe | Freigabe je Kommentar in 47-23 |
| T-47-52 | Information Disclosure | Testbuild-Artefakte wirken wie aktuelle Version | Hinweis im Abschlusskommentar, Artefakt-Ablauf in 47-TESTBUILD.md |

---

## Audit-Trail

- 2026-12-10, Plan 47-21: alle 46 IDs am Tag-Kopf nachgeprüft, 46 grün, `threats_open: 0`. Vier Proben des ersten Durchgangs waren an ihrer eigenen Formulierung rot und wurden berichtigt; keine davon deckte einen Mangel auf. Die Einzelbelege stehen in 47-AUDIT.md `## Threats vor dem Tag`.
- Offene Befunde der Phase an Findling selbst: keine. B-47-19-01 ist geklärt und per Owner-Entscheid auf 1.8.0 gelegt, B-47-19-02 stammt aus Nextclouds text-App.

## Nachtrag Release-Threats

Stand 2026-12-10, Plan 47-23. Die sechs IDs, die beim Stand von 47-21 noch nicht prüfbar waren, sind jetzt geschlossen. Jede Probe wurde eigens gefahren, nicht aus der Belegkette von 47-22 abgeschrieben.

| Threat | Probe nach dem Release | Ergebnis |
|---|---|---|
| T-47-47 | `git rev-list -n 1 v1.7.2` gegen die Zeile `Tag-Kopf:` in 47-ABNAHME.md | beide `4010cbe07743ade7c91631e120915922c64eaf63`, gleich |
| T-47-48 | `gh release view v1.7.2 --json isImmutable,assets` | `immutable=true`; `findling.tar.gz` 812 400 B und `findling_backend.tar.gz` 53 892 B, beide unter 20 971 520; zu jedem Archiv liegt eine `.sig` von 684 B im Release |
| T-47-49 | Manifest des Images frisch abgefragt | `linux/amd64` sha256:51c75df7..., `linux/arm64` sha256:1934ce9d...; beide Architekturen vorhanden, Digests gleich denen der Belegkette |
| T-47-50 | eine Store-Abfrage um 11:35:34Z (B9) | `api/v1/apps.json` nennt für `findling` 1.7.2, `api/v1/appapi_apps.json` für `findling_backend` 1.7.2 |
| T-47-51 | Kommentarliste von #64 gegen die Freigabezeilen | drei eigene Kommentare: 2026-12-03 10:03 zur Zeile `Freigabe Kommentar 64 47-13` (Zeitstempel deckungsgleich), 2026-12-10 10:34 zur Zeile `Freigabe Kommentar #64 47-22`. Der dritte vom 2026-11-29 19:46 liegt vor dem Beginn dieses Protokolls (erster Commit 2026-12-02, `9696267a`), also außerhalb des Geltungsbereichs der Vorgaben |
| T-47-52 | Abschlusskommentar und Ablauf des Testbuild-Artefakts | Der Kommentar vom 10.12. nennt den Testbuild ausdrücklich als überholt und verweist auf den Store. Das Artefakt `store-release` des Testbuilds (id 15688038462, Lauf 47039962926) läuft am 2027-01-02 ab, `expired=false`; das Ablaufdatum steht seit 47-13 in 47-TESTBUILD.md |

Ergebnis: sechs von sechs geschlossen. `threats_open` bleibt 0.

Damit sind alle 52 Threat-IDs der Phase belegt: T-47-01 bis T-47-46 am Tag-Kopf in 47-21, T-47-47 bis T-47-52 nach dem Release hier. Akzeptiert bleibt allein T-47-11.

status_47_23: passed
