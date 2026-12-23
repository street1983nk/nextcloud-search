<?php

declare(strict_types=1);

namespace OCA\Findling\BackgroundJobs;

use OCA\Findling\AppInfo\Application;
use OCA\Findling\Db\QueueMapper;
use OCA\Findling\Service\ExclusionService;
use OCA\Findling\Service\FileStateService;
use OCA\Findling\Service\QueueService;
use OCA\Findling\Service\StorageService;
use OCP\AppFramework\Utility\ITimeFactory;
use OCP\BackgroundJob\IJobList;
use OCP\BackgroundJob\QueuedJob;
use OCP\IAppConfig;
use OCP\IDBConnection;
use Psr\Log\LoggerInterface;

/**
 * Turns one folder operation into one work order per descendant, in bands.
 *
 * This job exists because of a single property of the Nextcloud event system: a
 * folder operation raises exactly one event for the folder node and none for its
 * children. A user who moves a folder with ten thousand documents into a Team
 * Folder produces one NodeRenamedEvent, and whoever queues only the node from
 * that event has 9999 files with the wrong permissions in the prefilter.
 *
 * The shape is the one StorageCrawlJob already proved: a band of entries, a wall
 * clock ceiling, a cursor in the job argument and a successor the job plans
 * itself. Being a QueuedJob it removes itself from the job list before it runs,
 * so the successor is the only entry that exists afterwards and a subtree can
 * never accumulate expansion jobs.
 *
 * Nothing here logs a path or a file name. Counters, the storage id, the
 * ancestor and the cursor are enough to follow an expansion, and a log line is
 * the one place where the content of a private instance leaves the permission
 * model.
 */
class SubtreeExpandJob extends QueuedJob {
	/**
	 * Entries per band. The API orders by file id, so a band is a well defined
	 * range and not a sample.
	 *
	 * A quarter of the crawl's band, and on purpose: this job runs after a user
	 * action rather than during a planned first index, so it shares its cron slot
	 * with whatever else that instance is doing at that moment. 250 rows are a
	 * few tens of milliseconds of inserts, small enough that the wall clock
	 * ceiling below is what ends a run and not the band.
	 */
	public const BATCH_SIZE = 250;

	/**
	 * Wall clock ceiling for a single run. Whichever of the two ceilings is
	 * reached first ends the run. A cron slot is shared with every other job of
	 * the instance, and an expansion that holds it for minutes is a denial of
	 * service against the rest of the server, not a fast prefilter.
	 */
	private const MAX_SECONDS = 30;

	/**
	 * Seconds until the next band of the same subtree. Small enough that a
	 * withdrawn share stops being a candidate quickly, large enough that the
	 * expansion does not monopolise consecutive cron runs.
	 */
	private const INTERVAL = 5;

	/**
	 * Writes per transaction. Same measurement as the crawl (perf audit H2): one
	 * commit per file made the commit the run's main cost on slow disks, and one
	 * transaction for the whole run would block the single writer of a SQLite
	 * instance for its entire length.
	 */
	private const TX_BAND = 250;

	/**
	 * The kinds a subtree operation can hand to its descendants.
	 *
	 * Three, and the list stays closed because the other two make no sense here.
	 * metadata would rewrite names that did not change, since the descendants of
	 * a renamed folder keep their own name and the path field of the index is
	 * read by nobody's query (plan 03-02); and ocr is never handed out by an
	 * event at all, it is what the container requeues a file as once it has
	 * looked into it.
	 *
	 * **Why content is in the list since plan 05-04.** Until then it was out,
	 * with the argument that a subtree of content jobs is a re-crawl and the
	 * thing that re-crawls is the ETag reconcile. That argument holds for the
	 * three folder operations it was written for, whose descendants keep their
	 * bytes and their place in the index. It does not hold for the fourth one: a
	 * folder that comes back out of the trash bin has descendants the container
	 * dropped out of the index and tombstoned when they were deleted, so the
	 * only thing that gets them back is a content job each. Without it a
	 * restored folder waits for the next reconcile cycle, measured up to a day
	 * on the default cadence, and IDX-04 promises otherwise.
	 *
	 * The caller side is where this stays narrow: the listener asks for content
	 * on the restore branch and nowhere else, so this kind never expands a
	 * subtree whose bytes nobody touched. Since plan 48-03 that has a second
	 * consequence: a band of kind content hands its descendants to
	 * enqueueRestoredFile, which lifts a waiting delete row of the same file to
	 * content, because a subtree of kind content IS a restore and a restore
	 * wins over the deletion it undoes (D-05).
	 *
	 * And since plan 48-03 a run of any kind first asks whether it is still
	 * wanted, because the job runs minutes after the operation that planned it
	 * and the folder may have moved the other way in between:
	 *
	 *   kind    | folder gone or trashed | alive, excluded today | alive
	 *   delete  | as before              | as before (clearing)  | dropped
	 *   content | dropped                | as before             | as before
	 *   acl     | as before, no lookup   | as before, no lookup  | as before, no lookup
	 *
	 * @var list<string>
	 */
	private const EXPANDABLE_KINDS = [
		QueueMapper::KIND_ACL,
		QueueMapper::KIND_DELETE,
		QueueMapper::KIND_CONTENT,
	];

	/**
	 * The three places a folder can sit when a run asks whether it is still
	 * wanted (plan 48-03): not there any more or in a trash bin, living on a
	 * mount of this app, or living and covered by an exclusion rule of today.
	 */
	private const FOLDER_GONE = 'gone';
	private const FOLDER_LIVES = 'lives';
	private const FOLDER_LIVES_EXCLUDED = 'lives-excluded';

	public function __construct(
		ITimeFactory $time,
		private IJobList $jobList,
		private StorageService $storageService,
		private ExclusionService $exclusionService,
		private QueueService $queueService,
		private FileStateService $fileStateService,
		private IAppConfig $appConfig,
		private IDBConnection $db,
		private LoggerInterface $logger,
	) {
		parent::__construct($time);
	}

	protected function run($argument): void {
		$storageId = (int)($argument['storage_id'] ?? 0);
		$rootId = (int)($argument['root_id'] ?? 0);
		$ancestorId = (int)($argument['ancestor_id'] ?? 0);
		$kind = (string)($argument['kind'] ?? '');
		$lastFileId = (int)($argument['last_file_id'] ?? 0);

		if ($storageId <= 0 || $ancestorId <= 0 || !in_array($kind, self::EXPANDABLE_KINDS, true)) {
			// A malformed argument would otherwise reschedule itself forever
			// against a subtree that does not exist, or fill the queue with a kind
			// no branch of the container can run. Dropping it with a warning is
			// the whole of T-03-404, and it is the same guard the crawl carries.
			$this->logger->warning('Findling: dropped a subtree job without a usable argument', [
				'storage_id' => $storageId,
				'ancestor_id' => $ancestorId,
			]);
			return;
		}

		if (!$this->runStillWanted($kind, $storageId, $ancestorId)) {
			// The folder moved the other way between the planning of this job
			// and its run: a restore brought back what the deletion was about to
			// expand, or a later deletion took away what the restore would have
			// lifted (plan 48-03, D-05). The run is dropped before any write and
			// plans no successor; whoever moved the folder planned the job that
			// is wanted now.
			$this->dropTheRun($storageId, $ancestorId, $kind);
			return;
		}

		$deadline = $this->time->getTime() + self::MAX_SECONDS;
		$seen = 0;
		$queued = 0;
		$band = 0;
		$bandIds = [];

		// The writes of a run go in transaction bands rather than one commit per
		// file, see TX_BAND. Nothing in the band throws for "already there", which
		// is what makes this safe on PostgreSQL: a caught constraint violation
		// inside an open transaction would abort the whole band over there.
		$this->db->beginTransaction();
		$inBand = true;
		try {
			// getFilesInMount asks getByAncestorInStorage, so the second argument
			// is an ancestor and not necessarily a mount root. Here it is the file
			// id of the folder the event was raised for, which is exactly the
			// subtree that has to be resolved. The type filter of that method
			// applies as well, and it is right for both kinds: a file that is
			// never indexed has no prefilter row to correct and no document to
			// drop.
			foreach ($this->storageService->getFilesInMount($storageId, $ancestorId, $lastFileId, self::BATCH_SIZE) as $entry) {
				// The deadline is asked before the entry is handled and not after,
				// so a run cannot overshoot its ceiling by one more write (bug
				// audit M4, found on the crawl).
				if ($this->time->getTime() >= $deadline) {
					break;
				}

				// The cursor moves for every entry that was looked at. This is the
				// PHP half of IDX-02 for this job: the progress lives in the job
				// argument and therefore in the Nextcloud database, so a crash in
				// the middle of a large subtree costs the current band and nothing
				// else.
				$lastFileId = max($lastFileId, $entry->getId());
				$seen++;

				// Size zero for the two kinds that move no bytes. Neither an acl
				// job nor a deletion reads the file, so neither may take a share
				// of the byte budget a claim spends; otherwise a subtree of large
				// documents would fill a whole batch with work that costs nothing.
				//
				// A content job is the opposite case and carries its real weight,
				// which the cache entry of this band already knows. A subtree of
				// restored files with a zero in that column would let one claim
				// take thirty two documents of any size at all, past the byte
				// ceiling the batch exists to keep, and the batch would run into
				// the lock timeout of its kind.
				//
				// Idempotent by the unique index on file_id, and never a
				// downgrade with one exception since plan 48-03: KIND_RANK in
				// QueueMapper keeps the more expensive kind when a row is already
				// waiting, so an expansion cannot throw away a pending content
				// job. The exception is the restore way below: a subtree of kind
				// content is a restored folder (see EXPANDABLE_KINDS), and
				// enqueueRestoredFile deliberately lifts a waiting delete row of
				// the same file to content, because the restore came after the
				// deletion and wins (D-05, same statement as in the listener).
				if ($kind === QueueMapper::KIND_CONTENT) {
					$this->queueService->enqueueRestoredFile(
						(int)$entry->getId(),
						$storageId,
						$rootId,
						max(0, (int)$entry->getSize()),
					);
				} else {
					$this->queueService->enqueueFile(
						(int)$entry->getId(),
						$storageId,
						$rootId,
						0,
						true,
						$kind,
					);
				}
				$queued++;
				$bandIds[] = (int)$entry->getId();

				if (++$band >= self::TX_BAND) {
					// The second look before a band becomes visible (plan 48-03,
					// T-48-12): two cron workers can interleave a deletion and a
					// restore of the same folder, and the band that lost must not
					// commit. Under READ COMMITTED, which the server sets on every
					// connection, this read sees what was committed since the
					// band began.
					if (!$this->runStillWanted($kind, $storageId, $ancestorId)) {
						$inBand = false;
						$this->db->rollBack();
						$this->dropTheRun($storageId, $ancestorId, $kind);
						return;
					}
					$this->forgetVerdictsOfABand($kind, $bandIds);
					$bandIds = [];
					$this->db->commit();
					$this->db->beginTransaction();
					$band = 0;
				}
			}
			// The same look once more before the closing band, so a run of one
			// band is judged exactly like a run of many.
			if (!$this->runStillWanted($kind, $storageId, $ancestorId)) {
				$inBand = false;
				$this->db->rollBack();
				$this->dropTheRun($storageId, $ancestorId, $kind);
				return;
			}
			$this->forgetVerdictsOfABand($kind, $bandIds);
			$this->db->commit();
			$inBand = false;
		} catch (\Throwable $e) {
			// Only while a band is open: the two drop branches above closed
			// theirs themselves, and a second rollBack here would throw over
			// the one that is being reported.
			if ($inBand) {
				$this->db->rollBack();
			}
			throw $e;
		}

		$this->appConfig->setValueInt(Application::APP_ID, SchedulerJob::LAST_JOB_RUN, $this->time->getTime());

		if ($seen === 0) {
			// Nothing behind the cursor any more, so this subtree is done and gets
			// no successor. This is the only way the chain terminates, exactly as
			// in the crawl.
			$this->logger->debug('Findling: finished expanding a subtree', [
				'storage_id' => $storageId,
				'ancestor_id' => $ancestorId,
				'kind' => $kind,
				'cursor' => $lastFileId,
			]);
			return;
		}

		$this->logger->debug('Findling: expanded a band of a subtree', [
			'storage_id' => $storageId,
			'ancestor_id' => $ancestorId,
			'kind' => $kind,
			'queued' => $queued,
			'cursor' => $lastFileId,
		]);

		$this->jobList->scheduleAfter(self::class, $this->time->getTime() + self::INTERVAL, [
			'storage_id' => $storageId,
			'root_id' => $rootId,
			'ancestor_id' => $ancestorId,
			'kind' => $kind,
			'last_file_id' => $lastFileId,
		]);
	}

	/**
	 * Where the ancestor folder of this subtree sits right now.
	 *
	 * Gone covers both shapes of not being there: the file cache holds no row
	 * for the id any more, and the row sits outside every mount of this app,
	 * which is the trash bin in all three of its forms (``files_trashbin`` of a
	 * home, the trash of the groupfolders root jail, ``trash`` on the own
	 * storage of a Team Folder) without this class keeping a list of trash
	 * prefixes. One path space and nothing else: the path of now comes from
	 * StorageService::pathOf, which deliberately has no cache because one cron
	 * process runs several jobs of the same folder in a row;
	 * ExclusionService::mountRelativePathInStorage puts it into the space of
	 * the rules, and ExclusionService::isExcluded judges it there (gate D in
	 * backend/tests/test_exclusion_path_space.py holds all three).
	 */
	private function whereTheFolderSits(int $storageId, int $ancestorId): string {
		$path = $this->storageService->pathOf($storageId, $ancestorId);
		if ($path === null) {
			return self::FOLDER_GONE;
		}

		$mountRelativePath = $this->exclusionService->mountRelativePathInStorage($storageId, $path);
		if ($mountRelativePath === null) {
			return self::FOLDER_GONE;
		}

		return $this->exclusionService->isExcluded($mountRelativePath)
			? self::FOLDER_LIVES_EXCLUDED
			: self::FOLDER_LIVES;
	}

	/**
	 * Is this run still wanted, given where its folder sits now?
	 *
	 * The table of plan 48-03, also in the docblock of EXPANDABLE_KINDS. A
	 * deletion is wanted unless the folder lives and no rule of today covers
	 * it, because then a restore won and the delete rows would swallow it; a
	 * living folder a rule covers is the clearing of an exclusion
	 * (ExclusionService::scheduleCleanup) and must keep clearing (T-48-11). A
	 * restore is wanted unless the folder is gone again, because then a later
	 * deletion won; excluded descendants are not this job's business, describe()
	 * turns them into delete orders as for every other row. An acl run corrects
	 * the prefilter of files that did not move, so where the folder sits has no
	 * bearing and it answers without the lookup.
	 *
	 * Arguments that 1.7.2 planned before an update carry the same fields, so
	 * they take these branches like a fresh one.
	 */
	private function runStillWanted(string $kind, int $storageId, int $ancestorId): bool {
		if ($kind === QueueMapper::KIND_ACL) {
			return true;
		}

		$place = $this->whereTheFolderSits($storageId, $ancestorId);
		if ($kind === QueueMapper::KIND_DELETE) {
			return $place !== self::FOLDER_LIVES;
		}

		return $place !== self::FOLDER_GONE;
	}

	/**
	 * One info line per dropped run: ids and the kind, never a path (T-48-14).
	 */
	private function dropTheRun(int $storageId, int $ancestorId, string $kind): void {
		$this->logger->info('Findling: dropped a subtree job whose folder moved the other way', [
			'storage_id' => $storageId,
			'ancestor_id' => $ancestorId,
			'kind' => $kind,
		]);
	}

	/**
	 * The verdict rows of a band that was just queued for deletion, gone with it.
	 *
	 * Only for kind delete, which is the clearing of a new prefix (plan 04-09)
	 * and a deleted folder; a folder restored from the trash bin comes back as
	 * content and is judged afresh. A file this clearing takes out of the index
	 * kept its verdict in findling_file_state until plan 33-04, so the tiles
	 * Skipped and Failed and the error list went on counting a file the rule had
	 * cleared (finding B2, PE-4, owner answer G4 of 13.10.2026: in both clearing
	 * paths, the prefixes as well). An acl or a content job leaves the verdicts
	 * alone: the file stays where it is, and its verdict still describes it.
	 * Inside the transaction of the band, so the delete rows and the forgotten
	 * verdicts are committed together.
	 *
	 * @param list<int> $fileIds
	 */
	private function forgetVerdictsOfABand(string $kind, array $fileIds): void {
		if ($kind !== QueueMapper::KIND_DELETE || $fileIds === []) {
			return;
		}

		$this->fileStateService->forgetVerdicts($fileIds);
	}
}
