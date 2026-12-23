<?php

declare(strict_types=1);

namespace OCA\Findling\Tests\Unit;

use OCA\Files_Trashbin\Events\NodeRestoredEvent;
use OCA\Findling\BackgroundJobs\SubtreeExpandJob;
use OCA\Findling\Db\QueueMapper;
use OCA\Findling\Listener\FileEventListener;
use OCA\Findling\Service\ExclusionService;
use OCA\Findling\Service\FileStateService;
use OCA\Findling\Service\QueueService;
use OCA\Findling\Service\SettingsService;
use OCA\Findling\Service\StorageService;
use OCP\AppFramework\Utility\ITimeFactory;
use OCP\BackgroundJob\IJobList;
use OCP\Files\Events\Node\NodeCopiedEvent;
use OCP\Files\Events\Node\NodeDeletedEvent;
use OCP\Files\Events\Node\NodeTouchedEvent;
use OCP\Files\Events\Node\NodeWrittenEvent;
use OCP\Files\File;
use OCP\Files\Folder;
use OCP\Files\Mount\IMountPoint;
use OCP\Files\NotFoundException;
use OCP\IAppConfig;
use PHPUnit\Framework\Attributes\CoversClass;
use PHPUnit\Framework\MockObject\MockObject;
use PHPUnit\Framework\TestCase;
use Psr\Log\LoggerInterface;

/**
 * The exclusion branch of the event listener on an instance with patterns only.
 *
 * Pitfall 1 of the phase 33 research in one sentence: the listener used to skip
 * its exclusion question whenever the prefix list was empty, so on an instance
 * whose only rule is a pattern every save inside a Keynote bundle queued the
 * file again, right after the crawl had left it alone. The guard asks
 * ExclusionService::hasRules() since plan 33-02, and these cases hold the
 * answer: a written file under the pattern is not queued, a control file next
 * to it is, and a deletion under the pattern still goes through, because an
 * excluded file that is deleted has to leave the index.
 *
 * ExclusionService and SettingsService are final and are built for real over
 * a mocked app config that answers per key; the queue, the storage service, the
 * state table and the job list are doubles. The storage root of the mount has
 * the empty internal path, which is what the listener hands in for a home, so
 * the ``files`` vanguard is the part mountRelativePath() strips.
 */
#[CoversClass(FileEventListener::class)]
final class FileEventListenerTest extends TestCase {
	private const STORAGE_ID = 3;
	private const ROOT_ID = 5;

	private QueueService&MockObject $queueService;
	private StorageService&MockObject $storageService;
	private FileStateService&MockObject $fileStateService;
	private IJobList&MockObject $jobList;
	private LoggerInterface&MockObject $logger;

	/**
	 * Every enqueue the listener asked for, as file id and kind.
	 *
	 * @var list<array{int, string}>
	 */
	private array $enqueued = [];

	/**
	 * Every restore enqueue the listener asked for, with all four numbers.
	 *
	 * A second list and not a marker in the first one, so a case can say "the
	 * restore path and never the ordinary one" in a single assertion.
	 *
	 * @var list<array{int, int, int, int}>
	 */
	private array $restoredEnqueued = [];

	protected function setUp(): void {
		parent::setUp();

		$this->enqueued = [];
		$this->restoredEnqueued = [];
		$this->queueService = $this->createMock(QueueService::class);
		$this->queueService->method('enqueueFile')->willReturnCallback(
			function (int $fileId, int $storageId, int $rootId, int $size, bool $isUpdate, string $kind = QueueMapper::KIND_CONTENT): void {
				$this->enqueued[] = [$fileId, $kind];
			},
		);
		$this->queueService->method('enqueueRestoredFile')->willReturnCallback(
			function (int $fileId, int $storageId, int $rootId, int $size): void {
				$this->restoredEnqueued[] = [$fileId, $storageId, $rootId, $size];
			},
		);

		$this->storageService = $this->createMock(StorageService::class);
		$this->storageService->method('isIndexedStorage')->willReturn(true);
		$this->storageService->method('mountRootPath')->willReturn('');

		$this->fileStateService = $this->createMock(FileStateService::class);
		$this->jobList = $this->createMock(IJobList::class);

		// A failure inside handle() is caught and logged as a warning, which
		// would make "not queued" pass for the wrong reason. No case below may
		// see one; the two NonExisting cases install their own logger.
		$this->logger = $this->createMock(LoggerInterface::class);
		$this->logger->expects(self::never())->method('warning');
		$this->logger->expects(self::never())->method('error');
	}

	/**
	 * The real event class of the trash bin app, never skipped: when the app
	 * is not loaded in this run, its event file is loaded straight from the
	 * server checkout the bootstrap already verified.
	 */
	private static function loadRestoredEventClass(): void {
		if (class_exists(NodeRestoredEvent::class)) {
			return;
		}

		$serverRoot = getenv('NEXTCLOUD_SERVER_ROOT');
		if (!is_string($serverRoot) || $serverRoot === '') {
			$serverRoot = dirname(__DIR__, 3);
		}
		require_once rtrim($serverRoot, '/\\') . '/apps/files_trashbin/lib/Events/NodeRestoredEvent.php';
	}

	private function restored(File|Folder|MockObject $target): NodeRestoredEvent {
		self::loadRestoredEventClass();
		self::assertTrue(class_exists(NodeRestoredEvent::class));

		// The source is the trash bin node; the listener only reads the target.
		return new NodeRestoredEvent($this->createMock(File::class), $target);
	}

	/**
	 * @param list<string> $prefixes
	 * @param list<string> $patterns
	 */
	private function listener(array $prefixes, array $patterns): FileEventListener {
		$appConfig = $this->createMock(IAppConfig::class);
		$appConfig->method('getValueArray')->willReturnCallback(
			static fn (string $app, string $key, array $default = []): array => match ($key) {
				SettingsService::KEY_EXCLUSIONS => $prefixes,
				SettingsService::KEY_EXCLUSION_PATTERNS => $patterns,
				default => $default,
			},
		);
		$appConfig->method('getValueInt')->willReturnCallback(
			static fn (string $app, string $key, int $default = 0): int => $default,
		);

		$time = $this->createMock(ITimeFactory::class);
		$time->method('getTime')->willReturn(1_700_000_000);

		return new FileEventListener(
			$this->queueService,
			$this->storageService,
			$this->fileStateService,
			new SettingsService($appConfig, $this->logger, $time),
			new ExclusionService($appConfig, $this->storageService, $this->jobList, $this->logger),
			$this->jobList,
			$this->logger,
		);
	}

	private function file(
		int $fileId,
		string $internalPath,
		string $mimetype = 'application/pdf',
		int $size = 1024,
	): File&MockObject {
		$mount = $this->createMock(IMountPoint::class);
		$mount->method('getNumericStorageId')->willReturn(self::STORAGE_ID);
		$mount->method('getStorageRootId')->willReturn(self::ROOT_ID);

		$file = $this->createMock(File::class);
		$file->method('getId')->willReturn($fileId);
		$file->method('getMimetype')->willReturn($mimetype);
		$file->method('getMountPoint')->willReturn($mount);
		$file->method('getSize')->willReturn($size);
		$file->method('getInternalPath')->willReturn($internalPath);

		return $file;
	}

	public function testWithPatternsOnlyAWrittenFileUnderAPatternIsNotQueued(): void {
		$listener = $this->listener([], ['*.key']);

		$listener->handle(new NodeWrittenEvent($this->file(41, 'files/Vortrag.key/Data/notes.pdf')));

		self::assertSame([], $this->enqueued);
	}

	public function testWithPatternsOnlyAControlFileNextToItIsQueued(): void {
		// The positive control of the case above: same listener, same rule, a
		// file the pattern does not name, and it reaches the queue.
		$listener = $this->listener([], ['*.key']);

		$listener->handle(new NodeWrittenEvent($this->file(42, 'files/Vortraege/notes.pdf')));

		self::assertSame([[42, QueueMapper::KIND_CONTENT]], $this->enqueued);
	}

	public function testWithPatternsOnlyADeletionUnderAPatternStillGoesThrough(): void {
		$listener = $this->listener([], ['*.key']);

		$listener->handle(new NodeDeletedEvent($this->file(43, 'files/Vortrag.key/Data/notes.pdf')));

		self::assertSame([[43, QueueMapper::KIND_DELETE]], $this->enqueued);
	}

	public function testWithoutAnyRuleTheRootIsNotLookedUp(): void {
		// The other half of the guard: an instance without rules pays nothing
		// for the exclusion question, which is why the guard exists.
		$this->storageService->expects(self::never())->method('mountRootPath');
		$listener = $this->listener([], []);

		$listener->handle(new NodeWrittenEvent($this->file(44, 'files/Vortrag.key/Data/notes.pdf')));

		self::assertSame([[44, QueueMapper::KIND_CONTENT]], $this->enqueued);
	}

	public function testAPrefixStillLeavesAWrittenFileAlone(): void {
		$listener = $this->listener(['Archiv'], []);

		$listener->handle(new NodeWrittenEvent($this->file(45, 'files/Archiv/2024/notes.pdf')));

		self::assertSame([], $this->enqueued);
	}

	// ----- The restore path of phase 48 (F-1) ------------------------------

	public function testARestoredFileTakesTheRestorePathWithAllFourNumbers(): void {
		$listener = $this->listener([], []);

		$listener->handle($this->restored($this->file(50, 'files/notes.pdf')));

		self::assertSame([[50, self::STORAGE_ID, self::ROOT_ID, 1024]], $this->restoredEnqueued);
		self::assertSame([], $this->enqueued, 'a restore must never travel the ordinary enqueue');
	}

	public function testWrittenTouchedAndCopiedFilesNeverTakeTheRestorePath(): void {
		$listener = $this->listener([], []);

		$listener->handle(new NodeWrittenEvent($this->file(51, 'files/a.pdf')));
		$listener->handle(new NodeTouchedEvent($this->file(52, 'files/b.pdf')));
		$listener->handle(new NodeCopiedEvent($this->file(53, 'files/c.pdf'), $this->file(54, 'files/d.pdf')));

		self::assertSame([
			[51, QueueMapper::KIND_CONTENT],
			[52, QueueMapper::KIND_CONTENT],
			[54, QueueMapper::KIND_CONTENT],
		], $this->enqueued);
		self::assertSame([], $this->restoredEnqueued);
	}

	public function testARestoredFileUnderAnExclusionPrefixIsNotQueued(): void {
		$listener = $this->listener(['Archiv'], []);

		$listener->handle($this->restored($this->file(55, 'files/Archiv/2024/notes.pdf')));

		self::assertSame([], $this->restoredEnqueued);
		self::assertSame([], $this->enqueued);
	}

	public function testARestoredFileUnderAPatternIsNotQueued(): void {
		$listener = $this->listener([], ['*.key']);

		$listener->handle($this->restored($this->file(56, 'files/Vortrag.key/Data/notes.pdf')));

		self::assertSame([], $this->restoredEnqueued);
		self::assertSame([], $this->enqueued);
	}

	public function testARestoredControlFileNextToTheRulesIsQueued(): void {
		// The positive control of the two cases above: same rules, a file no
		// rule names, and it reaches the restore path.
		$listener = $this->listener(['Archiv'], ['*.key']);

		$listener->handle($this->restored($this->file(57, 'files/Vortraege/notes.pdf')));

		self::assertSame([[57, self::STORAGE_ID, self::ROOT_ID, 1024]], $this->restoredEnqueued);
	}

	public function testARestoredFileOverTheSizeCeilingGetsAVerdictAndNoRow(): void {
		$this->fileStateService->expects(self::once())
			->method('record')
			->with(58, 'skipped', 'too_large');
		$listener = $this->listener([], []);

		$listener->handle($this->restored($this->file(58, 'files/huge.pdf', size: 9_000_000_000_000)));

		self::assertSame([], $this->restoredEnqueued);
		self::assertSame([], $this->enqueued);
	}

	public function testARestoredFileOnAMountThisAppDoesNotIndexIsNotQueued(): void {
		$this->storageService = $this->createMock(StorageService::class);
		$this->storageService->method('isIndexedStorage')->willReturn(false);
		$this->storageService->method('mountRootPath')->willReturn('');
		$listener = $this->listener([], []);

		$listener->handle($this->restored($this->file(59, 'files/notes.pdf')));

		self::assertSame([], $this->restoredEnqueued);
		self::assertSame([], $this->enqueued);
	}

	public function testARestoredFileWithAMimetypeOutsideTheListIsNotQueued(): void {
		$listener = $this->listener([], []);

		$listener->handle($this->restored($this->file(60, 'files/clip.mp4', mimetype: 'video/mp4')));

		self::assertSame([], $this->restoredEnqueued);
		self::assertSame([], $this->enqueued);
	}

	public function testARestoredFileWithoutUsableIdsIsNotQueued(): void {
		$listener = $this->listener([], []);

		foreach ([[0, 3, 5], [61, 0, 5], [62, 3, 0]] as [$fileId, $storageId, $rootId]) {
			$mount = $this->createMock(IMountPoint::class);
			$mount->method('getNumericStorageId')->willReturn($storageId);
			$mount->method('getStorageRootId')->willReturn($rootId);

			$file = $this->createMock(File::class);
			$file->method('getId')->willReturn($fileId);
			$file->method('getMimetype')->willReturn('application/pdf');
			$file->method('getMountPoint')->willReturn($mount);
			$file->method('getSize')->willReturn(1024);
			$file->method('getInternalPath')->willReturn('files/notes.pdf');

			$listener->handle($this->restored($file));
		}

		self::assertSame([], $this->restoredEnqueued);
		self::assertSame([], $this->enqueued);
	}

	/**
	 * @return array{LoggerInterface&MockObject, callable(): list<array{string, array<string, mixed>}>}
	 */
	private function collectingLogger(): array {
		$warnings = [];
		$logger = $this->createMock(LoggerInterface::class);
		$logger->method('warning')->willReturnCallback(
			static function (string $message, array $context = []) use (&$warnings): void {
				$warnings[] = [$message, $context];
			},
		);
		$logger->expects(self::never())->method('error');

		// A plain closure with a reference, not an arrow function: an arrow
		// function captures by value and would forever answer with the empty
		// list it saw at creation time.
		return [$logger, static function () use (&$warnings): array {
			return $warnings;
		}];
	}

	public function testARestoreTargetLikeANonExistingFileQueuesNothingAndLogsOnlyTheClassName(): void {
		[$this->logger, $warnings] = $this->collectingLogger();
		$listener = $this->listener([], []);

		// The target of the groupfolders event can be a NonExistingFile: the
		// first question the listener asks it throws.
		$file = $this->createMock(File::class);
		$file->method('getMimetype')->willThrowException(new NotFoundException('secret/path/notes.pdf'));

		$listener->handle($this->restored($file));

		self::assertSame([], $this->restoredEnqueued);
		self::assertSame([], $this->enqueued);
		self::assertCount(1, $warnings());
		[$message, $context] = $warnings()[0];
		self::assertSame(['error' => NotFoundException::class], $context);
		self::assertStringNotContainsString('/', $message);
	}

	public function testARestoreTargetLikeANonExistingFolderPlansNoJobAndLogsOnlyTheClassName(): void {
		[$this->logger, $warnings] = $this->collectingLogger();
		$this->jobList->expects(self::never())->method('add');
		$listener = $this->listener([], []);

		$folder = $this->createMock(Folder::class);
		$folder->method('getMountPoint')->willThrowException(new NotFoundException('secret/path/folder'));

		$listener->handle($this->restored($folder));

		self::assertSame([], $this->restoredEnqueued);
		self::assertSame([], $this->enqueued);
		self::assertCount(1, $warnings());
		[$message, $context] = $warnings()[0];
		self::assertSame(['error' => NotFoundException::class], $context);
		self::assertStringNotContainsString('/', $message);
	}

	public function testARestoredFolderPlansExactlyOneContentSubtreeJob(): void {
		$this->jobList->expects(self::once())
			->method('add')
			->with(SubtreeExpandJob::class, [
				'storage_id' => self::STORAGE_ID,
				'root_id' => self::ROOT_ID,
				'ancestor_id' => 77,
				'kind' => QueueMapper::KIND_CONTENT,
				'last_file_id' => 0,
			]);
		$listener = $this->listener([], []);

		$mount = $this->createMock(IMountPoint::class);
		$mount->method('getNumericStorageId')->willReturn(self::STORAGE_ID);
		$mount->method('getStorageRootId')->willReturn(self::ROOT_ID);

		$folder = $this->createMock(Folder::class);
		$folder->method('getId')->willReturn(77);
		$folder->method('getMountPoint')->willReturn($mount);

		$listener->handle($this->restored($folder));

		self::assertSame([], $this->restoredEnqueued, 'the folder itself is never a queue row');
		self::assertSame([], $this->enqueued);
	}
}
