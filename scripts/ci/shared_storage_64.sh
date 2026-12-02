#!/usr/bin/env bash
# Test setup of issue #64 (plan 47-04, PRUEF-07): ten Team Folders on one
# storage, the layout of the reporter, with guards against a test that is
# green only because the layout is not there.
#
# Why the guards. groupfolders 21 to 23 give every new Team Folder a storage of
# its own; the defect of #64 needs many Team Folder mounts on ONE storage (the
# root jail of older folders). scripts/ci/groupfolders_root_jail.php moves ten
# fresh folders T01 to T10 into the root jail on the storage of the data
# directory; an eleventh folder K11 keeps its own storage as the control. The
# guard phase stops the run red unless oc_mounts shows exactly one storage with
# ten Team Folder roots and one with one, and unless the companion route
# GET /ocs/v2.php/apps/findling/mounts lists ten mounts of that one storage.
# Without both, every later number would be worthless (pitfall P1).
#
# Two expectations (EXPECT, required):
#   loop   the positive control at v1.7.1: delete jobs for living files of the
#          other Team Folders MUST appear; a run without them is red, because
#          then the setup does not show the defect.
#   fixed  the candidate: no such delete job and no tombstone on a living file,
#          every mount of the second round reports unchanged > 0, the second
#          round indexes nothing, and a real delete, a restore from the trash
#          bin and a move between two Team Folders still work (realchange).
#
# Phases (PHASES, default all of them, in this order). Each can be run again
# on its own, so plan 47-05 can repeat the guard and the evaluation as its
# verification. Each ends the script with its own exit code on failure:
#   setup       3  users, group, folders T01 to T10 and K11, root jail, files:scan
#   guard       1  oc_mounts and GET /mounts (exit 1, as the plan demands)
#   upload      4  reconcile off, seed file, crawl, catch-up of 1.5 done, three
#                  text files per folder over WebDAV, first indexing complete
#   reconcile   5  two rounds with FINDLING_RECONCILE_MIN_INTERVAL_HOURS=1,
#                  sampling the queue and the tombstones while they run
#   evaluate    6  the numbers against EXPECT
#   realchange  7  fixed only: delete in T04, restore, move from T02 to T07
#   usage error 2
#
# How a round is made due, the way coverage_e2e.sh does it (age_sweep_stamp):
# the backend is stopped, the finished stamps of the reconcile bookmarks are
# aged by RECONCILE_AGE_SECONDS (three hours, more than twice the interval of
# one hour, so the preferred hour does not matter), and the backend starts
# again with the reconcile switched on.
#
# Environment (CI defaults in brackets):
#   EXPECT          loop or fixed (required)
#   PHASES          space separated list (all six)
#   OCC             command prefix that runs occ (./occ)
#   NC_URL          base URL of the instance (http://localhost:8080)
#   EXAPP_SECRET    secret of the ExApp registration (required)
#   EXAPP_VERSION   version the registration announces (from
#                   ${SRC}/backend/appinfo/info.xml)
#   EXAPP_URL       base URL of the backend itself, for GET /diagnose
#                   (http://127.0.0.1:${EXAPP_PORT:-10035})
#   SRC             checkout the instance was set up from (findling-src)
#   NCSQL           command prefix that runs one SQL statement, given as the
#                   last argument, against the Nextcloud database (sqlite3 on
#                   data/owncloud.db, read only)
#   STATEDB         the same for state.db of the backend, reading AND writing
#                   (sqlite3 on ${RUNNER_TEMP}/findling/state.db)
#   EXAPP_LOG_CMD   command that prints the whole backend log
#                   (cat ${RUNNER_TEMP}/exapp.log)
#   BACKEND_CTL     command for a backend this script does not start itself:
#                   "${BACKEND_CTL} stop" and "${BACKEND_CTL} start quiet|reconcile"
#                   (empty: the host process of setup-test-nc, restarted here
#                   out of ${SRC}/backend/.venv like coverage_e2e.sh does)
#   PHP_RUN         command prefix that runs php in the server root (php)
#   ROOT_JAIL_PHP   path of groupfolders_root_jail.php as PHP_RUN sees it
#                   (next to this script)
#   CURL            curl (curl), replaceable for the gate test
#   STATE_DIR       numbers this script keeps between its phases
#                   (${RUNNER_TEMP}/shared-storage-64)
#   TAG             suffix of the test accounts (ci)
#   INDEX_TIMEOUT, ROUND_TIMEOUT, DRAIN_TIMEOUT, CATCHUP_TIMEOUT  seconds
#
# Local harness (plan 47-05), for example:
#   OCC="docker exec -e OC_PASS -u www-data -w /var/www/html findling-nextcloud php occ"
#   PHP_RUN="docker exec -u www-data -w /var/www/html findling-nextcloud php"
#   ROOT_JAIL_PHP=/tmp/groupfolders_root_jail.php   (after docker cp)
#   plus NCSQL, STATEDB, EXAPP_LOG_CMD, EXAPP_URL and BACKEND_CTL for that stack.
#
# Output: counts, folder labels (T01 to T10, K11) and file numbers within a
# folder only. No file content, no marker word, no path.

set -euo pipefail
shopt -s inherit_errexit

PHASE_CODE=2

fail() {
	echo "::error::$*"
	exit "${PHASE_CODE}"
}

log() {
	printf '%s\n' "$*"
}

# SS64_LIBRARY=1: sourced for its functions only (plumbing, diagnosis, search,
# crawl, drain, the backend control), by scripts/ci/upgrade_64_from_1_7_1.sh,
# so the upgrade proof of plan 47-10 shares them instead of copying them. No
# phase runs then, and EXPECT and PHASES are not read.
if [ "${SS64_LIBRARY:-0}" = "1" ]; then
	EXPECT="${EXPECT:-fixed}"
	PHASES=""
else
	: "${EXPECT:?EXPECT is required, loop or fixed}"
	case "${EXPECT}" in
		loop | fixed) ;;
		*) fail "EXPECT has to be loop or fixed, got '${EXPECT}'" ;;
	esac
	PHASES="${PHASES:-setup guard upload reconcile evaluate realchange}"
	for phase in ${PHASES}; do
		case "${phase}" in
			setup | guard | upload | reconcile | evaluate | realchange) ;;
			*) fail "unknown phase '${phase}', expected setup, guard, upload, reconcile, evaluate or realchange" ;;
		esac
	done
fi
: "${EXAPP_SECRET:?EXAPP_SECRET is required}"

OCC="${OCC:-./occ}"
NC_URL="${NC_URL:-http://localhost:8080}"
SRC="${SRC:-findling-src}"
EXAPP_URL="${EXAPP_URL:-http://127.0.0.1:${EXAPP_PORT:-10035}}"
RUN_TEMP="${RUNNER_TEMP:-${TMPDIR:-/tmp}}"
STATE_DIR="${STATE_DIR:-${RUN_TEMP}/shared-storage-64}"
NC_DB="${NC_DB:-data/owncloud.db}"
STATE_DB="${STATE_DB:-${RUN_TEMP}/findling/state.db}"
EXAPP_LOG="${EXAPP_LOG:-${RUN_TEMP}/exapp.log}"
EXAPP_PID="${EXAPP_PID:-${RUN_TEMP}/exapp.pid}"
BACKEND_DIR="${BACKEND_DIR:-${SRC}/backend}"
PHP_RUN="${PHP_RUN:-php}"
ROOT_JAIL_PHP="${ROOT_JAIL_PHP:-$(dirname "$0")/groupfolders_root_jail.php}"
CURL="${CURL:-curl}"
TAG="${TAG:-ci}"
INDEX_TIMEOUT="${INDEX_TIMEOUT:-900}"
ROUND_TIMEOUT="${ROUND_TIMEOUT:-1200}"
DRAIN_TIMEOUT="${DRAIN_TIMEOUT:-900}"
CATCHUP_TIMEOUT="${CATCHUP_TIMEOUT:-900}"
RECONCILE_AGE_SECONDS=10800

for tool in jq base64 sha256sum; do
	command -v "${tool}" > /dev/null || fail "${tool} is not on PATH"
done
mkdir -p "${STATE_DIR}"

if [ -z "${EXAPP_VERSION:-}" ]; then
	EXAPP_VERSION=$(sed -n 's:.*<version>\(.*\)</version>.*:\1:p' "${SRC}/backend/appinfo/info.xml" 2> /dev/null | head -n 1 || true)
fi
[ -n "${EXAPP_VERSION:-}" ] || fail "EXAPP_VERSION is empty and ${SRC}/backend/appinfo/info.xml gave none"

# The test folders, the control last. Labels only, the ids come from groupfolders.
SHARED_LABELS=(T01 T02 T03 T04 T05 T06 T07 T08 T09 T10)
CONTROL_LABEL=K11
ALL_LABELS=("${SHARED_LABELS[@]}" "${CONTROL_LABEL}")
FILES_PER_FOLDER=3
GROUP="ss64-${TAG}"
MEMBERS=("ss64-${TAG}-a" "ss64-${TAG}-b")
# Test only password of throwaway accounts.
PASS="Findling-ss64-${TAG}-2026-pw"

# -- plumbing ------------------------------------------------------------------

occ() {
	# Same retry as team_folder_acl.sh: a SQLite instance answers a write now
	# and then with "database is locked", and such a command did nothing.
	local out rc
	for _ in 1 2 3 4 5; do
		rc=0
		# shellcheck disable=SC2086
		out=$(MSYS_NO_PATHCONV=1 ${OCC} "$@" 2>&1) || rc=$?
		if [ "${rc}" -ne 0 ] && [[ "${out}" == *"database is locked"* ]]; then
			sleep 2
			continue
		fi
		break
	done
	[ -z "${out}" ] || printf '%s\n' "${out}"
	return "${rc}"
}

ncsql() {  # $1 one SQL statement against the Nextcloud database
	if [ -n "${NCSQL:-}" ]; then
		# shellcheck disable=SC2086
		MSYS_NO_PATHCONV=1 ${NCSQL} "$1" | tr -d '\r'
	else
		sqlite3 -readonly -cmd ".timeout 10000" "${NC_DB}" "$1" | tr -d '\r'
	fi
}

statedb() {  # $1 one SQL statement against state.db of the backend
	if [ -n "${STATEDB:-}" ]; then
		# shellcheck disable=SC2086
		MSYS_NO_PATHCONV=1 ${STATEDB} "$1" | tr -d '\r'
	else
		# Never opened before the backend made it: the sqlite3 shell would leave
		# an empty file behind, and a zero byte state.db is a broken one.
		[ -f "${STATE_DB}" ] || return 1
		sqlite3 -cmd ".timeout 10000" "${STATE_DB}" "$1" | tr -d '\r'
	fi
}

backend_log() {
	if [ -n "${EXAPP_LOG_CMD:-}" ]; then
		# shellcheck disable=SC2086
		${EXAPP_LOG_CMD} 2>&1 | tr -d '\r'
	else
		tr -d '\r' < "${EXAPP_LOG}"
	fi
}

log_mark() {
	backend_log | wc -l | tr -d '[:space:]'
}

log_since() {  # $1 mark; the log lines after it
	backend_log | tail -n +"$(($1 + 1))"
}

log_between() {  # $1 first mark, $2 last mark
	backend_log | sed -n "$(($1 + 1)),$2p"
}

# The AppAPI headers of a request the backend makes, for the companion routes
# that only the ExApp may call. An empty user id, as the backend sends for its
# own calls.
nc_mounts_json() {
	local auth
	auth=$(printf ':%s' "${EXAPP_SECRET}" | base64 -w0)
	${CURL} -sS -m 60 \
		-H 'AA-VERSION: 2.2.0' \
		-H 'EX-APP-ID: findling_backend' \
		-H "EX-APP-VERSION: ${EXAPP_VERSION}" \
		-H "AUTHORIZATION-APP-API: ${auth}" \
		-H 'OCS-APIRequest: true' -H 'Accept: application/json' \
		"${NC_URL}/ocs/v2.php/apps/findling/mounts" | tr -d '\r'
}

# GET /diagnose of the backend for one file id: "<state> <deletedAt>", the
# existing diagnosis route and the one that carries the tombstone as a number
# ("unreadable 0" when there is no answer).
diag() {
	local auth answer out
	auth=$(printf 'admin:%s' "${EXAPP_SECRET}" | base64 -w0)
	answer=$(${CURL} -sS -m 30 \
		-H 'AA-VERSION: 2.2.0' \
		-H 'EX-APP-ID: findling_backend' \
		-H "EX-APP-VERSION: ${EXAPP_VERSION}" \
		-H "AUTHORIZATION-APP-API: ${auth}" \
		"${EXAPP_URL}/diagnose?fileId=$1" 2> /dev/null | tr -d '\r' || true)
	out=$(printf '%s' "${answer}" | jq -r '"\(.state // "none") \(.deletedAt // 0)"' 2> /dev/null | tr -d '\r' || true)
	# An empty or broken answer is "unreadable" and never a verdict: an empty
	# deletedAt must not read as a tombstone, nor as none.
	case "${out}" in
		*' '[0-9]*) printf '%s' "${out}" ;;
		*) printf 'unreadable 0' ;;
	esac
}

dav() {  # $1 user, then curl arguments
	local user="$1"
	shift
	${CURL} -sfS -u "${user}:${PASS}" "$@"
}

fileid_of() {  # $1 user, $2 path below the files root
	dav "$1" -X PROPFIND -H 'Depth: 0' \
		--data '<?xml version="1.0"?><d:propfind xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns"><d:prop><oc:fileid/></d:prop></d:propfind>' \
		"${NC_URL}/remote.php/dav/files/$1/$2" | tr -d '\r' | sed -n 's|.*<oc:fileid>\([0-9]*\)</oc:fileid>.*|\1|p'
}

hits() {  # $1 user, $2 term; the number of findling entries, "error" on failure
	${CURL} -sfS -G -u "$1:${PASS}" \
		-H 'OCS-APIRequest: true' -H 'Accept: application/json' \
		--data-urlencode "term=$2" --data-urlencode 'limit=100' \
		"${NC_URL}/ocs/v2.php/search/providers/findling/search" \
		| jq -r '.ocs.data.entries | length' | tr -d '\r' || printf 'error'
}

marker_of() {  # $1 label, $2 number; a content only word without i, l and o
	local hex letters='abcdefghjkmnpqrs' word='zs' i
	hex=$(printf 'shared-storage-64-%s-%s-%s' "${TAG}" "$1" "$2" | sha256sum | cut -c1-10)
	for ((i = 0; i < 10; i++)); do
		word+="${letters:$((16#${hex:i:1})):1}"
	done
	printf '%s' "${word}"
}

need() {  # $1 file in STATE_DIR, $2 phase that writes it
	[ -s "${STATE_DIR}/$1" ] || fail "${STATE_DIR}/$1 is missing, run the phase $2 first"
}

folder_field() {  # $1 label, $2 column (2 folder id, 3 storage id, 4 root id)
	awk -F '\t' -v label="$1" -v column="$2" '$1 == label { print $column }' "${STATE_DIR}/folders.tsv"
}

file_ids() {  # $1 shared|control|all; the file ids of the test files, comma separated
	awk -F '\t' -v which="$1" -v control="${CONTROL_LABEL}" '
		which == "all" || (which == "control") == ($1 == control) { ids = ids (ids == "" ? "" : ",") $3 }
		END { print ids }' "${STATE_DIR}/files.tsv"
}

open_rows() {
	occ findling:index | tr -d '\r' | awk '
		$1 == "scheduled" { scheduled = $2 }
		/^  handed to the worker/ { running = $NF }
		END { print (scheduled + 0) + (running + 0) }'
}

CRAWL_SQL="SELECT COUNT(*) FROM oc_jobs
  WHERE class = 'OCA\\Findling\\BackgroundJobs\\SchedulerJob'
     OR (class = 'OCA\\Findling\\BackgroundJobs\\StorageCrawlJob' AND argument NOT LIKE '%recount%');"
crawl_pending() {
	ncsql "${CRAWL_SQL}"
}

run_crawl() {
	# shellcheck disable=SC2086
	MSYS_NO_PATHCONV=1 timeout 120 ${OCC} background-job:worker 'OCA\Findling\BackgroundJobs\SchedulerJob' --once > /dev/null 2>&1 || true
	local round
	for round in $(seq 1 30); do
		[ "$(crawl_pending)" = "0" ] && return 0
		# shellcheck disable=SC2086
		MSYS_NO_PATHCONV=1 timeout 240 ${OCC} background-job:worker 'OCA\Findling\BackgroundJobs\StorageCrawlJob' --stop_after 60 > /dev/null 2>&1 || true
	done
	[ "$(crawl_pending)" = "0" ] || fail "the crawl did not end after ${round} worker runs"
}

# -- sampling: delete jobs and tombstones while a round runs -------------------

# A delete job leaves oc_findling_queue as soon as the poller has carried it
# out, so the queue is sampled while the rounds run, and every file id ever
# seen with a delete row is kept (ids stay in STATE_DIR, only counts are
# printed). A carried out job leaves a tombstone, so the tombstones on files
# that still live are sampled as well: together they are the delete jobs the
# defect makes, whether the poller was faster than the sample or not.
LIVING_SHARED="f.path LIKE '__groupfolders/%' AND f.path NOT LIKE '__groupfolders/trash/%' AND f.path NOT LIKE '__groupfolders/versions/%'"
LIVING_CONTROL="f.path NOT LIKE 'trash/%' AND f.path NOT LIKE 'versions/%' AND f.path NOT LIKE '__groupfolders/trash/%'"

sample() {  # $1 stage name; appends to the id lists of that stage
	local stage="$1" shared control fid deleted
	shared=$(file_ids shared)
	control=$(file_ids control)
	ncsql "SELECT DISTINCT q.file_id FROM oc_findling_queue q JOIN oc_filecache f ON f.fileid = q.file_id
		WHERE q.kind = 'delete' AND q.file_id IN (${shared}) AND ${LIVING_SHARED};" >> "${STATE_DIR}/${stage}.jobs-shared"
	ncsql "SELECT DISTINCT q.file_id FROM oc_findling_queue q JOIN oc_filecache f ON f.fileid = q.file_id
		WHERE q.kind = 'delete' AND q.file_id IN (${control}) AND ${LIVING_CONTROL};" >> "${STATE_DIR}/${stage}.jobs-control"
	for fid in $(ncsql "SELECT f.fileid FROM oc_filecache f WHERE f.fileid IN (${shared}) AND ${LIVING_SHARED};"); do
		read -r _ deleted <<< "$(diag "${fid}")"
		if [ "${deleted:-0}" != "0" ]; then
			printf '%s\n' "${fid}" >> "${STATE_DIR}/${stage}.tombs-shared"
		fi
	done
	for fid in $(ncsql "SELECT f.fileid FROM oc_filecache f WHERE f.fileid IN (${control}) AND ${LIVING_CONTROL};"); do
		read -r _ deleted <<< "$(diag "${fid}")"
		if [ "${deleted:-0}" != "0" ]; then
			printf '%s\n' "${fid}" >> "${STATE_DIR}/${stage}.tombs-control"
		fi
	done
}

seen() {  # $1 stage, $2 kind (jobs-shared, jobs-control, tombs-shared, tombs-control); distinct ids
	sort -u "${STATE_DIR}/$1.$2" 2> /dev/null | grep -c '[0-9]' || true
}

seen_except() {  # $1 stage, $2 kind, $3 file id left out; distinct ids
	sort -u "${STATE_DIR}/$1.$2" 2> /dev/null | grep -vx -- "$3" | grep -c '[0-9]' || true
}

seen_id() {  # $1 stage, $2 kind, $3 file id; 1 when that id was seen, else 0
	if grep -qx -- "$3" "${STATE_DIR}/$1.$2" 2> /dev/null; then
		printf '1'
	else
		printf '0'
	fi
}

drain() {  # $1 stage to sample into, empty for none
	local deadline=$(($(date +%s) + DRAIN_TIMEOUT)) open crawl calm=0
	while :; do
		[ -z "$1" ] || sample "$1"
		open=$(open_rows)
		crawl=$(crawl_pending)
		if [ "${open}" = "0" ] && [ "${crawl}" = "0" ]; then
			calm=$((calm + 1))
			[ "${calm}" -ge 3 ] && return 0
		else
			calm=0
		fi
		[ "$(date +%s)" -lt "${deadline}" ] || fail "the queue did not drain within ${DRAIN_TIMEOUT} s (open=${open}, crawl=${crawl})"
		sleep 10
	done
}

# -- the backend ---------------------------------------------------------------

backend_stop() {
	if [ -n "${BACKEND_CTL:-}" ]; then
		# shellcheck disable=SC2086
		${BACKEND_CTL} stop
		return
	fi
	local pid
	pid=$(cat "${EXAPP_PID}" 2> /dev/null || true)
	[ -n "${pid}" ] || return 0
	kill -TERM "${pid}" 2> /dev/null || true
	for _ in $(seq 1 90); do
		kill -0 "${pid}" 2> /dev/null || return 0
		sleep 1
	done
	kill -9 "${pid}" 2> /dev/null || true
	sleep 2
}

backend_start() {  # $1 quiet (reconcile off) or reconcile (on, interval one hour)
	local mode="$1"
	if [ -n "${BACKEND_CTL:-}" ]; then
		# shellcheck disable=SC2086
		${BACKEND_CTL} start "${mode}"
		return
	fi
	local py="${BACKEND_DIR}/.venv/bin/python"
	[ -x "${py}" ] || fail "no interpreter at ${py}; the locked environment of ${BACKEND_DIR} is not installed"
	(
		cd "${BACKEND_DIR}"
		export APP_ID=findling_backend
		export APP_SECRET="${EXAPP_SECRET}"
		export APP_PORT="${EXAPP_PORT:-10035}"
		export APP_VERSION="${EXAPP_VERSION}"
		export APP_HOST=127.0.0.1
		export NEXTCLOUD_URL="${NC_URL}"
		export APP_PERSISTENT_STORAGE="${RUN_TEMP}/findling"
		export FINDLING_EMBED_ENABLED=false
		if [ "${mode}" = "reconcile" ]; then
			export FINDLING_RECONCILE_ENABLED=true
			export FINDLING_RECONCILE_MIN_INTERVAL_HOURS=1
		else
			export FINDLING_RECONCILE_ENABLED=false
		fi
		exec .venv/bin/python -m findling.main >> "${EXAPP_LOG}" 2>&1
	) &
	echo $! > "${EXAPP_PID}"
	for _ in $(seq 1 60); do
		if ${CURL} -sf "${EXAPP_URL}/heartbeat" > /dev/null 2>&1; then
			# The toggle hands the very first PUT /enabled to a backend that was
			# registered while no process listened; that call arms the poller. A
			# restart needs no delivery, the backend re-arms itself over
			# armed.marker on the volume. Worse, the toggle harms a restart: the
			# fresh process claims queue rows at once, and a claim that falls
			# into the disable window gets a 412 off the content gateway and
			# parks the file as failed with no retry inside the test window (CI
			# run 46949839221, stable33, T04/1 restored). So the toggle runs
			# only while the mark is not there yet.
			if [ ! -f "${RUN_TEMP}/findling/armed.marker" ]; then
				occ app_api:app:disable findling_backend > /dev/null
				occ app_api:app:enable findling_backend > /dev/null
			fi
			log "backend up (${mode})"
			return 0
		fi
		sleep 1
	done
	fail "the backend did not answer on its heartbeat within 60 s"
}

backend_restart() {  # $1 mode
	backend_stop
	backend_start "$1"
}

# The finished stamps of the reconcile bookmarks, three hours older, while no
# backend runs. The table of 1.7.1 (reconcile) and the one of 1.7.2
# (reconcile_mounts), whichever exists.
age_stamps() {
	local table
	for table in reconcile reconcile_mounts; do
		if [ "$(statedb "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name = '${table}';")" = "1" ]; then
			statedb "UPDATE ${table} SET finished_at = finished_at - ${RECONCILE_AGE_SECONDS} WHERE finished_at IS NOT NULL;"
		fi
	done
}

# One reconcile round made due and waited for; the marks of the log go to
# STATE_DIR as <name>.start and <name>.end.
one_round() {  # $1 name of the round, $2 stage to sample into
	local name="$1" stage="$2" mark deadline
	backend_stop
	age_stamps
	mark=$(log_mark)
	printf '%s\n' "${mark}" > "${STATE_DIR}/${name}.start"
	backend_start reconcile
	deadline=$(($(date +%s) + ROUND_TIMEOUT))
	while :; do
		sample "${stage}"
		# grep -c reads the whole log. grep -q leaves at the first hit while
		# tail still writes the sampler lines behind it, and under pipefail
		# that broken pipe read as "no round" (CI run 46928982399: every
		# round of the candidate timed out with the round line in the log).
		if [ "$(log_since "${mark}" | grep -c 'reconcile round walked' || true)" != "0" ]; then
			break
		fi
		[ "$(date +%s)" -lt "${deadline}" ] || fail "${name}: no 'reconcile round walked' within ${ROUND_TIMEOUT} s"
		sleep 5
	done
	drain "${stage}"
	log_mark > "${STATE_DIR}/${name}.end"
	log "${name}: walked, $(log_between "${mark}" "$(cat "${STATE_DIR}/${name}.end")" | grep -c 'reconcile round walked' || true) walked round line(s)"
}

# -- phase setup -----------------------------------------------------------------

# The id of the Team Folder with mount point $m in the output of
# "occ groupfolders:list --output=json". groupfolders 22.0.7 prints a list with
# the key mountPoint (plan 47-05, local instance); mount_point stays for the
# object keyed by id that older versions print. Asking for mount_point alone
# found nothing there, and a second setup would have made every folder again.
# shellcheck disable=SC2016  # $m is a jq variable, not a shell one
FOLDER_ID_JQ='(if type == "object" then [.[]] else . end) | map(select(.mountPoint == $m or .mount_point == $m)) | .[0].id // empty'

phase_setup() {
	PHASE_CODE=3
	local label id out folder storage root ids=()

	# Users and the group first, mapped to no folder yet: a file system that is
	# set up before the root jail would register the separate storages in
	# oc_mounts.
	for user in "${MEMBERS[@]}"; do
		if occ user:info "${user}" > /dev/null 2>&1; then
			OC_PASS="${PASS}" occ user:resetpassword --password-from-env "${user}" > /dev/null
		else
			OC_PASS="${PASS}" occ user:add --password-from-env "${user}" > /dev/null
		fi
	done
	occ group:info "${GROUP}" > /dev/null 2>&1 || occ group:add "${GROUP}" > /dev/null
	for user in "${MEMBERS[@]}"; do
		occ group:adduser "${GROUP}" "${user}" > /dev/null
	done

	# The folders, found again by mount point on a second run.
	: > "${STATE_DIR}/folders.tsv"
	: > "${STATE_DIR}/folders.raw"
	occ groupfolders:list --output=json > "${STATE_DIR}/groupfolders.json"
	for label in "${ALL_LABELS[@]}"; do
		# A list that does not parse means "none found", and the folder is made.
		id=$(jq -r --arg m "${label}" "${FOLDER_ID_JQ}" \
			"${STATE_DIR}/groupfolders.json" 2> /dev/null | tr -d '\r' || true)
		if [ -z "${id}" ]; then
			id=$(occ groupfolders:create "${label}" | tr -d '\r[:space:]')
		fi
		case "${id}" in
			'' | *[!0-9]*) fail "groupfolders:create ${label} answered no folder id" ;;
		esac
		printf '%s\t%s\n' "${label}" "${id}" >> "${STATE_DIR}/folders.raw"
		[ "${label}" = "${CONTROL_LABEL}" ] || ids+=("${id}")
	done

	# The root jail for T01 to T10, K11 stays on its own storage.
	# shellcheck disable=SC2086
	out=$(MSYS_NO_PATHCONV=1 ${PHP_RUN} "${ROOT_JAIL_PHP}" "${ids[@]}" | tr -d '\r') \
		|| fail "groupfolders_root_jail.php failed for the folders T01 to T10"
	[ "$(printf '%s\n' "${out}" | grep -c '^folder=[0-9]* storage=[0-9]* root=[0-9]*$')" = "10" ] \
		|| fail "groupfolders_root_jail.php did not report ten folders"
	[ "$(printf '%s\n' "${out}" | sed -n 's/.* storage=\([0-9]*\) .*/\1/p' | sort -u | wc -l | tr -d '[:space:]')" = "1" ] \
		|| fail "groupfolders_root_jail.php put the ten folders on more than one storage"

	for label in "${ALL_LABELS[@]}"; do
		folder=$(awk -F '\t' -v label="${label}" '$1 == label { print $2 }' "${STATE_DIR}/folders.raw" | tail -n 1)
		if [ "${label}" = "${CONTROL_LABEL}" ]; then
			storage=$(ncsql "SELECT storage_id FROM oc_group_folders WHERE folder_id = ${folder};")
			root=$(ncsql "SELECT root_id FROM oc_group_folders WHERE folder_id = ${folder};")
		else
			storage=$(printf '%s\n' "${out}" | sed -n "s/^folder=${folder} storage=\([0-9]*\) root=[0-9]*$/\1/p")
			root=$(printf '%s\n' "${out}" | sed -n "s/^folder=${folder} storage=[0-9]* root=\([0-9]*\)$/\1/p")
		fi
		if [ -z "${storage}" ] || [ -z "${root}" ]; then
			fail "${label}: no storage id or root id"
		fi
		printf '%s\t%s\t%s\t%s\n' "${label}" "${folder}" "${storage}" "${root}" >> "${STATE_DIR}/folders.tsv"
	done
	rm -f "${STATE_DIR}/folders.raw"

	for label in "${ALL_LABELS[@]}"; do
		occ groupfolders:group "$(folder_field "${label}" 2)" "${GROUP}" read write share delete > /dev/null
	done

	# Every account sets up its file system now, with the folders mapped: occ
	# for oc_mounts, a PROPFIND for the mount cache the access lists come from
	# (team_folder_acl.sh, runs 36620727811 and 36622828171).
	occ files:scan --all > "${STATE_DIR}/files-scan.txt" 2>&1 || fail "occ files:scan --all failed"
	for user in "${MEMBERS[@]}"; do
		dav "${user}" -X PROPFIND -H 'Depth: 1' -o /dev/null "${NC_URL}/remote.php/dav/files/${user}/"
	done
	log "setup: ${#ALL_LABELS[@]} folders, T01 to T10 in the root jail on storage $(folder_field T01 3), K11 on storage $(folder_field "${CONTROL_LABEL}" 3)"
}

# -- phase guard -----------------------------------------------------------------

GUARD_SQL="SELECT storage_id, COUNT(DISTINCT root_id) FROM oc_mounts WHERE mount_provider_class LIKE '%GroupFolders%Mount%MountProvider' GROUP BY storage_id ORDER BY storage_id;"

phase_guard() {
	PHASE_CODE=1
	local rows="" shared="" control="" storages="" json="" listed="" roots=""
	rows=$(ncsql "${GUARD_SQL}") || fail "guard: the query on oc_mounts failed"
	log "guard: oc_mounts, Team Folder roots per storage:"
	printf '%s\n' "${rows}" | sed 's/^/  storage|roots /'
	# >>> guard
	storages=$(printf '%s\n' "${rows}" | grep -c '|' || true)
	shared=$(printf '%s\n' "${rows}" | awk -F '|' '$2 == 10 { print $1 }')
	control=$(printf '%s\n' "${rows}" | awk -F '|' '$2 == 1 { print $1 }')
	if [ "${storages}" != "2" ] || [ "$(printf '%s\n' "${shared}" | grep -c '[0-9]' || true)" != "1" ] \
		|| [ "$(printf '%s\n' "${control}" | grep -c '[0-9]' || true)" != "1" ]; then
		echo "::error::guard: oc_mounts does not show one storage with 10 Team Folder roots and one with 1; the setup does not have the layout of #64 and every result would be worthless"
		exit 1
	fi
	json=$(nc_mounts_json) || {
		echo "::error::guard: GET /mounts did not answer"
		exit 1
	}
	listed=$(printf '%s' "${json}" | jq -r --argjson s "${shared}" '[.ocs.data.mounts[] | select(.storageId == $s)] | length' 2> /dev/null | tr -d '\r' || true)
	roots=$(printf '%s' "${json}" | jq -r --argjson s "${shared}" '[.ocs.data.mounts[] | select(.storageId == $s) | .rootId] | unique | length' 2> /dev/null | tr -d '\r' || true)
	if [ "${listed}" != "10" ] || [ "${roots}" != "10" ]; then
		echo "::error::guard: GET /mounts lists ${listed:-no} mounts with ${roots:-no} roots on storage ${shared}, expected 10 and 10"
		exit 1
	fi
	if [ -s "${STATE_DIR}/folders.tsv" ] && [ "$(folder_field T01 3)" != "${shared}" ]; then
		echo "::error::guard: the shared storage ${shared} is not the storage the setup put T01 on"
		exit 1
	fi
	# <<< guard
	printf '%s\n' "${shared}" > "${STATE_DIR}/shared_storage"
	log "guard: storage ${shared} carries 10 Team Folder roots, storage ${control} carries 1, GET /mounts lists ${listed} mounts of storage ${shared}"
}

# -- phase upload ----------------------------------------------------------------

phase_upload() {
	PHASE_CODE=4
	need folders.tsv setup
	local label n marker fid key done_word now deadline file="${STATE_DIR}/upload.txt" indexed total state deleted

	# No reconcile round of its own choosing while the stock is built.
	backend_restart quiet

	# A seed file in the home of member a, so the backend has a state.db, then
	# the crawl, then the catch-up of 1.5 to its end: on a fresh instance that
	# cycle runs once even with the reconcile off (reconcile.py, run once), and
	# it must not run over the test files.
	printf 'Shared storage seed note.\n' > "${file}"
	dav "${MEMBERS[0]}" -T "${file}" -o /dev/null "${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/seed.txt"
	occ findling:index --restart --no-interaction > /dev/null
	run_crawl
	key=$(sed -n 's/^CATCHUP_MARK: Final = "\([a-z0-9_]*\)".*/\1/p' "${SRC}/backend/src/findling/store/repo.py")
	done_word=$(sed -n 's/^CATCHUP_DONE: Final = "\([a-z]*\)".*/\1/p' "${SRC}/backend/src/findling/store/repo.py")
	if [ -z "${key}" ] || [ -z "${done_word}" ]; then
		fail "the catch-up mark could not be read from ${SRC}/backend/src/findling/store/repo.py"
	fi
	deadline=$(($(date +%s) + CATCHUP_TIMEOUT))
	while :; do
		now=$(statedb "SELECT value FROM meta WHERE key = '${key}';" 2> /dev/null || true)
		[ "${now}" = "${done_word}" ] && break
		[ "$(date +%s)" -lt "${deadline}" ] || fail "the catch-up of 1.5 did not finish within ${CATCHUP_TIMEOUT} s"
		sleep 10
	done
	drain ""
	log "upload: catch-up of 1.5 done before the first test file"

	: > "${STATE_DIR}/files.tsv"
	for label in "${ALL_LABELS[@]}"; do
		for n in $(seq 1 "${FILES_PER_FOLDER}"); do
			marker=$(marker_of "${label}" "${n}")
			printf 'Shared storage proof note %s for issue 64.\n' "${marker}" > "${file}"
			dav "${MEMBERS[0]}" -T "${file}" -o /dev/null "${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/${label}/doc-${n}.txt"
			fid=$(fileid_of "${MEMBERS[0]}" "${label}/doc-${n}.txt")
			case "${fid}" in
				'' | *[!0-9]*) fail "${label}/${n}: the upload reported no file id" ;;
			esac
			printf '%s\t%s\t%s\t%s\n' "${label}" "${n}" "${fid}" "${marker}" >> "${STATE_DIR}/files.tsv"
		done
	done
	rm -f "${file}"
	total=$(wc -l < "${STATE_DIR}/files.tsv" | tr -d '[:space:]')
	log "upload: ${total} files in ${#ALL_LABELS[@]} folders"

	deadline=$(($(date +%s) + INDEX_TIMEOUT))
	while :; do
		indexed=0
		while IFS=$'\t' read -r -u 3 _ _ fid _; do
			read -r state deleted <<< "$(diag "${fid}")"
			if [ "${state}" = "indexed" ] && [ "${deleted}" = "0" ]; then
				indexed=$((indexed + 1))
			fi
		done 3< "${STATE_DIR}/files.tsv"
		[ "${indexed}" = "${total}" ] && break
		[ "$(date +%s)" -lt "${deadline}" ] || fail "upload: ${indexed} of ${total} files indexed within ${INDEX_TIMEOUT} s"
		sleep 10
	done
	drain ""
	log "upload: ${indexed} of ${total} files indexed"
}

# -- phase reconcile ---------------------------------------------------------------

phase_reconcile() {
	PHASE_CODE=5
	need files.tsv upload
	need shared_storage guard
	rm -f "${STATE_DIR}"/rounds.*
	one_round round1 rounds
	one_round round2 rounds
	log "reconcile: two rounds walked"
}

# -- phase evaluate ----------------------------------------------------------------

phase_evaluate() {
	PHASE_CODE=6
	need files.tsv upload
	need round2.end reconcile
	local r start end missing indexed jobs_shared jobs_control tombs_shared tombs_control label root line unchanged bad=0 done_mounts=0

	# One sample more: what stands now counts as well.
	sample rounds
	jobs_shared=$(seen rounds jobs-shared)
	jobs_control=$(seen rounds jobs-control)
	tombs_shared=$(seen rounds tombs-shared)
	tombs_control=$(seen rounds tombs-control)
	log "evaluate (EXPECT=${EXPECT}):"
	log "  delete jobs seen for living files of the shared storage: ${jobs_shared}"
	log "  tombstones seen on living files of the shared storage:   ${tombs_shared}"
	log "  delete jobs seen for living files of K11:                ${jobs_control}"
	log "  tombstones seen on living files of K11:                  ${tombs_control}"
	for r in 1 2; do
		start=$(cat "${STATE_DIR}/round${r}.start")
		end=$(cat "${STATE_DIR}/round${r}.end")
		missing=$(log_between "${start}" "${end}" | sed -n 's/.*reconcile round [a-z_]*, .* missing=\([0-9]*\).*/\1/p' | awk '{ s += $1 } END { print s + 0 }')
		indexed=$(log_between "${start}" "${end}" | sed -n 's/.*pass finished, .* indexed=\([0-9]*\) .*/\1/p' | awk '{ s += $1 } END { print s + 0 }')
		log "  round ${r}: missing=${missing} indexed=${indexed} (sums of the round and pass lines)"
		printf '%s\n' "${indexed}" > "${STATE_DIR}/round${r}.indexed"
	done

	# The control on its own storage never loses a file to a round.
	if [ "${jobs_control}" != "0" ] || [ "${tombs_control}" != "0" ]; then
		echo "::error::the control K11 on its own storage got ${jobs_control} delete jobs and ${tombs_control} tombstones"
		exit 6
	fi

	if [ "${EXPECT}" = "loop" ]; then
		if [ $((jobs_shared + tombs_shared)) -eq 0 ]; then
			echo "::error::EXPECT=loop: no delete job and no tombstone for a living file of another Team Folder; the setup does not show the defect of #64, and a green run of the candidate would prove nothing"
			exit 6
		fi
		log "evaluate: the defect of #64 is shown (${jobs_shared} delete jobs, ${tombs_shared} tombstones on living files)"
		return 0
	fi

	if [ "${jobs_shared}" != "0" ] || [ "${tombs_shared}" != "0" ]; then
		echo "::error::EXPECT=fixed: ${jobs_shared} delete jobs and ${tombs_shared} tombstones for living files of the shared storage"
		bad=1
	fi
	start=$(cat "${STATE_DIR}/round2.start")
	end=$(cat "${STATE_DIR}/round2.end")
	for label in "${ALL_LABELS[@]}"; do
		root=$(folder_field "${label}" 4)
		line=$(log_between "${start}" "${end}" | grep "reconcile mount done, storage=[0-9]* root=${root} " | tail -n 1 || true)
		unchanged=$(printf '%s' "${line}" | sed -n 's/.* unchanged=\([0-9]*\).*/\1/p')
		if [ -z "${unchanged}" ] || [ "${unchanged}" -eq 0 ]; then
			echo "::error::EXPECT=fixed: round 2 reports unchanged=${unchanged:-none} for ${label}, expected more than 0"
			bad=1
		else
			done_mounts=$((done_mounts + 1))
		fi
	done
	if [ "$(cat "${STATE_DIR}/round2.indexed")" != "0" ]; then
		echo "::error::EXPECT=fixed: round 2 indexed $(cat "${STATE_DIR}/round2.indexed") files, expected 0"
		bad=1
	fi
	[ "${bad}" = "0" ] || exit 6
	log "evaluate: no delete job and no tombstone for a living file, ${done_mounts} mounts with unchanged > 0 in round 2, nothing indexed in round 2"
}

# -- phase realchange --------------------------------------------------------------

wait_found() {  # $1 file id, $2 marker, $3 label of the check; indexed, no tombstone, one hit for both members
	local deadline=$(($(date +%s) + INDEX_TIMEOUT)) state deleted a b
	while :; do
		read -r state deleted <<< "$(diag "$1")"
		a=$(hits "${MEMBERS[0]}" "$2")
		b=$(hits "${MEMBERS[1]}" "$2")
		if [ "${state}" = "indexed" ] && [ "${deleted}" = "0" ] && [ "${a}" = "1" ] && [ "${b}" = "1" ]; then
			log "realchange: $3: indexed, no tombstone, one hit for both members"
			return 0
		fi
		[ "$(date +%s)" -lt "${deadline}" ] \
			|| fail "realchange: $3: state ${state}, tombstone ${deleted}, hits ${a} and ${b} after ${INDEX_TIMEOUT} s"
		sleep 10
	done
}

phase_realchange() {
	PHASE_CODE=7
	if [ "${EXPECT}" != "fixed" ]; then
		log "realchange: only for EXPECT=fixed, skipped"
		return 0
	fi
	need files.tsv upload
	local gone_id gone_marker moved_id moved_marker state deleted a b listing item code after_id
	gone_id=$(awk -F '\t' '$1 == "T04" && $2 == 1 { print $3 }' "${STATE_DIR}/files.tsv")
	gone_marker=$(awk -F '\t' '$1 == "T04" && $2 == 1 { print $4 }' "${STATE_DIR}/files.tsv")
	moved_id=$(awk -F '\t' '$1 == "T02" && $2 == 1 { print $3 }' "${STATE_DIR}/files.tsv")
	moved_marker=$(awk -F '\t' '$1 == "T02" && $2 == 1 { print $4 }' "${STATE_DIR}/files.tsv")
	rm -f "${STATE_DIR}"/change1.* "${STATE_DIR}"/change2.*

	# (a) a real delete in T04: the file goes to the trash bin of the folder.
	dav "${MEMBERS[0]}" -X DELETE -o /dev/null "${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/T04/doc-1.txt"
	one_round change1 change1
	read -r state deleted <<< "$(diag "${gone_id}")"
	a=$(hits "${MEMBERS[0]}" "${gone_marker}")
	b=$(hits "${MEMBERS[1]}" "${gone_marker}")
	if [ "${state}" = "unreadable" ] || [ "${state}" = "none" ] || [ "${deleted}" = "0" ] \
		|| [ "${a}" != "0" ] || [ "${b}" != "0" ]; then
		fail "realchange: T04/1 deleted: diagnosis ${state}, tombstone ${deleted} (expected a time), hits ${a} and ${b} (expected 0 and 0)"
	fi
	if [ "$(seen change1 jobs-shared)" != "0" ] || [ "$(seen change1 tombs-shared)" != "0" ]; then
		fail "realchange: the delete in T04 took $(seen change1 jobs-shared) delete jobs and $(seen change1 tombs-shared) tombstones on living files along"
	fi
	log "realchange: T04/1 deleted: tombstone set, no hit, no other living file touched"

	# (b) the same file back out of the trash bin, and T02/1 moved to T07.
	listing=$(dav "${MEMBERS[0]}" -X PROPFIND -H 'Depth: 1' "${NC_URL}/remote.php/dav/trashbin/${MEMBERS[0]}/trash/" | tr -d '\r')
	item=$(printf '%s' "${listing}" | grep -o '<d:href>[^<]*</d:href>' | sed 's|<d:href>\(.*\)</d:href>|\1|' \
		| grep '/doc-1\.txt\.d[0-9]*$' | tail -n 1 || true)
	[ -n "${item}" ] || fail "realchange: T04/1 is not in the trash bin of member a"
	code=$(${CURL} -s -o /dev/null -w '%{http_code}' -u "${MEMBERS[0]}:${PASS}" -X MOVE \
		-H "Destination: ${NC_URL}/remote.php/dav/trashbin/${MEMBERS[0]}/restore/${item##*/}" \
		"${NC_URL}${item}")
	case "${code}" in
		201 | 204) ;;
		*) fail "realchange: the restore of T04/1 answered HTTP ${code}" ;;
	esac
	code=$(${CURL} -s -o /dev/null -w '%{http_code}' -u "${MEMBERS[0]}:${PASS}" -X MOVE \
		-H "Destination: ${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/T07/moved-from-t02.txt" \
		"${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/T02/doc-1.txt")
	case "${code}" in
		201 | 204) ;;
		*) fail "realchange: the move of T02/1 to T07 answered HTTP ${code}" ;;
	esac
	after_id=$(fileid_of "${MEMBERS[0]}" "T07/moved-from-t02.txt")
	if [ "${after_id}" != "${moved_id}" ]; then
		fail "realchange: the move between two Team Folders on one storage changed the file id"
	fi
	log "realchange: T02/1 moved to T07, file id kept"

	one_round change2 change2
	if [ "$(seen_id change2 jobs-shared "${moved_id}")" != "0" ]; then
		fail "realchange: a delete job was made for T02/1 after its move to T07"
	fi
	# The restored file carries the tombstone of (a) until it is indexed again;
	# that one is expected, any other is not.
	if [ "$(seen change2 jobs-shared)" != "0" ] || [ "$(seen_except change2 tombs-shared "${gone_id}")" != "0" ]; then
		fail "realchange: restore and move took $(seen change2 jobs-shared) delete jobs and $(seen_except change2 tombs-shared "${gone_id}") tombstones on other living files along"
	fi
	wait_found "${gone_id}" "${gone_marker}" "T04/1 restored"
	wait_found "${moved_id}" "${moved_marker}" "T02/1 moved to T07"
	log "realchange: delete, restore and move work"
}

# -- main ------------------------------------------------------------------------

if [ "${SS64_LIBRARY:-0}" = "1" ]; then
	return 0
fi

for phase in ${PHASES}; do
	log "--- phase ${phase} (EXPECT=${EXPECT}) ---"
	case "${phase}" in
		setup) phase_setup ;;
		guard) phase_guard ;;
		upload) phase_upload ;;
		reconcile) phase_reconcile ;;
		evaluate) phase_evaluate ;;
		realchange) phase_realchange ;;
	esac
done
log "shared storage 64: phases '${PHASES}' passed with EXPECT=${EXPECT}"
