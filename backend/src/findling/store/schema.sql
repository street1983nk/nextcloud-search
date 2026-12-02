-- The operating state of Findling: $APP_PERSISTENT_STORAGE/state.db
--
-- This file is an artifact on purpose and not a string inside repo.py. A schema
-- gets read, diffed and quoted in bug reports; a string literal gets none of
-- that. Every statement is IF NOT EXISTS, so applying it to an existing database
-- is a no-op and open_store can run it on every start.
--
-- The connection pragmas that belong to this database live in repo.py and not
-- here, for two reasons. They are per connection settings (query_only differs
-- between the writer and the reader), and journal_mode returns a value that has
-- to be evaluated: WAL needs shared memory, some file systems silently fall back
-- to DELETE, and a script that throws its result away could not notice.
--
-- What is deliberately absent: a work queue. Nextcloud owns the list of what is
-- still to do, and the crawl cursor lives in the argument of the next background
-- job. An open state here would be a second place that claims to know the
-- backlog, and the two would drift apart on the first hard kill.

-- The version marks. Every one of them can invalidate the Tantivy index on its
-- own: schema_version, index_version, analyzer_version, wordlist_hash,
-- tantivy_version, plus instance_id and created_at for provenance. Their names
-- are open on purpose, because phase 6 adds an embedding version and must not
-- need a migration to do so.
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- One row per file that has been judged. A file that is still to be processed
-- has no row here at all, which is why there is no fourth, open state: absence means
-- "not judged yet", and the queue that holds it lives in Nextcloud.
--
-- etag, ocr_used and deleted_at stay empty in phase 2. They exist now so that
-- phase 3 (events, ETag reconcile, deletions, OCR) does not have to migrate a
-- table that by then holds a hundred thousand rows on somebody's box.
--
-- reason is a code from the closed list in repo.py, never free text: these
-- values reach an admin page in phase 4, and a free field is the shortest path
-- to a file name in a place where no file name may appear.
CREATE TABLE IF NOT EXISTS files (
    file_id       INTEGER PRIMARY KEY,          -- the Nextcloud fileid, not a local one
    storage_id    INTEGER NOT NULL,
    root_id       INTEGER NOT NULL,
    path          TEXT    NOT NULL,
    title         TEXT,
    mime          TEXT    NOT NULL,
    size          INTEGER NOT NULL,
    mtime         INTEGER NOT NULL,
    etag          TEXT,                         -- phase 3 fills it
    content_hash  TEXT,                         -- lets an unchanged file skip the whole pipeline
    text_chars    INTEGER NOT NULL DEFAULT 0,
    state         TEXT    NOT NULL,             -- indexed | skipped | failed
    reason        TEXT,                         -- reason code, never a file name
    attempts      INTEGER NOT NULL DEFAULT 0,   -- the basis for giving up after three tries
    ocr_used      INTEGER NOT NULL DEFAULT 0,   -- phase 3, created now
    indexed_at    INTEGER,
    index_version INTEGER NOT NULL DEFAULT 0,
    deleted_at    INTEGER,                      -- tombstone, written by Store.tombstone
    doc_key       TEXT                          -- sha256 hex of the internal path, '' = none known (43-16)
);

-- files_state carries the status page: three counters over a hundred thousand
-- rows. files_storage carries the per mount view and the reset of one storage.
CREATE INDEX IF NOT EXISTS files_state   ON files (state);
CREATE INDEX IF NOT EXISTS files_storage ON files (storage_id);

-- files_indexed_at carries the throughput of the admin page. That number is a
-- window over indexed_at ("how many files in the last hour"), the page asks for
-- it while an admin watches it, and without this index every one of those asks
-- is a full scan of a table that holds a hundred thousand rows on a small box.
-- A poll that gets slower the more the container has achieved is the kind of
-- self inflicted load that only shows up on the instances that need the page.
CREATE INDEX IF NOT EXISTS files_indexed_at ON files (indexed_at);

-- files_storage_doc_key carries the per document coverage (D-43-14, plan 43-16):
-- distinct (storage, doc_key) inside a storage group, and the count of rows that
-- still wait for a key. doc_key is the sha256 hex of the internal path of the
-- file in the file cache, computed by the companion and never by this container;
-- NULL means not asked yet, the empty string means the companion knows no key.
--
-- The column came after the table, so an existing database gets it from
-- open_store through ALTER TABLE before this script runs (a CREATE TABLE IF NOT
-- EXISTS does not add columns). Additive and nullable like the tables of phase
-- 6: no reindex and no new store schema mark.
CREATE INDEX IF NOT EXISTS files_storage_doc_key ON files (storage_id, doc_key);

-- The prefilter table. It carries no rowid because the composite key *is* the table:
-- an ordinary table would keep a second B-tree on an invisible rowid and pay for
-- it twice, once in space and once on every insert. Measured at 100k files and
-- 50 users: 335515 rows, 12.0 MB, 0.18 ms for a prefilter over 400 candidates.
--
-- No foreign key to files on purpose. Permissions arrive from the PHP crawl and
-- a file may be known to the ACL before it has been judged; a constraint here
-- would turn that ordinary race into an error.
CREATE TABLE IF NOT EXISTS acl (
    uid     TEXT    NOT NULL,
    file_id INTEGER NOT NULL,
    PRIMARY KEY (uid, file_id)
) WITHOUT ROWID;

-- The delete path asks by file_id, which the composite key cannot answer: its
-- leading column is uid. Without this index, forgetting one file would scan the
-- whole table.
CREATE INDEX IF NOT EXISTS acl_file ON acl (file_id);

-- The bookmark of the ETag reconcile, and the one table in this file that seems
-- to argue with the header above. It does not: what stands here is not a work
-- stock, it is a place in a walk. The list of what exists still lives in
-- Nextcloud, and this table only remembers which file id the last page of a
-- mount ended on, so that the next round does not start from the front again.
--
-- Losing it therefore costs a repetition and never work. The reconcile is pure,
-- idempotent repair: it reads the file list, compares, and turns differences
-- into queue jobs. A forgotten bookmark makes the next cycle walk a mount it had
-- already walked, which is slow and correct, while a forgotten crawl cursor
-- would be a document nobody ever indexes. That difference is the entire reason
-- this cursor may live in the container while the crawl cursor may not; the
-- argument is written out in docs/reconcile.md.
--
-- after_file_id back at 0 together with a finished_at is what "this mount is
-- done" means. started_at dates the walk that is running for a support case.
--
-- Since 1.7.2 this table is the bookmark of 1.7.1 and older only: the bookmark
-- moved to reconcile_mounts below, one row per mount instead of one per
-- storage (issue #64), and this table stays for a downgrade.
CREATE TABLE IF NOT EXISTS reconcile (
    storage_id    INTEGER PRIMARY KEY,
    after_file_id INTEGER NOT NULL DEFAULT 0,   -- 0 plus finished_at means: done
    started_at    INTEGER,
    finished_at   INTEGER
);

-- The bookmark of the reconcile per mount, the same place in a walk as the
-- table above with the same rules, keyed by (storage_id, root_id). Several
-- mounts can live on one storage (team folders in the root jail, issue #64);
-- with one bookmark per storage they shared it, and a mount resumed where
-- another one had stopped and skipped its own files.
--
-- A new table instead of a rebuilt one, for two reasons. SQLite cannot change a
-- primary key with ALTER, so a rebuild would mean create, copy and rename; and
-- 1.7.1 writes its bookmark with ON CONFLICT(storage_id) into the table above,
-- which needs exactly that unique key. A rebuilt table would break every tick
-- of a downgraded container. 1.7.2 neither reads nor writes the old table, so
-- a row of it stuck in the middle of a walk blocks nothing here.
--
-- The positions of the old table are deliberately not carried over. A position
-- there belongs to whichever mount of the storage wrote last, so copying it to
-- every mount would make the others skip files, which is the defect itself.
-- Losing a bookmark costs one repeated walk and never work (see above), so the
-- first cycle after the update simply walks every mount from the front.
--
-- IF NOT EXISTS like everything in this file, so an existing database gets the
-- table on its next open without a reindex and without a new SCHEMA_VERSION.
CREATE TABLE IF NOT EXISTS reconcile_mounts (
    storage_id    INTEGER NOT NULL,
    root_id       INTEGER NOT NULL,
    after_file_id INTEGER NOT NULL DEFAULT 0,   -- 0 plus finished_at means: done
    started_at    INTEGER,
    finished_at   INTEGER,
    PRIMARY KEY (storage_id, root_id)
) WITHOUT ROWID;

-- A mirror for the display, nothing else. The original of the crawl progress is
-- the last_file_id in the argument of the next StorageCrawlJob in Nextcloud, so
-- a container that loses this table loses a status number and no work.
CREATE TABLE IF NOT EXISTS mounts (
    storage_id     INTEGER PRIMARY KEY,
    root_id        INTEGER NOT NULL,
    cursor_file_id INTEGER NOT NULL DEFAULT 0,   -- mirror, PHP owns the original
    files_seen     INTEGER NOT NULL DEFAULT 0,
    updated_at     INTEGER NOT NULL
);

-- The class of the exception behind the last failed verdict of a file, as
-- module.qualname (D-29-09, issue #18). A datum for the diagnosis and not a
-- verdict: the state and the reason above stay the closed list, and this only
-- says which reader gave up. Never the message of the exception and never a
-- path, because a reader quotes what it read (T-02-56). record() writes and
-- clears it in the transaction of the verdict, so a later verdict without an
-- exception leaves no stale class behind.
--
-- IF NOT EXISTS like everything in this file, so an existing database gets the
-- table on its next open without a reindex and without a new SCHEMA_VERSION.
-- A database that lost it loses the diagnosis and nothing else.
CREATE TABLE IF NOT EXISTS file_errors (
    file_id     INTEGER PRIMARY KEY,
    error_class TEXT NOT NULL,      -- module.qualname, [A-Za-z0-9_.], at most 200
    recorded_at INTEGER NOT NULL
);

-- The first round in which the mount list no longer carried a storage that
-- still has living rows here, and nothing else (plan 36-04, M-32-02). A storage
-- Nextcloud deleted or a provider the admin switched off loses its documents in
-- the same reconcile; a storage that merely stopped being listed (an external
-- mount that is down, a share that went away for a while) keeps them until this
-- stamp is 30 days old (D-36-05). A storage that comes back loses its stamp in
-- the same round, so a later absence starts the grace again.
--
-- IF NOT EXISTS like everything in this file, so an existing database gets the
-- table on its next open without a reindex and without a new SCHEMA_VERSION.
-- Losing it restarts the grace and never costs a document: the stamp only ever
-- delays a deletion, it never causes one. first_missing_at is epoch seconds.
CREATE TABLE IF NOT EXISTS vanished_storages (
    storage_id       INTEGER PRIMARY KEY,
    first_missing_at INTEGER NOT NULL
);
