"""The house rules of the measurement scripts, as a gate instead of a review note.

docs/measurements holds the scripts of every measurement this project has run,
next to the raw data they produced. They are copied onto a rented Linux box and
started there, which puts them under the same promises as the operating tools of
scripts/ops, and test_ops_scripts.py holds those promises only for that one
directory.

The part of this file that exists first is the recipe of the tree hash. Both
predecessor reports claim that the image and the working tree are the same state,
and in both the raw data of that step is empty: 40-abbild.log line 52 carries the
section title "Baumhash im Abbild" and nothing under it, and 61-wechsel.txt line
4 carries its English counterpart and nothing under it. The cause in 40-abbild.sh
is a docker run without -i, so the python in the image got no standard input and
read EOF at once. The answer of plan 10-01 is a recipe in a file that is called
with arguments, and these assertions are what keeps that recipe from drifting:
the two figures of this commit are written down, and a hash over nothing is a
failure rather than a result.

The rest of this file has two scopes of different width, and the difference is
the point rather than an oversight. Wide, over every .py and .sh under
docs/measurements/**/skripte/: no carriage return and no dash. Both hold for the
whole stock since plan 10-01 renormalised five files and added the checkout rule
that keeps them normalised, so the wide scope is a statement about the tree and
not a wager on it.

Narrow, over the run directories written under these rules: a shebang on the
first line, no path of one machine, and no password on a command line. It is
narrow because 45-suchlast.py of the semantic run puts "/home/ubuntu/work" into
sys.path and imports drillhelfer from it, drillhelfer does not live in this
repository, and that file is history with its raw data lying next to it. A gate
that demanded it be rewritten would blur the origin of those raw data to buy
nothing, so the three promises that only a new script can keep are asked of the
new scripts. Two directories are new in that sense today, and the second one
joined in plan 11-03: the successor fassung of the language case script lives in
a run directory of its own, and it would have carried none of the three
promises if the narrow scope had stayed a single directory.

The youngest part of this file is the watchman over the DRIVEN fassung of that
script. Scripts under docs/measurements/<lauf>/skripte/ are the fassungen that
really ran, and their raw data lie next to them; a script that is corrected
afterwards makes every figure beside it unsupported. That rule was a sentence in
a head comment until plan 11-03 turned it into a digest.
"""

from __future__ import annotations

import ast
import datetime
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
MEASUREMENTS_DIR = REPO_ROOT / "docs" / "measurements"
RUN_DIR = MEASUREMENTS_DIR / "2026-09-vergleichsmessung-m7g" / "skripte"
FIX_RUN_DIR = MEASUREMENTS_DIR / "2026-09-werkzeugfixe" / "skripte"
V12_RUN_DIR = MEASUREMENTS_DIR / "2026-09-v12-messung" / "skripte"
# The run directory of the two successor fassungen of A1, the acceptance of
# 21.09.2026. It holds no raw data and never will: neither of its files ran.
# Addendum of 26.09.2026: both files ran on the v1.3 trip; their raw data lie in
# that run directory, not in this one (DRIVEN_SUCCESSOR_FASSUNGEN).
SUCCESSOR_RUN_DIR = MEASUREMENTS_DIR / "2026-09-nachfolgefassungen" / "skripte"
# The run directory of the v1.3 trip of phase 22. Its tools are written before
# the box stands, so until the trip none of them ran either. Addendum of
# 26.09.2026: the trip ran, and every tool of it is pinned in
# test_v13_gefahren.py (DRIVEN_V13_FASSUNGEN).
V13_RUN_DIR = MEASUREMENTS_DIR / "2026-09-v13-messung" / "skripte"
# The run directory of the acceptance trip of phase 28. The folder name is
# fixed by plan 28-01 even if the first box starts in September, because the
# tests of the plans 28-01 to 28-03 hang on it.
V14_RUN_DIR = MEASUREMENTS_DIR / "2026-10-abnahme-anfahrt" / "skripte"
# The run directory of the granite comparison of phase 35, plan 35-09. Its
# scripts fetch model artefacts and measure on the development machine first and
# on a bare box later, so they are written under the narrow rules from scratch.
GRANITE_RUN_DIR = MEASUREMENTS_DIR / "2026-10-granite-vergleich" / "skripte"
TREE_HASH = RUN_DIR / "40b-baumhash.py"
TREE_HASH_PROOF = RUN_DIR / "40b-baumhash.sh"
OPS_GATE = Path(__file__).resolve().parent / "test_ops_scripts.py"

# The directories the narrow scope covers. Written down as a tuple rather
# than globbed, because widening it is a decision and not a side effect of the
# next directory somebody creates: the semantic run of 05.09. must stay outside
# it, and the reason is in the docstring above.
#
# Three since plan 12-04, and the third one is such a decision rather than a
# consequence of its existence: the run directory of v1.2 is written from
# scratch under these rules, so every one of the three promises below can reach
# it. Its first file is the stock probe, which measures inside the container
# and therefore carries neither a route nor a password to begin with.
#
# Four since plan 16-03, and the fourth is the same kind of decision. The run
# directory of the successor fassungen of A1 holds 92c-wechsel.sh and
# 99d-filter-sortierung.sh, and the reason it belongs inside the narrow scope
# is 99d itself: its whole subject is where a password comes from, so the
# promise that no password stands on a command line has to reach it. The other
# two promises, no machine shape outside a comment and no carriage return,
# reach it for the same reason they reach the other three.
#
# Five since plan 22-02. The run directory of the v1.3 trip is written from
# scratch under these rules, and its image switch and its environment rebuild
# are copied onto the same box as the rest, so all three promises reach it.
#
# Six since plan 28-01. The run directory of the acceptance trip of phase 28 is
# written from scratch under these rules too: its subset tool reads the corpus
# of the box and its later cell tools log in with a password, so the promises
# on shebang, carriage return, dash, machine path and password reach it.
#
# Seven since plan 35-09. The run directory of the granite comparison downloads
# model artefacts and runs the same tools later on a bare box, so the same five
# promises reach it.
NARROW_SCOPE_DIRS = (
    RUN_DIR,
    FIX_RUN_DIR,
    V12_RUN_DIR,
    SUCCESSOR_RUN_DIR,
    V13_RUN_DIR,
    V14_RUN_DIR,
    GRANITE_RUN_DIR,
)

# The driven fassung of the language cases and its successor. The first one is
# evidence and must not move, the second one is the fix of DI-10-02.
DRIVEN_LANGUAGE_CASES = RUN_DIR / "98-sprachfaelle.sh"
SUCCESSOR_LANGUAGE_CASES = FIX_RUN_DIR / "98b-sprachfaelle.sh"

# The two successor fassungen of auflage A1 of the acceptance of 21.09.2026.
# 92c follows 92b for finding L-03, 99d follows 99c for finding L-04, and
# neither of them ran: the box was taken down on 21.09.2026, so their
# acceptance criterion was form, digest and static analysis. That sentence
# stands in the head of each file and is asserted below, because a fassung
# somebody later mistakes for a measured one is the finding these two would
# otherwise create. Addendum of 26.09.2026: both ran on the v1.3 trip and are
# pinned in DRIVEN_SUCCESSOR_FASSUNGEN; the head sentence stays byte for byte.
SUCCESSOR_IMAGE_SWITCH = SUCCESSOR_RUN_DIR / "92c-wechsel.sh"
SUCCESSOR_FILTER_SORT = SUCCESSOR_RUN_DIR / "99d-filter-sortierung.sh"
NOT_DRIVEN = "DIESE FASSUNG IST NICHT GEFAHREN"

# The name of the path variable of the password file. It is the one
# 98c-sprachfaelle.sh of the same trip carries, which is why the gate holds
# both files against it: a successor that invented a third name would read the
# same file and be unreachable for the run plan that hands the old one over.
PWFILE_DEFAULT = 'PWFILE="${PWFILE:-'

# The line of 99d that asks the environment, written down so that the order of
# the two sources can be asserted rather than described. The environment stays
# the permitted shape of V14 and comes first; the file is the second way, the
# one the rest of the tools of that run directory go.
ENVIRONMENT_FIRST = r'''eval "printf '%s' \"\${$PASSWORT_ENV:-}\"" >"$PWFELD"'''
PWFILE_READ = 'sudo cat "$PWFILE"'

# The probe of the v1.2 run: the foreign stock, counted in the process of the
# container instead of over the capped OCS route (DI-10-02, DI-11-01).
STOCK_PROBE = V12_RUN_DIR / "73-bestand-sonde.py"

# The three refusal contracts of the v1.2 run that hold without a box: the
# language case fassung checks CI_LAUF before the first sudo, docker or curl
# call, the cron precheck decides its branch before everything else, and the
# rewarm tool of step 8 decides its auspraegung before it so much as creates a
# raw file.
V12_LANGUAGE_CASES = V12_RUN_DIR / "98c-sprachfaelle.sh"
V12_CRON_PRECHECK = V12_RUN_DIR / "97-cron-vorpruefung.sh"
V12_REWARM = V12_RUN_DIR / "95b-wiederaufwaermen.sh"

# The MEM-02 tool of step 8b, and the two figures its whole verdict hangs on.
# The measure is written down word for word, and so is the formulation it must
# never carry: the difference between the two is the difference between a
# measured saving and an invented one. docs/performance.md says so in the
# section that names the measure, and the tool repeats it rather than referring
# to it, because a raw file is read on its own.
V12_BASELOAD_RETURN = V12_RUN_DIR / "94b-grundlast-rueckkehr.sh"
MEASURE_OF_MEM_02 = "Rueckkehr zur Grundlast nach einem Indexlauf"
FORBIDDEN_MEASURE = "Grundlast minus"
BASELOAD_RETURN_ABORTS = ("exit 29", "exit 31", "exit 32", "exit 33")

# The two helpers of scripts/ops the MEM-02 tool calls, and the state they are
# in. Written down and not recomputed from the files under test, for the reason
# the two fassung watchmen above give: a gate that asks the file for its own
# expectation agrees with it whatever it comes to say.
#
# The digests are taken over the bytes with carriage returns folded away, which
# the two watchmen above do not need to do. rss_digest.py was checked out on
# this machine before scripts/ops/*.py got its eol=lf rule, so the working copy
# carries CRLF while the blob and every runner carry LF. A digest over the raw
# bytes would therefore be red on one of the two machines no matter which one
# it was measured on, and a gate that is red on a green tree is a gate somebody
# switches off.
RSS_SAMPLER = REPO_ROOT / "scripts" / "ops" / "rss_sampler.sh"
RSS_DIGEST = REPO_ROOT / "scripts" / "ops" / "rss_digest.py"
RSS_SAMPLER_SHA256 = "c10a7074a0e7900111a255753fff5f67f5f7169b99a629467cc1c50e3e1d9976"
RSS_DIGEST_SHA256 = "f845da16dff0cf6905f38d2618b757eddd32040491b2c2dd9f97d5373f774dd5"

# The filter and sort tool of step 6b, the block the owner ordered on
# 19.09.2026 (D-01), and the four names its two silent failures hang on.
#
# SORT_MODES_NAME is the table of the product, not a list repeated here: the
# gate below reads the three sort names out of the source of the package and
# holds them against the one place the tool writes them down. A fourth name in
# the tool would be a heading over figures that are relevance all along,
# because an unknown name falls back to relevance without saying so.
#
# NEXT_LINK_MARK is the markup the next link carries. Pulling it out of the
# answer is the whole difference between measuring the paging and measuring the
# silent fall back to page 1: a hand built address without the fingerprint gets
# thrown back, and the page answers 200 and fast while it does (13-08).
#
# LOAD_TOOL is the calibrated load tool of step 6. It asks the OCS route, and
# the OCS providers know neither types nor sort (13-12), so a call from this
# block would measure unfiltered and say so nowhere.
V12_FILTER_SORT = V12_RUN_DIR / "99c-filter-sortierung.sh"
SEARCH_MODULE = REPO_ROOT / "backend" / "src" / "findling" / "index" / "search.py"
SORT_MODES_NAME = "SORT_MODES"
SORT_MODES_IN_THE_TOOL = re.compile(r'SORTIERMODI="\$\{SORTIERMODI:-([^}]*)\}"')
NEXT_LINK_MARK = "findling-pager__step--next"
# The parameter that says WHERE inside a result somebody stands. Page 1 carries
# no position at all, so the tool may build its address; every later page has
# to come out of the answer, cursor and fingerprint included. This shape in the
# code of the tool is therefore a self built position and the gate is red.
BUILT_POSITION = "page="
LOAD_TOOL = "search_load.py"
FILTER_SORT_ABORTS = ("exit 29", "exit 34", "exit 35")

# The image switch of block 13b, plan 15-06, and the four names its refusals
# hang on.
#
# REQUIRED_DIGEST is the one input this tool has no default for. The pointer
# :dev moves with every green run of the image pipeline, and the path filter of
# docker.yml reaches into backend/**, so a new test file moves it without
# changing a line of the image. A default here would be a default for the
# measured object.
#
# THE_COUNT_BEFORE_RM_DATA is the call, not the definition of the function: a
# gate that accepted the definition would be green for a file that defines the
# count and never runs it. THE_DANGEROUS_SWITCH is the line of 07.09.2026, when
# a second Nextcloud on the same docker daemon removed the measuring volume of
# the first one, because the volume name of an ExApp follows from its app id
# alone.
#
# THE_TREE_HASH_PROOF is called as a script and never rebuilt inside the switch:
# a proof that brings its own arithmetic proves itself only.
V12_IMAGE_SWITCH = V12_RUN_DIR / "92b-wechsel.sh"
REQUIRED_DIGEST = "ABBILD_DIGEST"
THE_COUNT_BEFORE_RM_DATA = 'nextclouds_zaehlen >"$WORK/'
THE_DANGEROUS_SWITCH = "--rm-data"
# How far above the switch the count may stand, counted in code lines with the
# comments already removed. The runbook says "unmittelbar davor" and a gate that
# only asked for a count SOMEWHERE above would be green for a second --rm-data
# appended at the end of the file, which is the very shape this gate exists to
# catch. Ten lines is the section the switch lives in and not a round number: the
# two calls of the driven order stand four and five lines under their count.
THE_COUNT_IS_IMMEDIATE = 10
THE_TREE_HASH_PROOF = "40b-baumhash.sh"
THE_CGROUP = "/sys/fs/cgroup"
THE_HARD_LIMIT_IN_BYTES = "2147483648"
THE_LIMIT_OUT_OF_THE_CLIENT = ("HostConfig.Memory", ".Config.Memory")
IMAGE_SWITCH_ABORTS = ("exit 36", "exit 37", "exit 38", "exit 39")
# The cut of the first of the two pipelines this tool carries. Phase A judges
# without touching anything and ends here; the three refusals that have to fall
# before the first destructive command stand between this cut and the one of
# PIPELINE_CUT below.
VORLAUF_CUT = '} 2>&1 | tee "$WORK/vorlauf.txt"'

# The driven fassung of the image switch, the predecessor 92b-wechsel.sh was
# written after. It ran on 10.09.2026 and its raw data lie beside it, so it is
# evidence and not source: it is neither edited nor copied. Both figures are
# written down rather than recomputed from the file under test, for the reason
# the two language case watchmen give at their own definition.
DRIVEN_IMAGE_SWITCH = RUN_DIR / "92-wechsel.sh"
DRIVEN_IMAGE_SWITCH_SHA256 = "805d49fcfca8a3ee9f5ca5ae4cbdb26ec5da1c1b9d8fd5101669fd8b83837584"
DRIVEN_IMAGE_SWITCH_BYTES = 15705

# The user route the rewarm measurement reads its figures at, and the route it
# must never read them at. The second one is the trap of step 8: after a
# release the diagnosis route reports a full semantic side because it loads,
# while the user routes report an empty one because they are not allowed to.
USER_SEARCH_ROUTE = "/ocs/v2.php/search/providers/findling/search"
DIAGNOSIS_ROUTE = "/diagnose"

# The line the block of the rewarm tool ends on, and the three aborts that have
# to stand below it. The cut is written down rather than searched for loosely,
# because a gate that cut at the word "tee" would also cut at the sudo tee of
# drop_caches, which stands inside the block and is not an end of anything.
PIPELINE_CUT = '} 2>&1 | tee "$ZIEL"'
REWARM_ABORTS = ("exit 29", "exit 30", "exit 31")

# The eleven tools the trip of phase 15 took over from the run directory of
# v1.1. A copy is not a fork. It carries the figures of v1.1 with it, and the
# levels it drives stay comparable with the levels of the predecessor only for
# as long as it is the same file. A copy somebody adjusted quietly on the way
# would be a second object of measurement under the name of the first, and both
# sets of figures would end up in one report as though one tool had produced
# them. The order below is the order of their numbers, which is the order the
# measurement order of docs/runbook-messbox.md calls them in.
COPIED_TOOLS = (
    "40b-baumhash.py",
    "40b-baumhash.sh",
    "90-bestand.sh",
    "91-korpus.sh",
    "93-nullstand.sh",
    "95-spitze.sh",
    "96-volllauf.sh",
    "96b-waechter.sh",
    "96c-lesen.py",
    "96d-statusbeobachter.py",
    "97-nebenlaeufigkeit.sh",
)

# Every tool the measurement order of section 7 of the runbook names: the eleven
# copies above plus the files the run directory of v1.2 was written with.
# Written down rather than globbed, because the statement is that a tool the
# order names and the directory lacks is found on a rented box at the price of
# box time. Every entry joins this list in the commit that creates the file it
# names, which is why the rewarm tool of plan 15-03, the baseload return tool
# of plan 15-04, the filter and sort tool of plan 15-05 and the image switch of
# plan 15-06 arrived one by one rather than all at once.
TOOLS_THE_MEASUREMENT_ORDER_NAMES = (
    *COPIED_TOOLS,
    "73-bestand-sonde.py",
    "92b-wechsel.sh",
    "94b-grundlast-rueckkehr.sh",
    "95b-wiederaufwaermen.sh",
    "97-cron-vorpruefung.sh",
    "98c-sprachfaelle.sh",
    "99c-filter-sortierung.sh",
)

# The state of the driven fassung, measured on 2026-09-10 out of the file
# itself. Both figures are written down and neither is recomputed from the file
# under test, because a watchman that asks the file for its own expectation
# agrees with it no matter what it says. The bytes are the same on Windows and
# on a runner: .gitattributes checks every .sh out with LF endings.
DRIVEN_LANGUAGE_CASES_SHA256 = "5f9607fc6f00754b99eb9921aa6c3ce492e7eb3725f7efb2520be6c12f1ade1d"
DRIVEN_LANGUAGE_CASES_BYTES = 23479

# The state of the second driven fassung, measured on 2026-09-14 out of the file
# itself, and written down here for the same reason as the two figures above: a
# watchman that recomputes its expectation from the file under test agrees with
# that file whatever it comes to say. 98b-sprachfaelle.sh ran on 10.09.2026 and
# its raw data lie under 2026-09-werkzeugfixe/rohdaten/, so it is evidence as
# much as its predecessor is.
SUCCESSOR_LANGUAGE_CASES_SHA256 = "ef74a070502c2d05feeeba3dfe3d3c35076c912d17358ac486d5f01487c85669"
SUCCESSOR_LANGUAGE_CASES_BYTES = 35344

# The sentence the watchman says when it goes red. It is a constant so that the
# diagnosis cannot drift away from the rule it defends.
DRIVEN_FASSUNG_RULE = (
    "eine gefahrene Messfassung ist Teil des Belegs, und ein Fix entsteht als neue Datei in einem neuen Laufverzeichnis"
)

# The six fassungen the paid trip of phase 15 actually drove, with the sha256
# and the byte count of each. Plan 15-15, after the box was taken down.
#
# A driven measurement fassung is part of the evidence and is not touched
# afterwards. Whoever wants to change one of these six writes a successor with
# a new number in a new run directory, exactly as 98b followed 98 and 98c
# followed 98b. The reason is not tidiness: the raw files in
# docs/measurements/2026-09-v12-messung/rohdaten/ carry the figures of the trip,
# and every one of them is a statement about the script that produced it. A
# correction inside one of these files would turn each of those figures into a
# claim about a script that no longer exists, and the box that could settle the
# question does not exist any more either.
#
# Both figures are written down rather than recomputed from the file under
# test, for the reason the older watchmen give at their own definition: a gate
# that asks the file for its own expectation agrees with it no matter what it
# comes to say. The bytes are the same on Windows and on a runner, because
# .gitattributes checks every .sh out with LF endings.
#
# The order is the order of the numbers, which is the order the measurement
# order of docs/runbook-messbox.md calls them in, and not the order in which
# they ran.
DRIVEN_V12_FASSUNGEN: dict[str, tuple[str, int]] = {
    "92b-wechsel.sh": ("8d1f51997a1642eb0d4a1247975db73cdaa0000acf6bf70e9c74f34f165780fd", 30400),
    "94b-grundlast-rueckkehr.sh": ("a88a906201898e806f0361395b6f64b169086e78d6593ee171b7fed7f563b350", 36011),
    "95b-wiederaufwaermen.sh": ("791640fd01f0d56c5da344d12efe62198bc62f379e2721978a69489dbe952791", 30529),
    "97-cron-vorpruefung.sh": ("0c84c4ff1b47e23435428c5a58b0f28ab7397ba7e90c3912ab50392ba41eae72", 26252),
    "98c-sprachfaelle.sh": ("18ed06b498ad836fa9bb01b4f05a9fe99004eaaaae6743f73a6bfd44b1d87694", 44073),
    "99c-filter-sortierung.sh": ("dda76234d8ee7d8e54ebb73289c705509681cbd23d5646db3c60b1da36425d97", 29065),
}

# The two successor fassungen of auflage A1, gefahren am 26.09.2026,
# docs/measurements/2026-09-v13-messung (report section 6.14). Same shape and
# same reason as DRIVEN_V12_FASSUNGEN: sha256 over the bytes and the byte count,
# written down and not recomputed. They replace the watchmen that held both
# files to "never ran"; the head sentence that says so stays in each file byte
# for byte and is still asserted below.
DRIVEN_SUCCESSOR_FASSUNGEN: dict[str, tuple[str, int]] = {
    "92c-wechsel.sh": ("60ee8ec710e7324ca1a82709924bf1ef8830f908b0fd4c36559f84d7886742d2", 35825),
    "99d-filter-sortierung.sh": ("84f572b3aa4c51a18bd419cb4a379f6d62cae0f6f2d9d97d60d836d5089f12bb", 34205),
}

# The two files of the full run that can be held to a promise without a box: the
# reader the watchman decides on, and the observer whose recordings are checked
# into this repository.
READER = RUN_DIR / "96c-lesen.py"
OBSERVER = RUN_DIR / "96d-statusbeobachter.py"

# The keys one recording of the observer may carry, and no others. Nine on the
# top level plus the nested one, which is where the counters of both tracks live.
# Written down here rather than read out of the observer, because a gate that
# asks the tool for its own contract agrees with it no matter what it writes.
RECORDING_KEYS = frozenset(
    {
        "at",
        "runState",
        "indexed",
        "indexedPercent",
        "embedded",
        "embeddedPercent",
        "scheduled",
        "running",
        "backendReachable",
        "backend",
    }
)
BACKEND_RECORDING_KEYS = frozenset({"indexed", "embedded"})

# The two kinds of file that are run. A directory of measurement scripts also
# holds other things, for instance the .claude-active of the semantic run, and a
# gate that read every file would fail on the first note somebody leaves there.
SCRIPT_SUFFIXES = frozenset({".py", ".sh"})

# The two shebangs a script of this run may carry.
SHEBANGS = (b"#!/bin/sh\n", b"#!/usr/bin/env python3\n")

# A password belongs in an environment variable, never in an argument, because an
# argument stands in the process list of the box and in every log that records the
# command. The permitted shape is the one search_load.py uses, --password-env,
# which carries the name of the variable and not the value, and which is not
# matched by either of these two because both demand a space or an equals sign
# where it carries a hyphen.
PASSWORD_OPTIONS = ("--password ", "--password=")

# The short form is a different problem. Written as a bare substring, "-p " means
# "create the parent directories" far more often than it means a password, and a
# gate that goes red on mkdir -p is a gate somebody switches off inside a week. So
# it counts only behind a program that really takes a password that way.
PASSWORD_SHORT_FORM = re.compile(r"\b(?:mysql|mariadb|mysqldump|redis-cli|smbclient)\b[^\n]*?\s-p\s*\S")
SHORT_FORM_NAME = "-p behind a program that takes a password"

# A variable with a default is the one place a path of the box may be written
# down, because it is the place a reader can change without reading the body.
DEFAULT_ASSIGNMENT = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*="?\$\{[A-Za-z_][A-Za-z0-9_]*:-')

# The state this commit measures, nachgerechnet on 2026-09-09. They are written
# down here and not computed, because a test that recomputes the recipe it is
# guarding agrees with itself no matter what the recipe does.
PACKAGE_FILES = 54
PACKAGE_TREE_HASH = "6c47cd219c430bccc9d5d57b1de1d2ff9f8672fa4f42b1160d0a31efb9367476"
PHP_FILES = 58
# Corrected on 2026-09-09, on the box, and the old value is named here rather
# than dropped: 26b55908... was this same tree hashed on Windows, where the
# comparison of two Path objects folds case and put tests/bootstrap.php in front
# of tests/Unit/..., while the box and every ubuntu runner sorted the other way.
# The 58 files are byte identical on both machines, file by file, so only the
# order differed. 40b-baumhash.py now sorts by the relative posix path, which is
# the string it hashes and what its own docstring always specified, and this is
# the figure both platforms produce. PACKAGE_TREE_HASH is unaffected: the python
# package yields 6c47cd21... under either sort key on either platform.
PHP_TREE_HASH = "4a4c6f62598e2db036c0f75bf4dc6c7040c9fdafe4fb36798a8f09bb7509d9ed"

# The same recipe over the same directory, but over the working tree as it
# stands after plan 11-13, and it is a second constant rather than a new value
# in the first one. The figure above is a raw reading of the run of 09.09.2026;
# it is quoted in rohdaten/40b-baumhash.txt and in the table of
# docs/measurements/2026-09-vergleichsmessung-m7g/README.md, and overwriting it
# would retire a reported measurement figure, which this project does not do.
#
# The two parted on 10.09.2026, when plan 11-13 built the sentence of DI-07-03
# into the PHP half: eight of the 58 files changed their bytes and none of them
# came or went, so the count above still holds and only the hash moved. The four
# catalogue files of that plan are not in this reading at all, because the
# recipe reads **/*.php. Nothing about the report becomes untrue with it. The
# report says the hash of the working tree the report was written from, and
# that tree is the one above; a hash of a tree that has since moved on is a
# different statement and gets a different name.
#
# Both are asserted below, and each one asserts something the other cannot. The
# figure above keeps this file honest against the raw data of the run. The
# figure here keeps the recipe unchangeable against a real tree, which is what
# the assertion was for, and it is what the next change to the PHP half has to
# move.
#
# Moved on 11.09.2026 by plan 11-11, and this time the count moved with it: the
# migration Version001100Date20260911000000 and its test are two files that did
# not exist on 10.09.2026. So the count needs the same split the hash has had
# since the day before, for the same reason. PHP_FILES stays at the 58 of the
# run because "dateien: 58" stands in rohdaten/40b-baumhash.txt and a reported
# measurement figure is not rewritten when the code moves on.
# Moved on 2026-09-11 a second time, by the top-up route of the starvation fix
# (DI-10-04): CrawlAdvanceService.php and the two test files of the route are
# three files that did not exist before, and QueueController.php plus
# StorageCrawlJob.php changed their bytes.
# Moved on 2026-09-16 by plan 13-04, and the count moved once more: SearchFilters
# .php is a file that did not exist before, and ExAppService.php, SearchService
# .php, ExAppServiceTest.php and SearchServiceTest.php changed their bytes with
# the filter and sort fields of phase 13. So 63 becomes 64 and the hash follows.
# Moved on 2026-09-16 again, by plan 13-05, and this time the count stays at 64
# because no file was added or removed. Seven files changed their bytes:
# ApprovedHit.php got its fifth field, SearchService.php got the filters in its
# signature and the modification date out of the confirmed node, PageController
# .php and Provider.php hand the unnarrowed filter down until 13-06 and 13-07
# fill it, and SearchServiceTest.php, ProviderTest.php and PageControllerTest
# .php follow the two changed signatures.
# Moved on 2026-09-17 by plan 13-06, and the count stays at 64 for the same
# reason as the day before: no file came and none went. Two files changed their
# bytes. Provider.php declares the two built in date filters of the unified
# search dialog and reads them, which is the repair of FILT-03 on that side: an
# undeclared exclusive filter costs the whole result group, either because the
# surface stops asking this provider or because its group ends in a 400, and
# both looked to the user like Findling being gone whenever a date was set.
# ProviderTest.php follows with the cases for the four declared names, the two
# bounds as epochs, the value of the wrong kind that counts as not set, and the
# two clamps.
# Moved on 2026-09-17 again, by plan 13-07, and the count stays at 64 a third
# time because no file was added or removed. Two further files changed their
# bytes: PageController.php reads the five filter values out of its address and
# computes the calendar windows in the zone of the user, and PageControllerTest
# .php follows it with the two new doubles of the constructor.
# The figure below is neither of the two the plans wrote on their own branches.
# Both were measured against a tree that held only that plan's own change, and
# the hash is over the whole half, so the merge of the two is a third tree with
# a third hash. It was read off the merged tree with the same recipe.
# Moved on 2026-09-17 a third time, by plan 13-08, and the count stays at 64 for
# the fourth time running because no file was added or removed. The same two
# files changed their bytes as the day before: PageController.php builds the
# addresses of the filter row out of a second builder that cannot write a
# position, binds the cursor path to a fingerprint of the request state and
# hands the chips, the sort links, the reset link and the modification date to
# the template, and PageControllerTest.php follows it with the cases for all of
# them. This plan ran alone in its wave, so the figure was measured against the
# merged tree of the wave before it and needs no second correction.
# Moved on 2026-09-17 a fourth time, by plan 13-09, and the count stays at 64 for
# the fifth time running because no file was added or removed. Three files
# changed their bytes. search.php grew its sixth block, the filter row, together
# with the date line of a hit, the five hidden fields of the search form and the
# fourth variant of the empty state. PageController.php gained formFilters(),
# which is the filter list of an address in the shape the form needs it, and
# PageControllerTest.php follows with the two cases for it. This plan ran alone
# in its wave as well, so the figure was measured against the merged tree of the
# wave before it and needs no second correction.
# Moved on 2026-09-19 by plan 14-09, and the count stays at 64 for the sixth
# time running because no file was added or removed. Three of the 64 changed
# their bytes, all three for the sixth engine state: AdminViewService.php took
# 'unloaded' into its mirrored closed list, templates/admin.php got the seventh
# sentence for the sixth word, and AdminViewServiceTest.php follows with the
# sixth row of its data provider. The plan touches js/admin.js and the six
# catalogue files as well; the recipe globs **/*.php, so none of them is in
# this tree and none of them moves this figure.
# Moved on 2026-09-21 by plan 16-06, and the count stays at 64 for the seventh
# time running because this plan changes bytes and adds no file. Two of the 64
# changed. ExAppService.php got the measurement of A3: hrtime around the one
# proxyRequest call the 1.5 s ceiling belongs to, a log line above the new
# SLOW_CALL_LOG_MILLISECONDS and the measured duration in the failure paths of
# call(). ExAppServiceTest.php follows with the case for the line above the
# threshold, the case for the silence below it, and the normalisation that keeps
# a measured number out of a comparison of two failure paths. A3 is the open
# half of finding M-01: the raw files of the phase 15 trip carry the duration of
# the whole request on the user route and never the duration of the inner call,
# so the question MEM-03 asks could not be decided from them.
# Moved on 2026-09-21 a second time, by plan 16-07, and the count moves for the
# first time since 11.09.2026: 64 becomes 66, because two files arrived that did
# not exist before. Version001200Date20260921000000.php is the migration of the
# minor step from 1.1.0 to 1.2.0, which drops the recorded backend version for
# the reason its predecessor of 11.09.2026 states and deliberately writes no
# version in its place, and Version001200Date20260921000000Test.php is its unit
# test, the four cases of the predecessor plus the second run and the check that
# the constructor was handed nothing that could reach the container. No other
# file of the half changed its bytes: the bump of the three version places of
# the same plan lands in appinfo/info.xml, and the recipe globs **/*.php.
# Moved on 2026-09-24 by plan 18-10, and the count stays at 66 for the first
# time since 21.09.2026 because this plan changes bytes and adds no file. Two of
# the 66 changed. AdminViewService.php got one line per new status key in
# backend(), six in all, and the paragraph that says why none of them goes
# through optionalCounter(): each has a resting value a container reports while
# nothing is happening, so null would buy a distinction with no consequence
# anywhere. templates/admin.php got the sixth and the seventh banner next to the
# reindex banner and never in its place, the line of the language diagnosis, and
# the size formatter moved up next to the count formatter because the banner
# list of block one now needs it and is built before the variables of block two
# exist. The plan touches js/admin.js and the six catalogue files as well; the
# recipe globs **/*.php, so none of them is in this tree and none of them moves
# this figure.
# Moved on 2026-09-24 a second time, by plan 18-11, and the count moves for the
# second time since 11.09.2026: 66 becomes 68, because two files arrived that
# did not exist before and none went. Version001300Date20260924000000.php is the
# migration of the minor step from 1.2.0 to 1.3.0, a copy of the one of
# 21.09.2026 whose body is identical line for line and whose class comment
# gained one paragraph, the one that says the index rebuild of this phase is
# deliberately not in a migration; Version001300Date20260924000000Test.php is
# its unit test, the same six cases as its predecessor. No other file of the
# half changed its bytes: the bump of the version places belongs to the release
# phase and not to this plan, and the recipe globs **/*.php.
# Moved on 2026-09-24 a third time, by the fix of the audit finding M-18-05, and
# the count stays at 68 because this fix changes bytes and adds no file. One of
# the 68 changed. templates/admin.php got one sentence more in the text of the
# space banner: _BLOCKED_BYTES is reset only at the start of rebuild_the_index
# and that function runs once per container start, so an admin who frees the
# space and waits was waiting for nothing. The banner now names the restart, and
# it does so on both halves of its own advice, because a changed environment
# variable is not read without one either. The fix touches js/admin.js and the
# six catalogue files as well; the recipe globs **/*.php, so none of them is in
# this tree and none of them moves this figure.
# Moved on 2026-09-26 by the fix of issue #14, first commit: two of the 68
# files changed their bytes and none came or went. FileStateService.php carries
# the new reason unreadable in its flat list and in its pair mapping, and
# AdminViewService.php its label and its remedy. The fix touches the sixteen
# catalogue files as well; the recipe globs **/*.php, so none of them is in this
# tree and none of them moves this figure.
# Moved on 2026-09-26 by the fix of issue #14, second commit, and the count
# moves from 68 to 69: tests/Unit/QueueServiceReaderTest.php is new and holds
# the choice of the reader. Two of the 68 changed their bytes. SearchService.php
# gained the static readableFile(), the one place that resolves a file id and
# asks the readability question, and its own recheck calls it. QueueService.php
# asks it for every user it tries as the reader of a file, up to twenty, and
# writes skipped(unreadable) when the file is reachable and none of them may
# read it.
# Moved on 2026-09-26 by the fix of issue #14, third commit: two of the 69
# files changed their bytes and none came or went. GatewayController.php serves
# the bytes only for a file SearchService::readableFile() hands out, so a node
# without the read bit answers the same 404 as a missing one, and
# GatewayControllerTest.php holds that case.
# Moved on 2026-09-26 by the fix of issue #14, fourth commit, and the count
# moves from 69 to 70: tests/Unit/PathResolverServiceTest.php is new. One of
# the 69 changed its bytes. PathResolverService.php resolves a path without
# owner over the oc_mounts rows that carry it, one storage root and up to
# twenty members, and tries the rest of a named reference the same way when the
# named user does not reach the file. The fix touches js/admin.js as well, whose
# result card now prints uid/files/rest; the recipe globs **/*.php, so it does
# not move this figure.
# Moved on 2026-09-26 by the review of issue #14, first fix: four of the 70
# files changed their bytes and none came or went. QueueService.php writes
# skipped(unreadable) for every file the mount cache still knows users for and
# none of the users asked may read, gone only for a file it knows no user for;
# SearchService.php lost the reachable flag of readableFile(), which could not
# tell a node the ACL wrapper hides from a deleted one; AdminViewService.php
# carries the reworded label and remedy; QueueServiceReaderTest.php holds the
# hidden node, the try limit and the folder that cannot be set up.
# Moved on 2026-09-26 by the review of issue #14, second fix: two of the 70
# files changed their bytes and none came or went. PathResolverService.php asks
# the roots under a path without owner as a DISTINCT query of their own, which
# the member cap of two hundred rows no longer reaches, and fetches the members
# only for the one root that survived; the mounts of all members have to agree
# on the root and on the depth. PathResolverServiceTest.php holds the second
# root behind the members, the limits of both queries and the two depths.
# Moved on 2026-09-26 by the review of issue #14, third fix: five of the 70
# files changed their bytes and none came or went. PathResolverService.php
# falls back from a named reference to the mounts only when the named user
# carries the path through the same mount as the members asked, and reports
# whether that user may read the file; SearchService.php gained readableNode(),
# the readability question for a node already in hand, which readableFile()
# now asks through; AdminViewService.php adds the sentence of the result card
# for a named user who may not open the file; PathResolverServiceTest.php and
# QueueServiceReaderTest.php hold the fallback cases and the Team Folder of the
# reporter, four members and the first two closed.
# Moved on 2026-09-26 by the review of issue #14, fourth fix: two of the 70
# files changed their bytes and none came or went. PathResolverService.php asks
# SearchService::readableNode() about the node get() handed out instead of
# resolving it a second time by id per member tried, and
# PathResolverServiceTest.php holds that no second resolution happens. The
# resolution register of test_php_acl_boundary.py does not move: no file
# resolves a file id that did not before.
# Moved on 2026-09-26 by the review of issue #14, fifth fix: five of the 70
# files changed their bytes and none came or went. PathResolverService.php
# builds the reference the lookup takes back, uid/files/rest for a file in the
# files folder and the absolute path without its slash for anything else, and
# hands it through inspect() and describeMany(); AdminViewService.php carries
# it in the diagnosis and in the examples of the error list, and
# templates/admin.php takes it for the lookup button instead of concatenating;
# DiagnoseCommand.php names the new key in its shape; PathResolverServiceTest.php
# holds the files case, the case outside the files folder, the trash bin and
# the round trip. js/admin.js prints the field as it comes and no longer puts
# uid/files/ in front of the path; the recipe globs **/*.php, so it does not
# move this figure.
# Moved on 2026-09-27 by plan 23-05: two files came,
# php/lib/Migration/Version001300Date20260927000000.php and its unit test (the
# gone repair of issue #14, D-04); no file changed its bytes or went.
# Moved on 2026-09-27 by plan 24-04: two files came,
# php/lib/Controller/ProfileController.php and its unit test (the profile
# route of path B, D-24-01), and SettingsService.php changed its bytes
# (KEY_PROFILE, PROFILES and profile()); no file went.
# Moved on 2026-09-28 by the review fix WR-02: two of the 74 files changed
# their bytes and none came or went. ProfileController.php answers a failed
# read as a failure (500 with an error field, no profile name) instead of a
# valid-looking economy, so the container keeps the last known profile
# (D-24-02); ProfileControllerTest.php holds that path.
# Moved on 2026-09-28 by wave 1 of phase 25: one file came,
# php/tests/Unit/QueueControllerTest.php (plan 25-03, lane echo at the queue
# route). Plan 25-03 changed the bytes of QueueController.php,
# QueueService.php, QueueMapper.php, SettingsService.php,
# ProfileController.php and ProfileControllerTest.php (claim lanes and
# model_precision in the profile answer); plan 25-04 changed
# AdminViewService.php, templates/admin.php and AdminViewServiceTest.php
# (the model line of the admin page). No file went.
# Measured again after the wave-1 merge of plans 26-01, 26-02, 26-03 and 26-05
# (phase 26): eight of the 75 files changed their bytes and none came or went.
# Plan 26-02 changed QueueService.php and QueueServiceTest.php (up to 32 OCR
# rows in the index lane, KIND_BATCH_INDEX_LANE) and SettingsService.php,
# ProfileController.php and ProfileControllerTest.php (the confirmation token
# profile_confirmed in the profile answer); plan 26-05 changed
# AdminViewService.php, AdminViewServiceTest.php and templates/admin.php (guard
# stage, cause, way back and slot throttling on the admin page). The eight
# catalogues of php/l10n moved as well, but the recipe globs **/*.php.
# Measured again after the wave-1 merge of phase 27: one file came,
# php/tests/Unit/SettingsServiceTest.php (plan 27-04), and plan 27-04 changed
# the bytes of SettingsService.php (profile state, the downward rule, the
# writers and the probe record) and of ExAppService.php and ExAppServiceTest.php
# (adminSend and adminState with distinguishable kinds). No file went, so
# PHP_FILES_TODAY moves to 76.
# Measured again after the wave-2 merge of phase 27: four files came, plan
# 27-07 brought ProfileSettingsController.php, ProbeService.php and their two
# unit tests and changed Settings/Admin.php (the settle before the page); plan
# 27-08 changed AdminViewService.php and AdminViewServiceTest.php (the token
# stays on the server, the fields of the profile surface). No file went, so
# PHP_FILES_TODAY moves to 80.
# Measured again after the wave-3 merge of phase 27: plan 27-10 changed the
# bytes of templates/admin.php (the block of the profile surface, the occ line
# gone), and the fix of 76e3e345 changed AdminViewService.php and
# AdminViewServiceTest.php (precisionVerdict for state Z13). No file came and
# none went, so PHP_FILES_TODAY stays at 80.
# Measured again on 2026-09-29 by quick task 260929-kii: the pin had been red
# since 9d6a11c3 of plan 27-15, which changed the bytes of AdminViewService.php
# and templates/admin.php (the profile select preset from the saved profile).
# Two files came, lib/BackgroundJobs/ScanRecountJob.php and
# tests/Unit/ScanRecountJobTest.php (the recount of the coverage denominator),
# and the task changed the bytes of StorageCrawlJob.php (the counting mode),
# ScanStatsService.php (replaceStorage), SettingsService.php (the recount
# mark), FileEventListener.php, CrawlAdvanceService.php, PurgeService.php,
# AdminViewService.php and templates/admin.php (the recount sentence), and of
# the unit tests StorageCrawlJobTest.php, CrawlAdvanceServiceTest.php,
# SettingsServiceTest.php, AdminViewServiceTest.php, ProbeServiceTest.php,
# ProfileControllerTest.php and ProfileSettingsControllerTest.php. No file
# went, so PHP_FILES_TODAY moves to 82.
# Measured again by the review fixes of phase 27: WR-01 changed the bytes of
# ScanRecountJob.php (no recount while the scheduler is pending) and
# CrawlAdvanceService.php (a recount row no longer hides a crawl row), and of
# their two unit tests. No file came and none went, so PHP_FILES_TODAY stays
# at 82.
# WR-03 changed the bytes of templates/admin.php (the tile "Excluded by a
# rule"). WR-02 changed FileStateService.php (countByReason joins the file
# cache), AdminViewService.php (a comment) and templates/admin.php (the
# neutral recount sentence). WR-04 changed FileStateService.php
# (revokeFailures takes back skips but the OCR memo), QueueService.php and
# Version001300Date20260927000000.php (comments and log lines).
# PHP_FILES_TODAY stays at 82. WR-06 changed ProbeService.php (the stored
# profile at the start of a probe, no commit over a later save) and
# ProbeServiceTest.php. PHP_FILES_TODAY stays at 82. WR-07 changed
# ProbeService.php (a running probe of the same target is adopted when the
# start answer was lost) and ProbeServiceTest.php. PHP_FILES_TODAY stays at 82.
# WR-10 changed templates/admin.php (the sentence of digest_mismatch for a
# placed file). PHP_FILES_TODAY stays at 82.
# Measured again by quick task 260929-s7p (issue #14, reading a Team Folder
# file as the member): ReaderContext.php and ReaderContextTest.php are new, and
# QueueService.php, PathResolverService.php, GatewayController.php,
# templates/admin.php (the file id on every line of the error list) and the
# tests QueueServiceTest.php, QueueServiceReaderTest.php,
# GatewayControllerTest.php and PathResolverServiceTest.php changed their
# bytes. No file went, so PHP_FILES_TODAY moves to 84.
# Measured again on 2026-09-29 for the unreadable repair that ships with 1.3.1
# on release/1.3 and is carried here unchanged, so that 1.3.0 straight to the
# next minor runs it too: two files came,
# php/lib/Migration/Version001301Date20260929000000.php and its unit test. No
# file changed its bytes or went, so PHP_FILES_TODAY moves to 86.
# Measured again by quick task 261002-93i (BLOCKER-28-07, --restart clears the
# work stock): IndexCommandTest.php is new, and QueueMapper.php (clear()),
# QueueService.php (clear()) and IndexCommand.php (the clearing between the
# removals and the new SchedulerJob) changed their bytes. No file went, so
# PHP_FILES_TODAY moves to 87.
# Measured again by quick task 261003-d3y (D-24-07, the threshold cause
# hardware_short): AdminViewService.php and ProbeService.php (PROBE_CAUSES) and
# templates/admin.php (the sentence of hardware_short) changed their bytes. No
# file came and none went, so PHP_FILES_TODAY stays at 87.
# Measured again by quick task 261003-wxg (owner decision of 03.10.2026, part
# a, the excluded mark of the file slice): ReconcileControllerTest.php is new,
# and ReconcileController.php (the mark) and StorageService.php (the optional
# predicate of getFileSlice) changed their bytes. No file went, so
# PHP_FILES_TODAY moves to 88.
# Measured again by debug session crawl-unfinished-zweitlauf (run 8 of 28-07,
# the reconcile walked ahead of an unfinished crawl): CrawlAdvanceService.php
# (crawling() and the locking provider), QueueController.php (the crawling flag
# of documentStats) and their two unit tests changed their bytes. No file came
# and none went, so PHP_FILES_TODAY stays at 88.
# Measured again by plan 29-01 (three skipped codes and the verdicts signal,
# K6): plan 29-01 changed FileStateService.php (REASONS and STATE_REASONS),
# AdminViewService.php (REASON_TEXT), ProfileController.php (the field verdicts
# and VERDICTS_GENERATION) and ProfileControllerTest.php. No file came and none
# went, so PHP_FILES_TODAY stays at 88.
# Measured again by plan 29-06 (the class of the reader error, D-29-09): plan
# 29-06 changed DiagnoseCommand.php (the line error class), AdminViewService.php
# (errorClass in the diagnosis and the static errorClass judgement) and
# AdminViewServiceTest.php. No file came and none went, so PHP_FILES_TODAY
# stays at 88.
# Measured again by plan 29-11 (the minor step to 1.4.0, K6): plan 29-11 added
# Version001400Date20261006000000 and its test,
# php/lib/Migration/Version001400Date20261006000000.php and
# php/tests/Unit/Version001400Date20261006000000Test.php. No file changed its
# bytes or went (the version bump lives in appinfo/info.xml, which the recipe
# does not read), so PHP_FILES_TODAY moves to 90.
# Measured again by plan 29-12: plan 29-12 took the approved texts over and
# changed AdminViewService.php (the remedy of out_of_memory in REASON_TEXT) and
# templates/admin.php (the error class row of the lookup card). No file came
# and none went, so PHP_FILES_TODAY stays at 90. The package pair does not
# move: backend/src/findling is unchanged.
# Measured again by plan 29-14: plan 29-14 fixed F-29-02 in
# lib/Migration/Version001400Date20261006000000.php (the class comment named
# the wrong classes of the re-check). No file came and none went, so
# PHP_FILES_TODAY stays at 90.
# Measured again by issue #25 (the mounted-storages filter and the duplicates
# sentence): ScanStatsService.php (totals() now sums over the storages the
# crawl walks today), AdminViewService.php (the flag and the conditions it is
# composed of) and templates/admin.php (the sentence and its element) changed
# their bytes. No file came and none went, so PHP_FILES_TODAY stays at 90.
# Measured again by plan 30-08 (the fifth known limitation, Czech, and ten OCR
# languages in the store texts): the only byte change under php/ is
# appinfo/info.xml, which the recipe does not read, so neither the hash nor
# PHP_FILES_TODAY moves; the recipe was run over php/ and gives the value below.
# Measured again by plan 31-02 on 2026-10-11 (archive_limit, a wider
# unsupported_variant and verdict generation 3, D-31-03, D-31-08):
# ProfileController.php (VERDICTS_GENERATION 2 -> 3), FileStateService.php
# (archive_limit in REASONS and STATE_REASONS), AdminViewService.php (the row
# of archive_limit and the new wordings of unsupported_variant and
# mime_not_allowed in REASON_TEXT) and tests/Unit/ProfileControllerTest.php
# (verdicts 3) changed their bytes. The sixteen l10n catalogues changed too,
# which the recipe does not read; the value below was run over php/ after all
# of them. No file came and none went, so PHP_FILES_TODAY stays at 90.
# Measured again on 2026-10-11 beside plan 31-03: comments only, the docblock
# of REASON_TEXT in AdminViewService.php names twenty-five codes instead of
# twenty. No file came and none went, so PHP_FILES_TODAY stays at 90.
# Measured again by issue #27 (the result page opens its own #app-content, the
# one element that scrolls inside the clipped #content): templates/search.php
# changed its bytes. No file came and none went, so PHP_FILES_TODAY stays at
# 90.
# Moved on 2026-10-12 by Plan 31-10 (FMT-01 to FMT-05, D-31-05): two files
# came, the minor step migration of 1.5,
# php/lib/Migration/Version001500Date20261012000000.php (drops the recorded
# backend version and marks the coverage denominator stale), and its unit test
# php/tests/Unit/Version001500Date20261012000000Test.php. StorageService.php
# (six mimetypes in ALLOWED_MIMETYPES and the shared paragraph),
# StorageCrawlJob.php (HEIC and HEIF in OCR_CERTAIN_MIMETYPES) and
# StorageCrawlJobTest.php (the HEIC recount case) changed their bytes. No file
# went, so PHP_FILES_TODAY moves to 92.
# Measured again by Plan 31-14 on 2026-10-12 (the file type list of 1.5 in the
# store texts, FMT-01 to FMT-05): the only byte change under php/ is
# appinfo/info.xml, which the recipe does not read, so neither the hash nor
# PHP_FILES_TODAY moves; the recipe was run over php/ and gives the value below.
# Moved on 2026-10-12 by Plan 32-01 (USRCH-01, D-32-03, D-32-07): one file
# came, php/tests/Unit/SearchFiltersTest.php (the cases of the shared parser).
# SearchFilters.php gained typesFrom() and MAX_TYPES_LENGTH, the one parser of
# the type groups; PageController.php reads its types parameter through it;
# Search/Provider.php declares the custom filter types with its
# FilterDefinition, reads it through the same parser and carries the groups
# through the door onto the result page; ProviderTest.php turns the two D-05
# cases round and adds the cases of the new filter. No file went, so
# PHP_FILES_TODAY moves to 93.
# Moved on 2026-10-13 by Plan 32-02 (USRCH-02, USRCH-03, D-32-06): the folder
# filter of the unified search, resolved in PHP. SearchFilters.php gained the
# fifth field folder; Search/Provider.php declares the custom filter folder
# and reads it in folderOf(); PageController.php passes no folder;
# Service/SearchService.php resolves the folder, narrows the reduction to its
# coordinates and asks the one recheck on the folder node; the four unit tests
# SearchFiltersTest.php, ProviderTest.php, ExAppServiceTest.php and
# SearchServiceTest.php changed with them. No file came and none went, so
# PHP_FILES_TODAY stays at 93.
# Moved on 2026-10-13 by Plan 32-03 (USRCH-02, assumption A2): the folder
# budget measured on the dev instance, docs/measurements/2026-10-ordnerfilter/.
# Service/SearchService.php sets FOLDER_MAX_ROUNDS from 6 to 12 and names the
# report at both constants; SearchServiceTest.php reads both constants instead
# of the starting values. No file came and none went, so PHP_FILES_TODAY stays
# at 93.
# Moved on 2026-10-13 by Plan 32-04 (USRCH-01, USRCH-02, D-32-05): the seven
# filter entries of Findling in the menu of the unified search. Two files came,
# php/lib/Listener/LoadUnifiedSearchFiltersListener.php (loads the script and
# the catalogue of findling on every page of a logged in user) and its unit
# test php/tests/Unit/LoadUnifiedSearchFiltersListenerTest.php;
# AppInfo/Application.php registers the listener for
# BeforeTemplateRenderedEvent. The script itself, php/js/unified-search.js, is
# not in this tree, because the recipe globs **/*.php. No file went, so
# PHP_FILES_TODAY moves to 95.
# Moved on 2026-10-13 by Plan 32-07, Befund A (USRCH-01, USRCH-02): the hidden
# provider the filter chips ask. Two files came,
# php/lib/Search/FilterProvider.php (order null, an empty group without types
# and folder, otherwise Provider::search) and its unit test
# php/tests/Unit/FilterProviderTest.php; AppInfo/Application.php registers it
# next to the real provider. No file went, so PHP_FILES_TODAY moves to 97.
# Measured again by Plan 32-08, Befund M-32-01 (USRCH-03): Search/Provider.php
# composes the folder value into NFC and reads a value with a '.' segment as
# no folder, because Folder::get() resolves both to a node below which the
# recheck finds nothing; ProviderTest.php carries the cases. No file came and
# none went, so PHP_FILES_TODAY stays at 97.
# Measured again by Plan 32-08, Befund L-32-06 (P2 of the audit): one case in
# SearchServiceTest.php counts the lookups of the longest folder run, one mount
# list, one folder entry and one bulk lookup per round. No file came and none
# went, so PHP_FILES_TODAY stays at 97.
# Moved on 2026-10-13 by Plan 33-02 (EXCL-01, EXCL-03, D-30-01, D-33-03): the
# exclusion patterns next to the prefixes. Service/ExclusionService.php gained
# the pattern list under its own app config key (read defensively, at most 32
# patterns of 60 characters), the closed refusal codes, the bit parallel
# matcher and hasRules(); Service/SettingsService.php names the key
# exclusion_patterns; the guards of Listener/FileEventListener.php,
# Service/QueueService.php and Controller/ReconcileController.php ask
# hasRules() instead of the prefix list; QueueServiceReaderTest.php and
# ReconcileControllerTest.php carry the case of an instance with patterns
# only. Two files came, php/tests/Unit/ExclusionServiceTest.php and
# php/tests/Unit/FileEventListenerTest.php. No file went, so PHP_FILES_TODAY
# moves to 99.
# Moved on 2026-10-14 by Plan 33-04 (EXCL-02, EXCL-03, PE-4, PE-9, PE-10): the
# sweep of way A and the verdicts in every clearing path. One file came in
# lib, BackgroundJobs/ExclusionSweepJob.php (bands over every mount, bound to
# a fingerprint of the pattern set); Service/ExclusionService.php plans it
# from savePatterns() and computes patternFingerprint();
# Service/FileStateService.php gained forgetVerdicts(), which
# BackgroundJobs/SubtreeExpandJob.php (kind delete), Service/QueueService.php
# (describe() under a rule) and Controller/ReconcileController.php (rows of the
# slice marked excluded) call; Service/PurgeService.php removes the new job.
# Two tests came, php/tests/Unit/ExclusionSweepJobTest.php and
# php/tests/Unit/SubtreeExpandJobTest.php; QueueServiceReaderTest.php and
# ReconcileControllerTest.php carry the verdict cases. No file went, so
# PHP_FILES_TODAY moves to 102.
# Moved on 2026-10-14 by Plan 33-05 (EXCL-01, EXCL-03, PE-5, PE-7): the pattern
# list on the admin page. Controller/SettingsController.php takes
# exclusionPatterns next to exclusions in both rules routes, judges both lists
# before anything is written and answers with the codes of both;
# Service/AdminViewService.php hands the stored patterns and the four bounds of
# the two lists to the page and names both lists in the remedy of an excluded
# file; templates/admin.php carries the second list, the two maps of refusal
# sentences and the numberless confirmation; AdminViewServiceTest.php carries
# the remedy case. One test came, php/tests/Unit/SettingsControllerTest.php
# (both routes with both lists). No file went, so PHP_FILES_TODAY moves to 103.
# Moved on 2026-10-14 by Plan 33-06 (POL-01, finding B3): the limits per file,
# read only. Service/AdminViewService.php reads maxCells and
# extractAddressSpaceBytes as optional counters out of the status answer and
# hands the four limits to the page as the view limits(); its docblock and the
# one of Service/SettingsService.php no longer send an admin to AppAPI app
# settings that do not exist; templates/admin.php carries the block "Limits per
# file" with the change hint and its versioned link, and the ceiling sentence of
# the size field points at that block; AdminViewServiceTest.php carries the
# cases of the two counters and of the view. No file came and none went, so
# PHP_FILES_TODAY stays at 103.
# Moved on 2026-10-14 by Plan 33-07 (POL-03, the owner's answer G5 (c)): the
# hardware hint. templates/admin.php words hardware_short and the six other
# sentences of the profile block that said "box" anew, each under a key of its
# own; the sixteen catalogues under php/l10n moved with it but are not in this
# tree, because the recipe globs **/*.php. No file came and none went, so
# PHP_FILES_TODAY stays at 103.
# Moved on 2026-10-14 by Plan 33-09 (finding L-33-09-01, owner decision of
# 14.10.2026): the rules preview of lib/Controller/SettingsController.php is a
# POST, so prefixes and patterns travel in the body and reach no address and no
# log line; lib/Service/ExclusionService.php logs a refused pattern with a
# sentence of its own; tests/Unit/SettingsControllerTest.php holds both. No file
# came and none went, so PHP_FILES_TODAY stays at 103.
# Moved on 2026-10-18 by Plan 33-10 (the owner's answer to O1 of the acceptance
# round, "fr angleichen sonst abgenommen"): templates/admin.php takes the unit
# symbols of a size and the unit label of the field "Largest file to read" from
# the catalogue, so that French writes o, Ko, Mo, Go, To and Po; the sixteen
# catalogues under php/l10n moved with it but are not in this tree. No file came
# and none went, so PHP_FILES_TODAY stays at 103.
# Moved on 2026-10-19 by Plan 33-11 (finding H-33-01 of the audit): the two rule
# routes of lib/Controller/SettingsController.php take both lists as mixed and
# refuse a value that is not a list with the code empty instead of ending in a
# TypeError with the arguments in the log; tests/Unit/SettingsControllerTest.php
# holds the cases. No file came and none went, so PHP_FILES_TODAY stays at 103.
# Moved on 2026-10-19 by Plan 33-11 (finding H-33-02 of the audit):
# lib/Service/ExclusionService.php reads a prefix or pattern key that occ stored
# with another type than array as an empty list, named in numbers, instead of
# letting the type conflict stop the listener, the crawl and the page;
# tests/Unit/ExclusionServiceTest.php holds the cases. No file came and none
# went, so PHP_FILES_TODAY stays at 103.
# Moved on 2026-10-19 by Plan 34-03 (UMST-02, PE-34-1, PE-34-2): the detection
# of the full text search framework next to Findling. One file came in lib,
# Service/ParallelSearchService.php (isEnabledForAnyone for fulltextsearch and
# files_fulltextsearch, one bool, nothing logged); Service/AdminViewService.php
# takes it as a new dependency and hands the key parallelSearch to the page;
# tests/Unit/SettingsControllerTest.php builds the view with it and reads the
# key out of the overview route. One test came,
# php/tests/Unit/ParallelSearchServiceTest.php (no app, each app alone, both,
# the asked ids, a platform app alone). No file went, so PHP_FILES_TODAY moves
# to 105.
# Moved on 2026-10-19 a second time by Plan 34-03 (UMST-02, PE-34-2, PE-34-3):
# templates/admin.php carries the banner findling-banner-parallel after the
# loop over $banners, hidden unless parallelSearch is true, with the link to
# the migration page out of a map of three tag URLs chosen by the language
# code; the sixteen catalogues under php/l10n moved with it but are not in this
# tree. No file came and none went, so PHP_FILES_TODAY stays at 105.
# Moved on 2026-10-19 a third time by Plan 34-05 (the owner's word in the
# acceptance round, "der doku button braucht ein rahmen"): the documentation
# link of the banner findling-banner-parallel reads as a bordered button.
# templates/admin.php gives the anchor the class findling-banner__link, and
# php/css/admin.css carries the rule, which is not in this tree because the
# recipe globs **/*.php. No file came and none went, so PHP_FILES_TODAY stays
# at 105.
# Moved on 2026-10-19 by Plan 35-06 (STR-01, PE-35-6): one file came in lib,
# Service/SimilarOutcome.php (the confirmed source, at most ten confirmed
# neighbours, degraded and one failure reason, and no counting field);
# Service/ExAppService.php learned similarCandidates, the proxy call to
# /similar, and Service/SearchService.php learned similar, which rechecks the
# source before the container is asked and every neighbour after it, with the
# reading of a confirmed node moved into hitOf for both views; the two unit
# tests tests/Unit/ExAppServiceTest.php and tests/Unit/SearchServiceTest.php
# changed with them. No file went, so PHP_FILES_TODAY moves to 106.
# Moved on 2026-10-19 by Plan 35-07 (STR-01, D-35-01 to D-35-04): PageController.php, templates/search.php
# and PageControllerTest.php changed; catalogues and CSS are not in the PHP tree. No file came or went, so
# PHP_FILES_TODAY stays at 106. The controller reads the address value similar as a GET state of the one
# result page, builds the similar address of every hit and the way back of the view; the template renders
# the second link of a hit, the heading branch, the way back and the two states of the view.
# Moved on 2026-10-20 by Plan 36-03 (HART-06, D-36-14, M-32-02): lib/Service/StorageService.php takes
# IDBConnection and learned classifyAbsent, which reads oc_storages and oc_mounts in bands of 200 and
# tells deleted storages (no row in oc_storages) from storages only a switched off provider carries. One
# test came, php/tests/Unit/StorageServiceTest.php (deleted and switched off told apart, switch on, empty
# question, 300 ids in bands, a storage the mount list still carries). No file went, so PHP_FILES_TODAY
# moves to 107.
# Moved on 2026-10-20 a second time by Plan 36-03 (HART-06, D-36-14, M-32-02):
# lib/Controller/ReconcileController.php carries the third reading route, GET /storages/gone, with the
# attribute trio fully qualified, rejectForeignCaller() first, at most 256 positive ids, 400 without the
# values in the log and 500 with a static sentence; tests/Unit/ReconcileControllerTest.php holds the four
# cases. No file came and none went, so PHP_FILES_TODAY stays at 107.
# Moved on 2026-10-20 a third time by Plan 36-03 (HART-06, D-36-14): tests/Unit/StorageServiceTest.php
# renames its result helper to resultOf, because TestCase::result() is final in PHPUnit 11 and the
# suite ended with a fatal error in run 39449358560. No file came and none went, so PHP_FILES_TODAY stays
# at 107.
# Moved on 2026-10-20 by Plan 36-06 (HART-06, D-36-03): lib/Service/FileStateService.php carries
# blocked_malicious in both lists, lib/Service/AdminViewService.php its REASON_TEXT row and
# detailOfVerdict, which hands the signature code of a skipped card next to an agreeing container to the
# lookup card; lib/Controller/ProfileController.php names the code in generation 3, which stays 3;
# tests/Unit/AdminViewServiceTest.php and tests/Unit/ProfileControllerTest.php changed with them. The
# catalogues are not in the PHP tree. No file came or went, so PHP_FILES_TODAY stays at 107.
# Recomputed independently with find, sort, tr and sha256sum over the CRLF normalised tree: 60821e1a...
# both ways.
# Moved on 2026-10-21 by Plan 36-12 (HART-06, launch audit, finding L-36-01): five anchored form checks
# carry the D modifier, so that $ ends at the very end and a final newline no longer passes:
# lib/Controller/PageController.php (similarId, fingerprintParam), lib/Service/AdminViewService.php
# (REASON_PATTERN, ERROR_CLASS_PATTERN) and lib/Service/ExAppService.php (VERSION_PATTERN). No file came
# or went, so PHP_FILES_TODAY stays at 107. Recomputed independently with find, sort, tr and sha256sum
# over the CRLF normalised tree: f830ac26... both ways.
# Moved on 2026-10-21 a second time by Plan 36-12 (HART-06, launch audit, finding L-36-02):
# lib/Controller/ReconcileController.php (storageIdList) and lib/Controller/QueueController.php
# (positiveId) take a string of digits only in the form that reads back as itself, so twenty digits no
# longer clamp to PHP_INT_MAX and a leading nought no longer vanishes; tests/Unit/ReconcileControllerTest.php
# and tests/Unit/QueueControllerTest.php hold the cases. No file came or went, so PHP_FILES_TODAY stays at
# 107. Recomputed independently with find, sort, tr and sha256sum over the CRLF normalised tree:
# f8eaf591... both ways.
# Moved on 2026-10-28 by Plan 39-01 (DEDUP-02, Weg C, D-37-03), the failing tests first:
# tests/Unit/StorageServiceTest.php holds the counting key cases (one share for two users is one group,
# a root with $user in it is none, another host or share is none, a login name with an @, sftp with its
# port, an id Nextcloud hashed, numbers only in bands) and one test came,
# tests/Unit/ScanStatsServiceTest.php (both sets of totals, the representative, members outside the
# mount list, bands). No file went, so PHP_FILES_TODAY moves to 108. Recomputed independently with
# find, sort, tr and sha256sum over the CRLF normalised tree: 7c10871b... both ways.
# Moved on 2026-10-28 a second time by Plan 39-01 (DEDUP-02, Weg C, D-37-03): lib/Service/StorageService.php
# learned countingKeyGroups and countingKey (smb and sftp ids with the login name taken out, md5 ids and
# every other backend never grouped, numbers only), lib/Service/ScanStatsService.php reads the rows of the
# mounted storages in one query per band and answers totals() ungrouped and grouped, with the left out
# members. No file came or went, so PHP_FILES_TODAY stays at 108. Recomputed independently with find,
# sort, tr and sha256sum over the CRLF normalised tree: 5b42b31a... both ways.
# Moved on 2026-10-28 a third time by Plan 39-01 (DEDUP-02, Weg C), the failing tests first:
# tests/Unit/AdminViewServiceTest.php holds the coverage per counting key (one share for two users
# counts once, an old container and half an answer count like 1.5, above a thousand left out storages
# no parameter, no group no parameter, refused files of a left out storage, no numerator below nought).
# No file came or went, so PHP_FILES_TODAY stays at 108. Recomputed independently with find, sort, tr
# and sha256sum over the CRLF normalised tree: 9ea16618... both ways.
# Moved on 2026-10-28 a fourth time by Plan 39-01 (DEDUP-02, Weg C, D-37-03):
# lib/Service/AdminViewService.php groups the mounted storages when external storages are on, asks
# /status with leaveOut for the left out members (at most 1000) and works the denominator out in
# figures() after the answer, grouped only when both counters came back; duplicates needs deduplicated
# false. lib/Service/FileStateService.php countByReason takes an optional storage list for the refused
# files of the left out storages. templates/admin.php carries the corrected sentence about counting per
# mount. No file came or went, so PHP_FILES_TODAY stays at 108. Recomputed independently with find,
# sort, tr and sha256sum over the CRLF normalised tree: 9b96923c... both ways.
# Moved on 2026-10-28 a fifth time by Plan 39-01 (ANZE-01, ANZE-02), the failing tests first:
# tests/Unit/AdminViewServiceTest.php holds the rule of the hint after a rule change and the flag in the
# coverage block next to provisional and recounting; tests/Unit/SettingsControllerTest.php holds that a
# changed set of rules is remembered (every part of it), the same set saved again and a refused set are
# not, and hands the job list to AdminViewService. No file came or went, so PHP_FILES_TODAY stays at 108.
# Recomputed independently with find, sort, tr and sha256sum over the CRLF normalised tree: eb26f454...
# both ways.
# Moved on 2026-10-28 a sixth time by Plan 39-01 (ANZE-01, ANZE-02): lib/Service/SettingsService.php
# carries rules_changed_at (rememberRulesChange, rulesChangedAt, forgetRulesChange) and scanRecountedAt;
# lib/Controller/SettingsController.php stamps it in saveRules only when folders, patterns, cap or a
# switch changed; lib/Service/AdminViewService.php takes the job list and answers coverage.rulesPending
# (one row per job class at most, the stamp cleared once recount and sweep are through);
# templates/admin.php renders findling-coverage-leftout-explain, findling-coverage-leftout-none and
# findling-coverage-rules-pending. lib/Service/StorageService.php and lib/Service/ScanStatsService.php end
# their row loops on anything that is not a row. No file came or went, so PHP_FILES_TODAY stays at 108.
# Recomputed independently with find, sort, tr and sha256sum over the CRLF normalised tree: 9a6c99ed...
# both ways.
# Moved on 2026-10-28 by Plan 40-01 (audit 1.6.0, B1): tests/Unit/StorageServiceTest.php holds the
# counting key of a login name with a '//' of its own (never a group), of a '//' further down the root
# (kept in the key) and of a domain login on SFTP with a port. No file came or went, so PHP_FILES_TODAY
# stays at 108. Recomputed independently with find, sort, tr and sha256sum over the CRLF normalised
# tree: 2b5effd0... both ways.
# Moved on 2026-10-28 a second time by Plan 40-01 (audit fix F-40-04): lib/Service/AdminViewService.php
# carries LEAVE_OUT_MAX_LENGTH = 8000 next to LEAVE_OUT_MAX_IDS and names no leaveOut longer than the
# container route takes, so the page counts like 1.5 instead of reading the 422 as an unreachable
# backend; tests/Unit/AdminViewServiceTest.php holds it. No file came or went, so PHP_FILES_TODAY stays
# at 108. Recomputed independently with find, sort, tr and sha256sum over the CRLF normalised tree:
# 3e366f7a... both ways.
# Moved on 2026-10-28 by Plan 40-02 (REL-06): minor migration Version001600Date20261028000000 and its
# test, the failing test first: one file came, php/tests/Unit/Version001600Date20261028000000Test.php
# (the recorded version dropped and named, the no-op without one, a second run, the class name equal to
# the file name, the app configuration as the only collaborator), so PHP_FILES_TODAY moves to 109.
# Recomputed independently with find, sort, tr and sha256sum over the CRLF normalised tree: d3ab4f7d...
# both ways.
# Moved on 2026-10-28 a second time by Plan 40-02 (REL-06): minor migration
# Version001600Date20261028000000 and its test: one file came,
# php/lib/Migration/Version001600Date20261028000000.php (drops the recorded backend version, no recount
# mark, because Weg C groups in ScanStatsService::totals() at read time), so PHP_FILES_TODAY moves to
# 110. Recomputed independently with find, sort, tr and sha256sum over the CRLF normalised tree:
# 73bae603... both ways.
# Moved on 2026-10-29 by Plan 40-06 (issue #36: the 422 log line, the search on a broken mount and the
# outage sentence): lib/Controller/GatewayController.php logs its 422 branch and keeps the 500 of the
# catch-all branch for a storage that is not available (no 404, E-40-06-03 struck);
# lib/Service/SearchService.php catches StorageNotAvailableException at the three calls of the search
# and of similar() and leaves readableFile() and readableNode() as they were;
# lib/Service/AdminViewService.php hands gatewayUnavailableSince through; templates/admin.php renders
# the one sentence of E-40-06-04; tests/Unit/GatewayControllerTest.php and
# tests/Unit/SearchServiceTest.php hold all of it. No file came or went, so PHP_FILES_TODAY stays at
# 110. The package pair does not move in this step. Recomputed independently with find, sort, tr and
# sha256sum over the CRLF normalised tree: 71443d7d... both ways.
# Moved on 2026-11-04 by Plan 41-01 (nachaudit F-40N-02): AdminViewService.php names when a
# gateway_error is tried again. No file came or went, so PHP_FILES_TODAY stays at 110. The package pair
# moves in the same step. Recomputed independently with find, sort, tr and sha256sum over the CRLF
# normalised tree: 599393dc... both ways.
# Moved on 2026-11-04 by Plan 41-02 (issue #25): ScanStatsService.php takes the member with the most
# files seen as the representative of a share group, and tests/Unit/ScanStatsServiceTest.php holds it
# with the figures of the issue. No file came or went, so PHP_FILES_TODAY stays at 110. The package
# pair moved in the step before. Recomputed independently with find, sort, tr and sha256sum over the
# CRLF normalised tree: eb7fd98f... both ways.
# Moved on 2026-11-04 by Plan 41-05 (issue #37): SettingsService.php and ProfileController.php carry the
# pause wish, Command/PauseCommand.php and Command/ResumeCommand.php are new, and appinfo/info.xml (not
# part of this glob) registers both. Two files came under lib/ and one under tests/
# (tests/Unit/PauseCommandTest.php; SettingsServiceTest.php and ProfileControllerTest.php changed their
# bytes), so PHP_FILES_TODAY moves to 113. Recomputed independently with find, sort, tr and sha256sum
# over the CRLF normalised tree: 28223473... both ways.
# Moved on 2026-11-04 by Plan 41-06 (issue #37): SettingsController.php has the pause route and
# AdminViewService.php hands the pause state to the page; templates/admin.php renders the switch and
# its sentence, and tests/Unit/SettingsControllerTest.php and tests/Unit/AdminViewServiceTest.php hold
# both. No file came or went, so PHP_FILES_TODAY stays at 113. Recomputed independently with find,
# sort, tr and sha256sum over the CRLF normalised tree: 54627d39... both ways.
# Moved on 2026-11-04 by Plan 42-01 (PHP gates, local PHPUnit recipe): tests/bootstrap.php names
# scripts/dev/phpunit_docker.sh instead of CI only. No file came or went, so PHP_FILES_TODAY stays at
# 113. Recomputed independently with find, sort, tr and sha256sum over the CRLF normalised tree:
# e7289079... both ways.
# Moved on 2026-11-04 by Plan 42-02 (PHP gates, route attribute gate): three files came,
# tests/RouteSecurity/RouteProfiles.php, tests/RouteSecurity/Fixtures.php and
# tests/Unit/RouteSecurityTest.php; the allowlist tests/route-security.json is not in this glob. No
# file went, so PHP_FILES_TODAY moves to 116. Recomputed independently with find, sort, tr and
# sha256sum over the CRLF normalised tree: 06a082a0... both ways.
# Moved on 2026-11-05 by Plan 42-04 (PHP gates, route gate enumerates like the router and asks the
# server reflector): one file came, tests/RouteSecurity/Outside/BaseFixture.php, and
# tests/RouteSecurity/RouteProfiles.php, tests/RouteSecurity/Fixtures.php and
# tests/Unit/RouteSecurityTest.php changed their bytes. No file went, so PHP_FILES_TODAY moves to
# 117. Recomputed independently with find, sort, tr and sha256sum over the CRLF normalised tree:
# 2ba29624... both ways.
# Moved on 2026-11-05 by Plan 42-05 (PHP gates, canonical attribute names and foreign attributes):
# tests/RouteSecurity/RouteProfiles.php, tests/RouteSecurity/Fixtures.php and
# tests/Unit/RouteSecurityTest.php changed their bytes. No file came or went, so PHP_FILES_TODAY stays
# at 117. Recomputed independently with find, sort, tr and sha256sum over the CRLF normalised tree:
# a5fd4a1c... both ways.
# Moved on 2026-11-05 by Plan 42-06 (PHP gates, rules on the server oracle, class attributes
# forbidden): tests/RouteSecurity/RouteProfiles.php, tests/RouteSecurity/Fixtures.php and
# tests/Unit/RouteSecurityTest.php changed their bytes. No file came or went, so PHP_FILES_TODAY stays
# at 117. Recomputed independently with find, sort, tr and sha256sum over the CRLF normalised tree:
# ca8905b5... both ways.
# Moved on 2026-11-05 by Plan 42-07 (PHP gates, controller classes pinned; owner decision of
# 2026-11-04, "final setzen"): lib/Controller/GatewayController.php, ProfileController.php,
# QueueController.php and ReconcileController.php become final, one line each and no behaviour change;
# tests/RouteSecurity/RouteProfiles.php, tests/RouteSecurity/Fixtures.php and
# tests/Unit/RouteSecurityTest.php changed their bytes, tests/route-security.json is not in this glob.
# No file came or went, so PHP_FILES_TODAY stays at 117. Recomputed independently with find, sort, tr
# and sha256sum over the CRLF normalised tree: 04f4443d... both ways.
# Moved on 2026-11-05 by Plan 42-08 (PHP gates, routes file tokens and app registrations): one file
# came, tests/RouteSecurity/AppSurface.php, and tests/Unit/RouteSecurityTest.php changed its bytes;
# the allowlist tests/app-surface.json is not in this glob. No file went, so PHP_FILES_TODAY moves to
# 118. Recomputed independently with find, sort, tr and sha256sum over the CRLF normalised tree:
# 2efff5b9... both ways.
# Moved on 2026-11-05 by Plan 42-10 (PHP gates, banned names in any case): tests/RouteSecurity/AppSurface.php
# compares the banned names without regard to case and tests/Unit/RouteSecurityTest.php gained one
# test of lowercase probes; both changed their bytes. No file came or went, so PHP_FILES_TODAY stays
# at 118. Recomputed independently with find, sort, tr and sha256sum over the CRLF normalised tree:
# eb5b2dc1... both ways.
# Moved on 2026-11-07 by Plan 43-15 (document key from the internal path): two files came,
# lib/Service/DocKeyService.php and tests/Unit/DocKeyServiceTest.php, and lib/Service/QueueService.php,
# lib/Controller/ReconcileController.php, appinfo/routes.php (docblock only),
# tests/Unit/QueueServiceTest.php, tests/Unit/QueueServiceReaderTest.php and
# tests/Unit/ReconcileControllerTest.php changed their bytes; tests/route-security.json is not in this
# glob. No file went, so PHP_FILES_TODAY moves to 120. Recomputed independently with find, sort, tr and
# sha256sum over the CRLF normalised tree: 422c02f7... both ways; the same pipeline over git archive
# HEAD before the step gave eb5b2dc1.
# Moved on 2026-11-07 by Plan 43-05 (per document coverage on the admin page): lib/Service/
# AdminViewService.php asks POST /coverage and works the denominator out per share group,
# lib/Service/FileStateService.php counts refused files per mounted storage and the documents only
# PHP judged per group, lib/Service/ScanStatsService.php gives the PHP part per group, and
# tests/Unit/SettingsControllerTest.php hands the view its new logger; all four changed their bytes.
# No file came or went, so PHP_FILES_TODAY stays at 120. Recomputed independently with find, sort,
# tr and sha256sum over the CRLF normalised tree: be729b12... both ways; the same pipeline over git
# archive HEAD before the step gave 422c02f7.
# Moved again on 2026-11-07 by Plan 43-05 (PHPUnit cases and parity with the container fixture):
# two files came, tests/Unit/FileStateServiceCoverageTest.php and
# tests/Unit/CoverageTopologyParityTest.php; tests/Unit/AdminViewServiceTest.php and
# tests/Unit/ScanStatsServiceTest.php gained cases, and lib/Service/AdminViewService.php moved the
# PHP half of the per document count into perDocumentFiguresFor(). No file went, so PHP_FILES_TODAY
# moves to 122. Recomputed independently with find, sort, tr and sha256sum over the CRLF normalised
# tree: df3a2adc... both ways; the same pipeline over git archive HEAD before the step gave be729b12.
# Moved on 2026-11-07 by Plan 43-06 (one time coverage hint): two files came,
# lib/Migration/Version001603Date20261108000000.php (the hint is pending on an instance with scan
# counters, D-43-06) and tests/Unit/Version001603Date20261108000000Test.php; lib/Service/
# SettingsService.php learned the three states of coverage_per_document_hint, lib/Service/
# AdminViewService.php stamps it at the first complete per document count and clears it seven days
# later (D-43-12), and tests/Unit/SettingsServiceTest.php and tests/Unit/AdminViewServiceTest.php
# gained cases. No file went, so PHP_FILES_TODAY moves to 124. Recomputed independently with find,
# sort, tr and sha256sum over the CRLF normalised tree: 2423b3a6... both ways; the same pipeline over
# git archive HEAD before the step gave df3a2adc.
# Moved again on 2026-11-07 by Plan 43-06 (hint, counting, not readable and fallback sentences):
# templates/admin.php renders the four new sentences of the coverage block and hides the share, the
# recount sentence and the two sentences about a silent backend while the container counts. No file
# came or went, so PHP_FILES_TODAY stays at 124. Recomputed independently with find, sort, tr and
# sha256sum over the CRLF normalised tree: 93271961... both ways; the same pipeline over git archive
# HEAD before the step gave 2423b3a6.
# Moved on 2026-11-07 by Plan 43-07 (first CI run of phase 43, PHPUnit): tests/Unit/
# DocKeyServiceTest.php and tests/Unit/CoverageTopologyParityTest.php look for the shared fixture one
# directory above apps/ as well, where the phpunit job keeps findling-src, and tests/Unit/
# SettingsControllerTest.php gives its ExAppService double an adminSend answer with a kind. No file
# came or went, so PHP_FILES_TODAY stays at 124. Recomputed independently with find, sort, tr and
# sha256sum over the CRLF normalised tree: abd32292... both ways; the same pipeline over git archive
# HEAD before the step gave 93271961.
# Moved on 2026-11-07 by Plan 43-17 (content gateway reads with a deadline): lib/Http/
# BoundedStreamReader.php and lib/Http/BoundedStreamResponse.php came, Controller/GatewayController.php
# reads ahead before it answers, and tests/Unit/ScriptedStream.php, tests/Unit/BlockCollectingStream.php
# and tests/Unit/BoundedStreamReaderTest.php came with tests/Unit/GatewayControllerTest.php gaining
# cases. No file went, so PHP_FILES_TODAY moves to 129. Recomputed independently with find, sort, tr
# and sha256sum over the CRLF normalised tree: e67c5d95... both ways; the same pipeline over git
# archive HEAD before the plan gave abd32292.
# Moved on 2026-11-07 by Plan 43-18 (a gateway 422 is an unreadable file): tests/Unit/
# CoverageTopologyParityTest.php reads the new fixture case gateway_unreadable. No file came or
# went, so PHP_FILES_TODAY stays at 129. Recomputed independently with find, sort, tr and sha256sum
# over the CRLF normalised tree: 7cc9aa68... both ways; the same pipeline over git archive HEAD
# before the plan gave e67c5d95.
# Moved on 2026-11-07 by fix round 1 of Plan 43-18 (run 42418778026): lib/Http/
# BoundedStreamReader.php waits 80 s instead of 30 s for the first data and between two blocks,
# because smbclient hands a get on in whole SMB2 read blocks of 8 MiB, and tests/Unit/
# BoundedStreamReaderTest.php gained the cases at 79 and 81 s. No file came or went, so
# PHP_FILES_TODAY stays at 129. Recomputed independently with find, sort, tr and sha256sum over the
# CRLF normalised tree: 6d1847e6... both ways; the same pipeline over git archive HEAD before the
# round gave 7cc9aa68.
# Moved on 2026-11-08 by Plan 43-19 (unreadable remedy text): lib/Service/AdminViewService.php
# replaces the remedy of unreadable and appends the SMB hint when php-smbclient is missing behind
# a closure seam, lib/Service/FileStateService.php corrects the docblock over PHP_ONLY_NOT_READABLE
# (a gateway 422 is also written as skipped(unreadable) since 1.6.3, D-43-16), and tests/Unit/
# AdminViewServiceTest.php gained one case per probe branch; the sixteen catalogues and the five
# language documents moved as well, but the recipe globs **/*.php. No file came or went, so
# PHP_FILES_TODAY stays at 129. Recomputed independently with find, sort, tr and sha256sum over the
# CRLF normalised tree: 20dac366... both ways; the same pipeline over git archive HEAD before the
# plan gave 6d1847e6.
# Moved on 2026-11-09 by Plan 43-21 (one share identity per storage, roots apart, spellings folded):
# lib/Service/StorageService.php learned shareIdentity, shareIdentities with the md5 check of hashed
# ids over oc_mounts, oc_external_mounts and five keys of oc_external_config, shareIdentityStats and
# the grouping by share, and tests/Unit/StorageServiceTest.php reads the new catalogue
# backend/tests/fixtures/share_identity_cases.json. No file came or went, so PHP_FILES_TODAY stays at
# 129. Recomputed independently with find, sort, tr and sha256sum over the CRLF normalised tree:
# b3f9109f... both ways; the same pipeline over git archive HEAD before the plan gave 20dac366.
# Moved on 2026-11-09 by Plan 43-22 (document key format 2 over the share path): lib/Service/
# DocKeyService.php hashes '2', the share and the share path (root joined in front of the internal
# path) and asks StorageService::shareIdentities once per band, lib/Service/QueueService.php hands
# docKeyFormat out next to every docKey, lib/Controller/ReconcileController.php answers format next
# to keys and absent, and tests/Unit/DocKeyServiceTest.php, QueueServiceTest.php and
# ReconcileControllerTest.php hold them to the extended catalogue doc_key_cases.json. No file came or
# went, so PHP_FILES_TODAY stays at 129. Recomputed independently with find, sort, tr and sha256sum
# over the CRLF normalised tree: af5413cd... both ways; the same pipeline over git archive HEAD
# before the plan gave b3f9109f.
# Moved on 2026-11-09 by Plan 43-23 (judged by Nextcloud only, counted per share path): lib/Service/
# FileStateService.php keys the PHP only documents of a group over the document key of format 2 and
# runs N1 per member below its root, lib/Service/DocKeyService.php hands out the share path rule as
# sharePathOf, lib/Service/StorageService.php groups handed in identities, lib/Service/
# AdminViewService.php asks the identities once per overview, sends and requires docKeyFormat, carries
# coverage.shareIdentity and logs the counters at most once an hour, and tests/Unit/
# FileStateServiceCoverageTest.php, AdminViewServiceTest.php, CoverageTopologyParityTest.php,
# StorageServiceTest.php and SettingsControllerTest.php follow, the first and the third against the new
# fixture variant roots. No file came or went, so PHP_FILES_TODAY stays at 129. Recomputed independently
# with find, sort, tr and sha256sum over the CRLF normalised tree: f3165a57... both ways; the same
# pipeline over git archive HEAD before the plan gave af5413cd.
# Moved on 2026-11-11 by the fix of audit finding F-43B-01 (plan 43-27): lib/Service/StorageService.php
# gets docKeyIdentities, which throws when the configuration of external storages cannot be read and
# gives a hashed id without identity the share '#' plus its storage number, lib/Service/
# DocKeyService.php takes its identities from there, and tests/Unit/StorageServiceTest.php,
# DocKeyServiceTest.php and QueueServiceTest.php follow. No file came or went, so PHP_FILES_TODAY stays
# at 129. Recomputed independently with find, sort, tr and sha256sum over the CRLF normalised tree:
# ea247ffd... both ways; the same pipeline over git archive of cdd16d05, the last commit before the
# step, gave f3165a57 (positive control).
# Moved on 2026-11-11 by the fix after the red end-to-end run 43079756645 (plan 43-27): lib/
# BackgroundJobs/StorageCrawlJob.php schedules a successor with the last committed cursor when a
# slice meets a database error, at most five times in a row without progress, instead of ending the
# crawl of the mount, and tests/Unit/StorageCrawlJobTest.php follows. No file came or went, so
# PHP_FILES_TODAY stays at 129. The recipe over git archive of 9bf7dddf, the last commit before the
# step, gave ea247ffd (positive control).
# Moved on 2026-11-21 by plan 44-02 (the Psalm taint gate): two files came, the plugin
# tools/psalm/AppFrameworkTainter.php and the probe tools/psalm/taint-probe/ProbeController.php of
# the positive control. Neither ships (the store archive takes appinfo lib templates js css img l10n
# only) and no file of the app changed its bytes, so PHP_FILES_TODAY moves to 132. The recipe over
# the CRLF normalised tree of git ls-files php gave ab283cdd; the same recipe over git archive of
# b5b202e3, the last commit before the plan, gave 3577bd32 with 130 files (positive control). The
# vendor directory of tools/psalm is ignored by git and absent on a runner; where it exists in a
# local working tree, the recipe counts it and this test is red there until it is removed.
# Moved on 2026-11-21 by plan 44-04 (the style gate): one file came, the configuration
# .php-cs-fixer.dist.php, which does not ship either, and the one-time formatting by
# nextcloud/coding-standard changed the bytes of eleven files (the two templates, import order,
# one quote, blank lines and two docblocks) without changing a code token outside import order
# and that quote, so PHP_FILES_TODAY moves to 133. The recipe gave 033cb708; the independent
# pipeline of find, sort, sed and sha256sum over the same tree gave 033cb708 as well; the recipe
# over git archive of def59579, the last commit before the plan, gave ab283cdd with 132 files
# (positive control).
# Moved on 2026-11-22 by plan 45-02 (EXCL-04, single external storages kept out): lib/Service/
# SettingsService.php gets the key excluded_external_mounts with its reader, its validation and its
# write, lib/Service/StorageService.php drops the storages of excluded admin mounts from the mount
# list and reports them as deselected, and tests/Unit/SettingsServiceTest.php and
# StorageServiceTest.php follow. No file came or went, so PHP_FILES_TODAY stays at 133. The recipe
# gave a7d7a5c7; the independent pipeline of find, sort, sed and sha256sum over the same tree gave
# a7d7a5c7 as well; the recipe over git archive of a65ba841, the last commit before the plan, gave
# 033cb708 with 133 files (positive control).
# Moved on 2026-11-22 by plan 45-03 task 1 (EXCL-04, the list of admin mounts for the admin page):
# two files came, lib/Service/ExternalMountService.php and tests/Unit/ExternalMountServiceTest.php,
# and no other file changed its bytes, so PHP_FILES_TODAY moves to 135. The recipe gave 4d13bae1;
# the independent pipeline of find, sort, sed and sha256sum over the same tree gave 4d13bae1 as
# well; the recipe over git archive of b60ee646, the last commit before the plan, gave a7d7a5c7
# with 133 files (positive control).
# Moved on 2026-11-22 by plan 45-03 task 2 (EXCL-04, the rules route and the form): one file came,
# tests/Unit/AdminSettingsTest.php; lib/Controller/SettingsController.php takes the ids of the
# excluded admin mounts, lib/Service/AdminViewService.php carries them in rules(), lib/Settings/
# Admin.php hands the list of admin mounts to the template, and tests/Unit/SettingsControllerTest.php
# and AdminViewServiceTest.php follow, so PHP_FILES_TODAY moves to 136. The recipe gave c0a27412;
# the independent pipeline of find, sort, sed and sha256sum over the same tree gave c0a27412 as
# well; the recipe over git archive of 873c3e9d, the commit of task 1, gave 4d13bae1 with 135 files
# (positive control).
# Moved on 2026-11-22 by plan 45-04 (EXCL-05, EXCL-06, free slots and * or ? in the folder field):
# lib/Service/ExclusionService.php refuses a new folder entry with * or ? with the code wildcard and
# tolerates a stored one, templates/admin.php renders the slot lines, the marking of a stored entry
# and the sentence of the new code, and tests/Unit/ExclusionServiceTest.php follows; the eighteen
# catalogues and the six language documents moved as well, but the recipe globs **/*.php. No file
# came or went, so PHP_FILES_TODAY stays at 136. The recipe gave 47251647; the independent pipeline
# of find, sort, sed and sha256sum over the same tree gave 47251647 as well; the recipe over git
# archive of a6965647, the last commit before the plan, gave c0a27412 with 136 files (positive
# control).
# Moved on 2026-11-22 by plan 45-05 (EXCL-04, the storage selection on the admin page):
# templates/admin.php renders the list of the external storage an admin set up under the switch,
# its four states and the third line of the inline confirmation; the script, the stylesheet, the
# eighteen catalogues and the six language documents moved as well, but the recipe globs **/*.php.
# No file came or went, so PHP_FILES_TODAY stays at 136. The recipe gave ee8088b3; the independent
# pipeline of find, sort, sed and sha256sum over the same tree gave ee8088b3 as well; the recipe and
# the pipeline over git archive of 6cea90e4, the last commit before the plan, gave 47251647 with
# 136 files (positive control).
# Moved on 2026-11-22 by plan 45-09 (launch hardening of 1.7.0): tests/Unit/SettingsControllerTest.php
# takes six more unusable selections (a nested list, a float, a bool, a null entry, one more than the
# ceiling, an object of objects) and tests/Unit/StorageServiceTest.php the case of the switch that
# comes back on; no source file changed. No file came or went, so PHP_FILES_TODAY stays at 136. The
# recipe gave 6638875f; the independent pipeline of find, sort, sed and sha256sum over the same tree
# gave 6638875f as well; the recipe over git archive of 92fd028a, the last commit before this change,
# gave ee8088b3 with 136 files (positive control).
# Moved on 2026-11-22 a second time by plan 45-09 (finding L-45-09-03, owner decision "beheben"):
# lib/Service/StorageService.php reads the excluded admin mounts as an empty set when the table
# oc_external_mounts does not exist, and tests/Unit/StorageServiceTest.php holds the cases. No file
# came or went, so PHP_FILES_TODAY stays at 136. The recipe gave f20a3153; the independent pipeline of
# find, sort, sed and sha256sum over the same tree gave f20a3153 as well; the recipe over git archive
# of 802434fd, the last commit before this change, gave 6638875f with 136 files (positive control).
# Moved on 2026-11-22 a third time by plan 45-09 (finding L-45-09-01, owner decision "beheben"):
# lib/Service/SettingsService.php keeps the ceiling of 1000 excluded mounts on the read as well and
# counts the surplus as unusable; tests/Unit/SettingsServiceTest.php holds the cases, a stored object
# form included. No file came or went, so PHP_FILES_TODAY stays at 136. The recipe gave 77b20880; the
# independent pipeline of find, sort, sed and sha256sum over the same tree gave 77b20880 as well; the
# recipe over git archive of fcfa50b2, the last commit before this change, gave f20a3153 with 136
# files (positive control).
# Moved on 2026-11-22 a fourth time by plan 45-09 (finding L-45-09-02, owner decision "beheben"):
# lib/Controller/SettingsController.php refuses an object or a list with a hole in all three lists of
# the rule routes (code empty, out_of_range for the excluded mounts) instead of taking its values;
# tests/Unit/SettingsControllerTest.php holds the cases and the tolerant read of a stored object. No
# file came or went, so PHP_FILES_TODAY stays at 136. The recipe gave a2b061ac; the independent
# pipeline of find, sort, sed and sha256sum over the same tree gave a2b061ac as well; the recipe over
# git archive of 2b623a3f, the last commit before this change, gave 77b20880 with 136 files (positive
# control).
# Moved on 2026-11-22 by plan 45-10 (finding V-45-10-01 of the full test): lib/Service/
# ExternalMountService.php translates the type of an admin mount through the catalogue of
# files_external, so the list says "Lokal" under German; tests/Unit/ExternalMountServiceTest.php and
# AdminSettingsTest.php follow. No file came or went, so PHP_FILES_TODAY stays at 136. The recipe gave
# 85ba0c66; the independent pipeline of find, sort, sed and sha256sum over the same tree gave
# 85ba0c66 as well; the recipe and the pipeline over git archive of c3885795, the last commit before
# this change, gave a2b061ac with 136 files (positive control).
# Moved on 2026-11-22 by plan 45-17, step 1 (a pure refactor for issue #59): one file came,
# lib/Service/ReaderCandidates.php, which now holds the user list of a file from the mount cache
# and MAX_READER_TRIES; lib/Service/QueueService.php delegates to it, and
# tests/Unit/QueueServiceTest.php and QueueServiceReaderTest.php only changed how they build the
# service. No file went, so PHP_FILES_TODAY moves to 137. The recipe gave 5b54386c; the independent
# pipeline of find, sort, sed and sha256sum over the same tree gave 5b54386c as well; the recipe and
# the pipeline over git archive of 89cc8ddf, the last commit before this change, gave 85ba0c66 with
# 136 files (positive control).
# Moved on 2026-11-22 by plan 45-17, step 3 (the fix of issue #59): four files came,
# lib/Service/GatewayReader.php (the open of the content gateway and the second open inside actAs
# after a refusal of the secure view), tests/Unit/GatewayReaderTest.php, tests/Unit/
# ReaderCandidatesTest.php and tests/Unit/SecureViewRefusal.php (the refusals as test doubles);
# lib/Service/ReaderCandidates.php recognises the owner and orders the readers,
# lib/Service/QueueService.php passes the owner to readerOf(), lib/Controller/GatewayController.php
# answers a refusal by a rule with 403 and X-Findling-Refusal: policy, and GatewayControllerTest.php
# and QueueServiceReaderTest.php follow. No file went, so PHP_FILES_TODAY moves to 141. The recipe
# gave ef4f5a19; the independent pipeline of find, sort, sed and sha256sum over the same tree gave
# ef4f5a19 as well; the recipe and the pipeline over git archive of 92a662c7, the last commit before
# this change, gave 5b54386c with 137 files (positive control).
# Moved on 2026-11-22 by plan 45-18, task 1 (issue #59): lib/Service/FileStateService.php and
# lib/Service/AdminViewService.php know the reason policy_blocked and its texts, the remedy of
# unreadable names the owner first, lib/Controller/ProfileController.php announces the verdict
# generation 4, lib/Service/ReaderCandidates.php says in a comment that the mount cache knows only
# users who logged in (I-45-17-04), and ProfileControllerTest.php, AdminViewServiceTest.php and
# FileStateServiceCoverageTest.php follow. No file came or went, so PHP_FILES_TODAY stays at 141.
# The recipe gave 34d00c1f; the independent pipeline of find, sort, sed and sha256sum over the
# same tree gave 34d00c1f as well; the recipe and the pipeline over git archive of 006c2983, the
# last commit before this change, gave ef4f5a19 with 141 files (positive control).
# Moved on 2026-11-22 by plan 45-19, task 1 (V-45-10-02): lib/Service/ExternalMountService.php
# marks a mount as a duplicate by its mount point alone, whatever the type (owner decision c),
# templates/admin.php sets data-mount-duplicate="true" on the box of such a row so the
# confirmation reads the same flag, and tests/Unit/ExternalMountServiceTest.php replaces the case
# of the old rule. No file came or went, so PHP_FILES_TODAY stays at 141. The recipe gave
# 233c6ab1; the independent pipeline of find, sort, sed and sha256sum over the same tree gave
# 233c6ab1 as well; the recipe and the pipeline over git archive of cf53cfd8, the last commit
# before this change, gave 34d00c1f with 141 files (positive control).
# Moved on 2026-11-22 by plan 45-19, task 2 (V-45-10-03): templates/admin.php takes the example
# path of the lookup out of the catalogue instead of a fixed German text. No file came or went,
# so PHP_FILES_TODAY stays at 141. The recipe gave a6c5f8d1; the independent pipeline of find,
# sort, sed and sha256sum over the same tree gave a6c5f8d1 as well; the recipe and the pipeline
# over git archive of c33103fe, the last commit before this change, gave 233c6ab1 with 141 files
# (positive control).
# Moved on 2026-11-23 by plan 45-22, task 3 (owner decision E3): two files came,
# lib/Service/SnippetPolicy.php (which hits of a page may show a text excerpt under the watermark
# of Nextcloud Office) and tests/Unit/SnippetPolicyTest.php; lib/Service/SearchService.php takes
# the policy in its constructor and asks the container for the excerpts of its answer only, and
# tests/Unit/SearchServiceTest.php follows. No file went, so PHP_FILES_TODAY moves to 143. The
# recipe gave ff141406; the independent pipeline of find, sort, sed and sha256sum over the same
# tree gave ff141406 as well; the recipe and the pipeline over git archive of d57bd962, the last
# commit before this change, gave a6c5f8d1 with 141 files (positive control).
# Moved on 2026-11-23 by plan 45-23, task 2 (issue #25): lib/BackgroundJobs/StorageCrawlJob.php
# takes the crawl marker findling/crawl-active next to the slice lock in the crawl mode only,
# retries a passing error of the locking backend at the slice lock and at the marker
# (isPassingLockError) and gives both locks back in a nested finally;
# lib/Service/CrawlAdvanceService.php reads the marker instead of the slice lock in crawling();
# tests/Unit/StorageCrawlJobTest.php and CrawlAdvanceServiceTest.php hold the cases. No file came
# or went, so PHP_FILES_TODAY stays at 143. The recipe gave 41a8dc1f; the independent pipeline of
# find, sort, sed and sha256sum over the same tree gave 41a8dc1f as well; the recipe and the
# pipeline over git archive of 6227bdff, the last commit before this change, gave ff141406 with
# 143 files (positive control).
# Moved on 2026-11-23 by plan 45-23, task 3 (issue #25): lib/Service/SettingsService.php gives a
# marked instance a minimum interval of six hours between the starts of two recount rounds
# (RECOUNT_MIN_INTERVAL_SECONDS), saved rules aside, and treats a stamp in the future as due;
# lib/BackgroundJobs/ScanRecountJob.php says so in its docblock; tests/Unit/SettingsServiceTest.php
# and ScanRecountJobTest.php hold the cases. No file came or went, so PHP_FILES_TODAY stays at 143.
# The recipe gave 976184c1; the independent pipeline of find, sort, sed and sha256sum over the same
# tree gave 976184c1 as well; the recipe and the pipeline over git archive of 104bf781, the last
# commit before this change, gave 41a8dc1f with 143 files (positive control).
# Moved on 2026-11-23 by plan 45-24, task 2 (issue #25): lib/Service/AdminViewService.php hands
# reconcileHeldSince of the container through as an optional counter and clears it in a pause;
# templates/admin.php renders the note of the held comparison run, hidden while it is null;
# tests/Unit/AdminViewServiceTest.php and SettingsControllerTest.php hold the cases. No file came
# or went, so PHP_FILES_TODAY stays at 143. The recipe gave 05797073; the independent pipeline of
# find, sort, sed and sha256sum over the same tree gave 05797073 as well; the recipe and the
# pipeline over git archive of 0fc40005, the last commit before this change, gave 976184c1 with
# 143 files (positive control).
# Moved on 2026-11-23 by plan 45-25, task 1 (locking): two files came,
# lib/Service/LockingCheckService.php (whether memcache.locking is a cache that only one PHP process
# sees, APCu or ArrayCache, with file locking switched on) and tests/Unit/LockingCheckServiceTest.php;
# lib/Service/AdminViewService.php takes the service in its constructor and carries lockingUnshared
# in the overview; templates/admin.php renders the banner findling-banner-locking, hidden while it is
# false; tests/Unit/AdminSettingsTest.php and SettingsControllerTest.php build the view with the new
# argument and hold the overview cases. No file went, so PHP_FILES_TODAY moves to 145. The recipe
# gave 8eae94a1; the independent pipeline of find, sort, sed and sha256sum over the same tree gave
# 8eae94a1 as well; the recipe and the pipeline over git archive of 504cd787, the last commit before
# this change, gave 05797073 with 143 files (positive control).
# Moved on 2026-11-23 by plan 45-25, task 2 (placeholder): templates/admin.php takes the example
# folder of the rules out of the catalogue instead of the fixed English word and says in a comment
# why the example pattern stays untranslated (I-45-19-01). No file came or went, so PHP_FILES_TODAY
# stays at 145. The recipe gave d75974c9; the independent pipeline of find, sort, sed and sha256sum
# over the same tree gave d75974c9 as well; the recipe and the pipeline over git archive of
# 39b2b436, the last commit before this change, gave 8eae94a1 with 145 files (positive control).
# Moved on 2026-11-23 by plan 45-26, task 2 (migration): two files came,
# lib/Migration/Version001700Date20261123000000.php (the minor step to 1.7 drops the recorded
# container version, with no class of the app) and tests/Unit/Version001700Date20261123000000Test.php;
# tests/Unit/MigrationSelfContainedTest.php names the new file as a positive control. No file went,
# so PHP_FILES_TODAY moves to 147. The recipe gave a8d90c20; the independent pipeline of find, sort,
# sed and sha256sum over the same tree gave a8d90c20 as well; the recipe and the pipeline over git
# archive of 2343885d, the last commit before this change, gave d75974c9 with 145 files (positive
# control).
# Moved on 2026-11-23 by plan 45-26, task 3 (I-45-23-07): lib/Migration/
# Version001500Date20261012000000.php names no class of the app any more (I-45-26-01, an update
# from 1.3.2 died on markScanStale()), sets the mark with its literals and forgets
# scan_recounted_at, so a jump from 1.4 recounts at once (owner decision m1);
# tests/Unit/Version001500Date20261012000000Test.php holds the cases and the literals, and
# tests/Unit/MigrationSelfContainedTest.php drops the file from its frozen list. No file came or
# went, so PHP_FILES_TODAY stays at 147. The recipe gave 8ed19fc8; the independent pipeline of
# find, sort, sed and sha256sum over the same tree gave 8ed19fc8 as well; the recipe and the
# pipeline over git archive of d2a218ba, the last commit before this change, gave a8d90c20 with
# 147 files (positive control).
# Moved on 2026-11-23 by plan 45-26, task 5 (I-45-25-01): lib/Service/LockingCheckService.php
# asks class_exists() with the raw value of memcache.locking after the name matched, as the
# memcache factory checks it, through a seam that production leaves empty, and
# tests/Unit/LockingCheckServiceTest.php holds the cases with a class check as a test double. No
# file came or went, so PHP_FILES_TODAY stays at 147. The recipe gave 5837bf28; the independent
# pipeline of find, sort, sed and sha256sum over the same tree gave 5837bf28 as well; the recipe
# and the pipeline over git archive of c3eaff7f, the last commit before this change, gave
# 8ed19fc8 with 147 files (positive control).
# Moved on 2026-11-23 by plan 45-20 (a4, finding MEDIUM of the audit trail): lib/Service/
# GatewayReader.php dispatches OCP\Log\Audit\CriticalActionPerformedEvent with file id, path and
# the uid of the reader after a read inside actAs, lib/Controller/GatewayController.php names the
# reader in its info line, and tests/Unit/GatewayReaderTest.php and GatewayControllerTest.php hold
# both. No file came or went, so PHP_FILES_TODAY stays at 147. The recipe gave 29be4d73; the
# independent pipeline of find, sort, sed and sha256sum over the same tree gave 29be4d73 as well;
# the recipe and the pipeline over git archive of 151dca7b, the last commit before this change,
# gave 5837bf28 with 147 files (positive control).
# Moved on 2026-11-23 by plan 45-20 (c2, LOW, diagnosis for admins): lib/Service/GatewayReader.php
# names the origin of another ForbiddenException as class::function of its first frame, never its
# message or arguments, lib/Controller/GatewayController.php puts it into the warning line, and
# tests/Unit/SecureViewRefusal.php, GatewayReaderTest.php and GatewayControllerTest.php hold it. No
# file came or went, so PHP_FILES_TODAY stays at 147. The recipe gave 3acaf6d9; the independent
# pipeline of find, sort, sed and sha256sum over the same tree gave 3acaf6d9 as well; the recipe
# and the pipeline over git archive of 1d191e7e, the last commit before this change, gave 29be4d73
# with 147 files (positive control).
# Moved on 2026-11-23 by plan 45-20 (gate L-36-01 after c9dc3270): the anchored name check of
# GatewayReader::origin carries the D modifier, so a name with a trailing newline is no name. No
# file came or went, so PHP_FILES_TODAY stays at 147. The recipe gave 7e296129; the independent
# pipeline of find, sort, sed and sha256sum over the same tree gave 7e296129 as well; the recipe
# and the pipeline over git archive of 960dec8c, the last commit before this change, gave 3acaf6d9
# with 147 files (positive control).
# Moved on 2026-11-24 by plan 45-21 (R-45-21-12, MEDIUM): lib/Service/StorageService.php lets only a
# mount of an indexed provider carry an excluded external storage, so a share out of it no longer
# brings the whole storage back, and tests/Unit/StorageServiceTest.php holds it (its RED commit
# b3af58e9 alone gives 650b4ef6). No file came or went, so PHP_FILES_TODAY stays at 147. The recipe
# gave ae34a610; the independent pipeline of find, sort, sed and sha256sum over the same tree gave
# ae34a610 as well; the recipe and the pipeline over git archive of a505e180, the last commit before
# the test, gave 7e296129 with 147 files (positive control).
# Moved on 2026-11-24 by plan 45-21 (R-45-21-15, LOW): lib/Service/SettingsService.php replaces a key
# excluded_external_mounts that occ stored under another type when the admin saves the list, so the
# save of the rules no longer fails on it, and tests/Unit/SettingsServiceTest.php holds it with a fake
# that refuses an array over another type like AppConfig. No file came or went, so PHP_FILES_TODAY
# stays at 147. The recipe gave 33bd9543; the independent pipeline of find, sort, sed and sha256sum
# over the same tree gave 33bd9543 as well; the recipe and the pipeline over git archive of 6dc5bb70,
# the last commit before the test, gave ae34a610 with 147 files (positive control).
# Moved on 2026-11-24 by plan 45-21 (R-45-21-14, LOW): lib/Controller/ProfileController.php sends its
# own verdict generation as verdictsMax and keeps verdicts at VERDICTS_COMPATIBLE 3, so a 1.6.x
# container that meets this companion first reads generation 3 and stores no substitute reason, and
# tests/Unit/ProfileControllerTest.php holds both fields. No file came or went, so PHP_FILES_TODAY
# stays at 147. The recipe gave bff1ff98; the independent pipeline of find, sort, sed and sha256sum
# over the same tree gave bff1ff98 as well; the recipe and the pipeline over git archive of 174b8a26,
# the last commit before the test, gave 33bd9543 with 147 files (positive control).
# Moved on 2026-11-24 by plan 45-21 (R-45-21-02, LOW): the comment of lib/Service/SnippetPolicy.php
# says that IConfig answers non lazy values only, so reading a lazy mode suppresses more than
# richdocuments watermarks, and tests/Unit/SnippetPolicyTest.php holds a lazy mode and a lazy list.
# No file came or went, so PHP_FILES_TODAY stays at 147. The recipe gave 02574d1a; the independent
# pipeline of find, sort, sed and sha256sum over the same tree gave 02574d1a as well; the recipe and
# the pipeline over git archive of c721641f, the last commit before this change, gave bff1ff98 with
# 147 files (positive control).
# Moved on 2026-11-24 by plan 45-21 (R-45-21-01, LOW): the class comment of lib/Service/
# GatewayReader.php names the two places that log the reader of a second open (the audit event and
# the info line of the controller) and no longer says that the read hooks name it or that it is
# never logged. A comment only. No file came or went, so PHP_FILES_TODAY stays at 147. The recipe
# gave 930d987b; the independent pipeline of find, sort, sed and sha256sum over the same tree gave
# 930d987b as well; the recipe and the pipeline over git archive of 7fe3f91c, the last commit before
# this change, gave 02574d1a with 147 files (positive control).
# Moved on 2026-11-24 by plan 45-21 (R-45-21-13, LOW): lib/Service/ExternalMountService.php lets a
# failed read of the admin mounts travel up instead of answering an empty list, lib/Settings/Admin.php
# hands the state failed, and templates/admin.php renders no list in it, so a save keeps the stored
# exclusions; tests/Unit/AdminSettingsTest.php and ExternalMountServiceTest.php hold it (their RED
# commit 472b4206 alone gives 7420cc36). No file came or went, so PHP_FILES_TODAY stays at 147. The
# recipe gave 0db3eed1; the independent pipeline of find, sort, sed and sha256sum over the same tree
# gave 0db3eed1 as well; the recipe and the pipeline over git archive of 472b4206 gave 7420cc36 with
# 147 files (positive control).
# Moved on 2026-11-24 by plan 45-21 (sentence of R-45-21-13): templates/admin.php renders the owner
# approved sentence in the failed state of the storage list (id findling-rules-mounts-failed, out of
# the catalogue, key count 387 in all 18 files), so an admin can tell a failed read from a server
# without external storage; tests/test_admin_ui_contract.py holds it (its RED commit 2643c072 keeps
# the PHP tree at 0db3eed1). No file came or went, so PHP_FILES_TODAY stays at 147. The recipe gave
# 86f595c7; the independent pipeline of find, sort, sed and sha256sum over the same tree gave
# 86f595c7 as well; the recipe and the pipeline over git archive of 2643c072, the last commit before
# this change, gave 0db3eed1 with 147 files (positive control).
# Moved on 2026-11-24 by plan 45-27, task 2 (issue #25): lib/Db/QueueMapper.php reads the dirty
# list of a band BEFORE the two update statements of requeueAs, so the answer counts only rows
# that really switched tracks instead of counting every handed back row as a switch, and
# tests/Unit/QueueMapperTest.php came new and holds it against a simulated database whose selects
# see the effect of earlier updates. One file came and none went, so PHP_FILES_TODAY moves to 148.
# The recipe gave 94720fd6; the independent pipeline of find, sort, sed and sha256sum over the
# same tree gave 94720fd6 as well; the recipe and the pipeline over git archive of b755694e, the
# last commit before this change, gave 86f595c7 with 147 files (positive control).
# Moved on 2026-11-25 by plan 45-27, task 4 (issue #25): the docblock of PHP_ONLY_NOT_READABLE in
# lib/Service/FileStateService.php says that since 1.7.0 the backstop of the container writes
# failed(repeatedly_stuck) itself and hands it over through the acknowledgement, so the pair is no
# longer a verdict only Nextcloud writes; a comment only, the code is byte identical. No file came
# or went, so PHP_FILES_TODAY stays at 148. The recipe gave d5834a55; the independent pipeline of
# find, sort, sed and sha256sum over the same tree gave d5834a55 as well; the recipe and the
# pipeline over git archive of 2a7befdc, the last commit before this change, gave 94720fd6 with
# 148 files (positive control).
# Moved on 2026-11-25 by plan 45-10 (finding V-45-10-05 of the full test, owner "Ok" 17:23 UTC):
# templates/admin.php renders the six counted sentences of the coverage, the estimate and the
# re-embedding through $l->n with a singular form, so one file no longer reads "1 files". No file
# came or went, so PHP_FILES_TODAY stays at 148. The recipe gave 00bf7160; the independent
# pipeline of find, sort, sed and sha256sum over the same tree gave 00bf7160 as well; the recipe
# and the pipeline over git archive of 8988ba79, the last commit before this change, gave
# d5834a55 with 148 files (positive control).
# Moved on 2026-11-25 a second time by plan 45-10: $l->n picks a form only through %n and
# answered 500 with the %s sentences, so the seven counted sentences of templates/admin.php
# carry their count as %n and the new $counted gives it the figure of the locale. No file came
# or went. The recipe gave b7faf372; the independent pipeline gave b7faf372 as well; the recipe
# and the pipeline over git archive of d5efe7cd, the last commit before this change, gave
# 00bf7160 with 148 files (positive control).
# Moved on 2026-11-26 by plan 45-10 (finding V-45-10-06, owner "Ok" 01:44 UTC): the OCR page limit
# and the delay of a removed entry in templates/admin.php go through $l->n with %n and $counted.
# No file came or went. The recipe gave 7c52b1f4; the independent pipeline gave 7c52b1f4 as well;
# the recipe and the pipeline over git archive of fb57b51f, the last commit before this change,
# gave b7faf372 with 148 files (positive control).
# Moved on 2026-11-26 a second time by plan 45-10 (finding V-45-10-07 of the joint acceptance,
# owner: fix it): the state cell of a group row in templates/admin.php carries the class
# findling-errors__state, so css/admin.css can shrink it to its chip. No file came or went. The
# recipe gave a46fd501; the independent pipeline of find, sort, sed (CRLF to LF) and sha256sum
# gave a46fd501 as well; the recipe and the pipeline over git archive of 293ce570, the last commit
# before this change, gave 7c52b1f4 with 148 files (positive control).
# Moved on 2026-11-27 by plan 46-03 (finding I-45-10-08, owner picked layout A): below 360 px
# templates/admin.php repeats the state chip in the row head of a group. No file came or went.
# The recipe gave 7ce0ad5c; the recipe over git archive of e6932901, the last commit before this
# change, gave a46fd501 with 148 files (positive control).
# Moved on 2026-11-27 by plan 46-07 (issue #63, owner: in 1.7.1): ExAppService::filterSnippets
# keeps no excerpt whose text is empty or blank, and tests/Unit/ExAppServiceTest.php holds it.
# No file came or went. The recipe gave 623f4735; the recipe over git archive of f141c23a, the
# last commit before this change, gave 7ce0ad5c with 148 files (positive control).
# Moved on 2026-11-27 a second time by plan 46-07: the blank check of #63 ends at \z instead of
# $ (the anchor gate of test_phase36_audit.py), and its comment names 1.7.0 as the last container
# that sends an empty text. No file came or went. The recipe gave bdef3ea9; the recipe over git
# archive of d8f57d41, the last commit before this change, gave 623f4735 with 148 files
# (positive control).
# Moved on 2026-12-13 by the path attribute of the search provider: lib/Search/Provider.php
# sends the path of a hit as an attribute like the Files provider, SearchService::MAX_PATH_LENGTH
# became public for it and tests/Unit/ProviderTest.php holds it. No file came or went. The recipe
# gave d01c27fb; the recipe over git archive of 9d58298f, the last commit before this change,
# gave bdef3ea9 with 148 files (positive control).
# Moved on 2026-12-14 a second time by the review of the path attribute: ApprovedHit carries
# pathExact, SearchService sets it when bounding changed the path (cut or a character replaced),
# MAX_PATH_LENGTH is private again and the provider sends no path for an inexact one. No file came
# or went. The recipe gave 0e688578; the recipe over git archive of fdff2d89, the last commit
# before this change, gave d01c27fb with 148 files (positive control).
# Moved on 2026-12-09 by issue #61 (the work stock names the kind it is waiting for):
# QueueMapper gained countScheduledByKind and countRunningByKind and sums its two totals from
# them, QueueService hands both breakdowns beside the three older keys of stats(), IndexCommand
# prints the kinds that carry rows under each total, and the two unit tests
# tests/Unit/QueueServiceTest.php and tests/Unit/IndexCommandTest.php hold both halves. No file
# came or went. Remeasured on 2026-12-14 after the rebase onto 94e1920d. The recipe gave
# 65b995f8; the recipe over git archive of 94e1920d, the last commit on main before this change,
# gave 0e688578 with 148 files (positive control).
# Moved on 2026-12-23 by plan 48-02 (F-1: a restore wins over the waiting deletion of the same
# file): QueueMapper gained enqueueRestored, QueueService the one-line enqueueRestoredFile,
# FileEventListener::queue grew the $restored switch behind all five guards, and the two unit
# tests tests/Unit/QueueMapperTest.php and tests/Unit/FileEventListenerTest.php hold both halves.
# No file came or went. The recipe gave 96c6dafc; the recipe over git archive of 1ea7cddd, the
# last commit on main before this change, gave 65b995f8 with 148 files (positive control).
# Moved on 2026-12-23 a second time by plan 48-03 (D-05: a restored folder is kept out of the
# deletion that was still waiting): SubtreeExpandJob asks where its folder sits before it begins
# and again before every band commits, drops a run the other side overtook and hands a content
# band to enqueueRestoredFile; StorageService gained the cacheless pathOf for that question, and
# tests/Unit/SubtreeExpandJobTest.php and tests/Unit/StorageServiceTest.php hold both halves. No
# file came or went. The recipe gave 47bd0309; the recipe over git archive of 54e5942e, the last
# commit on main before this change, gave 96c6dafc with 148 files (positive control).
# Moved on 2026-12-27 by the shared check of the container routes: three files came,
# lib/Service/BackendCallerService.php, tests/Unit/BackendRoutesTest.php and
# tests/Unit/BackendSignature.php (the stand-in for AppAPI); the four controllers with container
# routes hand the request to that service, and their four unit tests follow. No file went, so
# PHP_FILES_TODAY moves to 151. The recipe gave 71c6e652; the independent pipeline of find, sort,
# sed and sha256sum over the same tree gave 71c6e652 as well; the recipe and the pipeline over git
# archive of cb342169, the last commit before this change, gave 47bd0309 with 148 files (positive
# control).
# Moved on 2026-12-27 once more: the docblock of lib/Service/BackendCallerService.php names what
# the check does not ask, no line of code moved and no file came or went. The recipe and the
# independent pipeline gave 09c7d45f; both over git archive of f23e7744, the last commit before
# this change, gave 71c6e652 with 151 files (positive control).
PHP_FILES_TODAY = 151
PHP_TREE_HASH_TODAY = "09c7d45fd09701a1924679cccf8dc11f2f217a440fd14f65ce7a0ea1adb143f2"

# The python package needed no such split until 2026-09-11: nothing under
# backend/src/findling had changed since the run, so the figure of the run WAS
# the figure of the tree. The starvation fix of DI-10-04 parted them (three of
# the 54 files changed their bytes, none came or went: nc/client.py and
# nc/queue.py learned the top-up call, worker/poller.py the starved branch), and
# the split follows the same rule as the PHP one above: the figure of the run
# stays because it is quoted in rohdaten/40b-baumhash.txt and in the report, and
# this one is what the next change to the package has to move.
#
# Moved on 2026-09-16 by plan 13-01, and the count did not move with it: exactly
# one of the 54 files changed its bytes, query/rewrite.py, which learned the
# table of the six type groups, the range over the modification time and the
# three keyword arguments the result page filters with. No file came and none
# went, so PACKAGE_FILES stays at 54 and only the hash is a different statement
# than it was yesterday.
# Moved on 2026-09-16 a second time, by plan 13-02, and the count did not move
# with it either: exactly one of the 54 files changed its bytes,
# index/search.py, which learned the table of the three sort modes, the sorted
# round over the fast column and the filter clause for the semantic half. No
# file came and none went, so PACKAGE_FILES stays at 54.
# Moved on 2026-09-16 a third time, by plan 13-03, and this time four of the 54
# files changed their bytes: config.py learned the two new ceilings
# SEARCH_TYPE_GROUPS_MAX and SEARCH_MTIME_MAX, api/search.py the four wire
# fields and the sort term on the lexical_only line, api/snippets.py the three
# query fields without a sort, and api/diagnose.py the same three as query
# parameters. No file came and none went, so PACKAGE_FILES stays at 54 and only
# the hash is a different statement than it was an hour ago.
# Moved on 2026-09-18 by the follow up fix of 13-13: exactly one of the 54 files
# changed its bytes, index/search.py, whose sorted round now scans with a fixed
# portion stride instead of one that grew with the requested depth, because the
# moving portion boundaries repeated and skipped documents at page transitions
# over a tie group. No file came and none went, so PACKAGE_FILES stays at 54.
# Moved on 2026-09-19 by plan 14-03: exactly one of the 54 files changed its
# bytes, config.py, which learned the switch of MEM-01, namely the constant
# EMBED_IDLE_RELEASE_SECONDS with its range, the third reader of the module,
# which lets a zero through ahead of the range because zero is the word off
# here, and the settings field the release policy of 14-06 and 14-07 will read.
# No file came and none went, so PACKAGE_FILES stays at 54.
# Moved on 2026-09-19 a second time, by plan 14-04: exactly one of the 54
# files changed its bytes, worker/poller.py, which got the public property
# busy, the honest answer to "is a pass at work" that the release of MEM-02
# needs and that the log marker _idle_announced cannot give. No file came and
# none went, so PACKAGE_FILES stays at 54.
# Moved on 2026-09-19 a third time, by the second half of plan 14-04:
# worker/poller.py again, this time with release_cutter, which drops the pair
# _chunker and _model together and leaves the two markers of the build
# standing. No file came and none went, so PACKAGE_FILES stays at 54.
# Moved on 2026-09-19 a fourth time, by the first half of plan 14-05: exactly
# one of the 54 files changed its bytes, embed/model.py, which got the idle
# clock last_use(), the activity counter _in_flight and the switch may_load on
# embed_query and _embed. No file came and none went, so PACKAGE_FILES stays
# at 54.
# Moved on 2026-09-19 a fifth time, by the second half of plan 14-05:
# embed/model.py again, this time with release(), the monotonic counter
# _UNLOAD_COUNT with unload_count(), and _return_free_pages_to_the_system,
# which collects and then trims and stays quiet where the libc has no way to.
# No file came and none went, so PACKAGE_FILES stays at 54.
# Moved on 2026-09-19 a sixth time, by the first task of plan 14-06: exactly
# one of the 54 files changed its bytes, embed/engine.py, which got
# query_may_load, the one place that says whether a search may pay for the
# weights, so that the three callers building a SemanticSide ask instead of
# repeating. No file came and none went, so PACKAGE_FILES stays at 54.
# Moved on 2026-09-19 a seventh time, by the second task of plan 14-06:
# embed/engine.py again, this time with release_if_idle, which reads the
# holder through _held, holds the clock against the span, checks the identity
# of the instance under _LOCK and calls the release outside it, and with
# released_count beside it. No file came and none went, so PACKAGE_FILES
# stays at 54.
# Moved on 2026-09-19 an eighth time, by the third task of plan 14-06:
# embed/engine.py a third time, with request_warm, warm_wanted and warm, the
# two flags _WARM_WANTED and _WARMING beside the holder and the fixed line
# WARM_TEXT that a warm run embeds. No file came and none went, so
# PACKAGE_FILES stays at 54.
# Moved on 2026-09-19 a ninth time, by plan 14-07: exactly one of the 54 files
# changed its bytes, main.py, which got the third long lived task of the
# lifespan, _release_when_idle, with its tick RELEASE_TICK_SECONDS, its stop
# budget RELEASE_STOP_SECONDS and the fourth stop event beside the two that
# were already there. No file came and none went, so PACKAGE_FILES stays at 54.
# Moved on 2026-09-19 a tenth time, by the first task of plan 14-08: exactly
# one of the 54 files changed its bytes, index/search.py, which got the
# keyword may_load on the QueryEmbedder protocol, the fourth field may_load
# on SemanticSide and the same keyword on both of its embed_query calls. No
# file came and none went, so PACKAGE_FILES stays at 54.
# Moved on 2026-09-19 an eleventh time, by the second task of plan 14-08:
# three of the 54 files changed their bytes, api/search.py and
# api/snippets.py, which now ask query_may_load at the line that builds
# their SemanticSide, and api/diagnose.py, which got the comment saying
# why its own line deliberately does not. No file came and none went, so
# PACKAGE_FILES stays at 54.
# Moved on 2026-09-19 a twelfth time, by the third task of plan 14-08:
# exactly one of the 54 files changed its bytes, api/search.py, which now
# asks request_warm where the round is built without the weights and
# orders the warm run from the handler through asyncio.create_task, with
# a module set holding the task while it runs (gone with plan 23-01). No file came
# and none went, so PACKAGE_FILES stays at 54.
# Moved on 2026-09-19 a thirteenth time, by the first task of plan 14-09:
# exactly one of the 54 files changed its bytes, embed/engine.py, which got
# the sixth word of ENGINE_STATES, ENGINE_UNLOADED, and the branch in
# engine_state that answers it behind loaded and in front of cold. No file
# came and none went, so PACKAGE_FILES stays at 54.
# Moved on 2026-09-21 a fourteenth time, by plan 16-10: exactly one of the 54
# files changed its bytes, config.py, whose OCR_LANGUAGE_ALLOWLIST grew from
# three entries to nine (spa, ita, nld, por, dan and est joined deu, eng and
# fra) while OCR_DEFAULT_LANGUAGES deliberately stayed at three. No file came
# and none went, so PACKAGE_FILES stays at 54.
# Moved on 2026-09-23 a fifteenth time, by plan 17-02: exactly one of the 54
# files changed its bytes, config.py, which gained LANGUAGE_ALLOWLIST (the 13
# name intersection of the two language sets tantivy serves), SUPPORTED_LANGUAGES
# and SNOWBALL_NAME beside DEFAULT_LANGUAGES, none of them read by a production
# path yet. No file came and none went, so PACKAGE_FILES stayed at 54.
# Moved on 2026-09-23 a sixteenth time, by the wave merge of plans 17-02 and
# 17-03: index/stopwords.py arrived (FOLDED_STOPWORDS, the 117 folded Snowball
# stop words the new chain needs, plus folded_stopwords_hash), so 54 becomes 55,
# and index/analyzer.py changed its bytes (factory snowball_analyzer and the
# second chain table in its module header). The hash below is the one figure
# over the merged tree that carries both plans at once; the per-plan figures
# from the two worktrees could not survive the merge because each was measured
# without the other plan's bytes. The figure of the run, PACKAGE_FILES, stays
# at 54 for the reason the PHP pair states: a reported measurement figure is
# not rewritten when the code moves on.
# Moved on 2026-09-23 a seventeenth time, by plan 17-07: exactly one of the 55
# files changed its bytes, store/repo.py, which gained _index_format_matches
# beside _generation_at_least and the second exception in
# Store.version_mismatch, so that only the index_format half of the tantivy
# banner decides (owner decision E-17-7 option a of 2026-09-23). No file came
# and none went, so PACKAGE_FILES_TODAY stays at 55.
# Moved on 2026-09-23 an eighteenth time, by the fix of the audit finding
# M-17-03: exactly one of the 55 files changed its bytes, index/analyzer.py,
# whose snowball_analyzer became one armed. It takes the language alone, lowers
# it once, refuses a name outside LANGUAGE_ALLOWLIST and a name without a
# measured supplement with a ValueError that says which, and looks the
# supplement up in FOLDED_STOPWORDS instead of taking it as a second parameter.
# The tokenisation of the one registered chain does not move by a byte, so
# ANALYZER_VERSION stays at 1. No file came and none went, so
# PACKAGE_FILES_TODAY stays at 55.
# Moved on 2026-09-24 a nineteenth time, by plan 18-01: four of the 55 files
# changed their bytes. index/analyzer.py got the four chain names TOKENIZER_ES,
# TOKENIZER_IT, TOKENIZER_NL and TOKENIZER_PT beside the two that were there.
# index/schema.py got the four body fields body_es, body_it, body_nl and
# body_pt between body_en and mtime, all four unstored, the closed mapping
# BODY_FIELD from language code to field name, and a module header that carries
# the measurement of 2026-09-24 instead of the nine field count. index/open.py
# registers the four Snowball chains through snowball_analyzer and the names of
# SNOWBALL_NAME, unconditionally, because a text field whose chain is missing
# makes every add_document raise. config.py raised SCHEMA_VERSION from 1 to 2
# for the four new fields, under the owner decisions E-17-1 to E-17-4 of
# 2026-09-23. No file came and none went, so PACKAGE_FILES_TODAY stays at 55.
# Moved on 2026-09-24 a twentieth time, by plan 18-02: two of the 55 files
# changed their bytes. config.py filters _languages() against
# SUPPORTED_LANGUAGES instead of against DEFAULT_LANGUAGES, which is the one
# line between "six body fields exist" and "six languages are selectable";
# DEFAULT_LANGUAGES itself stays ("de", "en"), it is the factory setting and not
# the capability list. index/writer.py replaced the single English flag of its
# constructor with the language set: add() now loops over the active set and
# takes every field name out of BODY_FIELD, while body_de is written
# unconditionally because it is the one stored copy of the text. No file came
# and none went, so PACKAGE_FILES_TODAY stays at 55.
# Moved on 2026-09-24 a twenty first time, by plan 18-05: six of the 55 files
# changed their bytes, all six for the sixth version mark of owner decision
# E-17-4 option a. index/open.py got LANGUAGES_MARK and the second parameter of
# expected_versions, which takes the language set instead of reading it, so that
# the call sites stay visible. store/repo.py got _languages_are_legacy beside
# _generation_at_least and _index_format_matches, the third if line in the
# comparison loop of version_mismatch, LEGACY_LANGUAGES as its own tuple, and a
# _seed_meta that drops the mark even when a caller hands it in, which is the
# whole reason the mark can speak at all. api/resources.py, worker/poller.py and
# tools/one_load.py hand the set in at their four call sites, each of them as
# ",".join(settings().languages) and none of them assembling it differently.
# tools/index_status.py reports the mark as the sixth entry of _VERSION_KEYS,
# which is the visible difference between 1.2.0 and 1.3.0 the upgrade leg of the
# CI run reads. No file came and none went, so PACKAGE_FILES_TODAY stays at 55.
# Moved on 2026-09-24 a twenty second time, by plan 18-06, and this time the
# count moves with the hash: index/rebuild.py arrived, so 55 becomes 56. It
# carries the precheck of the volume (RebuildVerdict and may_rebuild, with the
# factor 0.40 for every newly filled chain on top of the unchanged
# MIN_FREE_BYTES floor), the band run over file_id with range_query and one
# commit per band of 500, the document rebuild _document_from over the eight
# stored fields with body_en fed out of body_de, the stateless resume
# _resume_cursor that reads the highest carried over file_id out of the half
# written target directory, and counts_match as the final probe the swap of
# plan 18-07 will hang on. config.py changed its bytes as the second file, for
# FINDLING_REBUILD_FALLBACK with its two positions and the rebuild_fallback
# field of Settings beside compound_dict. One file came and none went, so
# PACKAGE_FILES_TODAY moves to 56.
# Moved on 2026-09-24 a twenty third time, by plan 18-07: two of the 56 files
# changed their bytes and the count stays at 56. index/rebuild.py got the swap,
# which is two renames with nothing between them (swap_in over retire_directory
# and discard_directory, the retired name derived from the live one with
# with_name so that the path removed is never handed in), the six numbered steps
# of the order in its module header, and stamp_after_swap, a second and
# deliberately narrow stamper that writes the schema mark and the language mark
# and empties the rebuild mark once the swap is really through. api/resources.py
# got reset_read_side, which drops the handle, the version marks and the
# degraded verdict under the one lock and checks no path, because the swap puts
# the rebuilt directory under the very name the live one had and the
# invalidation branch of read_side therefore never fires. No file came and none
# went, so PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-24 a twenty fourth time, by plan 18-08: exactly one of the 56
# files changed its bytes, index/rebuild.py, which got the clean up path of the
# start. recover_the_index_directories reads what the volume holds, derives all
# three directory names from settings().index_dir with with_name and takes no
# path from anybody, and answers with one of five names: the ordinary start is
# left alone, a half filled index.rebuild beside a live index is kept because it
# is the progress record the next pass resumes in, an index.rebuild without a
# live index is raised to the live name because the missing live name is the
# proof that the swap had already begun, an index.retired without a live index is
# brought back because it is then the only complete holding, and an index.retired
# beside a live one is discarded as waste. Four of the five branches warn and
# name the state and never a path; the ordinary start says nothing, because a
# warning that appears on every start is not a warning. No file came and none
# went, so PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-24 a twenty fifth time, by plan 18-09: three of the 56 files
# changed their bytes and the count stays at 56. index/rebuild.py got
# rebuild_the_index, the one entry point that leads the seven steps of a run in
# the order of the ablauf diagram (drift, precheck, silence, band run, final
# probe, swap behind a dropped read side, stamp, arm), the poller reaching it as
# a callback pair rather than as an import, the named way out over
# FINDLING_REBUILD_FALLBACK, rebuild_progress as a process reading after the
# build of engine_state, and a should_stop that is asked between two bands.
# main.py got the fourth long lived lifespan task with REBUILD_STOP_SECONDS
# beside the three stop budgets that were there, the clean up path of plan 18-08
# called before the first task exists, and warn_on_uncovered_languages, the one
# line at startup that closes the Buchstabensalat trap with a count and never a
# code. config.py got TESSERACT_NAME, the closed mapping from body language code
# to tesseract name that the warning reads, and a name for the second position of
# the rebuild fallback switch. No file came and none went, so
# PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-24 a twenty sixth time, by plan 18-10: three of the 56 files
# changed their bytes and the count stays at 56. api/status.py got the five new
# fields of the answer, languagesActive and languagesFilled next to the four
# readings of the rebuild, each with its default and its paragraph, and the two
# lines in _volume() and _of() that carry them. api/resources.py got
# filled_languages(), the probe that asks the term dictionary of the six body
# chains whether anything is in them, behind a TTL cache of its own next to
# _DEGRADED and cleared by reset_read_side with it; the same file lost the call
# of Index.exists on a path that may not exist, which raises rather than
# answering False and therefore escaped a function whose contract is that it
# never raises. index/rebuild.py got rebuild_blocked_bytes(), the shortfall the
# precheck refused on, published the way the progress is. No file came and none
# went, so PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-24 a twenty seventh time, by the diagnosis of the CI leg
# "Store upgrade 5" (deploy-harp run 35989391950): one of the 56 files changed
# its bytes and the count stays at 56. store/repo.py got _SCHEMA_MARK and
# LEGACY_SCHEMA_STEPS, the fourth named exception _schema_is_legacy beside
# _generation_at_least, _index_format_matches and _languages_are_legacy, and the
# one line in version_mismatch that reads it. What it buys is success criterion
# 1 of this phase: a stored schema generation of 1 against the expected 2 is the
# state every installation upgrading from 1.2.0 is legitimately in, because
# Index.open reads the persisted schema back and the mark is only stamped after
# a rebuild, so calling it a drift raised the generation and the reindex banner
# on every volume in the field. No file came and none went, so
# PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-24 a twenty eighth time, by the fix of the audit findings
# C-18-01 and H-18-01: three of the 56 files changed their bytes and the count
# stays at 56. worker/poller.py got Poller.stand_down, which clears the armed
# flag, waits for the pass in flight on the new _in_flight field rather than on
# the held rows, hands the rows back and closes the IndexWriter, plus
# STAND_DOWN_SECONDS, STAND_DOWN_TICK_SECONDS, the pass_in_flight property and
# the branch in _open that builds a fresh writer while keeping the queue.
# index/rebuild.py replaced the silence callback of rebuild_the_index with a
# stand_down that answers whether the task really went quiet, got the verdict
# POLLER_STILL_WRITING for the answer False, caught the removal behind the two
# renames of swap_in so that a leftover cannot cost the stamp, and corrected the
# sentence of step 2 in its module header, which had claimed the writer was
# already closed. main.py replaced _silence_the_poller with
# _stand_the_poller_down, which takes the event loop because the rebuild runs in
# a worker thread and the stand down is a coroutine, and got
# STAND_DOWN_GRACE_SECONDS beside the three stop budgets. No file came and none
# went, so PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-24 a twenty ninth time, by the fix of the audit findings
# H-18-02 and H-18-04: two of the 56 files changed their bytes and the count
# stays at 56. index/open.py made _fingerprint public as fingerprint, because
# the rebuild is now its second caller. index/rebuild.py got TARGET_MARK_FILE
# and the pair _make_the_target_fit_this_code and _mark_in, which write the
# fingerprint of the expected marks into the half filled target and discard a
# target that carries another one or will not open at all; counts_match became
# "at least as many" with a line for the source that shrank under a delete job;
# and a pass that carried nothing over while the count is still short discards
# its target under the new verdict RUN_INCOMPLETE_TARGET_DISCARDED, which is the
# way out of the dead end the cursor and the equality used to build together. No
# file came and none went, so PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-24 a thirtieth time, by the fix of the audit finding H-18-03:
# two of the 56 files changed their bytes and the count stays at 56.
# index/rebuild.py got _discard_what_is_left, the catching half of
# discard_directory, and the two removals of recover_the_index_directories go
# through it, so a leftover the volume will not release can no longer take the
# rename beside it with it. main.py wraps the whole clean up call of the
# lifespan in a try that logs the type name and lets the start carry on: it used
# to travel out of the lifespan, which under AppAPI is a restart loop with no
# way out of it from inside the container, and in state 5 the search would have
# been fully able to answer. No file came and none went, so PACKAGE_FILES_TODAY
# stays at 56.
# Moved on 2026-09-24 a thirty first time, by the fix of the audit findings
# M-18-01 and M-18-08: exactly one of the 56 files changed its bytes,
# api/resources.py. filled_languages() asks one chain at a time in a try of its
# own, so an index of the old generation that raises for body_es no longer
# discards the measurement of all six and tells the admin page that no chain
# carries text; and it asks only the chains of _chains_worth_probing(), the
# active set plus German in schema order, because terms_with_prefix walks the
# whole term dictionary of every field it is given. No file came and none went,
# so PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-24 a thirty second time, by the fix of the audit findings
# M-18-02 and M-18-03: three of the 56 files changed their bytes and the count
# stays at 56. api/resources.py got ReadSide.generation and the module counter
# _GENERATION beside it, so degraded() and filled_languages(), which take their
# side outside the lock and write their cache entry inside it, hand a reading of
# a retired directory out and keep it out of the cache; and it got _SWAPPING
# with the pair hold_the_read_side_shut() and let_the_read_side_open(), which
# makes read_side() answer None for the width of the two renames, because
# emptying the caches leaves the window between the emptying and the first
# rename open and a handle taken in it answers out of a directory with no name
# until the container restarts. index/rebuild.py takes the second callback of
# that pair and puts it in a finally around swap_in, and its module header
# carries the reasoning at step 3. main.py hands in the two functions instead of
# reset_read_side. No file came and none went, so PACKAGE_FILES_TODAY stays
# at 56.
# Moved on 2026-09-24 a thirty third time, by the fix of the audit finding
# M-18-04: exactly one of the 56 files changed its bytes, index/rebuild.py,
# which got the verdict LIVE_IS_A_SYMLINK and the branch behind the live
# directory check that answers it. A linked index directory breaks all three
# halves of a run and none of them can be repaired from inside it: the precheck
# measures the file system the link points at while the second directory is
# created beside the link, the swap renames the link away and puts a real
# directory in its place, and rmtree refuses a link outright so the marks are
# never written. No file came and none went, so PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-24 a thirty fourth time, by the fix of the audit finding
# M-18-06: two of the 56 files changed their bytes and the count stays at 56.
# main.py catches (OSError, sqlite3.Error) at the open of _rebuild_is_due and
# sqlite3.Error at the drift read behind it, which stood in a bare finally;
# api/resources.py takes the same pair in report_version_drift. Both run in the
# lifespan, and the two shapes that escaped an except OSError are the two
# api/status.py already names: a file that is not a SQLite database raises
# DatabaseError from the PRAGMA journal_mode right after the connect, and a zero
# byte state.db from a hard kill opens cleanly and raises OperationalError on
# the first query. Either one used to be a container that does not start. No
# file came and none went, so PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-24 a thirty fifth time, by the fix of the audit finding
# M-18-07: two of the 56 files changed their bytes and the count stays at 56.
# index/rebuild.py takes the shutdown mark into swap_in, which now answers
# whether it swapped and reads that mark in front of the first rename and once
# more in front of the removal behind it, and rebuild_the_index reads it a third
# time between the final probe and the swap. main.py says what
# REBUILD_STOP_SECONDS really bounds: rebuilding.cancel() ends the awaiting task
# and not the worker thread, asyncio.run joins that thread at the end of the
# shutdown anyway, so the budget buys the ordered part of the shutdown and not a
# faster one, and what it now also buys is a detached thread that stops at the
# next cooperative point instead of renaming directories while the poller is
# being closed. No file came and none went, so PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-24 a thirty sixth time, by plan 19-01: exactly one of the 56
# files changed its bytes, query/rewrite.py. The three module constants
# DEFAULT_FIELDS, TITLE_ONLY_FIELDS and FIELD_BOOSTS are gone, their values now
# stand in one frozen value, the class FieldPlan and its instance LEGACY_PLAN,
# and build_query takes that value as a keyword only parameter whose default is
# the legacy plan itself. Measured, parse_query_lenient raises the same
# ValueError for a field name it does not know under field_boosts as it does
# under default_field_names, so a field list that had been made movable without
# its boosts would only have postponed the empty search bar rather than
# preventing it. No file came and none went, so PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-24 a thirty seventh time, by plan 19-03: five of the 56 files
# changed their bytes and the count stays at 56. index/open.py gave the schema
# key the public name SCHEMA_MARK next to LANGUAGES_MARK, because the field plan
# became its second reader and a key spelled out at every place that touches it
# drifts on the day one of them is renamed. api/resources.py got field_plan_for,
# which answers what a bare word searches on a directory out of the two marks
# that directory stores, and ReadSide.field_plan, which carries that answer for
# as long as the handles beside it live: the plan is computed once per open
# rather than once per keystroke, and it hangs on the handles rather than in a
# cache of its own because the invalidation a third cache would need is the one
# reset_read_side() and ReadSide.generation already provide. api/search.py,
# api/snippets.py and api/diagnose.py hand that plan to build_query and do
# nothing else with it, so the reading of the marks stays in one place and the
# permission prefilter keeps the single call site test_semantic_boundary.py
# counts. The gate falls closed: anything that is not literally the current
# schema mark, which covers an absent mark and the intermediate 1 of every
# installation that has not rebuilt yet, is answered with the frozen legacy
# plan, and a doc_freq probe against the directory itself catches the one state
# the mark cannot see, a state.db restored beside an older index directory. No
# file came and none went, so PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-25 by the fix of audit finding H-19-01: three of the 56 files
# changed their bytes. index/rebuild.py stamps the schema mark and the language
# mark inside the try of the swap and in front of let_read_side_open() instead of
# behind it, so that the first search after the bar comes down computes its field
# list out of the marks of the directory that is there rather than out of the
# marks of the one that has just been retired. worker/poller.py took a
# marks_stamped callback, which it calls once when its own stamp answers that the
# marks are current again, because that stamp writes while the reading side is
# wide open and nothing dropped it afterwards. main.py hands
# resources.reset_read_side into default_poller, the same seam at which it hands
# the two halves of the bar into the rebuild, so the worker package goes on
# importing nothing from the API package. No file came and none went, so
# PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-25 by the fix of audit finding M-19-01: two of the 56 files
# changed their bytes. api/resources.py split field_plan_for into the two gates
# of the marks (_of_the_marks) and the probe at the directory (_probed), and the
# probe now runs over every name that reaches the parser, the file name and the
# title included, drops the ones the directory does not carry instead of dropping
# the whole plan, and runs under the fallback as well: the answer is the first of
# the computed plan, the legacy plan and the empty plan that keeps a field.
# query/rewrite.py got EMPTY_PLAN beside LEGACY_PLAN and the short circuit in
# build_query that turns it into the same empty answer a line without a term
# gets, because an empty field list is the one input that makes the lenient
# parser raise. No file came and none went, so PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-25 by the fix of audit finding M-19-05: exactly one of the 56
# files changed its bytes, index/open.py, where stamp_after_rebuild got
# _MARKS_OF_A_DIRECTORY and skips all three of them instead of the local
# generation alone. The schema mark and the language mark describe an index
# directory, that stamp stands behind a pass over the holdings in the directory
# that is already there, and index.rebuild.stamp_after_swap behind the swap is
# the one place where what the two claim is true. No file came and none went, so
# PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-25 by the fix of audit finding M-19-04: exactly one of the 56
# files changed its bytes, api/resources.py, whose outer catch in field_plan_for
# says error instead of warning and says a different sentence. Everything the
# two halves of a volume can disagree about is caught one level down and named
# per field, so what reaches the outer catch is this build contradicting itself;
# the two used to be one line and an operator could not tell them apart. No file
# came and none went, so PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-25 by the fix of audit finding M-19-03: two of the 56 files
# changed their bytes. api/resources.py got plan_falls_short, which holds the
# plan that goes out against the plan the marks promise, ReadSide.plan_is_short,
# which carries that answer beside the plan it is about, searched_languages,
# which reads the codes a question reaches out of the plan, and a degraded() of
# five causes instead of four. api/status.py got languagesSearched beside
# languagesActive and languagesFilled, filled in the volume answer and carried
# over in the counting half like every other reading of this process. No file
# came and none went, so PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-25 by the four LOW findings of the phase 19 audit that touch
# the package: two of the 56 files changed their bytes. api/resources.py reads
# the language mark stripped and lowered (L-19-01) and hands its boosts out
# behind a MappingProxyType (L-19-02). query/rewrite.py does the same for
# LEGACY_PLAN and EMPTY_PLAN, whose weights were an ordinary dict reachable from
# the whole process although the value exists to be the frozen fallback
# (L-19-02); the docstring of build_query now says that the lenient parser is
# lenient about a typed field name and not about one in the plan (L-19-04); and
# the two allocations per query are kept with the reason written beside them
# (L-19-03). No file came and none went, so PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-25 by plan 21-01: two of the 56 files changed their bytes.
# index/open.py gave start_rebuild_on_drift a keyword-only answered_elsewhere,
# the marks another remedy answers and that therefore raise no generation, and
# worker/poller.py hands MARKS_A_REBUILD_ANSWERS in from _open_state, so a drift
# of the schema mark or the language mark alone is left to the band run instead
# of adding a full reindex behind it. No file came and none went, so
# PACKAGE_FILES_TODAY stays at 56.
# Moved on 2026-09-25 by plan 21-03, task 1: one file came. index/wordlist_nl.py
# is the Dutch sibling of index/wordlist.py, recipe B 4-14 with a folded list,
# the linking elements s, e and en, an artifact that fails closed, a cache that
# keeps the digest and never the entries, and a language gate that reads nothing
# while nl is not configured. No caller in the running app uses it yet. None went,
# so PACKAGE_FILES_TODAY moves to 57.
# Moved on 2026-09-25 by plan 21-03, task 2: one of the 57 files changed its
# bytes. index/analyzer.py got the Dutch splitter chain dutch_analyzer behind the
# fold, its singleton cached_dutch_analyzer with dutch_build_count, the choice
# dutch_chain_for that keeps the plain Snowball chain without nl and fails closed
# on a digest the volume does not hold, and the docstring paragraph that names
# wordlist_hash_nl as the exception to raising ANALYZER_VERSION. No caller in
# the running app uses it yet. No file came and none went, so
# PACKAGE_FILES_TODAY stays at 57.
# Moved on 2026-09-25 by Plan 21-05: two of the 57 files changed their bytes.
# index/open.py got the seventh mark DUTCH_MARK ("wordlist_hash_nl"), the
# keyword-only dutch_mark of expected_versions with the default off, the mark in
# _MARKS_OF_A_DIRECTORY and its write in stamp_a_new_directory. store/repo.py
# spells the mark and its off value as literals, keeps the mark out of the seed
# and compares it through _dutch_list_is_legacy, under which only an absent mark
# against off is no drift. Every caller in src still takes the default. No file
# came and none went, so PACKAGE_FILES_TODAY stays at 57.
# Moved on 2026-09-25 by Plan 21-06, task 1: one of the 57 files changed its
# bytes. index/rebuild.py names DUTCH_MARK in MARKS_A_REBUILD_ANSWERS, so a
# Dutch drift is answered by the band run, and stamp_after_swap takes a
# keyword-only dutch_mark without a default and writes it behind the swap. No
# file came and none went, so PACKAGE_FILES_TODAY stays at 57.
# Moved on 2026-09-25 by Plan 21-06, task 2: four of the 57 files changed their
# bytes. worker/poller.py (three calls), api/resources.py and tools/one_load.py
# hand dutch_mark(languages) to expected_versions explicitly, and
# tools/index_status.py reports the seventh mark as wordlistHashNl. No file came
# and none went, so PACKAGE_FILES_TODAY stays at 57.
# Moved on 2026-09-25 by Plan 21-07, task 1: one of the 57 files changed its
# bytes. index/open.py takes a keyword-only dutch with the default None and
# registers the nl name as dutch_chain_for(dutch), still free and without an if.
# No file came and none went, so PACKAGE_FILES_TODAY stays at 57.
# Moved on 2026-09-25 by Plan 21-07, task 2: six of the 57 files changed their
# bytes. worker/poller.py, api/resources.py, index/rebuild.py (transfer_documents
# and _make_the_target_fit_this_code) and tools/one_load.py hand
# dutch=dutch_digest_for(languages) to open_index, index/bench.py and
# tools/index_status.py name dutch=None. No file came and none went, so
# PACKAGE_FILES_TODAY stays at 57.
# Moved on 2026-09-25 by Plan 21-09: one of the 57 files changed its bytes.
# index/schema.py rewrote the comment above FIELD_BODY_NL, which said the Dutch
# chain had no compound splitter; it now names dutch_chain_for. Comment only, no
# schema change and no SCHEMA_VERSION move. No file came and none went, so
# PACKAGE_FILES_TODAY stays at 57.
# Moved on 2026-09-25 by the fix of review finding CR-01 of phase 21: one of the
# 57 files changed its bytes. index/wordlist_nl.py reads the artifact and its
# digest file with errors="replace" through _read_artifact and the new
# _read_digest, so a byte that is not UTF-8 fails the digest comparison and takes
# the rebuild path instead of raising a UnicodeDecodeError out of the lifespan.
# No file came and none went, so PACKAGE_FILES_TODAY stays at 57.
# Moved on 2026-09-25 by the second half of the same fix: two of the 57 files
# changed their bytes. index/wordlist.py, the German twin the finding named as
# pre-existing, got the same errors="replace" reads through _read_artifact and
# _read_digest, and api/resources.py catches UnicodeDecodeError beside OSError
# in expected_marks, the second net in front of report_version_drift in the
# lifespan (M-18-06). No file came and none went, so PACKAGE_FILES_TODAY stays
# at 57.
# Moved on 2026-09-25 by the fix of review finding WR-01 of phase 21: one of the
# 57 files changed its bytes. index/analyzer.py got _GERMAN_LOCK and _DUTCH_LOCK,
# cached_german_analyzer and cached_dutch_analyzer look up and build under them,
# and dutch_chain_for holds the Dutch lock across the read of the artifact and
# the build through _cached_dutch_analyzer_locked, so threads that open at once
# build one automaton and not one each. No file came and none went, so
# PACKAGE_FILES_TODAY stays at 57.
# Moved on 2026-09-25 by the fix of review finding WR-02 of phase 21: one of the
# 57 files changed its bytes. main.py keeps the fourth task and its stop event at
# module level (_REBUILDING, _STOP_REBUILD), puts the three shared conditions
# into _start_the_rebuild_if_due and _a_rebuild_may_start, and enabled_handler
# asks the rebuild question behind its arming, so a container that starts
# disabled and is switched on later answers a drift of the schema, language or
# Dutch mark without a restart. No file came and none went, so
# PACKAGE_FILES_TODAY stays at 57.
# Moved on 2026-09-25 by the fix of review finding IN-01 of phase 21: one of the
# 57 files changed its bytes. api/resources.py reads the German digest and the
# Dutch mark in two catches of expected_marks, so the warning names the list that
# failed; the answer of version_drift stays UNPROVEN_WORDLIST, because the Dutch
# mark is one a band run answers. No file came and none went, so
# PACKAGE_FILES_TODAY stays at 57.
# Moved on 2026-09-25 by the fix of review finding IN-02 of phase 21: two of the
# 57 files changed their bytes, comments only. index/analyzer.py and
# index/open.py cite the Dutch automaton as roughly 24 to 25 MB, the product
# close figure of docs/performance.md, instead of the withdrawn 17.6 MB of the
# research probe. No file came and none went, so PACKAGE_FILES_TODAY stays at 57.
# Moved on 2026-09-26 by the fix of issue #14: two of the 57 files changed their
# bytes. extract/errors.py and store/repo.py carry the new skipped reason
# unreadable in the closed list, because the PHP half writes it and the three
# lists are held equal by test_extract_errors.py. No file came and none went, so
# PACKAGE_FILES_TODAY stays at 57.
# Moved on 2026-09-27 by plan 23-01 (cold start fix V-22-01/V-22-02): engine.py,
# api/search.py, api/snippets.py changed their bytes, no file came or went.
# embed/engine.py answers query_may_load with False at every switch value and
# warm_wanted lost its switch-off block, api/search.py orders the warm run
# through BackgroundTasks after the response, and api/snippets.py reads the one
# term, operator and titleOnly rule of the search path. PACKAGE_FILES_TODAY
# stays at 57.
# Moved on 2026-09-27 by plan 23-04: tools/one_load.py drives the handler path
# after the cold start fix. The search side is one real round plus
# "if warm_wanted(): warm()", and the report carries search-ms and warm-ms
# instead of the single cold search duration. One of the 57 files changed its
# bytes, no file came or went, so PACKAGE_FILES_TODAY stays at 57.
# Moved on 2026-09-27 by plan 23-08, finding F-23-01 of the phase audit:
# embed/engine.py clears the warm request inside release_if_idle, because a
# request older than the idle span is stale and used to make the next tick of
# the release task load the weights straight back. One of the 57 files changed
# its bytes, no file came or went, so PACKAGE_FILES_TODAY stays at 57.
# Moved on 2026-09-27 by plan 23-08, finding F-23-02 of the phase audit: the
# docstring of warm() in embed/engine.py names both callers and how each keeps
# the load off the event loop, instead of the one caller of phase 14. Docstring
# only; one of the 57 files changed its bytes, PACKAGE_FILES_TODAY stays at 57.
# Moved on 2026-09-27 by the fix of review finding WR-02: embed/engine.py reads
# last_use a second time under _LOCK in release_if_idle, before the stale warm
# request is cleared, because a search can embed on the very same instance
# between the idle reading outside the lock and the release, and release() only
# refuses a batch that is in flight, not one that has just finished. One of the
# 57 files changed its bytes, no file came or went, so PACKAGE_FILES_TODAY
# stays at 57.
# Moved on 2026-09-27 by plan 24-01 (MOD-01): store/vectors.py got
# WEIGHTS_INT8, WEIGHTS_FP32 and WEIGHT_PRECISIONS beside ELEMENT_TYPE, and
# embedding_mark a keyword weights whose int8 default leaves the mark byte for
# byte where 1.3.x left it, while fp32 appends a fifth part. One of the 57 files
# changed its bytes, no file came or went, so PACKAGE_FILES_TODAY stays at 57.
# Moved on 2026-09-27 by plan 24-02 (profile groundwork, PROF-01/PROF-03/HW-01),
# and the count moves with the hash: hardware.py arrived, the neutral
# cgroup-aware detection of cores and memory, so 57 becomes 58. config.py
# changed its bytes as the second file, for the profile constants (shares,
# caps, r, slot cost, suggestion thresholds) and explicit_int_from_environment;
# settings() and Settings did not move. One file came and none went, so
# PACKAGE_FILES_TODAY moves to 58.
# Measured again on 2026-09-27 after the wave-1 merge of plans 24-01 and 24-02:
# both branches carried their own reading, the merged tree holds vectors.py,
# config.py and hardware.py together, so the hash below is the reading over the
# merged tree. PACKAGE_FILES_TODAY stays at 58.
# Moved on 2026-09-27 by plan 24-03 (profile core, PROF-01/PROF-02/HW-01), and
# the count moves with the hash: profile.py arrived, the neutral resolver for
# suggestion, effective level and value table plus the process state behind the
# status route. No other file changed its bytes. One file came and none went,
# so PACKAGE_FILES_TODAY moves to 59. Measured again after the second task of
# the plan, which added the process state (ProfileSnapshot, note_hardware,
# note_chosen, snapshot, reset) to profile.py; the count stays at 59.
# Moved on 2026-09-27 by plan 24-05 (profile wire, PROF-03): nc/client.py got
# read_profile, the GET on /ocs/v2.php/apps/findling/profile, and nc/queue.py
# got DocumentQueue.profile, which turns every failure and every name outside
# PROFILE_NAMES into None. Two of the 59 files changed their bytes, no file came
# or went, so PACKAGE_FILES_TODAY stays at 59. Measured again after the second
# task of the plan, which made worker/poller.py call note_chosen(await
# queue.profile()) once per round before the claim; three of the 59 files have
# changed their bytes now, the count stays at 59.
# Moved on 2026-09-27 by plan 24-06 (reporting side, HW-01/PROF-01/PROF-03):
# main.py got the fourth startup statement note_hardware(await
# asyncio.to_thread(detect)), api/status.py the HardwareReport and
# ProfileReport models and the profile block in _volume() and _of(). Two of the
# 59 files changed their bytes, no file came or went, so PACKAGE_FILES_TODAY
# stays at 59.
# Measured again on 2026-09-27 after the wave-3 merge of plans 24-05 and 24-06:
# both branches carried their own reading, the merged tree holds the poller
# wire and the reporting side together, so the hash below is the reading over
# the merged tree. PACKAGE_FILES_TODAY stays at 59.
# Moved on 2026-09-28 by the review fix WR-01: exactly one of the 59 files
# changed its bytes, hardware.py, whose _memory_limit_v1 now discards the
# cgroup v1 "no limit" sentinel on its own size (_V1_NO_LIMIT_FLOOR) instead of
# only by comparison against a MemTotal that may be unreadable. No file came
# and none went, so PACKAGE_FILES_TODAY stays at 59.
# Moved on 2026-09-28 by the UAT fix of phase 24: again only hardware.py, whose
# threshold_memory_bytes now takes min(memory.max, MemTotal), so a limit above
# the physical memory no longer lifts a box over a profile threshold. No file
# came and none went, so PACKAGE_FILES_TODAY stays at 59.
# Moved on 2026-09-28 by plan 25-02 (engine side, MOD-02/PAR-01): embed/model.py
# got the idle guard in release() and weights_path and precision beside the
# tokenizer directory, embed/engine.py the holder keyed on (tokenizer_dir,
# weights_path) with swap_engine and engine_precision, store/vectors.py lost the
# default of weights in embedding_mark (IN-02), and worker/poller.py and
# api/resources.py pass weights=engine_precision(). Five of the 59 files changed
# their bytes. No file came and none went, so PACKAGE_FILES_TODAY stays at 59.
# Moved on 2026-09-28 by plan 25-05 (lane wire and one read of profile and
# precision, PAR-01/MOD-02), and the count moves with the hash: precision.py
# arrived, the neutral closed set of precision names. nc/client.py got the lane
# parameter of claim_documents and read_profile and topup_documents in __all__,
# nc/queue.py the lanes, ClaimResult.lane_honored and companion_choice in place
# of profile, and worker/poller.py reads the choice through companion_choice.
# One file came and none went, so PACKAGE_FILES_TODAY moves to 60. The PHP pair
# above does not move: this plan touches no PHP file.
# Moved on 2026-09-28 by plan 25-07: worker/embedding.py came (the embedding
# track as its own owner, PAR-01), worker/poller.py and index/writer.py changed
# their bytes (the poller delegates rows, mark and cutter to the track; the
# writer got stored_body, free_bytes and disk_is_tight as module functions and
# its index and directory as properties), and tools/one_load.py reads the
# wiring through the track of a poller. One file came and none went, so
# PACKAGE_FILES_TODAY moves to 61. The PHP pair does not move.
# Moved on 2026-09-28 by the merge of wave 3 of phase 25: plan 25-06 brought
# embed/weights.py (the file side of the fp32 procurement) and memory_guard.py
# (the neutral memory reader) and taught nc/client.py fetch_release_asset;
# plan 25-08 changed the bytes of config.py (FP32_EXTRA_BYTES and the RAM
# constants), precision.py (the six-verdict automaton) and profile.py (the
# fp32 deduction of the slot formula, note_weights and embed_lane_fits).
# Two files came and none went, so PACKAGE_FILES_TODAY moves to 63. The PHP
# pair does not move: no plan of this wave touches a PHP file.
# Measured again after the wave-3 merge of plans 25-06, 25-07 and 25-08, with
# plan 25-09 on top: lane.py came (the neutral lane state, modes inline and
# parallel and the closed park reasons), worker/embedding.py got the embed
# runner (PAR-01, PAR-04) and worker/poller.py the lane decision of a pass, the
# park wait, the store abort and the handover out of the held rows. One file
# came and none went, so PACKAGE_FILES_TODAY moves to 64. The PHP pair does not
# move: this plan touches no PHP file.
# Measured again for plan 25-10 of wave 5 over its own tree: main.py got the
# embed runner as a lifespan task (start over the track of the poller, arming,
# stand down before the poller at the rebuild, unlock and close at the
# shutdown) and the release task asks the track. No file came and none went,
# so PACKAGE_FILES_TODAY stays at 64. The PHP pair does not move: this plan
# touches no PHP file. Plan 25-11 changes worker files in parallel, so the pin
# is measured again after the merge of wave 5.
# Measured again after the merge of wave 5: plan 25-11 changed the bytes of
# worker/embedding.py and worker/poller.py (the precision wiring: start state,
# procurement on admin action, engine swap at the lane boundary, the way back
# deletes the fp32 file, the poller reads the precision each round). No file
# came and none went, so PACKAGE_FILES_TODAY stays at 64. The PHP pair does
# not move: no plan of this wave touches a PHP file.
# Measured again after the wave-5 merge of plans 25-10 and 25-11, over the full
# tree of phase 25 with plan 25-12 on top: api/status.py got the model and lane
# blocks of GET /status (ModelReport, LaneReport, set in _volume() and carried
# over in _of(), reembedRunning from the redelivery cursor). No file came and
# none went, so PACKAGE_FILES_TODAY stays at 64. The PHP pair was measured
# again as well and does not move: 75 files, the same hash, no plan of this
# wave touches a PHP file.
# Moved on 2026-09-28 by the review fix WR-01 of phase 25: exactly one of the
# 64 files changed its bytes, worker/embedding.py, whose drift chain now
# reports a switch of the weights with note_active directly behind the engine
# swap instead of through the return value of the mark step, so an abort in
# the band read behind the swap can no longer lose it. No file came and none
# went, so PACKAGE_FILES_TODAY stays at 64. The PHP pair does not move.
# Moved on 2026-09-28 by the review fix WR-02 of phase 25: two of the 64 files
# changed their bytes. lane.py got the fifth park reason runner_failed, and
# worker/embedding.py hands the lane back to the loop on the two round exits
# that did not go through _park: a claim the queue did not answer, and the
# unexpected exception run() catches. No file came and none went, so
# PACKAGE_FILES_TODAY stays at 64. The PHP pair does not move.
# Moved on 2026-09-28 by the review fixes WR-03 and WR-04 of phase 25: three of
# the 64 files changed their bytes. embed/weights.py maps the fsync in front of
# the rename and the close of the sink to an outcome instead of letting an
# OSError escape the "never an exception" contract (ENOSPC is NO_ROOM, the
# rest UNAVAILABLE); precision.py records the way back of the key from fp32 to
# int8 as a fact of its own; worker/embedding.py sweeps a downloaded but never
# activated fp32 file at the mark step once that way back is observed and no
# fetch runs. No file came and none went, so PACKAGE_FILES_TODAY stays at 64.
# The PHP pair does not move. The figure below is the first re-measurement
# since the two entries above: the fix run was interrupted between WR-02 and
# its measurement, so this one hash carries the bytes of all four review fixes
# WR-01 to WR-04 at once.
# Moved on 2026-09-28 by plan 26-01 (child hardening, PAR-02/PAR-03): four of
# the 64 files changed their bytes. extract/sandbox.py lowers every child to
# nice 10 and oom_score_adj 1000 straight after setsid, answers the priority
# job, reads a SIGKILL from outside as ChildKilled instead of failed(corrupt)
# and got halt(); extract/errors.py got ChildKilled, EngineKilled and
# KILLED_EXIT_CODE; extract/ocr.py raises EngineKilled for a tesseract ended by
# SIGKILL; extract/image.py only changed a comment. No file came and none went,
# so PACKAGE_FILES_TODAY stays at 64. The PHP pair does not move.
# Measured again after the wave-1 merge of plans 26-01, 26-02, 26-03 and 26-05,
# with plan 26-04 on top: two files came, guard.py (plan 26-03, the neutral
# guard state: slot throttle, qualified escalation, cap and token) and
# extract/pool.py (plan 26-04, SlotGate and SlotPool with an executor of its
# own). Plan 26-03 changed the bytes of config.py (OCR_ROWS_PER_SLOT,
# OCR_CLAIM_BATCH_INDEX_LANE and the guard constants), memory_guard.py
# (memory_events) and profile.py (the cap in effective()); plan 26-04 changed
# index/writer.py (one reentrant lock around every writing method). No file
# went, so PACKAGE_FILES_TODAY moves to 66. The PHP pair was measured again as
# well, see there.
# Measured again after the wave-2 merge of plans 26-04, 26-07 and 26-08: plan
# 26-07 changed the bytes of worker/embedding.py (embed_slots per round, the
# chunker lock and the write lock around the sqlite writes, D-25-12) and of
# config.py (the embed slot constants), plan 26-08 changed api/status.py (the
# guard block of GET /status). No file came and none went, so
# PACKAGE_FILES_TODAY stays at 66. The PHP pair does not move: no plan of this
# wave touches a PHP file.
# Moved on 2026-09-28 by plan 26-06 (the pass under N slots, PAR-02), the one
# plan of wave 3: three of the 66 files changed their bytes. worker/poller.py
# keeps two OCR rows per slot and hands the rest back at once, reads the OCR
# rows as tasks through SlotGate and SlotPool with a barrier before the commit,
# and runs every extraction in the executor of the pool; nc/queue.py reads the
# confirmation token of the guard (CompanionChoice.confirmed); config.py only
# changed a comment. No file came and none went, so PACKAGE_FILES_TODAY stays
# at 66. The PHP pair does not move: this plan touches no PHP file.
# Moved on 2026-09-29 by plan 26-09 (throttle, kill report and solo retry,
# PAR-02, PAR-03), measured over its own worktree while plan 26-10 runs beside
# it: exactly one of the 66 files changed its bytes, worker/poller.py. It reads
# the headroom before the row trim of a pass of two slots or more and cuts the
# slots with guard.throttled_slots, lifts a cap through guard.note_confirmation
# after every profile read, writes multi_slot_pass and multi_slot_chosen before
# the first task of a pass of several slots and empties the pass mark on every
# way out, and answers a child killed from outside under several slots with a
# report to the guard and a solo run behind the barrier instead of a verdict;
# a second death alone is failed(out_of_memory). No file came and none went, so
# PACKAGE_FILES_TODAY stays at 66. The PHP pair does not move: this plan
# touches no PHP file. Plan 26-10 changes main.py and adds worker/watch.py, so
# the figure is measured again after the merge of wave 4.
# Measured again after the wave-4 merge of plans 26-09 and 26-10: plan 26-10
# brought worker/watch.py (GuardWatch: tick, escalation, persistence of the cap
# in state.db, the unclean end read from the multi slot marker) and changed the
# bytes of main.py (the watch as a lifespan task before the poller). One file
# came and none went, so PACKAGE_FILES_TODAY moves to 67. The PHP pair does not
# move: no plan of this wave touches a PHP file.
# Moved on 2026-09-29 by the review fixes of phase 26: three of the 67 files
# changed their bytes. extract/sandbox.py resets the halt flag before the child
# start and rechecks it once the handle is visible, so a halt inside the start
# window ends in a recycle instead of being erased or read as the kernel's kill
# (CR-01); worker/poller.py hands the held rows back in the catch-all of run()
# before the next claim replaces them (WR-01) and writes the multi slot marker
# CHOSEN first, PASS last, emptying both on every way out (WR-02);
# worker/watch.py clears both marker keys in note_shutdown_begins and in
# restore, which also sweeps a choice that lost its mark. No file came and none
# went, so PACKAGE_FILES_TODAY stays at 67. The PHP pair does not move: the
# review fixes touch no PHP file.
# Moved on 2026-09-29 by plan 27-02 (the neutral core of the pre-check,
# PRUEF-01), measured over its own worktree while the other plans of wave 1 of
# phase 27 run beside it: probe.py came, with the closed code sets, the
# calculation, the gates, the hold flag and the pins of the shipped scan page,
# and config.py changed its bytes for the probe ceilings and
# MODEL_PROBE_CHILD_BYTES. The scan page extract/probe_scan.pdf is no .py file
# and does not count. One file came and none went, so PACKAGE_FILES_TODAY moves
# to 68. The PHP pair does not move: this plan touches no PHP file. The figure
# is measured again after the merge of the wave.
# Measured again after the wave-1 merge of phase 27: plan 27-03 changed the
# bytes of guard.py (the state as one immutable reference, IN-01, plus
# Escalation.rebase) and extract/pool.py (submission under the lock, IN-02,
# plus SlotPool.shed_idle). No file came and none went, so PACKAGE_FILES_TODAY
# stays at 68.
# Measured again after the wave-2 merge of phase 27: plan 27-06 brought
# embed/model_probe.py (the model probe in its own hardened spawn child), plan
# 27-05 changed the bytes of worker/poller.py and worker/embedding.py (the hold
# for the probe) and worker/watch.py (the guard pause during the probe). One
# file came and none went, so PACKAGE_FILES_TODAY moves to 69.
# Measured again after the wave-3 merge of phase 27: plan 27-09 brought
# worker/probe_run.py (the orchestrator of the pre-check). One file came and
# none went, so PACKAGE_FILES_TODAY moves to 70.
# Measured again after the wave-4 merge of phase 27: plan 27-11 brought
# api/probe.py (POST /probe and GET /probe/state) and changed api/status.py
# (the block probe, model.chunks), main.py (the probe in the lifespan) and
# worker/poller.py (Poller.pool); the fix of 753f500d changed probe.py and
# worker/probe_run.py (the slot count of ocr_n). One file came and none went,
# so PACKAGE_FILES_TODAY moves to 71.
# Measured again by the review fixes of phase 27: CR-01 changed the bytes of
# worker/probe_run.py (the figures of model_memory and timeout from the model
# child). No file came and none went, so PACKAGE_FILES_TODAY stays at 71.
# WR-07 changed worker/probe_run.py (the start answers before the state
# write). PACKAGE_FILES_TODAY stays at 71. WR-08 changed worker/probe_run.py
# (the ownership mark of a fetched fp32 file, the sweep after every check,
# the grace of the take-over) and config.py (PROBE_TAKEOVER_SECONDS and its
# poll). PACKAGE_FILES_TODAY stays at 71. WR-09 changed probe.py (the flag
# measuring), worker/probe_run.py and worker/watch.py (the guard suspends only
# while the children of the check run). PACKAGE_FILES_TODAY stays at 71.
# Measured again by quick task 261003-d3y (D-24-07): probe.py (judge_hardware
# and the cause hardware_short) and worker/probe_run.py (the threshold gate
# before the pause) changed their bytes. No file came and none went, so
# PACKAGE_FILES_TODAY stays at 71.
# Measured again by quick task 261003-wxg (owner decision of 03.10.2026, part
# a): worker/reconcile.py (the excluded branch of _compare and the two codes
# EXCLUDED_STATE/EXCLUDED_REASON) changed its bytes. No file came and none
# went, so PACKAGE_FILES_TODAY stays at 71.
# Measured again by debug session crawl-unfinished-zweitlauf (run 8 of 28-07):
# nc/queue.py (QueueStats.crawling), nc/client.py (the docstring of
# queue_stats) and worker/reconcile.py (the crawl branch of _quiet) changed
# their bytes. No file came and none went, so PACKAGE_FILES_TODAY stays at 71.
# Measured again by debug session embed-handover-lock-timeout: worker/embedding.py
# (VECTOR_BACKLOG_BAND under the list ceiling of the controller) and nc/queue.py
# (type, status and duration in the requeue warning) changed their bytes. No
# file came and none went, so PACKAGE_FILES_TODAY stays at 71.
# Measured again by plan 28-12: config.py OCR_SLOT_COST_BYTES from the phase 28
# trip, 250 MiB instead of 235 MiB by owner decision of 2026-10-05
# (docs/measurements/2026-10-abnahme-anfahrt/, section 14), with its comment.
# The cells of the trip ran on the trees ee918ce4..., 1a0598a6... and
# 556148291147..., all before this change. No file came and none went, so
# PACKAGE_FILES_TODAY stays at 71. The PHP pair does not move: php/ is unchanged.
# Measured again over the merged tree of the debug session and plan 28-12, one
# reading over the union as the ratchet demands; both parents are named above.
# Measured again by quick 261005-vit (the full index term, owner decision of
# 2026-10-05, "6 KiB, ohne Messung"): config.py (MAIN_PROCESS_PER_FILE_BYTES
# with its comment) and profile.py (main_process_bytes, index_files in
# _memory_term and ocr_slots) changed their bytes. No file came and none went,
# so PACKAGE_FILES_TODAY stays at 71. The PHP pair does not move: php/ is unchanged.
# Measured again by plan 29-01: plan 29-01 changed extract/errors.py and
# store/repo.py (the skipped codes system_file, legacy_format and
# unsupported_variant) and nc/queue.py (CompanionChoice.verdicts and the
# fallback per list in acknowledge, K6). No file came and none went, so
# PACKAGE_FILES_TODAY stays at 71. The PHP pair moved in the same plan.
# Measured again by plan 29-05, one reading over the merged tree 24784b59 plus
# both tasks: plan 29-05 changed nc/client.py (ShortRead and the size check in
# _stream_file) and worker/poller.py (the sidecar skip before judge and the
# short read branch). No file came and none went, so PACKAGE_FILES_TODAY stays
# at 71. The PHP pair does not move: php/ is unchanged.
# Measured again by plan 29-06 (the class of the reader error, D-29-09): plan
# 29-06 changed extract/errors.py (ExtractionOutcome.detail), store/repo.py
# (record(error_class=...), error_class() and the clearing in give_up and
# reset_for_reindex), worker/poller.py (error_class handed to record) and
# api/diagnose.py (errorClass). store/schema.sql changed as well (the table
# file_errors) and does not count, the recipe reads **/*.py. No file came and
# none went, so PACKAGE_FILES_TODAY stays at 71. The PHP pair moved in the same
# plan.
# Measured again by plan 29-07: plan 29-07 changed image.py (extract/image.py:
# the TIFF shim over OPEN_INFO, the SampleFormat 0 patch in memory, the honest
# verdict for an unmappable TIFF variant, the JPEG draft, the rotation in place
# and the header estimate against RLIMIT_AS). No file came and none went, so
# PACKAGE_FILES_TODAY stays at 71. The PHP pair does not move: php/ is unchanged.
# Measured again by plan 29-08: plan 29-08 added cfb.py and changed dispatch.py
# (extract/cfb.py: the stdlib reader of the compound file directory behind the
# OLE sniff, D-29-08; extract/dispatch.py: the sniff at the top of
# _run_ooxml_route). One file came and none went, so PACKAGE_FILES_TODAY moves
# to 72. The PHP pair does not move: php/ is unchanged.
# Measured again by plan 29-09: plan 29-09 added worker/recheck.py and changed
# extract/errors.py (is_sidecar_name moved from poller.py), store/repo.py
# (RECHECK_MARK and recheck_scan) and worker/poller.py (the re-check behind the
# companion signal, D-29-10). One file came, none went, so PACKAGE_FILES_TODAY
# goes from 72 to 73. The PHP pair does not move: php/ is unchanged.
# Measured again by plan 29-10 (the full index term at run time, D-29-12): plan
# 29-10 changed profile.py and poller.py (profile.py: note_index_files, the
# index_files of the snapshot and resolve; worker/poller.py: the count of the
# stock at the start and after a pass with verdicts) and worker/probe_run.py
# (the pre-check resolves with the stock in force). No file came and none
# went, so PACKAGE_FILES_TODAY stays at 73. The PHP pair does not move: php/ is
# unchanged.
# Measured again by plan 29-14: plan 29-14 fixed F-29-01 in extract/image.py
# (the SampleFormat patch got a budget of its own for the values it walks, so a
# shared array behind many IFDs is no longer walked once per IFD). No file came
# and none went, so PACKAGE_FILES_TODAY stays at 73.
# Measured again by plan 30-01 on 2026-10-10 (the stemmerless Czech chain,
# CZ-02): plan 30-01 added index/stopwords_cs.py (the folded Lucene stop word
# list with its named exceptions) and changed index/analyzer.py (TOKENIZER_CS
# and czech_analyzer). One file came and none went, so PACKAGE_FILES_TODAY goes
# from 73 to 74. The PHP pair does not move: php/ is unchanged.
# Measured again by plan 30-02 on 2026-10-10 (Czech OCR, CZ-01): plan 30-02
# changed config.py (ces joins OCR_LANGUAGE_ALLOWLIST, now ten entries, the
# default stays at three). No file came and none went, so PACKAGE_FILES_TODAY
# stays at 74. The PHP pair does not move: php/ is unchanged.
# Measured again by plan 30-03 Task 1 on 2026-10-10 (the schema ratchet, D-30-08):
# plan 30-03 changed store/repo.py (LEGACY_SCHEMA_STEPS gains ("2", "3") and
# ("1", "3")). No file came and none went, so PACKAGE_FILES_TODAY stays at 74.
# The PHP pair does not move: php/ is unchanged.
# Measured again by plan 30-03 Task 2 on 2026-10-10 (the field plan gate, the
# Pflicht-Fix of 30-CONTEXT): plan 30-03 changed api/resources.py
# (QUERYABLE_SCHEMA_GENERATIONS, _of_the_marks asks the set instead of
# SCHEMA_VERSION). No file came and none went, so PACKAGE_FILES_TODAY stays at
# 74. The PHP pair does not move: php/ is unchanged.
# Measured again by plan 30-04 Task 1+2 on 2026-10-10 (cs as a product language
# and body_cs, CZ-02): plan 30-04 changed config.py (cs at the end of
# SUPPORTED_LANGUAGES, STEMMERLESS_LANGUAGES, TESSERACT_NAME cs -> ces),
# index/schema.py (FIELD_BODY_CS, fourteen fields), index/open.py (the Czech chain
# registered unconditionally, nine registrations) and query/rewrite.py
# (BODY_BOOST cs 0.6). No file came and none went, so PACKAGE_FILES_TODAY stays at
# 74. The PHP pair does not move: php/ is unchanged.
# Measured again by plan 30-04 Task 3 on 2026-10-10 (the schema step, D-30-08):
# plan 30-04 changed config.py (SCHEMA_VERSION 2 -> 3, with its reason). No file
# came and none went, so PACKAGE_FILES_TODAY stays at 74. The PHP pair does not
# move: php/ is unchanged.
# Measured again by plan 30-05 on 2026-10-10 (the space assumption A2 for cs,
# CZ-02): plan 30-05 changed index/rebuild.py (one comment line block over
# GROWTH_PER_LANGUAGE with the cs measurement, the value stays at 0.40). No file
# came and none went, so PACKAGE_FILES_TODAY stays at 74. The PHP pair does not
# move: php/ is unchanged.
# Measured again by plan 30-09 on 2026-10-10 (Plan 30-09, Befund L-30-01 of the
# phase 30 audit): plan 30-09 changed index/stopwords_cs.py (the docstring now
# carries the NOTICE lines of Apache Lucene and the path of the Apache-2.0 text
# in the image; the two lists are untouched). No file came and none went, so
# PACKAGE_FILES_TODAY stays at 74. The PHP pair does not move: php/ is unchanged.
# Measured again by the fix of review finding WR-01 of phase 30 on 2026-10-10:
# index/open.py got _fingerprints_of_the_same_run, so a stored rebuild
# fingerprint that differs only in a schema mark LEGACY_SCHEMA_STEPS excuses is
# the same run and a crawl under way survives the update. No file came and none
# went, so PACKAGE_FILES_TODAY stays at 74. The PHP pair does not move: php/ is
# unchanged.
# Measured again by the fix of review finding IN-01 of phase 30 on 2026-10-10:
# comments only, the counts of body fields and chains in index/rebuild.py,
# index/open.py and api/resources.py follow the seventh body field. No file came
# and none went, so PACKAGE_FILES_TODAY stays at 74. The PHP pair does not move:
# php/ is unchanged.
# Measured again by the fix of review finding IN-02 of phase 30 on 2026-10-10:
# config.py says over STEMMERLESS_LANGUAGES that the set steers no code path
# and names the test that binds it to the wiring. No file came and none went,
# so PACKAGE_FILES_TODAY stays at 74. The PHP pair does not move: php/ is
# unchanged.
# Measured again by plan 31-02 on 2026-10-11 (archive_limit, a wider
# unsupported_variant and verdict generation 3, D-31-03, D-31-08):
# extract/errors.py (Reason.ARCHIVE_LIMIT in the skipped group, the comment of
# UNSUPPORTED_VARIANT widened), store/repo.py (archive_limit in STATE_REASONS),
# nc/queue.py (VERDICTS_GENERATION 3, KNOWN_VERDICTS_GENERATIONS {2, 3}, the
# public SKIPPED_FALLBACK_WITHOUT_SIGNAL and one fallback table per generation),
# worker/poller.py (recheck_1_4_0 starts on every known generation) and
# worker/recheck.py (its docstring says so). No file came and none went, so
# PACKAGE_FILES_TODAY stays at 74.
# Measured again by Plan 31-03 (POL-02, F-29-03) on 2026-10-11: nc/client.py
# (ShortRead carries written and content_hash) and worker/poller.py
# (_fetch_file takes the same short answer twice as the file under a stale
# file cache size, _stream_into fills in the hash of its sink, the comments of
# the two hand-back paths say so). No file came and none went, so
# PACKAGE_FILES_TODAY stays at 74. The PHP pair does not move: php/ is unchanged.
# Measured again by Plan 31-04 (FMT-01, D-31-04) on 2026-10-11: extract/mail.py
# is new (extract_eml, count_parts before parsing, MAX_MAIL_PARTS,
# clean_display_name) and extract/text.py hands its HTML core out as
# html_to_text, which extract_html now calls. One file came, so
# PACKAGE_FILES_TODAY moves to 75. The PHP pair does not move: php/ is
# unchanged.
#
# Measured again by Plan 31-05 (FMT-03, D-31-03) on 2026-10-11:
# extract/legacy_doc.py is new (extract_msword with the sniff for RTF, DOCX and
# HTML under a Word name, extract_doc over olefile and the piece table of
# [MS-DOC], decode_compressed with the table of 2.9.73). One file came, so
# PACKAGE_FILES_TODAY moves to 76. The PHP pair does not move: php/ is
# unchanged.
#
# Measured again by Plan 31-06 (FMT-04) on 2026-10-11: extract/legacy_xls.py
# is new (extract_msexcel with the sniff for XLSX, HTML and text under an
# Excel name, extract_xls over xlrd with the cell limit of XLSX).
# extract/cfb.py names a compound file by kind (ole_kind, from the streams at
# the top of its tree) and now holds the chain checks legacy_doc.py kept to
# itself (check_fat_size, walk_stream, which also wants ENDOFCHAIN at the end
# of a chain); dispatch.py hands Word and Excel under an OOXML name to the
# legacy readers. One file came, so PACKAGE_FILES_TODAY moves to 77. The PHP
# pair does not move: php/ is unchanged.
#
# Measured again by Plan 31-07 (FMT-05, D-31-06) on 2026-10-11, provisional
# HEIF factor: extract/image.py registers pillow-heif as a Pillow plugin
# (thumbnails, depth and auxiliary images off, one decoder thread), keeps its
# working copies per format (HEIF 3 from the phase research, every other format
# 2 as before), answers a HEIF over the estimate with skipped(too_large) and the
# ValueError of a truncated HEIC with failed(corrupt). No file came and none
# went, so PACKAGE_FILES_TODAY stays at 77. The PHP pair does not move: php/ is
# unchanged.
#
# Measured again by Plan 31-07 on 2026-10-11, after the owner decision at its
# checkpoint: extract/image.py estimates a HEIF by the measured model (80 MiB
# fixed plus 7 bytes a pixel for RGB, 9 for other modes) instead of a factor,
# every other format keeps its two working copies; extract/sandbox.py limits
# the malloc arenas of the extraction child to one through mallopt before the
# parsers load (_limit_malloc_arenas). No file came and none went, so
# PACKAGE_FILES_TODAY stays at 77. The PHP pair does not move: php/ is
# unchanged.
#
# Measured again by Plan 31-08 (FMT-02, D-31-07) on 2026-10-11: extract/
# archive.py is new (ZIP files as documents: the central directory counted by
# its own headers before ZipFile, one shared budget over all nesting levels,
# member readers without OCR), and config.py carries the measured ZIP limits
# ARCHIVE_MAX_ENTRIES, ARCHIVE_MAX_CENTRAL_DIRECTORY_BYTES, ARCHIVE_MAX_RATIO,
# ARCHIVE_RATIO_MIN_BYTES, ARCHIVE_MAX_DEPTH, ARCHIVE_MAX_TEXT_MEMBERS,
# ARCHIVE_TIME_SHARE and ARCHIVE_MEMBER_MARK. One file came, so
# PACKAGE_FILES_TODAY moves to 78. The PHP pair does not move: php/ is
# unchanged.
#
# Measured again by Plan 31-09 (FMT-02, D-30-03) on 2026-10-11: index/search.py
# names the inner file in front of the excerpt of a ZIP hit (the last
# ARCHIVE_MEMBER_MARK before the first highlight, highlights moved behind the
# prefix, the prefix for ext zip only, U+001C removed from every excerpt), the
# semantic passage does the same, extract/dispatch.py cap_text removes U+001C
# from every text unless member_marks is set, and extract/archive.py is the one
# caller that sets it. No file came and none went, so PACKAGE_FILES_TODAY stays
# at 78. The PHP pair does not move: php/ is unchanged.
#
# Measured again by Plan 31-10 (FMT-01 to FMT-05, D-31-05) on 2026-10-12:
# extract/dispatch.py opens the allowlist for message/rfc822, application/zip,
# application/msword, application/vnd.ms-excel, image/heic and image/heif, with
# the routes MAIL, ZIP, DOC and XLS, the reader of each one in
# _run_format_of_1_5, HEIC and HEIF in IMAGE_MIMETYPES and the paragraph shared
# with the PHP list; query/rewrite.py puts doc and dot under documents, xls and
# xlt under spreadsheets, heic and heif under images, and zip in no group. No
# file came and none went, so PACKAGE_FILES_TODAY stays at 78. The PHP pair
# moves in the same commit (see above).
#
# Measured again by Plan 31-11 (FMT-06, D-31-01, D-31-02) on 2026-10-12:
# worker/catchup.py is new (part A of the one time catch-up after the upgrade
# to 1.5, the mark recheck_1_5_0); worker/reconcile.py makes the catch-up cycle
# due at once, rewinds the walk once, hands written off files without a row and
# the 1.3 substitutes of the wrong upgrade order over while the mark says
# reconcile, writes done after the cycle and runs once where the reconcile is
# off; worker/poller.py starts part A on generation 3; store/repo.py carries
# CATCHUP_MARK, catchup_scan, known_skip_reasons and rewind_reconcile_walk;
# main.py starts the one time task and arms every task through
# _armable_tasks. One file came, so PACKAGE_FILES_TODAY moves to 79. The PHP
# pair does not move: php/ is unchanged.
#
# Measured again by Plan 31-15, Befund H-31-01, H-31-02, L-31-02 and M-31-02,
# on 2026-10-12 (the audit of phase 31): extract/mail.py cuts every header value
# to MAX_HEADER_CHARS and counts it against MAX_HEADER_BUDGET through a bounded
# email policy, and reads the headers alone once the budget is spent;
# extract/archive.py drops the overlap warning of zipfile that quotes a member
# name and treats an OSError of archive.open as a broken member;
# extract/legacy_doc.py names Word 6 and 95 (wIdent 0xA5DC)
# skipped(unsupported_variant). No file came and none went, so
# PACKAGE_FILES_TODAY stays at 79. The PHP pair does not move.
#
# Measured again by Plan 31-15, Befund M-31-01 and L-31-01, on 2026-10-12:
# worker/reconcile.py tells the catch-up cycle (a round that began under the
# mark reconcile) from an ordinary round the mark overtook, and an ordinary
# round leaves a written off file without a row alone while the catch-up is
# open; worker/recheck.py reads its cursor through resume_after (ASCII digits
# up to the largest SQLite integer, anything else restarts at zero), and
# worker/catchup.py uses the same function. No file came and none went, so
# PACKAGE_FILES_TODAY stays at 79. The PHP pair does not move.
#
# Moved on 2026-10-14 by Plan 33-03 (D-33-01, POL-01): worker/reconcile.py
# hands a file it knows (a living row) and the page marks skipped(excluded) to
# the content track before the etag comparison, so the rule of today also
# clears a known unchanged file; api/status.py reports maxCells and
# extractAddressSpaceBytes next to maxFileBytes, in both answer forms. No file
# came and none went, so PACKAGE_FILES_TODAY stays at 79. The PHP pair does
# not move: php/ is unchanged.
#
# Moved on 2026-10-19 by Plan 35-04 (STR-01, PE-35-4): the pure function
# centroid came into index/fusion.py; it reads the stored int8 vectors of one
# document as signed bytes, sums them, renormalises and quantises through
# embed/model.py to_int8, so the similar documents view gets its query vector
# without a model. No file came and none went, so PACKAGE_FILES_TODAY stays at
# 79. The PHP pair does not move. Recomputed independently with find, sort,
# tr and sha256sum over the CRLF normalised tree: 030cb71f... both ways.
#
# Moved on 2026-10-19 by Plan 35-05 (STR-01, PE-35-4, PE-35-5): one file came,
# api/similar.py, the undeclared content route POST /similar that answers the
# neighbour ids of one document out of its stored vectors, without a model;
# store/vectors.py carries vectors_of, index/search.py carries
# similar_candidates (the permission gate on the source first, then on the
# ranked window), config.py carries SIMILAR_SCAN_CHUNKS and SIMILAR_CEILING
# (54.5, docs/measurements/2026-10-aehnlich-distanzen/ section 10), and main.py
# mounts the router. One file came and none went, so PACKAGE_FILES_TODAY moves
# to 80. The PHP pair does not move. Recomputed independently with find, sort,
# tr and sha256sum over the CRLF normalised tree: ad36dbfb... both ways.
# Plan 35-12 (audit of phase 35, finding L-35-01): worker/embedding.py lets an
# idle pass that finds indexed documents over an empty vector stock under the
# unknown mark start the redelivery, instead of waiting for an embedded count
# that nothing is going to raise. No file came or went, so PACKAGE_FILES_TODAY
# stays at 80. The PHP pair does not move. Recomputed independently with find,
# sort, tr and sha256sum over the CRLF normalised tree: 5a348317... both ways.
#
# Moved on 2026-10-20 by Plan 36-02 (HART-06, D-36-09): main.py lifts the
# client loggers httpx and httpcore to WARNING in the lifespan unless
# FINDLING_LOG_LEVEL is debug, because httpx logs the OCS path with the fileid
# and the userId on INFO (L-35-06). No file came or went, so
# PACKAGE_FILES_TODAY stays at 80. The PHP pair does not move. Recomputed
# independently with find, sort, tr and sha256sum over the CRLF normalised
# tree: 2f73265b... both ways.
#
# Moved again on 2026-10-20 by Plan 36-02 (HART-06, gate A): the full suite
# found the logger names in main.py, and test_gateway_client allows the client
# to be named in nc/client.py only. The two names and the lift moved there as
# CLIENT_LOGGERS and quiet_client_loggers, which the lifespan now calls. No
# file came or went, so PACKAGE_FILES_TODAY stays at 80. The PHP pair does not
# move. Recomputed independently with find, sort, tr and sha256sum over the
# CRLF normalised tree: 92013822... both ways.
#
# Moved on 2026-10-20 by Plan 36-04 (HART-06, D-36-05, D-36-14, M-32-02):
# store/repo.py carries the six methods of the storage sweep (living_storages,
# living_file_ids, mark_vanished, clear_vanished, forget_storage,
# drop_orphan_bookmarks) over the new table vanished_storages of schema.sql,
# nc/client.py carries gone_storages for GET /storages/gone, and nc/files.py
# carries GoneResult and FileList.gone_storages in bands of 256 with the answer
# cut to the ids that were asked. No file came or went, so PACKAGE_FILES_TODAY
# stays at 80. The PHP pair does not move. Recomputed independently with find,
# sort, tr and sha256sum over the CRLF normalised tree: 7de293e1... both ways.
#
# Moved on 2026-10-20 a second time by Plan 36-04 (HART-06, D-36-05, D-36-14,
# M-32-02): worker/reconcile.py carries VANISHED_STORAGE_GRACE_SECONDS, fixed at
# 30 * 86_400 without a FINDLING_* setting, and _sweep_vanished, called in
# run_once behind a full walk of a non empty list without a refused entry: gone
# and deselected storages hand their documents to the queue as delete orders in
# the same round, any other absent storage is stamped and goes after the grace,
# and orphan bookmarks of storages that vanished mid walk are dropped (F4). No
# file came or went, so PACKAGE_FILES_TODAY stays at 80. The PHP pair does not
# move. Recomputed independently with find, sort, tr and sha256sum over the
# CRLF normalised tree: 22846239... both ways.
#
# Moved on 2026-10-20 by Plan 36-05 (HART-06, M-32-02, finding of the live
# proof on 8090): nc/client.py sends the ids of the storage question as
# ids[0], ids[1], ... through gone_storage_params, because the format=json hook
# of nc_py_api rebuilds the query out of a dict and kept only the last of the
# repeated ids[] keys. No file came or went, so PACKAGE_FILES_TODAY stays at 80.
# The PHP pair does not move. Recomputed independently with find, sort, tr and
# sha256sum over the CRLF normalised tree: 2210b1bf... both ways.
#
# Moved on 2026-10-20 by Plan 36-06 (HART-06, D-36-03): extract/errors.py
# carries Reason.BLOCKED_MALICIOUS under skipped and skipped() takes a detail,
# store/repo.py carries the code in its list, and nc/queue.py sends it as
# too_large or corrupt towards generation 2 and towards a companion without a
# signal, inside generation 3. No file came or went, so PACKAGE_FILES_TODAY
# stays at 80. The PHP pair moves in the same commit. Recomputed independently
# with find, sort, tr and sha256sum over the CRLF normalised tree: 3271cb00...
# both ways.
#
# Moved on 2026-10-21 by Plan 36-17 (HART-06, F-36-07-2): extract/image.py
# carries _grey_of, because Pillow 13.0.0 opens grey with associated alpha as
# "La" and has no conversion from "La" to "L"; its first band is the grey the
# engine got under 12.3.0. No file came or went, so PACKAGE_FILES_TODAY stays
# at 80. The PHP pair does not move. Recomputed independently with find, sort,
# tr and sha256sum over the CRLF normalised tree: 2ed84a3c... both ways.
#
# Moved on 2026-10-21 a second time by Plan 36-17 (HART-06, F-36-07-2, the
# recall of python-pillow#10139): extract/image.py no longer adds the grey keys
# with an extra channel to OPEN_INFO, because Pillow 13.0.0 ships them (PR
# #10140); _register_tiff_variants keeps the SampleFormat 0 mirrors only. No
# file came or went, so PACKAGE_FILES_TODAY stays at 80. The PHP pair does not
# move. Recomputed independently with find, sort, tr and sha256sum over the
# CRLF normalised tree: 8367441d... both ways.
#
# Moved on 2026-10-21 by Plan 36-08 (HART-06, D-36-17, F3): config.py carries
# ARCHIVE_MALICIOUS_RATIO (1000, answer O12), and extract/archive.py ends a ZIP
# file with one of three attack signatures as skipped(blocked_malicious):
# zip_ratio over that number, zip_overlap on every level (the refusal and the
# warning of zipfile), zip_traversal on the raw member name; OverLimit carries
# the code. No file came or went, so PACKAGE_FILES_TODAY stays at 80. The PHP
# pair does not move. Recomputed independently with find, sort, tr and
# sha256sum over the CRLF normalised tree: 9b51ba91... both ways.
#
# Moved on 2026-10-21 a second time by Plan 36-08 (HART-06, D-36-17, F3):
# extract/errors.py carries is_entity_bomb, the one place of the
# amplification rule; extract/odf.py and extract/office.py count the central
# directory before any ZipFile (package_entries over ARCHIVE_MAX_ENTRIES) and
# end an XML part that libxml2 or expat refuses as amplification as
# xml_entities. No file came or went, so PACKAGE_FILES_TODAY stays at 80. The
# PHP pair does not move. Recomputed independently with find, sort, tr and
# sha256sum over the CRLF normalised tree: d832586d... both ways.
#
# Moved on 2026-10-21 by Plan 36-09 (HART-06, D-36-02, D-36-17): extract/image.py
# carries IMAGE_BOMB_PIXELS_PER_BYTE (1000, answer O6) and ends a picture that
# Pillow refuses with more pixels than that per byte as image_pixels;
# extract/mail.py carries MAIL_MAX_NESTING (32, answer O6) and ends forwarding
# deeper than that as mail_nesting. No file came or went, so
# PACKAGE_FILES_TODAY stays at 80. The PHP pair does not move. Recomputed
# independently with find, sort, tr and sha256sum over the CRLF normalised
# tree: f22a443b... both ways.
#
# Moved on 2026-10-21 a second time by Plan 36-09 (HART-06, D-36-17,
# F-36-07-1): extract/image.py asks for the frames of a picture by a probe
# (_has_frame) up to the page cap and one beyond, and reads n_frames nowhere.
# No file came or went, so PACKAGE_FILES_TODAY stays at 80. The PHP pair does
# not move. Recomputed independently with find, sort, tr and sha256sum over
# the CRLF normalised tree: 9586dc89... both ways. The second picture open of
# plan 36-09 spells its mode out, so the write ratchet reads it as a read.
#
# Moved on 2026-10-21 a third time by Plan 36-09 (HART-06, D-36-02, D-36-17,
# F-36-07-1): extract/cfb.py carries CompoundCycle (a CorruptCompoundFile) and
# check_cycles (DIFAT chain, directory chain and directory tree before
# olefile); walk_stream follows a chain that runs on past its stream to tell a
# cycle from other damage; extract/legacy_doc.py and extract/legacy_xls.py end
# a cycle as cfb_cycle. No file came or went, so PACKAGE_FILES_TODAY stays at
# 80. The PHP pair does not move. Recomputed independently with find, sort, tr
# and sha256sum over the CRLF normalised tree: 73e0501d... both ways.
#
# Moved on 2026-10-21 by Plan 36-12 (HART-06, launch audit, finding L-36-03):
# worker/reconcile.py names at most SWEEP_LOG_STORAGES (20) storage ids per
# list in the line of the storage sweep and the rest as a count, the counters
# stay exact. No file came or went, so PACKAGE_FILES_TODAY stays at 80. The PHP
# pair does not move in this step. Recomputed independently with find, sort, tr
# and sha256sum over the CRLF normalised tree: 569925a1... both ways.
#
# Moved on 2026-10-28 by Plan 39-01 (DEDUP-02, Weg C, D-37-03): api/status.py
# takes the optional query parameter leaveOut (digits and commas, at most 1000
# ids and 8000 characters, otherwise 422) and answers indexedLeftOut and
# embeddedLeftOut only with it, absent otherwise; store/repo.py counts the
# living indexed documents of named storages and, on a read only connection
# with the vector database attached read only, how many of them carry a
# vector. No file came or went, so PACKAGE_FILES_TODAY stays at 80. The PHP
# pair moves in the same commit. Recomputed independently with find, sort, tr
# and sha256sum over the CRLF normalised tree: 5f4d6d18... both ways.
#
# Moved on 2026-10-28 by Plan 39-03 (DOCS-02, IN-01 IN-02 IN-03 IN-04 IN-05 of
# the phase 36 review): extract/archive.py raises zip_traversal through the
# constant _ZIP_TRAVERSAL and carries too_many_entries, the one entry count
# helper that extract/odf.py and extract/office.py now import instead of a copy
# each; store/repo.py drop_orphan_bookmarks also drops the vanished_storages
# stamps of storages neither listed nor living; extract/image.py and
# extract/sandbox.py gain a comment each on the Pillow header re-read and the
# one thread invariant it rests on. No file came or went, so
# PACKAGE_FILES_TODAY stays at 80. The PHP pair does not move. Recomputed
# independently with find, sort, tr and sha256sum over the CRLF normalised
# tree: 9c6fb4a1... both ways.
#
# Moved on 2026-10-28 by Plan 40-01 (audit fix F-40-01): api/status.py takes
# canonical numbers only in leaveOut, so a leading zero is a 422 like every
# other malformed list (the rule of L-36-02). No file came or went, so
# PACKAGE_FILES_TODAY stays at 80. The PHP pair does not move. Recomputed
# independently with find, sort, tr and sha256sum over the CRLF normalised
# tree: 3c7df60a... both ways.
#
# Moved on 2026-10-29 by Plan 40-06 (issue #36 A, B, C, D): nc/client.py
# raises GatewayRefused with the status for an answer about one file and keeps
# 502, 503 and 504 an outage; worker/poller.py judges a refusal
# failed(gateway_error) at both fetch sites, turns the same status for
# min(5, claimed) files into an outage (E-40-06-02), logs the http status of an
# outage, rolls the writer back in _abort and keeps the first moment of a
# streak of outages; index/writer.py gains rollback(); api/status.py carries
# gatewayUnavailableSince. No file came or went, so PACKAGE_FILES_TODAY stays at
# 80. The PHP pair does not move. Recomputed independently with find, sort, tr
# and sha256sum over the CRLF normalised tree: b05eb576... both ways.
#
# Moved on 2026-10-29 by Plan 40-06 (issue #19, candidate F): api/resources.py
# measures the fill level in a background refresh outside the lock and
# api/status.py carries languagesFilledAsOf. No file came or went, so
# PACKAGE_FILES_TODAY stays at 80. The PHP pair does not move. Recomputed
# independently with find, sort, tr and sha256sum over the CRLF normalised
# tree: 3c6f35e6... both ways.
#
# Moved on 2026-10-29 by Plan 40-06 (verification W-1, owner decision
# 29.10.): worker/poller.py raises _RefusalsPiledUp at the threshold of
# E-40-06-02 and keeps the refused rows of such a pass out of the unlock, so
# their delivery counts and the give-up rule ends them; index/writer.py names
# the rollback of an aborted pass in the docstring of flush(). No file came or
# went, so PACKAGE_FILES_TODAY stays at 80. The PHP pair does not move.
# Recomputed independently with find, sort, tr and sha256sum over the CRLF
# normalised tree: c5da3ea5... both ways.
#
# Moved on 2026-11-04 by Plan 41-01 (nachaudit F-40N-01, F-40N-03, F-40N-04):
# worker/poller.py counts a refusal over storages and escalates only when the
# same status comes from at least GATEWAY_OUTAGE_MIN_STORAGES (2) of them
# (E-40-07-01), nc/client.py takes 408 and 429 as an outage and
# api/resources.py lets a refresh that could not start be started again. No
# file came or went, so PACKAGE_FILES_TODAY stays at 80. The PHP pair does not
# move. Recomputed independently with find, sort, tr and sha256sum over the
# CRLF normalised tree: a4a0cf66... both ways.
#
# Moved on 2026-11-04 a second time by Plan 41-01 (nachaudit F-40N-02):
# store/repo.py starts attempts at 1 when a streak of gateway_error begins and
# answers gateway_retry_candidates once per page, worker/reconcile.py hands a
# short streak on an unmoved etag over again (GATEWAY_ERROR_RETRIES, 3), and
# worker/poller.py marks every charged row failed(gateway_error) in the state
# database before the unlock (E-40-07-04). No file came or went, so
# PACKAGE_FILES_TODAY stays at 80. The PHP pair moves in the same step.
# Recomputed independently with find, sort, tr and sha256sum over the CRLF
# normalised tree: b8769239... both ways.
#
# Moved on 2026-11-04 by Plan 41-02 (issue #25): api/status.py counts the vectors
# of left out storages above a hundred thousand documents in the background.
# No file came or went, so PACKAGE_FILES_TODAY stays at 80. The PHP pair does not
# move. Recomputed independently with find, sort, tr and sha256sum over the CRLF
# normalised tree: 906e72a0... both ways.
#
# Moved on 2026-11-04 by Plan 41-03 (issue #37): worker/pause.py is new and holds
# every writer for a backup, worker/poller.py, worker/embedding.py,
# worker/reconcile.py and worker/watch.py carry a backup hold. One file came, so
# PACKAGE_FILES_TODAY moves to 81. The PHP pair does not move. Recomputed
# independently with find, sort, tr and sha256sum over the CRLF normalised tree:
# 9465a3ab... both ways.
#
# Moved on 2026-11-04 by Plan 41-04 (issue #37): nc/queue.py reads the pause wish,
# main.py holds every writer until it is read and stops a rebuild between bands,
# api/status.py names the pause, worker/probe_run.py and api/probe.py refuse a
# check in it, probe.py names that refusal and worker/pause.py publishes its state
# for the status route. No file came or went, so PACKAGE_FILES_TODAY stays at 81.
# The PHP pair does not move. Recomputed independently with find, sort, sed and
# sha256sum over the CRLF normalised tree: 24580a26... both ways.
#
# Moved on 2026-11-04 by the fix of F-41A-01 (audit 41-09): worker/watch.py
# writes the shutdown mark in a backup pause only when a pass mark is set. No file
# came or went, so PACKAGE_FILES_TODAY stays at 81. The PHP pair does not move.
# Recomputed independently with find, sort, sed and sha256sum over the CRLF
# normalised tree: 75e34151... both ways.
#
# Moved on 2026-11-04 by the fix of F-41A-02 (audit 41-09): worker/reconcile.py
# raises in_flight in the same step as the hold check and asks the hold again
# after the catch-up mark was read. No file came or went, so PACKAGE_FILES_TODAY
# stays at 81. The PHP pair does not move. Recomputed independently with find,
# sort, sed and sha256sum over the CRLF normalised tree: 3d8f694b... both ways.
#
# Moved on 2026-11-04 by the fix of F-41A-03 (audit 41-09): worker/pause.py
# spaces unreadable reads of the wish on a ladder up to 300 s and says so in one
# warning after three of them. No file came or went, so PACKAGE_FILES_TODAY stays
# at 81. The PHP pair does not move. Recomputed independently with find, sort, sed
# and sha256sum over the CRLF normalised tree: a8864566... both ways.
#
# Moved on 2026-11-04 by the fix of F-41A-04 (audit 41-09): worker/probe_run.py
# holds the fp32 sweep in a backup pause and says when it sweeps, worker/pause.py
# waits for a running fp32 fetch, main.py hands both questions to it. No file came
# or went, so PACKAGE_FILES_TODAY stays at 81. The PHP pair does not move.
# Recomputed independently with find, sort, sed and sha256sum over the CRLF
# normalised tree: 98687977... both ways.
#
# Moved on 2026-11-04 by the fix of issue #44, part one: index/analyzer.py
# joins surrogate pairs and replaces a lone half with U+FFFD in normalize, and the
# docstring of index/writer.py says why path and extension cannot carry one. No
# file came or went, so PACKAGE_FILES_TODAY stays at 81. The PHP pair does not
# move. Recomputed independently with find, sort, sed and sha256sum over the CRLF
# normalised tree: 26537789... both ways.
#
# Moved on 2026-11-04 by the fix of issue #44, part two: index/writer.py builds
# the document before it queues the deletion and raises UnwritableRecord for a
# record the binding refuses, worker/poller.py fails that one file as
# failed(corrupt) on the content, the OCR and the rename route. No file came or
# went, so PACKAGE_FILES_TODAY stays at 81. The PHP pair does not move.
# Recomputed independently with find, sort, sed and sha256sum over the CRLF
# normalised tree: f6716e41... both ways.
#
# Moved on 2026-11-07 by Plan 43-02 (storage sweep decoupled from the quiet
# gate): worker/reconcile.py gives the sweep its own cadence under the meta key
# storage_sweep_at, runs it in front of the walk and behind a busy queue, ends it
# for a backup pause and leaves storage ids below one alone; store/repo.py names
# the key as SWEEP_MARK. No file came or went, so PACKAGE_FILES_TODAY stays at
# 81. The PHP pair does not move. Recomputed independently with find, sort, tr
# and sha256sum over the CRLF normalised tree: c9147c42... both ways, and the
# same pipeline over HEAD before the step gave f6716e41... (positive control).
#
# Moved on 2026-11-07 by Plan 43-16 (document key column and backfill): the new
# worker/doc_keys.py fills files.doc_key for old rows band by band through
# GET /reconcile/doc-keys, with a verify pass, a 404 cooldown and a resumable
# cursor under doc_key_backfill_after; store/repo.py adds the column on open
# and keeps a key under COALESCE, nc/queue.py, nc/files.py and nc/client.py
# carry docKey and the new route, worker/poller.py writes it with every verdict
# and acl job, main.py starts and stops the task. One file came, so
# PACKAGE_FILES_TODAY moves to 82. The PHP pair does not move. Recomputed
# independently with find, sort, tr and sha256sum over the CRLF normalised
# tree: 91a917c4... both ways, and the same pipeline over HEAD before the step
# gave c9147c42... (positive control).
#
# Moved on 2026-11-07 by Plan 43-03 (per document coverage counts):
# store/repo.py gains coverage_counts and CoverageCounts, one read only pass
# that counts every document of the mounted storages once, keyed by
# (group, doc_key) inside a share group and by row outside, with the parts per
# group and per storage, and Store.counts() leaves tombstones out. No file came
# or went, so PACKAGE_FILES_TODAY stays at 82. The PHP pair does not move.
# Recomputed independently with find, sort, tr and sha256sum over the CRLF
# normalised tree: cdd2a8e2... both ways, and the same pipeline over HEAD
# before the step gave 91a917c4... (positive control).
#
# Moved on 2026-11-07 by Plan 43-04 (coverage route): the new api/coverage.py
# answers POST /coverage with the per document coverage of a mount list and its
# share groups, bounded by pydantic before any database, in the request up to
# a ceiling and above it in a background thread with a single flight and a
# cache of four keys; store/repo.py adds living_rows_in_storages for the
# ceiling and main.py mounts the router. One file came, so PACKAGE_FILES_TODAY
# moves to 83. The PHP pair does not move. Recomputed independently with find,
# sort, tr and sha256sum over the CRLF normalised tree: d7627c12... both ways,
# and the same pipeline over HEAD before the step gave cdd2a8e2... (positive
# control).
#
# Moved on 2026-11-07 by Plan 43-16 (fix after the 43-07 push checkpoint):
# worker/doc_keys.py reads a stored rest of the verify pass as nothing on the
# first round of a new process, so a rollback to 1.6.2 with a rename and the
# way up again gets the stale key corrected at once instead of after a day.
# No file came or went, so PACKAGE_FILES_TODAY stays at 83. The PHP pair does
# not move. Recomputed independently with find, sort, tr and sha256sum over the
# CRLF normalised tree: 1c5a8954... both ways, and the same pipeline over HEAD
# before the step gave d7627c12... (positive control).
#
# Moved on 2026-11-07 by Plan 43-18 (a gateway 422 is an unreadable file):
# nc/client.py names GATEWAY_UNREADABLE_STATUS, worker/poller.py judges a 422
# skipped(unreadable) and never counts it towards an outage, store/repo.py
# leaves unreadable out of judged and treats failed(gateway_error) and
# skipped(unreadable) as one streak of refusals, extract/errors.py gains a
# comment. No file came or went, so PACKAGE_FILES_TODAY stays at 83. The PHP
# pair moves on its own (see there). Recomputed independently with find, sort,
# tr and sha256sum over the CRLF normalised tree: 2908e94b... both ways, and the
# same pipeline over HEAD before the step gave 1c5a8954... (positive control).
#
# Moved on 2026-11-08 by Plan 43-20 (one new streak for the refusals of 1.6.2):
# store/repo.py gains REFUSAL_RENEW_MARK and Store.renew_refusal_streaks,
# worker/poller.py and worker/reconcile.py call it in their _open_state. No file
# came or went, so PACKAGE_FILES_TODAY stays at 83. The PHP pair does not move.
# Recomputed independently with find, sort, tr and sha256sum over the CRLF
# normalised tree: 3d704f65... both ways, and the same pipeline over HEAD before
# the step gave 2908e94b... (positive control).
#
# Moved on 2026-11-08 by Plan 43-09 (audit finding F-43A-01): api/coverage.py
# lowers COVERAGE_SYNC_CEILING to 25,000, so the in-request count of
# POST /coverage stays under the 2 second admin timeout of the companion on an
# ARM box five times slower than the development machine. No file came or went,
# so PACKAGE_FILES_TODAY stays at 83. The PHP pair does not move. Recomputed
# independently with find, sort, tr and sha256sum over the CRLF normalised
# tree: 75212e53... both ways, and the same pipeline over the tree of
# d9f8a65d before the fix gave 3d704f65... (positive control).
#
# Moved on 2026-11-10 by Plan 43-24 (doc key generation 2 with a gate and a
# format mark): worker/doc_keys.py raises DOC_KEY_GENERATION to 2, so the keys
# of 1.6.3-rc.1 are forgotten once and built again, treats a backfill answer of
# another format like a missing route and offers stored_generation; nc/files.py
# reads format from the answer of the document key route, nc/queue.py takes the
# key of a job only next to docKeyFormat 2, and api/coverage.py requires
# docKeyFormat 2 in the body, names it in the answer and counts nothing while
# the meta value does not carry generation 2. No file came or went, so
# PACKAGE_FILES_TODAY stays at 83. The PHP pair does not move. Recomputed
# independently with find, sort, tr and sha256sum over the CRLF normalised
# tree: 5b1ace06... both ways, and the same pipeline over git archive HEAD
# before the step gave 75212e53... (positive control).
#
# Moved on 2026-11-11 by the banded reset of the document keys (phase 43,
# hardening before the first push): store/repo.py forgets the keys in bands of
# 100,000 rows, each band its own transaction, instead of one UPDATE over the
# whole table. Measured on 491,000 keyed rows: a second writer waited up to
# 8.8 s before and 2.4 s at most after. No file came or went, so
# PACKAGE_FILES_TODAY stays at 83. The PHP pair does not move. Recomputed
# independently with find, sort, tr and sha256sum over the CRLF normalised
# tree: 71385c59... both ways, and the same pipeline over git archive HEAD
# before the step gave 5b1ace06... (positive control).
#
# Moved on 2026-11-11 by Plan 43-26, the fix after the first coverage run
# (42991291089): worker/doc_keys.py waits DOC_KEY_NO_STATE_SECONDS and not a
# whole tick after a round that found no state.db, so a fresh database carries
# the key generation within seconds of its birth and the coverage route does
# not answer "counting" for five minutes. No file came or went, so
# PACKAGE_FILES_TODAY stays at 83. The PHP pair does not move. Recomputed
# independently with find, sort, tr and sha256sum over the CRLF normalised
# tree: 6ef6beba... both ways, and the same pipeline over git archive HEAD
# before the step gave 71385c59... (positive control).
#
# Moved on 2026-11-11 by the fix of audit finding F-43B-02 (plan 43-27):
# worker/reconcile.py asks for the arming again behind the look at the
# catch-up mark, next to the backup hold, so a disable that lands in that look
# starts no round. No file came or went, so PACKAGE_FILES_TODAY stays at 83.
# The PHP pair does not move. Recomputed independently with find, sort, tr and
# sha256sum over the CRLF normalised tree: 872596c6... both ways, and the same
# pipeline over git archive HEAD before the step gave 6ef6beba... (positive
# control).
#
# Moved on 2026-11-11 by the fix of audit finding F-43B-03 (plan 43-27):
# store/repo.py takes vectors_expected into coverage_counts and api/coverage.py
# hands it the switch embed_enabled, so a count on an instance that runs
# without embeddings writes no warning for the vector stock it never builds.
# No file came or went, so PACKAGE_FILES_TODAY stays at 83. The PHP pair does
# not move with this step. Recomputed independently with find, sort, tr and
# sha256sum over the CRLF normalised tree: 76a4f649... both ways, and the same
# pipeline over git archive HEAD before the step gave 872596c6... (positive
# control).
#
# Moved on 2026-11-22 by plan 45-18, task 1 (issue #59): extract/errors.py
# and store/repo.py know failed(policy_blocked), nc/queue.py speaks the
# verdict generation 4 with an empty skipped table for it (W3) and sends
# policy_blocked as gateway_error to a companion of 3 or less, and
# worker/poller.py starts the catch-up of 1.5 from generation 3 on instead of
# only on the generation of this code. No file came or went, so
# PACKAGE_FILES_TODAY stays at 83. The PHP pair moves as well, see above.
# Recomputed independently with find, sort, sed and sha256sum over the CRLF
# normalised tree: 7249fe45... both ways, and the recipe and the same
# pipeline over git archive of 006c2983 before the step gave 76a4f649...
# (positive control).
#
# Moved on 2026-11-22 by plan 45-18, task 2 (issue #59): nc/client.py tells
# a 403 with X-Findling-Refusal: policy apart as GatewayPolicyRefused,
# worker/poller.py judges it failed(policy_blocked) and never counts it towards
# an outage, store/repo.py takes policy_blocked into the streak of refusals and
# renews the spent streaks of 1.6 once under the mark refusal_streaks_1_7_0,
# and worker/reconcile.py says so in its comments. No file came or went, so
# PACKAGE_FILES_TODAY stays at 83; the PHP pair does not move with this step.
# Recomputed independently with find, sort, sed and sha256sum over the CRLF
# normalised tree: 9fa6c443... both ways, and the recipe and the same pipeline
# over git archive of 7198db12 before the step gave 7249fe45... (positive
# control).
#
# Moved on 2026-11-23 by plan 45-24, task 1 (issue #25): worker/reconcile.py
# lets a due walk run once the quiet mark has held it twice its minimum
# interval (BACKSTOP_FACTOR), never beside a crawl, store/repo.py names the
# meta key reconcile_quiet_held_since (QUIET_HELD_MARK) that keeps the moment
# of the wait, and worker/catchup.py says so in its docstring. No file came or
# went, so PACKAGE_FILES_TODAY stays at 83; the PHP pair does not move with
# this step. Recomputed independently with find, sort, sed and sha256sum over
# the CRLF normalised tree: 6de76760... both ways, and the recipe and the same
# pipeline over git archive of 3d18b701 before the step gave 9fa6c443...
# (positive control).
#
# Moved on 2026-11-23 by plan 45-24, task 2 (issue #25): api/status.py
# sends reconcileHeldSince, the moment the quiet mark began to hold the
# reconcile, from one interval on and null while the reconcile is off. No
# file came or went, so PACKAGE_FILES_TODAY stays at 83; the PHP pair moves as
# well, see above. Recomputed independently with find, sort, sed and sha256sum
# over the CRLF normalised tree: d45bc1d3... both ways, and the recipe and
# the same pipeline over git archive of 0fc40005 before the step gave
# 6de76760... (positive control).
#
# Moved on 2026-11-23 by plan 45-20 (checkpoint MEDIUM, owner f1): the
# renewal of the refusal streaks under refusal_streaks_1_7_0 waits for a
# companion of generation 4 (store/repo.py RENEW_1_7_0_MIN_GENERATION,
# worker/poller.py asks it in the first pass that reads 4), and
# worker/reconcile.py says so in its comments. No file came or went, so
# PACKAGE_FILES_TODAY stays at 83; the PHP pair does not move with this step.
# Recomputed independently with find, sort, sed and sha256sum over the CRLF
# normalised tree: efc966a5... both ways, and the recipe and the same
# pipeline over git archive of 42ed3b23 before the step gave d45bc1d3...
# (positive control).
#
# Moved on 2026-11-24 by plan 45-21 (R-45-21-14, LOW): nc/queue.py reads the
# verdict generation of a companion as the highest known value of the two
# fields verdicts and verdictsMax (announced_generation), so a 1.7 companion
# keeps verdicts at 3 for a 1.6.x container. No file came or went, so
# PACKAGE_FILES_TODAY stays at 83. Recomputed independently with find, sort,
# sed and sha256sum over the CRLF normalised tree: 14c4ae4f... both ways, and
# the recipe and the same pipeline over git archive of aceed6ca before the
# step gave efc966a5... (positive control).
#
# Moved on 2026-11-24 by plan 45-21 (R-45-21-04, LOW): in worker/poller.py the
# comment of the re-check stands in front of the re-check again and the
# renewal of 1.7.0 has its own; comments only. No file came or went, so
# PACKAGE_FILES_TODAY stays at 83. Recomputed independently with find, sort,
# sed and sha256sum over the CRLF normalised tree: 8c87b872... both ways, and
# the recipe and the same pipeline over git archive of 7fe3f91c before the
# step gave 14c4ae4f... (positive control).
#
# Moved on 2026-11-25 by plan 45-27, task 3 (issue #25): worker/poller.py ends a
# circling file after three demanded handovers of the same bytes to the OCR
# track (OCR_HANDOVER_LIMIT, failed(repeatedly_stuck), one warning with file id
# and count only) and splits the pass line into final skips and handovers
# (handed_ocr, handed_embed), prefix and line end byte identical. No file came
# or went, so PACKAGE_FILES_TODAY stays at 83. Recomputed independently with
# find, sort, sed and sha256sum over the CRLF normalised tree: 961cd6ae... both
# ways, and the recipe and the same pipeline over git archive of b5665f27, the
# last commit before this change, gave 8c87b872... with 83 files
# (positive control).
#
# Moved on 2026-11-25 by plan 45-27, task 4 (issue #25): store/repo.py takes
# failed/repeatedly_stuck out of _COVERAGE_JUDGED, because since the backstop
# of 1.7.0 the container writes that pair itself while the PHP side counts the
# same document over PHP_ONLY_NOT_READABLE, and counted in judged too it would
# stand twice in the denominator (precedent D-43-16, unreadable);
# worker/reconcile.py says at GIVEN_UP_REASON that such a row now also carries
# a verdict in this container and rests over the etag comparison, a comment
# only. No file came or went, so PACKAGE_FILES_TODAY stays at 83. Recomputed
# independently with find, sort, sed and sha256sum over the CRLF normalised
# tree: d031ba6c... both ways, and the recipe and the same pipeline over git
# archive of 2a7befdc, the last commit before this change, gave 961cd6ae...
# with 83 files (positive control).
#
# Moved on 2026-11-27 by plan 46-07 (issue #63, owner: in 1.7.1): api/snippets.py sends no excerpt
# whose text is empty or blank (wire_snippets). No file came or went, so PACKAGE_FILES_TODAY stays
# at 83. The recipe gave 5495490c; the recipe over git archive of f141c23a, the last commit before
# this change, gave d031ba6c with 83 files (positive control).
#
# Moved on 2026-12-02 by plan 47-11 (issue #64, the 1.7.2 hotfix after the cut back to the core):
# nc/files.py, store/repo.py, store/schema.sql and worker/reconcile.py keep the reconcile
# bookmark per mount, filter the delete candidates by root, check them against Nextcloud on a
# shared storage and offer stuck files once more. No file came or went, so PACKAGE_FILES_TODAY
# stays at 83. The recipe over the working tree and over git archive of ca8b4806 gave 41604aec;
# the independent pipeline of find, sort, sed (CRLF to LF) and sha256sum over the same archive
# gave 41604aec as well; the recipe and the pipeline over git archive of v1.7.1 gave 5495490c
# with 83 files (positive control). The PHP pair does not move: every *.php file under php/ is
# byte identical to v1.7.1 again after the cut back, and both ways gave bdef3ea9 with 148 files.
#
# Moved on 2026-12-09 by the fix for PDFs with an owner password only: extract/pdf.py asks pdfium
# with the empty password when pypdf calls a file encrypted, indexes it when it opens and keeps
# skipped(encrypted) when it does not. No file came or went, so PACKAGE_FILES_TODAY stays at 83.
# The recipe over the working tree gave 9af19b73, and the independent pipeline of find, sort,
# sed (CRLF to LF) and sha256sum over the same tree gave 9af19b73 as well; the recipe over
# e393e565, the last commit before this change, gave 41604aec with 83 files (positive control).
#
# Moved on 2026-11-15 by issue #53, the Chinese chain and body_zh: config.py
# raises SCHEMA_VERSION to 4 and adds zh to SUPPORTED_LANGUAGES,
# STEMMERLESS_LANGUAGES and the new SCANNERLESS_LANGUAGES, main.py counts a
# scannerless code as uncovered, index/analyzer.py brings chinese_analyzer,
# index/schema.py and index/open.py the field and its registration,
# store/repo.py and api/resources.py the steps and the generation of schema 4,
# query/rewrite.py the weight of zh and index/rebuild.py the measured growth
# beside GROWTH_PER_LANGUAGE. No file came or went, so PACKAGE_FILES_TODAY
# stays at 83. The PHP pair does not move. Recomputed independently with find,
# sort, sed and sha256sum over the CRLF normalised tree: 3ee096af... both ways,
# and the same pipeline over git archive HEAD before the step gave 9af19b73...
# (positive control).
#
# Moved on 2026-11-15 by the variants of 臺 and 台 (issue #53): query/rewrite.py
# adds HAN_VARIANTS and han_variants to the token rewrite of the umlaut, and
# index/analyzer.py names it in the docstring of chinese_analyzer. No file came
# or went, so PACKAGE_FILES_TODAY stays at 83. The PHP pair does not move.
# Recomputed independently with find, sort, sed and sha256sum over the CRLF
# normalised tree: cdc730bb... both ways, and the same pipeline over the tree
# of the step before gave 3ee096af... (positive control).
#
# Moved on 2026-11-22 by the weight of zh (issue #53, the owner's answer in pull
# request #60): query/rewrite.py lowers BODY_BOOST zh from 0.6 to 0.3 and says
# why beside it. No file came or went, so PACKAGE_FILES_TODAY stays at 83. The
# PHP pair does not move. Recomputed independently with find, sort, sed and
# sha256sum over the CRLF normalised tree: e6ee5d15... both ways, and the same
# pipeline over git archive HEAD before the step gave cdc730bb... (positive
# control).
#
# Moved on 2026-11-23 by the repair of the Han variants (issue #53):
# query/rewrite.py parses a line once more without them when the variants are
# what makes the parser answer every document. No file came or went, so
# PACKAGE_FILES_TODAY stays at 83. The PHP pair does not move. Recomputed
# independently with find, sort, sed and sha256sum over the CRLF normalised
# tree: 1701747e... both ways, and the same pipeline over git archive HEAD
# before the step gave e6ee5d15... (positive control).
#
# Moved on 2026-12-14 by the nc-py-api step from 0.30.3 to 0.31.0 (pull request
# #78): nc/client.py lifts NC_PY_API_VERIFIED_VERSION after the source
# comparison described beside it. No file came or went, so PACKAGE_FILES_TODAY
# stays at 83. The PHP pair does not move. Recomputed independently with find,
# sort, sed and sha256sum over the CRLF normalised tree: be958450... both ways,
# and the same pipeline over git archive origin/main gave 1701747e... (positive
# control).
#
# Moved on 2026-11-15 by the Tesseract model chi_tra (issue #53): config.py
# adds chi_tra to OCR_LANGUAGE_ALLOWLIST, now eleven entries, the default stays
# at three. No file came or went, so PACKAGE_FILES_TODAY stays at 83. The PHP
# pair does not move. Recomputed independently with find, sort, sed and
# sha256sum over the CRLF normalised tree: d3aed153... both ways, and the same
# pipeline over git archive HEAD before the step gave be958450... (positive
# control).
#
# Moved on 2026-11-15 by zh reading its scans through chi_tra (issue #53):
# config.py maps zh to chi_tra in TESSERACT_NAME and retires
# SCANNERLESS_LANGUAGES, main.py asks TESSERACT_NAME alone again. No file came
# or went, so PACKAGE_FILES_TODAY stays at 83. The PHP pair does not move.
# Recomputed independently with find, sort, sed and sha256sum over the CRLF
# normalised tree: c027d6bb... both ways, and the same pipeline over git
# archive HEAD before the step gave d3aed153... (positive control).
PACKAGE_FILES_TODAY = 83
PACKAGE_TREE_HASH_TODAY = "c027d6bbf57124fc31d0e3b7231b8eb7747fc1f181b19d8e2629aa6c54263c45"

# The raw reading of the run, so that the constant above cannot drift away from
# the file it was read out of.
BAUMHASH_RAW = REPO_ROOT / "docs" / "measurements" / "2026-09-vergleichsmessung-m7g" / "rohdaten" / "40b-baumhash.txt"

# Assembled from code points so that this file does not carry the characters it
# forbids and fail on itself. Same construction as in test_ops_scripts.py.
DASHES = (chr(0x2014), chr(0x2013))

# Every diagnosis of the recipe names the tool first. The prefix is asserted and
# not decoration: CPython answers a missing script file with exit code 2 as well,
# so without it the two refusal assertions below would have been satisfied by the
# absence of the very script they are about.
DIAGNOSIS_PREFIX = "40b-baumhash:"


def constant_of_the_ops_gate(name: str) -> tuple[str, ...]:
    """One named tuple constant, read out of the syntax tree of test_ops_scripts.py.

    Read rather than imported, because tests/ is not a package: an import would
    work under pytest and not under pyright. Read rather than copied, because two
    definitions of the same list are two definitions that drift apart, and the
    whole point of taking it from there is that both gates forbid the same shapes.
    """
    tree = ast.parse(OPS_GATE.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == name for target in node.targets
        ):
            return tuple(ast.literal_eval(node.value))
    message = f"{name} is not defined in {OPS_GATE.name}"
    raise AssertionError(message)


# The shapes that tie a tool to one machine, from the gate that first wrote them
# down. Not a second copy: one definition, two gates.
MACHINE_SHAPES = constant_of_the_ops_gate("MACHINE_SHAPES")


def imported_packages(text: str) -> set[str]:
    """The top level package of every import in the file.

    Read out of the syntax tree rather than out of the lines, for the reason the
    same reader in test_ops_scripts.py gives: an import inside a function is
    still an import, and a text search for "import " finds the word in every
    second docstring of this repository.
    """
    packages: set[str] = set()
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Import):
            packages.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            packages.add(node.module.split(".")[0])
    return packages


def run_the_recipe(root: Path, pattern: str) -> subprocess.CompletedProcess[str]:
    """The recipe as a subprocess, in the shape the box runs it.

    Not imported: the file name begins with a digit and is therefore not a valid
    module name. Running it as a program is also the more honest test, because
    the exit code is half of what this script promises.
    """
    return subprocess.run(  # noqa: S603 - an argument list, never a shell
        [sys.executable, str(TREE_HASH), str(root), pattern],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )


def reading(answer: subprocess.CompletedProcess[str]) -> tuple[int, str]:
    """The two lines the recipe prints, and the promise that there is no third."""
    assert answer.returncode == 0, answer.stderr
    lines = answer.stdout.splitlines()
    assert len(lines) == 2, lines
    assert lines[0].startswith("dateien: "), lines[0]
    assert lines[1].startswith("baumhash: "), lines[1]
    return int(lines[0].removeprefix("dateien: ")), lines[1].removeprefix("baumhash: ")


def stage_a_tree(root: Path, line_ending: bytes) -> None:
    """Three python files over two levels, written with the ending that is asked for."""
    (root / "paket").mkdir(parents=True)
    first = line_ending.join([b"# the head of the file", b"value = 1", b""])
    second = line_ending.join([b"value = 2", b""])
    (root / "eins.py").write_bytes(first)
    (root / "paket" / "zwei.py").write_bytes(first)
    (root / "paket" / "drei.py").write_bytes(second)


def test_the_recipe_ignores_the_line_ending_of_every_file(tmp_path: Path) -> None:
    """The whole reason the recipe normalises: the tree comes from Windows.

    The working tree of this project is checked out with core.autocrlf enabled,
    so the same commit carries CRLF here and LF in the image. Without the
    normalisation the proof of equal state would report two different hashes for
    one state, which is worse than no proof at all.
    """
    crlf = tmp_path / "crlf"
    lf = tmp_path / "lf"
    stage_a_tree(crlf, b"\r\n")
    stage_a_tree(lf, b"\n")

    crlf_count, crlf_hash = reading(run_the_recipe(crlf, "**/*.py"))
    lf_count, lf_hash = reading(run_the_recipe(lf, "**/*.py"))

    assert crlf_count == lf_count == 3
    assert crlf_hash == lf_hash


def test_the_recipe_notices_a_single_changed_byte(tmp_path: Path) -> None:
    """A proof that survives an edited file proves nothing."""
    before = tmp_path / "before"
    after = tmp_path / "after"
    stage_a_tree(before, b"\n")
    stage_a_tree(after, b"\n")
    (after / "paket" / "drei.py").write_bytes(b"value = 3\n")

    _, before_hash = reading(run_the_recipe(before, "**/*.py"))
    _, after_hash = reading(run_the_recipe(after, "**/*.py"))

    assert before_hash != after_hash


def test_the_recipe_notices_a_renamed_file(tmp_path: Path) -> None:
    """The relative path goes into the digest, so a move is a change.

    A recipe over contents alone would call a package with two swapped module
    names the same state, and that is exactly the sort of difference that makes
    an import fail in the image and not in the tree.
    """
    before = tmp_path / "before"
    after = tmp_path / "after"
    stage_a_tree(before, b"\n")
    stage_a_tree(after, b"\n")
    (after / "paket" / "drei.py").rename(after / "paket" / "vier.py")

    before_count, before_hash = reading(run_the_recipe(before, "**/*.py"))
    after_count, after_hash = reading(run_the_recipe(after, "**/*.py"))

    assert before_count == after_count == 3
    assert before_hash != after_hash


def test_the_recipe_reproduces_the_tree_hash_of_the_python_package() -> None:
    """The figure the report quotes, measured against the tree it came from.

    This is the assertion that makes the recipe unchangeable: an improvement to
    it would yield another hash and take the comparability against 278fab52 of
    the follow up measurement with it. Two figures since 2026-09-11, split for
    the same reason the PHP pair below was: the recipe is held against the tree
    as it stands today, and the figure of the run is held against the raw file
    it was read out of.
    """
    count, hexdigest = reading(run_the_recipe(REPO_ROOT / "backend" / "src" / "findling", "**/*.py"))
    assert count == PACKAGE_FILES_TODAY
    assert hexdigest == PACKAGE_TREE_HASH_TODAY

    raw = BAUMHASH_RAW.read_text(encoding="utf-8")
    assert f"baumhash: {PACKAGE_TREE_HASH}" in raw
    assert f"dateien: {PACKAGE_FILES}" in raw
    assert PACKAGE_TREE_HASH != PACKAGE_TREE_HASH_TODAY, (
        "the two figures are the same again, so the second one has lost its reason to exist"
    )


def test_the_recipe_reproduces_the_tree_hash_of_the_php_half() -> None:
    """The other half of the state, and it is measured with the same recipe.

    Two figures since 10.09.2026, and the reason they are two is written at
    their definition. The recipe is held against the tree as it stands today,
    because a recipe held against a tree that no longer exists is held against
    nothing. The figure of the run is held against the raw data it was read
    out of, because a reported measurement figure is not rewritten when the
    code moves on: plan 11-13 built the sentence of DI-07-03 into the PHP half,
    which changed the bytes of eight of these 58 files and the count of none,
    and plan 11-11 then added two files that did not exist at all.
    """
    count, hexdigest = reading(run_the_recipe(REPO_ROOT / "php", "**/*.php"))
    assert count == PHP_FILES_TODAY
    assert hexdigest == PHP_TREE_HASH_TODAY

    # And both figures of the run against the file they were read out of, so
    # that the constants and the report cannot part company unnoticed.
    raw = BAUMHASH_RAW.read_text(encoding="utf-8")
    assert f"baumhash: {PHP_TREE_HASH}" in raw
    assert f"dateien: {PHP_FILES}" in raw
    assert PHP_TREE_HASH != PHP_TREE_HASH_TODAY, (
        "the two figures are the same again, so the second one has lost its reason to exist"
    )


def test_the_recipe_sorts_by_the_posix_path_and_not_by_the_path_object(tmp_path: Path) -> None:
    """The same content must hash the same on Windows and on the box.

    Two Path objects compare in a platform dependent form: the Windows flavour
    folds case, the posix one does not. So a root that holds both an upper case
    directory and a lower case file beside it is ordered differently on the two
    machines, and the recipe hashes the order it walks. That is not a detail. The
    tree hash is the only proof that the image and the working tree are the same
    state, and it was measured on 2026-09-09 that php came out as 26b55908... on
    Windows and 4a4c6f62... on the box while all 58 files were byte identical.
    CI on ubuntu had been red on exactly this since the recipe was added.

    Staged here with the two names that caused it, Unit/ and bootstrap, and the
    expectation is computed with the posix ordering the docstring of the recipe
    specifies, so this test fails on either platform if the sort key goes back.
    """
    root = tmp_path / "halb"
    (root / "tests" / "Unit").mkdir(parents=True)
    members = {
        "tests/Unit/AlphaTest.php": b"<?php // eins\n",
        "tests/bootstrap.php": b"<?php // zwei\n",
        "lib/Service/Beta.php": b"<?php // drei\n",
    }
    for relative, content in members.items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)

    expected = hashlib.sha256()
    # Sorted by the string, which is what the recipe promises to hash.
    for relative in sorted(members):
        body = hashlib.sha256(members[relative]).hexdigest().encode()
        expected.update(relative.encode() + b"\0" + body + b"\n")

    count, hexdigest = reading(run_the_recipe(root, "**/*.php"))
    assert count == len(members)
    assert hexdigest == expected.hexdigest()


def test_the_recipe_refuses_a_root_that_does_not_exist(tmp_path: Path) -> None:
    """A mistyped path must not answer with a hash over nothing.

    This is the failure of both predecessors turned around. There the step
    produced no line at all and the report claimed the equality anyway, so the
    empty result has to cost an exit code.
    """
    answer = run_the_recipe(tmp_path / "nowhere", "**/*.py")
    assert answer.returncode == 2, answer
    assert "baumhash:" not in answer.stdout
    assert answer.stderr.startswith(DIAGNOSIS_PREFIX), answer.stderr


def test_the_recipe_refuses_an_empty_result_instead_of_hashing_nothing(tmp_path: Path) -> None:
    """An existing directory in which the glob matches nothing is the same mistake."""
    empty = tmp_path / "leer"
    empty.mkdir()
    answer = run_the_recipe(empty, "**/*.py")
    assert answer.returncode == 2, answer
    assert "baumhash:" not in answer.stdout
    assert answer.stderr.startswith(DIAGNOSIS_PREFIX), answer.stderr


def test_the_recipe_brings_no_third_party_library() -> None:
    """Standard library only, because it runs inside an image that is offline.

    The image is started with --network none for this step, and backend/uv.lock
    does not move for a measurement script.
    """
    outside = sorted(imported_packages(TREE_HASH.read_text(encoding="utf-8")) - set(sys.stdlib_module_names))
    assert not outside, outside


def test_the_proof_calls_the_recipe_as_an_argument_and_not_over_a_heredoc() -> None:
    """The one line that separates this step from the two empty predecessors.

    40-abbild.sh handed the recipe to the python in the image on standard input
    and forgot -i, so the interpreter read EOF and printed nothing. An argument
    needs no standard input, so the shape itself is the fix.
    """
    text = TREE_HASH_PROOF.read_text(encoding="utf-8")
    assert TREE_HASH.name in text
    assert "<<'PY'" not in text
    assert "docker cp" in text or "-v " in text


def test_the_proof_checks_its_own_raw_file_for_three_tree_hashes() -> None:
    """Nobody looked at the raw file, so the script looks at it.

    Three sections, three hashes: the package inside the image, the package in
    the working tree, and the php half. A run that produced fewer has to end with
    an error rather than with a report that quotes a blank.
    """
    text = TREE_HASH_PROOF.read_text(encoding="utf-8")
    assert "40b-baumhash.txt" in text
    assert "baumhash:" in text
    assert "baumhash-gleich" in text


# The count that guards --rm-data. Pitfall 5 of the research turned into a gate,
# and it is the one assertion of this file that was written after a run had
# already been paid for: the default counted the images of the docker hub, this
# box runs its All-in-One instance from a release channel, and so the count came
# out 0 with exactly one server running. Refusing on 0 was safe. What is not safe
# is the other direction, and it is the reason this test exists: with the second,
# hand rolled Nextcloud of 07.09. on the daemon the old pattern counted exactly
# 1 and would have let --rm-data through, in precisely the situation the count
# was put there to stop.

# The nine images that really ran on the box on 2026-09-09, read out of docker ps.
RUNNING_IMAGES_OF_THE_BOX = (
    "ghcr.io/street1983nk/findling_backend:dev",
    "registry:2",
    "ghcr.io/nextcloud-releases/aio-apache:latest",
    "ghcr.io/nextcloud-releases/aio-nextcloud:latest",
    "ghcr.io/nextcloud-releases/aio-redis:latest",
    "ghcr.io/nextcloud-releases/aio-postgresql:latest",
    "ghcr.io/nextcloud-releases/aio-harp:latest",
    "ghcr.io/nextcloud-releases/aio-notify-push:latest",
    "nextcloud/all-in-one:latest",
)
# The shape the second instance had: a hand rolled server, straight from the hub.
THE_SECOND_INSTANCE_OF_07_09 = "nextcloud:34.0.3-apache"


def server_image_pattern(script: Path) -> str:
    """The SERVER_IMAGES default of a script, as the script really carries it."""
    text = script.read_text(encoding="utf-8")
    found = re.search(r'SERVER_IMAGES="\$\{SERVER_IMAGES:-(.*?)\}"', text)
    assert found is not None, f"{script.name} carries no SERVER_IMAGES default"
    return found.group(1)


@pytest.mark.parametrize("name", ["90-bestand.sh", "92-wechsel.sh"])
def test_the_server_count_finds_the_one_instance_of_this_box(name: str) -> None:
    """One server running has to count as one, on the registry path of this box.

    Both scripts carry the same default and both gate a step on it: 90-bestand.sh
    ends the inventory with 5, and 92-wechsel.sh refuses --rm-data with 5. A
    pattern that names one registry path counts the instance of another one as
    absent.
    """
    pattern = re.compile(server_image_pattern(RUN_DIR / name))
    hits = [image for image in RUNNING_IMAGES_OF_THE_BOX if pattern.search(image)]
    assert hits == ["ghcr.io/nextcloud-releases/aio-nextcloud:latest"], hits


@pytest.mark.parametrize("name", ["90-bestand.sh", "92-wechsel.sh"])
def test_the_server_count_sees_the_second_instance_that_did_the_damage(name: str) -> None:
    """Two servers have to count as two, or the guard passes the disaster.

    On 07.09. a second, hand rolled Nextcloud on the same docker daemon ran an
    unregister --rm-data and took the volume of the FIRST one with it, because the
    volume name of an ExApp follows from its app id alone. The count exists to
    stop exactly that, so the hand rolled shape stays in the pattern next to the
    All-in-One one, and two of them must not read as one.
    """
    pattern = re.compile(server_image_pattern(RUN_DIR / name))
    images = [*RUNNING_IMAGES_OF_THE_BOX, THE_SECOND_INSTANCE_OF_07_09]
    assert len([image for image in images if pattern.search(image)]) == 2


@pytest.mark.parametrize("name", ["90-bestand.sh", "92-wechsel.sh"])
def test_the_server_count_leaves_the_companion_containers_out(name: str) -> None:
    """The other AIO containers carry the word nextcloud and are not servers.

    Counting the mastercontainer, the AppAPI daemon or the notify-push helper as
    an instance would refuse every step of this run on a box that is set up
    correctly, which is the same outage as the bug above with the sign flipped.
    """
    pattern = re.compile(server_image_pattern(RUN_DIR / name))
    for image in (
        "nextcloud/all-in-one:latest",
        "ghcr.io/nextcloud/nextcloud-appapi-harp:release",
        "ghcr.io/nextcloud-releases/aio-notify-push:latest",
        "ghcr.io/nextcloud-releases/aio-harp:latest",
        "ghcr.io/nextcloud-releases/aio-domaincheck:latest",
    ):
        assert not pattern.search(image), image


# The reader of the watchman of the full run. These assertions are pitfall 8 of
# the research turned into a gate: 42c-lesen.py of the semantic run looked for
# indexed and embedded on the top level of the recording, where the indexed of
# the PHP half stands and stays 0 by design and where embedded does not stand at
# all. The watchman logged zeroes for a whole night while the container held
# 47.000 vectors, the search load sample of the trailing run never ran because
# its condition is embedded > 200, and the end of both tracks would have been
# noticed at the round cap some nine hours late. The lesson of the research is to
# drive the reader once against a known number before the run is triggered; here
# it is five known numbers, and none of them needs a box.


def read_a_recording(recording: str) -> list[str]:
    """The reader as a subprocess, fed one recording, split like the shell does.

    Not imported, for the two reasons the recipe above gives as well: the file
    name begins with a digit and is therefore no module name, and what the
    watchman consumes is three whitespace separated words on standard output.
    """
    answer = subprocess.run(  # noqa: S603 - an argument list, never a shell
        [sys.executable, str(READER)],
        input=recording,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert answer.returncode == 0, answer.stderr
    return answer.stdout.split()


def read_without_standard_input() -> list[str]:
    """The same call with standard input closed, which must not wait for a line."""
    answer = subprocess.run(  # noqa: S603 - an argument list, never a shell
        [sys.executable, str(READER)],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert answer.returncode == 0, answer.stderr
    return answer.stdout.split()


def a_recording(**changes: object) -> str:
    """One recording of the admin page, in the shape the observer writes it.

    The two figures under "backend" are the ones the semantic run really stood
    at while its watchman logged zeroes, so a reader that reads the wrong level
    fails against the very numbers that failure cost.
    """
    recording: dict[str, object] = {
        "at": "2026-09-09T12:00:00Z",
        "runState": "running",
        "indexed": 0,
        "indexedPercent": 0,
        "embedded": 0,
        "embeddedPercent": 0,
        "scheduled": 1200,
        "running": 1,
        "backendReachable": True,
        "backend": {"indexed": 47000, "embedded": 12000},
    }
    recording.update(changes)
    return json.dumps(recording)


def test_the_reader_reads_indexed_and_embedded_under_backend() -> None:
    """The one reading the whole night of the semantic run turned on."""
    assert read_a_recording(a_recording()) == ["1201", "47000", "12000"]


def test_the_reader_never_reports_the_indexed_of_the_php_half() -> None:
    """The gate that goes red the moment somebody reads the top level again.

    The recording carries an indexed of eight on the top level and no backend at
    all. A reader that falls back to the top level answers "8" here, which is the
    number of the PHP half and not of the index; the honest answer is that both
    counters are unknown. The work stock stays a number, because scheduled and
    running really do live on the top level.
    """
    without_backend: dict[str, object] = json.loads(a_recording())
    del without_backend["backend"]
    without_backend["indexed"] = 8
    assert read_a_recording(json.dumps(without_backend)) == ["1201", "unklar", "unklar"]


def test_the_reader_answers_unklar_three_times_for_every_unusable_recording() -> None:
    """Not known and zero are two different answers, and the watchman acts on both.

    Three shapes of nothing: no line at all, because the observer has not written
    one yet; a line that is not JSON, because a recording can be cut in half by a
    kill; and a recording that carries the error key of a failed request, which
    is the shape the observer writes rather than leaving a gap.
    """
    assert read_a_recording("") == ["unklar", "unklar", "unklar"]
    assert read_a_recording('{"scheduled": 3, "runni') == ["unklar", "unklar", "unklar"]
    error = json.dumps({"at": "2026-09-09T12:00:00Z", "fehler": "HTTPError"})
    assert read_a_recording(error) == ["unklar", "unklar", "unklar"]


def test_the_reader_adds_scheduled_and_running_to_the_work_stock() -> None:
    """The stock is the sum of the two, and an empty stock is a zero and not a gap."""
    assert read_a_recording(a_recording(scheduled=3, running=1))[0] == "4"
    assert read_a_recording(a_recording(scheduled=0, running=0))[0] == "0"
    # Neither of the two is a number: an assumed zero here would let the watchman
    # declare the end of a run whose stock it never saw.
    assert read_a_recording(a_recording(scheduled=None, running=None))[0] == "unklar"


def test_the_reader_does_not_block_without_standard_input() -> None:
    """A reader that waits for a line it will never get hangs the whole watchman."""
    assert read_without_standard_input() == ["unklar", "unklar", "unklar"]


def observer_module() -> ModuleType:
    """The observer, loaded from its path under a name that is a valid module name.

    Loaded rather than run, because the projection of one answer into one
    recording is the part of it that can be held to a promise without an
    instance to log in to.
    """
    specification = importlib.util.spec_from_file_location("statusbeobachter", OBSERVER)
    assert specification is not None, OBSERVER
    assert specification.loader is not None, OBSERVER
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def test_the_recording_of_the_observer_carries_no_name_carrier() -> None:
    """T-10-21: the admin page knows example paths, and this file is checked in.

    The answer staged here carries three of them, in the three places the page
    really puts them: the error list of the container, the examples of the
    coverage block and an error list on the top level. None of the three may
    reach the recording, and the way that is kept is a projection onto a closed
    set of keys rather than a list of keys to drop.
    """
    module = observer_module()
    answer = {
        "at": "2026-09-09T11:59:00Z",
        "runState": "running",
        "indexed": 5,
        "indexedPercent": 1,
        "embedded": 3,
        "embeddedPercent": 1,
        "scheduled": 7,
        "running": 1,
        "backendReachable": True,
        "backend": {
            "indexed": 47000,
            "embedded": 12000,
            "errors": [{"path": "corpus/09-bescheid.pdf", "reason": "ocr_failed"}],
        },
        "coverage": {"examples": ["lasttest/files/loadtest/000001.pdf"]},
        "errorList": [{"path": "/lasttest/files/geheim.pdf", "fileid": 4711}],
    }

    recording = module.recording_of(answer)

    assert set(recording) == set(RECORDING_KEYS)
    assert set(recording["backend"]) == set(BACKEND_RECORDING_KEYS)
    text = json.dumps(recording)
    assert ".pdf" not in text
    assert "lasttest" not in text
    assert "/" not in text
    # The figures themselves have to survive the projection, or the observer
    # would be safe and useless at the same time.
    assert recording["backend"] == {"indexed": 47000, "embedded": 12000}
    assert recording["scheduled"] == 7
    assert recording["runState"] == "running"


def test_the_observer_writes_an_error_recording_instead_of_a_gap() -> None:
    """A failed request has to be visible in the row, because a gap is not.

    The watchman reads the last line and only the last line. An answer that is
    not the shape of the overview must therefore produce a recording with the
    error key, which is exactly what the reader above turns into three times
    unklar, and never a line that looks like a measurement.
    """
    module = observer_module()

    recording = module.recording_of("<html>a login form</html>")

    assert "fehler" in recording
    assert set(recording) <= set(RECORDING_KEYS) | {"fehler"}
    assert "indexed" not in recording


# The wide scope. Every .py and .sh under docs/measurements/**/skripte/, read out
# of the directories rather than out of a list of file names: a gate over a list
# covers the files somebody remembered to add to it, and the next measurement
# brings a directory rather than an entry.


def measurement_scripts() -> list[Path]:
    """Every script of every measurement this repository holds."""
    return sorted(path for path in MEASUREMENTS_DIR.glob("**/skripte/*") if path.suffix in SCRIPT_SUFFIXES)


def scripts_of_this_run() -> list[Path]:
    """Every script of the run directories written under these rules.

    Five directories since plan 22-02, the fifth being the run directory of the
    v1.3 trip. The successor fassung of the language
    cases lives in one of its own since plan 11-03, and the three promises below
    have to reach it: it creates an account, it reads a password and it is
    copied onto the same box as the rest. The run directory of v1.2 came third,
    for the probe that counts the foreign stock inside the container. The run
    directory of the successor fassungen of A1 came fourth, and the reason is
    99d-filter-sortierung.sh: the whole subject of that file is where its
    password comes from, so the promise that none of them stands on a command
    line is the one that has to reach it.
    """
    return sorted(
        path for directory in NARROW_SCOPE_DIRS for path in directory.glob("*") if path.suffix in SCRIPT_SUFFIXES
    )


def carriage_returns_in(raw: bytes) -> int:
    """How many carriage returns the bytes carry, which has to be none.

    A CR behind the shebang makes the kernel look for an interpreter whose name
    ends in an invisible character, and the error message does not name it.
    """
    return raw.count(b"\r")


def dashes_in(text: str) -> list[str]:
    """Every forbidden dash the text carries, sorted, empty when it carries none."""
    return sorted(dash for dash in DASHES if dash in text)


def machine_shapes_in_code(text: str) -> list[str]:
    """Every machine shape the text carries in code, sorted.

    A shape inside a comment is prose and stays allowed, and so is a variable
    default with a comment over it. Those are the two places a path of the box may
    be named: one explains, the other can be changed without reading the body.
    Anywhere else it is a tool that measures one machine and cannot be pointed at
    another, which is the lesson 45-suchlast.py cost.
    """
    lines = text.splitlines()
    found: set[str] = set()
    for index, line in enumerate(lines):
        if line.lstrip().startswith("#") or _is_a_commented_default(lines, index):
            continue
        found.update(shape for shape in MACHINE_SHAPES if shape in line)
    return sorted(found)


def _is_a_commented_default(lines: list[str], index: int) -> bool:
    """A variable default whose nearest non empty line above it is a comment."""
    if not DEFAULT_ASSIGNMENT.match(lines[index].strip()):
        return False
    for earlier in reversed(lines[:index]):
        stripped = earlier.strip()
        if stripped:
            return stripped.startswith("#")
    return False


def passwords_on_a_command_line(text: str) -> list[str]:
    """Every shape that hands a password to an argument, sorted.

    Found while writing this gate: the naive short form fired on mkdir -p "$OUT"
    of the very script it was written for. A false positive on the most common
    option in shell scripting is not a strict gate, it is one that gets deleted,
    so the short form was narrowed to the programs it means something for.
    """
    found = [shape for shape in PASSWORD_OPTIONS if shape in text]
    if PASSWORD_SHORT_FORM.search(text):
        found.append(SHORT_FORM_NAME)
    return sorted(found)


@pytest.fixture(params=measurement_scripts(), ids=lambda path: f"{path.parent.parent.name}/{path.name}")
def measurement_script(request: pytest.FixtureRequest) -> Path:
    return Path(request.param)


@pytest.fixture(params=scripts_of_this_run(), ids=lambda path: f"{path.parent.parent.name}/{path.name}")
def script_of_this_run(request: pytest.FixtureRequest) -> Path:
    return Path(request.param)


def test_the_wide_scope_covers_every_measurement_and_skips_what_is_not_a_script() -> None:
    """The gate reads directories, so this says which ones it found.

    Four runs have scripts today. The assertion is a floor and not an equality,
    because the next measurement is supposed to be picked up without an edit
    here, and the named file is the one that proved the suffix filter is needed.
    """
    found = measurement_scripts()
    directories = {path.parent.parent.name for path in found}
    assert directories >= {
        "2026-09-05-semantiklauf-m7g",
        "2026-09-grundlast-fein",
        "2026-09-nachmessung-m7g",
        "2026-09-vergleichsmessung-m7g",
    }
    assert not [path for path in found if path.name == ".claude-active"]
    assert TREE_HASH in found
    assert TREE_HASH_PROOF in found


def test_the_measurement_script_carries_no_carriage_return(measurement_script: Path) -> None:
    """Read as bytes, because a carriage return hides in a text read.

    True for the whole stock since plan 10-01: five files were renormalised and
    .gitattributes now carries the rule that keeps the next checkout from putting
    them back.
    """
    assert carriage_returns_in(measurement_script.read_bytes()) == 0, measurement_script.name


def test_the_measurement_script_carries_no_dash(measurement_script: Path) -> None:
    """The typography rule of this project, over the whole stock."""
    text = measurement_script.read_text(encoding="utf-8")
    assert dashes_in(text) == [], measurement_script.name


def test_the_script_of_this_run_starts_with_a_shebang(script_of_this_run: Path) -> None:
    """It is started on the box as ./<name>, so the first line decides."""
    raw = script_of_this_run.read_bytes()
    assert raw.startswith(SHEBANGS), (script_of_this_run.name, raw[:40])


def test_the_script_of_this_run_carries_no_path_of_one_machine(script_of_this_run: Path) -> None:
    """A tool with a machine path in it is a tool for one machine."""
    text = script_of_this_run.read_text(encoding="utf-8")
    assert machine_shapes_in_code(text) == [], script_of_this_run.name


def test_the_script_of_this_run_puts_no_password_on_a_command_line(script_of_this_run: Path) -> None:
    """An argument stands in the process list, and a log keeps it (T-10-03)."""
    text = script_of_this_run.read_text(encoding="utf-8")
    assert passwords_on_a_command_line(text) == [], script_of_this_run.name


def test_the_machine_shapes_come_from_the_gate_of_scripts_ops() -> None:
    """One definition for both gates, and this says what it currently reads.

    The list lives in test_ops_scripts.py and is read from there. This assertion
    pins what was read, so that widening or narrowing it over there is a decision
    somebody makes here as well instead of a side effect.
    """
    assert MACHINE_SHAPES == ("/home/", "sys.path.insert", "sys.path.append", "drillhelfer")


def test_the_carriage_return_gate_fires_on_a_staged_sample() -> None:
    """A gate whose only assertion is that today is fine stays green when it dies.

    The sample is the shape the five renormalised files had: a shebang that ends
    in a carriage return, which is the failure this whole rule is about.
    """
    staged = b"#!/usr/bin/env python3\r\nprint('hi')\r\n"
    assert carriage_returns_in(staged) == 2
    assert carriage_returns_in(b"#!/usr/bin/env python3\nprint('hi')\n") == 0


def test_the_dash_gate_fires_on_a_staged_sample() -> None:
    """Both dashes, assembled from code points so the sample is not the file."""
    staged = f"# a comment with an em dash {chr(0x2014)} in it\n"
    assert dashes_in(staged) == [chr(0x2014)]
    assert dashes_in(f"# and an en dash {chr(0x2013)} in this one\n") == [chr(0x2013)]
    assert dashes_in("# a comment with a plain hyphen - in it\n") == []


def test_the_machine_path_gate_fires_on_a_staged_sample() -> None:
    """The sample is 45-suchlast.py of the semantic run, in three lines.

    That file is why the narrow scope is narrow, and it is why the gate exists:
    it reached its helper through a directory of the load test box and became a
    tool that could not be pointed anywhere else.
    """
    staged = 'import sys\nsys.path.insert(0, "/home/ubuntu/work")\nfrom drillhelfer import suche\n'
    assert machine_shapes_in_code(staged) == ["/home/", "drillhelfer", "sys.path.insert"]

    # The two places the same shape stays allowed, and they have to stay allowed,
    # or the only way to name the box would be to hide it.
    assert machine_shapes_in_code("# the box keeps the repository under /home/ubuntu/work\n") == []
    assert machine_shapes_in_code('# the default of the box\nREPO="${REPO:-/home/ubuntu/work}"\n') == []
    # The same default without the comment over it is not exempt.
    assert machine_shapes_in_code('REPO="${REPO:-/home/ubuntu/work}"\n') == ["/home/"]


def test_the_password_gate_fires_on_a_staged_sample() -> None:
    """The three forbidden shapes, the way through, and the false positive.

    The last two lines are the ones that matter as much as the first three: the
    permitted --password-env must not be caught, and neither must mkdir -p, which
    is what the first draft of this gate did to the script it was written for.
    """
    assert passwords_on_a_command_line("occ user:resetpassword lasttest --password secret\n") == ["--password "]
    assert passwords_on_a_command_line("occ user:resetpassword --password=secret\n") == ["--password="]
    assert passwords_on_a_command_line('mysql -p "$PW" -e "select 1"\n') == [SHORT_FORM_NAME]

    assert passwords_on_a_command_line("search_load.py --password-env LASTTEST_PW\n") == []
    assert passwords_on_a_command_line('mkdir -p "$OUT"\n') == []


# The watchman over the driven fassung of the language cases, and the promises
# of its successor. Plan 11-03, deferred item DI-10-02.
#
# The rule these assertions defend was prose until now: a script under
# docs/measurements/<lauf>/skripte/ is the fassung that really ran, and the raw
# data next to it are only worth as much as the certainty that the two belong
# together. 98-sprachfaelle.sh of 10.09.2026 is the file that produced the
# balance line "sprachfaelle bestanden 6 von 10", and correcting it in place
# would have left that line standing next to a script that never produced it.


def test_the_narrow_scope_covers_the_seven_run_directories_written_under_these_rules() -> None:
    """Widening the narrow scope is a decision, so it is pinned here.

    The semantic run of 05.09. stays outside on purpose (45-suchlast.py reaches
    its helper through a directory of the box), and the run directory of the
    tool fixes joined in plan 11-03 because its script is new and can keep all
    three promises. The run directory of v1.2 joined in plan 12-04 for the same
    reason, and its probe is named here so that the widening is checked against
    a file rather than against a directory that may still be empty. The run
    directory of the successor fassungen joined in plan 16-03, and both of its
    files are named here for that same reason. The run directory of the v1.3
    trip joined in plan 22-02, and its two box tools of that plan are named
    here for the same reason again. The run directory of the acceptance trip
    of phase 28 joined in plan 28-01, named by its subset tool. The run
    directory of the granite comparison joined in plan 35-09, named by its run
    plan.
    """
    assert NARROW_SCOPE_DIRS == (
        RUN_DIR,
        FIX_RUN_DIR,
        V12_RUN_DIR,
        SUCCESSOR_RUN_DIR,
        V13_RUN_DIR,
        V14_RUN_DIR,
        GRANITE_RUN_DIR,
    )
    assert (GRANITE_RUN_DIR / "00-ablauf.md").is_file()
    found = scripts_of_this_run()
    assert GRANITE_RUN_DIR / "01-artefakte.sh" in found
    assert V14_RUN_DIR / "01-teilkorpus.py" in found
    assert SUCCESSOR_LANGUAGE_CASES in found
    assert DRIVEN_LANGUAGE_CASES in found
    assert STOCK_PROBE in found
    assert SUCCESSOR_IMAGE_SWITCH in found
    assert SUCCESSOR_FILTER_SORT in found
    assert V13_RUN_DIR / "92d-wechsel.sh" in found
    assert V13_RUN_DIR / "92e-umgebung.sh" in found
    assert not [path for path in found if path.parent.parent.name == "2026-09-05-semantiklauf-m7g"]


def test_the_driven_language_case_script_stays_byte_identical() -> None:
    """The fassung of 10.09.2026 is evidence, and evidence does not get edited.

    Its raw file rohdaten/98-sprachfaelle.txt carries the balance line of that
    run and the four red cases DI-10-02 is about. A correction inside this file
    would make every one of those figures a claim about a script that no longer
    exists, so the fix of DI-10-02 is a new file in a new run directory and this
    digest is what keeps it that way.
    """
    assert DRIVEN_LANGUAGE_CASES.is_file(), DRIVEN_LANGUAGE_CASES
    raw = DRIVEN_LANGUAGE_CASES.read_bytes()
    assert len(raw) == DRIVEN_LANGUAGE_CASES_BYTES, DRIVEN_FASSUNG_RULE
    assert hashlib.sha256(raw).hexdigest() == DRIVEN_LANGUAGE_CASES_SHA256, DRIVEN_FASSUNG_RULE


def test_the_successor_language_case_script_stays_byte_identical() -> None:
    """The second driven fassung is evidence too, and it did not carry a digest until now.

    98b-sprachfaelle.sh ran on 10.09.2026 and wrote rohdaten/98b-sprachfaelle.txt
    beside itself, the raw file DI-10-02 and DI-11-01 are read out of. The
    correction of this phase is therefore 98c in a new run directory and not a
    change inside 98b, exactly as the rule below says, and this digest is what
    keeps the difference between the two from being a matter of good intentions.
    """
    assert SUCCESSOR_LANGUAGE_CASES.is_file(), SUCCESSOR_LANGUAGE_CASES
    raw = SUCCESSOR_LANGUAGE_CASES.read_bytes()
    assert len(raw) == SUCCESSOR_LANGUAGE_CASES_BYTES, DRIVEN_FASSUNG_RULE
    assert hashlib.sha256(raw).hexdigest() == SUCCESSOR_LANGUAGE_CASES_SHA256, DRIVEN_FASSUNG_RULE


def test_the_watchman_of_the_driven_fassung_fires_on_a_single_added_character() -> None:
    """A watchman whose only assertion is that today is fine stays green when it dies.

    The staged sample is the smallest edit somebody could make to that file, a
    single character, and the digest has to notice it. Measured against the real
    bytes rather than against an invented sample, because what is being shown
    here is that THIS digest separates THIS file from a changed one.
    """
    raw = DRIVEN_LANGUAGE_CASES.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == DRIVEN_LANGUAGE_CASES_SHA256
    assert hashlib.sha256(raw + b" ").hexdigest() != DRIVEN_LANGUAGE_CASES_SHA256
    assert hashlib.sha256(raw.replace(b"set -eu", b"set -e", 1)).hexdigest() != DRIVEN_LANGUAGE_CASES_SHA256


def test_the_successor_points_at_the_driven_fassung_and_lives_beside_it() -> None:
    """The successor names its original, and it does not lie in the same directory."""
    text = SUCCESSOR_LANGUAGE_CASES.read_text(encoding="utf-8")
    assert "2026-09-vergleichsmessung-m7g/skripte/98-sprachfaelle.sh" in text
    assert "DI-10-02" in text
    assert SUCCESSOR_LANGUAGE_CASES.parent != DRIVEN_LANGUAGE_CASES.parent
    # The one sentence of the finding, in the words of the deferred item: the
    # account separates the permission and not the index.
    assert "PERMISSION and not the INDEX" in text


def test_the_successor_checks_the_foreign_stock_before_the_first_case() -> None:
    """The order of the two verdicts is the fix, so the order is asserted.

    A pre check that ran after the cases would produce the same figures and none
    of the meaning: the point is that a case which cannot carry a statement is
    never given one.
    """
    text = SUCCESSOR_LANGUAGE_CASES.read_text(encoding="utf-8")
    vorpruefung = text.index("Abschnitt 0: die Vorpruefung des Fremdbestands")
    erster_fall = text.index("\n    FALL=1\n")
    assert vorpruefung < erster_fall
    # Every case asks the pre check first, and there are ten of them.
    assert text.count("if messbar ") == 10
    assert "fremdbestand %s %s (Seite der Faelle)" in text


def test_the_successor_judges_three_valued_and_balances_with_two_figures() -> None:
    """GRUEN, ROT and NICHT MESSBAR, and a balance line that carries both counts.

    The last assertion is the one DI-10-02 asks for by name: the line the run of
    10.09. printed carried a single figure, and a single figure is exactly the
    misreading that turned four unmeasurable cases into four red ones.
    """
    text = SUCCESSOR_LANGUAGE_CASES.read_text(encoding="utf-8")
    assert "NICHT MESSBAR (Fremdbestand %s Treffer)" in text
    assert "sprachfall %s GRUEN" in text
    assert "sprachfall %s ROT:" in text
    assert "sprachfaelle bestanden %s von 10, davon %s nicht messbar" in text
    # The count of cases and the count of assertions stay two different numbers,
    # which is the reading plan 10-04 settled on.
    assert "rote faelle %s, nicht messbare faelle %s, rote zusicherungen %s" in text
    # A run whose CI proof is missing must not be able to say so in a raw file
    # and carry on; it ends instead, so the word of that note has no place left.
    assert "unbekannt" not in text


def test_the_successor_keeps_the_defaults_the_box_plan_hands_over() -> None:
    """Changed defaults would cost the comparability with the original.

    Plan 11-06 hands over FRIST=60 RUNDEN=10, so both stay variables with the
    defaults of the driven fassung. The threshold of the foreign stock is the
    ceiling on examined candidates of php/lib/Search/Provider.php, and it is a
    variable for the same reason: a figure a reader can change without reading
    the body.
    """
    text = SUCCESSOR_LANGUAGE_CASES.read_text(encoding="utf-8")
    for default in ('FRIST="${FRIST:-360}"', 'RUNDEN="${RUNDEN:-40}"', 'RUNDENFRIST="${RUNDENFRIST:-60}"'):
        assert default in text, default
    assert 'FREMD_SCHWELLE="${FREMD_SCHWELLE:-64}"' in text
    assert 'FREMD_TIEFE="${FREMD_TIEFE:-64}"' in text
    # The ceiling the threshold is taken from, read out of the PHP side so that
    # the derivation in the head cannot quietly stop being true.
    provider = (REPO_ROOT / "php" / "lib" / "Search" / "Provider.php").read_text(encoding="utf-8")
    assert "MAX_RECHECKS_ABSOLUTE = 64;" in provider


def a_run_of_the_successor(out: Path, ci_lauf: str | None) -> subprocess.CompletedProcess[str]:
    """The successor as a program, with the run number set, empty or absent.

    Run rather than read, because the refusal is half of what this script
    promises and because a POSIX shell is the only reader that can tell whether
    the head of the file survives a shell that is not bash. It never reaches a
    network call: the run number is checked before anything else happens.
    """
    shell = shutil.which("sh")
    assert shell is not None
    environment = {**os.environ, "OUT": out.as_posix(), "PWFILE": (out / "kein-passwort").as_posix()}
    for name in ("CI_LAUF", "FINDLING_LOAD_PASSWORD"):
        environment.pop(name, None)
    if ci_lauf is not None:
        environment["CI_LAUF"] = ci_lauf
    return subprocess.run(  # noqa: S603 - an argument list, never a shell
        [shell, SUCCESSOR_LANGUAGE_CASES.as_posix()],
        # Closed on purpose: the pre check reads the load test password with
        # sudo, and a sudo that finds a terminal would ask for a password and
        # hang this test instead of failing it.
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
        env=environment,
    )


@pytest.mark.skipif(shutil.which("sh") is None, reason="no POSIX shell on this machine")
@pytest.mark.parametrize("ci_lauf", [None, "", "   ", "letzter", "34339346666x"])
def test_the_successor_refuses_a_run_without_a_ci_run_number(tmp_path: Path, ci_lauf: str | None) -> None:
    """No run number, no run, and the refusal comes before the first case.

    Five shapes of nothing, because the note of 10.09. came out of exactly one
    of them: the variable was never set. An empty value, a blank one and a value
    that is no run number have to end the same way, or the required input would
    be a required input in name only. The raw file must not even be created:
    a run that ended before its first measurement has nothing to write down.
    """
    answer = a_run_of_the_successor(tmp_path, ci_lauf)
    assert answer.returncode == 22, answer
    assert "integration.yml" in answer.stderr
    assert "98b-sprachfaelle:" in answer.stderr
    assert answer.stdout == ""
    assert list(tmp_path.iterdir()) == []


@pytest.mark.skipif(
    shutil.which("sh") is None or shutil.which("jq") is None,
    reason="no POSIX shell or no jq on this machine",
)
def test_the_successor_stops_when_the_foreign_stock_cannot_be_asked(tmp_path: Path) -> None:
    """The other side of the refusal, and the second fail closed path.

    A gate that fires on everything proves nothing about the input it is meant
    to accept, so this run hands over a real run number and gets past the first
    check. What it does not get is the password of the load test account: the
    file PWFILE points at does not exist. Without it the pre check cannot ask
    how much foreign stock stands in front of each term, and a verdict without
    that number is the two valued verdict of 10.09. all over again. The run
    therefore ends with 19, before the 39 files are uploaded, and it says so in
    its own raw file.
    """
    answer = a_run_of_the_successor(tmp_path, "34339346666")
    assert answer.returncode == 19, answer
    assert "CI_LAUF" not in answer.stderr
    raw = (tmp_path / "05-sprachfaelle.txt").read_text(encoding="utf-8")
    assert "ci-beleg: integration.yml Lauf 34339346666" in raw
    assert "Abschnitt 0: die Vorpruefung des Fremdbestands" in raw
    # It ended before the account section, so nothing on any box was touched.
    assert "Section 1: the account" not in raw


def a_boxless_run(
    script: Path,
    out: Path,
    arguments: list[str],
    ci_lauf: str | None = None,
    umgebung: dict[str, str | None] | None = None,
) -> subprocess.CompletedProcess[str]:
    """A v1.2 script as a program, without a box, a container or a network.

    Run rather than read, for the same reason as a_run_of_the_successor: the
    refusal is half of what these scripts promise, and a POSIX shell is the
    only reader that can tell whether the head of the file survives a shell
    that is not bash. Neither refusal under test reaches a sudo, a docker or a
    curl call, so no box is needed and none must be reachable.
    """
    shell = shutil.which("sh")
    assert shell is not None
    environment = {**os.environ, "OUT": out.as_posix()}
    environment.pop("CI_LAUF", None)
    if ci_lauf is not None:
        environment["CI_LAUF"] = ci_lauf
    # A name whose value is None is REMOVED rather than set to an empty string.
    # The two are different inputs: the image switch refuses both, and a helper
    # that could only produce one of them would test one of them.
    for name, wert in (umgebung or {}).items():
        if wert is None:
            environment.pop(name, None)
        else:
            environment[name] = wert
    return subprocess.run(  # noqa: S603 - an argument list, never a shell
        [shell, script.as_posix(), *arguments],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
        env=environment,
    )


@pytest.mark.skipif(shutil.which("sh") is None, reason="no POSIX shell on this machine")
@pytest.mark.parametrize("ci_lauf", [None, "", "   ", "letzter", "34339346666x"])
def test_the_v12_fassung_refuses_a_run_without_a_ci_run_number(tmp_path: Path, ci_lauf: str | None) -> None:
    """The v1.2 fassung keeps the exit 22 contract of 98b, checked as behaviour.

    The five shapes of nothing are the ones the 98b test pins, because the
    contract is the same on purpose: no run number, no run, no raw file, and
    the refusal comes before the first sudo, docker or curl call. Had this
    test existed for 98c from the start, the missing early abort of section 0
    would have stood out as a deviation from the 98b pattern (CR-01 of the
    phase 12 review), which is why the refusal paths are tested and not only
    the text gates.
    """
    answer = a_boxless_run(V12_LANGUAGE_CASES, tmp_path, [], ci_lauf)
    assert answer.returncode == 22, answer
    assert "integration.yml" in answer.stderr
    assert "98c-sprachfaelle:" in answer.stderr
    assert answer.stdout == ""
    assert list(tmp_path.iterdir()) == []


@pytest.mark.skipif(shutil.which("sh") is None, reason="no POSIX shell on this machine")
@pytest.mark.parametrize("zweig", [None, "", "beides", "nachher"])
def test_the_cron_precheck_refuses_a_run_without_a_known_branch(tmp_path: Path, zweig: str | None) -> None:
    """No branch, no run: the usage contract of 97, checked as behaviour.

    The branch decides which of the two halves runs, and a run without a
    protocolled interval counts as incomplete (D-07), so an absent, an empty
    and an unknown branch all end with 2 and the usage on stderr, before
    anything is measured and before any file is written.
    """
    arguments = [] if zweig is None else [zweig]
    answer = a_boxless_run(V12_CRON_PRECHECK, tmp_path, arguments)
    assert answer.returncode == 2, answer
    assert "Benutzung: 97-cron-vorpruefung.sh" in answer.stderr
    assert "vorher" in answer.stderr
    assert "waehrend" in answer.stderr
    assert answer.stdout == ""
    assert list(tmp_path.iterdir()) == []


# The refusal paths of the rewarm measurement of step 8. Plan 15-03.
#
# Section 7.1 of the runbook says no tool is changed during the paid trip, so
# the three aborts of this one have to be shown before the box stands. Two of
# the three need a container to fire; what holds without one is where they
# stand, and that is the half that was wrong in v1.1: an abort inside the block
# leaves the subshell only, and the refusal becomes a line in a raw file nobody
# reads.


def the_two_halves_of(text: str) -> tuple[str, str]:
    """The code above and below the tee pipeline, comments removed.

    The comments have to go before anything is counted. The head of the file
    explains the rule this gate defends and names the exit codes while doing
    it, so a gate that read them would be red at exactly the paragraph that
    exists to keep it green. That is the trap aria-current fell into in plan
    13-09, and it is cheaper to remember it here than to debug it again.
    """
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    above, marker, below = code.partition(PIPELINE_CUT)
    return above, below if marker else ""


@pytest.mark.skipif(shutil.which("sh") is None, reason="no POSIX shell on this machine")
@pytest.mark.parametrize("auspraegung", [None, "", "   ", "0", "5", "eins"])
def test_the_rewarm_tool_refuses_a_run_without_a_known_auspraegung(tmp_path: Path, auspraegung: str | None) -> None:
    """No auspraegung, no run, no raw file, and no foreign call before that.

    The six shapes of nothing are the ones the two refusals above pin, and the
    promise is the same one: the decision is taken before the first sudo, the
    first docker and the first curl, so this runs on a machine with no box
    behind it. It matters more here than in the other two, because one run of
    this tool is one branch of an A/B comparison: a run that started on the
    wrong number would produce a raw file whose figures belong to neither half.
    """
    arguments = [] if auspraegung is None else [auspraegung]
    answer = a_boxless_run(V12_REWARM, tmp_path, arguments)
    assert answer.returncode == 2, answer
    assert "Benutzung: 95b-wiederaufwaermen.sh" in answer.stderr
    for erlaubt in ("1", "2", "3", "4"):
        assert erlaubt in answer.stderr
    assert answer.stdout == ""
    assert list(tmp_path.iterdir()) == []


def test_the_rewarm_tool_names_its_three_abort_paths_below_the_pipeline() -> None:
    """Where an abort stands decides whether it is an abort at all.

    The return code of a pipeline that ends in tee belongs to tee. An exit
    inside the block would leave the subshell, tee would end with nought, and
    the run would look green with its refusal printed in the raw file. So the
    three aborts are read out of work files below the cut, and this gate holds
    the position rather than the presence.
    """
    text = V12_REWARM.read_text(encoding="utf-8")
    above, below = the_two_halves_of(text)
    assert below, "the file does not carry the tee pipeline this gate cuts at"
    for abort in REWARM_ABORTS:
        assert abort in below, abort
        assert abort not in above, abort

    # The staged probe, because a gate whose only assertion is that today is
    # fine stays green when it dies: an abort inside the block is found above
    # the cut, which is what would make the three assertions above red.
    staged = f'    echo "es ging schief"\n    exit 29\n{PIPELINE_CUT}\nexit 30\n'
    staged_above, staged_below = the_two_halves_of(staged)
    assert "exit 29" in staged_above
    assert "exit 29" not in staged_below
    # And the comment that explains the rule does not count as an abort.
    commented_above, commented_below = the_two_halves_of(f"#   exit 29 die fehlende Pflichtzeile\n{PIPELINE_CUT}\n")
    assert "exit 29" not in commented_above
    assert "exit 29" not in commented_below


def test_the_rewarm_tool_reads_the_semantic_side_at_the_user_route() -> None:
    """The one trap of step 8 that produces a figure instead of an error.

    After a release the diagnosis route reports a full semantic side because it
    loads, and the user routes report an empty one at the same moment because
    they are not allowed to load. Whoever mixes the two measures two different
    things and calls them one figure. So the tool asks the OCS route, and the
    diagnosis route appears in it as a search pattern over docker logs only,
    which is the watchman of return code 30 and not a source of figures.
    """
    text = V12_REWARM.read_text(encoding="utf-8")
    assert USER_SEARCH_ROUTE in text
    diagnosis_lines = [line for line in text.splitlines() if DIAGNOSIS_ROUTE in line]
    assert diagnosis_lines, DIAGNOSIS_ROUTE
    assert all("docker logs" in line for line in diagnosis_lines), diagnosis_lines


def test_the_rewarm_tool_writes_the_mandatory_switch_line() -> None:
    """A run without the position of the switch is incomplete, not wrong.

    Section 6.4 of the runbook makes entladeschalter-ist a mandatory line for
    every measuring block, and step 8 is the one that compares two positions of
    that very switch: two figures with their positions are a comparison, two
    figures without them are two figures. The rest period joins it, because the
    trip drives 120 s instead of the 900 s of the proposed value (D-02) and an
    unexplained deviation would make the two halves incomparable as well.
    """
    text = V12_REWARM.read_text(encoding="utf-8")
    assert "entladeschalter-ist" in text
    assert "ruhezeit-ist" in text
    assert "ruhezeit-abweichung-grund" in text


# The refusal paths and the measure gate of the MEM-02 block of step 8b.
# Plan 15-04.
#
# MEM-02 is the one requirement the acceptance of phase 14 left open, and it
# falls on this box or not at all. What can be held without a box is the shape
# of its tool: that it takes no argument, that it names its measure and never
# the formulation that would turn a measured saving into an invented one, that
# its four aborts stand where an abort is one, and that the two helpers it
# leans on are the same files the predecessor runs leaned on.


def lf_bytes_of(path: Path) -> bytes:
    """The bytes of a file with carriage returns folded away.

    See the comment over RSS_SAMPLER_SHA256: one of the two files under this
    gate sits in the working copy with CRLF and in the blob with LF, so a
    digest over the raw bytes would depend on the machine that took it.
    """
    return path.read_bytes().replace(b"\r\n", b"\n")


@pytest.mark.skipif(shutil.which("sh") is None, reason="no POSIX shell on this machine")
@pytest.mark.parametrize("argument", ["vorher", "nachher", "--help", "1"])
def test_the_baseload_return_tool_refuses_any_argument(tmp_path: Path, argument: str) -> None:
    """No argument at all, and the two that look most plausible least of all.

    A second branch would be the obvious cut of this tool, and it is the wrong
    one: the difference between the two marks is a statement only inside ONE
    life of the container. Spread over two runs it would span two of them, and
    a container that was rebuilt in between starts on its base load rather than
    where the first run left off, so the figure would be a restart and not a
    release. vorher and nachher are therefore refused by name, and so is
    anything else: the refusal falls before the first sudo, the first docker and
    the first curl, and before a raw file exists.
    """
    answer = a_boxless_run(V12_BASELOAD_RETURN, tmp_path, [argument])
    assert answer.returncode == 2, answer
    assert "Benutzung: 94b-grundlast-rueckkehr.sh" in answer.stderr
    assert "Ohne Argument" in answer.stderr
    assert answer.stdout == ""
    assert list(tmp_path.iterdir()) == []


def test_the_baseload_return_tool_names_the_measure_and_never_its_opposite() -> None:
    """The measure is the tool, and the other formulation is a different figure.

    The base load of a container that has never embedded anything is already
    measured WITHOUT the model and WITHOUT the cutter, because the lazy build of
    plan 07-03 puts neither of them into the process until the first chunker
    run. A difference against that figure would subtract something that is not
    in it. So the tool has to carry the name of its measure word for word, and
    the other formulation nowhere.

    Comment lines are deliberately NOT taken out before this gate looks, which
    is the opposite of what the_two_halves_of does for the gate below. The
    forbidden formulation must not stand in an explanation either: the next
    reader quotes an explanation as a definition, and a raw file is read on its
    own, away from the document that would have put the sentence right. The
    staged probe below shows that difference instead of asserting it.
    """
    text = V12_BASELOAD_RETURN.read_text(encoding="utf-8")
    assert MEASURE_OF_MEM_02 in text
    assert FORBIDDEN_MEASURE not in text

    staged = f"# Die Gegenrichtung, also {FORBIDDEN_MEASURE} X, ist hier verboten.\n"
    assert FORBIDDEN_MEASURE in staged
    assert FORBIDDEN_MEASURE not in "".join(the_two_halves_of(staged))


def test_the_baseload_return_tool_keeps_its_four_abort_paths_below_the_pipeline() -> None:
    """Where an abort stands decides whether it is an abort at all.

    The same rule as for the rewarm tool of plan 15-03, and the same reason: the
    return code of a pipeline that ends in tee belongs to tee, so an exit inside
    the block would leave the subshell only and the run would look green with
    its refusal printed in the raw file.

    exit 2 is the one that stands ABOVE the cut, and that is not an oversight. A
    call with an argument disputes the cut of the whole tool, and a dispute must
    not write a raw file; the pipeline writes one. The same split drives
    95b-wiederaufwaermen.sh since plan 15-03.
    """
    text = V12_BASELOAD_RETURN.read_text(encoding="utf-8")
    above, below = the_two_halves_of(text)
    assert below, "the file does not carry the tee pipeline this gate cuts at"
    for abort in BASELOAD_RETURN_ABORTS:
        assert abort in below, abort
        assert abort not in above, abort
    assert "exit 2" in above
    assert "exit 2\n" not in f"{below}\n"

    # The staged probe, because a gate whose only assertion is that today is
    # fine stays green when it dies: an abort inside the block is found above
    # the cut, which is what would make the assertions above red.
    staged = f'    echo "es ging schief"\n    exit 31\n{PIPELINE_CUT}\nexit 32\n'
    staged_above, staged_below = the_two_halves_of(staged)
    assert "exit 31" in staged_above
    assert "exit 31" not in staged_below


def test_the_baseload_return_tool_calls_the_two_ops_helpers_unchanged() -> None:
    """A changed sampler makes this figure incomparable with the predecessors.

    The series of rss_sampler.sh and the headings of rss_digest.py are the
    comparison keys against the runs of v1.1 and v1.0. An adjusted helper would
    be a second object of measurement under the name of the first (T-15-11), so
    the tool names both and neither file has moved.
    """
    text = V12_BASELOAD_RETURN.read_text(encoding="utf-8")
    assert RSS_SAMPLER.name in text
    assert RSS_DIGEST.name in text
    assert hashlib.sha256(lf_bytes_of(RSS_SAMPLER)).hexdigest() == RSS_SAMPLER_SHA256, DRIVEN_FASSUNG_RULE
    assert hashlib.sha256(lf_bytes_of(RSS_DIGEST)).hexdigest() == RSS_DIGEST_SHA256, DRIVEN_FASSUNG_RULE


# The refusal paths and the two drift gates of the filter and sort block of
# step 6b. Plan 15-05.
#
# The block exists because the owner ordered it on 19.09.2026 (D-01): sorting
# on a large stock and paging under a filter, measured rather than estimated.
# Phase 13 built both and checked them on a development instance; the full
# stock of 52.111 documents lives on this one box and only for the length of
# this trip, so the tool has to be right before the first paid minute runs.
#
# Two of its failures produce a figure instead of an error, and those are the
# two the gates below defend. A measurement over the OCS route would answer the
# question unfiltered and look like a filter measurement while doing it, and a
# hand built page address without the fingerprint would measure the silent fall
# back to page 1 at 200 and fast.


def sort_mode_names_of_the_package() -> tuple[str, ...]:
    """The keys of SORT_MODES, read out of the source of the package.

    Read and not repeated: a list of three words written down in this file
    would agree with itself on the day somebody adds a fourth name to the
    product, and the measuring tool would carry a heading over figures that are
    relevance all along.
    """
    tree = ast.parse(SEARCH_MODULE.read_text(encoding="utf-8"))
    tables = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == SORT_MODES_NAME
    ]
    assert len(tables) == 1, SORT_MODES_NAME
    table = tables[0].value
    assert isinstance(table, ast.Dict), SORT_MODES_NAME
    names: list[str] = []
    for key in table.keys:
        assert isinstance(key, ast.Constant), SORT_MODES_NAME
        assert isinstance(key.value, str), SORT_MODES_NAME
        names.append(key.value)
    return tuple(names)


@pytest.mark.skipif(shutil.which("sh") is None, reason="no POSIX shell on this machine")
@pytest.mark.parametrize("argument", ["pdf", "--help", "1"])
def test_the_filter_sort_tool_refuses_any_argument(tmp_path: Path, argument: str) -> None:
    """No argument at all, and the three that look most plausible least of all.

    A type group, a help switch and a block number are the three shapes a hand
    on the box would reach for, and all three are refused by name. The two
    blocks measure the same stock in the same warm up; a cut into two runs
    would put the figures of two stocks under one heading. The refusal falls
    before the first sudo, the first docker and the first curl, and before a
    raw file exists, which is what makes it checkable without a box.
    """
    answer = a_boxless_run(V12_FILTER_SORT, tmp_path, [argument])
    assert answer.returncode == 2, answer
    assert "Benutzung: 99c-filter-sortierung.sh" in answer.stderr
    assert "Ohne Argument" in answer.stderr
    assert answer.stdout == ""
    assert list(tmp_path.iterdir()) == []


def test_the_filter_sort_tool_knows_the_three_sort_names_and_no_fourth() -> None:
    """The tool cannot drift against the sort names of the product.

    The three names are read out of backend/src/findling/index/search.py and
    held against the one line the tool writes them down in. A fourth name in
    the tool is red, and so is a missing one: an unknown name falls back to
    relevance inside the product without saying so, so a row called after it
    would be relevance under a false heading, and a missing name would be a
    mode nobody measured on the one box that has the stock.
    """
    names = sort_mode_names_of_the_package()
    assert names == ("relevance", "newest", "oldest"), names

    text = V12_FILTER_SORT.read_text(encoding="utf-8")
    match = SORT_MODES_IN_THE_TOOL.search(text)
    assert match is not None, "the tool does not carry the one line its sort names live in"
    in_the_tool = tuple(match.group(1).split())
    assert in_the_tool == names, (in_the_tool, names)


def test_the_filter_sort_tool_pulls_the_next_link_instead_of_building_it() -> None:
    """A built address measures the fall back, not the paging.

    The result page hangs a cursor and a fingerprint on every paging step, and
    the fingerprint runs over the raw values of the address. A hand built
    address without it throws the visitor back to page 1 SILENTLY: the page
    answers 200, it is fast, and a pretty figure for a thing that never
    happened would end up in the protocol (13-08). So the tool names the markup
    of the next link and builds no address of its own beyond page 1, which is
    the only one that carries no position at all.

    Comment lines go before this gate looks, because the head of the file
    explains the rule and would otherwise be red at exactly the paragraph that
    exists to keep it green.
    """
    text = V12_FILTER_SORT.read_text(encoding="utf-8")
    assert NEXT_LINK_MARK in text
    code = "\n".join(the_two_halves_of(text))
    built = [line for line in code.splitlines() if BUILT_POSITION in line]
    assert built == [], built

    # The staged probe, because a gate whose only assertion is that today is
    # fine stays green when it dies.
    staged = 'adresse="$ADRESSE/apps/findling/?query=$BEGRIFF&' + BUILT_POSITION + '2"\n'
    staged_code = "\n".join(the_two_halves_of(staged))
    assert [line for line in staged_code.splitlines() if BUILT_POSITION in line]


def test_the_filter_sort_tool_keeps_its_abort_paths_below_the_pipeline() -> None:
    """Where an abort stands decides whether it is an abort at all.

    The same rule as for the two tools of plans 15-03 and 15-04, and the same
    reason: the return code of a pipeline that ends in tee belongs to tee, so
    an exit inside the block would leave the subshell only and the run would
    look green with its refusal printed in the raw file.

    exit 2 stands ABOVE the cut on purpose. A call with an argument disputes
    the cut of the whole tool, and a dispute must not write a raw file; the
    pipeline writes one.
    """
    text = V12_FILTER_SORT.read_text(encoding="utf-8")
    above, below = the_two_halves_of(text)
    assert below, "the file does not carry the tee pipeline this gate cuts at"
    for abort in FILTER_SORT_ABORTS:
        assert abort in below, abort
        assert abort not in above, abort
    assert "exit 2" in above

    # The staged probe, for the same reason as in the two gates above it.
    staged = f'    echo "es ging schief"\n    exit 34\n{PIPELINE_CUT}\nexit 35\n'
    staged_above, staged_below = the_two_halves_of(staged)
    assert "exit 34" in staged_above
    assert "exit 34" not in staged_below


def test_the_filter_sort_tool_never_calls_the_load_tool() -> None:
    """The load tool is calibrated and it asks a route that has no filters.

    scripts/ops/search_load.py drives the levels of step 6 and is the
    comparison key against the runs of v1.1, so it is neither changed nor
    pointed at a new question. It asks the OCS route, and the two OCS providers
    know neither types nor sort (13-12): a call from this block would measure
    unfiltered and say so nowhere, which is the one failure of step 6b that
    produces a plausible figure instead of an error (T-15-13).

    Its name may stand in the head of the tool, because a reader who wonders
    why the obvious tool is missing deserves the answer in the file. It may not
    stand anywhere a shell would read it.
    """
    text = V12_FILTER_SORT.read_text(encoding="utf-8")
    carrying = [line for line in text.splitlines() if LOAD_TOOL in line]
    assert carrying, LOAD_TOOL
    assert all(line.lstrip().startswith("#") for line in carrying), carrying


# The refusal paths and the gates of the image switch of block 13b. Plan 15-06.
#
# This is the one tool of the trip that destroys something: it runs
# unregister --rm-data, and on 07.09.2026 that switch removed the measuring
# volume of the wrong Nextcloud. Everything about it that can be held without a
# box is held here, before the box stands, because section 7.1 of the runbook
# says no tool is changed during the paid trip.


def the_three_parts_of(text: str) -> tuple[str, str, str]:
    """The code above the first pipeline, between the two, and below the second.

    The image switch carries two pipelines rather than one: phase A judges
    without touching anything and ends in a work file, phase B changes the box
    and ends in the raw file. Where an abort stands decides whether it is an
    abort at all AND whether it falls before or after the first destructive
    command, so this tool needs three parts where the others need two.

    Comment lines go first, for the reason the two part cutter above gives: the
    head of the file names every exit code while explaining it, so a gate that
    read the comments would be red at exactly the paragraph that exists to keep
    it green.
    """
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    vorlauf, erster, rest = code.partition(VORLAUF_CUT)
    if not erster:
        return code, "", ""
    mitte, zweiter, unten = rest.partition(PIPELINE_CUT)
    return vorlauf, mitte, unten if zweiter else ""


def lines_carrying(code: str, needle: str) -> list[int]:
    """The indexes of the code lines that carry a string, in the order they run."""
    return [index for index, line in enumerate(code.splitlines()) if needle in line]


def switches_that_run(code: str) -> list[int]:
    """The indexes of the code lines that really RUN unregister --rm-data.

    A line that only prints the name of the switch is not the switch. Both
    refusals of this tool quote it on stderr, because a diagnosis that does not
    name the command it refused is half a diagnosis, and counting those as
    occurrences would force a count in front of every error message.
    """
    return [
        index
        for index, line in enumerate(code.splitlines())
        if THE_DANGEROUS_SWITCH in line and not line.strip().startswith(("echo", "printf"))
    ]


def switches_without_their_count(code: str) -> list[int]:
    """Every run of the switch that has no count of the instances right above it."""
    counts = lines_carrying(code, THE_COUNT_BEFORE_RM_DATA)
    found: list[int] = []
    for switch in switches_that_run(code):
        above = [count for count in counts if count < switch]
        if not above or switch - max(above) > THE_COUNT_IS_IMMEDIATE:
            found.append(switch)
    return found


def aborts_of(part: str) -> set[str]:
    """Every exit of a part of the code, read line by line.

    Line by line rather than by substring: exit 2 is a substring of exit 29 and
    of exit 22, and a gate that read it as one would be green for a file that
    carries neither.
    """
    return {line.strip() for line in part.splitlines() if line.strip().startswith("exit ")}


@pytest.mark.skipif(shutil.which("sh") is None, reason="no POSIX shell on this machine")
@pytest.mark.parametrize("digest", [None, ""])
def test_the_image_switch_refuses_a_run_without_a_digest(tmp_path: Path, digest: str | None) -> None:
    """No digest, no run, no raw file, and no foreign call before that.

    The two shapes of nothing are the absent variable and the empty one, and
    both have to end the same way or the required input would be required in
    name only.

    The reason there is no default at all is the moving pointer. :dev moves
    with every green run of the image pipeline, and the path filter of
    docker.yml reaches into backend/**, so a new test file in this very
    directory moves the digest without changing a line of the image. A report
    that names :dev names no state, and a default in this variable would
    quietly decide what the trip measures.
    """
    answer = a_boxless_run(V12_IMAGE_SWITCH, tmp_path, [], umgebung={REQUIRED_DIGEST: digest})
    assert answer.returncode == 2, answer
    assert REQUIRED_DIGEST in answer.stderr
    assert "Benutzung:" in answer.stderr
    assert answer.stdout == ""
    assert list(tmp_path.iterdir()) == []


def test_the_image_switch_counts_the_nextclouds_before_every_rm_data() -> None:
    """The most dangerous line of the whole trip cannot stand without its count.

    On 07.09.2026 a second, hand rolled Nextcloud on the same docker daemon ran
    unregister --rm-data and took the volume of the FIRST one with it, because
    the volume name of an ExApp follows from its app id alone. The count exists
    to stop exactly that, and this gate holds its POSITION: every line that
    carries the switch has a CALL of the count above it, in the order the file
    runs. A second --rm-data added later without a count of its own turns this
    red, which is the case the gate is written for.

    The call and not the definition, because a file that defines the count and
    never runs it would otherwise pass. The pattern of the count is asserted
    against the driven fassung as well: the default was corrected at the box on
    09.09.2026 after it had counted 0 servers with exactly one running, and a
    successor that quietly carried a different pattern would count the hand
    rolled shape of 07.09. as absent.
    """
    text = V12_IMAGE_SWITCH.read_text(encoding="utf-8")
    code = "\n".join(the_three_parts_of(text))
    assert switches_that_run(code), THE_DANGEROUS_SWITCH
    assert lines_carrying(code, THE_COUNT_BEFORE_RM_DATA), THE_COUNT_BEFORE_RM_DATA
    assert switches_without_their_count(code) == []

    assert server_image_pattern(V12_IMAGE_SWITCH) == server_image_pattern(DRIVEN_IMAGE_SWITCH)

    # The staged probe, and it is the real file with the real mistake in it
    # rather than an invented sample: a second switch appended below everything
    # has a count somewhere above it and none immediately above it, which is
    # exactly the shape that would pass a gate asking only for presence.
    staged = code + '\nocc app_api:app:unregister "$APP_ID" --rm-data\n'
    assert switches_without_their_count(staged) != []


def test_the_image_switch_reads_the_hard_limit_out_of_the_cgroup() -> None:
    """A run that measures against 4 GB while it means 2 GiB measures nothing.

    A register throws the limit away, so it is set again afterwards, and it is
    read back OUT OF THE CGROUP and never out of the docker client. The client
    answers with what it was asked to do; the cgroup answers with what
    happened. Both fields are named, memory.max and memory.swap.max, because a
    limit without the swap field is no limit on a box that has swap.
    """
    text = V12_IMAGE_SWITCH.read_text(encoding="utf-8")
    code = "\n".join(the_three_parts_of(text))
    for name in (THE_CGROUP, "memory.max", "memory.swap.max", THE_HARD_LIMIT_IN_BYTES):
        assert name in code, name
    for forbidden in THE_LIMIT_OUT_OF_THE_CLIENT:
        assert forbidden not in code, forbidden


def test_the_image_switch_expects_zero_swap_out_of_the_cgroup() -> None:
    """The swap field of a 2g/2g update reads 0, and 0 is the correct machine.

    docker update --memory=2g --memory-swap=2g names a SUM, so the swap share
    of the cgroup is 0, and the v1.1 box recorded exactly that
    (2026-09-vergleichsmessung-m7g/rohdaten/90-bestand.txt: memory.swap.max=0
    next to memory.max=2147483648). The first version of this tool expected
    the hard limit in BOTH fields and would have refused every correct
    machine with 39; found on the paid box on 2026-09-20, fixed with the
    owner's word. This test pins the repaired semantics: an own expectation
    for the swap share, defaulting to 0, and no comparison of the swap
    reading against the hard limit.
    """
    text = V12_IMAGE_SWITCH.read_text(encoding="utf-8")
    code = "\n".join(the_three_parts_of(text))
    assert 'ERWARTETER_SWAP="${ERWARTETER_SWAP:-0}"' in code
    assert '"$gemessener_swap" = "$ERWARTETER_SWAP"' in code
    assert '"$gemessener_swap" = "$ERWARTETE_GRENZE"' not in code


def test_the_image_switch_calls_the_tree_hash_as_a_script() -> None:
    """The proof is called and not rebuilt, or it proves only itself.

    40b-baumhash.sh produced the comparison figures of the predecessor runs. A
    switch that rebuilt its arithmetic as a heredoc would compute something
    that looks the same and hold it against a number it did not produce, and a
    difference between the two would read as a difference in the image.

    The second half of the gate is the absence of an own computation over the
    working tree. The sha256sum that stays is the one INSIDE the image, over
    the int8 model file, and that is a reading of the image content rather than
    a tree hash of the checkout.
    """
    text = V12_IMAGE_SWITCH.read_text(encoding="utf-8")
    code = "\n".join(the_three_parts_of(text))
    assert THE_TREE_HASH_PROOF in code
    assert 'sh "$SKRIPTE/' + THE_TREE_HASH_PROOF + '"' in code
    for line in code.splitlines():
        if "sha256sum" not in line:
            continue
        for tree in ("$REPO", "backend/src", "/php"):
            assert tree not in line, line

    # The staged probe, for the same reason as in the gate above it.
    staged = 'find "$REPO/backend/src" -name "*.py" -exec sha256sum {} +'
    assert "sha256sum" in staged
    assert "$REPO" in staged


def test_the_image_switch_keeps_its_abort_paths_below_its_pipelines() -> None:
    """Where an abort stands decides whether it is an abort at all.

    The return code of a pipeline that ends in tee belongs to tee, so an exit
    inside a block would leave the subshell only, tee would end with nought,
    and the run would look green with its refusal printed in the raw file.

    This tool has two blocks and therefore three positions. The three refusals
    of phase A stand between the two cuts, which is after their readings and
    BEFORE the first command that changes anything on the box. The two of phase
    B stand below the second cut. exit 2 stands above both on purpose: a call
    without a digest disputes the measured object itself, and a dispute must
    not write a raw file, while a pipeline writes one.
    """
    text = V12_IMAGE_SWITCH.read_text(encoding="utf-8")
    vorlauf, mitte, unten = the_three_parts_of(text)
    assert mitte, "the file does not carry the first pipeline this gate cuts at"
    assert unten, "the file does not carry the second pipeline this gate cuts at"

    assert aborts_of(vorlauf) == {"exit 2"}
    assert aborts_of(mitte) == {"exit 36", "exit 37", "exit 38"}
    assert aborts_of(unten) == {"exit 36", "exit 37", "exit 39"}
    assert set(IMAGE_SWITCH_ABORTS) <= aborts_of(mitte) | aborts_of(unten)

    # The staged probe, because a gate whose only assertion is that today is
    # fine stays green when it dies.
    staged = "    exit 37\n" + VORLAUF_CUT + "\n    exit 38\n" + PIPELINE_CUT + "\nexit 39\n"
    staged_vorlauf, staged_mitte, staged_unten = the_three_parts_of(staged)
    assert aborts_of(staged_vorlauf) == {"exit 37"}
    assert aborts_of(staged_mitte) == {"exit 38"}
    assert aborts_of(staged_unten) == {"exit 39"}


def test_the_driven_image_switch_of_the_predecessor_stays_byte_identical() -> None:
    """A fassung that ran is part of the evidence, so it does not move.

    92-wechsel.sh drove the image switch of the follow up measurement and its
    raw data lie beside it. The successor of plan 15-06 is a new file in the
    run directory of v1.2 for exactly that reason, and this watchman is what
    turns that rule from an intention into a gate.
    """
    raw = DRIVEN_IMAGE_SWITCH.read_bytes()
    assert len(raw) == DRIVEN_IMAGE_SWITCH_BYTES, DRIVEN_FASSUNG_RULE
    assert hashlib.sha256(raw).hexdigest() == DRIVEN_IMAGE_SWITCH_SHA256, DRIVEN_FASSUNG_RULE

    # The mutation probe, after the pattern of the two watchmen above: what is
    # shown here is that THIS comparison separates THIS file from a file that
    # has drifted by a single character.
    assert hashlib.sha256(raw + b" ").hexdigest() != DRIVEN_IMAGE_SWITCH_SHA256
    assert hashlib.sha256(raw.replace(b"set -eu", b"set -e", 1)).hexdigest() != DRIVEN_IMAGE_SWITCH_SHA256


# The watchman over the eleven tools the trip took over. Plan 15-01.
#
# The three watchmen above hold a fassung that ran against its own past. This
# one holds a copy against its original, which is the same rule read from the
# other end: the copies drive the levels of this trip, and their figures are
# only comparable with the figures of v1.1 for as long as the two files are one
# file. There is no raw data beside them yet, and that is the point of putting
# the gate in before the box stands rather than after.


@pytest.mark.parametrize("name", COPIED_TOOLS, ids=COPIED_TOOLS)
def test_the_copied_tools_of_the_v12_run_are_byte_identical_to_their_original(name: str) -> None:
    """A copy carries the figures of its original with it, so it stays the same file.

    Both sides are asserted to exist before they are compared. A digest taken
    from a missing original would raise rather than judge, and a deleted
    original must not be able to make this gate quiet.
    """
    original = RUN_DIR / name
    copy = V12_RUN_DIR / name
    assert original.is_file(), original
    assert copy.is_file(), copy
    original_digest = hashlib.sha256(original.read_bytes()).hexdigest()
    copy_digest = hashlib.sha256(copy.read_bytes()).hexdigest()
    # DRIVEN_FASSUNG_RULE is the reason and it is handed over as the diagnosis:
    # a fassung that runs is part of the evidence, so a change belongs in a new
    # file in a new run directory and never inside this one.
    assert copy_digest == original_digest, DRIVEN_FASSUNG_RULE


def test_the_copy_watchman_fires_on_a_single_added_character() -> None:
    """A watchman whose only assertion is that today is fine stays green when it dies.

    Staged against the real bytes of the full run script rather than against an
    invented sample, for the same reason as the mutation probe of the driven
    fassung: what is shown here is that THIS comparison separates THIS pair of
    files from a pair that has drifted apart by a single character.
    """
    original = (RUN_DIR / "96-volllauf.sh").read_bytes()
    copy = (V12_RUN_DIR / "96-volllauf.sh").read_bytes()
    original_digest = hashlib.sha256(original).hexdigest()
    assert hashlib.sha256(copy).hexdigest() == original_digest
    assert hashlib.sha256(copy + b" ").hexdigest() != original_digest
    assert hashlib.sha256(copy.replace(b"set -eu", b"set -e", 1)).hexdigest() != original_digest


def test_the_run_directory_of_the_trip_carries_every_tool_the_measurement_order_names() -> None:
    """A tool the order names and the directory lacks is paid for in box time.

    Section 7 of docs/runbook-messbox.md names a tool for every one of its ten
    blocks, and the run directory of v1.2 held three of them before plan 15-01.
    A name enters this list in the commit that creates the file, never before
    it: a list that named a file which does not exist yet would be red for a
    reason that is not a finding. The rewarm tool of step 8 is in it since plan
    15-03, the baseload return tool of step 8b since plan 15-04, the filter and
    sort tool of step 6b since plan 15-05, and the image switch of block 13b
    since plan 15-06, because the files they name exist since those plans.
    """
    assert len(COPIED_TOOLS) == 11
    assert len(set(COPIED_TOOLS)) == len(COPIED_TOOLS)
    assert len(TOOLS_THE_MEASUREMENT_ORDER_NAMES) == 18
    missing = [name for name in TOOLS_THE_MEASUREMENT_ORDER_NAMES if not (V12_RUN_DIR / name).is_file()]
    assert missing == [], missing


# The watchmen over the six fassungen the paid trip of phase 15 drove. Plan 15-15.
#
# The three watchmen further up hold a fassung of an earlier trip against its
# own past, and the copy watchman holds a copy against its original. These six
# are the same rule applied to the run directory of v1.2 itself: the raw files
# of the trip lie beside these scripts, the box they ran on is gone, and from
# today a change inside one of them is a red test rather than a matter of good
# intentions.


@pytest.mark.parametrize("name", sorted(DRIVEN_V12_FASSUNGEN), ids=sorted(DRIVEN_V12_FASSUNGEN))
def test_the_driven_v12_fassung_stays_byte_identical(name: str) -> None:
    """A fassung that ran on the paid box is evidence, and evidence does not get edited.

    Every one of these six wrote a raw file in
    docs/measurements/2026-09-v12-messung/rohdaten/ between 20.09. and
    21.09.2026, and the report reads its figures out of those raw files. The
    box was taken down on 21.09.2026, so a figure that turns out to be a claim
    about a changed script cannot be measured again.
    """
    digest, size = DRIVEN_V12_FASSUNGEN[name]
    path = V12_RUN_DIR / name
    assert path.is_file(), path
    raw = path.read_bytes()
    # DRIVEN_FASSUNG_RULE is the reason and it is handed over as the diagnosis:
    # a fix belongs in a successor with a new number in a new run directory.
    assert len(raw) == size, DRIVEN_FASSUNG_RULE
    assert hashlib.sha256(raw).hexdigest() == digest, DRIVEN_FASSUNG_RULE


def test_the_watchman_of_the_driven_v12_fassungen_fires_on_a_single_added_byte() -> None:
    """A watchman whose only assertion is that today is fine stays green when it dies.

    Staged against the real bytes of all six rather than against an invented
    sample, after the pattern of the mutation probes above: what is shown here
    is that THESE digests separate THESE files from files that have drifted by
    a single character.
    """
    assert len(DRIVEN_V12_FASSUNGEN) == 6
    for name, (digest, size) in DRIVEN_V12_FASSUNGEN.items():
        raw = (V12_RUN_DIR / name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == digest
        assert len(raw + b" ") != size
        assert hashlib.sha256(raw + b" ").hexdigest() != digest
        assert hashlib.sha256(raw.replace(b"set -eu", b"set -e", 1)).hexdigest() != digest


def test_the_six_driven_v12_fassungen_are_the_ones_the_run_order_names() -> None:
    """The six are named by section 5 of 00-ablauf.md, and they are not the copies.

    The copy watchman of plan 15-01 holds eleven files that came over from the
    run directory of v1.1 unchanged; these six were written for this trip and
    have no original to be held against. The two sets must stay disjoint, or a
    file would be judged twice under two different rules.
    """
    assert set(DRIVEN_V12_FASSUNGEN).isdisjoint(COPIED_TOOLS)
    assert set(DRIVEN_V12_FASSUNGEN) <= set(TOOLS_THE_MEASUREMENT_ORDER_NAMES)
    # The stock probe is the only tool of the run directory that is neither a
    # copy nor one of the six: it ran inside the container as section 0 of the
    # language case fassung and carries no raw file of its own.
    assert STOCK_PROBE.name not in DRIVEN_V12_FASSUNGEN


# The watchmen over the two successor fassungen of auflage A1, plan 16-03.
#
# The six watchmen above keep the driven fassungen of the trip byte identical.
# These four keep the other half of the same rule: a fix of a driven fassung
# exists, it carries a new number in a new run directory, it names the file it
# follows and the finding it answers, and it holds the property that finding is
# about. Without the second pair a successor could point at its original and
# carry none of the fix.
#
# DRIVEN_V12_FASSUNGEN deliberately does NOT grow by these two files. Those six
# digests are the evidence of a paid trip; a seventh entry would freeze a
# fassung that never ran and put it on the same shelf as the ones that did.
#
# Addendum of 26.09.2026, plan 22-11: both successors ran, on the v1.3 trip
# (docs/measurements/2026-09-v13-messung, report section 6.14). They are now
# pinned in DRIVEN_SUCCESSOR_FASSUNGEN and still not in DRIVEN_V12_FASSUNGEN,
# because they ran on another trip than those six. Their head sentence stays
# byte for byte, which is what the two NOT_DRIVEN assertions below keep: it
# records the state at the time of writing, and removing it would itself be a
# change of a driven fassung.


@pytest.mark.parametrize("name", sorted(DRIVEN_SUCCESSOR_FASSUNGEN), ids=sorted(DRIVEN_SUCCESSOR_FASSUNGEN))
def test_the_driven_successor_fassung_stays_byte_identical(name: str) -> None:
    """92c and 99d ran on 26.09.2026, so from then on they are evidence as well.

    92c wrote 92c-wechsel-fehlschlag.txt (36) and 92c-wechsel.txt (0), 99d
    wrote 99d-filter-sortierung.txt and its repetition (0), all under
    docs/measurements/2026-09-v13-messung/rohdaten/. The box is gone.
    """
    digest, size = DRIVEN_SUCCESSOR_FASSUNGEN[name]
    path = SUCCESSOR_RUN_DIR / name
    assert path.is_file(), path
    raw = path.read_bytes()
    assert len(raw) == size, DRIVEN_FASSUNG_RULE
    assert hashlib.sha256(raw).hexdigest() == digest, DRIVEN_FASSUNG_RULE


def test_the_watchman_of_the_driven_successor_fassungen_fires_on_a_single_changed_byte(tmp_path: Path) -> None:
    """The mutation probe of the two pins, on copies in tmp_path and never on the files."""
    assert set(DRIVEN_SUCCESSOR_FASSUNGEN) == {SUCCESSOR_IMAGE_SWITCH.name, SUCCESSOR_FILTER_SORT.name}
    for name, (digest, size) in DRIVEN_SUCCESSOR_FASSUNGEN.items():
        copy = tmp_path / name
        shutil.copyfile(SUCCESSOR_RUN_DIR / name, copy)
        raw = copy.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == digest
        middle = len(raw) // 2
        with copy.open("wb") as handle:
            handle.write(raw[:middle] + bytes([raw[middle] ^ 0x01]) + raw[middle + 1 :])
        changed = copy.read_bytes()
        assert len(changed) == size
        assert hashlib.sha256(changed).hexdigest() != digest
        assert hashlib.sha256(raw + b" ").hexdigest() != digest


def test_the_driven_successor_fassungen_left_their_return_values_in_the_v13_raw_data() -> None:
    """The pins stand on raw lines, not on a claim: the run log names both return values."""
    log = (V13_RUN_DIR.parent / "rohdaten" / "00-lauf.txt").read_text(encoding="utf-8")
    assert "92c-fehlschlag-rueckgabewert 36 erwartet 36" in log
    assert "92c-regulaer-rueckgabewert 0 erwartet 0" in log
    assert "99d-wiederholung-rueckgabewert 0" in log
    assert "99d-umgebung FINDLING_LOAD_PASSWORD ungesetzt" in log
    report = (V13_RUN_DIR.parent / "README.md").read_text(encoding="utf-8")
    section = report[report.index("### 6.14 Gefahrene Fassungen") :]
    assert "26.09.2026" in section
    assert "`92c-wechsel.sh`" in section
    assert "`99d-filter-sortierung.sh`" in section


def test_the_successor_of_the_image_switch_points_at_the_driven_fassung_and_lives_beside_it() -> None:
    """92c names 92b with its full path, names L-03, and keeps its head sentence byte for byte."""
    text = SUCCESSOR_IMAGE_SWITCH.read_text(encoding="utf-8")
    assert "docs/measurements/2026-09-v12-messung/skripte/92b-wechsel.sh" in text
    assert "L-03" in text
    assert SUCCESSOR_IMAGE_SWITCH.parent != V12_IMAGE_SWITCH.parent
    # The sentence of pitfall 7, in the file itself and not only in a summary:
    # a raw file is read on its own, and so is a script.
    assert NOT_DRIVEN in text


def test_the_successor_of_the_image_switch_checks_the_occ_return_before_the_filter() -> None:
    """The fix of L-03 is an order of steps, so the order is what is asserted.

    Run 1 of the trip ended with nought without having registered anything: the
    call stood in the block whose output runs through tee, the return value of a
    pipeline belongs to its last command, and sh knows no pipefail. So the call
    writes into a file of its own, the return value is checked immediately after
    it, and only then does the output run into the raw file.
    """
    text = SUCCESSOR_IMAGE_SWITCH.read_text(encoding="utf-8")
    aufruf = text.index('occ app_api:app:register "$APP_ID" "$DAEMON"')
    geprueft = text.index("register_status=$?")
    gefiltert = text.index('cat "$registerlog"')
    gemerkt = text.index(': >"$WORK/registrierung-fehlt"')
    verweigert = text.index('if [ -f "$WORK/registrierung-fehlt" ]; then')
    assert aufruf < geprueft < gefiltert < gemerkt < verweigert
    # The call itself carries no pipe: it redirects into the file instead.
    zeilen = [line for line in text.splitlines() if "occ app_api:app:register" in line]
    assert len(zeilen) == 1, zeilen
    assert "|" not in zeilen[0], zeilen[0]
    assert '--wait-finish >"$registerlog" 2>&1' in text
    # The refusal below the pipeline carries the abort code of that spot, which
    # is the one 92b already gave a container on a foreign image identity: what
    # would be measured is a state the tree hash never covered.
    block = text[verweigert : text.index("\nfi\n", verweigert)]
    assert "exit 36" in block


def test_the_successor_of_the_filter_sort_tool_points_at_the_driven_fassung_and_lives_beside_it() -> None:
    """99d names 99c with its full path, names L-04, and keeps its head sentence byte for byte."""
    text = SUCCESSOR_FILTER_SORT.read_text(encoding="utf-8")
    assert "docs/measurements/2026-09-v12-messung/skripte/99c-filter-sortierung.sh" in text
    assert "L-04" in text
    assert SUCCESSOR_FILTER_SORT.parent != V12_FILTER_SORT.parent
    assert NOT_DRIVEN in text


def test_the_successor_of_the_filter_sort_tool_reads_the_password_out_of_the_password_file() -> None:
    """The environment stays the first source, and it is no longer the only one.

    L-04 is a break of uniformity and not a security defect: the environment is
    the permitted shape of V14. What 99c lacked was the second way the rest of
    the tools of that run directory go, so a run that had deposited the file and
    left the variable unset logged in as nobody and measured the login page.
    """
    text = SUCCESSOR_FILTER_SORT.read_text(encoding="utf-8")
    # The path variable is the one 98c-sprachfaelle.sh of the same trip carries.
    assert PWFILE_DEFAULT in text
    assert PWFILE_DEFAULT in V12_LANGUAGE_CASES.read_text(encoding="utf-8")
    # The driven fassung knows neither the variable nor the file, which is the
    # finding, and this assertion is what keeps the two files apart.
    assert PWFILE_DEFAULT not in V12_FILTER_SORT.read_text(encoding="utf-8")
    umgebung = text.index(ENVIRONMENT_FIRST)
    datei = text.index(PWFILE_READ)
    assert umgebung < datei
    # An empty field after both sources is a refusal and not a run: the field is
    # asked twice, once to reach the file and once to decide.
    assert text.count('if [ ! -s "$PWFELD" ]; then') == 2
    assert "exit 2" in text[datei:]


# --- the soak tooling of the 24 h team folder run (plan 47-14, MESS-11) ---------
#
# teamfolder_soak.sh only writes raw series and soak_digest.py is the one reader
# that judges them, against thresholds that stand in the report BEFORE the run.
# The gate below holds three promises: the collector keeps the house rules of
# scripts/ops and times every single query (lesson of the box measurements), the
# digest names the report its constants come from, and the digest is falsifiable:
# a staged quiet day is met, and a staged dataset that carries the loop of #64
# (missing > 0) and a monotone RSS slope is missed. That last pair is the
# positive control the owner rules demand of every new gate (B8).

OPS_DIR_47 = Path(__file__).resolve().parents[2] / "scripts" / "ops"
SOAK_SCRIPT = OPS_DIR_47 / "teamfolder_soak.sh"
SOAK_DIGEST = OPS_DIR_47 / "soak_digest.py"
SOAK_REPORT = "docs/measurements/2026-12-dauerlauf-teamfolders/README.md"
SOAK_BASE = 1_764_800_000  # an arbitrary fixed epoch, so the staged series are stable


def test_the_soak_collector_keeps_the_house_rules_of_the_ops_scripts() -> None:
    """Shebang, no dash, no carriage return, no shape of one machine, and the sampler."""
    raw = SOAK_SCRIPT.read_bytes()
    text = raw.decode("utf-8")
    assert text.startswith("#!/bin/sh\n")
    assert carriage_returns_in(raw) == 0
    assert dashes_in(text) == []
    assert machine_shapes_in_code(text) == []
    # The memory series comes out of the existing sampler, never out of the
    # docker client (artifact promise of plan 47-14).
    assert "rss_sampler.sh" in text


def test_the_soak_collector_times_every_single_query() -> None:
    """Every docker and curl call of a sampling function carries its own timeout.

    One hanging call during a 24 h run must lose that sample and not the night;
    the rule comes from the box measurement lesson of 01.12.2026.
    """
    lines = SOAK_SCRIPT.read_text(encoding="utf-8").splitlines()
    queries = [
        line
        for line in lines
        if ("docker exec" in line or "docker logs" in line or "docker inspect" in line or "curl " in line)
        and not line.lstrip().startswith("#")
    ]
    assert queries, "the collector carries no query at all, so it collects nothing"
    for line in queries:
        assert "timeout" in line, f"a query without its own timeout: {line.strip()}"


def test_the_soak_collector_writes_counts_and_never_a_zero_for_a_failed_sample() -> None:
    """A missed sample is a missing line. The guard is the emptiness check."""
    text = SOAK_SCRIPT.read_text(encoding="utf-8")
    guard = 'if [ -n "${rx}" ] && [ -n "${wb}" ] && [ -n "${db}" ]; then'
    assert guard in text


@pytest.mark.skipif(shutil.which("sh") is None, reason="no POSIX shell on this machine")
def test_the_soak_collector_refuses_to_run_without_its_inputs(tmp_path: Path) -> None:
    """No arguments is usage, and a missing required variable is named, not guessed."""
    shell = shutil.which("sh")
    assert shell is not None
    environment = {key: value for key, value in os.environ.items() if not key.startswith(("SOAK_", "EXAPP_"))}
    bare = subprocess.run(  # noqa: S603 - an argument list, never a shell
        [shell, SOAK_SCRIPT.as_posix()],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
        env=environment,
    )
    assert bare.returncode == 2, bare.stderr
    assert "usage" in bare.stderr
    unarmed = subprocess.run(  # noqa: S603 - an argument list, never a shell
        [shell, SOAK_SCRIPT.as_posix(), "a-container", (tmp_path / "out").as_posix()],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
        env=environment,
    )
    assert unarmed.returncode != 0
    assert "SOAK_RSS_CMD" in unarmed.stderr


def test_the_soak_digest_names_the_report_its_thresholds_come_from() -> None:
    """Every constant points at the report, so a silent change of one is a drift."""
    text = SOAK_DIGEST.read_text(encoding="utf-8")
    assert SOAK_REPORT in text
    assert "Threshold constants" in text
    assert carriage_returns_in(SOAK_DIGEST.read_bytes()) == 0
    assert dashes_in(text) == []
    assert machine_shapes_in_code(text) == []


def iso_of(epoch: int) -> str:
    return datetime.datetime.fromtimestamp(epoch, datetime.UTC).strftime("%Y-%m-%dT%H:%M:%S") + ".000000000Z"


def a_soak_dataset(root: Path, *, missing: int, rss_step: int) -> Path:
    """24 staged hours: twelve rounds, hourly tombstone counts, flat or rising anon.

    missing and rss_step are the two dials of the positive control: 0 and 0 is
    the quiet day the candidate owes, anything above shows the loop of #64 and a
    leak shaped memory curve, and the digest has to call both missed.
    """
    root.mkdir(parents=True, exist_ok=True)
    log_lines: list[str] = []
    for round_number in range(12):
        stamp = SOAK_BASE + (round_number + 1) * 7200
        for mount in range(10):
            log_lines.append(
                f"{iso_of(stamp - 60)} INFO reconcile mount done, storage=1 root={131 + mount} "
                f"seen=3 unchanged=3 stale=0 missing={missing // 10} checked=0"
            )
        log_lines.append(
            f"{iso_of(stamp)} INFO reconcile round walked, mounts=10 slices=10 seen=30 "
            f"unchanged=30 stale=0 missing={missing} given_up=0 checked={missing} blocked=0"
        )
        log_lines.append(
            f"{iso_of(stamp + 60)} INFO pass finished, claimed={missing} indexed=0 "
            f"skipped=0 failed=0 unchanged=0 committed={missing}"
        )
    (root / "log-lines.txt").write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    tombstones = ["epoch,count"]
    tombstones += [f"{SOAK_BASE + hour * 3600},{0 if missing == 0 else min(hour, 30)}" for hour in range(25)]
    (root / "tombstones.csv").write_text("\n".join(tombstones) + "\n", encoding="utf-8")

    net_io = ["epoch,rx_bytes,io_wbytes,state_db_bytes"]
    rss = ["findling-rss timestamp,anon,file,slab,current,peak"]
    anon = 300 * 1024 * 1024
    for sample in range(145):  # every ten minutes over 24 h
        stamp = SOAK_BASE + sample * 600
        rx = 1_000_000 + sample * 80_000  # under one MB per two hour round
        wbytes = sample * 100_000  # about 167 bytes per second
        net_io.append(f"{stamp},{rx},{wbytes},1000000")
        wobble = 1_000_000 if sample % 2 else 0  # a flat curve still wobbles
        rss.append(f"findling-rss {stamp},{anon + sample * rss_step + wobble},0,0,0,0")
    (root / "net-io.csv").write_text("\n".join(net_io) + "\n", encoding="utf-8")
    (root / "rss-backend.csv").write_text("\n".join(rss) + "\n", encoding="utf-8")
    return root


def a_digest_run(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - an argument list, never a shell
        [sys.executable, SOAK_DIGEST.as_posix(), *arguments],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )


def test_the_soak_digest_calls_a_quiet_day_met(tmp_path: Path) -> None:
    """All eight thresholds of the window on the staged quiet day, exit 0."""
    directory = a_soak_dataset(tmp_path / "quiet", missing=0, rss_step=0)
    answer = a_digest_run(directory.as_posix(), "--window-start", iso_of(SOAK_BASE)[:19] + "Z")
    assert answer.returncode == 0, answer.stdout + answer.stderr
    verdicts = [line for line in answer.stdout.splitlines() if line.startswith("T")]
    assert len(verdicts) == 8, answer.stdout
    assert all(": met (" in line for line in verdicts), answer.stdout


def test_the_soak_digest_flags_the_loop_and_the_rss_slope(tmp_path: Path) -> None:
    """The positive control of B8: a dataset with the defect is missed, not met.

    missing > 0 without a planned deletion is the loop of #64, a strictly rising
    anon series is the leak shape of the reporter, and a digest that lets either
    through would make the whole 24 h run a rubber stamp.
    """
    directory = a_soak_dataset(tmp_path / "loop", missing=30, rss_step=2_000_000)
    answer = a_digest_run(directory.as_posix(), "--window-start", iso_of(SOAK_BASE)[:19] + "Z")
    assert answer.returncode == 1, answer.stdout + answer.stderr
    assert "T1 missing: missed (" in answer.stdout
    assert "T7 RSS anon: missed (" in answer.stdout
    assert "T8 doc-keys checked: missed (" in answer.stdout


def test_the_soak_digest_refuses_a_directory_that_is_not_there(tmp_path: Path) -> None:
    """A directory without data is an error and never a met verdict."""
    answer = a_digest_run((tmp_path / "nothing").as_posix())
    assert answer.returncode == 2
    assert "not a directory" in answer.stderr


def a_heal_dataset(root: Path) -> Path:
    """A healing phase: one round that works off the damage, then two calm ones."""
    root.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for round_number, (missing, stale, indexed) in enumerate([(5, 5, 5), (0, 0, 0), (0, 0, 0)]):
        stamp = SOAK_BASE + (round_number + 1) * 7200
        for mount in range(10):
            lines.append(
                f"{iso_of(stamp - 60)} INFO reconcile mount done, storage=1 root={131 + mount} "
                f"seen=3 unchanged=3 stale={stale // 5} missing={missing // 5} checked=0"
            )
        lines.append(
            f"{iso_of(stamp)} INFO reconcile round walked, mounts=10 slices=10 seen=30 "
            f"unchanged=25 stale={stale} missing={missing} given_up=0 checked={missing} blocked=0"
        )
        lines.append(
            f"{iso_of(stamp + 60)} INFO pass finished, claimed={indexed} indexed={indexed} "
            f"skipped=0 failed=0 unchanged=0 committed={indexed}"
        )
    (root / "log-lines.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return root


def test_the_soak_digest_finds_the_end_of_the_healing_phase(tmp_path: Path) -> None:
    """Two calm rounds in a row end the healing, within the indexed budget."""
    directory = a_heal_dataset(tmp_path / "heal")
    answer = a_digest_run(directory.as_posix(), "--phase", "heal", "--heal-budget", "5")
    assert answer.returncode == 0, answer.stdout + answer.stderr
    assert "H1 indexed budget: met (" in answer.stdout
    assert "H2 given_up: met (" in answer.stdout
    assert "H3 end criterion: met (" in answer.stdout


def test_the_soak_digest_calls_a_blown_healing_budget_missed(tmp_path: Path) -> None:
    """One re-extraction above the counted damage is a finding, not noise."""
    directory = a_heal_dataset(tmp_path / "heal-over")
    answer = a_digest_run(directory.as_posix(), "--phase", "heal", "--heal-budget", "4")
    assert answer.returncode == 1, answer.stdout + answer.stderr
    assert "H1 indexed budget: missed (" in answer.stdout
