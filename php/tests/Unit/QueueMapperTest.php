<?php

declare(strict_types=1);

namespace OCA\Findling\Tests\Unit;

use OCA\Findling\Db\QueueMapper;
use OCP\AppFramework\Utility\ITimeFactory;
use OCP\DB\IResult;
use OCP\DB\QueryBuilder\IExpressionBuilder;
use OCP\DB\QueryBuilder\IQueryBuilder;
use OCP\IDBConnection;
use PHPUnit\Framework\Attributes\CoversClass;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

/**
 * The answer of requeueAs, held against a simulated database (#25, F3), and
 * since phase 48 the restore path enqueueRestored next to it.
 *
 * The database is an array of rows, after the pattern of
 * FileStateServiceCoverageTest and extended by updates: every query builder
 * records its sets and its conditions (eq, neq, in and lte as tokens with the
 * values caught by createNamedParameter), executeStatement applies the sets to
 * the array table and answers with the number of matched rows, and
 * executeQuery answers the selects out of the CURRENT array state. That last
 * word is the point of the whole file: the defect of finding F3 was a dirty
 * list read after the $stale statement had already cleared the mark, so only
 * a simulation whose selects see the effect of earlier updates can tell the
 * fixed order of reads from the broken one.
 *
 * For the restore cases of phase 48 the simulation grew three things: lte on
 * locked_at (freeRowCondition compares timestamps, free is the epoch and a
 * claim is the fixed NOW of this file), delete statements (acknowledge), and
 * an afterStatement hook, with which one test removes the row between the
 * lift and the refresh, exactly where a concurrent acknowledgement would.
 */
#[CoversClass(QueueMapper::class)]
final class QueueMapperTest extends TestCase {
	/** The one moment of this file; every claim cutoff is measured from it. */
	private const NOW = '2026-12-23 10:00:00';

	/** The free mark, as enqueue writes it. */
	private const EPOCH = '1970-01-01 00:00:00';

	/** The simulated table, file id to row. @var array<int, array<string, mixed>> */
	private array $table = [];

	/** Every row insertIgnoreConflict was asked to create. @var list<array<string, mixed>> */
	private array $inserts = [];

	/** Runs after every executed statement, so a test can make a row vanish mid-call. */
	private ?\Closure $afterStatement = null;

	private function mapper(): QueueMapper {
		$db = $this->createMock(IDBConnection::class);
		$db->method('getQueryBuilder')->willReturnCallback(fn (): IQueryBuilder => $this->queryBuilder());
		$db->method('insertIgnoreConflict')->willReturnCallback(function (string $table, array $values): int {
			$this->inserts[] = $values;
			$fileId = (int)$values['file_id'];
			if (isset($this->table[$fileId])) {
				return 0;
			}
			$this->table[$fileId] = [
				'id' => $fileId,
				'file_id' => $fileId,
				'storage_id' => (int)($values['storage_id'] ?? 0),
				'root_id' => (int)($values['root_id'] ?? 0),
				'size' => (int)($values['size'] ?? 0),
				'is_update' => (int)($values['is_update'] ?? 0),
				'kind' => (string)$values['kind'],
				'retries' => 0,
				'dirty' => false,
				'locked_at' => (string)($values['locked_at'] ?? self::EPOCH),
			];

			return 1;
		});

		$time = $this->createMock(ITimeFactory::class);
		$time->method('getDateTime')->willReturnCallback(
			static fn (): \DateTime => new \DateTime(self::NOW, new \DateTimeZone('UTC')),
		);

		return new QueueMapper($db, $time);
	}

	private function queryBuilder(): IQueryBuilder {
		$parameters = [];
		$select = [];
		$sets = [];
		$conditions = [];
		$isDelete = false;

		$qb = $this->createMock(IQueryBuilder::class);
		$expr = $this->createMock(IExpressionBuilder::class);

		$condition = static function (string $operator, string $column, string $placeholder) use (&$conditions, &$parameters): string {
			$conditions[] = [$operator, $column, $parameters[$placeholder] ?? null];

			return $operator;
		};
		$expr->method('eq')->willReturnCallback(static fn (string $column, mixed $placeholder): string => $condition('eq', $column, (string)$placeholder));
		$expr->method('neq')->willReturnCallback(static fn (string $column, mixed $placeholder): string => $condition('neq', $column, (string)$placeholder));
		$expr->method('in')->willReturnCallback(static fn (string $column, mixed $placeholder): string => $condition('in', $column, (string)$placeholder));
		$expr->method('lte')->willReturnCallback(static fn (string $column, mixed $placeholder): string => $condition('lte', $column, (string)$placeholder));
		$expr->method('gt')->willReturnCallback(static fn (string $column, mixed $placeholder): string => $condition('gt', $column, (string)$placeholder));

		$qb->method('expr')->willReturn($expr);
		$qb->method('createNamedParameter')->willReturnCallback(static function (mixed $value) use (&$parameters): string {
			$placeholder = ':p' . count($parameters);
			$parameters[$placeholder] = $value;

			return $placeholder;
		});
		$qb->method('select')->willReturnCallback(static function (mixed ...$columns) use (&$select, $qb): IQueryBuilder {
			$select = array_merge($select, array_map(strval(...), $columns));

			return $qb;
		});
		$qb->method('from')->willReturnSelf();
		$qb->method('update')->willReturnSelf();
		$qb->method('delete')->willReturnCallback(static function () use (&$isDelete, $qb): IQueryBuilder {
			$isDelete = true;

			return $qb;
		});
		$qb->method('set')->willReturnCallback(static function (string $column, mixed $placeholder) use (&$sets, &$parameters, $qb): IQueryBuilder {
			$sets[$column] = $parameters[(string)$placeholder] ?? null;

			return $qb;
		});
		$qb->method('where')->willReturnSelf();
		$qb->method('andWhere')->willReturnSelf();
		$qb->method('executeStatement')->willReturnCallback(function () use (&$sets, &$conditions, &$isDelete): int {
			$matched = 0;
			foreach ($this->table as $fileId => $row) {
				if (!self::rowMatches($row, $conditions)) {
					continue;
				}
				if ($isDelete) {
					unset($this->table[$fileId]);
					$matched++;
					continue;
				}
				foreach ($sets as $column => $value) {
					$row[$column] = $value;
				}
				$this->table[$fileId] = $row;
				$matched++;
			}

			if ($this->afterStatement !== null) {
				($this->afterStatement)();
			}

			return $matched;
		});
		$qb->method('executeQuery')->willReturnCallback(function () use (&$select, &$conditions): IResult {
			$rows = [];
			foreach ($this->table as $row) {
				if (!self::rowMatches($row, $conditions)) {
					continue;
				}
				$answer = [];
				foreach ($select as $column) {
					$answer[$column] = $row[$column];
				}
				$rows[] = $answer;
			}

			return $this->resultOf($rows);
		});

		return $qb;
	}

	/**
	 * @param array<string, mixed> $row
	 * @param list<array{0: string, 1: string, 2: mixed}> $conditions
	 */
	private static function rowMatches(array $row, array $conditions): bool {
		foreach ($conditions as [$operator, $column, $value]) {
			$actual = $row[$column] ?? null;
			$holds = match ($operator) {
				'in' => in_array($actual, (array)$value, true),
				'eq' => $actual === $value,
				'neq' => $actual !== $value,
				'lte' => self::stamp($actual) <= self::stamp($value),
				'gt' => self::stamp($actual) > self::stamp($value),
				default => false,
			};
			if (!$holds) {
				return false;
			}
		}

		return true;
	}

	/**
	 * locked_at as a timestamp, whichever shape it arrived in: the insert
	 * writes a formatted string, the updates bind a DateTime (PARAM_DATE).
	 */
	private static function stamp(mixed $value): int {
		if ($value instanceof \DateTimeInterface) {
			return $value->getTimestamp();
		}
		if (is_string($value) && $value !== '') {
			try {
				return (new \DateTimeImmutable($value, new \DateTimeZone('UTC')))->getTimestamp();
			} catch (\Throwable) {
				return 0;
			}
		}

		return 0;
	}

	/** @param list<array<string, mixed>> $rows */
	private function resultOf(array $rows): IResult {
		$result = $this->createMock(IResult::class);
		$result->method('fetch')->willReturnCallback(static function () use (&$rows): mixed {
			return array_shift($rows) ?? false;
		});
		$result->method('closeCursor')->willReturn(true);

		return $result;
	}

	private function row(int $fileId, string $kind, bool $dirty, int $retries, bool $claimed = false): void {
		$this->table[$fileId] = [
			'id' => $fileId,
			'file_id' => $fileId,
			'storage_id' => 7,
			'root_id' => 8,
			'size' => 5,
			'is_update' => 0,
			'kind' => $kind,
			'retries' => $retries,
			'dirty' => $dirty,
			'locked_at' => $claimed ? self::NOW : self::EPOCH,
		];
	}

	/** Free means marked with the epoch, exactly as freeRowCondition reads it. */
	private static function isFree(mixed $lockedAt): bool {
		return self::stamp($lockedAt) === 0;
	}

	public function testTheAnswerCountsNoRowThatWasOnlyHandedBack(): void {
		$this->row(1, QueueMapper::KIND_CONTENT, false, 2);
		$this->row(2, QueueMapper::KIND_CONTENT, true, 1);

		$requeued = $this->mapper()->requeueAs([1, 2], QueueMapper::KIND_OCR);

		// File 2 was dirty, so it was handed back where it is and does not
		// carry ocr because of this call. An answer of 2 is the F3 defect:
		// the dirty list was read after the $stale statement had cleared the
		// very mark it asks for, and was therefore always empty.
		self::assertSame(1, $requeued);

		self::assertSame(QueueMapper::KIND_OCR, $this->table[1]['kind']);
		self::assertSame(0, $this->table[1]['retries']);
		self::assertFalse($this->table[1]['dirty']);

		self::assertSame(QueueMapper::KIND_CONTENT, $this->table[2]['kind']);
		self::assertSame(0, $this->table[2]['retries']);
		self::assertFalse($this->table[2]['dirty']);
	}

	public function testADeleteRowIsNeitherMovedNorCounted(): void {
		$this->row(3, QueueMapper::KIND_DELETE, false, 1);
		$before = $this->table[3];

		$requeued = $this->mapper()->requeueAs([3], QueueMapper::KIND_OCR);

		self::assertSame(0, $requeued);
		self::assertSame($before, $this->table[3]);
		self::assertSame([], $this->inserts);
	}

	public function testAMissingRowIsCreatedWithTheKindAndCounted(): void {
		$requeued = $this->mapper()->requeueAs([9], QueueMapper::KIND_OCR);

		self::assertSame(1, $requeued);
		self::assertCount(1, $this->inserts);
		self::assertSame(9, $this->inserts[0]['file_id']);
		self::assertSame(QueueMapper::KIND_OCR, $this->inserts[0]['kind']);
		self::assertSame(0, $this->inserts[0]['storage_id']);
	}

	// ----- The restore path of phase 48 (F-1): enqueueRestored ------------

	public function testARestoreLiftsAFreeDeleteRowToContent(): void {
		$this->row(3, QueueMapper::KIND_DELETE, false, 1);

		$this->mapper()->enqueueRestored(3, 70, 80, 123);

		self::assertCount(1, $this->table);
		$row = $this->table[3];
		self::assertSame(QueueMapper::KIND_CONTENT, $row['kind']);
		self::assertSame(70, $row['storage_id']);
		self::assertSame(80, $row['root_id']);
		self::assertSame(123, $row['size']);
		self::assertFalse($row['dirty']);
		self::assertTrue(self::isFree($row['locked_at']), 'the lifted row has to stay free');
	}

	public function testARestoreMarksAClaimedDeleteRowDirtyAndKeepsItsClaim(): void {
		$this->row(4, QueueMapper::KIND_DELETE, false, 1, claimed: true);

		$mapper = $this->mapper();
		$mapper->enqueueRestored(4, 70, 80, 123);

		$row = $this->table[4];
		self::assertSame(QueueMapper::KIND_CONTENT, $row['kind']);
		self::assertTrue($row['dirty']);
		self::assertSame(self::NOW, $row['locked_at'], 'the claim of the worker stays untouched');

		// The acknowledgement of the stale deletion trades the dirty mark for
		// a fresh, free content row instead of deleting it.
		self::assertSame(0, $mapper->acknowledge([4]));
		self::assertCount(1, $this->table);
		$after = $this->table[4];
		self::assertSame(QueueMapper::KIND_CONTENT, $after['kind']);
		self::assertFalse($after['dirty']);
		self::assertTrue(self::isFree($after['locked_at']));
	}

	/** @return array<string, array{0: string, 1: string}> */
	public static function kindsARestoreMeets(): array {
		return [
			'acl is lifted' => [QueueMapper::KIND_ACL, QueueMapper::KIND_CONTENT],
			'embed is lifted' => [QueueMapper::KIND_EMBED, QueueMapper::KIND_CONTENT],
			'metadata is lifted' => [QueueMapper::KIND_METADATA, QueueMapper::KIND_CONTENT],
			'content keeps its kind' => [QueueMapper::KIND_CONTENT, QueueMapper::KIND_CONTENT],
			'ocr keeps its kind' => [QueueMapper::KIND_OCR, QueueMapper::KIND_OCR],
		];
	}

	#[DataProvider('kindsARestoreMeets')]
	public function testARestoreLiftsTheCheapKindsAndNeverThrowsOcrBack(string $present, string $expected): void {
		$this->row(5, $present, false, 0);

		$this->mapper()->enqueueRestored(5, 70, 80, 9);

		self::assertSame($expected, $this->table[5]['kind']);
		self::assertCount(1, $this->table);
	}

	public function testARestoreWithoutARowInsertsAContentRow(): void {
		$this->mapper()->enqueueRestored(9, 70, 80, 11);

		self::assertCount(1, $this->inserts);
		self::assertSame(9, $this->inserts[0]['file_id']);
		self::assertSame(QueueMapper::KIND_CONTENT, $this->inserts[0]['kind']);
		self::assertSame(1, $this->inserts[0]['is_update']);
		self::assertSame(70, $this->inserts[0]['storage_id']);
		self::assertSame(80, $this->inserts[0]['root_id']);
		self::assertSame(11, $this->inserts[0]['size']);
		self::assertCount(1, $this->table);
	}

	public function testARestoreSurvivesTheRowVanishingBetweenLiftAndRefresh(): void {
		$this->row(6, QueueMapper::KIND_DELETE, false, 1);

		// The acknowledgement that removes the row lands right after the lift,
		// exactly the race the second attempt of the loop exists for.
		$statements = 0;
		$this->afterStatement = function () use (&$statements): void {
			$statements++;
			if ($statements === 1) {
				unset($this->table[6]);
			}
		};

		$this->mapper()->enqueueRestored(6, 70, 80, 123);

		self::assertCount(1, $this->table);
		self::assertSame(QueueMapper::KIND_CONTENT, $this->table[6]['kind']);
	}

	public function testASecondRestoreEndsInTheSameStateAsOne(): void {
		$this->row(7, QueueMapper::KIND_DELETE, false, 1);

		$mapper = $this->mapper();
		$mapper->enqueueRestored(7, 70, 80, 123);
		$once = $this->normalised($this->table[7]);

		$mapper->enqueueRestored(7, 70, 80, 123);

		self::assertSame($once, $this->normalised($this->table[7]));
		self::assertCount(1, $this->table);
	}

	/**
	 * The control of D-02, green before and after the change: the ordinary
	 * enqueue still lets delete absorb everything, a content write does not
	 * lift a waiting deletion.
	 */
	public function testAnOrdinaryContentEnqueueLeavesADeleteRowStanding(): void {
		$this->row(8, QueueMapper::KIND_DELETE, false, 1);

		$this->mapper()->enqueue(8, 70, 80, 123, true);

		self::assertSame(QueueMapper::KIND_DELETE, $this->table[8]['kind']);
		self::assertCount(1, $this->table);
	}

	public function testADeletionAfterARestoreWinsAgain(): void {
		$mapper = $this->mapper();
		$mapper->enqueueRestored(10, 70, 80, 11);

		$mapper->enqueue(10, 70, 80, 0, false, QueueMapper::KIND_DELETE);

		self::assertSame(QueueMapper::KIND_DELETE, $this->table[10]['kind']);
		self::assertCount(1, $this->table);
	}

	/**
	 * A row with its locked_at flattened to a timestamp, so two states can be
	 * compared even though the updates bind fresh DateTime objects.
	 *
	 * @param array<string, mixed> $row
	 * @return array<string, mixed>
	 */
	private function normalised(array $row): array {
		$row['locked_at'] = self::stamp($row['locked_at'] ?? null);

		return $row;
	}
}
