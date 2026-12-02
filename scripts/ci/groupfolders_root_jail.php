<?php

declare(strict_types=1);

/*
 * Helper of the shared storage test of issue #64 (plan 47-04, PRUEF-07).
 *
 * WARNING: this rewrites rows of oc_group_folders. It is meant for a
 * throwaway test instance only (a CI runner or a local harness that is thrown
 * away afterwards) and is never called by the app itself. Do not run it
 * against an instance whose Team Folders hold real data.
 *
 * Why it exists. groupfolders 21 (Nextcloud 33), 22 (34) and 23 (35) create
 * every new Team Folder with the option separate-storage, so each folder gets
 * a storage of its own, and occ groupfolders:create has no switch against it.
 * The reporter of #64 has folders from an older groupfolders that live in the
 * root jail: all of them on the storage of the data directory, each below
 * __groupfolders/<id>, one storage with many mounts. Without that layout no
 * test shows the defect, and a green run proves nothing (pitfall P1).
 *
 * What it does, per folder id given on the command line:
 *   1. reads the row of oc_group_folders; a folder that is already in the root
 *      jail (options without separate-storage, or separate-storage false) is
 *      only reported, so a second run changes nothing;
 *   2. removes the three empty directories files, trash and versions that the
 *      separate storage layout created in <datadirectory>/__groupfolders/<id>,
 *      because the root jail maps exactly that directory and would otherwise
 *      show them as sub folders of the Team Folder (a directory that is not
 *      empty is left alone and named in the output);
 *   3. calls FolderStorageManager::initRootAndStorageForFolder($id, false, [])
 *      of groupfolders, which creates __groupfolders/<id> on the storage of the
 *      data directory and returns its storage id and root id;
 *   4. writes storage_id, root_id and options {"separate-storage":false} into
 *      oc_group_folders and reads the row back.
 *
 * The method has the same signature in groupfolders v21.0.15, v22.0.6 and
 * v23.0.2 (lib/Mount/FolderStorageManager.php of each tag, read on 2026-12-02):
 * initRootAndStorageForFolder(int $folderId, bool $separateStorage,
 * array $options): array{storage_id: int, root_id: int}. A version whose
 * signature differs ends this script with exit 1 and says so, rather than
 * being guessed at.
 *
 * Usage, from the root of the Nextcloud server (lib/base.php has to be there):
 *
 *     php <path>/groupfolders_root_jail.php <folder id> [<folder id> ...]
 *
 * Output: one line "folder=<id> storage=<storage id> root=<root id>" per
 * folder, numbers only. Exit 0 when every folder ends in the root jail, 1 on
 * any failure (with a line on stderr), 2 on a usage error.
 */

if (PHP_SAPI !== 'cli') {
	exit(2);
}

$ids = [];
foreach (array_slice($argv, 1) as $argument) {
	if (preg_match('/^[1-9][0-9]{0,9}$/', $argument) !== 1) {
		fwrite(STDERR, "usage: php groupfolders_root_jail.php <folder id> [<folder id> ...], ids are positive whole numbers\n");
		exit(2);
	}
	$ids[] = (int)$argument;
}
if ($ids === []) {
	fwrite(STDERR, "usage: php groupfolders_root_jail.php <folder id> [<folder id> ...]\n");
	exit(2);
}

$base = getcwd() . '/lib/base.php';
if (!is_file($base)) {
	fwrite(STDERR, "no lib/base.php in the working directory, run this from the root of the Nextcloud server\n");
	exit(1);
}
require_once $base;

$appManager = \OCP\Server::get(\OCP\App\IAppManager::class);
try {
	$appManager->loadApp('groupfolders');
} catch (\Throwable $e) {
	fwrite(STDERR, 'groupfolders could not be loaded: ' . get_class($e) . ': ' . $e->getMessage() . "\n");
	exit(1);
}

$managerClass = 'OCA\\GroupFolders\\Mount\\FolderStorageManager';
if (!class_exists($managerClass)) {
	fwrite(STDERR, "groupfolders is not installed or not enabled, there is no {$managerClass}\n");
	exit(1);
}
$version = $appManager->getAppVersion('groupfolders');

// The signature is checked, not assumed: three parameters int, bool, array.
$method = new \ReflectionMethod($managerClass, 'initRootAndStorageForFolder');
$types = array_map(
	static fn (\ReflectionParameter $parameter): string => (string)$parameter->getType(),
	$method->getParameters(),
);
if ($types !== ['int', 'bool', 'array']) {
	fwrite(STDERR, "groupfolders {$version}: initRootAndStorageForFolder takes (" . implode(', ', $types) . "), expected (int, bool, array); read the source of this version and extend the helper\n");
	exit(1);
}

$manager = \OCP\Server::get($managerClass);
$db = \OCP\Server::get(\OCP\IDBConnection::class);
$dataDirectory = \OCP\Server::get(\OCP\IConfig::class)->getSystemValueString('datadirectory', \OC::$SERVERROOT . '/data');

/**
 * @return array{storage_id:int, root_id:int, options:string}|null
 */
function folderRow(\OCP\IDBConnection $db, int $id): ?array {
	$query = $db->getQueryBuilder();
	$query->select('storage_id', 'root_id', 'options')
		->from('group_folders')
		->where($query->expr()->eq('folder_id', $query->createNamedParameter($id, \OCP\DB\QueryBuilder\IQueryBuilder::PARAM_INT)));
	$result = $query->executeQuery();
	$row = $result->fetch();
	$result->closeCursor();
	if (!is_array($row)) {
		return null;
	}
	return [
		'storage_id' => (int)$row['storage_id'],
		'root_id' => (int)$row['root_id'],
		'options' => is_string($row['options'] ?? null) ? $row['options'] : '',
	];
}

function isRootJail(string $options): bool {
	if ($options === '') {
		return true;
	}
	$decoded = json_decode($options, true);
	if (!is_array($decoded)) {
		return true;
	}
	return ($decoded['separate-storage'] ?? false) !== true;
}

foreach ($ids as $id) {
	try {
		$row = folderRow($db, $id);
		if ($row === null) {
			fwrite(STDERR, "folder {$id}: no row in oc_group_folders\n");
			exit(1);
		}

		if (!isRootJail($row['options'])) {
			// Step 2: only the three directories the separate layout made, and
			// only while they are empty.
			foreach (['files', 'trash', 'versions'] as $leftover) {
				$directory = $dataDirectory . '/__groupfolders/' . $id . '/' . $leftover;
				if (!is_dir($directory)) {
					continue;
				}
				$entries = scandir($directory);
				if ($entries !== false && count(array_diff($entries, ['.', '..'])) === 0) {
					rmdir($directory);
				} else {
					fwrite(STDERR, "folder {$id}: the directory {$leftover} of the separate layout is not empty and stays\n");
				}
			}
		}

		/** @var array{storage_id:int, root_id:int} $result */
		$result = $manager->initRootAndStorageForFolder($id, false, []);
		$storageId = (int)($result['storage_id'] ?? 0);
		$rootId = (int)($result['root_id'] ?? 0);
		if ($storageId <= 0 || $rootId <= 0) {
			fwrite(STDERR, "folder {$id}: groupfolders {$version} returned no storage id or root id\n");
			exit(1);
		}

		$update = $db->getQueryBuilder();
		$update->update('group_folders')
			->set('storage_id', $update->createNamedParameter($storageId, \OCP\DB\QueryBuilder\IQueryBuilder::PARAM_INT))
			->set('root_id', $update->createNamedParameter($rootId, \OCP\DB\QueryBuilder\IQueryBuilder::PARAM_INT))
			->set('options', $update->createNamedParameter(json_encode(['separate-storage' => false], JSON_THROW_ON_ERROR)))
			->where($update->expr()->eq('folder_id', $update->createNamedParameter($id, \OCP\DB\QueryBuilder\IQueryBuilder::PARAM_INT)));
		$update->executeStatement();

		$after = folderRow($db, $id);
		if ($after === null || $after['storage_id'] !== $storageId || $after['root_id'] !== $rootId || isRootJail($after['options']) !== true) {
			fwrite(STDERR, "folder {$id}: the row of oc_group_folders does not read back as written\n");
			exit(1);
		}
		echo "folder={$id} storage={$storageId} root={$rootId}\n";
	} catch (\Throwable $e) {
		// A throwaway instance: the message helps more than it can leak.
		fwrite(STDERR, "folder {$id}: groupfolders {$version}: " . get_class($e) . ': ' . $e->getMessage() . "\n");
		exit(1);
	}
}
