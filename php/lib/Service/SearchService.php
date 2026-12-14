<?php

declare(strict_types=1);

namespace OCA\Findling\Service;

use OCA\Findling\Text\PlainText;
use OCP\Files\Cache\IFileAccess;
use OCP\Files\Config\IUserMountCache;
use OCP\Files\File;
use OCP\Files\Folder;
use OCP\Files\IRootFolder;
use OCP\Files\Node;
use OCP\Files\StorageNotAvailableException;
use OCP\IUser;
use Psr\Log\LoggerInterface;

/**
 * One search run, and the security boundary of the whole product.
 *
 * There is exactly one of these in the tree, and that is the point of the
 * class. The search dialog and the own result page ask the same question and
 * must get the same answer, and a second implementation of this loop would be a
 * second surface that has to be given the permission chain, the paging
 * semantics and the parity job all over again. What holds the sentence is not
 * discipline but a counting gate:
 * ``backend/tests/test_php_acl_boundary.py`` reads every source under php/lib
 * with comments and string literals removed and counts the places that ask the
 * two questions this class asks below. A second caller is a red test, and a
 * functional test could not show its absence.
 *
 * The run happens in two stages. The container answers with candidates that
 * carry a file id and nothing else, this class decides which of them this user
 * may actually see, and only then does it ask for the text excerpts of the
 * survivors. The order is not an optimisation. An excerpt is file content, and
 * file content for a file the user cannot open must never enter this process in
 * the first place.
 *
 * The resolution through the user's own folder answers "is it reachable for
 * them", and the readability question right behind it answers "may they read
 * it". On an ordinary share the two are the same; on a team folder they are
 * not, because the ACL wrapper of groupfolders hands out a node that resolves
 * perfectly well while the per folder rules take the read bit away. Both are
 * asked in one block, one line apart, and everything a caller finally renders
 * is read after them.
 *
 * The wall clock is measured with a callable rather than with a bare hrtime()
 * call, and the seam exists for the tests: a case that waited the whole budget
 * in real seconds would make the suite slow and would go flaky on a loaded
 * runner. Nextcloud resolves the argument to its default, because the container
 * cannot build a Closure and falls back to the declared default when it cannot.
 * hrtime() and not microtime() stays the rule: a clock adjustment during a
 * search would otherwise either double the budget or end it at once.
 *
 * Every ceiling of a run arrives as an argument in {@see SearchCaps}, because
 * the two callers are allowed to be differently patient. What does not arrive
 * from outside are the two character ceilings below: they are properties of the
 * file system this class reads, not of whoever is asking.
 *
 * @final This class is not meant to be extended, and the keyword is gone for
 *        the same one reason it is gone on ExAppService: PHPUnit cannot create
 *        a test double of a final class, and both callers take this class by
 *        its concrete type. Without a double, "the provider hands its own
 *        constants down and renders what comes back" could not be asserted at
 *        all. The annotation is what static analysis and a reader go by;
 *        nothing in this repository extends this class, and nothing should.
 */
class SearchService {
	/**
	 * The deepest paging offset the container accepts, mirrored here so that a
	 * cursor beyond it ends the run with a reason of its own instead of with a
	 * refused request.
	 *
	 * The number is SEARCH_LIMIT_MAX times SEARCH_OVERFETCH times SEARCH_ROUNDS,
	 * so 100 * 4 * 3 = 1200, and it is a mirror of
	 * backend/src/findling/config.py and not a decision of this file. What keeps
	 * the two equal is backend/tests/test_search_limits_lockstep.py, which reads
	 * both sides as text and goes red when either one moves. Raising the
	 * container constant is deliberately not part of this phase: it is a
	 * security ceiling with an argument of its own, and paging past it is a
	 * paging problem rather than a limit problem.
	 *
	 * What a cursor past this line means for the user is one sentence and never
	 * an error: there are more hits, and narrowing the search is how to reach
	 * them.
	 */
	public const MAX_CONTAINER_OFFSET = 1200;

	/**
	 * Ceilings in characters for the two fields that come out of the file
	 * system. A file name from an external storage is not more trustworthy than
	 * a container answer.
	 */
	private const MAX_TITLE_LENGTH = 255;
	private const MAX_PATH_LENGTH = 255;

	/**
	 * The same ceiling for the third field of a hit (T-09-03). A mime type is
	 * written by the file cache and is short by every definition, so this is
	 * defence in depth and nothing else; unlike the two above it never drops a
	 * hit, because a hit whose type could not be cleaned is still a hit and the
	 * caller can render it without an icon.
	 */
	private const MAX_MIME_LENGTH = 255;

	/**
	 * The candidates one round asks for when a folder narrows the run and the
	 * cheap reduction can tell inside from outside (plan 32-02, USRCH-02).
	 *
	 * The container knows nothing about the folder (D-32-06), so it ranks the
	 * whole index and this side throws away what lies outside. A candidate the
	 * reduction throws away costs no recheck, which is why the folder mode may
	 * ask for more than the M4 formula below allows. 100 and not more, because
	 * that is ExAppService::MAX_LIMIT: a larger number would be clamped there
	 * without a word.
	 *
	 * Measured in plan 32-03 (assumption A2), see
	 * docs/measurements/2026-10-ordnerfilter/README.md: twelve rounds of 100
	 * found the hits of a folder ranked behind 1000 better hits outside it in
	 * 0.134 s median.
	 */
	private const FOLDER_FETCH_LIMIT = 100;

	/**
	 * The rounds of a run in the folder mode, if the caps of the caller allow
	 * fewer. Twelve times FOLDER_FETCH_LIMIT is the reach of one dialog search
	 * into the ranking of the whole index, rank 1200; the last round starts at
	 * offset 1100, below MAX_CONTAINER_OFFSET. The wall clock and
	 * MAX_CONTAINER_OFFSET stay the limits that end a run earlier.
	 *
	 * Measured in plan 32-03, see docs/measurements/2026-10-ordnerfilter/README.md:
	 * the starting value of the research, six rounds, reached rank 600 and left
	 * a folder whose hits ranked from 1001 on with an empty group; twelve
	 * rounds found them in 0.134 s median.
	 */
	private const FOLDER_MAX_ROUNDS = 12;

	/**
	 * The most neighbours the view of similar documents shows (D-35-03).
	 *
	 * Ten, on one page and without paging (PE-35-1): the view answers "what
	 * else is like this file", and a list that has to be scrolled through is a
	 * second search the user did not ask for.
	 */
	public const SIMILAR_MAX_HITS = 10;

	/**
	 * How many neighbours the container is asked for, so that ten can still be
	 * left after the recheck has thrown away what this user may not open. The
	 * container already runs its own prefilter on these, so a factor of three
	 * is room for a recheck that disagrees, not for a prefilter that is absent;
	 * the recheck ceiling of the caps bounds what is examined either way.
	 */
	public const SIMILAR_CANDIDATES = 30;

	/**
	 * The monotonic clock of a run, in nanoseconds, as a callable.
	 *
	 * @var \Closure(): float
	 */
	private \Closure $clock;

	/**
	 * @param SnippetPolicy $snippetPolicy decides which survivors of a run may
	 *                                     show a text excerpt (E3, plan 45-22):
	 *                                     a hit under the watermark of Nextcloud
	 *                                     Office keeps its name and path, and its
	 *                                     id never reaches the snippet call. It
	 *                                     brings its own dependencies; none of
	 *                                     this class is handed through.
	 */
	public function __construct(
		private ExAppService $exApp,
		private IRootFolder $rootFolder,
		private IUserMountCache $mountCache,
		private IFileAccess $fileAccess,
		private LoggerInterface $logger,
		private SnippetPolicy $snippetPolicy,
		?\Closure $clock = null,
	) {
		$this->clock = $clock ?? static fn (): float => (float)hrtime(true);
	}

	/**
	 * One run: ask, decide, and only then fetch the text of the survivors.
	 *
	 * @param IUser $user whose folder answers the permission question
	 * @param string $term the search term, already trimmed by the caller
	 * @param bool $titleOnly file name instead of content
	 * @param int $startCursor the container offset this run continues from
	 * @param SearchCaps $caps every ceiling of this run, written out by the
	 *                         caller
	 * @param SearchFilters $filters every value that narrows or orders this
	 *                               search, written out by the caller as well.
	 *                               They travel to the container and are applied
	 *                               there, in front of its own prefilter, and
	 *                               they are deliberately not applied again on
	 *                               this side of the wire. A second application
	 *                               behind the recheck would turn every page
	 *                               into a sample of itself, because this loop
	 *                               pages over what the container ranked and
	 *                               would then drop rows out of the middle of
	 *                               that page, and it would open a second place
	 *                               at the permission boundary where there is
	 *                               exactly one. The folder is the one value
	 *                               that never travels (D-32-06) and is applied
	 *                               here instead, and not as a second question:
	 *                               the one recheck is asked on the folder node
	 *                               instead of the user folder, see scopeOf()
	 */
	public function run(IUser $user, string $term, bool $titleOnly, int $startCursor, SearchCaps $caps, SearchFilters $filters): SearchOutcome {
		$deadline = ($this->clock)() + $caps->budgetSeconds * 1_000_000_000.0;
		$uid = $user->getUID();
		$pageSize = max(1, $caps->pageSize);

		// D-11: the two halves have to agree on their major and minor, and when
		// the last answer of the container said otherwise this run stays empty.
		// Same shape as a missing backend one screen below, and for a sharper
		// reason: a protocol break is the one case in which a hit would be a
		// guess dressed up as a finding, because neither half can say what the
		// other one meant by its answer. So the run costs its result and says
		// so in the log, the admin page names the state with both version
		// numbers, and nothing here throws: a mismatch between two installed
		// apps is an operating state and never an error of the search.
		//
		// No round trip is spent on the question. What is read is the version
		// the container reported the last time anything asked it, which is what
		// the settings page does whenever it is open; see
		// ExAppService::KEY_BACKEND_VERSION for what follows from that.
		$drift = $this->exApp->driftOnRecord();
		if ($drift !== null) {
			// Both numbers in the line, because "the versions differ" without
			// them is a sentence an admin cannot act on. Neither of them is
			// user content: both passed the version pattern of ExAppService,
			// and anything that did not is treated as unknown rather than as
			// drift.
			$this->logger->warning('Findling: the two halves report different versions, answering with no hits', [
				'companion' => $drift['companion'],
				'backend' => $drift['container'],
			]);

			return $this->nothing($startCursor, SearchOutcome::FAILURE_VERSION_DRIFT);
		}

		try {
			$userFolder = $this->rootFolder->getUserFolder($uid);
		} catch (\Throwable $e) {
			// Every failure is caught on purpose. getUserFolder() signals a
			// missing user with a class from the private namespace of the
			// server and a missing home directory with a different one again;
			// both mean the same thing here, and neither may reach a caller as
			// an exception. Without a home folder no permission decision is
			// possible, and handing out unchecked hits instead would be the
			// actual bug.
			$this->logger->warning('Findling: no home folder for this user, dropping every hit', ['exception' => $e]);

			return $this->nothing($startCursor, SearchOutcome::FAILURE_NO_HOME_FOLDER);
		}

		// One mount list for the whole run, read once and used twice: the
		// storages of the ordinary reduction and the coordinates of a folder.
		$mounts = $this->mountsOfUser($user);
		$storageIds = self::storageIdsOf($mounts ?? []);

		// The folder of the dialog (plan 32-02, USRCH-02), resolved once per run
		// in the tree of the asking user. Every failure is the search without a
		// folder (USRCH-03): $scope stays null and the run below is byte for
		// byte the run it was before this plan.
		$scope = $this->scopeOf($userFolder, $filters->folder);
		$coordinates = $scope === null || $mounts === null ? null : $this->scopeCoordinates($scope, $mounts);
		$maxRounds = $coordinates === null ? $caps->maxRounds : max($caps->maxRounds, self::FOLDER_MAX_ROUNDS);

		$recheckBudget = min($caps->recheckAbsolute, $pageSize * $caps->recheckPerHit);
		$rechecks = 0;
		$offset = max(0, $startCursor);
		$exhausted = true;
		$degraded = false;
		$silent = false;
		$ceilingReached = false;
		// How many candidates this run has decided about, across every round:
		// the sum of the per page $consumed below. It counts and it decides
		// nothing. Without it a run that was handed candidates and kept none of
		// them is indistinguishable from a run that was handed none at all, and
		// those two are a different sentence for the user (DI-07-03, decided as
		// V-1a on 10.09.2026).
		$decided = 0;
		/** @var list<ApprovedHit> $approved */
		$approved = [];

		// What this loop deliberately does not do, written here because the
		// obvious fix for DI-07-03 is to do it: it does not fetch another round
		// until something survives. The round cap stays at what the caps say,
		// the recheck budget stays where it is, isReadable() below stays the one
		// and only permission decision of this product, and nothing joined it.
		// Buying the sentence of DI-07-03 with the permission chain is the one
		// trade the roadmap rules out. This run reports the state it already
		// had; it does not change it.
		for ($round = 0; $round < $maxRounds; $round++) {
			if (count($approved) >= $pageSize || $rechecks >= $recheckBudget || ($this->clock)() >= $deadline) {
				break;
			}

			if ($offset > self::MAX_CONTAINER_OFFSET) {
				// The paging ceiling, checked before the call and not after the
				// refusal. The container answers a deeper offset with a 422,
				// which arrives here as nothing at all and is indistinguishable
				// from a backend that is down; reporting that would be a false
				// statement about the state of the server.
				$ceilingReached = true;
				$exhausted = true;
				break;
			}

			// Fetching more than the recheck budget could ever examine buys
			// nothing (perf audit M4): the overfetch is capped at what is left
			// of the budget plus one display page for the candidates that cost
			// no recheck. The remaining wall clock travels with the call, so
			// the request timeout can never overdraw the deadline (perf H5),
			// and the per call ceiling of this caller travels with it as well.
			//
			// The folder mode with coordinates is the one exception. A candidate
			// the reduction throws out as outside the folder costs no recheck,
			// so the budget arithmetic above does not bound what such a round
			// may usefully fetch; the recheck budget still bounds what is
			// examined, and the wall clock and the offset ceiling still end the
			// run. Without coordinates the reduction cannot tell inside from
			// outside, every candidate would cost a recheck, and M4 holds.
			$fetchLimit = $coordinates !== null
				? self::FOLDER_FETCH_LIMIT
				: min($pageSize * $caps->overfetch, $recheckBudget - $rechecks + $pageSize);
			$page = $this->exApp->searchCandidates(
				$uid,
				$term,
				$fetchLimit,
				$offset,
				$titleOnly,
				// What the caller asked for, handed on unchanged and undecided
				// about. The whole object travels; which of its four values ends
				// up in which request body is the business of ExAppService and
				// not of this file. The sort mode takes effect here, at /search,
				// and only here: the excerpt call below asks for named file ids,
				// and an answer to a list of names has no order to be given.
				$filters,
				$this->secondsLeft($deadline),
				$caps->requestCeilingSeconds,
			);
			if ($page === null) {
				$silent = true;
				break;
			}

			if ($page['degraded']) {
				// The backend answered from a reduced state, for instance while
				// the index is still being built. Worth a line, not worth
				// hiding the hits it did find.
				$degraded = true;
				$this->logger->debug('Findling: backend answered in a degraded state');
			}

			$candidates = $page['candidates'];
			if ($candidates === []) {
				// An empty page is only the end when the backend says so. The
				// cheap reduction over there can empty a page whose successors
				// still hold this user's hits, and breaking here would silently
				// swallow every hit behind it; the round counter above bounds
				// how often this is retried.
				$exhausted = !$page['hasMore'];
				if ($exhausted) {
					break;
				}
				$offset = $page['nextOffset'];
				continue;
			}

			$keptIds = $this->reduceIds($candidates, $storageIds, $coordinates);

			// The one and only permission decision of this product. A candidate
			// becomes a hit when this user's own folder resolves its file id to
			// a file, and it is dropped otherwise: never visible, no longer
			// visible, moved into the trash and deleted are deliberately the
			// same outcome, so a hit cannot be used to probe for files this
			// user is not allowed to see.
			//
			// The two counters above this loop cap how many candidates are
			// examined, never whether a displayed one was. A hit that reaches
			// the screen without having passed this line does not exist.
			//
			// $consumed counts the candidates this loop has decided about, and
			// only those. When a budget ends the page early, the cursor resumes
			// exactly behind the last decided candidate, so the better ranked
			// remainder of the page shows up on the next page instead of
			// vanishing between two cursors.
			$consumed = 0;
			$stopped = false;
			foreach ($candidates as $candidate) {
				if (count($approved) >= $pageSize) {
					$stopped = true;
					break;
				}

				if ($candidate['fileId'] <= 0) {
					// The diagnostic path of phase 1. There is no file behind
					// this id, so there is nothing to resolve: the text was
					// composed inside the container out of host name,
					// timestamp and the user id of the signed header and
					// carries no user content. The proxy accepts it under one
					// exact title and under no other.
					$consumed++;
					$approved[] = new ApprovedHit(
						0,
						$candidate['title'] ?? '',
						$candidate['snippet'] ?? '',
						'',
						// No node, so no date. The canary is a statement about
						// the container and not a file, and a timestamp out of
						// the answer is the one thing this field exists to keep
						// out.
						0,
					);
					continue;
				}

				if ($keptIds !== null && !isset($keptIds[$candidate['fileId']])) {
					// Decided, not skipped: the file lives on a storage this
					// user has no mount on, or outside the folder of the
					// dialog, so the recheck could only repeat the verdict at
					// a higher price.
					$consumed++;
					continue;
				}

				if ($rechecks >= $recheckBudget) {
					$stopped = true;
					break;
				}

				$rechecks++;
				$consumed++;
				// Both questions in one call, see readableFile() below. The
				// stricter of the two, readability, is asked right after the
				// type check (security audit L5), and that call is the whole
				// reason it happens before anything else: two lines later a
				// title and a path of that node would already have been read,
				// and one call later a snippet of its content would exist.
				//
				// With a folder the same question is asked on the folder node:
				// the same resolution with a narrower root path, so a file
				// outside the folder does not resolve and is dropped exactly
				// like a file this user cannot see. It also settles a file that
				// is visible under two paths, its own and a share inside the
				// folder: the folder resolves it inside the folder, where the
				// user folder might have answered with the other path. The path
				// shown stays relative to the user folder.
				//
				// A candidate on a mount whose storage is not available throws
				// out of the readability question (issue #36: a group folder
				// with a broken share, StorageNotAvailableException). For the
				// search that is a file this user cannot open right now, so it
				// drops out like one, and the other hits still come; before 1.6.0
				// the exception ended the whole search. Caught here and at the
				// two calls of similar() and NOT in readableFile() or
				// readableNode(): those two are shared with the content gateway
				// (GatewayController), the reader choice of the queue
				// (QueueService, SKIP_UNREADABLE) and the PathResolverService, and
				// a catch inside them would turn a passing storage fault into an
				// indexing verdict, a 404 at the gateway and a skipped reader in
				// the queue (plan 40-06, "Warum kein PHP-404"). No log line per
				// candidate: that would be a record of foreign file ids.
				try {
					$node = self::readableFile($scope ?? $userFolder, $candidate['fileId']);
				} catch (StorageNotAvailableException) {
					$node = null;
				}
				if ($node === null) {
					continue;
				}

				// Title, path, type and date come out of the confirmed node,
				// never out of the container answer; see hitOf() below.
				$hit = $this->hitOf($userFolder, $node, $candidate['fileId']);
				if ($hit === null) {
					continue;
				}

				$approved[] = $hit;
			}

			$decided += $consumed;

			if ($stopped) {
				$offset += $consumed;
				$exhausted = false;
				break;
			}

			$offset = $page['nextOffset'];
			$exhausted = !$page['hasMore'];
			if ($exhausted) {
				break;
			}
		}

		if ($approved === []) {
			// A run that collected nothing and was answered with nothing is the
			// one case in which the silence is worth reporting. With hits on
			// the table it is not: an incomplete list beats an error message
			// printed over hits the user can see.
			//
			// Three answers in one order, and the order is the statement. A
			// ceiling and a silence are statements about the run, the third is
			// a statement about its result, and a statement about the run is
			// the more pressing of the two: a run that stopped early never
			// decided about the rest, so telling the user that nothing was
			// left for them would claim more than this run knows.
			$failure = $ceilingReached
				? SearchOutcome::FAILURE_OFFSET_CEILING
				: ($silent
					? SearchOutcome::FAILURE_BACKEND_SILENT
					: ($decided > 0 ? SearchOutcome::FAILURE_ALL_CANDIDATES_REJECTED : null));

			return new SearchOutcome([], [], $offset, !$exhausted && !$ceilingReached, $degraded, $failure);
		}

		// Only now, and only for the survivors. If the budget is used up the
		// caller falls back to the path of the hit instead: a hit without an
		// excerpt beats no hit at all.
		$fileIds = [];
		foreach ($approved as $hit) {
			if ($hit->fileId > 0) {
				$fileIds[] = $hit->fileId;
			}
		}

		// E3 (plan 45-22): a file this user may only see under the watermark
		// of Nextcloud Office keeps its hit, with name and path, and gets no
		// excerpt, so its id is not even asked for. Only the answer of the
		// policy travels; backend/tests/test_php_static_gates.py (rule 8) holds
		// that this variable is written once, here, and nowhere else.
		$allowed = $this->snippetPolicy->allowed($user, $userFolder, $fileIds);

		$excerpts = $allowed !== []
			? $this->exApp->snippets(
				$uid,
				$term,
				$allowed,
				$titleOnly,
				// The same object as at the candidate call above, so that both
				// halves of one run speak about the same set of files.
				// ExAppService leaves the sort mode out of this body; the reason
				// stands over there, at the line that builds it.
				$filters,
				$this->secondsLeft($deadline),
				$caps->requestCeilingSeconds,
			)
			: [];

		return new SearchOutcome(
			$approved,
			$excerpts,
			$offset,
			!$exhausted && !$ceilingReached,
			$degraded,
			$ceilingReached ? SearchOutcome::FAILURE_OFFSET_CEILING : null,
		);
	}

	/**
	 * The neighbours of one document, as this user may see them (STR-01).
	 *
	 * In this class and not in a class of its own, for the reason the class
	 * comment gives: the permission chain lives here once, and a second home
	 * for it would be a second surface to keep in step.
	 *
	 * The order is the whole method. The source is rechecked first, before the
	 * container hears its number: without that, /similar would answer for any
	 * file id a user types into the address, and "which documents lie near file
	 * 4711" would tell them that 4711 exists and roughly what it is about
	 * (T-35-19). Unknown, foreign, deleted and unreadable sources are one state
	 * here, FAILURE_SOURCE_UNAVAILABLE, and the container is not asked for any
	 * of them. Only then are the neighbours asked for, and each one passes the
	 * same recheck as a search hit before anything of it is read (T-35-20). The
	 * container's answer is a proposal and nothing more; title, path, type and
	 * date come out of the confirmed node.
	 *
	 * Nothing about the neighbours that did not survive leaves this method, not
	 * even their number (T-35-22): see SimilarOutcome.
	 */
	public function similar(IUser $user, int $sourceId, SearchCaps $caps): SimilarOutcome {
		$deadline = ($this->clock)() + $caps->budgetSeconds * 1_000_000_000.0;
		$uid = $user->getUID();

		// D-11 exactly as in run(): across a protocol break no answer of the
		// container means what this side would read into it.
		$drift = $this->exApp->driftOnRecord();
		if ($drift !== null) {
			$this->logger->warning('Findling: the two halves report different versions, answering with no neighbours', [
				'companion' => $drift['companion'],
				'backend' => $drift['container'],
			]);

			return new SimilarOutcome(null, [], false, SimilarOutcome::FAILURE_VERSION_DRIFT);
		}

		try {
			$userFolder = $this->rootFolder->getUserFolder($uid);
		} catch (\Throwable $e) {
			// The same reasoning as in run(): without a home folder no
			// permission question can be asked, and the only safe answer to a
			// question that cannot be asked is nothing.
			$this->logger->warning('Findling: no home folder for this user, showing no neighbours', ['exception' => $e]);

			return new SimilarOutcome(null, [], false, SimilarOutcome::FAILURE_NO_HOME_FOLDER);
		}

		// The source first, through the one permission question of the
		// product. No log line here: a line per refused source would be a
		// record of which numbers somebody tried. A source on a storage that
		// is not available is a source this user cannot open right now, the
		// same answer as a refused one (issue #36, see search() for why the
		// catch sits at the call and not in readableFile()).
		try {
			$sourceNode = $sourceId > 0 ? self::readableFile($userFolder, $sourceId) : null;
		} catch (StorageNotAvailableException) {
			$sourceNode = null;
		}
		$source = $sourceNode === null ? null : $this->hitOf($userFolder, $sourceNode, $sourceId);
		if ($source === null) {
			return new SimilarOutcome(null, [], false, SimilarOutcome::FAILURE_SOURCE_UNAVAILABLE);
		}

		// The page waits for nobody, so its own per call ceiling applies, and
		// never more than the caps of the caller allow.
		$answer = $this->exApp->similarCandidates(
			$uid,
			$sourceId,
			self::SIMILAR_CANDIDATES,
			$this->secondsLeft($deadline),
			min($caps->requestCeilingSeconds, ExAppService::PAGE_REQUEST_TIMEOUT_SECONDS),
		);
		if ($answer === null) {
			return new SimilarOutcome($source, [], false, SimilarOutcome::FAILURE_BACKEND_SILENT);
		}

		$degraded = $answer['degraded'];
		if ($degraded) {
			$this->logger->debug('Findling: backend answered in a degraded state');
		}

		// The source is dropped here a second time, although ExAppService
		// already dropped it: this method must not depend on another class
		// having done its part when the consequence is the source shown as its
		// own neighbour.
		$candidates = [];
		foreach ($answer['candidates'] as $candidateId) {
			if ($candidateId > 0 && $candidateId !== $sourceId) {
				$candidates[] = ['fileId' => $candidateId];
			}
		}

		if ($candidates === []) {
			return new SimilarOutcome($source, [], $degraded, null);
		}

		// The cheap reduction of run(), as a speed-up and never as the
		// boundary: whatever it lets through is still decided by the recheck.
		$mounts = $this->mountsOfUser($user);
		$keptIds = $this->reduceIds($candidates, self::storageIdsOf($mounts ?? []));

		$hits = [];
		$rechecks = 0;
		foreach ($candidates as $candidate) {
			if (count($hits) >= self::SIMILAR_MAX_HITS || $rechecks >= $caps->recheckAbsolute || ($this->clock)() >= $deadline) {
				// What was confirmed so far is shown, and nothing is said about
				// what was not examined: a shorter list is an answer, a number
				// of unexamined neighbours would be a statement about them.
				break;
			}

			$candidateId = $candidate['fileId'];
			if ($keptIds !== null && !isset($keptIds[$candidateId])) {
				continue;
			}

			$rechecks++;
			// A neighbour on a storage that is not available drops out like a
			// neighbour this user cannot see (issue #36, see search()).
			try {
				$node = self::readableFile($userFolder, $candidateId);
			} catch (StorageNotAvailableException) {
				$node = null;
			}
			if ($node === null) {
				continue;
			}

			$hit = $this->hitOf($userFolder, $node, $candidateId);
			if ($hit !== null) {
				$hits[] = $hit;
			}
		}

		return new SimilarOutcome($source, $hits, $degraded, null);
	}

	/**
	 * The file behind an id, as this user may read it, or null.
	 *
	 * The two questions of the permission chain in one place, and the only
	 * place in php/lib that asks them. The resolution through the user's own
	 * folder answers "is it reachable for them", the readability question right
	 * behind it answers "may they read it", and on a Team Folder with advanced
	 * permissions the two differ: the ACL wrapper of groupfolders hands out a
	 * node that resolves perfectly well while the per folder rules take the
	 * read bit away.
	 *
	 * It is static and public since issue #14, and that is the fix of the
	 * issue rather than a convenience. The search boundary above was the only
	 * caller that asked both questions. The queue asked only the first one when
	 * it picked the user whose context the bytes are read in, and so did the
	 * content gateway when it served them; a Team Folder member who can reach a
	 * file and may not read it was therefore chosen as the reader, and the file
	 * ended as skipped(gone) although it was there all along. Every caller now
	 * asks here, so the question cannot be half asked a second time, and
	 * backend/tests/test_php_acl_boundary.py counts both calls in this one file
	 * and nowhere else.
	 *
	 * There is deliberately no answer to "reachable, but closed". The ACL
	 * wrapper of groupfolders does not only take the read bit away, it can hide
	 * the node entirely, and then the lookup answers exactly what it answers for
	 * a file that does not exist. A caller that read a reachable flag out of
	 * this method would call the hidden file deleted, which is the wrong
	 * sentence of issue #14 in a new place; the queue draws that line out of
	 * the mount cache instead, see QueueService::readerOf().
	 *
	 * The parameter is still called $userFolder, and since plan 32-02 it can
	 * be any folder in the tree of the user: the search asks it on the folder
	 * of the dialog when one narrows the run. The question is the same, only
	 * the root path it is asked under is narrower.
	 */
	public static function readableFile(Folder $userFolder, int $fileId): ?File {
		return self::readableNode($userFolder->getFirstNodeById($fileId));
	}

	/**
	 * The same readability question for a node the caller already holds.
	 *
	 * For a caller that resolved the node through the user's folder by path
	 * rather than by id: resolving it a second time by id only to ask the
	 * question would cost a second lookup for the node already in hand. The
	 * question itself stays here, in the one place that asks it, and
	 * backend/tests/test_php_acl_boundary.py still counts one call.
	 */
	public static function readableNode(?Node $node): ?File {
		if (!$node instanceof File) {
			return null;
		}

		return $node->isReadable() ? $node : null;
	}

	/**
	 * One confirmed node as a hit, or null when its name or path cannot be
	 * cleaned.
	 *
	 * Title, path, type and date come out of the confirmed node, never out of
	 * the container answer. A confused or compromised backend can otherwise put
	 * the name of a foreign file in front of the user. Shared by run() and
	 * similar() since plan 35-06, so that the two views cannot drift apart in
	 * what they read off a node.
	 *
	 * The date is read here and nowhere else, behind the type check and behind
	 * the readability question, so it is read off a node this user is allowed
	 * to open. The candidate of the container carries a modification date of
	 * its own, and it is a proposal from before the recheck; filterCandidates()
	 * drops it, and this method is what keeps that right. The node is also the
	 * more truthful of the two, because it is the file system now and the index
	 * is the file system when it was last read.
	 *
	 * The path stays relative to the user folder, whatever folder the node was
	 * resolved under.
	 */
	private function hitOf(Folder $userFolder, File $node, int $fileId): ?ApprovedHit {
		$title = PlainText::bounded($node->getName(), self::MAX_TITLE_LENGTH);
		$relative = ltrim((string)$userFolder->getRelativePath($node->getPath()), '/');
		$path = PlainText::bounded($relative, self::MAX_PATH_LENGTH);
		if ($title === null || $path === null) {
			return null;
		}

		return new ApprovedHit(
			$fileId,
			$title,
			$path,
			PlainText::bounded($node->getMimetype(), self::MAX_MIME_LENGTH) ?? '',
			(int)$node->getMTime(),
			$path === $relative,
		);
	}

	/**
	 * A run that never got as far as asking, with the reason why.
	 *
	 * The cursor travels back unchanged: a run that asked nothing has moved
	 * nothing, and a caller that retries later starts where it meant to start.
	 */
	private function nothing(int $cursor, string $failure): SearchOutcome {
		return new SearchOutcome([], [], max(0, $cursor), false, false, $failure);
	}

	/**
	 * The cheap reduction that runs before the first node is resolved.
	 *
	 * Two queries instead of one per candidate: the mounts of this user were
	 * fetched once for the whole run, and the cache entries of a whole page of
	 * candidates are fetched in a single call. Whatever lives on a storage this
	 * user has no mount on cannot be theirs, and is dropped before it can cost
	 * a resolution.
	 *
	 * This is a reduction and not a boundary, and the difference matters. It is
	 * an over-approximation: a storage can carry files of a mount this user
	 * does not have, and a team folder with per folder permissions is not
	 * resolved here at all. Everything it lets through is still decided by the
	 * recheck.
	 *
	 * Null and an empty array are two different answers. Null means the
	 * reduction cannot decide anything, so every candidate goes to the capped
	 * recheck; the caps and the recheck are both still in force, so falling
	 * back is safe. An array is a verdict per positive file id: present means
	 * "worth a recheck", absent means "cannot be this user's file".
	 *
	 * With a folder (plan 32-02) the storage check is replaced by the
	 * coordinates of scopeCoordinates(): an entry is kept when one coordinate
	 * has its storage and the raw path of the entry lies at or below the root
	 * of that coordinate, with a separator, so files/Projekte2 is not inside
	 * files/Projekte. Still a reduction and never a boundary: the coordinates
	 * live in the raw path space of oc_filecache (assumption A1, checked in
	 * plan 32-06 against a team folder and a share), and what they keep is
	 * decided by the recheck on the folder node. Should A1 fail somewhere, the
	 * folder loses hits, never gains foreign ones.
	 *
	 * @param list<array{fileId:int,title?:string,snippet?:string}> $candidates
	 * @param array<int,true> $storageIds
	 * @param list<array{int,string}>|null $coordinates storage id and raw root
	 *                                                  path of every place the
	 *                                                  folder covers, or null
	 *                                                  without a folder
	 * @return array<int,true>|null
	 */
	private function reduceIds(array $candidates, array $storageIds, ?array $coordinates = null): ?array {
		$fileIds = [];
		foreach ($candidates as $candidate) {
			if ($candidate['fileId'] > 0) {
				$fileIds[] = $candidate['fileId'];
			}
		}

		if ($fileIds === [] || ($coordinates === null && $storageIds === [])) {
			return null;
		}

		try {
			$entries = $this->fileAccess->getByFileIds($fileIds);
		} catch (\Throwable $e) {
			$this->logger->debug('Findling: bulk cache lookup failed, falling back to the capped recheck', ['exception' => $e]);
			return null;
		}

		$kept = [];
		foreach ($fileIds as $fileId) {
			$entry = $entries[$fileId] ?? null;
			if ($entry === null) {
				continue;
			}

			$inside = $coordinates === null
				? isset($storageIds[$entry->getStorageId()])
				: self::withinCoordinates($entry->getStorageId(), $entry->getPath(), $coordinates);
			if ($inside) {
				$kept[$fileId] = true;
			}
		}

		return $kept;
	}

	/**
	 * Whether one cache entry lies at or below one of the coordinates.
	 *
	 * An empty root is the root of a storage and covers all of it. Otherwise
	 * the path is the root itself or starts with the root and a separator,
	 * never with the root alone.
	 *
	 * @param list<array{int,string}> $coordinates
	 */
	private static function withinCoordinates(int $storageId, string $path, array $coordinates): bool {
		foreach ($coordinates as [$coordinateStorage, $root]) {
			if ($coordinateStorage !== $storageId) {
				continue;
			}

			if ($root === '' || $path === $root || str_starts_with($path, $root . '/')) {
				return true;
			}
		}

		return false;
	}

	/**
	 * The mounts of this user, fetched once per run, or null when the mount
	 * cache does not answer. Null skips the ordinary reduction and leaves a
	 * folder without coordinates; it never means that the user sees nothing.
	 *
	 * @return list<\OCP\Files\Config\ICachedMountInfo>|null
	 */
	private function mountsOfUser(IUser $user): ?array {
		try {
			return array_values($this->mountCache->getMountsForUser($user));
		} catch (\Throwable $e) {
			$this->logger->debug('Findling: mount list unavailable, skipping the cheap reduction', ['exception' => $e]);
			return null;
		}
	}

	/**
	 * The numeric storage ids of a mount list, keyed by id for the lookup in
	 * the reduction. An empty map means the reduction is skipped, not that the
	 * user sees nothing.
	 *
	 * @param list<\OCP\Files\Config\ICachedMountInfo> $mounts
	 * @return array<int,true>
	 */
	private static function storageIdsOf(array $mounts): array {
		$storageIds = [];
		foreach ($mounts as $mount) {
			$storageIds[$mount->getStorageId()] = true;
		}

		return $storageIds;
	}

	/**
	 * The folder of the dialog as a node in the tree of the asking user, or
	 * null for the search without a folder.
	 *
	 * Null for no folder, and null for every failure, and the two are the same
	 * answer on purpose (USRCH-03, T-32-06): a folder that does not exist, one
	 * this user may not open, a file instead of a folder and a path that leaves
	 * the user folder all give the hits of the search without the filter, so
	 * the answer says nothing about what exists elsewhere.
	 *
	 * Folder::get() resolves the path relative to the user folder, normalises
	 * it and refuses an invalid one with an exception. The prefix check behind
	 * it is the second wall against a traversal: should get() ever normalise a
	 * '..' instead of refusing it, a node outside the user folder is still no
	 * folder here. Even past both walls nothing foreign could be shown, because
	 * the recheck runs inside the tree this method hands back.
	 *
	 * No readability question here: the one question stays in readableFile()
	 * (test_php_acl_boundary.py), and a folder the user can resolve but not
	 * read yields no readable file below it anyway. Never a log line with the
	 * path, which is user content.
	 */
	private function scopeOf(Folder $userFolder, ?string $folder): ?Folder {
		if ($folder === null) {
			return null;
		}

		try {
			$node = $userFolder->get($folder);
		} catch (\Throwable) {
			$this->logger->debug('Findling: the narrowing of the dialog was ignored');
			return null;
		}

		if (!$node instanceof Folder || !str_starts_with($node->getPath(), $userFolder->getPath() . '/')) {
			$this->logger->debug('Findling: the narrowing of the dialog was ignored');
			return null;
		}

		return $node;
	}

	/**
	 * Every place a folder covers, as storage id and raw root path in the
	 * space of oc_filecache, or null when the folder cannot be placed.
	 *
	 * The first coordinate is the folder itself: its own cache entry names its
	 * storage and its raw path. Every mount whose mount point lies below the
	 * folder adds its storage and the internal path of its root, which is how
	 * a share or a team folder inside the folder is covered. Read from the
	 * mount list the run already holds, so the folder costs one cache lookup
	 * and no second mount query.
	 *
	 * @param list<\OCP\Files\Config\ICachedMountInfo> $mounts
	 * @return list<array{int,string}>|null
	 */
	private function scopeCoordinates(Folder $scope, array $mounts): ?array {
		try {
			$entry = $this->fileAccess->getByFileId($scope->getId());
		} catch (\Throwable) {
			// No exception in the context: its message could carry a path.
			$this->logger->debug('Findling: no coordinates for the narrowing, the recheck decides alone');
			return null;
		}

		if ($entry === null) {
			return null;
		}

		$coordinates = [[$entry->getStorageId(), $entry->getPath()]];
		$prefix = $scope->getPath() . '/';
		foreach ($mounts as $mount) {
			if (str_starts_with($mount->getMountPoint(), $prefix)) {
				$coordinates[] = [$mount->getStorageId(), $mount->getRootInternalPath()];
			}
		}

		return $coordinates;
	}

	/**
	 * What is left of the wall clock, in seconds. Negative once the deadline
	 * has passed, which the callee reads as "do not call at all".
	 */
	private function secondsLeft(int|float $deadline): float {
		return ((float)$deadline - ($this->clock)()) / 1_000_000_000.0;
	}
}
