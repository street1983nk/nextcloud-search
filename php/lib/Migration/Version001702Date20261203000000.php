<?php

declare(strict_types=1);

namespace OCA\Findling\Migration;

use Closure;
use OCP\AppFramework\Utility\ITimeFactory;
use OCP\DB\ISchemaWrapper;
use OCP\DB\Types;
use OCP\IAppConfig;
use OCP\Migration\IOutput;
use OCP\Migration\SimpleMigrationStep;

/**
 * The patch step to 1.7.2: the scan counters per mount (issue #64, owner
 * decisions E-47-04 and E-47-10).
 *
 * Why. findling_scan_stats holds one row per storage, and Team Folders in the
 * root jail of groupfolders share one storage: ten folders, ten mounts with
 * ten roots, one storage id. Every crawl chain of one folder that started at
 * last_file_id 0 set the row of the whole storage back to zero, and every
 * recount chain of one folder overwrote it with the figures of that folder, so
 * the denominator of the coverage figure on such an instance was the count of
 * whichever folder came last. The counters now live in findling_scan_mounts,
 * keyed by (storage_id, root_id), the two values that identify a mount in
 * oc_mounts.
 *
 * Why a new table and not a second column in the key of the old one. Changing
 * a primary key is a drop and a create of the key on SQLite, MariaDB/MySQL and
 * PostgreSQL, each in its own way under Doctrine, and the old table is the one
 * a downgrade to 1.7.1 reads and writes with the key it knows. So this step
 * only adds: the old table and its rows stay exactly as 1.7.1 left them.
 * ScanStatsService keeps showing the old row of a storage until every listed
 * mount of that storage has a finished row in the new table (E-47-10), so an
 * instance without shared storages sees no step back after the update; the
 * migration of 1.6.3 still finds its signal in the old table.
 *
 * Why the recount mark. The new table is empty after the update, and nothing
 * would fill it before the next crawl or the next due recount. So this step
 * sets the mark SettingsService::markScanStale() sets for a file operation,
 * only on the change from zero to a time, and forgets when the last recount
 * round started, the pattern of Version001500Date20261012000000: the next run
 * of ScanRecountJob starts a recount chain per mount, and each chain puts its
 * measurement in as a finished row of its own (ScanStatsService::replaceMount
 * on a mount without a row). Nobody has to do anything. A crawl that is still
 * walking keeps the recount waiting, as before, and the old figure stands until
 * the round is through.
 *
 * This file names no class of the app, on purpose (issue #51). An update runs
 * in the process that already loaded the classes of the OLD version, and the
 * autoloader never loads a class twice: ScanStatsService::MOUNT_TABLE_NAME does
 * not exist in 1.7.1. So the app id, the keys and the table stand here as
 * literals, and Version001702Date20261203000000Test holds each of them against
 * the constant it mirrors. MigrationSelfContainedTest keeps every later
 * migration to the same rule.
 *
 * Every column is a number or a timestamp, as in findling_scan_stats: there is
 * no path, no file name and no mimetype in this table (T-04-19). No foreign
 * key, for the reason given in Version001000Date20260903000000: a mount
 * disappears in normal operation.
 *
 * Nothing is asked of the container here, for the reason given in
 * Version001400Date20261006000000: a migration runs inside occ upgrade, in
 * maintenance mode, possibly while AppAPI restarts the container.
 *
 * The class name and the file name have to be identical to the character.
 * Nextcloud loads migrations by file name and instantiates the class of the
 * same name; a mismatch means the migration is silently never executed, with no
 * error anywhere.
 */
class Version001702Date20261203000000 extends SimpleMigrationStep {
	/** Application::APP_ID, as a literal (see the class comment). */
	public const APP_ID = 'findling';

	/** ScanStatsService::MOUNT_TABLE_NAME, as a literal. */
	public const MOUNT_TABLE = 'findling_scan_mounts';

	/** SettingsService::KEY_SCAN_STALE_SINCE, as a literal. */
	public const STALE_KEY = 'scan_stale_since';

	/** SettingsService::KEY_SCAN_RECOUNTED_AT, as a literal. */
	public const RECOUNTED_AT_KEY = 'scan_recounted_at';

	public function __construct(
		private IAppConfig $appConfig,
		private ITimeFactory $timeFactory,
	) {
	}

	/**
	 * The new table, guarded by hasTable() so a second run is a no-op: Nextcloud
	 * can replay a migration after a failed upgrade, and one that throws on the
	 * second run turns a recoverable upgrade into a broken instance. The old
	 * table is not touched, not even looked at.
	 */
	public function changeSchema(IOutput $output, Closure $schemaClosure, array $options): ?ISchemaWrapper {
		/** @var ISchemaWrapper $schema */
		$schema = $schemaClosure();

		if ($schema->hasTable(self::MOUNT_TABLE)) {
			return null;
		}

		$table = $schema->createTable(self::MOUNT_TABLE);

		// The Nextcloud storage id and the root of the mount, the pair that
		// identifies a mount in oc_mounts. As the primary key it makes the
		// counter upsert idempotent without a select in front of it, and its
		// leading column serves the IN bands of totals() by storage.
		$table->addColumn('storage_id', Types::BIGINT, ['notnull' => true, 'length' => 64]);
		$table->addColumn('root_id', Types::BIGINT, ['notnull' => true, 'length' => 64]);

		// The six counters, the cursor mirror and the two timestamps, the same
		// columns with the same meaning as in findling_scan_stats
		// (Version001000Date20260903000000 explains each of them).
		$table->addColumn('files_seen', Types::BIGINT, ['notnull' => true, 'default' => 0]);
		$table->addColumn('bytes_seen', Types::BIGINT, ['notnull' => true, 'default' => 0]);
		$table->addColumn('ocr_candidates', Types::BIGINT, ['notnull' => true, 'default' => 0]);
		$table->addColumn('pdf_seen', Types::BIGINT, ['notnull' => true, 'default' => 0]);
		$table->addColumn('over_cap', Types::BIGINT, ['notnull' => true, 'default' => 0]);
		$table->addColumn('excluded', Types::BIGINT, ['notnull' => true, 'default' => 0]);
		$table->addColumn('cursor_file_id', Types::BIGINT, ['notnull' => true, 'default' => 0]);
		// Nullable, and the null is the message: this mount is a lower bound.
		$table->addColumn('finished_at', Types::DATETIME, ['notnull' => false]);
		$table->addColumn('updated_at', Types::DATETIME, ['notnull' => true]);

		// Fourteen characters, under the limit of thirty Nextcloud enforces,
		// with the prefix of every index of this app.
		$table->setPrimaryKey(['storage_id', 'root_id'], 'findling_sm_id');

		$output->info('created the scan counters per mount');

		return $schema;
	}

	/**
	 * After the schema: the recount mark, so the new table fills without a
	 * hand on it. Guarded the way Version001500Date20261012000000 is: the mark
	 * is written only on the change from zero to a time, and forgetting a key
	 * that is gone is a no-op; at worst a replay costs one more recount round.
	 */
	public function postSchemaChange(IOutput $output, Closure $schemaClosure, array $options): void {
		if ($this->appConfig->getValueInt(self::APP_ID, self::STALE_KEY, 0) === 0) {
			$this->appConfig->setValueInt(self::APP_ID, self::STALE_KEY, max(1, $this->timeFactory->getTime()));
		}
		$this->appConfig->deleteKey(self::APP_ID, self::RECOUNTED_AT_KEY);
		$output->info('marked the coverage denominator for a recount per mount, it starts in the next run');
	}
}
