<?php

declare(strict_types=1);

namespace OCA\Findling\Tests\Unit;

use Doctrine\DBAL\Schema\Table;
use OCA\Findling\AppInfo\Application;
use OCA\Findling\BackgroundJobs\ScanRecountJob;
use OCA\Findling\BackgroundJobs\StorageCrawlJob;
use OCA\Findling\Migration\Version001702Date20261203000000;
use OCA\Findling\Service\ScanStatsService;
use OCA\Findling\Service\SettingsService;
use OCA\Findling\Service\StorageService;
use OCP\AppFramework\Utility\ITimeFactory;
use OCP\BackgroundJob\IJobList;
use OCP\DB\ISchemaWrapper;
use OCP\IAppConfig;
use OCP\Migration\IOutput;
use PHPUnit\Framework\Attributes\CoversClass;
use PHPUnit\Framework\TestCase;
use Psr\Log\LoggerInterface;

/**
 * The patch step to 1.7.2: the table of the scan counters per mount, and the
 * recount that fills it without anybody doing anything (issue #64, E-47-04,
 * E-47-10).
 *
 * The schema half is observed on a recording schema: one new table with the
 * key (storage_id, root_id), nothing at all when it is there already, and the
 * table of 1.7.1 never named. The data half is observed where it lands, in a
 * small store of the app configuration, and then driven one step further: the
 * ScanRecountJob of the next cron run plans a recount chain per mount.
 */
#[CoversClass(Version001702Date20261203000000::class)]
final class Version001702Date20261203000000Test extends TestCase {
	private const NOW = 1_801_000_000;

	/** @var array<string, int> */
	private array $ints = [];

	/** @var list<string> */
	private array $deleted = [];

	/** @var list<string> */
	private array $intWrites = [];

	/** @var list<string> every table name the schema was asked about or given */
	private array $tablesNamed = [];

	/** @var array<string, array<string, mixed>> the columns of the created table */
	private array $columns = [];

	/** @var list<array{list<string>, string}> */
	private array $primaryKeys = [];

	private function time(): ITimeFactory {
		$time = $this->createMock(ITimeFactory::class);
		$time->method('getTime')->willReturn(self::NOW);

		return $time;
	}

	private function appConfig(): IAppConfig {
		$appConfig = $this->createMock(IAppConfig::class);
		$appConfig->method('getValueInt')->willReturnCallback(
			function (string $app, string $key, int $default = 0): int {
				self::assertSame('findling', $app);

				return $this->ints[$key] ?? $default;
			},
		);
		$appConfig->method('setValueInt')->willReturnCallback(
			function (string $app, string $key, int $value): bool {
				self::assertSame('findling', $app);
				$this->intWrites[] = $key;
				$this->ints[$key] = $value;

				return true;
			},
		);
		$appConfig->method('deleteKey')->willReturnCallback(
			function (string $app, string $key): void {
				self::assertSame('findling', $app);
				$this->deleted[] = $key;
				unset($this->ints[$key]);
			},
		);
		$appConfig->method('getValueArray')->willReturnCallback(
			static fn (string $app, string $key, array $default = []): array => $default,
		);
		$appConfig->method('getValueString')->willReturnCallback(
			static fn (string $app, string $key, string $default = ''): string => $default,
		);

		return $appConfig;
	}

	/** A schema that has the named tables and records what is made. */
	private function schema(array $existing): ISchemaWrapper {
		$table = $this->createMock(Table::class);
		$table->method('addColumn')->willReturnCallback(function (string $name, string $type, array $options = []) {
			$this->columns[$name] = ['type' => $type] + $options;

			return null;
		});
		$table->method('setPrimaryKey')->willReturnCallback(function (array $columns, string|false $name = false) use ($table): Table {
			$this->primaryKeys[] = [$columns, (string)$name];

			return $table;
		});

		$schema = $this->createMock(ISchemaWrapper::class);
		$schema->method('hasTable')->willReturnCallback(function (string $name) use ($existing): bool {
			$this->tablesNamed[] = $name;

			return in_array($name, $existing, true);
		});
		$schema->method('createTable')->willReturnCallback(function (string $name) use ($table): Table {
			$this->tablesNamed[] = $name;

			return $table;
		});
		$schema->expects(self::never())->method('dropTable');
		$schema->expects(self::never())->method('getTable');

		return $schema;
	}

	private function migration(?IAppConfig $appConfig = null): Version001702Date20261203000000 {
		return new Version001702Date20261203000000($appConfig ?? $this->appConfig(), $this->time());
	}

	public function testTheClassNameIsTheFileName(): void {
		$file = (new \ReflectionClass(Version001702Date20261203000000::class))->getFileName();

		self::assertIsString($file);
		self::assertSame('Version001702Date20261203000000.php', basename($file));
	}

	public function testTheTablePerMountIsCreatedWithTheMountAsItsKey(): void {
		$schema = $this->schema(['findling_scan_stats']);

		$result = $this->migration()->changeSchema($this->createMock(IOutput::class), static fn (): ISchemaWrapper => $schema, []);

		self::assertSame($schema, $result);
		self::assertSame([[['storage_id', 'root_id'], 'findling_sm_id']], $this->primaryKeys);
		self::assertSame(
			['storage_id', 'root_id', 'files_seen', 'bytes_seen', 'ocr_candidates', 'pdf_seen', 'over_cap', 'excluded', 'cursor_file_id', 'finished_at', 'updated_at'],
			array_keys($this->columns),
		);
		self::assertTrue($this->columns['root_id']['notnull']);
		self::assertFalse($this->columns['finished_at']['notnull'], 'a null finished_at is the provisional mark');
		self::assertLessThanOrEqual(30, strlen('oc_' . ScanStatsService::MOUNT_TABLE_NAME));
		// The table of 1.7.1 is not even named: no rebuild of its key, no copy,
		// no delete. A downgrade finds it as 1.7.1 left it.
		self::assertNotContains(ScanStatsService::TABLE_NAME, $this->tablesNamed);
	}

	public function testASecondRunChangesNothing(): void {
		$schema = $this->schema(['findling_scan_stats', 'findling_scan_mounts']);
		$schema->expects(self::never())->method('createTable');

		$result = $this->migration()->changeSchema($this->createMock(IOutput::class), static fn (): ISchemaWrapper => $schema, []);

		self::assertNull($result);
		self::assertSame([], $this->columns);
	}

	public function testTheNewTableIsRecountedWithoutAnybodyDoingAnything(): void {
		// The state of an instance under 1.7.1: the last recount round started
		// an hour ago and nothing is marked. Positive control first: without
		// the migration no round is due for another 23 hours.
		$this->ints[SettingsService::KEY_SCAN_RECOUNTED_AT] = self::NOW - 3600;
		$appConfig = $this->appConfig();
		$settings = new SettingsService($appConfig, $this->createMock(LoggerInterface::class), $this->time());
		self::assertFalse($settings->scanRecountDue(self::NOW));

		$this->migration($appConfig)->postSchemaChange($this->createMock(IOutput::class), static fn () => null, []);

		self::assertTrue($settings->scanRecountDue(self::NOW));
		self::assertSame(self::NOW, $this->ints[SettingsService::KEY_SCAN_STALE_SINCE] ?? null);

		// The next run of ScanRecountJob plans one recount chain per mount,
		// each of which ends in replaceMount() on a mount without a row.
		$storageService = $this->createMock(StorageService::class);
		$storageService->method('getMounts')->willReturn([
			['storage_id' => 1, 'root_id' => 11, 'overridden_root' => 11],
			['storage_id' => 1, 'root_id' => 12, 'overridden_root' => 12],
		]);
		$planned = [];
		$jobList = $this->createMock(IJobList::class);
		$jobList->method('getJobsIterator')->willReturn([]);
		$jobList->method('add')->willReturnCallback(function (string $class, mixed $argument) use (&$planned): void {
			self::assertSame(StorageCrawlJob::class, $class);
			$planned[] = $argument;
		});
		$job = new ScanRecountJob($this->time(), $jobList, $storageService, $settings, $this->createMock(LoggerInterface::class));
		(new \ReflectionMethod($job, 'run'))->invoke($job, null);

		self::assertSame([[1, 11], [1, 12]], array_map(static fn (array $a): array => [$a['storage_id'], $a['root_id']], $planned));
		self::assertSame([StorageCrawlJob::MODE_RECOUNT, StorageCrawlJob::MODE_RECOUNT], array_column($planned, 'mode'));
	}

	public function testAnExistingMarkIsKeptAndAReplayThrowsNothing(): void {
		$this->ints[SettingsService::KEY_SCAN_STALE_SINCE] = 42;
		$appConfig = $this->appConfig();
		$output = $this->createMock(IOutput::class);

		$this->migration($appConfig)->postSchemaChange($output, static fn () => null, []);
		$this->migration($appConfig)->postSchemaChange($output, static fn () => null, []);

		self::assertSame([], $this->intWrites);
		self::assertSame(42, $this->ints[SettingsService::KEY_SCAN_STALE_SINCE]);
		self::assertSame([SettingsService::KEY_SCAN_RECOUNTED_AT, SettingsService::KEY_SCAN_RECOUNTED_AT], $this->deleted);
	}

	/**
	 * Issue #51: the migration names no class of the app, because an update
	 * runs with the classes of 1.7.1 loaded, where MOUNT_TABLE_NAME does not
	 * exist. The literals it carries instead are held against the constants.
	 */
	public function testTheLiteralsMirrorTheConstantsOfTheApp(): void {
		self::assertSame(Application::APP_ID, Version001702Date20261203000000::APP_ID);
		self::assertSame(ScanStatsService::MOUNT_TABLE_NAME, Version001702Date20261203000000::MOUNT_TABLE);
		self::assertSame(SettingsService::KEY_SCAN_STALE_SINCE, Version001702Date20261203000000::STALE_KEY);
		self::assertSame(SettingsService::KEY_SCAN_RECOUNTED_AT, Version001702Date20261203000000::RECOUNTED_AT_KEY);
	}

	public function testTheMigrationAsksTheContainerForNothing(): void {
		$constructor = (new \ReflectionClass(Version001702Date20261203000000::class))->getConstructor();
		self::assertNotNull($constructor);

		$types = [];
		foreach ($constructor->getParameters() as $parameter) {
			$type = $parameter->getType();
			self::assertInstanceOf(\ReflectionNamedType::class, $type);
			$types[] = $type->getName();
		}

		self::assertSame([IAppConfig::class, ITimeFactory::class], $types);
	}
}
