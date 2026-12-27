"""Gate B: the ExApp trust boundary of every PHP route (security audit L4).

Every route this app exposes is reachable by *any* external app registered on
the instance, and that is the threat this gate exists for. An AI assistant an
admin installed last week is a registered ExApp, so it passes ``ExAppRequired``
without any trouble at all: that attribute answers "is this a registered
external app", never "is this *our* external app". The second question is
answered by ``rejectForeignCaller``, which hands the request to
``BackendCallerService``: the id in ``EX-APP-ID`` and the secret in the same
request have to be the ones of our backend. A route that carries
the attribute and forgets the comparison hands the work stock, the file list of
the whole instance, or the content gateway to a foreign container.

The protection was written in phase 2 and it was complete then. What was
missing, and what this file adds, is the guarantee that it stays complete: the
security audit filed this as L4, "protection present, regression unsecured".
Phase 3 is the proof that the concern was justified. The four routes of the
audit have become eight, added by four different plans, and each of those plans
had to remember two attributes and one first statement by hand.

**Why this is a textual check and not a PHP test.** There is no PHP test
environment on the development machine and none in this repository; the PHP side
is checked with ``php -l`` in a container and nothing else. A textual gate that
pins the protection is worth more than the perfect test that does not exist, and
it is exactly the shape of Gate A in ``test_readonly_gate.py``: parse the
sources, judge every route, and fail closed when something cannot be read.

Two self tests against text samples belong to that shape and are not decoration.
A gate whose only assertion is "the current tree is clean" is green on the day
somebody deletes its body, so the two ways of breaking a route are staged here
deliberately and the gate has to report both of them.

**Two route classes since phase 4.** A route of this app is either an ExApp
route, spelled ``ApiRoute`` and reachable only by a registered container, or an
admin route, spelled ``FrontpageRoute`` and reachable only by the browser
session of an admin. The two are judged by opposite rules, and neither rule may
be applied to the other class. An ``ExAppRequired`` on an admin route points the
protection the wrong way round: the admin's own browser would no longer reach
the page, while every registered foreign container would (pitfall 7). And
``access_level ADMIN`` in ``backend/appinfo/info.xml`` does not close that gap,
because it is checked in ``ExAppProxyController`` on the way browser to AppAPI
proxy to ExApp, and ``PublicFunctions::exAppRequest`` never passes that check
(pitfall 10). The effective protection of the admin side is therefore the PHP
controller itself: a route without ``NoAdminRequired``, ``PublicPage`` and
``NoCSRFRequired`` makes ``SecurityMiddleware`` demand a logged in admin plus a
CSRF token, and with any of those three it does not. This gate is the regression
lock for that sentence, which is why the admin class is judged by what it must
*not* carry.

**A third class since phase 9.** The result page of phase 9 is neither of the
two: it is a page of the browser session, but of *any* logged in session and not
only an admin one, and it is a reading route, so there is no state a forged
request could change. It therefore carries ``FrontpageRoute`` together with
``NoAdminRequired`` and ``NoCSRFRequired``, which is two violations of the admin
rule above. The answer is not to shorten that rule, because shortening it would
unlock every settings route of this app in a single line. The answer is a third
class with its own, shorter list of prohibitions, recognised by the attribute
combination on the method and never by the name of the file. What keeps the two
apart is that both lowering attributes are *mandatory* on the new class: an
admin route somebody hangs ``NoAdminRequired`` on does not quietly move into the
looser class, it becomes an incomplete user page and stays red.

**What this gate does not claim.** It reads the call and not the answers.
``BackendRoutesTest.php`` finds the same routes through PHP itself and asks each
of them as a stranger and as the backend.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pytest

CONTROLLER_ROOT = Path(__file__).resolve().parents[2] / "php" / "lib" / "Controller"

# The controller of the user page class, named here for one purpose: the anti
# vacuity bound at the bottom counts one route more once this file is on disk.
# This gate learns the class before the controller exists, which is the order
# phase 4 chose for the admin class and for the same reason, so the bound cannot
# demand the route before the plan that writes it has run.
PAGE_CONTROLLER = CONTROLLER_ROOT / "PageController.php"

# The two attributes that make a method a route. Everything else in this file
# hangs off finding one of them: a method without either is not reachable from
# the outside and needs no boundary. ApiRoute is the ExApp class, FrontpageRoute
# the admin class, and the attribute alone decides which set of rules applies.
ROUTE_ATTRIBUTE = "ApiRoute"
ADMIN_ROUTE_ATTRIBUTE = "FrontpageRoute"
ROUTE_ATTRIBUTES = (ROUTE_ATTRIBUTE, ADMIN_ROUTE_ATTRIBUTE)

# The attribute that keeps browsers and ordinary users out, and the call that
# keeps foreign ExApps out. Both are required on an ExApp route, because each of
# them answers a question the other one does not.
EXAPP_ATTRIBUTE = "ExAppRequired"
GUARD_CALL = "rejectForeignCaller"
GUARD_STATEMENT = "$foreign = $this->rejectForeignCaller();"

# What an admin route may never carry. The first three each remove one half of
# what SecurityMiddleware would otherwise demand, and the fourth would hand the
# route to every registered container while locking the admin out of it. The fifth
# lets an ExApp through as an admin without any user behind it. None of
# them is a weakening that can be argued for on a settings page, so the list is
# checked as a whole and every hit is named.
FORBIDDEN_ON_ADMIN_ROUTE = (
    "NoAdminRequired",
    "PublicPage",
    "NoCSRFRequired",
    EXAPP_ATTRIBUTE,
    "AppApiAdminAccessWithoutUser",
)

# What a user page route must carry, and what it may never carry. The first list
# is the reason the second one can be this short and the admin list above could
# stay untouched: a route of this class is not an admin route with two
# attributes removed, it is a class that is only entered by carrying *both* of
# them. Whoever hangs one of the two on an admin method has not found a gap
# between the classes, they have written an incomplete user page, and the gate
# says so. ``PublicPage`` would drop the logged in session this page is written
# for, and ``ExAppRequired`` would hand it to every registered container while
# locking out the browser it exists for.
USER_PAGE_REQUIRED = ("NoAdminRequired", "NoCSRFRequired")
FORBIDDEN_ON_USER_PAGE_ROUTE = ("PublicPage", EXAPP_ATTRIBUTE)

_FUNCTION = re.compile(r"^\s*(?:public|protected|private)\s+(?:static\s+)?function\s+(\w+)\s*\(")

# What the guard returns, as long as returning it is all the guard does.
_GUARD_BODY = re.compile(r"function rejectForeignCaller\(\): \?DataResponse \{\s*return ([^;]+);\s*\}")

# A comment, or a string that may hold the marks of one. A line comment ends at
# a closing PHP tag as well, and ``#[`` opens an attribute and no comment.
_STRING = r"'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\""
_COMMENT_OR_STRING = re.compile(rf"/\*.*?\*/|(?://|#(?!\[)).*?(?=\n|\?>|\Z)|{_STRING}", re.DOTALL)

# A declaration up to its opening brace, and the first statement behind it.
_FIRST_STATEMENT = re.compile(rf"(?:[^{{;'\"]|{_STRING})*\{{(.*?[;{{}}])", re.DOTALL)


@dataclass(frozen=True, slots=True)
class Route:
    """One method that is reachable over HTTP, with where it stands.

    ``kind`` is ``"exapp"``, ``"admin"`` or ``"userpage"`` and decides which of
    the three rules below judges the method.
    """

    file: str
    method: str
    line: int
    kind: str


def _attributes_above(lines: list[str], function_index: int) -> list[str]:
    """The attribute lines directly above a method declaration.

    Walking upwards stops at the first line that is not an attribute, which is
    the docblock. That is deliberate: an attribute of the *previous* method must
    never be counted for this one, and the docblock is the wall between them.
    """
    collected: list[str] = []
    index = function_index - 1
    while index >= 0 and lines[index].strip().startswith("#["):
        collected.append(lines[index].strip())
        index -= 1
    return collected


def _first_statement(lines: list[str], function_index: int) -> str:
    """The first statement behind the opening brace, without comments, on one line.

    Read from the brace on and not from the next line, so code on the line of the
    brace or behind a block comment is the first statement. What this cannot read
    comes back as something else than the guard, which is the safe direction.
    """
    code = "\n".join(lines[function_index:])
    code = _COMMENT_OR_STRING.sub(lambda match: match[0] if match[0][0] in "'\"" else " ", code)
    match = _FIRST_STATEMENT.match(code)
    return " ".join(match[1].split()) if match else ""


def routes_of(relative_path: str, source: str) -> list[Route]:
    """Every method of one controller that carries one of the route attributes.

    A method that carries both route attribute names counts as ``admin``, which
    is the safe direction: the admin class is the stricter of the two old ones,
    so a method that mixes ``ApiRoute`` and ``FrontpageRoute`` is reported rather
    than waved through, and the third class does not lift that rule.

    A method that carries ``FrontpageRoute`` together with at least one attribute
    of ``USER_PAGE_REQUIRED`` is the third class, ``userpage``; with none of them
    it stays ``admin``. The class is read off the attributes of the method and
    never off the name of the file, so no controller can be declared harmless by
    being called something reassuring.
    """
    lines = source.splitlines()
    routes: list[Route] = []
    for index, line in enumerate(lines):
        match = _FUNCTION.match(line)
        if match is None:
            continue
        attributes = _attributes_above(lines, index)
        carries_admin_route = any(ADMIN_ROUTE_ATTRIBUTE in attribute for attribute in attributes)
        carries_exapp_route = any(ROUTE_ATTRIBUTE in attribute for attribute in attributes)
        lowered = any(required in attribute for required in USER_PAGE_REQUIRED for attribute in attributes)
        if carries_admin_route and carries_exapp_route:
            kind = "admin"
        elif carries_admin_route:
            kind = "userpage" if lowered else "admin"
        elif carries_exapp_route:
            kind = "exapp"
        else:
            continue
        routes.append(Route(file=relative_path, method=match.group(1), line=index + 1, kind=kind))
    return routes


def scan_source(relative_path: str, source: str) -> list[str]:
    """Return one message per unguarded route, empty list when clean.

    Every message names the file, the line and the method, because a gate that
    only says "something is wrong" costs the next reader the search this
    function already did.
    """
    lines = source.splitlines()
    violations: list[str] = []

    for route in routes_of(relative_path, source):
        attributes = _attributes_above(lines, route.line - 1)

        if route.kind == "userpage":
            violations += [
                f"{route.file}:{route.line}: {route.method}() is a user page route carrying {forbidden}, "
                "so it no longer needs the logged in session it is written for"
                for forbidden in FORBIDDEN_ON_USER_PAGE_ROUTE
                if any(forbidden in attribute for attribute in attributes)
            ]
            violations += [
                f"{route.file}:{route.line}: {route.method}() is a user page route without {required}, "
                "so it is a half lowered admin route and not a page of the third class"
                for required in USER_PAGE_REQUIRED
                if not any(required in attribute for attribute in attributes)
            ]
            # No rejectForeignCaller here on purpose, for the same reason as on
            # an admin route: there is no ExApp caller on a page a browser
            # session reaches, so there is nothing for the comparison to reject.
            continue

        if route.kind == "admin":
            violations += [
                f"{route.file}:{route.line}: {route.method}() is an admin route carrying {forbidden}, "
                "so SecurityMiddleware no longer demands a logged in admin plus a CSRF token"
                for forbidden in FORBIDDEN_ON_ADMIN_ROUTE
                if any(forbidden in attribute for attribute in attributes)
            ]
            # No rejectForeignCaller here on purpose: there is no ExApp caller on
            # an admin route, so there is nothing for the comparison to reject.
            continue

        if not any(EXAPP_ATTRIBUTE in attribute for attribute in attributes):
            violations.append(
                f"{route.file}:{route.line}: {route.method}() is a route without {EXAPP_ATTRIBUTE}, "
                "so any browser session reaches it"
            )

        if _first_statement(lines, route.line - 1) != GUARD_STATEMENT:
            violations.append(
                f"{route.file}:{route.line}: {route.method}() does not call {GUARD_CALL} as its first "
                "statement, so a foreign ExApp reaches it"
            )

    return violations


def _controller_sources() -> list[tuple[str, str]]:
    """Every controller of the PHP app, as (file name, source)."""
    return [(path.name, path.read_text(encoding="utf-8")) for path in sorted(CONTROLLER_ROOT.glob("*.php"))]


# -- the real tree ---------------------------------------------------------


def test_every_route_of_every_controller_is_guarded() -> None:
    violations = [message for name, source in _controller_sources() for message in scan_source(name, source)]

    assert violations == []


def test_the_gate_sees_every_route_the_sources_declare() -> None:
    # The count is the anti-vacuity clause of this gate. A parser that stopped
    # recognising methods would report zero violations over zero routes and look
    # perfectly healthy, so the number of judged methods is compared against the
    # number of route attributes in the sources. The two are only equal while the
    # attribute is spelled fully qualified in every controller, which is the
    # spelling the controllers themselves say they use for exactly this reason:
    # an import line would count as a mention without being a route.
    sources = _controller_sources()
    routes = [route for name, source in sources for route in routes_of(name, source)]
    mentions = sum(
        1
        for _, source in sources
        for line in source.splitlines()
        if any(attribute in line for attribute in ROUTE_ATTRIBUTES)
    )

    assert len(routes) == mentions
    # Twelve today: eight ExApp routes, five on the queue, two on the reconcile
    # and one on the content gateway, plus the four admin routes of the settings
    # page, the overview, the single file lookup of plan 04-07, the rules write of
    # plan 04-08 and the reading preview of plan 04-09 that names how many
    # documents a new exclusion removes. A lower number means the parser lost
    # something. Every plan that adds a route raises this bound with it, admin
    # and user page routes included, otherwise the clause stops being a ratchet.
    #
    # The thirteenth is ``index()`` of the PageController of plan 09-04, the
    # first route of the user page class. It cannot be demanded before that plan
    # has run, or this gate would stand red for every plan in between, which is
    # the very state the class was added early to avoid. So the bound arms
    # itself: the moment the controller is on disk the ratchet stands at 13, and
    # a page route that is lost or silently unclassified is a red test from then
    # on.
    #
    # Plan 27-07 adds three admin routes (probe start, probe state and the
    # downward write of the profile), all on ProfileSettingsController, so
    # the bound stands three higher from here on.
    #
    # Plan 36-03 adds GET /storages/gone on ReconcileController, the storage
    # question of D-36-14. Counted on 2026-10-20 before it, the sources declared
    # eighteen routes, so the bound had fallen behind; it moves to the count of
    # today, nineteen, and the branch without the page controller to one less.
    #
    # Plan 41-06 adds POST /admin/pause on SettingsController, the switch of
    # the backup pause (issue #37), so the bound stands one higher.
    #
    # Plan 43-15 adds GET /reconcile/doc-keys on ReconcileController, the
    # document key route of D-43-14, so the bound stands one higher again.
    if PAGE_CONTROLLER.is_file():
        assert len(routes) >= 21  # plan 43-15: twenty routes plus /reconcile/doc-keys
    else:
        assert len(routes) >= 20  # plan 43-15: twenty routes plus /reconcile/doc-keys


def test_every_guard_hands_the_request_to_the_one_check() -> None:
    # The name of the guard says nothing about what it does. A controller that
    # goes back to a comparison of its own would keep every rule above green.
    for name, source in _controller_sources():
        if any(route.kind == "exapp" for route in routes_of(name, source)):
            assert _GUARD_BODY.findall(source) == ["$this->backendCaller->refusal($this->request)"], name


def test_every_controller_of_the_app_carries_at_least_one_route() -> None:
    # A controller without a route is either dead code or a class the gate is
    # silently ignoring, and both are worth knowing about.
    unrouted = [name for name, source in _controller_sources() if not routes_of(name, source)]

    assert unrouted == []


# -- self tests: the gate has to report both failures ----------------------

_GUARDED = """<?php

class ExampleController extends OCSController {
\t/**
\t * A docblock, so that the attribute walk has a wall to stop at.
\t */
\t#[\\OCP\\AppFramework\\Http\\Attribute\\ExAppRequired]
\t#[\\OCP\\AppFramework\\Http\\Attribute\\NoCSRFRequired]
\t#[\\OCP\\AppFramework\\Http\\Attribute\\ApiRoute(verb: 'GET', url: '/things')]
\tpublic function things(): DataResponse {
\t\t$foreign = $this->rejectForeignCaller();
\t\tif ($foreign !== null) {
\t\t\treturn $foreign;
\t\t}

\t\treturn new DataResponse([]);
\t}
}
"""


def test_a_fully_guarded_route_is_clean() -> None:
    # The counter sample of the two below. Without it a gate that reported every
    # route as broken would also pass both failure tests.
    assert scan_source("ExampleController.php", _GUARDED) == []
    assert len(routes_of("ExampleController.php", _GUARDED)) == 1


def test_missing_exapp_required_is_reported() -> None:
    source = _GUARDED.replace("\t#[\\OCP\\AppFramework\\Http\\Attribute\\ExAppRequired]\n", "")

    violations = scan_source("ExampleController.php", source)

    assert len(violations) == 1
    assert "ExAppRequired" in violations[0]
    assert "ExampleController.php" in violations[0]
    assert "things()" in violations[0]


def test_missing_reject_foreign_caller_is_reported() -> None:
    source = _GUARDED.replace("\t\t$foreign = $this->rejectForeignCaller();\n", "")

    violations = scan_source("ExampleController.php", source)

    assert len(violations) == 1
    assert "rejectForeignCaller" in violations[0]
    assert "ExampleController.php" in violations[0]
    assert "things()" in violations[0]


def test_the_guard_has_to_be_the_first_statement() -> None:
    # Second in the body is not good enough, and this is the shape in which the
    # protection realistically erodes: somebody adds "just one cheap line" in
    # front of it, and that line runs for a caller that has no business being
    # here at all.
    source = _GUARDED.replace(
        "\t\t$foreign = $this->rejectForeignCaller();\n",
        "\t\t$this->logger->info('a line in front of the guard');\n\t\t$foreign = $this->rejectForeignCaller();\n",
    )

    violations = scan_source("ExampleController.php", source)

    assert len(violations) == 1
    assert "first" in violations[0]


_GUARD_LINE = f"\t\t{GUARD_STATEMENT}\n"
_BRACE_LINE = "\tpublic function things(): DataResponse {\n"


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (_GUARD_LINE, f"\t\t/* x */ $this->doIt();\n{_GUARD_LINE}"),
        (_GUARD_LINE, f"\t\t/* x\n\t\t * y\n\t\t */ $this->doIt();\n{_GUARD_LINE}"),
        (_GUARD_LINE, f"\t\t/** x */ /* y */ $this->doIt();\n{_GUARD_LINE}"),
        (_GUARD_LINE, f"\t\t// x ?><?php $this->doIt();\n{_GUARD_LINE}"),
        (_GUARD_LINE, f"\t\t# x ?><?php $this->doIt();\n{_GUARD_LINE}"),
        (_GUARD_LINE, f"\t\t$this->doIt(); {GUARD_STATEMENT}\n"),
        (_GUARD_LINE, "\t\t$foreign = $this->doIt() ?? $this->rejectForeignCaller();\n"),
        (_GUARD_LINE, "\t\t$foreign = $this->rejectForeignCaller() ?? $this->doIt();\n"),
        (_GUARD_LINE, "\t\t$this->rejectForeignCaller();\n"),
        (_GUARD_LINE, "\t\t$foreign = null; // $this->rejectForeignCaller();\n"),
        (_GUARD_LINE, f"\t\t/* {GUARD_STATEMENT} */\n"),
        (_GUARD_LINE, f"\t\tif ($this->doIt()) {{\n\t{_GUARD_LINE}\t\t}}\n"),
        (_BRACE_LINE, "\tpublic function things(): DataResponse { $this->doIt();\n"),
        (_BRACE_LINE, "\tpublic function things(): DataResponse { /* x */ $this->doIt();\n"),
        (_BRACE_LINE, "\tpublic function things(string $a = '{ // /*'): DataResponse { $this->doIt();\n"),
        (_BRACE_LINE, "\tpublic function things(): DataResponse\n\t{ $this->doIt();\n"),
    ],
)
def test_code_in_front_of_the_guard_is_reported(old: str, new: str) -> None:
    assert _GUARDED.count(old) == 1

    violations = scan_source("ExampleController.php", _GUARDED.replace(old, new))

    assert len(violations) == 1
    assert "first" in violations[0]


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (_GUARD_LINE, f"\t\t/* x; */ // y; {{\n\t\t# z;\n\n{_GUARD_LINE}"),
        (_GUARD_LINE, f"\t\t/* x */ {GUARD_STATEMENT} // y\n"),
        (_BRACE_LINE, "\tpublic function things(): DataResponse { // x\n"),
        (_BRACE_LINE, "\tpublic function things(string $a = '{ // /*'): DataResponse {\n"),
        (_BRACE_LINE, "\tpublic function things(\n\t\tint $a, // it's { here\n\t): DataResponse {\n"),
    ],
)
def test_a_comment_in_front_of_the_guard_is_no_statement(old: str, new: str) -> None:
    assert _GUARDED.count(old) == 1

    assert scan_source("ExampleController.php", _GUARDED.replace(old, new)) == []


# -- self tests: the admin class has its own, stricter rule ----------------

_ADMIN = """<?php

class AdminSettingsController extends Controller {
\t/**
\t * A docblock, so that the attribute walk has a wall to stop at.
\t */
\t#[\\OCP\\AppFramework\\Http\\Attribute\\FrontpageRoute(verb: 'GET', url: '/settings/admin')]
\tpublic function index(): TemplateResponse {
\t\treturn new TemplateResponse(Application::APP_ID, 'admin');
\t}
}
"""


def _admin_route_carrying(attribute: str) -> str:
    """The clean admin sample with one more attribute above the same method."""
    marker = "\t#[\\OCP\\AppFramework\\Http\\Attribute\\FrontpageRoute"
    replacement = f"\t#[\\OCP\\AppFramework\\Http\\Attribute\\{attribute}]\n{marker}"
    return _ADMIN.replace(marker, replacement, 1)


def test_a_clean_admin_route_is_clean() -> None:
    # The counter sample of the four below, and at the same time the proof that
    # an admin controller is a controller as far as this gate is concerned: the
    # route is counted, so a class of nothing but FrontpageRoute methods can
    # satisfy test_every_controller_of_the_app_carries_at_least_one_route.
    routes = routes_of("AdminSettingsController.php", _ADMIN)

    assert scan_source("AdminSettingsController.php", _ADMIN) == []
    assert len(routes) == 1
    assert routes[0].kind == "admin"


def test_an_admin_route_needs_no_reject_foreign_caller() -> None:
    # The loosening of this plan, written down so that it cannot be undone by
    # accident. There is no ExApp caller on an admin route, so there is nothing
    # for the comparison to reject, and demanding it would force a meaningless
    # call into every settings page method.
    assert GUARD_CALL not in _ADMIN
    assert scan_source("AdminSettingsController.php", _ADMIN) == []


def test_no_admin_required_on_an_admin_route_is_reported() -> None:
    # Since phase 9 this sample is judged by the third class and no longer by
    # the admin list, because FrontpageRoute plus NoAdminRequired is the
    # attribute combination of a user page. That is the clause that makes the
    # third class safe rather than a loophole in the admin one: the route is now
    # an INCOMPLETE user page, NoCSRFRequired is missing, and it is reported for
    # that. A half lowered admin route is red either way, which is the whole
    # point of making both lowering attributes mandatory.
    violations = scan_source("AdminSettingsController.php", _admin_route_carrying("NoAdminRequired"))

    assert len(violations) == 1
    assert "NoCSRFRequired" in violations[0]
    assert "half lowered admin route" in violations[0]
    assert "AdminSettingsController.php" in violations[0]
    assert "index()" in violations[0]


def test_public_page_on_an_admin_route_is_reported() -> None:
    violations = scan_source("AdminSettingsController.php", _admin_route_carrying("PublicPage"))

    assert len(violations) == 1
    assert "PublicPage" in violations[0]
    assert "index()" in violations[0]


def test_no_csrf_required_on_an_admin_route_is_reported() -> None:
    # Harmless on an ExApp route, where the credential is the signed AppAPI
    # header and no session is involved, and the opposite on a settings page:
    # that route is reached by a browser session, so the token is the only thing
    # that keeps a foreign page from acting as the logged in admin.
    #
    # The exemption of the third class does not contradict that. It is granted
    # to a route that only reads, so there is no state a forged request could
    # change, and it is granted only together with NoAdminRequired, which is why
    # this sample is reported: it is a user page missing the other half.
    violations = scan_source("AdminSettingsController.php", _admin_route_carrying("NoCSRFRequired"))

    assert len(violations) == 1
    assert "NoAdminRequired" in violations[0]
    assert "half lowered admin route" in violations[0]
    assert "index()" in violations[0]


def test_a_route_that_mixes_the_two_old_classes_stays_admin() -> None:
    # The rule that predates the third class and is not lifted by it: a method
    # carrying both route attributes is judged as admin, the stricter of the
    # two. Without this the new class would be a way around the admin list, by
    # hanging FrontpageRoute and one lowering attribute on an ExApp route. It is
    # also the case that keeps the first two entries of FORBIDDEN_ON_ADMIN_ROUTE
    # reachable, so the list is checked here and not only spelled out.
    mixed = _admin_route_carrying("NoAdminRequired").replace(
        "\t#[\\OCP\\AppFramework\\Http\\Attribute\\FrontpageRoute",
        "\t#[\\OCP\\AppFramework\\Http\\Attribute\\ApiRoute(verb: 'GET', url: '/mixed')]\n"
        "\t#[\\OCP\\AppFramework\\Http\\Attribute\\FrontpageRoute",
        1,
    )

    routes = routes_of("AdminSettingsController.php", mixed)
    violations = scan_source("AdminSettingsController.php", mixed)

    assert len(routes) == 1
    assert routes[0].kind == "admin"
    assert len(violations) == 1
    assert "NoAdminRequired" in violations[0]


def test_exapp_required_on_an_admin_route_is_reported() -> None:
    # Mixing the two classes is the mistake pitfall 7 and pitfall 10 describe
    # together, and it points the protection the wrong way round: the admin's
    # own browser would no longer reach the page, while every registered
    # foreign container would.
    violations = scan_source("AdminSettingsController.php", _admin_route_carrying("ExAppRequired"))

    assert len(violations) == 1
    assert "ExAppRequired" in violations[0]
    assert "index()" in violations[0]


def test_admin_access_without_a_user_on_an_admin_route_is_reported() -> None:
    violations = scan_source("AdminSettingsController.php", _admin_route_carrying("AppApiAdminAccessWithoutUser"))

    assert len(violations) == 1
    assert "AppApiAdminAccessWithoutUser" in violations[0]
    assert "index()" in violations[0]


# -- self tests: the third class, the user page ----------------------------

_USER_PAGE = """<?php

class PageController extends Controller {
\t/**
\t * A docblock, so that the attribute walk has a wall to stop at.
\t */
\t#[\\OCP\\AppFramework\\Http\\Attribute\\NoAdminRequired]
\t#[\\OCP\\AppFramework\\Http\\Attribute\\NoCSRFRequired]
\t#[\\OCP\\AppFramework\\Http\\Attribute\\FrontpageRoute(verb: 'GET', url: '/')]
\tpublic function index(): TemplateResponse {
\t\treturn new TemplateResponse(Application::APP_ID, 'search');
\t}
}
"""


def _user_page_without(attribute: str) -> str:
    """The clean user page sample with one of its two mandatory attributes gone."""
    line = f"\t#[\\OCP\\AppFramework\\Http\\Attribute\\{attribute}]\n"
    assert line in _USER_PAGE, f"{attribute} is not spelled the way this helper removes it"
    return _USER_PAGE.replace(line, "", 1)


def _user_page_carrying(attribute: str) -> str:
    """The clean user page sample with one more attribute above the same method."""
    marker = "\t#[\\OCP\\AppFramework\\Http\\Attribute\\FrontpageRoute"
    replacement = f"\t#[\\OCP\\AppFramework\\Http\\Attribute\\{attribute}]\n{marker}"
    return _USER_PAGE.replace(marker, replacement, 1)


def test_a_clean_user_page_route_is_clean() -> None:
    # The counter sample of the four below, and the proof that the class is
    # entered at all: without it a gate that reported every user page as broken
    # would pass all four failure tests as well.
    routes = routes_of("PageController.php", _USER_PAGE)

    assert scan_source("PageController.php", _USER_PAGE) == []
    assert len(routes) == 1
    assert routes[0].kind == "userpage"


def test_a_user_page_without_no_admin_required_is_reported() -> None:
    # This is the shape the admin class erodes in, and the reason both lowering
    # attributes are mandatory rather than merely allowed. The sample carries
    # FrontpageRoute and NoCSRFRequired, so the attribute combination already
    # puts it in the third class, and the rule that fires is the new one: a
    # mandatory attribute is missing, so this is a half lowered admin route and
    # not a page. Whichever of the two rules catches it, it is never green.
    routes = routes_of("PageController.php", _user_page_without("NoAdminRequired"))
    violations = scan_source("PageController.php", _user_page_without("NoAdminRequired"))

    assert len(routes) == 1
    assert len(violations) == 1
    assert "NoAdminRequired" in violations[0]
    assert "half lowered admin route" in violations[0]
    assert "index()" in violations[0]


def test_a_user_page_without_no_csrf_required_is_reported() -> None:
    # The mirror image, and the one that would otherwise look harmless: a page
    # that keeps the token requirement is not a security problem, it is a page
    # that is half in one class and half in the other, and the gate has no rule
    # it could judge such a route by. So it names the missing half.
    violations = scan_source("PageController.php", _user_page_without("NoCSRFRequired"))

    assert len(violations) == 1
    assert "NoCSRFRequired" in violations[0]
    assert "half lowered admin route" in violations[0]
    assert "index()" in violations[0]


def test_public_page_on_a_user_page_route_is_reported() -> None:
    # The one attribute the third class shares with the admin class as a
    # prohibition. NoAdminRequired lowers the page from an admin to any logged
    # in account, which is what it is for; PublicPage lowers it past the login
    # altogether, and the result page renders what one account may read.
    violations = scan_source("PageController.php", _user_page_carrying("PublicPage"))

    assert len(violations) == 1
    assert "PublicPage" in violations[0]
    assert "index()" in violations[0]


def test_exapp_required_on_a_user_page_route_is_reported() -> None:
    # Pitfall 7 again, one class further along: the attribute would point the
    # protection the wrong way round here too, locking out the browser session
    # the page exists for and letting in every registered container instead.
    violations = scan_source("PageController.php", _user_page_carrying("ExAppRequired"))

    assert len(violations) == 1
    assert "ExAppRequired" in violations[0]
    assert "index()" in violations[0]


def test_the_admin_class_did_not_get_softer() -> None:
    """The claim the third class was built on, held against the list itself.

    The class is a construction of the phase 9 research (assumption A6), and its
    whole justification is that it adds a class instead of shortening the admin
    list. That sentence is worth exactly as much as the test that goes red when
    somebody shortens the list anyway, which is a one line diff that reads like
    a tidy up and unlocks every settings route of this app.

    The expectation is written out here rather than derived from the constant,
    because a comparison of a constant against itself passes whatever it says.
    """
    assert set(FORBIDDEN_ON_ADMIN_ROUTE) == {
        "NoAdminRequired",
        "PublicPage",
        "NoCSRFRequired",
        "ExAppRequired",
        "AppApiAdminAccessWithoutUser",
    }
    assert len(FORBIDDEN_ON_ADMIN_ROUTE) == 5


def test_a_method_without_the_route_attribute_is_not_judged() -> None:
    # The private helpers of every controller are methods too, and they carry
    # neither attribute nor guard. Judging them would make the gate unusable and
    # therefore, in the end, deleted.
    source = """<?php

class ExampleController extends OCSController {
\tprivate function rejectForeignCaller(): ?DataResponse {
\t\treturn null;
\t}
}
"""

    assert routes_of("ExampleController.php", source) == []
    assert scan_source("ExampleController.php", source) == []
