<?php

declare(strict_types=1);

namespace OCA\Findling\Service;

use OCP\AppFramework\Utility\ITimeFactory;
use OCP\DB\QueryBuilder\IQueryBuilder;
use OCP\IDBConnection;
use Psr\Log\LoggerInterface;

/**
 * The scan counters, and the only writer of findling_scan_stats.
 *
 * This class holds the denominator of the coverage figure. The numerator comes
 * from the container (indexed documents), the denominator from here: how many
 * files of this instance could be indexed at all. Both halves have to mean the
 * same set of files, which is why the counters are written by the crawl while
 * it walks the mount and never by a second pass with rules of its own. The
 * crawl sees every indexable file with its size and its mimetype before any
 * extraction happens, so it is the metadata scan; a scan job of its own would
 * be a second walk over the same file list, and the two would disagree.
 *
 * The table has two writers since quick task 260929-kii, and both are the same
 * job. The crawl fills a row once; after that, ScanRecountJob starts the crawl
 * in its counting mode (StorageCrawlJob, mode recount), which walks the same
 * query with the same single decision, queues nothing, and at the end replaces
 * the row of the mount with what it counted (replaceMount). Without it the
 * denominator stayed at the value of the first crawl for the life of the
 * instance, while the event listener kept indexing new files into the
 * numerator.
 *
 * Nothing in here holds a path, a file name or a mimetype. The table carries
 * numbers and a storage id, and the log lines of this class carry the same,
 * because this is a table an administration page renders straight into the DOM
 * (T-04-19).
 *
 * Idempotency, and why it is a reset rather than a cursor comparison. The crawl
 * runs over the same storage again after occ findling:index --restart, and a
 * plain += would double the estimate. Two clean options existed: (a) reset the
 * row when a storage starts from the beginning (last_file_id === 0) and add
 * during the run, or (b) treat cursor_file_id as the truth and only add for
 * entries above it. Option (a) is implemented here, because it lines up with
 * the termination condition the crawl already has: one place decides that a
 * mount starts over and one place decides that it is done. Option (b) would
 * need a per entry comparison inside the loop, which is a decision per file for
 * a counter that is written once per transaction band, and it would silently do
 * nothing at all after a cap change that makes previously skipped files
 * countable again. The recount follows the same idea from the other end: it
 * never adds to a row, it assigns one complete measurement to it, so no number
 * of recounts can double anything.
 *
 * One row per mount since 1.7.2 (issue #64, owner decisions E-47-04 and
 * E-47-10). Up to 1.7.1 the row was keyed by the storage alone, and Team
 * Folders in the root jail of groupfolders share one storage, ten mounts with
 * ten roots: every crawl chain of one folder that started at last_file_id 0
 * set the row of the whole storage back to zero, and every recount chain of
 * one folder overwrote it with the figures of that folder. The counters now
 * live in findling_scan_mounts, keyed by (storage_id, root_id), and every
 * writer names the root of its mount. The table of 1.0 to 1.7.1 stays as it
 * is and is never written again: it is what a downgrade to 1.7.1 reads and
 * writes, and it is the figure the page keeps showing for a storage until the
 * first count of every mount of that storage is through (see rowsOf()).
 */
final class ScanStatsService {
	/**
	 * The table of 1.0 to 1.7.1, one row per storage. Read only since 1.7.2:
	 * the figure of a storage until its first count per mount is through
	 * (E-47-10), the signal of Version001603Date20261108000000, and the table a
	 * downgrade to 1.7.1 goes on writing.
	 */
	public const TABLE_NAME = 'findling_scan_stats';

	/** The counters per mount since 1.7.2, keyed by (storage_id, root_id). */
	public const MOUNT_TABLE_NAME = 'findling_scan_mounts';

	/**
	 * The counter columns, in the order of the table, mapped onto the keys the
	 * page reads. The map exists so that totals() cannot answer with fewer keys
	 * than it promises: it is built from this list, not from the rows it found.
	 *
	 * @var array<string, string>
	 */
	private const COUNTERS = [
		'files_seen' => 'filesSeen',
		'bytes_seen' => 'bytesSeen',
		'ocr_candidates' => 'ocrCandidates',
		'pdf_seen' => 'pdfSeen',
		'over_cap' => 'overCap',
		'excluded' => 'excluded',
	];

	/**
	 * Counter of everything that was thrown away, for the log line below. The
	 * rejected value itself is never logged, the same rule FileStateService
	 * follows: an argument that arrived malformed is unvalidated input, and
	 * writing it into the log instead of the database would only move the leak.
	 */
	private int $rejected = 0;

	public function __construct(
		private IDBConnection $db,
		private ITimeFactory $timeFactory,
		private LoggerInterface $logger,
	) {
	}

	/**
	 * A mount starts over: every counter of its row back to zero and
	 * finished_at back to null. The rows of the other mounts of the same
	 * storage stay as they are (issue #64).
	 *
	 * Called by the crawl when it begins a mount at last_file_id === 0, which is
	 * a fresh installation or occ findling:index --restart. Without this call a
	 * second run would add its sightings on top of the first ones and the page
	 * would report roughly twice as many indexable files as the instance has
	 * (T-04-21).
	 */
	public function beginMount(int $storageId, int $rootId): void {
		if ($storageId <= 0 || $rootId <= 0) {
			$this->reject();
			return;
		}

		$now = $this->timeFactory->getDateTime('now', new \DateTimeZone('UTC'));

		for ($attempt = 0; $attempt < 2; $attempt++) {
			$update = $this->db->getQueryBuilder();
			$update->update(self::MOUNT_TABLE_NAME);
			foreach (array_keys(self::COUNTERS) as $column) {
				$update->set($column, $update->createNamedParameter(0, IQueryBuilder::PARAM_INT));
			}
			$update->set('cursor_file_id', $update->createNamedParameter(0, IQueryBuilder::PARAM_INT));
			$update->set('finished_at', $update->createNamedParameter(null, IQueryBuilder::PARAM_NULL));
			$update->set('updated_at', $update->createNamedParameter($now, IQueryBuilder::PARAM_DATE));
			self::whereMount($update, $storageId, $rootId);
			if ($update->executeStatement() >= 1) {
				return;
			}

			if ($this->insertFresh($storageId, $rootId, $now) > 0) {
				return;
			}
			// Zero rows twice means somebody inserted between the two
			// statements; the update of the next attempt wins over their value.
		}
	}

	/**
	 * The key of one mount on a statement: its storage and its root, the two
	 * values that identify a mount in oc_mounts (FileAccess::getDistinctMounts).
	 * Two calls and no chain, so the statement is the one the caller holds.
	 */
	private static function whereMount(IQueryBuilder $qb, int $storageId, int $rootId): void {
		$qb->where($qb->expr()->eq('storage_id', $qb->createNamedParameter($storageId, IQueryBuilder::PARAM_INT)));
		$qb->andWhere($qb->expr()->eq('root_id', $qb->createNamedParameter($rootId, IQueryBuilder::PARAM_INT)));
	}

	/**
	 * A zero row for a mount that has no row yet.
	 *
	 * insertIgnoreConflict rather than insert and catch, for the same reason the
	 * counter upsert uses it: beginMount runs from the crawl, which is inside
	 * an open transaction, and on PostgreSQL a caught constraint violation would
	 * abort that transaction rather than just this statement.
	 */
	private function insertFresh(int $storageId, int $rootId, \DateTimeInterface $now): int {
		return $this->db->insertIgnoreConflict(self::MOUNT_TABLE_NAME, array_merge(
			array_fill_keys(array_keys(self::COUNTERS), 0),
			[
				'storage_id' => $storageId,
				'root_id' => $rootId,
				'cursor_file_id' => 0,
				'updated_at' => $now->format('Y-m-d H:i:s'),
			],
		));
	}

	/**
	 * Add the counters of one transaction band of one mount.
	 *
	 * Called once per TX_BAND of the crawl and once more before the closing
	 * commit, never once per file: one update per file would be exactly the
	 * doubling of cost that the band exists to avoid (T-04-22).
	 *
	 * The addition happens in the database and not in PHP, so two crawl slices
	 * of the same mount cannot read the same value and write it back twice. The
	 * upsert follows FileStateService::record: update first, insert only when
	 * nothing was there, and insertIgnoreConflict rather than insert and catch,
	 * because this method runs inside the transaction band of the crawl and on
	 * PostgreSQL a caught constraint violation aborts that whole band (bug audit
	 * M7).
	 *
	 * cursor_file_id is assigned and not maximised. The caller passes the cursor
	 * of the slice it just walked, and that cursor only ever moves forward
	 * inside one mount; a GREATEST() here would buy nothing and is not spelled
	 * the same way on all three databases.
	 */
	public function add(
		int $storageId,
		int $rootId,
		int $filesSeen,
		int $bytesSeen,
		int $ocrCandidates,
		int $pdfSeen,
		int $overCap,
		int $excluded,
		int $cursorFileId,
	): void {
		if ($storageId <= 0 || $rootId <= 0) {
			$this->reject();
			return;
		}

		$deltas = [
			'files_seen' => max(0, $filesSeen),
			'bytes_seen' => max(0, $bytesSeen),
			'ocr_candidates' => max(0, $ocrCandidates),
			'pdf_seen' => max(0, $pdfSeen),
			'over_cap' => max(0, $overCap),
			'excluded' => max(0, $excluded),
		];
		$cursor = max(0, $cursorFileId);
		$now = $this->timeFactory->getDateTime('now', new \DateTimeZone('UTC'));

		for ($attempt = 0; $attempt < 2; $attempt++) {
			$update = $this->db->getQueryBuilder();
			$update->update(self::MOUNT_TABLE_NAME);
			foreach ($deltas as $column => $delta) {
				$update->set($column, $update->func()->add(
					$column,
					$update->createNamedParameter($delta, IQueryBuilder::PARAM_INT),
				));
			}
			$update->set('cursor_file_id', $update->createNamedParameter($cursor, IQueryBuilder::PARAM_INT));
			$update->set('updated_at', $update->createNamedParameter($now, IQueryBuilder::PARAM_DATE));
			self::whereMount($update, $storageId, $rootId);
			if ($update->executeStatement() >= 1) {
				return;
			}

			// No row yet, so the deltas are the whole truth about this mount so
			// far and the insert carries them as they are. After the update to
			// 1.7.2 this is also the chain of a mount that began under 1.7.1:
			// its row starts in the middle of the walk, and the recount the
			// migration asks for replaces it once the crawl is through.
			$inserted = $this->db->insertIgnoreConflict(self::MOUNT_TABLE_NAME, array_merge($deltas, [
				'storage_id' => $storageId,
				'root_id' => $rootId,
				'cursor_file_id' => $cursor,
				'updated_at' => $now->format('Y-m-d H:i:s'),
			]));
			if ($inserted > 0) {
				return;
			}
		}
	}

	/**
	 * This mount is through: finished_at gets a value.
	 *
	 * The only place a mount counts as complete, and the counterpart of the
	 * termination condition in StorageCrawlJob. Without this mark the page has
	 * to call its number provisional, which is the honest answer while a scan is
	 * still walking.
	 */
	public function finishMount(int $storageId, int $rootId, int $cursorFileId): void {
		if ($storageId <= 0 || $rootId <= 0) {
			$this->reject();
			return;
		}

		$now = $this->timeFactory->getDateTime('now', new \DateTimeZone('UTC'));

		for ($attempt = 0; $attempt < 2; $attempt++) {
			$update = $this->db->getQueryBuilder();
			$update->update(self::MOUNT_TABLE_NAME);
			$update->set('cursor_file_id', $update->createNamedParameter(max(0, $cursorFileId), IQueryBuilder::PARAM_INT));
			$update->set('finished_at', $update->createNamedParameter($now, IQueryBuilder::PARAM_DATE));
			$update->set('updated_at', $update->createNamedParameter($now, IQueryBuilder::PARAM_DATE));
			self::whereMount($update, $storageId, $rootId);
			if ($update->executeStatement() >= 1) {
				return;
			}

			// A mount that terminates without ever having been counted is an
			// empty mount. It still gets a row, because a listed mount missing
			// from this table keeps the figure of its storage provisional (and
			// on an updated instance at the figure of 1.7.1) forever.
			$inserted = $this->db->insertIgnoreConflict(self::MOUNT_TABLE_NAME, [
				'storage_id' => $storageId,
				'root_id' => $rootId,
				'cursor_file_id' => max(0, $cursorFileId),
				'finished_at' => $now->format('Y-m-d H:i:s'),
				'updated_at' => $now->format('Y-m-d H:i:s'),
			]);
			if ($inserted > 0) {
				return;
			}
		}
	}

	/**
	 * The counters of a mount that was counted through again, as absolute values.
	 *
	 * Called once at the end of a recount chain of StorageCrawlJob (mode
	 * recount), never during it. The recount is the same job with the same query
	 * and the same single decision as the crawl, it only carries its sums in the
	 * job argument instead of adding them band by band, and this method assigns
	 * them. Assignment and not addition is what makes a recount unable to count
	 * twice: however often it runs, the row afterwards holds one complete
	 * measurement of the mount and nothing on top of it. It touches the row of
	 * its own mount only, so the recount of one Team Folder no longer
	 * overwrites the figure of the nine others on the same storage (issue #64).
	 *
	 * The update only touches a row with a finished_at. A row without one belongs
	 * to a real crawl that is walking this mount right now, and that crawl adds
	 * band by band on top of the zeros beginMount gave it; overwriting it here
	 * would throw away the bands it has already added and double the ones still
	 * to come. When the update hits nothing, forMount() tells the two cases
	 * apart: a row exists (a crawl owns it, or the values were identical in the
	 * same second), so nothing happens; no row exists (a mount the one-off
	 * SchedulerJob never saw, a new user for instance, or every mount right
	 * after the update to 1.7.2), so the measurement goes in as a finished row
	 * of its own.
	 *
	 * @param array<string, int> $counters the six counter columns as keys; a
	 *                                     missing key is zero, a negative value
	 *                                     is clamped to zero
	 */
	public function replaceMount(int $storageId, int $rootId, array $counters, int $cursorFileId): void {
		if ($storageId <= 0 || $rootId <= 0) {
			$this->reject();
			return;
		}

		$values = [];
		foreach (array_keys(self::COUNTERS) as $column) {
			$values[$column] = max(0, (int)($counters[$column] ?? 0));
		}
		$cursor = max(0, $cursorFileId);
		$now = $this->timeFactory->getDateTime('now', new \DateTimeZone('UTC'));

		$update = $this->db->getQueryBuilder();
		$update->update(self::MOUNT_TABLE_NAME);
		foreach ($values as $column => $value) {
			$update->set($column, $update->createNamedParameter($value, IQueryBuilder::PARAM_INT));
		}
		$update->set('cursor_file_id', $update->createNamedParameter($cursor, IQueryBuilder::PARAM_INT));
		$update->set('finished_at', $update->createNamedParameter($now, IQueryBuilder::PARAM_DATE));
		$update->set('updated_at', $update->createNamedParameter($now, IQueryBuilder::PARAM_DATE));
		self::whereMount($update, $storageId, $rootId);
		$update->andWhere($update->expr()->isNotNull('finished_at'));
		if ($update->executeStatement() >= 1) {
			return;
		}

		if ($this->forMount($storageId, $rootId) !== null) {
			return;
		}

		$this->db->insertIgnoreConflict(self::MOUNT_TABLE_NAME, array_merge($values, [
			'storage_id' => $storageId,
			'root_id' => $rootId,
			'cursor_file_id' => $cursor,
			'finished_at' => $now->format('Y-m-d H:i:s'),
			'updated_at' => $now->format('Y-m-d H:i:s'),
		]));
	}

	/**
	 * Rows per IN band of totals(). Well under every placeholder limit of the
	 * three databases, and one band is one query, so a thousand home storages
	 * are two queries and not a thousand.
	 */
	private const TOTALS_BAND = 500;

	/**
	 * The sum of every counter over the mounted storages, plus how many of
	 * those mounts are through.
	 *
	 * Always all eight keys, zero for the ones nothing was written for yet. The
	 * shape follows FileStateService::counts(): a status answer that leaves an
	 * empty value out makes "nothing was counted" and "the counter is broken"
	 * indistinguishable, and this figure is the headline number of the page.
	 *
	 * The caller names the storages, and that is the fix of issue #25. Rows of
	 * storages that left the mount list stay in the table on purpose, with the
	 * reasoning at ScanRecountJob: the container keeps the documents of such a
	 * mount, so deleting the row would open the opposite gap for good. But a
	 * figure that keeps counting the sightings of mounts nobody crawls any more
	 * answered "7 per cent" on an instance whose coverage was complete, frozen
	 * rows of an old mount configuration padding the denominator forever. The
	 * list has to come from the same source the crawl walks
	 * (StorageService::getMounts), so the figure and the work mean the same set
	 * of mounts; a second composition here would drift the day a switch flips.
	 * An empty list is an honest answer of zeros, not a fallback to everything.
	 *
	 * mountsTotal is the number of rows among the named storages and
	 * mountsFinished the number of those with a finished_at. As long as the two
	 * differ the number is a lower bound, and the caller has to label it as
	 * provisional and name both figures. A storage whose figure comes from the
	 * rows per mount (see rowsOf()) counts with every listed mount, so a storage
	 * of ten Team Folders is ten mounts and not one row.
	 *
	 * $mountRoots names, per storage, the roots of its listed mounts, the
	 * answer of countingRoots() over the same getMounts() the storages came
	 * from (since 1.7.2, issue #64, E-47-10). Without it, and for a storage it
	 * does not name, the figure is the one of the table of 1.7.1 alone.
	 *
	 * Since plan 39-01 (Weg C, D-37-03) the answer carries a second set of the
	 * same eight keys under ``grouped``. $groups names storages that show one
	 * tree, a share mounted once per user (StorageService::countingKeyGroups),
	 * and in ``grouped`` each group counts once, through its representative:
	 * the member with the most files seen, on equal counts the one with a
	 * finished_at, then the smallest storage id (plan 41-02, D-41-10); a group
	 * where no member has a row yet is represented by its smallest storage id.
	 * Every other member is out of the sums and out of mountsTotal and
	 * mountsFinished, and ``leftOutStorageIds`` names those members, so that
	 * the container can say how much of its index belongs to them.
	 * ``groupsApplied`` counts the groups that left anything out. The eight
	 * keys on the top level stay the ungrouped figure, byte for byte the answer
	 * of 1.5: which of the two sets the page shows is decided by the caller,
	 * once the container has answered for the left out storages, and never
	 * here. Without groups ``grouped`` equals the top level.
	 *
	 * One query per band, which is one query fewer than the two sums of 1.5: the
	 * rows of the named storages are read and added up here, because the
	 * representative is a decision per row. The number of rows is the number of
	 * mounted storages, the size of the IN list the sums already had.
	 *
	 * @param list<int> $mountedStorageIds the storages the crawl walks today
	 * @param list<list<int>> $groups storages that show one tree, two or more each
	 * @param array<int, list<int>> $mountRoots the counting roots per storage, countingRoots()
	 * @return array{
	 *     filesSeen:int, bytesSeen:int, ocrCandidates:int, pdfSeen:int,
	 *     overCap:int, excluded:int, mountsTotal:int, mountsFinished:int,
	 *     grouped: array{
	 *         filesSeen:int, bytesSeen:int, ocrCandidates:int, pdfSeen:int,
	 *         overCap:int, excluded:int, mountsTotal:int, mountsFinished:int
	 *     },
	 *     leftOutStorageIds: list<int>, groupsApplied: int
	 * }
	 */
	public function totals(array $mountedStorageIds, array $groups = [], array $mountRoots = []): array {
		$ids = self::positiveIds($mountedStorageIds);
		$rows = $this->rowsOf($ids, $mountRoots);

		$leftOut = $this->leftOutMembers($ids, $rows, $groups);

		$totals = self::summed($rows, []);
		$totals['grouped'] = self::summed($rows, $leftOut['ids']);
		$totals['leftOutStorageIds'] = $leftOut['ids'];
		$totals['groupsApplied'] = $leftOut['groups'];

		return $totals;
	}

	/**
	 * The members of every group that are not its representative.
	 *
	 * Only members among the mounted storages take part, so a group whose other
	 * members left the mount list leaves nothing out.
	 *
	 * @param list<int> $mounted
	 * @param array<int, array<string, int|bool>> $rows
	 * @param list<list<int>> $groups
	 * @return array{ids: list<int>, groups: int}
	 */
	private function leftOutMembers(array $mounted, array $rows, array $groups): array {
		$isMounted = array_fill_keys($mounted, true);
		$leftOut = [];
		$applied = 0;

		foreach ($groups as $group) {
			if (!is_array($group)) {
				continue;
			}
			$members = [];
			foreach ($group as $member) {
				$member = (int)$member;
				if ($member > 0 && isset($isMounted[$member]) && !isset($leftOut[$member])) {
					$members[$member] = true;
				}
			}
			$members = array_keys($members);
			sort($members);
			if (count($members) < 2) {
				continue;
			}

			// The member that sees the most files represents the group (plan 41-02,
			// D-41-10). The largest mount sees the most of the share, and the
			// smallest finished one, the pick of 1.6.0, cut the denominator down
			// to its smallest mount: 178 551 instead of about 246 000 on the
			// instance of issue #25. Equal counts prefer a finished member, then
			// the smaller id, so the pick is the same on every poll: a
			// representative that changed between two polls would change the
			// leaveOut list and with it the cache key of the container's count.
			$representative = self::representative($members, $rows);

			foreach ($members as $member) {
				if ($member !== $representative) {
					$leftOut[$member] = true;
				}
			}
			$applied++;
		}

		$ids = array_keys($leftOut);
		sort($ids);

		return ['ids' => $ids, 'groups' => $applied];
	}

	/**
	 * The member that represents a group: the most files seen, on equal counts
	 * a finished one, then the smaller id; without a counted member the
	 * smallest id (plan 41-02, D-41-10). One rule for totals() and groupParts(),
	 * so the denominator of 1.6.2 and the per group part of 1.6.3 always name
	 * the same member.
	 *
	 * @param list<int> $members sorted, at least one
	 * @param array<int, array<string, int|bool>> $rows
	 */
	private static function representative(array $members, array $rows): int {
		$counted = array_values(array_filter($members, static fn (int $id): bool => isset($rows[$id])));
		usort($counted, static fn (int $a, int $b): int => [
			-(int)($rows[$a]['filesSeen'] ?? 0),
			($rows[$a]['finished'] ?? false) === true ? 0 : 1,
			$a,
		] <=> [
			-(int)($rows[$b]['filesSeen'] ?? 0),
			($rows[$b]['finished'] ?? false) === true ? 0 : 1,
			$b,
		]);

		return $counted[0] ?? $members[0];
	}

	/**
	 * The PHP part of the per document denominator, per share group and per
	 * single storage (plan 43-05, D-43-11).
	 *
	 * A group counts through its representative, the member of representative()
	 * above: files seen minus over the cap, excluded and refused by type of
	 * that member, never below nought. A single storage counts the same way on
	 * its own row. $groups are the groups the page sends to the container, in
	 * that order, each of mounted members only; a storage of $mountedStorageIds
	 * outside every group is a single storage, also without a row (nought).
	 * Without any leaveOut logic (W9): the container counts every member of a
	 * group, so nothing of the group leaves this part.
	 *
	 * $refusedPerStorage comes from FileStateService::countByReasonPerStorage()
	 * over the mounted storages (B1). ``refused`` sums what this method took
	 * off, the refused files of the representatives and of the single storages,
	 * for the "deliberately left out" line of the page.
	 *
	 * $mountRoots as in totals(): the same rows for both, so the denominator
	 * and its per group part never come from two different tables.
	 *
	 * @param list<int> $mountedStorageIds
	 * @param list<list<int>> $groups
	 * @param array<int, int> $refusedPerStorage
	 * @param array<int, list<int>> $mountRoots the counting roots per storage, countingRoots()
	 * @return array{groups: list<int>, singles: array<int, int>, refused: int, representatives: list<int>}
	 */
	public function groupParts(array $mountedStorageIds, array $groups, array $refusedPerStorage, array $mountRoots = []): array {
		$ids = self::positiveIds($mountedStorageIds);

		return self::partsOf($ids, $ids === [] ? [] : $this->rowsOf($ids, $mountRoots), $groups, $refusedPerStorage);
	}

	/**
	 * The arithmetic of groupParts() over rows already read. Public and static
	 * for the reason AdminViewService::coverageShare() is.
	 *
	 * @param list<int> $mounted
	 * @param array<int, array<string, int|bool>> $rows
	 * @param list<list<int>> $groups
	 * @param array<int, int> $refusedPerStorage
	 * @return array{groups: list<int>, singles: array<int, int>, refused: int, representatives: list<int>}
	 */
	public static function partsOf(array $mounted, array $rows, array $groups, array $refusedPerStorage): array {
		$isMounted = array_fill_keys($mounted, true);
		$inGroup = [];
		$parts = ['groups' => [], 'singles' => [], 'refused' => 0, 'representatives' => []];

		$indexable = static function (int $storageId) use ($rows, $refusedPerStorage, &$parts): int {
			$row = $rows[$storageId] ?? [];
			$refused = max(0, (int)($refusedPerStorage[$storageId] ?? 0));
			$parts['refused'] += $refused;

			return max(0, (int)($row['filesSeen'] ?? 0) - (int)($row['overCap'] ?? 0) - (int)($row['excluded'] ?? 0) - $refused);
		};

		foreach ($groups as $group) {
			$members = [];
			foreach ((array)$group as $member) {
				$member = (int)$member;
				if ($member > 0 && isset($isMounted[$member]) && !isset($inGroup[$member])) {
					$members[$member] = true;
				}
			}
			$members = array_keys($members);
			sort($members);
			foreach ($members as $member) {
				$inGroup[$member] = true;
			}
			if ($members === []) {
				$parts['groups'][] = 0;
				$parts['representatives'][] = 0;
				continue;
			}
			$representative = self::representative($members, $rows);
			$parts['representatives'][] = $representative;
			$parts['groups'][] = $indexable($representative);
		}

		foreach ($mounted as $storageId) {
			if (!isset($inGroup[$storageId])) {
				$parts['singles'][$storageId] = $indexable($storageId);
			}
		}

		return $parts;
	}

	/**
	 * Positive storage ids, each once, in the given order.
	 *
	 * @param array<mixed> $storageIds
	 * @return list<int>
	 */
	private static function positiveIds(array $storageIds): array {
		return array_values(array_unique(array_filter(
			array_map(intval(...), $storageIds),
			static fn (int $id): bool => $id > 0,
		)));
	}

	/**
	 * The counter rows of the named storages, by storage id: one row per
	 * storage, whichever table it comes from.
	 *
	 * The table of 1.7.1 is read as before, one query per band. For the
	 * storages $mountRoots names, the rows per mount are read as well, one
	 * query per band, and a storage takes its figure from them (the sum over
	 * its listed roots) when either
	 *
	 * - every listed root of the storage has a row with a finished_at: the
	 *   first count of the storage under 1.7.2 is through, or
	 * - the storage has no row in the table of 1.7.1: a fresh installation or
	 *   a storage that came after the update, where there is no older figure
	 *   to keep and the count under way is the honest lower bound.
	 *
	 * Otherwise the row of 1.7.1 stands (owner decision E-47-10): right after
	 * the update, and while the first count walks, the page shows the figure
	 * it showed before instead of a smaller one, and an instance without
	 * shared storages sees no step back at all. A storage without a row in
	 * either table has no row here, as before.
	 *
	 * Rows of roots that are not listed take no part, the rule of issue #25
	 * for a mount: a Team Folder that is gone keeps its row and counts nowhere,
	 * and an inner mount that countingRoots() left out is not counted a second
	 * time. A storage built from rows per mount carries ``mounts`` (its listed
	 * roots) and ``mountsDone`` (those with a finished_at) for summed(), and it
	 * counts as finished only when the two agree.
	 *
	 * @param list<int> $ids
	 * @param array<int, list<int>> $mountRoots
	 * @return array<int, array<string, int|bool>>
	 */
	private function rowsOf(array $ids, array $mountRoots = []): array {
		$rows = $this->legacyRowsOf($ids);

		$roots = [];
		foreach ($ids as $storageId) {
			$listed = self::positiveIds((array)($mountRoots[$storageId] ?? []));
			if ($listed !== []) {
				$roots[$storageId] = $listed;
			}
		}
		if ($roots === []) {
			return $rows;
		}

		$perMount = $this->mountRowsOf(array_keys($roots));
		foreach ($roots as $storageId => $listed) {
			$present = array_intersect_key($perMount[$storageId] ?? [], array_flip($listed));
			if ($present === []) {
				continue;
			}
			$done = count(array_filter($present, static fn (array $row): bool => ($row['finished'] ?? false) === true));
			$complete = $done === count($listed);
			if (!$complete && isset($rows[$storageId])) {
				// E-47-10: the first count of this storage is not through yet.
				continue;
			}

			$row = array_fill_keys(array_values(self::COUNTERS), 0);
			foreach ($present as $mount) {
				foreach (self::COUNTERS as $key) {
					$row[$key] += (int)($mount[$key] ?? 0);
				}
			}
			$row['finished'] = $complete;
			$row['mounts'] = count($listed);
			$row['mountsDone'] = $done;
			$rows[$storageId] = $row;
		}

		return $rows;
	}

	/**
	 * The rows of the table of 1.7.1 for the named storages, by storage id,
	 * one query per band.
	 *
	 * @param list<int> $ids
	 * @return array<int, array<string, int|bool>>
	 */
	private function legacyRowsOf(array $ids): array {
		$rows = [];
		foreach (array_chunk($ids, self::TOTALS_BAND) as $band) {
			foreach ($this->bandRows(self::TABLE_NAME, $band, false) as $row) {
				$storageId = (int)($row['storage_id'] ?? 0);
				if ($storageId > 0) {
					$rows[$storageId] = self::counted($row);
				}
			}
		}

		return $rows;
	}

	/**
	 * The rows per mount of the named storages, by storage id and root id,
	 * one query per band.
	 *
	 * @param list<int> $ids
	 * @return array<int, array<int, array<string, int|bool>>>
	 */
	private function mountRowsOf(array $ids): array {
		$rows = [];
		foreach (array_chunk($ids, self::TOTALS_BAND) as $band) {
			foreach ($this->bandRows(self::MOUNT_TABLE_NAME, $band, true) as $row) {
				$storageId = (int)($row['storage_id'] ?? 0);
				$rootId = (int)($row['root_id'] ?? 0);
				if ($storageId > 0 && $rootId > 0) {
					$rows[$storageId][$rootId] = self::counted($row);
				}
			}
		}

		return $rows;
	}

	/**
	 * The raw rows of one table for one band of storages.
	 *
	 * @param list<int> $band
	 * @return list<array<string, mixed>>
	 */
	private function bandRows(string $table, array $band, bool $withRoot): array {
		$qb = $this->db->getQueryBuilder();
		$columns = $withRoot ? ['storage_id', 'root_id'] : ['storage_id'];
		$qb->select(...array_merge($columns, ['finished_at'], array_keys(self::COUNTERS)))
			->from($table)
			->where($qb->expr()->in(
				'storage_id',
				$qb->createNamedParameter($band, IQueryBuilder::PARAM_INT_ARRAY),
			));

		$rows = [];
		$result = $qb->executeQuery();
		try {
			// is_array() and not !== false: a cursor that answers anything but
			// a row ends the loop instead of spinning on it.
			while (is_array($row = $result->fetch())) {
				$rows[] = $row;
			}
		} finally {
			$result->closeCursor();
		}

		return $rows;
	}

	/**
	 * The counters of one raw row under the keys of the page, plus finished.
	 *
	 * @param array<string, mixed> $row
	 * @return array<string, int|bool>
	 */
	private static function counted(array $row): array {
		$counted = ['finished' => ($row['finished_at'] ?? null) !== null];
		foreach (self::COUNTERS as $column => $key) {
			$counted[$key] = (int)($row[$column] ?? 0);
		}

		return $counted;
	}

	/**
	 * The eight keys of totals() over the rows, without the named storages.
	 *
	 * Always all eight keys, zero where nothing was counted. A row of the table
	 * of 1.7.1 is one mount; a row built from the rows per mount brings its
	 * own count of listed and finished mounts (rowsOf()).
	 *
	 * @param array<int, array<string, int|bool>> $rows
	 * @param list<int> $without
	 * @return array{
	 *     filesSeen:int, bytesSeen:int, ocrCandidates:int, pdfSeen:int,
	 *     overCap:int, excluded:int, mountsTotal:int, mountsFinished:int
	 * }
	 */
	private static function summed(array $rows, array $without): array {
		$skip = array_fill_keys($without, true);
		$totals = array_fill_keys(array_values(self::COUNTERS), 0);
		$totals['mountsTotal'] = 0;
		$totals['mountsFinished'] = 0;

		foreach ($rows as $storageId => $row) {
			if (isset($skip[$storageId])) {
				continue;
			}
			$finished = ($row['finished'] ?? false) === true;
			$totals['mountsTotal'] += (int)($row['mounts'] ?? 1);
			$totals['mountsFinished'] += (int)($row['mountsDone'] ?? ($finished ? 1 : 0));
			foreach (self::COUNTERS as $key) {
				$totals[$key] += (int)($row[$key] ?? 0);
			}
		}

		return $totals;
	}

	/**
	 * The counters of one mount, or null when this mount has never been walked.
	 *
	 * Null and not a row of zeros, because the two mean different things here:
	 * a mount with zeros was walked and holds no document, a mount without a row
	 * has not been reached yet. The recount needs that distinction (a row
	 * without a finished_at belongs to a crawl under way), and totals() above
	 * is the place that answers with zeros.
	 *
	 * @return array{
	 *     storageId:int, rootId:int, filesSeen:int, bytesSeen:int,
	 *     ocrCandidates:int, pdfSeen:int, overCap:int, excluded:int,
	 *     cursorFileId:int, finished:bool
	 * }|null
	 */
	public function forMount(int $storageId, int $rootId): ?array {
		if ($storageId <= 0 || $rootId <= 0) {
			$this->reject();
			return null;
		}

		$qb = $this->db->getQueryBuilder();
		$qb->select('*')->from(self::MOUNT_TABLE_NAME);
		self::whereMount($qb, $storageId, $rootId);
		$qb->setMaxResults(1);

		$result = $qb->executeQuery();
		$row = $result->fetch();
		$result->closeCursor();

		if (!is_array($row)) {
			return null;
		}

		$mount = [
			'storageId' => (int)($row['storage_id'] ?? 0),
			'rootId' => (int)($row['root_id'] ?? 0),
		];
		foreach (self::COUNTERS as $column => $key) {
			$mount[$key] = (int)($row[$column] ?? 0);
		}
		$mount['cursorFileId'] = (int)($row['cursor_file_id'] ?? 0);
		$mount['finished'] = ($row['finished_at'] ?? null) !== null;

		return $mount;
	}

	/**
	 * The roots that count, per storage, out of the mount list.
	 *
	 * $mounts is StorageService::getMounts(), the list the crawl walks. Every
	 * pair (storage, root) is taken once; FileAccess::getDistinctMounts is
	 * distinct over root, storage and provider (nextcloud/server stable35,
	 * lib/private/Files/Cache/FileAccess.php:200-258), so the same pair can
	 * arrive twice from two providers.
	 *
	 * Overlapping mounts (threat T-47-07). Nothing in that query keeps two
	 * mounts of one storage from containing each other: an admin mount of the
	 * type "Local" on the data directory has the storage id of the root jail of
	 * groupfolders, and its root contains every Team Folder in that jail. The
	 * crawl of the outer mount walks the files of the inner ones as well
	 * (StorageService::getFilesInMount pages the subtree of the overridden
	 * root), so an inner root is left out here and its files count once,
	 * through the outer one. A root is inside another when the path of the
	 * other is the storage root (empty) or a path prefix of it followed by a
	 * slash; equal paths keep the smaller root id. A root whose path is unknown
	 * ($rootPath answers null) is kept and never takes another away: without a
	 * path there is no proof of an overlap, and leaving a mount out would hide
	 * its files from the figure for good.
	 *
	 * $rootPath is asked only for storages with two or more roots, with the
	 * overridden root (the node the crawl walks), so a home storage, one root
	 * each, costs nothing.
	 *
	 * @param iterable<array{storage_id: int, root_id: int, overridden_root: int}> $mounts
	 * @param \Closure(int, int): ?string $rootPath the internal path of a root, null when unknown
	 * @return array<int, list<int>>
	 */
	public static function countingRoots(iterable $mounts, \Closure $rootPath): array {
		$byStorage = [];
		foreach ($mounts as $mount) {
			$storageId = (int)$mount['storage_id'];
			$rootId = (int)$mount['root_id'];
			if ($storageId <= 0 || $rootId <= 0) {
				continue;
			}
			$byStorage[$storageId][$rootId] ??= (int)$mount['overridden_root'];
		}

		$counting = [];
		foreach ($byStorage as $storageId => $roots) {
			ksort($roots);
			if (count($roots) < 2) {
				$counting[$storageId] = array_keys($roots);
				continue;
			}

			$paths = [];
			foreach ($roots as $rootId => $overriddenRoot) {
				$paths[$rootId] = $rootPath($storageId, $overriddenRoot > 0 ? $overriddenRoot : $rootId);
			}
			$kept = [];
			foreach (array_keys($roots) as $rootId) {
				if (!self::insideAnother($rootId, $paths)) {
					$kept[] = $rootId;
				}
			}
			$counting[$storageId] = $kept;
		}

		return $counting;
	}

	/**
	 * Whether the path of one root lies inside the path of another root of the
	 * same storage.
	 *
	 * @param array<int, ?string> $paths
	 */
	private static function insideAnother(int $rootId, array $paths): bool {
		$path = $paths[$rootId] ?? null;
		if (!is_string($path)) {
			return false;
		}

		foreach ($paths as $otherId => $other) {
			if ($otherId === $rootId || !is_string($other)) {
				continue;
			}
			if ($other === $path) {
				if ($otherId < $rootId) {
					return true;
				}
				continue;
			}
			if ($other === '' || str_starts_with($path, $other . '/')) {
				return true;
			}
		}

		return false;
	}

	private function reject(): void {
		$this->rejected++;
		$this->logger->warning(
			'Findling: rejected a scan counter without a usable mount',
			['rejected' => $this->rejected],
		);
	}
}
