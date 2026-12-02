"""The uninstall gate: a disable of this app must never remove anything.

Nextcloud executes ``repair-steps/uninstall`` inside ``AppManager::disableApp()``,
so the uninstall step of this app is reached by every disable and not only by a
removal. ``docs/uninstall.md`` carries the measurement of that on a running
instance. The consequence is the intent mark, and the consequence of the intent
mark is this gate: the separation between "switched off" and "removed" lives in
the order of a handful of lines, and an order is exactly the kind of property
that goes missing in a refactoring without anybody noticing.

What is pinned here, and why each of them would be silent damage:

- The intent is asked before anything is delegated. Turn that around and every
  admin who disables the search for a night loses the exclusion rules, the size
  cap, the coverage counters and the queue.
- The step holds no removal of its own, so there is one routine and not two
  truths about what uninstalling means.
- The step catches everything and never breaks off, because a repair step that
  fails takes the whole operation down with it.
- Every removal of a table is preceded by an existence check, because the step
  runs again and again and possibly before the migrations ever ran.
- The app config goes last, because it carries "enabled", "installed_version"
  and the mark itself.
- The table names come out of the constants that create them and never as a
  literal, so a rename cannot leave this routine pointing at somebody else's
  table.

**Why a Python gate over PHP sources.** There is no PHP on the development
machine and none in this repository; the PHP side is checked with ``php -l``
inside a container and nothing else. This is the same shape as Gate A in
``test_readonly_gate.py`` and Gate C in ``test_admin_ui_contract.py``: read the
sources, judge them, name the file and the reason on every finding, and stage
both a clean and a dirty sample so that the gate has to tell them apart.

**What this gate does not claim.** It says nothing about whether the removal
actually works. That is a measurement against a running instance, and it is
written down in ``docs/uninstall.md`` with the server version it was taken on.
This file only makes sure the properties that measurement relies on cannot come
back changed unnoticed.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

UNINSTALL_STEP = REPO_ROOT / "php" / "lib" / "Repair" / "AppUninstallStep.php"
PURGE_SERVICE = REPO_ROOT / "php" / "lib" / "Service" / "PurgeService.php"
INFO_XML = REPO_ROOT / "php" / "appinfo" / "info.xml"

# The four tables of this app, findling_scan_mounts since 1.7.2. They belong in
# this gate as literals and in PurgeService as constants: written twice in the
# removal routine, a rename of the original would leave the routine pointing at
# a table that either no longer exists or belongs to somebody else.
TABLE_LITERALS = ("findling_queue", "findling_scan_stats", "findling_scan_mounts", "findling_file_state")

# The three background jobs. An uninstall that forgets one of them leaves a job
# in the list whose class is gone, and every cron pass afterwards fails on it.
JOB_CLASSES = ("SchedulerJob", "StorageCrawlJob", "SubtreeExpandJob")

_INTENT_QUERY = re.compile(r"getValueBool\([^)]*PURGE_INTENT")
_THROW = re.compile(r"\bthrow\s")


def _first(lines: list[str], needle: str) -> int | None:
    """Index of the first line carrying the needle, None when there is none."""
    for index, line in enumerate(lines):
        if needle in line:
            return index

    return None


def _last(lines: list[str], needle: str) -> int | None:
    """Index of the last line carrying the needle, None when there is none."""
    for index in range(len(lines) - 1, -1, -1):
        if needle in lines[index]:
            return index

    return None


def scan_uninstall_step(name: str, source: str) -> list[str]:
    """Findings of the repair step: the mark, the delegation and the silence."""
    violations: list[str] = []
    lines = source.splitlines()

    intent = next((index for index, line in enumerate(lines) if _INTENT_QUERY.search(line) is not None), None)
    delegation = _first(lines, "purgeService->run(")

    if intent is None:
        violations.append(f"{name}: does not ask for the intent mark, so a disable of the app would remove data")
    elif delegation is not None and delegation < intent:
        violations.append(f"{name}: delegates the removal before it asks for the intent mark")

    for forbidden in ("dropTable", "deleteApp"):
        if forbidden in source:
            violations.append(f"{name}: removes with {forbidden} itself instead of leaving it to the one routine")

    if "catch (\\Throwable" not in source:
        violations.append(f"{name}: does not catch everything, so a failure here takes the whole operation down")
    if _THROW.search(source) is not None:
        violations.append(f"{name}: breaks off with an error, which a repair step must never do")

    return violations


def scan_purge_service(name: str, source: str) -> list[str]:
    """Findings of the removal routine: order, guards and the table names."""
    violations: list[str] = []
    lines = source.splitlines()

    # Every removal of a table needs its own existence check in front of it.
    # The flag is consumed by the removal, so two removals behind one check are
    # reported as well.
    guarded = False
    for line in lines:
        if "tableExists(" in line:
            guarded = True
            continue
        if "dropTable(" in line:
            if not guarded:
                violations.append(f"{name}: removes a table without checking first whether it exists")
            guarded = False

    removals = source.count("deleteApp")
    if removals != 1:
        violations.append(f"{name}: removes the app config {removals} times instead of exactly once")
    else:
        last_table = _last(lines, "dropTable(")
        config = _first(lines, "deleteApp")
        if last_table is not None and config is not None and config < last_table:
            violations.append(
                f"{name}: removes the app config before the last table, "
                "so the intent mark and the version are gone too early"
            )

    first_job = _first(lines, "jobList->remove(")
    first_table = _first(lines, "dropTable(")
    if first_job is None:
        violations.append(f"{name}: removes no background job, so a job of a removed app stays in the list")
    elif first_table is not None and first_table < first_job:
        violations.append(f"{name}: removes a table before the jobs that read it")

    violations.extend(f"{name}: does not remove the background job {job}" for job in JOB_CLASSES if job not in source)
    violations.extend(
        f"{name}: names the table {table} as a literal instead of taking it from its constant"
        for table in TABLE_LITERALS
        if table in source
    )

    return violations


def scan_info_xml(name: str, source: str) -> list[str]:
    """Findings of the registration: both classes, and both blocks on one line."""
    violations: list[str] = []
    lines = source.splitlines()

    uninstall = [line for line in lines if "<uninstall>" in line]
    if not any("AppUninstallStep" in line for line in uninstall):
        violations.append(f"{name}: registers no uninstall step, so a removal leaves the tables behind")

    commands = [line for line in lines if "<commands>" in line]
    if not any("PurgeCommand" in line for line in commands):
        violations.append(f"{name}: registers no purge command, so there is no way to state the intent")

    # The schema pattern for a PHP class name allows no surrounding whitespace,
    # so an indented class name on its own line fails the store validation.
    for opening, closing in (("<repair-steps>", "</repair-steps>"), ("<commands>", "</commands>")):
        holder = [line for line in lines if opening in line]
        if not holder:
            violations.append(f"{name}: has no {opening} block")
            continue
        if closing not in holder[0]:
            violations.append(f"{name}: spreads the {opening} block over several lines, which the store schema rejects")

    return violations


# -- the tables the migrations create, the purge removes, this gate names ---
#
# Since 1.7.2 the app has a fourth table, findling_scan_mounts (issue #64). A
# table the migrations create and TABLE_LITERALS does not know is a name the
# literal check above does not protect, and a table the purge does not name is
# a table a removal leaves behind. Both sides are read off the sources here, so
# the next table is caught the day its migration arrives.

MIGRATIONS_DIR = REPO_ROOT / "php" / "lib" / "Migration"
PHP_LIB = REPO_ROOT / "php" / "lib"

_CREATE_TABLE = re.compile(r"createTable\(\s*(?:'([a-z_]+)'|self::([A-Z_]+))\s*\)")
_STRING_CONST = re.compile(r"const\s+([A-Z_]+)\s*=\s*'([a-z_]+)'")
_TABLES_CONST = re.compile(r"const\s+TABLES\s*=\s*\[(.*?)\];", re.S)
_CLASS_CONST = re.compile(r"\b([A-Z][A-Za-z]+)::([A-Z_]+)\b")


def created_tables(sources: dict[str, str]) -> tuple[set[str], list[str]]:
    """The tables the migrations create, and what keeps a call from being read."""
    tables: set[str] = set()
    findings: list[str] = []
    for name, source in sources.items():
        constants = dict(_STRING_CONST.findall(source))
        calls = _CREATE_TABLE.findall(source)
        if len(calls) != source.count("createTable("):
            findings.append(f"{name}: creates a table in a form this gate cannot read")
        for literal, constant in calls:
            if literal:
                tables.add(literal)
            elif constant in constants:
                tables.add(constants[constant])
            else:
                findings.append(f"{name}: creates a table through self::{constant}, which holds no table name")

    return tables, findings


def purged_tables(name: str, source: str, classes: dict[str, str]) -> tuple[set[str], list[str]]:
    """The tables the TABLES constant of the purge resolves to, through the classes it names."""
    block = _TABLES_CONST.search(source)
    if block is None:
        return set(), [f"{name}: has no TABLES constant, so this gate cannot tell which tables it removes"]
    tables: set[str] = set()
    findings: list[str] = []
    for owner, constant in _CLASS_CONST.findall(block.group(1)):
        value = dict(_STRING_CONST.findall(classes.get(owner, ""))).get(constant)
        if value is None:
            findings.append(f"{name}: removes {owner}::{constant}, which this gate cannot resolve to a table name")
        else:
            tables.add(value)

    return tables, findings


def table_findings(created: set[str], literals: set[str], purged: set[str]) -> list[str]:
    """Every table created is named in this gate and removed by the purge, and nothing else."""
    return [
        *(
            f"the table {t} is created by a migration and missing from TABLE_LITERALS"
            for t in sorted(created - literals)
        ),
        *(f"TABLE_LITERALS names {t}, which no migration creates" for t in sorted(literals - created)),
        *(f"the purge leaves the table {t} behind" for t in sorted(created - purged)),
        *(f"the purge removes {t}, which no migration of this app creates" for t in sorted(purged - created)),
    ]


def _migration_sources() -> dict[str, str]:
    return {path.name: path.read_text(encoding="utf-8") for path in sorted(MIGRATIONS_DIR.glob("*.php"))}


def _class_sources() -> dict[str, str]:
    return {path.stem: path.read_text(encoding="utf-8") for path in sorted(PHP_LIB.rglob("*.php"))}


# -- the real tree ---------------------------------------------------------


def test_the_three_sources_of_the_uninstall_exist() -> None:
    # The anti vacuity clause. Every scanner above returns an empty list for a
    # source it never saw, so a gate that lost its files would look perfect.
    missing = [path.name for path in (UNINSTALL_STEP, PURGE_SERVICE, INFO_XML) if not path.is_file()]

    assert missing == []


def test_the_repair_step_asks_for_the_intent_before_it_removes_anything() -> None:
    violations = scan_uninstall_step(UNINSTALL_STEP.name, UNINSTALL_STEP.read_text(encoding="utf-8"))

    assert violations == []


def test_the_removal_routine_keeps_its_order_and_its_guards() -> None:
    violations = scan_purge_service(PURGE_SERVICE.name, PURGE_SERVICE.read_text(encoding="utf-8"))

    assert violations == []


def test_both_halves_are_registered_on_one_line_each() -> None:
    violations = scan_info_xml(INFO_XML.name, INFO_XML.read_text(encoding="utf-8"))

    assert violations == []


def test_the_step_delegates_instead_of_holding_a_second_removal() -> None:
    # Not a prohibition of its own but the mechanism behind one: there is one
    # routine, and the step reaches it instead of repeating it.
    source = UNINSTALL_STEP.read_text(encoding="utf-8")

    assert "PurgeService" in source
    assert "purgeService->run(" in source


def test_every_background_job_of_the_app_is_removed_by_the_purge() -> None:
    # Plan 33-04 brought a fifth job, ExclusionSweepJob, and the fixed list above
    # would not have noticed it missing from the purge. Read off the directory
    # instead, so the next job is caught the day it arrives: a job of a removed
    # app stays in the list and every cron pass afterwards fails on its class.
    jobs_dir = REPO_ROOT / "php" / "lib" / "BackgroundJobs"
    source = PURGE_SERVICE.read_text(encoding="utf-8")
    jobs = sorted(path.stem for path in jobs_dir.glob("*.php"))

    assert "ExclusionSweepJob" in jobs
    assert [job for job in jobs if f"{job}::class" not in source] == []


# -- self tests: the gate has to report every shape it judges --------------

_CLEAN_STEP = """<?php
class AppUninstallStep implements IRepairStep {
\tpublic const PURGE_INTENT = 'purge_intent';

\tpublic function run(IOutput $output): void {
\t\ttry {
\t\t\tif (!$this->appConfig->getValueBool(Application::APP_ID, self::PURGE_INTENT)) {
\t\t\t\t$output->info('Findling keeps everything.');

\t\t\t\treturn;
\t\t\t}

\t\t\t$this->purgeService->run($output);
\t\t} catch (\\Throwable $e) {
\t\t\t$output->warning('Findling could not finish.');
\t\t}
\t}
}
"""

_CLEAN_SERVICE = """<?php
class PurgeService {
\tpublic function run(?IOutput $output = null): array {
\t\tforeach (self::JOBS as $job) {
\t\t\t$this->jobList->remove($job);
\t\t}

\t\tforeach (self::TABLES as $table) {
\t\t\tif (!$this->db->tableExists($table)) {
\t\t\t\tcontinue;
\t\t\t}

\t\t\t$this->db->dropTable($table);
\t\t}

\t\t$this->appConfig->deleteApp(Application::APP_ID);

\t\treturn [];
\t}
}
"""

_CLEAN_SERVICE_JOBS = "\n".join(f"// {job}" for job in JOB_CLASSES) + "\n"

_CLEAN_INFO = """<?xml version="1.0"?>
<info>
\t<id>findling</id>
\t<repair-steps><install><step>OCA\\Findling\\Repair\\AppInstallStep</step></install>\
<uninstall><step>OCA\\Findling\\Repair\\AppUninstallStep</step></uninstall></repair-steps>
\t<commands><command>OCA\\Findling\\Command\\IndexCommand</command>\
<command>OCA\\Findling\\Command\\PurgeCommand</command></commands>
</info>
"""


def _clean_service() -> str:
    """The clean sample of the routine, with the three job names in it."""
    return _CLEAN_SERVICE + _CLEAN_SERVICE_JOBS


def test_the_clean_samples_are_clean() -> None:
    # The counter sample of everything below. Without it a gate that reported
    # every file as broken would pass all the failure tests too.
    assert scan_uninstall_step("sample.php", _CLEAN_STEP) == []
    assert scan_purge_service("sample.php", _clean_service()) == []
    assert scan_info_xml("sample.xml", _CLEAN_INFO) == []


def test_a_step_without_the_intent_query_is_reported() -> None:
    source = _CLEAN_STEP.replace(
        "if (!$this->appConfig->getValueBool(Application::APP_ID, self::PURGE_INTENT)) {",
        "if (false) {",
    )

    violations = scan_uninstall_step("sample.php", source)

    assert len(violations) == 1
    assert "intent mark" in violations[0]


def test_a_step_that_removes_by_itself_is_reported() -> None:
    source = _CLEAN_STEP.replace("$this->purgeService->run($output);", "$this->db->dropTable('x');")

    violations = scan_uninstall_step("sample.php", source)

    assert len(violations) == 1
    assert "one routine" in violations[0]


def test_a_step_that_breaks_off_is_reported() -> None:
    source = _CLEAN_STEP.replace(
        "$output->warning('Findling could not finish.');",
        "throw $e;",
    )

    violations = scan_uninstall_step("sample.php", source)

    assert len(violations) == 1
    assert "breaks off" in violations[0]


def test_an_unguarded_table_removal_is_reported() -> None:
    source = _clean_service().replace(
        "\t\t\tif (!$this->db->tableExists($table)) {\n\t\t\t\tcontinue;\n\t\t\t}\n\n",
        "",
    )

    violations = scan_purge_service("sample.php", source)

    assert len(violations) == 1
    assert "whether it exists" in violations[0]


def test_the_app_config_removed_before_the_last_table_is_reported() -> None:
    source = (
        _clean_service()
        .replace(
            "\t\t\t$this->db->dropTable($table);",
            "\t\t\t$this->appConfig->deleteApp(Application::APP_ID);\n\t\t\t$this->db->dropTable($table);",
        )
        .replace("\n\t\t$this->appConfig->deleteApp(Application::APP_ID);\n", "\n")
    )

    violations = scan_purge_service("sample.php", source)

    assert len(violations) == 1
    assert "before the last table" in violations[0]


def test_a_table_name_as_a_literal_is_reported() -> None:
    source = _clean_service().replace("self::TABLES as $table", "['findling_queue'] as $table")

    violations = scan_purge_service("sample.php", source)

    assert len(violations) == 1
    assert "as a literal" in violations[0]


def test_a_forgotten_background_job_is_reported() -> None:
    source = _clean_service().replace("// SubtreeExpandJob\n", "")

    violations = scan_purge_service("sample.php", source)

    assert len(violations) == 1
    assert "SubtreeExpandJob" in violations[0]


def test_a_missing_registration_is_reported() -> None:
    without_step = _CLEAN_INFO.replace(
        "<uninstall><step>OCA\\Findling\\Repair\\AppUninstallStep</step></uninstall>", ""
    )
    without_command = _CLEAN_INFO.replace("<command>OCA\\Findling\\Command\\PurgeCommand</command>", "")

    assert len(scan_info_xml("sample.xml", without_step)) == 1
    assert len(scan_info_xml("sample.xml", without_command)) == 1


def test_a_block_spread_over_several_lines_is_reported() -> None:
    source = _CLEAN_INFO.replace("<commands><command>", "<commands>\n\t\t<command>").replace(
        "</command></commands>", "</command>\n\t</commands>"
    )

    violations = scan_info_xml("sample.xml", source)

    assert len(violations) == 2
    assert any("several lines" in message for message in violations)


# -- the tables: the real tree and the self tests ---------------------------


def test_every_table_the_migrations_create_is_named_here_and_purged() -> None:
    created, unread = created_tables(_migration_sources())
    purged, unresolved = purged_tables(PURGE_SERVICE.name, PURGE_SERVICE.read_text(encoding="utf-8"), _class_sources())

    assert unread == []
    assert unresolved == []
    # The anti vacuity clause: a gate that read no migration would agree with
    # an empty purge.
    assert "findling_queue" in created
    assert table_findings(created, set(TABLE_LITERALS), purged) == []


_SAMPLE_MIGRATIONS = {
    "Version1.php": "$schema->createTable('findling_queue');\n$schema->createTable('findling_file_state');",
    "Version2.php": "public const MOUNT_TABLE = 'findling_scan_mounts';\n$schema->createTable(self::MOUNT_TABLE);",
}

_SAMPLE_PURGE = """<?php
class PurgeService {
\tprivate const TABLES = [
\t\tQueueMapper::TABLE_NAME,
\t\tScanStatsService::MOUNT_TABLE_NAME,
\t\tFileStateService::TABLE_NAME,
\t];
}
"""

_SAMPLE_CLASSES = {
    "QueueMapper": "public const TABLE_NAME = 'findling_queue';",
    "ScanStatsService": (
        "public const TABLE_NAME = 'findling_scan_stats';\npublic const MOUNT_TABLE_NAME = 'findling_scan_mounts';"
    ),
    "FileStateService": "public const TABLE_NAME = 'findling_file_state';",
}

_SAMPLE_LITERALS = {"findling_queue", "findling_scan_mounts", "findling_file_state"}


def test_the_clean_table_sample_is_clean() -> None:
    created, unread = created_tables(_SAMPLE_MIGRATIONS)
    purged, unresolved = purged_tables("sample.php", _SAMPLE_PURGE, _SAMPLE_CLASSES)

    assert unread == []
    assert unresolved == []
    assert created == _SAMPLE_LITERALS
    assert table_findings(created, _SAMPLE_LITERALS, purged) == []


def test_a_new_table_missing_from_the_gate_and_the_purge_is_reported() -> None:
    """Positive control: the state before 47-03b, the table of 1.7.2 unknown to this gate."""
    created, _ = created_tables(_SAMPLE_MIGRATIONS)
    purged, _ = purged_tables(
        "sample.php", _SAMPLE_PURGE.replace("\t\tScanStatsService::MOUNT_TABLE_NAME,\n", ""), _SAMPLE_CLASSES
    )

    findings = table_findings(created, _SAMPLE_LITERALS - {"findling_scan_mounts"}, purged)

    assert findings == [
        "the table findling_scan_mounts is created by a migration and missing from TABLE_LITERALS",
        "the purge leaves the table findling_scan_mounts behind",
    ]


def test_a_purge_of_a_table_nobody_creates_is_reported() -> None:
    purged, _ = purged_tables(
        "sample.php",
        _SAMPLE_PURGE.replace("ScanStatsService::MOUNT_TABLE_NAME", "ScanStatsService::TABLE_NAME"),
        _SAMPLE_CLASSES,
    )

    findings = table_findings(_SAMPLE_LITERALS, _SAMPLE_LITERALS, purged)

    assert findings == [
        "the purge leaves the table findling_scan_mounts behind",
        "the purge removes findling_scan_stats, which no migration of this app creates",
    ]


def test_a_table_the_gate_cannot_read_is_reported() -> None:
    _, unread = created_tables({"Version3.php": "$schema->createTable($name);"})
    _, unresolved = purged_tables("sample.php", _SAMPLE_PURGE, {**_SAMPLE_CLASSES, "QueueMapper": ""})
    _, no_block = purged_tables("sample.php", "<?php class PurgeService {}", _SAMPLE_CLASSES)

    assert unread == ["Version3.php: creates a table in a form this gate cannot read"]
    assert unresolved == ["sample.php: removes QueueMapper::TABLE_NAME, which this gate cannot resolve to a table name"]
    assert len(no_block) == 1
    assert "no TABLES constant" in no_block[0]
