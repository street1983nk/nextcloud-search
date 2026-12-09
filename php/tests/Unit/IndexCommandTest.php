<?php

declare(strict_types=1);

namespace OCA\Findling\Tests\Unit;

use OCA\Findling\AppInfo\Application;
use OCA\Findling\BackgroundJobs\SchedulerJob;
use OCA\Findling\BackgroundJobs\StorageCrawlJob;
use OCA\Findling\Command\IndexCommand;
use OCA\Findling\Db\QueueMapper;
use OCA\Findling\Repair\AppInstallStep;
use OCA\Findling\Service\FileStateService;
use OCA\Findling\Service\QueueService;
use OCP\AppFramework\Utility\ITimeFactory;
use OCP\BackgroundJob\IJobList;
use OCP\IAppConfig;
use PHPUnit\Framework\Attributes\CoversClass;
use PHPUnit\Framework\TestCase;
use Symfony\Component\Console\Output\BufferedOutput;

/**
 * What the emergency lever has to take with it: the work stock (BLOCKER-28-07).
 *
 * The finding this defends, three times over in run 3 of the acceptance trip
 * (f09504ae): `occ findling:index --restart` removed the crawl jobs and raised
 * the first-index mark again, and it left 3420 orders of the earlier run
 * standing in findling_queue. The crawl only pushes itself forward while the
 * stock is empty (CrawlAdvanceService), so the fresh crawl starved in the cron
 * interval behind work nobody wanted any more. An admin pulling the documented
 * emergency lever on a wedged instance kept the old stock, did every file
 * twice, and watched the same starving crawl again.
 *
 * The order of the clearing is the second half of the contract and the reason
 * these tests record a protocol instead of counting calls. The stock is cleared
 * AFTER both job removals, because an old StorageCrawlJob that still runs would
 * refill the stock between a clearing and its removal; and BEFORE the new
 * SchedulerJob is added, so the new crawl never competes with leftovers. The
 * private method is reached over reflection, which has its precedent in
 * QueueServiceTest::testTheExtractionKindsAreContentAndOcrAndNothingElse: the
 * interesting half is the arithmetic of restart() and not the console plumbing
 * of execute(), whose confirmation question cannot be asked without a terminal.
 */
#[CoversClass(IndexCommand::class)]
final class IndexCommandTest extends TestCase {
	/**
	 * Everything restart() touches, in the order it touches it.
	 *
	 * @param list<string> $protocol written by the callbacks of the mocks below
	 */
	private function commandWritingTo(array &$protocol): IndexCommand {
		$jobList = $this->createMock(IJobList::class);
		$jobList->method('remove')->willReturnCallback(static function (string $job) use (&$protocol): void {
			$protocol[] = 'remove ' . $job;
		});
		$jobList->method('add')->willReturnCallback(static function (string $job) use (&$protocol): void {
			$protocol[] = 'add ' . $job;
		});

		$appConfig = $this->createMock(IAppConfig::class);
		$appConfig->method('deleteKey')->willReturnCallback(static function (string $app, string $key) use (&$protocol): void {
			$protocol[] = 'deleteKey ' . $app . ' ' . $key;
		});
		$appConfig->method('setValueBool')->willReturnCallback(static function (string $app, string $key, bool $value) use (&$protocol): bool {
			$protocol[] = 'setValueBool ' . $app . ' ' . $key . ' ' . ($value ? 'true' : 'false');
			return true;
		});

		$queueService = $this->createMock(QueueService::class);
		$queueService->expects(self::once())->method('clear')->willReturnCallback(static function () use (&$protocol): int {
			$protocol[] = 'clear';
			return 3420;
		});

		return new IndexCommand(
			$jobList,
			$appConfig,
			$queueService,
			$this->createMock(FileStateService::class),
			$this->createMock(ITimeFactory::class),
		);
	}

	private function restart(IndexCommand $command): void {
		(new \ReflectionMethod(IndexCommand::class, 'restart'))->invoke($command);
	}

	public function testRestartClearsTheStockBetweenTheRemovalsAndTheNewScheduler(): void {
		// The one acceptable moment for the clearing, pinned as a sequence: both
		// removals first, so no old crawl job refills the stock afterwards, and
		// the new SchedulerJob only after the stock is gone.
		$protocol = [];
		$command = $this->commandWritingTo($protocol);

		$this->restart($command);

		$jobSteps = array_values(array_filter($protocol, static fn (string $step): bool => $step === 'clear' || str_starts_with($step, 'remove ') || str_starts_with($step, 'add ')));
		self::assertSame([
			'remove ' . StorageCrawlJob::class,
			'remove ' . SchedulerJob::class,
			'clear',
			'add ' . SchedulerJob::class,
		], $jobSteps);
	}

	public function testRestartStillDropsAndRaisesTheFirstIndexMark(): void {
		// The contract that was already there and must survive the fix: the mark
		// is deleted first and raised again at the end, so the repair step of a
		// reinstall and the restart cannot disagree about whether a first index
		// was scheduled.
		$protocol = [];
		$command = $this->commandWritingTo($protocol);

		$this->restart($command);

		$markSteps = array_values(array_filter($protocol, static fn (string $step): bool => str_contains($step, AppInstallStep::FIRST_INDEX_SCHEDULED)));
		self::assertSame([
			'deleteKey ' . Application::APP_ID . ' ' . AppInstallStep::FIRST_INDEX_SCHEDULED,
			'setValueBool ' . Application::APP_ID . ' ' . AppInstallStep::FIRST_INDEX_SCHEDULED . ' true',
		], $markSteps);
	}

	// -- the work stock per kind (issue #61) -----------------------------------

	/**
	 * A command whose queue answers with the figures handed in.
	 *
	 * @param array<string, int> $scheduledByKind
	 * @param array<string, int> $runningByKind
	 */
	private function commandReporting(array $scheduledByKind, array $runningByKind): IndexCommand {
		$queueService = $this->createMock(QueueService::class);
		$queueService->method('stats')->willReturn([
			'scheduled' => array_sum($scheduledByKind),
			'running' => array_sum($runningByKind),
			'failed' => 0,
			'scheduledByKind' => $scheduledByKind,
			'runningByKind' => $runningByKind,
		]);

		return new IndexCommand(
			$this->createMock(IJobList::class),
			$this->createMock(IAppConfig::class),
			$queueService,
			$this->createMock(FileStateService::class),
			$this->createMock(ITimeFactory::class),
		);
	}

	/**
	 * What status() printed, as one string.
	 *
	 * @param array<string, int> $scheduledByKind
	 * @param array<string, int> $runningByKind
	 */
	private function statusOf(array $scheduledByKind, array $runningByKind): string {
		$output = new BufferedOutput();
		(new \ReflectionMethod(IndexCommand::class, 'status'))
			->invoke($this->commandReporting($scheduledByKind, $runningByKind), $output);

		return $output->fetch();
	}

	/**
	 * The kind lines of one printout, as "kind count" pairs in printed order.
	 *
	 * Read off the four space indent, which belongs to these lines alone: the
	 * totals and the end states are indented by two, and so are the comment
	 * lines. Matching that instead of searching for the word is the point.
	 * The explaining sentence contains both "ocr" and "content" itself, so a
	 * test that asked the whole buffer whether it mentions a kind would pass
	 * on the sentence and never notice a missing line.
	 *
	 * @return list<string>
	 */
	private function kindLines(string $printed): array {
		$lines = [];
		foreach (explode("\n", $printed) as $line) {
			if (preg_match('/^ {4}(\S+) +(\d+)\s*$/', $line, $hit) === 1) {
				$lines[] = $hit[1] . ' ' . $hit[2];
			}
		}

		return $lines;
	}

	public function testTheStockNamesTheKindItIsWaitingFor(): void {
		// The case of issue #61, in the numbers the reporter had: the crawl is
		// through, 65,941 scans wait for the OCR track, and the total alone said
		// nothing but one large number for a day. The ocr line is the point, and
		// that NO content line stands beside it is the other half of it.
		$printed = $this->statusOf([
			QueueMapper::KIND_ACL => 0,
			QueueMapper::KIND_DELETE => 0,
			QueueMapper::KIND_METADATA => 0,
			QueueMapper::KIND_CONTENT => 0,
			QueueMapper::KIND_OCR => 65_941,
			QueueMapper::KIND_EMBED => 0,
		], []);

		self::assertStringContainsString('scheduled            65941', $printed);
		self::assertSame(['ocr 65941'], $this->kindLines($printed));
	}

	public function testOnlyTheKindsThatCarryRowsAreNamed(): void {
		// Five quiet kinds under a busy sixth are noise, and printing them at
		// nought would bury the one line an admin came for. The order is the
		// order they were counted in and is pinned with them.
		$printed = $this->statusOf([
			QueueMapper::KIND_ACL => 0,
			QueueMapper::KIND_CONTENT => 12,
			QueueMapper::KIND_OCR => 0,
			QueueMapper::KIND_EMBED => 3,
		], []);

		self::assertSame(['content 12', 'embed 3'], $this->kindLines($printed));
	}

	public function testTheHeldRowsAreNamedUnderTheirOwnTotal(): void {
		// The two breakdowns are separate blocks, so a row held right now may not
		// be counted into the waiting one. Distinct kinds on purpose: were the
		// two calls swapped, this is the test that notices.
		$printed = $this->statusOf(
			[QueueMapper::KIND_CONTENT => 7],
			[QueueMapper::KIND_OCR => 1],
		);

		$split = strpos($printed, 'handed to the worker');
		self::assertIsInt($split);
		self::assertSame(['content 7'], $this->kindLines(substr($printed, 0, $split)));
		self::assertSame(['ocr 1'], $this->kindLines(substr($printed, $split)));
	}

	public function testAnEmptyStockPrintsNoKindsAndNoHint(): void {
		// The quiet instance: nothing waits, nothing is held, and the block stays
		// as short as it was before this change. Six kinds at nought would print
		// six useless lines and three more of explanation.
		$printed = $this->statusOf([
			QueueMapper::KIND_CONTENT => 0,
			QueueMapper::KIND_OCR => 0,
		], [QueueMapper::KIND_CONTENT => 0]);

		self::assertStringContainsString('scheduled            0', $printed);
		self::assertStringContainsString('handed to the worker 0', $printed);
		self::assertSame([], $this->kindLines($printed));
		self::assertStringNotContainsString('kind of work is waiting', $printed);
	}

	public function testTheHintArrivesAsSoonAsAnythingIsHeld(): void {
		// The edge of the condition, and the negative case of the test above: a
		// stock that is empty but for one row somebody holds right now still
		// needs the sentence that tells a large ocr figure from a stall.
		$printed = $this->statusOf([], [QueueMapper::KIND_OCR => 1]);

		self::assertStringContainsString('kind of work is waiting', $printed);
		self::assertSame(['ocr 1'], $this->kindLines($printed));
	}

	public function testAKindTheCommandHasNeverHeardOfIsPrintedAnyway(): void {
		// The command does not own the list of kinds and must not filter by one:
		// a seventh kind added to QueueMapper::KINDS has to appear here without
		// anybody editing this class, or the next kind added is invisible work.
		$printed = $this->statusOf(['thumbnail' => 4], []);

		self::assertSame(['thumbnail 4'], $this->kindLines($printed));
	}

	public function testAKindWhoseNameIsLongerThanTheColumnStillCarriesItsCount(): void {
		// %-18s pads, it does not cut, but a name past the column would run into
		// the number without the space the format puts there. Pinned because the
		// reader of this block is a person counting rows, not a parser.
		$printed = $this->statusOf(['a-kind-name-well-past-eighteen' => 2], []);

		self::assertSame(['a-kind-name-well-past-eighteen 2'], $this->kindLines($printed));
	}
}
