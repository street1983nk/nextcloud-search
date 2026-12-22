"""The one advisory pip-audit passes over, and the measurements it rests on (owner 2026-12-22).

CVE-2026-137940 (GHSA-rr9w-vmjp-9cg9) hits Pillow 13.0.0. That is the newest
Pillow there is and the advisory names no fix version, so there is nothing to
upgrade to, and ``pip-audit --strict`` stood red on main and on every pull
request from the day the advisory appeared. A gate that is always red no
longer reports the next real finding, hence one named exception in
``.github/workflows/security.yml``.

The flaw sits in ``PIL.ImageMath``: INT32_MIN divided or taken modulo by -1
traps. It needs a program that runs an ImageMath divide or modulo over an
image an attacker controls. Findling does read foreign images (extract/image.py
and extract/raster.py), which is why the exception is not taken on trust here.
This file holds four things against it:

- the workflow ignores exactly the advisories cleared below and nothing else,
  because the one way such an exception goes wrong is that it grows,
- nothing under ``backend/src`` names ImageMath,
- no installed distribution other than Pillow itself names ImageMath in its
  Python sources, measured on every run in the environment the suite runs in
  (first measured by hand on 2026-12-22: 70 distributions, no hit; inside
  Pillow only ImageMath.py and its compiled half name it, so neither ImageOps
  nor a file plugin reaches it),
- the exception is bound to the Pillow release it was cleared for: the day the
  lock moves to another Pillow this file fails, and whoever moves it has to
  look whether the advisory is fixed and take the exception out.
"""

from __future__ import annotations

import importlib.metadata
import re
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SECURITY_YML = REPO_ROOT / ".github" / "workflows" / "security.yml"
SOURCES = REPO_ROOT / "backend" / "src"
LOCK = REPO_ROOT / "backend" / "uv.lock"

# Advisory -> the Pillow release it was cleared for. One entry, and a second
# one needs the same measurements and the owner's word.
IGNORED_VULNS = {"CVE-2026-137940": "13.0.0"}

NEEDLE = "ImageMath"
PILLOW = "pillow"


def read_security_yml() -> str:
    return SECURITY_YML.read_text(encoding="utf-8")


def ignore_findings(workflow: str) -> list[str]:
    """Every --ignore-vuln names an advisory this file knows, and every audit carries each of them once."""
    ignored = re.findall(r"--ignore-vuln (\S+)", workflow)
    audits = workflow.count("pip-audit --strict")
    findings = [f"advisory {vuln} is ignored but not cleared here" for vuln in ignored if vuln not in IGNORED_VULNS]
    if len(ignored) != audits * len(IGNORED_VULNS):
        findings.append(f"{audits} audits carry {len(ignored)} exceptions, expected {audits * len(IGNORED_VULNS)}")
    return findings


def sources_naming(needle: str, root: Path) -> list[str]:
    """The Python files under root that name needle, as posix paths relative to root."""
    return sorted(
        path.relative_to(root).as_posix()
        for path in root.rglob("*.py")
        if needle in path.read_text(encoding="utf-8", errors="replace")
    )


def distributions_naming(needle: str, *, skip: frozenset[str]) -> dict[str, list[str]]:
    """Installed distributions whose Python sources name needle, by normalised name; skip leaves some out."""
    found: dict[str, list[str]] = {}
    for dist in importlib.metadata.distributions():
        name = re.sub(r"[-_.]+", "-", dist.metadata["Name"] or "").lower()
        if not name or name in skip:
            continue
        for entry in dist.files or []:
            if entry.suffix != ".py":
                continue
            path = Path(str(entry.locate()))
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if needle in text:
                found.setdefault(name, []).append(entry.as_posix())
    return found


def locked_version(name: str) -> str:
    packages = tomllib.loads(LOCK.read_text(encoding="utf-8"))["package"]
    versions = [package["version"] for package in packages if package["name"] == name]
    assert len(versions) == 1, f"{name} stands {len(versions)} times in the lock"
    return versions[0]


def test_the_audit_passes_over_exactly_the_cleared_advisories() -> None:
    assert ignore_findings(read_security_yml()) == []


def test_the_ignore_rule_fires() -> None:
    workflow = read_security_yml()
    flag = "--ignore-vuln CVE-2026-137940"
    assert workflow.count(flag) == 1
    assert ignore_findings(workflow.replace(flag, f"{flag} --ignore-vuln CVE-1")) == [
        "advisory CVE-1 is ignored but not cleared here",
        "1 audits carry 2 exceptions, expected 1",
    ]
    assert ignore_findings(workflow.replace(f" {flag}", "")) == ["1 audits carry 0 exceptions, expected 1"]


def test_no_source_of_findling_names_imagemath() -> None:
    assert sources_naming(NEEDLE, SOURCES) == []


def test_no_installed_distribution_but_pillow_names_imagemath() -> None:
    assert distributions_naming(NEEDLE, skip=frozenset({PILLOW})) == {}


def test_the_search_over_the_distributions_finds_imagemath_where_it_is() -> None:
    """Positive control: the same search, Pillow not left out, finds the module the advisory is about."""
    found = distributions_naming(NEEDLE, skip=frozenset())
    assert "PIL/ImageMath.py" in found.get(PILLOW, []), sorted(found)


def test_the_search_over_the_sources_finds_a_planted_name(tmp_path: Path) -> None:
    """Positive control for the source search: a planted file is reported, a clean one is not."""
    (tmp_path / "deep").mkdir()
    (tmp_path / "deep" / "uses.py").write_text("from PIL import ImageMath\n", encoding="utf-8")
    (tmp_path / "clean.py").write_text("from PIL import Image\n", encoding="utf-8")
    assert sources_naming(NEEDLE, tmp_path) == ["deep/uses.py"]


def test_the_exception_is_bound_to_the_pillow_it_was_cleared_for() -> None:
    """A new Pillow in the lock ends the exception: look whether the advisory is fixed, then take it out."""
    for vuln, cleared in IGNORED_VULNS.items():
        assert locked_version(PILLOW) == cleared, f"{vuln} was cleared for Pillow {cleared} only"
