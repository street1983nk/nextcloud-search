"""The gate over the restore probe script (plan 48-05, D-10 to D-13, PRUEF-08).

``scripts/ci/restore_probe.sh`` measures every restore situation of phase 48:
single files in the home, the Team Folder and the root jail, folders with
waiting delete rows, folders whose delete subtree job still waits, the reverse
order, a folder bigger than one band, a user without rights, the row and job
counts, the instance with files_trashbin off, and the reconcile as the net
under everything the waiting round lost. The probe must not shrink quietly
(D-12) and its evaluation must see every wrong number (D-13), so this module

* holds the default round and cell lists of the script against the lists of
  the plan, and proves on a staged copy that a missing entry is reported;
* runs the verdict round of the real script (ROUNDS=verdict) on a prepared
  ``verdicts.tsv``: the complete, matching table passes for all four
  combinations of RESTORE_EXPECT and GF_STATE, and every single deviation of
  the plan ends with exit 1 and names round and cell;
* holds the expectation table a second time, written out here from the plan
  and never read out of the script, so the counter-check does not use the
  pattern of the implementation;
* checks that the output of a verdict run carries neither the secret nor a
  path of the state directory.

A missing bash is a failure with a message, never a skip: this gate must not
sleep in CI (D-12).
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "ci" / "restore_probe.sh"

# The plan's lists (48-05-PLAN.md, interfaces), written out independently.
EXPECTED_ROUNDS = "signal setup base waiting reverse large outsider counts trashoff fallback verdict"
EXPECTED_CELLS = "home-file team-file jail-file home-folder-rows home-folder-job team-folder-rows team-folder-job"
CELLS = EXPECTED_CELLS.split()
COMBOS = [(e, g) for e in ("swallowed", "fixed") for g in ("event", "release")]

# -- the expectation table of the plan, base / waiting per cell ---------------


def expected_base(cell: str, gf: str) -> str:
    if cell in ("home-file", "home-folder-rows", "home-folder-job"):
        return "found"
    return "found" if gf == "event" else "lost"


def expected_waiting(cell: str, expect: str, gf: str) -> str:
    if expect == "swallowed":
        return "lost"
    if gf == "event":
        return "found"
    # fixed / release: the home heals through the lifted row, the job cells
    # heal through the discarded delete job, the rest has no event to lift with.
    if cell in ("home-file", "home-folder-rows", "home-folder-job", "team-folder-job"):
        return "found"
    return "lost"


def expected_lost_cells(expect: str, gf: str) -> set[str]:
    return {cell for cell in CELLS if expected_waiting(cell, expect, gf) == "lost"}


def job_rows_expected(cell: str, expect: str, gf: str) -> tuple[str, str | None]:
    """Rows and kind after the first run of the old delete job (-job cells)."""
    if expect == "fixed":
        if cell == "team-folder-job" and gf == "release":
            return ("0", None)
        return ("3", "content")
    return ("3", "delete")


# -- building a complete, matching verdicts.tsv ------------------------------


def _file_line(round_: str, cell: str, verdict: str, *, both: str | None = None) -> str:
    second = both or verdict
    if verdict == "found":
        before, after, rows = ("none", "content", "1")
        deleted, restored, tomb = ("1000", "1010", "0")
        if round_ == "waiting":
            before = "delete"
    else:
        if round_ == "base":
            before, after, rows = ("none", "none", "0")
        else:
            before, after, rows = ("delete", "delete", "1")
        deleted, restored, tomb = ("1000", "1010", "1020")
    return "\t".join([round_, cell, before, after, rows, deleted, restored, tomb, verdict, second])


def _folder_line(round_: str, cell: str, verdict: str, expect: str, gf: str) -> str:
    if round_ == "waiting" and cell.endswith("-job"):
        rows, kind = job_rows_expected(cell, expect, gf)
        after = kind or "none"
        before = "none"
    elif verdict == "found":
        before, after, rows = ("none", "content", "3")
        if round_ == "waiting":
            before = "delete"
    else:
        before, after, rows = ("none", "none", "0") if round_ == "base" else ("delete", "delete", "3")
    deleted, restored = ("1000", "1010")
    tomb = "0" if verdict == "found" else "1020"
    return "\t".join([round_, cell, before, after, rows, deleted, restored, tomb, verdict, verdict])


def good_table(expect: str, gf: str) -> list[str]:
    lines = []
    for round_ in ("base", "waiting"):
        for cell in CELLS:
            verdict = expected_base(cell, gf) if round_ == "base" else expected_waiting(cell, expect, gf)
            if cell.endswith(("-rows", "-job")):
                lines.append(_folder_line(round_, cell, verdict, expect, gf))
            else:
                lines.append(_file_line(round_, cell, verdict))
    for cell in ("home-file", "team-file"):
        lines.append(_file_line("reverse", cell, "lost"))
    after = "260" if expect == "fixed" else "0"
    lines.append("\t".join(["large", "home-large", "260", "260", after, "-", "-", "-", "-", "-"]))
    lines.append("\t".join(["outsider", "outsider", "0", "1", "1", "-", "-", "-", "-", "-"]))
    lines.append("\t".join(["counts", "counts", "1", "1", "1", "2", "-", "-", "-", "-"]))
    lines.append("\t".join(["trashoff", "trashoff", "ok", "0", "-", "-", "-", "-", "-", "-"]))
    lost = expected_lost_cells(expect, gf)
    if lost:
        for cell in sorted(lost):
            lines.append("\t".join(["fallback", cell, "found", "-", "-", "-", "-", "-", "-", "-"]))
    else:
        lines.append("\t".join(["fallback", "nothing-lost", "-", "-", "-", "-", "-", "-", "-", "-"]))
    return lines


# -- running the verdict round of the real script -----------------------------


def _bash() -> str:
    bash = shutil.which("bash")
    assert bash is not None, "bash is needed to run the verdict round; install it, do not skip"
    return bash


SECRET = "rp-gate-secret-1A2b"  # noqa: S105 - a test value whose ABSENCE in the output is the point


def run_verdict(
    expect: str,
    gf: str,
    lines: list[str],
    tmp: Path,
    env_extra: dict[str, str] | None = None,
) -> tuple[int, str]:
    state = tmp / f"state-{expect}-{gf}-{len(list(tmp.iterdir()))}"
    state.mkdir()
    (state / "verdicts.tsv").write_text("".join(line + "\n" for line in lines), encoding="utf-8", newline="\n")
    env = {
        "PATH": os.environ["PATH"],
        "RESTORE_EXPECT": expect,
        "GF_STATE": gf,
        "EXAPP_SECRET": SECRET,
        "ROUNDS": "verdict",
        "STATE_DIR": state.as_posix(),
        "NC_URL": "http://localhost:1",
        "OCC": "false",
        "SRC": ".",
    }
    env.update(env_extra or {})
    answer = subprocess.run(  # noqa: S603 - an argument list, never a shell
        [_bash(), SCRIPT.as_posix()],
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
        cwd=REPO_ROOT,
    )
    return answer.returncode, answer.stdout + answer.stderr


# -- the required inputs ------------------------------------------------------


def test_a_missing_or_unknown_expectation_ends_with_exit_2(tmp_path: Path) -> None:
    for env in (
        {"GF_STATE": "event"},
        {"RESTORE_EXPECT": "fixed"},
        {"RESTORE_EXPECT": "maybe", "GF_STATE": "event"},
        {"RESTORE_EXPECT": "fixed", "GF_STATE": "tarball"},
    ):
        answer = subprocess.run(  # noqa: S603 - an argument list, never a shell
            [_bash(), SCRIPT.as_posix()],
            env={"PATH": os.environ["PATH"], "EXAPP_SECRET": SECRET, **env},
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
            cwd=REPO_ROOT,
        )
        assert answer.returncode == 2, (env, answer.stdout, answer.stderr)


# -- the default lists --------------------------------------------------------


def default_list(text: str, name: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(f'{name}="${{{name}:-') and stripped.endswith('}"'):
            return stripped[len(f'{name}="${{{name}:-') : -2]
    raise AssertionError(f"the script has no default for {name}")


def list_findings(text: str) -> list[str]:
    findings = []
    if default_list(text, "ROUNDS") != EXPECTED_ROUNDS:
        findings.append("the default rounds are not the rounds of the plan")
    if default_list(text, "CELLS") != EXPECTED_CELLS:
        findings.append("the default cells are not the cells of the plan")
    return findings


def test_the_default_lists_carry_every_round_and_cell() -> None:
    assert list_findings(SCRIPT.read_text(encoding="utf-8")) == []


def test_a_copy_without_a_round_or_cell_is_reported() -> None:
    # Replaced in the default assignment and not in the header comment, which
    # spells out the same lists: the parser below reads the assignment alone.
    text = SCRIPT.read_text(encoding="utf-8")
    without_round = text.replace(f"ROUNDS:-{EXPECTED_ROUNDS}", f"ROUNDS:-{EXPECTED_ROUNDS.replace(' outsider', '')}", 1)
    without_cell = text.replace(f"CELLS:-{EXPECTED_CELLS}", f"CELLS:-{EXPECTED_CELLS.replace(' jail-file', '')}", 1)
    assert without_round != text
    assert without_cell != text

    assert list_findings(without_round) == ["the default rounds are not the rounds of the plan"]
    assert list_findings(without_cell) == ["the default cells are not the cells of the plan"]


# -- the complete table passes ------------------------------------------------


def test_the_complete_matching_table_passes_for_all_four_combinations(tmp_path: Path) -> None:
    for expect, gf in COMBOS:
        code, output = run_verdict(expect, gf, good_table(expect, gf), tmp_path)
        assert code == 0, (expect, gf, output)


# -- every deviation is named -------------------------------------------------


def _assert_deviation(tmp_path: Path, expect: str, gf: str, lines: list[str], *needles: str) -> None:
    code, output = run_verdict(expect, gf, lines, tmp_path)
    assert code == 1, (expect, gf, output)
    for needle in needles:
        assert needle in output, (needle, output)


def _swap(lines: list[str], round_: str, cell: str, line: str | None) -> list[str]:
    kept = [entry for entry in lines if not entry.startswith(f"{round_}\t{cell}\t")]
    if line is not None:
        kept.append(line)
    return kept


def test_every_cell_flipped_once_is_a_named_deviation(tmp_path: Path) -> None:
    for expect, gf in (("fixed", "event"), ("swallowed", "release")):
        for round_ in ("base", "waiting"):
            for cell in CELLS:
                want = expected_base(cell, gf) if round_ == "base" else expected_waiting(cell, expect, gf)
                flipped = "lost" if want == "found" else "found"
                if cell.endswith(("-rows", "-job")):
                    bad = _folder_line(round_, cell, flipped, expect, gf)
                else:
                    bad = _file_line(round_, cell, flipped)
                lines = _swap(good_table(expect, gf), round_, cell, bad)
                _assert_deviation(tmp_path, expect, gf, lines, f"{round_} {cell}")


def test_unclear_and_a_split_judgement_are_deviations(tmp_path: Path) -> None:
    lines = _swap(good_table("fixed", "event"), "base", "home-file", None)
    lines.append(_file_line("base", "home-file", "unclear"))
    _assert_deviation(tmp_path, "fixed", "event", lines, "base home-file")

    lines = _swap(good_table("fixed", "event"), "waiting", "home-file", None)
    lines.append(_file_line("waiting", "home-file", "found", both="lost"))
    _assert_deviation(tmp_path, "fixed", "event", lines, "waiting home-file")


def test_a_tombstone_older_than_the_restore_is_a_deviation(tmp_path: Path) -> None:
    # lost with deletedAt BEFORE the restore is the tombstone of the delete,
    # not of a swallowed restore (D-11); reverse carries the same rule.
    stale = "\t".join(["waiting", "team-file", "delete", "delete", "1", "1000", "1010", "1005", "lost", "lost"])
    lines = _swap(good_table("swallowed", "event"), "waiting", "team-file", stale)
    _assert_deviation(tmp_path, "swallowed", "event", lines, "waiting team-file")

    stale = "\t".join(["reverse", "home-file", "delete", "delete", "1", "1000", "1010", "1005", "lost", "lost"])
    lines = _swap(good_table("swallowed", "event"), "reverse", "home-file", stale)
    _assert_deviation(tmp_path, "swallowed", "event", lines, "reverse home-file")


def test_the_large_numbers_are_judged_exactly(tmp_path: Path) -> None:
    short = "\t".join(["large", "home-large", "260", "260", "259", "-", "-", "-", "-", "-"])
    lines = _swap(good_table("fixed", "event"), "large", "home-large", short)
    _assert_deviation(tmp_path, "fixed", "event", lines, "large home-large")

    one = "\t".join(["large", "home-large", "260", "260", "1", "-", "-", "-", "-", "-"])
    lines = _swap(good_table("swallowed", "event"), "large", "home-large", one)
    _assert_deviation(tmp_path, "swallowed", "event", lines, "large home-large")

    broken_control = "\t".join(["large", "home-large", "259", "260", "260", "-", "-", "-", "-", "-"])
    lines = _swap(good_table("fixed", "event"), "large", "home-large", broken_control)
    _assert_deviation(tmp_path, "fixed", "event", lines, "large home-large")


def test_the_outsider_numbers_are_judged_exactly(tmp_path: Path) -> None:
    for a, b, c in (("1", "1", "1"), ("0", "0", "1"), ("0", "1", "0")):
        bad = "\t".join(["outsider", "outsider", a, b, c, "-", "-", "-", "-", "-"])
        lines = _swap(good_table("fixed", "event"), "outsider", "outsider", bad)
        _assert_deviation(tmp_path, "fixed", "event", lines, "outsider outsider")


def test_the_counts_are_judged_exactly(tmp_path: Path) -> None:
    for a, b, c, d in (
        ("2", "1", "1", "2"),
        ("1", "2", "1", "2"),
        ("1", "1", "2", "2"),
        ("1", "1", "1", "1"),
    ):
        bad = "\t".join(["counts", "counts", a, b, c, d, "-", "-", "-", "-"])
        lines = _swap(good_table("fixed", "event"), "counts", "counts", bad)
        _assert_deviation(tmp_path, "fixed", "event", lines, "counts counts")


def test_the_job_cells_of_fixed_release_carry_their_reasons(tmp_path: Path) -> None:
    # team-folder-job has to be found with 0 rows after the first run of the
    # old delete job (the candidate discards it); team-folder-rows has to be
    # lost there. The flipped pair is the exact defect D-04/D-05 names.
    rows_kept = "\t".join(["waiting", "team-folder-job", "none", "delete", "3", "1000", "1010", "0", "found", "found"])
    lines = _swap(good_table("fixed", "release"), "waiting", "team-folder-job", rows_kept)
    _assert_deviation(tmp_path, "fixed", "release", lines, "waiting team-folder-job")

    flipped = _folder_line("waiting", "team-folder-rows", "found", "fixed", "release")
    lines = _swap(good_table("fixed", "release"), "waiting", "team-folder-rows", flipped)
    _assert_deviation(tmp_path, "fixed", "release", lines, "waiting team-folder-rows")


def test_the_fallback_set_has_to_match_exactly(tmp_path: Path) -> None:
    # One cell too many: fixed/event loses nothing, a healed cell is a lie.
    extra = good_table("fixed", "event")
    extra = [line for line in extra if not line.startswith("fallback\t")]
    extra.append("\t".join(["fallback", "team-file", "found", "-", "-", "-", "-", "-", "-", "-"]))
    _assert_deviation(tmp_path, "fixed", "event", extra, "fallback")

    # One cell too few: fixed/release has three lost cells, two lines lie.
    short = good_table("fixed", "release")
    short = [line for line in short if not line.startswith("fallback\tjail-file\t")]
    _assert_deviation(tmp_path, "fixed", "release", short, "fallback")


def test_a_missing_line_is_a_failure(tmp_path: Path) -> None:
    lines = _swap(good_table("fixed", "event"), "waiting", "jail-file", None)
    _assert_deviation(tmp_path, "fixed", "event", lines, "waiting jail-file")


def test_a_judgement_that_is_neither_found_nor_lost_is_a_failure(tmp_path: Path) -> None:
    garbled = _file_line("base", "home-file", "foundish")
    lines = _swap(good_table("fixed", "event"), "base", "home-file", garbled)
    _assert_deviation(tmp_path, "fixed", "event", lines, "base home-file")


def test_two_deviations_are_both_named(tmp_path: Path) -> None:
    lines = good_table("fixed", "event")
    lines = _swap(lines, "base", "home-file", _file_line("base", "home-file", "lost"))
    lines = _swap(lines, "waiting", "team-file", _file_line("waiting", "team-file", "lost"))
    _assert_deviation(tmp_path, "fixed", "event", lines, "base home-file", "waiting team-file")


# -- the output stays silent about content ------------------------------------


def test_the_output_names_no_secret_and_no_state_path(tmp_path: Path) -> None:
    code, output = run_verdict("fixed", "event", good_table("fixed", "event"), tmp_path)

    assert code == 0
    assert SECRET not in output
    assert tmp_path.as_posix() not in output
