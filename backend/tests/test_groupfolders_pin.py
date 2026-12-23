"""The pinned groupfolders states of the restore probe (plan 48-04, D-10, D-12).

The CI probe of phase 48 claims "with THIS groupfolders the restore behaves
like THAT", so the state has to be fixed: ``event`` is the branch head commit
that sends ``NodeRestoredEvent`` (measured in 48-MESSUNG.md on 2026-12-23),
``release`` is the published tarball that only fires the legacy hook. A new
groupfolders release must move neither, otherwise the red control of the probe
turns green on its own (D-12). The tables below are written out here a second
time, independently of the action, so the guard does not read its expectation
out of the thing it judges.

The check step of the action is executed with bash on valid and invalid
values; a missing bash is a failure with a message, never a skip (D-12: this
guard must not sleep in CI).
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
ACTION = REPO_ROOT / ".github" / "actions" / "setup-test-nc" / "action.yml"

# The branch head commits that send the event, one per server line, read from
# nextcloud/groupfolders on 2026-12-23 (48-MESSUNG.md, "Signale je Version").
EVENT_COMMITS = {
    "stable33": "ee4447ac20f78ed572fd37e0856129f5648783f5",
    "stable34": "df8b7e9a31004c808d35388ac8b1ba7a9dd3ede3",
    "stable35": "ae94cacc8ca51f97d7d264a8372981aefbfbbab4",
}

# The published releases that only fire the hook, with the sha256 of their
# tarball from nextcloud-releases/groupfolders, measured on 2026-12-23.
RELEASE_TAGS = {
    "stable33": (
        "v21.0.17",
        "195d5740e36dc9639252ecf4f92d6cf01eeab54e7e050c975fb72918007ad170",
    ),
    "stable34": (
        "v22.0.8",
        "627c5f0f360c036d2c51ec5cec6a15b800b151338beba215e2ef76334832a01b",
    ),
    "stable35": (
        "v23.0.3",
        "51311ad40b97d7c12495b865a5e2da7c83d690ecb1cceaa0cd0633be43c076e3",
    ),
}


def _bash() -> str:
    bash = shutil.which("bash")
    assert bash is not None, "bash is needed to execute the check step; install it, do not skip"
    return bash


def _action() -> dict[str, Any]:
    loaded = yaml.safe_load(ACTION.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


def _steps() -> list[dict[str, Any]]:
    steps = _action()["runs"]["steps"]
    assert isinstance(steps, list)
    return steps


def _step(name: str) -> dict[str, Any]:
    for step in _steps():
        if step.get("name") == name:
            return step
    raise AssertionError(f"the action has no step named {name!r}")


def _check_step_run(
    pin: str,
    server_version: str = "stable34",
    install_groupfolders: str = "true",
) -> int:
    """The exit code of the real check step, run with bash on given values."""
    run = _step("Check the inputs this action branches on")["run"]
    env = {
        "REGISTER_EXAPP": "true",
        "INSTALL_GROUPFOLDERS": install_groupfolders,
        "NEXTCLOUD_HOST": "localhost",
        "DATABASE": "sqlite",
        "SERVER_VERSION": server_version,
        "GROUPFOLDERS_PIN": pin,
    }
    answer = subprocess.run(  # noqa: S603 - an argument list, never a shell
        [_bash(), "-c", run],
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    return answer.returncode


# -- the input and its tables -----------------------------------------------


def test_the_new_input_exists_and_defaults_to_the_old_behaviour() -> None:
    inputs = _action()["inputs"]
    assert "groupfolders-pin" in inputs, "the action has no groupfolders-pin input"
    assert inputs["groupfolders-pin"]["default"] == ""
    assert inputs["groupfolders-pin"]["required"] is False


def test_the_install_step_keeps_the_store_first_path_for_an_empty_pin() -> None:
    run = _step("Install the Team folders app")["run"]
    # The today path, word for word: store first, then the fallback table.
    assert "./occ app:install groupfolders --force" in run
    assert "stable35) tag='v23.0.2' ;;" in run


def test_the_event_table_pins_the_three_full_commits() -> None:
    run = _step("Install the Team folders app")["run"]
    for version, commit in EVENT_COMMITS.items():
        assert len(commit) == 40
        assert all(c in "0123456789abcdef" for c in commit)
        assert f"{version}) commit='{commit}' ;;" in run, f"the event table does not pin {version} to {commit}"
    # A pinned fetch that is not compared is not a pin.
    assert " fetch --depth 1" in run
    assert "rev-parse FETCH_HEAD" in run
    assert 'if [ "${fetched}" != "${commit}" ]; then' in run


def test_the_release_table_pins_the_three_tarballs_with_their_sha256() -> None:
    run = _step("Install the Team folders app")["run"]
    for version, (tag, sha) in RELEASE_TAGS.items():
        assert len(sha) == 64
        assert all(c in "0123456789abcdef" for c in sha)
        assert f"{version}) tag='{tag}' sum='{sha}' ;;" in run, (
            f"the release table does not pin {version} to {tag} with its sha256"
        )
    assert "sha256sum -c" in run, "the tarball is not checked against its sha256"


def test_a_changed_tarball_fails_the_sha256_check_the_step_uses() -> None:
    # The exact mechanism of the step, on a matching and on an altered file:
    # echo "<sum>  <file>" | sha256sum -c - has to pass and then fail.
    with tempfile.TemporaryDirectory() as tmp:
        tarball = Path(tmp) / "groupfolders.tar.gz"
        tarball.write_bytes(b"the pinned bytes")
        sum_ok = hashlib.sha256(tarball.read_bytes()).hexdigest()

        def check(expected: str) -> int:
            answer = subprocess.run(  # noqa: S603 - an argument list, never a shell
                [_bash(), "-c", f'echo "{expected}  {tarball.as_posix()}" | sha256sum -c -'],
                capture_output=True,
                text=True,
                check=False,
                timeout=60,
            )
            return answer.returncode

        assert check(sum_ok) == 0
        tarball.write_bytes(b"other bytes entirely")
        assert check(sum_ok) != 0


# -- the check step, executed -----------------------------------------------


def test_the_check_step_accepts_the_three_valid_pins() -> None:
    assert _check_step_run("") == 0
    assert _check_step_run("event") == 0
    assert _check_step_run("release") == 0


def test_the_check_step_refuses_an_unknown_pin_value() -> None:
    assert _check_step_run("tarball") == 1


def test_the_check_step_refuses_a_pin_for_an_unknown_server_version() -> None:
    # Without a pin any server version passes this step (today's behaviour);
    # with one, only the three pinned lines may run.
    assert _check_step_run("", server_version="stable32") == 0
    assert _check_step_run("event", server_version="stable32") == 1


def test_the_check_step_refuses_a_pin_without_install_groupfolders() -> None:
    assert _check_step_run("event", install_groupfolders="false") == 1
