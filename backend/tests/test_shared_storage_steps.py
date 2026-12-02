"""The gate over the shared storage test of issue #64 (plan 47-04, PRUEF-07).

``scripts/ci/shared_storage_64.sh`` builds ten Team Folders on one storage (the
root jail of ``scripts/ci/groupfolders_root_jail.php``) and judges the
reconcile there; ``.github/workflows/shared-storage-64.yml`` runs it on
stable33 and stable35. Both only prove something while three things hold, and
this module holds them:

* the guard: the run stops red (exit 1) unless oc_mounts shows one storage with
  ten Team Folder roots and one with one, and GET /mounts lists ten mounts of
  that storage. Without it a setup that never had the layout of #64 would pass
  as "no defect" (pitfall P1). The guard is run here, with the database and
  curl stubbed, on the right answer and on five wrong ones;
* the two expectations: EXPECT=loop is red without a delete job or tombstone
  for a living file of another Team Folder (the positive control at v1.7.1 has
  to show the defect), EXPECT=fixed is red with one, without unchanged > 0 for
  every mount of the second round, or with a file indexed in that round. The
  evaluation is run here on prepared numbers;
* the workflow: the matrix, groupfolders, both inputs and the two checkouts
  (scripts from the running commit, app halves from findling_ref).

Positive control (B8): every check of the guard runs again against a copy of
the script without its guard block, made here, and has to report findings.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "ci" / "shared_storage_64.sh"
HELPER = REPO_ROOT / "scripts" / "ci" / "groupfolders_root_jail.php"
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "shared-storage-64.yml"
ACTION = REPO_ROOT / ".github" / "actions" / "setup-test-nc" / "action.yml"
JOB = "shared-storage-64"
GUARD_BEGIN = "# >>> guard"
GUARD_END = "# <<< guard"
GUARD_SQL = (
    "SELECT storage_id, COUNT(DISTINCT root_id) FROM oc_mounts WHERE mount_provider_class LIKE "
    "'%GroupFolders%Mount%MountProvider' GROUP BY storage_id"
)

SHARED = ["T01", "T02", "T03", "T04", "T05", "T06", "T07", "T08", "T09", "T10"]
CONTROL = "K11"


def _tools() -> tuple[str, str]:
    bash = shutil.which("bash")
    jq = shutil.which("jq")
    if bash is None or jq is None:
        pytest.skip("bash and jq are needed to run the script; CI has both")
    return bash, jq


def _workflow() -> dict[str, Any]:
    loaded = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


def _job() -> dict[str, Any]:
    job = _workflow()["jobs"][JOB]
    assert isinstance(job, dict)
    return job


def _steps() -> list[dict[str, Any]]:
    steps = _job()["steps"]
    assert isinstance(steps, list)
    return steps


def _triggers() -> dict[str, Any]:
    document: dict[Any, Any] = _workflow()
    # YAML 1.1 reads a bare ``on`` key as the boolean true.
    on = document.get("on", document.get(True))
    assert isinstance(on, dict)
    return on


# -- the guard, as text ---------------------------------------------------------


def guard_findings(text: str) -> list[str]:
    """What the guard has to carry, read from the script text."""
    findings: list[str] = []
    if GUARD_SQL not in " ".join(text.split()):
        findings.append("the guard query on oc_mounts is missing or changed")
    if 'ncsql "${GUARD_SQL}"' not in text:
        findings.append("phase_guard does not run the guard query")
    start, end = text.find(GUARD_BEGIN), text.find(GUARD_END)
    if start < 0 or end < start:
        findings.append("there is no guard block")
        return findings
    block = text[start:end]
    if block.count("exit 1") < 2:
        findings.append("the guard block does not end the run with exit 1 on both checks")
    if "$2 == 10" not in block or "$2 == 1 " not in block:
        findings.append("the guard block does not ask for one storage with 10 roots and one with 1")
    if "nc_mounts_json" not in block or '"10"' not in block:
        findings.append("the guard block does not ask GET /mounts for ten mounts of the shared storage")
    if "/ocs/v2.php/apps/findling/mounts" not in text:
        findings.append("the script does not ask the companion route GET /mounts")
    return findings


def without_guard(text: str) -> str:
    """The script with its guard block cut out: what a run without the guard would be."""
    start, end = text.index(GUARD_BEGIN), text.index(GUARD_END)
    return text[:start] + text[end + len(GUARD_END) :]


# -- the guard, run ---------------------------------------------------------------


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def _stubs(tmp_path: Path) -> dict[str, str]:
    sql = _write(tmp_path / "sql.sh", '#!/usr/bin/env bash\ncat "${SQL_ANSWER}"\n')
    curl = _write(tmp_path / "curl.sh", '#!/usr/bin/env bash\ncat "${MOUNTS_ANSWER}"\n')
    return {
        "NCSQL": f"bash {sql.as_posix()}",
        "CURL": f"bash {curl.as_posix()}",
        "EXAPP_SECRET": "test-secret",
        "EXAPP_VERSION": "1.7.2",
        "NC_URL": "http://nextcloud.invalid",
        "STATE_DIR": (tmp_path / "state").as_posix(),
    }


def _mounts(entries: list[tuple[int, int]]) -> str:
    rows = ",".join(f'{{"storageId":{s},"rootId":{r},"overriddenRoot":{r}}}' for s, r in entries)
    return f'{{"ocs":{{"meta":{{"status":"ok"}},"data":{{"mounts":[{rows}]}}}}}}'


GOOD_SQL = "1|10\n7|1\n"
GOOD_MOUNTS = [(1, 100 + n) for n in range(10)] + [(7, 50), (3, 9)]

# Each wrong answer is one way a setup can lack the layout of #64.
GUARD_CASES: dict[str, tuple[str, list[tuple[int, int]]]] = {
    "nine roots on the shared storage": ("1|9\n7|1\n", GOOD_MOUNTS),
    "every folder on a storage of its own": ("".join(f"{s}|1\n" for s in range(10, 21)), GOOD_MOUNTS),
    "two storages of five": ("1|5\n2|5\n7|1\n", GOOD_MOUNTS),
    "no control on its own storage": ("1|10\n", GOOD_MOUNTS),
    "GET /mounts lists nine": (GOOD_SQL, [(1, 100 + n) for n in range(9)] + [(7, 50)]),
    "GET /mounts lists one root twice": (GOOD_SQL, [(1, 100 + n) for n in range(9)] + [(1, 100), (7, 50)]),
    "GET /mounts does not answer with JSON": (GOOD_SQL, []),
}


def run_guard(script: Path, tmp_path: Path, sql: str, mounts: list[tuple[int, int]] | None) -> int:
    bash, _ = _tools()
    sql_file = _write(tmp_path / "answer.sql", sql)
    mounts_file = _write(tmp_path / "answer.json", _mounts(mounts) if mounts else "<html>refused</html>")
    env = {
        **os.environ,
        **_stubs(tmp_path),
        "EXPECT": "fixed",
        "PHASES": "guard",
        "SQL_ANSWER": sql_file.as_posix(),
        "MOUNTS_ANSWER": mounts_file.as_posix(),
    }
    result = subprocess.run(  # noqa: S603 - an argument list, our own script
        [bash, script.as_posix()],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
        cwd=REPO_ROOT,
        env=env,
    )
    return result.returncode


def behaviour_findings(script: Path, tmp_path: Path) -> list[str]:
    """The guard run on the right answer (exit 0) and on every wrong one (exit 1)."""
    findings: list[str] = []
    code = run_guard(script, tmp_path, GOOD_SQL, GOOD_MOUNTS)
    if code != 0:
        findings.append(f"the right layout ends with exit {code}, expected 0")
    for name, (sql, mounts) in GUARD_CASES.items():
        code = run_guard(script, tmp_path, sql, mounts or None)
        if code != 1:
            findings.append(f"{name}: exit {code}, expected 1")
    return findings


def test_the_guard_carries_its_query_and_both_checks() -> None:
    assert guard_findings(SCRIPT.read_text(encoding="utf-8")) == []


def test_the_guard_stops_every_setup_without_the_layout(tmp_path: Path) -> None:
    assert behaviour_findings(SCRIPT, tmp_path) == []


def test_positive_control_a_script_without_its_guard_is_caught(tmp_path: Path) -> None:
    stripped = without_guard(SCRIPT.read_text(encoding="utf-8"))
    copy = _write(tmp_path / "shared_storage_64_without_guard.sh", stripped)
    assert guard_findings(stripped) != []
    found = behaviour_findings(copy, tmp_path)
    # Every wrong layout passes the copy: each one is a finding.
    assert len(found) == len(GUARD_CASES), found


# -- the two expectations, run on prepared numbers -----------------------------------


def _evaluate_state(
    tmp_path: Path,
    *,
    jobs_shared: int = 0,
    tombs_shared: int = 0,
    jobs_control: int = 0,
    unchanged: int = 3,
    indexed_round2: int = 0,
    missing_round1: int = 0,
) -> Path:
    state = tmp_path / "state"
    state.mkdir()
    labels = [*SHARED, CONTROL]
    folders = []
    files = []
    for number, label in enumerate(labels, start=1):
        storage, root = (7, 201) if label == CONTROL else (1, 100 + number)
        folders.append(f"{label}\t{number}\t{storage}\t{root}")
        files.extend(f"{label}\t{n}\t{1000 + number * 10 + n}\tzsmarker{number}{n}" for n in range(1, 4))
    _write(state / "folders.tsv", "\n".join(folders) + "\n")
    _write(state / "files.tsv", "\n".join(files) + "\n")
    shared_ids = [line.split("\t")[2] for line in files if not line.startswith(CONTROL)]
    control_ids = [line.split("\t")[2] for line in files if line.startswith(CONTROL)]
    _write(state / "rounds.jobs-shared", "".join(f"{i}\n" for i in shared_ids[:jobs_shared]))
    _write(state / "rounds.tombs-shared", "".join(f"{i}\n" for i in shared_ids[:tombs_shared]))
    _write(state / "rounds.jobs-control", "".join(f"{i}\n" for i in control_ids[:jobs_control]))
    prefix = "2026-12-02 12:00:00 INFO findling.worker"
    round1 = [
        (
            f"{prefix}.poller pass finished, claimed=3 indexed=3 skipped=0 failed=0 unchanged=0 handed_ocr=0 "
            "handed_embed=0 requeued=0 embedded=0 committed=1 slots=1 throttled=0"
        ),
        (
            f"{prefix}.reconcile reconcile round walked, mounts=13 slices=13 seen=33 stale=0 "
            f"missing={missing_round1} given_up=0"
        ),
    ]
    round2 = [
        f"{prefix}.reconcile reconcile mount done, storage=1 root={100 + n} seen=3 unchanged={unchanged} "
        "stale=0 missing=0 checked=0"
        for n in range(1, 11)
    ]
    round2.append(
        f"{prefix}.reconcile reconcile mount done, storage=7 root=201 seen=3 unchanged=3 stale=0 missing=0 checked=0"
    )
    round2.append(
        f"{prefix}.poller pass finished, claimed={indexed_round2} indexed={indexed_round2} skipped=0 failed=0 "
        "unchanged=0 handed_ocr=0 handed_embed=0 requeued=0 embedded=0 committed=0 slots=1 throttled=0"
    )
    round2.append(
        f"{prefix}.reconcile reconcile round walked, mounts=13 slices=13 seen=33 stale=0 missing=0 given_up=0"
    )
    _write(tmp_path / "exapp.log", "\n".join([*round1, *round2]) + "\n")
    _write(state / "round1.start", "0\n")
    _write(state / "round1.end", f"{len(round1)}\n")
    _write(state / "round2.start", f"{len(round1)}\n")
    _write(state / "round2.end", f"{len(round1) + len(round2)}\n")
    return state


def run_evaluate(tmp_path: Path, expect: str, **numbers: int) -> int:
    bash, _ = _tools()
    state = _evaluate_state(tmp_path, **numbers)
    env = {
        **os.environ,
        **_stubs(tmp_path),
        "EXPECT": expect,
        "PHASES": "evaluate",
        # The fresh sample of the evaluation finds nothing new.
        "SQL_ANSWER": _write(tmp_path / "empty.sql", "").as_posix(),
        "MOUNTS_ANSWER": _write(tmp_path / "empty.json", "").as_posix(),
        "STATE_DIR": state.as_posix(),
        "EXAPP_LOG": (tmp_path / "exapp.log").as_posix(),
    }
    result = subprocess.run(  # noqa: S603 - an argument list, our own script
        [bash, SCRIPT.as_posix()],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
        cwd=REPO_ROOT,
        env=env,
    )
    return result.returncode


def test_loop_passes_with_delete_jobs_for_living_files(tmp_path: Path) -> None:
    assert run_evaluate(tmp_path, "loop", jobs_shared=27, missing_round1=27) == 0


def test_loop_passes_with_tombstones_alone(tmp_path: Path) -> None:
    # The poller was faster than every sample; the tombstones it left count.
    assert run_evaluate(tmp_path, "loop", tombs_shared=9) == 0


def test_loop_is_red_when_the_setup_shows_no_defect(tmp_path: Path) -> None:
    # The positive control of the positive control: v1.7.1 without a single
    # delete job means the setup is wrong, and the run must say so.
    assert run_evaluate(tmp_path, "loop") == 6


def test_fixed_passes_without_delete_jobs_with_unchanged_and_nothing_indexed(tmp_path: Path) -> None:
    assert run_evaluate(tmp_path, "fixed") == 0


@pytest.mark.parametrize(
    "numbers",
    [
        {"jobs_shared": 1},
        {"tombs_shared": 1},
        {"unchanged": 0},
        {"indexed_round2": 3},
    ],
    ids=["delete job", "tombstone", "unchanged 0", "indexed in round 2"],
)
def test_fixed_is_red_on_every_sign_of_the_loop(tmp_path: Path, numbers: dict[str, int]) -> None:
    assert run_evaluate(tmp_path, "fixed", **numbers) == 6


@pytest.mark.parametrize("expect", ["loop", "fixed"])
def test_the_control_on_its_own_storage_never_loses_a_file(tmp_path: Path, expect: str) -> None:
    assert run_evaluate(tmp_path, expect, jobs_shared=27, jobs_control=1) == 6


@pytest.mark.parametrize(
    ("expect", "phases"),
    [("maybe", "guard"), ("fixed", "guard bogus")],
    ids=["unknown expectation", "unknown phase"],
)
def test_a_wrong_call_is_a_usage_error(tmp_path: Path, expect: str, phases: str) -> None:
    bash, _ = _tools()
    env = {**os.environ, **_stubs(tmp_path), "EXPECT": expect, "PHASES": phases}
    result = subprocess.run(  # noqa: S603 - an argument list, our own script
        [bash, SCRIPT.as_posix()], capture_output=True, text=True, check=False, timeout=60, cwd=REPO_ROOT, env=env
    )
    assert result.returncode == 2


# -- the script, as text -----------------------------------------------------------------


def test_the_script_parses_and_is_executable() -> None:
    bash, _ = _tools()
    result = subprocess.run(  # noqa: S603 - an argument list, our own script
        [bash, "-n", SCRIPT.as_posix()], capture_output=True, text=True, check=False, timeout=60
    )
    assert result.returncode == 0, result.stderr
    listed = subprocess.run(
        ["git", "ls-files", "-s", "scripts/ci/shared_storage_64.sh"],  # noqa: S607 - git from PATH, test only
        capture_output=True,
        text=True,
        check=False,
        cwd=REPO_ROOT,
    )
    assert listed.stdout.startswith("100755"), listed.stdout


def test_both_expectations_have_their_branch() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    assert re.search(r'case "\$\{EXPECT\}" in\s+loop \| fixed\) ;;', text)
    assert 'if [ "${EXPECT}" = "loop" ]; then' in text
    assert "if [ $((jobs_shared + tombs_shared)) -eq 0 ]; then" in text
    assert "reconcile mount done, storage=[0-9]* root=${root} " in text
    assert 'round2.indexed")" != "0"' in text


def test_the_real_changes_delete_restore_and_move() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    body = text[text.index("phase_realchange() {") :]
    assert '-X DELETE -o /dev/null "${NC_URL}/remote.php/dav/files/${MEMBERS[0]}/T04/doc-1.txt"' in body
    assert "/remote.php/dav/trashbin/${MEMBERS[0]}/restore/" in body
    assert "/T07/moved-from-t02.txt" in body
    assert 'seen_id change2 jobs-shared "${moved_id}"' in body
    assert 'wait_found "${gone_id}"' in body
    assert 'wait_found "${moved_id}"' in body
    # Only for the candidate: v1.7.1 has nothing to prove there.
    assert 'if [ "${EXPECT}" != "fixed" ]; then' in body


def test_the_root_jail_helper_uses_the_groupfolders_method_and_checks_its_signature() -> None:
    text = HELPER.read_text(encoding="utf-8")
    assert "->initRootAndStorageForFolder($id, false, [])" in text
    assert "['int', 'bool', 'array']" in text
    assert "json_encode(['separate-storage' => false]" in text
    assert "require_once $base;" in text
    script = SCRIPT.read_text(encoding="utf-8")
    assert "groupfolders_root_jail.php" in script
    assert "the setup does not have the layout of #64" in script


# Two entries of ``occ groupfolders:list --output=json`` as groupfolders 22.0.7
# printed them on the local instance of plan 47-05 (Nextcloud 34.0.3): a list,
# the mount point under ``mountPoint``. The key ``mount_point`` the first filter
# asked for is not there, so a second setup would have made every folder again.
GROUPFOLDERS_22_LIST = (
    '[{"id":1,"quota":-3,"acl":false,"acl_default_no_permission":false,'
    '"groups":{"ss64-local":{"displayName":"ss64-local","permissions":31,"type":"group"}},'
    '"manage":[],"options":{"separate-storage":false},"size":0,"groups_list":{"ss64-local":31},'
    '"mountPoint":"T01","rootId":134,"storageId":1},'
    '{"id":11,"quota":-3,"acl":false,"acl_default_no_permission":false,'
    '"groups":{"ss64-local":{"displayName":"ss64-local","permissions":31,"type":"group"}},'
    '"manage":[],"options":{"separate-storage":true},"size":0,"groups_list":{"ss64-local":31},'
    '"mountPoint":"K11","rootId":129,"storageId":15}]'
)


def _folder_id(filter_text: str, listing: str, mount: str, tmp_path: Path) -> str:
    _, jq = _tools()
    source = _write(tmp_path / "groupfolders.json", listing)
    result = subprocess.run(  # noqa: S603 - an argument list, jq with our own filter
        [jq, "-r", "--arg", "m", mount, filter_text, source.as_posix()],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def test_the_setup_finds_existing_folders_in_the_list_of_groupfolders(tmp_path: Path) -> None:
    match = re.search(r"^FOLDER_ID_JQ='([^']+)'$", SCRIPT.read_text(encoding="utf-8"), re.MULTILINE)
    assert match, "the jq filter of the folder lookup is not in FOLDER_ID_JQ"
    found = match.group(1)
    assert _folder_id(found, GROUPFOLDERS_22_LIST, "T01", tmp_path) == "1"
    assert _folder_id(found, GROUPFOLDERS_22_LIST, "K11", tmp_path) == "11"
    assert _folder_id(found, GROUPFOLDERS_22_LIST, "T02", tmp_path) == ""
    # An object keyed by id with mount_point, the form older versions print.
    older = '{"3":{"id":3,"mount_point":"T03"}}'
    assert _folder_id(found, older, "T03", tmp_path) == "3"
    # Positive control: the first filter, which asked only for mount_point,
    # finds nothing in the list of groupfolders 22.
    first = '(if type == "object" then [.[]] else . end) | map(select(.mount_point == $m)) | .[0].id // empty'
    assert _folder_id(first, GROUPFOLDERS_22_LIST, "T01", tmp_path) == ""


# -- the workflow ------------------------------------------------------------------------


def test_the_matrix_runs_the_floor_and_the_version_of_the_reporter() -> None:
    include = _job()["strategy"]["matrix"]["include"]
    assert {entry["server-version"]: entry["php-version"] for entry in include} == {
        "stable33": "8.2",
        "stable35": "8.3",
    }


def test_the_inputs_name_the_ref_and_the_expectation() -> None:
    inputs = _triggers()["workflow_dispatch"]["inputs"]
    assert inputs["findling_ref"]["default"] == ""
    assert inputs["expect"]["options"] == ["fixed", "loop"]
    assert inputs["expect"]["default"] == "fixed"


def test_the_scripts_come_from_the_running_commit_and_the_app_halves_from_findling_ref() -> None:
    checkouts = {
        str(step["with"].get("path", "")): step["with"]
        for step in _steps()
        if str(step.get("uses", "")).startswith("actions/checkout@")
    }
    assert checkouts["findling-src"]["ref"] == "${{ inputs.findling_ref || github.sha }}"
    assert "ref" not in checkouts["findling-harness"]
    assert all(options.get("persist-credentials") is False for options in checkouts.values())
    setup = [step for step in _steps() if str(step.get("uses", "")).endswith("/setup-test-nc")]
    assert len(setup) == 1
    assert setup[0]["uses"] == "./findling-harness/.github/actions/setup-test-nc"
    assert setup[0]["with"]["install-groupfolders"] == "true"
    runs = [step for step in _steps() if "shared_storage_64.sh" in str(step.get("run", ""))]
    assert len(runs) == 1
    assert runs[0]["run"].strip() == "bash findling-harness/scripts/ci/shared_storage_64.sh"
    assert runs[0]["env"]["EXPECT"] == "${{ inputs.expect || 'fixed' }}"
    assert runs[0]["env"]["SRC"] == "findling-src"


def test_the_workflow_reads_only_and_runs_on_changes_of_the_reconcile() -> None:
    assert _workflow()["permissions"] == {"contents": "read"}
    push = _triggers()["push"]
    assert push["branches"] == ["main"]
    for path in (
        "backend/src/findling/worker/**",
        "backend/src/findling/store/**",
        "php/lib/**",
        "scripts/ci/shared_storage_64.sh",
        "scripts/ci/groupfolders_root_jail.php",
        ".github/workflows/shared-storage-64.yml",
    ):
        assert path in push["paths"], path


def test_the_reconcile_stays_off_until_the_script_switches_it_on() -> None:
    env = _job()["env"]
    assert env["FINDLING_RECONCILE_ENABLED"] == "false"
    text = SCRIPT.read_text(encoding="utf-8")
    assert "export FINDLING_RECONCILE_MIN_INTERVAL_HOURS=1" in text


def test_the_fallback_knows_groupfolders_for_stable35() -> None:
    text = ACTION.read_text(encoding="utf-8")
    assert re.search(r"stable35\) tag='v23\.\d+\.\d+' ;;", text)


# -- the upgrade from 1.7.1 with the state of #64 (plan 47-10) ---------------------------
#
# scripts/ci/upgrade_64_from_1_7_1.sh starts from both halves of the release
# v1.7.1, shows the loop there, sows the state of #64 and lifts the instance to
# the candidate. Its verdicts run here on prepared numbers (UPGRADE_PHASES=judge):
# the right numbers pass, every sign of a missing heal is red, and
# a copy of the script without the line of the upper bound lets a heal that
# extracts more than it may pass (positive control, B8).

UPGRADE_SCRIPT = REPO_ROOT / "scripts" / "ci" / "upgrade_64_from_1_7_1.sh"
RELEASE_SCRIPT = REPO_ROOT / "scripts" / "ci" / "upgrade_from_release_assets.sh"
DEPLOY_HARP = REPO_ROOT / ".github" / "workflows" / "deploy-harp.yml"
UPGRADE_JOB = "upgrade-from-1-7-1"
BOUND_BEGIN = "# >>> upper bound"
BOUND_END = "# <<< upper bound"

GOOD_NUMBERS: dict[str, str] = {
    "n_tomb": "6",
    "n_stuck_state": "3",
    "n_stuck_nc": "3",
    "n_del": "6",
    "n_att": "2",
    "old_row": "1|283449|NULL",
    "shared_storage": "1",
    "sow_hits_gone": "0+0",
    "sow_hits_del": "6",
    "installed_after": "1.7.2",
    "companion_new": "1.7.2",
    "table_reconcile_mounts": "1",
    "old_row_after_update": "1|283449|NULL",
    "heal_indexed": "15",
    "heal_found": "33",
    "total_files": "33",
    "heal_failed": "0",
    "heal_given_up": "0",
    "heal_reextracted": "0",
    "calm_total": "18",
    "heal_quiet": "2",
    "heal_walked": "1",
    "reoffer_mark": "done",
    "old_row_after_heal": "1|283449|NULL",
    "settle_r1_missing": "0",
    "settle_r1_stale": "0",
    "settle_r2_missing": "0",
    "settle_r2_stale": "0",
    "old_row_end": "1|283449|NULL",
}

# Each a state the candidate must not pass with: no heal, no migration, a heal
# that costs more than the bound, a sowing that did not happen (T-47-25).
UPGRADE_CASES: dict[str, dict[str, str]] = {
    "more extracted than the upper bound": {"heal_indexed": "16"},
    "a sown file not found after the update": {"heal_found": "30"},
    "a file failed after the update": {"heal_failed": "1"},
    "a round gave a file up": {"heal_given_up": "2"},
    "a calm row extracted again": {"heal_reextracted": "1"},
    "no walked round after the update": {"heal_walked": "0"},
    "the second offer never closed": {"reoffer_mark": "none"},
    "the old table touched by the heal": {"old_row_after_heal": "1|0|1764670000"},
    "no table reconcile_mounts in state.db": {"table_reconcile_mounts": "0"},
    "the companion not updated": {"installed_after": "1.7.1"},
    "the second cycle still finds missing files": {"settle_r1_missing": "3"},
    "the third cycle still finds stale files": {"settle_r2_stale": "1"},
    "the old table touched at the end": {"old_row_end": "1|0|NULL"},
    "no tombstone sown": {"n_tomb": "0"},
    "no stuck row sown in Nextcloud": {"n_stuck_nc": "0"},
    "no open delete job sown": {"n_del": "0"},
    "the loop left the deleted files in the index": {"sow_hits_gone": "6+0"},
    "the hanging row not sown": {"old_row": "1|0|NULL", "old_row_after_update": "1|0|NULL"},
}


def upgrade_findings(text: str) -> list[str]:
    """What the upgrade script has to carry, read from its text."""
    findings: list[str] = []
    if 'FROM_TAG="${FROM_TAG:-v1.7.1}"' not in text:
        findings.append("the script does not start from v1.7.1 by default")
    if 'RELEASE_BACKEND=extract bash "${HERE}/upgrade_from_release_assets.sh" "${FROM_TAG}"' not in text:
        findings.append("the release assets are not taken through upgrade_from_release_assets.sh with the tag")
    if "occ integrity:check-app findling" not in text:
        findings.append("the signed companion of the release is not checked")
    for needle, what in (
        ("HANGING_AFTER=283449", "the hanging row after_file_id 283449"),
        ("reason = 'repeatedly_stuck'", "failed(repeatedly_stuck)"),
        ("STUCK_ATTEMPTS=1290", "attempts 1290"),
        ("'delete', '1970-01-01 00:00:00'", "open delete jobs"),
        ("name = 'reconcile_mounts'", "the table reconcile_mounts"),
        ("EXPECT=loop PHASES=", "the positive control at the old version"),
        ("EXPECT=fixed PHASES=", "unchanged > 0 per mount in the rounds after the heal"),
        ("FROM reconcile_mounts WHERE after_file_id > 0", "the end of the heal cycle read from reconcile_mounts"),
    ):
        if needle not in text:
            findings.append(f"the script does not carry {what}")
    start, end = text.find(BOUND_BEGIN), text.find(BOUND_END)
    if start < 0 or end < start:
        findings.append("there is no upper bound block")
        return findings
    block = text[start:end]
    if 'is_le "$(num heal_indexed)" "${bound}"' not in block:
        findings.append("the upper bound block does not compare indexed with the bound")
    if "bound=$(($(num n_tomb) + $(num n_del) + $(num n_stuck_state)))" not in text:
        findings.append("the bound is not tombstones plus open delete jobs plus stuck")
    return findings


def without_bound(text: str) -> str:
    """The script with its upper bound block cut out."""
    start, end = text.index(BOUND_BEGIN), text.index(BOUND_END)
    return text[:start] + text[end + len(BOUND_END) :]


def run_judge(script: Path, tmp_path: Path, numbers: dict[str, str]) -> int:
    bash, _ = _tools()
    up = tmp_path / "up"
    if up.exists():
        shutil.rmtree(up)
    up.mkdir()
    _write(up / "numbers", "".join(f"{key}={value}\n" for key, value in numbers.items()))
    env = {
        **os.environ,
        "UP_DIR": up.as_posix(),
        "RUNNER_TEMP": tmp_path.as_posix(),
        "EXAPP_SECRET": "test-secret",
        "EXAPP_VERSION": "1.7.2",
        "UPGRADE_PHASES": "judge",
    }
    result = subprocess.run(  # noqa: S603 - an argument list, our own script
        [bash, script.as_posix()], capture_output=True, text=True, check=False, env=env, timeout=120
    )
    return result.returncode


def judge_findings(script: Path, tmp_path: Path) -> list[str]:
    """The verdicts run on a healed upgrade (exit 0) and on every case (exit 1)."""
    findings: list[str] = []
    code = run_judge(script, tmp_path, GOOD_NUMBERS)
    if code != 0:
        findings.append(f"the numbers of a healed upgrade end with exit {code}, expected 0")
    for name, changed in UPGRADE_CASES.items():
        code = run_judge(script, tmp_path, {**GOOD_NUMBERS, **changed})
        if code != 1:
            findings.append(f"{name}: exit {code}, expected 1")
    return findings


def _upgrade_job() -> dict[str, Any]:
    job = _workflow()["jobs"][UPGRADE_JOB]
    assert isinstance(job, dict)
    return job


def test_the_upgrade_script_parses_and_is_executable() -> None:
    bash, _ = _tools()
    for script in (UPGRADE_SCRIPT, RELEASE_SCRIPT):
        result = subprocess.run(  # noqa: S603 - an argument list, our own script
            [bash, "-n", script.as_posix()], capture_output=True, text=True, check=False, timeout=60
        )
        assert result.returncode == 0, result.stderr
    listed = subprocess.run(
        ["git", "ls-files", "-s", "scripts/ci/upgrade_64_from_1_7_1.sh"],  # noqa: S607 - git from PATH, test only
        capture_output=True,
        text=True,
        check=False,
        cwd=REPO_ROOT,
    )
    assert listed.stdout.startswith("100755"), listed.stdout


def test_the_upgrade_script_carries_every_assurance() -> None:
    assert upgrade_findings(UPGRADE_SCRIPT.read_text(encoding="utf-8")) == []


def test_the_upgrade_verdicts_pass_a_heal_and_stop_every_state_without_one(tmp_path: Path) -> None:
    assert judge_findings(UPGRADE_SCRIPT, tmp_path) == []


def test_positive_control_a_script_without_the_upper_bound_is_caught(tmp_path: Path) -> None:
    stripped = without_bound(UPGRADE_SCRIPT.read_text(encoding="utf-8"))
    copy_dir = tmp_path / "copy"
    copy_dir.mkdir()
    copy = _write(copy_dir / "upgrade_64_from_1_7_1.sh", stripped)
    shutil.copy(SCRIPT, copy_dir / "shared_storage_64.sh")
    assert upgrade_findings(stripped) != []
    found = judge_findings(copy, tmp_path)
    # Exactly the case of the bound passes the copy, every other one stays red.
    assert found == ["more extracted than the upper bound: exit 0, expected 1"], found


def test_the_release_assets_take_the_tag_as_a_parameter_and_keep_their_default() -> None:
    text = RELEASE_SCRIPT.read_text(encoding="utf-8")
    assert 'tag="${1:-${UPGRADE_FROM_TAG}}"' in text
    assert 'backend_mode="${RELEASE_BACKEND:-register}"' in text
    assert 'releases/download/${tag}"' in text
    # deploy-harp.yml keeps calling it without an argument from v1.5.0.
    harp = DEPLOY_HARP.read_text(encoding="utf-8")
    assert "UPGRADE_FROM_TAG: v1.5.0" in harp
    assert "run: bash findling-src/scripts/ci/upgrade_from_release_assets.sh\n" in harp


def test_the_upgrade_job_starts_from_the_release_and_lands_on_the_candidate() -> None:
    job = _upgrade_job()
    include = job["strategy"]["matrix"]["include"]
    assert {entry["server-version"]: entry["php-version"] for entry in include} == {
        "stable33": "8.2",
        "stable35": "8.3",
    }
    steps = job["steps"]
    checkouts = {
        str(step["with"].get("path", "")): step["with"]
        for step in steps
        if str(step.get("uses", "")).startswith("actions/checkout@")
    }
    assert checkouts["findling-src"]["ref"] == "v1.7.1"
    assert checkouts["findling-cand"]["ref"] == "${{ inputs.upgrade_to || github.sha }}"
    assert "ref" not in checkouts["findling-harness"]
    assert all(options.get("persist-credentials") is False for options in checkouts.values())
    setup = [step for step in steps if str(step.get("uses", "")).endswith("/setup-test-nc")]
    assert len(setup) == 1
    assert setup[0]["with"]["register-exapp"] == "false"
    assert setup[0]["with"]["install-groupfolders"] == "true"
    runs = [step for step in steps if "upgrade_64_from_1_7_1.sh" in str(step.get("run", ""))]
    assert runs[0]["run"].strip() == "bash findling-harness/scripts/ci/upgrade_64_from_1_7_1.sh"
    assert runs[0]["env"]["FROM_TAG"] == "v1.7.1"
    assert runs[0]["env"]["SRC_FROM"] == "findling-src"
    assert runs[0]["env"]["SRC_CAND"] == "findling-cand"
    inputs = _triggers()["workflow_dispatch"]["inputs"]
    assert inputs["upgrade_to"]["default"] == ""
    for path in ("scripts/ci/upgrade_64_from_1_7_1.sh", "scripts/ci/upgrade_from_release_assets.sh"):
        assert path in _triggers()["push"]["paths"], path


# -- the round is found behind a long log (CI run 46928982399) -----------------------------
#
# one_round waits for the line "reconcile round walked" in the backend log after
# its mark. In CI that log carries the round line early and then the GET
# /diagnose lines of the sampler, far more than a pipe holds: a reader that
# leaves at its first hit (grep -q) breaks the pipe of tail, and under pipefail
# the whole test reads as "not found" although the line is there. Every round
# of the candidate timed out that way (exit 5, "tail: write error: Broken
# pipe" every five seconds). The rounds run here with the backend, the
# sampler and the drain stubbed; only the log and the detection are real.

ROUND_DRIVER = """
set -euo pipefail
# shellcheck disable=SC1090
. "${SS64_SCRIPT}"
sample() { :; }
drain() { :; }
backend_stop() { :; }
age_stamps() { :; }
backend_start() { cat "${BURST}" >> "${EXAPP_LOG}"; }
ROUND_TIMEOUT=8
one_round round1 rounds
"""


def run_round(tmp_path: Path, lines_after: int) -> subprocess.CompletedProcess[str]:
    """one_round on a log that gets the round line and lines_after sampler lines."""
    bash, _ = _tools()
    log = _write(tmp_path / "exapp.log", "INFO:findling:findling backend starting\n" * 40)
    diagnose = 'INFO:     127.0.0.1:41234 - "GET /diagnose?fileId=1042 HTTP/1.1" 200 OK\n'
    burst = _write(
        tmp_path / "burst.log",
        "INFO:findling.worker.reconcile:reconcile round walked, mounts=13 slices=13 seen=33 unchanged=33 "
        "stale=0 missing=0 given_up=0 checked=0 blocked=0\n" + diagnose * lines_after,
    )
    driver = _write(tmp_path / "round.sh", ROUND_DRIVER)
    state = tmp_path / "state"
    state.mkdir(exist_ok=True)
    env = {
        **os.environ,
        **_stubs(tmp_path),
        "SS64_LIBRARY": "1",
        "SS64_SCRIPT": SCRIPT.as_posix(),
        "EXAPP_LOG": log.as_posix(),
        "BURST": burst.as_posix(),
        "STATE_DIR": state.as_posix(),
    }
    return subprocess.run(  # noqa: S603 - an argument list, our own driver
        [bash, driver.as_posix()],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
        cwd=REPO_ROOT,
        env=env,
    )


def test_a_round_is_found_behind_a_long_log(tmp_path: Path) -> None:
    # 30 000 sampler lines, about 2 MB after the round line: what the sampler
    # writes in a few minutes of CI.
    result = run_round(tmp_path, 30_000)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "round1: walked, 1 walked round line(s)" in result.stdout


def test_positive_control_a_round_on_a_short_log_is_found(tmp_path: Path) -> None:
    # A few lines after the round line fit into the pipe: found before and
    # after the change, so the long log above is what makes the difference.
    result = run_round(tmp_path, 5)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "round1: walked, 1 walked round line(s)" in result.stdout


# -- state.db of the released container, read on the runner (CI run 46928982399) -----------
#
# The container of 1.7.1 runs as uid 1000 and owns state.db; the runner is
# another uid. "sudo -u #1000 sqlite3" cannot even reach the file, because the
# home directory of the runner (RUNNER_TEMP lies below it) is private since
# Ubuntu 22.04 (actions/runner-images#6106): the catch-up mark was never read
# and the layout at 1.7.1 timed out (exit 11) although the container had
# finished it. sudo and the tools are stubbed here: only root passes the home.

STATEDB_SUDO = """#!/usr/bin/env bash
printf '%s\n' "$*" >> "${SUDO_CALLS}"
[ "${1:-}" = "-n" ] && shift
if [ "${1:-}" = "-u" ]; then
	case "${2:-}" in
		root | '#0') shift 2 ;;
		*)
			echo "Error: unable to open database file" >&2
			exit 1
			;;
	esac
fi
exec "$@"
"""


def run_ctl_statedb(tmp_path: Path) -> tuple[subprocess.CompletedProcess[str], str]:
    bash, _ = _tools()
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name, body in {
        "sudo": STATEDB_SUDO,
        "stat": "#!/usr/bin/env bash\necho 1000\n",
        "id": "#!/usr/bin/env bash\necho 1001\n",
        "sqlite3": '#!/usr/bin/env bash\necho "done"\n',
        "chown": "#!/usr/bin/env bash\nexit 0\n",
    }.items():
        _write(bin_dir / name, body).chmod(0o755)
    data = tmp_path / "findling-data"
    data.mkdir()
    _write(data / "state.db", "")
    _write(data / "state.db-wal", "")
    calls = tmp_path / "sudo.calls"
    env = {
        **os.environ,
        "PATH": f"{bin_dir.as_posix()}{os.pathsep}{os.environ.get('PATH', '')}",
        "DATA_DIR": data.as_posix(),
        "UP_DIR": (tmp_path / "up").as_posix(),
        "SUDO_CALLS": calls.as_posix(),
    }
    result = subprocess.run(  # noqa: S603 - an argument list, our own script
        [bash, UPGRADE_SCRIPT.as_posix(), "ctl", "statedb", "SELECT value FROM meta WHERE key = 'recheck_1_5_0';"],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
        cwd=REPO_ROOT,
        env=env,
    )
    return result, calls.read_text(encoding="utf-8") if calls.exists() else ""


def test_state_db_of_another_uid_is_read_past_the_private_home(tmp_path: Path) -> None:
    result, calls = run_ctl_statedb(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr + calls
    assert result.stdout.strip() == "done", result.stdout + result.stderr + calls
    # Root reads, and the journal it may leave goes back to the owner.
    assert "-n sqlite3 " in calls, calls
    assert "-n chown --reference=" in calls, calls


def test_a_failure_prints_the_whole_backend_log_without_the_sampler() -> None:
    # The last 300 lines were GET /diagnose only in run 46928982399.
    for job in (JOB, UPGRADE_JOB):
        steps = [s for s in _workflow()["jobs"][job]["steps"] if s.get("name") == "Everything the failure had to say"]
        assert len(steps) == 1, job
        run = str(steps[0]["run"])
        assert "grep -v 'GET /diagnose'" in run, job
        assert "tail -n 300" not in run, job
