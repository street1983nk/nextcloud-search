#!/bin/sh
# Collect the raw series of the 24 h team folder soak (MESS-11, plan 47-14).
#
# What it gathers, and nothing else: the memory of the backend container over
# scripts/ops/rss_sampler.sh, the network RX bytes and the io.stat write bytes
# of that container, the size of its state.db, the three backend log line types
# the evaluation reads ("reconcile round walked", "reconcile mount done",
# "pass finished"), the tombstone count over the diagnose route once an hour,
# and the free memory of the host. Counters and ids only: the three log line
# types carry counts and storage or root ids by design (B6), the diagnose
# answers are reduced to one count per hour, and no file path and no file
# content ever reaches an output file.
#
# The thresholds these series are judged against stand in
# docs/measurements/2026-12-dauerlauf-teamfolders/README.md BEFORE the run, and
# scripts/ops/soak_digest.py is the one reader (called as a file, for example
# "uv run python -u scripts/ops/soak_digest.py <output-dir>"). This script only
# writes; a sampler that already judges would make the digest unfalsifiable.
#
# Every single query carries its own timeout: a box measurement that hangs on
# one docker call must lose that sample, not the night (lesson of the box
# measurements, 01.12.2026). A missed sample is a missing line, never a zero.
#
# Usage: teamfolder_soak.sh <backend-container> <output-dir>
#
# Environment:
#   SOAK_RSS_CMD       command prefix that runs rss_sampler.sh where the cgroup
#                      files of the container are readable (required; on a
#                      Docker Desktop host that is a shell inside the VM of the
#                      daemon, on a Linux box it is empty-ish like "sh")
#   SOAK_RSS_SAMPLER   path of rss_sampler.sh as SOAK_RSS_CMD sees it (required)
#   SOAK_FILE_IDS      file with one file id per line, the stock the hourly
#                      tombstone count walks over GET /diagnose (required)
#   EXAPP_URL          base URL of the backend, for GET /diagnose (required)
#   EXAPP_SECRET       secret of the ExApp registration (required)
#   EXAPP_VERSION      version header of the diagnose calls (required)
#   SOAK_STATE_DB      path of state.db inside the container (/data/state.db)
#   SOAK_INTERVAL      seconds between net, io, size and host samples (60)
#   SOAK_RSS_INTERVAL  seconds between memory samples (60)
#   SOAK_TOMB_INTERVAL seconds between tombstone counts (3600)
#   SOAK_DURATION      seconds until the run ends on its own (86400)
#   SOAK_STOP_FILE     a file whose existence ends the run (<output-dir>/stop)
#   SOAK_HOST_MEM_CMD  command that prints the free memory of the host in KiB
#                      (default reads MemAvailable out of /proc/meminfo; a host
#                      without one hands its own reader in)
#   QUERY_TIMEOUT      seconds for one single query (30)
#
# Output files under <output-dir>:
#   rss-backend.csv    the sampler series (findling-rss prefix)
#   net-io.csv         epoch,rx_bytes,io_wbytes,state_db_bytes
#   hostmem.csv        epoch,free_kib
#   tombstones.csv     epoch,count
#   log-lines.txt      the three line types, each behind its docker timestamp
#   soak.meta          start, end, parameters, sample counts

set -eu

BACKEND="${1:-}"
OUT="${2:-}"
if [ -z "${BACKEND}" ] || [ -z "${OUT}" ]; then
	echo "usage: teamfolder_soak.sh <backend-container> <output-dir>" >&2
	exit 2
fi
: "${SOAK_RSS_CMD:?SOAK_RSS_CMD is required, a command prefix that reaches the cgroup files}"
: "${SOAK_RSS_SAMPLER:?SOAK_RSS_SAMPLER is required, the path of rss_sampler.sh for SOAK_RSS_CMD}"
: "${SOAK_FILE_IDS:?SOAK_FILE_IDS is required, one file id per line}"
: "${EXAPP_URL:?EXAPP_URL is required}"
: "${EXAPP_SECRET:?EXAPP_SECRET is required}"
: "${EXAPP_VERSION:?EXAPP_VERSION is required}"

SOAK_STATE_DB="${SOAK_STATE_DB:-/data/state.db}"
SOAK_INTERVAL="${SOAK_INTERVAL:-60}"
SOAK_RSS_INTERVAL="${SOAK_RSS_INTERVAL:-60}"
SOAK_TOMB_INTERVAL="${SOAK_TOMB_INTERVAL:-3600}"
SOAK_DURATION="${SOAK_DURATION:-86400}"
SOAK_STOP_FILE="${SOAK_STOP_FILE:-${OUT}/stop}"
QUERY_TIMEOUT="${QUERY_TIMEOUT:-30}"

for tool in docker curl jq awk date base64 timeout; do
	if ! command -v "${tool}" >/dev/null 2>&1; then
		echo "teamfolder_soak: ${tool} is required and not on the path" >&2
		exit 1
	fi
done
[ -s "${SOAK_FILE_IDS}" ] || {
	echo "teamfolder_soak: ${SOAK_FILE_IDS} is empty, so the tombstone count would count nothing" >&2
	exit 1
}
mkdir -p "${OUT}"

NET_IO_CSV="${OUT}/net-io.csv"
HOSTMEM_CSV="${OUT}/hostmem.csv"
TOMBS_CSV="${OUT}/tombstones.csv"
LOG_LINES="${OUT}/log-lines.txt"
RSS_CSV="${OUT}/rss-backend.csv"
META="${OUT}/soak.meta"

# One probe before anything starts: a container name that does not resolve
# would otherwise produce a night of empty samples instead of an error now.
timeout "${QUERY_TIMEOUT}" docker inspect -f '{{.Id}}' "${BACKEND}" >/dev/null || {
	echo "teamfolder_soak: docker does not know a container called '${BACKEND}'" >&2
	exit 1
}

host_free_kib() {
	if [ -n "${SOAK_HOST_MEM_CMD:-}" ]; then
		# shellcheck disable=SC2086
		timeout "${QUERY_TIMEOUT}" ${SOAK_HOST_MEM_CMD} 2>/dev/null | tr -d '\r[:space:]' || true
	else
		awk '/^MemAvailable:/ { print $2 }' /proc/meminfo 2>/dev/null || true
	fi
}

# RX bytes of the first non loopback interface of the container, read inside
# its network namespace. Counters only; the interface name stays in the file
# header of /proc and never reaches the csv.
net_rx() {
	timeout "${QUERY_TIMEOUT}" docker exec "${BACKEND}" cat /proc/net/dev 2>/dev/null \
		| awk -F '[: ]+' '$2 ~ /^eth|^ens|^enp/ { print $3; exit }' || true
}

# Sum of the wbytes fields of the io.stat of the container cgroup, read from
# inside the container (cgroup v2 shows a namespaced view at /sys/fs/cgroup).
io_wbytes() {
	timeout "${QUERY_TIMEOUT}" docker exec "${BACKEND}" cat /sys/fs/cgroup/io.stat 2>/dev/null \
		| awk '{ for (i = 2; i <= NF; i++) if ($i ~ /^wbytes=/) { sub(/^wbytes=/, "", $i); s += $i } } END { print s + 0 }' || true
}

state_db_bytes() {
	timeout "${QUERY_TIMEOUT}" docker exec "${BACKEND}" stat -c %s "${SOAK_STATE_DB}" 2>/dev/null | tr -d '\r[:space:]' || true
}

# The tombstone count over the diagnose route, the same route the driver of
# PRUEF-07 reads: one GET per file id, counted when deletedAt is not 0. Only
# the count is written.
tombstone_count() {
	auth=$(printf 'admin:%s' "${EXAPP_SECRET}" | base64 | tr -d '\r\n')
	count=0
	while read -r fid; do
		case "${fid}" in
			'' | *[!0-9]*) continue ;;
		esac
		deleted=$(timeout "${QUERY_TIMEOUT}" curl -sS \
			-H 'AA-VERSION: 2.2.0' \
			-H 'EX-APP-ID: findling_backend' \
			-H "EX-APP-VERSION: ${EXAPP_VERSION}" \
			-H "AUTHORIZATION-APP-API: ${auth}" \
			"${EXAPP_URL}/diagnose?fileId=${fid}" 2>/dev/null \
			| jq -r '.deletedAt // 0' 2>/dev/null || printf '0')
		case "${deleted}" in
			'' | 0 | null) ;;
			*) count=$((count + 1)) ;;
		esac
	done <"${SOAK_FILE_IDS}"
	printf '%s' "${count}"
}

# The three log line types, strictly after the last timestamp already written.
# docker timestamps are fixed width RFC 3339 with nanoseconds, so a string
# comparison orders them, and the awk below never lets a line through twice.
LAST_TS=""
poll_log() {
	since_arg=""
	[ -n "${LAST_TS}" ] && since_arg="--since=${LAST_TS}"
	# shellcheck disable=SC2086
	fresh=$(timeout "${QUERY_TIMEOUT}" docker logs --timestamps ${since_arg} "${BACKEND}" 2>&1 \
		| grep -E 'reconcile round walked|reconcile mount done|pass finished' \
		| awk -v last="${LAST_TS}" '$1 > last' || true)
	if [ -n "${fresh}" ]; then
		printf '%s\n' "${fresh}" >>"${LOG_LINES}"
		LAST_TS=$(printf '%s\n' "${fresh}" | awk 'END { print $1 }')
	fi
}

START_EPOCH=$(date +%s)
{
	printf 'start=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
	printf 'backend=%s\n' "${BACKEND}"
	printf 'interval=%s rss_interval=%s tomb_interval=%s duration=%s\n' \
		"${SOAK_INTERVAL}" "${SOAK_RSS_INTERVAL}" "${SOAK_TOMB_INTERVAL}" "${SOAK_DURATION}"
} >"${META}"

# The memory sampler runs where the cgroup files live and writes straight into
# the measurement directory. It is the one background job of this script.
# shellcheck disable=SC2086
${SOAK_RSS_CMD} "${SOAK_RSS_SAMPLER}" "${BACKEND}" "${SOAK_RSS_INTERVAL}" "${RSS_CSV}" &
RSS_PID=$!

finish() {
	trap - INT TERM
	kill -TERM "${RSS_PID}" 2>/dev/null || true
	wait "${RSS_PID}" 2>/dev/null || true
	poll_log || true
	{
		printf 'end=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
		printf 'samples_net_io=%s samples_tombstones=%s\n' \
			"$(grep -c ',' "${NET_IO_CSV}" 2>/dev/null || printf 0)" \
			"$(grep -c ',' "${TOMBS_CSV}" 2>/dev/null || printf 0)"
	} >>"${META}"
	exit 0
}
trap finish INT TERM

printf 'epoch,rx_bytes,io_wbytes,state_db_bytes\n' >"${NET_IO_CSV}"
printf 'epoch,free_kib\n' >"${HOSTMEM_CSV}"
printf 'epoch,count\n' >"${TOMBS_CSV}"
: >"${LOG_LINES}"

NEXT_TOMB=0
while :; do
	now=$(date +%s)
	if [ -f "${SOAK_STOP_FILE}" ] || [ $((now - START_EPOCH)) -ge "${SOAK_DURATION}" ]; then
		break
	fi
	rx=$(net_rx)
	wb=$(io_wbytes)
	db=$(state_db_bytes)
	# A failed query is a missing line, never a zero that looks like a sample.
	if [ -n "${rx}" ] && [ -n "${wb}" ] && [ -n "${db}" ]; then
		printf '%s,%s,%s,%s\n' "${now}" "${rx}" "${wb}" "${db}" >>"${NET_IO_CSV}"
	fi
	free=$(host_free_kib)
	[ -z "${free}" ] || printf '%s,%s\n' "${now}" "${free}" >>"${HOSTMEM_CSV}"
	poll_log
	if [ "${now}" -ge "${NEXT_TOMB}" ]; then
		printf '%s,%s\n' "${now}" "$(tombstone_count)" >>"${TOMBS_CSV}"
		NEXT_TOMB=$((now + SOAK_TOMB_INTERVAL))
	fi
	sleep "${SOAK_INTERVAL}"
done

finish
