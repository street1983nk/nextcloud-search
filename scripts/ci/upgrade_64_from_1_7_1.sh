#!/usr/bin/env bash
# Upgrade from 1.7.1 with the state of issue #64 (plan 47-10, REL-09, IDX-14,
# criterion 3 of phase 47): an instance that 1.7.1 ran into the loop of #64 is
# lifted to the candidate, and the self heal of 1.7.2 is measured against an
# upper bound.
#
# Why its own proof and not "Store upgrade" of deploy-harp.yml: that one starts
# from UPGRADE_FROM_TAG v1.5.0 and seventeen assurances hang on it; the state of
# #64 needs ten Team Folders on one storage and a real 1.7.1 reconcile, and
# deploy-harp.yml stands close to the size cap (test_workflow_size.py). The tag
# is a parameter of scripts/ci/upgrade_from_release_assets.sh instead.
#
# Phases (UPGRADE_PHASES, default all but judge, in this order):
#   install  both halves of FROM_TAG out of the release assets: the signed
#            companion archive (integrity:check-app has to be clean) and the
#            released image registry/image:image-tag of the released info.xml,
#            started with "docker run" on the host network and registered on a
#            manual install daemon (the plain docker run case of init.sh)
#   layout   scripts/ci/shared_storage_64.sh with EXPECT=loop: ten Team Folders
#            on one storage, the guard, the upload, two real 1.7.1 rounds; red
#            unless 1.7.1 makes delete jobs for living files of other folders
#            (the positive control at the old version)
#   sow      the state of #64, counted: tombstones carried out by the released
#            poller, failed(repeatedly_stuck) on both sides, open delete jobs
#            for living files, attempts 1290, the hanging row of the old table
#            reconcile (after_file_id 283449, finished_at NULL)
#   update   the companion of the candidate and occ upgrade (Version001702 and
#            oc_findling_scan_mounts), the image of the candidate built and
#            started on the same data (reconcile_mounts in state.db), the
#            registration renewed, the coverage read right after the update
#   heal     no hand on the instance: the first cycle of the candidate, waited
#            for; every file found, the upper bound, nothing given up, calm
#            rows not extracted again, the quiet gate held the walk
#   recount  the recount of the denominator after the migration; the sum of
#            the ten mounts against oc_filecache, counted independently
#   settle   two more rounds through shared_storage_64.sh with EXPECT=fixed
#            (unchanged > 0 per mount, no delete job, nothing indexed in the
#            last one), missing 0 and stale 0, the old table untouched
#   judge    every verdict again over the recorded numbers only (the gate test
#            runs this phase on prepared numbers)
# Every phase ends with the verdicts of its part; a missed assurance is an
# "::error::" line and exit 1, a broken setup its own code (10 to 16), a wrong
# call 2.
#
# The size of the version step. The candidate may still carry the version of
# FROM_TAG (the bump to 1.7.2 is a later plan). occ upgrade runs no migration
# without a higher version, so the copy of the candidate companion is then
# given the next patch version, on the runner only, and the run says so. The
# container half is given the same number, as the lockstep wants.
#
# Environment (CI defaults in brackets):
#   FROM_TAG        release the upgrade starts from (v1.7.1)
#   OCC             command that runs occ, one path (./occ)
#   NC_URL          base URL of the instance (http://localhost:8080)
#   NC_DB           data/owncloud.db of the instance (data/owncloud.db)
#   EXAPP_SECRET    secret of the ExApp registration (required)
#   EXAPP_PORT      port of the backend (10035)
#   SRC_FROM        checkout at FROM_TAG, the one setup-test-nc moved the
#                   companion out of (findling-src)
#   SRC_CAND        checkout of the candidate (findling-cand)
#   UP_DIR          numbers and marks of this script (${RUNNER_TEMP}/upgrade-64)
#   DATA_DIR        APP_PERSISTENT_STORAGE of the container on the runner
#                   (${RUNNER_TEMP}/findling-data)
#   CONTAINER       name of the backend container (findling_backend_up64)
#   ADMIN_PASS      password of admin, for its app password (password)
#   NCSQL_WRITE     command prefix that writes one SQL statement into the
#                   Nextcloud database (sqlite3 on NC_DB)
#   TAG             suffix of the test accounts (ci)
#   HEAL_TIMEOUT    seconds for the first cycle of the candidate (3600)
#
# Output: counts, versions, image names, storage and root ids, folder labels.
# No file id list, no path, no file content, no marker word.

set -euo pipefail
shopt -s inherit_errexit

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
SELF="${HERE}/$(basename "${BASH_SOURCE[0]}")"
RUN_TEMP="${RUNNER_TEMP:-${TMPDIR:-/tmp}}"
export UP_DIR="${UP_DIR:-${RUN_TEMP}/upgrade-64}"
export DATA_DIR="${DATA_DIR:-${RUN_TEMP}/findling-data}"
export CONTAINER="${CONTAINER:-findling_backend_up64}"
export OCC="${OCC:-./occ}"
export NC_URL="${NC_URL:-http://localhost:8080}"
export EXAPP_PORT="${EXAPP_PORT:-10035}"
ARCHIVE_LOG="${UP_DIR}/backend-archive.log"

# -- the backend control (called back by shared_storage_64.sh) -----------------
#
# "ctl stop", "ctl start quiet|reconcile", "ctl statedb <sql>", "ctl log". The
# container is removed on every stop and its log appended to ARCHIVE_LOG first,
# so the log the marks of shared_storage_64.sh count lines in only ever grows.

ctl_stop() {
	if docker container inspect "${CONTAINER}" > /dev/null 2>&1; then
		docker stop -t 90 "${CONTAINER}" > /dev/null || true
		docker logs "${CONTAINER}" >> "${ARCHIVE_LOG}" 2>&1 || true
		docker rm -f "${CONTAINER}" > /dev/null
	fi
}

ctl_registered() {
	# shellcheck disable=SC2086
	# grep -c reads the whole answer; -q would leave early, and pipefail would
	# read the broken pipe of occ as "not registered".
	[ "$(${OCC} app_api:app:list 2> /dev/null | grep -c 'findling_backend' || true)" != "0" ]
}

ctl_start() {  # $1 quiet or reconcile
	local mode="$1" image version args=()
	image=$(cat "${UP_DIR}/backend.image")
	version=$(cat "${UP_DIR}/backend.version")
	case "${mode}" in
		quiet) args+=(-e FINDLING_RECONCILE_ENABLED=false) ;;
		reconcile)
			args+=(-e FINDLING_RECONCILE_ENABLED=true -e FINDLING_RECONCILE_MIN_INTERVAL_HOURS=1)
			if [ -s "${UP_DIR}/backend.quiet_max" ]; then
				args+=(-e "FINDLING_RECONCILE_QUIET_MAX=$(cat "${UP_DIR}/backend.quiet_max")")
			fi
			;;
		*)
			echo "::error::ctl start: mode '${mode}', expected quiet or reconcile"
			exit 2
			;;
	esac
	ctl_stop
	mkdir -p "${DATA_DIR}"
	# The image runs as uid 1000 (backend/Dockerfile), the runner as another.
	chmod 0777 "${DATA_DIR}"
	# APP_SECRET by name only, so the value never stands on a command line.
	APP_SECRET="${EXAPP_SECRET:?}" docker run -d --name "${CONTAINER}" --net host \
		-e APP_ID=findling_backend -e APP_SECRET \
		-e APP_PORT="${EXAPP_PORT}" -e APP_HOST=127.0.0.1 -e APP_VERSION="${version}" \
		-e NEXTCLOUD_URL="${NC_URL}" -e APP_PERSISTENT_STORAGE=/data/findling \
		-e FINDLING_EMBED_ENABLED=false "${args[@]}" \
		-v "${DATA_DIR}:/data/findling" "${image}" > /dev/null
	for _ in $(seq 1 180); do
		if curl -sf "http://127.0.0.1:${EXAPP_PORT}/heartbeat" > /dev/null 2>&1; then
			if ctl_registered; then
				# shellcheck disable=SC2086
				${OCC} app_api:app:disable findling_backend > /dev/null
				# shellcheck disable=SC2086
				${OCC} app_api:app:enable findling_backend > /dev/null
			fi
			echo "backend up (${mode}, ${version})"
			return 0
		fi
		sleep 1
	done
	docker logs "${CONTAINER}" 2>&1 | tail -n 40 || true
	echo "::error::the container ${image} did not answer on its heartbeat within 180 s"
	exit 10
}

ctl_statedb() {  # $1 one SQL statement against state.db in DATA_DIR
	local db="${DATA_DIR}/state.db" owner
	# Never opened before the backend made it (an empty file is a broken db).
	[ -f "${db}" ] || return 1
	owner=$(stat -c %u "${db}")
	if [ "${owner}" = "$(id -u)" ]; then
		sqlite3 -cmd ".timeout 10000" "${db}" "$1"
	else
		# As the owner of the file, so a journal it creates stays writable for
		# the container.
		sudo -n -u "#${owner}" sqlite3 -cmd ".timeout 10000" "${db}" "$1"
	fi
}

ctl_log() {
	[ ! -f "${ARCHIVE_LOG}" ] || cat "${ARCHIVE_LOG}"
	if docker container inspect "${CONTAINER}" > /dev/null 2>&1; then
		docker logs "${CONTAINER}" 2>&1 || true
	fi
}

if [ "${1:-}" = "ctl" ]; then
	mkdir -p "${UP_DIR}"
	case "${2:-}" in
		stop) ctl_stop ;;
		start) ctl_start "${3:-}" ;;
		statedb) ctl_statedb "${3:?ctl statedb needs one statement}" ;;
		log) ctl_log ;;
		*)
			echo "::error::ctl: unknown command '${2:-}'"
			exit 2
			;;
	esac
	exit 0
fi

# -- the shared functions of shared_storage_64.sh --------------------------------

FROM_TAG="${FROM_TAG:-v1.7.1}"
SRC_FROM="${SRC_FROM:-findling-src}"
SRC_CAND="${SRC_CAND:-findling-cand}"
NC_DB="${NC_DB:-data/owncloud.db}"
HEAL_TIMEOUT="${HEAL_TIMEOUT:-3600}"
UPGRADE_PHASES="${UPGRADE_PHASES:-install layout sow update heal recount settle}"
for phase in ${UPGRADE_PHASES}; do
	case "${phase}" in
		install | layout | sow | update | heal | recount | settle | judge) ;;
		*)
			echo "::error::unknown phase '${phase}', expected install, layout, sow, update, heal, recount, settle or judge"
			exit 2
			;;
	esac
done
mkdir -p "${UP_DIR}"
NUMBERS="${UP_DIR}/numbers"
touch "${NUMBERS}"

export BACKEND_CTL="bash ${SELF} ctl"
export STATEDB="bash ${SELF} ctl statedb"
export EXAPP_LOG_CMD="bash ${SELF} ctl log"
export STATE_DIR="${UP_DIR}/ss64"
if [ -z "${EXAPP_VERSION:-}" ]; then
	EXAPP_VERSION=$(cat "${UP_DIR}/backend.version" 2> /dev/null || printf '%s' "${FROM_TAG#v}")
fi
export EXAPP_VERSION
export NC_DB
SS64_LIBRARY=1
# shellcheck source=scripts/ci/shared_storage_64.sh
. "${HERE}/shared_storage_64.sh"

# The plan of the sowing, by folder and number within it (files.tsv of the
# layout). Counts only leave this script.
PLAN_TOMB=6     # T01 to T06, file 1: deleted by the released poller
PLAN_STUCK=3    # T07 to T09, file 1: deleted, then failed(repeatedly_stuck)
PLAN_DEL=6      # T10 file 1, T01 to T05 file 2: delete jobs left open
PLAN_ATT=2      # T06 and T07 file 2: living, attempts 1290
STUCK_ATTEMPTS=1290
HANGING_AFTER=283449
HEAL_QUIET_MAX=5
MIGRATION_1702='001702Date20261203000000'

# -- numbers ---------------------------------------------------------------------

put() {  # $1 key, $2 value (one line); an empty value is stored as none
	local rest value="${2:-none}"
	rest=$(grep -v "^$1=" "${NUMBERS}" || true)
	{
		[ -z "${rest}" ] || printf '%s\n' "${rest}"
		printf '%s=%s\n' "$1" "${value}"
	} > "${NUMBERS}.new"
	mv "${NUMBERS}.new" "${NUMBERS}"
}

num() {  # $1 key; its value, or exit 2 when the phase that writes it did not run
	local value
	value=$(awk -v k="$1" 'index($0, k "=") == 1 { v = substr($0, length(k) + 2); found = 1 } END { if (found) print v; else exit 1 }' "${NUMBERS}") \
		|| { echo "::error::no number $1 in ${NUMBERS}, run its phase first"; exit 2; }
	printf '%s' "${value}"
}

ncsql_write() {  # $1 one SQL statement written into the Nextcloud database
	if [ -n "${NCSQL_WRITE:-}" ]; then
		# shellcheck disable=SC2086
		${NCSQL_WRITE} "$1" | tr -d '\r'
	else
		sqlite3 -cmd ".timeout 10000" "${NC_DB}" "$1" | tr -d '\r'
	fi
}

xml_field() {  # $1 element, $2 file; the first value
	sed -n "s:.*<$1>\(.*\)</$1>.*:\1:p" "$2" | head -n 1
}

# The file ids of one part of the sowing, one per line.
part_of() {  # $1 tomb|stuck|del|att|calm
	awk -F '\t' -v part="$1" '
		function kind(label, n) {
			if (n == 1 && label ~ /^T0[1-6]$/) return "tomb"
			if (n == 1 && label ~ /^T0[7-9]$/) return "stuck"
			if ((n == 1 && label == "T10") || (n == 2 && label ~ /^T0[1-5]$/)) return "del"
			if (n == 2 && (label == "T06" || label == "T07")) return "att"
			return "calm"
		}
		kind($1, $2 + 0) == part { print $3 }' "${STATE_DIR}/files.tsv"
}

joined() {  # stdin ids; comma separated
	paste -sd, -
}

# -- the admin overview ------------------------------------------------------------

app_password() {
	local token
	if [ ! -s "${UP_DIR}/apppw" ]; then
		token=$(OC_PASS="${ADMIN_PASS:-password}" occ user:add-app-password admin --password-from-env 2>&1 \
			| grep -oE '[A-Za-z0-9+/=._-]{40,}' | tail -n 1 || true)
		[ -n "${token}" ] || fail "no app password could be taken for the admin overview"
		(umask 077 && printf '%s' "${token}" > "${UP_DIR}/apppw")
	fi
	echo "::add-mask::$(cat "${UP_DIR}/apppw")"
}

indexable() {  # the denominator the admin page shows, read until it answers
	local status value
	app_password
	for _ in $(seq 1 60); do
		status=$(${CURL} -s --max-time 120 -o "${UP_DIR}/overview.json" -w '%{http_code}' \
			-u "admin:$(cat "${UP_DIR}/apppw")" -H 'OCS-APIRequest: true' -H 'Accept: application/json' \
			"${NC_URL}/index.php/apps/findling/admin/overview" || true)
		if [ "${status}" = "200" ]; then
			value=$(jq -r '.coverage.indexable // empty' "${UP_DIR}/overview.json" 2> /dev/null | tr -d '\r' || true)
			case "${value}" in
				'' | *[!0-9]*) ;;
				*)
					printf '%s' "${value}"
					return 0
					;;
			esac
		fi
		sleep 5
	done
	fail "the admin overview gave no denominator within five minutes"
}

stats_row() {  # files_seen of the old counter row of the shared storage
	ncsql "SELECT IFNULL((SELECT files_seen FROM oc_findling_scan_stats WHERE storage_id = $(cat "${STATE_DIR}/shared_storage")), -1);"
}

old_row() {  # the row of the shared storage in the old table reconcile of state.db
	statedb "SELECT storage_id || '|' || after_file_id || '|' || IFNULL(finished_at, 'NULL') FROM reconcile WHERE storage_id = $(cat "${STATE_DIR}/shared_storage");"
}

# -- phase install -----------------------------------------------------------------

register_backend() {  # $1 version
	occ app_api:app:register findling_backend manual_install --json-info \
		"{\"id\":\"findling_backend\",\"name\":\"Findling Backend\",\"daemon_config_name\":\"manual_install\",\"version\":\"$1\",\"secret\":\"${EXAPP_SECRET}\",\"port\":${EXAPP_PORT},\"scopes\":[],\"system\":0,\"routes\":[{\"url\":\"status\",\"verb\":\"GET\",\"access_level\":2,\"headers_to_exclude\":[]}]}" \
		--force-scopes --wait-finish > /dev/null
	occ app_api:app:list | grep 'findling_backend' || fail "findling_backend is not registered after app_api:app:register"
}

phase_install() {
	PHASE_CODE=10
	local out status info registry image tag version ref
	for tool in docker sqlite3 curl; do
		command -v "${tool}" > /dev/null || fail "${tool} is not on PATH"
	done
	: > "${ARCHIVE_LOG}"

	# The companion of the release in place of the source copy setup-test-nc
	# moved in: the archive brings its own signature.json, and files of the
	# source tree beside it would be extra files to the integrity check.
	rm -rf apps/findling
	out=$(NC_OCC="${OCC}" RELEASE_BACKEND=extract bash "${HERE}/upgrade_from_release_assets.sh" "${FROM_TAG}") \
		|| { printf '%s\n' "${out:-}"; fail "the release assets of ${FROM_TAG} could not be installed"; }
	printf '%s\n' "${out}"
	info=$(printf '%s\n' "${out}" | sed -n 's/^RELEASE_BACKEND_INFO=//p' | tail -n 1)
	[ -n "${info}" ] && [ -f "${info}" ] || fail "upgrade_from_release_assets.sh named no info.xml of the container half"
	[ "$(xml_field version apps/findling/appinfo/info.xml)" = "${FROM_TAG#v}" ] \
		|| fail "the companion of the release carries $(xml_field version apps/findling/appinfo/info.xml), not ${FROM_TAG#v}"
	# A clean verdict is exit 0 and an empty answer (deploy-harp.yml, plan 43).
	status=0
	out=$(occ integrity:check-app findling 2>&1) || status=$?
	if [ "${status}" != "0" ] || [ -n "${out}" ]; then
		printf '%s\n' "${out}" | head -n 20
		fail "occ integrity:check-app findling answered ${status} on the released archive of ${FROM_TAG}"
	fi
	log "install: the companion of ${FROM_TAG} is the signed release archive, integrity check clean"

	registry=$(xml_field registry "${info}")
	image=$(xml_field image "${info}")
	tag=$(xml_field image-tag "${info}")
	version=$(xml_field version "${info}")
	[ "${version}" = "${FROM_TAG#v}" ] || fail "the container half of the release carries ${version}, not ${FROM_TAG#v}"
	ref="${registry}/${image}:${tag}"
	docker pull "${ref}" > /dev/null || fail "the released image ${ref} could not be pulled"
	log "install: the released container half is ${ref} ($(docker image inspect --format '{{index .RepoDigests 0}}' "${ref}"))"
	printf '%s' "${ref}" > "${UP_DIR}/backend.image"
	printf '%s' "${version}" > "${UP_DIR}/backend.version"
	rm -f "${UP_DIR}/backend.quiet_max"
	EXAPP_VERSION="${version}"

	if [ "$(occ app_api:daemon:list | grep -c 'manual_install' || true)" = "0" ]; then
		occ app_api:daemon:register --net host manual_install "Manual Install" manual-install http localhost "${NC_URL}" > /dev/null
	fi
	backend_start quiet
	register_backend "${version}"
	put from_version "${version}"
	log "install: ${FROM_TAG} runs, both halves out of the release assets"
}

# -- phase layout --------------------------------------------------------------------

phase_layout() {
	PHASE_CODE=11
	# The positive control at the old version, with the scripts of today: red
	# unless the released halves show the loop of #64.
	EXPECT=loop PHASES="setup guard upload reconcile evaluate" SRC="${SRC_FROM}" \
		EXAPP_VERSION="$(cat "${UP_DIR}/backend.version")" SS64_LIBRARY=0 \
		bash "${HERE}/shared_storage_64.sh" || fail "the layout of #64 at ${FROM_TAG} did not pass (see above)"
}

# -- phase sow ---------------------------------------------------------------------

enqueue_delete() {  # $1 file id; an open delete job, as the reconcile of 1.7.1 writes it
	local label storage root
	label=$(awk -F '\t' -v id="$1" '$3 == id { print $1 }' "${STATE_DIR}/files.tsv")
	storage=$(folder_field "${label}" 3)
	root=$(folder_field "${label}" 4)
	ncsql_write "INSERT INTO oc_findling_queue (file_id, storage_id, root_id, is_update, size, kind, locked_at)
		VALUES ($1, ${storage}, ${root}, 0, 0, 'delete', '1970-01-01 00:00:00')
		ON CONFLICT(file_id) DO UPDATE SET kind = 'delete', locked_at = '1970-01-01 00:00:00';"
}

marker_of_id() {  # $1 file id
	awk -F '\t' -v id="$1" '$3 == id { print $4 }' "${STATE_DIR}/files.tsv"
}

hits_of() {  # $1 part; the sum of the hits of member a over its files
	local fid sum=0 n
	for fid in $(part_of "$1"); do
		n=$(hits "${MEMBERS[0]}" "$(marker_of_id "${fid}")")
		case "${n}" in
			'' | *[!0-9]*) fail "sow: the search answered '${n}'" ;;
		esac
		sum=$((sum + n))
	done
	printf '%s' "${sum}"
}

phase_sow() {
	PHASE_CODE=12
	need files.tsv layout
	need shared_storage layout
	local shared stuck del att calm deadline fid deleted dead etag
	shared=$(cat "${STATE_DIR}/shared_storage")
	stuck=$(part_of stuck | joined)
	del=$(part_of del | joined)
	att=$(part_of att | joined)
	calm=$( { part_of calm; part_of att; } | joined)

	# No round of its own choosing while the state is sown.
	backend_restart quiet

	# 1. Tombstones the way the loop left them: a delete job for a living file,
	#    carried out by the released poller, the document gone from the index.
	for fid in $( { part_of tomb; part_of stuck; }); do
		enqueue_delete "${fid}"
	done
	deadline=$(($(date +%s) + INDEX_TIMEOUT))
	while :; do
		dead=0
		for fid in $( { part_of tomb; part_of stuck; }); do
			read -r _ deleted <<< "$(diag "${fid}")"
			[ "${deleted:-0}" = "0" ] || dead=$((dead + 1))
		done
		[ "${dead}" = "$((PLAN_TOMB + PLAN_STUCK))" ] && break
		[ "$(date +%s)" -lt "${deadline}" ] || fail "sow: ${dead} of $((PLAN_TOMB + PLAN_STUCK)) delete jobs carried out within ${INDEX_TIMEOUT} s"
		sleep 5
	done
	drain ""
	put sow_hits_gone "$(hits_of tomb)+$(hits_of stuck)"
	put sow_hits_del "$(hits_of del)"
	put cov_before "$(indexable)"
	put stats_before "$(stats_row)"
	backend_stop

	# 2. failed(repeatedly_stuck) on both sides, living, with the etag of the
	#    file cache: the verdict the loop wrote against the current version.
	for fid in $(part_of stuck); do
		etag=$(ncsql "SELECT etag FROM oc_filecache WHERE fileid = ${fid};")
		[ -n "${etag}" ] || fail "sow: a stuck file has no etag in oc_filecache"
		statedb "UPDATE files SET deleted_at = NULL, state = 'failed', reason = 'repeatedly_stuck', etag = '${etag}' WHERE file_id = ${fid};"
	done
	ncsql_write "INSERT INTO oc_findling_file_state (file_id, state, reason, updated_at)
		SELECT fileid, 'failed', 'repeatedly_stuck', datetime('now') FROM oc_filecache WHERE fileid IN (${stuck})
		ON CONFLICT(file_id) DO UPDATE SET state = 'failed', reason = 'repeatedly_stuck', updated_at = datetime('now');"

	# 3. Delete jobs for living files, left open: the poller of the candidate
	#    finds them in the queue.
	for fid in $(part_of del); do
		enqueue_delete "${fid}"
	done

	# 4. attempts of the loop on living rows (1290 at the reporter).
	statedb "UPDATE files SET attempts = ${STUCK_ATTEMPTS} WHERE file_id IN (${att});"

	# 5. The hanging row of the old table: a walk stopped inside the storage.
	statedb "INSERT OR REPLACE INTO reconcile (storage_id, after_file_id, started_at, finished_at)
		VALUES (${shared}, ${HANGING_AFTER}, CAST(strftime('%s', 'now') AS INTEGER) - 3600, NULL);"

	# Counted from the tables, not from the plan above.
	put n_tomb "$(statedb "SELECT COUNT(*) FROM files WHERE file_id IN ($(part_of tomb | joined)) AND deleted_at IS NOT NULL;")"
	put n_stuck_state "$(statedb "SELECT COUNT(*) FROM files WHERE file_id IN (${stuck}) AND deleted_at IS NULL AND state = 'failed' AND reason = 'repeatedly_stuck';")"
	put n_stuck_nc "$(ncsql "SELECT COUNT(*) FROM oc_findling_file_state WHERE file_id IN (${stuck}) AND state = 'failed' AND reason = 'repeatedly_stuck';")"
	put n_del "$(ncsql "SELECT COUNT(*) FROM oc_findling_queue WHERE file_id IN (${del}) AND kind = 'delete';")"
	put n_att "$(statedb "SELECT COUNT(*) FROM files WHERE file_id IN (${att}) AND deleted_at IS NULL AND state = 'indexed' AND attempts = ${STUCK_ATTEMPTS};")"
	put old_row "$(old_row)"
	put shared_storage "${shared}"
	put total_files "$(wc -l < "${STATE_DIR}/files.tsv" | tr -d '[:space:]')"
	statedb "SELECT file_id || '|' || IFNULL(indexed_at, 0) FROM files WHERE file_id IN (${calm}) ORDER BY file_id;" > "${UP_DIR}/calm.before"
	put calm_total "$(grep -c '|' "${UP_DIR}/calm.before" || true)"
	log "sow: tombstones $(num n_tomb), stuck $(num n_stuck_state) in state.db and $(num n_stuck_nc) in Nextcloud, open delete jobs $(num n_del), attempts ${STUCK_ATTEMPTS} on $(num n_att), hanging row $(num old_row), calm rows $(num calm_total)"
	judge_sow
}

# -- phase update ------------------------------------------------------------------

phase_update() {
	PHASE_CODE=13
	local from cand new status mark
	from=$(num from_version)
	[[ "${from}" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail "the version of ${FROM_TAG} reads '${from}'"
	cand=$(xml_field version "${SRC_CAND}/php/appinfo/info.xml")
	[ -n "${cand}" ] || fail "${SRC_CAND}/php/appinfo/info.xml carries no version"
	new="${cand}"
	if [ "$(printf '%s\n%s\n' "${from}" "${cand}" | sort -V | tail -n 1)" = "${from}" ]; then
		new="${from%.*}.$((${from##*.} + 1))"
		echo "::notice::the candidate carries ${cand}, not above ${from}; its copy on this runner is given ${new}, or occ upgrade would run no migration"
	fi
	backend_stop

	# The companion half.
	rm -rf apps/findling
	cp -R "${SRC_CAND}/php" apps/findling
	if [ "${new}" != "${cand}" ]; then
		sed -i "0,/<version>${cand}<\/version>/s//<version>${new}<\/version>/" apps/findling/appinfo/info.xml
	fi
	[ "$(xml_field version apps/findling/appinfo/info.xml)" = "${new}" ] || fail "the candidate companion does not carry ${new}"
	status=0
	occ upgrade > "${UP_DIR}/occ-upgrade.txt" 2>&1 || status=$?
	cat "${UP_DIR}/occ-upgrade.txt"
	case "${status}" in
		0 | 3) ;;
		*) fail "occ upgrade answered ${status}" ;;
	esac
	put companion_new "${new}"
	put installed_after "$(ncsql "SELECT configvalue FROM oc_appconfig WHERE appid = 'findling' AND configkey = 'installed_version';")"
	put migrated_1702 "$(ncsql "SELECT COUNT(*) FROM oc_migrations WHERE app = 'findling' AND version = '${MIGRATION_1702}';")"
	put table_scan_mounts "$(ncsql "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name = 'oc_findling_scan_mounts';")"
	put stats_after_update "$(stats_row)"
	if [ "$(num table_scan_mounts)" = "1" ]; then
		put mount_rows_after_update "$(ncsql "SELECT COUNT(*) FROM oc_findling_scan_mounts WHERE storage_id = $(num shared_storage);")"
	else
		put mount_rows_after_update "-1"
	fi
	# An update that queues a crawl would hold the reconcile and requeue files;
	# counted, and worked off before the container starts, so that what it
	# costs lands in the numbers below and is not hidden.
	put crawl_after_upgrade "$(crawl_pending)"
	[ "$(num crawl_after_upgrade)" = "0" ] || run_crawl

	# The container half: the image of the candidate on the same data.
	docker build --build-context "scripts=${SRC_CAND}/scripts" -t findling_backend_candidate:up64 "${SRC_CAND}/backend" \
		> "${UP_DIR}/docker-build.txt" 2>&1 || { tail -n 40 "${UP_DIR}/docker-build.txt"; fail "the image of the candidate did not build"; }
	[ "$(docker image inspect --format '{{.Id}}' findling_backend_candidate:up64)" != "$(docker image inspect --format '{{.Id}}' "$(cat "${UP_DIR}/backend.image")")" ] \
		|| fail "the candidate image is the released one"
	printf '%s' findling_backend_candidate:up64 > "${UP_DIR}/backend.image"
	printf '%s' "${new}" > "${UP_DIR}/backend.version"
	EXAPP_VERSION="${new}"
	# The released container is already stopped (it must not claim the open
	# delete jobs), so the disable call of the unregister may find nobody;
	# --force then removes the registration anyway, and the list has to say so.
	occ app_api:app:unregister findling_backend > /dev/null 2>&1 \
		|| occ app_api:app:unregister findling_backend --force > /dev/null
	[ "$(occ app_api:app:list | grep -c 'findling_backend' || true)" = "0" ] \
		|| fail "findling_backend is still registered after app_api:app:unregister"
	# The quiet mark of the heal, low enough that the handed over files of a
	# few mounts hold the walk (HEAL_QUIET_MAX).
	printf '%s' "${HEAL_QUIET_MAX}" > "${UP_DIR}/backend.quiet_max"
	mark=$(log_mark)
	printf '%s\n' "${mark}" > "${UP_DIR}/heal.start"
	backend_start reconcile
	register_backend "${new}"
	put table_reconcile_mounts "$(statedb "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name = 'reconcile_mounts';")"
	put old_row_after_update "$(old_row)"
	put cov_after_update "$(indexable)"
	log "update: companion ${new} (installed $(num installed_after)), Version001702 $(num migrated_1702), oc_findling_scan_mounts $(num table_scan_mounts), reconcile_mounts $(num table_reconcile_mounts), denominator $(num cov_before) before and $(num cov_after_update) after"
	judge_update
}

# -- phase heal --------------------------------------------------------------------

phase_heal() {
	PHASE_CODE=14
	need files.tsv layout
	local start deadline fid state deleted indexed begun walked open window found a b failed reextracted
	start=$(cat "${UP_DIR}/heal.start")
	deadline=$(($(date +%s) + HEAL_TIMEOUT))
	# No hand on the instance: the first cycle of the candidate is due at once
	# (reconcile_mounts is empty) and is only waited for.
	while :; do
		indexed=0
		while IFS=$'\t' read -r -u 3 _ _ fid _; do
			read -r state deleted <<< "$(diag "${fid}")"
			if [ "${state}" = "indexed" ] && [ "${deleted}" = "0" ]; then
				indexed=$((indexed + 1))
			fi
		done 3< "${STATE_DIR}/files.tsv"
		begun=$(statedb "SELECT COUNT(*) FROM meta WHERE key = 'reconcile_cycle_begun_at';" 2> /dev/null || echo 1)
		walked=$(log_since "${start}" | grep -c 'reconcile round walked' || true)
		open=$(open_rows)
		if [ "${indexed}" = "$(num total_files)" ] && [ "${begun}" = "0" ] && [ "${walked}" -gt 0 ] && [ "${open}" = "0" ]; then
			break
		fi
		[ "$(date +%s)" -lt "${deadline}" ] \
			|| fail "heal: ${indexed} of $(num total_files) files indexed, cycle begun ${begun}, ${walked} walked rounds, ${open} open rows after ${HEAL_TIMEOUT} s"
		sleep 15
	done
	log_mark > "${UP_DIR}/heal.end"
	window=$(log_between "${start}" "$(cat "${UP_DIR}/heal.end")")
	put heal_indexed "$(printf '%s\n' "${window}" | sed -n 's/.*pass finished, .* indexed=\([0-9]*\) .*/\1/p' | awk '{ s += $1 } END { print s + 0 }')"
	put heal_given_up "$(printf '%s\n' "${window}" | sed -n 's/.*reconcile round [a-z_]*, .* given_up=\([0-9]*\) .*/\1/p' | awk '{ s += $1 } END { print s + 0 }')"
	put heal_quiet "$(printf '%s\n' "${window}" | grep -c 'reconcile stands down, [0-9]* rows are scheduled' || true)"
	put heal_walked "$(printf '%s\n' "${window}" | grep -c 'reconcile round walked' || true)"
	put reoffer_mark "$(statedb "SELECT value FROM meta WHERE key = 'reoffer_stuck_1_7_2';")"

	found=0
	failed=0
	while IFS=$'\t' read -r -u 3 _ _ fid marker; do
		a=$(hits "${MEMBERS[0]}" "${marker}")
		b=$(hits "${MEMBERS[1]}" "${marker}")
		[ "${a}" != "1" ] || [ "${b}" != "1" ] || found=$((found + 1))
		read -r state _ <<< "$(diag "${fid}")"
		[ "${state}" != "failed" ] || failed=$((failed + 1))
	done 3< "${STATE_DIR}/files.tsv"
	put heal_found "${found}"
	put heal_failed "${failed}"
	statedb "SELECT file_id || '|' || IFNULL(indexed_at, 0) FROM files WHERE file_id IN ($( { part_of calm; part_of att; } | joined)) ORDER BY file_id;" > "${UP_DIR}/calm.after"
	reextracted=$(comm -13 <(sort "${UP_DIR}/calm.before") <(sort "${UP_DIR}/calm.after") | grep -c '|' || true)
	put heal_reextracted "${reextracted}"
	put old_row_after_heal "$(old_row)"
	rm -f "${UP_DIR}/backend.quiet_max"
	log "heal: indexed $(num heal_indexed) (bound $(($(num n_tomb) + $(num n_del) + $(num n_stuck_state)))), found $(num heal_found) of $(num total_files), failed $(num heal_failed), given up in rounds $(num heal_given_up), calm rows extracted again $(num heal_reextracted) of $(num calm_total), quiet gate lines $(num heal_quiet), walked rounds $(num heal_walked), second offer mark $(num reoffer_mark)"
	judge_heal
}

# -- phase recount -----------------------------------------------------------------

phase_recount() {
	PHASE_CODE=15
	need folders.tsv layout
	local job pending roots folders label shared
	shared=$(num shared_storage)
	job=$(ncsql "SELECT id FROM oc_jobs WHERE class = 'OCA\\Findling\\BackgroundJobs\\ScanRecountJob' LIMIT 1;")
	[ -n "${job}" ] || fail "recount: no ScanRecountJob in oc_jobs"
	# The job plans nothing beside a crawl (ScanRecountJob::run).
	[ "$(crawl_pending)" = "0" ] || run_crawl
	# shellcheck disable=SC2086
	MSYS_NO_PATHCONV=1 timeout 300 ${OCC} background-job:execute "${job}" --force-execute > /dev/null 2>&1 \
		|| fail "recount: background-job:execute of the ScanRecountJob failed"
	for _ in $(seq 1 40); do
		pending=$(ncsql "SELECT COUNT(*) FROM oc_jobs WHERE class = 'OCA\\Findling\\BackgroundJobs\\StorageCrawlJob';")
		[ "${pending}" = "0" ] && break
		# shellcheck disable=SC2086
		MSYS_NO_PATHCONV=1 timeout 240 ${OCC} background-job:worker 'OCA\Findling\BackgroundJobs\StorageCrawlJob' --stop_after 60 > /dev/null 2>&1 || true
	done
	[ "${pending}" = "0" ] || fail "recount: ${pending} StorageCrawlJob rows left after 40 worker runs"
	roots=""
	folders=""
	for label in "${SHARED_LABELS[@]}"; do
		roots="${roots}${roots:+,}$(folder_field "${label}" 4)"
		folders="${folders}${folders:+ OR }substr(f.path, 1, length('__groupfolders/$(folder_field "${label}" 2)/')) = '__groupfolders/$(folder_field "${label}" 2)/'"
	done
	put mounts_finished "$(ncsql "SELECT COUNT(*) FROM oc_findling_scan_mounts WHERE storage_id = ${shared} AND root_id IN (${roots}) AND finished_at IS NOT NULL;")"
	put mounts_sum "$(ncsql "SELECT IFNULL(SUM(files_seen), 0) FROM oc_findling_scan_mounts WHERE storage_id = ${shared} AND root_id IN (${roots}) AND finished_at IS NOT NULL;")"
	# Counted independently (B8): every file below the ten folder roots in
	# oc_filecache, no directory.
	put filecache_files "$(ncsql "SELECT COUNT(*) FROM oc_filecache f JOIN oc_mimetypes m ON m.id = f.mimetype
		WHERE f.storage = ${shared} AND m.mimetype <> 'httpd/unix-directory' AND (${folders});")"
	put cov_after_recount "$(indexable)"
	log "recount: ${SHARED_LABELS[0]} to ${SHARED_LABELS[9]} $(num mounts_finished) mounts counted, sum $(num mounts_sum), oc_filecache $(num filecache_files), denominator $(num cov_after_update) after the update and $(num cov_after_recount) after the recount"
	judge_coverage
}

# -- phase settle ------------------------------------------------------------------

round_sum() {  # $1 round name, $2 field of the round line
	log_between "$(cat "${STATE_DIR}/$1.start")" "$(cat "${STATE_DIR}/$1.end")" \
		| sed -n "s/.*reconcile round [a-z_]*, .* $2=\([0-9]*\).*/\1/p" | awk '{ s += $1 } END { print s + 0 }'
}

phase_settle() {
	PHASE_CODE=16
	EXPECT=fixed PHASES="reconcile evaluate" SRC="${SRC_CAND}" EXAPP_VERSION="$(cat "${UP_DIR}/backend.version")" SS64_LIBRARY=0 \
		bash "${HERE}/shared_storage_64.sh" || { echo "::error::the rounds after the heal did not pass EXPECT=fixed (see above)"; exit 1; }
	put settle_r1_missing "$(round_sum round1 missing)"
	put settle_r1_stale "$(round_sum round1 stale)"
	put settle_r2_missing "$(round_sum round2 missing)"
	put settle_r2_stale "$(round_sum round2 stale)"
	put old_row_end "$(old_row)"
	log "settle: round 1 missing $(num settle_r1_missing) stale $(num settle_r1_stale), round 2 missing $(num settle_r2_missing) stale $(num settle_r2_stale), old table row $(num old_row_end)"
	judge_settle
}

# -- the verdicts ------------------------------------------------------------------

BAD=0

expect() {  # $1 0 when the assurance holds, $2 what was demanded and found
	if [ "$1" != "0" ]; then
		echo "::error::$2"
		BAD=1
	fi
}

# 0 when the relation holds; a value that is not a whole number never holds.
is_eq() { [ "$1" = "$2" ] && echo 0 || echo 1; }
is_le() { [[ "$1" =~ ^[0-9]+$ && "$2" =~ ^[0-9]+$ ]] && [ "$1" -le "$2" ] && echo 0 || echo 1; }
is_gt() { [[ "$1" =~ ^[0-9]+$ && "$2" =~ ^[0-9]+$ ]] && [ "$1" -gt "$2" ] && echo 0 || echo 1; }

verdict_end() {  # $1 part
	if [ "${BAD}" != "0" ]; then
		exit 1
	fi
	log "$1: every assurance holds"
}

judge_sow() {
	# Nothing below proves anything about a state that was not sown (T-47-25).
	expect "$(is_eq "$(num n_tomb)" "${PLAN_TOMB}")" "sow: $(num n_tomb) tombstones, planned ${PLAN_TOMB}"
	expect "$(is_eq "$(num n_stuck_state)" "${PLAN_STUCK}")" "sow: $(num n_stuck_state) failed(repeatedly_stuck) rows in state.db, planned ${PLAN_STUCK}"
	expect "$(is_eq "$(num n_stuck_nc)" "${PLAN_STUCK}")" "sow: $(num n_stuck_nc) failed(repeatedly_stuck) rows in Nextcloud, planned ${PLAN_STUCK}"
	expect "$(is_eq "$(num n_del)" "${PLAN_DEL}")" "sow: $(num n_del) open delete jobs, planned ${PLAN_DEL}"
	expect "$(is_eq "$(num n_att)" "${PLAN_ATT}")" "sow: $(num n_att) living rows with attempts ${STUCK_ATTEMPTS}, planned ${PLAN_ATT}"
	expect "$(is_eq "$(num old_row)" "$(num shared_storage)|${HANGING_AFTER}|NULL")" "sow: the old table holds '$(num old_row)', not the hanging row"
	expect "$(is_eq "$(num sow_hits_gone)" "0+0")" "sow: the deleted and the stuck files still answer hits ($(num sow_hits_gone)), so the loop did not take them out of the index"
	expect "$(is_eq "$(num sow_hits_del)" "$(num n_del)")" "sow: the files with an open delete job answer $(num sow_hits_del) hits, expected $(num n_del)"
	verdict_end sow
}

judge_update() {
	expect "$(is_eq "$(num installed_after)" "$(num companion_new)")" "update: installed_version is $(num installed_after), the companion on disk $(num companion_new)"
	expect "$(is_eq "$(num migrated_1702)" 1)" "update: oc_migrations carries $(num migrated_1702) rows of Version${MIGRATION_1702}, expected one"
	expect "$(is_eq "$(num table_scan_mounts)" 1)" "update: oc_findling_scan_mounts does not exist after occ upgrade"
	expect "$(is_eq "$(num table_reconcile_mounts)" 1)" "update: state.db has no table reconcile_mounts after the candidate started"
	expect "$(is_eq "$(num old_row_after_update)" "$(num old_row)")" "update: the old table reconcile reads '$(num old_row_after_update)', sown was '$(num old_row)'"
	# E-47-10: until each mount is counted the old row stands, so the page
	# shows the old figure and never less.
	expect "$(is_eq "$(num stats_after_update)" "$(num stats_before)")" "update: the old counter row went from $(num stats_before) to $(num stats_after_update)"
	expect "$(is_eq "$(num mount_rows_after_update)" 0)" "update: $(num mount_rows_after_update) rows per mount stand for the shared storage before any recount"
	expect "$(is_le "$(num cov_before)" "$(num cov_after_update)")" "update: the denominator fell from $(num cov_before) to $(num cov_after_update)"
	verdict_end update
}

judge_heal() {
	local bound
	bound=$(($(num n_tomb) + $(num n_del) + $(num n_stuck_state)))
	# >>> upper bound
	expect "$(is_le "$(num heal_indexed)" "${bound}")" "heal: $(num heal_indexed) files indexed after the update, the upper bound is ${bound} (tombstones plus open delete jobs plus stuck, E-47-01)"
	# <<< upper bound
	expect "$(is_eq "$(num heal_found)" "$(num total_files)")" "heal: $(num heal_found) of $(num total_files) files found by both members"
	expect "$(is_eq "$(num heal_failed)" 0)" "heal: $(num heal_failed) files end failed after the update"
	expect "$(is_eq "$(num heal_given_up)" 0)" "heal: the rounds gave up $(num heal_given_up) files"
	expect "$(is_eq "$(num heal_reextracted)" 0)" "heal: $(num heal_reextracted) of $(num calm_total) living rows with a matching etag were extracted again"
	expect "$(is_gt "$(num heal_quiet)" 0)" "heal: no line of the quiet gate, so the throttle of the heal is not shown"
	expect "$(is_gt "$(num heal_walked)" 0)" "heal: no walked round after the update"
	expect "$(is_eq "$(num reoffer_mark)" 'done')" "heal: the second offer of the stuck files reads '$(num reoffer_mark)', not done"
	expect "$(is_eq "$(num old_row_after_heal)" "$(num old_row)")" "heal: the old table reconcile reads '$(num old_row_after_heal)', sown was '$(num old_row)'"
	verdict_end heal
}

judge_coverage() {
	expect "$(is_eq "$(num mounts_finished)" "${#SHARED_LABELS[@]}")" "recount: $(num mounts_finished) of ${#SHARED_LABELS[@]} mounts of the shared storage counted"
	expect "$(is_gt "$(num filecache_files)" 0)" "recount: oc_filecache holds no file below the ten folders"
	expect "$(is_eq "$(num mounts_sum)" "$(num filecache_files)")" "recount: the denominator of the shared storage is $(num mounts_sum), oc_filecache counts $(num filecache_files) files in its ten mounts"
	expect "$(is_le "$(num cov_after_update)" "$(num cov_after_recount)")" "recount: the denominator fell from $(num cov_after_update) to $(num cov_after_recount)"
	verdict_end recount
}

judge_settle() {
	expect "$(is_eq "$(num settle_r1_missing)+$(num settle_r1_stale)" "0+0")" "settle: round 1 reports missing $(num settle_r1_missing) and stale $(num settle_r1_stale)"
	expect "$(is_eq "$(num settle_r2_missing)+$(num settle_r2_stale)" "0+0")" "settle: round 2 reports missing $(num settle_r2_missing) and stale $(num settle_r2_stale)"
	expect "$(is_eq "$(num old_row_end)" "$(num old_row)")" "settle: the old table reconcile reads '$(num old_row_end)', sown was '$(num old_row)'"
	verdict_end settle
}

phase_judge() {
	judge_sow
	judge_update
	judge_heal
	judge_coverage
	judge_settle
}

# -- main --------------------------------------------------------------------------

for phase in ${UPGRADE_PHASES}; do
	log "--- upgrade phase ${phase} (from ${FROM_TAG}) ---"
	case "${phase}" in
		install) phase_install ;;
		layout) phase_layout ;;
		sow) phase_sow ;;
		update) phase_update ;;
		heal) phase_heal ;;
		recount) phase_recount ;;
		settle) phase_settle ;;
		judge) phase_judge ;;
	esac
done
log "upgrade from ${FROM_TAG}: phases '${UPGRADE_PHASES}' passed"
