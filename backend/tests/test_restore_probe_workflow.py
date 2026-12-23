"""The gate over the restore probe workflow (plan 48-04, D-12, PRUEF-08).

``.github/workflows/restore-probe.yml`` runs ``scripts/ci/restore_probe.sh``
on stable33, stable34 and stable35, each against both pinned groupfolders
states (event and release). The workflow only proves something while it stays
whole: all six legs, no if and no continue-on-error on the probe step, the
default rounds and cells of the script, and the pinned states of
setup-test-nc. D-12 forbids every quiet way of shrinking the probe, so the
findings function below reports each one, and the four staged broken copies
are the red proof that it does.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "restore-probe.yml"
JOB = "restore-probe"

# One leg per server line and groupfolders state; stable35 needs PHP 8.3.
EXPECTED_LEGS = {
    ("stable33", "8.2", "event"),
    ("stable33", "8.2", "release"),
    ("stable34", "8.2", "event"),
    ("stable34", "8.2", "release"),
    ("stable35", "8.3", "event"),
    ("stable35", "8.3", "release"),
}

EXPECTED_PATHS = {
    "php/lib/**",
    "backend/src/findling/worker/**",
    "scripts/ci/restore_probe.sh",
    "scripts/ci/shared_storage_64.sh",
    ".github/actions/setup-test-nc/**",
    ".github/workflows/restore-probe.yml",
}


def _document() -> dict[str, Any]:
    loaded = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


def _triggers(document: dict[str, Any]) -> dict[str, Any]:
    # YAML 1.1 reads a bare ``on`` key as the boolean true.
    keyed: dict[Any, Any] = document
    on = keyed.get("on", keyed.get(True))
    assert isinstance(on, dict)
    return on


def workflow_findings(document: dict[str, Any]) -> list[str]:
    """Every way this workflow has quietly shrunk, one line each."""
    findings: list[str] = []

    if document.get("permissions") != {"contents": "read"}:
        findings.append("permissions are not contents: read alone")
    if "concurrency" in document:
        findings.append("a concurrency group would let a push cancel a running measurement")

    triggers = _triggers(document)
    push = triggers.get("push", {})
    if push.get("branches") != ["main"]:
        findings.append("the push trigger does not run on main alone")
    if set(push.get("paths", [])) != EXPECTED_PATHS:
        findings.append("the push paths are not exactly the files the probe depends on")
    inputs = triggers.get("workflow_dispatch", {}).get("inputs", {})
    if inputs.get("findling_ref", {}).get("default") != "":
        findings.append("findling_ref does not default to the running commit")
    if inputs.get("expect", {}).get("options") != ["fixed", "swallowed"]:
        findings.append("expect does not offer fixed and swallowed")
    if inputs.get("expect", {}).get("default") != "fixed":
        findings.append("expect does not default to fixed")

    job = document.get("jobs", {}).get(JOB)
    if not isinstance(job, dict):
        findings.append(f"there is no job named {JOB}")
        return findings
    if "concurrency" in job:
        findings.append("a job concurrency group would let a push cancel a running measurement")
    if job.get("timeout-minutes") != 90:
        findings.append("the job has no 90 minute ceiling")
    strategy = job.get("strategy", {})
    if strategy.get("fail-fast") is not False:
        findings.append("fail-fast is not false, one red leg would hide the others")
    legs = {
        (entry.get("server-version"), entry.get("php-version"), entry.get("gf-state"))
        for entry in strategy.get("matrix", {}).get("include", [])
    }
    if legs != EXPECTED_LEGS:
        findings.append("the matrix is not the six legs of stable33, stable34 and stable35 against event and release")

    steps = job.get("steps", [])
    checkouts = {
        str(step.get("with", {}).get("path", "")): step.get("with", {})
        for step in steps
        if str(step.get("uses", "")).startswith("actions/checkout@")
    }
    if len(checkouts) != 3:
        findings.append("the job does not make exactly three checkouts")
    if checkouts.get("findling-src", {}).get("ref") != "${{ inputs.findling_ref || github.sha }}":
        findings.append("the app halves do not come from findling_ref")
    if "ref" in checkouts.get("findling-harness", {}):
        findings.append("the harness does not come from the commit that runs this workflow")
    if not all(options.get("persist-credentials") is False for options in checkouts.values()):
        findings.append("a checkout keeps its credentials")

    setup = [step for step in steps if str(step.get("uses", "")).endswith("/setup-test-nc")]
    if len(setup) != 1:
        findings.append("the job does not call setup-test-nc exactly once")
    else:
        with_block = setup[0].get("with", {})
        if with_block.get("install-groupfolders") != "true":
            findings.append("setup-test-nc does not install groupfolders")
        if with_block.get("groupfolders-pin") != "${{ matrix.gf-state }}":
            findings.append("setup-test-nc does not pin groupfolders to the state of the leg")

    probes = [step for step in steps if "restore_probe.sh" in str(step.get("run", ""))]
    if len(probes) != 1:
        findings.append("the job does not run the probe exactly once")
        return findings
    probe = probes[0]
    if probe.get("run", "").strip() != "bash findling-harness/scripts/ci/restore_probe.sh":
        findings.append("the probe step does not run the script of the harness checkout")
    if "if" in probe:
        findings.append("the probe step carries an if and can be skipped")
    if "continue-on-error" in probe:
        findings.append("the probe step carries continue-on-error and cannot fail the job")
    env = probe.get("env", {})
    if env.get("RESTORE_EXPECT") != "${{ inputs.expect || 'fixed' }}":
        findings.append("the probe step does not hand expect to RESTORE_EXPECT")
    if env.get("GF_STATE") != "${{ matrix.gf-state }}":
        findings.append("the probe step does not hand the leg state to GF_STATE")
    if env.get("OCC") != "./occ":
        findings.append("the probe step does not set OCC")
    for narrowed in ("ROUNDS", "CELLS"):
        if narrowed in env:
            findings.append(f"the probe step narrows the probe by setting {narrowed}")

    return findings


# -- the real workflow -------------------------------------------------------


def test_the_workflow_is_whole() -> None:
    assert workflow_findings(_document()) == []


# -- staged broken copies: the gate has to report what it judges --------------


def _probe_step(document: dict[str, Any]) -> dict[str, Any]:
    for step in document["jobs"][JOB]["steps"]:
        if "restore_probe.sh" in str(step.get("run", "")):
            step_dict: dict[str, Any] = step
            return step_dict
    raise AssertionError("the staged copy lost its probe step")


def test_a_copy_without_one_leg_is_reported() -> None:
    staged = copy.deepcopy(_document())
    staged["jobs"][JOB]["strategy"]["matrix"]["include"].pop()

    findings = workflow_findings(staged)

    assert len(findings) == 1
    assert "six legs" in findings[0]


def test_a_copy_with_continue_on_error_is_reported() -> None:
    staged = copy.deepcopy(_document())
    _probe_step(staged)["continue-on-error"] = True

    findings = workflow_findings(staged)

    assert len(findings) == 1
    assert "continue-on-error" in findings[0]


def test_a_copy_that_narrows_the_rounds_is_reported() -> None:
    staged = copy.deepcopy(_document())
    _probe_step(staged)["env"]["ROUNDS"] = "verdict"

    findings = workflow_findings(staged)

    assert len(findings) == 1
    assert "ROUNDS" in findings[0]


def test_a_copy_without_the_groupfolders_pin_is_reported() -> None:
    staged = copy.deepcopy(_document())
    for step in staged["jobs"][JOB]["steps"]:
        if str(step.get("uses", "")).endswith("/setup-test-nc"):
            del step["with"]["groupfolders-pin"]

    findings = workflow_findings(staged)

    assert len(findings) == 1
    assert "pin" in findings[0]
