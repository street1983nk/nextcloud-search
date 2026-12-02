---
phase: 47-findling-1-7-2
plan: 02
subsystem: backend/store (state.db), backend/worker/reconcile (nur Aufrufer)
tags: [issue-64, tdd, reconcile, state-db, migration, downgrade]
requires:
  - "47-01: roter Nachweis und Vertrag 'Tabelle reconcile_mounts, alte Tabelle reconcile und ihr v1.7.1-Upsert bleiben lauffähig'"
provides:
  - "Tabelle reconcile_mounts (PRIMARY KEY storage_id, root_id) WITHOUT ROWID, additiv, SCHEMA_VERSION bleibt \"2\""
  - "Store.reconcile_cursor(storage_id, root_id), set_reconcile_cursor(storage_id, root_id, after, *, finished, at), ReconcileCursor.root_id"
  - "Store.drop_orphan_bookmarks(listed: Iterable[tuple[int, int]]): nicht gelistete Paare auf gelisteten Storages fallen weg (P4), sonst Regel von 1.7.1"
  - "Store.gone_in_range(..., root_id=None, listed_roots=()): ohne Wurzel byte-gleiche SQL von 1.7.1, mit Wurzel _GONE_IN_RANGE_ROOTED_SQL (json_each)"
affects: [47-06, 47-07, 47-08, 47-10, 47-15]
tech-stack:
  added: []
  patterns: ["Wurzelliste als ein JSON-Parameter über json_each, Typprüfung type(x) is int vor der Datenbank", "neue Lesezeichen-Tabelle neben der alten statt Umbau (downgrade-sicher)"]
key-files:
  created:
    - backend/tests/test_store_reconcile_mounts.py
  modified:
    - backend/src/findling/store/schema.sql
    - backend/src/findling/store/repo.py
    - backend/src/findling/worker/reconcile.py
    - backend/tests/test_store_repo.py
    - backend/tests/test_reconcile.py
    - backend/tests/test_reconcile_vanished.py
    - backend/tests/test_store_vanished.py
    - backend/tests/test_catchup.py
    - backend/tests/test_phase31_audit.py
    - backend/tests/test_phase40_audit.py
    - backend/tests/test_backup_pause.py
    - .planning/phases/47-findling-1-7-2/47-FREIGABEN.md
decisions:
  - "47-02: Positionen der alten Tabelle reconcile werden nicht übernommen (Abweichung vom Wortlaut von IDX-13), Folge ist genau eine Wiederholung des Walks; Beleg für 'nur unchanged' folgt in 47-06"
  - "47-02: drop_orphan_bookmarks wird in run_once direkt vor _sweep_vanished unter derselben Bedingung aufgerufen statt in _sweep_vanished, damit die Paare aus found.mounts ankommen, ohne die Signatur von _sweep_vanished zu ändern (test_phase36_audit ersetzt sie mit fester Signatur)"
  - "47-02: root_id ohne listed_roots (und umgekehrt) ist ValueError, ein Wert, der nicht exakt int ist (auch bool), TypeError"
  - "Entscheid Bestandstests 47-02: A (Owner 02.12.2026): 7 Bestandstest-Dateien werden mit angepasst"
metrics:
  duration: "ca. 80 min (inkl. Checkpoint)"
  completed: 2026-12-02
  tasks: 2
  files: 13
---

# Phase 47 Plan 02: Lesezeichen je Mount und Wurzelfilter im Store Summary

Neue additive Tabelle reconcile_mounts mit Lesezeichen je (storage_id, root_id), alte Tabelle reconcile bleibt für den Downgrade unberührt, und gone_in_range bekommt einen optionalen Wurzelfilter über json_each; ohne Wurzel läuft die SQL von 1.7.1 byte-gleich.

## Tasks

| Task | Name | Commit | Dateien |
|------|------|--------|---------|
| 1 | RED: Store-Tests reconcile_mounts, Wurzelfilter, Migration, Downgrade | 5894ff66 | backend/tests/test_store_reconcile_mounts.py |
| 2 | GREEN: Tabelle, Store-Methoden, mechanische Aufrufer, Bestandstests | 967e4c30 | schema.sql, repo.py, reconcile.py, 9 Testdateien, 47-FREIGABEN.md |

Beide Commits als street1983nk <k.cherif@outlook.de>, ohne KI-/Session-Zeilen, ohne closes/fixes/resolves. Kein Push, kein Tag. Zwischen Task 1 und 2 lag ein Checkpoint (Widerspruch im Plan bei den Bestandstests); Owner-Entscheid A, eingetragen als `Entscheid Bestandstests 47-02` in 47-FREIGABEN.md (im GREEN-Commit mit enthalten).

## RED-Lauf (Task 1)

Datei `C:/Users/Student/AppData/Local/Temp/claude/f797e4cbc4775e2e/1c324769-44e5-4ce3-b3c6-d6b1dab6704f/scratchpad/pytest-47-02-red.txt`, Ergebnis wörtlich:

```
26 failed, 1 passed in 0.81s
exit=1
```

Rotgründe (gruppiert aus den `E`-Zeilen):

```
 6 TypeError: Store.set_reconcile_cursor() takes 3 positional arguments but 4 positional arguments (and 1 keyword-only argument) were given
 3 TypeError: Store.set_reconcile_cursor() takes 3 positional arguments but 4 positional arguments (and 2 keyword-only arguments) were given
 1 TypeError: Store.reconcile_cursor() takes 2 positional arguments but 3 were given
 6 TypeError: Store.gone_in_range() got an unexpected keyword argument 'root_id'
 4 AssertionError: Regex pattern did not match. Expected regex: 'integer' (Typprüfungs-Tests)
 3 AssertionError: assert 'reconcile_mounts' in {'acl', 'file_errors', 'files', 'meta', 'mounts', 'reconcile', ...}  (Migration, zwei Verbindungen, Downgrade-Probe)
 1 assert 1 == 0  (reconcile_state liest bei 1.7.1 die hängende alte Zeile)
 1 At index 0 diff: (3, 0, 1799913600, None) != (3, 283449, 1799913600, None)  (Rewind von 1.7.1 schreibt die alte Tabelle)
 1 assert [] == [(3, 283449, ..., 1800000000)]  (drop_orphan von 1.7.1 löscht in der alten Tabelle)
```

Grün im RED-Lauf nur der Wächter `test_gone_in_range_without_a_root_runs_the_statement_of_171` (byte-gleiche SQL, muss grün bleiben). Die Migrations- und Downgrade-Tests scheitern wie verlangt an Assertions. Die vier Typprüfungs-Tests habe ich mit `match="integer"` geschärft: im ersten Lauf waren sie fälschlich grün, weil der TypeError "unexpected keyword argument" auch passte. Gegenprobe v1.7.1: backend/ war zum RED-Zeitpunkt byte-gleich zu v1.7.1 (47-01), der HEAD-Lauf ist also der Lauf gegen v1.7.1.

Gates beim RED-Commit: ruff `All checks passed!`, format `265 files already formatted`, pyright `0 errors`, vulture leer, je exit=0 (`47-02-red-{ruff,fmt,pyright,vulture}.txt` im Scratchpad).

## GREEN (Task 2)

### Umsetzung

- **schema.sql:** `reconcile_mounts (storage_id, root_id, after_file_id DEFAULT 0, started_at, finished_at, PRIMARY KEY (storage_id, root_id)) WITHOUT ROWID` direkt nach `reconcile`, englischer Kommentar: neu statt Umbau (kein ALTER des PRIMARY KEY, 1.7.1 braucht `ON CONFLICT(storage_id)`), keine Übernahme der Positionen, 1.7.2 liest und schreibt die alte Tabelle nicht. Über `reconcile` ein Absatz mit Verweis auf reconcile_mounts. Kein neuer Index.
- **repo.py:** Lesezeichen-SQL (Cursor, Upsert nach dem Code-Beispiel der Recherche, State, Rewind, Forget, Orphan) auf reconcile_mounts; neue Konstanten `_GONE_IN_RANGE_ROOTED_SQL`, `_FORGET_MOUNT_RECONCILE_SQL`; Helfer `_root_list` (ValueError, wenn nur eine Hälfte kommt; TypeError, wenn ein Wert nicht exakt `int` ist, auch bool); `ReconcileCursor.root_id`; `SCHEMA_VERSION = "2"` unverändert.
- **drop_orphan_bookmarks(Paare):** Storages weder gelistet noch lebend verlieren alles (Regel 1.7.1); lebende, nicht gelistete Storages bleiben (Sweep entscheidet); auf gelisteten Storages fallen nicht gelistete Paare (P4). mounts- und vanished-Regel unverändert je Storage.

### Byte-Gleichheit `_GONE_IN_RANGE_SQL`

`git show v1.7.1:backend/src/findling/store/repo.py` und `git show HEAD:...` (Konstante ab Zeile 765 per awk ausgeschnitten), beide sha256 `e424a512ebc026e41b25a2f7b9b09923ebc16b1504ec0b4e7d1b5d6012adde5f`, `cmp` ohne Unterschied (`gone-171.txt`, `gone-head.txt` im Scratchpad). Zusätzlich vergleicht der Test die Konstante mit dem Literal aus v1.7.1.

### Diff reconcile.py (vollständig)

```diff
@@ -628,6 +628,11 @@ class Reconcile:
         swept: bool | None = None
         if sweep_due and found.mounts and not found.discarded and self._backup_release.is_set():
+            # The bookmarks are kept per mount (issue #64), so the orphans are
+            # decided on the pairs of the list; the sweep itself only needs the
+            # storages. Same guard and same moment as before, one call earlier.
+            pairs = frozenset((m.storage_id, m.root_id) for m in found.mounts)
+            await asyncio.to_thread(store.drop_orphan_bookmarks, pairs)
             swept = await self._sweep_vanished(store, files, queue, frozenset(m.storage_id for m in found.mounts))
@@ -680,7 +685,7 @@
-        cursor = await asyncio.to_thread(store.reconcile_cursor, mount.storage_id)
+        cursor = await asyncio.to_thread(store.reconcile_cursor, mount.storage_id, mount.root_id)
@@ -743,7 +748,7 @@
-                    store.set_reconcile_cursor, mount.storage_id, 0, finished=True, at=int(self._clock())
+                    store.set_reconcile_cursor, mount.storage_id, mount.root_id, 0, finished=True, at=int(self._clock())
@@ -755,7 +760,9 @@
-            await asyncio.to_thread(store.set_reconcile_cursor, mount.storage_id, upto, at=int(self._clock()))
+            await asyncio.to_thread(
+                store.set_reconcile_cursor, mount.storage_id, mount.root_id, upto, at=int(self._clock())
+            )
@@ -1046,7 +1053,8 @@  (Docstring _sweep_vanished)
-        loses its stamp, a bookmark nobody needs any more goes (F4), and every
+        loses its stamp (a bookmark nobody needs any more went right before
+        this call in run_once, F4 and issue #64), and every
@@ -1070,7 +1078,6 @@
         await asyncio.to_thread(store.clear_vanished, listed)
-        await asyncio.to_thread(store.drop_orphan_bookmarks, listed)
```

Keine neue Logik im Walk: rewind, forget_storage, reconcile_state und gone_in_range werden unverändert aufgerufen. Die Verlegung von drop_orphan_bookmarks steht unter Abweichungen.

### Gates und Tests

Alle in backend/, Ausgaben im Scratchpad `C:/Users/Student/AppData/Local/Temp/claude/f797e4cbc4775e2e/1c324769-44e5-4ce3-b3c6-d6b1dab6704f/scratchpad/`:

- `47-02-ruff.txt`: `All checks passed!`, exit=0
- `47-02-fmt.txt`: `265 files already formatted`, exit=0
- `47-02-pyright.txt`: `0 errors, 0 warnings, 0 informations`, exit=0
- `47-02-vulture.txt`: leer, exit=0
- `pytest-47-02.txt` (seriell, ein Aufruf: test_store_reconcile_mounts, test_store_repo, test_reconcile, test_reconcile_vanished, test_store_vanished, test_catchup, test_phase31_audit, test_phase40_audit, test_backup_pause, test_phase36_audit):

```
591 passed, 7 skipped in 25.04s
exit=0
```

Die 7 Skips (`pytest-47-02-skips.txt`, exit=0) sind alle in test_phase40_audit.py und bestehen unverändert: 6 x "the watcher needs bash, a FIFO and POSIX signals; it runs in the gates job of python.yml", 1 x "timing series runs only with FINDLING_TIMING=1". Keine Warnungen in der Ausgabe. test_phase36_audit ist zusätzlich gelaufen, weil die Verlegung des Aufrufs dessen AST-Prüfungen berührt.

Grep-Prüfungen des Plan-Verify: `CREATE TABLE IF NOT EXISTS reconcile_mounts` in schema.sql vorhanden, `SCHEMA_VERSION: Final = "2"` unverändert. Hinweis: das Plan-Verify greift `SCHEMA_VERSION = "2"`, im Code steht die Annotation `SCHEMA_VERSION: Final = "2"`; der wörtliche grep wäre auch vor 47-02 nie gelaufen, geprüft habe ich die tatsächliche Zeile.

### Positivkontrollen (B8)

`47-02-positive-controls.txt`: je eine Sabotage in repo.py, Lauf von test_store_reconcile_mounts.py, danach `git checkout -- src/findling/store/repo.py`:

| Sabotage | Ergebnis |
|---|---|
| reiner Wurzelfilter `root_id = ?` (Anti-Pattern) | 2 failed (`..._keeps_its_own_and_unlisted_roots`, `..._listed_root_of_its_own_alone_...`), exit=1 |
| `isinstance(value, int)` statt `type(value) is int` | 1 failed (bool in der Wurzelliste), exit=1 |
| Orphan-Regel nur je Storage (1.7.1) | 1 failed (`test_an_unlisted_mount_of_a_listed_storage_loses_its_bookmark`), exit=1 |

Die Regeln für alte Tabelle, Rewind und Migration hat der RED-Lauf schon gegen den Stand 1.7.1 belegt.

### Stand test_reconcile_shared_storage.py (47-01) nach 47-02

`pytest-47-02-shared.txt`: `10 failed, 4 passed`, exit=1 (erwartet, 47-06/07/08 folgen).

| Fall | Test | Stand |
|---|---|---|
| 2 | test_the_bookmark_belongs_to_the_mount_and_not_to_the_storage | **jetzt grün** (Lesezeichen je Mount schon durch die mechanische Umstellung) |
| 7 | test_a_single_storage_with_one_mount_deletes_like_before | grün (Kontrolle) |
| 9 | test_opening_a_171_database_adds_reconcile_mounts_and_keeps_the_old_row | **jetzt grün** |
| 10 | test_the_bookmark_statement_of_171_still_runs_after_the_upgrade | grün (Downgrade-Probe) |
| 1, 1u, 3, 4, 5, 6, 8, 11a, 11b, 12 | übrige | rot, Sache von 47-06 bis 47-08 |

## Begründung jeder geänderten Bestandszusicherung

Owner-Entscheid A. Keine Zusicherung ist abgeschwächt; jede alte Zusicherung prüft dasselbe auf der Tabelle, die 1.7.2 tatsächlich schreibt.

- **test_store_repo.py** (Z. 1449 bis 1513, 7 Tests): nur Signatur. root_id 3 ist die Wurzel von `a_file`, für Storage 3 in `test_reconcile_state_reports_the_end_of_the_last_cycle` Wurzel 30. Gleiche Zahlen, gleiche Erwartungen.
- **test_reconcile.py** (Z. 497, 748, 853, 869, 870, 883, 892, 948, 1176): `ROOT` (17) ergänzt. Das ist die Wurzel des Test-Mounts (`Mount(storage_id=STORAGE, root_id=ROOT, ...)`, Z. 172), also genau das Lesezeichen, das der Walk schreibt.
- **test_reconcile_vanished.py:** Z. 194, 329, 364 Wurzel `s * 10` ergänzt (so baut der Fake die Mounts, Z. 113). Dazu Z. 204, 337, 344, 374: `_rows(store, "reconcile")` wird zu `"reconcile_mounts"`. Ohne diesen Schritt wären die drei `not in`-Zusicherungen leer erfüllt, weil 1.7.2 die alte Tabelle nie schreibt, und Z. 337 (`14 in`) wäre rot. Mit der neuen Tabelle prüfen sie wieder, dass Forget und Orphan-Drop das Lesezeichen entfernen bzw. bis zum Abschluss halten.
- **test_store_vanished.py:** `_reconcile_rows` liest reconcile_mounts (gleiche Liste der Storage-IDs, je Paar eine Zeile). Wurzeln `s * 10` wie der Helfer `_record`. `drop_orphan_bookmarks(frozenset({3}))` wird zu `frozenset({(3, 30)})`; `frozenset()` bleibt. Erwartungen ([3], [3, 5], unfinished 1 bzw. 0, Stempel) unverändert.
- **test_phase40_audit.py** (Z. 794 bis 803): Wurzel 7 (der Helfer `_meta` setzt root_id = storage_id), Lesung auf reconcile_mounts; Erwartung `bookmarks == [7]` unverändert (lebender, nicht gelisteter Storage behält sein Lesezeichen).
- **test_catchup.py** Z. 392, **test_phase31_audit.py** Z. 1111 und 1125, **test_backup_pause.py** Z. 426: nur Signatur, Wurzel 17 des jeweiligen Test-Mounts (`ROOT`, `_ROOT`, `root_id=17`).

## Abweichungen vom Plan

### Ergänzungen und Korrekturen

**1. [Owner-Entscheid A] Weitere Bestandstests angepasst**
- **Befund:** Task 1 legt Signaturen ohne Alias fest, der Plan erlaubte aber nur test_store_repo.py, während sein Verify test_reconcile.py, test_reconcile_vanished.py und test_store_vanished.py grün verlangt; test_catchup, test_phase31_audit, test_phase40_audit und test_backup_pause fehlten ganz.
- **Lösung:** Checkpoint, Owner-Entscheid A, Zeile in 47-FREIGABEN.md, 7 Dateien angepasst (Begründung oben), die 4 zusätzlichen Dateien im Verify.
- **Commit:** 967e4c30

**2. [Rule 3, Blockade] drop_orphan_bookmarks aus _sweep_vanished nach run_once verlegt**
- **Ursache:** `_sweep_vanished` bekommt nur Storage-IDs. Eine neue Signatur bräche `test_the_sweep_runs_for_a_clean_list_only` in test_phase36_audit.py: der Test ersetzt die Methode durch einen Recorder mit fester Signatur und prüft `reached == [frozenset({CONTROL})]`, und die Datei steht nicht im Owner-Entscheid.
- **Lösung:** Aufruf mit den Paaren aus found.mounts direkt vor `_sweep_vanished`, im selben Zweig mit derselben Bedingung (`sweep_due and found.mounts and not found.discarded and backup frei`). Damit gilt dieselbe Bedingung zum selben Zeitpunkt. Die Reihenfolge zu `clear_vanished` und `living_storages` ist gleichgültig, weil drop_orphan nur Lesezeichen, Spiegel und Stempel nicht gelisteter Storages anfasst und clear_vanished nur gelistete; keiner der beiden schreibt in files. Die AST-Prüfungen in test_phase36_audit und test_reconcile_vanished (ein Aufruf von `_sweep_vanished`, hinter der Bedingung, vor der Schleife) sind grün.
- **Commit:** 967e4c30

**3. [Rule 1, Testfehler] Erwartung im eigenen Rewind-Test korrigiert**
- **Ursache:** Der RED-Test erwartete nach einem Seiten-Upsert auf einen fertigen Mount `finished_at` weiter gesetzt. Das Upsert setzt `finished_at = excluded.finished_at` (NULL), wie schon 1.7.1. Die Erwartung war falsch, nicht die Umsetzung.
- **Lösung:** Erwartung auf None. Damit die Aussage "Rewind lässt finished_at stehen" wirklich belegt bleibt, kommt eine direkt geschriebene Zeile (unterwegs und mit Stempel) dazu; der Test ist dadurch strenger, nicht schwächer.
- **Commit:** 967e4c30

**4. Testdatei aus Task 1 im GREEN typisiert.** Die RED-Datei rief die neue API über `cast(Any)` auf, damit pyright am alten Stand grün blieb. Im GREEN gehen alle Aufrufe direkt an den typisierten Store. `api()` bleibt nur für den einen Test, der absichtlich falsche Typen übergibt.

**5. 47-FREIGABEN.md im GREEN-Commit** statt in einem eigenen docs-Commit (die Zeile steht vor der Umsetzung im Arbeitsbaum, Commit gemeinsam).

## Abweichung vom Wortlaut von IDX-13 ("Migration ohne Datenverlust")

Die Positionen der alten Tabelle werden bewusst nicht übernommen: eine Position je Storage gehört dem Mount, der zuletzt schrieb, und auf alle Mounts kopiert würde sie die anderen Dateien überspringen lassen, also genau den Fehler aus #64 wiederholen. Folge ist genau eine Wiederholung des Walks nach dem Update. Kein Dokument und kein Verdikt geht verloren, die alte Tabelle bleibt Zeile für Zeile erhalten (Test). Der Beleg, dass die Wiederholung nur unchanged erzeugt (kein stale, kein Auftrag, kein Tombstone), steht laut Plan in 47-06 (test_reconcile_mount_bookmarks.py). Hier belegt: reconcile_mounts ist nach dem Öffnen leer, reconcile_state meldet "nie gelaufen", die alte Zeile 3/283449/NULL ist unverändert. Die Abweichung steht im schema.sql-Kommentar und hier. **47-PRUEFLISTE.md existiert noch nicht**, der Plan nennt sie als dritten Ort; der Plan, der sie anlegt, muss diesen Punkt übernehmen.

## Hinweise für 47-10

- Die Probe `seed_probe reconcile` in .github/workflows/deploy-harp.yml (Z. 4016 bis 4021, Aufruf Z. 4460) liest die alte Tabelle `reconcile`. Das stimmt heute, weil sie nur die freigegebene Version vor dem Upgrade fragt.
- Der Kommentar Z. 4450 bis 4454 ("the next one is a day away, so nothing later re-judges what this order sows") gilt für ein Upgrade auf 1.7.2 nicht mehr: nach dem Upgrade ist reconcile_mounts leer, `last_finished_at` ist None und 1.7.2 hält den Abgleich sofort für fällig (nur vom Ruhe-Tor gebremst). Eine Upgrade-Strecke auf 1.7.2 muss das einplanen. In diesem Plan nicht geändert (Owner-Vorgabe).

## Hinweise für 47-06

- Fall 2 aus 47-01 ist schon grün. 47-06 braucht für das Lesezeichen je Mount keine weitere Umstellung, nur die eigentliche Logik (fertiger Mount im selben Zyklus, unchanged-Zähler, Mount-Zeile).
- drop_orphan_bookmarks bekommt die Paare schon jetzt nur bei vollständiger Liste (found.mounts nicht leer, discarded 0), allerdings zusätzlich nur, wenn der Sweep fällig ist (wie in 1.7.1). Ob 47-06 das vom Sweep-Takt löst, entscheidet 47-06.

## Docker

Kein Docker-Fenster in diesem Plan.

## Known Stubs

Keine.

## Threat Flags

Keine neue Angriffsfläche. T-47-03 (Test mit hängender Zeile, doppeltes Öffnen, zwei gleichzeitige Verbindungen), T-47-04 (wörtliches v1.7.1-Upsert) und T-47-05 (nur Platzhalter, JSON aus geprüften int, json_each, Sabotage-Kontrolle) sind umgesetzt und getestet.

## TDD Gate Compliance

RED `test(47-02): ...` 5894ff66, danach GREEN `feat(47-02): ...` 967e4c30. Kein REFACTOR-Commit nötig.

## Self-Check: PASSED

- FOUND: backend/tests/test_store_reconcile_mounts.py
- FOUND: backend/src/findling/store/schema.sql enthält `CREATE TABLE IF NOT EXISTS reconcile_mounts`
- FOUND: 5894ff66, 967e4c30
