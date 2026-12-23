"""No legacy hook path: the companion app hears restores through typed events only.

Weg B of phase 48 (D-01, D-04). The server's main branch throws an exception on
the legacy hook path, ``OC_Hook::connect`` and ``\\OCP\\Util::connectHook`` are
deprecated, and both trash bins announce a restore through the typed
``NodeRestoredEvent``: files_trashbin since Nextcloud 28, groupfolders from the
branch heads ee4447ac (stable33), df8b7e9a (stable34) and ae94cacc (stable35),
measured in 48-MESSUNG.md of the planning directory. A listener on the legacy
hook would therefore be dead code on new servers and a second signal path on
old ones, which is exactly what the owner decision for Weg B rules out.

This guard reads the sources, in the shape of ``test_php_acl_boundary.py``:
a functional test cannot prove the absence of a call path. Every count runs
over the code of a source with comments and string literals removed, and the
strippers keep the line count intact so a finding can name its line. The
staged sources below are the red proof that the counter sees what it judges.
"""

from __future__ import annotations

import re
from pathlib import Path

PHP_ROOT = Path(__file__).resolve().parents[2] / "php"

# The three shapes of the legacy hook path. connectHook and emitHook are
# static calls on OCP\Util (an arrow form would be a mock or a wrapper and is
# counted as well, to be safe); OC_Hook::connect is the private-API spelling.
_CONNECT_HOOK = re.compile(r"(?:::|->)\s*connectHook\s*\(")
_EMIT_HOOK = re.compile(r"(?:::|->)\s*emitHook\s*\(")
_OC_HOOK_CONNECT = re.compile(r"\bOC_Hook\s*::\s*connect\s*\(")
_PATTERNS = (_CONNECT_HOOK, _EMIT_HOOK, _OC_HOOK_CONNECT)

# Block comments, line comments and both kinds of string literal, after the
# pattern of test_php_acl_boundary.py. The hash sign is deliberately NOT a
# comment introducer: PHP 8 attributes begin with a hash and a bracket.
_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
_LINE_COMMENT = re.compile(r"//[^\n]*")
_DOUBLE_QUOTED = re.compile(r'"(?:\\.|[^"\\])*"', re.DOTALL)
_SINGLE_QUOTED = re.compile(r"'(?:\\.|[^'\\])*'", re.DOTALL)


def _blanked(match: re.Match[str]) -> str:
    """The newlines of the removed stretch, so line numbers survive the strip."""
    return "\n" * match.group(0).count("\n")


def code_of(source: str) -> str:
    """One PHP source with comments and string literals removed, lines kept.

    Block comments go first, because a line comment inside a docblock is part
    of the docblock; the literals go last, so a slash inside a string cannot
    start a comment that eats the rest of the file. Every removed stretch is
    replaced by its own newlines, which is what lets a finding name the line
    it stands on.
    """
    without_comments = _LINE_COMMENT.sub("", _BLOCK_COMMENT.sub(_blanked, source))

    return _SINGLE_QUOTED.sub(_blanked, _DOUBLE_QUOTED.sub(_blanked, without_comments))


def php_sources() -> list[tuple[str, str]]:
    """Every PHP source under php/, without vendor trees, in a fixed order.

    php/vendor is the composer tree of the app, php/tools/**/vendor are the
    composer trees of the gates; both are foreign code this guard does not
    judge.
    """
    return [
        (path.relative_to(PHP_ROOT).as_posix(), path.read_text(encoding="utf-8"))
        for path in sorted(PHP_ROOT.rglob("*.php"))
        if "vendor" not in path.relative_to(PHP_ROOT).parts
    ]


def hook_findings(sources: list[tuple[str, str]]) -> list[str]:
    """Every call of the legacy hook path, one line each, with file and line."""
    findings = []
    for name, source in sources:
        for lineno, line in enumerate(code_of(source).splitlines(), start=1):
            for pattern in _PATTERNS:
                for match in pattern.finditer(line):
                    findings.append(f"{name}:{lineno}: {match.group(0).strip()}")

    return findings


# -- the real tree ---------------------------------------------------------


def test_the_guard_reads_php_sources_at_all() -> None:
    # Anti vacuity: a renamed directory would leave every count below running
    # over an empty list, and an empty list agrees with every rule there is.
    names = {name for name, _ in php_sources()}

    assert PHP_ROOT.is_dir(), f"{PHP_ROOT} is not a directory"
    assert "lib/AppInfo/Application.php" in names
    assert "lib/Listener/FileEventListener.php" in names
    assert len(names) > 50, f"php/ holds {len(names)} sources, too few to be the tree"


def test_the_tree_has_no_call_of_the_legacy_hook_path() -> None:
    assert hook_findings(php_sources()) == []


# -- self tests: the guard has to report what it judges ----------------------

_WITH_UTIL_CONNECT = """<?php

namespace OCA\\Findling\\AppInfo;

use OCP\\Util;

final class Application {
	public function boot(): void {
		Util::connectHook('OCA\\\\Files_Trashbin\\\\Trashbin', 'post_restore', $this, 'onRestore');
	}
}
"""

_WITH_FQ_CONNECT = """<?php

final class Application {
	public function boot(): void {
		\\OCP\\Util::connectHook('OCA\\\\Files_Trashbin\\\\Trashbin', 'post_restore', $this, 'onRestore');
	}
}
"""

_WITH_OC_HOOK = """<?php

final class Application {
	public function boot(): void {
		\\OC_Hook::connect('OCA\\\\Files_Trashbin\\\\Trashbin', 'post_restore', $this, 'onRestore');
	}
}
"""


def test_a_staged_util_connect_hook_is_reported_once_with_file_and_line() -> None:
    grown = [*php_sources(), ("lib/AppInfo/Staged.php", _WITH_UTIL_CONNECT)]

    findings = hook_findings(grown)

    assert len(findings) == 1
    assert findings[0].startswith("lib/AppInfo/Staged.php:9:")


def test_a_staged_fully_qualified_connect_hook_is_reported_once() -> None:
    grown = [*php_sources(), ("lib/AppInfo/Staged.php", _WITH_FQ_CONNECT)]

    findings = hook_findings(grown)

    assert len(findings) == 1
    assert findings[0].startswith("lib/AppInfo/Staged.php:5:")


def test_a_staged_oc_hook_connect_is_reported_once() -> None:
    grown = [*php_sources(), ("lib/AppInfo/Staged.php", _WITH_OC_HOOK)]

    findings = hook_findings(grown)

    assert len(findings) == 1
    assert findings[0].startswith("lib/AppInfo/Staged.php:5:")


_DOCBLOCK_AND_STRING_ONLY = """<?php

/**
 * Weg A would have been Util::connectHook('post_restore'), and this docblock
 * explains why it is not: \\OC_Hook::connect() throws on the main branch.
 */
final class Listener {
	// A second explanation behind two slashes: ->emitHook() is the old way.
	public function handle(): void {
		$reason = 'Util::connectHook';
		$other = "\\\\OC_Hook::connect(";
	}
}
"""


def test_a_name_in_a_docblock_or_a_string_is_not_a_call_site() -> None:
    # The sources of this app explain the legacy names in prose; a guard that
    # counted its own explanations would be deleted by the next reader.
    assert hook_findings([("lib/Listener/Prose.php", _DOCBLOCK_AND_STRING_ONLY)]) == []
