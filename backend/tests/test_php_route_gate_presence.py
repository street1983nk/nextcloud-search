"""The structural gate over the route attribute gate of the PHP half (plan 42-02).

php/tests/Unit/RouteSecurityTest.php holds every controller route and its
attributes against php/tests/route-security.json, and it does so inside the
PHPUnit job of php.yml. That job proves the gate ran: its step "The route
attribute gate ran" reads the JUnit log and requires the test suite
RouteSecurityTest with a floor of cases and nothing skipped, failed or broken.

This file holds the shape of all three pieces from the Python side, because
python.yml runs on every backend commit and weekly by schedule, while php.yml
starts only on php/**. A gate that can be removed in the same commit that
removes what it guards is no gate, so each piece is checked here:

1. The test file exists, lies in the directory the testsuite of phpunit.xml
   names, ends on Test.php and declares exactly
   ``final class RouteSecurityTest extends TestCase``.
2. It carries nothing that skips it: no markTestSkipped, no markTestIncomplete,
   no abstract class, no Requires attribute in short or fully qualified form and
   no ``@requires`` annotation, which PHPUnit 11 still evaluates.
3. The allowlist is valid JSON and has as many entries under "routes" as the
   controllers have fully qualified ApiRoute and FrontpageRoute lines, and since
   plan 42-07 an object "classes" with one entry per controller file, each
   with ``"final": true``.
4. The JUnit step of php.yml exists, takes the file and the floor only from its
   env, keeps the floor at 40 or above, equal to the number of test methods,
   and runs exactly one ``php -r`` expression without a fixed file name and
   without a single quote. Since plan 42-04 the floor of php.yml, MIN_FLOOR
   below and the count of ``public function test`` lines in
   RouteSecurityTest.php move in lockstep, so a plan that adds a test cannot
   forget the floor, and a floor cannot run ahead of the tests.
5. Since plan 42-08 the registration allowlist php/tests/app-surface.json is
   valid JSON with a non empty list of strings, and its helper
   php/tests/RouteSecurity/AppSurface.php exists.
6. BackendRoutesTest.php, which asks every container route as a stranger and as
   the backend, is held like RouteSecurityTest.php: points 1 and 2, and in the
   same step of php.yml its own floor in lockstep with its test methods.

**The limit.** This reads text and YAML. Whether the PHP expression is correct
is proven by running it, which plan 42-02 did locally and php.yml does on
every PHP commit.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
PHP_ROOT = REPO_ROOT / "php"
GATE_TEST = PHP_ROOT / "tests" / "Unit" / "RouteSecurityTest.php"
BACKEND_TEST = PHP_ROOT / "tests" / "Unit" / "BackendRoutesTest.php"
ALLOWLIST = PHP_ROOT / "tests" / "route-security.json"
PHPUNIT_XML = PHP_ROOT / "phpunit.xml"
CONTROLLER_ROOT = PHP_ROOT / "lib" / "Controller"
PHP_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "php.yml"
APP_SURFACE = PHP_ROOT / "tests" / "app-surface.json"
APP_SURFACE_HELPER = PHP_ROOT / "tests" / "RouteSecurity" / "AppSurface.php"

CLASS_LINE = "final class RouteSecurityTest extends TestCase"
SUITE_PREFIX = "OCA\\Findling\\Tests\\Unit\\"
STEP_NAME = "The route attribute gate ran"
MIN_FLOOR = 40
BACKEND_MIN_FLOOR = 6

# Test class, env name of its floor in php.yml, and the floor itself.
GATES = {
    "RouteSecurityTest": ("ROUTE_GATE_MIN_TESTS", MIN_FLOOR),
    "BackendRoutesTest": ("BACKEND_ROUTES_MIN_TESTS", BACKEND_MIN_FLOOR),
}

SKIP_MARKERS = (
    "markTestSkipped",
    "markTestIncomplete",
    "abstract class",
    "#[Requires",
    "#[\\PHPUnit\\Framework\\Attributes\\Requires",
    "@requires",
)

_ROUTE_LINE = re.compile(r"#\[\\OCP\\AppFramework\\Http\\Attribute\\(?:ApiRoute|FrontpageRoute)\(")
_PHP_R = "php -r '"
_TEST_METHOD = re.compile(r"^\s*public function test", re.MULTILINE)


def scan_test_source(source: str, name: str = "RouteSecurityTest") -> list[str]:
    """Findings about the content of the test file of one gate."""
    findings: list[str] = []
    class_line = f"final class {name} extends TestCase"
    if class_line not in source:
        findings.append(f"{name}.php does not declare '{class_line}'")
    findings.extend(
        f"{name}.php carries {marker!r}, which can skip the gate" for marker in SKIP_MARKERS if marker in source
    )
    return findings


def count_test_methods(source: str) -> int:
    """The number of test methods, the way the floors count them."""
    return len(_TEST_METHOD.findall(source))


def workflow_floor(text: str, variable: str = "ROUTE_GATE_MIN_TESTS") -> object:
    """One floor of the JUnit step of php.yml, None when absent."""
    step = _gate_step(yaml.safe_load(text))
    env = step.get("env") if step is not None else None
    return env.get(variable) if isinstance(env, dict) else None


def count_route_lines(sources: list[str]) -> int:
    """Fully qualified ApiRoute and FrontpageRoute attribute lines over all controllers."""
    return sum(len(_ROUTE_LINE.findall(source)) for source in sources)


def scan_allowlist(text: str, route_count: int, controller_count: int | None = None) -> list[str]:
    """Findings about route-security.json against the number of route lines.

    With controller_count, the object "classes" has to hold exactly that many
    entries, each of them with ``"final": true``.
    """
    try:
        data: Any = json.loads(text)
    except json.JSONDecodeError as error:
        return [f"route-security.json is not valid JSON: {error}"]
    routes = data.get("routes") if isinstance(data, dict) else None
    if not isinstance(routes, dict):
        return ["route-security.json has no routes object"]
    if len(routes) != route_count:
        return [f"route-security.json has {len(routes)} entries, the controllers declare {route_count} routes"]
    if controller_count is None:
        return []
    classes = data.get("classes")
    if not isinstance(classes, dict):
        return ["route-security.json has no classes object"]
    findings: list[str] = []
    if len(classes) != controller_count:
        findings.append(
            f"route-security.json has {len(classes)} class entries, lib/Controller has {controller_count} controllers"
        )
    findings.extend(
        f"the class entry {name} is not final"
        for name, entry in sorted(classes.items())
        if not isinstance(entry, dict) or entry.get("final") is not True
    )
    return findings


def scan_app_surface(text: str) -> list[str]:
    """Findings about app-surface.json: valid JSON with a non empty list of strings."""
    try:
        data: Any = json.loads(text)
    except json.JSONDecodeError as error:
        return [f"app-surface.json is not valid JSON: {error}"]
    registrations = data.get("registrations") if isinstance(data, dict) else None
    if not isinstance(registrations, list) or not registrations:
        return ["app-surface.json has no non empty registrations list"]
    if not all(isinstance(entry, str) for entry in registrations):
        return ["app-surface.json has a registration that is not a string"]
    return []


def _gate_step(workflow: Any) -> dict[str, Any] | None:
    jobs = workflow.get("jobs") if isinstance(workflow, dict) else None
    job = jobs.get("phpunit") if isinstance(jobs, dict) else None
    steps = job.get("steps") if isinstance(job, dict) else None
    if not isinstance(steps, list):
        return None
    for step in steps:
        if isinstance(step, dict) and step.get("name") == STEP_NAME:
            return step
    return None


def scan_workflow(text: str) -> list[str]:
    """Findings about the JUnit step of the phpunit job in php.yml."""
    step = _gate_step(yaml.safe_load(text))
    if step is None:
        return [f"the phpunit job of php.yml has no step '{STEP_NAME}'"]

    findings: list[str] = []
    env = step.get("env")
    env = env if isinstance(env, dict) else {}
    junit = env.get("JUNIT_FILE")
    if not isinstance(junit, str) or not junit:
        findings.append("the step sets no JUNIT_FILE in its env")
    for variable, minimum in GATES.values():
        floor = env.get(variable)
        if variable not in env:
            findings.append(f"the step sets no {variable} in its env")
        elif isinstance(floor, bool) or not isinstance(floor, int) or floor < minimum:
            findings.append(f"{variable} is {floor!r}, it has to be an integer of at least {minimum}")

    run = step.get("run")
    run = run if isinstance(run, str) else ""
    if run.count(_PHP_R) != 1:
        findings.append("the step does not run exactly one php -r expression")
        return findings
    start = run.index(_PHP_R) + len(_PHP_R)
    end = run.rfind("'")
    expression = run[start:end] if end > start else ""
    if "'" in expression:
        findings.append("the php -r expression contains a single quote")
    if 'getenv("JUNIT_FILE")' not in expression:
        findings.append('the php -r expression does not read getenv("JUNIT_FILE")')
    findings.extend(
        f"the php -r expression does not hold {name} against {variable}"
        for name, (variable, _) in GATES.items()
        if f'"{SUITE_PREFIX}{name}" => getenv("{variable}")' not in expression
    )
    if "junit.xml" in expression:
        findings.append("the php -r expression names a fixed junit.xml instead of reading JUNIT_FILE")
    return findings


# The real tree.


@pytest.mark.parametrize("path", [GATE_TEST, BACKEND_TEST])
def test_the_gate_test_lies_where_phpunit_looks(path: Path) -> None:
    assert path.is_file(), path
    assert path.name.endswith("Test.php")
    phpunit = PHPUNIT_XML.read_text(encoding="utf-8")
    assert "<directory>tests/Unit</directory>" in phpunit
    assert path.parent == PHP_ROOT / "tests" / "Unit"


@pytest.mark.parametrize("path", [GATE_TEST, BACKEND_TEST])
def test_the_gate_test_cannot_skip_itself(path: Path) -> None:
    assert scan_test_source(path.read_text(encoding="utf-8"), path.stem) == []


def test_the_allowlist_has_one_entry_per_route() -> None:
    sources = [path.read_text(encoding="utf-8") for path in sorted(CONTROLLER_ROOT.glob("*.php"))]
    route_count = count_route_lines(sources)
    assert route_count >= 20  # plan 42-02: twenty routes in seven controllers on 2026-11-04
    controller_count = len(list(CONTROLLER_ROOT.glob("*Controller.php")))
    assert controller_count == 7  # plan 42-07: seven controllers, all final, on 2026-11-05
    assert scan_allowlist(ALLOWLIST.read_text(encoding="utf-8"), route_count, controller_count) == []


def test_the_app_surface_allowlist_exists() -> None:
    assert APP_SURFACE_HELPER.is_file(), APP_SURFACE_HELPER
    assert scan_app_surface(APP_SURFACE.read_text(encoding="utf-8")) == []


def test_an_empty_app_surface_list_is_reported() -> None:
    assert scan_app_surface(json.dumps({"registrations": ["registerSearchProvider(A)"]})) == []
    assert scan_app_surface(json.dumps({"registrations": []})) == [
        "app-surface.json has no non empty registrations list"
    ]
    assert scan_app_surface(json.dumps({"_comment": ["x"]})) == ["app-surface.json has no non empty registrations list"]
    assert scan_app_surface(json.dumps({"registrations": [1]})) == [
        "app-surface.json has a registration that is not a string"
    ]
    assert scan_app_surface("{")[0].startswith("app-surface.json is not valid JSON")


def test_php_yml_proves_the_gate_ran() -> None:
    assert scan_workflow(PHP_WORKFLOW.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("path", [GATE_TEST, BACKEND_TEST])
def test_the_floors_equal_the_number_of_test_methods(path: Path) -> None:
    variable, minimum = GATES[path.stem]
    source = path.read_text(encoding="utf-8")
    methods = count_test_methods(source)
    assert methods == workflow_floor(PHP_WORKFLOW.read_text(encoding="utf-8"), variable) == minimum
    # Negative probe: one test method more breaks the equality.
    grown = source + "\n\tpublic function testOneMore(): void {\n\t}\n"
    assert count_test_methods(grown) == methods + 1 != minimum


# Probes: every finding is reported.

_CLEAN_TEST = """<?php
namespace OCA\\Findling\\Tests\\Unit;
use PHPUnit\\Framework\\TestCase;
final class RouteSecurityTest extends TestCase {
\tpublic function testSomething(): void {
\t\t$this->assertTrue(true);
\t}
}
"""


def test_a_clean_test_source_is_clean() -> None:
    assert scan_test_source(_CLEAN_TEST) == []


def test_the_backend_gate_is_held_by_its_own_name() -> None:
    source = _CLEAN_TEST.replace("RouteSecurityTest", "BackendRoutesTest")
    assert scan_test_source(source, "BackendRoutesTest") == []
    assert len(scan_test_source(_CLEAN_TEST, "BackendRoutesTest")) == 1
    skipped = source.replace("$this->assertTrue(true);", "self::markTestSkipped('later');")
    assert len(scan_test_source(skipped, "BackendRoutesTest")) == 1


def test_mark_test_skipped_is_reported() -> None:
    source = _CLEAN_TEST.replace("$this->assertTrue(true);", "$this->markTestSkipped('later');")
    findings = scan_test_source(source)
    assert len(findings) == 1
    assert "markTestSkipped" in findings[0]


def test_mark_test_incomplete_is_reported() -> None:
    source = _CLEAN_TEST.replace("$this->assertTrue(true);", "$this->markTestIncomplete('later');")
    findings = scan_test_source(source)
    assert len(findings) == 1
    assert "markTestIncomplete" in findings[0]


def test_a_requires_annotation_is_reported() -> None:
    source = _CLEAN_TEST.replace("\tpublic function", "\t/** @requires PHP 99 */\n\tpublic function")
    findings = scan_test_source(source)
    assert len(findings) == 1
    assert "@requires" in findings[0]


def test_a_short_requires_attribute_is_reported() -> None:
    source = _CLEAN_TEST.replace("\tpublic function", "\t#[RequiresPhp('99')]\n\tpublic function")
    findings = scan_test_source(source)
    assert len(findings) == 1
    assert "#[Requires" in findings[0]


def test_a_fully_qualified_requires_attribute_is_reported() -> None:
    source = _CLEAN_TEST.replace(
        "\tpublic function",
        "\t#[\\PHPUnit\\Framework\\Attributes\\RequiresOperatingSystem('Plan9')]\n\tpublic function",
    )
    findings = scan_test_source(source)
    assert len(findings) == 1
    assert "Attributes\\\\Requires" in findings[0]


def test_an_abstract_class_is_reported() -> None:
    source = _CLEAN_TEST.replace("final class RouteSecurityTest", "abstract class RouteSecurityTest")
    findings = scan_test_source(source)
    assert any("abstract class" in finding for finding in findings)
    assert any(CLASS_LINE in finding for finding in findings)


def test_a_missing_class_line_is_reported() -> None:
    source = _CLEAN_TEST.replace("final class RouteSecurityTest", "final class RouteSecurityCheck")
    findings = scan_test_source(source)
    assert len(findings) == 1
    assert CLASS_LINE in findings[0]


def test_a_wrong_entry_count_is_reported() -> None:
    text = json.dumps({"_comment": ["x"], "routes": {"A::b": {"route": "r", "attributes": []}}})
    assert scan_allowlist(text, 1) == []
    findings = scan_allowlist(text, 2)
    assert len(findings) == 1
    assert "1 entries" in findings[0]


def _with_classes(count: int, *, final: bool = True) -> str:
    classes = {
        f"C{index}Controller": {"final": final, "parents": [], "traits": [], "interfaces": []} for index in range(count)
    }
    return json.dumps({"routes": {"A::b": {"route": "r", "attributes": []}}, "classes": classes})


def test_a_complete_class_allowlist_is_clean() -> None:
    assert scan_allowlist(_with_classes(2), 1, 2) == []


def test_a_missing_class_entry_is_reported() -> None:
    findings = scan_allowlist(_with_classes(1), 1, 2)
    assert findings == ["route-security.json has 1 class entries, lib/Controller has 2 controllers"]


def test_an_extra_class_entry_is_reported() -> None:
    findings = scan_allowlist(_with_classes(3), 1, 2)
    assert findings == ["route-security.json has 3 class entries, lib/Controller has 2 controllers"]


def test_a_class_entry_that_is_not_final_is_reported() -> None:
    findings = scan_allowlist(_with_classes(2, final=False), 1, 2)
    assert findings == [
        "the class entry C0Controller is not final",
        "the class entry C1Controller is not final",
    ]


def test_a_missing_classes_object_is_reported() -> None:
    text = json.dumps({"routes": {"A::b": {"route": "r", "attributes": []}}})
    assert scan_allowlist(text, 1, 2) == ["route-security.json has no classes object"]


def test_invalid_json_is_reported() -> None:
    findings = scan_allowlist("{", 1)
    assert len(findings) == 1
    assert "not valid JSON" in findings[0]


def test_route_lines_are_counted_fully_qualified_only() -> None:
    source = (
        "\t#[\\OCP\\AppFramework\\Http\\Attribute\\ApiRoute(verb: 'GET', url: '/a')]\n"
        "\t#[\\OCP\\AppFramework\\Http\\Attribute\\FrontpageRoute(verb: 'GET', url: '/b')]\n"
        "\t#[\\OCP\\AppFramework\\Http\\Attribute\\NoCSRFRequired]\n"
    )
    assert count_route_lines([source, source]) == 4


_CLEAN_WORKFLOW = f"""
jobs:
  phpunit:
    steps:
      - name: Run the unit suite
        run: vendor/bin/phpunit --log-junit junit.xml
      - name: The route attribute gate ran
        working-directory: apps/findling
        env:
          JUNIT_FILE: junit.xml
          ROUTE_GATE_MIN_TESTS: {MIN_FLOOR}
          BACKEND_ROUTES_MIN_TESTS: {BACKEND_MIN_FLOOR}
        run: |
          php -r '
            $file = getenv("JUNIT_FILE");
            $floors = [
              "OCA\\Findling\\Tests\\Unit\\RouteSecurityTest" => getenv("ROUTE_GATE_MIN_TESTS"),
              "OCA\\Findling\\Tests\\Unit\\BackendRoutesTest" => getenv("BACKEND_ROUTES_MIN_TESTS"),
            ];
          '
          rm -f junit.xml
"""


def test_a_clean_workflow_is_clean() -> None:
    assert scan_workflow(_CLEAN_WORKFLOW) == []


def test_a_workflow_without_the_step_is_reported() -> None:
    source = _CLEAN_WORKFLOW.replace(STEP_NAME, "Something else")
    findings = scan_workflow(source)
    assert len(findings) == 1
    assert STEP_NAME in findings[0]


def test_a_step_without_the_floor_is_reported() -> None:
    source = _CLEAN_WORKFLOW.replace(f"          ROUTE_GATE_MIN_TESTS: {MIN_FLOOR}\n", "")
    findings = scan_workflow(source)
    assert len(findings) == 1
    assert "sets no ROUTE_GATE_MIN_TESTS" in findings[0]


def test_a_step_that_forgets_the_backend_gate_is_reported() -> None:
    without_floor = _CLEAN_WORKFLOW.replace(f"          BACKEND_ROUTES_MIN_TESTS: {BACKEND_MIN_FLOOR}\n", "")
    assert scan_workflow(without_floor) == ["the step sets no BACKEND_ROUTES_MIN_TESTS in its env"]
    low = _CLEAN_WORKFLOW.replace(f"BACKEND_ROUTES_MIN_TESTS: {BACKEND_MIN_FLOOR}", "BACKEND_ROUTES_MIN_TESTS: 1")
    assert len(scan_workflow(low)) == 1
    without_suite = _CLEAN_WORKFLOW.replace("BackendRoutesTest", "SomethingElse")
    assert scan_workflow(without_suite) == [
        "the php -r expression does not hold BackendRoutesTest against BACKEND_ROUTES_MIN_TESTS"
    ]


def test_a_floor_of_zero_is_reported() -> None:
    source = _CLEAN_WORKFLOW.replace(f"ROUTE_GATE_MIN_TESTS: {MIN_FLOOR}", "ROUTE_GATE_MIN_TESTS: 0")
    findings = scan_workflow(source)
    assert len(findings) == 1
    assert f"at least {MIN_FLOOR}" in findings[0]


def test_a_floor_below_the_test_count_is_reported() -> None:
    source = _CLEAN_WORKFLOW.replace(f"ROUTE_GATE_MIN_TESTS: {MIN_FLOOR}", f"ROUTE_GATE_MIN_TESTS: {MIN_FLOOR - 1}")
    findings = scan_workflow(source)
    assert len(findings) == 1
    assert f"at least {MIN_FLOOR}" in findings[0]


def test_a_fixed_junit_name_in_the_expression_is_reported() -> None:
    source = _CLEAN_WORKFLOW.replace('$file = getenv("JUNIT_FILE");', '$file = "junit.xml"; getenv("JUNIT_FILE");')
    findings = scan_workflow(source)
    assert len(findings) == 1
    assert "fixed junit.xml" in findings[0]


def test_a_single_quote_in_the_expression_is_reported() -> None:
    source = _CLEAN_WORKFLOW.replace('getenv("JUNIT_FILE")', "getenv('JUNIT_FILE')")
    findings = scan_workflow(source)
    assert any("single quote" in finding for finding in findings)
