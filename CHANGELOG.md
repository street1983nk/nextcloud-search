# Changelog

All notable changes to Findling (the `findling` companion app and the
`findling_backend` External App) are documented here. Both apps carry the
same version. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- Every hit in the unified search carries the attribute `path`, relative to
  the user folder and in the same form as the Files provider of the core, next
  to the existing `fileId`. Clients of the search API (for example MCP servers
  or scripts) can open a hit without asking the file system for its path. A
  path that had to be shortened or cleaned of control characters is left out
  rather than sent wrong.

### Changed

- `occ findling:index` names the kind of work the stock is waiting for under
  each of its two totals. One total for every kind could not tell a stalled
  queue from a finished crawl working off a long list of scans: both read as
  one large number that does not move. A large `ocr` figure with no `content`
  line beside it is the second case, and on the economy profile it is worked
  off one file at a time.

## [1.7.3] - 2026-12-30

### Security

- Security update: the companion app now verifies every request to the
  internal routes of its backend more strictly. Please update soon.
- No new features, no reindex. Files and settings stay as they are.

## [1.7.2] - 2026-12-10

### Fixed

- Several team folders on the same storage are each indexed on their own and
  stay searchable: the comparison run of one folder no longer takes the files
  of another out of the index (#64).
- An instance that ran into that loop heals itself after the update: files
  taken out by mistake are indexed again, once per file.
- A PDF that carries only an owner password, a permission lock that every
  viewer opens without asking, is indexed with its text instead of being
  skipped as encrypted, with RC4 and with AES alike. A PDF that needs a user
  password to open stays skipped as encrypted.
- Such PDFs that an earlier version already recorded keep the verdict skipped
  (encrypted) after the update, because nothing queues an unchanged file
  again. `occ findling:index --restart` brings them into the index; it reads
  every document of the instance again, so it takes as long as the first index.

## [1.7.1] - 2026-11-28

### Fixed

- The help sentence of the excluded folders names the same example as the
  field under it, in every language.
- Enter in the field of the excluded folders or of the excluded patterns adds
  the entry like the button next to it; an Enter that confirms a word of an
  input method adds nothing.
- Below 360 px the list of files that were not indexed shows the state under
  the reason, so no word of the reason breaks in the middle.
- The messages about * and ? in the fields of the excluded folders and patterns
  name their example in the language of the page.
- A hit whose excerpt came out empty shows its path below the title in the
  unified search instead of an empty line.

## [1.7.0] - 2026-11-26

### Added

- Single external storages set up by an admin can be kept out of the index,
  next to the switch for external storage. Documents of an excluded storage
  leave the index at the next comparison run; a storage included again is
  indexed on the next regular run (#45).
- The admin page shows how many slots are free for excluded folders and for
  excluded patterns (#45).
- Traditional Chinese (Taiwan) for the user interface, contributed by
  foolfitz (#56).

### Changed

- A folder entry with * or ? is refused with a pointer to "Excluded
  patterns"; earlier entries with * or ? stay in force and are marked. The
  message for a pattern without * or ? names both ways (#45).
- The rule routes refuse a JSON object or a list with gaps in place of a
  list with 400 and save nothing, in all three lists (excluded folders,
  excluded patterns, excluded external storages). Values stored earlier in
  that form are still read.

### Fixed

- The admin page works under a three part locale such as zh_Hant_TW, also
  when it falls back to the language of the page (#57).
- A recount of the coverage figure no longer keeps the comparison run
  waiting; on a busy instance it held the run back for most of the day. The
  recount now runs at most every six hours, and saved rules still start it
  within 15 minutes (#25).
- A long queue, for example of scanned documents waiting for OCR, no longer
  holds the comparison run back for good. Once it has waited twice its
  interval (two days by default), it runs anyway, never during a crawl, and
  the admin page says when it has waited longer than its interval (#25).
- A file can no longer circle endlessly between the queues: after three
  passes over the same unchanged bytes it is listed as failed on the admin
  page instead of being handed over again (#25).
- A file under the watermark of Nextcloud Office, for example shared without
  download, is read in the name of its owner or of another user allowed to
  read it, instead of ending as "File was not retrievable"; audit logs name
  that user for such a read. A file that the watermark keeps from every user
  gets its own reason on the admin page (#59).
- Search results of a file that a user may only see under the watermark of
  Nextcloud Office show no text excerpt to that user.
- The example path in "Look up one file" follows the language of the page.
- Updating from 1.3.x no longer stops with an "undefined method" error; the
  update runs through in one go (it broke with 1.5.0).
- Numbers of one no longer stand before a plural noun on the admin page.

## [1.6.5] - 2026-11-16

### Security

- Dependency update in the backend: opentelemetry-api 1.45.1 to 1.45.2
  (CVE-2026-126360). No functional changes.

## [1.6.4] - 2026-11-12

### Fixed

- Updating from the app store no longer fails with "Undefined constant" in
  the migration to 1.6.3 (#51). If the update to 1.6.3 failed: `occ upgrade`
  completes it.

## [1.6.3] - 2026-11-12

### Added

- A note next to the coverage figure for seven days after the first count
  of 1.6.3, a sentence while the count is running, and the number of files
  that are listed but could not be read or got stuck, which now count as
  not searchable (#25).

### Fixed

- The storage sweep runs once per reconcile cadence even while the crawl
  or a long queue holds the full comparison back, so documents of deleted
  or unmounted storages leave the index (#25).
- The coverage figure counts every document once, also when a share is
  mounted separately for each user, and documents only on storages that
  are no longer mounted no longer count (#25).
- The coverage figure counts a document once also when one share is
  configured with different roots, or with the server or share name
  spelled in a different case (#25). A Samba [homes] share is never grouped
  across users, and SFTP storages are grouped per login only.
- The denominator is worked out per share group and never falls below the
  documents judged in that group plus the files Nextcloud could not read,
  so the share never exceeds 100 per cent and shows the real coverage once
  the queue is empty (#25). File types refused on storages that are no
  longer mounted no longer shrink it.
- Deleted files no longer count as indexed in the status figures.
- On SMB storage without the php-smbclient extension, a file that cannot be
  opened (access denied, sharing violation, offline)
  no longer blocks a PHP worker, and such files count as not readable.
  A readable empty file is answered 200, not 400.
- Files that 1.6.2 recorded as a gateway error are checked once more after
  the update, also when their retries were used up, so a locked or refused
  file shows as not readable with its remedy.
- The synchronous coverage count is capped at 25,000 rows, so the answer
  stays within the admin timeout of the companion on slow hardware; larger
  instances see the figure counted in the background once after the update.
- The one time catch-up cycle after an update no longer starts a round when
  the reconcile is switched off at that very moment.
- A passing database lock during the first index no longer ends the crawl of
  a storage; the slice is tried again a few seconds later, up to five times
  in a row.

### Known limitations

- SMB storage under server side encryption is read as before, without the
  deadline.
- A network error between the check and the open of a file counts as not
  readable; a few retries follow.
- A short answer for a file whose size Nextcloud does not know is taken as
  complete.
- On SMB without the php-smbclient extension a file above about 469 MiB
  ends short and is given up as stuck (only with FINDLING_MAX_FILE_BYTES
  raised above the default 50 MB).
- On SMB without the php-smbclient extension a line below about 420 KB/s
  cannot deliver an 8 MiB read block within the 20 s timeout of
  smbclient, so files larger than one block count as not readable; install
  the extension or raise the timeout option of the storage
  (occ files_external:config).
- A Samba share whose folder depends on the user on the server side (a
  path with %U or %S) still counts as one tree for all users.
- Storages with an id longer than 64 characters that cannot be rebuilt from
  their configuration (global or user provided credentials, a login name
  other than the user id) are counted per storage.

## [1.6.2] - 2026-11-04

### Added

- Backup pause: `occ findling:pause [--wait]`, `occ findling:resume` and a
  switch on the admin page. Indexing stops and everything is flushed to disk
  while search keeps working. The pause survives restarts (#37).
- Backup guide in German, English and French (#37).

### Fixed

- The vector figure of left out storages is also counted above 100,000
  documents, so the coverage dedup no longer drops out (#25).
- The largest member represents a share group in the coverage
  denominator (#25).
- A large storage that is not available no longer holds up the files
  behind it (#36).
- Files of a storage that was away come back: the nightly comparison tries
  a gateway_error file again up to three times (#36).
- HTTP 408 and 429 from a proxy count as an outage.
- A fill level refresh that could not start no longer stops the language
  line until a restart.
- RTF files with emoji are indexed: split UTF-16 halves in extracted text
  are joined or replaced before they reach the index (#44).
- A file the index cannot take fails alone as `corrupt` and keeps its old
  version, instead of failing the whole batch and stalling the queue (#44).

## [1.6.1] - 2026-11-02

### Security

- pypdf 6.21.4, which fixes CVE-2026-119203 to CVE-2026-119209 in the PDF
  text extraction. pip-audit over the locked set is clean again.

### Changed

- Patch updates: striprtf 0.0.35, onnxruntime 1.31.1,
  semantic-text-splitter 0.33.1. No functional changes.

## [1.6.0] - 2026-10-28

### Added

- Discussion link to the forum thread in the store (both apps).
- Coverage on the admin page counts SMB and SFTP mounts with a per-user
  login once per share.
- A sentence on the admin page when nothing is left out on purpose.
- A hint on the admin page after a change of the exclusion rules, until
  the recount under the new rules is through.
- The tunnel watcher reports a reissued HaRP certificate, or a run of
  failed logins after one, with the remedy, and takes over new files under
  /certs/frp without a new registration or a container restart
  (docs/harp-tunnel.md).

### Changed

- The sentence about counting per mount no longer claims the search holds
  every file once.
- Dependencies: fastapi 0.161.1, pypdf 6.21.2, striprtf 0.0.34.
- The language fill level in /status comes from a cache with a freshness
  marker (languagesFilledAsOf) and is measured in the background, so the
  status answer never waits for it (#19).

### Fixed

- A document with an XML element named "amplification" is no longer
  blocked as malicious.
- A gateway error for one file no longer blocks the queue: the file ends
  as failed (gateway_error), the rest of the pass goes on, and the log
  names the HTTP status (#36). When many files of one pass fail the same
  way, the pass pauses and those files are retried a limited number of
  times before they end as failed, so the queue always moves on.
- An aborted indexing pass leaves no unjudged document in the index (#36).
- A content gateway that does not answer is named on the admin page and in
  /status (#36).
- The content gateway logs when it cannot open a file, and the search
  skips files on a storage that is not available instead of failing (#36).

### Security

- filelock 4.2.4 (CVE-2026-112907, -112913, -112940).

## [1.5.1] - 2026-10-22

### Changed

- Store name of the companion app is now "Findling Search" (de: "Findling
  Suche", fr: "Findling Recherche"); the navigation entry stays "Findling".
  No functional changes.

### Security

- pypdf 6.21.1 (CVE-2026-113786, -113789, -113790, -113791) and
  opentelemetry-api 1.45.1 (CVE-2026-114603).

## [1.5.0] - 2026-10-21

### Added

- Mails (.eml): subject, sender, recipients, text and the names of
  attachments; attachment content is not read.
- ZIP files: the text of the files inside, without OCR, within fixed limits
  (docs/formats.md); a ZIP file stands in no type filter group.
- Word 97 to 2003 (.doc) and Excel 97 to 2003 (.xls), read without
  LibreOffice; .xls under the cell limit of XLSX.
- HEIC and HEIF photos through OCR.
- The excerpt of a hit inside a ZIP file names the inner file.
- A one time catch up after the upgrade, without a full reindex: files of
  the new types, old Word and Excel files under OOXML names, and files given
  up as repeatedly stuck are read once more.
- Czech as a search language, without stemming, and Czech OCR; OCR
  offers ten languages (docs/language-analyzers.md).
- Unified search: filter Findling hits by type group (six entries) or by
  folder, sub folders included; unknown values are ignored
  (docs/search-filters.md).
- Exclusion patterns with `*` and `?` on the admin page, for example Mac
  bundles (`*.photoslibrary`) or build folders (`*/node_modules/*`); existing
  folder exclusions keep working. At most 32 patterns of 60 characters
  (docs/admin-page.md) (#22).
- The admin page shows the limits per file read only, with how to change
  them (#21).
- A migration page from fulltextsearch/Elasticsearch in German, English and
  French (docs/migrate-from-fulltextsearch.md).
- A banner on the admin page while fulltextsearch or files_fulltextsearch is
  enabled, with a link to that page.
- Similar documents: a link at every hit on the results page lists up
  to ten files with related content, only files the user can read.
- Hostile files end as skipped with the new code blocked_malicious and
  a detail code on the admin page (zip_ratio, zip_overlap, zip_traversal,
  package_entries, xml_entities, image_pixels, mail_nesting, cfb_cycle);
  files that are only large keep their old verdict (docs/formats.md).
- Index hygiene: documents of deleted users and deleted storages leave
  the index at the next reconcile; a storage that still exists in Nextcloud
  but is no longer mounted leaves after 30 days.
- Releases carry the source of the tag and the four corresponding
  source packages of the native libraries in the image.

### Changed

- Files under a rule leave the index at the next reconcile even when they
  did not change, and their old entries leave the error list (#22).
- The hint about too little hardware for a profile is reworded in all
  languages.
- The httpx and httpcore loggers run at WARNING in the image, so file
  ids and user ids no longer appear in the standard log; DEBUG still shows
  them.
- Store texts: the Standard profile frees at most half of the machine
  the backend runs on (was: half of the box).

### Fixed

- A file whose size in Nextcloud's file cache is larger than the file is now
  read when two downloads agree, instead of ending as repeatedly stuck
  (POL-02, F-29-03).

## [1.4.3] - 2026-10-12

### Fixed

- Result page: scrolling works again when results exceed the window height
  (#27).

## [1.4.2] - 2026-10-09

### Fixed

- The coverage denominator no longer counts storages that left the mount
  list: frozen rows of an old mount configuration padded it forever and the
  page answered 7 per cent on an instance whose coverage was complete (#25).
  The rows themselves stay, only the figure stops reading them.
- When external storages are mounted once per user, the same share is
  counted once per mount. The page now says so, in a sentence that appears
  only when everything is settled and a gap remains; a real dedup per mount
  configuration is a candidate for 1.5 because it has to answer the ACL
  question first (#25).

### Added

- SECURITY.md with the two private reporting channels, CONTRIBUTING.md, and
  issue and pull request templates.
- CI security scans: CodeQL over the Python half and pip-audit over the
  locked dependency set, weekly on top of every push.
- This changelog; it travels with both store archives from the next release.
- docs/privacy.md: what is stored where, who can read it, the remedies (host
  disk encryption, a deliberate backup policy), and why the app does not
  roll its own index encryption. The READMEs also name the lockstep guard:
  on a major or minor version mismatch between the two apps, the search
  answers with nothing instead of possibly wrong results.
- A weekly OpenSSF Scorecard run that publishes its result; the README
  carries the badge.

## [1.4.1] - 2026-10-08

### Fixed

- The App Store shows the current screenshots again. The store's image mirror
  keeps the first version it ever fetched of a URL and never refetches, so all
  four images now travel under versioned file names (`*-v2.png`); the images
  themselves are unchanged.

## [1.4.0] - 2026-10-06

### Added

- Performance profiles: Economy (the default, unchanged behaviour), Standard
  and Performance, each behind a hardware pre-check; under Standard and
  Performance, OCR can run in several slots, as many as the box carries.
- Search model choice: int8 stays built in, the more accurate fp32 can be
  chosen under Standard and Performance and is then downloaded once, with a
  digest check.
- `FINDLING_MAX_CELLS`: a whole number cap of cells per spreadsheet file
  (default 200000); a larger file is skipped with the reason `too_many_cells`
  instead of indexed in part (#21).

### Changed

- Reading and OCR processes run at lowered priority and are the first
  candidates for the kernel's out-of-memory killer; a reading process killed
  from outside is retried instead of recorded as damaged (#15, #18, #19).
- macOS AppleDouble files (`._*`) and Office lock files (`~$*`) are skipped as
  "System or helper file" and leave the index (#18, #22).
- A download that arrives shorter than the file is retried instead of
  recorded as damaged (#18).
- After the upgrade, a one time re-check hands the affected old stock back to
  the queue once; no full reindex is needed.

## [1.3.2] - 2026-09-30

### Fixed

- The backend routes that return indexed content (search and snippets) are no
  longer listed as reachable from the browser, and the extraction sandbox
  declares `FINDLING_EXTRACT_ADDRESS_SPACE_BYTES` with the measured image
  threshold. Thanks to andrewyager for the report and the fix (#20).

## [1.3.1] - 2026-09-29

### Fixed

- Files in team folders (groupfolders) whose advanced permissions grant read
  but not share are now indexed and found by their members; the update
  requeues the files that were skipped as unreadable once; the admin error
  list shows the file id of every entry and diagnoses by id. Thanks to
  budachst for the report (#14).

## [1.3.0] - 2026-09-27

### Fixed

- Files in team folders (groupfolders) that were wrongly skipped as deleted
  are now indexed; the update requeues the affected entries once. Thanks to
  budachst for the report (#14).

## [1.2.0] - 2026-09-21

### Added

- Nine OCR languages available; German, English and French stay the default.

### Changed

- The one measured figure in the store texts and READMEs is now the resident
  memory after an index run: 731.9 MB, measured on arm64 against the shipped
  image, under the hard 2 GB limit.

## [1.1.0] - 2026-09-11

### Added

- French: store texts, README.fr.md and the interface catalogues.
- Formal German (`de_DE`) interface catalogue.

### Changed

- Idle base load fell from 691.8 MB in v1.0 to 103.2 MB, minus 85.1 per cent
  (measured 2026-09-10).

## [1.0.0] - 2026-09-07

### Added

- First App Store release: full text search and semantic search in the normal
  Nextcloud search bar, OCR for scanned PDFs and images, zero configuration,
  and every result permission checked by Nextcloud. The patch releases 1.0.1
  to 1.0.3 of the same days carried store metadata and packaging fixes.

[1.7.3]: https://github.com/street1983nk/nextcloud-search/compare/v1.7.2...v1.7.3
[1.7.2]: https://github.com/street1983nk/nextcloud-search/compare/v1.7.1...v1.7.2
[1.7.1]: https://github.com/street1983nk/nextcloud-search/compare/v1.7.0...v1.7.1
[1.7.0]: https://github.com/street1983nk/nextcloud-search/compare/v1.6.5...v1.7.0
[1.6.5]: https://github.com/street1983nk/nextcloud-search/compare/v1.6.4...v1.6.5
[1.6.4]: https://github.com/street1983nk/nextcloud-search/compare/v1.6.3...v1.6.4
[1.6.3]: https://github.com/street1983nk/nextcloud-search/compare/v1.6.2...v1.6.3
[1.6.2]: https://github.com/street1983nk/nextcloud-search/compare/v1.6.1...v1.6.2
[1.6.1]: https://github.com/street1983nk/nextcloud-search/compare/v1.6.0...v1.6.1
[1.6.0]: https://github.com/street1983nk/nextcloud-search/compare/v1.5.1...v1.6.0
[1.5.1]: https://github.com/street1983nk/nextcloud-search/compare/v1.5.0...v1.5.1
[1.5.0]: https://github.com/street1983nk/nextcloud-search/compare/v1.4.3...v1.5.0
[1.4.3]: https://github.com/street1983nk/nextcloud-search/compare/v1.4.2...v1.4.3
[1.4.2]: https://github.com/street1983nk/nextcloud-search/compare/v1.4.1...v1.4.2
[1.4.1]: https://github.com/street1983nk/nextcloud-search/compare/v1.4.0...v1.4.1
[1.4.0]: https://github.com/street1983nk/nextcloud-search/compare/v1.3.2...v1.4.0
[1.3.2]: https://github.com/street1983nk/nextcloud-search/compare/v1.3.1...v1.3.2
[1.3.1]: https://github.com/street1983nk/nextcloud-search/compare/v1.3.0...v1.3.1
[1.3.0]: https://github.com/street1983nk/nextcloud-search/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/street1983nk/nextcloud-search/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/street1983nk/nextcloud-search/compare/v1.0.3...v1.1.0
[1.0.0]: https://github.com/street1983nk/nextcloud-search/releases/tag/v1.0.0
