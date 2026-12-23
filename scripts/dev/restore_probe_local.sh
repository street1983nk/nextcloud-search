#!/usr/bin/env bash
# Throwaway topology for scripts/ci/restore_probe.sh (phase 48, PRUEF-08).
#
# A Nextcloud and a findling backend of their own, so the measurement never
# touches an instance another line of work uses. Everything this script makes
# is called findling-p48 or starts with findling-p48-, and "down" removes
# exactly those names and nothing else: no prune, no compose project.
#
#   network    findling-p48
#   containers findling-p48-nextcloud   nextcloud:34.0.3-apache, SQLite, 127.0.0.1:18096
#              findling-p48-backend     BACKEND_IMAGE, 127.0.0.1:18035
#              findling-p48-query       one statement against state.db, removed again
#   volumes    findling-p48-nc, findling-p48-state
#
# Commands:
#   up <findling-ref> <gf-state>   the companion of that git ref, the backend
#                                  image, and groupfolders as published
#                                  (release, 22.0.8: only the old hook) or from
#                                  the pinned commit that also dispatches
#                                  NodeRestoredEvent (event)
#   run                            restore_probe.sh with the hooks of this
#                                  topology; RESTORE_EXPECT, GF_STATE, ROUNDS,
#                                  CELLS and STATE_DIR come from the caller
#   ctl stop                       stop the backend, keep its log
#   ctl start quiet|reconcile      start it again, reconcile off or on
#   log                            the whole backend log, every line with its time
#   sql <statement>                read only, against the Nextcloud database
#   state <statement>              against state.db of the backend
#   inventory                      every container (name, start time), volume and
#                                  network that is NOT of this topology
#   down                           remove the topology
#
# Environment:
#   S               work directory for sources, the secret, logs and numbers
#                   (${TMPDIR:-/tmp}/findling-p48); nothing of it is committed
#   GF_GIT          where the pinned commit is fetched to (.dev/findling-p48 of
#                   this checkout, ignored by git)
#   BACKEND_IMAGE   ghcr.io/street1983nk/findling_backend:1.7.2
#   MIN_FREE_KIB    free memory "up" insists on (4194304, decision D-20)
#
# The shared secret is made by "up", lives in S only and is never printed.

set -euo pipefail
shopt -s inherit_errexit

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
SELF="${HERE}/$(basename "${BASH_SOURCE[0]}")"
REPO=$(cd "${HERE}/../.." && pwd)
S="${S:-${TMPDIR:-/tmp}/findling-p48}"
mkdir -p "${S}"
S=$(cd "${S}" && pwd)
# docker.exe reads C:/ paths, Git Bash writes /c/ ones.
if command -v cygpath > /dev/null 2>&1; then
	S=$(cygpath -m "${S}")
	REPO=$(cygpath -m "${REPO}")
fi
export S

NET=findling-p48
NC=findling-p48-nextcloud
BACKEND=findling-p48-backend
QUERY=findling-p48-query
VOL_NC=findling-p48-nc
VOL_STATE=findling-p48-state
NC_IMAGE=nextcloud:34.0.3-apache
BACKEND_IMAGE="${BACKEND_IMAGE:-ghcr.io/street1983nk/findling_backend:1.7.2}"
NC_PORT=18096
BACKEND_PORT=18035
MIN_FREE_KIB="${MIN_FREE_KIB:-4194304}"
GF_GIT="${GF_GIT:-${REPO}/.dev/findling-p48}"

# groupfolders for Nextcloud 34, both states pinned. The commit is the head of
# stable34 on 2026-12-21, the tarball the release of the same version number.
GF_RELEASE=v22.0.8
GF_RELEASE_SHA256=627c5f0f360c036d2c51ec5cec6a15b800b151338beba215e2ef76334832a01b
GF_COMMIT=df8b7e9a31004c808d35388ac8b1ba7a9dd3ede3

SECRET_FILE="${S}/secret"
ADMIN_FILE="${S}/admin"
ARCHIVE_LOG="${S}/backend-archive.log"
FACTS="${S}/up.txt"

die() {
	echo "::error::$*" >&2
	exit 2
}

dk() {  # docker with a time limit, and no path rewriting by Git Bash
	MSYS_NO_PATHCONV=1 timeout "${DOCKER_TIMEOUT:-180}" docker "$@"
}

occ() {
	dk exec -u www-data -w /var/www/html "${NC}" php occ "$@"
}

fact() {  # one line for the measurement protocol
	printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" | tee -a "${FACTS}"
}

free_kib() {
	awk '/^MemFree:/ { print $2 }' /proc/meminfo
}

# -- the backend ---------------------------------------------------------------

container_exists() {
	dk container inspect "$1" > /dev/null 2>&1
}

ctl_stop() {
	container_exists "${BACKEND}" || return 0
	dk stop -t 90 "${BACKEND}" > /dev/null
	# Before the container goes: the log marks of the probe count lines, so the
	# log it reads may only ever grow.
	container_log >> "${ARCHIVE_LOG}"
	dk rm -f -v "${BACKEND}" > /dev/null
}

container_log() {
	# Two streams, put back in order by the time stamp docker writes (fixed
	# width, so a plain sort is the order in time).
	dk logs -t "${BACKEND}" 2>&1 | tr -d '\r' | LC_ALL=C sort -s -k1,1
}

show_log() {
	[ ! -f "${ARCHIVE_LOG}" ] || cat "${ARCHIVE_LOG}"
	if container_exists "${BACKEND}"; then
		container_log
	fi
}

ctl_start() {  # $1 quiet or reconcile
	local args=()
	case "${1:-}" in
		quiet) args=(-e FINDLING_RECONCILE_ENABLED=false) ;;
		reconcile) args=(-e FINDLING_RECONCILE_ENABLED=true -e FINDLING_RECONCILE_MIN_INTERVAL_HOURS=1) ;;
		*) die "ctl start: mode '${1:-}', expected quiet or reconcile" ;;
	esac
	ctl_stop
	# The secret by name only, so its value never stands on a command line.
	APP_SECRET=$(cat "${SECRET_FILE}")
	export APP_SECRET
	dk run -d --name "${BACKEND}" --network "${NET}" \
		-p "127.0.0.1:${BACKEND_PORT}:10035" \
		-e APP_ID=findling_backend -e APP_SECRET -e APP_PORT=10035 -e APP_HOST=0.0.0.0 \
		-e APP_VERSION="$(cat "${S}/backend.version")" \
		-e NEXTCLOUD_URL="http://${NC}" -e APP_PERSISTENT_STORAGE=/data/findling \
		-e FINDLING_EMBED_ENABLED=false "${args[@]}" \
		-v "${VOL_STATE}:/data/findling" "$(cat "${S}/backend.image")" > /dev/null
	for _ in $(seq 1 180); do
		if curl -sf -m 5 "http://127.0.0.1:${BACKEND_PORT}/heartbeat" > /dev/null 2>&1; then
			# Only the very first PUT /enabled needs the toggle; a restarted
			# backend re-arms itself over the marker (backend_start in
			# scripts/ci/shared_storage_64.sh says why a toggle does harm then).
			if [ -f "${S}/registered" ] \
				&& ! dk exec "${BACKEND}" test -f /data/findling/armed.marker; then
				occ app_api:app:disable findling_backend > /dev/null
				occ app_api:app:enable findling_backend > /dev/null
			fi
			echo "backend up ($1)"
			return 0
		fi
		sleep 1
	done
	die "the backend did not answer on its heartbeat within 180 s"
}

# -- one statement against either database ---------------------------------------

write_helpers() {
	cat > "${S}/p48_sql.php" <<'PHP'
<?php
// One SQL statement against the SQLite database of this instance, opened read
// only, printed like the sqlite3 shell: columns joined with a pipe. Nothing
// but rows may reach stdout: PHP 8.5 deprecates the PDO::SQLITE_* constants
// and a deprecation printed to stdout would corrupt every count the caller
// compares (first run of plan 48-01).
error_reporting(E_ALL & ~E_DEPRECATED);
ini_set('display_errors', 'stderr');
include '/var/www/html/config/config.php';
$db = new PDO('sqlite:/var/www/html/data/' . $CONFIG['dbname'] . '.db', null, null, [
	PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
	PDO::ATTR_TIMEOUT => 10,
	PDO::SQLITE_ATTR_OPEN_FLAGS => PDO::SQLITE_OPEN_READONLY,
]);
foreach ($db->query($argv[1], PDO::FETCH_NUM) as $row) {
	echo implode('|', array_map(static fn ($value) => (string)$value, $row)), "\n";
}
PHP
	cat > "${S}/p48_state.py" <<'PY'
"""One SQL statement against state.db; never creates the file."""

import sqlite3
import sys

connection = sqlite3.connect("file:/data/findling/state.db?mode=rw", uri=True, timeout=10)
with connection:
    for row in connection.execute(sys.argv[1]):
        print("|".join("" if value is None else str(value) for value in row))
connection.close()
PY
}

run_sql() {
	dk exec -u www-data "${NC}" php /tmp/p48_sql.php "$1" | tr -d '\r'
}

run_state() {
	dk run --rm --name "${QUERY}" --network none --user 1000:1000 \
		-v "${VOL_STATE}:/data/findling" -v "${S}/p48_state.py:/p48_state.py:ro" \
		--entrypoint python "$(cat "${S}/backend.image")" -I /p48_state.py "$1" | tr -d '\r'
}

# -- up --------------------------------------------------------------------------

digest_of() {
	dk image inspect --format '{{if .RepoDigests}}{{index .RepoDigests 0}}{{else}}{{.Id}}{{end}}' "$1" | tr -d '\r'
}

install_tree() {  # $1 directory on the host, $2 app id
	dk exec "${NC}" rm -rf "/var/www/html/custom_apps/$2"
	dk cp "$1" "${NC}:/var/www/html/custom_apps/$2" > /dev/null
	dk exec "${NC}" chown -R www-data:www-data "/var/www/html/custom_apps/$2"
}

fetch_groupfolders() {  # $1 release or event; the tree ends up in ${S}/gf-$1/groupfolders
	local into="${S}/gf-$1" tarball sum
	rm -rf "${into}"
	mkdir -p "${into}"
	if [ "$1" = "release" ]; then
		tarball="${into}/groupfolders.tar.gz"
		curl -sfSL -m 180 -o "${tarball}" \
			"https://github.com/nextcloud-releases/groupfolders/releases/download/${GF_RELEASE}/groupfolders-${GF_RELEASE}.tar.gz"
		sum=$(sha256sum < "${tarball}" | cut -d' ' -f1)
		[ "${sum}" = "${GF_RELEASE_SHA256}" ] || die "the groupfolders tarball has the sha256 ${sum}, not the pinned one"
		tar -xzf - -C "${into}" < "${tarball}"
		fact "groupfolders: release ${GF_RELEASE}, sha256 ${sum}"
	else
		mkdir -p "${GF_GIT}"
		rm -rf "${GF_GIT}/groupfolders"
		git init -q "${GF_GIT}/groupfolders"
		timeout 180 git -C "${GF_GIT}/groupfolders" fetch -q --depth 1 https://github.com/nextcloud/groupfolders "${GF_COMMIT}"
		[ "$(git -C "${GF_GIT}/groupfolders" rev-parse FETCH_HEAD)" = "${GF_COMMIT}" ] || die "the fetched commit is not the pinned one"
		git -C "${GF_GIT}/groupfolders" -c core.autocrlf=false archive --prefix=groupfolders/ "${GF_COMMIT}" | tar -xf - -C "${into}"
		fact "groupfolders: commit ${GF_COMMIT}, frontend not built"
	fi
}

up() {  # $1 findling ref, $2 release or event
	local ref="${1:?up needs a findling ref}" gf="${2:-}" commit version want have free name
	case "${gf}" in release | event) ;; *) die "up: groupfolders state '${gf}', expected release or event" ;; esac
	for name in "${NC}" "${BACKEND}" "${QUERY}"; do
		! container_exists "${name}" || die "${name} exists already, run down first"
	done
	free=$(free_kib)
	[ "${free}" -ge "${MIN_FREE_KIB}" ] || die "only ${free} KiB free, ${MIN_FREE_KIB} are required"
	: > "${FACTS}"
	rm -f "${ARCHIVE_LOG}" "${S}/registered"
	fact "free memory before the start: ${free} KiB"

	commit=$(git -C "${REPO}" rev-parse "${ref}^{commit}")
	# Line endings as committed, whatever autocrlf says on this machine.
	rm -rf "${S}/src"
	mkdir -p "${S}/src"
	git -C "${REPO}" -c core.autocrlf=false archive "${commit}" php backend/src/findling/store backend/appinfo | tar -xf - -C "${S}/src"
	version=$(sed -n 's:.*<version>\(.*\)</version>.*:\1:p' "${S}/src/backend/appinfo/info.xml" | head -n 1)
	printf '%s' "${BACKEND_IMAGE}" > "${S}/backend.image"
	printf '%s' "${version}" > "${S}/backend.version"
	fact "findling companion: ${ref}, commit ${commit}, version ${version}"
	fetch_groupfolders "${gf}"
	write_helpers

	(
		umask 077
		openssl rand -hex 16 | tr -d '\r\n' > "${SECRET_FILE}"
		openssl rand -hex 16 | tr -d '\r\n' > "${ADMIN_FILE}"
	)
	for name in "${NC_IMAGE}" "${BACKEND_IMAGE}"; do
		dk image inspect "${name}" > /dev/null 2>&1 || DOCKER_TIMEOUT=900 dk pull -q "${name}" > /dev/null
	done
	fact "image nextcloud: ${NC_IMAGE} $(digest_of "${NC_IMAGE}")"
	fact "image backend: ${BACKEND_IMAGE} $(digest_of "${BACKEND_IMAGE}")"

	dk network create "${NET}" > /dev/null
	dk volume create "${VOL_NC}" > /dev/null
	dk volume create "${VOL_STATE}" > /dev/null
	# A fresh volume belongs to root, the backend runs as uid 1000 and could
	# write neither state.db nor armed.marker (47-REPRO.md).
	dk run --rm --name "${QUERY}" --network none --user 0:0 -v "${VOL_STATE}:/data/findling" \
		--entrypoint chown "${BACKEND_IMAGE}" 1000:1000 /data/findling

	NEXTCLOUD_ADMIN_PASSWORD=$(cat "${ADMIN_FILE}")
	export NEXTCLOUD_ADMIN_PASSWORD
	dk run -d --name "${NC}" --network "${NET}" -p "127.0.0.1:${NC_PORT}:80" \
		-e SQLITE_DATABASE=nextcloud -e NEXTCLOUD_ADMIN_USER=admin -e NEXTCLOUD_ADMIN_PASSWORD \
		-e NEXTCLOUD_TRUSTED_DOMAINS="localhost ${NC}" \
		-v "${VOL_NC}:/var/www/html" "${NC_IMAGE}" > /dev/null
	for _ in $(seq 1 150); do
		if curl -sf -m 5 "http://localhost:${NC_PORT}/status.php" 2> /dev/null | grep -c '"installed":true' > /dev/null; then
			break
		fi
		sleep 2
	done
	curl -sf -m 5 "http://localhost:${NC_PORT}/status.php" | grep -c '"installed":true' > /dev/null \
		|| die "nextcloud was not installed within 300 s"
	occ config:system:set skeletondirectory --value='' > /dev/null
	dk cp "${S}/p48_sql.php" "${NC}:/tmp/p48_sql.php" > /dev/null
	dk exec "${NC}" chmod 0644 /tmp/p48_sql.php

	install_tree "${S}/src/php" findling
	install_tree "${S}/gf-${gf}/groupfolders" groupfolders
	have=$(dk exec "${NC}" sha256sum /var/www/html/custom_apps/findling/lib/Db/QueueMapper.php | cut -d' ' -f1)
	want=$(git -C "${REPO}" show "${commit}:php/lib/Db/QueueMapper.php" | sha256sum | cut -d' ' -f1)
	[ "${have}" = "${want}" ] || die "the installed QueueMapper.php is not the one of ${ref}"
	fact "QueueMapper.php in the container: sha256 ${have}, the one of ${commit}"

	occ app:enable app_api > /dev/null 2>&1 || occ app:install app_api > /dev/null
	occ app:enable -f findling
	occ app:enable -f groupfolders
	fact "nextcloud: $(occ status | tr -d '\r' | sed -n 's/.*versionstring: //p')"
	fact "apps: $(occ app:list | tr -d '\r' | awk '/^Disabled/ { off = 1 } !off && $2 ~ /^(app_api|findling|groupfolders|files_trashbin):$/ { print $2, $3 }' | paste -sd, -)"

	ctl_start quiet
	occ app_api:daemon:register --net "${NET}" \
		manual_install "Manual Install" manual-install http "${BACKEND}" "http://${NC}" > /dev/null
	# The same registration setup-test-nc makes; the secret travels in the
	# environment of the container process and not on the host command line.
	APP_SECRET=$(cat "${SECRET_FILE}")
	export APP_SECRET
	# shellcheck disable=SC2016  # expanded by the shell inside the container
	dk exec -u www-data -w /var/www/html -e APP_SECRET -e APP_VERSION="${version}" "${NC}" sh -c \
		'php occ app_api:app:register findling_backend manual_install --json-info "{\"id\":\"findling_backend\",\"name\":\"Findling Backend\",\"daemon_config_name\":\"manual_install\",\"version\":\"${APP_VERSION}\",\"secret\":\"${APP_SECRET}\",\"port\":10035,\"scopes\":[],\"system\":0,\"routes\":[{\"url\":\"status\",\"verb\":\"GET\",\"access_level\":2,\"headers_to_exclude\":[]}]}" --force-scopes --wait-finish'
	: > "${S}/registered"
	fact "backend registered: $(occ app_api:app:list | tr -d '\r' | grep findling_backend | tr -s ' ')"
	fact "free memory after the start: $(free_kib) KiB"
}

# -- run, inventory, down ----------------------------------------------------------

run_probe() {
	export OCC="timeout 300 docker exec -e OC_PASS -u www-data -w /var/www/html ${NC} php occ"
	export NC_URL="http://localhost:${NC_PORT}"
	export EXAPP_URL="http://127.0.0.1:${BACKEND_PORT}"
	export NCSQL="bash ${SELF} sql"
	export STATEDB="bash ${SELF} state"
	export EXAPP_LOG_CMD="bash ${SELF} log"
	export BACKEND_CTL="bash ${SELF} ctl"
	# Both databases and both halves of the app live in the Docker VM, whose
	# clock may differ from the one of the host.
	export NOW_CMD="timeout 30 docker exec ${NC} date +%s"
	export SRC="${S}/src"
	export GF_DIR=custom_apps/groupfolders
	export GF_SHELL="timeout 60 docker exec -w /var/www/html ${NC}"
	export STATE_DIR="${STATE_DIR:-${S}/state-${GF_STATE:-none}}"
	EXAPP_SECRET=$(cat "${SECRET_FILE}")
	export EXAPP_SECRET
	exec bash "${REPO}/scripts/ci/restore_probe.sh"
}

inventory() {
	local ids
	dk info > /dev/null 2>&1 || die "docker does not answer, an empty list would prove nothing"
	ids=$(dk ps -aq --no-trunc | tr -d '\r')
	if [ -n "${ids}" ]; then
		# shellcheck disable=SC2086
		dk inspect --format 'container {{.Name}} {{.State.StartedAt}} {{.State.Status}}' ${ids} | tr -d '\r' | sed 's| /| |'
	fi | grep -v '^container findling-p48' | LC_ALL=C sort || true
	dk volume ls --format 'volume {{.Name}}' | tr -d '\r' | grep -v '^volume findling-p48' | LC_ALL=C sort || true
	dk network ls --no-trunc --format 'network {{.Name}} {{.ID}}' | tr -d '\r' | grep -v '^network findling-p48' | LC_ALL=C sort || true
}

down() {
	local name
	dk info > /dev/null 2>&1 || die "docker does not answer, nothing was removed"
	# Exactly these names. -v takes the anonymous volumes of these containers.
	for name in "${BACKEND}" "${QUERY}" "${NC}"; do
		! container_exists "${name}" || dk rm -f -v "${name}" > /dev/null
	done
	! dk network inspect "${NET}" > /dev/null 2>&1 || dk network rm "${NET}" > /dev/null
	for name in "${VOL_NC}" "${VOL_STATE}"; do
		! dk volume inspect "${name}" > /dev/null 2>&1 || dk volume rm "${name}" > /dev/null
	done
	rm -f "${SECRET_FILE}" "${ADMIN_FILE}" "${S}/registered"
	echo "findling-p48 is gone"
}

case "${1:-}" in
	up) shift; up "$@" ;;
	run) run_probe ;;
	ctl)
		case "${2:-}" in
			stop) ctl_stop ;;
			start) ctl_start "${3:-}" ;;
			*) die "ctl: '${2:-}', expected stop or start" ;;
		esac
		;;
	log) show_log ;;
	sql) run_sql "${2:?sql needs one statement}" ;;
	state) run_state "${2:?state needs one statement}" ;;
	inventory) inventory ;;
	down) down ;;
	*) die "unknown command '${1:-}', expected up, run, ctl, log, sql, state, inventory or down" ;;
esac
