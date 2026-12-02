---
phase: 47-findling-1-7-2
plan: 08
subsystem: backend/worker/reconcile
tags: [issue-64, tdd, reconcile, selfheal, repeatedly-stuck, cycle-boundary]
requires:
  - "47-06: Lesezeichen je Mount, _is_done_for_now, Befund Ordnergrenze (Probe 47-06-probe-boundary.txt)"
  - "47-07: Wurzelfilter, Gegenprobe doc-keys, E-47-11"
provides:
  - "REOFFER_STUCK_MARK (Meta reoffer_stuck_1_7_2): einmaliges Zweitangebot für failed(repeatedly_stuck) auf beim ersten vollständigen 1.7.2-Abgleich geteilten Storages, Merker je Datei, danach done"
  - "Store.stuck_rows(file_ids): lebende Zeilen mit failed(repeatedly_stuck), gebändert"
  - "CYCLE_BEGUN_MARK (Meta reconcile_cycle_begun_at): Zyklus begonnen; _is_due liest ihn, ein Halt an einer Mount-Grenze setzt in der nächsten Runde fort"
  - "Store.drop_meta(key)"
affects: [47-09, 47-10, 47-15]
tech-stack:
  added: []
  patterns: ["Einmal-Merker im Meta-Store statt Spalte oder Tabelle (Downgrade-sicher)", "Angebot erst nach erfolgreicher Übergabe merken, vor dem Lesezeichen", "Marke, die nur gilt, solange sie steht, wird gelöscht statt geleert"]
key-files:
  created:
    - backend/tests/test_reconcile_selfheal.py
    - backend/tests/test_reconcile_cycle_boundary.py
  modified:
    - backend/src/findling/worker/reconcile.py
    - backend/src/findling/store/repo.py
    - backend/tests/test_catchup.py
    - .planning/phases/47-findling-1-7-2/47-FREIGABEN.md
decisions:
  - "47-08: Merker des Zweitangebots als Meta-Schlüssel reoffer_stuck_1_7_2 mit JSON {storages, since, offered}, dann done; keine Spalte, keine Tabelle, damit 1.7.1 nach einem Downgrade dasselbe Schema öffnet"
  - "47-08: done erst, wenn jeder gelistete Mount der Merker-Storages nach since fertig wurde; ein mitten im Zyklus festgelegter Merker wartet auf den nächsten Zyklus für die vorher gelaufenen Mounts"
  - "47-08: unlesbarer Merkerwert schließt auf done (kein Zweitangebot statt möglicher Dauerlast, IN-03)"
  - "47-08: Zyklus begonnen als Meta-Schlüssel reconcile_cycle_begun_at, beim Start des Walks gesetzt (erster Zeitpunkt gewinnt), nach einem vollständigen Durchlauf aller Mounts gelöscht"
  - "47-08 (Owner): REOFFER_STUCK_MARK im Digest von test_catchup ausgenommen wie SWEEP_MARK"
metrics:
  duration: "ca. 75 min (inkl. Halt am Checkpoint)"
  completed: 2026-12-02
  tasks: 4
  files: 6
---

# Phase 47 Plan 08: Selbstheilung nach #64 und Fortsetzen an der Mount-Grenze Summary

Nach dem Update heilt eine von #64 betroffene Instanz ohne Handgriff. Tombstones werden über den normalen Abgleich genau einmal neu extrahiert, lebende Zeilen und hochgezählte attempts bleiben in Ruhe. Hängende Dateien (failed(repeatedly_stuck)) auf geteilten Storages bekommen genau ein zweites Angebot, das ein Merker im Meta-Store festhält. Als Zusatz nach Owner-Entscheid setzt ein Zyklus, den ein Halt genau zwischen zwei Mounts unterbrochen hat, in der nächsten Runde bei Mount 6 fort, nicht erst einen Zyklus später.

## Commits

| Task | Commit | Inhalt |
|------|--------|--------|
| 1 RED Selbstheilung | 3d2a6d56 | test(47-08): failing self heal tests for an instance hit by issue 64 |
| 2 GREEN Zweitangebot | 9dfffa0b | feat(47-08): an instance hit by issue 64 heals itself once after the update |
| Zusatz RED Ordnergrenze | 65ae4d5a | test(47-08): failing test for a stop exactly at a mount boundary |
| Zusatz GREEN Ordnergrenze | e6b941fe | feat(47-08): a stop between two mounts resumes the cycle with the next mount |

## Task 1: RED

`backend/tests/test_reconcile_selfheal.py`, gesät über `Store.record`, `Store.give_up` und gezielte UPDATEs über eine eigene Verbindung (`deleted_at` für Tombstones, `attempts = 1290`). Storage 3 mit 10 Team Foldern trägt 20 lebende Zeilen mit passendem Etag, 6 Tombstones, 2 Zeilen mit attempts 1290 und 3 Zeilen failed(repeatedly_stuck) mit Etag gleich der Seite und Seite ebenfalls abgeschrieben. Einzelstorage 7 hat dazu 2 solche Zeilen. Die Fakes stammen aus `test_reconcile_shared_storage.py`, ergänzt um das Nextcloud-Verdikt auf den Seitenzeilen und eine Ereignisliste (Ruhe-Tor/Seite).

Roter Lauf: `scratchpad/pytest-47-08-red.txt` und nach dem Formatieren `pytest-47-08-red2.txt`, jeweils `9 failed, 1 passed`, exit=1. Gründe je Test:

- Runde 1, nächster Zyklus (2 Varianten), Drosselung: 50001, 50005, 50008 fehlen unter den Aufträgen (die Zeile galt als unverändert).
- Halt in Mount 4: Merker fehlt.
- Seite doppelt gelaufen: 50001 nie angeboten.
- Refused Entry: in der Folgerunde fehlen die Stuck-Dateien.
- Frische Installation: Merker nicht `done`.
- Konstante: `REOFFER_STUCK_MARK` fehlt.

**Bereits grün, Wächter:** `test_living_rows_and_inflated_attempts_are_never_work_and_never_given_up` (lebende Zeilen und attempts 1290: kein Auftrag, kein given_up, attempts unverändert). Die Tombstones waren am Stand 47-07 schon Arbeit; sie stecken in den Mengentests, die wegen der Stuck-Dateien rot waren.

## Task 2: GREEN

- `REOFFER_STUCK_MARK = "reoffer_stuck_1_7_2"`. Zustände: fehlt, dann JSON `{storages, since, offered}`, dann `done`.
  - **Festlegung:** in `run_once` vor dem Walk (`_reoffer_of`), nur bei nicht leerer Liste ohne discarded. Ohne geteilten Storage geht der Merker sofort auf `done`.
  - **Angebot:** In `_compare` wird im Zweig `stored == row.etag` eine Zeile stale, wenn sie hier failed(repeatedly_stuck) trägt (`Store.stuck_rows`, einmal je Seite), die Seite sie ebenfalls abschreibt, ihr Storage im Merker steht und sie nicht in `offered` oder `pending` ist.
  - **Merken:** `_walk` übernimmt `pending` nach `offered` erst nach erfolgreicher Übergabe und vor dem Lesezeichen.
  - **Abschluss:** `_close_reoffer` setzt `done`, wenn alle gelisteten Mounts der Merker-Storages ein `finished_at >= since` haben.
- Tombstones und attempts brauchten keinen Code. Ein Docstring-Abschnitt in `_compare` begründet, warum E-47-01 ohne Sonderweg gilt.
- Zusätzlicher Test im GREEN-Commit: `test_a_mark_fixed_in_the_middle_of_a_cycle_waits_for_the_mounts_walked_before_it` (deckt die `since`-Regel).

**Ursachenanalyse:** Der Zweig `stored is None and written_off` schreibt das Nextcloud-Verdikt mit dem Etag der Seite in `files`. Danach liest jeder Zyklus die Zeile über `stored == row.etag` als unverändert. Das ist richtig gegen IN-03, sperrt aber die durch die #64-Schleife zu Unrecht abgeschriebenen Dateien auf Dauer aus. Das Verdikt zu löschen hätte nicht gereicht: Ein zweiter Durchgang läse die Datei als unbekannt und böte sie wieder an. Deshalb ein Merker je Datei, der nach `done` entfällt.

**Entscheidung Merker-Ort:** Meta statt Spalte oder Tabelle. Die Liste `offered` ist durch die Zahl hängender Dateien auf geteilten Storages begrenzt und verschwindet mit `done`. Ohne Schemaänderung öffnet 1.7.1 die Datenbank nach einem Downgrade unverändert; 1.7.1 ignoriert unbekannte Meta-Schlüssel (`version_mismatch` vergleicht nur erwartete Schlüssel).

**Checkpoint und Owner-Entscheid:** Der erweiterte Lauf zeigte `test_catchup.py::test_the_catch_up_cycle_leaves_every_known_row_byte_for_byte` rot (`pytest-47-08-wider.txt`, 1 failed, 899 passed, exit=1). `_digest` hasht alle Meta-Werte, der neue Merker `done` änderte den Hash. Gegenprobe ohne diesen Schreibvorgang: grün (`47-08-catchup-diagnosis.txt`). Owner-Entscheid Option 1 (Zeile `Entscheid Catchup-Digest 47-08` in 47-FREIGABEN.md): `REOFFER_STUCK_MARK` im Digest ausgenommen wie `SWEEP_MARK`, sonst nichts am Test geändert.

**Positivkontrollen** (`47-08-positive-controls.txt`), je Sabotage rot:

| Sabotage | Ergebnis |
|----------|----------|
| Filter `offered` entfernt | 2 rot |
| Merker auf allen Storages | 6 rot |
| `since`-Prüfung entfernt | 1 rot |
| Angebot nicht gespeichert | 2 rot |
| discarded ignoriert | 2 rot |

Die Datei wurde danach per `cmp` als wiederhergestellt belegt.

**Gates GREEN:**

- ruff, format, pyright, vulture: `47-08-green-*.txt`, alle exit=0
- Plan-Tests: `pytest-47-08-green.txt` mit 316 passed, exit=0
- Erweiterter Lauf: `pytest-47-08-green-wider.txt` mit 900 passed, 1 skipped, exit=0. Darin: vanished, store_reconcile_mounts, catchup, backup_pause, phase31/36/41/43-Audits, poller, upgrade_seed_steps, exclusion_path_space, doc_keys, extract_errors.

## Zusatz Ordnergrenze (Owner-Entscheid 47-08)

**RED:** `backend/tests/test_reconcile_cycle_boundary.py` ist die Probe aus 47-06 als Test: 10 Team Folder mit je einer Seite, Halt nach Mount 5. Roter Lauf `pytest-47-08-boundary-red.txt`, `3 failed, 1 passed`, exit=1. Die Folgerunde meldete `not_due` statt `walked`, die Marke fehlte, die Konstante fehlte. Grün schon vorher und als Kontrolle behalten: Ein vollständiger Zyklus hinterlässt nichts und die nächsten Ticks sind `not_due`.

**GREEN:** `CYCLE_BEGUN_MARK = "reconcile_cycle_begun_at"` (Meta).

- `_begin_cycle` setzt die Marke vor der Mount-Schleife, falls keine steht (erster Zeitpunkt gewinnt).
- Nach einem Durchlauf über alle gelisteten Mounts löscht `store.drop_meta` (neu in repo.py) die Marke, statt sie zu leeren. Ein fertiger Zyklus lässt die Meta-Tabelle damit wie vorgefunden, und test_catchup bleibt ohne weitere Ausnahme grün.
- `_is_due` meldet fällig bei `unfinished` oder gesetzter Marke. Die Folgerunde läuft dann Mount 6 bis 10 ab after=0, Mount 1 bis 5 bleiben über `_is_done_for_now` in Ruhe.

**Ursache:** `unfinished` zählt nur Lesezeichen über 0. Ein Halt vor der ersten Seite eines Mounts hinterließ keins, das jüngste finished_at war frisch, also galt der Zyklus als fertig.

**Folgen:**

- Ein Zyklus, der dauerhaft nicht durchläuft (Mount-Liste nicht erreichbar), ist jetzt in jedem Tick fällig, genau wie heute ein Halt mitten in einem Mount; Back-off und Ruhe-Tor gelten unverändert.
- Ein vom Ruhe-Tor gehaltener, begonnener Zyklus stempelt jetzt den Backstop (QUIET_HELD_MARK) wie ein Halt mitten im Mount.

**Positivkontrollen** (`47-08-boundary-positive-controls.txt`):

| Sabotage | Ergebnis |
|----------|----------|
| `_is_due` liest die Marke nicht | 2 rot |
| Marke wird nie gelöscht | 2 rot, darunter die Kontrolle "nächster Tick ruhig" |

Wiederhergestellt per `cmp`.

**Gates:**

- ruff, format, pyright, vulture: `47-08-boundary-green-*.txt`, alle exit=0
- Plan-Tests plus Grenztest: `pytest-47-08-boundary-green.txt` mit 320 passed, exit=0
- Erweiterter Lauf: `pytest-47-08-boundary-green-wider.txt` mit 1136 passed, 1 skipped, exit=0. Zusätzlich zum GREEN-Lauf: main_lifespan, lifecycle, launch_hardening, status_endpoint.
- Weitere Tests: `pytest-47-08-boundary-green-extra.txt` mit 140 passed, 8 skipped, exit=0 (phase40_audit, store_vanished, upgrade_compatibility, upgrade_seed_fixture, watch).
- Die Downgrade-Proben (Fall 10 in test_reconcile_shared_storage.py, test_store_reconcile_mounts.py) bleiben grün; das Schema ist unverändert.

## Deviations from Plan

1. **[Owner-Entscheid] Bestandstest test_catchup.py angepasst:** Im Digest ist `REOFFER_STUCK_MARK` ausgenommen. Vorher wurde angehalten und gemeldet. Commit 9dfffa0b.
2. **[Rule 2] Zusätzlicher Test mit `since`-Regel** im GREEN-Commit. Ohne ihn hätte keine Sabotage der Abschlussbedingung einen Test rot gemacht.
3. **Merker-Format:** Statt der im Plan genannten JSON-Liste ein JSON-Objekt mit `storages`, `since` und `offered`. Grund: `offered` (je Datei höchstens einmal) und `since` (Abschluss erst nach vollständigem Zyklus unter dem Merker) brauchen einen Ort; ein Schlüssel statt dreier.
4. **Zusatz Ordnergrenze** nach Owner-Entscheid in 47-FREIGABEN.md, eigene RED- und GREEN-Commits; `Store.drop_meta` neu.

## Nicht nachgezogen

`docs/reconcile.md` nennt die beiden Marken nicht. Kein Teil dieses Plans. Vorschlag: in 47-09 oder beim Doku-Plan der Phase nachziehen.

## Docker

Kein Docker-Fenster in diesem Plan.

## Known Stubs

Keine.

## Threat Flags

Keine neue Angriffsfläche.

- **T-47-20:** Merker je Datei plus `done`, nur auf geteilten Storages. Abgedeckt durch die Tests mit zweitem Abschreiben und doppelter Seite.
- **T-47-21:** attempts 1290 führt zu keinem given_up (Wächtertest).
- **T-47-22:** Angebote nur über den normalen Walk. Der Drosselungstest belegt das Ruhe-Tor vor jeder Seite und höchstens eine Seite je Übergabe.
- Die neuen Logzeilen tragen nur Zähler: `storages=%d`, `offered=%d`.

## Requirements

IDX-14 ist auf Python-Ebene erfüllt, aber nicht als erledigt markiert: Der CI-Beleg der Upgrade-Strecke folgt in 47-10.

## TDD Gate Compliance

| Gate | Selbstheilung | Ordnergrenze |
|------|---------------|--------------|
| RED | 3d2a6d56 | 65ae4d5a |
| GREEN | 9dfffa0b | e6b941fe |

Kein REFACTOR-Commit.

E-47-02: `git diff --stat HEAD~4 -- php/` ist leer.

## Self-Check: PASSED

- FOUND: backend/tests/test_reconcile_selfheal.py
- FOUND: backend/tests/test_reconcile_cycle_boundary.py
- FOUND: Commits 3d2a6d56, 9dfffa0b, 65ae4d5a, e6b941fe
