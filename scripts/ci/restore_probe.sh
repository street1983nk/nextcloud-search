#!/usr/bin/env bash
# The restore probe (phase 48, PRUEF-08): is a file that a user takes back out
# of the trash bin found again, also when the delete job of the same file still
# waits in the queue at that moment?
#
# The question behind it. A delete leaves a row of kind "delete" in
# oc_findling_queue, a restore asks for a row of kind "content" for the same
# file. In 1.7.2 the waiting delete row wins (KIND_RANK in QueueMapper.php), the
# worker writes the tombstone after the restore, and the file stays lost until
# the nightly reconcile. In a Team Folder there is a second reason for the same
# symptom: a groupfolders that sends no NodeRestoredEvent. The probe keeps the
# two apart, because it measures the same way twice:
#
#   base     the queue is EMPTY between delete and restore. Found means the
#            signal of the restore arrives and is worked off.
#   waiting  the backend is stopped, so the delete row still waits when the
#            file comes back. Lost here and found in base is the swallowed
#            restore and nothing else.
#
# Required:
#   RESTORE_EXPECT  swallowed (the state of 1.7.2) or fixed (the candidate)
#   GF_STATE        event (groupfolders dispatches NodeRestoredEvent) or
#                   release (only the old hook, no event)
#   EXAPP_SECRET    secret of the ExApp registration
# A missing or unknown value ends the script at once with exit code 2.
#
# Optional:
#   ROUNDS          signal setup base waiting reverse large outsider counts trashoff fallback verdict
#   CELLS           home-file team-file jail-file home-folder-rows home-folder-job team-folder-rows team-folder-job
#   STATE_DIR       numbers this script keeps (${RUNNER_TEMP}/restore-probe)
#   GF_DIR          groupfolders below the server root (apps/groupfolders)
#   GF_SHELL        command prefix that runs grep in the server root (none)
#   NC_LOG_CMD      prints nextcloud.log (cat data/nextcloud.log)
#   SETTLE_SECONDS  between the two judgements of a cell (130; the poller waits
#                   at most 120 s between two passes)
#   NOW_CMD         prints the unix time of the machine Nextcloud and the
#                   backend run on (date +%s)
# and every hook of scripts/ci/shared_storage_64.sh, whose functions this
# script shares (NCSQL, STATEDB, BACKEND_CTL, PHP_RUN, ROOT_JAIL_PHP, ...).
#
# Rounds, each with files of its own per cell:
#   signal   exit 4  what groupfolders sends, read off the installed source
#   setup    exit 3  members, group, outsider, Team Folder RP1, root jail RPJ,
#                    one file or folder per round and cell, each found first
#   base     exit 5  see above
#   waiting  exit 6  see above
#   reverse  exit 7  restored and deleted again before the worker ran: lost,
#                    with a tombstone younger than the restore
#   large    exit 8  a home folder with 260 files, more than one band: the
#                    delete subtree ran once (250 rows, a successor with a
#                    cursor waits) when the folder comes back
#   outsider exit 9  a user without the group: 0 hits for the restored file,
#                    1 for their own file, 1 for the member (D-07)
#   counts   exit 10 one restore is one row, one subtree job and one attempt;
#                    the counter can show more than one (control +2) (D-03)
#   trashoff exit 11 files_trashbin disabled: upload, search and delete still
#                    work and the log window carries no registration error
#   fallback exit 12 one reconcile brings every cell back that the waiting
#                    round measured as lost; it runs last before the verdict,
#                    so no other round has an accidental reconcile inside
#   verdict  exit 1  verdicts.tsv against the table of expectations; names
#                    every deviation before it ends
#
# A judgement is found (indexed, no tombstone, exactly one hit for every member
# who may see the file), lost (tombstone, in the rounds waiting and reverse one
# younger than the restore, and no hit) or unclear, and unclear never passes.
# It is made after the row has left the queue, because until then the search
# still shows the old document, and twice. A round in which the worker took no
# row at all proves nothing, so a cell that expects no row (a Team Folder
# without the event) needs a cell with one in the same round. A folder cell is
# judged over all three of its files, and three different answers are unclear.
#
# ${STATE_DIR}/verdicts.tsv, one line per round and cell, ten columns: round,
# cell, then per round
#   base/waiting/reverse  kind before the restore, kind after it, rows after
#                         it (for a -job cell: after the FIRST run of the old
#                         delete job), time of the delete, time of the restore,
#                         deletedAt, first judgement, second judgement
#   large                 indexed before the delete, 260, indexed at the end,
#                         the rest dashes
#   outsider              hits of the outsider on the restored file, on their
#                         own file, hits of the member, the rest dashes
#   counts                rows after one restore, subtree jobs after one folder
#                         restore, attempts the restore added, attempts the
#                         control of two writes added, the rest dashes
#   trashoff              ok, error lines in the window, the rest dashes
#   fallback              one line per cell the waiting round lost, column
#                         three its judgement after the reconcile; or one line
#                         "nothing-lost" when the waiting round lost nothing
#
# Output: names of cells, numbers and times. No path, no marker word, no
# content, no account name.

set -euo pipefail
shopt -s inherit_errexit

usage() {
	echo "::error::$*"
	exit 2
}

case "${RESTORE_EXPECT:-}" in
	swallowed | fixed) ;;
	*) usage "RESTORE_EXPECT is required, swallowed or fixed, got '${RESTORE_EXPECT:-}'" ;;
esac
case "${GF_STATE:-}" in
	event | release) ;;
	*) usage "GF_STATE is required, event or release, got '${GF_STATE:-}'" ;;
esac
[ -n "${EXAPP_SECRET:-}" ] || usage "EXAPP_SECRET is required"

ROUNDS="${ROUNDS:-signal setup base waiting reverse large outsider counts trashoff fallback verdict}"
CELLS="${CELLS:-home-file team-file jail-file home-folder-rows home-folder-job team-folder-rows team-folder-job}"
for round in ${ROUNDS}; do
	case "${round}" in
		signal | setup | base | waiting | reverse | large | outsider | counts | trashoff | fallback | verdict) ;;
		*) usage "unknown round '${round}', expected signal, setup, base, waiting, reverse, large, outsider, counts, trashoff, fallback or verdict" ;;
	esac
done
for cell in ${CELLS}; do
	case "${cell}" in
		home-file | team-file | jail-file | home-folder-rows | home-folder-job | team-folder-rows | team-folder-job) ;;
		*) usage "unknown cell '${cell}', expected home-file, team-file, jail-file, home-folder-rows, home-folder-job, team-folder-rows or team-folder-job" ;;
	esac
done

GF_DIR="${GF_DIR:-apps/groupfolders}"
GF_SHELL="${GF_SHELL:-}"
NC_LOG_CMD="${NC_LOG_CMD:-cat data/nextcloud.log}"
SETTLE_SECONDS="${SETTLE_SECONDS:-130}"
NOW_CMD="${NOW_CMD:-date +%s}"
STATE_DIR="${STATE_DIR:-${RUNNER_TEMP:-${TMPDIR:-/tmp}}/restore-probe}"
TAG="${TAG:-rp}"
# The verdict alone reads one file and speaks to nobody, so it needs no version
# of a registration.
if [ "${ROUNDS}" = "verdict" ]; then
	EXAPP_VERSION="${EXAPP_VERSION:-none}"
fi

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# shellcheck disable=SC2034  # read by the sourced script
SS64_LIBRARY=1
# shellcheck source=scripts/ci/shared_storage_64.sh
. "${HERE}/shared_storage_64.sh"

VERDICTS="${STATE_DIR}/verdicts.tsv"
PROBE_FOLDER=RP1
JAIL_FOLDER=RPJ
OUTSIDER="ss64-${TAG}-out"
LARGE_FOLDER=rp-large
LARGE_COUNT=260
LARGE_BAND=250

# -- small helpers ---------------------------------------------------------------

now() {
	# shellcheck disable=SC2086
	MSYS_NO_PATHCONV=1 ${NOW_CMD} | tr -d '\r[:space:]'
}

probe_file() {  # $1 round, $2 cell, $3 column (3 file id, 4 marker)
	awk -F '\t' -v r="$1" -v c="$2" -v column="$3" '$1 == r && $2 == c { print $column }' "${STATE_DIR}/files.tsv"
}

child_field() {  # $1 round, $2 cell, $3 n, $4 column (4 file id, 5 marker)
	awk -F '\t' -v r="$1" -v c="$2" -v n="$3" -v column="$4" \
		'$1 == r && $2 == c && $3 == n { print $column }' "${STATE_DIR}/children.tsv"
}

folder_fid() {  # $1 round, $2 cell
	awk -F '\t' -v r="$1" -v c="$2" '$1 == r && $2 == c { print $3 }' "${STATE_DIR}/probe-folders.tsv"
}

is_folder_cell() {  # $1 cell
	case "$1" in
		*-folder-*) return 0 ;;
		*) return 1 ;;
	esac
}

name_of() {  # $1 round, $2 cell; the file name, unique so the trash bin shows whose it is
	printf 'rp-%s-%s.txt' "$1" "$2"
}

folder_name() {  # $1 round, $2 cell
	printf 'rp-%s-%s' "$1" "$2"
}

dir_of() {  # $1 cell; where the file or folder of the cell lives, below member a
	case "$1" in
		home-file | home-folder-*) printf '' ;;
		team-file | team-folder-*) printf '%s/' "${PROBE_FOLDER}" ;;
		jail-file) printf '%s/' "${JAIL_FOLDER}" ;;
	esac
}

viewers_of() {  # $1 cell; every member who has to find the file
	case "$1" in
		home-*) printf '%s' "${MEMBERS[0]}" ;;
		team-* | jail-file) printf '%s %s' "${MEMBERS[0]}" "${MEMBERS[1]}" ;;
	esac
}

fids_of() {  # $1 round, $2 cell; the file ids of the cell, space separated
	if is_folder_cell "$2"; then
		printf '%s %s %s' "$(child_field "$1" "$2" 1 4)" "$(child_field "$1" "$2" 2 4)" "$(child_field "$1" "$2" 3 4)"
	else
		probe_file "$1" "$2" 3
	fi
}

fids_csv() {  # $1 round, $2 cell
	fids_of "$1" "$2" | tr ' ' ','
}

rows_of() {  # $1 file id; "<rows> <kind>", the kind "none" without a row
	ncsql "SELECT COUNT(*) || ' ' || COALESCE(MAX(kind), 'none') FROM oc_findling_queue WHERE file_id = $1;"
}

rows_of_set() {  # $1 comma separated file ids; "<rows> <kinds>", distinct kinds joined
	ncsql "SELECT COUNT(*) || ' ' || COALESCE(GROUP_CONCAT(DISTINCT kind), 'none') FROM oc_findling_queue WHERE file_id IN ($1);"
}

# -- oc_jobs: the subtree jobs of one folder ---------------------------------------

subtree_jobs() {  # $1 ancestor file id, $2 kind; the oc_jobs ids, oldest first
	ncsql "SELECT id FROM oc_jobs WHERE class LIKE '%SubtreeExpandJob%' AND (argument LIKE '%\"ancestor_id\":$1,%' OR argument LIKE '%\"ancestor_id\":$1}%') AND argument LIKE '%\"kind\":\"$2\"%' ORDER BY id;"
}

subtree_job_count() {  # $1 ancestor file id, $2 kind
	subtree_jobs "$1" "$2" | grep -c '[0-9]' || true
}

run_job() {  # $1 job id, $2 label; one execution, with a time budget
	# shellcheck disable=SC2086
	MSYS_NO_PATHCONV=1 timeout 240 ${OCC} background-job:execute "$1" --force-execute > /dev/null 2>&1 \
		|| fail "$2: oc_jobs row $1 did not run within 240 s"
}

run_chain() {  # $1 ancestor, $2 kind, $3 label; every job and successor until none is left
	local deadline=$(($(date +%s) + DRAIN_TIMEOUT)) ids id
	while :; do
		ids=$(subtree_jobs "$1" "$2")
		[ -n "${ids}" ] || return 0
		for id in ${ids}; do
			run_job "${id}" "$3"
		done
		[ "$(date +%s)" -lt "${deadline}" ] || fail "$3: the ${2} subtree chain of ancestor $1 did not end within ${DRAIN_TIMEOUT} s"
	done
}

# GET /diagnose, the attempts counter of one file (D-03).
diag_attempts() {  # $1 file id
	local auth answer out
	auth=$(printf 'admin:%s' "${EXAPP_SECRET}" | base64 -w0)
	answer=$(${CURL} -sS -m 30 \
		-H 'AA-VERSION: 2.2.0' \
		-H 'EX-APP-ID: findling_backend' \
		-H "EX-APP-VERSION: ${EXAPP_VERSION}" \
		-H "AUTHORIZATION-APP-API: ${auth}" \
		"${EXAPP_URL}/diagnose?fileId=$1" 2> /dev/null | tr -d '\r' || true)
	out=$(printf '%s' "${answer}" | jq -r '.attempts // 0' 2> /dev/null | tr -d '\r' || true)
	case "${out}" in
		'' | *[!0-9]*) printf '0' ;;
		*) printf '%s' "${out}" ;;
	esac
}

# What the search and the diagnosis say about one file right now. Sets
# J_VERDICT, J_DELETED and J_LINE. The tombstone has to be younger than $4 to
# count as lost.
judge() {  # $1 cell, $2 file id, $3 marker, $4 time
	local state member count want=0 one=0 none=0
	read -r state J_DELETED <<< "$(diag "$2")"
	# A file this container has no verdict for answers with an EMPTY state, and
	# jq's // replaces only null: the two fields collapse into one token and the
	# tombstone would be compared as an empty number. No verdict is unreadable.
	case "${J_DELETED:-}" in '' | *[!0-9]*) state=unreadable J_DELETED=0 ;; esac
	J_LINE="state=${state} deletedAt=${J_DELETED} hits="
	for member in $(viewers_of "$1"); do
		count=$(hits "${member}" "$3")
		J_LINE+="${count},"
		want=$((want + 1))
		[ "${count}" != "1" ] || one=$((one + 1))
		[ "${count}" != "0" ] || none=$((none + 1))
	done
	J_LINE="${J_LINE%,}"
	if [ "${state}" = "indexed" ] && [ "${J_DELETED}" = "0" ] && [ "${one}" = "${want}" ]; then
		J_VERDICT=found
	elif [ "${state}" != "unreadable" ] && [ "${J_DELETED}" -gt "$4" ] && [ "${none}" = "${want}" ]; then
		J_VERDICT=lost
	else
		J_VERDICT=unclear
	fi
}

# One cell, whatever its shape: a single file is judged directly, a folder over
# all three of its files, and three different answers are unclear.
judge_cell() {  # $1 round, $2 cell, $3 time limit of the tombstone
	if ! is_folder_cell "$2"; then
		judge "$2" "$(probe_file "$1" "$2" 3)" "$(probe_file "$1" "$2" 4)" "$3"
		return
	fi
	local n verdicts="" line="" tomb=0
	for n in 1 2 3; do
		judge "$2" "$(child_field "$1" "$2" "${n}" 4)" "$(child_field "$1" "$2" "${n}" 5)" "$3"
		verdicts+="${J_VERDICT} "
		line+="[${n}: ${J_LINE}] "
		[ "${J_DELETED}" -le "${tomb}" ] || tomb="${J_DELETED}"
	done
	J_LINE="${line% }"
	J_DELETED="${tomb}"
	case "${verdicts}" in
		'found found found ') J_VERDICT=found ;;
		'lost lost lost ') J_VERDICT=lost ;;
		*) J_VERDICT=unclear ;;
	esac
}

trash_delete() {  # $1 round, $2 cell; file or folder of the cell into the trash bin
	local target
	if is_folder_cell "$2"; then
		target="$(dir_of "$2")$(folder_name "$1" "$2")"
	else
		target="$(dir_of "$2")$(name_of "$1" "$2")"
	fi
	dav "${MEMBERS[0]}" -X DELETE -o /dev/null \
		"${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/${target}" \
		|| fail "$1 $2: the delete failed"
}

trash_restore_item() {  # $1 name in the trash listing, $2 label, $3 path, $4 expected file id
	local listing item code
	listing=$(dav "${MEMBERS[0]}" -X PROPFIND -H 'Depth: 1' "${NC_URL}/remote.php/dav/trashbin/${MEMBERS[0]}/trash/" | tr -d '\r')
	item=$(printf '%s' "${listing}" | grep -o '<d:href>[^<]*</d:href>' | sed 's|<d:href>\(.*\)</d:href>|\1|' \
		| grep "/$1\.d[0-9]*/*$" | sed 's|/$||' | tail -n 1 || true)
	[ -n "${item}" ] || fail "$2: the item is not in the trash bin"
	code=$(${CURL} -s -o /dev/null -w '%{http_code}' -u "${MEMBERS[0]}:${PASS}" -X MOVE \
		-H "Destination: ${NC_URL}/remote.php/dav/trashbin/${MEMBERS[0]}/restore/${item##*/}" \
		"${NC_URL}${item}")
	case "${code}" in
		201 | 204) ;;
		*) fail "$2: the restore answered HTTP ${code}" ;;
	esac
	[ "$(fileid_of "${MEMBERS[0]}" "$3")" = "$4" ] \
		|| fail "$2: the item is not back at its place with the same file id"
}

trash_restore() {  # $1 round, $2 cell; the way of the web interface, PROPFIND and MOVE
	local name
	if is_folder_cell "$2"; then
		name=$(folder_name "$1" "$2")
		trash_restore_item "${name}" "$1 $2" "$(dir_of "$2")${name}" "$(folder_fid "$1" "$2")"
	else
		name=$(name_of "$1" "$2")
		trash_restore_item "${name%.txt}\.txt" "$1 $2" "$(dir_of "$2")${name}" "$(probe_file "$1" "$2" 3)"
	fi
}

claimed_since() {  # $1 mark; the passes that took at least one row
	log_since "$1" | grep -c 'pass finished, claimed=[1-9]' || true
}

wait_user_found() {  # $1 user, $2 file id, $3 marker, $4 label
	local deadline=$(($(date +%s) + INDEX_TIMEOUT)) state deleted count
	while :; do
		read -r state deleted <<< "$(diag "$2")"
		count=$(hits "$1" "$3")
		if [ "${state}" = "indexed" ] && [ "${deleted}" = "0" ] && [ "${count}" = "1" ]; then
			return 0
		fi
		[ "$(date +%s)" -lt "${deadline}" ] \
			|| fail "$4: state ${state}, tombstone ${deleted}, hits ${count} after ${INDEX_TIMEOUT} s"
		sleep 10
	done
}

nc_log() {
	# shellcheck disable=SC2086
	MSYS_NO_PATHCONV=1 ${NC_LOG_CMD} 2> /dev/null | tr -d '\r' || true
}

# -- round signal ------------------------------------------------------------------

lines_in_backend() {  # $1 fixed string; the line numbers in TrashBackend.php, comma separated
	# shellcheck disable=SC2086
	MSYS_NO_PATHCONV=1 ${GF_SHELL} grep -nF "$1" "${GF_DIR}/lib/Trash/TrashBackend.php" \
		| tr -d '\r' | cut -d: -f1 | paste -sd, - || true
}

app_version() {  # $1 app id
	occ app:list | tr -d '\r' | awk -v app="$1:" '
		/^Disabled/ { off = 1 }
		!off && $1 == "-" && $2 == app { print $3 }'
}

round_signal() {
	PHASE_CODE=4
	local hook event
	hook=$(lines_in_backend "'post_restore'")
	event=$(lines_in_backend 'new NodeRestoredEvent(')
	log "signal: groupfolders $(app_version groupfolders), findling $(app_version findling)"
	log "signal: lib/Trash/TrashBackend.php, hook post_restore in line ${hook:-none}, NodeRestoredEvent in line ${event:-none}"
	[ -n "${hook}" ] || fail "signal: the installed groupfolders does not carry the hook, GF_STATE=${GF_STATE} expects it"
	if [ "${GF_STATE}" = "event" ]; then
		[ -n "${event}" ] || fail "signal: GF_STATE=event, but the installed groupfolders sends no NodeRestoredEvent"
	else
		[ -z "${event}" ] || fail "signal: GF_STATE=release, but the installed groupfolders sends NodeRestoredEvent"
	fi
}

# -- round setup ---------------------------------------------------------------------

rounds_hold() {  # $1 round name; is the round part of this run?
	case " ${ROUNDS} " in
		*" $1 "*) return 0 ;;
		*) return 1 ;;
	esac
}

cells_hold() {  # $1 cell name
	case " ${CELLS} " in
		*" $1 "*) return 0 ;;
		*) return 1 ;;
	esac
}

reverse_cells() {
	local cell out=""
	for cell in home-file team-file; do
		cells_hold "${cell}" && out+="${cell} "
	done
	printf '%s' "${out% }"
}

team_folder_id() {  # $1 mount point; the groupfolders id, made when missing
	local id
	occ groupfolders:list --output=json > "${STATE_DIR}/groupfolders.json"
	id=$(jq -r --arg m "$1" "${FOLDER_ID_JQ}" "${STATE_DIR}/groupfolders.json" 2> /dev/null | tr -d '\r' || true)
	[ -n "${id}" ] || id=$(occ groupfolders:create "$1" | tr -d '\r[:space:]')
	case "${id}" in
		'' | *[!0-9]*) fail "setup: groupfolders:create $1 answered no folder id" ;;
	esac
	occ groupfolders:group "${id}" "${GROUP}" read write share delete > /dev/null
	printf '%s' "${id}"
}

upload_probe_file() {  # $1 path below member a, $2 marker, $3 label; prints the file id
	local file="${STATE_DIR}/upload.txt" fid
	printf 'Restore probe note %s for the trash bin.\n' "$2" > "${file}"
	dav "${MEMBERS[0]}" -T "${file}" -o /dev/null "${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/$1"
	fid=$(fileid_of "${MEMBERS[0]}" "$1")
	case "${fid}" in
		'' | *[!0-9]*) fail "setup: $3: the upload reported no file id" ;;
	esac
	printf '%s' "${fid}"
}

round_setup() {
	PHASE_CODE=3
	local user id jail_id file key done_word deadline value round cell marker fid n name own_marker probe_marker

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
	# The outsider has no group and therefore no way into RP1 or RPJ (D-07).
	if rounds_hold outsider; then
		if occ user:info "${OUTSIDER}" > /dev/null 2>&1; then
			OC_PASS="${PASS}" occ user:resetpassword --password-from-env "${OUTSIDER}" > /dev/null
		else
			OC_PASS="${PASS}" occ user:add --password-from-env "${OUTSIDER}" > /dev/null
		fi
	fi

	id=$(team_folder_id "${PROBE_FOLDER}")
	if cells_hold jail-file; then
		# The root jail layout of older groupfolders, the second trash bin shape
		# of the phase: __groupfolders/<id> on the storage of the data directory.
		jail_id=$(team_folder_id "${JAIL_FOLDER}")
		# shellcheck disable=SC2086
		MSYS_NO_PATHCONV=1 ${PHP_RUN} "${ROOT_JAIL_PHP}" "${jail_id}" | tr -d '\r' \
			| grep -q '^folder=[0-9]* storage=[0-9]* root=[0-9]*$' \
			|| fail "setup: groupfolders_root_jail.php did not move ${JAIL_FOLDER} into the root jail"
	fi
	# occ for oc_mounts, a PROPFIND for the mount cache (shared_storage_64.sh).
	occ files:scan --all > "${STATE_DIR}/files-scan.txt" 2>&1 || fail "setup: occ files:scan --all failed"
	for user in "${MEMBERS[@]}"; do
		dav "${user}" -X PROPFIND -H 'Depth: 1' -o /dev/null "${NC_URL}/remote.php/dav/files/${user}/"
	done

	# No reconcile, and the one catch-up of a fresh instance done before the
	# first file of the probe exists, as in phase_upload of shared_storage_64.sh.
	backend_restart quiet
	file="${STATE_DIR}/upload.txt"
	printf 'Restore probe seed note.\n' > "${file}"
	dav "${MEMBERS[0]}" -T "${file}" -o /dev/null "${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/seed.txt"
	occ findling:index --restart --no-interaction > /dev/null
	run_crawl
	key=$(sed -n 's/^CATCHUP_MARK: Final = "\([a-z0-9_]*\)".*/\1/p' "${SRC}/backend/src/findling/store/repo.py")
	done_word=$(sed -n 's/^CATCHUP_DONE: Final = "\([a-z]*\)".*/\1/p' "${SRC}/backend/src/findling/store/repo.py")
	if [ -z "${key}" ] || [ -z "${done_word}" ]; then
		fail "setup: the catch-up mark could not be read from the sources of the backend"
	fi
	deadline=$(($(date +%s) + CATCHUP_TIMEOUT))
	while :; do
		value=$(statedb "SELECT value FROM meta WHERE key = '${key}';" 2> /dev/null || true)
		[ "${value}" != "${done_word}" ] || break
		[ "$(date +%s)" -lt "${deadline}" ] || fail "setup: the catch-up did not finish within ${CATCHUP_TIMEOUT} s"
		sleep 10
	done
	drain ""

	: > "${STATE_DIR}/files.tsv"
	: > "${STATE_DIR}/children.tsv"
	: > "${STATE_DIR}/probe-folders.tsv"
	for round in base waiting; do
		for cell in ${CELLS}; do
			if is_folder_cell "${cell}"; then
				name="$(dir_of "${cell}")$(folder_name "${round}" "${cell}")"
				dav "${MEMBERS[0]}" -X MKCOL -o /dev/null "${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/${name}" || true
				fid=$(fileid_of "${MEMBERS[0]}" "${name}")
				case "${fid}" in
					'' | *[!0-9]*) fail "setup: ${round} ${cell}: the folder reported no file id" ;;
				esac
				printf '%s\t%s\t%s\n' "${round}" "${cell}" "${fid}" >> "${STATE_DIR}/probe-folders.tsv"
				for n in 1 2 3; do
					marker=$(marker_of "${round}-${cell}-${n}" 1)
					fid=$(upload_probe_file "${name}/child-${n}.txt" "${marker}" "${round} ${cell} ${n}")
					printf '%s\t%s\t%s\t%s\t%s\n' "${round}" "${cell}" "${n}" "${fid}" "${marker}" >> "${STATE_DIR}/children.tsv"
				done
			else
				marker=$(marker_of "${round}-${cell}" 1)
				fid=$(upload_probe_file "$(dir_of "${cell}")$(name_of "${round}" "${cell}")" "${marker}" "${round} ${cell}")
				printf '%s\t%s\t%s\t%s\n' "${round}" "${cell}" "${fid}" "${marker}" >> "${STATE_DIR}/files.tsv"
			fi
		done
	done
	if rounds_hold reverse; then
		for cell in $(reverse_cells); do
			marker=$(marker_of "reverse-${cell}" 1)
			fid=$(upload_probe_file "$(dir_of "${cell}")$(name_of reverse "${cell}")" "${marker}" "reverse ${cell}")
			printf '%s\t%s\t%s\t%s\n' "reverse" "${cell}" "${fid}" "${marker}" >> "${STATE_DIR}/files.tsv"
		done
	fi
	if rounds_hold large; then
		dav "${MEMBERS[0]}" -X MKCOL -o /dev/null "${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/${LARGE_FOLDER}" || true
		fid=$(fileid_of "${MEMBERS[0]}" "${LARGE_FOLDER}")
		printf 'large\thome-large\t%s\n' "${fid}" >> "${STATE_DIR}/probe-folders.tsv"
		: > "${STATE_DIR}/large.tsv"
		for n in $(seq 1 "${LARGE_COUNT}"); do
			marker=$(marker_of "large-${n}" 1)
			printf 'Restore probe note %s for the trash bin.\n' "${marker}" > "${file}"
			dav "${MEMBERS[0]}" -T "${file}" -o /dev/null \
				"${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/${LARGE_FOLDER}/doc-${n}.txt"
			printf '%s\t%s\n' "${n}" "${marker}" >> "${STATE_DIR}/large.raw"
		done
		# One PROPFIND for all 260 ids instead of 260 lookups.
		for n in $(seq 1 "${LARGE_COUNT}"); do
			fid=$(fileid_of "${MEMBERS[0]}" "${LARGE_FOLDER}/doc-${n}.txt")
			case "${fid}" in
				'' | *[!0-9]*) fail "setup: large ${n}: the upload reported no file id" ;;
			esac
			marker=$(awk -F '\t' -v n="${n}" '$1 == n { print $2 }' "${STATE_DIR}/large.raw")
			printf '%s\t%s\t%s\n' "${n}" "${fid}" "${marker}" >> "${STATE_DIR}/large.tsv"
		done
		rm -f "${STATE_DIR}/large.raw"
	fi
	if rounds_hold outsider; then
		own_marker=$(marker_of "outsider-own" 1)
		printf 'Restore probe note %s for the trash bin.\n' "${own_marker}" > "${file}"
		dav "${OUTSIDER}" -T "${file}" -o /dev/null "${NC_URL}/remote.php/dav/files/${OUTSIDER}/rp-own.txt" \
			|| fail "setup: the outsider could not upload their own file"
		fid=$(dav "${OUTSIDER}" -X PROPFIND -H 'Depth: 0' \
			--data '<?xml version="1.0"?><d:propfind xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns"><d:prop><oc:fileid/></d:prop></d:propfind>' \
			"${NC_URL}/remote.php/dav/files/${OUTSIDER}/rp-own.txt" | tr -d '\r' | sed -n 's|.*<oc:fileid>\([0-9]*\)</oc:fileid>.*|\1|p')
		printf 'own\t%s\t%s\n' "${fid}" "${own_marker}" > "${STATE_DIR}/outsider.tsv"
		# The probe file: in the Team Folder where the event arrives, in the
		# member's home where it does not, because there it would be lost to the
		# nightly reconcile instead of to the missing right (D-07).
		probe_marker=$(marker_of "outsider-probe" 1)
		if [ "${GF_STATE}" = "event" ]; then
			name="${PROBE_FOLDER}/rp-outsider.txt"
		else
			name="rp-outsider.txt"
		fi
		fid=$(upload_probe_file "${name}" "${probe_marker}" "outsider probe")
		printf 'probe\t%s\t%s\t%s\n' "${fid}" "${probe_marker}" "${name}" >> "${STATE_DIR}/outsider.tsv"
	fi
	if rounds_hold counts; then
		marker=$(marker_of "counts-file" 1)
		fid=$(upload_probe_file "rp-counts.txt" "${marker}" "counts file")
		printf 'file\t%s\t%s\n' "${fid}" "${marker}" > "${STATE_DIR}/counts.tsv"
		dav "${MEMBERS[0]}" -X MKCOL -o /dev/null "${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/rp-counts-dir" || true
		fid=$(fileid_of "${MEMBERS[0]}" "rp-counts-dir")
		printf 'folder\t%s\t-\n' "${fid}" >> "${STATE_DIR}/counts.tsv"
		marker=$(marker_of "counts-child" 1)
		fid=$(upload_probe_file "rp-counts-dir/child.txt" "${marker}" "counts child")
		printf 'child\t%s\t%s\n' "${fid}" "${marker}" >> "${STATE_DIR}/counts.tsv"
	fi
	rm -f "${file}"

	# The positive control before any no counts: every file is found first.
	deadline=$(($(date +%s) + INDEX_TIMEOUT + 5 * LARGE_COUNT))
	for round in base waiting; do
		for cell in ${CELLS}; do
			while :; do
				judge_cell "${round}" "${cell}" 0
				[ "${J_VERDICT}" != "found" ] || break
				[ "$(date +%s)" -lt "${deadline}" ] || fail "setup: ${round} ${cell} not found within the deadline, ${J_LINE}"
				sleep 10
			done
			log "setup: ${round} ${cell}: ${J_LINE}"
		done
	done
	if rounds_hold reverse; then
		for cell in $(reverse_cells); do
			while :; do
				judge_cell reverse "${cell}" 0
				[ "${J_VERDICT}" != "found" ] || break
				[ "$(date +%s)" -lt "${deadline}" ] || fail "setup: reverse ${cell} not found within the deadline, ${J_LINE}"
				sleep 10
			done
			log "setup: reverse ${cell}: ${J_LINE}"
		done
	fi
	if rounds_hold large; then
		while :; do
			value=$(large_indexed_count)
			[ "${value}" != "${LARGE_COUNT}" ] || break
			[ "$(date +%s)" -lt "${deadline}" ] || fail "setup: large: ${value} of ${LARGE_COUNT} indexed within the deadline"
			sleep 15
		done
		log "setup: large: ${LARGE_COUNT} of ${LARGE_COUNT} indexed"
	fi
	if rounds_hold outsider; then
		wait_user_found "${OUTSIDER}" \
			"$(awk -F '\t' '$1 == "own" { print $2 }' "${STATE_DIR}/outsider.tsv")" \
			"$(awk -F '\t' '$1 == "own" { print $3 }' "${STATE_DIR}/outsider.tsv")" \
			"setup: the outsider's own file"
		wait_user_found "${MEMBERS[0]}" \
			"$(awk -F '\t' '$1 == "probe" { print $2 }' "${STATE_DIR}/outsider.tsv")" \
			"$(awk -F '\t' '$1 == "probe" { print $3 }' "${STATE_DIR}/outsider.tsv")" \
			"setup: the outsider probe file"
	fi
	if rounds_hold counts; then
		wait_user_found "${MEMBERS[0]}" \
			"$(awk -F '\t' '$1 == "file" { print $2 }' "${STATE_DIR}/counts.tsv")" \
			"$(awk -F '\t' '$1 == "file" { print $3 }' "${STATE_DIR}/counts.tsv")" \
			"setup: the counts file"
		wait_user_found "${MEMBERS[0]}" \
			"$(awk -F '\t' '$1 == "child" { print $2 }' "${STATE_DIR}/counts.tsv")" \
			"$(awk -F '\t' '$1 == "child" { print $3 }' "${STATE_DIR}/counts.tsv")" \
			"setup: the counts child"
	fi
	drain ""
	log "setup: every probe file is indexed and found"
}

large_indexed_count() {  # indexed and without a tombstone, read only (GET /diagnose)
	local fid state deleted count=0
	for fid in $(awk -F '\t' '{ print $2 }' "${STATE_DIR}/large.tsv"); do
		read -r state deleted <<< "$(diag "${fid}")"
		if [ "${state}" = "indexed" ] && [ "${deleted}" = "0" ]; then
			count=$((count + 1))
		fi
	done
	printf '%s' "${count}"
}

# -- rounds base and waiting -------------------------------------------------------------

declare -A START KIND_BEFORE KIND_AFTER ROWS_AFTER DELETED RESTORED DONE FIRST SECOND TOMB

begin_round() {  # $1 round, $2 cells; every cell has to start from a file that is found
	need files.tsv setup
	local cell
	touch "${VERDICTS}"
	awk -F '\t' -v r="$1" '$1 != r' "${VERDICTS}" > "${VERDICTS}.new"
	mv "${VERDICTS}.new" "${VERDICTS}"
	for cell in $2; do
		[ -n "$(fids_of "$1" "${cell}" | tr -d ' ')" ] || fail "$1 ${cell}: no file, run the round setup with this cell first"
		judge_cell "$1" "${cell}" 0
		START[${cell}]="${J_VERDICT}"
		log "$1 ${cell}: start ${J_VERDICT}, ${J_LINE}"
	done
	ROUND_MARK=$(log_mark)
}

restore_cell() {  # $1 round, $2 cell; the row before and after the restore, and its time
	local csv answer
	csv=$(fids_csv "$1" "$2")
	answer=$(rows_of_set "${csv}")
	KIND_BEFORE[$2]="${answer#* }"
	trash_restore "$1" "$2"
	RESTORED[$2]=$(now)
	if is_folder_cell "$2"; then
		# The restoration announces itself as a content subtree job; its whole
		# chain runs here, successors included (there is none without the event).
		run_chain "$(folder_fid "$1" "$2")" content "$1 $2"
	fi
	answer=$(rows_of_set "${csv}")
	ROWS_AFTER[$2]="${answer%% *}"
	KIND_AFTER[$2]="${answer#* }"
	log "$1 $2: restored at ${RESTORED[$2]}, row before ${KIND_BEFORE[$2]}, after ${KIND_AFTER[$2]}, rows ${ROWS_AFTER[$2]}"
}

# Until no row of any cell is left and the poller had its chance: a pass that
# took rows since the mark, and for a cell without a row the time in which the
# poller asks at least once.
await_rows() {  # $1 round, $2 mark, $3 cells
	local cell deadline open claimed quiet
	deadline=$(($(date +%s) + DRAIN_TIMEOUT))
	while :; do
		open=0
		quiet=1
		for cell in $3; do
			DONE[${cell}]=0
			if [ "$(rows_of_set "$(fids_csv "$1" "${cell}")")" != "0 none" ]; then
				open=$((open + 1))
				continue
			fi
			if [ "${ROWS_AFTER[${cell}]}" = "0" ] && [ "$(now)" -lt "$((RESTORED[${cell}] + SETTLE_SECONDS))" ]; then
				quiet=0
				continue
			fi
			DONE[${cell}]=1
		done
		claimed=$(claimed_since "$2")
		if [ "${open}" = "0" ] && [ "${quiet}" = "1" ] && [ "${claimed}" != "0" ]; then
			log "$1: no row left, ${claimed} pass(es) took rows since the restore"
			break
		fi
		if [ "$(date +%s)" -ge "${deadline}" ]; then
			log "$1: not settled within ${DRAIN_TIMEOUT} s, ${open} cell(s) with a row, ${claimed} pass(es) that took rows"
			# Without a pass that took rows nothing is proven for any cell.
			if [ "${claimed}" = "0" ]; then
				for cell in $3; do DONE[${cell}]=0; done
			fi
			break
		fi
		sleep 5
	done
	# The commit of the pass becomes visible to the search with the next reload.
	sleep 10
}

judge_cells() {  # $1 round, $2 first or second, $3 cells
	local cell limit
	for cell in $3; do
		limit=0
		case "$1" in waiting | reverse) limit="${RESTORED[${cell}]}" ;; esac
		judge_cell "$1" "${cell}" "${limit}"
		if [ "${START[${cell}]}" != "found" ] || [ "${DONE[${cell}]}" != "1" ]; then
			J_VERDICT=unclear
		fi
		if [ "$1" = "waiting" ]; then
			# A waiting round only proves something while the delete really
			# waited: rows for the plain cells, the parked job for -job cells.
			case "${cell}" in
				*-folder-job) [ "${KIND_BEFORE[${cell}]}" = "none" ] || J_VERDICT=unclear ;;
				*) [ "${KIND_BEFORE[${cell}]}" = "delete" ] || J_VERDICT=unclear ;;
			esac
		fi
		if [ "$2" = "first" ]; then
			FIRST[${cell}]="${J_VERDICT}"
		else
			SECOND[${cell}]="${J_VERDICT}"
			TOMB[${cell}]="${J_DELETED}"
		fi
		log "$1 ${cell}: $2 judgement ${J_VERDICT} at $(now), ${J_LINE}"
	done
}

end_round() {  # $1 round, $2 log mark of the restore, $3 cells
	local cell walked
	await_rows "$1" "$2" "$3"
	judge_cells "$1" first "$3"
	sleep "${SETTLE_SECONDS}"
	judge_cells "$1" second "$3"
	log_since "$2" | grep 'pass finished' > "${STATE_DIR}/$1.passes" || true
	walked=$(log_since "${ROUND_MARK}" | grep -c 'reconcile round walked' || true)
	[ "${walked}" = "0" ] || fail "$1: the reconcile ran ${walked} time(s) in between, the round proves nothing"
	for cell in $3; do
		printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$1" "${cell}" \
			"${KIND_BEFORE[${cell}]}" "${KIND_AFTER[${cell}]}" "${ROWS_AFTER[${cell}]}" \
			"${DELETED[${cell}]}" "${RESTORED[${cell}]}" "${TOMB[${cell}]}" \
			"${FIRST[${cell}]}" "${SECOND[${cell}]}" >> "${VERDICTS}"
	done
}

wait_cell_lost() {  # $1 round, $2 cell; the delete is worked off, rows gone
	local deadline=$(($(date +%s) + DRAIN_TIMEOUT))
	while :; do
		judge_cell "$1" "$2" 0
		if [ "${J_VERDICT}" = "lost" ] && [ "$(rows_of_set "$(fids_csv "$1" "$2")")" = "0 none" ]; then
			return 0
		fi
		[ "$(date +%s)" -lt "${deadline}" ] || fail "$1 $2: the delete was not worked off within ${DRAIN_TIMEOUT} s, ${J_LINE}"
		sleep 5
	done
}

round_base() {
	PHASE_CODE=5
	local cell mark
	begin_round base "${CELLS}"
	for cell in ${CELLS}; do
		trash_delete base "${cell}"
		DELETED[${cell}]=$(now)
		if is_folder_cell "${cell}"; then
			# The whole delete chain, successors included, before the restore:
			# in this round the queue has to be EMPTY in between.
			run_chain "$(folder_fid base "${cell}")" delete "base ${cell}"
		fi
	done
	# The queue is emptied by the worker itself: no row, a tombstone, no hit.
	for cell in ${CELLS}; do
		wait_cell_lost base "${cell}"
		log "base ${cell}: deleted at ${DELETED[${cell}]}, worked off, ${J_LINE}"
	done
	mark=$(log_mark)
	for cell in ${CELLS}; do
		restore_cell base "${cell}"
	done
	end_round base "${mark}" "${CELLS}"
}

round_waiting() {
	PHASE_CODE=6
	local cell mark anc ids answer csv
	begin_round waiting "${CELLS}"
	backend_stop
	for cell in ${CELLS}; do
		trash_delete waiting "${cell}"
		DELETED[${cell}]=$(now)
		case "${cell}" in
			*-folder-rows)
				# The delete chain runs to its end while the backend stands, so
				# the three rows wait and no subtree job is left.
				anc=$(folder_fid waiting "${cell}")
				run_chain "${anc}" delete "waiting ${cell}"
				answer=$(rows_of_set "$(fids_csv waiting "${cell}")")
				[ "${answer}" = "3 delete" ] || fail "waiting ${cell}: expected 3 waiting delete rows, got '${answer}'"
				;;
			*-folder-job)
				# The job itself waits: exactly one, and no row yet.
				anc=$(folder_fid waiting "${cell}")
				[ "$(subtree_job_count "${anc}" delete)" = "1" ] || fail "waiting ${cell}: expected exactly one waiting delete subtree job"
				answer=$(rows_of_set "$(fids_csv waiting "${cell}")")
				[ "${answer}" = "0 none" ] || fail "waiting ${cell}: expected no rows while the job waits, got '${answer}'"
				;;
		esac
		log "waiting ${cell}: deleted at ${DELETED[${cell}]}, backend stopped"
	done
	for cell in ${CELLS}; do
		case "${cell}" in
			*-folder-job)
				anc=$(folder_fid waiting "${cell}")
				csv=$(fids_csv waiting "${cell}")
				KIND_BEFORE[${cell}]="none"
				trash_restore waiting "${cell}"
				RESTORED[${cell}]=$(now)
				# The order of the interfaces table: first the subtree of the
				# restoration, then the old delete subtree, first run measured.
				run_chain "${anc}" content "waiting ${cell}"
				ids=$(subtree_jobs "${anc}" delete)
				[ -n "${ids}" ] || fail "waiting ${cell}: the waiting delete subtree job vanished before its first run"
				run_job "$(printf '%s\n' "${ids}" | head -n 1)" "waiting ${cell}"
				answer=$(rows_of_set "${csv}")
				ROWS_AFTER[${cell}]="${answer%% *}"
				KIND_AFTER[${cell}]="${answer#* }"
				# Then both chains to their end, successors included.
				run_chain "${anc}" delete "waiting ${cell}"
				run_chain "${anc}" content "waiting ${cell}"
				log "waiting ${cell}: restored at ${RESTORED[${cell}]}, rows after the first delete-job run ${ROWS_AFTER[${cell}]} (${KIND_AFTER[${cell}]})"
				;;
			*)
				restore_cell waiting "${cell}"
				;;
		esac
	done
	mark=$(log_mark)
	backend_start quiet
	end_round waiting "${mark}" "${CELLS}"
}

# -- round reverse -----------------------------------------------------------------

round_reverse() {
	PHASE_CODE=7
	local cells cell mark
	cells=$(reverse_cells)
	[ -n "${cells}" ] || fail "reverse: CELLS carries neither home-file nor team-file"
	begin_round reverse "${cells}"
	backend_stop
	for cell in ${cells}; do
		trash_delete reverse "${cell}"
		restore_cell reverse "${cell}"
		# Deleted AGAIN before any worker ran: the deletion is the newer wish.
		trash_delete reverse "${cell}"
		DELETED[${cell}]=$(now)
		log "reverse ${cell}: deleted again at ${DELETED[${cell}]}"
	done
	mark=$(log_mark)
	backend_start quiet
	end_round reverse "${mark}" "${cells}"
}

# -- round large -------------------------------------------------------------------

large_fids_csv() {
	awk -F '\t' '{ ids = ids (ids == "" ? "" : ",") $2 } END { print ids }' "${STATE_DIR}/large.tsv"
}

round_large() {
	PHASE_CODE=8
	need large.tsv setup
	local anc csv before after mark deadline open ids jobs sample n fid marker count want walked round_mark
	round_mark=$(log_mark)
	anc=$(folder_fid large home-large)
	csv=$(large_fids_csv)
	before=$(large_indexed_count)
	[ "${before}" = "${LARGE_COUNT}" ] || fail "large: only ${before} of ${LARGE_COUNT} indexed before the delete"
	backend_stop
	dav "${MEMBERS[0]}" -X DELETE -o /dev/null \
		"${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/${LARGE_FOLDER}" || fail "large: the delete failed"
	# Exactly one run of the delete subtree: one band of rows, a successor with
	# a cursor waits. That is the in-between state D-05 is about.
	ids=$(subtree_jobs "${anc}" delete)
	[ "$(printf '%s\n' "${ids}" | grep -c '[0-9]' || true)" = "1" ] || fail "large: expected exactly one delete subtree job"
	run_job "$(printf '%s\n' "${ids}" | head -n 1)" "large"
	open=$(ncsql "SELECT COUNT(*) FROM oc_findling_queue WHERE file_id IN (${csv});")
	jobs=$(subtree_job_count "${anc}" delete)
	if [ "${open}" != "${LARGE_BAND}" ] || [ "${jobs}" != "1" ]; then
		fail "large: after one band expected ${LARGE_BAND} rows and 1 successor, got ${open} rows and ${jobs} job(s)"
	fi
	trash_restore_item "${LARGE_FOLDER}" "large" "${LARGE_FOLDER}" "${anc}"
	# The fixed order over the job ids: first band of the restoration, the
	# successor of the deletion, the successor of the restoration, then both
	# chains until no subtree job with this ancestor is left.
	ids=$(subtree_jobs "${anc}" content)
	if [ -n "${ids}" ]; then
		run_job "$(printf '%s\n' "${ids}" | head -n 1)" "large"
	fi
	ids=$(subtree_jobs "${anc}" delete)
	if [ -n "${ids}" ]; then
		run_job "$(printf '%s\n' "${ids}" | head -n 1)" "large"
	fi
	ids=$(subtree_jobs "${anc}" content)
	if [ -n "${ids}" ]; then
		run_job "$(printf '%s\n' "${ids}" | head -n 1)" "large"
	fi
	run_chain "${anc}" delete "large"
	run_chain "${anc}" content "large"
	mark=$(log_mark)
	backend_start quiet
	# The deadline follows the remaining rows, five seconds per row on top.
	open=$(ncsql "SELECT COUNT(*) FROM oc_findling_queue WHERE file_id IN (${csv});")
	deadline=$(($(date +%s) + DRAIN_TIMEOUT + 5 * open))
	while :; do
		open=$(ncsql "SELECT COUNT(*) FROM oc_findling_queue WHERE file_id IN (${csv});")
		if [ "${open}" = "0" ] && [ "$(claimed_since "${mark}")" != "0" ]; then
			break
		fi
		[ "$(date +%s)" -lt "${deadline}" ] || fail "large: ${open} row(s) left at the deadline"
		sleep 10
	done
	sleep 10
	after=$(large_indexed_count)
	# Four sampled searches next to the count: the 1st, 250th, 251st and 260th
	# file in file id order. A sample that contradicts the count is unclear.
	want=0
	[ "${after}" != "${LARGE_COUNT}" ] || want=1
	for n in 1 "${LARGE_BAND}" "$((LARGE_BAND + 1))" "${LARGE_COUNT}"; do
		marker=$(awk -F '\t' -v n="${n}" '$1 == n { print $3 }' "${STATE_DIR}/large.tsv")
		count=$(hits "${MEMBERS[0]}" "${marker}")
		log "large: sample ${n}: ${count} hit(s)"
		if { [ "${after}" = "${LARGE_COUNT}" ] || [ "${after}" = "0" ]; } && [ "${count}" != "${want}" ]; then
			after=unclear
		fi
	done
	walked=$(log_since "${round_mark}" | grep -c 'reconcile round walked' || true)
	[ "${walked}" = "0" ] || fail "large: the reconcile ran ${walked} time(s) in between, the round proves nothing"
	touch "${VERDICTS}"
	awk -F '\t' '$1 != "large"' "${VERDICTS}" > "${VERDICTS}.new" && mv "${VERDICTS}.new" "${VERDICTS}"
	printf 'large\thome-large\t%s\t%s\t%s\t-\t-\t-\t-\t-\n' "${before}" "${LARGE_COUNT}" "${after}" >> "${VERDICTS}"
	log "large: ${before} of ${LARGE_COUNT} before, ${after} at the end"
}

# -- round outsider ----------------------------------------------------------------

outsider_field() {  # $1 row, $2 column
	awk -F '\t' -v r="$1" -v column="$2" '$1 == r { print $column }' "${STATE_DIR}/outsider.tsv"
}

round_outsider() {
	PHASE_CODE=9
	need outsider.tsv setup
	local fid marker path own probe member walked round_mark
	round_mark=$(log_mark)
	fid=$(outsider_field probe 2)
	marker=$(outsider_field probe 3)
	path=$(outsider_field probe 4)
	# Deleted and restored with an emptied queue, so this round measures the
	# right and never the swallowed restore.
	[ "$(rows_of "${fid}")" = "0 none" ] || fail "outsider: the probe file still has a queue row"
	dav "${MEMBERS[0]}" -X DELETE -o /dev/null "${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/${path}" \
		|| fail "outsider: the delete failed"
	local deadline state deleted
	deadline=$(($(date +%s) + DRAIN_TIMEOUT))
	while :; do
		read -r state deleted <<< "$(diag "${fid}")"
		if [ "${deleted}" != "0" ] && [ "$(rows_of "${fid}")" = "0 none" ]; then
			break
		fi
		[ "$(date +%s)" -lt "${deadline}" ] || fail "outsider: the delete was not worked off within ${DRAIN_TIMEOUT} s"
		sleep 5
	done
	trash_restore_item "rp-outsider\.txt" "outsider" "${path}" "${fid}"
	wait_user_found "${MEMBERS[0]}" "${fid}" "${marker}" "outsider: the restored probe file for the member"
	# The own file FIRST: without its hit the zero below proves nothing (D-07).
	own=$(hits "${OUTSIDER}" "$(outsider_field own 3)")
	probe=$(hits "${OUTSIDER}" "${marker}")
	member=$(hits "${MEMBERS[0]}" "${marker}")
	walked=$(log_since "${round_mark}" | grep -c 'reconcile round walked' || true)
	[ "${walked}" = "0" ] || fail "outsider: the reconcile ran ${walked} time(s) in between, the round proves nothing"
	touch "${VERDICTS}"
	awk -F '\t' '$1 != "outsider"' "${VERDICTS}" > "${VERDICTS}.new" && mv "${VERDICTS}.new" "${VERDICTS}"
	printf 'outsider\toutsider\t%s\t%s\t%s\t-\t-\t-\t-\t-\n' "${probe}" "${own}" "${member}" >> "${VERDICTS}"
	log "outsider: ${probe} hit(s) without the right, ${own} on the own file, ${member} for the member"
}

# -- round counts ------------------------------------------------------------------

counts_field() {  # $1 row, $2 column
	awk -F '\t' -v r="$1" -v column="$2" '$1 == r { print $column }' "${STATE_DIR}/counts.tsv"
}

wait_row_gone_and_claimed() {  # $1 file id, $2 mark, $3 label
	local deadline=$(($(date +%s) + DRAIN_TIMEOUT))
	while :; do
		if [ "$(rows_of "$1")" = "0 none" ] && [ "$(claimed_since "$2")" != "0" ]; then
			return 0
		fi
		[ "$(date +%s)" -lt "${deadline}" ] || fail "$3: the row was not worked off within ${DRAIN_TIMEOUT} s"
		sleep 5
	done
}

round_counts() {
	PHASE_CODE=10
	need counts.tsv setup
	local fid child_fid anc rows jobs before after delta control mark deadline state deleted file walked round_mark
	round_mark=$(log_mark)
	fid=$(counts_field file 2)
	child_fid=$(counts_field child 2)
	anc=$(counts_field folder 2)
	# Delete both and let the worker finish, so the queue is EMPTY at the
	# restore and the one row below cannot be a leftover.
	dav "${MEMBERS[0]}" -X DELETE -o /dev/null "${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/rp-counts.txt" \
		|| fail "counts: the delete of the file failed"
	dav "${MEMBERS[0]}" -X DELETE -o /dev/null "${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/rp-counts-dir" \
		|| fail "counts: the delete of the folder failed"
	run_chain "${anc}" delete "counts"
	deadline=$(($(date +%s) + DRAIN_TIMEOUT))
	while :; do
		read -r state deleted <<< "$(diag "${fid}")"
		if [ "${deleted}" != "0" ] && [ "$(rows_of "${fid}")" = "0 none" ] && [ "$(rows_of "${child_fid}")" = "0 none" ]; then
			break
		fi
		[ "$(date +%s)" -lt "${deadline}" ] || fail "counts: the deletes were not worked off within ${DRAIN_TIMEOUT} s"
		sleep 5
	done
	before=$(diag_attempts "${fid}")
	backend_stop
	trash_restore_item "rp-counts\.txt" "counts file" "rp-counts.txt" "${fid}"
	# Counted at once, before any run: a successor would be a second job and a
	# second pass would eat the row (D-03).
	rows=$(ncsql "SELECT COUNT(*) FROM oc_findling_queue WHERE file_id = ${fid};")
	trash_restore_item "rp-counts-dir" "counts folder" "rp-counts-dir" "${anc}"
	jobs=$(subtree_job_count "${anc}" content)
	run_chain "${anc}" content "counts"
	mark=$(log_mark)
	backend_start quiet
	wait_row_gone_and_claimed "${fid}" "${mark}" "counts: the restored file"
	wait_row_gone_and_claimed "${child_fid}" "${mark}" "counts: the restored child"
	sleep 10
	after=$(diag_attempts "${fid}")
	delta=$((after - before))
	# The control: two real writes, each with a worked pass, have to show 2,
	# so the counter is proven able to show more than one.
	before=$(diag_attempts "${fid}")
	file="${STATE_DIR}/upload.txt"
	for n in 1 2; do
		printf 'Restore probe note %s for the trash bin, write %s.\n' "$(counts_field file 3)" "${n}" > "${file}"
		mark=$(log_mark)
		dav "${MEMBERS[0]}" -T "${file}" -o /dev/null "${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/rp-counts.txt"
		wait_row_gone_and_claimed "${fid}" "${mark}" "counts: write ${n}"
	done
	rm -f "${file}"
	sleep 10
	control=$(($(diag_attempts "${fid}") - before))
	walked=$(log_since "${round_mark}" | grep -c 'reconcile round walked' || true)
	[ "${walked}" = "0" ] || fail "counts: the reconcile ran ${walked} time(s) in between, the round proves nothing"
	touch "${VERDICTS}"
	awk -F '\t' '$1 != "counts"' "${VERDICTS}" > "${VERDICTS}.new" && mv "${VERDICTS}.new" "${VERDICTS}"
	printf 'counts\tcounts\t%s\t%s\t%s\t%s\t-\t-\t-\t-\n' "${rows}" "${jobs}" "${delta}" "${control}" >> "${VERDICTS}"
	log "counts: ${rows} row(s), ${jobs} subtree job(s), attempts +${delta}, control +${control}"
}

# -- round trashoff ----------------------------------------------------------------

TRASHBIN_OFF=0

trashbin_back_on() {
	if [ "${TRASHBIN_OFF}" = "1" ]; then
		occ app:enable files_trashbin > /dev/null 2>&1 || true
		TRASHBIN_OFF=0
	fi
}

round_trashoff() {
	PHASE_CODE=11
	local marker fid count lines_before window reg_errors findling_errors errors deadline state deleted mark
	# The control of the search pattern: a line this round writes itself has to
	# be found by the very grep that judges the window below.
	printf 'self check: Error during app service registration\n' > "${STATE_DIR}/trashoff-selfcheck"
	[ "$(grep -c 'Error during app service registration' "${STATE_DIR}/trashoff-selfcheck")" = "1" ] \
		|| fail "trashoff: the grep pattern does not find its own control line"
	lines_before=$(nc_log | wc -l | tr -d '[:space:]')
	occ app:disable files_trashbin > /dev/null
	TRASHBIN_OFF=1
	trap trashbin_back_on EXIT
	marker=$(marker_of "trashoff" 1)
	printf 'Restore probe note %s without a trash bin.\n' "${marker}" > "${STATE_DIR}/upload.txt"
	dav "${MEMBERS[0]}" -T "${STATE_DIR}/upload.txt" -o /dev/null \
		"${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/rp-trashoff.txt" \
		|| fail "trashoff: the upload failed with files_trashbin off"
	rm -f "${STATE_DIR}/upload.txt"
	fid=$(fileid_of "${MEMBERS[0]}" "rp-trashoff.txt")
	wait_user_found "${MEMBERS[0]}" "${fid}" "${marker}" "trashoff: the fresh upload"
	mark=$(log_mark)
	dav "${MEMBERS[0]}" -X DELETE -o /dev/null "${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/rp-trashoff.txt" \
		|| fail "trashoff: the delete failed with files_trashbin off"
	deadline=$(($(date +%s) + DRAIN_TIMEOUT))
	while :; do
		read -r state deleted <<< "$(diag "${fid}")"
		count=$(hits "${MEMBERS[0]}" "${marker}")
		if [ "${deleted}" != "0" ] && [ "${count}" = "0" ]; then
			break
		fi
		[ "$(date +%s)" -lt "${deadline}" ] || fail "trashoff: still ${count} hit(s) and tombstone ${deleted} at the deadline"
		sleep 5
	done
	[ -n "$(app_version findling)" ] || fail "trashoff: findling is not enabled any more"
	trashbin_back_on
	trap - EXIT
	window=$(nc_log | tail -n "+$((lines_before + 1))")
	reg_errors=$(printf '%s' "${window}" | grep -c 'Error during app service registration' || true)
	findling_errors=$(printf '%s' "${window}" | grep '"app":"findling"' | grep -Ec '"level":[34]' || true)
	errors=$((reg_errors + findling_errors))
	touch "${VERDICTS}"
	awk -F '\t' '$1 != "trashoff"' "${VERDICTS}" > "${VERDICTS}.new" && mv "${VERDICTS}.new" "${VERDICTS}"
	printf 'trashoff\ttrashoff\tok\t%s\t-\t-\t-\t-\t-\t-\n' "${errors}" >> "${VERDICTS}"
	log "trashoff: upload, search and delete ok, ${errors} error line(s) in the window"
}

# -- round fallback ----------------------------------------------------------------

waiting_lost_cells() {  # the cells the waiting round measured as lost
	awk -F '\t' '$1 == "waiting" && $9 == "lost" { print $2 }' "${VERDICTS}" 2> /dev/null || true
}

round_fallback() {
	PHASE_CODE=12
	local cell lost mark deadline
	[ -s "${VERDICTS}" ] || fail "fallback: there is no verdicts.tsv, run the waiting round first"
	for cell in ${CELLS}; do
		[ -n "$(awk -F '\t' -v c="${cell}" '$1 == "waiting" && $2 == c' "${VERDICTS}")" ] \
			|| fail "fallback: the waiting round has no line for ${cell}, run it first"
	done
	touch "${VERDICTS}"
	awk -F '\t' '$1 != "fallback"' "${VERDICTS}" > "${VERDICTS}.new" && mv "${VERDICTS}.new" "${VERDICTS}"
	lost=$(waiting_lost_cells)
	if [ -z "${lost}" ]; then
		printf 'fallback\tnothing-lost\t-\t-\t-\t-\t-\t-\t-\t-\n' >> "${VERDICTS}"
		log "fallback: nothing lost in the waiting round, no reconcile needed"
		return 0
	fi
	# One reconcile, made due the way phase_realchange of the heavy track does:
	# stamps aged while no backend runs, then a start with the reconcile on.
	backend_stop
	age_stamps
	mark=$(log_mark)
	backend_start reconcile
	deadline=$(($(date +%s) + ROUND_TIMEOUT))
	while :; do
		if [ "$(log_since "${mark}" | grep -c 'reconcile round walked' || true)" != "0" ]; then
			break
		fi
		[ "$(date +%s)" -lt "${deadline}" ] || fail "fallback: no 'reconcile round walked' within ${ROUND_TIMEOUT} s"
		sleep 5
	done
	drain ""
	# Quiet again at once: no later round or judgement may meet a reconcile.
	backend_restart quiet
	sleep 10
	for cell in ${lost}; do
		judge_cell waiting "${cell}" 0
		printf 'fallback\t%s\t%s\t-\t-\t-\t-\t-\t-\t-\n' "${cell}" "${J_VERDICT}" >> "${VERDICTS}"
		log "fallback: ${cell} ${J_VERDICT} after the reconcile, ${J_LINE}"
	done
}

# -- round verdict ---------------------------------------------------------------------

expected() {  # $1 round (base, waiting or reverse), $2 cell; the table of the plan
	if [ "$1" = "reverse" ]; then
		printf 'lost'
		return
	fi
	if [ "$1" = "base" ]; then
		case "$2" in
			home-file | home-folder-rows | home-folder-job) printf 'found' ;;
			*) if [ "${GF_STATE}" = "event" ]; then printf 'found'; else printf 'lost'; fi ;;
		esac
		return
	fi
	# waiting: 1.7.2 always loses; the candidate heals wherever a signal or the
	# discarded job reaches, and only there.
	if [ "${RESTORE_EXPECT}" = "swallowed" ]; then
		printf 'lost'
		return
	fi
	if [ "${GF_STATE}" = "event" ]; then
		printf 'found'
		return
	fi
	case "$2" in
		home-file | home-folder-rows | home-folder-job | team-folder-job) printf 'found' ;;
		*) printf 'lost' ;;
	esac
}

job_cell_expected_rows() {  # $1 cell; "<rows> <kind>" after the first run of the old delete job
	if [ "${RESTORE_EXPECT}" = "fixed" ]; then
		if [ "$1" = "team-folder-job" ] && [ "${GF_STATE}" = "release" ]; then
			printf '0 none'
		else
			printf '3 content'
		fi
	else
		printf '3 delete'
	fi
}

round_verdict() {
	PHASE_CODE=1
	local round cell want got lines deviations=0 before after rows deleted restored tomb first second a b c d expected_rows expected_kind line found_cells
	[ -s "${VERDICTS}" ] || log "verdict: there is no verdicts.tsv, or it is empty"

	verdict_line() {  # $1 round, $2 cell; the single line, or empty/ambiguous
		lines=$(awk -F '\t' -v r="$1" -v c="$2" '$1 == r && $2 == c' "${VERDICTS}" 2> /dev/null || true)
	}

	deviation() {  # $1 round, $2 cell, $3 expected, $4 measured
		log "deviation: $1 $2 expected=$3 measured=$4"
		deviations=$((deviations + 1))
	}

	for round in base waiting; do
		for cell in ${CELLS}; do
			want=$(expected "${round}" "${cell}")
			verdict_line "${round}" "${cell}"
			if [ -z "${lines}" ]; then
				got=missing
			elif [ "$(printf '%s\n' "${lines}" | wc -l | tr -d '[:space:]')" != "1" ]; then
				got=ambiguous
			else
				IFS=$'\t' read -r _ _ before after rows deleted restored tomb first second <<< "${lines}"
				got="${first}"
				[ "${first}" = "${second}" ] || got="${first},${second}"
				case "${got}" in found | lost) ;; *) [ "${got}" = "${want}" ] && got="not-a-judgement:${got}" ;; esac
				# Lost for the reason the table names, or it is another defect:
				# in waiting the row stays a delete job, in base no row came.
				if [ "${got}" = "lost" ] && [ "${want}" = "lost" ]; then
					case "${cell}" in
						*-file)
							if [ "${round}" = "waiting" ] && [ "${before} ${after} ${rows}" != "delete delete 1" ]; then
								got="lost,kind=${before}/${after},rows=${rows}"
							elif [ "${round}" = "base" ] && [ "${rows}" != "0" ]; then
								got="lost,rows=${rows}"
							fi
							;;
					esac
				fi
				# A tombstone older than the restore is the tombstone of the
				# delete, not the proof of a swallowed restore (D-11).
				if [ "${round}" = "waiting" ] && [ "${first}" = "lost" ]; then
					case "${tomb}${restored}" in
						*[!0-9]*) got="lost,unreadable-times" ;;
						*) [ "${tomb}" -gt "${restored}" ] || got="lost,stale-tombstone" ;;
					esac
				fi
				# The -job cells carry their reason in rows and kind: the first
				# run of the old delete job either discarded itself or ran.
				if [ "${round}" = "waiting" ] && [ "${got}" = "${want}" ]; then
					case "${cell}" in
						*-folder-job)
							read -r expected_rows expected_kind <<< "$(job_cell_expected_rows "${cell}")"
							if [ "${rows}" != "${expected_rows}" ] || { [ "${expected_kind}" != "none" ] && [ "${after}" != "${expected_kind}" ]; }; then
								got="${got},rows=${rows},kind=${after}"
							fi
							;;
					esac
				fi
			fi
			if [ "${got}" = "${want}" ]; then
				log "verdict: ${round} ${cell} ${got}, as expected"
			else
				deviation "${round}" "${cell}" "${want}" "${got}"
			fi
		done
	done

	for cell in $(reverse_cells); do
		want=lost
		verdict_line reverse "${cell}"
		if [ -z "${lines}" ]; then
			got=missing
		else
			IFS=$'\t' read -r _ _ before after rows deleted restored tomb first second <<< "${lines}"
			got="${first}"
			[ "${first}" = "${second}" ] || got="${first},${second}"
			if [ "${first}" = "lost" ]; then
				case "${tomb}${restored}" in
					*[!0-9]*) got="lost,unreadable-times" ;;
					*) [ "${tomb}" -gt "${restored}" ] || got="lost,stale-tombstone" ;;
				esac
			fi
		fi
		if [ "${got}" = "${want}" ]; then
			log "verdict: reverse ${cell} ${got}, as expected"
		else
			deviation reverse "${cell}" "${want}" "${got}"
		fi
	done

	# large: the positive control of 260 indexed before, and at the end all of
	# them or none of them; anything in between is unclear and fails.
	want="${LARGE_COUNT}"
	[ "${RESTORE_EXPECT}" = "fixed" ] || want=0
	verdict_line large home-large
	if [ -z "${lines}" ]; then
		deviation large home-large "${LARGE_COUNT}/${LARGE_COUNT}->${want}" missing
	else
		IFS=$'\t' read -r _ _ a b c _ <<< "${lines}"
		if [ "${a}" != "${LARGE_COUNT}" ] || [ "${b}" != "${LARGE_COUNT}" ] || [ "${c}" != "${want}" ]; then
			deviation large home-large "${LARGE_COUNT}/${LARGE_COUNT}->${want}" "${a}/${b}->${c}"
		else
			log "verdict: large home-large ${a}/${b}->${c}, as expected"
		fi
	fi

	# outsider: no hit without the right, and both positive controls (D-07).
	verdict_line outsider outsider
	if [ -z "${lines}" ]; then
		deviation outsider outsider "0/1/1" missing
	else
		IFS=$'\t' read -r _ _ a b c _ <<< "${lines}"
		if [ "${a}" != "0" ] || [ "${b}" != "1" ] || [ "${c}" != "1" ]; then
			deviation outsider outsider "0/1/1" "${a}/${b}/${c}"
		else
			log "verdict: outsider outsider 0/1/1, as expected"
		fi
	fi

	# counts: one row, one job, one attempt; the control shows two (D-03).
	verdict_line counts counts
	if [ -z "${lines}" ]; then
		deviation counts counts "1/1/+1/+2" missing
	else
		IFS=$'\t' read -r _ _ a b c d _ <<< "${lines}"
		if [ "${a}" != "1" ] || [ "${b}" != "1" ] || [ "${c}" != "1" ] || [ "${d}" != "2" ]; then
			deviation counts counts "1/1/+1/+2" "${a}/${b}/+${c}/+${d}"
		else
			log "verdict: counts counts 1/1/+1/+2, as expected"
		fi
	fi

	# trashoff: the flow worked and the window carries no error line.
	verdict_line trashoff trashoff
	if [ -z "${lines}" ]; then
		deviation trashoff trashoff "ok/0" missing
	else
		IFS=$'\t' read -r _ _ a b _ <<< "${lines}"
		if [ "${a}" != "ok" ] || [ "${b}" != "0" ]; then
			deviation trashoff trashoff "ok/0" "${a}/${b}"
		else
			log "verdict: trashoff trashoff ok/0, as expected"
		fi
	fi

	# fallback: exactly the cells the table calls lost in waiting, each found
	# after one reconcile; none lost means exactly the nothing-lost line.
	found_cells=""
	for cell in ${CELLS}; do
		[ "$(expected waiting "${cell}")" = "lost" ] && found_cells+="${cell} "
	done
	for cell in ${found_cells}; do
		verdict_line fallback "${cell}"
		if [ -z "${lines}" ]; then
			deviation fallback "${cell}" found missing
		else
			IFS=$'\t' read -r _ _ a _ <<< "${lines}"
			if [ "${a}" != "found" ]; then
				deviation fallback "${cell}" found "${a}"
			else
				log "verdict: fallback ${cell} found, as expected"
			fi
		fi
	done
	while IFS=$'\t' read -r _ cell _; do
		[ -n "${cell}" ] || continue
		if [ "${cell}" = "nothing-lost" ]; then
			if [ -n "${found_cells}" ]; then
				deviation fallback nothing-lost "lines for: ${found_cells% }" "nothing-lost"
			else
				log "verdict: fallback nothing-lost, as expected"
			fi
			continue
		fi
		case " ${found_cells}" in
			*" ${cell} "*) ;;
			*) deviation fallback "${cell}" "no line (the waiting table loses nothing here)" "a healed line" ;;
		esac
	done <<< "$(awk -F '\t' '$1 == "fallback"' "${VERDICTS}" 2> /dev/null || true)"
	if [ -z "${found_cells}" ]; then
		line=$(awk -F '\t' '$1 == "fallback" && $2 == "nothing-lost"' "${VERDICTS}" 2> /dev/null || true)
		[ -n "${line}" ] || deviation fallback nothing-lost "the nothing-lost line" missing
	fi

	[ "${deviations}" = "0" ] || fail "verdict: ${deviations} deviation(s) from RESTORE_EXPECT=${RESTORE_EXPECT} GF_STATE=${GF_STATE}"
}

# -- main ---------------------------------------------------------------------------------

for round in ${ROUNDS}; do
	round_started=$(date +%s)
	log "--- round ${round} (RESTORE_EXPECT=${RESTORE_EXPECT}, GF_STATE=${GF_STATE}) ---"
	"round_${round}"
	log "--- round ${round} took $(($(date +%s) - round_started)) s ---"
done
log "restore probe: rounds '${ROUNDS}' for '${CELLS}' passed with RESTORE_EXPECT=${RESTORE_EXPECT} GF_STATE=${GF_STATE}"
