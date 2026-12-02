<?php

declare(strict_types=1);

namespace OCA\Findling\Service;

use OCA\Findling\AppInfo\Application;
use OCA\Findling\BackgroundJobs\ExclusionSweepJob;
use OCA\Findling\BackgroundJobs\SchedulerJob;
use OCA\Findling\BackgroundJobs\StorageCrawlJob;
use OCA\Findling\Text\PlainText;
use OCP\AppFramework\Utility\ITimeFactory;
use OCP\BackgroundJob\IJobList;
use OCP\IAppConfig;
use OCP\ICacheFactory;
use OCP\IDateTimeFormatter;
use OCP\IL10N;
use OCP\IUserSession;
use Psr\Log\LoggerInterface;

/**
 * The one place where the numbers of Nextcloud and the numbers of the container
 * meet, and the only one.
 *
 * Two sources answer the same questions and they are allowed to disagree. The
 * split is therefore written down here rather than being discovered later:
 *
 * - Out of ``findling_file_state``, which is this side of the boundary:
 *   ``skipped`` and ``failed``, their breakdown by reason code and the example
 *   file ids of every group. These survive a stopped container, which is the
 *   whole reason the table exists, and they are what the page falls back to.
 *   The file ids become readable paths in PathResolverService and nowhere else,
 *   which is D-03: the container hands over numbers, this side turns them into
 *   names, in the permission model that owns that decision.
 * - Out of the container, under the key ``backend``: ``indexed``,
 *   ``truncated``, ``docs``, ``aclRows``, the version marks, the disk figures
 *   and the reason breakdown. Only the container knows what is in the index.
 * - Out of both at once, under the key ``lockstep``: whether the version of the
 *   container and the version of this app agree in major and minor (D-11), and
 *   the two numbers the verdict was made from. It is the one field on this page
 *   that is neither a measurement of one side nor a count, but a statement about
 *   the pair, and it is built in ExAppService out of the status answer above.
 * - Out of ``findling_queue`` through QueueService: ``scheduled`` and
 *   ``running``. Deliberately not over the HTTP routes: those carry the ExApp
 *   attribute and are unreachable from an admin session, and asking the
 *   container for the work stock of this side would invent a second answer to a
 *   question the database answers directly.
 * - Out of appconfig: ``lastJobRun``, which is the answer to "does the cron of
 *   this instance run at all", the failure mode the predecessor of this app died
 *   of quietly, and since plan 04-08 the ``rules`` subtree, which is the four
 *   switches of ADM-04 as they are in force. Those five fields are the only ones
 *   on this page an admin can change, and they are readable and writable with the
 *   container switched off, because appconfig lives in Nextcloud.
 * - Out of ``findling_scan_mounts`` (since 1.7.2, per mount; the row of a
 *   storage in ``findling_scan_stats`` until its first count per mount is
 *   through) through ScanStatsService: the denominator of
 *   the coverage figure and the files that were deliberately left out. Only this
 *   side owns the Nextcloud file list, so only this side can say how many files
 *   could be indexed at all.
 *
 * The two views stay visible side by side and are never added into one figure.
 * A difference between them is a diagnostic signal, not a defect of the page: it
 * says the container and Nextcloud disagree about a file, which is exactly what
 * an admin needs to see. The one derived value below, ``indexedDisplay``, picks
 * one of the two as the number to show, and it picks rather than combines.
 *
 * When the container does not answer, ``backendReachable`` is false and
 * ``backend`` carries the zero structure with every key present. The page then
 * says "the backend does not answer" and never "not indexed". That distinction
 * is the point of this phase.
 *
 * Everything arriving from the container is unconfirmed input and is rebuilt
 * field by field below, never merged with a spread. A counter that arrives as a
 * string, a reason code that arrives as a sentence and a note the size of a
 * novel all end as a bounded value of the expected type, because every one of
 * them is on its way into the DOM of an administrator (T-04-14).
 *
 * The estimate of the first index, D-05, and what it is not. There is no
 * confirmation gate anywhere in this app: the first index starts on its own,
 * which is the core promise of a zero-config search, and nothing on the page
 * waits for an administrator to agree to it. The estimate is an informative
 * figure from the first minute and it gets more accurate as the run proceeds.
 * The success criterion of the roadmap says "before the first index", and D-05 is
 * the later, explicit decision that wins over that wording: the number appears
 * from minute one and the page labels it as provisional while the scan is still
 * walking, and it names how many of how many mounts are through.
 *
 * Duration and space calibrate themselves against the running pass instead of
 * being predicted from constants. Every rate this project has measured comes
 * from an amd64 laptop core, the hardware target is an ARM box, and the
 * measuring run for it is still outstanding, so a prediction out of the amd64
 * numbers would be wrong by an unknown factor on the machine that matters. The
 * constants below are the startup value of the first minute and nothing else,
 * and ``startupValues`` is the flag with which the page labels them as such.
 */
final class AdminViewService {
	/**
	 * How long the work stock may sit still before the page calls it a stall.
	 *
	 * Thirty minutes, and the number comes from the cron of the instance rather
	 * than from taste. Every job of this app is a QueuedJob that chains its own
	 * successor, so the cadence of the indexing is the cadence of the cron, and
	 * the system cron of Nextcloud runs every five minutes. Half an hour is six
	 * missed rounds: long enough that one slow document, a freshly restarted
	 * instance or a single skipped round is not slandered as a stall, short
	 * enough that an admin who opens the page because "search finds nothing"
	 * gets told the truth on the first look.
	 *
	 * With the default AJAX cron the threshold is crossed legitimately, and that
	 * is not a false positive but the message: with AJAX cron the background jobs
	 * only run while somebody is clicking around in the web interface, so the
	 * indexing really has stopped. The status line says so and names the cause.
	 */
	private const STALLED_AFTER_SECONDS = 1800;

	/**
	 * When the container last reported more indexed documents than it had at the
	 * poll before, as a Unix timestamp.
	 *
	 * The second half of the stall verdict and the fix for DI-05-22. It lives in
	 * appconfig and not in SettingsService, next to the reading of
	 * SchedulerJob::LAST_JOB_RUN above, because it is the same kind of value: a
	 * measurement of when something last happened, written by this page and read
	 * by nobody else. The four switches over there are the fields an admin can
	 * change, and this is not one of them.
	 */
	private const KEY_INDEX_PROGRESS = 'last_index_progress';

	/**
	 * The run states, and there are exactly five. Anything the page wants to say
	 * about progress has to be one of them, so that a sixth case cannot appear
	 * as an empty status line.
	 *
	 * The fifth, ``paused``, is set by quietInPause() alone (issue #37, plan
	 * 41-06): while the backup pause holds, "running" and "stalled" are both
	 * false, and the page says the pause in its own line instead.
	 */
	public const RUN_NEVER = 'never_run';
	public const RUN_STALLED = 'stalled';
	public const RUN_RUNNING = 'running';
	public const RUN_IDLE = 'idle';
	public const RUN_PAUSED = 'paused';

	/**
	 * The states of the backup pause on this page (issue #37, D-41-06).
	 *
	 * The first four are the closed set the backend sends in the field
	 * ``pause`` of its status answer. The fifth exists on this side only: a
	 * stored wish and a status answer without the field is a backend before
	 * 1.6.2, which passes the lockstep check of Major.Minor and ignores the
	 * wish (pitfall 3), and the page must not show that as a pause.
	 */
	public const PAUSE_RUNNING = 'running';
	public const PAUSE_PAUSING = 'pausing';
	public const PAUSE_PAUSED = 'paused';
	public const PAUSE_UNKNOWN = 'unknown';
	public const PAUSE_UNSUPPORTED = 'unsupported';
	private const PAUSE_STATES = [self::PAUSE_RUNNING, self::PAUSE_PAUSING, self::PAUSE_PAUSED, self::PAUSE_UNKNOWN];

	/**
	 * The states of a single file that no verdict table holds.
	 *
	 * Four names, and each of them is a state the diagnosis can reach without a
	 * row anywhere saying so. ``unknown`` is "nothing on this instance knows this
	 * file", ``queued`` and ``processing`` come out of the work stock, and
	 * ``pending_crawl`` is the one that had to be given a name: a file that keeps
	 * every rule, has no verdict and no queue row has not been reached by the
	 * crawl yet. Rendering that as "not indexed, reason unknown" is exactly the
	 * silent failure this whole phase exists to remove, so it gets a state of its
	 * own and a sentence of its own.
	 *
	 * ``excluded`` is the fifth and it is deliberately not in this list: the
	 * reason taxonomy already carries it, and a file left out by a rule of today
	 * is reported with that code so that label and remedy come from the same
	 * table as every other reason.
	 */
	public const STATE_UNKNOWN = 'unknown';
	public const STATE_QUEUED = 'queued';
	public const STATE_PROCESSING = 'processing';
	public const STATE_PENDING_CRAWL = 'pending_crawl';

	/** The state of a file that a rule of today leaves alone. */
	public const STATE_EXCLUDED = 'excluded';

	/**
	 * The mimetype Nextcloud gives a directory. It is a node like any other, so a
	 * path one segment short of a file resolves without complaint, and the answer
	 * has to name that rather than judge the type.
	 */
	private const MIME_FOLDER = 'httpd/unix-directory';

	/**
	 * Ceiling for the two free text fields the container sends. Both are shown
	 * to an admin, so both are cut here and not in the template.
	 */
	private const MAX_TEXT_LENGTH = 500;

	/**
	 * The six states of the engine the container may report, as a closed list.
	 *
	 * The words are the protocol and they are decided one repository half over,
	 * in backend/src/findling/embed/engine.py. This side only judges whether the
	 * value is one of them; which sentence an admin reads for which of them is
	 * decided in the template and in the script, in the language of the admin.
	 *
	 * Six since 19.09.2026: 'unloaded' says that the container gave the weights
	 * back in an idle span, which is not the same as never having read them.
	 */
	private const ENGINE_STATES = ['loaded', 'cold', 'disabled', 'missing', 'waiting_for_retry', 'unloaded'];

	/**
	 * The two precisions of the embedding model the container may report as
	 * active, as a closed list (plan 25-04, contract of plan 25-12).
	 *
	 * The page builds the model name it shows out of one of these two words, so a
	 * value from outside the list never reaches the page, not even shortened.
	 */
	private const PRECISIONS = ['int8', 'fp32'];

	/**
	 * The verdicts of the precision the container may report, as a closed list
	 * (``findling.precision.VERDICTS`` without the empty word, which means that
	 * there is nothing to say).
	 *
	 * The line #findling-profile-precision picks its sentence by this word, so a
	 * value from outside the list hides the line instead of reaching the page
	 * (T-26-16 pattern, state Z13 of 27-UI-SPEC).
	 */
	private const PRECISION_VERDICTS = [
		'downloading',
		'fp32_unavailable',
		'fp32_not_in_economy',
		'fp32_on_a_tight_box',
		'fp32_active_in_economy',
	];

	/**
	 * The three profile names the memory guard of the container may report as
	 * chosen or in force, as a closed list (plan 26-05, D-26-01).
	 *
	 * The page builds the profile name it shows out of one of these words, so a
	 * value from outside the list never reaches the page (T-25-14 pattern).
	 */
	private const GUARD_PROFILES = ['economy', 'standard', 'performance'];

	/**
	 * The three causes of a reduction by the memory guard, as a closed list
	 * (plan 26-05, D-26-01, D-26-02).
	 *
	 * The empty string of the protocol means "no reduction" and is not in the
	 * list on purpose: it becomes null, and the line on the page stays hidden.
	 */
	private const GUARD_CAUSES = ['memory_max_repeated', 'oom_kill', 'unclean_end'];

	/**
	 * The steps of the probe of phase 27, in the order it runs through them.
	 *
	 * The spelling of backend/src/findling/probe.py STEPS, held equal by a test
	 * of backend/tests/test_admin_ui_contract.py. The page names the step it
	 * shows out of its own map, so a word from outside this list is refused and
	 * the progress line says nothing rather than something (T-27-24).
	 */
	private const PROBE_STEPS = ['pause', 'download', 'digest', 'model', 'ocr_one', 'calc', 'ocr_n', 'cleanup'];

	/** The three verdicts of a probe, probe.VERDICTS (D-27-04). */
	private const PROBE_VERDICTS = ['fits', 'narrow', 'nofit'];

	/**
	 * The causes of a verdict, probe.CAUSES. The empty string is the cause of a
	 * "fits" and is judged apart, the same rule as GUARD_CAUSES above.
	 */
	private const PROBE_CAUSES = ['reserve_thin', 'memory_short', 'model_memory', 'memory_unknown', 'hardware_short', 'slot_killed', 'timeout', 'pause_timeout', 'download_failed', 'download_slow', 'digest_mismatch', 'disk_short', 'interrupted', 'probe_failed'];

	/** The keys of the numbers of a verdict, probe.NUMBER_KEYS. */
	private const PROBE_NUMBERS = ['slots', 'need', 'available', 'reserve', 'required', 'seconds', 'rateInt8', 'rateFp32'];

	/**
	 * The four values an admin variable of the container can overrule, and the
	 * variable that does it (D-27-14).
	 *
	 * The name the page shows next to an overruled value comes out of this map
	 * and never out of the answer of the container: the container only says
	 * that a value came from the environment, and which variable that is was
	 * decided in backend/src/findling/profile.py _OVERRIDES, spelled here once
	 * more. A field outside the map produces no line at all.
	 */
	private const ENV_VARIABLES = [
		'dpi' => 'FINDLING_OCR_DPI',
		'max_pages' => 'FINDLING_OCR_MAX_PAGES',
		'batch' => 'FINDLING_EMBED_BATCH_SIZE',
		'writer_heap' => 'FINDLING_WRITER_HEAP_BYTES',
	];

	/**
	 * The key under which the object profile of the status answer carries each
	 * of the four values and their source (findling.api.status
	 * PROFILE_VALUE_KEYS), in the same order as ENV_VARIABLES.
	 */
	private const ENV_WIRE_KEYS = [
		'dpi' => 'ocrDpi',
		'max_pages' => 'ocrMaxPages',
		'batch' => 'embedBatchSize',
		'writer_heap' => 'writerHeapBytes',
	];

	/**
	 * The deploy option behind each of the four limits per file (POL-01).
	 *
	 * Spelled here once and never taken out of the answer of the container, for
	 * the reason ENV_VARIABLES is: the container reports numbers, and which
	 * option sets them is decided in backend/appinfo/info.xml.
	 */
	private const LIMIT_VARIABLES = [
		'file' => 'FINDLING_MAX_FILE_BYTES',
		'address_space' => 'FINDLING_EXTRACT_ADDRESS_SPACE_BYTES',
		'cells' => 'FINDLING_MAX_CELLS',
		'pages' => 'FINDLING_OCR_MAX_PAGES',
	];

	/** The two sources of a profile value, findling.profile SOURCE_PROFILE and SOURCE_ENV. */
	private const LIMIT_PAGE_SOURCES = ['profile', 'env'];

	/**
	 * The size of the fp32 model file of the release, in bytes.
	 *
	 * Equal to backend/src/findling/embed/weights.py FP32_BYTES, held equal by
	 * a test. The help line of the fp32 checkbox names this size, and it is
	 * known before the container downloaded anything (D-27-01).
	 */
	public const FP32_DOWNLOAD_BYTES = 470268510;

	/**
	 * What a reason code may look like before it is passed on. The taxonomy of
	 * FileStateService::REASONS is lower case and underscores, and a code that
	 * does not fit that shape has no row in the display table anyway. Filtering
	 * on the shape rather than on the list keeps a legitimate new code of a newer
	 * container visible, which is the drift signal, while a code carrying markup
	 * or a path never reaches the page.
	 */
	private const REASON_PATTERN = '/^[a-z][a-z_]{0,39}$/D';

	/**
	 * What the class of a reader error may look like before it is passed on
	 * (plan 29-06, D-29-09): module.qualname of a Python class, so letters,
	 * digits, underscores and dots, and short. The same shape the container
	 * stores, checked a second time because the value crosses the boundary and
	 * is printed on the card and in a terminal (T-29-18). A path, a message or
	 * markup never fits it.
	 */
	private const ERROR_CLASS_PATTERN = '/^[A-Za-z0-9_.]{1,200}$/D';

	/**
	 * The free space the container insists on keeping, in bytes.
	 *
	 * The value of MIN_FREE_BYTES in backend/src/findling/config.py. Below it the
	 * container pauses with paused_low_disk, so an index that is expected to grow
	 * into that reserve does not fail, it stops. This is the one place where a
	 * figure of this phase leads to an action: the page warns while there is
	 * still something an administrator can do about it, instead of reporting a
	 * halt after it happened.
	 *
	 * A second copy of a container constant, and deliberately so: the alternative
	 * would be a fifth field on a status answer that already carries the flag
	 * derived from it, and the number has not moved in three phases. If it ever
	 * does, the container reports lowDisk regardless and the page keeps saying
	 * the truth, only earlier or later than it could have.
	 */
	private const MIN_FREE_BYTES = 524288000;

	/**
	 * Pages read per scanned document, the default of FINDLING_OCR_MAX_PAGES.
	 *
	 * Used for one purpose only: turning the measured milliseconds per OCR page
	 * that the container reports into documents per hour, for the first minute in
	 * which nothing has been measured yet. An instance that raised or lowered the
	 * environment variable makes this startup value optimistic or pessimistic by
	 * exactly that factor, which is one more reason it is labelled as a startup
	 * value and replaced by measurement within the minute.
	 */
	private const OCR_PAGE_CAP = 30;

	/**
	 * Text documents per hour, the startup value, and it is an assumption.
	 *
	 * Unlike the OCR page rate, which is measured and comes from the container,
	 * this number has never been measured: the research of this phase records as
	 * assumption A2 that the HTTP fetch of the bytes dominates the cost of a text
	 * file, and it records that this was never verified. One document per second
	 * is the order of magnitude that follows from it, and the per file extraction
	 * timeout of 120 seconds is the outlier cutoff rather than the normal case.
	 *
	 * So this is exactly what the field name says: a startup value. It is used
	 * only while no rate has been measured, ``startupValues`` is true for as long
	 * as it is used, and the page says "startup value, being measured" rather
	 * than presenting it as a measurement. The moment the container has finished
	 * a handful of documents, the measurement replaces it.
	 */
	private const STARTUP_TEXT_DOCS_PER_HOUR = 3600;

	/**
	 * From which share of judged files the measured OCR count replaces the
	 * interval, in per cent.
	 *
	 * Before the run the OCR share is an interval and not a value: an image has
	 * no text layer and always needs OCR, and a PDF may or may not have one,
	 * which only the extraction finds out. So the lower bound is the images and
	 * the upper bound is the images plus every PDF. The measured value grows out
	 * of the documents the container reported without a text layer.
	 *
	 * While only a handful of files have a verdict, that measured value is a
	 * lower bound that keeps rising, and a figure that quietly corrects itself
	 * upwards looks like a defect. So the page keeps showing the interval until
	 * half of the indexable files have a verdict, and shows the measured number
	 * from then on. Half is a display decision and not a measurement, which is
	 * why it is a constant with this sentence next to it rather than a number
	 * inside an expression.
	 */
	private const MEASURED_OCR_FROM_JUDGED_PERCENT = 50;

	/**
	 * Ceiling on the estimated seconds, so that no sentence on the page claims a
	 * span nobody can act on.
	 *
	 * A thousand days. It is reached only when a rate is so small that the
	 * remainder divided by it overflows anything meaningful, and a page that says
	 * "about 400 years" has stopped informing and started entertaining.
	 */
	private const MAX_SECONDS_LEFT = 86400000;

	/**
	 * How long the comparison run holds itself back, in hours.
	 *
	 * The default of ``FINDLING_RECONCILE_MIN_INTERVAL_HOURS`` in
	 * backend/src/findling/config.py, and the second copy of a container constant
	 * on this page, next to MIN_FREE_BYTES and for the same reason: the
	 * alternative would be one more field on a status answer, and the page needs
	 * the figure with the container switched off as well, because taking an
	 * exclusion back is exactly the moment somebody wants to know how long it
	 * takes. An instance that changed the variable waits a different span, and the
	 * sentence on the page is an order of magnitude rather than a promise; without
	 * a figure at all the page would leave an admin unable to tell waiting from
	 * broken.
	 */
	private const RECONCILE_INTERVAL_HOURS = 24;

	/**
	 * The way to skip that wait, spelled the way an admin types it.
	 *
	 * The same command the reindex banner names, and it is a constant here because
	 * two places on one page must not disagree about it. It queues everything
	 * again, so it is the answer to "I do not want to wait a day" for a prefix
	 * that was taken back as well.
	 */
	private const RESTART_COMMAND = 'occ findling:index --restart';

	/**
	 * How many example paths one reason group carries at the most.
	 *
	 * Twenty, and it is a display decision with a visible remainder rather than
	 * a silent cut: every group also reports how many rows it did not show. The
	 * MAX_LIST_LENGTH gotcha of CR-01 does not apply here, because this list does
	 * not travel over the queue routes, so nobody may lower this number for that
	 * reason. What does bound it is the cost of the resolution: every example is
	 * a mount cache query plus a user lookup, so twenty per group on a page that
	 * polls is the ceiling this side can afford (T-04-34).
	 */
	private const EXAMPLES_PER_GROUP = 20;

	/**
	 * The display text of every reason code, in English, as the source strings.
	 *
	 * One label and one remedy per code, word for word out of the table "Grund
	 * Taxonomie: Label und Abhilfe" of the design contract, in the same order and
	 * in the same number. The German versions live in l10n/de.json under exactly
	 * these keys.
	 *
	 * Where there is no remedy the sentence says so out loud instead of leaving
	 * the field empty. An admin who reads a blank cell learns nothing, and a
	 * blank cell is also what a drift between the three reason lists would look
	 * like, so the two cases have to stay distinguishable.
	 *
	 * Twenty-six codes, exactly the ones FileStateService::REASONS holds and the
	 * reason codes of the container. `excluded`, the reason of the exclusion rules
	 * of plan 04-08, had its row here before it reached that list. The other
	 * direction is the one that would hurt, and it cannot happen unnoticed: a
	 * code without a row falls into the fallback of reasonText() and is shown as
	 * "Unknown reason (code)", and a backend test compares this table with the
	 * code list of the container.
	 *
	 * The strings are read from here and handed to IL10N::t() rather than being
	 * written as literals at the call site. This app has no string extractor, its
	 * translation files are written by hand, and one table next to the contract
	 * it copies is easier to check against that contract than twenty-six calls spread
	 * over a match expression.
	 *
	 * @var array<string, array{0:string, 1:string}> reason code to label and remedy
	 */
	private const REASON_TEXT = [
		'truncated' => [
			'Text truncated',
			'The beginning of the document is searchable, the rest is not. Very long documents are cut on purpose.',
		],
		'too_large' => [
			'Too large',
			'Raise the value under "Largest file to read".',
		],
		'mime_not_allowed' => [
			'File type not supported',
			'None. Findling reads PDF, Office, OpenDocument, text, mails, ZIP files and images.',
		],
		'encrypted' => [
			'Password protected',
			'None. Without the password the content cannot be read.',
		],
		'no_text_layer' => [
			'No text in the document',
			'None. The document carries neither a text layer nor recognisable writing.',
		],
		'empty_text' => [
			'No text content',
			'None. The file is readable but carries no text.',
		],
		'too_many_cells' => [
			'Spreadsheet too large',
			'None. Very large spreadsheets are skipped so the container does not fall over.',
		],
		'gone' => [
			'File no longer present',
			'None. The file was already deleted or moved when it was read.',
		],
		'image_not_ocrable' => [
			'Image without recognisable writing',
			'None.',
		],
		'excluded' => [
			'Excluded by a rule',
			'Remove the matching entry under "Excluded folders" or "Excluded patterns".',
		],
		'unreadable' => [
			'Not readable for the users asked',
			'The file is still there. Check the advanced permissions of the Team Folder or the access rights on the external storage: Findling reads a file only as a user who may open it and asks its owner first, then its other users in alphabetical order, 20 at most. A file that is locked or offline is tried again a few times.',
		],
		'system_file' => [
			'System or helper file',
			'None. macOS metadata files (._) and Office lock files (~$) carry no document content.',
		],
		'legacy_format' => [
			'Old Office format under a new name',
			'Save the file again in the current Office format (.docx, .xlsx, .pptx).',
		],
		'unsupported_variant' => [
			'Variant of this format that cannot be read',
			'None. The file uses a variant or an encoding Findling cannot read, for example Word 95 or an unusual image encoding.',
		],
		'archive_limit' => [
			'ZIP file over the safety limits',
			'None. ZIP files that are nested too deep, too large, too densely packed or hold too many files are skipped so the container keeps running.',
		],
		'blocked_malicious' => [
			'File blocked as malicious',
			'None. The file carries the signature of an attack (see the detail) and is not read any further, so the container keeps running. Remove or replace the file if it is not meant to be there.',
		],
		'empty_file' => [
			'File is empty',
			'None. The file has 0 bytes.',
		],
		'corrupt' => [
			'File damaged',
			'Check the file outside of Nextcloud and upload it again.',
		],
		'xml_invalid' => [
			'Document structure faulty',
			'Open the document in the program it came from and save it again.',
		],
		'encoding_unknown' => [
			'Character set not recognised',
			'Save the file as UTF-8 and upload it again.',
		],
		'timeout' => [
			'Timed out while reading',
			'The next run tries again.',
		],
		'out_of_memory' => [
			'Not enough memory while reading',
			'The next run tries again. If it happens again, give each document more memory: deploy Findling Backend with a larger FINDLING_EXTRACT_ADDRESS_SPACE_BYTES, for example 1073741824 (1 GiB).',
		],
		'gateway_error' => [
			'File was not retrievable',
			'Nextcloud could not open the file, often because its storage was not available. The nightly comparison tries it again up to three times, and a change to the file tries it at once.',
		],
		// Issue #59, plan 45-18: the content gateway answered 403 with
		// X-Findling-Refusal: policy, a rule keeps every user asked from
		// reading the file. Wording approved by the owner on 2026-11-22.
		'policy_blocked' => [
			'Blocked by a rule',
			'A rule keeps Findling from reading the file as any of the users asked, for example a watermark of Nextcloud Office that applies to the owner as well. The nightly comparison tries it again up to three times, and a change to the file tries it at once.',
		],
		'repeatedly_stuck' => [
			'Stuck repeatedly',
			'Findling does not try this file again. Use the lookup to check whether it opens outside of Nextcloud.',
		],
		'ocr_failed' => [
			'Text recognition failed',
			'The next run tries again.',
		],
		'ocr_unavailable' => [
			'Text recognition not available',
			'The backend could not start Tesseract. Check the log of the External App.',
		],
	];

	/**
	 * The sentence appended to the remedy of ``unreadable`` when the PHP
	 * extension php-smbclient is missing (plan 43-19, addition of 43-18 fix 2).
	 *
	 * Without the extension Nextcloud drives the smbclient program with a
	 * fixed deadline of 20 seconds per operation (icewind/smb Options.php),
	 * and smbclient hands a get on in whole SMB2 read blocks of 8 MiB, so on
	 * a line under roughly 420 KB/s a healthy file misses the deadline and
	 * lands here as unreadable. The remedy is the extension, which the
	 * Nextcloud admin manual strongly recommends, or the timeout option of
	 * the mount, which the web form hides (FLAG_HIDDEN) and only
	 * ``occ files_external:config`` can set. Whether one single file lives on
	 * SMB is not known here, which is why the sentence names SMB storage
	 * itself and stands on its own.
	 */
	private const UNREADABLE_SMB_HINT = 'On SMB storage without the php-smbclient extension, install this extension recommended by Nextcloud, or raise the timeout option of the storage (occ files_external:config).';

	public function __construct(
		private FileStateService $fileStateService,
		private QueueService $queueService,
		private ExAppService $exAppService,
		private ScanStatsService $scanStats,
		private PathResolverService $pathResolver,
		private StorageService $storageService,
		private SettingsService $settingsService,
		private ExclusionService $exclusionService,
		private IAppConfig $appConfig,
		private IUserSession $userSession,
		private ITimeFactory $timeFactory,
		private IL10N $l10n,
		private IDateTimeFormatter $dateTimeFormatter,
		private ParallelSearchService $parallelSearch,
		// Whether file locking keeps the background jobs apart (plan 45-25).
		private LockingCheckService $lockingCheck,
		private IJobList $jobList,
		private LoggerInterface $logger,
		// The local cache that keeps the line about the share identities to
		// one an hour (plan 43-23, A-5). Nothing durable, no appconfig.
		private ICacheFactory $cacheFactory,
		// The probe for the PHP extension php-smbclient, a seam in the shape
		// of the clock and pause closures of BoundedStreamReader: the class is
		// final, the answer of function_exists depends on the host PHP, and
		// the unit test has to drive both branches of the unreadable remedy on
		// a PHP without the extension. Production passes nothing and gets the
		// real probe (plan 43-19).
		private ?\Closure $smbclientProbe = null,
	) {
	}

	/**
	 * Every number of the coverage block, in one structure with fixed keys.
	 *
	 * Fixed and never sparse: a caller that has to ask whether a key exists
	 * ends up writing a default in the template and a second, different default
	 * in the script, and the two disagree on the day it matters. Both consumers
	 * of this method read the same keys and get zero where there is nothing.
	 *
	 * @return array{
	 *     indexed:int, skipped:int, failed:int, excluded:int,
	 *     indexedDisplay:int, scheduled:int, running:int, lastJobRun:int,
	 *     stalledFor:int, runState:string, backendReachable:bool,
	 *     backend:array<string,mixed>, lockstep:array<string,string>,
	 *     coverage:array<string,mixed>, estimate:array<string,mixed>,
	 *     errors:array<string,mixed>, rules:array<string,mixed>,
	 *     profileStored:bool, profileChosen:?string, profileSuggested:?string,
	 *     profileEffective:?string, hardwareCores:?int, hardwareMemory:?int,
	 *     storedPrecision:string, probeSupported:bool, probeRunning:bool,
	 *     probeStep:string, profileCheck:?array<string,mixed>,
	 *     profileEnv:list<array{field:string, value:int, variable:string}>,
	 *     reindexDocuments:int, reindexSecondsInt8:?int, reindexSecondsFp32:?int,
	 *     fp32DownloadBytes:int, parallelSearch:bool, lockingUnshared:bool,
	 *     pause:string, pausedSince:?int, pauseWished:bool
	 * }
	 */
	public function overview(): array {
		$states = $this->fileStateService->counts();
		$queue = $this->queueService->stats();

		// The storages whose rows may enter the figure, from the same source
		// the crawl walks (issue #25). Rows of storages that left the mount
		// list stay in the table, with the reasoning at ScanRecountJob; here
		// they stay out of the denominator, because frozen sightings of an old
		// mount configuration padded it forever and the page answered seven
		// per cent on an instance whose coverage was complete.
		$mounts = [];
		$mountedStorageIds = [];
		foreach ($this->storageService->getMounts() as $mount) {
			$mounts[] = $mount;
			$mountedStorageIds[] = (int)$mount['storage_id'];
		}
		// The roots of the same list, per storage, for the counters per mount
		// of 1.7.2 (issue #64, E-47-10): Team Folders in the root jail share
		// one storage, and the figure of such a storage is the sum of its
		// mounts once each of them is counted through. An inner mount of an
		// overlapping pair is left out there, so its files count once.
		$mountRoots = ScanStatsService::countingRoots(
			$mounts,
			fn (int $storageId, int $rootId): ?string => $this->storageService->knownRootPath($storageId, $rootId),
		);
		// Weg C of 35-DEDUP-NOTIZ (plan 39-01, D-37-03): storages that show
		// one tree, a share mounted once per user, count once. Only with
		// external storages in the crawl, because without them there is no
		// storage of that kind to group. Since 1.6.3 one share under several
		// roots and spellings is one group (plan 43-21), and the identities of
		// that one call also key the documents only this side judged (43-23).
		$shares = $this->settingsService->indexExternalStorage()
			? $this->countingShares($mountedStorageIds)
			: ['groups' => [], 'identities' => [], 'stats' => self::shareIdentityCounters([])];
		$groups = $shares['groups'];
		$scan = $this->scanStats->totals($mountedStorageIds, $groups, $mountRoots);

		$scheduled = (int)($queue['scheduled'] ?? 0);
		$running = (int)($queue['running'] ?? 0);

		$lastJobRun = $this->appConfig->getValueInt(Application::APP_ID, SchedulerJob::LAST_JOB_RUN);
		$now = $this->timeFactory->getTime();

		// The per document count of 1.6.3 (plan 43-05, D-43-07, D-43-11):
		// the container counts every document of the mounted storages once,
		// and the denominator is worked out per share group. Asked first,
		// because its answer decides how the status call below is asked. A
		// container without the route (1.6.2) and an instance above the limits
		// get the figure of 1.6.2, and the page says so (legacyCount); any
		// other failure is the path of 1.6.2 without a word, as before.
		$coverageBody = self::coverageBody($mountedStorageIds, $groups);
		$perDocument = $this->perDocumentCoverage($coverageBody);
		$legacyReason = $perDocument['kind'] === self::PER_DOCUMENT_LEGACY ? $perDocument['reason'] : null;
		$perDocumentHint = $this->perDocumentHintNow($perDocument['kind'], $now);

		if ($perDocument['answer'] !== null) {
			// No leaveOut: the container counts every member of a group
			// itself, so nothing is subtracted afterwards (W9).
			$parameters = [];
			$answer = $this->exAppService->adminGet('/status', $this->userId(), $parameters);
			$backendReachable = $answer !== null;
			$backend = $this->backend($answer);

			$figures = $this->perDocumentFiguresFor($scan, $coverageBody, $backend, $perDocument['answer'], $shares['identities'], $mountRoots);
		} else {
			$refusedByType = $this->fileStateService->countByReason('skipped', 'mime_not_allowed');

			$parameters = self::leaveOutParameters($scan);
			$answer = $this->exAppService->adminGet('/status', $this->userId(), $parameters);
			$backendReachable = $answer !== null;
			$backend = $this->backend($answer);

			// The files refused by type on the storages a group leaves out, asked
			// only when there are any, so an instance without such a group asks
			// exactly what 1.5 asked (plan 39-01).
			$refusedLeftOut = $parameters === []
				? 0
				: $this->fileStateService->countByReason('skipped', 'mime_not_allowed', array_values((array)$scan['leftOutStorageIds']));

			// The denominator of the coverage figure and the file count of the
			// estimate, worked out once in figures() and handed to both subtrees
			// below, after the answer of the container is in: whether the
			// deduplication applies is decided by that answer (plan 39-01).
			$figures = $this->figures($scan, $answer, $parameters, $refusedByType, $refusedLeftOut);
		}
		$indexable = $figures['indexable'];

		// Read BEFORE the remembering below overwrites it. The difference between
		// this figure and the one in the answer is the only evidence this side has
		// that the container is working, and the write two lines down destroys it
		// (DI-05-22, and the whole argument stands at backendProgressAt).
		$rememberedIndexed = $this->settingsService->lastIndexedCount();

		// The one write of this reading method, and it is what makes the size cap
		// honest. The container enforces the cap a second time out of an
		// environment variable it read at start (pitfall 2), so the value it
		// reports is the real ceiling, and the page has to clamp its input at it.
		// Remembering the figure is what keeps that clamp working while the
		// container is down, which is exactly when an admin is looking at this
		// page. SettingsService writes only when the number actually changed, so a
		// page polling every five seconds is not one appconfig write every five
		// seconds.
		if ($backendReachable) {
			$this->settingsService->rememberContainerCap((int)$backend['maxFileBytes']);
			// The second remembered measurement, and the one the banner promises:
			// "the last ones this app recorded" has to exist somewhere for the
			// tile below to hold still while the container is down.
			$this->settingsService->rememberIndexedCount((int)$backend['indexed']);
		}

		// Since when nothing has moved forward, and BOTH halves count as movement.
		// The background job is the half this side can see directly; the indexed
		// counter of the container is the other one, and on the target hardware it
		// is the half that runs longest (DI-05-22).
		$movedAt = max(
			$lastJobRun,
			$this->backendProgressAt($backendReachable, (int)$backend['indexed'], $rememberedIndexed, $now),
		);
		$stalledFor = $movedAt === 0 ? 0 : max(0, $now - $movedAt);

		// The Nextcloud side of the table holds no indexed rows by construction:
		// phase 2 records skips and failures there and nothing else, so the
		// count below is zero on a healthy instance and stays in the answer as
		// the honest zero of this side rather than being hidden.
		$indexed = (int)($states['indexed'] ?? 0);
		$indexedDisplay = $backendReachable ? (int)$backend['indexed'] : $this->settingsService->lastIndexedCount();

		// The profile surface of phase 27 (UI-01). The container half is judged
		// field by field out of the objects profile, probe and model; the
		// Nextcloud half is appconfig through SettingsService, the same reading
		// for the template and for the initial state. The stored verdict is
		// judged again here, because appconfig is writable through occ.
		$answered = $answer ?? [];
		$check = $this->profileCheckView($this->settingsService->profileCheck());
		$chunks = self::nonNegativeInt(self::modelField($answered, 'chunks')) ?? 0;

		// The backup pause of issue #37: the wish out of appconfig, the state
		// out of the status answer. Worked out before the estimate, because in
		// a pause the throughput call has nothing to say (pitfall 6).
		$pauseWished = $this->settingsService->paused();
		$pause = self::pauseState($answer, $pauseWished);

		return self::quietInPause([
			'indexed' => $indexed,
			'skipped' => (int)($states['skipped'] ?? 0),
			'failed' => (int)($states['failed'] ?? 0),
			// Out of the scan counters and not out of findling_file_state: the
			// crawl decides which files it leaves alone, so it is the only side
			// that can count them. Zero until plan 04-08 introduces the
			// exclusion rules and with them the reason code; the tile exists
			// from the first day so that the number cannot appear later as one
			// that grew out of nowhere (IDX-06).
			'excluded' => (int)$scan['excluded'],
			// The one derived value, and it picks instead of adding. Only the
			// container knows how many documents are in the index; with the
			// container silent the last figure this side recorded is what an
			// admin gets, together with the banner that says exactly that. The
			// record is the remembered count above, never the state table: that
			// side holds no indexed rows by construction, and reading it here
			// made the tile jump to zero the moment the container went silent.
			'indexedDisplay' => $indexedDisplay,
			'scheduled' => $scheduled,
			'running' => $running,
			'lastJobRun' => $lastJobRun,
			// How long ago EITHER half last moved, which is what the sentence on
			// the page says word for word since plan 05-20. The background job
			// alone was the measure before, and during a long OCR pass that is the
			// half which legitimately stands still (DI-05-22).
			'stalledFor' => $stalledFor,
			'runState' => $this->runState($lastJobRun, $stalledFor, $scheduled, $running),
			'backendReachable' => $backendReachable,
			'backend' => $backend,
			// The lockstep verdict of D-11, out of the same answer and without a
			// second call. It is not part of ``backend`` on purpose: everything
			// under that key is a number or a flag the container measured, and
			// this is a comparison between the container and this app, with the
			// two versions it was made from. The page renders the state and the
			// two numbers; nothing here decides what happens to the search,
			// which is ExAppService and the search provider.
			'lockstep' => $this->exAppService->lockstep($answer),
			'coverage' => $this->coverage(
				$figures['scan'],
				$figures['backend'],
				$backendReachable,
				$indexable,
				$figures['refusedByType'],
				$this->settingsService->indexExternalStorage(),
				($scheduled + $running) === 0,
				(int)($states['failed'] ?? 0),
				$figures['deduplicated'],
				$this->rulesPendingNow(),
				$figures['perDocument'],
				$figures['counting'],
				$figures['notReadable'],
				$legacyReason,
				$perDocumentHint,
				$shares['stats'],
			),
			'estimate' => $this->estimate($figures['scan'], $figures['backend'], $backendReachable, $indexable, $scheduled + $running, $pause === self::PAUSE_RUNNING),
			'errors' => $this->errors(),
			'rules' => $this->rules(),
			// The four limits per file, read only (POL-01, plan 33-06).
			'limits' => self::limits($this->settingsService->containerCap(), $backend, $answered),
			// Whether an admin ever stored a profile: "nothing chosen yet" and
			// "economy chosen" are two different lines (Z1, Z2).
			'profileStored' => $this->settingsService->profileStored(),
			// The profile this app stored, read out of appconfig and not out of
			// the container: the container reads the key once a round, so its
			// "chosen" lags behind a save, and the select and the downward rule
			// must start from what was saved (found live in plan 27-15).
			'profileSaved' => $this->settingsService->profile(),
			// What the container read last; only the comparison chosen against
			// in force (Z14) uses it.
			'profileChosen' => self::profileName(self::profileField($answered, 'chosen')),
			'profileSuggested' => self::profileName(self::profileField($answered, 'suggested')),
			'profileEffective' => self::profileName(self::profileField($answered, 'effective')),
			'hardwareCores' => self::hardwareCores($answered),
			'hardwareMemory' => self::hardwareMemory($answered),
			// An unreadable stored precision counts as int8, the same rule as
			// SettingsService::needsProbe, so the page never offers a way that
			// the write route refuses.
			'storedPrecision' => $this->settingsService->modelPrecision() ?? 'int8',
			// A container without the object probe cannot run the check (Z15).
			'probeSupported' => self::probeField($answered, 'supported') === true,
			'probeRunning' => self::probeField($answered, 'running') === true,
			'probeStep' => self::stepCode(self::probeField($answered, 'step')),
			'profileCheck' => $check,
			'profileEnv' => self::profileEnv($answered),
			// D-27-03, D-27-18: the document count always, the duration only out
			// of a rate a probe of this box measured, never out of a constant.
			'reindexDocuments' => $indexedDisplay,
			'reindexSecondsInt8' => self::reindexSeconds($chunks, self::checkRate($check, 'rateInt8')),
			'reindexSecondsFp32' => self::reindexSeconds($chunks, self::checkRate($check, 'rateFp32')),
			'fp32DownloadBytes' => self::FP32_DOWNLOAD_BYTES,
			// UMST-02: an app of the full text search framework is enabled for
			// anyone, so results can appear twice in the search bar. Rendered by
			// the template only; the script leaves the banner alone, because the
			// apps are switched on the apps page and the admin reloads after it.
			'parallelSearch' => $this->parallelSearch->active(),
			// Plan 45-25 (I-45-23-03, I-45-23-04): the locks of the server live
			// in a cache that only one PHP process sees, so cron and the refill
			// route do not keep each other apart. Rendered by the template only,
			// like parallelSearch: the value changes with config.php alone.
			'lockingUnshared' => $this->lockingCheck->unshared(),
			// The backup pause (issue #37, D-41-01, D-41-06): the state out of
			// the closed set plus "unsupported", the moment "paused" was
			// reached, and the stored wish, which decides what the switch says.
			'pause' => $pause,
			'pausedSince' => self::pausedSince($answer, $pause),
			'pauseWished' => $pauseWished,
		], $pause);
	}

	/**
	 * The state of the backup pause as the page shows it (issue #37).
	 *
	 * A word of the closed set the backend sends is passed through, compared
	 * strictly; any other value of the field is "unknown", never a cast and
	 * never container text on the page (T-41-27). Without the field the stored
	 * wish decides: with a wish it is a backend before 1.6.2 that ignores it,
	 * "unsupported" (pitfall 3); without one nothing is paused. A backend that
	 * did not answer at all is no old backend, so a wish then reads "unknown".
	 *
	 * @param array<mixed>|null $answer the decoded status answer, or null when there was none
	 */
	public static function pauseState(?array $answer, bool $wished): string {
		if ($answer === null) {
			return $wished ? self::PAUSE_UNKNOWN : self::PAUSE_RUNNING;
		}
		if (!array_key_exists('pause', $answer)) {
			return $wished ? self::PAUSE_UNSUPPORTED : self::PAUSE_RUNNING;
		}
		$value = $answer['pause'];

		return is_string($value) && in_array($value, self::PAUSE_STATES, true) ? $value : self::PAUSE_UNKNOWN;
	}

	/**
	 * The epoch second the pause was reached, only in the state "paused" and
	 * only as a non negative integer, otherwise null.
	 *
	 * @param array<mixed>|null $answer
	 */
	public static function pausedSince(?array $answer, string $pause): ?int {
		if ($pause !== self::PAUSE_PAUSED || $answer === null) {
			return null;
		}

		return self::nonNegativeInt($answer['pausedSince'] ?? null);
	}

	/**
	 * The overview with what a pause makes false taken out (pitfall 6).
	 *
	 * In the pause the queue stands still on purpose, and the PHP crawl jobs
	 * keep filling it, because they write only into the Nextcloud database and
	 * never touch the volume (D-41-21). So the time left would be a figure of
	 * a run that does not run, the sentence about a silent content gateway
	 * would name an outage that is a pause, and the stall verdict would blame
	 * a standstill somebody asked for. The three go; every count of the crawl
	 * and of the Nextcloud side stays as it was. "idle" and "never run" say
	 * nothing a pause makes false and stay too. While nothing is paused the
	 * overview passes through untouched.
	 *
	 * @param array<string,mixed> $overview
	 * @return array<string,mixed>
	 */
	public static function quietInPause(array $overview, string $pause): array {
		if ($pause === self::PAUSE_RUNNING) {
			return $overview;
		}

		if (is_array($overview['estimate'] ?? null)) {
			$overview['estimate']['secondsLeft'] = null;
		}
		if (is_array($overview['backend'] ?? null)) {
			$overview['backend']['gatewayUnavailableSince'] = null;
			// The wait of the comparison run (issue #25, F2): a backup pause
			// holds that run on purpose, so the note would blame the queue.
			$overview['backend']['reconcileHeldSince'] = null;
		}
		$runState = $overview['runState'] ?? null;
		if ($runState === self::RUN_RUNNING || $runState === self::RUN_STALLED) {
			$overview['runState'] = self::RUN_PAUSED;
		}

		return $overview;
	}

	/**
	 * The stored verdict of the last probe, judged field by field, or null.
	 *
	 * appconfig is writable through occ, so the stored array is untrusted input
	 * like the container answer (T-27-25): profile, precision and verdict have
	 * to be words of their sets or the whole verdict is dropped, a cause outside
	 * its set becomes the empty string, numbers outside their key set or of
	 * another type are left out, and the two flags are true only as real
	 * booleans. ``atText`` is formatted on this side, in the language of the
	 * admin; ``at`` stays the epoch second.
	 *
	 * @param array<mixed>|null $stored
	 * @return array<string,mixed>|null
	 */
	private function profileCheckView(?array $stored): ?array {
		$check = self::judgedCheck($stored);
		if ($check === null) {
			return null;
		}

		$check['atText'] = $check['at'] > 0 ? $this->dateTimeFormatter->formatDateTime($check['at']) : '';

		return $check;
	}

	/**
	 * The judgement of profileCheckView() without the date formatting, static
	 * and public for the reason coverageShare() is: it is the judgement and
	 * nothing else.
	 *
	 * @param array<mixed>|null $stored
	 * @return array{profile:string, precision:string, verdict:string, cause:string, numbers:array<string,int>, at:int, committed:bool, fp32Deleted:bool}|null
	 */
	public static function judgedCheck(?array $stored): ?array {
		if ($stored === null) {
			return null;
		}

		$profile = self::profileName($stored['profile'] ?? null);
		$precision = self::precision($stored['precision'] ?? null);
		$verdict = $stored['verdict'] ?? null;
		if ($profile === null || $precision === null || !is_string($verdict) || !in_array($verdict, self::PROBE_VERDICTS, true)) {
			return null;
		}

		$cause = $stored['cause'] ?? null;
		$numbers = [];
		$rawNumbers = $stored['numbers'] ?? null;
		if (is_array($rawNumbers)) {
			foreach (self::PROBE_NUMBERS as $key) {
				$value = self::nonNegativeInt($rawNumbers[$key] ?? null);
				if ($value !== null) {
					$numbers[$key] = $value;
				}
			}
		}

		return [
			'profile' => $profile,
			'precision' => $precision,
			'verdict' => $verdict,
			'cause' => is_string($cause) && in_array($cause, self::PROBE_CAUSES, true) ? $cause : '',
			'numbers' => $numbers,
			'at' => self::nonNegativeInt($stored['at'] ?? null) ?? 0,
			'committed' => ($stored['committed'] ?? null) === true,
			'fp32Deleted' => ($stored['fp32Deleted'] ?? null) === true,
		];
	}

	/**
	 * One measured rate of a judged verdict, or null when the probe did not
	 * measure it.
	 *
	 * @param array<string,mixed>|null $check
	 */
	public static function checkRate(?array $check, string $key): ?int {
		if ($check === null || !is_array($check['numbers'] ?? null)) {
			return null;
		}

		return self::nonNegativeInt($check['numbers'][$key] ?? null);
	}

	/**
	 * How long a rebuild of the vector track takes, in whole seconds, or null.
	 *
	 * ``$rateMilli`` is the rate a probe of this box measured, in thousandths of
	 * a chunk per second (probe.py numbers rateInt8, rateFp32). Without such a
	 * rate there is no honest figure, and the page shows the short form of the
	 * reindex line instead of a guess (D-27-03, D-27-18). Rounded up, so a
	 * rebuild is never announced as shorter than it takes.
	 */
	public static function reindexSeconds(int $chunks, ?int $rateMilli): ?int {
		if ($rateMilli === null || $rateMilli <= 0 || $chunks < 0) {
			return null;
		}

		return intdiv($chunks * 1000 + $rateMilli - 1, $rateMilli);
	}

	/**
	 * The values an admin variable of the container overrules, one entry each
	 * (D-27-14).
	 *
	 * Only the four fields of ENV_VARIABLES, only with the source "env" and only
	 * with a non negative integer value; the variable name comes out of the map
	 * and never out of the answer.
	 *
	 * @param array<mixed> $answer
	 * @return list<array{field:string, value:int, variable:string}>
	 */
	public static function profileEnv(array $answer): array {
		$values = self::profileField($answer, 'values');
		$sources = self::profileField($answer, 'sources');
		if (!is_array($values) || !is_array($sources)) {
			return [];
		}

		$lines = [];
		foreach (self::ENV_VARIABLES as $field => $variable) {
			$wire = self::ENV_WIRE_KEYS[$field];
			$value = self::nonNegativeInt($values[$wire] ?? null);
			if (($sources[$wire] ?? null) === 'env' && $value !== null) {
				$lines[] = ['field' => $field, 'value' => $value, 'variable' => $variable];
			}
		}

		return $lines;
	}

	/**
	 * The four limits per file of the block "Limits per file", read only
	 * (POL-01, plan 33-06).
	 *
	 * One entry each, with the value, the deploy option that sets it and whether
	 * the page shows the line. Every value comes out of a reading that already
	 * exists, so no limit is judged twice:
	 *
	 * - ``file`` is the ceiling of the container, SettingsService::containerCap(),
	 *   the same figure as ``rules.maxFileBytesCeiling`` and not the value of the
	 *   field "Largest file to read". It is remembered, so the line stays while
	 *   the container is down, and it is always shown.
	 * - ``address_space`` and ``cells`` are the optional counters of backend().
	 *   A container of 1.4.x leaves them out, the value is null and the line
	 *   hidden, never a limit of nought.
	 * - ``pages`` is ``profile.values.ocrMaxPages`` with its source, the reading
	 *   profileEnv() makes for the env lines. With the source "profile" the entry
	 *   names the profile in force, because the sentence on the page says which
	 *   profile the number comes from; without a known source or profile the
	 *   line stays hidden.
	 *
	 * Nothing here is writable: the four are deploy options, and the page names
	 * the way to change them instead of offering a field (REQUIREMENTS.md, out of
	 * scope "Grenzwerte in der UI editierbar").
	 *
	 * @param array<string,mixed> $backend the judged view of backend()
	 * @param array<mixed> $answer the decoded status answer, or an empty array
	 * @return array{
	 *     file:array{value:int, variable:string, shown:bool},
	 *     address_space:array{value:int|null, variable:string, shown:bool},
	 *     cells:array{value:int|null, variable:string, shown:bool},
	 *     pages:array{value:int|null, variable:string, shown:bool, source:string, profile:string}
	 * }
	 */
	public static function limits(int $ceiling, array $backend, array $answer): array {
		$addressSpace = self::nonNegativeInt($backend['extractAddressSpaceBytes'] ?? null);
		$cells = self::nonNegativeInt($backend['maxCells'] ?? null);

		$values = self::profileField($answer, 'values');
		$sources = self::profileField($answer, 'sources');
		$pages = is_array($values) ? self::nonNegativeInt($values['ocrMaxPages'] ?? null) : null;
		$source = is_array($sources) ? ($sources['ocrMaxPages'] ?? null) : null;
		$source = is_string($source) && in_array($source, self::LIMIT_PAGE_SOURCES, true) ? $source : '';
		$profile = self::profileName(self::profileField($answer, 'effective')) ?? '';
		$pagesShown = $pages !== null && ($source === 'env' || ($source === 'profile' && $profile !== ''));

		return [
			'file' => ['value' => max(0, $ceiling), 'variable' => self::LIMIT_VARIABLES['file'], 'shown' => true],
			'address_space' => ['value' => $addressSpace, 'variable' => self::LIMIT_VARIABLES['address_space'], 'shown' => $addressSpace !== null],
			'cells' => ['value' => $cells, 'variable' => self::LIMIT_VARIABLES['cells'], 'shown' => $cells !== null],
			'pages' => [
				'value' => $pages,
				'variable' => self::LIMIT_VARIABLES['pages'],
				'shown' => $pagesShown,
				'source' => $pagesShown ? $source : '',
				'profile' => $pagesShown && $source === 'profile' ? $profile : '',
			],
		];
	}

	/**
	 * The whole cores the container detected, or null.
	 *
	 * @param array<mixed> $answer
	 */
	public static function hardwareCores(array $answer): ?int {
		$hardware = self::profileField($answer, 'hardware');

		return is_array($hardware) ? self::nonNegativeInt($hardware['coresWhole'] ?? null) : null;
	}

	/**
	 * The memory of the box in bytes, or null.
	 *
	 * The smaller of the container limit and the physical memory, the figure the
	 * suggestion of the container is made from (findling.hardware
	 * threshold_memory_bytes), so the line "Detected" and the suggestion next to
	 * it speak about the same box.
	 *
	 * @param array<mixed> $answer
	 */
	public static function hardwareMemory(array $answer): ?int {
		$hardware = self::profileField($answer, 'hardware');
		if (!is_array($hardware)) {
			return null;
		}

		$known = array_values(array_filter(
			[
				self::nonNegativeInt($hardware['memoryLimitBytes'] ?? null),
				self::nonNegativeInt($hardware['memoryTotalBytes'] ?? null),
			],
			static fn (?int $value): bool => $value !== null,
		));

		return $known === [] ? null : min($known);
	}

	/**
	 * The four switches of ADM-04 as they are in force, plus the ceiling of the
	 * cap.
	 *
	 * Public because two callers need exactly this and nothing else: the page
	 * renders it, and the write route answers with it so that the form can show
	 * the value that HOLDS rather than the one that was typed. Everything else on
	 * the page is a measurement; these five fields are the only ones an admin can
	 * change.
	 *
	 * ``maxFileBytesCeiling`` is the upper bound of the input field, and it is a
	 * figure of the container rather than of this app. For more than that,
	 * ``FINDLING_MAX_FILE_BYTES`` has to be raised, and it is a deploy option:
	 * AppAPI 34 cannot change it after the deploy, so the way is an unregister
	 * without ``--rm-data`` and a deploy with the new value (plan 33-06, finding
	 * B3). The variable is read at start and ``settings()`` is lru_cached over
	 * it. Naming the ceiling is what keeps this
	 * page from showing a cap the container would ignore (pitfall 2, T-04-50);
	 * without it the field would accept a hundred megabytes, the crawl would queue
	 * an eighty megabyte PDF, and the container would answer
	 * skipped(too_large) next to a page claiming the file was within the limit.
	 *
	 * The exclusions come out of ExclusionService and are therefore normalised,
	 * which matters for the second way in: a list written by
	 * ``occ config:app:set`` is shown here the way it will be compared, not the
	 * way it was typed.
	 *
	 * ``cleanupLatencyHours`` and ``restartCommand`` are the two fields the page
	 * needs in order to name the one thing this phase cannot make immediate. A new
	 * exclusion clears the index while the admin is still on the page, because the
	 * expansion job starts within a cron round. Taking an exclusion BACK heals
	 * itself and does so slowly: the files are enumerated again, but they are
	 * picked up by the comparison run, and that run holds itself back for as long
	 * as this figure says. Saying so is the point of this phase; leaving it out
	 * would have an admin remove a prefix, reload the page and see nothing happen,
	 * with no way of telling waiting from broken. The command is the way to skip
	 * the wait, and it is the same one the reindex banner names.
	 *
	 * The patterns of D-30-01 come out of ExclusionService as well, normalised
	 * for the same reason (plan 33-05). The four bounds of the two lists travel
	 * with them, read from the constants of ExclusionService, so the page judges
	 * a too long or a surplus entry against the numbers the server judges with
	 * and names them in its sentence, instead of carrying a second copy of them.
	 *
	 * ``excludedExternalMounts`` carries the ids of the admin mounts kept out of
	 * the index (EXCL-04, plan 45-03), ids only. The mount points and the
	 * backends travel in the rendered form of Settings\Admin and never here,
	 * because this answer reaches the initial state and the poll of five
	 * seconds (T-45-12).
	 *
	 * @return array{
	 *     exclusions:list<string>, exclusionPatterns:list<string>,
	 *     maxPrefixes:int, maxPrefixLength:int, maxPatterns:int, maxPatternLength:int,
	 *     maxFileBytes:int, maxFileBytesCeiling:int,
	 *     indexTeamFolders:bool, indexExternalStorage:bool,
	 *     excludedExternalMounts:list<int>,
	 *     cleanupLatencyHours:int, restartCommand:string
	 * }
	 */
	public function rules(): array {
		return [
			'exclusions' => $this->exclusionService->prefixes(),
			'exclusionPatterns' => $this->exclusionService->patterns(),
			'maxPrefixes' => ExclusionService::MAX_PREFIXES,
			'maxPrefixLength' => ExclusionService::MAX_PREFIX_LENGTH,
			'maxPatterns' => ExclusionService::MAX_PATTERNS,
			'maxPatternLength' => ExclusionService::MAX_PATTERN_LENGTH,
			'maxFileBytes' => $this->settingsService->maxFileBytes(),
			'maxFileBytesCeiling' => $this->settingsService->containerCap(),
			'indexTeamFolders' => $this->settingsService->indexTeamFolders(),
			'indexExternalStorage' => $this->settingsService->indexExternalStorage(),
			'excludedExternalMounts' => $this->settingsService->excludedExternalMounts(),
			'cleanupLatencyHours' => self::RECONCILE_INTERVAL_HOURS,
			'restartCommand' => self::RESTART_COMMAND,
		];
	}

	/**
	 * One file, one state, one reason: the precedence rule over three sources.
	 *
	 * ADM-02, and the technical core of this phase. A file holds its state in up
	 * to three places and in none of them completely. ``findling_queue`` knows
	 * what is waiting and what is running. ``findling_file_state`` knows what was
	 * skipped or failed, with a reason, and it survives a switched off container.
	 * The ``files`` table inside the container knows what is indexed, whether OCR
	 * ran and whether a tombstone lies on the row. The three contradict each
	 * other legitimately, which is why this is a merge with a fixed order and not
	 * a summary: without an order the page shows both answers and the
	 * administrator knows less than before.
	 *
	 * Six stages, from "is true now" to "was true then", first answer wins, one
	 * named method each so that the order is readable in the code rather than
	 * being an emergent property of a long conditional:
	 *
	 * 1. Does the file exist at all? Nothing means unknown, and a tombstone in
	 *    the container then means it really was deleted.
	 * 2. Does it break a rule of TODAY, computed live and out of no database row?
	 *    This stage has to be live, because ``mime_not_allowed`` is never written:
	 *    the crawl filters the mimetype inside its query and therefore never sees
	 *    an unsuitable file, and the event listener returns without a verdict
	 *    (pitfall 1). Writing a row per excluded file instead would be two
	 *    hundred thousand rows on one excluded archive folder for an answer that
	 *    follows from four comparisons.
	 * 3. Is there a queue row? Then it is waiting or being worked on right now.
	 * 4. Is there a verdict on this side? That is the one that survives a stopped
	 *    container.
	 * 5. Is there a verdict in the container? Only there does "it is findable"
	 *    exist.
	 * 6. None of that? Then the file keeps every rule, nothing has judged it and
	 *    nothing is waiting for it, so the crawl has not reached it yet. That is
	 *    ``pending_crawl`` and it is a state with a name, not an absence.
	 *
	 * Degradation. When stage five falls out, the page SAYS so: backendReachable
	 * is false and the note names it. "The state is unknown right now because the
	 * backend does not answer" is honest, "not indexed" would be the lie that the
	 * predecessor of this app was known for, and it is never claimed here.
	 *
	 * A tombstone is read as a deletion only after stage one has confirmed that
	 * no cache entry is left (pitfall 6). The clearing after an exclusion is
	 * mechanically a deletion in the container and semantically none: the file
	 * lies untouched on the disk. So a file that exists and keeps the rules is
	 * ``pending_crawl`` with the note that it was indexed and will be picked up
	 * again, and never "gone".
	 *
	 * No text excerpt, ever. A snippet is file content, it stays bound to SRCH-02
	 * where it is only built for a hit that already survived the permission
	 * recheck, and blurring that line here is the way an administration tool
	 * turns into a content leak. The container reports a character count and this
	 * method does not even pass that on: a number could be shown, a text could
	 * not, and the shortest way to keep the two apart is to carry neither.
	 *
	 * @return array{
	 *     found:bool, fileId:int, path:string, reference:string, uid:string, trashed:bool,
	 *     shares:int, state:string, reason:string, label:string, remedy:string,
	 *     errorClass:string, checkedAt:int, backendReachable:bool, note:string
	 * }
	 */
	public function diagnose(string $input, string $userId): array {
		$resolved = $this->pathResolver->resolve($input);
		$fileId = $resolved['fileId'] ?? null;
		if ($fileId === null) {
			// Nothing was asked of the container, so nothing was missed either:
			// this answer comes entirely from this side and does not depend on a
			// container being up. Reporting it as unreachable would raise an
			// outage banner for an input that was simply not a file.
			return $this->diagnosis(0, null, true, []);
		}

		$facts = $this->pathResolver->inspect($fileId);

		// Asked once, ahead of the chain, and handed to the two stages that need
		// it. Stage one needs the tombstone in order to tell "was indexed, is
		// deleted" from "never seen", and stage five needs the verdict; two calls
		// for one lookup would be a second round trip for the same answer.
		// The identity of the call travels in from the caller and is not read out
		// of the session here. The route of the container reads no identity at
		// all, but exAppRequest demands one and AppAPI signs the header with it,
		// and a service that reached for the session itself would answer
		// differently depending on who happened to be logged in when it ran.
		$answer = $this->exAppService->adminGet('/diagnose', $userId, ['fileId' => $fileId]);
		$reachable = $answer !== null;
		$container = $this->containerVerdict($answer);

		$verdict = $this->stageOneDoesItExist($facts, $container)
			?? $this->stageTwoRulesOfToday($facts)
			?? $this->stageThreeWorkStock($fileId)
			?? $this->stageFourVerdictOfThisSide($fileId)
			?? $this->stageFiveVerdictOfTheContainer($container, $reachable)
			?? $this->stageSixNotSeenYet($container);

		// The class of the reader error belongs to a failed verdict of the
		// container, the signature code to a skipped one (D-29-09, D-36-03),
		// and to nothing else. Shown only when the card and the container say
		// the same, so that a class of an earlier attempt never stands next to
		// a verdict it did not cause.
		$verdict['errorClass'] = self::detailOfVerdict($verdict, $container);

		if ($resolved['namedUserMayNotRead'] ?? false) {
			// The admin typed a user in front of the path who may not open the
			// file, and the card answers about the file anyway, found through
			// another member of its Team Folder or reached without the read bit
			// (issue #14). Saying so keeps the card from reading as "this user
			// can open it". The sentence names nobody: the user is the one the
			// admin typed, and the member who could read it stays unnamed.
			$hint = $this->l10n->t('The user named in front of the path may not open this file. The diagnosis is about the file itself.');
			$note = is_string($verdict['note'] ?? null) ? $verdict['note'] : '';
			$verdict['note'] = $note === '' ? $hint : $note . ' ' . $hint;
		}

		return $this->diagnosis($fileId, $facts, $reachable, $verdict);
	}

	/**
	 * The fifteen keys of a diagnosis, never sparse and never partial.
	 *
	 * Same rule as overview(): a caller that has to ask whether a key exists ends
	 * up writing one default in the template and a different one in the script,
	 * and the two disagree on the day it matters. Everything the stages did not
	 * fill is an empty string, a nought or false, and the state falls back to
	 * unknown rather than to an empty string, because the card has a chip for
	 * unknown and none for nothing.
	 *
	 * @param array{uid:string,path:string,reference:string,shares:int,trashed:bool,storageId:int,mime:string,size:int,internalPath:string}|null $facts
	 * @param array<string,mixed> $verdict whatever the stage that answered filled in
	 * @return array{
	 *     found:bool, fileId:int, path:string, reference:string, uid:string, trashed:bool,
	 *     shares:int, state:string, reason:string, label:string, remedy:string,
	 *     errorClass:string, checkedAt:int, backendReachable:bool, note:string
	 * }
	 */
	private function diagnosis(int $fileId, ?array $facts, bool $reachable, array $verdict): array {
		return [
			'found' => $facts !== null,
			'fileId' => max(0, $fileId),
			// The path is the one field of this answer that a user wrote, and it
			// leaves this method exactly as the mount cache spelled it. The
			// template prints it with the escaping printer and the script writes
			// it into a text node, so there is no third rule for it here.
			'path' => is_string($facts['path'] ?? null) ? $facts['path'] : '',
			// The spelling the lookup takes back, built by PathResolverService
			// and printed by the card as it is (issue #14, review): the script
			// used to put uid/files/ in front of the path itself and doubled it
			// for a file outside the files folder.
			'reference' => is_string($facts['reference'] ?? null) ? $facts['reference'] : '',
			'uid' => is_string($facts['uid'] ?? null) ? $facts['uid'] : '',
			'trashed' => ($facts['trashed'] ?? false) === true,
			'shares' => is_int($facts['shares'] ?? null) ? max(0, $facts['shares']) : 0,
			'state' => is_string($verdict['state'] ?? null) && $verdict['state'] !== ''
				? $verdict['state']
				: self::STATE_UNKNOWN,
			'reason' => is_string($verdict['reason'] ?? null) ? $verdict['reason'] : '',
			'label' => is_string($verdict['label'] ?? null) ? $verdict['label'] : '',
			'remedy' => is_string($verdict['remedy'] ?? null) ? $verdict['remedy'] : '',
			'errorClass' => self::errorClass($verdict),
			'checkedAt' => is_int($verdict['checkedAt'] ?? null) ? max(0, $verdict['checkedAt']) : 0,
			'backendReachable' => $reachable,
			'note' => is_string($verdict['note'] ?? null) ? $verdict['note'] : '',
		];
	}

	/**
	 * Stage one: does this file exist on this instance at all?
	 *
	 * Null means "yes, carry on with the next stage". An answer means the file
	 * has no cache entry and no mount row any more, so it is either deleted or a
	 * file id that never existed, and those two are one answer on purpose: three
	 * distinguishable answers here would make this field a way of probing the
	 * instance.
	 *
	 * The one thing that can be added is a tombstone in the container. With the
	 * absence of the cache entry confirmed HERE, and only here, the mark may be
	 * read as a deletion, which is what makes "it was indexed and has since been
	 * deleted" an honest sentence instead of the misreading of pitfall 6.
	 *
	 * @param array{uid:string,path:string,reference:string,shares:int,trashed:bool,storageId:int,mime:string,size:int,internalPath:string}|null $facts
	 * @param array<string,mixed> $container
	 * @return array<string,mixed>|null
	 */
	private function stageOneDoesItExist(?array $facts, array $container): ?array {
		if ($facts !== null) {
			return null;
		}

		$deletedAt = is_int($container['deletedAt'] ?? null) ? max(0, $container['deletedAt']) : 0;
		if ($deletedAt > 0) {
			return [
				'state' => self::STATE_UNKNOWN,
				'checkedAt' => $deletedAt,
				'note' => $this->l10n->t('This file was indexed and has since been deleted. It is out of the index with it.'),
			];
		}

		return ['state' => self::STATE_UNKNOWN];
	}

	/**
	 * Stage two: does the file break a rule that applies today?
	 *
	 * Computed live, out of the file and the rules, and out of no database row at
	 * all. That is not an optimisation, it is the only way this stage can be
	 * right for the files it is asked about most: this side never writes
	 * ``mime_not_allowed`` itself, because the crawl filters the mimetype inside
	 * its query and never sees an unsuitable file, and the event listener returns
	 * without writing a verdict (pitfall 1). A file of an unsupported type
	 * therefore has no row from this half at all, and an admin who asks about it
	 * would be told "not seen yet" for a file that will never be seen.
	 *
	 * Since plan 05-11 the container writes such a row for the files that reach
	 * it and are refused by ITS allowlist, which is stricter than the query of
	 * the crawl (DI-04-03). That does not move this stage: it stands ahead of the
	 * stored verdict on purpose, it answers with the same code out of the same
	 * table, and it answers it for files that never reached the container as
	 * well. A rule of today beats a row from yesterday, and where both exist they
	 * say the same sentence.
	 *
	 * Four comparisons and their order is the order of certainty: where the file
	 * lies decides more than what it is, and what it is decides more than how
	 * large it is.
	 *
	 * @param array{uid:string,path:string,reference:string,shares:int,trashed:bool,storageId:int,mime:string,size:int,internalPath:string} $facts
	 * @return array<string,mixed>|null
	 */
	private function stageTwoRulesOfToday(array $facts): ?array {
		if ($facts['trashed'] === true) {
			// A file in the trash bin still has a cache entry, so it resolves and
			// looks perfectly ordinary. The search drops it on purpose (phase 3,
			// D-10), and saying so is a diagnosis rather than a detail: without
			// this branch the file would fall through to "not seen yet", which
			// would be a promise that it is about to be indexed.
			return [
				'state' => self::STATE_EXCLUDED,
				'label' => $this->l10n->t('In the trash bin'),
				'remedy' => $this->l10n->t('Restore the file. The next comparison run picks it up.'),
			];
		}

		if ($facts['storageId'] > 0 && !$this->storageService->isIndexedStorage($facts['storageId'])) {
			return [
				'state' => self::STATE_EXCLUDED,
				'label' => $this->l10n->t('Storage is not indexed'),
				'remedy' => $this->l10n->t('Findling reads the home directories of your users. Team Folders and external storage are settings of their own.'),
			];
		}

		if ($facts['mime'] === self::MIME_FOLDER) {
			// A folder resolves like any other node and has no state of its own,
			// and it is the input an administrator produces by pasting a path one
			// segment short. Without this branch the answer would be "file type
			// not supported", which is true of the mimetype and useless as an
			// answer to what was actually asked.
			return [
				'state' => self::STATE_EXCLUDED,
				'label' => $this->l10n->t('This is a folder'),
				'remedy' => $this->l10n->t('Enter the path of a file. A folder has no state of its own.'),
			];
		}

		if ($facts['mime'] !== '' && !in_array($facts['mime'], StorageService::ALLOWED_MIMETYPES, true)) {
			return $this->reasonVerdict('skipped', 'mime_not_allowed');
		}

		if ($facts['size'] > $this->settingsService->maxFileBytes()) {
			// The cap IN FORCE and not the constant. This stage is "does the file
			// break a rule of today", and a rule of today is what an admin set
			// today: reading the code default here would tell somebody who just
			// raised the cap that their file is still too large, which is the
			// contradiction between page and behaviour that this phase exists to
			// remove.
			return $this->reasonVerdict('skipped', 'too_large');
		}

		return $this->excludedByAPrefix($facts['storageId'], $facts['internalPath']);
	}

	/**
	 * The exclusion prefix test of this stage, and the last comparison of it.
	 *
	 * It answers with ``skipped(excluded)``, so the label and the remedy come out
	 * of the same closed table every other reason uses and the card reads
	 * "Excluded by a rule" with "Remove the matching entry under Excluded
	 * folders" underneath. No row anywhere says so: this is the one verdict of
	 * the app that is worked out at the moment it is asked, because a row per
	 * excluded file would be two hundred thousand writes on one archive folder
	 * and every one of them wrong again the moment the rule is taken back.
	 *
	 * The internal path and the storage go in, and not the display path, which is
	 * the hazard plan 04-08 wrote down when it left this body empty:
	 * ExclusionService::mountRelativePathInStorage is the one place that turns
	 * them into the space the crawl compares in, so a Team Folder file is judged
	 * by the rule that really applies to it rather than by its mount point name.
	 *
	 * Where this stands in the order is the sharp edge of pitfall 6. Stage one has
	 * already established that the file EXISTS, so an excluded file is reported as
	 * excluded even when the container carries a tombstone for it, and that
	 * tombstone is the clearing this rule caused rather than a deletion of the
	 * file. Only stage one, where no cache entry was found at all, may read a
	 * tombstone as "was indexed and has since been deleted", and a file that keeps
	 * every rule and carries one is ``pending_crawl`` with the note that it was
	 * indexed before (stage six).
	 *
	 * @return array<string,mixed>|null
	 */
	private function excludedByAPrefix(int $storageId, string $internalPath): ?array {
		$relative = $this->exclusionService->mountRelativePathInStorage($storageId, $internalPath);
		if ($relative === null || !$this->exclusionService->isExcluded($relative)) {
			return null;
		}

		return $this->reasonVerdict('skipped', 'excluded');
	}

	/**
	 * Stage three: is this file in the work stock right now?
	 *
	 * Read through QueueService and not over the HTTP routes of the queue: those
	 * carry the ExApp attribute and are unreachable from an admin session.
	 *
	 * Waiting and running are told apart by the remaining claim time and not by
	 * the lock column being empty, because a free row is marked with the epoch
	 * rather than with NULL and a claim that ran past its timeout is free again
	 * without anybody having written to it. The remaining time is also the one
	 * number worth showing here: an administrator who sees "being processed" wants
	 * to know how long that may still be true before something is wrong.
	 *
	 * @return array<string,mixed>|null
	 */
	private function stageThreeWorkStock(int $fileId): ?array {
		$row = $this->queueService->forFile($fileId);
		if ($row === null) {
			return null;
		}

		$attempts = max(0, $row['retries']);
		$note = $attempts > 0
			? $this->l10n->t('Attempts so far: %s', [(string)$attempts])
			: '';

		if ($row['running']) {
			return [
				'state' => self::STATE_PROCESSING,
				'label' => $this->l10n->t('Being processed'),
				'remedy' => $this->l10n->n(
					'A worker holds this file. The claim runs out in %n second if nothing acknowledges it.',
					'A worker holds this file. The claim runs out in %n seconds if nothing acknowledges it.',
					$row['secondsLeft'],
				),
				'note' => $note,
			];
		}

		return [
			'state' => self::STATE_QUEUED,
			'label' => $this->l10n->t('Waiting in the queue'),
			'remedy' => $this->l10n->t('The next background run picks this file up (%s).', [$row['kind']]),
			'note' => $note,
		];
	}

	/**
	 * Stage four: the verdict of this side, out of findling_file_state.
	 *
	 * The one source that survives a switched off container, which is exactly the
	 * moment an administrator comes looking for it. It carries skipped and failed
	 * with their reason and the time it was written, and its label and remedy come
	 * out of the same closed table the error list of plan 04-06 uses, so a code
	 * cannot read one way in the list and another way in the card.
	 *
	 * @return array<string,mixed>|null
	 */
	private function stageFourVerdictOfThisSide(int $fileId): ?array {
		$row = $this->fileStateService->forFile($fileId);
		if ($row === null || $row['state'] === '') {
			return null;
		}

		return $this->reasonVerdict($row['state'], $row['reason'], $row['updatedAt']);
	}

	/**
	 * Stage five: the verdict of the container, and the one place "findable" exists.
	 *
	 * Three outcomes and every one of them is an answer. A silent container
	 * returns the honest one: the state is unknown right now BECAUSE the backend
	 * does not answer, and the note says that word for word. Nothing here ever
	 * claims "not indexed" for a container that did not speak (T-04-42).
	 *
	 * A row carrying a tombstone falls through to stage six instead of being
	 * reported as the verdict it holds. The mark means the file left the index,
	 * so the verdict next to it is what WAS true, and stage one has already
	 * confirmed that the file itself still exists. Reporting "indexed" there
	 * would be the page telling an administrator a document is searchable while
	 * it is not (pitfall 6).
	 *
	 * @param array<string,mixed> $container
	 * @return array<string,mixed>|null
	 */
	private function stageFiveVerdictOfTheContainer(array $container, bool $reachable): ?array {
		if (!$reachable) {
			return [
				'state' => self::STATE_UNKNOWN,
				'note' => $this->l10n->t('The state of this file is unknown right now because the backend does not answer.'),
			];
		}

		$state = is_string($container['state'] ?? null) ? $container['state'] : '';
		$deletedAt = is_int($container['deletedAt'] ?? null) ? max(0, $container['deletedAt']) : 0;
		if ($state === '' || $deletedAt > 0) {
			return null;
		}

		$reason = is_string($container['reason'] ?? null) ? $container['reason'] : '';
		$indexedAt = is_int($container['indexedAt'] ?? null) ? max(0, $container['indexedAt']) : 0;
		if ($state === 'indexed' && $reason === '') {
			return [
				'state' => 'indexed',
				'label' => $this->l10n->t('Indexed'),
				'remedy' => $this->l10n->t('The content of this file is searchable.'),
				'checkedAt' => $indexedAt,
			];
		}

		return $this->reasonVerdict($state, $reason, $indexedAt);
	}

	/**
	 * Stage six: the file keeps every rule and nothing has looked at it yet.
	 *
	 * A state with a name, and that is the whole point of it. "Not indexed,
	 * reason unknown" is the sentence this app exists to make impossible: it
	 * leaves an administrator with a file, no explanation and nothing to do. This
	 * says what is true instead, that the crawl has not arrived, and what happens
	 * next, which is the comparison run picking it up.
	 *
	 * The one variant is a tombstone on a file that still exists, which is the
	 * clearing after an exclusion or after a delete event that the file survived.
	 * The state is the same, and the note says it was in the index before, so that
	 * a figure dropping by one is explained rather than surprising.
	 *
	 * @param array<string,mixed> $container
	 * @return array<string,mixed>
	 */
	private function stageSixNotSeenYet(array $container): array {
		$deletedAt = is_int($container['deletedAt'] ?? null) ? max(0, $container['deletedAt']) : 0;

		return [
			'state' => self::STATE_PENDING_CRAWL,
			'label' => $this->l10n->t('Not seen yet'),
			'remedy' => $this->l10n->t('This file has not reached the queue. The next comparison run picks it up.'),
			'checkedAt' => $deletedAt,
			'note' => $deletedAt > 0
				? $this->l10n->t('It was indexed before and is recorded again on the next comparison run.')
				: '',
		];
	}

	/**
	 * A state and a reason code as a verdict with its label and its remedy.
	 *
	 * Every stage that has a reason code ends here, so the card and the error
	 * list read a code the same way, down to the fallback for a code neither of
	 * them knows.
	 *
	 * @return array<string,mixed>
	 */
	private function reasonVerdict(string $state, string $reason, int $checkedAt = 0): array {
		[$label, $remedy] = $this->reasonText($reason);

		return [
			'state' => $state,
			'reason' => $reason,
			'label' => $label,
			'remedy' => $remedy,
			'checkedAt' => $checkedAt,
		];
	}

	/**
	 * The verdict of the container, rebuilt field by field.
	 *
	 * Called with null as well, which is what a silent container looks like, and
	 * then every field is a zero or an empty string. Same rule as backend()
	 * above: one shape for both cases is what keeps the caller free of a second
	 * code path.
	 *
	 * The state has to be one of the three this app knows, because there is
	 * nowhere to put a fourth, and the reason only has to have the shape of a
	 * code: a code that is in the container and not yet in the taxonomy is the
	 * drift the three lists are tested against, and hiding it here would hide the
	 * only symptom. ``textChars`` is deliberately not read at all: it is a number
	 * and could be shown, but nothing on the page needs it, and a field that is
	 * not carried cannot be widened into the text next to it (T-04-39).
	 *
	 * @param array<mixed>|null $answer the decoded body, or null when there was none
	 * @return array<string,mixed>
	 */
	private function containerVerdict(?array $answer): array {
		$answer ??= [];

		$state = $answer['state'] ?? null;
		$reason = $answer['reason'] ?? null;

		return [
			'state' => is_string($state) && in_array($state, FileStateService::STATES, true) ? $state : '',
			'reason' => is_string($reason) && preg_match(self::REASON_PATTERN, $reason) === 1 ? $reason : '',
			'indexedAt' => $this->counter($answer, 'indexedAt'),
			'attempts' => $this->counter($answer, 'attempts'),
			'deletedAt' => $this->counter($answer, 'deletedAt'),
			'errorClass' => self::errorClass($answer),
			'note' => $this->text($answer, 'note'),
		];
	}

	/**
	 * The class of the reader error in an answer, or the empty string.
	 *
	 * Empty where the key is missing, which is what a container older than
	 * plan 29-06 and a silent one look like, and empty for every value that is
	 * not the shape of a class name. Refused and never cut or cast, for the
	 * reason engineState() gives: a shortened class name is a class nobody
	 * raised (T-29-18).
	 *
	 * Static and public for the reason coverageShare() is: it is the judgement
	 * and nothing else.
	 *
	 * @param array<mixed>|null $answer
	 */
	public static function errorClass(?array $answer): string {
		$value = $answer['errorClass'] ?? null;

		return is_string($value) && preg_match(self::ERROR_CLASS_PATTERN, $value) === 1 ? $value : '';
	}

	/**
	 * The detail the card may print next to its verdict, or the empty string.
	 *
	 * A failed card carries the class of the reader error when the container
	 * says failed too (D-29-09); a skipped card carries the signature code of
	 * a refused file when the container says skipped with the same reason
	 * (D-36-03). Every other pair gets nothing, so a detail of an earlier
	 * attempt never stands next to a verdict it did not cause. The value is
	 * judged by errorClass() once more, the shape check on both sides of the
	 * boundary (T-36-22).
	 *
	 * @param array<mixed> $verdict the verdict the card shows
	 * @param array<mixed> $container the verdict of the container, out of containerVerdict()
	 */
	public static function detailOfVerdict(array $verdict, array $container): string {
		$state = $verdict['state'] ?? '';
		if ($state !== ($container['state'] ?? null)) {
			return '';
		}
		if ($state === 'failed') {
			return self::errorClass($container);
		}
		if ($state === 'skipped'
			&& is_string($verdict['reason'] ?? null)
			&& $verdict['reason'] !== ''
			&& $verdict['reason'] === ($container['reason'] ?? null)) {
			return self::errorClass($container);
		}

		return '';
	}

	/**
	 * The files that were not indexed, grouped by the reason they were not.
	 *
	 * Out of findling_file_state and deliberately not out of backend.reasons.
	 * This is the half of the taxonomy that survives a stopped container, which
	 * is exactly the moment an admin goes looking for it, and it is the only
	 * half whose file ids this side can turn into paths. The view of the
	 * container stays visible next to it under its own key and the two are never
	 * added together: a difference between them says the container and Nextcloud
	 * disagree about a file, which is a diagnostic signal and not a defect of the
	 * page.
	 *
	 * Only skipped and failed appear, plus one exception: indexed(truncated).
	 * Those files are in the index, so they do not belong in a list of files
	 * that were not indexed, but D-08 of phase 3 says a cut document has to be
	 * declared rather than counted as a clean hit, so it gets a group of its own
	 * with its own label. Everything else under indexed is left out, and a group
	 * whose count is nought is left out as well, because a list of errors with
	 * nineteen empty rows hides the one row that has something in it.
	 *
	 * Sorted by count descending, and alphabetically by label where two groups
	 * are the same size, so the order is stable across polls instead of being
	 * whatever the database felt like returning.
	 *
	 * @return array{groups:list<array<string,mixed>>}
	 */
	private function errors(): array {
		$groups = [];
		foreach ($this->fileStateService->reasonsByState() as $state => $perReason) {
			foreach ($perReason as $reason => $count) {
				if ($count <= 0 || !$this->belongsInTheErrorList($state, $reason)) {
					continue;
				}

				[$label, $remedy] = $this->reasonText($reason);
				$examples = $this->examples($state, $reason);

				$groups[] = [
					'state' => $state,
					'reason' => $reason,
					'count' => $count,
					'label' => $label,
					'remedy' => $remedy,
					'examples' => $examples,
					// The remainder is a field of its own and it is rendered as
					// a line of its own. A list that is cut without saying so
					// leaves an admin counting the rows and believing the total
					// (T-04-35).
					'remaining' => max(0, $count - count($examples)),
				];
			}
		}

		usort($groups, static function (array $a, array $b): int {
			$bigger = $b['count'] <=> $a['count'];

			return $bigger !== 0 ? $bigger : strcmp((string)$a['label'], (string)$b['label']);
		});

		return ['groups' => $groups];
	}

	/**
	 * Whether this verdict is one of the ones the error list is about.
	 *
	 * The whole of skipped and failed, and out of indexed exactly the truncated
	 * rows. Written as its own method because the exception needs a sentence and
	 * a condition inside a loop does not have room for one.
	 */
	private function belongsInTheErrorList(string $state, string $reason): bool {
		if ($state === 'skipped' || $state === 'failed') {
			return true;
		}

		return $state === 'indexed' && $reason === 'truncated';
	}

	/**
	 * Up to twenty example paths of one group, resolved in the owner's view.
	 *
	 * One page out of the state table, then one batch resolution over it. Never
	 * more than one page, and never the whole table: the cost of a resolution is
	 * written down in PathResolverService::describeMany and it is the reason both
	 * numbers here are constants rather than parameters.
	 *
	 * A row whose file id no longer resolves stays in the list with resolved
	 * false. The template renders the replacement text for it, because a line
	 * that disappears takes its count with it and "the file is gone" is itself
	 * the answer to why it was never indexed.
	 *
	 * @return list<array<string,mixed>>
	 */
	private function examples(string $state, string $reason): array {
		if ($reason === '') {
			// A row without a reason code cannot be paged for: page() reads a
			// null reason as "no filter at all", which would answer with the
			// rows of every other group of this state and put foreign examples
			// under this label. No writer of this app produces such a row, so
			// the honest answer is the count with the whole group as the
			// remainder.
			return [];
		}

		$rows = $this->fileStateService->page($state, $reason, self::EXAMPLES_PER_GROUP, 0);
		if ($rows === []) {
			return [];
		}

		$described = $this->pathResolver->describeMany(
			array_map(static fn (array $row): int => $row['fileId'], $rows),
		);

		$examples = [];
		foreach ($rows as $row) {
			$one = is_array($described[$row['fileId']] ?? null) ? $described[$row['fileId']] : [];

			$examples[] = [
				'fileId' => $row['fileId'],
				'path' => is_string($one['path'] ?? null) ? $one['path'] : '',
				'reference' => is_string($one['reference'] ?? null) ? $one['reference'] : '',
				'uid' => is_string($one['uid'] ?? null) ? $one['uid'] : '',
				'shares' => is_int($one['shares'] ?? null) ? max(0, $one['shares']) : 0,
				'trashed' => ($one['trashed'] ?? false) === true,
				'resolved' => ($one['resolved'] ?? false) === true,
				'updatedAt' => $row['updatedAt'],
			];
		}

		return $examples;
	}

	/**
	 * The label and the remedy of one reason code, translated.
	 *
	 * The fallback is the whole point of this method. A code that has no row in
	 * the table is the visible symptom of a drift between the three reason lists
	 * of this project, and the design contract forbids showing a raw code on its
	 * own or an empty cell for it: the admin gets "Unknown reason (code)" with
	 * the code in brackets, which names the case instead of hiding it (T-04-33).
	 * A code that arrived empty is shown with a dash in the brackets rather than
	 * with nothing, because empty brackets read like a defect of the page.
	 *
	 * @return array{0:string, 1:string} label and remedy
	 */
	private function reasonText(string $reason): array {
		$row = self::REASON_TEXT[$reason] ?? null;
		if ($row === null) {
			return [
				$this->l10n->t('Unknown reason (%s)', [$reason === '' ? '-' : $reason]),
				$this->l10n->t('This app does not know this code. It may come from a newer version of the backend.'),
			];
		}

		$remedy = $this->l10n->t($row[1]);
		if ($reason === 'unreadable' && !$this->smbclientLoaded()) {
			// Since 1.6.3 a gateway answer 422 is judged skipped(unreadable)
			// as well (D-43-16), and without php-smbclient the likeliest cause
			// is the 20 second deadline of the smbclient program, so the
			// remedy says where that lever sits (43-18 fix 2).
			$remedy .= ' ' . $this->l10n->t(self::UNREADABLE_SMB_HINT);
		}

		return [$this->l10n->t($row[0]), $remedy];
	}

	/**
	 * Whether the PHP extension php-smbclient is loaded, probed the way
	 * icewind/smb System::libSmbclientAvailable probes it. The closure seam
	 * of the constructor wins when it is set, so the unit test drives both
	 * branches on a PHP without the extension.
	 */
	private function smbclientLoaded(): bool {
		$probe = $this->smbclientProbe ?? static fn (): bool => function_exists('smbclient_state_new');

		return (bool)$probe();
	}

	/**
	 * The headline figure of the page: a fraction whose denominator is written
	 * out in the sentence next to it.
	 *
	 * The numerator is the container's ``indexed`` and deliberately not its
	 * ``docs``. Those two are two sources on purpose, and their being equal is
	 * the proof that the upsert of the index works; the fraction takes the one
	 * that counts judged files, and both stay visible side by side.
	 *
	 * The denominator is filesSeen minus overCap minus excluded, worked out once
	 * in overview() and handed in here, so that this figure and the file count of
	 * the estimate cannot drift apart. It is word for
	 * word the set the crawl walked: the mimetype filter and the two encryption
	 * booleans are already in its query, and the cap and the exclusions are the
	 * two conditions it applies itself. So the denominator comes out of the same
	 * work as the numerator and never out of a second query, which is what would
	 * otherwise leave the reconcile repairing the difference between two counts
	 * every night.
	 *
	 * ``deliberatelyLeftOut`` is those two omissions plus the files the container
	 * refused by type, and all three are out of the denominator, which is what
	 * the sentence next to the number on the page says as well. The third one was
	 * always nought until plan 05-11, because nothing on this side wrote
	 * skipped(mime_not_allowed) before the container started reporting its own
	 * decisions (DI-04-03). skipped(no_text_layer) is expressly not part of it:
	 * that reason is the hand over point to the OCR track and not a final
	 * verdict, so counting it as left out would write off files that are on their
	 * way into the index.
	 *
	 * ``percent`` is null in the two cases where no honest percentage exists,
	 * and the template renders a sentence rather than a number for both of them.
	 * With no denominator there is nothing to divide by, and a division by zero
	 * is not sold as nought per cent. With the container silent there is no
	 * numerator either, and the numerator of this side is zero by construction,
	 * so a figure would read "nothing is searchable" when the truth is "nobody
	 * asked the index" (T-04-23).
	 *
	 * ``embeddedPercent`` is the second track of D-16 and it is a second CALL of
	 * coverageShare() with another numerator, never a second calculation. The
	 * denominator is the same indexable set, so the two figures are comparable
	 * by construction, which is the only thing that makes showing them next to
	 * each other honest. It is null in a third case on top of the two above: a
	 * container that did not report the figure at all, which is a container
	 * older than this app. Nought per cent semantic coverage would be a claim
	 * about a container that never said anything about it.
	 *
	 * ``recounting`` is true when the container answered, a denominator exists
	 * and more documents are indexed than the denominator holds. That is the
	 * window until the next recount of ScanRecountJob (quick task 260929-kii),
	 * and both percentages are null in it.
	 *
	 * ``duplicates`` is the honest sentence of issue #25. External storages
	 * mounted once per user get one filecache tree per user, so the crawl sees
	 * and counts the same share once per mount, while no switch of this app can
	 * tell two of those trees apart without answering the ACL question first
	 * (two users may legitimately see different subsets of one share). The flag
	 * is therefore true exactly when every other explanation is used up:
	 * external storages are indexed at all, nothing is queued or running, every
	 * mount is counted through, the container answers, no recount is pending,
	 * and still fewer documents are indexed than the denominator holds after
	 * the failed ones are accounted for. The page then says that the figure can
	 * count one file several times instead of selling the gap as missing
	 * coverage.
	 *
	 * ``deduplicated`` is true since plan 39-01 (Weg C, D-37-03) when the
	 * figure counts every group of storages that show one tree once, through
	 * figures(). The cause ``duplicates`` names is then gone from the figure,
	 * so ``duplicates`` can only be true while ``deduplicated`` is false: the
	 * fallback of 1.5 (a container without the two counters, more than
	 * LEAVE_OUT_MAX_IDS left out storages, a hashed storage id, a backend
	 * without a known id format).
	 *
	 * @param array<string,int> $scan
	 * @param array<string,mixed> $backend
	 * @param int $indexable the denominator, worked out once in overview()
	 * @param int $refusedByType skipped(mime_not_allowed), counted once in overview()
	 * @param bool $externalStorageOn whether external storages are indexed at all
	 * @param bool $queuesIdle nothing scheduled and nothing running
	 * @param int $failed failed verdicts, they explain a gap without duplicates
	 * @param bool $deduplicated whether figures() applied the counting key groups
	 * @param bool $rulesPending the hint after a rule change, rulesPendingNow()
	 * @param bool $perDocument whether the figures come from the per document count (plan 43-05)
	 * @param bool $counting whether the container still counts them
	 * @param int $notReadable documents only this side judged not readable or stuck
	 * @param string|null $legacyReason missing or limits when the page shows the figure of 1.6.2 visibly
	 * @param bool $perDocumentHint whether the one time hint after the update stands (plan 43-06)
	 * @param array<mixed> $shareIdentity the counters of StorageService::shareIdentityStats() (plan 43-23)
	 * @return array{
	 *     indexed:int, indexable:int, deliberatelyLeftOut:int, percent:int|null,
	 *     embedded:int, embeddedPercent:int|null, recounting:bool, duplicates:bool,
	 *     deduplicated:bool, rulesPending:bool, provisional:bool, mountsTotal:int,
	 *     mountsFinished:int, counting:bool, perDocument:bool, notReadable:int,
	 *     legacyCount:bool, legacyReason:string|null, perDocumentHint:bool,
	 *     shareIdentity:array{parsed:int, hashedVerified:int, hashedUngrouped:int, placeholder:int, excluded:int}
	 * }
	 */
	private function coverage(
		array $scan,
		array $backend,
		bool $backendReachable,
		int $indexable,
		int $refusedByType,
		bool $externalStorageOn,
		bool $queuesIdle,
		int $failed,
		bool $deduplicated = false,
		bool $rulesPending = false,
		bool $perDocument = false,
		bool $counting = false,
		int $notReadable = 0,
		?string $legacyReason = null,
		bool $perDocumentHint = false,
		array $shareIdentity = [],
	): array {
		$overCap = max(0, (int)$scan['overCap']);
		$excluded = max(0, (int)$scan['excluded']);

		$indexed = $backendReachable ? max(0, (int)$backend['indexed']) : 0;
		$mountsTotal = max(0, (int)$scan['mountsTotal']);
		$mountsFinished = max(0, (int)$scan['mountsFinished']);

		// The number of documents that carry a vector, and whether the container
		// said anything about it at all. A container older than this app leaves
		// the key out, and that is a third state next to "nought" and "some":
		// the two have to stay apart, or an update in the wrong order would show
		// nought per cent semantic coverage on an instance whose semantic half
		// is perfectly complete.
		$embedded = $backend['embedded'] ?? null;
		$embeddedKnown = is_int($embedded) && $embedded >= 0;

		$percent = self::coverageShare($indexed, $indexable, $backendReachable);
		// A second call and not a second calculation, and that is the whole
		// design of this figure. Two ways of working out one kind of number
		// agree on the day they are written and drift on the day one of them is
		// corrected, which is exactly what phase 4 avoided by working the
		// denominator out once (D-16).
		$embeddedPercent = self::coverageShare(
			$embeddedKnown ? $embedded : 0,
			$indexable,
			$backendReachable && $embeddedKnown,
		);

		// The container answered, there is a denominator, and it holds fewer
		// files than are already searchable. Files that arrived since the last
		// recount are one cause; a mass delete the container has not purged yet
		// and a new exclusion before its cleanup are others (review WR-02 of
		// phase 27), so the sentence of the page names none of them. Both
		// shares are null in this case (coverageShare), and the page says why in
		// a sentence of its own instead of "backend does not answer".
		$recounting = $backendReachable && $indexable > 0 && $indexed > $indexable;

		// The per document count (plan 43-05): per construction documents_g
		// <= judged_g <= denominator_g in every group and every single
		// storage (D-43-09, D-43-11), so the counter cannot pass the
		// denominator and there is no recount window to name. While the
		// container still counts, there is no share at all, never an old one.
		if ($perDocument) {
			$recounting = false;
			if ($counting) {
				$percent = null;
				$embeddedPercent = null;
			}
		}

		// Everything settled and still a gap the failed files do not explain:
		// with external storages in the index the one remaining cause is a
		// share counted once per user mount (issue #25, reproduced with two
		// sftp mounts of one directory). Without external storages the flag
		// stays off, because the sentence would name a cause that cannot
		// exist on this instance.
		$duplicates = !$deduplicated
			&& $externalStorageOn
			&& $queuesIdle
			&& $backendReachable
			&& !$recounting
			&& $percent !== null
			&& $mountsTotal > 0
			&& $mountsFinished === $mountsTotal
			&& $indexed + max(0, $failed) < $indexable;

		return [
			'indexed' => $indexed,
			'indexable' => $indexable,
			'deliberatelyLeftOut' => $overCap + $excluded + $refusedByType,
			'percent' => $percent,
			'embedded' => $embeddedKnown ? $embedded : 0,
			'embeddedPercent' => $embeddedPercent,
			'recounting' => $recounting,
			'duplicates' => $duplicates,
			'deduplicated' => $deduplicated,
			// A flag of its own and not folded into provisional or recounting:
			// the hint stands next to either (ANZE-02).
			'rulesPending' => $rulesPending,
			// A scan that has not walked every mount to its end has counted a
			// lower bound, and the page has to say so and name both figures. An
			// estimate that quietly corrects itself upwards looks like a defect.
			// No row at all is the same case and not a finished scan.
			'provisional' => $mountsTotal === 0 || $mountsFinished < $mountsTotal,
			'mountsTotal' => $mountsTotal,
			'mountsFinished' => $mountsFinished,
			// The per document count of 1.6.3 (plan 43-05). counting: the
			// container counts, the shares are null. notReadable: documents
			// only this side judged as not readable or stuck, part of the
			// denominator (D-43-11). legacyCount and legacyReason: the page
			// shows the figure of 1.6.2 because the container lacks the route
			// (missing) or the instance is above the limits (limits); the
			// sentences come with plan 43-06.
			'counting' => $perDocument && $counting,
			'perDocument' => $perDocument,
			'notReadable' => $perDocument ? max(0, $notReadable) : 0,
			'legacyCount' => $legacyReason !== null,
			'legacyReason' => $legacyReason,
			// The one time hint after the switch to the per document count
			// (plan 43-06, D-43-06, D-43-12), worked out in
			// perDocumentHintNow() and only handed through here.
			'perDocumentHint' => $perDocumentHint,
			// How the storages of the counting got their share identity (plan
			// 43-23, OE-2 a, A-5): five whole numbers, no sentence on the page.
			// hashedUngrouped above nought are hashed storage ids that could
			// not be rebuilt and are counted per storage.
			'shareIdentity' => self::shareIdentityCounters($shareIdentity),
		];
	}

	/** The key of the local cache that holds the line about the share identities back. */
	private const SHARE_IDENTITY_LOGGED = 'share-identity-logged';

	/** At most one line about the share identities in this many seconds. */
	private const SHARE_IDENTITY_LOG_SECONDS = 3600;

	/**
	 * The share groups of the counting, the identities they were made of and
	 * the counters of that one call (plans 43-21, 43-23).
	 *
	 * shareIdentities() is asked exactly once per overview and its answer is
	 * handed to the grouping and to the PHP only count, so both work on the
	 * same identities. The counters are read right after that call:
	 * DocKeyService::docKeysFor calls it as well and sets them anew. The
	 * line about them goes out here, see logShareIdentities().
	 *
	 * @param list<int> $mountedStorageIds
	 * @return array{groups: list<list<int>>, identities: array<int, array{share: string, root: string}>, stats: array{parsed:int, hashedVerified:int, hashedUngrouped:int, placeholder:int, excluded:int}}
	 */
	private function countingShares(array $mountedStorageIds): array {
		$identities = $this->storageService->shareIdentities($mountedStorageIds);
		$stats = self::shareIdentityCounters($this->storageService->shareIdentityStats());
		$groups = $this->storageService->countingKeyGroups($mountedStorageIds, $identities);
		$this->logShareIdentities($stats);

		return ['groups' => $groups, 'identities' => $identities, 'stats' => $stats];
	}

	/**
	 * One line with the five counters, at most once an hour (plan 43-23,
	 * A-5): warning while a hashed storage id stays ungrouped, because
	 * Nextcloud logs from warning on by default (loglevel 2) and the admin
	 * should see that such storages are counted per storage; info otherwise.
	 * The hour is held in the local cache only, nothing durable. Without a
	 * local cache every overview would log, so the line drops to debug; the
	 * field coverage.shareIdentity is the source that always holds. The
	 * context is the five numbers and nothing else: no host, share, root or
	 * login (T-43-71).
	 *
	 * @param array{parsed:int, hashedVerified:int, hashedUngrouped:int, placeholder:int, excluded:int} $stats
	 */
	private function logShareIdentities(array $stats): void {
		$message = 'Findling: share identities of the counting, parsed={parsed} hashedVerified={hashedVerified} '
			. 'hashedUngrouped={hashedUngrouped} placeholder={placeholder} excluded={excluded}';
		if (!$this->cacheFactory->isLocalCacheAvailable()) {
			$this->logger->debug($message, $stats);

			return;
		}

		$cache = $this->cacheFactory->createLocal(Application::APP_ID);
		if ($cache->get(self::SHARE_IDENTITY_LOGGED) !== null) {
			return;
		}
		$cache->set(self::SHARE_IDENTITY_LOGGED, 1, self::SHARE_IDENTITY_LOG_SECONDS);
		if ($stats['hashedUngrouped'] > 0) {
			$this->logger->warning($message, $stats);
		} else {
			$this->logger->info($message, $stats);
		}
	}

	/**
	 * The five counters of StorageService::shareIdentityStats() as whole
	 * numbers of nought or more, every key present; anything else is nought.
	 *
	 * @param array<mixed> $stats
	 * @return array{parsed:int, hashedVerified:int, hashedUngrouped:int, placeholder:int, excluded:int}
	 */
	public static function shareIdentityCounters(array $stats): array {
		$counters = ['parsed' => 0, 'hashedVerified' => 0, 'hashedUngrouped' => 0, 'placeholder' => 0, 'excluded' => 0];
		foreach (array_keys($counters) as $key) {
			$value = $stats[$key] ?? null;
			$counters[$key] = is_int($value) && $value > 0 ? $value : 0;
		}

		return $counters;
	}

	/**
	 * Whether the hint after a rule change stands (plan 39-01, ANZE-02, L-36-06).
	 *
	 * From the save of a changed set of rules until the recount that started
	 * after it and the sweep of the new rule are through: the recount stamp is
	 * older than the change, or a crawl or sweep job is still in the list.
	 * Without a remembered change it is false, so a routine crawl alone never
	 * shows the hint. Static for the reason coverageShare() is.
	 */
	public static function rulesPending(int $rulesChangedAt, int $recountedAt, bool $workQueued): bool {
		if ($rulesChangedAt <= 0) {
			return false;
		}

		return $recountedAt < $rulesChangedAt || $workQueued;
	}

	/**
	 * rulesPending() for this instance, and the one write it implies.
	 *
	 * The job list is asked only while a change is remembered and the recount
	 * has started since, one row per job class and no walk over the list (P5 of
	 * plan 36-12: no query per storage on a polled page). Once the hint is
	 * through, the stamp is cleared, so a later routine recount does not bring
	 * it back; that is a write on the first poll after the catch-up and on no
	 * other.
	 */
	private function rulesPendingNow(): bool {
		$changedAt = $this->settingsService->rulesChangedAt();
		if ($changedAt <= 0) {
			return false;
		}

		$recountedAt = $this->settingsService->scanRecountedAt();
		$pending = self::rulesPending(
			$changedAt,
			$recountedAt,
			$recountedAt >= $changedAt && $this->rulesWorkQueued(),
		);
		if (!$pending) {
			$this->settingsService->forgetRulesChange();
		}

		return $pending;
	}

	/** Whether a crawl or a sweep job is still in the list, one row each at most. */
	private function rulesWorkQueued(): bool {
		foreach ([StorageCrawlJob::class, ExclusionSweepJob::class] as $class) {
			foreach ($this->jobList->getJobsIterator($class, 1, 0) as $job) {
				return true;
			}
		}

		return false;
	}

	/**
	 * The most storage ids the page names in leaveOut (plan 39-01).
	 *
	 * The ceiling of the container route, GET /status?leaveOut= (T-39-02).
	 * Above it the page asks without the parameter and counts like 1.5.
	 */
	public const LEAVE_OUT_MAX_IDS = 1000;

	/**
	 * The most characters the page writes into leaveOut (audit 40-01, F-40-04).
	 *
	 * The second ceiling of the container route next to the count. A thousand
	 * ids of eight digits are within the count and beyond this one, and the
	 * 422 of the container would read as "backend not reachable" on the page.
	 */
	public const LEAVE_OUT_MAX_LENGTH = 8000;

	/**
	 * The query parameters of the status call: leaveOut when a group left
	 * storages out, nothing otherwise.
	 *
	 * Nothing when there is no group, which keeps the call of an instance
	 * without shares mounted once per user exactly the call of 1.5, and
	 * nothing above LEAVE_OUT_MAX_IDS or LEAVE_OUT_MAX_LENGTH, where the page
	 * falls back to the ungrouped figure with the sentence about counting per
	 * mount.
	 *
	 * @param array<string,mixed> $scan the answer of ScanStatsService::totals()
	 * @return array<string,string>
	 */
	public static function leaveOutParameters(array $scan): array {
		$ids = [];
		foreach ((array)($scan['leftOutStorageIds'] ?? []) as $storageId) {
			if (is_int($storageId) && $storageId > 0) {
				$ids[] = $storageId;
			}
		}

		if ($ids === [] || count($ids) > self::LEAVE_OUT_MAX_IDS) {
			return [];
		}

		$leaveOut = implode(',', $ids);
		if (strlen($leaveOut) > self::LEAVE_OUT_MAX_LENGTH) {
			return [];
		}

		return ['leaveOut' => $leaveOut];
	}

	/**
	 * The two counters the container answered for the left out storages, or null.
	 *
	 * Null unless the page asked with leaveOut and BOTH fields came back as
	 * non negative integers. A container of 1.5 answers without them, a
	 * vector stock it could not read leaves embeddedLeftOut out, and either way
	 * the deduplication does not apply and the page counts like 1.5: half a
	 * deduplication would compare a grouped denominator with an ungrouped
	 * numerator.
	 *
	 * @param array<mixed>|null $answer
	 * @return array{indexed:int, embedded:int}|null
	 */
	public static function leftOutCounts(?array $answer, bool $asked): ?array {
		if (!$asked || $answer === null) {
			return null;
		}

		$indexed = self::nonNegativeInt($answer['indexedLeftOut'] ?? null);
		$embedded = self::nonNegativeInt($answer['embeddedLeftOut'] ?? null);
		if ($indexed === null || $embedded === null) {
			return null;
		}

		return ['indexed' => $indexed, 'embedded' => $embedded];
	}

	/**
	 * The bounds of the body of POST /coverage, mirrored from
	 * backend/src/findling/api/coverage.py (COVERAGE_MAX_MOUNTED,
	 * COVERAGE_MAX_MEMBERS). Above them the page does not ask and shows the
	 * figure of 1.6.2 with legacyReason limits, instead of a 422 that would
	 * read as an unreachable container.
	 */
	public const COVERAGE_MAX_MOUNTED = 50000;
	public const COVERAGE_MAX_MEMBERS = 1000;

	/**
	 * The most single storages the page sends (plan 43-05). Not a bound of the
	 * container: the answer carries two [storage id, figure] pairs per single
	 * storage with documents, and ExAppService refuses an answer above one
	 * megabyte (MAX_BODY_BYTES). Measured in plan 43-04: 1 400 238 bytes for
	 * 50 000 single storages, so 25 000 keep the answer under 0.75 megabytes
	 * with room for longer ids. Above it the same visible fallback as above.
	 */
	public const COVERAGE_MAX_SINGLES = 25000;

	/** The outcomes of perDocumentCoverage(). */
	public const PER_DOCUMENT_OK = 'ok';
	public const PER_DOCUMENT_COUNTING = 'counting';
	public const PER_DOCUMENT_LEGACY = 'legacy';
	public const PER_DOCUMENT_FALLBACK = 'fallback';

	/**
	 * Whether the one time hint after the update stands, and the two writes
	 * of its life (plan 43-06, D-43-06, D-43-12).
	 *
	 * Pending and a first complete per document count (kind ok: counting
	 * false, the answer checked, documents and judgedDocuments whole numbers)
	 * stamp the time, so the seven days start with a real count. counting,
	 * legacy (missing, limits) and fallback never stamp. A stamp older than
	 * SettingsService::COVERAGE_HINT_SECONDS sets the key to 0, and the hint
	 * never comes back. The answer is read after both writes.
	 */
	private function perDocumentHintNow(string $kind, int $now): bool {
		$state = $this->settingsService->coveragePerDocumentHintState();
		if ($state === SettingsService::COVERAGE_HINT_PENDING && $kind === self::PER_DOCUMENT_OK) {
			$this->settingsService->stampCoveragePerDocumentHint($now);
			$state = $this->settingsService->coveragePerDocumentHintState();
		}
		if ($state > SettingsService::COVERAGE_HINT_PENDING && !SettingsService::coverageHintVisible($state, $now)) {
			$this->settingsService->clearCoveragePerDocumentHint();
			$state = 0;
		}

		return SettingsService::coverageHintVisible($state, $now);
	}

	/**
	 * The body of POST /coverage: the mount list and the share groups that
	 * build the denominator, and nothing else (plan 43-05).
	 *
	 * mounted: positive ids, each once, ascending. groups: only mounted
	 * members, each once over all groups (the first group keeps a storage
	 * named twice), only groups with two members or more, in the order of
	 * $groups. The same list goes to ScanStatsService::groupParts() and
	 * FileStateService::distinctPathsByReasons(), so the n-th figure of every
	 * side is about the same group. docKeyFormat: the format of the document
	 * keys this side hands out (plan 43-23, A-2); the container counts only
	 * with keys of that format and says so in its answer.
	 *
	 * @param list<int> $mountedStorageIds
	 * @param list<list<int>> $groups
	 * @return array{mounted: list<int>, groups: list<list<int>>, docKeyFormat: int}
	 */
	public static function coverageBody(array $mountedStorageIds, array $groups): array {
		$mounted = [];
		foreach ($mountedStorageIds as $storageId) {
			if (is_int($storageId) && $storageId > 0) {
				$mounted[$storageId] = true;
			}
		}
		$taken = [];
		$kept = [];
		foreach ($groups as $group) {
			$members = [];
			foreach ((array)$group as $member) {
				if (is_int($member) && isset($mounted[$member]) && !isset($taken[$member])) {
					$members[$member] = true;
				}
			}
			if (count($members) < 2) {
				continue;
			}
			$members = array_keys($members);
			sort($members);
			foreach ($members as $member) {
				$taken[$member] = true;
			}
			$kept[] = $members;
		}
		$ids = array_keys($mounted);
		sort($ids);

		return ['mounted' => $ids, 'groups' => $kept, 'docKeyFormat' => DocKeyService::DOC_KEY_FORMAT];
	}

	/**
	 * Ask the container for the per document count, or say why not.
	 *
	 * ok and counting carry the checked answer; legacy (missing, limits)
	 * means the page shows the figure of 1.6.2 and says so, with one warning
	 * of numbers only; fallback is every other failure, unreachable, busy,
	 * refused or an answer that does not hold up, and the page goes the way
	 * of 1.6.2 as it did before this plan.
	 *
	 * @param array{mounted: list<int>, groups: list<list<int>>} $body
	 * @return array{kind: string, answer: ?array<string,mixed>, reason: ?string}
	 */
	private function perDocumentCoverage(array $body): array {
		$members = 0;
		foreach ($body['groups'] as $group) {
			$members += count($group);
		}
		$singles = count($body['mounted']) - $members;
		if (count($body['mounted']) > self::COVERAGE_MAX_MOUNTED || $members > self::COVERAGE_MAX_MEMBERS || $singles > self::COVERAGE_MAX_SINGLES) {
			$this->logger->warning('Findling: the per document count is over its limits, the page shows the 1.6.2 figure', [
				'mounted' => count($body['mounted']),
				'members' => $members,
				'singles' => $singles,
			]);

			return ['kind' => self::PER_DOCUMENT_LEGACY, 'answer' => null, 'reason' => 'limits'];
		}

		$outcome = $this->exAppService->adminSend('/coverage', $this->userId(), $body);
		if ($outcome['kind'] === ExAppService::ADMIN_MISSING) {
			$this->logger->warning('Findling: the backend has no per document count, the page shows the 1.6.2 figure');

			return ['kind' => self::PER_DOCUMENT_LEGACY, 'answer' => null, 'reason' => 'missing'];
		}
		if ($outcome['kind'] !== ExAppService::ADMIN_OK) {
			return ['kind' => self::PER_DOCUMENT_FALLBACK, 'answer' => null, 'reason' => null];
		}

		$answer = self::perDocumentAnswer($outcome['body'], $body);
		if ($answer === null) {
			$this->logger->warning('Findling: the per document count of the backend does not hold up, the page shows the 1.6.2 figure');

			return ['kind' => self::PER_DOCUMENT_FALLBACK, 'answer' => null, 'reason' => null];
		}

		return [
			'kind' => $answer['counting'] ? self::PER_DOCUMENT_COUNTING : self::PER_DOCUMENT_OK,
			'answer' => $answer,
			'reason' => null,
		];
	}

	/**
	 * The answer of POST /coverage checked against the body it answers, or
	 * null (T-43-14).
	 *
	 * docKeyFormat must be the format of the keys this side hands out, as a
	 * whole number, before anything else (plan 43-23, T-43-69): a container
	 * that counted keys of another format, or that does not say which (rc.1),
	 * gives no figure and no counting either; the page goes the way of 1.6.2.
	 * counting must be a boolean; while it is true nothing else is read. A
	 * figure is a whole number of nought or more; both group lists have
	 * exactly one figure per group of the body; the storage lists are
	 * [storage id, figure] pairs of single storages of the body, each id once;
	 * the sums are the sums of the parts; and in every group and every single
	 * storage the documents stay within the verdicts, embedded within the
	 * documents. Anything else is a defect of the container and costs the
	 * figure, never the page.
	 *
	 * @param array<mixed>|null $answer
	 * @param array{mounted: list<int>, groups: list<list<int>>} $body
	 * @return array{counting: bool, documents: int, embeddedDocuments: int, judgedDocuments: int, documentsByGroup: list<int>, judgedByGroup: list<int>, documentsByStorage: array<int,int>, judgedByStorage: array<int,int>}|null
	 */
	public static function perDocumentAnswer(?array $answer, array $body): ?array {
		if ($answer === null || ($answer['docKeyFormat'] ?? null) !== DocKeyService::DOC_KEY_FORMAT) {
			return null;
		}
		if (!is_bool($answer['counting'] ?? null)) {
			return null;
		}
		$empty = [
			'counting' => true, 'documents' => 0, 'embeddedDocuments' => 0, 'judgedDocuments' => 0,
			'documentsByGroup' => [], 'judgedByGroup' => [], 'documentsByStorage' => [], 'judgedByStorage' => [],
		];
		if ($answer['counting'] === true) {
			return $empty;
		}

		$documents = self::nonNegativeInt($answer['documents'] ?? null);
		$embedded = self::nonNegativeInt($answer['embeddedDocuments'] ?? null);
		$judged = self::nonNegativeInt($answer['judgedDocuments'] ?? null);
		$documentsByGroup = self::figureList($answer['documentsByGroup'] ?? null, count($body['groups']));
		$judgedByGroup = self::figureList($answer['judgedByGroup'] ?? null, count($body['groups']));
		$inGroup = [];
		foreach ($body['groups'] as $group) {
			foreach ($group as $member) {
				$inGroup[$member] = true;
			}
		}
		$singles = array_fill_keys(array_values(array_filter($body['mounted'], static fn (int $id): bool => !isset($inGroup[$id]))), true);
		$documentsByStorage = self::figurePairs($answer['documentsByStorage'] ?? null, $singles);
		$judgedByStorage = self::figurePairs($answer['judgedByStorage'] ?? null, $singles);
		if ($documents === null || $embedded === null || $judged === null || $documentsByGroup === null
			|| $judgedByGroup === null || $documentsByStorage === null || $judgedByStorage === null) {
			return null;
		}

		if ($documents !== array_sum($documentsByGroup) + array_sum($documentsByStorage)
			|| $judged !== array_sum($judgedByGroup) + array_sum($judgedByStorage)
			|| $embedded > $documents) {
			return null;
		}
		foreach ($documentsByGroup as $index => $figure) {
			if ($figure > $judgedByGroup[$index]) {
				return null;
			}
		}
		foreach ($documentsByStorage as $storageId => $figure) {
			if ($figure > ($judgedByStorage[$storageId] ?? 0)) {
				return null;
			}
		}

		return [
			'counting' => false,
			'documents' => $documents,
			'embeddedDocuments' => $embedded,
			'judgedDocuments' => $judged,
			'documentsByGroup' => $documentsByGroup,
			'judgedByGroup' => $judgedByGroup,
			'documentsByStorage' => $documentsByStorage,
			'judgedByStorage' => $judgedByStorage,
		];
	}

	/**
	 * A list of exactly $length figures, or null.
	 *
	 * @return list<int>|null
	 */
	private static function figureList(mixed $value, int $length): ?array {
		if (!is_array($value) || !array_is_list($value) || count($value) !== $length) {
			return null;
		}
		$figures = [];
		foreach ($value as $figure) {
			$figure = self::nonNegativeInt($figure);
			if ($figure === null) {
				return null;
			}
			$figures[] = $figure;
		}

		return $figures;
	}

	/**
	 * [storage id, figure] pairs of the named storages, each id once, or null.
	 *
	 * @param array<int, true> $allowed
	 * @return array<int, int>|null
	 */
	private static function figurePairs(mixed $value, array $allowed): ?array {
		if (!is_array($value) || !array_is_list($value)) {
			return null;
		}
		$figures = [];
		foreach ($value as $pair) {
			if (!is_array($pair) || !array_is_list($pair) || count($pair) !== 2) {
				return null;
			}
			[$storageId, $figure] = $pair;
			$figure = self::nonNegativeInt($figure);
			if (!is_int($storageId) || !isset($allowed[$storageId]) || isset($figures[$storageId]) || $figure === null) {
				return null;
			}
			$figures[$storageId] = $figure;
		}

		return $figures;
	}

	/**
	 * The denominator of the per document count (D-43-11): over every share
	 * group and every mounted single storage, the larger of the PHP part and
	 * the verdicts of the container plus the verdicts only this side wrote.
	 *
	 * Per part and not one maximum over the sums: a group whose members have
	 * judged more than its representative has seen and a group still being
	 * walked must not trade against each other. Every part is at least its
	 * documents (documents_g <= judged_g, checked in perDocumentAnswer()), so
	 * the share never passes a hundred per cent (D-43-09). Without a leaveOut
	 * subtraction (W9).
	 *
	 * @param array{groups: list<int>, singles: array<int,int>} $parts ScanStatsService::groupParts()
	 * @param array{judgedByGroup: list<int>, judgedByStorage: array<int,int>} $answer perDocumentAnswer()
	 * @param array{byGroup: list<int>, byStorage: array<int,int>} $phpOnly FileStateService::distinctPathsByReasons()
	 */
	public static function perDocumentDenominator(array $parts, array $answer, array $phpOnly): int {
		$denominator = 0;
		foreach ($parts['groups'] as $index => $php) {
			$denominator += max(
				max(0, (int)$php),
				max(0, (int)($answer['judgedByGroup'][$index] ?? 0)) + max(0, (int)($phpOnly['byGroup'][$index] ?? 0)),
			);
		}
		foreach ($parts['singles'] as $storageId => $php) {
			$denominator += max(
				max(0, (int)$php),
				max(0, (int)($answer['judgedByStorage'][$storageId] ?? 0)) + max(0, (int)($phpOnly['byStorage'][$storageId] ?? 0)),
			);
		}

		return $denominator;
	}

	/**
	 * The PHP half of the per document count, asked over the mounted storages
	 * of the body only (B1): refused by type per storage, the PHP part per
	 * group and per single storage, the documents only this side judged.
	 * Never countByReason() over every storage.
	 *
	 * @param array<string,mixed> $scan the answer of ScanStatsService::totals()
	 * @param array{mounted: list<int>, groups: list<list<int>>} $body coverageBody()
	 * @param array<string,mixed> $backend backend() of the status answer
	 * @param array<string,mixed> $answer perDocumentAnswer()
	 * @param array<int, array{share: string, root: string}> $identities countingShares(), the same call the groups came from
	 * @param array<int, list<int>> $mountRoots ScanStatsService::countingRoots() of overview(), the roots totals() was asked with
	 * @return array{scan:array<string,int>, backend:array<string,mixed>, indexable:int, refusedByType:int, deduplicated:bool, perDocument:bool, counting:bool, notReadable:int}
	 */
	private function perDocumentFiguresFor(array $scan, array $body, array $backend, array $answer, array $identities, array $mountRoots = []): array {
		$refusedPerStorage = $this->fileStateService->countByReasonPerStorage('skipped', 'mime_not_allowed', $body['mounted']);
		$parts = $this->scanStats->groupParts($body['mounted'], $body['groups'], $refusedPerStorage, $mountRoots);
		$phpOnly = $this->fileStateService->distinctPathsByReasons($body['groups'], array_keys($parts['singles']), $identities);

		return self::perDocumentFigures($scan, $backend, $answer, $parts, $phpOnly);
	}

	/**
	 * The figures() of the per document count: the same keys, filled from
	 * the answer of POST /coverage, the parts of ScanStatsService::groupParts()
	 * and the verdicts only this side wrote (plan 43-05).
	 *
	 * The scan counters are those of the grouped set, the representatives the
	 * parts are taken from; the numerators are the documents and the embedded
	 * documents of the container; the denominator is perDocumentDenominator().
	 * While the container counts, the denominator is the PHP side alone and
	 * coverage() shows no share. Static for the reason coverageShare() is.
	 *
	 * @param array<string,mixed> $scan the answer of ScanStatsService::totals()
	 * @param array<string,mixed> $backend backend() of the status answer
	 * @param array<string,mixed> $answer perDocumentAnswer()
	 * @param array{groups: list<int>, singles: array<int,int>, refused: int} $parts
	 * @param array{byGroup: list<int>, byStorage: array<int,int>, notReadableByGroup: list<int>, notReadableByStorage: array<int,int>} $phpOnly
	 * @return array{scan:array<string,int>, backend:array<string,mixed>, indexable:int, refusedByType:int, deduplicated:bool, perDocument:bool, counting:bool, notReadable:int}
	 */
	public static function perDocumentFigures(array $scan, array $backend, array $answer, array $parts, array $phpOnly): array {
		$source = is_array($scan['grouped'] ?? null) ? (array)$scan['grouped'] : $scan;
		$counted = [];
		foreach (['filesSeen', 'bytesSeen', 'ocrCandidates', 'pdfSeen', 'overCap', 'excluded', 'mountsTotal', 'mountsFinished'] as $key) {
			$counted[$key] = max(0, (int)($source[$key] ?? 0));
		}

		$counting = ($answer['counting'] ?? true) === true;
		if ($counting) {
			$indexable = array_sum(array_map(intval(...), $parts['groups'])) + array_sum(array_map(intval(...), $parts['singles']));
		} else {
			$indexable = self::perDocumentDenominator($parts, $answer, $phpOnly);
			$backend['indexed'] = (int)$answer['documents'];
			$backend['embedded'] = (int)$answer['embeddedDocuments'];
		}

		$notReadable = array_sum(array_map(intval(...), $phpOnly['notReadableByGroup']))
			+ array_sum(array_map(intval(...), $phpOnly['notReadableByStorage']));

		return [
			'scan' => $counted,
			'backend' => $backend,
			'indexable' => max(0, $indexable),
			'refusedByType' => max(0, (int)$parts['refused']),
			'deduplicated' => true,
			'perDocument' => true,
			'counting' => $counting,
			'notReadable' => max(0, $notReadable),
		];
	}

	/**
	 * The scan counters, the judged container figures and the denominator the
	 * coverage block and the estimate both read.
	 *
	 * Weg C of plan 39-01: when the container answered for the storages a group
	 * left out, the grouped counters of ScanStatsService::totals() are the
	 * denominator and the documents of those storages leave the numerators,
	 * indexed and embedded, never below nought. Otherwise the ungrouped
	 * counters stand, which is the figure of 1.5. totals() is asked once and
	 * answers both sets; the choice is made here, after the answer, and only
	 * here.
	 *
	 * The denominator of the coverage figure and the file count of the
	 * estimate are the same set of files, so the subtraction happens once,
	 * here, and both subtrees are handed the result. Two places working it out
	 * would put two different numbers for one quantity on the same page, and
	 * the page would be right about neither.
	 *
	 * The third subtrahend is new in plan 05-11 and it is a consequence of
	 * DI-04-03 rather than a change of the figure's meaning. The files the
	 * container refuses by type were always part of deliberatelyLeftOut in
	 * coverage() below, and the sentence next to that number says word for
	 * word that those files are NOT in the denominator, so that the coverage
	 * figure can reach a hundred per cent. Without this subtraction an instance
	 * with one video would sit at 99 per cent for good, waiting for a file
	 * nobody will ever index. It is asked once in overview() and handed down
	 * for the same reason as the difference itself: coverage() names the number
	 * as deliberately left out and this line takes it out of the denominator.
	 *
	 * Under the deduplication the files refused by type on the left out
	 * storages leave the subtrahend as well ($refusedLeftOut), because their
	 * storages left the minuend.
	 *
	 * @param array<string,mixed> $scan the answer of ScanStatsService::totals()
	 * @param array<mixed>|null $answer the status answer of the container
	 * @param array<string,string> $parameters what the status call was asked with
	 * @param int $refusedByType skipped(mime_not_allowed) over every storage
	 * @param int $refusedLeftOut the same over the left out storages only
	 * @return array{scan:array<string,int>, backend:array<string,mixed>, indexable:int, refusedByType:int, deduplicated:bool, perDocument:bool, counting:bool, notReadable:int}
	 */
	private function figures(array $scan, ?array $answer, array $parameters, int $refusedByType, int $refusedLeftOut = 0): array {
		$backend = $this->backend($answer);
		$leftOut = self::leftOutCounts($answer, isset($parameters['leaveOut']));
		$deduplicated = $leftOut !== null && is_array($scan['grouped'] ?? null);

		$source = $deduplicated ? (array)$scan['grouped'] : $scan;
		$counted = [];
		foreach (['filesSeen', 'bytesSeen', 'ocrCandidates', 'pdfSeen', 'overCap', 'excluded', 'mountsTotal', 'mountsFinished'] as $key) {
			$counted[$key] = max(0, (int)($source[$key] ?? 0));
		}

		if ($deduplicated) {
			$backend['indexed'] = max(0, (int)$backend['indexed'] - $leftOut['indexed']);
			if (is_int($backend['embedded'] ?? null)) {
				$backend['embedded'] = max(0, $backend['embedded'] - $leftOut['embedded']);
			}
		}

		$refused = max(0, $refusedByType);
		if ($deduplicated) {
			$refused = max(0, $refused - max(0, $refusedLeftOut));
		}

		$indexable = max(
			0,
			$counted['filesSeen'] - $counted['overCap'] - $counted['excluded'] - $refused,
		);

		return [
			'scan' => $counted,
			'backend' => $backend,
			'indexable' => $indexable,
			'refusedByType' => $refused,
			'deduplicated' => $deduplicated,
			'perDocument' => false,
			'counting' => false,
			'notReadable' => 0,
		];
	}

	/**
	 * One coverage figure: a counter over the indexable set, as a percentage.
	 *
	 * The one place this page turns two numbers into a share, and it is called
	 * twice: once with the documents the container has judged, once with the
	 * documents that carry a vector (D-16). The denominator is the same both
	 * times, which is what makes the two figures comparable, and the arithmetic
	 * is the same both times, which is what keeps them comparable a year from
	 * now. A second calculation for the second track would agree with this one
	 * on the day it is written and drift on the day one of them is corrected,
	 * and nothing on the page would show it.
	 *
	 * Rounded down, and held below a hundred while anything is still missing. A
	 * page that says a hundred per cent with files left over is the failure this
	 * whole phase exists to make impossible.
	 *
	 * Null and not nought where no honest percentage exists. With no denominator
	 * there is nothing to divide by, and with the figure unavailable there is no
	 * numerator either: nought per cent would be read as "nothing is findable"
	 * where the truth is "nobody could ask" (T-04-23). The template renders a
	 * sentence for that case and never a number. The third null case is a
	 * counter above the denominator: more was counted than was measured as
	 * indexable, which is the window until the next recount, and no share
	 * exists for it either.
	 *
	 * Static and public for the reason progressStamp() above is: it is the
	 * arithmetic and nothing else, and the alternative is a unit test that
	 * builds a whole admin view out of twelve doubles in order to ask what a
	 * fraction of two numbers comes to.
	 */
	public static function coverageShare(int $counted, int $indexable, bool $available): ?int {
		if ($indexable <= 0 || !$available) {
			return null;
		}

		$counted = max(0, $counted);

		// More counted than measured as indexable is no share at all, and never
		// a hundred per cent: it is the window until the next recount of
		// ScanRecountJob catches up with files that arrived after the last one
		// (quick task 260929-kii). "607 of 587" reads like a defect, and a
		// hundred per cent would claim a completeness nobody measured.
		if ($counted > $indexable) {
			return null;
		}

		return $indexable - $counted > 0
			? min(99, max(0, (int)floor($counted * 100 / $indexable)))
			: 100;
	}

	/**
	 * What the first index still costs: files, OCR share, time left, space.
	 *
	 * Always all thirteen keys, for the same reason overview() is never sparse.
	 * Three of them are deliberately nullable, and null means "there is no honest
	 * number for this yet" rather than nought: a duration of nought reads as
	 * "done" and a space requirement of nought reads as "free", and both would be
	 * a claim this method cannot back.
	 *
	 * ``files`` is the same set as coverage.indexable and comes from the same
	 * subtraction, handed in from overview().
	 *
	 * The OCR share is an interval before the run and not a value. ocrMin is the
	 * images, because an image has no text layer at all; ocrMax adds every PDF,
	 * because a PDF may or may not carry one and only the extraction finds out.
	 * ocrMeasured is what the run itself produced, the images plus the documents
	 * the container reported as skipped(no_text_layer), and it stays null until
	 * enough files have a verdict for it to have stopped climbing. A single
	 * guessed percentage would be a number without a basis, and the audience of
	 * this product has believed a status screen that knew nothing before.
	 *
	 * ``secondsLeft`` divides the remainder by the measured throughput, one track
	 * at a time, because a page of OCR and a page of text cost orders of
	 * magnitude apart. Where no rate has been measured yet the startup value
	 * steps in and ``startupValues`` turns true, which is the signal the page
	 * needs in order to label the figure instead of selling it as a measurement.
	 * With the container silent there is no rate and no startup rate either, so
	 * the answer is null: an unreachable backend must not produce an invented
	 * number.
	 *
	 * ``spaceWarning`` is the one place in this phase where a figure leads to an
	 * action, and it fires before the index stops rather than after.
	 *
	 * ``firstIndexDone`` ends the block. Once every mount is walked through and
	 * no work is waiting, an advance estimate has nothing left to say, so the
	 * page does not render it at all. That is also why the throughput of the
	 * container is not even asked for in that state: a resting instance is polled
	 * every thirty seconds and a call whose answer nobody renders is a round trip
	 * for nothing.
	 *
	 * @param array<string,int> $scan
	 * @param array<string,mixed> $backend
	 * @param int $indexable the same figure as coverage.indexable
	 * @param int $openWork queue entries waiting plus queue entries running
	 * @param bool $timeLeftWanted false in the backup pause, which asks no throughput
	 * @return array{
	 *     files:int, ocrMin:int, ocrMax:int, ocrMeasured:int|null,
	 *     secondsLeft:int|null, bytesExpected:int|null, bytesPerDoc:int|null,
	 *     spaceWarning:bool, provisional:bool, mountsTotal:int,
	 *     mountsFinished:int, startupValues:bool, firstIndexDone:bool
	 * }
	 */
	private function estimate(array $scan, array $backend, bool $backendReachable, int $indexable, int $openWork, bool $timeLeftWanted = true): array {
		$mountsTotal = max(0, (int)$scan['mountsTotal']);
		$mountsFinished = max(0, (int)$scan['mountsFinished']);
		$provisional = $mountsTotal === 0 || $mountsFinished < $mountsTotal;
		$firstIndexDone = $mountsTotal > 0 && $mountsFinished === $mountsTotal && $openWork === 0;

		// Held inside the file count, because both bounds are counted over
		// everything the crawl saw while the file count leaves out what is over
		// the cap or excluded. An upper bound above its own denominator would
		// read as "more files need OCR than exist".
		$ceiling = static fn (int $bound): int => $indexable > 0 ? min($bound, $indexable) : $bound;
		$ocrMin = $ceiling(max(0, (int)$scan['ocrCandidates']));
		$ocrMax = $ceiling($ocrMin + max(0, (int)$scan['pdfSeen']));

		$shape = [
			'files' => $indexable,
			'ocrMin' => $ocrMin,
			'ocrMax' => $ocrMax,
			'ocrMeasured' => null,
			'secondsLeft' => null,
			'bytesExpected' => null,
			'bytesPerDoc' => null,
			'spaceWarning' => false,
			'provisional' => $provisional,
			'mountsTotal' => $mountsTotal,
			'mountsFinished' => $mountsFinished,
			// True until something is measured, so that a page which renders the
			// block before the first rate exists labels what it shows.
			'startupValues' => true,
			'firstIndexDone' => $firstIndexDone,
		];

		if ($firstIndexDone || !$backendReachable) {
			// Nothing to estimate, or nothing to estimate it from. Either way the
			// keys are all here and none of them carries an invented value.
			return $shape;
		}

		$judged = max(0, (int)$backend['indexed']) + max(0, (int)$backend['skipped']) + max(0, (int)$backend['failed']);
		$shape['ocrMeasured'] = $this->measuredOcr($backend, $ocrMin, $ocrMax, $indexable, $judged);

		// In the backup pause the time left is no figure at all (pitfall 6), so
		// the throughput is not asked for: quietInPause() would drop the answer.
		if ($timeLeftWanted) {
			$rest = max(0, $indexable - $judged);
			$rates = $this->rates($this->exAppService->adminGet('/rates', $this->userId(), []));
			[$shape['secondsLeft'], $shape['startupValues']] = $this->timeLeft($rest, $rates, $shape);
		}

		$docs = max(0, (int)$backend['docs']);
		if ($docs > 0) {
			// Out of the two operands of the status answer this page already
			// holds, and not out of the quotient the throughput route also
			// carries: the space figure then survives a throughput call that
			// failed, and there is no second rule for one number.
			$shape['bytesPerDoc'] = intdiv(max(0, (int)$backend['indexBytes']), $docs);
			$shape['bytesExpected'] = $shape['bytesPerDoc'] * $indexable;
			$usable = max(0, (int)$backend['diskFreeBytes']) - self::MIN_FREE_BYTES;
			$shape['spaceWarning'] = $shape['bytesExpected'] > $usable;
		}

		return $shape;
	}

	/**
	 * The OCR count the run itself produced, or null while it is still climbing.
	 *
	 * Images always need OCR, and on top of them come the PDFs the container
	 * found without a text layer. That sum is the true value, and it is only
	 * worth showing once it has stopped being a lower bound, which is what the
	 * threshold constant decides. Held inside the interval in any case: a
	 * measurement above the upper bound would mean the crawl and the container
	 * disagree about the file stock, and a page is not the place to resolve that.
	 *
	 * @param array<string,mixed> $backend
	 */
	private function measuredOcr(array $backend, int $ocrMin, int $ocrMax, int $indexable, int $judged): ?int {
		if ($indexable <= 0 || $judged * 100 < $indexable * self::MEASURED_OCR_FROM_JUDGED_PERCENT) {
			return null;
		}

		$reasons = is_array($backend['reasons'] ?? null) ? $backend['reasons'] : [];
		$skipped = is_array($reasons['skipped'] ?? null) ? $reasons['skipped'] : [];
		$withoutTextLayer = is_int($skipped['no_text_layer'] ?? null) ? max(0, $skipped['no_text_layer']) : 0;

		return min($ocrMax, $ocrMin + $withoutTextLayer);
	}

	/**
	 * Seconds left, and whether a startup value had to be used for them.
	 *
	 * One division per track, because the two tracks cost orders of magnitude
	 * apart. The remainder is split by the OCR share of the whole file stock,
	 * measured where a measurement exists and the middle of the interval
	 * otherwise, which is an approximation and is meant as one: the share of the
	 * remaining files is not knowable without judging them, and the alternative
	 * is no figure at all.
	 *
	 * A track with nothing left in it needs no rate, so a missing rate there
	 * does not label the whole figure as a startup value. A track that does have
	 * work left and no measured rate uses the startup value and says so. If even
	 * the startup value is missing, which is what a silent container looks like,
	 * the answer is null rather than a number nobody can back.
	 *
	 * @param array{docsPerHourText:int,docsPerHourOcr:int,startupRateOcrMs:int} $rates
	 * @param array<string,mixed> $shape the estimate so far, for the OCR share
	 * @return array{0:int|null,1:bool}
	 */
	private function timeLeft(int $rest, array $rates, array $shape): array {
		$files = (int)$shape['files'];
		if ($files <= 0) {
			// Nothing has been counted yet, so there is no remainder to divide.
			// Zero seconds would read as "done" while the scan has not even
			// started, which is the opposite of the truth.
			return [null, true];
		}
		if ($rest <= 0) {
			// Every counted file has a verdict. Zero is exact here and not a
			// startup value, so the page shows it without a label.
			return [0, false];
		}

		$ocrShare = is_int($shape['ocrMeasured'])
			? $shape['ocrMeasured']
			: intdiv((int)$shape['ocrMin'] + (int)$shape['ocrMax'], 2);
		$restOcr = min($rest, (int)round($rest * min($files, max(0, $ocrShare)) / $files));
		$restText = $rest - $restOcr;

		$startupValues = false;
		$textPerHour = max(0, $rates['docsPerHourText']);
		if ($restText > 0 && $textPerHour === 0) {
			$textPerHour = self::STARTUP_TEXT_DOCS_PER_HOUR;
			$startupValues = true;
		}

		$ocrPerHour = max(0, $rates['docsPerHourOcr']);
		if ($restOcr > 0 && $ocrPerHour === 0) {
			$perPage = max(0, $rates['startupRateOcrMs']);
			if ($perPage === 0) {
				// The container never told us its measured page rate, which is
				// what a silent backend looks like. No number then, and the page
				// says the backend does not answer.
				return [null, true];
			}
			$ocrPerHour = max(1, intdiv(3600 * 1000, $perPage * self::OCR_PAGE_CAP));
			$startupValues = true;
		}

		$seconds = 0.0;
		if ($restText > 0) {
			$seconds += $restText * 3600 / $textPerHour;
		}
		if ($restOcr > 0) {
			$seconds += $restOcr * 3600 / $ocrPerHour;
		}

		return [min(self::MAX_SECONDS_LEFT, (int)ceil($seconds)), $startupValues];
	}

	/**
	 * The three throughput fields of the container, rebuilt one by one.
	 *
	 * Called with null as well, which is what an unreachable container looks
	 * like, and then every field is a zero. The caller reads a zero as "not
	 * measured" and falls back to a labelled startup value or to no figure at
	 * all, which is the only honest pair of answers here.
	 *
	 * @param array<mixed>|null $answer the decoded body, or null when there was none
	 * @return array{docsPerHourText:int,docsPerHourOcr:int,startupRateOcrMs:int}
	 */
	private function rates(?array $answer): array {
		$answer ??= [];

		return [
			'docsPerHourText' => $this->counter($answer, 'docsPerHourText'),
			'docsPerHourOcr' => $this->counter($answer, 'docsPerHourOcr'),
			'startupRateOcrMs' => $this->counter($answer, 'startupRateOcrMs'),
		];
	}

	/**
	 * Which of the four sentences the status line shows.
	 *
	 * Order matters and it goes from the most damning to the most harmless. A
	 * page that reports "up to date" while nothing has ever run is the exact
	 * failure the predecessor of this app was known for, so "never run" is
	 * answered first and the pending work stock decides the rest.
	 *
	 * ``$stalledFor`` is the age of the LAST MOVEMENT of either half since plan
	 * 05-20, not the age of the last background job, and the difference is the
	 * whole of DI-05-22: during a long OCR pass the job half stands still by
	 * construction while the container writes thousands of documents, and a
	 * verdict built on one half alone accused it of a stall for eight hours.
	 * ``$lastJobRun`` stays what it was and keeps deciding one question only,
	 * whether anything of this app has ever executed at all.
	 */
	/**
	 * When the container last finished something, or nought if it never did.
	 *
	 * **The finding this method exists for, DI-05-22.** ``runState`` used to ask
	 * one question, how long ago the last background job of this app ran, and it
	 * called everything above half an hour a stall. On an ordinary instance the
	 * crawl and the content work end at about the same time, so the question was
	 * good enough. On the hardware this product is built for it is not: the OCR
	 * pass runs on after the crawl, and in the full run of plan 05-14 it ran on
	 * for eight hours, which was seventy seven per cent of the whole run. The
	 * crawl finished at 01:30Z, the container wrote roughly 6.500 more documents
	 * until 09:27Z, and over all of that time the page said "Indexing has not
	 * progressed" while the coverage figure in the same row climbed from 82 to 99
	 * per cent. That is not a cosmetic defect: an admin who reads it stops the
	 * container, restarts it or files a bug, all three of which cost more than
	 * the eight hours would have.
	 *
	 * **Why the counter and not a timestamp from the container.** The container
	 * knows exactly when it last judged a file, and a field in the status answer
	 * would be the direct measurement. It would also be a measurement taken by a
	 * second clock: two containers, two time zones, a host whose clock drifts,
	 * and the comparison against the Nextcloud clock silently answers "in the
	 * future" or "eight hours ago" for no reason anybody can see. The counter is
	 * a number this page can compare against a number it wrote itself, and both
	 * timestamps in the comparison come from the clock of Nextcloud.
	 *
	 * **Only growth counts.** A counter that fell is a reindex or a data
	 * directory that was cleared, and neither is progress. A counter that stands
	 * still says nothing at all, which is exactly the situation in which the
	 * background job half decides.
	 *
	 * **The first observation of an instance is deliberately not progress.** The
	 * remembered value is nought before the page has ever seen an answer, so a
	 * container that has been indexing for a week and is now genuinely stuck
	 * would look like a jump from nought to fifty thousand and buy itself half an
	 * hour of silence. Requiring a previous figure costs one poll, five seconds,
	 * on a fresh installation and nothing afterwards.
	 *
	 * The write follows the same rule as the two remembered figures above: only
	 * when the value changes, so a page polling every five seconds writes only
	 * while the indexing is actually moving.
	 *
	 * The decision itself is in progressStamp below, which is the same method
	 * without the reading and the writing. Splitting it is what makes it
	 * testable at all: this one needs an appconfig and a container, and that one
	 * needs four numbers.
	 */
	private function backendProgressAt(bool $reachable, int $indexed, int $remembered, int $now): int {
		$stamp = max(0, $this->appConfig->getValueInt(Application::APP_ID, self::KEY_INDEX_PROGRESS));
		$moved = self::progressStamp($reachable, $indexed, $remembered, $stamp, $now);
		if ($moved !== $stamp) {
			$this->appConfig->setValueInt(Application::APP_ID, self::KEY_INDEX_PROGRESS, $moved);
		}

		return $moved;
	}

	/**
	 * The stamp of the last container progress, decided out of five numbers.
	 *
	 * Static and public because it is the arithmetic of DI-05-22 and nothing
	 * else, and because the alternative to that is a unit test which builds a
	 * whole admin view out of twelve doubles in order to ask what a counter that
	 * grew by one means. The reasoning behind every branch is at
	 * backendProgressAt above, which is this method plus the appconfig around
	 * it.
	 *
	 * Returns the previous stamp when nothing moved, so an unchanged answer is
	 * also the signal that nothing has to be written.
	 */
	public static function progressStamp(bool $reachable, int $indexed, int $remembered, int $stamp, int $now): int {
		if (!$reachable || $remembered <= 0 || $indexed <= $remembered) {
			return $stamp;
		}

		return $now;
	}

	private function runState(int $lastJobRun, int $stalledFor, int $scheduled, int $running): string {
		if ($lastJobRun === 0) {
			// Not "idle" and not "stalled": nothing of this app has executed
			// even once. With the default AJAX cron of an instance that is the
			// normal state until somebody uses the web interface, and it is the
			// difference between hours and weeks for the first index.
			return self::RUN_NEVER;
		}

		$open = $scheduled + $running;
		if ($open === 0) {
			// Nothing waiting and a job ran at some point: the work stock is
			// empty, which is the only honest reading of "up to date" this page
			// has. It says when it last looked, not that everything is indexed.
			return self::RUN_IDLE;
		}

		if ($stalledFor > self::STALLED_AFTER_SECONDS) {
			// Work is waiting and nothing has run for half an hour. Never green
			// while nothing moves forward.
			return self::RUN_STALLED;
		}

		return self::RUN_RUNNING;
	}

	/**
	 * The twenty-seven status fields of the container, rebuilt one by one.
	 *
	 * Called with null as well, and then it returns the same twenty-seven keys as
	 * zeros, false, null and empty strings. That is what keeps the caller free
	 * of a second code path: a page that renders "container silent" out of the
	 * same shape it renders a healthy container from cannot forget one of the
	 * two.
	 *
	 * ``embedded`` and ``engineState`` are the two exceptions to that rule and
	 * both of them are deliberate. Each is null when the container did not
	 * report it, which is what a container older than this app looks like, and
	 * null is the only value that keeps that apart from a container that did
	 * report. Nought would merge the first into "no document is findable by
	 * meaning" and "cold" would merge the second into "the model arrives on
	 * first demand", and both are claims about an instance nobody asked
	 * (D-16, T-07-03).
	 *
	 * The six fields of plan 18-10 are expressly **not** a third exception, and
	 * the reason is worth one paragraph because the rule above would suggest
	 * otherwise. Each of them has a resting value that a container reports while
	 * nothing is happening: no rebuild is running, nought documents were carried
	 * over, nought bytes were missing, and the two language lines are empty.
	 * A container too old to know these keys is in exactly that situation from
	 * the page's point of view, so null would buy a distinction with no
	 * consequence anywhere, at the price of six null checks in the template and
	 * six in the script.
	 *
	 * The two fields of plan 25-04, ``precisionActive`` and ``reembedRunning``,
	 * are exceptions of the first kind again, and for the first reason: both are
	 * null when the container did not report them. They are read out of the
	 * object ``model`` of the status answer, whose shape plan 25-12 fixes:
	 * ``precisionChosen`` (string or null), ``precisionActive`` ("int8", "fp32"
	 * or null), ``precisionVerdict`` (string) and ``reembedRunning`` (bool). This
	 * page reads the second and the fourth of them, and since phase 27 the third
	 * as well, as ``precisionVerdict`` (one of five words or null, the line of
	 * state Z13). A container older than that contract
	 * leaves the object out, and the line on the page stays hidden (T-07-03).
	 *
	 * The seven fields of plan 26-05 are exceptions of that same kind. They are
	 * read out of the object ``guard`` of the status answer, whose shape plan
	 * 26-08 fixes: ``chosen`` (profile name or null), ``effective`` (profile
	 * name), ``cap`` (profile name or null), ``cause`` (one of "",
	 * "memory_max_repeated", "oom_kill", "unclean_end"), ``since`` (epoch
	 * seconds or null), ``token`` (32 lower case hex digits or ""),
	 * ``slotsTarget`` (int), ``slotsInForce`` (int) and ``throttled`` (bool).
	 * Every word is judged against a closed set, the token against its shape,
	 * the counters against being a non negative integer and the flag against
	 * being a real boolean. A container older than 1.4 leaves the object out,
	 * every one of the seven fields is null then, and the guard lines on the
	 * page stay hidden (D-26-01, D-26-04).
	 *
	 * @param array<mixed>|null $answer the decoded body, or null when there was none
	 * @return array<string,mixed>
	 */
	private function backend(?array $answer): array {
		$answer ??= [];

		return [
			'indexed' => $this->counter($answer, 'indexed'),
			'truncated' => $this->counter($answer, 'truncated'),
			'embedded' => $this->optionalCounter($answer, 'embedded'),
			'skipped' => $this->counter($answer, 'skipped'),
			'failed' => $this->counter($answer, 'failed'),
			'reasons' => $this->reasons($answer['reasons'] ?? null),
			'aclRows' => $this->counter($answer, 'aclRows'),
			'docs' => $this->counter($answer, 'docs'),
			'indexVersion' => $this->counter($answer, 'indexVersion'),
			'analyzerVersion' => $this->counter($answer, 'analyzerVersion'),
			'wordlistHash' => $this->text($answer, 'wordlistHash'),
			'reindexRequired' => ($answer['reindexRequired'] ?? false) === true,
			'lowDisk' => ($answer['lowDisk'] ?? false) === true,
			'diskFreeBytes' => $this->counter($answer, 'diskFreeBytes'),
			'diskTotalBytes' => $this->counter($answer, 'diskTotalBytes'),
			'indexBytes' => $this->counter($answer, 'indexBytes'),
			'maxFileBytes' => $this->counter($answer, 'maxFileBytes'),
			// The two limits of plan 33-03 that the page names read only in the
			// block "Limits per file" (POL-01). Optional counters: a container of
			// 1.4.x leaves both keys out, and a missing limit is a hidden line on
			// the page, never a limit of nought.
			'maxCells' => $this->optionalCounter($answer, 'maxCells'),
			'extractAddressSpaceBytes' => $this->optionalCounter($answer, 'extractAddressSpaceBytes'),
			'engineState' => self::engineState($answer['engineState'] ?? null),
			// The language diagnosis of plan 18-10, and the two lines are not
			// one line twice. The first is the set the index was built under,
			// the second is the set whose chains really carry terms, and the
			// difference between them is exactly what a rebuild closes. Both go
			// through text(), which cleans and cuts: they are short lists of
			// two letter codes today and they still arrive from across the trust
			// boundary.
			'languagesActive' => $this->text($answer, 'languagesActive'),
			'languagesFilled' => $this->text($answer, 'languagesFilled'),
			// The run that closes that difference, and the reason it did not
			// start. rebuildBlockedBytes is a counter and not a flag on purpose:
			// a banner that says the volume is too full without a figure leaves
			// the admin to guess how much to free.
			'rebuildRunning' => ($answer['rebuildRunning'] ?? false) === true,
			'rebuildDone' => $this->counter($answer, 'rebuildDone'),
			'rebuildTotal' => $this->counter($answer, 'rebuildTotal'),
			'rebuildBlockedBytes' => $this->counter($answer, 'rebuildBlockedBytes'),
			// The precision of the model and whether the vectors are being
			// computed again, both out of the object model (plan 25-04, D-25-13).
			// Judged against a closed set and a real boolean, and null for a
			// container that did not say.
			'precisionActive' => self::precision(self::modelField($answer, 'precisionActive')),
			'reembedRunning' => self::strictFlag(self::modelField($answer, 'reembedRunning')),
			// The verdict of the precision (phase 27, state Z13 of 27-UI-SPEC):
			// one of five words or null, never container text on the page.
			'precisionVerdict' => self::precisionVerdict(self::modelField($answer, 'precisionVerdict')),
			// The memory guard of plan 26-05 (D-26-01): the profile the admin
			// chose and the one in force, both words out of a closed set, so no
			// container text becomes a phrase of the page (T-25-14 pattern).
			'guardChosen' => self::profileName(self::guardField($answer, 'chosen')),
			'guardEffective' => self::profileName(self::guardField($answer, 'effective')),
			// Why the guard lowered the profile, one of three words, or null
			// when it did not lower anything (D-26-01).
			'guardCause' => self::guardCause(self::guardField($answer, 'cause')),
			// Whether the guard holds a confirmation token of the way back, and
			// nothing more (D-27-12): the token itself never leaves the server.
			// ProbeService reads it out of a fresh status answer on its own when
			// a probe for the chosen profile ends with "fits", and stores it as
			// the confirmation; the page only needs to know that there is one to
			// confirm. Only 32 lower case hex digits count as a token.
			'guardConfirmable' => self::hexToken(self::guardField($answer, 'token')) !== null,
			// The OCR slots the profile asks for and the ones in force, and
			// whether the guard throttles them (D-26-02). Counters are non
			// negative integers or null, the flag is a real boolean or null.
			'slotsTarget' => self::guardCounter(self::guardField($answer, 'slotsTarget')),
			'slotsInForce' => self::guardCounter(self::guardField($answer, 'slotsInForce')),
			'slotsThrottled' => self::strictFlag(self::guardField($answer, 'throttled')),
			// Since when the content gateway has not answered the indexing,
			// epoch seconds of the first aborted pass, or null (issue #36,
			// Befund D, plan 40-06). An optional counter: a container before
			// 1.6.0 leaves the key out, a gateway that answers sends null, and
			// both are a hidden sentence on the page, never a date of nought.
			'gatewayUnavailableSince' => $this->optionalCounter($answer, 'gatewayUnavailableSince'),
			// Since when a long queue holds the comparison run back, epoch
			// seconds, sent by the container from one interval on, or null
			// (issue #25, F2, plan 45-24). An optional counter: a container
			// before 1.7.0 leaves the key out, and both are a hidden sentence.
			'reconcileHeldSince' => $this->optionalCounter($answer, 'reconcileHeldSince'),
			'note' => $this->text($answer, 'note'),
		];
	}

	/**
	 * One counter of the container answer, as a non negative integer.
	 *
	 * A value that is not an integer is a zero and not a cast, because casting
	 * turns a sentence into a nought while looking like arithmetic. Negative is
	 * refused for the same reason: there is no counter in this protocol that can
	 * legitimately be below zero, and a negative one on the page would read as a
	 * defect of the page.
	 *
	 * @param array<mixed> $answer
	 */
	private function counter(array $answer, string $key): int {
		$value = $answer[$key] ?? null;

		return is_int($value) && $value >= 0 ? $value : 0;
	}

	/**
	 * One counter of the container answer that may be missing, as null.
	 *
	 * The same judgement as counter() above with one difference: a value that is
	 * not there and a value of nought are two different findings here, and the
	 * caller decides what to do with each. Used for the few fields a container
	 * of an older release does not report (``embedded``, and since plan 33-06
	 * ``maxCells`` and ``extractAddressSpaceBytes``), and the reason it exists
	 * rather than being a nullable branch inside counter() is that every other
	 * counter of this protocol is a number this container can always answer, so
	 * making them all nullable would put a null check on seventeen call sites in
	 * order to serve three.
	 *
	 * @param array<mixed> $answer
	 */
	private function optionalCounter(array $answer, string $key): ?int {
		$value = $answer[$key] ?? null;

		return is_int($value) && $value >= 0 ? $value : null;
	}

	/**
	 * The state of the embedding engine of the container, or null when it did
	 * not say.
	 *
	 * Judged against a closed list and never cast. Every other free text field
	 * of this answer goes through text(), which cleans and cuts a sentence
	 * somebody may read; this one is not a sentence at all, it is one of five
	 * words, and it decides which sentence the page shows. A value from outside
	 * the list is refused rather than shortened, because there is no honest
	 * shortening of a state that does not exist (T-07-02).
	 *
	 * Null and not the cold state for the reason optionalCounter() exists: a
	 * container older than this app leaves the key out, and an update in the
	 * wrong order would otherwise have the page claim a state nobody reported.
	 * Cold reads as "the model arrives on first demand", which is a promise
	 * about a container that has not said a word (T-07-03).
	 *
	 * Static and public for the reason coverageShare() above is: it is the
	 * judgement and nothing else, and the alternative is a unit test that builds
	 * a whole admin view out of twelve doubles in order to ask what becomes of a
	 * word that is not in a list of five.
	 */
	public static function engineState(mixed $value): ?string {
		return is_string($value) && in_array($value, self::ENGINE_STATES, true) ? $value : null;
	}

	/**
	 * One field of the object ``model`` of the container answer, or null.
	 *
	 * Robust against an answer without that object and against one where it is
	 * not an object at all, which is what a container older than plan 25-12 and
	 * a garbled answer look like. The value itself is not judged here; that is
	 * what precision() and strictFlag() below are for.
	 *
	 * @param array<mixed> $answer
	 */
	public static function modelField(array $answer, string $key): mixed {
		$model = $answer['model'] ?? null;

		return is_array($model) ? ($model[$key] ?? null) : null;
	}

	/**
	 * The active precision of the model, one of two words, or null.
	 *
	 * The same judgement as engineState() above and for the same reason: the
	 * word decides a line an admin reads, and it comes from across the trust
	 * boundary, so it is refused rather than cast or shortened (T-25-13).
	 */
	public static function precision(mixed $value): ?string {
		return is_string($value) && in_array($value, self::PRECISIONS, true) ? $value : null;
	}

	/**
	 * The verdict of the precision, one of five words, or null.
	 *
	 * Null for the empty word of the protocol as well, which means that there is
	 * nothing to say, and for everything outside the list (T-26-16 pattern).
	 */
	public static function precisionVerdict(mixed $value): ?string {
		return is_string($value) && in_array($value, self::PRECISION_VERDICTS, true) ? $value : null;
	}

	/**
	 * A flag of the container answer, taken over only when it is a real boolean.
	 *
	 * Null for everything else, and deliberately not false: "the container did
	 * not say" and "no re-embedding is running" are two findings, and a one or a
	 * "yes" is neither of them (T-25-13).
	 */
	public static function strictFlag(mixed $value): ?bool {
		return is_bool($value) ? $value : null;
	}

	/**
	 * One field of the object ``guard`` of the container answer, or null.
	 *
	 * The same robustness as modelField() above (plan 26-05): an answer without
	 * that object, which is what a container older than 1.4 looks like, and one
	 * where it is not an object at all both give null. The value itself is
	 * judged by profileName(), guardCause(), hexToken(), guardCounter() and
	 * strictFlag().
	 *
	 * @param array<mixed> $answer
	 */
	public static function guardField(array $answer, string $key): mixed {
		$guard = $answer['guard'] ?? null;

		return is_array($guard) ? ($guard[$key] ?? null) : null;
	}

	/**
	 * A profile name reported by the memory guard, one of three words, or null.
	 *
	 * Refused rather than cast or shortened, for the reason precision() is: the
	 * word decides a line an admin reads (T-26-15).
	 */
	public static function profileName(mixed $value): ?string {
		return is_string($value) && in_array($value, self::GUARD_PROFILES, true) ? $value : null;
	}

	/**
	 * The cause of a reduction by the memory guard, one of three words, or null.
	 *
	 * Null for the empty string of the protocol as well, which means that the
	 * guard lowered nothing, and for everything outside the list (T-26-15).
	 */
	public static function guardCause(mixed $value): ?string {
		return is_string($value) && in_array($value, self::GUARD_CAUSES, true) ? $value : null;
	}

	/**
	 * The confirmation token of the way back, 32 lower case hex digits, or null.
	 *
	 * Since D-27-12 the token no longer reaches the page: backend() turns it
	 * into guardConfirmable, and ProbeService stores it as the confirmation.
	 * Anything that does not have exactly that shape is refused and never
	 * trimmed (T-26-15, T-26-16). The modifier D keeps the dollar from accepting
	 * a trailing newline.
	 */
	public static function hexToken(mixed $value): ?string {
		return is_string($value) && preg_match('/^[0-9a-f]{32}$/D', $value) === 1 ? $value : null;
	}

	/**
	 * A slot counter of the memory guard, a non negative integer, or null.
	 *
	 * The judgement of optionalCounter() for a value that has already been read
	 * out of the object guard: a string "4" or a negative number is refused and
	 * not cast (T-26-15).
	 */
	public static function guardCounter(mixed $value): ?int {
		return is_int($value) && $value >= 0 ? $value : null;
	}

	/**
	 * One field of the object ``profile`` of the container answer, or null.
	 *
	 * The robustness of modelField() and guardField(): a container without the
	 * object and one that sends something else than an object both give null,
	 * and the page says "This backend does not report its hardware yet" (Z15).
	 *
	 * @param array<mixed> $answer
	 */
	public static function profileField(array $answer, string $key): mixed {
		$profile = $answer['profile'] ?? null;

		return is_array($profile) ? ($profile[$key] ?? null) : null;
	}

	/**
	 * One field of the object ``probe`` of the container answer, or null.
	 *
	 * A container older than phase 27 leaves the object out; probeSupported is
	 * false then and the probe buttons stay disabled (Z15).
	 *
	 * @param array<mixed> $answer
	 */
	public static function probeField(array $answer, string $key): mixed {
		$probe = $answer['probe'] ?? null;

		return is_array($probe) ? ($probe[$key] ?? null) : null;
	}

	/**
	 * A step of the probe, one of PROBE_STEPS, or the empty string.
	 *
	 * The empty string and not null, because it is the idle value of the
	 * protocol as well; the page shows a step only for a word of the list.
	 */
	public static function stepCode(mixed $value): string {
		return is_string($value) && in_array($value, self::PROBE_STEPS, true) ? $value : '';
	}

	/**
	 * A non negative integer, or null for everything else, never cast.
	 */
	public static function nonNegativeInt(mixed $value): ?int {
		return is_int($value) && $value >= 0 ? $value : null;
	}

	/**
	 * One free text field of the container answer, cleaned and cut.
	 *
	 * Both fields this applies to are shown to an admin, and both come from
	 * across the trust boundary. PlainText::bounded is the same cleaning the
	 * search results go through, so a control character or a megabyte of text
	 * cannot reach the page from here either.
	 *
	 * @param array<mixed> $answer
	 */
	private function text(array $answer, string $key): string {
		$value = $answer[$key] ?? null;
		if (!is_string($value)) {
			return '';
		}

		return PlainText::bounded($value, self::MAX_TEXT_LENGTH) ?? '';
	}

	/**
	 * The reason breakdown of the container, state by state and code by code.
	 *
	 * The state has to be one of the three this app knows, because the page has
	 * a column for each and nowhere to put a fourth. The reason code only has to
	 * have the shape of a code: a code that is in the container and not yet in
	 * FileStateService::REASONS is the drift the three lists are tested against,
	 * and hiding it here would hide the only symptom. What is refused is a key
	 * that is not a code at all, which is where a path or a fragment of markup
	 * would arrive.
	 *
	 * @return array<string,array<string,int>>
	 */
	private function reasons(mixed $reasons): array {
		if (!is_array($reasons)) {
			return [];
		}

		$clean = [];
		foreach (FileStateService::STATES as $state) {
			$breakdown = $reasons[$state] ?? null;
			if (!is_array($breakdown)) {
				continue;
			}

			$perState = [];
			foreach ($breakdown as $reason => $count) {
				if (!is_string($reason) || preg_match(self::REASON_PATTERN, $reason) !== 1) {
					continue;
				}
				if (!is_int($count) || $count < 0) {
					continue;
				}
				$perState[$reason] = $count;
			}

			if ($perState !== []) {
				$clean[$state] = $perState;
			}
		}

		return $clean;
	}

	/**
	 * The identity the call to the container travels under.
	 *
	 * The status route of the container reads no identity at all, but
	 * exAppRequest demands one and AppAPI signs the header with it. The session
	 * user is the honest answer: this method is only ever reached from an admin
	 * session, because the only route into it carries no attribute that would
	 * let anybody else in. An empty string is left as an empty string rather
	 * than substituted with a fixed name, so that a call without a session fails
	 * in ExAppService, where the failure has a log line, instead of succeeding
	 * under an identity nobody chose.
	 */
	private function userId(): string {
		return $this->userSession->getUser()?->getUID() ?? '';
	}
}
