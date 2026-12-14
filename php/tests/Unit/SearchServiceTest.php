<?php

declare(strict_types=1);

namespace OCA\Findling\Tests\Unit;

use OCA\Findling\Service\ApprovedHit;
use OCA\Findling\Service\ExAppService;
use OCA\Findling\Service\SearchCaps;
use OCA\Findling\Service\SearchFilters;
use OCA\Findling\Service\SearchOutcome;
use OCA\Findling\Service\SearchService;
use OCA\Findling\Service\SimilarOutcome;
use OCA\Findling\Service\SnippetPolicy;
use OCP\Files\Cache\ICacheEntry;
use OCP\Files\Cache\IFileAccess;
use OCP\Files\Config\ICachedMountInfo;
use OCP\Files\Config\IUserMountCache;
use OCP\Files\File;
use OCP\Files\Folder;
use OCP\Files\IRootFolder;
use OCP\Files\NotFoundException;
use OCP\Files\NotPermittedException;
use OCP\Files\StorageNotAvailableException;
use OCP\IAppConfig;
use OCP\IGroupManager;
use OCP\IUser;
use OCP\SystemTag\ISystemTagObjectMapper;
use PHPUnit\Framework\Attributes\CoversClass;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\MockObject\MockObject;
use PHPUnit\Framework\TestCase;
use Psr\Log\LoggerInterface;

/**
 * Behaviours 4, 5, 10 and half of 11 of docs/testing.md, section "The twelve
 * behaviours of the PHP half".
 *
 * They used to be asserted against Provider and they moved here with plan
 * 09-03, without changing a single statement of the loop they are about: the
 * recheck now lives in one shared service, so the cases about the recheck live
 * next to it. What stayed in ProviderTest is what the provider still does,
 * which is translating and rendering.
 *
 * Behaviour 4 is the recheck: a candidate becomes a hit only when this user's
 * own folder resolves its file id, and the fields the user finally reads come
 * out of the resolved node rather than out of the answer of the container, so a
 * confused or compromised backend cannot put the name of a foreign file in
 * front of anyone. Behaviour 5 is the same rule at the point where it is
 * easiest to get wrong: a user without a home folder cannot be asked the
 * permission question at all, and the only safe answer to a question that
 * cannot be asked is nothing.
 *
 * Behaviour 10 is what keeps a search bounded: a limited number of questions, a
 * ceiling on the node resolutions, and a wall clock that ends the asking. Since
 * this plan all four of those are arguments rather than constants, so every
 * case below writes down the number it asserts against instead of reading it
 * out of the class: that is the whole point of the parametrisation, and a test
 * that read the caps back out of the service would agree with any number at
 * all. Behaviour 11 is the order in which the two calls happen, and it is
 * asserted over the order of the mock calls rather than over the result: an
 * excerpt is file content, and a result assertion would stay green if the two
 * calls swapped places.
 *
 * Eight cases are new with plan 13-05 and are about two sentences. The filters
 * of a run travel unchanged to both container calls, because this class decides
 * nothing about them. And the modification date of a hit comes out of the
 * confirmed node rather than out of the candidate, which is the same rule as for
 * title, path and type and is asserted with a case in which the two numbers
 * differ on purpose.
 *
 * Four cases are new in this plan and are about the two states the own result
 * page has to tell apart: a cursor past the paging ceiling of the container,
 * which is not a broken backend, and a backend that really did answer nothing.
 * The fourth is the third field of a hit, the mime type, which is new here and
 * comes out of the same confirmed node as the other two.
 *
 * Everything below runs on mocks. No database, no file system, no network: the
 * user folder, the node, the mount cache and the service of the container are
 * all doubles, and that is what makes these statements about the code rather
 * than about an instance.
 */
#[CoversClass(SearchService::class)]
final class SearchServiceTest extends TestCase {
	private ExAppService&MockObject $exApp;
	private IRootFolder&MockObject $rootFolder;
	private IUserMountCache&MockObject $mountCache;
	private IFileAccess&MockObject $fileAccess;
	private LoggerInterface&MockObject $logger;

	protected function setUp(): void {
		parent::setUp();

		$this->exApp = $this->createMock(ExAppService::class);
		$this->rootFolder = $this->createMock(IRootFolder::class);
		$this->mountCache = $this->createMock(IUserMountCache::class);
		$this->fileAccess = $this->createMock(IFileAccess::class);
		$this->logger = $this->createMock(LoggerInterface::class);

		// No lockstep drift on record. Anything else and the service declines
		// before it gets anywhere near a candidate, which would make every
		// assertion below pass for the wrong reason.
		$this->exApp->method('driftOnRecord')->willReturn(null);
	}

	/**
	 * @param (\Closure(): float)|null $clock null keeps the real monotonic clock,
	 *                                        which is what every case that says
	 *                                        nothing about time wants
	 */
	private function service(?\Closure $clock = null): SearchService {
		return new SearchService(
			$this->exApp,
			$this->rootFolder,
			$this->mountCache,
			$this->fileAccess,
			$this->logger,
			$this->snippetsWithoutWatermark(),
			$clock,
		);
	}

	/**
	 * The snippet policy of every case that says nothing about the watermark
	 * (E3, plan 45-22): the switch of richdocuments is off, so every survivor
	 * is asked for its excerpt, as before. Its mocks are its own, so it cannot
	 * answer for the mount cache or the file access of the run.
	 */
	private function snippetsWithoutWatermark(): SnippetPolicy {
		$appConfig = $this->createMock(IAppConfig::class);
		$appConfig->method('getValueString')->willReturnCallback(
			static fn (string $app, string $key, string $default = ''): string => $default,
		);

		return new SnippetPolicy(
			$appConfig,
			$this->createMock(IFileAccess::class),
			$this->createMock(IUserMountCache::class),
			$this->createMock(ISystemTagObjectMapper::class),
			$this->createMock(IGroupManager::class),
			$this->createMock(LoggerInterface::class),
		);
	}

	/**
	 * The ceilings of one run, with the numbers of the search dialog as the
	 * default and every one of them overridable by the case that is about it.
	 */
	private function caps(
		int $pageSize = 20,
		int $maxRounds = 3,
		int $overfetch = 4,
		int $recheckPerHit = 2,
		int $recheckAbsolute = 64,
		float $budgetSeconds = 2.5,
		float $requestCeilingSeconds = 1.5,
	): SearchCaps {
		return new SearchCaps(
			$pageSize,
			$maxRounds,
			$overfetch,
			$recheckPerHit,
			$recheckAbsolute,
			$budgetSeconds,
			$requestCeilingSeconds,
		);
	}

	private function user(string $uid = 'testuser'): IUser&MockObject {
		$user = $this->createMock(IUser::class);
		$user->method('getUID')->willReturn($uid);

		return $user;
	}

	/**
	 * @param list<array<string,mixed>> $candidates
	 * @return array{candidates:list<array<string,mixed>>,hasMore:bool,nextOffset:int,degraded:bool}
	 */
	private function page(array $candidates): array {
		return [
			'candidates' => $candidates,
			'hasMore' => false,
			'nextOffset' => count($candidates),
			'degraded' => false,
		];
	}

	/**
	 * A page that says there is more behind it, which is what keeps the loop
	 * asking until one of the bounds ends it.
	 *
	 * @param list<array<string,mixed>> $candidates
	 * @return array{candidates:list<array<string,mixed>>,hasMore:bool,nextOffset:int,degraded:bool}
	 */
	private function pageWithMore(array $candidates, int $nextOffset): array {
		return [
			'candidates' => $candidates,
			'hasMore' => true,
			'nextOffset' => $nextOffset,
			'degraded' => false,
		];
	}

	/**
	 * @return list<array{fileId:int}>
	 */
	private function candidates(int $count): array {
		$candidates = [];
		for ($i = 0; $i < $count; $i++) {
			$candidates[] = ['fileId' => 1000 + $i];
		}

		return $candidates;
	}

	/**
	 * A constant of the class under test, read rather than copied. Same rule and
	 * same reason as in ExAppServiceTest: a bound written into this file is a
	 * bound that keeps being asserted after somebody moved it in the class. It
	 * is used for the one number that is still a constant of the service, the
	 * mirrored paging ceiling; the four caps are arguments now and are written
	 * out by the case that asserts them.
	 */
	private function constantInt(string $name, string $class = SearchService::class): int {
		$value = (new \ReflectionClass($class))->getConstant($name);

		self::assertIsInt($value, $name . ' is gone or is no longer an int');

		return $value;
	}

	/**
	 * A file that resolves and may be read, with a name, a path and a type of
	 * its own.
	 */
	private function readableFile(
		string $name = 'Report.pdf',
		string $mimeType = 'application/pdf',
		string $folder = 'Board',
		int $mtime = 0,
	): File&MockObject {
		$file = $this->createMock(File::class);
		$file->method('isReadable')->willReturn(true);
		$file->method('getName')->willReturn($name);
		$file->method('getPath')->willReturn('/testuser/files/' . $folder . '/' . $name);
		$file->method('getMimetype')->willReturn($mimeType);
		// The fourth field of a hit, new with plan 13-05. Zero is what a mock
		// without a stub would answer anyway, so every case that says nothing
		// about the date keeps saying nothing about it.
		$file->method('getMTime')->willReturn($mtime);

		return $file;
	}

	/**
	 * A user folder that resolves nothing, so no candidate ever becomes a hit and
	 * the loop is only ever stopped by one of its bounds.
	 */
	private function folderResolvingNothing(?int &$resolved = null): void {
		$userFolder = $this->createMock(Folder::class);
		$userFolder->method('getFirstNodeById')->willReturnCallback(
			static function () use (&$resolved): ?File {
				$resolved = ($resolved ?? 0) + 1;

				return null;
			},
		);

		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);
	}

	// -- behaviour 4 ---------------------------------------------------------

	public function testACandidateWhoseNodeTheUsersOwnFolderCannotResolveNeverBecomesAHit(): void {
		$file = $this->readableFile();

		$userFolder = $this->createMock(Folder::class);
		// 11 resolves, 22 does not. Not visible, no longer visible, moved to the
		// trash and never existed are deliberately the same answer here, so a hit
		// cannot be used to probe for files this user may not see.
		$userFolder->method('getFirstNodeById')->willReturnMap([
			[11, $file],
			[22, null],
		]);
		$userFolder->method('getRelativePath')->willReturn('/Board/Report.pdf');

		$this->rootFolder->method('getUserFolder')->with('testuser')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);
		$this->exApp->method('searchCandidates')->willReturn($this->page([
			['fileId' => 11],
			['fileId' => 22],
		]));
		$this->exApp->method('snippets')->willReturn([]);

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), SearchFilters::none());

		self::assertCount(1, $outcome->hits);
		self::assertSame(11, $outcome->hits[0]->fileId);
		self::assertNull($outcome->failure);
	}

	public function testTheTitleAndThePathComeOutOfTheResolvedNodeAndNotOutOfTheContainerAnswer(): void {
		$file = $this->readableFile('Quartalsbericht.pdf', 'application/pdf', 'Vorstand');

		$userFolder = $this->createMock(Folder::class);
		$userFolder->method('getFirstNodeById')->willReturn($file);
		$userFolder->method('getRelativePath')->willReturn('/Vorstand/Quartalsbericht.pdf');

		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);

		// The candidate carries a name and a text of its own. A well behaved
		// container does not send them, filterCandidates strips them if it does,
		// and this is the third line of the same defence: even handed straight to
		// the service they change nothing about what the user reads.
		$this->exApp->method('searchCandidates')->willReturn($this->page([
			['fileId' => 11, 'title' => 'Gehaltsliste des Vorstands.pdf', 'snippet' => 'a foreign excerpt'],
		]));
		$this->exApp->method('snippets')->willReturn([]);

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), SearchFilters::none());

		self::assertCount(1, $outcome->hits);
		self::assertSame('Quartalsbericht.pdf', $outcome->hits[0]->title);
		self::assertSame('Vorstand/Quartalsbericht.pdf', $outcome->hits[0]->path);
		self::assertTrue($outcome->hits[0]->pathExact);
	}

	/**
	 * Whether the bounded path is still the path of the node, at both sides of
	 * the ceiling of 255 characters and for a character bounding replaces.
	 *
	 * @return array<string,array{string,bool}>
	 */
	public static function pathsAndWhetherTheyStayExact(): array {
		return [
			'254 characters, below the ceiling' => [str_repeat('a', 250) . '.pdf', true],
			'255 characters, at the ceiling and not cut' => [str_repeat('a', 251) . '.pdf', true],
			'256 characters, cut' => [str_repeat('a', 252) . '.pdf', false],
			'a control character, replaced by a space' => ["Board/Re\x07port.pdf", false],
			'a format character, replaced by a space' => ["Board/Re\u{200B}port.pdf", false],
		];
	}

	#[DataProvider('pathsAndWhetherTheyStayExact')]
	public function testAHitSaysWhetherItsBoundedPathIsStillThePathOfTheNode(string $relative, bool $exact): void {
		$file = $this->readableFile('Report.pdf', 'application/pdf', 'Board');

		$userFolder = $this->createMock(Folder::class);
		$userFolder->method('getFirstNodeById')->willReturn($file);
		$userFolder->method('getRelativePath')->willReturn('/' . $relative);

		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);
		$this->exApp->method('searchCandidates')->willReturn($this->page([['fileId' => 11]]));
		$this->exApp->method('snippets')->willReturn([]);

		$outcome = $this->service()->run($this->user(), 'report', false, 0, $this->caps(), SearchFilters::none());

		self::assertCount(1, $outcome->hits);
		self::assertSame($exact, $outcome->hits[0]->pathExact);
		self::assertSame($exact, $outcome->hits[0]->path === $relative);
	}

	public function testTheMimeTypeOfAHitComesOutOfTheNodeAndNotOutOfTheContainerAnswer(): void {
		// New with plan 09-03, and the same statement as the two fields above:
		// the result page picks the file type icon from this string, so a
		// container that could set it could decide which icon a foreign name is
		// shown with.
		$file = $this->readableFile('Vertrag.odt', 'application/vnd.oasis.opendocument.text');

		$userFolder = $this->createMock(Folder::class);
		$userFolder->method('getFirstNodeById')->willReturn($file);
		$userFolder->method('getRelativePath')->willReturn('/Board/Vertrag.odt');

		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);
		$this->exApp->method('searchCandidates')->willReturn($this->page([
			['fileId' => 11, 'mimeType' => 'application/x-executable'],
		]));
		$this->exApp->method('snippets')->willReturn([]);

		$outcome = $this->service()->run($this->user(), 'vertrag', false, 0, $this->caps(), SearchFilters::none());

		self::assertCount(1, $outcome->hits);
		self::assertSame('application/vnd.oasis.opendocument.text', $outcome->hits[0]->mimeType);
		self::assertStringNotContainsString('executable', $outcome->hits[0]->mimeType);
	}

	public function testANodeThatResolvesButIsNotReadableIsStillNotAHit(): void {
		// The stricter question of the same behaviour, and the one a team folder
		// makes necessary: the ACL wrapper of groupfolders hands out a node that
		// resolves perfectly well while the per folder rules take the read bit
		// away.
		$file = $this->createMock(File::class);
		$file->method('isReadable')->willReturn(false);
		$file->expects(self::never())->method('getName');

		$userFolder = $this->createMock(Folder::class);
		$userFolder->method('getFirstNodeById')->willReturn($file);

		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);
		$this->exApp->method('searchCandidates')->willReturn($this->page([['fileId' => 11]]));

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), SearchFilters::none());

		self::assertSame([], $outcome->hits);
	}

	// -- behaviour 5 ---------------------------------------------------------

	public function testAUserWithoutAHomeFolderGetsNoHitsAndNotUncheckedOnes(): void {
		// Every failure of getUserFolder means the same thing here: no permission
		// decision is possible. The bug this asserts against is not an exception
		// escaping into a caller, it is the tempting alternative of passing on
		// what the container proposed.
		$this->rootFolder->method('getUserFolder')
			->willThrowException(new \RuntimeException('no home folder for this user'));

		// The load bearing half of the assertion. An empty hit list could also
		// come from a container that found nothing; that the container is never
		// asked at all is what makes an unchecked hit impossible rather than
		// merely absent.
		$this->exApp->expects(self::never())->method('searchCandidates');
		$this->exApp->expects(self::never())->method('snippets');

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), SearchFilters::none());

		self::assertSame([], $outcome->hits);
		self::assertSame(SearchOutcome::FAILURE_NO_HOME_FOLDER, $outcome->failure);
		self::assertFalse($outcome->hasMore);
	}

	public function testTheMissingHomeFolderIsLoggedWithoutNamingAnythingTheUserSearchedFor(): void {
		$this->rootFolder->method('getUserFolder')
			->willThrowException(new \RuntimeException('no home folder for this user'));

		$this->logger->expects(self::once())
			->method('warning')
			->with(
				'Findling: no home folder for this user, dropping every hit',
				self::callback(static fn (array $context): bool => array_keys($context) === ['exception']),
			);

		$this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), SearchFilters::none());
	}

	public function testAVersionDriftOnRecordCostsTheRunAndIsNamedAsThat(): void {
		// D-11 as a state of this service rather than of one caller: with a
		// protocol break on record nothing is asked at all, and the reason
		// travels back so that a caller can say which of the empty answers this
		// one is.
		$exApp = $this->createMock(ExAppService::class);
		$exApp->method('driftOnRecord')->willReturn(['companion' => '1.0.3', 'container' => '1.1.0']);
		$exApp->expects(self::never())->method('searchCandidates');

		$service = new SearchService(
			$exApp,
			$this->rootFolder,
			$this->mountCache,
			$this->fileAccess,
			$this->logger,
			$this->snippetsWithoutWatermark(),
			null,
		);

		$outcome = $service->run($this->user(), 'quarterly report', false, 0, $this->caps(), SearchFilters::none());

		self::assertSame([], $outcome->hits);
		self::assertSame(SearchOutcome::FAILURE_VERSION_DRIFT, $outcome->failure);
	}

	// -- behaviour 10: bounded questions, resolutions and a wall clock --------

	public function testTheServiceAsksAtMostAsOftenAsTheCapsAllow(): void {
		$rounds = 3;
		$this->folderResolvingNothing();

		// Every page is full, no candidate survives, and the backend keeps saying
		// there is more. Asking again is necessary, because the recheck can drop
		// enough candidates that too few are left; asking without a bound is the
		// failure mode that makes query time permission filtering unusable.
		$asked = 0;
		$this->exApp->method('searchCandidates')->willReturnCallback(
			function () use (&$asked): array {
				$asked++;

				return $this->pageWithMore($this->candidates(3), $asked * 3);
			},
		);

		$this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(maxRounds: $rounds), SearchFilters::none());

		self::assertSame($rounds, $asked);
	}

	public function testALowerRoundCapReallyLowersTheNumberOfQuestions(): void {
		// The counter sample of the case above, and the reason it exists: with
		// only one number asserted, a service that ignored the cap and always
		// asked three times would look perfectly healthy.
		$this->folderResolvingNothing();

		$asked = 0;
		$this->exApp->method('searchCandidates')->willReturnCallback(
			function () use (&$asked): array {
				$asked++;

				return $this->pageWithMore($this->candidates(3), $asked * 3);
			},
		);

		$this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(maxRounds: 1), SearchFilters::none());

		self::assertSame(1, $asked);
	}

	/**
	 * How many nodes one run resolved for a given set of caps.
	 */
	private function resolutionsFor(SearchCaps $caps): int {
		$resolved = 0;
		$this->folderResolvingNothing($resolved);

		// Far more candidates per page than any ceiling allows, so what stops the
		// loop can only be the ceiling and never the supply.
		$offset = 0;
		$this->exApp->method('searchCandidates')->willReturnCallback(
			function () use (&$offset): array {
				$offset += 500;

				return $this->pageWithMore($this->candidates(500), $offset);
			},
		);

		$this->service()->run($this->user(), 'quarterly report', false, 0, $caps, SearchFilters::none());

		return $resolved;
	}

	public function testTheServiceResolvesAtMostTwoNodesPerDisplayedHitWhenThePageIsSmall(): void {
		$perHit = 2;
		$absolute = 64;

		// Every resolution is a query against oc_filecache, and the arithmetic the
		// ceiling prevents is the one without it: a page of 20, an overfetch of
		// four and three rounds would be up to 240 of them in a single run.
		$expected = min($absolute, 10 * $perHit);
		self::assertLessThan($absolute, $expected, 'the small page no longer sits below the absolute ceiling');

		self::assertSame($expected, $this->resolutionsFor($this->caps(
			pageSize: 10,
			recheckPerHit: $perHit,
			recheckAbsolute: $absolute,
		)));
	}

	public function testTheServiceResolvesAtMostTheAbsoluteCeilingWhenThePageIsLarge(): void {
		$perHit = 2;
		$absolute = 64;

		// The other side of the same min(): a large page must not reopen the hole
		// the per hit rule closed.
		self::assertGreaterThan($absolute, 100 * $perHit, 'the large page no longer reaches the absolute ceiling');

		self::assertSame($absolute, $this->resolutionsFor($this->caps(
			pageSize: 100,
			recheckPerHit: $perHit,
			recheckAbsolute: $absolute,
		)));
	}

	public function testTheServiceStopsAskingWhenTheWallClockIsUsedUp(): void {
		$budgetSeconds = 2.5;

		// The clock stands still except for the one thing that costs time here,
		// the round trip. No case in this suite waits: two and a half real seconds
		// would make the suite slow and would go flaky on a loaded runner.
		$now = 0.0;
		$clock = static function () use (&$now): float {
			return $now;
		};

		$this->folderResolvingNothing();

		$asked = 0;
		$this->exApp->method('searchCandidates')->willReturnCallback(
			function () use (&$asked, &$now, $budgetSeconds): array {
				$asked++;
				$now += $budgetSeconds * 1_000_000_000.0;

				return $this->pageWithMore($this->candidates(3), $asked * 3);
			},
		);

		$this->service($clock)->run(
			$this->user(),
			'quarterly report',
			false,
			0,
			$this->caps(maxRounds: 3, budgetSeconds: $budgetSeconds),
			SearchFilters::none(),
		);

		// One question and not three, even though two rounds are left and the
		// backend said there is more. The unified search waits for every provider,
		// so a fourth second spent here is a fourth second of the whole search.
		self::assertSame(1, $asked);
	}

	// -- behaviour 11: excerpts come after the recheck, and only then ---------

	public function testExcerptsAreOnlyRequestedAfterTheRecheck(): void {
		$file = $this->readableFile();

		$order = [];
		$userFolder = $this->createMock(Folder::class);
		$userFolder->method('getFirstNodeById')->willReturnCallback(
			static function () use (&$order, $file): File {
				$order[] = 'recheck';

				return $file;
			},
		);
		$userFolder->method('getRelativePath')->willReturn('/Board/Report.pdf');

		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);

		$this->exApp->method('searchCandidates')->willReturnCallback(
			function () use (&$order): array {
				$order[] = 'candidates';

				return $this->page([['fileId' => 11], ['fileId' => 12]]);
			},
		);
		$this->exApp->method('snippets')->willReturnCallback(
			static function () use (&$order): array {
				$order[] = 'excerpts';

				return [];
			},
		);

		$this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), SearchFilters::none());

		// The order and not the result, which is the whole point of this case. An
		// excerpt is file content, so it may not even exist before the permission
		// question has been answered; a case that only looked at what the user
		// finally reads would stay green if the two calls swapped places.
		self::assertSame(['candidates', 'recheck', 'recheck', 'excerpts'], $order);
	}

	public function testExcerptsAreRequestedOnlyForTheFileIdsThatSurvivedTheRecheck(): void {
		$readable = $this->readableFile();
		$unreadable = $this->createMock(File::class);
		$unreadable->method('isReadable')->willReturn(false);

		$userFolder = $this->createMock(Folder::class);
		// 11 survives, 22 does not resolve at all, 33 resolves without the read
		// bit, which is the team folder case.
		$userFolder->method('getFirstNodeById')->willReturnMap([
			[11, $readable],
			[22, null],
			[33, $unreadable],
		]);
		$userFolder->method('getRelativePath')->willReturn('/Board/Report.pdf');

		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);
		$this->exApp->method('searchCandidates')->willReturn($this->page([
			['fileId' => 11],
			['fileId' => 22],
			['fileId' => 33],
		]));

		$asked = null;
		$this->exApp->method('snippets')->willReturnCallback(
			static function (string $userId, string $term, array $fileIds) use (&$asked): array {
				$asked = $fileIds;

				return [];
			},
		);

		$this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), SearchFilters::none());

		self::assertSame([11], $asked);
	}

	public function testWhenTheBudgetIsGoneNothingIsLeftToHandDownToTheExcerptCall(): void {
		$budgetSeconds = 2.5;
		$floor = (new \ReflectionClass(ExAppService::class))->getConstant('MIN_CALL_SECONDS');
		self::assertIsFloat($floor, 'MIN_CALL_SECONDS is gone or is no longer a float');

		$now = 0.0;
		$clock = static function () use (&$now): float {
			return $now;
		};

		$file = $this->readableFile();
		$userFolder = $this->createMock(Folder::class);
		$userFolder->method('getFirstNodeById')->willReturn($file);
		$userFolder->method('getRelativePath')->willReturn('/Board/Report.pdf');

		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);

		// The one round trip of this run spends the whole wall clock.
		$this->exApp->method('searchCandidates')->willReturnCallback(
			function () use (&$now, $budgetSeconds): array {
				$now += $budgetSeconds * 1_000_000_000.0;

				return $this->page([['fileId' => 11]]);
			},
		);

		$handedDown = null;
		$this->exApp->method('snippets')->willReturnCallback(
			static function (string $userId, string $term, array $fileIds, bool $titleOnly, SearchFilters $filters, float $secondsLeft) use (&$handedDown): array {
				$handedDown = $secondsLeft;

				return [];
			},
		);

		$outcome = $this->service($clock)->run(
			$this->user(),
			'quarterly report',
			false,
			0,
			$this->caps(budgetSeconds: $budgetSeconds),
			SearchFilters::none(),
		);

		// This class hands down what is left of its wall clock, and below the floor
		// of ExAppService no call is placed at all; the case that asserts the
		// refusal itself is
		// ExAppServiceTest::testASpentBudgetCostsNoRoundTripForCandidatesAndNoneForExcerpts.
		// Splitting it that way is not a weakening: the two halves live in two
		// classes, and a case that claimed both here would have to pretend this
		// class decides something it does not.
		self::assertIsFloat($handedDown, 'the excerpt call was never reached, so nothing was handed down');
		self::assertLessThan($floor, $handedDown);

		// A hit without an excerpt beats no hit at all, so the hit survives and
		// the caller falls back to its path.
		self::assertCount(1, $outcome->hits);
		self::assertSame('Board/Report.pdf', $outcome->hits[0]->path);
	}

	public function testThePerCallCeilingOfTheCapsTravelsWithBothCalls(): void {
		// The caller decides how patient a single call may be, and both calls of
		// a run get the same answer. Without this case the field could be carried
		// around and never handed over, which is the shape a larger page budget
		// had before plan 09-01.
		$file = $this->readableFile();
		$userFolder = $this->createMock(Folder::class);
		$userFolder->method('getFirstNodeById')->willReturn($file);
		$userFolder->method('getRelativePath')->willReturn('/Board/Report.pdf');

		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);

		$ceilings = [];
		$this->exApp->method('searchCandidates')->willReturnCallback(
			function (
				string $userId,
				string $term,
				int $limit,
				int $offset,
				bool $titleOnly,
				SearchFilters $filters,
				float $secondsLeft,
				float $ceilingSeconds,
			) use (&$ceilings): array {
				$ceilings[] = $ceilingSeconds;

				return $this->page([['fileId' => 11]]);
			},
		);
		$this->exApp->method('snippets')->willReturnCallback(
			static function (
				string $userId,
				string $term,
				array $fileIds,
				bool $titleOnly,
				SearchFilters $filters,
				float $secondsLeft,
				float $ceilingSeconds,
			) use (&$ceilings): array {
				$ceilings[] = $ceilingSeconds;

				return [];
			},
		);

		$this->service()->run(
			$this->user(),
			'quarterly report',
			false,
			0,
			$this->caps(requestCeilingSeconds: 4.5),
			SearchFilters::none(),
		);

		self::assertSame([4.5, 4.5], $ceilings);
	}

	// -- the paging ceiling and the silent backend, new with plan 09-03 -------

	public function testACursorBeyondTheOffsetCeilingEndsTheRunWithoutAskingAtAll(): void {
		$ceiling = $this->constantInt('MAX_CONTAINER_OFFSET');

		// Not one round trip, and that is the whole statement. The container
		// answers a deeper offset with a 422, which arrives here as nothing and
		// is indistinguishable from a backend that is down.
		$this->exApp->expects(self::never())->method('searchCandidates');
		$this->exApp->expects(self::never())->method('snippets');
		$this->rootFolder->method('getUserFolder')->willReturn($this->createMock(Folder::class));
		$this->mountCache->method('getMountsForUser')->willReturn([]);

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, $ceiling + 1, $this->caps(), SearchFilters::none());

		self::assertSame(SearchOutcome::FAILURE_OFFSET_CEILING, $outcome->failure);
		self::assertSame([], $outcome->hits);

		// No next page is promised, because there is none that the container
		// would answer.
		self::assertFalse($outcome->hasMore);
	}

	public function testACursorAtTheOffsetCeilingIsStillAsked(): void {
		// The other side of the comparison, and the reason it is written down:
		// the container accepts the ceiling itself and refuses only what is
		// above it, so an off by one here would cost a whole page of hits.
		$ceiling = $this->constantInt('MAX_CONTAINER_OFFSET');
		$this->folderResolvingNothing();

		$asked = 0;
		$this->exApp->method('searchCandidates')->willReturnCallback(
			function () use (&$asked): array {
				$asked++;

				return $this->page([]);
			},
		);

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, $ceiling, $this->caps(), SearchFilters::none());

		self::assertSame(1, $asked);
		self::assertNull($outcome->failure);
	}

	public function testABackendSilentOnTheFirstCallIsNamedAsThat(): void {
		$this->folderResolvingNothing();
		$this->exApp->method('searchCandidates')->willReturn(null);
		$this->exApp->expects(self::never())->method('snippets');

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), SearchFilters::none());

		self::assertSame([], $outcome->hits);
		self::assertSame(SearchOutcome::FAILURE_BACKEND_SILENT, $outcome->failure);
	}

	public function testABackendThatGoesSilentAfterHitsCostsTheFollowUpAndNotTheHits(): void {
		$file = $this->readableFile();
		$userFolder = $this->createMock(Folder::class);
		$userFolder->method('getFirstNodeById')->willReturn($file);
		$userFolder->method('getRelativePath')->willReturn('/Board/Report.pdf');

		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);

		// The first page carries a hit and says there is more, the second call
		// answers nothing at all.
		$asked = 0;
		$this->exApp->method('searchCandidates')->willReturnCallback(
			function () use (&$asked): ?array {
				$asked++;

				return $asked === 1 ? $this->pageWithMore([['fileId' => 11]], 1) : null;
			},
		);
		$this->exApp->method('snippets')->willReturn([]);

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), SearchFilters::none());

		// An incomplete list beats an error message printed over hits the user
		// can see, so the silence is swallowed and the hit is shown.
		self::assertSame(2, $asked);
		self::assertCount(1, $outcome->hits);
		self::assertNull($outcome->failure);
	}

	public function testTheCanaryTravelsAsAHitOfItsOwnWithoutATypeAndWithoutAResolution(): void {
		// The diagnostic path of phase 1, and the one named exception to "every
		// field comes out of the node": there is no node, so its two fields are
		// the text the container composed and its type stays empty.
		$userFolder = $this->createMock(Folder::class);
		$userFolder->expects(self::never())->method('getFirstNodeById');

		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);
		$this->exApp->method('searchCandidates')->willReturn($this->page([
			['fileId' => 0, 'title' => 'findling-canary', 'snippet' => 'answered by findling-backend'],
		]));
		$this->exApp->expects(self::never())->method('snippets');

		$outcome = $this->service()->run($this->user(), 'findling-canary', false, 0, $this->caps(), SearchFilters::none());

		self::assertCount(1, $outcome->hits);
		self::assertInstanceOf(ApprovedHit::class, $outcome->hits[0]);
		self::assertSame(0, $outcome->hits[0]->fileId);
		self::assertSame('findling-canary', $outcome->hits[0]->title);
		self::assertSame('', $outcome->hits[0]->mimeType);
	}

	// -- the run that had candidates and kept none, new with plan 11-13 ------

	public function testARunTheContainerGaveNoCandidatesForKeepsTheOrdinaryEmptyAnswer(): void {
		// The question: does the new reason swallow the honest empty answer?
		// It must not. Nothing was decided, so there is nothing to report: a
		// term nobody has a file for is answered with an empty list and with no
		// reason at all, exactly as it was before plan 11-13.
		$this->folderResolvingNothing();
		$this->exApp->method('searchCandidates')->willReturn($this->page([]));
		$this->exApp->expects(self::never())->method('snippets');

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), SearchFilters::none());

		self::assertSame([], $outcome->hits);
		self::assertNull($outcome->failure);
	}

	public function testARunThatDecidedAboutCandidatesAndKeptNoneSaysThat(): void {
		// The question: is "there was nothing" told apart from "there was
		// something and none of it was yours"? This is the case of DI-07-03.
		// The container found the word, the recheck dropped every candidate it
		// found it in, and until now the user read an empty list without a
		// word about why.
		$this->folderResolvingNothing();
		$this->exApp->method('searchCandidates')->willReturn($this->page($this->candidates(3)));
		$this->exApp->expects(self::never())->method('snippets');

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), SearchFilters::none());

		self::assertSame([], $outcome->hits);
		self::assertSame(SearchOutcome::FAILURE_ALL_CANDIDATES_REJECTED, $outcome->failure);
	}

	public function testThePagingCeilingOutranksTheRunThatKeptNoCandidate(): void {
		// The question: which of two true statements about one run is said out
		// loud? The older and the more precise one. The ceiling says the run
		// stopped, the new reason says it finished, and a run that stopped did
		// not finish.
		$ceiling = $this->constantInt('MAX_CONTAINER_OFFSET');
		$this->folderResolvingNothing();

		// One page at the ceiling whose candidates are all dropped, pointing
		// past the ceiling, so the second round never gets to ask.
		$this->exApp->method('searchCandidates')->willReturn(
			$this->pageWithMore($this->candidates(2), $ceiling + 1),
		);

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, $ceiling, $this->caps(), SearchFilters::none());

		self::assertSame([], $outcome->hits);
		self::assertSame(SearchOutcome::FAILURE_OFFSET_CEILING, $outcome->failure);
	}

	public function testASilentBackendOutranksTheRunThatKeptNoCandidate(): void {
		// The question: is a silence a verdict? It is not. The run that went
		// quiet never decided about the candidates behind the page it got, so
		// telling the user that none of them was theirs would claim more than
		// this run knows.
		$this->folderResolvingNothing();

		$asked = 0;
		$this->exApp->method('searchCandidates')->willReturnCallback(
			function () use (&$asked): ?array {
				$asked++;

				return $asked === 1 ? $this->pageWithMore($this->candidates(2), 2) : null;
			},
		);

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), SearchFilters::none());

		self::assertSame(2, $asked);
		self::assertSame([], $outcome->hits);
		self::assertSame(SearchOutcome::FAILURE_BACKEND_SILENT, $outcome->failure);
	}

	public function testARunWithOneHitNeverCarriesTheRejectedReason(): void {
		// The question: does a page that dropped some of its rows report the
		// new reason? Never. Dropped candidates next to a hit are the ordinary
		// shape of every search on a shared instance; the reason is about a run
		// that ended with nothing at all.
		$file = $this->readableFile();
		$userFolder = $this->createMock(Folder::class);
		$userFolder->method('getFirstNodeById')->willReturnCallback(
			static fn (int $fileId): ?File => $fileId === 11 ? $file : null,
		);
		$userFolder->method('getRelativePath')->willReturn('/Board/Report.pdf');

		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);
		$this->exApp->method('searchCandidates')->willReturn(
			$this->page([['fileId' => 12], ['fileId' => 11], ['fileId' => 13]]),
		);
		$this->exApp->method('snippets')->willReturn([]);

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), SearchFilters::none());

		self::assertCount(1, $outcome->hits);
		self::assertNull($outcome->failure);
	}

	public function testTheRejectedReasonLeavesTheCursorAndTheNextPageWhereTheyWere(): void {
		// The question: does the new reason cost the user the next page? It
		// must not. It is a statement about the answer and not about the run,
		// so the cursor still stands behind the last decided candidate and the
		// run still reports what the container said about the pages behind it.
		// That is what keeps the next page reachable for the user whose own
		// files lie behind the foreign ones.
		$this->folderResolvingNothing();

		$asked = 0;
		$this->exApp->method('searchCandidates')->willReturnCallback(
			function () use (&$asked): array {
				$asked++;

				return $this->pageWithMore([['fileId' => 1000 + $asked]], $asked);
			},
		);

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(maxRounds: 3), SearchFilters::none());

		self::assertSame(3, $asked);
		self::assertSame(SearchOutcome::FAILURE_ALL_CANDIDATES_REJECTED, $outcome->failure);
		self::assertTrue($outcome->hasMore);
		self::assertSame(3, $outcome->nextCursor);
	}

	// -- the filters of a run and the date of a hit, new with plan 13-05 ------

	/**
	 * The filter of a narrowed search: two type groups, the newest first and a
	 * lower bound on the date. Three of the four fields carry a value on
	 * purpose, because a case built around a single one would pass for a
	 * service that handed down a fresh object with one field copied.
	 */
	private function narrowed(): SearchFilters {
		return new SearchFilters(['pdf', 'documents'], 'newest', 1757980800, null, null);
	}

	/**
	 * The four values of a filter at the place it arrived, rather than the
	 * identity of the object: what the container finally reads is the four
	 * values, and a service that rebuilt them faithfully would be right.
	 */
	private function assertFilterArrived(SearchFilters $expected, ?SearchFilters $arrived, string $where): void {
		self::assertInstanceOf(SearchFilters::class, $arrived, 'no filter arrived at ' . $where);
		self::assertSame($expected->types, $arrived->types, 'types at ' . $where);
		self::assertSame($expected->sort, $arrived->sort, 'sort at ' . $where);
		self::assertSame($expected->since, $arrived->since, 'since at ' . $where);
		self::assertSame($expected->until, $arrived->until, 'until at ' . $where);
		self::assertSame($expected->folder, $arrived->folder, 'folder at ' . $where);
	}

	/**
	 * One run with one surviving hit, and the filter each of the two container
	 * calls was handed.
	 *
	 * @return array{candidates:?SearchFilters,excerpts:?SearchFilters}
	 */
	private function filtersHandedDownBy(SearchFilters $filters): array {
		$file = $this->readableFile();
		$userFolder = $this->createMock(Folder::class);
		$userFolder->method('getFirstNodeById')->willReturn($file);
		$userFolder->method('getRelativePath')->willReturn('/Board/Report.pdf');

		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);

		$handed = ['candidates' => null, 'excerpts' => null];
		$this->exApp->method('searchCandidates')->willReturnCallback(
			function (
				string $userId,
				string $term,
				int $limit,
				int $offset,
				bool $titleOnly,
				SearchFilters $arrived,
			) use (&$handed): array {
				$handed['candidates'] = $arrived;

				return $this->page([['fileId' => 11]]);
			},
		);
		$this->exApp->method('snippets')->willReturnCallback(
			static function (
				string $userId,
				string $term,
				array $fileIds,
				bool $titleOnly,
				SearchFilters $arrived,
			) use (&$handed): array {
				$handed['excerpts'] = $arrived;

				return [];
			},
		);

		$this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), $filters);

		return $handed;
	}

	public function testTheFilterOfTheRunReachesTheCandidateCallUnchanged(): void {
		// This class decides nothing about these four values: it carries them.
		// Clamping happens one layer down in ExAppService and validation one
		// layer up in the caller, so anything this service changed on the way
		// would be a change nobody asked for and nobody would see.
		$filters = $this->narrowed();

		$this->assertFilterArrived($filters, $this->filtersHandedDownBy($filters)['candidates'], 'the candidate call');
	}

	public function testTheSameFilterReachesTheExcerptCall(): void {
		// Both halves of one run have to speak about the same set of files. An
		// excerpt call without the filter would ask the index for documents the
		// candidate call had already ruled out, and the two answers would be
		// about two different searches.
		$filters = $this->narrowed();

		$this->assertFilterArrived($filters, $this->filtersHandedDownBy($filters)['excerpts'], 'the excerpt call');
	}

	public function testAnUnnarrowedRunHandsDownTheUnnarrowedFilterToBothCalls(): void {
		// The state of every caller before this phase, and the one that has to
		// keep behaving exactly as it did: no type group, no bound, and the sort
		// mode of a search nobody sorted.
		$handed = $this->filtersHandedDownBy(SearchFilters::none());

		$this->assertFilterArrived(SearchFilters::none(), $handed['candidates'], 'the candidate call');
		$this->assertFilterArrived(SearchFilters::none(), $handed['excerpts'], 'the excerpt call');

		// Written out once rather than only compared against none(), so that a
		// day on which none() itself grew a value would be a red case here.
		$atTheCandidateCall = $handed['candidates'];
		self::assertInstanceOf(SearchFilters::class, $atTheCandidateCall);
		self::assertSame([], $atTheCandidateCall->types);
		self::assertSame(SearchFilters::SORT_DEFAULT, $atTheCandidateCall->sort);
		self::assertNull($atTheCandidateCall->since);
		self::assertNull($atTheCandidateCall->until);
	}

	public function testTheModificationDateComesOutOfTheNodeAndNotOutOfTheContainerAnswer(): void {
		// T-13-22, and the case only proves something because the two numbers
		// differ: a candidate that proposed a date of its own next to a node
		// that knows a different one.
		$onTheNode = 1757980800;
		$proposedByTheContainer = 4102444800;
		self::assertNotSame($onTheNode, $proposedByTheContainer, 'the case needs two different dates to prove anything');

		$file = $this->readableFile(mtime: $onTheNode);
		$userFolder = $this->createMock(Folder::class);
		$userFolder->method('getFirstNodeById')->willReturn($file);
		$userFolder->method('getRelativePath')->willReturn('/Board/Report.pdf');

		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);
		$this->exApp->method('searchCandidates')->willReturn($this->page([
			['fileId' => 11, 'mtime' => $proposedByTheContainer],
		]));
		$this->exApp->method('snippets')->willReturn([]);

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), $this->narrowed());

		self::assertCount(1, $outcome->hits);
		self::assertSame($onTheNode, $outcome->hits[0]->mtime);
		self::assertNotSame($proposedByTheContainer, $outcome->hits[0]->mtime);
	}

	public function testACandidateWhoseNodeIsGoneNeverBecomesAHitWithADateOfZero(): void {
		// The tempting repair of a missing date is a hit with a zero in it. It
		// would be a hit that never passed the permission decision, so the
		// candidate is dropped here exactly as it was before this phase.
		$this->folderResolvingNothing();
		$this->exApp->method('searchCandidates')->willReturn($this->page([
			['fileId' => 11, 'mtime' => 1757980800],
		]));
		$this->exApp->expects(self::never())->method('snippets');

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), $this->narrowed());

		self::assertSame([], $outcome->hits);
		self::assertSame(SearchOutcome::FAILURE_ALL_CANDIDATES_REJECTED, $outcome->failure);
	}

	public function testANodeWithoutTheReadBitIsDroppedBeforeItsDateIsEvenRead(): void {
		// T-13-24: the order of the two questions, asserted over what is never
		// read. A node that resolves without the read bit is the team folder
		// case, and its date is as much file metadata as its name is.
		$file = $this->createMock(File::class);
		$file->method('isReadable')->willReturn(false);
		$file->expects(self::never())->method('getName');
		$file->expects(self::never())->method('getMTime');

		$userFolder = $this->createMock(Folder::class);
		$userFolder->method('getFirstNodeById')->willReturn($file);

		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);
		$this->exApp->method('searchCandidates')->willReturn($this->page([['fileId' => 11]]));

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), $this->narrowed());

		self::assertSame([], $outcome->hits);
	}

	public function testTheCanaryCarriesADateOfZeroBecauseItHasNoNode(): void {
		// The named exception of ApprovedHit, now with a fourth field in it.
		// There is no node behind file id 0, so there is nothing to ask, and a
		// date out of the container answer is the one thing that field exists
		// to keep out.
		$userFolder = $this->createMock(Folder::class);
		$userFolder->expects(self::never())->method('getFirstNodeById');

		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);
		$this->exApp->method('searchCandidates')->willReturn($this->page([
			['fileId' => 0, 'title' => 'findling-canary', 'snippet' => 'answered by findling-backend', 'mtime' => 1757980800],
		]));
		$this->exApp->expects(self::never())->method('snippets');

		$outcome = $this->service()->run($this->user(), 'findling-canary', false, 0, $this->caps(), $this->narrowed());

		self::assertCount(1, $outcome->hits);
		self::assertSame(0, $outcome->hits[0]->fileId);
		self::assertSame(0, $outcome->hits[0]->mtime);
	}

	public function testAnEmptyCandidateListUnderAFilterKeepsTheOrdinaryEmptyAnswer(): void {
		// no_data under a narrowed search: a filter nothing matches is not a
		// failure of anything, so the answer is the empty list with no reason at
		// all, exactly as it is for a term nobody has a file for.
		$this->folderResolvingNothing();
		$this->exApp->method('searchCandidates')->willReturn($this->page([]));
		$this->exApp->expects(self::never())->method('snippets');

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), $this->narrowed());

		self::assertSame([], $outcome->hits);
		self::assertNull($outcome->failure);
	}

	// -- plan 32-02: the folder of the dialog, resolved in PHP ----------------
	//
	// The world of every case below: user testuser, user folder
	// /testuser/files on storage 7 (raw path files), the folder /Projekte
	// (file id 500, raw path files/Projekte on storage 7), a share mounted
	// inside it at /testuser/files/Projekte/Geteilt/ from storage 9 with the
	// raw root files/Quelle, and a share outside it at
	// /testuser/files/Andere/Extern/ from storage 11.
	//
	// The candidates and where the file cache puts them:
	//   21 storage 7  files/Andere/x.pdf          outside
	//   22 storage 7  files/Projekte/a.pdf        inside
	//   23 storage 7  files/Projekte/Sub/b.pdf    inside, one level down
	//   24 storage 9  files/Quelle/c.pdf          inside, through the share
	//   25 storage 7  files/Projekte2/c.pdf       outside, a bare prefix
	//   26 storage 11 files/X/y.pdf               outside, the other share

	private const FOLDER_ID = 500;

	/**
	 * @return list<array{fileId:int}>
	 */
	private function folderCandidates(): array {
		return [['fileId' => 21], ['fileId' => 22], ['fileId' => 23], ['fileId' => 24], ['fileId' => 25], ['fileId' => 26]];
	}

	private function filtersWithFolder(?string $folder = '/Projekte'): SearchFilters {
		return new SearchFilters([], SearchFilters::SORT_DEFAULT, null, null, $folder);
	}

	private function cacheEntry(int $storageId, string $path): ICacheEntry&MockObject {
		$entry = $this->createMock(ICacheEntry::class);
		$entry->method('getStorageId')->willReturn($storageId);
		$entry->method('getPath')->willReturn($path);

		return $entry;
	}

	private function mount(string $mountPoint, int $storageId, string $root): ICachedMountInfo&MockObject {
		$mount = $this->createMock(ICachedMountInfo::class);
		$mount->method('getMountPoint')->willReturn($mountPoint);
		$mount->method('getStorageId')->willReturn($storageId);
		$mount->method('getRootInternalPath')->willReturn($root);

		return $mount;
	}

	/**
	 * The mounts and the file cache of the world above. The folder entry is
	 * answered by getByFileId, the candidates by one getByFileIds per page.
	 */
	private function folderWorld(): void {
		$this->mountCache->method('getMountsForUser')->willReturn([
			$this->mount('/testuser/', 7, ''),
			$this->mount('/testuser/files/Projekte/Geteilt/', 9, 'files/Quelle'),
			$this->mount('/testuser/files/Andere/Extern/', 11, 'files/X'),
		]);
		$this->fileAccess->method('getByFileId')->willReturnCallback(
			fn (int $fileId): ?ICacheEntry => $fileId === self::FOLDER_ID ? $this->cacheEntry(7, 'files/Projekte') : null,
		);
		$entries = [
			21 => $this->cacheEntry(7, 'files/Andere/x.pdf'),
			22 => $this->cacheEntry(7, 'files/Projekte/a.pdf'),
			23 => $this->cacheEntry(7, 'files/Projekte/Sub/b.pdf'),
			24 => $this->cacheEntry(9, 'files/Quelle/c.pdf'),
			25 => $this->cacheEntry(7, 'files/Projekte2/c.pdf'),
			26 => $this->cacheEntry(11, 'files/X/y.pdf'),
		];
		$this->fileAccess->method('getByFileIds')->willReturnCallback(
			static function (array $fileIds) use ($entries): array {
				$found = [];
				foreach ($fileIds as $fileId) {
					if (isset($entries[$fileId])) {
						$found[$fileId] = $entries[$fileId];
					}
				}

				return $found;
			},
		);
	}

	/**
	 * A folder node with a path, whose resolutions are recorded in $resolved
	 * and answered out of $nodes.
	 *
	 * @param array<int,File> $nodes
	 * @param list<int> $resolved
	 */
	private function folderNode(string $path, int $id, array $nodes = [], ?array &$resolved = null): Folder&MockObject {
		$resolved = [];
		$folder = $this->createMock(Folder::class);
		$folder->method('getPath')->willReturn($path);
		$folder->method('getId')->willReturn($id);
		$folder->method('getFirstNodeById')->willReturnCallback(
			static function (int $fileId) use (&$resolved, $nodes): ?File {
				$resolved[] = $fileId;

				return $nodes[$fileId] ?? null;
			},
		);
		$folder->method('getRelativePath')->willReturnCallback(
			static fn (string $full): ?string => str_starts_with($full, '/testuser/files/') ? substr($full, strlen('/testuser/files')) : null,
		);

		return $folder;
	}

	/**
	 * A logger that records every line, message and context, at every level.
	 *
	 * @param list<array{string,array<mixed>}> $lines
	 */
	private function recordingLogger(array &$lines): LoggerInterface&MockObject {
		$logger = $this->createMock(LoggerInterface::class);
		$record = static function (string|\Stringable $message, array $context = []) use (&$lines): void {
			$lines[] = [(string)$message, $context];
		};
		foreach (['emergency', 'alert', 'critical', 'error', 'warning', 'notice', 'info', 'debug'] as $level) {
			$logger->method($level)->willReturnCallback($record);
		}

		return $logger;
	}

	public function testWithoutAFolderTheRecheckAsksTheUserFolderAsBeforeAndNeverResolvesAPath(): void {
		// The regression case: no folder, the run is the run of plan 32-01.
		$userFolder = $this->folderNode('/testuser/files', 1, [], $resolved);
		$userFolder->expects(self::never())->method('get');
		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->folderWorld();
		$this->fileAccess->expects(self::never())->method('getByFileId');
		$this->exApp->method('searchCandidates')->willReturn($this->page($this->folderCandidates()));

		$this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), SearchFilters::none());

		// Every candidate lies on a storage this user has a mount on, so the
		// ordinary reduction keeps all six and the user folder is asked for each.
		self::assertSame([21, 22, 23, 24, 25, 26], $resolved);
	}

	public function testAFolderNarrowsTheRecheckToItsSubtreeAndDropsOutsideCandidatesWithoutARecheck(): void {
		$inside = $this->readableFile('a.pdf', 'application/pdf', 'Projekte');
		$scope = $this->folderNode('/testuser/files/Projekte', self::FOLDER_ID, [22 => $inside], $resolvedInScope);
		$userFolder = $this->folderNode('/testuser/files', 1, [], $resolvedInUserFolder);
		$userFolder->method('get')->willReturnCallback(
			static fn (string $path): Folder => $path === '/Projekte' ? $scope : throw new NotFoundException(),
		);
		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->folderWorld();
		$this->exApp->method('searchCandidates')->willReturn($this->page($this->folderCandidates()));
		$this->exApp->method('snippets')->willReturn([]);

		// A recheck budget of exactly three: if an outside candidate cost a
		// recheck, 24 would never be reached.
		$outcome = $this->service()->run(
			$this->user(),
			'quarterly report',
			false,
			0,
			$this->caps(pageSize: 3, recheckPerHit: 1),
			$this->filtersWithFolder(),
		);

		self::assertSame([22, 23, 24], $resolvedInScope, 'the reduction let the wrong candidates through');
		self::assertSame([], $resolvedInUserFolder, 'the recheck asked the user folder in the folder mode');
		self::assertCount(1, $outcome->hits);
		self::assertSame(22, $outcome->hits[0]->fileId);
		self::assertSame('Projekte/a.pdf', $outcome->hits[0]->path);
		// All six decided, so the cursor stands behind the page.
		self::assertSame(6, $outcome->nextCursor);
	}

	public function testAFileTheFolderDoesNotResolveIsNoHitEvenWhenTheReductionKeptIt(): void {
		// The recheck is the boundary, not the reduction: 23 lies inside by its
		// coordinates and the folder node still does not resolve it.
		$scope = $this->folderNode('/testuser/files/Projekte', self::FOLDER_ID, [], $resolvedInScope);
		$userFolder = $this->folderNode('/testuser/files', 1, [23 => $this->readableFile('b.pdf', 'application/pdf', 'Projekte/Sub')]);
		$userFolder->method('get')->willReturn($scope);
		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->folderWorld();
		$this->exApp->method('searchCandidates')->willReturn($this->page([['fileId' => 23]]));
		$this->exApp->expects(self::never())->method('snippets');

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), $this->filtersWithFolder());

		self::assertSame([23], $resolvedInScope);
		self::assertSame([], $outcome->hits);
		self::assertSame(SearchOutcome::FAILURE_ALL_CANDIDATES_REJECTED, $outcome->failure);
	}

	public function testAThrowingBulkLookupSendsEveryCandidateToTheRecheckInTheFolder(): void {
		// T-32-07: the reduction is never the boundary. Without its verdict all
		// six go to the recheck on the folder node, and the hits stay right.
		$inside = $this->readableFile('a.pdf', 'application/pdf', 'Projekte');
		$scope = $this->folderNode('/testuser/files/Projekte', self::FOLDER_ID, [22 => $inside], $resolvedInScope);
		$userFolder = $this->folderNode('/testuser/files', 1, [21 => $this->readableFile('x.pdf', 'application/pdf', 'Andere')], $resolvedInUserFolder);
		$userFolder->method('get')->willReturn($scope);
		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([$this->mount('/testuser/', 7, '')]);
		$this->fileAccess->method('getByFileId')->willReturn($this->cacheEntry(7, 'files/Projekte'));
		$this->fileAccess->method('getByFileIds')->willThrowException(new \RuntimeException('database gone'));
		$this->exApp->method('searchCandidates')->willReturn($this->page($this->folderCandidates()));
		$this->exApp->method('snippets')->willReturn([]);

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), $this->filtersWithFolder());

		self::assertSame([21, 22, 23, 24, 25, 26], $resolvedInScope);
		self::assertSame([], $resolvedInUserFolder);
		self::assertSame([22], array_map(static fn (ApprovedHit $hit): int => $hit->fileId, $outcome->hits));
	}

	public function testAThrowingFolderLookupLeavesNoCoordinatesAndTheRecheckDecidesAlone(): void {
		// Without the cache entry of the folder there are no coordinates: the
		// ordinary storage reduction runs, the fetch limit is the M4 formula,
		// and the recheck still runs on the folder node.
		$inside = $this->readableFile('a.pdf', 'application/pdf', 'Projekte');
		$scope = $this->folderNode('/testuser/files/Projekte', self::FOLDER_ID, [22 => $inside], $resolvedInScope);
		$userFolder = $this->folderNode('/testuser/files', 1);
		$userFolder->method('get')->willReturn($scope);
		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([
			$this->mount('/testuser/', 7, ''),
			$this->mount('/testuser/files/Projekte/Geteilt/', 9, 'files/Quelle'),
			$this->mount('/testuser/files/Andere/Extern/', 11, 'files/X'),
		]);
		$this->fileAccess->method('getByFileId')->willThrowException(new \RuntimeException('database gone'));
		$this->fileAccess->method('getByFileIds')->willReturnCallback(
			fn (array $fileIds): array => array_combine($fileIds, array_map(fn (int $id): ICacheEntry => $this->cacheEntry(7, 'files/any'), $fileIds)),
		);
		$limits = [];
		$this->exApp->method('searchCandidates')->willReturnCallback(
			function (string $userId, string $term, int $limit) use (&$limits): array {
				$limits[] = $limit;

				return $this->page($this->folderCandidates());
			},
		);
		$this->exApp->method('snippets')->willReturn([]);

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), $this->filtersWithFolder());

		self::assertSame([21, 22, 23, 24, 25, 26], $resolvedInScope);
		self::assertSame([min(20 * 4, 40 + 20)], $limits, 'the folder mode fetched as if it had coordinates');
		self::assertSame([22], array_map(static fn (ApprovedHit $hit): int => $hit->fileId, $outcome->hits));
	}

	/**
	 * The user folder ids the recheck saw for one folder value, with a user
	 * folder whose get() is given by the case, and every log line.
	 *
	 * @param \Closure(string): mixed $get
	 * @return array{resolved:list<int>,lines:list<array{string,array<mixed>}>,limits:list<int>}
	 */
	private function runWithAFolderThatFails(?string $folder, \Closure $get): array {
		$lines = [];
		$this->logger = $this->recordingLogger($lines);
		$userFolder = $this->folderNode('/testuser/files', 1, [], $resolved);
		$userFolder->method('get')->willReturnCallback($get);
		$this->rootFolder = $this->createMock(IRootFolder::class);
		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache = $this->createMock(IUserMountCache::class);
		$this->fileAccess = $this->createMock(IFileAccess::class);
		$this->folderWorld();
		$this->exApp = $this->createMock(ExAppService::class);
		$this->exApp->method('driftOnRecord')->willReturn(null);
		$limits = [];
		$this->exApp->method('searchCandidates')->willReturnCallback(
			function (string $userId, string $term, int $limit) use (&$limits): array {
				$limits[] = $limit;

				return $this->page($this->folderCandidates());
			},
		);

		$this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), $this->filtersWithFolder($folder));

		return ['resolved' => $resolved, 'lines' => $lines, 'limits' => $limits];
	}

	public function testEveryFolderThatCannotBeUsedGivesTheSearchWithoutAFolder(): void {
		// USRCH-03 and T-32-05/T-32-06: a missing folder, one the user may not
		// open, any other failure, a file instead of a folder, a node outside
		// the user folder and the user folder itself all hand the recheck the
		// same ids in the same order as the run without a folder, and no log
		// line names the value.
		$without = $this->runWithAFolderThatFails(null, static fn (): never => throw new \LogicException('get() must not be called without a folder'));

		$foreign = $this->folderNode('/anderer/files/Projekte', 900);
		$sibling = $this->folderNode('/testuser/files2/Projekte', 901);
		$root = $this->folderNode('/testuser/files', 902);
		$file = $this->readableFile('Projekte', 'application/pdf', '');

		$failures = [
			'not found' => static fn (): never => throw new NotFoundException('/testuser/files/Projekte'),
			'not permitted' => static fn (): never => throw new NotPermittedException('/testuser/files/Projekte'),
			'anything else' => static fn (): never => throw new \TypeError('/testuser/files/Projekte'),
			'a file' => static fn (): File => $file,
			'a foreign tree' => static fn (): Folder => $foreign,
			'a sibling tree with the same prefix' => static fn (): Folder => $sibling,
			'the user folder itself' => static fn (): Folder => $root,
		];

		foreach ($failures as $name => $get) {
			$with = $this->runWithAFolderThatFails('/Projekte', $get);

			self::assertSame($without['resolved'], $with['resolved'], $name . ': the recheck saw other ids than without a folder');
			self::assertSame($without['limits'], $with['limits'], $name . ': the fetch differed from the run without a folder');
			foreach ($with['lines'] as [$message, $context]) {
				self::assertStringNotContainsString('Projekte', $message, $name . ': a log line names the folder');
				self::assertStringNotContainsString('Projekte', (string)json_encode($context), $name . ': a log context names the folder');
				self::assertArrayNotHasKey('exception', $context, $name . ': an exception could carry the path');
			}
		}

		self::assertSame([21, 22, 23, 24, 25, 26], $without['resolved']);
	}

	public function testTheFolderModeFetchesMoreRoundsOfTheFolderLimit(): void {
		// A2 as a constant: up to FOLDER_MAX_ROUNDS rounds of FOLDER_FETCH_LIMIT
		// candidates while every candidate falls outside the folder and costs no
		// recheck. The caps of the dialog say three rounds. Both values are
		// measured (plan 32-03, docs/measurements/2026-10-ordnerfilter/) and read
		// here, so the expected calls follow the constants.
		$fetchLimit = $this->constantInt('FOLDER_FETCH_LIMIT');
		$rounds = $this->constantInt('FOLDER_MAX_ROUNDS');
		self::assertSame(100, $fetchLimit);
		self::assertSame($this->constantInt('MAX_LIMIT', ExAppService::class), $fetchLimit, 'ExAppService would clamp a larger limit');
		self::assertGreaterThan(3, $rounds, 'the folder mode has to reach further than the three rounds of the dialog caps');
		self::assertLessThanOrEqual(
			$this->constantInt('MAX_CONTAINER_OFFSET'),
			($rounds - 1) * $fetchLimit,
			'every round of the folder mode has to start at an offset the container accepts',
		);
		$expected = [];
		for ($round = 0; $round < $rounds; $round++) {
			$expected[] = [$fetchLimit, $round * $fetchLimit];
		}

		$scope = $this->folderNode('/testuser/files/Projekte', self::FOLDER_ID, [], $resolvedInScope);
		$userFolder = $this->folderNode('/testuser/files', 1);
		$userFolder->method('get')->willReturn($scope);
		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->folderWorld();

		$asked = [];
		$this->exApp->method('searchCandidates')->willReturnCallback(
			function (string $userId, string $term, int $limit, int $offset) use (&$asked): array {
				$asked[] = [$limit, $offset];

				return $this->pageWithMore([['fileId' => 21], ['fileId' => 25], ['fileId' => 26]], $offset + $limit);
			},
		);

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(maxRounds: 3), $this->filtersWithFolder());

		self::assertSame($expected, $asked);
		self::assertSame([], $resolvedInScope);
		self::assertTrue($outcome->hasMore);
	}

	public function testTheOffsetCeilingStillEndsTheFolderMode(): void {
		$ceiling = $this->constantInt('MAX_CONTAINER_OFFSET');
		$scope = $this->folderNode('/testuser/files/Projekte', self::FOLDER_ID);
		$userFolder = $this->folderNode('/testuser/files', 1);
		$userFolder->method('get')->willReturn($scope);
		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->folderWorld();

		$offsets = [];
		$this->exApp->method('searchCandidates')->willReturnCallback(
			function (string $userId, string $term, int $limit, int $offset) use (&$offsets): array {
				$offsets[] = $offset;

				return $this->pageWithMore([['fileId' => 21]], $offset + $limit);
			},
		);

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, $ceiling - 200, $this->caps(), $this->filtersWithFolder());

		self::assertSame([$ceiling - 200, $ceiling - 100, $ceiling], $offsets);
		self::assertSame(SearchOutcome::FAILURE_OFFSET_CEILING, $outcome->failure);
	}

	public function testWithoutAFolderTheFetchLimitFollowsTheM4Formula(): void {
		// pageSize 20, overfetch 4, recheck budget min(64, 40) = 40: the limit
		// is min(80, 40 - rechecks + 20) per round, three rounds.
		$this->folderResolvingNothing();
		$limits = [];
		$this->exApp->method('searchCandidates')->willReturnCallback(
			function (string $userId, string $term, int $limit, int $offset) use (&$limits): array {
				$limits[] = $limit;

				return $this->pageWithMore($this->candidates(3), $offset + 3);
			},
		);

		$this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), SearchFilters::none());

		self::assertSame([60, 57, 54], $limits);
	}

	public function testAFileVisibleUnderTwoPathsIsFoundInsideTheFolder(): void {
		// The same file through the user folder under /Andere and through a share
		// inside /Projekte. The folder node resolves the copy inside the folder,
		// and the user folder is never asked, so the hit carries the inside path.
		$inside = $this->readableFile('c.pdf', 'application/pdf', 'Projekte/Geteilt');
		$outside = $this->readableFile('c.pdf', 'application/pdf', 'Andere');
		$scope = $this->folderNode('/testuser/files/Projekte', self::FOLDER_ID, [24 => $inside]);
		$userFolder = $this->folderNode('/testuser/files', 1, [24 => $outside], $resolvedInUserFolder);
		$userFolder->method('get')->willReturn($scope);
		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->folderWorld();
		$this->exApp->method('searchCandidates')->willReturn($this->page([['fileId' => 24]]));
		$this->exApp->method('snippets')->willReturn([]);

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), $this->filtersWithFolder());

		self::assertSame([], $resolvedInUserFolder);
		self::assertCount(1, $outcome->hits);
		self::assertSame('Projekte/Geteilt/c.pdf', $outcome->hits[0]->path);
	}

	public function testTheFolderModeReadsTheMountListAndTheFolderEntryOnceAndTheCacheOncePerRound(): void {
		// P2 of the phase 32 audit: the longest folder run, every candidate
		// outside the folder, all FOLDER_MAX_ROUNDS rounds. One mount list and
		// one cache entry of the folder for the whole run, one bulk lookup per
		// round, and no recheck at all. The query log of the dev instance shows
		// the same shape (32-AUDIT.md, Performance P2).
		$rounds = $this->constantInt('FOLDER_MAX_ROUNDS');
		$scope = $this->folderNode('/testuser/files/Projekte', self::FOLDER_ID, [], $resolvedInScope);
		$userFolder = $this->folderNode('/testuser/files', 1);
		$userFolder->expects(self::once())->method('get')->willReturn($scope);
		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->expects(self::once())->method('getMountsForUser')->willReturn([$this->mount('/testuser/', 7, '')]);
		$this->fileAccess->expects(self::once())->method('getByFileId')->willReturn($this->cacheEntry(7, 'files/Projekte'));
		$this->fileAccess->expects(self::exactly($rounds))->method('getByFileIds')->willReturnCallback(
			fn (array $fileIds): array => array_combine($fileIds, array_map(fn (int $fileId): ICacheEntry => $this->cacheEntry(7, 'files/Andere/x.pdf'), $fileIds)),
		);
		$this->exApp->expects(self::exactly($rounds))->method('searchCandidates')->willReturnCallback(
			fn (string $userId, string $term, int $limit, int $offset): array => $this->pageWithMore([['fileId' => 21], ['fileId' => 25], ['fileId' => 26]], $offset + $limit),
		);
		$this->exApp->expects(self::never())->method('snippets');

		$this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(maxRounds: 3), $this->filtersWithFolder());

		self::assertSame([], $resolvedInScope);
	}

	// -- plan 35-06: the neighbours of one document (STR-01) ------------------

	private const SOURCE_ID = 42;

	/**
	 * A user folder that resolves exactly the nodes it is given, by id, and
	 * nothing else. The relative path is the absolute one without the prefix of
	 * the user folder, as the real folder answers it.
	 *
	 * @param array<int,File&MockObject> $nodes
	 */
	private function folderWith(array $nodes): Folder&MockObject {
		$userFolder = $this->createMock(Folder::class);
		$userFolder->method('getFirstNodeById')->willReturnCallback(
			static fn (int $fileId): ?File => $nodes[$fileId] ?? null,
		);
		$userFolder->method('getRelativePath')->willReturnCallback(
			static fn (string $path): string => substr($path, strlen('/testuser/files')),
		);

		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);

		return $userFolder;
	}

	private function unreadableFile(): File&MockObject {
		$file = $this->createMock(File::class);
		$file->method('isReadable')->willReturn(false);
		$file->expects(self::never())->method('getName');

		return $file;
	}

	/**
	 * @param list<int> $ids
	 * @return array{candidates:list<int>,degraded:bool}
	 */
	private function neighbours(array $ids, bool $degraded = false): array {
		return ['candidates' => $ids, 'degraded' => $degraded];
	}

	public function testASourceThisUserCannotReadIsUnavailableAndTheContainerIsNeverAsked(): void {
		// The load bearing case of the plan (T-35-19). Asked about a source
		// first, the container would answer for any number typed into the
		// address, and its answer would say that the file exists and what lies
		// near it. A file that does not resolve and one that resolves without
		// the read bit are the same state, and in neither is the container asked.
		$this->exApp->expects(self::never())->method('similarCandidates');

		$this->folderWith([self::SOURCE_ID => $this->unreadableFile()]);
		$unreadable = $this->service()->similar($this->user(), self::SOURCE_ID, $this->caps());
		$unknown = $this->service()->similar($this->user(), 4711, $this->caps());
		$invalid = $this->service()->similar($this->user(), 0, $this->caps());

		foreach ([$unreadable, $unknown, $invalid] as $outcome) {
			self::assertNull($outcome->source);
			self::assertSame([], $outcome->hits);
			self::assertSame(SimilarOutcome::FAILURE_SOURCE_UNAVAILABLE, $outcome->failure);
		}
	}

	public function testWithoutAHomeFolderNoNeighbourIsAskedFor(): void {
		$this->rootFolder->method('getUserFolder')
			->willThrowException(new \RuntimeException('no home folder for this user'));
		$this->exApp->expects(self::never())->method('similarCandidates');

		$outcome = $this->service()->similar($this->user(), self::SOURCE_ID, $this->caps());

		self::assertNull($outcome->source);
		self::assertSame([], $outcome->hits);
		self::assertSame(SimilarOutcome::FAILURE_NO_HOME_FOLDER, $outcome->failure);
		self::assertSame(SearchOutcome::FAILURE_NO_HOME_FOLDER, $outcome->failure, 'the page branches on one vocabulary for both views');
	}

	public function testAVersionDriftOnRecordCostsTheViewWithoutAskingTheContainer(): void {
		$exApp = $this->createMock(ExAppService::class);
		$exApp->method('driftOnRecord')->willReturn(['companion' => '1.0.3', 'container' => '1.1.0']);
		$exApp->expects(self::never())->method('similarCandidates');
		$this->rootFolder->expects(self::never())->method('getUserFolder');

		$service = new SearchService($exApp, $this->rootFolder, $this->mountCache, $this->fileAccess, $this->logger, $this->snippetsWithoutWatermark(), null);
		$outcome = $service->similar($this->user(), self::SOURCE_ID, $this->caps());

		self::assertNull($outcome->source);
		self::assertSame([], $outcome->hits);
		self::assertSame(SimilarOutcome::FAILURE_VERSION_DRIFT, $outcome->failure);
	}

	public function testASilentBackendKeepsTheConfirmedSourceAndNamesTheSilence(): void {
		$this->folderWith([self::SOURCE_ID => $this->readableFile('Mietvertrag.pdf')]);
		$this->exApp->expects(self::once())->method('similarCandidates')->willReturn(null);

		$outcome = $this->service()->similar($this->user(), self::SOURCE_ID, $this->caps());

		// The heading can still name the file; what is missing is the list, and
		// the page says why instead of claiming there are no neighbours.
		self::assertNotNull($outcome->source);
		self::assertSame('Mietvertrag.pdf', $outcome->source->title);
		self::assertSame('Board/Mietvertrag.pdf', $outcome->source->path);
		self::assertSame([], $outcome->hits);
		self::assertSame(SimilarOutcome::FAILURE_BACKEND_SILENT, $outcome->failure);
	}

	public function testTenOfTwelveProposalsSurviveAndOnlyOutOfReadableNodesInTheOrderOfTheContainer(): void {
		$nodes = [self::SOURCE_ID => $this->readableFile('Quelle.pdf')];
		$ids = [];
		for ($i = 0; $i < 12; $i++) {
			$id = 100 + $i;
			$ids[] = $id;
			// Two of the twelve resolve without the read bit, one of them at
			// the very front, so a service that took the first ten would fail.
			$nodes[$id] = ($i === 0 || $i === 5) ? $this->unreadableFile() : $this->readableFile('Nachbar' . $i . '.pdf');
		}
		$this->folderWith($nodes);

		$asked = null;
		$this->exApp->expects(self::once())->method('similarCandidates')->willReturnCallback(
			function (string $uid, int $fileId, int $limit) use (&$asked, $ids): array {
				$asked = [$uid, $fileId, $limit];

				return $this->neighbours($ids, true);
			},
		);

		$outcome = $this->service()->similar($this->user(), self::SOURCE_ID, $this->caps());

		self::assertSame(['testuser', self::SOURCE_ID, $this->constantInt('SIMILAR_CANDIDATES')], $asked);
		self::assertCount($this->constantInt('SIMILAR_MAX_HITS'), $outcome->hits);
		self::assertSame([101, 102, 103, 104, 106, 107, 108, 109, 110, 111], array_map(static fn (ApprovedHit $hit): int => $hit->fileId, $outcome->hits));
		self::assertSame('Nachbar1.pdf', $outcome->hits[0]->title);
		self::assertSame('Board/Nachbar1.pdf', $outcome->hits[0]->path);
		self::assertSame('Quelle.pdf', $outcome->source?->title);
		self::assertTrue($outcome->degraded);
		self::assertNull($outcome->failure);
	}

	public function testTheSourceIsNeverItsOwnNeighbourEvenWhenTheContainerProposesIt(): void {
		$this->folderWith([
			self::SOURCE_ID => $this->readableFile('Quelle.pdf'),
			7 => $this->readableFile('Nachbar.pdf'),
		]);
		$this->exApp->method('similarCandidates')->willReturn($this->neighbours([self::SOURCE_ID, 7]));

		$outcome = $this->service()->similar($this->user(), self::SOURCE_ID, $this->caps());

		self::assertSame([7], array_map(static fn (ApprovedHit $hit): int => $hit->fileId, $outcome->hits));
		self::assertNull($outcome->failure);
	}

	public function testASpentRecheckCeilingOrWallClockEndsTheListWithWhatWasConfirmed(): void {
		$nodes = [self::SOURCE_ID => $this->readableFile('Quelle.pdf')];
		foreach ([1, 2, 3, 4, 5] as $id) {
			$nodes[$id] = $this->readableFile('Nachbar' . $id . '.pdf');
		}
		$this->folderWith($nodes);

		// The recheck ceiling: three examined, three shown, and no word about the
		// two behind them. The first service runs on the real clock, so the
		// round trip below moves a number nobody reads yet.
		$now = 0.0;
		$this->exApp->method('similarCandidates')->willReturnCallback(
			function () use (&$now): array {
				$now += 10 * 1_000_000_000.0;

				return $this->neighbours([1, 2, 3, 4, 5]);
			},
		);
		$capped = $this->service()->similar($this->user(), self::SOURCE_ID, $this->caps(recheckAbsolute: 3));

		self::assertSame([1, 2, 3], array_map(static fn (ApprovedHit $hit): int => $hit->fileId, $capped->hits));
		self::assertNull($capped->failure);

		// The wall clock: the one round trip spends more than the whole budget,
		// so nothing after it is examined, and the answer is still an answer and
		// not an error.
		$now = 0.0;
		$clock = static function () use (&$now): float {
			return $now;
		};
		$late = $this->service($clock)->similar($this->user(), self::SOURCE_ID, $this->caps(budgetSeconds: 2.5));

		self::assertNotNull($late->source);
		self::assertSame([], $late->hits);
		self::assertNull($late->failure);
	}

	// -- a storage that is not available (issue #36, plan 40-06) -------------

	/**
	 * A file on a mount whose storage is not available: the readability
	 * question throws, the shape of the group folder with a broken share of
	 * issue #36.
	 */
	private function fileOnABrokenMount(): File&MockObject {
		$file = $this->createMock(File::class);
		$file->method('isReadable')->willThrowException(new StorageNotAvailableException('Storage is temporarily not available'));
		$file->expects(self::never())->method('getName');

		return $file;
	}

	public function testACandidateOnAStorageThatIsNotAvailableDropsOutAndTheOtherHitsStillCome(): void {
		// 22 sits on the broken mount and throws out of isReadable, 33 throws
		// already out of the lookup. Both drop out like a file this user cannot
		// see, 11 is the hit, and search() itself raises nothing.
		$broken = $this->fileOnABrokenMount();
		$file = $this->readableFile();
		$userFolder = $this->createMock(Folder::class);
		$userFolder->method('getFirstNodeById')->willReturnCallback(
			static function (int $fileId) use ($broken, $file): ?File {
				if ($fileId === 33) {
					throw new StorageNotAvailableException('File by id 33 not found');
				}

				return $fileId === 22 ? $broken : ($fileId === 11 ? $file : null);
			},
		);
		$userFolder->method('getRelativePath')->willReturn('/Board/Report.pdf');
		$this->rootFolder->method('getUserFolder')->with('testuser')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);
		$this->exApp->method('searchCandidates')->willReturn($this->page([
			['fileId' => 22],
			['fileId' => 33],
			['fileId' => 11],
		]));
		$this->exApp->method('snippets')->willReturn([]);

		$outcome = $this->service()->run($this->user(), 'quarterly report', false, 0, $this->caps(), SearchFilters::none());

		self::assertSame([11], array_map(static fn (ApprovedHit $hit): int => $hit->fileId, $outcome->hits));
		self::assertNull($outcome->failure);
	}

	public function testANeighbourOnAStorageThatIsNotAvailableDropsOutOfTheSimilarList(): void {
		$this->folderWith([
			self::SOURCE_ID => $this->readableFile('Quelle.pdf'),
			7 => $this->fileOnABrokenMount(),
			8 => $this->readableFile('Nachbar.pdf'),
		]);
		$this->exApp->method('similarCandidates')->willReturn($this->neighbours([7, 8]));

		$outcome = $this->service()->similar($this->user(), self::SOURCE_ID, $this->caps());

		self::assertSame([8], array_map(static fn (ApprovedHit $hit): int => $hit->fileId, $outcome->hits));
		self::assertNull($outcome->failure);
	}

	public function testASourceOnAStorageThatIsNotAvailableIsUnavailableAndNotAnError(): void {
		$this->exApp->expects(self::never())->method('similarCandidates');
		$this->folderWith([self::SOURCE_ID => $this->fileOnABrokenMount()]);

		$outcome = $this->service()->similar($this->user(), self::SOURCE_ID, $this->caps());

		self::assertNull($outcome->source);
		self::assertSame([], $outcome->hits);
		self::assertSame(SimilarOutcome::FAILURE_SOURCE_UNAVAILABLE, $outcome->failure);
	}

	public function testTheSharedReadabilityQuestionStillThrowsOnABrokenMount(): void {
		// The counter proof: the catch sits at the three calls of the search
		// and NOT in readableNode(), which the content gateway, the reader
		// choice of the queue and the path resolver share. There a broken mount
		// must stay an exception and never become "not readable", or a passing
		// storage fault would turn into a 404 and a skipped reader.
		$this->expectException(StorageNotAvailableException::class);

		SearchService::readableNode($this->fileOnABrokenMount());
	}

	// -- E3 of plan 45-22: no excerpt under the watermark -------------------

	/**
	 * A run whose snippet policy reads a world of its own: alice has her home
	 * on storage 1, bob on storage 2; file 11 is bob's and reaches alice as a
	 * share, file 12 is alice's own. The policy gets mocks of its own, so the
	 * cheap reduction of the run (which reads $this->mountCache and
	 * $this->fileAccess) and the policy cannot answer for each other.
	 *
	 * @param array<string,string> $config the app config of richdocuments in
	 *                                     the namespace files
	 */
	private function serviceUnder(array $config): SearchService {
		$appConfig = $this->createMock(IAppConfig::class);
		$appConfig->method('getValueString')->willReturnCallback(
			static fn (string $app, string $key, string $default = ''): string => $config[$key] ?? $default,
		);
		$appConfig->method('getKeys')->willReturn(array_keys($config));
		$appConfig->method('isLazy')->willReturn(false);

		$fileAccess = $this->createMock(IFileAccess::class);
		$fileAccess->method('getByFileIds')->willReturnCallback(
			function (array $fileIds): array {
				$entries = [];
				foreach ($fileIds as $fileId) {
					$entries[$fileId] = $this->cacheEntry($fileId === 12 ? 1 : 2, 'files/x');
				}

				return $entries;
			},
		);

		$mountCache = $this->createMock(IUserMountCache::class);
		$mountCache->method('getMountsForUser')->willReturnCallback(
			fn (IUser $user): array => [$this->homeMount($user->getUID(), $user->getUID() === 'alice' ? 1 : 2)],
		);

		$policy = new SnippetPolicy(
			$appConfig,
			$fileAccess,
			$mountCache,
			$this->createMock(ISystemTagObjectMapper::class),
			$this->createMock(IGroupManager::class),
			$this->logger,
		);

		return new SearchService($this->exApp, $this->rootFolder, $this->mountCache, $this->fileAccess, $this->logger, $policy, null);
	}

	private function homeMount(string $uid, int $storageId): ICachedMountInfo&MockObject {
		$mount = $this->createMock(ICachedMountInfo::class);
		$mount->method('getMountPoint')->willReturn('/' . $uid . '/');
		$mount->method('getMountProvider')->willReturn('OC\Files\Mount\LocalHomeMountProvider');
		$mount->method('getStorageId')->willReturn($storageId);

		return $mount;
	}

	/**
	 * The user folder of the E3 cases: 11 is Bericht.pdf in the share, 12 is
	 * Notiz.odt in alice's own folder.
	 */
	private function watermarkWorld(): void {
		$shared = $this->readableFile('Bericht.pdf', 'application/pdf', 'Shared');
		$shared->method('isUpdateable')->willReturn(false);
		$own = $this->readableFile('Notiz.odt', 'application/vnd.oasis.opendocument.text', 'Eigenes');
		$own->method('isUpdateable')->willReturn(true);

		$userFolder = $this->createMock(Folder::class);
		$userFolder->method('getFirstNodeById')->willReturnMap([
			[11, $shared],
			[12, $own],
		]);
		$userFolder->method('getRelativePath')->willReturnCallback(
			static fn (string $path): string => substr($path, strlen('/testuser/files')),
		);

		$this->rootFolder->method('getUserFolder')->willReturn($userFolder);
		$this->mountCache->method('getMountsForUser')->willReturn([]);
	}

	/**
	 * @param list<int> $asked filled with the file ids of every snippet call
	 */
	private function recordSnippets(array &$asked): void {
		$this->exApp->method('snippets')->willReturnCallback(
			static function (string $uid, string $term, array $fileIds) use (&$asked): array {
				array_push($asked, ...$fileIds);
				$excerpts = [];
				foreach ($fileIds as $fileId) {
					$excerpts[$fileId] = ['text' => 'excerpt of ' . $fileId, 'highlights' => []];
				}

				return $excerpts;
			},
		);
	}

	public function testAHitUnderTheWatermarkKeepsItsNameAndPathAndGetsNoExcerpt(): void {
		$this->watermarkWorld();
		$this->exApp->method('searchCandidates')->willReturn($this->page([['fileId' => 11], ['fileId' => 12]]));
		$asked = [];
		$this->recordSnippets($asked);

		$outcome = $this->serviceUnder(['watermark_enabled' => 'yes', 'watermark_shareDisabledDownload' => 'yes'])
			->run($this->user('alice'), 'bericht', false, 0, $this->caps(), SearchFilters::none());

		self::assertSame([12], $asked, 'only the own file of alice may be asked for an excerpt');
		self::assertSame([11, 12], array_map(static fn (ApprovedHit $hit): int => $hit->fileId, $outcome->hits));
		self::assertSame('Bericht.pdf', $outcome->hits[0]->title);
		self::assertSame('Shared/Bericht.pdf', $outcome->hits[0]->path);
		self::assertArrayNotHasKey(11, $outcome->excerpts);
		self::assertArrayHasKey(12, $outcome->excerpts);
	}

	public function testTheOwnerOfTheSameFileKeepsItsExcerpt(): void {
		$this->watermarkWorld();
		$this->exApp->method('searchCandidates')->willReturn($this->page([['fileId' => 11]]));
		$asked = [];
		$this->recordSnippets($asked);

		$outcome = $this->serviceUnder(['watermark_enabled' => 'yes', 'watermark_shareDisabledDownload' => 'yes'])
			->run($this->user('bob'), 'bericht', false, 0, $this->caps(), SearchFilters::none());

		self::assertSame([11], $asked);
		self::assertArrayHasKey(11, $outcome->excerpts);
	}

	public function testWithoutTheWatermarkEverySurvivorIsAskedForItsExcerpt(): void {
		$this->watermarkWorld();
		$this->exApp->method('searchCandidates')->willReturn($this->page([['fileId' => 11], ['fileId' => 12]]));
		$asked = [];
		$this->recordSnippets($asked);

		$this->serviceUnder(['watermark_enabled' => 'no', 'watermark_shareAll' => 'yes'])
			->run($this->user('alice'), 'bericht', false, 0, $this->caps(), SearchFilters::none());

		self::assertSame([11, 12], $asked);
	}

	public function testWhenNoHitMayShowAnExcerptTheContainerIsNotAskedAtAll(): void {
		$this->watermarkWorld();
		$this->exApp->method('searchCandidates')->willReturn($this->page([['fileId' => 11]]));
		$this->exApp->expects(self::never())->method('snippets');

		$outcome = $this->serviceUnder(['watermark_enabled' => 'yes', 'watermark_shareAll' => 'yes'])
			->run($this->user('alice'), 'bericht', false, 0, $this->caps(), SearchFilters::none());

		self::assertSame([11], array_map(static fn (ApprovedHit $hit): int => $hit->fileId, $outcome->hits));
		self::assertSame([], $outcome->excerpts);
	}

	/**
	 * @return array<string,array{string}>
	 */
	public static function verdictsThatKeepOldContentInTheIndex(): array {
		return [
			'failed(gateway_error)' => ['failed(gateway_error)'],
			'failed(policy_blocked)' => ['failed(policy_blocked)'],
		];
	}

	/**
	 * I-45-17-02: content that was indexed before the watermark was switched
	 * on stays in the index after the verdict failed(gateway_error) or
	 * failed(policy_blocked) and is still found. The decision about the excerpt
	 * knows nothing about the verdict or the time of indexing, it hears only
	 * the file ids of the survivors; so the old content shows no excerpt to
	 * alice either, and under A1 (`Entscheid Altbestand 45-22`) the hit stays
	 * with its name and path.
	 */
	#[DataProvider('verdictsThatKeepOldContentInTheIndex')]
	public function testContentIndexedBeforeTheWatermarkShowsNoExcerptEither(string $verdict): void {
		$this->watermarkWorld();
		$this->exApp->method('searchCandidates')->willReturn($this->page([
			// What a container could say about such a row. Nothing of it may
			// matter here: the candidate is a proposal and the policy never
			// sees it.
			['fileId' => 11, 'verdict' => $verdict, 'indexedAt' => 1763700000],
		]));
		$asked = [];
		$this->recordSnippets($asked);

		$outcome = $this->serviceUnder(['watermark_enabled' => 'yes', 'watermark_shareDisabledDownload' => 'yes'])
			->run($this->user('alice'), 'bericht', false, 0, $this->caps(), SearchFilters::none());

		self::assertNotContains(11, $asked);
		self::assertSame([], $outcome->excerpts);
		self::assertCount(1, $outcome->hits);
		self::assertSame(11, $outcome->hits[0]->fileId);
		self::assertSame('Bericht.pdf', $outcome->hits[0]->title);
		self::assertSame('Shared/Bericht.pdf', $outcome->hits[0]->path);
	}
}
