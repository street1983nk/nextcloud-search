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
#   ROUNDS          signal setup base waiting verdict
#   CELLS           home-file team-file
#   STATE_DIR       numbers this script keeps (${RUNNER_TEMP}/restore-probe)
#   GF_DIR          groupfolders below the server root (apps/groupfolders)
#   GF_SHELL        command prefix that runs grep in the server root (none)
#   SETTLE_SECONDS  between the two judgements of a cell (130; the poller waits
#                   at most 120 s between two passes)
#   NOW_CMD         prints the unix time of the machine Nextcloud and the
#                   backend run on (date +%s)
# and every hook of scripts/ci/shared_storage_64.sh, whose functions this
# script shares.
#
# Rounds, each with files of its own per cell:
#   signal   exit 4  what groupfolders sends, read off the installed source
#   setup    exit 3  two members, a group, the Team Folder RP1, one file per
#                    round and cell, each indexed and found exactly once
#   base     exit 5  see above
#   waiting  exit 6  see above
#   verdict  exit 1  verdicts.tsv against the table of expectations; names every
#                    deviation before it ends
#
# A judgement is found (indexed, no tombstone, exactly one hit for every member
# who may see the file), lost (tombstone, in the round waiting one younger than
# the restore, and no hit) or unclear, and unclear never passes. It is made
# after the row has left the queue, because until then the search still shows
# the old document, and twice. A round in which the worker took no row at all
# proves nothing, so a cell that expects no row (a Team Folder without the
# event) needs a cell with one in the same round.
#
# ${STATE_DIR}/verdicts.tsv, one line per round and cell: round, cell, kind
# before the restore, kind after it, rows after it, time of the delete, time of
# the restore, deletedAt, first judgement, second judgement.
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

ROUNDS="${ROUNDS:-signal setup base waiting verdict}"
CELLS="${CELLS:-home-file}"
for round in ${ROUNDS}; do
	case "${round}" in
		signal | setup | base | waiting | verdict) ;;
		*) usage "unknown round '${round}', expected signal, setup, base, waiting or verdict" ;;
	esac
done
for cell in ${CELLS}; do
	case "${cell}" in
		home-file | team-file) ;;
		*) usage "unknown cell '${cell}', expected home-file or team-file" ;;
	esac
done

GF_DIR="${GF_DIR:-apps/groupfolders}"
GF_SHELL="${GF_SHELL:-}"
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

# -- small helpers ---------------------------------------------------------------

now() {
	# shellcheck disable=SC2086
	MSYS_NO_PATHCONV=1 ${NOW_CMD} | tr -d '\r[:space:]'
}

probe_file() {  # $1 round, $2 cell, $3 column (3 file id, 4 marker)
	awk -F '\t' -v r="$1" -v c="$2" -v column="$3" '$1 == r && $2 == c { print $column }' "${STATE_DIR}/files.tsv"
}

name_of() {  # $1 round, $2 cell; the file name, unique so the trash bin shows whose it is
	printf 'rp-%s-%s.txt' "$1" "$2"
}

dir_of() {  # $1 cell; where the file of the cell lives, below the files of member a
	case "$1" in
		home-file) printf '' ;;
		team-file) printf '%s/' "${PROBE_FOLDER}" ;;
	esac
}

viewers_of() {  # $1 cell; every member who has to find the file
	case "$1" in
		home-file) printf '%s' "${MEMBERS[0]}" ;;
		team-file) printf '%s %s' "${MEMBERS[0]}" "${MEMBERS[1]}" ;;
	esac
}

rows_of() {  # $1 file id; "<rows> <kind>", the kind "none" without a row
	ncsql "SELECT COUNT(*) || ' ' || COALESCE(MAX(kind), 'none') FROM oc_findling_queue WHERE file_id = $1;"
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

trash_delete() {  # $1 round, $2 cell
	dav "${MEMBERS[0]}" -X DELETE -o /dev/null \
		"${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/$(dir_of "$2")$(name_of "$1" "$2")" \
		|| fail "$1 $2: the delete failed"
}

trash_restore() {  # $1 round, $2 cell; the way of the web interface, PROPFIND and MOVE
	local listing item code name
	name=$(name_of "$1" "$2")
	listing=$(dav "${MEMBERS[0]}" -X PROPFIND -H 'Depth: 1' "${NC_URL}/remote.php/dav/trashbin/${MEMBERS[0]}/trash/" | tr -d '\r')
	item=$(printf '%s' "${listing}" | grep -o '<d:href>[^<]*</d:href>' | sed 's|<d:href>\(.*\)</d:href>|\1|' \
		| grep "/${name%.txt}\.txt\.d[0-9]*$" | tail -n 1 || true)
	[ -n "${item}" ] || fail "$1 $2: the file is not in the trash bin"
	code=$(${CURL} -s -o /dev/null -w '%{http_code}' -u "${MEMBERS[0]}:${PASS}" -X MOVE \
		-H "Destination: ${NC_URL}/remote.php/dav/trashbin/${MEMBERS[0]}/restore/${item##*/}" \
		"${NC_URL}${item}")
	case "${code}" in
		201 | 204) ;;
		*) fail "$1 $2: the restore answered HTTP ${code}" ;;
	esac
	[ "$(fileid_of "${MEMBERS[0]}" "$(dir_of "$2")${name}")" = "$(probe_file "$1" "$2" 3)" ] \
		|| fail "$1 $2: the file is not back at its place with the same file id"
}

claimed_since() {  # $1 mark; the passes that took at least one row
	log_since "$1" | grep -c 'pass finished, claimed=[1-9]' || true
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

round_setup() {
	PHASE_CODE=3
	local user id file key done_word deadline value round cell marker fid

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
	occ groupfolders:list --output=json > "${STATE_DIR}/groupfolders.json"
	id=$(jq -r --arg m "${PROBE_FOLDER}" "${FOLDER_ID_JQ}" "${STATE_DIR}/groupfolders.json" 2> /dev/null | tr -d '\r' || true)
	[ -n "${id}" ] || id=$(occ groupfolders:create "${PROBE_FOLDER}" | tr -d '\r[:space:]')
	case "${id}" in
		'' | *[!0-9]*) fail "setup: groupfolders:create answered no folder id" ;;
	esac
	occ groupfolders:group "${id}" "${GROUP}" read write share delete > /dev/null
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
	for round in base waiting; do
		for cell in ${CELLS}; do
			marker=$(marker_of "${round}-${cell}" 1)
			printf 'Restore probe note %s for the trash bin.\n' "${marker}" > "${file}"
			dav "${MEMBERS[0]}" -T "${file}" -o /dev/null \
				"${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/$(dir_of "${cell}")$(name_of "${round}" "${cell}")"
			fid=$(fileid_of "${MEMBERS[0]}" "$(dir_of "${cell}")$(name_of "${round}" "${cell}")")
			case "${fid}" in
				'' | *[!0-9]*) fail "setup: ${round} ${cell}: the upload reported no file id" ;;
			esac
			printf '%s\t%s\t%s\t%s\n' "${round}" "${cell}" "${fid}" "${marker}" >> "${STATE_DIR}/files.tsv"
		done
	done
	rm -f "${file}"
	# The positive control before any no counts: every file is found first.
	deadline=$(($(date +%s) + INDEX_TIMEOUT))
	for round in base waiting; do
		for cell in ${CELLS}; do
			while :; do
				judge "${cell}" "$(probe_file "${round}" "${cell}" 3)" "$(probe_file "${round}" "${cell}" 4)" 0
				[ "${J_VERDICT}" != "found" ] || break
				[ "$(date +%s)" -lt "${deadline}" ] || fail "setup: ${round} ${cell} not found within ${INDEX_TIMEOUT} s, ${J_LINE}"
				sleep 10
			done
			log "setup: ${round} ${cell}: ${J_LINE}"
		done
	done
	drain ""
	log "setup: $(wc -l < "${STATE_DIR}/files.tsv" | tr -d '[:space:]') files, each indexed and found"
}

# -- rounds base and waiting -------------------------------------------------------------

declare -A START KIND_BEFORE KIND_AFTER ROWS_AFTER DELETED RESTORED DONE FIRST SECOND TOMB

begin_round() {  # $1 round; every cell has to start from a file that is found
	need files.tsv setup
	local cell
	touch "${VERDICTS}"
	awk -F '\t' -v r="$1" '$1 != r' "${VERDICTS}" > "${VERDICTS}.new"
	mv "${VERDICTS}.new" "${VERDICTS}"
	for cell in ${CELLS}; do
		[ -n "$(probe_file "$1" "${cell}" 3)" ] || fail "$1 ${cell}: no file, run the round setup with this cell first"
		judge "${cell}" "$(probe_file "$1" "${cell}" 3)" "$(probe_file "$1" "${cell}" 4)" 0
		START[${cell}]="${J_VERDICT}"
		log "$1 ${cell}: start ${J_VERDICT}, ${J_LINE}"
	done
	ROUND_MARK=$(log_mark)
}

restore_cell() {  # $1 round, $2 cell; the row before and after the restore, and its time
	local fid answer
	fid=$(probe_file "$1" "$2" 3)
	answer=$(rows_of "${fid}")
	KIND_BEFORE[$2]="${answer#* }"
	trash_restore "$1" "$2"
	answer=$(rows_of "${fid}")
	RESTORED[$2]=$(now)
	ROWS_AFTER[$2]="${answer%% *}"
	KIND_AFTER[$2]="${answer#* }"
	log "$1 $2: restored at ${RESTORED[$2]}, row before ${KIND_BEFORE[$2]}, after ${KIND_AFTER[$2]}, rows ${ROWS_AFTER[$2]}"
}

# Until no row of any cell is left and the poller had its chance: a pass that
# took rows since the mark, and for a cell without a row the time in which the
# poller asks at least once.
await_rows() {  # $1 round, $2 mark
	local cell fid deadline open claimed quiet
	deadline=$(($(date +%s) + DRAIN_TIMEOUT))
	while :; do
		open=0
		quiet=1
		for cell in ${CELLS}; do
			fid=$(probe_file "$1" "${cell}" 3)
			DONE[${cell}]=0
			if [ "$(rows_of "${fid}")" != "0 none" ]; then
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
				for cell in ${CELLS}; do DONE[${cell}]=0; done
			fi
			break
		fi
		sleep 5
	done
	# The commit of the pass becomes visible to the search with the next reload.
	sleep 10
}

judge_cells() {  # $1 round, $2 first or second
	local cell limit
	for cell in ${CELLS}; do
		limit=0
		[ "$1" != "waiting" ] || limit="${RESTORED[${cell}]}"
		judge "${cell}" "$(probe_file "$1" "${cell}" 3)" "$(probe_file "$1" "${cell}" 4)" "${limit}"
		if [ "${START[${cell}]}" != "found" ] || [ "${DONE[${cell}]}" != "1" ]; then
			J_VERDICT=unclear
		fi
		if [ "$1" = "waiting" ] && [ "${KIND_BEFORE[${cell}]}" != "delete" ]; then
			J_VERDICT=unclear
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

end_round() {  # $1 round, $2 log mark of the restore
	local cell walked
	await_rows "$1" "$2"
	judge_cells "$1" first
	sleep "${SETTLE_SECONDS}"
	judge_cells "$1" second
	log_since "$2" | grep 'pass finished' > "${STATE_DIR}/$1.passes" || true
	walked=$(log_since "${ROUND_MARK}" | grep -c 'reconcile round walked' || true)
	[ "${walked}" = "0" ] || fail "$1: the reconcile ran ${walked} time(s) in between, the round proves nothing"
	for cell in ${CELLS}; do
		printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$1" "${cell}" \
			"${KIND_BEFORE[${cell}]}" "${KIND_AFTER[${cell}]}" "${ROWS_AFTER[${cell}]}" \
			"${DELETED[${cell}]}" "${RESTORED[${cell}]}" "${TOMB[${cell}]}" \
			"${FIRST[${cell}]}" "${SECOND[${cell}]}" >> "${VERDICTS}"
	done
}

round_base() {
	PHASE_CODE=5
	local cell deadline mark
	begin_round base
	for cell in ${CELLS}; do
		trash_delete base "${cell}"
		DELETED[${cell}]=$(now)
	done
	# The queue is emptied by the worker itself: no row, a tombstone, no hit.
	deadline=$(($(date +%s) + DRAIN_TIMEOUT))
	for cell in ${CELLS}; do
		while :; do
			judge "${cell}" "$(probe_file base "${cell}" 3)" "$(probe_file base "${cell}" 4)" 0
			if [ "${J_VERDICT}" = "lost" ] && [ "$(rows_of "$(probe_file base "${cell}" 3)")" = "0 none" ]; then
				break
			fi
			[ "$(date +%s)" -lt "${deadline}" ] || fail "base ${cell}: the delete was not worked off within ${DRAIN_TIMEOUT} s, ${J_LINE}"
			sleep 5
		done
		log "base ${cell}: deleted at ${DELETED[${cell}]}, worked off, ${J_LINE}"
	done
	mark=$(log_mark)
	for cell in ${CELLS}; do
		restore_cell base "${cell}"
	done
	end_round base "${mark}"
}

round_waiting() {
	PHASE_CODE=6
	local cell mark
	begin_round waiting
	backend_stop
	for cell in ${CELLS}; do
		trash_delete waiting "${cell}"
		DELETED[${cell}]=$(now)
		log "waiting ${cell}: deleted at ${DELETED[${cell}]}, backend stopped"
	done
	for cell in ${CELLS}; do
		restore_cell waiting "${cell}"
	done
	mark=$(log_mark)
	backend_start quiet
	end_round waiting "${mark}"
}

# -- round verdict ---------------------------------------------------------------------

expected() {  # $1 round, $2 cell; found or lost, the table of 48-01-PLAN.md
	case "$1 $2 ${RESTORE_EXPECT} ${GF_STATE}" in
		'base home-file '*) printf 'found' ;;
		'waiting home-file swallowed '*) printf 'lost' ;;
		'waiting home-file fixed '*) printf 'found' ;;
		'base team-file '*' event') printf 'found' ;;
		'base team-file '*' release') printf 'lost' ;;
		'waiting team-file swallowed '*) printf 'lost' ;;
		'waiting team-file fixed event') printf 'found' ;;
		'waiting team-file fixed release') printf 'lost' ;;
		*) printf 'undefined' ;;
	esac
}

round_verdict() {
	PHASE_CODE=1
	local round cell want got lines deviations=0 before after rows first second
	[ -s "${VERDICTS}" ] || log "verdict: there is no verdicts.tsv, or it is empty"
	for round in base waiting; do
		for cell in ${CELLS}; do
			want=$(expected "${round}" "${cell}")
			lines=$(awk -F '\t' -v r="${round}" -v c="${cell}" '$1 == r && $2 == c' "${VERDICTS}" 2> /dev/null || true)
			if [ -z "${lines}" ]; then
				got=missing
			elif [ "$(printf '%s\n' "${lines}" | wc -l | tr -d '[:space:]')" != "1" ]; then
				got=ambiguous
			else
				IFS=$'\t' read -r _ _ before after rows _ _ _ first second <<< "${lines}"
				got="${first}"
				[ "${first}" = "${second}" ] || got="${first},${second}"
				# Lost for the reason the table names, or it is another defect:
				# in waiting the row stays a delete job, in base no row came.
				if [ "${got}" = "lost" ] && [ "${want}" = "lost" ]; then
					if [ "${round}" = "waiting" ] && [ "${before} ${after} ${rows}" != "delete delete 1" ]; then
						got="lost,kind=${before}/${after},rows=${rows}"
					elif [ "${round}" = "base" ] && [ "${rows}" != "0" ]; then
						got="lost,rows=${rows}"
					fi
				fi
			fi
			if [ "${got}" = "${want}" ]; then
				log "verdict: ${round} ${cell} ${got}, as expected"
			else
				log "deviation: ${round} ${cell} expected=${want} measured=${got}"
				deviations=$((deviations + 1))
			fi
		done
	done
	[ "${deviations}" = "0" ] || fail "verdict: ${deviations} deviation(s) from RESTORE_EXPECT=${RESTORE_EXPECT} GF_STATE=${GF_STATE}"
}

# -- main ---------------------------------------------------------------------------------

for round in ${ROUNDS}; do
	log "--- round ${round} (RESTORE_EXPECT=${RESTORE_EXPECT}, GF_STATE=${GF_STATE}) ---"
	"round_${round}"
done
log "restore probe: rounds '${ROUNDS}' for '${CELLS}' passed with RESTORE_EXPECT=${RESTORE_EXPECT} GF_STATE=${GF_STATE}"
