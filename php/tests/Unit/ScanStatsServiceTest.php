<?php

declare(strict_types=1);

namespace OCA\Findling\Tests\Unit;

use OCA\Findling\Service\ScanStatsService;
use OCP\AppFramework\Utility\ITimeFactory;
use OCP\DB\IResult;
use OCP\DB\QueryBuilder\IExpressionBuilder;
use OCP\DB\QueryBuilder\IFunctionBuilder;
use OCP\DB\QueryBuilder\IQueryBuilder;
use OCP\DB\QueryBuilder\IQueryFunction;
use OCP\IDBConnection;
use PHPUnit\Framework\Attributes\CoversClass;
use PHPUnit\Framework\MockObject\MockObject;
use PHPUnit\Framework\TestCase;
use Psr\Log\LoggerInterface;

/**
 * The denominator of the coverage figure, per counting key (plan 39-01, Weg C).
 *
 * totals() answers twice since this plan: the eight keys of 1.5 on the top level,
 * ungrouped and unchanged, and the same eight keys under ``grouped``, where every
 * group of storages that show one tree counts once, through its representative.
 * Which of the two the page shows is decided by AdminViewService once the
 * container answered; this file holds the arithmetic.
 *
 * The database is a small fake over findling_scan_stats: every query is answered
 * out of the rows below, filtered by the IN band it was given, so a forgotten
 * band or a wrong column shows up as a wrong sum.
 */
#[CoversClass(ScanStatsService::class)]
final class ScanStatsServiceTest extends TestCase {
	private IDBConnection&MockObject $db;

	/** Rows of findling_scan_stats by storage id. @var array<int, array<string, mixed>> */
	private array $rows = [];

	/** The size of the IN band of every executed query. @var list<int> */
	private array $bands = [];

	private int $opened = 0;
	private int $closed = 0;

	protected function setUp(): void {
		parent::setUp();

		$this->db = $this->createMock(IDBConnection::class);
		$this->db->method('getQueryBuilder')->willReturnCallback(fn (): IQueryBuilder => $this->queryBuilder());
	}

	private function queryBuilder(): IQueryBuilder {
		$ints = null;

		$qb = $this->createMock(IQueryBuilder::class);
		$expr = $this->createMock(IExpressionBuilder::class);
		$expr->method('in')->willReturn('storage_id IN (:p)');

		$qb->method('select')->willReturnSelf();
		$qb->method('from')->willReturnSelf();
		$qb->method('where')->willReturnSelf();
		$qb->method('andWhere')->willReturnSelf();
		$qb->method('expr')->willReturn($expr);
		$qb->method('createNamedParameter')->willReturnCallback(
			static function (mixed $value, mixed $type = null) use (&$ints): string {
				if ($type === IQueryBuilder::PARAM_INT_ARRAY) {
					$ints = $value;
				}

				return ':p';
			},
		);
		$qb->method('executeQuery')->willReturnCallback(function () use (&$ints): IResult {
			self::assertIsArray($ints, 'every query of totals carries its band as an int array');
			$this->bands[] = count($ints);

			$rows = [];
			foreach ($ints as $storageId) {
				if (isset($this->rows[$storageId])) {
					$rows[] = $this->rows[$storageId];
				}
			}

			return $this->resultOf($rows);
		});

		return $qb;
	}

	/** @param list<array<string, mixed>> $rows */
	private function resultOf(array $rows): IResult {
		$this->opened++;
		$result = $this->createMock(IResult::class);
		$result->method('fetch')->willReturnCallback(static function () use (&$rows): mixed {
			$row = array_shift($rows);

			return $row ?? false;
		});
		$result->method('closeCursor')->willReturnCallback(function (): bool {
			$this->closed++;

			return true;
		});

		return $result;
	}

	private function service(): ScanStatsService {
		return new ScanStatsService(
			$this->db,
			$this->createMock(ITimeFactory::class),
			$this->createMock(LoggerInterface::class),
		);
	}

	/** One row as the database hands it out: strings, and null for an open mount. */
	private function row(int $storageId, int $filesSeen, bool $finished, int $overCap = 0, int $excluded = 0): void {
		$this->rows[$storageId] = [
			'storage_id' => (string)$storageId,
			'files_seen' => (string)$filesSeen,
			'bytes_seen' => (string)($filesSeen * 1000),
			'ocr_candidates' => '1',
			'pdf_seen' => '2',
			'over_cap' => (string)$overCap,
			'excluded' => (string)$excluded,
			'finished_at' => $finished ? '2026-10-28 12:00:00' : null,
		];
	}

	/** @return array<string, int> */
	private static function eight(int $files, int $bytes, int $ocr, int $pdf, int $overCap, int $excluded, int $total, int $finished): array {
		return [
			'filesSeen' => $files,
			'bytesSeen' => $bytes,
			'ocrCandidates' => $ocr,
			'pdfSeen' => $pdf,
			'overCap' => $overCap,
			'excluded' => $excluded,
			'mountsTotal' => $total,
			'mountsFinished' => $finished,
		];
	}

	public function testWithoutGroupsBothSetsAreTheFigureOfOneFive(): void {
		$this->row(5, 40, true, 3, 1);
		$this->row(17, 100, true);
		$this->row(31, 100, false);

		$totals = $this->service()->totals([5, 17, 31, 99]);

		$expected = self::eight(240, 240_000, 3, 6, 3, 1, 3, 2);
		foreach ($expected as $key => $value) {
			self::assertSame($value, $totals[$key], $key);
		}
		self::assertSame($expected, $totals['grouped']);
		self::assertSame([], $totals['leftOutStorageIds']);
		self::assertSame(0, $totals['groupsApplied']);
		self::assertSame([4], $this->bands, 'one query per band');
		self::assertSame($this->opened, $this->closed, 'every cursor is closed');
	}

	public function testAGroupCountsOnceThroughItsRepresentative(): void {
		// One share for two users, both counted through, plus a home.
		$this->row(5, 40, true);
		$this->row(17, 100, true);
		$this->row(31, 100, true);

		$totals = $this->service()->totals([5, 17, 31], [[17, 31]]);

		self::assertSame(240, $totals['filesSeen'], 'the top level stays ungrouped');
		self::assertSame(3, $totals['mountsTotal']);
		self::assertSame(self::eight(140, 140_000, 2, 4, 0, 0, 2, 2), $totals['grouped']);
		self::assertSame([31], $totals['leftOutStorageIds']);
		self::assertSame(1, $totals['groupsApplied']);
	}

	public function testTheRepresentativeIsTheMemberWithTheMostFilesSeen(): void {
		// Plan 41-02 (D-41-10, issue #25): both are through, 9 sees four times
		// the files of 5. Before, the smallest finished id represented and the
		// grouped figure shrank to the smallest mount of the share.
		$this->row(5, 28_000, true);
		$this->row(9, 112_000, true);

		$totals = $this->service()->totals([5, 9], [[5, 9]]);

		self::assertSame(self::eight(112_000, 112_000_000, 1, 2, 0, 0, 1, 1), $totals['grouped']);
		self::assertSame([5], $totals['leftOutStorageIds']);
	}

	public function testAnUnfinishedMemberWithMoreFilesSeenStillRepresents(): void {
		// 9 is still walking and already sees more than 5 has in all: 9
		// represents, and the grouped figure is provisional because of it.
		$this->row(5, 28_000, true);
		$this->row(9, 112_000, false);

		$totals = $this->service()->totals([5, 9], [[5, 9]]);

		self::assertSame(self::eight(112_000, 112_000_000, 1, 2, 0, 0, 1, 0), $totals['grouped']);
		self::assertSame([5], $totals['leftOutStorageIds']);
	}

	public function testEqualFilesSeenPrefersFinishedThenTheSmallestId(): void {
		// 17, 31 and 40 see 100 files each, 17 is still walking: of the two
		// finished ones the smaller id, 31, represents.
		$this->row(17, 100, false);
		$this->row(31, 100, true);
		$this->row(40, 100, true);

		$totals = $this->service()->totals([17, 31, 40], [[40, 17, 31]]);

		self::assertSame(self::eight(100, 100_000, 1, 2, 0, 0, 1, 1), $totals['grouped']);
		self::assertSame([17, 40], $totals['leftOutStorageIds']);

		// Two walking members with the same count: the smaller id.
		$this->rows = [];
		$this->row(17, 100, false);
		$this->row(31, 100, false);

		$walking = $this->service()->totals([17, 31], [[31, 17]]);

		self::assertSame([31], $walking['leftOutStorageIds']);
	}

	public function testWithoutCountedMembersTheSmallestMemberRepresents(): void {
		// None of 9, 12 and 17 has a row yet: 9 represents, the fallback of 1.6.
		$totals = $this->service()->totals([9, 12, 17], [[17, 12, 9]]);

		self::assertSame(self::eight(0, 0, 0, 0, 0, 0, 0, 0), $totals['grouped']);
		self::assertSame([12, 17], $totals['leftOutStorageIds']);
	}

	public function testTheIssue25SharesGiveTheLargerDenominator(): void {
		// The topology of issue #25 (D-41-11): four shares of one SMB server,
		// mounted once per user, every member through. The members of the
		// archive share see between 28 303 and 112 053 files. With the smallest
		// finished id as representative the grouped denominator came out at
		// 178 551 (the figure of the issue); the largest member of each share
		// gives 246 053. The 113 851 left out documents the container counts
		// for these members are the real-size case of test_phase40_audit.py.
		$shares = [
			[11 => 44_551, 12 => 28_303, 13 => 112_053, 14 => 87_000],
			[21 => 52_000, 22 => 51_800, 23 => 49_000],
			[31 => 46_000, 32 => 45_500],
			[41 => 36_000, 42 => 35_000],
		];
		$mounted = [];
		$groups = [];
		foreach ($shares as $members) {
			foreach ($members as $storageId => $filesSeen) {
				$this->row($storageId, $filesSeen, true);
				$mounted[] = $storageId;
			}
			$groups[] = array_keys($members);
		}

		$totals = $this->service()->totals($mounted, $groups);

		self::assertSame(246_053, $totals['grouped']['filesSeen']);
		self::assertSame(4, $totals['grouped']['mountsTotal']);
		self::assertSame(4, $totals['groupsApplied']);
		self::assertSame([11, 12, 14, 22, 23, 32, 42], $totals['leftOutStorageIds']);
		self::assertSame(array_sum(array_map('array_sum', $shares)), $totals['filesSeen'], 'the top level stays ungrouped');
	}

	public function testMembersOutsideTheMountListTakeNoPart(): void {
		// 31 is grouped with 17 but no longer mounted: nothing is left out.
		$this->row(17, 100, true);
		$this->row(31, 100, true);

		$totals = $this->service()->totals([17], [[17, 31]]);

		self::assertSame(self::eight(100, 100_000, 1, 2, 0, 0, 1, 1), $totals['grouped']);
		self::assertSame([], $totals['leftOutStorageIds']);
		self::assertSame(0, $totals['groupsApplied']);
	}

	public function testANothingMountedAnswerIsZerosAndAsksNothing(): void {
		$this->db->expects(self::never())->method('getQueryBuilder');

		$totals = $this->service()->totals([], [[1, 2]]);

		self::assertSame(self::eight(0, 0, 0, 0, 0, 0, 0, 0), $totals['grouped']);
		self::assertSame(0, $totals['filesSeen']);
		self::assertSame(0, $totals['mountsTotal']);
		self::assertSame([], $totals['leftOutStorageIds']);
	}

	public function testSixHundredStoragesAreAskedInTwoBands(): void {
		foreach (range(1, 600) as $storageId) {
			$this->row($storageId, 1, true);
		}

		$totals = $this->service()->totals(range(1, 600), [range(101, 600)]);

		self::assertSame(600, $totals['filesSeen']);
		self::assertSame(101, $totals['grouped']['filesSeen']);
		self::assertSame(101, $totals['grouped']['mountsTotal']);
		self::assertCount(499, $totals['leftOutStorageIds']);
		self::assertSame([500, 100], $this->bands);
	}

	// -- groupParts, the PHP part of the per document denominator (plan 43-05) --

	/** The topology of backend/tests/fixtures/coverage_topology.json, its scanStats. */
	private function topologyRows(): void {
		$this->row(11, 12, true, 1, 1);
		$this->row(12, 10, true, 0, 1);
		$this->row(13, 7, true);
		$this->row(21, 9, false);
		$this->row(22, 6, true);
		$this->row(31, 8, true);
		$this->row(32, 2, true);
	}

	public function testGroupPartsCountThroughTheRepresentativeWithItsOwnRefusedFiles(): void {
		$this->topologyRows();

		$parts = $this->service()->groupParts(
			[11, 12, 13, 21, 22, 31, 32, 33],
			[[11, 12, 13], [21, 22]],
			[11 => 1, 12 => 1, 22 => 1, 31 => 1],
		);

		// Group 0: 11 sees the most, 12 - 1 - 1 - 1 = 9; refused of 12 stays
		// out, it is no representative. Group 1: 21 (9 > 6), nothing refused.
		self::assertSame([9, 9], $parts['groups']);
		self::assertSame([11, 21], $parts['representatives']);
		// 31: 8 - 1; 32: 2; 33 has no row and is a single storage with nought.
		self::assertSame([31 => 7, 32 => 2, 33 => 0], $parts['singles']);
		self::assertSame(2, $parts['refused']);
	}

	public function testGroupPartsIgnoreRefusedFilesOfAStorageOutsideTheMountList(): void {
		$this->topologyRows();

		$with = $this->service()->groupParts([11, 12, 13, 31], [[11, 12, 13]], [11 => 1, 31 => 1, 41 => 50]);

		self::assertSame([9], $with['groups']);
		self::assertSame([31 => 7], $with['singles']);
		self::assertSame(2, $with['refused']);
	}

	public function testGroupPartsHaveNoLeaveOutSubtraction(): void {
		$this->row(1, 100, true);
		$this->row(2, 100, true);

		// Two members of one share: the part is the representative's 100 and
		// not 100 minus anything of the other member (W9).
		$parts = $this->service()->groupParts([1, 2], [[1, 2]], []);

		self::assertSame([100], $parts['groups']);
		self::assertSame([], $parts['singles']);
	}

	public function testGroupPartsNeverGoBelowNought(): void {
		$this->row(5, 3, true, 2, 2);

		$parts = $this->service()->groupParts([5], [], [5 => 4]);

		self::assertSame([5 => 0], $parts['singles']);
	}

	public function testGroupPartsWithoutMountsAskNothing(): void {
		$this->db->expects(self::never())->method('getQueryBuilder');

		$parts = $this->service()->groupParts([], [], []);

		self::assertSame(['groups' => [], 'singles' => [], 'refused' => 0, 'representatives' => []], $parts);
	}

	public function testPartsOfKeepThePositionOfAGroupWithoutMountedMembers(): void {
		$parts = ScanStatsService::partsOf([1], [1 => ['filesSeen' => 4, 'overCap' => 0, 'excluded' => 0, 'finished' => true]], [[7, 8], [1, 9]], []);

		// The first group has no mounted member: nought in its position, so
		// the n-th part still belongs to the n-th group of the body.
		self::assertSame([0, 4], $parts['groups']);
		self::assertSame([], $parts['singles']);
	}

	public function testGroupPartsAndTotalsNameTheSameRepresentative(): void {
		$this->row(1, 50, false);
		$this->row(2, 50, true);
		$this->row(3, 10, true);

		$totals = $this->service()->totals([1, 2, 3], [[1, 2, 3]]);
		$parts = $this->service()->groupParts([1, 2, 3], [[1, 2, 3]], []);

		// Equal files seen prefer the finished member in both.
		self::assertSame([1, 3], $totals['leftOutStorageIds']);
		self::assertSame([2], $parts['representatives']);
	}

	// -- the counters per mount (issue #64, E-47-04, E-47-10) -------------------
	//
	// Team Folders in the root jail of groupfolders share one storage, ten
	// mounts with ten roots. Up to 1.7.1 the counters were keyed by the storage
	// alone: every crawl chain of a Team Folder that started at last_file_id 0
	// set the row of the whole storage back to zero, and every recount chain
	// overwrote it with the figures of its own folder. The tests below run on a
	// small in-memory database that understands the statements of the service
	// (update, select, insertIgnoreConflict on both tables), so a wrong key
	// shows up as a wrong sum and not as a wrong mock expectation.

	/** The tables of the in-memory database, by name. @var array<string, list<array<string, mixed>>> */
	private array $tables = [];

	/** Every write as [table, kind], in order. @var list<array{string, string}> */
	private array $writes = [];

	private const LEGACY = 'findling_scan_stats';
	private const MOUNTS = 'findling_scan_mounts';
	private const NOW = 1_800_000_000;

	/** The primary key of a table of the in-memory database. @return list<string> */
	private static function keyOf(string $table): array {
		return $table === self::MOUNTS ? ['storage_id', 'root_id'] : ['storage_id'];
	}

	/**
	 * A connection over $this->tables. Conditions are eq, in and isNotNull,
	 * joined by AND; a set is a value or the addition of a parameter to the
	 * column (IFunctionBuilder::add), exactly what the service sends.
	 */
	private function memoryDb(): IDBConnection {
		$db = $this->createMock(IDBConnection::class);
		$db->method('getQueryBuilder')->willReturnCallback(fn (): IQueryBuilder => $this->memoryQueryBuilder());
		$db->method('insertIgnoreConflict')->willReturnCallback(function (string $table, array $values): int {
			$this->tables[$table] ??= [];
			foreach ($this->tables[$table] as $row) {
				$same = true;
				foreach (self::keyOf($table) as $column) {
					$same = $same && (string)$row[$column] === (string)($values[$column] ?? '');
				}
				if ($same) {
					return 0;
				}
			}
			$this->tables[$table][] = array_merge([
				'files_seen' => 0, 'bytes_seen' => 0, 'ocr_candidates' => 0, 'pdf_seen' => 0,
				'over_cap' => 0, 'excluded' => 0, 'cursor_file_id' => 0, 'finished_at' => null,
			], $values);
			$this->writes[] = [$table, 'insert'];

			return 1;
		});

		return $db;
	}

	private function memoryQueryBuilder(): IQueryBuilder {
		$state = ['kind' => 'select', 'table' => '', 'sets' => [], 'conditions' => [], 'params' => []];
		$functions = [];

		$expr = $this->createMock(IExpressionBuilder::class);
		$condition = static function (array $condition) use (&$state): string {
			$state['pending'][] = $condition;

			return 'condition#' . (count($state['pending']) - 1);
		};
		$expr->method('eq')->willReturnCallback(static function (string $column, mixed $param) use (&$state, $condition): string {
			return $condition(['eq', $column, $state['params'][$param] ?? $param]);
		});
		$expr->method('in')->willReturnCallback(static function (string $column, mixed $param) use (&$state, $condition): string {
			return $condition(['in', $column, $state['params'][$param] ?? $param]);
		});
		$expr->method('isNotNull')->willReturnCallback(static fn (string $column): string => $condition(['notnull', $column, null]));

		$func = $this->createMock(IFunctionBuilder::class);
		$func->method('add')->willReturnCallback(function (mixed $column, mixed $param) use (&$state, &$functions): IQueryFunction {
			$function = $this->createMock(IQueryFunction::class);
			$functions[spl_object_id($function)] = ['add', $state['params'][$param] ?? 0];

			return $function;
		});

		$qb = $this->createMock(IQueryBuilder::class);
		$qb->method('expr')->willReturn($expr);
		$qb->method('func')->willReturn($func);
		$qb->method('select')->willReturnSelf();
		$qb->method('setMaxResults')->willReturnSelf();
		$qb->method('from')->willReturnCallback(static function (string $table) use ($qb, &$state): IQueryBuilder {
			$state['table'] = $table;

			return $qb;
		});
		$qb->method('update')->willReturnCallback(static function (string $table) use ($qb, &$state): IQueryBuilder {
			$state['kind'] = 'update';
			$state['table'] = $table;

			return $qb;
		});
		$qb->method('createNamedParameter')->willReturnCallback(static function (mixed $value) use (&$state): string {
			$name = ':p' . count($state['params']);
			$state['params'][$name] = $value instanceof \DateTimeInterface ? $value->format('Y-m-d H:i:s') : $value;

			return $name;
		});
		$qb->method('set')->willReturnCallback(static function (string $column, mixed $value) use ($qb, &$state, &$functions): IQueryBuilder {
			$state['sets'][$column] = is_object($value)
				? ($functions[spl_object_id($value)] ?? ['value', null])
				: ['value', array_key_exists((string)$value, $state['params']) ? $state['params'][$value] : $value];

			return $qb;
		});
		$where = static function (mixed $token) use ($qb, &$state): IQueryBuilder {
			$index = (int)substr((string)$token, strlen('condition#'));
			$state['conditions'][] = $state['pending'][$index];

			return $qb;
		};
		$qb->method('where')->willReturnCallback($where);
		$qb->method('andWhere')->willReturnCallback($where);

		$qb->method('executeStatement')->willReturnCallback(function () use (&$state): int {
			self::assertSame('update', $state['kind']);
			$hits = 0;
			foreach ($this->tables[$state['table']] ?? [] as $index => $row) {
				if (!self::rowMatches($row, $state['conditions'])) {
					continue;
				}
				foreach ($state['sets'] as $column => [$kind, $value]) {
					$row[$column] = $kind === 'add' ? (int)$row[$column] + (int)$value : $value;
				}
				$this->tables[$state['table']][$index] = $row;
				$hits++;
			}
			$this->writes[] = [$state['table'], 'update'];

			return $hits;
		});
		$qb->method('executeQuery')->willReturnCallback(function () use (&$state): IResult {
			$rows = [];
			foreach ($this->tables[$state['table']] ?? [] as $row) {
				if (self::rowMatches($row, $state['conditions'])) {
					$rows[] = $row;
				}
			}

			return $this->resultOf($rows);
		});

		return $qb;
	}

	/**
	 * @param array<string, mixed> $row
	 * @param list<array{string, string, mixed}> $conditions
	 */
	private static function rowMatches(array $row, array $conditions): bool {
		foreach ($conditions as [$kind, $column, $value]) {
			$ok = match ($kind) {
				'eq' => (string)($row[$column] ?? '') === (string)$value,
				'in' => in_array((int)($row[$column] ?? 0), array_map(intval(...), (array)$value), true),
				'notnull' => ($row[$column] ?? null) !== null,
			};
			if (!$ok) {
				return false;
			}
		}

		return true;
	}

	private function memoryService(): ScanStatsService {
		$time = $this->createMock(ITimeFactory::class);
		$time->method('getDateTime')->willReturn(new \DateTime('@' . self::NOW));

		return new ScanStatsService($this->memoryDb(), $time, $this->createMock(LoggerInterface::class));
	}

	/** A finished row of the table of 1.7.1, as an update from 1.7.1 leaves it behind. */
	private function legacyRow(int $storageId, int $filesSeen): void {
		$this->tables[self::LEGACY][] = [
			'storage_id' => $storageId, 'files_seen' => $filesSeen, 'bytes_seen' => $filesSeen * 10,
			'ocr_candidates' => 0, 'pdf_seen' => 0, 'over_cap' => 0, 'excluded' => 0,
			'cursor_file_id' => 9000, 'finished_at' => '2026-11-30 12:00:00', 'updated_at' => '2026-11-30 12:00:00',
		];
	}

	/** One whole crawl chain of one mount: begin at last_file_id 0, two bands, the end. */
	private static function crawl(ScanStatsService $service, int $storageId, int $rootId, int $filesSeen): void {
		$service->beginMount($storageId, $rootId);
		$half = intdiv($filesSeen, 2);
		$service->add($storageId, $rootId, $half, $half * 10, 0, 0, 0, 0, 100);
		$service->add($storageId, $rootId, $filesSeen - $half, ($filesSeen - $half) * 10, 0, 0, 0, 0, 200);
		$service->finishMount($storageId, $rootId, 200);
	}

	public function testTwoChainsOnOneStorageAddUp(): void {
		// The core case of issue #64: Team Folder 11 is counted through, then
		// the chain of Team Folder 12 begins at last_file_id 0 on the same
		// storage. Up to 1.7.1 that begin set the one row of storage 1 back to
		// zero, and the figure ended with the 20 files of folder 12 alone.
		$service = $this->memoryService();

		self::crawl($service, 1, 11, 30);
		$service->beginMount(1, 12);
		self::assertSame(30, $service->forMount(1, 11)['filesSeen'] ?? null, 'the begin of 12 leaves 11 alone');
		$service->add(1, 12, 20, 200, 0, 0, 0, 0, 300);
		$service->finishMount(1, 12, 300);

		$totals = $service->totals([1], [], [1 => [11, 12]]);

		self::assertSame(50, $totals['filesSeen']);
		self::assertSame(500, $totals['bytesSeen']);
		self::assertSame(2, $totals['mountsTotal'], 'two mounts and not one storage');
		self::assertSame(2, $totals['mountsFinished']);
		self::assertSame([[self::MOUNTS, 'update'], [self::MOUNTS, 'insert']], array_slice($this->writes, 0, 2), 'the begin of 11 finds no row and inserts one');
		self::assertNotContains(self::LEGACY, array_column($this->writes, 0), '1.7.2 never writes the table of 1.7.1');
	}

	public function testTenTeamFoldersOnOneStorageGiveTheSumOfTheTen(): void {
		// The topology of the reporter: ten Team Folders in the root jail on
		// one storage, plus an eleventh folder with a storage of its own.
		$service = $this->memoryService();
		$roots = [];
		foreach (range(1, 10) as $folder) {
			self::crawl($service, 1, 100 + $folder, $folder * 7);
			$roots[] = 100 + $folder;
		}
		self::crawl($service, 2, 200, 13);

		$totals = $service->totals([1, 2], [], [1 => $roots, 2 => [200]]);

		self::assertSame(7 * 55 + 13, $totals['filesSeen']);
		self::assertSame(11, $totals['mountsTotal']);
		self::assertSame(11, $totals['mountsFinished']);
	}

	public function testARecountReplacesOnlyTheRowOfItsMount(): void {
		$service = $this->memoryService();
		self::crawl($service, 1, 11, 30);
		self::crawl($service, 1, 12, 20);

		$service->replaceMount(1, 12, ['files_seen' => 25, 'bytes_seen' => 250], 400);

		self::assertSame(30, $service->forMount(1, 11)['filesSeen'] ?? null);
		self::assertSame(25, $service->forMount(1, 12)['filesSeen'] ?? null);
		self::assertSame(55, $service->totals([1], [], [1 => [11, 12]])['filesSeen']);
	}

	public function testARecountOfAMountWithoutARowInsertsAFinishedRowOfItsOwn(): void {
		// After the update every mount of an instance that counted under 1.7.1
		// is in this situation: the recount the migration asks for finds no row
		// in the new table and puts its measurement in as a finished row.
		$service = $this->memoryService();
		self::crawl($service, 1, 11, 30);

		$service->replaceMount(1, 12, ['files_seen' => 20], 300);

		$row = $service->forMount(1, 12);
		self::assertNotNull($row);
		self::assertSame(20, $row['filesSeen']);
		self::assertTrue($row['finished']);
		self::assertSame(30, $service->forMount(1, 11)['filesSeen'] ?? null);
	}

	public function testARecountLeavesAMountThatIsBeingCrawledAlone(): void {
		$service = $this->memoryService();
		$service->beginMount(1, 12);
		$service->add(1, 12, 5, 50, 0, 0, 0, 0, 100);

		$service->replaceMount(1, 12, ['files_seen' => 99], 300);

		$row = $service->forMount(1, 12);
		self::assertSame(5, $row['filesSeen'] ?? null, 'the crawl owns an unfinished row');
		self::assertFalse($row['finished'] ?? true);
	}

	public function testForMountReadsOnlyItsOwnRow(): void {
		$service = $this->memoryService();
		self::crawl($service, 1, 11, 30);
		self::crawl($service, 1, 12, 20);

		$row = $service->forMount(1, 12);

		self::assertNotNull($row);
		self::assertSame(1, $row['storageId']);
		self::assertSame(12, $row['rootId']);
		self::assertSame(20, $row['filesSeen']);
		self::assertSame(200, $row['cursorFileId']);
		self::assertTrue($row['finished']);
		self::assertNull($service->forMount(1, 13), 'a mount without a row has not been reached');
		self::assertNull($service->forMount(2, 12));
	}

	public function testAMountWithoutAUsableRootIsRejected(): void {
		$service = $this->memoryService();

		$service->beginMount(1, 0);
		$service->add(1, -3, 5, 50, 0, 0, 0, 0, 100);
		$service->finishMount(0, 11, 100);
		$service->replaceMount(1, 0, ['files_seen' => 5], 100);

		self::assertSame([], $this->writes);
		self::assertNull($service->forMount(1, 0));
	}

	// -- E-47-10: the figures of 1.7.1 stay until the first count is through ----

	public function testTheFiguresOf171StayUntilEveryMountOfTheStorageIsCountedThrough(): void {
		$this->legacyRow(1, 500);
		$service = $this->memoryService();
		$roots = [1 => [11, 12]];

		// Right after the update: the new table is empty.
		$totals = $service->totals([1], [], $roots);
		self::assertSame(500, $totals['filesSeen']);
		self::assertSame(1, $totals['mountsTotal']);
		self::assertSame(1, $totals['mountsFinished']);

		// Mount 11 is through, mount 12 is still walking: still the old row.
		self::crawl($service, 1, 11, 30);
		$service->beginMount(1, 12);
		$service->add(1, 12, 10, 100, 0, 0, 0, 0, 100);
		self::assertSame(500, $service->totals([1], [], $roots)['filesSeen']);

		// Both through: the sum of the new rows.
		$service->add(1, 12, 10, 100, 0, 0, 0, 0, 200);
		$service->finishMount(1, 12, 200);
		$totals = $service->totals([1], [], $roots);
		self::assertSame(50, $totals['filesSeen']);
		self::assertSame(2, $totals['mountsTotal']);
		self::assertSame(2, $totals['mountsFinished']);
	}

	public function testAMountWithoutAnyRowKeepsTheOldFigure(): void {
		// Mount 11 is through, mount 12 has not even started: the listed mount
		// without a row is what keeps the old figure, not an unfinished row.
		$this->legacyRow(1, 500);
		$service = $this->memoryService();
		self::crawl($service, 1, 11, 30);

		self::assertSame(500, $service->totals([1], [], [1 => [11, 12]])['filesSeen']);
	}

	public function testASingleStorageShowsItsOldFigureUntilItsFirstCountThenTheNewOne(): void {
		// An instance without shared storages: no visible step back after the
		// update, and after the first count the figure follows the new table.
		$this->legacyRow(7, 80);
		$service = $this->memoryService();
		$roots = [7 => [70]];

		self::assertSame(80, $service->totals([7], [], $roots)['filesSeen']);

		$service->beginMount(7, 70);
		$service->add(7, 70, 40, 400, 0, 0, 0, 0, 100);
		self::assertSame(80, $service->totals([7], [], $roots)['filesSeen'], 'a count under way shows the old figure');

		$service->add(7, 70, 40, 400, 0, 0, 0, 0, 200);
		$service->finishMount(7, 70, 200);
		self::assertSame(80, $service->totals([7], [], $roots)['filesSeen'], 'unchanged files, unchanged figure');

		// One file more since then: the figure comes from the new table now.
		$service->replaceMount(7, 70, ['files_seen' => 81], 300);
		self::assertSame(81, $service->totals([7], [], $roots)['filesSeen']);
		self::assertSame(80, $this->tables[self::LEGACY][0]['files_seen'], 'the row of 1.7.1 stays as it was');
	}

	public function testAStorageWithoutAnOldRowShowsItsCountWhileItRuns(): void {
		// A fresh installation, or a mount that came after the update: there is
		// no old figure to keep, so the count under way is shown as it is, as
		// a lower bound with fewer mounts finished than there are.
		$service = $this->memoryService();
		self::crawl($service, 1, 11, 30);
		$service->beginMount(1, 12);
		$service->add(1, 12, 4, 40, 0, 0, 0, 0, 100);

		$totals = $service->totals([1], [], [1 => [11, 12, 13]]);

		self::assertSame(34, $totals['filesSeen']);
		self::assertSame(3, $totals['mountsTotal'], 'every listed mount, also the one without a row');
		self::assertSame(1, $totals['mountsFinished']);
	}

	public function testOneStorageWithOneMountCountsLike171(): void {
		// Positive control: one mount on one storage, a fresh installation.
		// The same crawl under 1.7.1 gave exactly these figures.
		$service = $this->memoryService();
		$service->beginMount(5, 50);
		$service->add(5, 50, 40, 40_000, 1, 2, 3, 1, 100);
		$service->finishMount(5, 50, 100);

		$totals = $service->totals([5], [], [5 => [50]]);

		$expected = self::eight(40, 40_000, 1, 2, 3, 1, 1, 1);
		foreach ($expected as $key => $value) {
			self::assertSame($value, $totals[$key], $key);
		}
		self::assertSame($expected, $totals['grouped']);
	}

	public function testRowsOfRootsThatLeftTheMountListTakeNoPart(): void {
		// The rule of issue #25 for a storage, now for a mount: root 99 was a
		// Team Folder that is gone, its row stays and counts nowhere.
		$service = $this->memoryService();
		self::crawl($service, 1, 11, 30);
		self::crawl($service, 1, 12, 20);
		self::crawl($service, 1, 99, 1000);

		$totals = $service->totals([1], [], [1 => [11, 12]]);

		self::assertSame(50, $totals['filesSeen']);
		self::assertSame(2, $totals['mountsTotal']);
	}

	public function testGroupPartsUseTheSameRowsAsTotals(): void {
		$this->legacyRow(1, 500);
		$service = $this->memoryService();
		$roots = [1 => [11, 12]];
		self::crawl($service, 1, 11, 30);

		self::assertSame([1 => 500], $service->groupParts([1], [], [], $roots)['singles'], 'the old figure while 12 is missing');

		self::crawl($service, 1, 12, 20);
		self::assertSame([1 => 50], $service->groupParts([1], [], [], $roots)['singles']);
		self::assertSame(50, $service->totals([1], [], $roots)['filesSeen']);
	}

	public function testWithoutRootsTheFigureIsTheOneOf171(): void {
		// A caller that names no roots gets the table of 1.7.1 and nothing
		// else: the figure of 1.7.1, not a guess over the new rows.
		$this->legacyRow(1, 500);
		$service = $this->memoryService();
		self::crawl($service, 1, 11, 30);
		self::crawl($service, 1, 12, 20);

		self::assertSame(500, $service->totals([1])['filesSeen']);
		self::assertSame([1 => 500], $service->groupParts([1], [], [])['singles']);
	}

	// -- overlapping mounts on one storage (threat T-47-07) ----------------------

	public function testOnlyTheOuterRootOfOverlappingMountsCounts(): void {
		// getMounts() comes from FileAccess::getDistinctMounts (stable35
		// lib/private/Files/Cache/FileAccess.php:200-258), distinct over root,
		// storage and provider. Nothing there keeps two mounts of one storage
		// apart: an admin mount of the type "Local" on the data directory has
		// the storage id local::<datadir>/ of the root jail of groupfolders, so
		// its root contains every Team Folder of that jail. The crawl of the
		// outer mount walks the files of the inner ones as well, and counted
		// twice they would pad the denominator.
		$paths = [11 => '', 12 => '__groupfolders/1', 13 => '__groupfolders/2'];
		$asked = [];
		$roots = ScanStatsService::countingRoots(
			[
				['storage_id' => 1, 'root_id' => 12, 'overridden_root' => 12],
				['storage_id' => 1, 'root_id' => 11, 'overridden_root' => 11],
				['storage_id' => 1, 'root_id' => 13, 'overridden_root' => 13],
				['storage_id' => 1, 'root_id' => 12, 'overridden_root' => 12],
				['storage_id' => 5, 'root_id' => 50, 'overridden_root' => 51],
			],
			static function (int $storageId, int $root) use ($paths, &$asked): ?string {
				$asked[] = $storageId . ':' . $root;

				return $paths[$root] ?? null;
			},
		);

		self::assertSame([1 => [11], 5 => [50]], $roots);
		sort($asked);
		self::assertSame(['1:11', '1:12', '1:13'], $asked, 'a storage with one root needs no path');

		$service = $this->memoryService();
		self::crawl($service, 1, 11, 50);
		self::crawl($service, 1, 12, 20);
		self::assertSame(50, $service->totals([1], [], $roots)['filesSeen'], 'the inner folder is counted once');
	}

	public function testSiblingsWithACommonPrefixDoNotOverlap(): void {
		// __groupfolders/1 is a string prefix of __groupfolders/10 and no
		// ancestor of it; a nested folder is; an unknown root never takes
		// anything away from the others and is never taken away itself.
		$paths = [11 => '__groupfolders/1', 12 => '__groupfolders/1/Sub', 13 => '__groupfolders/10', 14 => null];
		$roots = ScanStatsService::countingRoots(
			[
				['storage_id' => 1, 'root_id' => 11, 'overridden_root' => 11],
				['storage_id' => 1, 'root_id' => 12, 'overridden_root' => 12],
				['storage_id' => 1, 'root_id' => 13, 'overridden_root' => 13],
				['storage_id' => 1, 'root_id' => 14, 'overridden_root' => 14],
			],
			static fn (int $storageId, int $root): ?string => $paths[$root],
		);

		self::assertSame([1 => [11, 13, 14]], $roots);
	}

	// -- the way back to 1.7.1 --------------------------------------------------

	/**
	 * ScanStatsService::forStorage() of 1.7.1, word for word but for the
	 * receiver: `git show v1.7.1:php/lib/Service/ScanStatsService.php`, lines
	 * 675 to 703 (TABLE_NAME of line 54 and COUNTERS of lines 62 to 69 inlined).
	 *
	 * @return array<string, int|bool>|null
	 */
	private static function forStorageOf171(IDBConnection $db, int $storageId): ?array {
		$qb = $db->getQueryBuilder();
		$qb->select('*')
			->from('findling_scan_stats')
			->where($qb->expr()->eq('storage_id', $qb->createNamedParameter($storageId, IQueryBuilder::PARAM_INT)))
			->setMaxResults(1);

		$result = $qb->executeQuery();
		$row = $result->fetch();
		$result->closeCursor();

		if (!is_array($row)) {
			return null;
		}

		$mount = ['storageId' => (int)($row['storage_id'] ?? 0)];
		foreach (['files_seen' => 'filesSeen', 'bytes_seen' => 'bytesSeen', 'ocr_candidates' => 'ocrCandidates', 'pdf_seen' => 'pdfSeen', 'over_cap' => 'overCap', 'excluded' => 'excluded'] as $column => $key) {
			$mount[$key] = (int)($row[$column] ?? 0);
		}
		$mount['cursorFileId'] = (int)($row['cursor_file_id'] ?? 0);
		$mount['finished'] = ($row['finished_at'] ?? null) !== null;

		return $mount;
	}

	/**
	 * The update of ScanStatsService::beginStorage() of 1.7.1, lines 97 to 125
	 * of the same file, first attempt: 1.7.1 keeps writing its own table.
	 */
	private static function beginStorageOf171(IDBConnection $db, int $storageId, \DateTimeInterface $now): int {
		$update = $db->getQueryBuilder();
		$update->update('findling_scan_stats');
		foreach (['files_seen', 'bytes_seen', 'ocr_candidates', 'pdf_seen', 'over_cap', 'excluded'] as $column) {
			$update->set($column, $update->createNamedParameter(0, IQueryBuilder::PARAM_INT));
		}
		$update->set('cursor_file_id', $update->createNamedParameter(0, IQueryBuilder::PARAM_INT))
			->set('finished_at', $update->createNamedParameter(null, IQueryBuilder::PARAM_NULL))
			->set('updated_at', $update->createNamedParameter($now, IQueryBuilder::PARAM_DATE))
			->where($update->expr()->eq('storage_id', $update->createNamedParameter($storageId, IQueryBuilder::PARAM_INT)));

		return $update->executeStatement();
	}

	public function testADowngradeTo171ReadsTheFiguresOfBeforeTheUpdateAndKeepsWriting(): void {
		// The update left the table of 1.7.1 alone, 1.7.2 counted into the new
		// table, then the admin goes back to 1.7.1: its service reads the
		// figures of before the update, finished, and keeps writing its table
		// without touching the rows of 1.7.2.
		$this->legacyRow(1, 500);
		$this->legacyRow(7, 80);
		$db = $this->memoryDb();
		$service = $this->memoryService();
		self::crawl($service, 1, 11, 30);
		self::crawl($service, 1, 12, 20);
		self::crawl($service, 7, 70, 81);

		$one = self::forStorageOf171($db, 1);
		$seven = self::forStorageOf171($db, 7);
		self::assertSame(500, $one['filesSeen'] ?? null);
		self::assertTrue($one['finished'] ?? false);
		self::assertSame(80, $seven['filesSeen'] ?? null);

		self::assertSame(1, self::beginStorageOf171($db, 1, new \DateTime('@' . self::NOW)));
		self::assertSame(0, self::forStorageOf171($db, 1)['filesSeen'] ?? null);
		self::assertSame(30, $service->forMount(1, 11)['filesSeen'] ?? null, 'the rows of 1.7.2 stay as they were');
	}
}
