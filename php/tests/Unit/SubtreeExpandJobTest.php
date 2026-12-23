<?php

declare(strict_types=1);

namespace OCA\Findling\Tests\Unit;

use OCA\Findling\BackgroundJobs\SubtreeExpandJob;
use OCA\Findling\Db\QueueMapper;
use OCA\Findling\Service\ExclusionService;
use OCA\Findling\Service\FileStateService;
use OCA\Findling\Service\QueueService;
use OCA\Findling\Service\SettingsService;
use OCA\Findling\Service\StorageService;
use OCP\AppFramework\Utility\ITimeFactory;
use OCP\BackgroundJob\IJobList;
use OCP\Files\Cache\ICacheEntry;
use OCP\IAppConfig;
use OCP\IDBConnection;
use PHPUnit\Framework\Attributes\CoversClass;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\MockObject\MockObject;
use PHPUnit\Framework\TestCase;
use Psr\Log\LoggerInterface;

/**
 * The liveness of the folder decides whether a subtree run is still wanted
 * (plan 48-03, D-05), and the verdicts of a cleared subtree stay forgotten
 * exactly per band (plan 33-04, finding B2, owner answer G4).
 *
 * A subtree job is planned at the moment of a folder operation and runs
 * minutes later, and the one thing that changes in between is where the folder
 * sits. A deletion job whose folder a user restored must lay no delete row and
 * plan no successor, or the restore loses the race it already won; a restore
 * job whose folder went back into the trash bin must lay nothing either, or
 * the later deletion loses. The job therefore asks where its ancestor sits
 * before it begins and again before every band commits, through
 * StorageService::pathOf and ExclusionService::mountRelativePathInStorage on
 * the one path space, and through ExclusionService::isExcluded for the one
 * exception: the clearing of an exclusion runs on a living folder on purpose
 * and keeps running (T-48-11).
 *
 * The ExclusionService is final and is built for real over a mocked app
 * config, the way FileEventListenerTest builds it, so the excluded cases below
 * judge the real comparison and not a staged answer. The StorageService is a
 * double that answers pathOf out of a sequence, which is how a folder moves
 * in the middle of a band.
 */
#[CoversClass(SubtreeExpandJob::class)]
final class SubtreeExpandJobTest extends TestCase {
	private const NOW = 1757600000;
	private const STORAGE_ID = 3;
	private const ROOT_ID = 12;
	private const ANCESTOR_ID = 77;

	private const ALIVE = 'files/Projekte/Urlaub';
	private const ALIVE_AT_MOUNT_ROOT = 'files/Urlaub';
	private const HOME_TRASH = 'files_trashbin/files/Urlaub.d1700000000';
	private const ROOT_JAIL_TRASH = '__groupfolders/trash/8/Urlaub.d1700000000';
	private const OWN_STORAGE_TRASH = 'trash/Urlaub.d1700000000';

	/** @var list<list<int>> every forgetVerdicts call */
	private array $forgotten = [];

	/** @var list<array{int, string}> every enqueueFile call: file id and kind */
	private array $enqueued = [];

	/** @var list<array{int, int, int, int}> every enqueueRestoredFile call */
	private array $restoredEnqueued = [];

	/** @var list<array<string, mixed>> the argument of every scheduleAfter call */
	private array $scheduled = [];

	/** @var list<array{string, string, array<array-key, mixed>}> every log line: level, message, context */
	private array $logLines = [];

	private int $begun = 0;
	private int $committed = 0;
	private int $rolledBack = 0;

	/** How often the job asked where its ancestor sits. */
	private int $pathAsked = 0;

	protected function setUp(): void {
		parent::setUp();

		$this->forgotten = [];
		$this->enqueued = [];
		$this->restoredEnqueued = [];
		$this->scheduled = [];
		$this->logLines = [];
		$this->begun = 0;
		$this->committed = 0;
		$this->rolledBack = 0;
		$this->pathAsked = 0;
	}

	private function entry(int $id): ICacheEntry&MockObject {
		$entry = $this->createMock(ICacheEntry::class);
		$entry->method('getId')->willReturn($id);
		$entry->method('getSize')->willReturn(1000);

		return $entry;
	}

	/**
	 * One job over one folder, whose place is a sequence.
	 *
	 * @param list<?string> $ancestorPaths what pathOf answers, call by call; the
	 *                                     last entry repeats, null is a folder
	 *                                     the file cache no longer holds
	 * @param list<string> $prefixes the exclusion rules of today
	 * @param int $descendants how many files sit under the folder, ids from 501
	 * @param string $mountRoot the internal path of the mount root, which is the
	 *                          storage form: files for a home and for a Team
	 *                          Folder on its own storage, a jail path for a Team
	 *                          Folder on the default storage
	 */
	private function job(
		array $ancestorPaths,
		array $prefixes = [],
		int $descendants = 3,
		string $mountRoot = 'files',
	): SubtreeExpandJob {
		$time = $this->createMock(ITimeFactory::class);
		$time->method('getTime')->willReturn(self::NOW);

		$storage = $this->createMock(StorageService::class);
		$storage->method('getFilesInMount')->willReturnCallback(
			function (int $storageId, int $ancestorId, int $lastFileId, int $batchSize) use ($descendants): array {
				$entries = [];
				for ($id = 501; $id <= 500 + $descendants; $id++) {
					if ($id <= $lastFileId) {
						continue;
					}
					$entries[] = $this->entry($id);
					if (count($entries) >= $batchSize) {
						break;
					}
				}

				return $entries;
			},
		);
		$storage->method('getMounts')->willReturn([
			['storage_id' => self::STORAGE_ID, 'root_id' => self::ROOT_ID, 'overridden_root' => self::ROOT_ID],
		]);
		$storage->method('mountRootPath')->willReturnCallback(
			static fn (int $storageId, int $rootId): string => $storageId === self::STORAGE_ID && $rootId === self::ROOT_ID ? $mountRoot : '',
		);
		$paths = array_values($ancestorPaths);
		$storage->method('pathOf')->willReturnCallback(
			function (int $storageId, int $fileId) use (&$paths): ?string {
				$this->pathAsked++;

				return count($paths) > 1 ? array_shift($paths) : $paths[0];
			},
		);

		$queue = $this->createMock(QueueService::class);
		$queue->method('enqueueFile')->willReturnCallback(
			function (int $fileId, int $storageId, int $rootId, int $size, bool $isUpdate, string $kind = QueueMapper::KIND_CONTENT): void {
				$this->enqueued[] = [$fileId, $kind];
			},
		);
		$queue->method('enqueueRestoredFile')->willReturnCallback(
			function (int $fileId, int $storageId, int $rootId, int $size): void {
				$this->restoredEnqueued[] = [$fileId, $storageId, $rootId, $size];
			},
		);

		$fileState = $this->createMock(FileStateService::class);
		$fileState->method('forgetVerdicts')->willReturnCallback(
			function (array $fileIds): int {
				$this->forgotten[] = array_values($fileIds);

				return count($fileIds);
			},
		);

		$db = $this->createMock(IDBConnection::class);
		$db->method('beginTransaction')->willReturnCallback(function (): void {
			$this->begun++;
		});
		$db->method('commit')->willReturnCallback(function (): void {
			$this->committed++;
		});
		$db->method('rollBack')->willReturnCallback(function (): void {
			$this->rolledBack++;
		});

		$jobList = $this->createMock(IJobList::class);
		$jobList->method('scheduleAfter')->willReturnCallback(
			function (string $class, int $runAfter, $argument = null): void {
				$this->scheduled[] = (array)$argument;
			},
		);

		$logger = $this->createMock(LoggerInterface::class);
		foreach (['emergency', 'alert', 'critical', 'error', 'warning', 'notice', 'info', 'debug'] as $level) {
			$logger->method($level)->willReturnCallback(
				function (string|\Stringable $message, array $context = []) use ($level): void {
					$this->logLines[] = [$level, (string)$message, $context];
				},
			);
		}

		$appConfig = $this->createMock(IAppConfig::class);
		$appConfig->method('getValueArray')->willReturnCallback(
			static fn (string $app, string $key, array $default = []): array => match ($key) {
				SettingsService::KEY_EXCLUSIONS => $prefixes,
				SettingsService::KEY_EXCLUSION_PATTERNS => [],
				default => $default,
			},
		);

		return new SubtreeExpandJob(
			$time,
			$jobList,
			$storage,
			new ExclusionService($appConfig, $storage, $this->createMock(IJobList::class), $logger),
			$queue,
			$fileState,
			$appConfig,
			$db,
			$logger,
		);
	}

	private function runJob(SubtreeExpandJob $job, string $kind, int $lastFileId = 0): void {
		$run = new \ReflectionMethod($job, 'run');
		$run->invoke($job, [
			'storage_id' => self::STORAGE_ID,
			'root_id' => self::ROOT_ID,
			'ancestor_id' => self::ANCESTOR_ID,
			'kind' => $kind,
			'last_file_id' => $lastFileId,
		]);
	}

	/**
	 * A dropped run says so once, on info, with ids and the kind and nothing
	 * else: a path in this line would be a folder name of a private instance.
	 */
	private function assertDroppedQuietly(): void {
		$drops = array_values(array_filter(
			$this->logLines,
			static fn (array $line): bool => $line[0] === 'info',
		));

		self::assertCount(1, $drops, 'exactly one info line names the dropped run');
		self::assertSame(['storage_id', 'ancestor_id', 'kind'], array_keys($drops[0][2]));
	}

	// -- a deletion job and the folder a restore brought back ----------------

	public function testADeletionSubtreeOfALivingFolderNoRuleCoversIsDropped(): void {
		$this->runJob($this->job([self::ALIVE]), QueueMapper::KIND_DELETE);

		self::assertSame([], $this->enqueued, 'no delete row for a folder that lives');
		self::assertSame([], $this->restoredEnqueued);
		self::assertSame([], $this->forgotten, 'no verdict is forgotten outside a committed band');
		self::assertSame([], $this->scheduled, 'a dropped run plans no successor');
		self::assertSame(0, $this->begun, 'the run is dropped before the transaction opens');
		$this->assertDroppedQuietly();
	}

	public function testADeletionSuccessorWithACursorLaysNothingOnALivingFolder(): void {
		// The successor of a banded deletion carries last_file_id 250 entries
		// in. It asks the same question and drops the same way, so a restore in
		// the middle of a banded deletion does not lose its tail.
		$this->runJob($this->job([self::ALIVE], descendants: 251), QueueMapper::KIND_DELETE, 750);

		self::assertSame([], $this->enqueued);
		self::assertSame([], $this->forgotten);
		self::assertSame([], $this->scheduled);
		$this->assertDroppedQuietly();
	}

	/** @return array<string, array{?string, string}> */
	public static function trashedOrGoneShapes(): array {
		return [
			'trash bin of a home' => [self::HOME_TRASH, 'files'],
			'trash of the root jail' => [self::ROOT_JAIL_TRASH, '__groupfolders/8'],
			'trash on the own storage of a Team Folder' => [self::OWN_STORAGE_TRASH, 'files'],
			'entry gone from the file cache' => [null, 'files'],
		];
	}

	#[DataProvider('trashedOrGoneShapes')]
	public function testADeletionSubtreeOfATrashedOrGoneFolderRunsAsBefore(?string $path, string $mountRoot): void {
		// The control: an ordinary deletion. The folder sits in a trash bin, in
		// any of its three shapes, or its row is gone, and the subtree is
		// expanded into delete rows exactly as in 1.7.2.
		$this->runJob($this->job([$path], mountRoot: $mountRoot), QueueMapper::KIND_DELETE);

		self::assertSame([501, 502, 503], array_column($this->enqueued, 0));
		self::assertSame([QueueMapper::KIND_DELETE, QueueMapper::KIND_DELETE, QueueMapper::KIND_DELETE], array_column($this->enqueued, 1));
		self::assertSame([[501, 502, 503]], $this->forgotten);
		self::assertCount(1, $this->scheduled, 'a band that saw entries plans its successor');
	}

	public function testTheClearingOfAnExclusionKeepsRunningOnTheLivingFolderItCovers(): void {
		// T-48-11: ExclusionService::scheduleCleanup plans exactly this job, kind
		// delete, over a folder that lives and that a rule of today covers. The
		// prefix equals the folder itself, and the clearing must keep clearing.
		$this->runJob($this->job([self::ALIVE_AT_MOUNT_ROOT], prefixes: ['Urlaub']), QueueMapper::KIND_DELETE);

		self::assertSame([501, 502, 503], array_column($this->enqueued, 0));
		self::assertSame([[501, 502, 503]], $this->forgotten);
		self::assertCount(1, $this->scheduled);
	}

	public function testARuleOnANeighbourFolderDoesNotKeepTheDeletionAlive(): void {
		// The boundary of the exception: a rule that covers some other folder
		// says nothing about this one, so the living folder drops the run.
		$this->runJob($this->job([self::ALIVE_AT_MOUNT_ROOT], prefixes: ['Nachbar']), QueueMapper::KIND_DELETE);

		self::assertSame([], $this->enqueued);
		self::assertSame([], $this->scheduled);
		$this->assertDroppedQuietly();
	}

	// -- a restore job and the folder a later deletion took away --------------

	public function testARestoreSubtreeOfALivingFolderLiftsEveryDescendant(): void {
		$this->runJob($this->job([self::ALIVE]), QueueMapper::KIND_CONTENT);

		self::assertSame([
			[501, self::STORAGE_ID, self::ROOT_ID, 1000],
			[502, self::STORAGE_ID, self::ROOT_ID, 1000],
			[503, self::STORAGE_ID, self::ROOT_ID, 1000],
		], $this->restoredEnqueued, 'every descendant takes the restore way, with its real size');
		self::assertSame([], $this->enqueued, 'no descendant takes the ordinary way');
		self::assertSame([], $this->forgotten, 'a restore forgets no verdicts');
		self::assertCount(1, $this->scheduled);
	}

	public function testARestoreSubtreeOfALivingExcludedFolderStillRuns(): void {
		// content over an excluded folder runs as well: describe() turns the
		// excluded descendants into delete orders, which is the one answer the
		// rules of today give, and this job is not a second place to give it.
		$this->runJob($this->job([self::ALIVE_AT_MOUNT_ROOT], prefixes: ['Urlaub']), QueueMapper::KIND_CONTENT);

		self::assertCount(3, $this->restoredEnqueued);
		self::assertSame([], $this->enqueued);
		self::assertCount(1, $this->scheduled);
	}

	public function testARestoreSubtreeWhoseFolderIsBackInTheTrashLaysNothing(): void {
		// The later deletion wins for a folder too: the restore job finds its
		// folder in the trash bin again and lays nothing, so nothing has to be
		// tombstoned a second time.
		$this->runJob($this->job([self::HOME_TRASH]), QueueMapper::KIND_CONTENT);

		self::assertSame([], $this->restoredEnqueued);
		self::assertSame([], $this->enqueued);
		self::assertSame([], $this->scheduled);
		self::assertSame(0, $this->begun);
		$this->assertDroppedQuietly();
	}

	// -- an acl job never asks ------------------------------------------------

	public function testAnAclSubtreeNeverAsksWhereTheFolderSits(): void {
		// An acl expansion corrects the prefilter of files that did not move,
		// so where the folder sits has no bearing and the lookup would be a
		// query per run for an answer that is not used.
		$this->runJob($this->job([self::ALIVE]), QueueMapper::KIND_ACL);

		self::assertSame(0, $this->pathAsked);
		self::assertSame([501, 502, 503], array_column($this->enqueued, 0));
		self::assertSame([QueueMapper::KIND_ACL, QueueMapper::KIND_ACL, QueueMapper::KIND_ACL], array_column($this->enqueued, 1));
		self::assertSame([], $this->forgotten);
		self::assertCount(1, $this->scheduled);
	}

	// -- the race of two cron runs: the second look before a band commits -----

	public function testADeletionBandThatLosesItsFolderToARestoreRollsBack(): void {
		// The folder was gone when the run began and is back when the band is
		// about to commit: the restore happened in the middle. The band rolls
		// back, once, nothing commits and no successor is planned; the restore
		// plans its own subtree job, which lifts the descendants afterwards.
		$this->runJob($this->job([self::HOME_TRASH, self::ALIVE], descendants: 250), QueueMapper::KIND_DELETE);

		self::assertSame(1, $this->rolledBack, 'the band rolls back exactly once');
		self::assertSame(0, $this->committed, 'no band of a lost run commits');
		self::assertSame([], $this->forgotten, 'no verdict is forgotten outside a committed band');
		self::assertSame([], $this->scheduled);
		$this->assertDroppedQuietly();
	}

	public function testARestoreBandThatLosesItsFolderToADeletionRollsBack(): void {
		// The same race the other way round: the folder lived when the restore
		// run began and sits in the trash again before its band commits.
		$this->runJob($this->job([self::ALIVE, self::HOME_TRASH], descendants: 250), QueueMapper::KIND_CONTENT);

		self::assertSame(1, $this->rolledBack);
		self::assertSame(0, $this->committed);
		self::assertSame([], $this->scheduled);
		$this->assertDroppedQuietly();
	}

	public function testARestoreAfterTheSecondLookIsLiftedByItsOwnJobAndTheStaleCursorLaysNothing(): void {
		// The restore comes after the deletion band closed: the band commits as
		// measured, the restore's own subtree job lifts every descendant
		// afterwards, and the successor of the deletion, cursor and all, finds
		// the living folder and lays nothing.
		$deletion = $this->job([self::HOME_TRASH], descendants: 251);
		$this->runJob($deletion, QueueMapper::KIND_DELETE);

		self::assertCount(250, $this->enqueued, 'the first band of the deletion went through');
		self::assertCount(1, $this->scheduled);
		self::assertSame(750, $this->scheduled[0]['last_file_id']);
		self::assertSame(2, $this->committed, 'the full band and the closing empty band');

		// The restore, after the deletion band closed. Its own subtree job
		// walks the whole chain: a full band, the one descendant behind the
		// cursor, and the empty run that ends the chain.
		$this->enqueued = [];
		$this->scheduled = [];
		$restore = $this->job([self::ALIVE], descendants: 251);
		$this->runJob($restore, QueueMapper::KIND_CONTENT);
		self::assertCount(1, $this->scheduled);
		self::assertSame(750, $this->scheduled[0]['last_file_id']);
		$this->runJob($restore, QueueMapper::KIND_CONTENT, 750);
		self::assertCount(2, $this->scheduled);
		self::assertSame(751, $this->scheduled[1]['last_file_id']);
		$this->runJob($restore, QueueMapper::KIND_CONTENT, 751);

		self::assertCount(251, $this->restoredEnqueued, 'every descendant was lifted, bands and cursor included');
		self::assertSame([], $this->enqueued);
		self::assertCount(2, $this->scheduled, 'the empty run ends the chain');

		// The successor of the deletion, planned before the restore, runs last.
		$this->scheduled = [];
		$this->restoredEnqueued = [];
		$staleDeletion = $this->job([self::ALIVE], descendants: 251);
		$this->runJob($staleDeletion, QueueMapper::KIND_DELETE, 750);

		self::assertSame([], $this->enqueued);
		self::assertSame([], $this->restoredEnqueued);
		self::assertSame([], $this->scheduled);
	}

	// -- the sizes of a subtree: none, one, a full band ------------------------

	public function testASubtreeWithoutDescendantsEndsWithoutASuccessor(): void {
		$this->runJob($this->job([self::HOME_TRASH], descendants: 0), QueueMapper::KIND_DELETE);

		self::assertSame([], $this->enqueued);
		self::assertSame([], $this->scheduled, 'nothing behind the cursor ends the chain');

		$this->runJob($this->job([self::ALIVE], descendants: 0), QueueMapper::KIND_CONTENT);

		self::assertSame([], $this->restoredEnqueued);
		self::assertSame([], $this->scheduled);
	}

	public function testOneRestoredDescendantIsLiftedAndTheChainTerminates(): void {
		$restore = $this->job([self::ALIVE], descendants: 1);
		$this->runJob($restore, QueueMapper::KIND_CONTENT);

		self::assertSame([[501, self::STORAGE_ID, self::ROOT_ID, 1000]], $this->restoredEnqueued);
		self::assertCount(1, $this->scheduled);

		$this->runJob($restore, QueueMapper::KIND_CONTENT, 501);

		self::assertCount(1, $this->restoredEnqueued);
		self::assertCount(1, $this->scheduled, 'the empty successor plans nothing further');
	}

	public function testAFullBandOfATrashedFolderCommitsAndItsSuccessorEndsTheChain(): void {
		// The control at the band boundary: 250 descendants of a folder that
		// stays in the trash commit in one full band plus the closing empty
		// one, and the successor behind the cursor ends the chain.
		$deletion = $this->job([self::HOME_TRASH], descendants: 250);
		$this->runJob($deletion, QueueMapper::KIND_DELETE);

		self::assertCount(250, $this->enqueued);
		self::assertSame(2, $this->committed);
		self::assertCount(1, $this->scheduled);
		self::assertSame(750, $this->scheduled[0]['last_file_id']);

		$this->runJob($deletion, QueueMapper::KIND_DELETE, 750);

		self::assertCount(250, $this->enqueued, 'the successor found nothing behind the cursor');
		self::assertCount(1, $this->scheduled);
	}

	// -- the verdicts of a cleared subtree (plan 33-04) ------------------------

	public function testABandOfKindDeleteForgetsExactlyTheVerdictsOfThatBand(): void {
		// The folder of an ordinary deletion sits in the trash bin while the
		// job runs, which is the shape plan 48-03 made explicit; the statement
		// of plan 33-04 is unchanged: one band, exactly its verdicts.
		$this->runJob($this->job([self::HOME_TRASH]), QueueMapper::KIND_DELETE);

		self::assertSame([501, 502, 503], array_column($this->enqueued, 0));
		self::assertSame([[501, 502, 503]], $this->forgotten);
	}

	/** @return array<string, array{string}> */
	public static function kindsThatKeepTheVerdicts(): array {
		return [
			'content' => [QueueMapper::KIND_CONTENT],
			'acl' => [QueueMapper::KIND_ACL],
		];
	}

	#[DataProvider('kindsThatKeepTheVerdicts')]
	public function testABandOfAnotherKindForgetsNothing(string $kind): void {
		$this->runJob($this->job([self::ALIVE]), $kind);

		// The band was handed on, so the job ran through, and nothing was
		// forgotten. Which way the descendants were handed on is the business
		// of the cases above; here only the verdicts are the statement.
		self::assertSame(3, count($this->enqueued) + count($this->restoredEnqueued));
		self::assertSame([], $this->forgotten);
	}
}
