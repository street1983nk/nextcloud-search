<?php

declare(strict_types=1);

namespace OCA\Findling\Tests\Unit;

use OCA\Findling\Service\AdminViewService;
use OCA\Findling\Service\ExAppService;
use OCA\Findling\Service\ExclusionService;
use OCA\Findling\Service\FileStateService;
use OCA\Findling\Service\LockingCheckService;
use OCA\Findling\Service\ParallelSearchService;
use OCA\Findling\Service\PathResolverService;
use OCA\Findling\Service\QueueService;
use OCA\Findling\Service\ReaderContext;
use OCA\Findling\Service\ScanStatsService;
use OCA\Findling\Service\SettingsService;
use OCA\Findling\Service\StorageService;
use OCP\App\IAppManager;
use OCP\AppFramework\Utility\ITimeFactory;
use OCP\BackgroundJob\IJobList;
use OCP\DB\IResult;
use OCP\DB\QueryBuilder\IExpressionBuilder;
use OCP\DB\QueryBuilder\IQueryBuilder;
use OCP\Files\Cache\IFileAccess;
use OCP\Files\Config\IUserMountCache;
use OCP\Files\IRootFolder;
use OCP\IAppConfig;
use OCP\ICacheFactory;
use OCP\IConfig;
use OCP\IDateTimeFormatter;
use OCP\IDBConnection;
use OCP\IL10N;
use OCP\IUserManager;
use OCP\IUserSession;
use PHPUnit\Framework\Attributes\CoversClass;
use PHPUnit\Framework\TestCase;
use Psr\Log\LoggerInterface;

/**
 * The page asks the counters with the roots of its own mount list (issue #64,
 * E-47-04, E-47-10).
 *
 * ScanStatsServiceTest holds the arithmetic; this file holds the wiring of
 * AdminViewService::overview(): the roots come out of the same getMounts()
 * the storages come from, the overlap test asks a path only for a storage
 * with two or more roots, and the figure of a storage of Team Folders is the
 * sum of its mounts once both are through, while it is the row of 1.7.1 as
 * long as one is missing.
 */
#[CoversClass(AdminViewService::class)]
final class AdminViewServiceMountRootsTest extends TestCase {
	/** Rows per table, as the database hands them out. @var array<string, list<array<string, mixed>>> */
	private array $tables = [];

	/** The tables the counters asked, in order. @var list<string> */
	private array $asked = [];

	/** The roots whose path was asked, as storage:root. @var list<string> */
	private array $pathsAsked = [];

	/** A connection that answers every select of the counters out of $this->tables, by table. */
	private function countersDb(): IDBConnection {
		$db = $this->createMock(IDBConnection::class);
		$db->method('getQueryBuilder')->willReturnCallback(function (): IQueryBuilder {
			$table = '';
			$qb = $this->createMock(IQueryBuilder::class);
			$qb->method('select')->willReturnSelf();
			$qb->method('where')->willReturnSelf();
			$qb->method('expr')->willReturn($this->createMock(IExpressionBuilder::class));
			$qb->method('createNamedParameter')->willReturn(':p');
			$qb->method('from')->willReturnCallback(static function (string $name) use ($qb, &$table): IQueryBuilder {
				$table = $name;

				return $qb;
			});
			$qb->method('executeQuery')->willReturnCallback(function () use (&$table): IResult {
				$this->asked[] = $table;
				$rows = $this->tables[$table] ?? [];
				$result = $this->createMock(IResult::class);
				$result->method('fetch')->willReturnCallback(static function () use (&$rows): mixed {
					return array_shift($rows) ?? false;
				});

				return $result;
			});

			return $qb;
		});

		return $db;
	}

	private function view(): AdminViewService {
		$appConfig = $this->createMock(IAppConfig::class);
		$appConfig->method('getValueInt')->willReturnCallback(static fn (string $app, string $key, int $default = 0): int => $default);
		$appConfig->method('getValueBool')->willReturnCallback(static fn (string $app, string $key, bool $default = false): bool => $default);
		$appConfig->method('getValueString')->willReturnCallback(static fn (string $app, string $key, string $default = ''): string => $default);
		$appConfig->method('getValueArray')->willReturnCallback(static fn (string $app, string $key, array $default = []): array => $default);

		$logger = $this->createMock(LoggerInterface::class);
		$jobList = $this->createMock(IJobList::class);
		$time = $this->createMock(ITimeFactory::class);
		$time->method('getTime')->willReturn(1_800_000_000);

		// Storage 1 carries two Team Folders in the root jail, storage 5 a home.
		$storage = $this->createMock(StorageService::class);
		$storage->method('getMounts')->willReturn([
			['storage_id' => 1, 'root_id' => 11, 'overridden_root' => 11],
			['storage_id' => 1, 'root_id' => 12, 'overridden_root' => 12],
			['storage_id' => 5, 'root_id' => 50, 'overridden_root' => 51],
		]);
		$storage->method('knownRootPath')->willReturnCallback(function (int $storageId, int $rootId): ?string {
			$this->pathsAsked[] = $storageId . ':' . $rootId;

			return '__groupfolders/' . $rootId;
		});

		$settings = new SettingsService($appConfig, $logger, $time);
		$session = $this->createMock(IUserSession::class);
		$exApp = $this->createMock(ExAppService::class);
		$exApp->method('adminSend')->willReturn(['kind' => ExAppService::ADMIN_UNREACHABLE, 'body' => null]);
		$exApp->method('adminGet')->willReturn(null);

		$scanTime = $this->createMock(ITimeFactory::class);
		$scanTime->method('getDateTime')->willReturn(new \DateTime('@1800000000'));

		return new AdminViewService(
			$this->createMock(FileStateService::class),
			$this->createMock(QueueService::class),
			$exApp,
			new ScanStatsService($this->countersDb(), $scanTime, $logger),
			new PathResolverService(
				$this->createMock(IUserMountCache::class),
				$this->createMock(IFileAccess::class),
				$this->createMock(IRootFolder::class),
				$this->createMock(IDBConnection::class),
				$logger,
				new ReaderContext($session, $this->createMock(IUserManager::class)),
			),
			$storage,
			$settings,
			new ExclusionService($appConfig, $storage, $jobList, $logger),
			$appConfig,
			$session,
			$time,
			$this->createMock(IL10N::class),
			$this->createMock(IDateTimeFormatter::class),
			new ParallelSearchService($this->createMock(IAppManager::class)),
			new LockingCheckService($this->createMock(IConfig::class)),
			$jobList,
			$logger,
			$this->createMock(ICacheFactory::class),
		);
	}

	/** @param array<string, mixed> $row */
	private function row(string $table, array $row): void {
		$this->tables[$table][] = $row + [
			'bytes_seen' => 0, 'ocr_candidates' => 0, 'pdf_seen' => 0, 'over_cap' => 0, 'excluded' => 0,
			'finished_at' => '2026-12-03 00:00:00',
		];
	}

	/**
	 * Every value under the given key anywhere in the answer.
	 *
	 * @param array<array-key, mixed> $answer
	 * @return list<mixed>
	 */
	private static function valuesOf(array $answer, string $key): array {
		$found = [];
		array_walk_recursive($answer, static function (mixed $value, int|string $at) use ($key, &$found): void {
			if ($at === $key) {
				$found[] = $value;
			}
		});

		return $found;
	}

	public function testTheFigureOfATeamFolderStorageIsTheSumOfItsMounts(): void {
		$this->row(ScanStatsService::TABLE_NAME, ['storage_id' => 1, 'files_seen' => 500]);
		$this->row(ScanStatsService::TABLE_NAME, ['storage_id' => 5, 'files_seen' => 7]);
		$this->row(ScanStatsService::MOUNT_TABLE_NAME, ['storage_id' => 1, 'root_id' => 11, 'files_seen' => 30]);
		$this->row(ScanStatsService::MOUNT_TABLE_NAME, ['storage_id' => 1, 'root_id' => 12, 'files_seen' => 20]);
		$this->row(ScanStatsService::MOUNT_TABLE_NAME, ['storage_id' => 5, 'root_id' => 50, 'files_seen' => 8]);

		$overview = $this->view()->overview();

		self::assertContains(ScanStatsService::MOUNT_TABLE_NAME, $this->asked, 'the page asks the counters per mount');
		self::assertContains(3, self::valuesOf($overview, 'mountsTotal'), 'two Team Folders and a home are three mounts');
		self::assertNotContains(2, self::valuesOf($overview, 'mountsTotal'));
		self::assertContains(58, self::valuesOf($overview, 'indexable'), '30 + 20 + 8 out of the rows per mount');
		sort($this->pathsAsked);
		self::assertSame(['1:11', '1:12'], $this->pathsAsked, 'a storage with one root needs no path');
	}

	public function testWhileOneMountIsMissingTheStorageKeepsItsFigureOf171(): void {
		$this->row(ScanStatsService::TABLE_NAME, ['storage_id' => 1, 'files_seen' => 500]);
		$this->row(ScanStatsService::TABLE_NAME, ['storage_id' => 5, 'files_seen' => 7]);
		$this->row(ScanStatsService::MOUNT_TABLE_NAME, ['storage_id' => 1, 'root_id' => 11, 'files_seen' => 30]);

		$overview = $this->view()->overview();

		self::assertContains(507, self::valuesOf($overview, 'indexable'), 'the rows of 1.7.1 for both storages');
		self::assertContains(2, self::valuesOf($overview, 'mountsTotal'));
	}
}
