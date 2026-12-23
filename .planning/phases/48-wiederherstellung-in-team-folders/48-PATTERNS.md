# Phase 48: Wiederherstellung in Team Folders - Pattern Map

**Mapped:** 2026-12-23
**Weg:** B (kein Listener auf `post_restore`, kein `connectHook`); Kern F-1
**Files analyzed:** 19 (neu oder geändert)
**Analogs found:** 18 / 19

Alle genannten Analoga sind per `git ls-files` als versionierte Quellen geprüft (keine Spiegel). Zeilennummern beziehen sich auf den Stand vom 23.12.2026; der Ausführer prüft sie vor dem Edit am eigenen Worktree.

## File Classification

| Neue/geänderte Datei | Rolle | Datenfluss | Nächstes Analogon | Qualität |
|---|---|---|---|---|
| `php/lib/Db/QueueMapper.php` (neu: `enqueueRestored`) | model/mapper | CRUD (Upsert mit Konfliktzweig) | `QueueMapper::enqueue` + `refreshExisting` (Z. 217-323), gleiche Datei | exakt |
| `php/lib/Service/QueueService.php` (neu: `enqueueRestoredFile`) | service | request-response, Durchreichung | `QueueService::enqueueFile` (Z. 370-372) | exakt |
| `php/lib/Listener/FileEventListener.php` (`queueRestore`, `queue`) | listener | event-driven | `queueRestore` (Z. 290-297), `queue` (Z. 356-491), `expandFolder` (Z. 308-326) | exakt |
| `php/lib/BackgroundJobs/SubtreeExpandJob.php` (Zweig `kind=content`) | job | batch | eigener Band-Aufruf `enqueueFile` (Z. 180-205) | exakt |
| `php/tests/Unit/QueueMapperTest.php` (erweitern) | test | CRUD gegen simulierte Tabelle | gleiche Datei, `requeueAs`-Fälle (Z. 165-215) | exakt |
| `php/tests/Unit/QueueServiceTest.php` (ggf. erweitern) | test | unit | gleiche Datei | role-match |
| `php/tests/Unit/FileEventListenerTest.php` (erweitern) | test | event-driven | gleiche Datei (Z. 45-175) | exakt |
| `php/tests/Unit/SubtreeExpandJobTest.php` (erweitern) | test | batch | gleiche Datei (Z. 30-125) | exakt |
| `backend/tests/test_measurement_scripts.py` | test/guard | file-I/O (Baumhash) | Konstanten Z. 1650-1656, Prüfung Z. 3466-3488 | exakt |
| `backend/tests/test_php_static_gates.py` | test/guard | static scan | `test_the_analysed_php_files_suppress_nothing` (Z. 284-292, 359-362) | unverändert, nur grün halten |
| neuer Wächter „kein `connectHook` unter php/“ (z. B. `backend/tests/test_no_legacy_hooks.py` oder Fall in `test_php_static_gates.py`) | test/guard | static scan | `backend/tests/test_php_acl_boundary.py` (`code_of`, `calls`, `switch_findings`, Selbsttest mit zweitem Aufrufer) | role-match |
| `php/tests/app-surface.json` | config | n/a | entfällt unter Weg B (nur `IRegistrationContext`-Aufrufe aus `register()`, keine öffentlichen Methoden) | n/a |
| `scripts/ci/shared_storage_64.sh` (neue Phase `restore`) | script/CI | request-response gegen Instanz | `phase_realchange` (Z. 799-866), `wait_found` (Z. 783-797), `one_round` (Z. 485-507), Phasenliste (Z. 101-118, 873-884) | exakt |
| `.github/workflows/shared-storage-64.yml` | config/CI | n/a | Job `shared-storage-64` (Z. 26-132) | exakt |
| `.github/actions/setup-test-nc/action.yml` (Eingabe `groupfolders-ref` o. ä.) | config/CI | n/a | Eingabe `install-groupfolders` (Z. 89-98), Prüfschritt (Z. 124-150), Schritt „Install the Team folders app“ (Z. 345-384) | exakt |
| `backend/tests/test_shared_storage_steps.py` | test/guard | static + run | `test_the_real_changes_delete_restore_and_move` (Z. 385-396), Matrix (Z. 458-463), Eingaben (Z. 466-470), Positivkontrolle `without_guard` (Z. 115-119, 207-213), Fallback (Z. 515-517) | exakt |
| leichter Auftrag NC 33/34/35 (Start, Papierkorb aus) | config/CI | n/a | `.github/workflows/rc-version-proof.yml` Job `a6-companion` (Z. 80-140) | role-match |
| `docs/reconcile.md` (Abschnitt Wiederherstellung) | doc | n/a | gleiche Datei, Z. 451-488 | exakt |
| `48-NOTIZ-GROUPFOLDERS.md` (RUECK-03) und `48-FREIGABEN.md` | doc/planning | n/a | `47-ISSUES-SPAETER.md`, `47-FREIGABEN.md` | role-match |

## Pattern Assignments

### `php/lib/Db/QueueMapper.php` (mapper, CRUD)

**Analog:** dieselbe Datei. `KIND_RANK` (Z. 178-185) und `enqueue()` bleiben unverändert (D-02, Anti-Pattern in RESEARCH: „`KIND_RANK` ändern“). Die neue Methode kopiert `enqueue` wörtlich und ersetzt nur den Konfliktzweig.

**Docblock-Regel, die stehen bleibt** (Z. 155-156):
```php
	 * Upgrade always, downgrade never. delete absorbs everything, because a file
	 * that is gone has nothing left to extract. content and ocr share a rank on
```
Der neue Docblock muss die Ausnahme benennen: nur für einen Aufrufer mit lebendem Knoten (D-08).

**Einfügen mit zwei Versuchen** (Z. 217-248), als Vorlage für `enqueueRestored`:
```php
	public function enqueue(int $fileId, int $storageId, int $rootId, int $size, bool $isUpdate, string $kind = self::KIND_CONTENT): void {
		...
		for ($attempt = 0; $attempt < 2; $attempt++) {
			$inserted = $this->db->insertIgnoreConflict(self::TABLE_NAME, [
				'file_id' => $fileId,
				'storage_id' => $storageId,
				'root_id' => $rootId,
				'is_update' => $isUpdate ? 1 : 0,
				'size' => $size,
				'kind' => $kind,
				'locked_at' => $this->freeMark()->format('Y-m-d H:i:s'),
			]);
			if ($inserted > 0) {
				return;
			}

			if ($this->refreshExisting($fileId, $size, $isUpdate, $kind)) {
				return;
			}
		}

		throw new \RuntimeException('the queue row for this file keeps appearing and disappearing');
	}
```

**Heben der Art** (Z. 284-293), hier muss die Liste `$outranked` für die Wiederherstellung `delete` enthalten und zusätzlich `storage_id` und `root_id` setzen; `ocr` bleibt (gleicher Rang wie `content`):
```php
			$raise = $this->db->getQueryBuilder();
			$raise->update(self::TABLE_NAME)
				->set('kind', $raise->createNamedParameter($kind))
				->where($raise->expr()->eq('file_id', $raise->createNamedParameter($fileId, IQueryBuilder::PARAM_INT)))
				->andWhere($raise->expr()->in('kind', $raise->createNamedParameter($outranked, IQueryBuilder::PARAM_STR_ARRAY)));
			$raise->executeStatement();
```

**Frei oder beansprucht** (Z. 302-322), unverändert übernehmen oder `refreshExisting` mit einem Parameter erweitern (privat, also keine neue öffentliche Fläche):
```php
		$cutoff = $this->lockCutoff($this->now(), max(self::LOCK_TIMEOUTS));

		$free = $this->db->getQueryBuilder();
		$free->update(self::TABLE_NAME)
			->set('is_update', $free->createNamedParameter($isUpdate, IQueryBuilder::PARAM_BOOL))
			->set('size', $free->createNamedParameter($size, IQueryBuilder::PARAM_INT))
			->set('locked_at', $free->createNamedParameter($this->freeMark(), IQueryBuilder::PARAM_DATE))
			->set('dirty', $free->createNamedParameter(false, IQueryBuilder::PARAM_BOOL))
			->where($free->expr()->eq('file_id', $free->createNamedParameter($fileId, IQueryBuilder::PARAM_INT)))
			->andWhere($this->freeRowCondition($free, $cutoff));
		if ($free->executeStatement() >= 1) {
			return true;
		}

		$claimed = $this->db->getQueryBuilder();
		$claimed->update(self::TABLE_NAME)
			...
			->set('dirty', $claimed->createNamedParameter(true, IQueryBuilder::PARAM_BOOL))
```
Hinweis für den Plan: die beanspruchte `delete`-Zeile wird `content` + `dirty`; `acknowledge()` (Z. 527-553) gibt sie dann als freie `content`-Zeile zurück. Nebenwirkung in `revocableFileIds` (QueueService.php:546-578) im Plan benennen.

---

### `php/lib/Service/QueueService.php` (service, Durchreichung)

**Analog** (Z. 359-372):
```php
	/**
	 * The same work stock, for a caller that holds a node instead of a cache
	 * entry.
	 ...
	 */
	public function enqueueFile(int $fileId, int $storageId, int $rootId, int $size, bool $isUpdate, string $kind = QueueMapper::KIND_CONTENT): void {
		$this->queueMapper->enqueue($fileId, $storageId, $rootId, max(0, $size), $isUpdate, $kind);
	}
```
`enqueueRestoredFile` genauso einzeilig, `max(0, $size)` übernehmen, ohne `$kind` (immer `content`).

**Unverändert, aber Grund für F-1** (Z. 765-771): `describe()` liefert für `KIND_DELETE` nur `fileId`, `storageId`, `kind`; danach schreibt der Container den Grabstein.

---

### `php/lib/Listener/FileEventListener.php` (listener, event-driven)

**Analog `queueRestore`** (Z. 290-297), der einzige Eingang der Wiederherstellung:
```php
	private function queueRestore(Node $node): void {
		if (!$node instanceof Folder) {
			$this->queue($node, true);
			return;
		}

		$this->expandFolder($node, QueueMapper::KIND_CONTENT);
	}
```
**Letzte Zeile von `queue()`** (Z. 490), die einzige Stelle, an der der Listener einreiht; alle Wächter (Mount-Allowlist, Mimetype, Ausschluss, Größe) liegen davor (D-08):
```php
		$this->queueService->enqueueFile($fileId, $storageId, $rootId, $size, $isUpdate, $kind);
```
Muster für die Umsetzung: `queue()` einen Schalter oder eine Variante geben, die am Ende `enqueueRestoredFile` ruft, statt die Wächter zu duplizieren (Docblock „One method for the three callers ... so that a fourth folder operation cannot arrive with three of the four“, Z. 300-306).

**Fehlerbehandlung** (Z. 150-156, aus RESEARCH „Code Examples“): nur der Klassenname, nie ein Pfad:
```php
		} catch (\Throwable $e) {
			// The type name and nothing else. The message of a filesystem
			// exception carries the path of the file it failed on.
			$this->logger->warning('Findling: an event could not be turned into queued work', [
				'error' => get_class($e),
			]);
		}
```
Wächter, die diese Datei lesen: `test_phase33_audit.py` (`FORBIDDEN_LOG_VARIABLES`), `test_exclusion_path_space.py`.

**Ordnerplanung** (Z. 337-345) für D-05 (wartende Lösch-Teilbaum-Jobs desselben Ordners): heute nur `IJobList::add`; das Entfernen eines wartenden `kind=delete`-Jobs wäre neu (`IJobList::remove` mit identischem Argument, Argumentform hier):
```php
		$this->jobList->add(SubtreeExpandJob::class, [
			'storage_id' => $storageId,
			'root_id' => $rootId,
			'ancestor_id' => $ancestorId,
			'kind' => $kind,
			'last_file_id' => 0,
		]);
```

---

### `php/lib/BackgroundJobs/SubtreeExpandJob.php` (job, batch)

**Analog** (Z. 180-198), der Band-Aufruf; für `$kind === KIND_CONTENT` auf `enqueueRestoredFile` umstellen (nur die Wiederherstellung plant `content`, Docblock `EXPANDABLE_KINDS` Z. 93-100):
```php
				// Idempotent by the unique index on file_id, and never a
				// downgrade: KIND_RANK in QueueMapper keeps the more expensive kind
				// when a row is already waiting, so an expansion cannot throw away
				// a pending content job.
				$moves = $kind === QueueMapper::KIND_CONTENT;
				$this->queueService->enqueueFile(
					(int)$entry->getId(),
					$storageId,
					$rootId,
					$moves ? max(0, (int)$entry->getSize()) : 0,
					true,
					$kind,
				);
```
Der Kommentar „never a downgrade“ muss mit der Änderung angepasst werden. Eingangsprüfung (Z. 128) bleibt.

---

### `php/tests/Unit/QueueMapperTest.php` (test)

**Analog:** dieselbe Datei. Simulierte Tabelle (Z. 30-60), Query-Builder-Attrappe mit `eq`/`neq`/`in` (Z. 62-130), Hilfe `row()` (Z. 165-172). Die Attrappe kennt `in` schon, also trägt sie den `$raise`-Zweig.

**Testform** (Z. 195-204):
```php
	public function testADeleteRowIsNeitherMovedNorCounted(): void {
		$this->row(3, QueueMapper::KIND_DELETE, false, 1);
		$before = $this->table[3];

		$requeued = $this->mapper()->requeueAs([3], QueueMapper::KIND_OCR);

		self::assertSame(0, $requeued);
		self::assertSame($before, $this->table[3]);
		self::assertSame([], $this->inserts);
	}
```
Neue Fälle (RESEARCH, Validation): freie `delete` wird `content`; beanspruchte `delete` wird `content` + `dirty`; `ocr` bleibt; `acl` wird gehoben; `storage_id`/`root_id` gesetzt; Gegenprobe: `enqueue(... content)` lässt `delete` stehen (Rot vor Grün). Achtung: `row()` setzt kein `locked_at`/`storage_id`; die Attrappe für `freeRowCondition` prüfen (die Bedingung kommt als Zeichenkette, nicht über `eq`), ggf. `row()` erweitern.

**Aufruf:** `scripts/dev/phpunit_docker.sh --filter QueueMapper` (Docker, D-20).

### `php/tests/Unit/FileEventListenerTest.php` (test)

**Analog** (Z. 60-71 Aufbau, 98-111 Konstruktor, 113-127 `file()`): `enqueueFile` wird als Callback in `$this->enqueued` gesammelt; Logger mit `never()` für `warning`/`error`:
```php
		$this->queueService->method('enqueueFile')->willReturnCallback(
			function (int $fileId, int $storageId, int $rootId, int $size, bool $isUpdate, string $kind = QueueMapper::KIND_CONTENT): void {
				$this->enqueued[] = [$fileId, $kind];
			},
		);
```
Für `enqueueRestoredFile` eine zweite Sammelliste (oder Marker im Tupel) anlegen, damit der Test zeigt, welcher Weg genommen wurde. Fall `NonExistingFile` als Ziel: hier muss der Logger genau einmal `warning` mit `['error' => <Klasse>]` sehen, also eigener Aufbau ohne `never()`. Positivkontrolle nach Muster `testWithPatternsOnlyAControlFileNextToItIsQueued` (Z. 138-146); Ausschluss bleibt wirksam nach Muster Z. 130-136 (T-10).

### `php/tests/Unit/SubtreeExpandJobTest.php` (test)

**Analog** (Z. 51-91 `job()` und `runJob()` per Reflection, 111-124 DataProvider):
```php
	#[DataProvider('kindsThatKeepTheVerdicts')]
	public function testABandOfAnotherKindForgetsNothing(string $kind): void {
		$this->runJob($this->job(), $kind);
		self::assertSame([501, 502, 503], array_column($this->enqueued, 0));
		self::assertSame([$kind, $kind, $kind], array_column($this->enqueued, 1));
		self::assertSame([], $this->forgotten);
	}
```
Neuer Fall: `content` geht über `enqueueRestoredFile`, `acl` und `delete` weiter über `enqueueFile`. Achtung: der bestehende DataProvider-Fall `content` erwartet heute `enqueueFile`; er wandert im selben Commit mit.

---

### `backend/tests/test_measurement_scripts.py` (guard, Baumhash)

**Analog** (Z. 1650-1656), Kommentar mit Messung und Positivkontrolle, dann die beiden Konstanten:
```python
# came or went. Remeasured on 2026-12-14 after the rebase onto 94e1920d. The recipe gave
# 65b995f8; the recipe over git archive of 94e1920d, the last commit on main before this change,
# gave 0e688578 with 148 files (positive control).
PHP_FILES_TODAY = 148
PHP_TREE_HASH_TODAY = "65b995f85849af675d29f33a339a8693082f32a6ae1429603c62f6bc5be80041"
```
Prüfung (Z. 3476-3478): `run_the_recipe(REPO_ROOT / "php", "**/*.php")`. Rechnen auf einem Spiegel ohne `php/tools/php-cs-fixer/vendor/` (RESEARCH „Die Baumhash-Regel“). `PHP_FILES_TODAY` wandert nur, wenn eine neue `.php`-Datei kommt (auch unter `php/tests`); unter Weg B mit nur erweiterten Tests bleibt sie 148. `PACKAGE_TREE_HASH_TODAY` bleibt (nichts unter `backend/src/findling`).

### `backend/tests/test_php_static_gates.py` (guard)

Nicht zu ändern, nur grün halten: `scan_psalm_sources` (Z. 284-291) verbietet `@psalm-suppress` und `@psalm-taint-escape` in `php/lib`; `test_the_analysed_php_files_suppress_nothing` (Z. 359-362).

### Neuer Wächter „kein `connectHook` unter php/“ (guard, static scan)

**Analog:** `backend/tests/test_php_acl_boundary.py`. Kommentar- und Literal-Stripper (Z. 102-119), Zähler (Z. 121-130), Quellenliste (Z. 132-137), Anti-Vakuum-Test (Z. 201-208), Selbsttest mit zweitem Aufrufer (Z. 236-263).
```python
def code_of(source: str) -> str:
    without_comments = _LINE_COMMENT.sub("", _BLOCK_COMMENT.sub("", source))

    return _SINGLE_QUOTED.sub("''", _DOUBLE_QUOTED.sub('""', without_comments))


def calls(source: str, name: str) -> int:
    return len(re.findall(r"->\s*" + re.escape(name) + r"\s*\(", code_of(source)))
```
Für `connectHook` ist der Aufruf statisch (`\OCP\Util::connectHook(`, `Util::connectHook(`), also das Muster auf `::\s*connectHook\s*\(` erweitern; zusätzlich `emitHook` und `OC_Hook::connect` zählen. Reichweite ganz `php/` außer `php/tools/**/vendor` (dort liegt fremder Code). Positivkontrolle wie `test_a_second_caller_in_a_second_file_is_reported`: gestagete Quelle mit einem `connectHook` muss genau einen Befund liefern; Kommentar/Zeichenkette nach Muster `test_a_name_in_a_docblock_or_a_string_is_not_a_call_site` (Z. 266-289). Eine eigene Datei unter `backend/tests` ändert keinen PHP-Baumhash.

### `php/tests/app-surface.json`

Unter Weg B unverändert: die Datei hält nur `IRegistrationContext`-Aufrufe aus `register()` (Kommentar Z. 1-4 der Datei). Neue öffentliche Methoden in Mapper oder Service tragen sich dort nicht ein.

---

### `scripts/ci/shared_storage_64.sh` (CI-Skript, neue Phase `restore`)

**Phasenliste und Prüfung** (Z. 101-118), hier `restore` in Vorgabe und `case` aufnehmen; ohne Verzweigung nach `EXPECT` (D-12, „nicht überspringbar“):
```bash
	PHASES="${PHASES:-setup guard upload reconcile evaluate realchange}"
	for phase in ${PHASES}; do
		case "${phase}" in
			setup | guard | upload | reconcile | evaluate | realchange) ;;
			*) fail "unknown phase '${phase}', expected setup, guard, upload, reconcile, evaluate or realchange" ;;
		esac
	done
```
**Pflicht-Erwartung nach Muster `EXPECT`** (Z. 106-110):
```bash
	: "${EXPECT:?EXPECT is required, loop or fixed}"
	case "${EXPECT}" in
		loop | fixed) ;;
		*) fail "EXPECT has to be loop or fixed, got '${EXPECT}'" ;;
	esac
```
**Dispatcher** (Z. 873-884): neuen Zweig `restore) phase_restore ;;` und die Schlusszeile um die neue Erwartung ergänzen.

**Phasenkopf und Gegenbeispiel** (Z. 799-804): `PHASE_CODE` je Phase eindeutig (realchange hat 7, `restore` braucht einen neuen Wert). Das `skipped` hier ist genau das, was die neue Phase NICHT haben darf:
```bash
phase_realchange() {
	PHASE_CODE=7
	if [ "${EXPECT}" != "fixed" ]; then
		log "realchange: only for EXPECT=fixed, skipped"
		return 0
	fi
```
**Löschen und Wiederherstellen per WebDAV** (Z. 816, 831-842), wörtlich wiederverwenden:
```bash
	dav "${MEMBERS[0]}" -X DELETE -o /dev/null "${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/T04/doc-1.txt"
	...
	listing=$(dav "${MEMBERS[0]}" -X PROPFIND -H 'Depth: 1' "${NC_URL}/remote.php/dav/trashbin/${MEMBERS[0]}/trash/" | tr -d '\r')
	item=$(printf '%s' "${listing}" | grep -o '<d:href>[^<]*</d:href>' | sed 's|<d:href>\(.*\)</d:href>|\1|' \
		| grep '/doc-1\.txt\.d[0-9]*$' | tail -n 1 || true)
	[ -n "${item}" ] || fail "realchange: T04/1 is not in the trash bin of member a"
	code=$(${CURL} -s -o /dev/null -w '%{http_code}' -u "${MEMBERS[0]}:${PASS}" -X MOVE \
		-H "Destination: ${NC_URL}/remote.php/dav/trashbin/${MEMBERS[0]}/restore/${item##*/}" \
		"${NC_URL}${item}")
	case "${code}" in
		201 | 204) ;;
		*) fail "realchange: the restore of T04/1 answered HTTP ${code}" ;;
	esac
```
**Helfer:** `diag()` (Z. 242-257, liefert `state deletedAt`; für D-11 um `indexedAt` und `attempts` erweitern, `unreadable 0` als Nicht-Urteil beibehalten), `hits()` (Z. 272-278), `fileid_of()` (Z. 266-270), `ncsql()` (Z. 182, für `SELECT kind FROM oc_findling_queue WHERE file_id = ...`), `backend_stop`/`backend_start quiet` (Z. 397, 415; Umschalter nur ohne `armed.marker`), `log_mark`/`log_since`/`log_between` (Z. 212-225). **Kein Abgleich:** Muster aus `one_round` (Z. 498-500) umgekehrt anwenden, also zwischen den Marken der Phase `grep -c 'reconcile round walked'` muss 0 sein:
```bash
		if [ "$(log_since "${mark}" | grep -c 'reconcile round walked' || true)" != "0" ]; then
			break
		fi
```
`wait_found` (Z. 783-797) ist für den Zwischenzustand NICHT ausreichend (Scheintreffer, D-11): erst urteilen, wenn die Queue-Zeile weg ist und danach ein `pass finished` mit `claimed>=1` steht, zweimal mit Abstand größer 120 s. Rückfallebene für den Release-Stand von groupfolders: `one_round` (Z. 485-507) danach. Dritter Nutzer ohne Gruppe für die Negativprobe (D-07) in `phase_setup` (ab Z. 520) nach dem Muster der zwei Mitglieder anlegen.

### `.github/workflows/shared-storage-64.yml` (CI-Config)

**Analog:** derselbe Job. Eingaben (Z. 27-45) nach Muster `expect` um die Restore-Erwartung und die groupfolders-Quelle ergänzen; Push-Pfade (Z. 46-57) um `.github/actions/setup-test-nc/action.yml` ergänzen, falls die Action geändert wird (Falle 1 in RESEARCH). Matrix (Z. 67-77) heute `stable33`/`stable35`; stable34 nur, wenn die schwere Strecke dadurch nicht länger wird (D-12), sonst leichter eigener Auftrag. Schrittaufruf (Z. 113-129):
```yaml
      - name: Set up the test Nextcloud with Team folders and register the ExApp
        uses: ./findling-harness/.github/actions/setup-test-nc
        with:
          server-version: ${{ matrix.server-version }}
          php-version: ${{ matrix.php-version }}
          exapp-secret: ${{ env.EXAPP_SECRET }}
          exapp-port: ${{ env.EXAPP_PORT }}
          install-groupfolders: 'true'
      ...
      - name: Ten Team Folders on one storage, guards, rounds and evaluation
        env:
          EXPECT: ${{ inputs.expect || 'fixed' }}
          NC_URL: 'http://localhost:8080'
          OCC: './occ'
          SRC: findling-src
          TAG: 'ci'
        run: bash findling-harness/scripts/ci/shared_storage_64.sh
```
Checkout-Muster mit fester SHA und `persist-credentials: false` (Z. 89-111) gilt auch für einen groupfolders-Checkout (T-13).

### `.github/actions/setup-test-nc/action.yml` (CI-Config, versioniert, echter Pfad)

**Eingabe nach Muster** (Z. 89-98) und **Eingabeprüfung** (Z. 124-150, `case ... true|false`). **Installationsschritt** (Z. 355-384):
```yaml
    - name: Install the Team folders app
      if: inputs.install-groupfolders == 'true'
      shell: bash
      env:
        SERVER_VERSION: ${{ inputs.server-version }}
        RUNNER_TEMP_DIR: ${{ runner.temp }}
      run: |
        if ./occ app:install groupfolders --force; then
          echo "groupfolders came from the app store"
        else
          case "${SERVER_VERSION}" in
            stable32) tag='v20.1.18' ;;
            stable33) tag='v21.0.15' ;;
            stable34) tag='v22.0.6' ;;
            stable35) tag='v23.0.2' ;;
            ...
          curl -sfSL -o "${RUNNER_TEMP_DIR}/groupfolders.tar.gz" \
            "https://github.com/nextcloud-releases/groupfolders/releases/download/${tag}/groupfolders-${tag}.tar.gz"
          tar -xzf "${RUNNER_TEMP_DIR}/groupfolders.tar.gz" -C apps
        fi
        ./occ app:enable -f groupfolders
        ./occ app:list | grep -A2 groupfolders || true
```
Für D-12 muss der Store-Weg für die Probe abschaltbar sein (er wandert mit dem nächsten Release von selbst): fester Release-Tarball (21.0.17, 22.0.8, 23.0.3; A-04 ungeprüft) oder Zweigkopf per SHA (`ee4447ac`, `df8b7e9a`, `ae94cacc`). Leer gleich heutiges Verhalten, damit andere Aufrufer unberührt bleiben. Signal-Detektor (D-14) nach `app:enable`: `grep -c "'post_restore'"` und `grep -c 'new NodeRestoredEvent'` in `apps/groupfolders/lib/Trash/TrashBackend.php`.

### `backend/tests/test_shared_storage_steps.py` (guard)

**Textwächter einer Phase** (Z. 385-396):
```python
def test_the_real_changes_delete_restore_and_move() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    body = text[text.index("phase_realchange() {") :]
    assert '-X DELETE -o /dev/null "${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/T04/doc-1.txt"' in body
    assert "/remote.php/dav/trashbin/${MEMBERS[0]}/restore/" in body
    ...
    # Only for the candidate: v1.7.1 has nothing to prove there.
    assert 'if [ "${EXPECT}" != "fixed" ]; then' in body
```
Für `phase_restore` umgekehrt: kein `skipped`, keine Verzweigung nach `EXPECT`, Phase in der Vorgabeliste, Pflichtprüfung der neuen Erwartung, Negativprobe mit drittem Nutzer, keine `reconcile round walked` zwischen den Marken.
**Matrix** (Z. 458-463) wandert mit, falls stable34 in die Matrix kommt:
```python
    assert {entry["server-version"]: entry["php-version"] for entry in include} == {
        "stable33": "8.2",
        "stable35": "8.3",
    }
```
**Eingaben** (Z. 466-470), **Checkouts** (Z. 473-490, `persist-credentials` überall `False`), **Push-Pfade** (Z. 493-505), **Fallback der Action** (Z. 515-517, Regex auf `stable35) tag='v23\.\d+\.\d+' ;;`). **Positivkontrolle mit gestageter Skriptkopie** (Z. 115-119, 207-213): `without_guard` schneidet einen Block heraus und verlangt Befunde; für die neue Phase analog eine Kopie ohne `restore` in der Liste.

### Leichter Auftrag Nextcloud 33, 34, 35 (CI-Config)

**Analog:** `.github/workflows/rc-version-proof.yml`, Job `a6-companion` (Z. 80-130): Matrix nur über `server-version`, `fail-fast: false`, `setup-test-nc` mit `register-exapp: 'false'`, eigene Schritte danach.
```yaml
  a6-companion:
    name: a6-companion ${{ matrix.server-version }}
    runs-on: ubuntu-24.04
    timeout-minutes: 40
    strategy:
      fail-fast: false
      matrix:
        server-version: [stable33, stable34]
    env:
      # setup-test-nc requires both inputs even when no ExApp is registered.
      EXAPP_SECRET: '12345'
      EXAPP_PORT: '10035'
    steps:
      - name: Check out nextcloud/server
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
          repository: nextcloud/server
          ref: ${{ matrix.server-version }}
          submodules: recursive
      ...
      - name: Set up the test Nextcloud without registering the ExApp
        uses: ./findling-src/.github/actions/setup-test-nc
        with:
          server-version: ${{ matrix.server-version }}
          php-version: '8.2'
          ...
          register-exapp: 'false'
```
stable35 braucht PHP 8.3 (Kommentar shared-storage-64.yml Z. 71-73): `include` mit `php-version` statt fester `'8.2'`. Prüfungen: `occ app:disable files_trashbin`, Findling aktiv, `data/nextcloud.log` ohne `Error during app service registration`. Ob als Job in `shared-storage-64.yml` oder eigener Datei: Größengrenze `backend/tests/test_workflow_size.py` beachten (Kommentar Z. 17-18 der Workflow-Datei); workflow-lint (zizmor, actionlint) prüft die Pins.

---

### `docs/reconcile.md` (Doku, DOCS-05)

**Analog:** Abschnitt Z. 451-488. Stil: fette Satzanfänge als Absatzköpfe, Messung als datierte Tabelle, die Grenze am Schluss:
```markdown
**Was sofort passiert.** `NodeRestoredEvent` trifft die Companion-App. Für eine
einzelne Datei reiht sie eine Inhaltsaufgabe ein, für einen Ordner denselben
Teilbaum-Job, ...

**Gemessen am 03.09.2026** auf einer lokalen Instanz (Ordner mit drei Dateien,
Warteschlange vorher leer, kein Abgleich angestoßen):

| Schritt | Zeilen in der Warteschlange |
|---|---|
| Ordner gelöscht, Teilbaum abgearbeitet | 4 mal `delete` |
```
Ergänzen, nicht umschreiben (RESEARCH): Team Folder mit Versionsangaben (Ereignis ab dem ersten Release mit #5325 bis #5327, darunter 21.0.17, 22.0.8, 23.0.3 nur über den Abgleich, Stunde 2 UTC, höchstens einmal je 24 Stunden), Zwischenzustand (Wiederherstellung schlägt wartende Löschung), Ordnerfall, neue Messtabelle mit Datum. Nur deutsche Fassung vorhanden.

### `48-NOTIZ-GROUPFOLDERS.md` (RUECK-03) und `48-FREIGABEN.md`

**Analog Notiz:** `.planning/phases/47-findling-1-7-2/47-ISSUES-SPAETER.md` (Kopf mit Herkunft und Owner-Entscheid, dann je Punkt Befund als Stichpunkte mit Fundstellen). Kopf, Z. 1-3:
```markdown
# Phase 47: Issue-Entwürfe für später (Rückschnitt E-47-12)

Entwürfe auf Englisch, NICHT auf GitHub angelegt. Anlegen nur mit eigener Owner-Freigabe je Issue (B2, B7). Herkunft: Owner-Entscheid E-47-12 vom 02.12.2026 (47-RUECKSCHNITT.md); die Belege stehen in 47-RUECKSCHNITT-SUMMARY.md.
```
Für 48 auf Deutsch, ausdrücklich kein Bericht (Duplikat von groupfolders #5218), Inhalt aus 48-UPSTREAM-PRUEFUNG.md plus Messergebnis je Version (Version, Fundstelle `TrashBackend.php`, Zeitpunkt; D-14).

**Analog Freigaben:** `.planning/phases/47-findling-1-7-2/47-FREIGABEN.md`, Z. 1-5 (Formatzeile) und Beispielzeilen:
```markdown
Format je Zeile: `Freigabe <Gegenstand> 47-NN: <Owner-Zitat> (<JJJJ-MM-TT HH:MM>, <Kanal>) Entscheid: ja|nein` bzw. `Entscheid <Name> 47-NN: <Owner-Zitat> (<JJJJ-MM-TT HH:MM>, <Kanal>) Entscheid: <Wert>`. Zeiten in UTC. Eine Freigabe deckt genau ihren Gegenstand und verbraucht sich (B2 in 47-VORGABEN.md); sie wird unmittelbar vor genau dieser Ausführung gefragt und geschrieben, keine Sammelfreigaben.
...
Freigabe Dispatch shared-storage-loop 47-11: Go (2026-12-03 01:50, Claude-Code-Chat) Entscheid: ja
```
Erste Zeilen für 48: der Entscheid Weg B vom 23.12.2026 und die Vertretungsentscheide D-03 bis D-06, D-10, D-12, D-15, D-22 als „vom Owner zu bestätigen“.

## Shared Patterns

### Fehler und Protokoll ohne Pfad
**Quelle:** `php/lib/Listener/FileEventListener.php` Z. 150-156 (`'error' => get_class($e)`). **Gilt für:** Listener, Job, jede neue Protokollzeile. Wächter: `test_phase33_audit.py` (Log-Variablen in `FileEventListener.php`, `SubtreeExpandJob.php`, `QueueService.php`).

### Datenbank entscheidet das Rennen
**Quelle:** `QueueMapper::enqueue` Z. 199-216 (Docblock) und Z. 228-245. **Gilt für:** `enqueueRestored`; kein Vorab-SELECT, `insertIgnoreConflict` plus bedingte Updates.

### Rot vor Grün mit gestageter Kopie
**Quelle:** `test_php_acl_boundary.py` Z. 251-263, `test_shared_storage_steps.py` Z. 207-213. **Gilt für:** jeden neuen Python-Wächter (connectHook, Phase `restore`, Matrix).

### Baumhash im selben Commit
**Quelle:** `test_measurement_scripts.py` Z. 1650-1656 (Kommentarblock mit Messung und Positivkontrolle über `git archive`). **Gilt für:** jeden Commit unter `php/`.

### CI-Checkouts
**Quelle:** `shared-storage-64.yml` Z. 89-111: Aktion per SHA mit Versionskommentar, `persist-credentials: false`, Server-Checkout zuerst. **Gilt für:** groupfolders-Checkout, leichter Auftrag.

## No Analog Found

| Datei/Teil | Rolle | Datenfluss | Grund |
|---|---|---|---|
| Entfernen eines wartenden Lösch-Teilbaum-Jobs beim Wiederherstellen eines Ordners (D-05) | listener/job | event-driven | Kein Aufruf von `IJobList::remove`/`has` im Repo für `SubtreeExpandJob`; nur `add` (FileEventListener.php:337-345). Die Planung muss den Weg aus der OCP-Schnittstelle ableiten oder es als Restrisiko mit Test führen |

## Metadata

**Analog search scope:** `php/lib/{Db,Service,Listener,BackgroundJobs}`, `php/tests/Unit`, `backend/tests`, `scripts/ci`, `.github/workflows`, `.github/actions/setup-test-nc`, `docs/reconcile.md`, `.planning/phases/47-findling-1-7-2`
**Files scanned:** etwa 25
**Pattern extraction date:** 2026-12-23
