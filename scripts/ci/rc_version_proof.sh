#!/usr/bin/env bash
# The run blocks of .github/workflows/rc-version-proof.yml, one file with one
# subcommand per step (plan 43-10, D-43-10, D-43-13). The workflow stays a thin
# frame because deploy-harp.yml sits 36 bytes under the 500 KB cap of GitHub
# Actions and backend/tests/test_workflow_size.py holds every file under it:
# anything that can grow lives here.
#
# What the two jobs prove, before anybody hands the reporter a test build:
#
#   A6 (subcommands a6-swap, a6): on a FRESH Nextcloud of each supported line
#   the companion of the release candidate installs OVER a released 1.6.2 (occ
#   upgrade green, app:list shows the candidate, the 1.6.3 migration ran, the
#   per document hint flag stands at 1), and the comparison the server itself
#   uses for "update available" reads 1.6.3 as newer than the candidate. The
#   comparison is not assumed, it is grepped out of the server checkout of
#   this very run, file and line go to the log, and php -r executes that form.
#
#   A5 (subcommands a5-harp, a5-proxy, a5-register, a5): on the path of the
#   reporter (a HaRP deploy daemon, the pattern of deploy-harp.yml) a backend
#   1.6.2 registered from the info.xml of tag v1.6.2 updates through
#   occ app_api:app:update findling_backend --info-xml <raw URL of the
#   testbuild info.xml>, pulls the immutable image :<sha>, and a later
#   info.xml with version 1.6.3 on the same image is applied as an update.
#   The comparison AppAPI uses is grepped out of the AppAPI checkout, file and
#   line go to the log, and php -r executes it for both pairs. Every occ
#   output is printed verbatim; a step that refuses without --force-update is
#   repeated with it and both outputs are shown.
#
# A failed verdict means: no test build for the reporter, the findings go to
# the owner and the decision is taken in 43-11 (must_have 5 of 43-10-PLAN.md).
#
# Which release candidate is proven is an input since plan 43-26 and no
# longer written into this file: RC_VERSION names it, RC_REF the branch of its
# testbuild info.xml, ARCHIVE_RUN_ID the run with its signed companion. Two
# optional inputs put an EARLIER candidate in front, for a reporter who
# already runs one: FROM_ARCHIVE_RUN_ID (A6: 1.6.2, then the companion of that
# run, then the candidate) and FROM_RC_REF (A5: 1.6.2, then the testbuild
# info.xml of that branch, then the candidate, then the store shaped 1.6.3).
# The version of the earlier candidate is never typed in: A6 reads it out of
# the signed archive, A5 out of the branch name rc/<version>. Left empty, both
# jobs run exactly the path of plan 43-10. Each job prints one line
# "proof inputs rc_version=... from_archive_run_id=..." before it starts.
#
# Since plan 47-12 the released base and the later store version are the
# constants BASE_VERSION and STORE_VERSION below (1.7.1 and 1.7.2 for the
# candidate 1.7.2-rc.1); the prose above still tells the story with the 1.6.x
# numbers of plan 43-10. Two consequences of the new base: the reporter path
# reads testbuild/<version>/info.xml instead of the flat
# testbuild/findling_backend-<version>-info.xml of phase 43, and the 1.6.3
# specific checks of A6 (migration 001603Date20261108000000, the per document
# hint flag, the seeded scan row) are replaced by the assertion that matters
# for this candidate: 1.7.2 carries no new PHP migration since 1.7.1
# (E-47-12), so the set of findling rows in oc_migrations must not grow.
#
# Inputs arrive as environment variables and never as interpolated text
# (Sec-L7 shape, T-43-32): RC_VERSION, RC_REF, ARCHIVE_RUN_ID, IMAGE_SHA,
# FROM_RC_REF, FROM_ARCHIVE_RUN_ID, HARP_IMAGE, HARP_SHARED_KEY, GH_TOKEN.
# Every one of them is validated against a fixed shape before it is used.

set -eo pipefail

REPO='street1983nk/nextcloud-search'
BASE_VERSION='1.7.1'
STORE_VERSION='1.7.2'
# The DER sha256 of the companion signing key, the same value release.yml
# checks (docs/certificates.md): a certificate that does not belong to our key
# must not green a signature check.
FINDLING_CERT_FPR='c99e28f3decd64cf5d3e7fdecaac4e3d29b3444c71b7cb914aff81519f2108ab'

summary() {
  # One line to the job summary and to the log, so the verdict is readable in
  # both places. The summary file is absent when the script runs locally.
  printf '%s\n' "$1"
  if [ -n "${GITHUB_STEP_SUMMARY}" ]; then
    printf '%s\n' "$1" >> "${GITHUB_STEP_SUMMARY}"
  fi
}

fail_a6() {
  summary "A6: failed $1"
  exit 1
}

fail_a5() {
  summary "A5: failed $1"
  exit 1
}

# The php reading of "a is newer than b", printed verbatim and judged by the
# exit code. The operator form '>' is the form the grepped call sites use; the
# bare three-argument-less call is printed next to it so the log shows the raw
# integer as well (W-a of 43-10-PLAN.md).
compare_pair() {
  local newer="$1" older="$2" fail_fn="$3"
  local verdict raw
  verdict=$(php -r 'var_export(version_compare($argv[1], $argv[2], ">"));' "${newer}" "${older}")
  raw=$(php -r 'var_export(version_compare($argv[1], $argv[2]));' "${newer}" "${older}")
  echo "php -r version_compare('${newer}', '${older}', '>') = ${verdict} (raw comparison ${raw})"
  if [ "${verdict}" != "true" ]; then
    "${fail_fn}" "php reads '${newer}' as not newer than '${older}', so the version order does not hold"
  fi
}

# The shape of a release candidate version, <n>.<n>.<n>-rc.<n> and nothing
# else: the value goes into a URL, a file name and a grep.
is_rc_version() {
  printf '%s' "$1" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+-rc\.[0-9]+$'
}

# The inputs that name the candidate, checked and printed once per job. The
# printed line is what a later reader holds against the dispatch (W8).
check_proof_inputs() {
  local fail_fn="$1"
  is_rc_version "${RC_VERSION}" \
    || "${fail_fn}" "RC_VERSION '${RC_VERSION}' is not a release candidate version of the form 1.2.3-rc.4"
  case "${FROM_ARCHIVE_RUN_ID}" in
    *[!0-9]*) "${fail_fn}" "FROM_ARCHIVE_RUN_ID '${FROM_ARCHIVE_RUN_ID}' is not a run id" ;;
  esac
  case "${FROM_RC_REF}" in
    *[!A-Za-z0-9._/-]*) "${fail_fn}" "FROM_RC_REF '${FROM_RC_REF}' is not a plain ref name" ;;
  esac
  summary "proof inputs rc_version=${RC_VERSION} from_archive_run_id=${FROM_ARCHIVE_RUN_ID:-none} from_rc_ref=${FROM_RC_REF:-none}"
}

require_env() {
  local name
  for name in "$@"; do
    if [ -z "${!name}" ]; then
      echo "the environment variable ${name} is empty and this step cannot run without it"
      exit 1
    fi
  done
}

check_image_sha() {
  case "${IMAGE_SHA}" in
    *[!0-9a-f]*) echo "IMAGE_SHA '${IMAGE_SHA}' is not lowercase hex"; exit 1 ;;
  esac
  if [ "${#IMAGE_SHA}" -ne 40 ]; then
    echo "IMAGE_SHA '${IMAGE_SHA}' does not have 40 characters"
    exit 1
  fi
}

read_xml_version() {
  sed -n 's:.*<version>\(.*\)</version>.*:\1:p' "$1" | sed -n '1p'
}

read_xml_image_tag() {
  sed -n 's:.*<image-tag>\(.*\)</image-tag>.*:\1:p' "$1" | sed -n '1p'
}

# occ with a verbatim transcript: the plan demands the outputs word for word,
# and a step that refuses without --force-update is repeated with it. The
# transcript goes to stdout AND to a file, so the retry logic can judge the
# exit code while nothing of the output is lost.
run_occ_update() {
  local rc=0 out
  echo "--- occ $* ---"
  set +e
  out=$(timeout 600 ./occ "$@" 2>&1)
  rc=$?
  set -e
  printf '%s\n' "${out}"
  echo "--- exit ${rc} ---"
  return "${rc}"
}

# The list shows the backend at exactly this version. The version has to end
# where it ends: a plain substring search read "1.6.3-rc.1" as a list entry at
# "1.6.3" too, so an update from a candidate to the release that never landed
# would have passed (found in plan 43-26, when the candidate became an input).
backend_listed_at() {
  local listed
  listed=$(timeout 60 ./occ app_api:app:list)
  printf '%s\n' "${listed}" | grep -F -- "$1" | grep -Eq -- "(^|[^0-9A-Za-z.-])${1//./\\.}([^0-9A-Za-z.-]|\$)"
}

wait_for_exapp_heartbeat() {
  # The probe reads the answer where AppAPI reads it: the container log. The
  # front proxy of this job does not route /exapps/ (proof runs 42537244567
  # and 42538879801: the container answered heartbeat, init and enabled with
  # 200 through the HaRP tunnel and spoke to Nextcloud over OCS while the
  # curl against localhost:8090 starved), so an outside curl here probes the
  # nginx of the harness and not the product. 300 s for the cold start.
  local i
  for i in $(seq 1 150); do
    if docker logs nc_app_findling_backend 2>&1 | grep -q '"GET /heartbeat HTTP/1.1" 200'; then
      echo "the container answered heartbeat with 200 through the HaRP tunnel (its own log)"
      return 0
    fi
    sleep 2
  done
  echo "the container log never showed a heartbeat answered with 200"
  return 1
}

# ---------------------------------------------------------------------------
# a6-swap: put the RELEASED base companion (BASE_VERSION) into the findling
# checkout before setup-test-nc moves it to apps/findling. The instance then
# starts its life at the base, which is the precondition of the upgrade proof.
# ---------------------------------------------------------------------------
a6_swap() {
  require_env GH_TOKEN RUNNER_TEMP
  local dir="${RUNNER_TEMP}/companion-162" top version
  mkdir -p "${dir}"
  gh release download "v${BASE_VERSION}" --pattern findling.tar.gz \
    --repo "${REPO}" -D "${dir}"
  # sed reads the listing to its end, so tar never sees a closed pipe (the
  # head of the first try died of SIGPIPE under pipefail: "tar: stdout:
  # write error", proof run 42537244567).
  top=$(tar -tzf "${dir}/findling.tar.gz" | sed -n '1p' | cut -d/ -f1)
  if [ "${top}" != "findling" ]; then
    echo "the companion archive of v${BASE_VERSION} does not carry the single top directory 'findling' but '${top}'"
    exit 1
  fi
  mkdir -p "${dir}/unpack"
  tar -xzf "${dir}/findling.tar.gz" -C "${dir}/unpack"
  rm -rf findling-src/php
  mv "${dir}/unpack/findling" findling-src/php
  version=$(read_xml_version findling-src/php/appinfo/info.xml)
  if [ "${version}" != "${BASE_VERSION}" ]; then
    echo "the swapped companion carries version '${version}' and not ${BASE_VERSION}"
    exit 1
  fi
  echo "the companion of release v${BASE_VERSION} replaces the checkout copy, setup-test-nc installs it next"
}

# ---------------------------------------------------------------------------
# The signed companion archives of a6.
# ---------------------------------------------------------------------------

# The public certificate, proven to belong to our key before it greens
# anything (same canonical DER reading as release.yml, T-43-29).
fetch_certificate() {
  curl -fsSL \
    "https://github.com/nextcloud/app-certificate-requests/raw/master/findling/findling.crt" \
    -o "${RUNNER_TEMP}/findling.crt"
  local fpr
  fpr=$(openssl x509 -in "${RUNNER_TEMP}/findling.crt" -noout -pubkey \
    | openssl pkey -pubin -outform DER | openssl sha256 -r | cut -d' ' -f1)
  if [ "${fpr}" != "${FINDLING_CERT_FPR}" ]; then
    fail_a6 "the fetched certificate does not belong to the key of docs/certificates.md"
  fi
  openssl x509 -in "${RUNNER_TEMP}/findling.crt" -noout -pubkey > "${RUNNER_TEMP}/findling.pub"
}

# fetch_signed_companion <run id> <label>: the store-release artifact of a
# release.yml dispatch, its signature verified, unpacked to
# ${RUNNER_TEMP}/<label>-app/findling. Nothing is installed here.
fetch_signed_companion() {
  local run_id="$1" label="$2"
  local dist="${RUNNER_TEMP}/${label}-dist" unpack="${RUNNER_TEMP}/${label}-app" archive sig
  mkdir -p "${dist}" "${unpack}"
  # --dir spelled out: the -d shorthand is not known to the gh of the runner
  # (proof run 42538879801).
  gh run download "${run_id}" -n store-release --dir "${dist}" --repo "${REPO}"
  archive=$(find "${dist}" -name findling.tar.gz -not -path '*source*' | sed -n '1p')
  sig=$(find "${dist}" -name findling.tar.gz.sig | sed -n '1p')
  if [ -z "${archive}" ] || [ -z "${sig}" ]; then
    fail_a6 "run ${run_id} does not carry findling.tar.gz and its .sig in the store-release artifact"
  fi
  echo "archive of run ${run_id}: $(wc -c < "${archive}") bytes, signature $(wc -c < "${sig}") bytes"
  openssl base64 -d -A -in "${sig}" -out "${dist}/findling.sig.bin"
  openssl dgst -sha512 -verify "${RUNNER_TEMP}/findling.pub" \
    -signature "${dist}/findling.sig.bin" "${archive}" \
    || fail_a6 "the release signature over the archive of run ${run_id} does not verify"
  tar -xzf "${archive}" -C "${unpack}"
}

# install_companion <label> <version>: the unpacked archive over apps/findling,
# occ upgrade, and app:list has to show the version. The version is read out
# of the archive rather than trusted from the input.
install_companion() {
  local label="$1" expected="$2" unpack="${RUNNER_TEMP}/$1-app" carried
  carried=$(read_xml_version "${unpack}/findling/appinfo/info.xml")
  if [ "${carried}" != "${expected}" ]; then
    fail_a6 "the ${label} archive carries version '${carried}' and not ${expected}"
  fi
  rm -rf apps/findling
  mv "${unpack}/findling" apps/findling

  echo "--- occ upgrade to ${expected} ---"
  timeout 300 ./occ upgrade || fail_a6 "occ upgrade to ${expected} went red"

  timeout 60 ./occ app:list --output=json > "${RUNNER_TEMP}/app-list.json"
  if ! grep -F -q "\"findling\":\"${expected}\"" "${RUNNER_TEMP}/app-list.json"; then
    grep -o '"findling":"[^"]*"' "${RUNNER_TEMP}/app-list.json" || true
    fail_a6 "app:list does not show findling at ${expected} after the upgrade"
  fi
  echo "app:list shows findling at ${expected}"
}

# ---------------------------------------------------------------------------
# a6: the upgrade proof on the fresh instance, run from the workspace root of
# the server checkout after setup-test-nc.
# ---------------------------------------------------------------------------
a6_proof() {
  require_env GH_TOKEN RUNNER_TEMP ARCHIVE_RUN_ID RC_VERSION
  case "${ARCHIVE_RUN_ID}" in
    *[!0-9]*|'') fail_a6 "ARCHIVE_RUN_ID '${ARCHIVE_RUN_ID}' is not a run id" ;;
  esac
  check_proof_inputs fail_a6

  local installed
  installed=$(timeout 60 ./occ config:app:get findling installed_version)
  echo "installed companion before the upgrade: ${installed}"
  if [ "${installed}" != "${BASE_VERSION}" ]; then
    fail_a6 "the instance starts at '${installed}' and not at ${BASE_VERSION}, so this run proves nothing"
  fi

  # The findling rows of oc_migrations before anything is installed over the
  # base: the candidate must not bring a new PHP migration (E-47-12), and that
  # is proven below by comparing this list with the one after the upgrade.
  local migrations_before
  migrations_before=$(sqlite3 data/owncloud.db \
    "SELECT version FROM oc_migrations WHERE app='findling' ORDER BY version;")
  echo "findling migrations at ${BASE_VERSION}:"
  printf '%s\n' "${migrations_before}"

  # The signed archives out of the release.yml dispatches named by the inputs,
  # each verified against the public certificate before anything is unpacked:
  # the candidate, and in front of it the earlier candidate when one is named.
  fetch_certificate
  local from_version=''
  if [ -n "${FROM_ARCHIVE_RUN_ID}" ]; then
    fetch_signed_companion "${FROM_ARCHIVE_RUN_ID}" from
    from_version=$(read_xml_version "${RUNNER_TEMP}/from-app/findling/appinfo/info.xml")
    is_rc_version "${from_version}" \
      || fail_a6 "the archive of run ${FROM_ARCHIVE_RUN_ID} carries version '${from_version}', which is no release candidate"
    if [ "${from_version}" = "${RC_VERSION}" ]; then
      fail_a6 "the archive of run ${FROM_ARCHIVE_RUN_ID} carries ${RC_VERSION} itself, so it is no earlier candidate"
    fi
    echo "the earlier candidate out of run ${FROM_ARCHIVE_RUN_ID} is ${from_version}"
  fi
  fetch_signed_companion "${ARCHIVE_RUN_ID}" rc

  # The always enabled apps this checkout does not carry, the correction of
  # deploy-harp "Store upgrade 3b" in short: a git checkout of the server
  # promises bundle apps (viewer on stable33/34) that only a release tarball
  # brings along, and doUpgrade dies on the first of them ("The files of the
  # app viewer were not correctly replaced", proof run 42551978920). The list
  # is reduced to the apps that are really here; the two guards of the
  # original stand: the files anchor against editing from the wrong
  # directory, the cap of 3 against a wrong path test, and shipped.json must
  # never name a half of Findling.
  test -f core/shipped.json || fail_a6 "core/shipped.json is not here, so this is not the server root"
  [ -f "apps/files/appinfo/info.xml" ] || fail_a6 "apps/files is missing, so this step is not in the Nextcloud root and must not edit shipped.json"
  local app missing="" count=0 drop
  for app in $(jq -r '.alwaysEnabled[]' core/shipped.json | tr -d '\r'); do
    if [ ! -f "apps/${app}/appinfo/info.xml" ]; then
      missing="${missing} ${app}"
      count=$((count + 1))
      echo "core/shipped.json promises ${app}, but apps/${app}/appinfo/info.xml is not in this checkout"
    fi
  done
  [ "${count}" -le 3 ] || fail_a6 "${count} always enabled apps appear to be missing, refusing to edit shipped.json"
  if [ -n "${missing}" ]; then
    drop=$(printf '%s\n' ${missing} | jq -R . | jq -s .)
    jq --argjson drop "${drop}" '.alwaysEnabled = (.alwaysEnabled - $drop)' \
      core/shipped.json > "${RUNNER_TEMP}/shipped.json.new"
    mv "${RUNNER_TEMP}/shipped.json.new" core/shipped.json
    echo "removed from alwaysEnabled:${missing}"
  fi
  if jq -e '[.shippedApps[], .alwaysEnabled[], .defaultEnabled[]] | any(. == "findling" or . == "findling_backend")' \
       core/shipped.json > /dev/null; then
    fail_a6 "shipped.json names a half of Findling, which this step must never be able to touch"
  fi

  # Over apps/findling exactly as the reporter would put it there, the earlier
  # candidate first when one is named, each followed by occ upgrade.
  if [ -n "${from_version}" ]; then
    install_companion from "${from_version}"
  fi
  install_companion rc "${RC_VERSION}"

  # E-47-12: the candidate carries no new PHP migration since the base, so the
  # upgrade must not have grown the findling rows of oc_migrations.
  local migrations_after
  migrations_after=$(sqlite3 data/owncloud.db \
    "SELECT version FROM oc_migrations WHERE app='findling' ORDER BY version;")
  if [ "${migrations_after}" != "${migrations_before}" ]; then
    echo "findling migrations after the upgrade:"
    printf '%s\n' "${migrations_after}"
    fail_a6 "the upgrade changed the findling rows of oc_migrations, but ${STORE_VERSION} must not carry a new migration since ${BASE_VERSION} (E-47-12)"
  fi
  echo "oc_migrations for findling unchanged by the upgrade (E-47-12: no new migration since ${BASE_VERSION})"

  # The comparison the server itself uses for "update available", found in the
  # server checkout of this very run instead of assumed, file and line to the
  # log, then executed by php -r in exactly that operator form.
  echo "the server side version comparison, grepped out of this checkout:"
  grep -rn "version_compare" lib/private/Installer.php lib/private/App/AppStore/ \
    | tee "${RUNNER_TEMP}/server-compare.log" || true
  if [ ! -s "${RUNNER_TEMP}/server-compare.log" ]; then
    fail_a6 "no version_compare call was found in lib/private/Installer.php or lib/private/App/AppStore of this server checkout"
  fi
  compare_pair "${STORE_VERSION}" "${RC_VERSION}" fail_a6
  if [ -n "${from_version}" ]; then
    compare_pair "${RC_VERSION}" "${from_version}" fail_a6
  fi
  compare_pair "${RC_VERSION}" "${BASE_VERSION}" fail_a6

  summary "A6: ok"
  echo "A6 detail: ${BASE_VERSION} to ${from_version:+${from_version} to }${RC_VERSION} upgraded, no new migration (E-47-12), server comparison reads ${STORE_VERSION} as newer than ${RC_VERSION}"
}

# ---------------------------------------------------------------------------
# a5-harp: the HaRP deploy daemon container, the pattern of deploy-harp.yml.
# ---------------------------------------------------------------------------
a5_harp() {
  require_env HARP_IMAGE RUNNER_TEMP GITHUB_ENV
  local harp_key code i
  harp_key=$(openssl rand -hex 16)
  echo "::add-mask::${harp_key}"
  echo "HARP_SHARED_KEY=${harp_key}" >> "${GITHUB_ENV}"
  mkdir -p "${RUNNER_TEMP}/certs"
  docker run -d --name appapi-harp --net host \
    -e HP_SHARED_KEY="${harp_key}" \
    -e NC_INSTANCE_URL="http://localhost:8080" \
    -v /var/run/docker.sock:/var/run/docker.sock \
    -v "${RUNNER_TEMP}/certs:/certs" \
    "${HARP_IMAGE}"
  # The readiness gate is the very call AppAPI makes first; a bare TCP probe
  # answers long before HAProxy inside the container binds the port
  # (deploy-harp.yml, run 33743374344).
  for i in $(seq 1 30); do
    code=$(curl -s -o /dev/null -m 5 -w '%{http_code}' \
      -H "harp-shared-key: ${harp_key}" \
      -H 'docker-engine-port: 24000' \
      http://localhost:8780/exapps/app_api/v1.44/_ping || true)
    if [ "${code}" = "200" ]; then
      echo "harp answers the docker engine route on 8780"
      return 0
    fi
    sleep 2
  done
  echo "harp did not answer the docker engine route on 8780, last status '${code}'"
  docker logs appapi-harp || true
  exit 1
}

# ---------------------------------------------------------------------------
# a5-proxy: one address in front of Nextcloud and HaRP, the nginx of
# deploy-harp.yml: AppAPI resolves the ExApp as {nextcloud_url}/exapps/{id},
# and the container reports its status to the same base address.
# ---------------------------------------------------------------------------
a5_proxy() {
  require_env HARP_SHARED_KEY RUNNER_TEMP
  cat > "${RUNNER_TEMP}/exapps-proxy.conf" <<'CONF'
server {
  listen 8090;
  location /exapps/ {
    proxy_pass http://127.0.0.1:8780;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_read_timeout 1800s;
    proxy_send_timeout 1800s;
  }
  location / {
    proxy_pass http://127.0.0.1:8080;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_read_timeout 300s;
    client_max_body_size 512M;
  }
}
CONF
  docker run -d --name exapps-proxy --net host \
    -v "${RUNNER_TEMP}/exapps-proxy.conf:/etc/nginx/conf.d/default.conf:ro" \
    nginx:1.27-alpine
  local i nc_code harp_code
  for i in $(seq 1 30); do
    nc_code=$(curl -s -o /dev/null -m 5 -w '%{http_code}' http://localhost:8090/status.php || true)
    harp_code=$(curl -s -o /dev/null -m 5 -w '%{http_code}' \
      -H "harp-shared-key: ${HARP_SHARED_KEY}" \
      -H 'docker-engine-port: 24000' \
      http://localhost:8090/exapps/app_api/v1.44/_ping || true)
    if [ "${nc_code}" = "200" ] && [ "${harp_code}" = "200" ]; then
      echo "the front proxy answers for Nextcloud and for HaRP"
      return 0
    fi
    sleep 2
  done
  echo "the front proxy did not serve both halves, status.php '${nc_code}' and the docker engine route '${harp_code}'"
  docker logs exapps-proxy || true
  exit 1
}

# ---------------------------------------------------------------------------
# a5-register: the HaRP daemon in AppAPI and the backend at the released base
# version, registered from the info.xml of its tag, which pulls the public
# image of that release from ghcr.io. That is the state the reporter starts
# from.
# ---------------------------------------------------------------------------
a5_register() {
  require_env HARP_SHARED_KEY RUNNER_TEMP
  git -C findling-src show "v${BASE_VERSION}:backend/appinfo/info.xml" \
    > "${RUNNER_TEMP}/info-162.xml"
  local version tag
  version=$(read_xml_version "${RUNNER_TEMP}/info-162.xml")
  tag=$(read_xml_image_tag "${RUNNER_TEMP}/info-162.xml")
  echo "registration file of tag v${BASE_VERSION}: version ${version}, image-tag ${tag}"
  if [ "${version}" != "${BASE_VERSION}" ] || [ "${tag}" != "${BASE_VERSION}" ]; then
    fail_a5 "the info.xml of tag v${BASE_VERSION} does not carry ${BASE_VERSION} as version and image-tag"
  fi

  timeout 30 ./occ app_api:daemon:register \
    harp_proxy_host "Harp Proxy (Host)" docker-install http localhost:8780 \
    http://localhost:8090 \
    --harp --harp_frp_address localhost:8782 \
    --harp_shared_key "${HARP_SHARED_KEY}" \
    --net host --set-default
  timeout 30 ./occ app_api:daemon:list

  timeout 600 ./occ app_api:app:register findling_backend harp_proxy_host \
    --info-xml "${RUNNER_TEMP}/info-162.xml" --wait-finish \
    || fail_a5 "the registration of the released ${BASE_VERSION} backend went red"

  local container running
  container=$(docker ps --filter 'name=findling_backend' --format '{{.Names}}')
  if [ -z "${container}" ]; then
    docker ps -a
    fail_a5 "no running container matches findling_backend after the ${BASE_VERSION} registration"
  fi
  running=$(docker inspect --format '{{range .Config.Env}}{{println .}}{{end}}' "${container}" \
    | sed -n 's/^APP_VERSION=//p' | sed -n '1p')
  echo "container ${container} runs APP_VERSION ${running}"
  if [ "${running}" != "${BASE_VERSION}" ]; then
    fail_a5 "the container runs APP_VERSION '${running}' and not ${BASE_VERSION}"
  fi
  timeout 60 ./occ app_api:app:list
}

# ---------------------------------------------------------------------------
# update_over_raw_url <ref> <version> <image sha or ''>: one step of the
# reporter, occ app_api:app:update over the raw URL of a testbuild info.xml.
# The file has to carry the version and an immutable image tag (the given one,
# or any 40 hex characters when none is given), the list has to show the
# version afterwards and the running container has to carry that tag. A
# refusal without --force-update is repeated with it, both outputs verbatim;
# UPDATE_FORCE says which it was.
# ---------------------------------------------------------------------------
UPDATE_FORCE='not needed'
update_over_raw_url() {
  local ref="$1" version="$2" want_tag="$3"
  # The URL form the reporter uses, letter for letter, read once up front so a
  # missing branch fails here with a sentence and not inside occ. Since plan
  # 47-12 the testbuild file lives at testbuild/<version>/info.xml.
  local url="https://raw.githubusercontent.com/${REPO}/${ref}/testbuild/${version}/info.xml"
  local file="${RUNNER_TEMP}/testbuild-info-${version}.xml" tb_version tb_tag
  echo "testbuild info.xml of the reporter path: ${url}"
  curl -fsSL "${url}" -o "${file}" \
    || fail_a5 "the testbuild info.xml is not reachable under ${url}"
  tb_version=$(read_xml_version "${file}")
  tb_tag=$(read_xml_image_tag "${file}")
  echo "testbuild info.xml carries version ${tb_version}, image-tag ${tb_tag}"
  if [ "${tb_version}" != "${version}" ]; then
    fail_a5 "the testbuild info.xml carries version '${tb_version}' and not ${version}"
  fi
  if [ -n "${want_tag}" ] && [ "${tb_tag}" != "${want_tag}" ]; then
    fail_a5 "the testbuild info.xml of ${version} does not carry the image-tag ${want_tag}"
  fi
  if ! printf '%s' "${tb_tag}" | grep -Eq '^[0-9a-f]{40}$'; then
    fail_a5 "the image-tag '${tb_tag}' of the testbuild info.xml of ${version} is no immutable commit tag"
  fi

  UPDATE_FORCE='not needed'
  if ! run_occ_update app_api:app:update findling_backend --info-xml "${url}" \
    || ! backend_listed_at "${version}"; then
    echo "the plain update did not land at ${version}, repeating with --force-update"
    UPDATE_FORCE='needed'
    run_occ_update app_api:app:update findling_backend --info-xml "${url}" --force-update \
      || fail_a5 "the update to ${version} went red even with --force-update"
    backend_listed_at "${version}" \
      || fail_a5 "app_api:app:list does not show ${version} even after --force-update"
  fi
  timeout 60 ./occ app_api:app:list
  echo "update to ${version} over the raw URL landed, --force-update ${UPDATE_FORCE}"

  # The pull of the immutable image is asserted on the running container, not
  # on the pull log: the reference it runs from has to carry the tag.
  local container image
  container=$(docker ps --filter 'name=findling_backend' --format '{{.Names}}')
  if [ -z "${container}" ]; then
    docker ps -a
    fail_a5 "no running container matches findling_backend after the update to ${version}"
  fi
  image=$(docker inspect --format '{{.Config.Image}}' "${container}")
  echo "container ${container} runs image ${image}"
  case "${image}" in
    *"${tb_tag}"*) echo "the image reference carries the immutable tag :${tb_tag}" ;;
    *) fail_a5 "the container image '${image}' does not carry the immutable tag ${tb_tag}" ;;
  esac
  wait_for_exapp_heartbeat || fail_a5 "the ${version} container never answered its heartbeat"
}

# ---------------------------------------------------------------------------
# a5: the update proof on the path of the reporter, verbatim outputs.
# ---------------------------------------------------------------------------
a5_proof() {
  require_env HARP_SHARED_KEY RUNNER_TEMP RC_REF IMAGE_SHA RC_VERSION
  check_image_sha
  case "${RC_REF}" in
    *[!A-Za-z0-9._/-]*|'') fail_a5 "RC_REF '${RC_REF}' is not a plain ref name" ;;
  esac
  check_proof_inputs fail_a5
  # The earlier candidate of the reporter path, named by its branch
  # rc/<version>; the version is the rest of the branch name.
  local from_version=''
  if [ -n "${FROM_RC_REF}" ]; then
    from_version="${FROM_RC_REF#rc/}"
    is_rc_version "${from_version}" \
      || fail_a5 "FROM_RC_REF '${FROM_RC_REF}' is not a branch of the form rc/<release candidate version>"
    if [ "${from_version}" = "${RC_VERSION}" ]; then
      fail_a5 "FROM_RC_REF names ${RC_VERSION} itself, so it is no earlier candidate"
    fi
  fi

  # The comparison AppAPI uses on app_api:app:update, found in the AppAPI
  # checkout of this very run, file and line to the log (W7).
  echo "the AppAPI update command comparison, grepped out of apps/app_api:"
  grep -rn -E "version_compare|isUpdateAvailable|force-update" \
    apps/app_api/lib/Command/ExApp apps/app_api/lib/Service 2>/dev/null \
    | head -n 40 | tee "${RUNNER_TEMP}/appapi-compare.log" || true
  if [ ! -s "${RUNNER_TEMP}/appapi-compare.log" ]; then
    fail_a5 "no comparison call was found in apps/app_api/lib/Command/ExApp or apps/app_api/lib/Service"
  fi

  # The store side update detection of AppAPI (the list of available ExApp
  # updates out of the app store), with the narrow candidates first and the
  # whole lib tree as the fallback when a branch moved the file.
  local store_log="${RUNNER_TEMP}/appapi-store-compare.log" store_hit
  grep -rn "version_compare" \
    apps/app_api/lib/Service/ExAppArchiveFetcher.php \
    apps/app_api/lib/Fetcher \
    apps/app_api/lib/Service/AppAPIService.php 2>/dev/null \
    > "${store_log}" || true
  if [ ! -s "${store_log}" ]; then
    grep -rn "version_compare" apps/app_api/lib 2>/dev/null > "${store_log}" || true
  fi
  if [ ! -s "${store_log}" ]; then
    fail_a5 "no version_compare call was found anywhere under apps/app_api/lib"
  fi
  cat "${store_log}"
  store_hit=$(head -n 1 "${store_log}")
  echo "Store-Erkennung AppAPI: ${store_hit%%:*}:$(printf '%s' "${store_hit}" | cut -d: -f2) nutzt version_compare"

  compare_pair "${RC_VERSION}" "${BASE_VERSION}" fail_a5
  if [ -n "${from_version}" ]; then
    compare_pair "${RC_VERSION}" "${from_version}" fail_a5
  fi
  compare_pair "${STORE_VERSION}" "${RC_VERSION}" fail_a5

  # A reporter who already runs an earlier candidate: the base to that
  # candidate first, over the raw URL of its own branch. Its image tag is read out of
  # its info.xml, the input IMAGE_SHA belongs to the candidate under proof.
  local from_force='not run'
  if [ -n "${from_version}" ]; then
    update_over_raw_url "${FROM_RC_REF}" "${from_version}" ''
    from_force="${UPDATE_FORCE}"
  fi

  # Step one of the reporter: to the candidate over the raw URL.
  update_over_raw_url "${RC_REF}" "${RC_VERSION}" "${IMAGE_SHA}"
  local rc_force="${UPDATE_FORCE}"

  # Step two, the question Pitfall 6 is about: a store shaped info.xml with
  # the STORE_VERSION on the SAME image is offered and applied as an update
  # over the rc. The file is the info.xml of this checkout with the version
  # moved to STORE_VERSION and the image-tag moved to the immutable sha; the
  # checkout is allowed to still carry BASE_VERSION, because during a hotfix
  # the version bump of main happens only at release time.
  local main_version
  main_version=$(read_xml_version findling-src/backend/appinfo/info.xml)
  if [ "${main_version}" != "${STORE_VERSION}" ] && [ "${main_version}" != "${BASE_VERSION}" ]; then
    fail_a5 "the checkout carries version '${main_version}' and neither ${STORE_VERSION} nor ${BASE_VERSION}, so no store shaped file can be built"
  fi
  sed -e "s|<version>${main_version}</version>|<version>${STORE_VERSION}</version>|" \
      -e "s|<image-tag>[^<]*</image-tag>|<image-tag>${IMAGE_SHA}</image-tag>|" \
    findling-src/backend/appinfo/info.xml > "${RUNNER_TEMP}/info-store-test.xml"
  echo "store shaped info.xml built in this run: version ${STORE_VERSION}, image-tag ${IMAGE_SHA}"

  local store_force='not needed'
  if ! run_occ_update app_api:app:update findling_backend --info-xml "${RUNNER_TEMP}/info-store-test.xml" \
    || ! backend_listed_at "${STORE_VERSION}"; then
    echo "the plain update did not land at ${STORE_VERSION}, repeating with --force-update"
    store_force='needed'
    run_occ_update app_api:app:update findling_backend --info-xml "${RUNNER_TEMP}/info-store-test.xml" --force-update \
      || fail_a5 "the update to ${STORE_VERSION} went red even with --force-update"
    backend_listed_at "${STORE_VERSION}" \
      || fail_a5 "app_api:app:list does not show ${STORE_VERSION} even after --force-update"
  fi
  timeout 60 ./occ app_api:app:list
  wait_for_exapp_heartbeat || fail_a5 "the ${STORE_VERSION} container never answered its heartbeat"
  echo "update ${RC_VERSION} to ${STORE_VERSION} applied, --force-update ${store_force}"

  summary "A5: ok"
  echo "A5 detail: ${BASE_VERSION} registered over HaRP, ${from_version:+raw URL update to ${from_version} (--force-update ${from_force}), }raw URL update to ${RC_VERSION} (--force-update ${rc_force}), store shaped ${STORE_VERSION} applied over it (--force-update ${store_force})"
}

case "$1" in
  a6-swap) a6_swap ;;
  a6) a6_proof ;;
  a5-harp) a5_harp ;;
  a5-proxy) a5_proxy ;;
  a5-register) a5_register ;;
  a5) a5_proof ;;
  *)
    echo "unknown subcommand '$1'; one of a6-swap, a6, a5-harp, a5-proxy, a5-register, a5"
    exit 1
    ;;
esac
