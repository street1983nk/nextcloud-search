<?php

declare(strict_types=1);

namespace OCA\Findling\Tests\Unit;

use OCA\Findling\BackgroundJobs\StorageCrawlJob;
use OCA\Findling\Service\CrawlAdvanceService;
use OCA\Findling\Service\ExclusionService;
use OCA\Findling\Service\FileStateService;
use OCA\Findling\Service\QueueService;
use OCA\Findling\Service\ScanStatsService;
use OCA\Findling\Service\SettingsService;
use OCA\Findling\Service\StorageService;
use OCP\AppFramework\Utility\ITimeFactory;
use OCP\BackgroundJob\IJobList;
use OCP\DB\IResult;
use OCP\DB\QueryBuilder\IExpressionBuilder;
use OCP\DB\QueryBuilder\IFunctionBuilder;
use OCP\DB\QueryBuilder\IQueryBuilder;
use OCP\DB\QueryBuilder\IQueryFunction;
use OCP\Files\Cache\ICacheEntry;
use OCP\IAppConfig;
use OCP\IDBConnection;
use OCP\Lock\ILockingProvider;
use OCP\Lock\LockedException;
use PHPUnit\Framework\Attributes\CoversClass;
use PHPUnit\Framework\MockObject\MockObject;
use PHPUnit\Framework\TestCase;
use Psr\Log\LoggerInterface;

/**
 * The crawl slice lock, the concurrency half of the top-up route (DI-10-04).
 *
 * Two doors lead into a slice since the top-up exists, the cron and a starved
 * container, and the lock is what keeps them from crawling the same band twice.
 * The statement that has to hold and can go red: the entrant that loses the
 * lock crawls NOTHING and reschedules the very argument it arrived with, in its
 * canonical shape, because being a QueuedJob its row was removed before run()
 * and a return without the reschedule would end the crawl of this mount for
 * good.
 *
 * The three final services of the constructor are built without their
 * constructors. That is not a shortcut around mocking: the branch under test
 * must never touch them, and an uninitialised typed property is the loudest
 * possible failure if it ever does.
 */
#[CoversClass(StorageCrawlJob::class)]
final class StorageCrawlJobTest extends TestCase {
	private const NOW = 1757600000;

	/**
	 * @param array<string, mixed> $argument
	 */
	private function runJob(StorageCrawlJob $job, array $argument): void {
		$run = new \ReflectionMethod($job, 'run');
		$run->invoke($job, $argument);
	}

	public function testALostLockCrawlsNothingAndReschedulesTheCanonicalArgument(): void {
		$time = $this->createMock(ITimeFactory::class);
		$time->method('getTime')->willReturn(self::NOW);

		$locking = $this->createMock(ILockingProvider::class);
		$locking->method('acquireLock')
			->with(StorageCrawlJob::LOCK_NAME, ILockingProvider::LOCK_EXCLUSIVE)
			->willThrowException(new LockedException(StorageCrawlJob::LOCK_NAME));
		// A lock that was never taken is never given back: a release here would
		// free the lock of the OTHER entrant, which is the slice running right
		// now.
		$locking->expects($this->never())->method('releaseLock');

		$jobList = $this->createMock(IJobList::class);
		// The canonical shape and not the arriving one: a budget_seconds from
		// the top-up route must not travel into the cron chain, where it would
		// shorten every following slice for no caller at all.
		$jobList->expects($this->once())->method('scheduleAfter')
			->with(StorageCrawlJob::class, self::NOW + 5, [
				'storage_id' => 3,
				'root_id' => 12,
				'overridden_root' => 12,
				'last_file_id' => 4711,
			]);

		$storageService = $this->createMock(StorageService::class);
		$storageService->expects($this->never())->method('getFilesInMount');

		$db = $this->createMock(IDBConnection::class);
		$db->expects($this->never())->method('beginTransaction');

		$job = new StorageCrawlJob(
			$time,
			$jobList,
			$storageService,
			$this->createMock(QueueService::class),
			$this->createMock(FileStateService::class),
			(new \ReflectionClass(ScanStatsService::class))->newInstanceWithoutConstructor(),
			(new \ReflectionClass(SettingsService::class))->newInstanceWithoutConstructor(),
			(new \ReflectionClass(ExclusionService::class))->newInstanceWithoutConstructor(),
			$this->createMock(IAppConfig::class),
			$db,
			$locking,
			$this->createMock(LoggerInterface::class),
		);

		$this->runJob($job, [
			'storage_id' => 3,
			'root_id' => 12,
			'overridden_root' => 12,
			'last_file_id' => 4711,
			'budget_seconds' => 20,
		]);
	}

	public function testAMalformedMountNeverAsksForTheLock(): void {
		// The guard of the very first line stays in front of the lock: a job
		// without a usable mount is dropped, not serialised.
		$locking = $this->createMock(ILockingProvider::class);
		$locking->expects($this->never())->method('acquireLock');

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->never())->method('scheduleAfter');

		$job = new StorageCrawlJob(
			$this->createMock(ITimeFactory::class),
			$jobList,
			$this->createMock(StorageService::class),
			$this->createMock(QueueService::class),
			$this->createMock(FileStateService::class),
			(new \ReflectionClass(ScanStatsService::class))->newInstanceWithoutConstructor(),
			(new \ReflectionClass(SettingsService::class))->newInstanceWithoutConstructor(),
			(new \ReflectionClass(ExclusionService::class))->newInstanceWithoutConstructor(),
			$this->createMock(IAppConfig::class),
			$this->createMock(IDBConnection::class),
			$locking,
			$this->createMock(LoggerInterface::class),
		);

		$this->runJob($job, ['storage_id' => 0, 'root_id' => 0, 'overridden_root' => 0]);
	}

	// -- the counting mode (quick task 260929-kii) -------------------------------

	/** @var list<array{string, array<string, mixed>}> every statement the scan counters sent */
	private array $statements = [];

	/**
	 * A real ScanStatsService (it is final) on a doubled connection that
	 * records every statement with the values it set, and answers a select
	 * with the given row.
	 *
	 * @param array<string, mixed>|null $row
	 */
	private function scanStats(?array $row, int $updateHits = 1): ScanStatsService {
		$db = $this->createMock(IDBConnection::class);
		$db->method('getQueryBuilder')->willReturnCallback(function () use ($row, $updateHits): IQueryBuilder {
			$record = ['kind' => 'select', 'params' => [], 'sets' => []];

			$expr = $this->createMock(IExpressionBuilder::class);
			$expr->method('eq')->willReturn('eq');
			$expr->method('isNotNull')->willReturn('is not null');

			$qb = $this->createMock(IQueryBuilder::class);
			$qb->method('expr')->willReturn($expr);
			$qb->method('select')->willReturnSelf();
			$qb->method('from')->willReturnSelf();
			$qb->method('where')->willReturnSelf();
			$qb->method('andWhere')->willReturnSelf();
			$qb->method('setMaxResults')->willReturnSelf();
			$qb->method('update')->willReturnCallback(function () use ($qb, &$record): IQueryBuilder {
				$record['kind'] = 'update';

				return $qb;
			});
			$qb->method('createNamedParameter')->willReturnCallback(function (mixed $value) use (&$record): string {
				$name = ':p' . count($record['params']);
				$record['params'][$name] = $value;

				return $name;
			});
			$qb->method('set')->willReturnCallback(function (string $key, mixed $value) use ($qb, &$record): IQueryBuilder {
				$record['sets'][$key] = is_string($value) && array_key_exists($value, $record['params'])
					? $record['params'][$value]
					: $value;

				return $qb;
			});
			$qb->method('executeStatement')->willReturnCallback(function () use (&$record, $updateHits): int {
				$this->statements[] = [$record['kind'], $record['sets']];

				return $updateHits;
			});
			$qb->method('executeQuery')->willReturnCallback(function () use ($row): IResult {
				$this->statements[] = ['select', []];
				$result = $this->createMock(IResult::class);
				$result->method('fetch')->willReturn($row ?? false);

				return $result;
			});

			return $qb;
		});
		$db->method('insertIgnoreConflict')->willReturnCallback(function (string $table, array $values): int {
			$this->statements[] = ['insert', $values];

			return 1;
		});

		$time = $this->createMock(ITimeFactory::class);
		$time->method('getDateTime')->willReturn(new \DateTime('@' . self::NOW));

		return new ScanStatsService($db, $time, $this->createMock(LoggerInterface::class));
	}

	private function entry(int $id, string $path, int $size, string $mimeType): ICacheEntry&MockObject {
		$entry = $this->createMock(ICacheEntry::class);
		$entry->method('getId')->willReturn($id);
		$entry->method('getPath')->willReturn($path);
		$entry->method('getSize')->willReturn($size);
		$entry->method('getMimeType')->willReturn($mimeType);

		return $entry;
	}

	/**
	 * The job with real final services and doubles that fail loudly on every
	 * write a recount must never make.
	 */
	private function recountJob(
		ITimeFactory $time,
		IJobList $jobList,
		StorageService $storageService,
		ScanStatsService $scanStats,
		?ILockingProvider $locking = null,
	): StorageCrawlJob {
		$appConfig = $this->createMock(IAppConfig::class);
		$appConfig->method('getValueInt')->willReturnCallback(
			static fn (string $app, string $key, int $default = 0): int => $default,
		);
		$appConfig->method('getValueArray')->willReturnCallback(
			static fn (string $app, string $key, array $default = []): array => $key === SettingsService::KEY_EXCLUSIONS ? ['Archiv'] : $default,
		);
		// No LAST_JOB_RUN: a count is not motion of the index.
		$appConfig->expects($this->never())->method('setValueInt');

		$queue = $this->createMock(QueueService::class);
		$queue->expects($this->never())->method('enqueue');
		$fileState = $this->createMock(FileStateService::class);
		$fileState->expects($this->never())->method('record');

		$db = $this->createMock(IDBConnection::class);
		$db->expects($this->never())->method('beginTransaction');

		$logger = $this->createMock(LoggerInterface::class);

		return new StorageCrawlJob(
			$time,
			$jobList,
			$storageService,
			$queue,
			$fileState,
			$scanStats,
			new SettingsService($appConfig, $logger, $time),
			new ExclusionService($appConfig, $storageService, $jobList, $logger),
			$appConfig,
			$db,
			$locking ?? $this->createMock(ILockingProvider::class),
			$logger,
		);
	}

	/**
	 * @param array<string, int> $sums
	 * @return array<string, int|string>
	 */
	private static function recountArgument(int $lastFileId, array $sums = []): array {
		return [
			'storage_id' => 3,
			'root_id' => 12,
			'overridden_root' => 12,
			'last_file_id' => $lastFileId,
			'mode' => StorageCrawlJob::MODE_RECOUNT,
			'files_seen' => $sums['files_seen'] ?? 0,
			'bytes_seen' => $sums['bytes_seen'] ?? 0,
			'ocr_candidates' => $sums['ocr_candidates'] ?? 0,
			'pdf_seen' => $sums['pdf_seen'] ?? 0,
			'over_cap' => $sums['over_cap'] ?? 0,
			'excluded' => $sums['excluded'] ?? 0,
		];
	}

	/** @return array<string, mixed> a finished row as the database holds it */
	private static function finishedRow(): array {
		return [
			'storage_id' => 3,
			'files_seen' => 587,
			'bytes_seen' => 1,
			'ocr_candidates' => 1,
			'pdf_seen' => 1,
			'over_cap' => 0,
			'excluded' => 0,
			'cursor_file_id' => 900,
			'finished_at' => '2026-09-01 00:00:00',
		];
	}

	public function testARecountWalksEveryPageAndReplacesTheRowOnceAtTheEnd(): void {
		$time = $this->createMock(ITimeFactory::class);
		$time->method('getTime')->willReturn(self::NOW);

		$storageService = $this->createMock(StorageService::class);
		$storageService->method('mountRootPath')->willReturn('files');
		$storageService->expects($this->exactly(3))->method('getFilesInMount')->willReturnOnConsecutiveCalls(
			[
				$this->entry(10, 'files/Report.pdf', 1000, 'application/pdf'),
				// Excluded AND over the cap: exclusion comes first.
				$this->entry(11, 'files/Archiv/Scan.jpg', 60 * 1024 * 1024, 'image/jpeg'),
			],
			[
				$this->entry(12, 'files/Big.txt', 60 * 1024 * 1024, 'text/plain'),
				$this->entry(13, 'files/Photo.png', 200, 'image/png'),
			],
			[],
		);

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->never())->method('scheduleAfter');

		$this->runJob(
			$this->recountJob($time, $jobList, $storageService, $this->scanStats(self::finishedRow())),
			self::recountArgument(0),
		);

		// One select (is a crawl counting this mount?) and exactly one update
		// with absolute values: no beginStorage, no add, no finishStorage.
		self::assertCount(2, $this->statements);
		self::assertSame('select', $this->statements[0][0]);
		self::assertSame('update', $this->statements[1][0]);
		$sets = $this->statements[1][1];
		self::assertSame(4, $sets['files_seen']);
		self::assertSame(1000 + 2 * 60 * 1024 * 1024 + 200, $sets['bytes_seen']);
		self::assertSame(2, $sets['ocr_candidates']);
		self::assertSame(1, $sets['pdf_seen']);
		self::assertSame(1, $sets['over_cap']);
		self::assertSame(1, $sets['excluded']);
		self::assertSame(13, $sets['cursor_file_id']);
		self::assertInstanceOf(\DateTimeInterface::class, $sets['finished_at']);
	}

	public function testAHeicAndAHeifPhotoCountAsOcrCandidates(): void {
		// Plan 31-10: the two photo types of an iPhone joined the allowlist and
		// carry no text layer, so they belong to the lower bound of the OCR
		// interval like the four older picture types. A ZIP file and a mail are
		// documents with text and count as neither.
		$time = $this->createMock(ITimeFactory::class);
		$time->method('getTime')->willReturn(self::NOW);

		$storageService = $this->createMock(StorageService::class);
		$storageService->method('mountRootPath')->willReturn('files');
		$storageService->expects($this->exactly(2))->method('getFilesInMount')->willReturnOnConsecutiveCalls(
			[
				$this->entry(20, 'files/Urlaub.heic', 300, 'image/heic'),
				$this->entry(21, 'files/Beleg.heif', 300, 'image/heif'),
				$this->entry(22, 'files/Akten.zip', 300, 'application/zip'),
				$this->entry(23, 'files/Post.eml', 300, 'message/rfc822'),
			],
			[],
		);

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->never())->method('scheduleAfter');

		$this->runJob(
			$this->recountJob($time, $jobList, $storageService, $this->scanStats(self::finishedRow())),
			self::recountArgument(0),
		);

		$sets = $this->statements[1][1];
		self::assertSame(4, $sets['files_seen']);
		self::assertSame(2, $sets['ocr_candidates']);
		self::assertSame(0, $sets['pdf_seen']);
	}

	public function testARecountLeavesAMountThatIsBeingCrawledAlone(): void {
		$time = $this->createMock(ITimeFactory::class);
		$time->method('getTime')->willReturn(self::NOW);

		$storageService = $this->createMock(StorageService::class);
		$storageService->expects($this->never())->method('getFilesInMount');

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->never())->method('scheduleAfter');

		$row = self::finishedRow();
		$row['finished_at'] = null;

		$this->runJob(
			$this->recountJob($time, $jobList, $storageService, $this->scanStats($row)),
			self::recountArgument(0),
		);

		self::assertSame([['select', []]], $this->statements);
	}

	public function testARecountOutOfBudgetCarriesItsSumsToTheSuccessor(): void {
		// The first reading sets the deadline, every later one is past it.
		$readings = 0;
		$time = $this->createMock(ITimeFactory::class);
		$time->method('getTime')->willReturnCallback(function () use (&$readings): int {
			return $readings++ === 0 ? self::NOW : self::NOW + 100;
		});

		$storageService = $this->createMock(StorageService::class);
		$storageService->method('mountRootPath')->willReturn('files');
		$storageService->expects($this->once())->method('getFilesInMount')
			->with(3, 12, 4711, StorageCrawlJob::BATCH_SIZE)
			->willReturn([$this->entry(4800, 'files/Letter.pdf', 1000, 'application/pdf')]);

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->once())->method('scheduleAfter')
			->with(StorageCrawlJob::class, self::NOW + 105, self::recountArgument(4800, [
				'files_seen' => 6,
				'bytes_seen' => 6000,
				'ocr_candidates' => 1,
				'pdf_seen' => 3,
				'over_cap' => 1,
				'excluded' => 1,
			]));

		$this->runJob(
			$this->recountJob($time, $jobList, $storageService, $this->scanStats(self::finishedRow())),
			self::recountArgument(4711, [
				'files_seen' => 5,
				'bytes_seen' => 5000,
				'ocr_candidates' => 1,
				'pdf_seen' => 2,
				'over_cap' => 1,
				'excluded' => 1,
			]),
		);

		// Only the select: nothing is replaced before the end of the mount.
		self::assertSame([['select', []]], $this->statements);
	}

	public function testALostLockInARecountReschedulesItsModeAndItsSums(): void {
		$time = $this->createMock(ITimeFactory::class);
		$time->method('getTime')->willReturn(self::NOW);

		$locking = $this->createMock(ILockingProvider::class);
		$locking->method('acquireLock')->willThrowException(new LockedException(StorageCrawlJob::LOCK_NAME));

		$sums = ['files_seen' => 5, 'bytes_seen' => 5000, 'ocr_candidates' => 1, 'pdf_seen' => 2, 'over_cap' => 1, 'excluded' => 1];

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->once())->method('scheduleAfter')
			->with(StorageCrawlJob::class, self::NOW + 5, self::recountArgument(4711, $sums));

		$storageService = $this->createMock(StorageService::class);
		$storageService->expects($this->never())->method('getFilesInMount');

		$job = new StorageCrawlJob(
			$time,
			$jobList,
			$storageService,
			$this->createMock(QueueService::class),
			$this->createMock(FileStateService::class),
			(new \ReflectionClass(ScanStatsService::class))->newInstanceWithoutConstructor(),
			(new \ReflectionClass(SettingsService::class))->newInstanceWithoutConstructor(),
			(new \ReflectionClass(ExclusionService::class))->newInstanceWithoutConstructor(),
			$this->createMock(IAppConfig::class),
			$this->createMock(IDBConnection::class),
			$locking,
			$this->createMock(LoggerInterface::class),
		);

		$this->runJob($job, array_merge(self::recountArgument(4711, $sums), ['budget_seconds' => 20]));
	}

	// -- a database error inside a slice (plan 43-27, red end-to-end run) ---------

	/**
	 * The job on a crawl path: real final services, a queue double the test
	 * steers, and a connection double that counts the transaction calls.
	 */
	private function crawlJob(
		IJobList $jobList,
		StorageService $storageService,
		QueueService $queue,
		IDBConnection $db,
		ILockingProvider $locking,
		?LoggerInterface $logger = null,
	): StorageCrawlJob {
		$time = $this->createMock(ITimeFactory::class);
		$time->method('getTime')->willReturn(self::NOW);

		$appConfig = $this->createMock(IAppConfig::class);
		$appConfig->method('getValueInt')->willReturnCallback(
			static fn (string $app, string $key, int $default = 0): int => $default,
		);
		$appConfig->method('getValueArray')->willReturnCallback(
			static fn (string $app, string $key, array $default = []): array => $default,
		);

		$logger ??= $this->createMock(LoggerInterface::class);

		return new StorageCrawlJob(
			$time,
			$jobList,
			$storageService,
			$queue,
			$this->createMock(FileStateService::class),
			$this->bandStats(),
			new SettingsService($appConfig, $logger, $time),
			new ExclusionService($appConfig, $storageService, $jobList, $logger),
			$appConfig,
			$db,
			$locking,
			$logger,
		);
	}

	/**
	 * A real ScanStatsService (it is final) whose band update finds its row.
	 * The helper scanStats() above knows no function builder, and the band of
	 * a crawl adds its deltas through one.
	 */
	private function bandStats(): ScanStatsService {
		$db = $this->createMock(IDBConnection::class);
		$db->method('getQueryBuilder')->willReturnCallback(function (): IQueryBuilder {
			$expr = $this->createMock(IExpressionBuilder::class);
			$expr->method('eq')->willReturn('eq');

			$func = $this->createMock(IFunctionBuilder::class);
			$func->method('add')->willReturn($this->createMock(IQueryFunction::class));

			$qb = $this->createMock(IQueryBuilder::class);
			$qb->method('expr')->willReturn($expr);
			$qb->method('func')->willReturn($func);
			$qb->method('update')->willReturnSelf();
			$qb->method('set')->willReturnSelf();
			$qb->method('where')->willReturnSelf();
			$qb->method('createNamedParameter')->willReturn(':value');
			$qb->method('executeStatement')->willReturn(1);

			return $qb;
		});

		$time = $this->createMock(ITimeFactory::class);
		$time->method('getDateTime')->willReturn(new \DateTime('@' . self::NOW));

		return new ScanStatsService($db, $time, $this->createMock(LoggerInterface::class));
	}

	/**
	 * @return list<ICacheEntry&MockObject> text files with the ids $from to $to
	 */
	private function entries(int $from, int $to): array {
		$entries = [];
		for ($id = $from; $id <= $to; $id++) {
			$entries[] = $this->entry($id, 'files/datei-' . $id . '.txt', 100, 'text/plain');
		}

		return $entries;
	}

	/**
	 * @return array<string, int>
	 */
	private static function crawlArgument(int $lastFileId, int $retries = 0): array {
		$argument = [
			'storage_id' => 3,
			'root_id' => 12,
			'overridden_root' => 12,
			'last_file_id' => $lastFileId,
		];
		if ($retries > 0) {
			$argument['retries'] = $retries;
		}

		return $argument;
	}

	/**
	 * The red leg of run 43079756645: "database is locked" while a file was put
	 * into the queue. Being a QueuedJob the row was gone before run(), so the
	 * rethrow alone ended the crawl of the mount for good and its files never
	 * reached the index. The slice has to come back with the cursor it arrived
	 * with, because the band it was in is rolled back.
	 */
	public function testADatabaseErrorInASliceReschedulesTheCursorItArrivedWith(): void {
		$storageService = $this->createMock(StorageService::class);
		$storageService->method('mountRootPath')->willReturn('files');
		$storageService->method('getFilesInMount')->willReturn($this->entries(4712, 4714));

		$queue = $this->createMock(QueueService::class);
		$calls = 0;
		$queue->method('enqueue')->willReturnCallback(function () use (&$calls): void {
			if (++$calls === 2) {
				throw new \OCP\DB\Exception('database is locked');
			}
		});

		$db = $this->createMock(IDBConnection::class);
		$db->expects($this->once())->method('beginTransaction');
		$db->expects($this->once())->method('rollBack');
		$db->expects($this->never())->method('commit');

		// Since issue #25 a crawl slice gives back two locks, the crawl marker
		// first and the slice lock after it; each exactly once.
		$locking = $this->fakeLocking();

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->once())->method('scheduleAfter')
			->with(StorageCrawlJob::class, self::NOW + 5, self::crawlArgument(4711, 1));

		$this->runJob(
			$this->crawlJob($jobList, $storageService, $queue, $db, $locking),
			self::crawlArgument(4711),
		);

		self::assertSame([
			'acquire ' . StorageCrawlJob::LOCK_NAME,
			'acquire ' . StorageCrawlJob::CRAWL_ACTIVE_LOCK,
			'release ' . StorageCrawlJob::CRAWL_ACTIVE_LOCK,
			'release ' . StorageCrawlJob::LOCK_NAME,
		], $locking->calls);
		self::assertSame([], $locking->held);
	}

	/**
	 * A band that was committed stays committed: the retry starts behind it and
	 * counts from one again, because the chain made progress.
	 */
	public function testARetryStartsBehindTheLastCommittedBand(): void {
		$storageService = $this->createMock(StorageService::class);
		$storageService->method('mountRootPath')->willReturn('files');
		$storageService->method('getFilesInMount')->willReturn($this->entries(5001, 5300));

		$queue = $this->createMock(QueueService::class);
		$calls = 0;
		$queue->method('enqueue')->willReturnCallback(function () use (&$calls): void {
			// The first band of 250 goes through, the first file of the second
			// one meets the lock.
			if (++$calls === 251) {
				throw new \OCP\DB\Exception('database is locked');
			}
		});

		$db = $this->createMock(IDBConnection::class);
		$db->expects($this->exactly(2))->method('beginTransaction');
		$db->expects($this->once())->method('commit');
		$db->expects($this->once())->method('rollBack');

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->once())->method('scheduleAfter')
			->with(StorageCrawlJob::class, self::NOW + 5, self::crawlArgument(5250, 1));

		$this->runJob(
			$this->crawlJob($jobList, $storageService, $queue, $db, $this->createMock(ILockingProvider::class)),
			self::crawlArgument(5000, 4),
		);
	}

	/**
	 * The bound: a slice that failed five times in a row without committing a
	 * single band is no passing lock. It ends as it did before, with the error
	 * in the log of the instance, instead of trying again forever.
	 */
	public function testTheFifthFailureInARowWithoutProgressEndsTheChainLoudly(): void {
		$storageService = $this->createMock(StorageService::class);
		$storageService->method('mountRootPath')->willReturn('files');
		$storageService->method('getFilesInMount')->willReturn($this->entries(4712, 4714));

		$queue = $this->createMock(QueueService::class);
		$queue->method('enqueue')->willThrowException(new \OCP\DB\Exception('database is locked'));

		$db = $this->createMock(IDBConnection::class);
		$db->expects($this->once())->method('rollBack');

		$locking = $this->fakeLocking();

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->never())->method('scheduleAfter');

		try {
			$this->runJob(
				$this->crawlJob($jobList, $storageService, $queue, $db, $locking),
				self::crawlArgument(4711, 4),
			);
			self::fail('the fifth database error in a row has to end the slice loudly');
		} catch (\OCP\DB\Exception) {
		}

		// Each of the two locks given back exactly once, nothing left held.
		self::assertSame([
			'release ' . StorageCrawlJob::CRAWL_ACTIVE_LOCK,
			'release ' . StorageCrawlJob::LOCK_NAME,
		], array_values(array_filter($locking->calls, static fn (string $call): bool => str_starts_with($call, 'release '))));
		self::assertSame([], $locking->held);
	}

	/**
	 * Only the database is retried. Any other error is a defect of this app,
	 * and a defect that comes back every five seconds is no better than one
	 * that is visible once.
	 */
	public function testAnErrorThatIsNoDatabaseErrorIsNotRetried(): void {
		$storageService = $this->createMock(StorageService::class);
		$storageService->method('mountRootPath')->willReturn('files');
		$storageService->method('getFilesInMount')->willReturn($this->entries(4712, 4714));

		$queue = $this->createMock(QueueService::class);
		$queue->method('enqueue')->willThrowException(new \LogicException('a defect'));

		$db = $this->createMock(IDBConnection::class);
		$db->expects($this->once())->method('rollBack');

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->never())->method('scheduleAfter');

		$this->expectException(\LogicException::class);
		$this->runJob(
			$this->crawlJob($jobList, $storageService, $queue, $db, $this->createMock(ILockingProvider::class)),
			self::crawlArgument(4711),
		);
	}

	/**
	 * The count travels through the other reschedule too: a slice that lost
	 * the lock of the two doors has not made progress.
	 */
	public function testALostLockKeepsTheRetryCount(): void {
		$locking = $this->createMock(ILockingProvider::class);
		$locking->method('acquireLock')->willThrowException(new LockedException(StorageCrawlJob::LOCK_NAME));

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->once())->method('scheduleAfter')
			->with(StorageCrawlJob::class, self::NOW + 5, self::crawlArgument(4711, 3));

		$storageService = $this->createMock(StorageService::class);
		$storageService->expects($this->never())->method('getFilesInMount');

		$this->runJob(
			$this->crawlJob($jobList, $storageService, $this->createMock(QueueService::class), $this->createMock(IDBConnection::class), $locking),
			self::crawlArgument(4711, 3),
		);
	}

	// -- the crawl marker (issue #25, F1) -----------------------------------------

	/**
	 * A locking provider that behaves like the real ones for exclusive locks
	 * (ILockingProvider of nextcloud/ocp v33.0.9, v34.0.6 and v35.0.3: isLocked,
	 * acquireLock, releaseLock, changeLock, releaseAll): a second exclusive
	 * acquire of a held path is a LockedException. It writes down every acquire
	 * and release in order, and it throws on request where a real backend can
	 * throw (a database error of the DBLockingProvider, a broken connection to
	 * Redis).
	 *
	 * @return ILockingProvider&object{held: array<string, int>, calls: list<string>, acquireThrows: array<string, \Throwable>, releaseThrows: array<string, \Throwable>}
	 */
	private function fakeLocking(): ILockingProvider {
		return new class() implements ILockingProvider {
			/** @var array<string, int> */
			public array $held = [];
			/** @var list<string> */
			public array $calls = [];
			/** @var array<string, \Throwable> */
			public array $acquireThrows = [];
			/** @var array<string, \Throwable> */
			public array $releaseThrows = [];

			public function isLocked(string $path, int $type): bool {
				return ($this->held[$path] ?? null) === $type;
			}

			public function acquireLock(string $path, int $type, ?string $readablePath = null): void {
				$this->calls[] = 'acquire ' . $path;
				if (isset($this->acquireThrows[$path])) {
					throw $this->acquireThrows[$path];
				}
				if (isset($this->held[$path])) {
					throw new LockedException($path);
				}
				$this->held[$path] = $type;
			}

			public function releaseLock(string $path, int $type): void {
				$this->calls[] = 'release ' . $path;
				if (isset($this->releaseThrows[$path])) {
					throw $this->releaseThrows[$path];
				}
				unset($this->held[$path]);
			}

			public function changeLock(string $path, int $targetType): void {
				$this->held[$path] = $targetType;
			}

			public function releaseAll(): void {
				$this->held = [];
			}
		};
	}

	/**
	 * What the reconcile of the container is told at this moment: the answer
	 * of CrawlAdvanceService::crawling() on the same locking provider, with no
	 * row in the job list (the row of the running slice is gone since before
	 * run()).
	 */
	private function crawlingNow(ILockingProvider $locking): bool {
		$jobList = $this->createMock(IJobList::class);
		$jobList->method('getJobsIterator')->willReturn([]);

		return (new CrawlAdvanceService($jobList, $this->createMock(LoggerInterface::class), $locking))->crawling();
	}

	/**
	 * A job list and a logger that write into one journal, so that a test can
	 * tell whether the successor was planned before the warning was logged.
	 *
	 * @param list<string> $journal
	 * @param list<array<mixed>> $scheduled
	 * @param list<array{string, array<string, mixed>}> $warnings
	 * @return array{IJobList, LoggerInterface}
	 */
	private function journaled(array &$journal, array &$scheduled, array &$warnings): array {
		$jobList = $this->createMock(IJobList::class);
		$jobList->method('scheduleAfter')->willReturnCallback(
			function (string $class, int $runAfter, mixed $argument) use (&$journal, &$scheduled): void {
				self::assertSame(StorageCrawlJob::class, $class);
				self::assertSame(self::NOW + 5, $runAfter);
				$journal[] = 'scheduled';
				$scheduled[] = (array)$argument;
			},
		);

		$logger = $this->createMock(LoggerInterface::class);
		$logger->method('warning')->willReturnCallback(
			function (string|\Stringable $message, array $context = []) use (&$journal, &$warnings): void {
				$journal[] = 'warning';
				$warnings[] = [(string)$message, $context];
			},
		);

		return [$jobList, $logger];
	}

	/**
	 * A crawl argument with the keys in the order successorArgument() writes
	 * them, so that assertSame compares the shape as well.
	 *
	 * @param array<string, int> $sums
	 * @return array<string, int|string>
	 */
	private static function successorOf(int $lastFileId, int $retries, bool $recount, array $sums = []): array {
		$argument = self::crawlArgument($lastFileId, $retries);
		if (!$recount) {
			return $argument;
		}
		$argument['mode'] = StorageCrawlJob::MODE_RECOUNT;
		foreach (['files_seen', 'bytes_seen', 'ocr_candidates', 'pdf_seen', 'over_cap', 'excluded'] as $key) {
			$argument[$key] = $sums[$key] ?? 0;
		}

		return $argument;
	}

	public function testACrawlSliceHoldsTheCrawlMarkerWhileItRuns(): void {
		$locking = $this->fakeLocking();
		$during = [];

		$storageService = $this->createMock(StorageService::class);
		$storageService->method('mountRootPath')->willReturn('files');
		$storageService->expects($this->once())->method('getFilesInMount')->willReturnCallback(
			function () use ($locking, &$during): array {
				$during[] = $this->crawlingNow($locking);
				return $this->entries(4712, 4714);
			},
		);

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->once())->method('scheduleAfter')
			->with(StorageCrawlJob::class, self::NOW + 5, self::crawlArgument(4714));

		$this->runJob(
			$this->crawlJob($jobList, $storageService, $this->createMock(QueueService::class), $this->createMock(IDBConnection::class), $locking),
			self::crawlArgument(4711),
		);

		// While the slice ran and its row was gone: an unfinished crawl.
		self::assertSame([true], $during);
		// Taken after the slice lock, given back before it.
		self::assertSame([
			'acquire ' . StorageCrawlJob::LOCK_NAME,
			'acquire ' . StorageCrawlJob::CRAWL_ACTIVE_LOCK,
			'release ' . StorageCrawlJob::CRAWL_ACTIVE_LOCK,
			'release ' . StorageCrawlJob::LOCK_NAME,
		], $locking->calls);
		// And afterwards no crawl any more.
		self::assertSame([], $locking->held);
		self::assertFalse($this->crawlingNow($locking));
	}

	public function testARecountSliceNeverTakesTheCrawlMarker(): void {
		$locking = $this->fakeLocking();
		$during = [];

		$time = $this->createMock(ITimeFactory::class);
		$time->method('getTime')->willReturn(self::NOW);

		$storageService = $this->createMock(StorageService::class);
		$storageService->method('mountRootPath')->willReturn('files');
		$pages = [[$this->entry(10, 'files/Report.pdf', 1000, 'application/pdf')], []];
		$storageService->method('getFilesInMount')->willReturnCallback(
			function () use ($locking, &$during, &$pages): array {
				$during[] = [
					'crawling' => $this->crawlingNow($locking),
					'slice_locked' => $locking->isLocked(StorageCrawlJob::LOCK_NAME, ILockingProvider::LOCK_EXCLUSIVE),
				];
				return array_shift($pages) ?? [];
			},
		);

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->never())->method('scheduleAfter');

		$this->runJob(
			$this->recountJob($time, $jobList, $storageService, $this->scanStats(self::finishedRow()), $locking),
			self::recountArgument(0),
		);

		// The recount is no crawl, and it still runs under the slice lock, so
		// the serialisation with the crawl stays as it was.
		self::assertSame([
			['crawling' => false, 'slice_locked' => true],
			['crawling' => false, 'slice_locked' => true],
		], $during);
		self::assertNotContains('acquire ' . StorageCrawlJob::CRAWL_ACTIVE_LOCK, $locking->calls);
		self::assertSame([], $locking->held);
	}

	public function testTheCrawlMarkerIsReleasedWhenTheSliceThrows(): void {
		$storageService = $this->createMock(StorageService::class);
		$storageService->method('mountRootPath')->willReturn('files');
		$storageService->method('getFilesInMount')->willReturn($this->entries(4712, 4714));

		$queue = $this->createMock(QueueService::class);
		$queue->method('enqueue')->willThrowException(new \OCP\DB\Exception('database is locked'));

		$locking = $this->fakeLocking();
		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->never())->method('scheduleAfter');

		try {
			$this->runJob(
				$this->crawlJob($jobList, $storageService, $queue, $this->createMock(IDBConnection::class), $locking),
				self::crawlArgument(4711, 4),
			);
			self::fail('the slice has to end loudly after MAX_RETRIES');
		} catch (\OCP\DB\Exception) {
		}

		self::assertFalse($locking->isLocked(StorageCrawlJob::CRAWL_ACTIVE_LOCK, ILockingProvider::LOCK_EXCLUSIVE));
		self::assertFalse($locking->isLocked(StorageCrawlJob::LOCK_NAME, ILockingProvider::LOCK_EXCLUSIVE));
		self::assertFalse($this->crawlingNow($locking));
	}

	public function testAStaleCrawlMarkerDoesNotStopTheCrawl(): void {
		// The marker of a process that died mid-slice: it lives until the TTL
		// of the locking provider runs out. It is only a signal, the slice lock
		// is what serialises, so the slice crawls anyway and leaves the foreign
		// marker alone.
		$locking = $this->fakeLocking();
		$locking->held[StorageCrawlJob::CRAWL_ACTIVE_LOCK] = ILockingProvider::LOCK_EXCLUSIVE;

		$storageService = $this->createMock(StorageService::class);
		$storageService->method('mountRootPath')->willReturn('files');
		$storageService->expects($this->once())->method('getFilesInMount')->willReturn($this->entries(4712, 4714));

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->once())->method('scheduleAfter')
			->with(StorageCrawlJob::class, self::NOW + 5, self::crawlArgument(4714));

		$this->runJob(
			$this->crawlJob($jobList, $storageService, $this->createMock(QueueService::class), $this->createMock(IDBConnection::class), $locking),
			self::crawlArgument(4711),
		);

		self::assertNotContains('release ' . StorageCrawlJob::CRAWL_ACTIVE_LOCK, $locking->calls);
		self::assertSame([StorageCrawlJob::CRAWL_ACTIVE_LOCK => ILockingProvider::LOCK_EXCLUSIVE], $locking->held);
	}

	public function testALostSliceLockNeverTakesTheCrawlMarker(): void {
		$locking = $this->fakeLocking();
		$locking->held[StorageCrawlJob::LOCK_NAME] = ILockingProvider::LOCK_EXCLUSIVE;

		$storageService = $this->createMock(StorageService::class);
		$storageService->expects($this->never())->method('getFilesInMount');

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->once())->method('scheduleAfter')
			->with(StorageCrawlJob::class, self::NOW + 5, self::crawlArgument(4711));

		$this->runJob(
			$this->crawlJob($jobList, $storageService, $this->createMock(QueueService::class), $this->createMock(IDBConnection::class), $locking),
			self::crawlArgument(4711),
		);

		self::assertSame(['acquire ' . StorageCrawlJob::LOCK_NAME], $locking->calls);
		self::assertSame([StorageCrawlJob::LOCK_NAME => ILockingProvider::LOCK_EXCLUSIVE], $locking->held);
	}

	/**
	 * A passing error while the marker is taken: a database error of the
	 * DBLockingProvider, or a broken connection to Redis as the locking cache.
	 * The marker is taken inside the try whose finally gives the slice lock
	 * back, so nothing stays held; and since the row of this QueuedJob is gone
	 * since before run(), a successor with retries + 1 keeps the chain of the
	 * mount alive, as the retry path of 43-27 does inside the slice.
	 */
	public function testAFailingCrawlMarkerLeavesNoSliceLockBehind(): void {
		$this->assertAFailingMarkerKeepsTheChain(new \OCP\DB\Exception('database is locked'));

		self::assertTrue(class_exists(\RedisException::class), 'ext-redis is missing, the Redis case of isPassingLockError would go untested');
		$this->assertAFailingMarkerKeepsTheChain(new \RedisException('read error on connection'));
	}

	private function assertAFailingMarkerKeepsTheChain(\Throwable $error): void {
		$journal = [];
		$scheduled = [];
		$warnings = [];
		[$jobList, $logger] = $this->journaled($journal, $scheduled, $warnings);

		$locking = $this->fakeLocking();
		$locking->acquireThrows[StorageCrawlJob::CRAWL_ACTIVE_LOCK] = $error;

		$storageService = $this->createMock(StorageService::class);
		$storageService->expects($this->never())->method('getFilesInMount');

		$this->runJob(
			$this->crawlJob($jobList, $storageService, $this->createMock(QueueService::class), $this->createMock(IDBConnection::class), $locking, $logger),
			self::crawlArgument(4711),
		);

		self::assertSame(['scheduled', 'warning'], $journal, get_class($error));
		self::assertSame([self::successorOf(4711, 1, false)], $scheduled);
		self::assertSame(['storage_id', 'retries', 'exception'], array_keys($warnings[0][1]));
		self::assertSame(3, $warnings[0][1]['storage_id']);
		self::assertSame(1, $warnings[0][1]['retries']);
		self::assertSame($error, $warnings[0][1]['exception']);
		self::assertSame([
			'acquire ' . StorageCrawlJob::LOCK_NAME,
			'acquire ' . StorageCrawlJob::CRAWL_ACTIVE_LOCK,
			'release ' . StorageCrawlJob::LOCK_NAME,
		], $locking->calls);
		self::assertSame([], $locking->held);
	}

	public function testACrawlMarkerThatKeepsFailingEndsTheSliceLoudly(): void {
		$locking = $this->fakeLocking();
		$locking->acquireThrows[StorageCrawlJob::CRAWL_ACTIVE_LOCK] = new \OCP\DB\Exception('database is locked');

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->never())->method('scheduleAfter');

		$storageService = $this->createMock(StorageService::class);
		$storageService->expects($this->never())->method('getFilesInMount');

		try {
			$this->runJob(
				$this->crawlJob($jobList, $storageService, $this->createMock(QueueService::class), $this->createMock(IDBConnection::class), $locking),
				self::crawlArgument(4711, 4),
			);
			self::fail('the fifth passing error in a row has to end the slice loudly');
		} catch (\OCP\DB\Exception) {
		}

		self::assertSame([], $locking->held);
	}

	public function testAFailingMarkerReleaseStillReleasesTheSliceLock(): void {
		$locking = $this->fakeLocking();
		$locking->releaseThrows[StorageCrawlJob::CRAWL_ACTIVE_LOCK] = new \RuntimeException('the locking backend went away');

		$storageService = $this->createMock(StorageService::class);
		$storageService->method('mountRootPath')->willReturn('files');
		$storageService->method('getFilesInMount')->willReturn($this->entries(4712, 4714));

		try {
			$this->runJob(
				$this->crawlJob($this->createMock(IJobList::class), $storageService, $this->createMock(QueueService::class), $this->createMock(IDBConnection::class), $locking),
				self::crawlArgument(4711),
			);
			self::fail('a throwing release of the marker is not swallowed');
		} catch (\RuntimeException $e) {
			self::assertSame('the locking backend went away', $e->getMessage());
		}

		self::assertContains('release ' . StorageCrawlJob::LOCK_NAME, $locking->calls);
		self::assertFalse($locking->isLocked(StorageCrawlJob::LOCK_NAME, ILockingProvider::LOCK_EXCLUSIVE));
	}

	public function testAnUnexpectedErrorAtTheCrawlMarkerEndsTheSliceAtOnce(): void {
		// No passing error: a defect or a configuration that never works. It
		// is not tried five times before anybody sees it.
		$journal = [];
		$scheduled = [];
		$warnings = [];
		[$jobList, $logger] = $this->journaled($journal, $scheduled, $warnings);

		$locking = $this->fakeLocking();
		$locking->acquireThrows[StorageCrawlJob::CRAWL_ACTIVE_LOCK] = new \RuntimeException('a defect');

		$storageService = $this->createMock(StorageService::class);
		$storageService->expects($this->never())->method('getFilesInMount');

		try {
			$this->runJob(
				$this->crawlJob($jobList, $storageService, $this->createMock(QueueService::class), $this->createMock(IDBConnection::class), $locking, $logger),
				self::crawlArgument(4711),
			);
			self::fail('an unexpected error at the marker has to end the slice at once');
		} catch (\RuntimeException $e) {
			self::assertSame('a defect', $e->getMessage());
		}

		self::assertSame([], $journal);
		self::assertSame([], $locking->held);
	}

	/**
	 * I-45-23-06: since v1.2.0 run() caught only a LockedException when it took
	 * the slice lock, and a database error of the DBLockingProvider or a broken
	 * connection to Redis ended the chain of the mount there without a
	 * successor, as it did inside the slice before 43-27.
	 */
	public function testADatabaseErrorAtTheSliceLockKeepsTheChain(): void {
		$sums = ['files_seen' => 5, 'bytes_seen' => 5000, 'ocr_candidates' => 1, 'pdf_seen' => 2, 'over_cap' => 1, 'excluded' => 1];

		$this->assertAFailingSliceLockKeepsTheChain(new \OCP\DB\Exception('database is locked'), false, []);
		$this->assertAFailingSliceLockKeepsTheChain(new \OCP\DB\Exception('database is locked'), true, $sums);

		self::assertTrue(class_exists(\RedisException::class), 'ext-redis is missing, the Redis case of isPassingLockError would go untested');
		$this->assertAFailingSliceLockKeepsTheChain(new \RedisException('read error on connection'), false, []);
		$this->assertAFailingSliceLockKeepsTheChain(new \RedisException('read error on connection'), true, $sums);
	}

	/**
	 * @param array<string, int> $sums
	 */
	private function assertAFailingSliceLockKeepsTheChain(\Throwable $error, bool $recount, array $sums): void {
		$journal = [];
		$scheduled = [];
		$warnings = [];
		[$jobList, $logger] = $this->journaled($journal, $scheduled, $warnings);

		$locking = $this->fakeLocking();
		$locking->acquireThrows[StorageCrawlJob::LOCK_NAME] = $error;

		$storageService = $this->createMock(StorageService::class);
		$storageService->expects($this->never())->method('getFilesInMount');

		$argument = $recount ? self::recountArgument(4711, $sums) : self::crawlArgument(4711);
		$this->runJob(
			$this->crawlJob($jobList, $storageService, $this->createMock(QueueService::class), $this->createMock(IDBConnection::class), $locking, $logger),
			$argument,
		);

		$label = get_class($error) . ($recount ? ' recount' : ' crawl');
		self::assertSame(['scheduled', 'warning'], $journal, $label);
		self::assertSame([self::successorOf(4711, 1, $recount, $sums)], $scheduled, $label);
		self::assertSame(['storage_id', 'retries', 'exception'], array_keys($warnings[0][1]), $label);
		self::assertSame(1, $warnings[0][1]['retries'], $label);
		// The slice lock was never held: nothing to give back, no marker.
		self::assertSame(['acquire ' . StorageCrawlJob::LOCK_NAME], $locking->calls, $label);
	}

	public function testASliceLockThatKeepsFailingEndsTheChainLoudly(): void {
		$locking = $this->fakeLocking();
		$locking->acquireThrows[StorageCrawlJob::LOCK_NAME] = new \OCP\DB\Exception('database is locked');

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->never())->method('scheduleAfter');

		$this->expectException(\OCP\DB\Exception::class);
		$this->runJob(
			$this->crawlJob($jobList, $this->createMock(StorageService::class), $this->createMock(QueueService::class), $this->createMock(IDBConnection::class), $locking),
			self::crawlArgument(4711, 4),
		);
	}

	public function testAnUnexpectedErrorAtTheSliceLockEndsTheChainAtOnce(): void {
		$journal = [];
		$scheduled = [];
		$warnings = [];
		[$jobList, $logger] = $this->journaled($journal, $scheduled, $warnings);

		$locking = $this->fakeLocking();
		$locking->acquireThrows[StorageCrawlJob::LOCK_NAME] = new \RuntimeException('a defect');

		try {
			$this->runJob(
				$this->crawlJob($jobList, $this->createMock(StorageService::class), $this->createMock(QueueService::class), $this->createMock(IDBConnection::class), $locking, $logger),
				self::crawlArgument(4711),
			);
			self::fail('an unexpected error at the slice lock has to end the chain at once');
		} catch (\RuntimeException $e) {
			self::assertSame('a defect', $e->getMessage());
		}

		self::assertSame([], $journal);
	}

	// -- the counters per mount (issue #64, E-47-04) -------------------------------
	//
	// Every one of the five calls of the job into the counters (beginMount,
	// add, finishMount, forMount, replaceMount) carries the root of the mount
	// next to its storage: Team Folders in the root jail share one storage, and
	// a counter keyed by the storage alone was set back by every chain that
	// started and overwritten by every recount of one folder.

	/** @var list<array{kind: string, table: string, where: array<string, mixed>, sets: array<string, mixed>}> */
	private array $mountStatements = [];

	/**
	 * A real ScanStatsService on a connection that writes down, per statement,
	 * the table, the conditions with their values and what was set. Updates
	 * find their row; a select answers with the given row.
	 *
	 * @param array<string, mixed>|null $row
	 */
	private function mountRecorder(?array $row = null): ScanStatsService {
		$db = $this->createMock(IDBConnection::class);
		$db->method('getQueryBuilder')->willReturnCallback(function () use ($row): IQueryBuilder {
			$record = ['kind' => 'select', 'table' => '', 'where' => [], 'sets' => [], 'params' => []];

			$expr = $this->createMock(IExpressionBuilder::class);
			$expr->method('eq')->willReturnCallback(static function (string $column, mixed $param) use (&$record): string {
				$record['where'][$column] = $record['params'][$param] ?? $param;

				return 'eq ' . $column;
			});
			$expr->method('isNotNull')->willReturnCallback(static function (string $column) use (&$record): string {
				$record['where'][$column] = 'is not null';

				return 'not null ' . $column;
			});

			$func = $this->createMock(IFunctionBuilder::class);
			$func->method('add')->willReturn($this->createMock(IQueryFunction::class));

			$qb = $this->createMock(IQueryBuilder::class);
			$qb->method('expr')->willReturn($expr);
			$qb->method('func')->willReturn($func);
			$qb->method('select')->willReturnSelf();
			$qb->method('where')->willReturnSelf();
			$qb->method('andWhere')->willReturnSelf();
			$qb->method('setMaxResults')->willReturnSelf();
			$qb->method('from')->willReturnCallback(static function (string $table) use ($qb, &$record): IQueryBuilder {
				$record['table'] = $table;

				return $qb;
			});
			$qb->method('update')->willReturnCallback(static function (string $table) use ($qb, &$record): IQueryBuilder {
				$record['kind'] = 'update';
				$record['table'] = $table;

				return $qb;
			});
			$qb->method('createNamedParameter')->willReturnCallback(static function (mixed $value) use (&$record): string {
				$name = ':p' . count($record['params']);
				$record['params'][$name] = $value;

				return $name;
			});
			$qb->method('set')->willReturnCallback(static function (string $column, mixed $value) use ($qb, &$record): IQueryBuilder {
				$record['sets'][$column] = is_string($value) ? (array_key_exists($value, $record['params']) ? $record['params'][$value] : $value) : 'function';

				return $qb;
			});
			$keep = function () use (&$record): void {
				$this->mountStatements[] = ['kind' => $record['kind'], 'table' => $record['table'], 'where' => $record['where'], 'sets' => $record['sets']];
			};
			$qb->method('executeStatement')->willReturnCallback(static function () use ($keep): int {
				$keep();

				return 1;
			});
			$qb->method('executeQuery')->willReturnCallback(function () use ($keep, $row): IResult {
				$keep();
				$result = $this->createMock(IResult::class);
				$result->method('fetch')->willReturn($row ?? false);

				return $result;
			});

			return $qb;
		});
		$db->method('insertIgnoreConflict')->willReturnCallback(function (string $table, array $values): int {
			$this->mountStatements[] = ['kind' => 'insert', 'table' => $table, 'where' => [], 'sets' => $values];

			return 1;
		});

		$time = $this->createMock(ITimeFactory::class);
		$time->method('getDateTime')->willReturn(new \DateTime('@' . self::NOW));

		return new ScanStatsService($db, $time, $this->createMock(LoggerInterface::class));
	}

	/** A crawl job whose queue takes every file and whose counters are the given service. */
	private function perMountCrawlJob(StorageService $storageService, ScanStatsService $scanStats, IJobList $jobList): StorageCrawlJob {
		$time = $this->createMock(ITimeFactory::class);
		$time->method('getTime')->willReturn(self::NOW);

		$appConfig = $this->createMock(IAppConfig::class);
		$appConfig->method('getValueInt')->willReturnCallback(
			static fn (string $app, string $key, int $default = 0): int => $default,
		);
		$appConfig->method('getValueArray')->willReturnCallback(
			static fn (string $app, string $key, array $default = []): array => $default,
		);
		$logger = $this->createMock(LoggerInterface::class);

		return new StorageCrawlJob(
			$time,
			$jobList,
			$storageService,
			$this->createMock(QueueService::class),
			$this->createMock(FileStateService::class),
			$scanStats,
			new SettingsService($appConfig, $logger, $time),
			new ExclusionService($appConfig, $storageService, $jobList, $logger),
			$appConfig,
			$this->createMock(IDBConnection::class),
			$this->createMock(ILockingProvider::class),
			$logger,
		);
	}

	/** Every statement went to the table per mount, keyed by storage 3 and the given root. */
	private function assertEveryStatementIsOfTheMount(int $rootId): void {
		self::assertNotSame([], $this->mountStatements);
		foreach ($this->mountStatements as $index => $statement) {
			self::assertSame('findling_scan_mounts', $statement['table'], 'statement ' . $index);
			if ($statement['kind'] === 'insert') {
				self::assertSame(3, $statement['sets']['storage_id'] ?? null, 'statement ' . $index);
				self::assertSame($rootId, $statement['sets']['root_id'] ?? null, 'statement ' . $index);
			} else {
				self::assertSame(3, $statement['where']['storage_id'] ?? null, 'statement ' . $index);
				self::assertSame($rootId, $statement['where']['root_id'] ?? null, 'statement ' . $index);
			}
		}
	}

	public function testACrawlFromTheStartCountsIntoTheRowOfItsMount(): void {
		// Team Folder 13 of a shared storage: its chain begins at nought and
		// may set back its own row only. The key is root_id of the argument,
		// the root of the mount, and not the overridden root the walk starts at.
		$storageService = $this->createMock(StorageService::class);
		$storageService->method('mountRootPath')->willReturn('__groupfolders/13');
		$storageService->method('getFilesInMount')->with(3, 14, 0, StorageCrawlJob::BATCH_SIZE)->willReturn($this->entries(5001, 5003));

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->once())->method('scheduleAfter');

		$this->runJob(
			$this->perMountCrawlJob($storageService, $this->mountRecorder(), $jobList),
			['storage_id' => 3, 'root_id' => 13, 'overridden_root' => 14, 'last_file_id' => 0],
		);

		// The begin (zeros, no finished_at) and the band of three files.
		self::assertSame(['update', 'update'], array_column($this->mountStatements, 'kind'));
		self::assertSame(0, $this->mountStatements[0]['sets']['files_seen'] ?? null);
		self::assertArrayHasKey('finished_at', $this->mountStatements[0]['sets']);
		self::assertNull($this->mountStatements[0]['sets']['finished_at']);
		self::assertSame(5003, $this->mountStatements[1]['sets']['cursor_file_id'] ?? null);
		$this->assertEveryStatementIsOfTheMount(13);
	}

	public function testTheEndOfAMountFinishesTheRowOfItsMount(): void {
		$storageService = $this->createMock(StorageService::class);
		$storageService->method('mountRootPath')->willReturn('__groupfolders/12');
		$storageService->method('getFilesInMount')->willReturn([]);

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->never())->method('scheduleAfter');

		$this->runJob(
			$this->perMountCrawlJob($storageService, $this->mountRecorder(), $jobList),
			self::crawlArgument(4711),
		);

		$last = $this->mountStatements[count($this->mountStatements) - 1] ?? [];
		self::assertInstanceOf(\DateTimeInterface::class, $last['sets']['finished_at'] ?? null);
		self::assertSame(4711, $last['sets']['cursor_file_id'] ?? null);
		$this->assertEveryStatementIsOfTheMount(12);
	}

	public function testARecountReadsAndReplacesTheRowOfItsMount(): void {
		$time = $this->createMock(ITimeFactory::class);
		$time->method('getTime')->willReturn(self::NOW);

		$storageService = $this->createMock(StorageService::class);
		$storageService->method('mountRootPath')->willReturn('__groupfolders/12');
		$storageService->expects($this->exactly(2))->method('getFilesInMount')->willReturnOnConsecutiveCalls(
			[$this->entry(10, '__groupfolders/12/Report.pdf', 1000, 'application/pdf')],
			[],
		);

		$jobList = $this->createMock(IJobList::class);
		$jobList->expects($this->never())->method('scheduleAfter');

		$row = self::finishedRow();
		$row['root_id'] = 12;
		$this->runJob(
			$this->recountJob($time, $jobList, $storageService, $this->mountRecorder($row)),
			self::recountArgument(0),
		);

		self::assertSame(['select', 'update'], array_column($this->mountStatements, 'kind'));
		self::assertSame('is not null', $this->mountStatements[1]['where']['finished_at'] ?? null, 'a crawl owns an unfinished row');
		self::assertSame(1, $this->mountStatements[1]['sets']['files_seen'] ?? null);
		$this->assertEveryStatementIsOfTheMount(12);
	}
}
