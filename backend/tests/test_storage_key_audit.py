"""Gate against queries keyed by storage_id that nobody checked (IDX-15, issue #64).

Issue #64 was a class of mistakes, not a line. The reconcile asked "which known
files of this storage did the page not carry", while the page only carried the
files under the root of one mount; on a storage with ten team folders every
file of the other nine read as deleted. The same coarse key sat in the shared
bookmark of the walk and in the counters of the coverage. Phase 47 went through
every place that keys files, bookmarks, counters or exclusions by storage_id
alone and wrote the result into
``.planning/phases/47-findling-1-7-2/47-PRUEFLISTE.md``: fixed with a test, or
harmless with a reason.

This gate keeps that list closed. It reads three sources and reports every
place that keys by storage_id:

1. ``store/repo.py``: every string literal (module constant or inline in a
   method, f-strings included, docstrings left out) whose SQL filters, joins or
   conflicts on storage_id.
2. ``php/lib``: every query builder predicate on ``storage_id`` or on the
   filecache column ``storage``, and every primary key or index that starts
   with storage_id alone, named by file and method.
3. ``store/schema.sql``: every table whose primary key is storage_id alone.

Each place is a finding ``(owner, rooted)``. ``rooted`` says whether the same
statement (Python, schema) or the same method (PHP) names root_id as well, so a
statement that loses its root key changes its fingerprint and turns the gate
red even when its name stays. Every finding has to be on ``ACCEPTED`` with the
number of its row in the checklist; a new place is red until somebody checked
it, wrote the row and added it here. An entry that no longer matches anything
is red as well, so the list cannot rot into a list of names that do not exist.

The self tests at the end stage the ways of breaking it: a new module constant
``_NEW_SQL`` with ``WHERE storage_id = ?``, the same inline in a method, a new
PHP predicate, a new table keyed by storage alone, a statement that lost its
root key, and a stale entry. Each has to be reported, and a clean sample has to
stay silent. A gate whose only assertion is "the tree is clean" stays green on
the day somebody empties its body.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
REPO_PY = REPO_ROOT / "backend" / "src" / "findling" / "store" / "repo.py"
SCHEMA_SQL = REPO_ROOT / "backend" / "src" / "findling" / "store" / "schema.sql"
PHP_LIB = REPO_ROOT / "php" / "lib"
CHECKLIST = ".planning/phases/47-findling-1-7-2/47-PRUEFLISTE.md"

# SQL that keys rows by storage_id: a comparison (but not the SET of an upsert,
# which assigns and does not select), a membership, or a conflict target.
_SQL_KEY = re.compile(
    r"\bstorage_id\s*(?:=(?!\s*excluded\.)|IN\b|NOT\s+IN\b)|CONFLICT\s*\(\s*storage_id\b",
    re.IGNORECASE,
)
# A query builder predicate on storage_id or on the filecache column storage,
# with or without a table alias, the column possibly on the next line.
_PHP_PREDICATE = re.compile(r"expr\(\)\s*->\s*\w+\(\s*'(?:\w+\.)?storage(?:_id)?'")
# A key or an index that is storage_id alone.
_PHP_STORAGE_KEY = re.compile(r"(?:setPrimaryKey|addIndex|addUniqueIndex)\(\s*\[\s*'storage_id'\s*\]")
_PHP_FUNCTION = re.compile(r"\bfunction\s+(\w+)\s*\(")
_SCHEMA_TABLE = re.compile(r"CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+(\w+)\s*\((.*?)\)\s*(?:WITHOUT\s+ROWID\s*)?;", re.S)
_SCHEMA_STORAGE_KEY = re.compile(r"\bstorage_id\s+INTEGER\s+PRIMARY\s+KEY\b", re.IGNORECASE)


@dataclass(frozen=True, order=True)
class Finding:
    """One place that keys by storage_id, and whether it names root_id too."""

    owner: str
    rooted: bool


# Every finding of today, checked one by one in the checklist. The comment is
# the row number in CHECKLIST; the reason lives there, not here.
ACCEPTED: dict[Finding, str] = {
    # store/repo.py
    Finding("repo.py::_RECORD_MOUNT_SQL", rooted=True): "47-PRUEFLISTE #7",
    Finding("repo.py::_GONE_IN_RANGE_SQL", rooted=False): "47-PRUEFLISTE #1",
    Finding("repo.py::_GONE_IN_RANGE_ROOTED_SQL", rooted=True): "47-PRUEFLISTE #1",
    Finding("repo.py::_RECONCILE_CURSOR_SQL", rooted=True): "47-PRUEFLISTE #3",
    Finding("repo.py::_SET_RECONCILE_CURSOR_SQL", rooted=True): "47-PRUEFLISTE #3",
    Finding("repo.py::_LIVING_IN_STORAGES_SQL", rooted=False): "47-PRUEFLISTE #12",
    Finding("repo.py::_INDEXED_IN_STORAGES_SQL", rooted=False): "47-PRUEFLISTE #12",
    Finding("repo.py::_EMBEDDED_IN_STORAGES_SQL", rooted=False): "47-PRUEFLISTE #12",
    Finding("repo.py::_LIVING_FILE_IDS_SQL", rooted=False): "47-PRUEFLISTE #8",
    Finding("repo.py::_MARK_VANISHED_SQL", rooted=False): "47-PRUEFLISTE #9",
    Finding("repo.py::_FIRST_MISSING_SQL", rooted=False): "47-PRUEFLISTE #9",
    Finding("repo.py::_FORGET_STORAGE_RECONCILE_SQL", rooted=False): "47-PRUEFLISTE #6",
    Finding("repo.py::_FORGET_MOUNT_RECONCILE_SQL", rooted=True): "47-PRUEFLISTE #6",
    Finding("repo.py::_FORGET_STORAGE_MOUNTS_SQL", rooted=False): "47-PRUEFLISTE #7",
    Finding("repo.py::_FORGET_STORAGE_VANISHED_SQL", rooted=False): "47-PRUEFLISTE #9",
    Finding("repo.py::Store.clear_vanished", rooted=False): "47-PRUEFLISTE #9",
    Finding("repo.py::_COVERAGE_SETS", rooted=False): "47-PRUEFLISTE #12",
    Finding("repo.py::_COVERAGE_SQL", rooted=False): "47-PRUEFLISTE #12",
    # store/schema.sql
    Finding("schema.sql::reconcile", rooted=False): "47-PRUEFLISTE #3",
    Finding("schema.sql::mounts", rooted=True): "47-PRUEFLISTE #7",
    Finding("schema.sql::vanished_storages", rooted=False): "47-PRUEFLISTE #9",
    # php/lib
    # The counters of 1.7.1, keyed by storage: open on purpose (E-47-12, issue).
    Finding("Service/ScanStatsService.php::beginStorage", rooted=False): "47-PRUEFLISTE #13",
    Finding("Service/ScanStatsService.php::add", rooted=False): "47-PRUEFLISTE #13",
    Finding("Service/ScanStatsService.php::finishStorage", rooted=False): "47-PRUEFLISTE #13",
    Finding("Service/ScanStatsService.php::replaceStorage", rooted=False): "47-PRUEFLISTE #13",
    Finding("Service/ScanStatsService.php::forStorage", rooted=False): "47-PRUEFLISTE #13",
    Finding("Service/ScanStatsService.php::rowsOf", rooted=False): "47-PRUEFLISTE #24",
    Finding("Service/StorageService.php::excludedStorageIds", rooted=False): "47-PRUEFLISTE #18",
    Finding("Service/StorageService.php::resolveHashed", rooted=False): "47-PRUEFLISTE #23",
    Finding("Service/StorageService.php::deselected", rooted=False): "47-PRUEFLISTE #18",
    Finding("Service/FileStateService.php::countByReason", rooted=False): "47-PRUEFLISTE #22",
    Finding("Service/FileStateService.php::countByReasonPerStorage", rooted=False): "47-PRUEFLISTE #22",
    Finding("Service/FileStateService.php::phpOnlyRows", rooted=False): "47-PRUEFLISTE #22",
    Finding("Service/FileStateService.php::heldWithoutVerdict", rooted=False): "47-PRUEFLISTE #22",
    Finding("Migration/Version001000Date20260903000000.php::changeSchema", rooted=False): "47-PRUEFLISTE #13",
}


def _docstring_ids(tree: ast.AST) -> set[int]:
    """The ids of the string nodes that are docstrings or bare expressions."""
    return {
        id(node.value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)
    }


def _string_of(node: ast.AST) -> str | None:
    """The text of a string literal or of the literal parts of an f-string."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(
            part.value for part in node.values if isinstance(part, ast.Constant) and isinstance(part.value, str)
        )
    return None


def _owners(tree: ast.Module) -> list[tuple[str, ast.AST]]:
    """Every module constant and every function (Class.method), with its node."""
    owners: list[tuple[str, ast.AST]] = []
    for statement in tree.body:
        if isinstance(statement, ast.Assign):
            names = [target.id for target in statement.targets if isinstance(target, ast.Name)]
            owners.extend((name, statement.value) for name in names)
        elif isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name):
            if statement.value is not None:
                owners.append((statement.target.id, statement.value))
        elif isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
            owners.append((statement.name, statement))
        elif isinstance(statement, ast.ClassDef):
            owners.extend(
                (f"{statement.name}.{member.name}", member)
                for member in statement.body
                if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef))
            )
    return owners


def python_findings(source: str, label: str = "repo.py") -> set[Finding]:
    """The places of one Python module whose SQL keys rows by storage_id."""
    tree = ast.parse(source)
    skipped = _docstring_ids(tree)
    found: set[Finding] = set()
    for owner, node in _owners(tree):
        for inner in ast.walk(node):
            if id(inner) in skipped:
                continue
            text = _string_of(inner)
            if text is None or not _SQL_KEY.search(text):
                continue
            found.add(Finding(f"{label}::{owner}", rooted=re.search(r"\broot_id\b", text) is not None))
    return found


def schema_findings(source: str, label: str = "schema.sql") -> set[Finding]:
    """The tables whose primary key is storage_id alone."""
    without_comments = re.sub(r"--[^\n]*", "", source)
    return {
        Finding(f"{label}::{match.group(1)}", rooted=re.search(r"\broot_id\b", match.group(2)) is not None)
        for match in _SCHEMA_TABLE.finditer(without_comments)
        if _SCHEMA_STORAGE_KEY.search(match.group(2))
    }


def _without_php_comments(source: str) -> str:
    """The source with comment lines blanked, line count kept."""
    lines = []
    for line in source.splitlines():
        stripped = line.lstrip()
        lines.append("" if stripped.startswith(("//", "*", "/*", "#")) else line)
    return "\n".join(lines)


def php_findings(source: str, label: str) -> set[Finding]:
    """The methods of one PHP file that key a query or a table by storage."""
    text = _without_php_comments(source)
    functions = [(match.start(), match.group(1)) for match in _PHP_FUNCTION.finditer(text)]
    found: set[Finding] = set()
    for pattern in (_PHP_PREDICATE, _PHP_STORAGE_KEY):
        for match in pattern.finditer(text):
            before = [(start, name) for start, name in functions if start < match.start()]
            if not before:
                found.add(Finding(f"{label}::<file>", rooted=False))
                continue
            start, name = before[-1]
            following = [other for other, _ in functions if other > start]
            body = text[start : following[0] if following else len(text)]
            found.add(Finding(f"{label}::{name}", rooted=re.search(r"\broot_id\b", body) is not None))
    return found


def tree_findings() -> set[Finding]:
    """Every finding of the tree as it is today."""
    found = python_findings(REPO_PY.read_text(encoding="utf-8"))
    found |= schema_findings(SCHEMA_SQL.read_text(encoding="utf-8"))
    for path in sorted(PHP_LIB.rglob("*.php")):
        label = path.relative_to(PHP_LIB).as_posix()
        found |= php_findings(path.read_text(encoding="utf-8"), label)
    return found


def audit(found: set[Finding], accepted: dict[Finding, str]) -> list[str]:
    """Every difference between the tree and the checked list, as a message."""
    messages = [
        f"{finding.owner} (rooted={finding.rooted}) keys by storage_id and is not on the checklist; "
        f"check it, add a row to {CHECKLIST} and an entry to ACCEPTED"
        for finding in sorted(found - set(accepted))
    ]
    messages.extend(
        f"{finding.owner} (rooted={finding.rooted}) is on ACCEPTED ({accepted[finding]}) "
        f"but matches nothing any more; update {CHECKLIST} and ACCEPTED"
        for finding in sorted(set(accepted) - found)
    )
    return messages


def test_every_storage_keyed_place_is_on_the_checklist() -> None:
    assert audit(tree_findings(), ACCEPTED) == []


def test_every_accepted_entry_names_a_row_of_the_checklist() -> None:
    for finding, row in ACCEPTED.items():
        assert re.fullmatch(r"47-PRUEFLISTE #\d+", row), finding


def test_the_gate_reads_every_source_it_names() -> None:
    # A path that moved would make every scan empty and every check above vacuous.
    found = tree_findings()
    assert any(finding.owner.startswith("repo.py::") for finding in found)
    assert any(finding.owner.startswith("schema.sql::") for finding in found)
    assert any(finding.owner.startswith("Service/") for finding in found)


# -- self tests: each way of breaking the rule has to be reported ------------

_CLEAN_PY = '''
"""A module docstring that names WHERE storage_id = ? and is no query."""
from typing import Final

_OLD_SQL: Final = "SELECT file_id FROM files WHERE storage_id = ? AND root_id = ?"
_UPSERT_SQL: Final = """
INSERT INTO files (storage_id) VALUES (?)
ON CONFLICT(file_id) DO UPDATE SET storage_id = excluded.storage_id
"""
'''

# The samples are joined, not concatenated: they are text for the scanner, and
# the rule against SQL built from strings is about queries that run.
_NEW_CONSTANT = '_NEW_SQL: Final = "SELECT file_id FROM files WHERE storage_id = ?"\n'
_NEW_METHOD = (
    "class Store:\n",
    "    def count(self, ids):\n",
    "        marks = ','.join('?' * len(ids))\n",
    '        return self._conn.execute(f"SELECT COUNT(*) FROM files WHERE storage_id IN ({marks})", ids)\n',
)


def test_a_clean_sample_reports_only_what_it_holds() -> None:
    assert python_findings(_CLEAN_PY) == {Finding("repo.py::_OLD_SQL", rooted=True)}


def test_a_new_module_constant_keyed_by_storage_is_reported() -> None:
    source = "".join((_CLEAN_PY, _NEW_CONSTANT))
    accepted = {Finding("repo.py::_OLD_SQL", rooted=True): "47-PRUEFLISTE #1"}
    messages = audit(python_findings(source), accepted)
    assert len(messages) == 1
    assert "repo.py::_NEW_SQL (rooted=False)" in messages[0]
    assert CHECKLIST in messages[0]


def test_an_inline_query_in_a_method_is_reported() -> None:
    source = "".join((_CLEAN_PY, *_NEW_METHOD))
    assert Finding("repo.py::Store.count", rooted=False) in python_findings(source)


def test_a_statement_that_lost_its_root_key_is_reported() -> None:
    # The fingerprint of the bookmark of 1.7.1: same name, no root_id.
    source = '_RECONCILE_CURSOR_SQL = "SELECT after_file_id FROM reconcile WHERE storage_id = ?"\n'
    accepted = {Finding("repo.py::_RECONCILE_CURSOR_SQL", rooted=True): "47-PRUEFLISTE #3"}
    messages = audit(python_findings(source), accepted)
    assert any("_RECONCILE_CURSOR_SQL (rooted=False) keys by storage_id" in message for message in messages)
    assert any("matches nothing any more" in message for message in messages)


def test_a_new_php_predicate_on_storage_is_reported() -> None:
    source = """<?php
class NewCounter {
    /** eq('storage_id' in a comment is no query. */
    public function forStorage(int $storageId): void {
        $qb->where($qb->expr()->eq(
            'storage_id', $qb->createNamedParameter($storageId)));
    }
    public function forFiles(array $ids): void {
        $qb->where($qb->expr()->in('fc.storage', $qb->createNamedParameter($ids)));
    }
    public function clean(): void {
        $qb->where($qb->expr()->eq('file_id', 1));
    }
}
"""
    assert php_findings(source, "Service/NewCounter.php") == {
        Finding("Service/NewCounter.php::forStorage", rooted=False),
        Finding("Service/NewCounter.php::forFiles", rooted=False),
    }


def test_a_php_table_keyed_by_storage_alone_is_reported() -> None:
    source = """<?php
class Version9 {
    public function changeSchema(): void {
        $table->setPrimaryKey(['storage_id'], 'x_id');
    }
    public function other(): void {
        $table->setPrimaryKey(['storage_id', 'root_id'], 'y_id');
    }
}
"""
    assert php_findings(source, "Migration/Version9.php") == {
        Finding("Migration/Version9.php::changeSchema", rooted=False),
    }


def test_a_new_table_keyed_by_storage_alone_is_reported() -> None:
    source = """
-- storage_id INTEGER PRIMARY KEY in a comment is no table
CREATE TABLE IF NOT EXISTS by_mount (
    storage_id INTEGER NOT NULL,
    root_id    INTEGER NOT NULL,
    PRIMARY KEY (storage_id, root_id)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS by_storage (
    storage_id INTEGER PRIMARY KEY,
    seen       INTEGER NOT NULL DEFAULT 0
);
"""
    assert schema_findings(source) == {Finding("schema.sql::by_storage", rooted=False)}


def test_a_stale_entry_is_reported() -> None:
    accepted = {Finding("repo.py::_GONE_SQL", rooted=False): "47-PRUEFLISTE #1"}
    expected = (
        "repo.py::_GONE_SQL (rooted=False) is on ACCEPTED (47-PRUEFLISTE #1) "
        f"but matches nothing any more; update {CHECKLIST} and ACCEPTED"
    )
    assert audit(set(), accepted) == [expected]
