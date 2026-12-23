"""Gate C: the prohibitions of the phase 4 design contract, as far as text can judge them.

The contract in ``.planning/phases/04-admin-sichtbarkeit-und-diagnose/04-UI-SPEC.md``
ends in a list of prohibitions, and most of them are decisions a reader has to
keep in mind. A few are not: they are the presence or absence of a literal
string in one of six files, and those are the ones this gate holds. No markup
built from a string in the script, no unescaped printing in the template, no
inline script, no literal colour in the stylesheet, no removed focus ring, no
dash that is not a hyphen, no emoji, and none of the five Nextcloud APIs the
contract retired.

Six files and not three since plan 09-06. The result page of phase 9 brought a
template, a stylesheet and a script of its own, and the prohibitions marked
**[G]** in ``09-UI-SPEC.md`` are the same ones with two additions of their own,
so the three new files are judged by the same scanners rather than by a fourth
gate. What did not travel with them are the special tests of the administration
page, and the reason is written where the list of sources is.

Two agreements between the halves of the page are held here as well, and they
are not prohibitions but pairs: the second coverage figure (D-16) and the state
of the embedding engine (plan 07-04). Both are rendered once server side and
rewritten on every poll, so a half that loses one of them produces no error at
all. It produces a line that never moves, or one that changes its wording three
seconds after the page opened with nothing having happened.

**Why a Python gate over PHP, CSS and JavaScript sources.** There is no PHP and
no npm on the development machine and none in this repository; the PHP side is
checked with ``php -l`` inside a container and nothing else, and there is no
JavaScript tooling at all, because the design contract forbids a build step in
the companion app. A textual gate that runs is worth more than the perfect
check that does not exist. This is the same shape as Gate A in
``test_readonly_gate.py`` and Gate B in ``test_php_trust_boundary.py``: read the
sources, judge them, name the file and the reason on every finding.

Two self tests against text samples belong to that shape and are not
decoration. A gate whose only assertion is "the current tree is clean" stays
green on the day somebody deletes its body, so both a clean sample and a dirty
one are staged here and the gate has to tell them apart.

**One scan that is not about the six files.** Since phase 9 this file also
reads every PHP source of the companion app for a single interface name,
``IInAppSearch``. It is not a prohibition of the page contract but of the app,
it has no file of its own to live in, and it is the same kind of check: a
literal string that must not appear. It is written here rather than in a fourth
gate for that reason, with its own anti vacuity clause, because a scan over zero
files reports zero findings and looks exactly like a clean tree.

**What this gate does not claim.** It says nothing about how the page looks, how
it reads or whether the spacing follows the grid. Those are the six dimensions
the design checker signed off on, and they are judged by a human looking at the
page in light, dark and high contrast. This file only makes sure the handful of
mechanically checkable prohibitions cannot come back unnoticed.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from pathlib import Path

import pytest

from findling import guard, precision, probe
from findling.api.status import PROFILE_VALUE_KEYS, GuardReport
from findling.config import (
    PROFILE_PERFORMANCE_OCR_SLOTS_MAX,
    PROFILE_STANDARD_OCR_SLOTS_MAX,
    SUGGEST_PERFORMANCE_CORES,
    SUGGEST_PERFORMANCE_MEMORY_BYTES,
    SUGGEST_STANDARD_CORES,
    SUGGEST_STANDARD_MEMORY_BYTES,
)
from findling.embed.engine import ENGINE_STATES
from findling.embed.weights import FP32_BYTES
from findling.worker import reconcile

REPO_ROOT = Path(__file__).resolve().parents[2]

TEMPLATE = REPO_ROOT / "php" / "templates" / "admin.php"
STYLESHEET = REPO_ROOT / "php" / "css" / "admin.css"
SCRIPT = REPO_ROOT / "php" / "js" / "admin.js"

# The same three files of the result page of phase 9. They are judged by the
# same scanners and by nothing else: the prohibitions marked [G] in the
# 09-UI-SPEC are the ones of the phase 4 contract plus two spellings of built
# markup, and everything beyond them is the human sight check over there as
# much as it is here.
PAGE_TEMPLATE = REPO_ROOT / "php" / "templates" / "search.php"
PAGE_STYLESHEET = REPO_ROOT / "php" / "css" / "search.css"
PAGE_SCRIPT = REPO_ROOT / "php" / "js" / "search.js"

# The two hand written translation catalogues and the two PHP files that decide
# what the error list of the page can say. They are not part of the three files
# the prohibitions above are scanned in; the tests at the bottom read them for
# the two agreements this app has no tooling to enforce (IN-02 and DI-04-03).
L10N_JSON = REPO_ROOT / "php" / "l10n" / "de.json"
L10N_JS = REPO_ROOT / "php" / "l10n" / "de.js"

# The second German language code, and why the app ships the same words twice.
#
# Nextcloud treats ``de`` and ``de_DE`` as two languages and offers both in the
# personal settings: ``core/l10n/`` carries a catalogue for each of them. An app
# that ships only ``de`` is therefore untranslated for everybody who picked the
# other one, and that was this app until 09.09.2026: acceptance probe 20 of
# phase 9 found the result page and the administration page in English for a
# user on ``de_DE``, which is the entry the instance had set by default.
#
# The two codes are the informal and the formal address, du and Sie. Every
# sentence of this catalogue is written in the Sie form ("Grenzen Sie die Suche
# ein", "Versuchen Sie ein anderes Wort"), so its words belong under ``de_DE``
# and are at worst a shade too polite under ``de``. Writing a second, informal
# catalogue would be a translation round nobody asked for, and half of it would
# drift within a phase; the same argument that parks the French catalogue in
# docs/l10n-french.md rather than translating 24 of 174 strings.
#
# Hence: the same words under both codes, and a gate that holds the sameness
# instead of a comment that asks for it. Whoever wants to tell du from Sie later
# changes this test on purpose, which is the right amount of friction.
L10N_DE_DE_JSON = REPO_ROOT / "php" / "l10n" / "de_DE.json"
L10N_DE_DE_JS = REPO_ROOT / "php" / "l10n" / "de_DE.js"

# The third language, since plan 11-08. It is one language and not two codes, so
# it brings two files and not four: French knows no split between du and Sie,
# and ``fr_CA`` is not shipped. Both files are cast mechanically from the table
# in ``docs/l10n-french.md``, which the owner read and accepted on 11.09.2026.
L10N_FR_JSON = REPO_ROOT / "php" / "l10n" / "fr.json"
L10N_FR_JS = REPO_ROOT / "php" / "l10n" / "fr.js"

# The fourth language, since plan 20-04, and the first of the four that
# milestone v1.3 adds. Two files and not four, for the same reason as French:
# one language, one code. The code is ``es`` and not ``es_ES`` because that is
# the code the core carries for plain Spanish, and a catalogue under a code the
# core does not know is a file Nextcloud never opens.
#
# The core ships ``es_EC`` and ``es_MX`` next to ``es``; Findling deliberately
# ships neither, by the same decision that parks ``fr_CA``. A user on Spanish
# (Mexico) therefore sees Findling in English, and the three reasons for that
# are written out in section 2 of docs/l10n-catalogues.md, where the next reader
# finds an argument to refute rather than a forgotten file to suspect.
#
# The wordings are cast from the table in docs/l10n-spanish.md. That document
# carries a dated reservation and says in so many words that no native speaker
# has read them: machine translation plus the open community review of the app
# store, which is the accepted process E-17-5 and not an oversight. Both l10n
# files of this language are cast from the same table in one pass.
L10N_ES_JSON = REPO_ROOT / "php" / "l10n" / "es.json"
L10N_ES_JS = REPO_ROOT / "php" / "l10n" / "es.js"

# The fifth language, since plan 20-05, and the second of the four of milestone
# v1.3. Two files and not four, for the reason French and Spanish give: one
# language, one code.
#
# ``it`` carries no regional variant, and that is a finding and not an omission.
# The core of Nextcloud 34 and 35 ships ``es``, ``es_EC`` and ``es_MX`` next to
# each other and ``pt_PT`` next to ``pt_BR``, but for Italian it ships ``it.json``
# and ``it.js`` and nothing else; the directory listing is section 1 of
# docs/l10n-catalogues.md. So there is no variant to decide against here, while
# Spanish needed the decision written out in section 2 of that document and
# Portuguese needs two codes in plan 20-07. A catalogue under a code the core
# does not know is a file Nextcloud never opens.
#
# The wordings are cast from the table in docs/l10n-italian.md. That document
# carries a dated reservation and says in so many words that no native speaker
# has read them: machine translation plus the open community review of the app
# store, which is the accepted process E-17-5 and not an oversight. Both l10n
# files of this language are cast from the same table in one pass, which is why
# the gate below can compare them as two halves of one object.
L10N_IT_JSON = REPO_ROOT / "php" / "l10n" / "it.json"
L10N_IT_JS = REPO_ROOT / "php" / "l10n" / "it.js"

# The sixth language, since plan 20-05, and the third of the four of milestone
# v1.3. Two files and not four, for the reason French, Spanish and Italian give:
# one language, one code. The core of Nextcloud 34 and 35 ships ``nl.json`` and
# ``nl.js`` and no regional variant next to them, so ``nl_BE`` is not a decision
# this file had to take; the directory listing is section 1 of
# docs/l10n-catalogues.md.
#
# Dutch is the one language of this tree where two things are true at once that
# look like a contradiction, and both of them are written out here rather than
# discovered later:
#
#   * **Dutch carries two plural forms and not three.** ``FORM_COUNT_OF["nl"]``
#     is 2, next to the 3 of Spanish, Italian and both Portuguese codes. The five
#     plural values of nl.json therefore carry two forms each, cast from fr.json
#     and deliberately not from es.json. A third form would be an entry the rule
#     ``nplurals=2`` never addresses, so the browser would ask for an index the
#     rule cannot produce.
#   * **The Dutch rule is character for character the German one.**
#     ``nplurals=2; plural=(n != 1);`` stands in core/l10n/de.json and in
#     core/l10n/nl.json alike, measured on both instances of the version window
#     and written down in section 3 of docs/l10n-catalogues.md. It is taken from
#     the Dutch core file and not copied out of our German catalogue; that the
#     two results are equal is a property of the two languages.
#
# The second point is the reason ``scan_plural_rule`` judges per language code
# since plan 20-02 and no longer says "this file carries the German rule" without
# asking which language the file belongs to. It reports nothing for ``nl`` with
# this string and two findings for ``es`` with the same string, and that is the
# intended behaviour and not a hole in the scanner. Whoever reads this paragraph
# later should not start repairing it.
#
# The wordings are cast from the table in docs/l10n-dutch.md. That document
# carries a dated reservation and says in so many words that no native speaker
# has read them: machine translation plus the open community review of the app
# store, which is the accepted process E-17-5 and not an oversight. Both l10n
# files of this language are cast from the same table in one pass.
L10N_NL_JSON = REPO_ROOT / "php" / "l10n" / "nl.json"
L10N_NL_JS = REPO_ROOT / "php" / "l10n" / "nl.js"

# The seventh language, since plan 20-07, and the fourth of the four of
# milestone v1.3. It is the one language of this tree that brings two codes
# without being one language written twice, so three things are written out
# here rather than guessed later.
#
# **Why the code is ``pt_PT`` and not ``pt``.** Nextcloud builds the catalogue
# file name from the language code without any shortening:
# ``getL10nFilesForApp`` appends ``.json`` to the code, and ``validateLanguage``
# checks every step again with ``languageExists``. Nowhere is ``pt_PT`` cut back
# to ``pt``. That is not read out of the source but asked of a running instance,
# and the answer of 25.09.2026 stands in section 1 of docs/l10n-catalogues.md:
# with a real ``php/l10n/pt.json`` lying next to it, a user on ``pt_PT`` still
# resolved to ``en``. And nobody can stand on ``pt`` either, because
# ``core/l10n/`` of Nextcloud 34 and 35 ships ``pt_PT`` and ``pt_BR`` and no
# ``pt`` at all. A ``pt.json`` would therefore be a file that passes every gate
# in here and that no user ever opens, which is why this plan is forbidden from
# writing one.
#
# **Why ``pt_BR`` will not be a copy of this file.** Plan 20-08 adds the second
# Portuguese code, and it adds its own wordings. This is the explicit opposite
# of the ``de``/``de_DE`` pair one paragraph further up, whose text equality is
# argued there and held by a gate: German has two codes for one set of words,
# Portuguese has two codes for two sets of words. ``ficheiro`` against
# ``arquivo``, ``utilizador`` against ``usuário``, ``ecrã`` against ``tela``,
# ``a transferir`` against ``baixando``. So there is deliberately **no** text
# equality gate for ``pt_PT`` against ``pt_BR`` in this file, and building one
# later would freeze one of the two varieties in the wrong words. The positive
# counterpart, a gate over the named differences, belongs to plan 20-08, when
# the second file exists to compare against.
#
# The wordings are cast from the table in docs/l10n-portuguese.md. That document
# carries a dated reservation and says in so many words that no native speaker
# has read them: machine translation plus the open community review of the app
# store, which is the accepted process E-17-5 and not an oversight. Both l10n
# files of this language are cast from the same table in one pass. Its table
# carries three columns today and four after plan 20-08; the missing column is
# announced above it rather than left empty, because an empty cell looks like a
# forgotten translation.
L10N_PT_PT_JSON = REPO_ROOT / "php" / "l10n" / "pt_PT.json"
L10N_PT_PT_JS = REPO_ROOT / "php" / "l10n" / "pt_PT.js"

# The eighth language code, since plan 20-08, and the second half of the
# Portuguese pair. It closes the ten new files of milestone v1.3, so the tuple
# below carries sixteen entries, eight language codes and one key set.
#
# **Written and not copied.** The paragraph above ``L10N_PT_PT_JSON`` says why
# this file is not a copy of pt_PT.json, and this one says what that costs:
# pt_BR.json was cast from its own column of docs/l10n-portuguese.md, not from
# pt_PT.json with a search and replace over it. A copy that is reworked later
# drags along exactly the words that ought to differ, because nobody notices
# them while reading. ``arquivo`` where Portugal says ``ficheiro``, ``usuário``
# where it says ``utilizador``, ``senha``, ``lixeira``, ``planilhas``,
# ``contêiner``, and the gerund (``está respondendo``) where Portugal writes
# ``está a responder``. Where the two varieties agree, the values agree too,
# and that is correct and not a shortcut: 72 of 202 values are equal, measured
# on 25.09.2026, and none of them was made different to reach a number.
#
# **The plural values do not follow the core file.** ``core/l10n/pt_BR.json``
# puts the million form on index 1, so PHP renders ``2 de resultados`` for the
# core's own keys. Findling writes form 1 and form 2 as the same ordinary
# plural, like every other three form language of this tree, for the reason
# given in section 4 of docs/l10n-catalogues.md: none of the five plural keys
# (minutes, hours, days, further hits, seconds of a claim) ever counts a
# million.
#
# The gate that holds the difference to pt_PT is
# ``PORTUGUESE_WORDINGS_THAT_MUST_DIFFER`` further down. The wordings carry a
# dated reservation of their own in docs/l10n-portuguese.md, separate from the
# one of pt_PT, because they were made on a different occasion: machine
# translation plus the open community review of the app store, the accepted
# process E-17-5, and no native speaker has read them.
L10N_PT_BR_JSON = REPO_ROOT / "php" / "l10n" / "pt_BR.json"
L10N_PT_BR_JS = REPO_ROOT / "php" / "l10n" / "pt_BR.js"

# The ninth language code, Traditional Chinese as written in Taiwan (issue #53).
# Two files and not eight, and each of the three codes it leaves out is a
# decision rather than a forgotten file:
#
#   * **``zh_TW`` and not ``zh``.** The core of Nextcloud 34 and 35 ships
#     ``zh_CN``, ``zh_HK`` and ``zh_TW`` and no plain ``zh``, read on 15.11.2026
#     out of ``core/l10n/`` of 34.0.5 and 35.0.2. By the mechanism section 1 of
#     docs/l10n-catalogues.md measured for ``pt``, a ``zh.json`` would be a file
#     nobody can stand on.
#   * **No ``zh_HK``.** Hong Kong writes Traditional characters too, but with
#     its own vocabulary in exactly the words of this page (``檔案`` and
#     ``文件`` are used differently, and so are ``伺服器``, ``設定`` and
#     ``使用者`` in places). Shipping the Taiwanese words under the Hong Kong
#     code would be the copy that the Portuguese paragraph above refuses.
#   * **No ``zh_CN``.** Simplified Chinese is a different script and a
#     different vocabulary, not a spelling variant: a conversion would be a
#     second translation that nobody has read.
#
# Chinese has no grammatical plural, so ``FORM_COUNT_OF["zh_TW"]`` is 1 and the
# five plural values carry one form each. That is the rule the core itself
# ships for this code, ``nplurals=1; plural=0;``, and PHP and the browser both
# return that one form for every count; both are measured, the rule in section
# 3 and the forms in the addendum at the end of section 5 of
# docs/l10n-catalogues.md.
#
# The wordings are cast from the table in docs/l10n-chinese.md. Unlike the four
# languages of milestone v1.3 they are not left to the community review alone:
# the contributor who proposed them is a native speaker and reads every row
# before the pull request is opened. The document carries the state of that
# review with its date.
L10N_ZH_TW_JSON = REPO_ROOT / "php" / "l10n" / "zh_TW.json"
L10N_ZH_TW_JS = REPO_ROOT / "php" / "l10n" / "zh_TW.js"

# All catalogues in the order the gates below name them. Held as one tuple so
# that the next file is added in one place and every gate sees it.
L10N_CATALOGUES = (
    L10N_JSON,
    L10N_JS,
    L10N_DE_DE_JSON,
    L10N_DE_DE_JS,
    L10N_FR_JSON,
    L10N_FR_JS,
    L10N_ES_JSON,
    L10N_ES_JS,
    L10N_IT_JSON,
    L10N_IT_JS,
    L10N_NL_JSON,
    L10N_NL_JS,
    L10N_PT_PT_JSON,
    L10N_PT_PT_JS,
    L10N_PT_BR_JSON,
    L10N_PT_BR_JS,
    L10N_ZH_TW_JSON,
    L10N_ZH_TW_JS,
)

# The common proof of every catalogue of milestone v1.3, written by plan 20-02:
# where Nextcloud looks for a catalogue, which plural rule each language declares
# and which form PHP and the browser pick. It is read here for one paragraph of
# it, the block of shipped rules, because a document and a constant that say the
# same thing have to be able to call each other wrong.
L10N_DOCUMENTATION = REPO_ROOT / "docs" / "l10n-catalogues.md"

ADMIN_VIEW = REPO_ROOT / "php" / "lib" / "Service" / "AdminViewService.php"
FILE_STATE = REPO_ROOT / "php" / "lib" / "Service" / "FileStateService.php"

# The separator between the coverage figure and its sign, written as an escape
# on both sides of the page so that the agreement can be read in a diff (IN-03).
NBSP = "\u00a0"

# The sentence the page shows when nothing moves forward any more, and the one
# the page must never show while the container is working (DI-05-22). It is
# written out here because three files have to carry it identically, the
# template, the script and the German catalogue, and because the wording is the
# claim this whole verdict is judged against: it names both halves, so it is
# only true when both of them stood still.
STALLED_SENTENCE = (
    "Indexing has not progressed for %s. Neither a background job nor the backend finished anything in that time."
)

# What it said before plan 05-20. Asserted absent by name, so that a revert is a
# red test and not a sentence that quietly accuses the background jobs again
# during an OCR pass that is doing exactly what it should.
STALLED_SENTENCE_BEFORE = "Indexing has not progressed for %s. Background jobs may not be running."

# The five APIs the contract retired, with the reason in one word each: the
# first three are deprecated since Nextcloud 18, 30 and 30, the fourth is a
# dialog helper that is deprecated too, and the last one is a CSS class that was
# removed from the server in Nextcloud 32. The app declares max-version 35, so
# every one of them is a bet on a version window it may not survive.
DEPRECATED_APIS = (
    "OCP.InitialState.loadState",
    "OC.getCanonicalLocale",
    "OC.getLanguage",
    "OC.dialogs.confirmDestructive",
    "icon-info",
)

# An em dash and an en dash. Both are forbidden in this project, in user facing
# text as much as in a comment, and both are easy to paste in without noticing.
# Written as escapes rather than as themselves, so that this file does not carry
# the two characters it exists to keep out.
EM_DASH = "\u2014"
EN_DASH = "\u2013"

# A literal colour of any of the three CSS notations. The hexadecimal pattern
# demands at least three hexadecimal characters directly behind the hash and a
# non identifier character behind them, so an id selector like
# ``#findling-coverage`` is not mistaken for a colour: its second character is
# not hexadecimal at all.
_HEX_COLOUR = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{4}|[0-9a-fA-F]{3})(?![0-9a-zA-Z_-])")
_FUNCTION_COLOUR = re.compile(r"\b(?:rgb|rgba|hsl|hsla)\s*\(")
_REMOVED_OUTLINE = re.compile(r"outline\s*:\s*none")

# A style attribute on an element, in either spelling of the quotes. The look
# ahead behind excludes a name that merely ends in the word, so neither
# ``data-style="x"`` nor an attribute called ``font-style`` is mistaken for one.
_STYLE_ATTRIBUTE = re.compile(r"""(?<![0-9a-zA-Z_-])style\s*=\s*["']""")

# Anything in the pictographic, emoticon, transport, dingbat or symbol blocks,
# plus the variation selector that turns a plain character into one. Icons on
# this page are inline SVG and nothing else.
_EMOJI = re.compile("[\U0001f000-\U0001faff\u2600-\u27bf\ufe0f]")


def scan_script(name: str, source: str) -> list[str]:
    """Findings of the script: built markup and the retired APIs."""
    violations: list[str] = []

    # The one property that turns a string from the container into markup. The
    # page updates text nodes, which cannot carry an element no matter what a
    # path or a reason code contains.
    if "innerHTML" in source:
        violations.append(f"{name}: assigns markup from a string instead of replacing a text node")
    if "outerHTML" in source:
        violations.append(f"{name}: assigns markup from a string instead of replacing a text node")

    # The same mistake in two more spellings. Neither is an assignment, so the
    # two tests above cannot see them, and both build markup out of a string
    # that arrived from the container: a path, a reason code, a snippet of a
    # document. document.write on a page that has finished loading also replaces
    # the whole document, which is the second reason it is never right here.
    if "insertAdjacentHTML" in source:
        violations.append(f"{name}: builds markup from a string with insertAdjacentHTML instead of a text node")
    if "document.write" in source:
        violations.append(f"{name}: builds markup from a string with document.write instead of a text node")

    return violations + _deprecated(name, source)


def scan_template(name: str, source: str) -> list[str]:
    """Findings of the template: unescaped output, an inline script, retired APIs."""
    violations: list[str] = []

    # Every value on this page can be a path, a reason code or a note the
    # container sent, so the escaping printer is the only one allowed.
    if "print_unescaped" in source:
        violations.append(f"{name}: prints a value without escaping it")

    # The Nextcloud CSP blocks an inline script, so one here does not produce a
    # security hole, it produces a page whose script silently never runs.
    if "<script" in source:
        violations.append(f"{name}: carries an inline script, which the Nextcloud CSP blocks")

    # The same decision one attribute further on, added in plan 13-10. A style
    # attribute is the CSS counterpart of an inline script: a declaration that
    # no stylesheet of this app can be read out of, that no theme variable
    # reaches and that the next dark mode forgets. Both pages carry their look
    # in a stylesheet, so the attribute is never the answer here. Held by this
    # scanner rather than by a second gate for the result page alone, because
    # the rule is the same one for both templates.
    if _STYLE_ATTRIBUTE.search(source) is not None:
        violations.append(f"{name}: carries a style attribute, which no stylesheet and no theme variable can reach")

    return violations + _deprecated(name, source)


def scan_stylesheet(name: str, source: str) -> list[str]:
    """Findings of the stylesheet: literal colours and a removed focus ring."""
    violations: list[str] = []

    for match in _HEX_COLOUR.findall(source):
        violations.append(
            f"{name}: carries the literal colour {match}, which ignores dark mode, high contrast and theming"
        )
    if _FUNCTION_COLOUR.search(source) is not None:
        violations.append(f"{name}: carries a literal colour function instead of a theme variable")
    if _REMOVED_OUTLINE.search(source) is not None:
        violations.append(f"{name}: removes a focus ring, which leaves keyboard users without a cursor")

    return violations + _deprecated(name, source)


def scan_prose(name: str, source: str) -> list[str]:
    """Findings that apply to all three files alike: dashes and emoji."""
    violations: list[str] = []

    if EM_DASH in source:
        violations.append(f"{name}: carries an em dash")
    if EN_DASH in source:
        violations.append(f"{name}: carries an en dash")
    if _EMOJI.search(source) is not None:
        violations.append(f"{name}: carries an emoji; every icon on this page is inline SVG")

    return violations


def _deprecated(name: str, source: str) -> list[str]:
    return [f"{name}: uses the retired {api}" for api in DEPRECATED_APIS if api in source]


# The four identifiers a script that watches something cannot do without, and
# the result page has none of them: "there is no polling on this page. The
# administration page polls because it watches a running process; a search
# result is an answer to a question, not an observation" (09-UI-SPEC,
# interaction contract). Two of the four are the very markers
# test_the_script_polls_politely demands of admin.js, which is the whole point:
# the same word is a requirement on one page and a prohibition on the other.
POLLING_MARKERS = ("AbortController", "visibilityState", "setInterval", "setTimeout")

# The call that turns a link into a handler. The return mark of the page rests
# on the click going through normally, so the script writes its note and lets
# the browser navigate; a page that intercepted the click would own the
# navigation, and with it the back button that the whole return contract is
# built on.
DEFAULT_PREVENTION = "preventDefault"


def scan_page_script_for_polling(name: str, source: str) -> list[str]:
    """Findings of the result page script: any sign that it watches something."""
    return [
        f"{name}: carries {marker}, and there is no polling on this page"
        for marker in POLLING_MARKERS
        if marker in source
    ]


def scan_page_script_for_interception(name: str, source: str) -> list[str]:
    """Findings of the result page script: a click it took away from the browser."""
    if DEFAULT_PREVENTION in source:
        return [f"{name}: calls {DEFAULT_PREVENTION}, which takes the navigation away from the browser"]
    return []


# -- the four gates over the six catalogues (plan 11-08) -------------------
#
# The French catalogue arrives with plan 11-08 and brings a question the two
# German codes never asked: how do you hold two catalogues together that must
# not say the same thing? For German the answer is text equality, and it is
# asserted below. For French it would be nonsense. What takes its place is the
# placeholder parity of G3, the one invariant a translation can keep word for
# word, and the reason it is worth a gate is that breaking it produces no error
# message at all. It produces a sentence that no longer names the file it is
# about.

# The plural rule of the third language, and the one it must not be. The two
# differ at n = 0: French puts the singular there ("0 jour"), German the plural.
# A fr.json copied from de.js is wrong on exactly that one value and on nothing
# else, which is why it survives every diff and every glance at the page.
FRENCH_PLURAL_FORM = "nplurals=2; plural=(n > 1);"
GERMAN_PLURAL_FORM = "nplurals=2; plural=(n != 1);"

# The rule every language code of this tree declares, mapped to the string its
# catalogues have to carry. Read verbatim on 25.09.2026 out of
# ``core/l10n/<code>.json`` of both Nextclouds of the version window, 34.0.3 and
# 35.0.0, which carry the same string character for character; the reading and
# the command that repeats it stand in docs/l10n-catalogues.md, section 3.
#
# Five of the eight codes have no catalogue file yet and stand here all the same,
# because the rule comes out of the core file and not out of our catalogue.
# Keeping the read ones apart from the unread ones would mean maintaining one
# table twice and deciding, on the day a file arrives, which of the two halves
# was right.
#
# ``fr`` is the single entry that is not the core rule. Nextcloud 34 and 35 run
# French with ``nplurals=3``; Findling ships two forms since plan 11-08, and that
# variant is correct in both of its halves. Changing it would reword sentences
# the owner accepted on three dates, for nothing. It is also why this is a
# mapping and no longer two constants: ``fr`` stays at two forms while ``es``
# goes to three, and a gate with two constants cannot hold both at once.
PLURAL_FORM_OF = {
    "de": GERMAN_PLURAL_FORM,
    "de_DE": GERMAN_PLURAL_FORM,
    "fr": FRENCH_PLURAL_FORM,
    "es": "nplurals=3; plural=n == 1 ? 0 : n != 0 && n % 1000000 == 0 ? 1 : 2;",
    "it": "nplurals=3; plural=n == 1 ? 0 : n != 0 && n % 1000000 == 0 ? 1 : 2;",
    "nl": GERMAN_PLURAL_FORM,
    "pt_PT": "nplurals=3; plural=(n == 0 || n == 1) ? 0 : n != 0 && n % 1000000 == 0 ? 1 : 2;",
    "pt_BR": "nplurals=3; plural=(n == 0 || n == 1) ? 0 : n != 0 && n % 1000000 == 0 ? 1 : 2;",
    # Read on 15.11.2026 out of core/l10n/zh_TW.json of 34.0.5 and 35.0.2, the
    # same string in both; docs/l10n-catalogues.md, section 3.
    "zh_TW": "nplurals=1; plural=0;",
}

# How many forms a plural value of each catalogue has to carry. Written down and
# deliberately not parsed out of the ``nplurals=`` of the rule above: a parsed
# number would hang on the very string this gate judges, so a catalogue that
# declared a wrong rule would build itself a matching expectation and both halves
# of the gate would agree on the same mistake. Two numbers from two sources
# disagree loudly; one number from one source cannot disagree at all.
FORM_COUNT_OF = {
    "de": 2,
    "de_DE": 2,
    "fr": 2,
    "es": 3,
    "it": 3,
    "nl": 2,
    "pt_PT": 3,
    "pt_BR": 3,
    # One form: Chinese marks number with a counter word and not with an
    # ending, so ``%n 天`` is the whole plural of ``%n day``.
    "zh_TW": 1,
}

# The plural rule of a ``.js`` catalogue is the fourth argument of
# ``OC.L10N.register`` and therefore the last quoted string of the file. It is
# cut out here instead of being looked for with ``in``, so that both halves of a
# language go through the same scanner: a ``.js`` that merely contains the right
# rule somewhere would pass a containment test while declaring another one.
JS_PLURAL_FORM = re.compile(r'\n"([^"]*)"\);\s*\Z')

# The named exceptions of gate G2, taken from the section "Ausnahmen fuer das
# Vollstaendigkeitsgate G2" of docs/l10n-french.md. A list and deliberately not
# a threshold: a number that says "this many values may equal their key" covers
# a forgotten wording exactly as well as an intended one, while a list names each
# of them and nothing else. The reason travels with the key, so a third entry has
# to be argued rather than counted.
#
# With phase 13 the list grows from two entries to five, and the three that join
# it are file type chips of the filter row: an abbreviation that is the proper
# name of a format, and two words French writes exactly as English does. Each of
# them is argued here rather than counted, which is what the shape of this list
# is for. The alternative not taken is a threshold of five, and it would have
# covered a fourth chip nobody translated exactly as quietly as it covers these
# three.
#
# Since plan 20-03 the list is one entry of a table per language code, and the
# paragraph above is the reason for every one of them and not only for the
# French one. A language whose code is missing from this table is a failure that
# names it rather than an empty mapping: a language without a list of exceptions
# is a language whose exceptions nobody argued, and that is exactly the state in
# which a forgotten wording travels as an intended one.
#
# German is not the empty entry it looks like it should be. The German values
# are the reference the others are compared against, so the expectation was that
# no German value equals its English key; the tree says otherwise and was read on
# 25.09.2026 rather than assumed. Four keys do, and each of them is a proper name
# or a word German writes the way English does.
# Since plan 33-10 (the owner's decision of 18.10.2026, "fr angleichen sonst
# abgenommen" with the direction "Mo ueberall"): the six unit symbols of a size
# on the admin page are keys of their own, so that French can write o, Ko, Mo,
# Go, To and Po. Every other language of this tree keeps the English symbol as
# its value, which is why the six stand in every list below except the French
# one, and in that list they would be a forgotten wording.
UNIT_SYMBOLS_THAT_STAY_ENGLISH = dict.fromkeys(
    ("B", "KB", "MB", "GB", "TB", "PB"),
    "the symbol of a size unit, which this language writes the way English does",
)

VALUES_THAT_MAY_EQUAL_THEIR_KEY = {
    "de": {
        "Findling": "the name of the app, the same word in every language of this tree",
        "%1$s in %2$s": "two placeholders and the preposition between them, which German spells the same way",
        "PDF": "the proper name of a file format, the same abbreviation in every language of this tree",
        "Text": "the same word in German, and an invented difference would be a mistranslation",
        # Since plan 26-05: the name of the middle profile, which docs/profiles.md
        # spells Standard in German as well.
        "Standard": "the name of a profile, the same word in German as in English",
        # Since quick task 260929-s7p (issue #14): the error list shows the id
        # of every file, and ID is the same abbreviation in every language.
        "%1$s (ID %2$s)": "two placeholders and the abbreviation ID, the same in every language of this tree",
        # Since plan 45-05 (EXCL-04): the id that tells two external storages
        # with the same mount point and type apart.
        "ID %s": "a placeholder and the abbreviation ID, the same in every language of this tree",
        # Since plan 36-06 (answer O3 of 36-WORTLAUT.md): the detail line of a
        # refused file, accepted by the owner as "Detail: %s" in German.
        "Detail: %s": "the same noun in German, accepted word for word by the owner",
        **UNIT_SYMBOLS_THAT_STAY_ENGLISH,
    },
    # Spanish, read off the file on 25.09.2026 rather than guessed: the gate was
    # run once with an empty list and reported four findings, two keys over two
    # files. Both are proper names, and both would be a mistranslation if a
    # difference were invented for them. Every other value of es.json carries a
    # Spanish wording, which is why this list is shorter than the French one.
    "es": {
        "Findling": "the name of the app, the same word in every language of this tree",
        "PDF": "the proper name of a file format, the same abbreviation in every language of this tree",
        # Since quick task 260929-s7p (issue #14): the error list shows the id
        # of every file, and ID is the same abbreviation in every language.
        "%1$s (ID %2$s)": "two placeholders and the abbreviation ID, the same in every language of this tree",
        # Since plan 45-05 (EXCL-04): the id that tells two external storages
        # with the same mount point and type apart.
        "ID %s": "a placeholder and the abbreviation ID, the same in every language of this tree",
        **UNIT_SYMBOLS_THAT_STAY_ENGLISH,
    },
    # Italian, read off the file on 25.09.2026 rather than guessed: the gate was
    # run once with an empty list and reported six findings, three keys over two
    # files. Two of them are proper names, and the third is the preposition
    # between two placeholders, which Italian writes exactly as English and
    # German do. It is the same key the German entry above carries, and for the
    # same reason; that two languages arrive at it independently is what makes it
    # an exception rather than a forgotten line. Every other value of it.json
    # carries an Italian wording, so this list is three long and not five like
    # the French one: Page %s, Documents and Images are Pagina %s, Documenti and
    # Immagini.
    "it": {
        "Findling": "the name of the app, the same word in every language of this tree",
        "%1$s in %2$s": "two placeholders and the preposition between them, which Italian spells the same way",
        "PDF": "the proper name of a file format, the same abbreviation in every language of this tree",
        # Since plan 26-05: Italian has taken the word over as it stands.
        "Standard": "the name of a profile, the word Italian itself uses for it",
        # Since quick task 260929-s7p (issue #14): the error list shows the id
        # of every file, and ID is the same abbreviation in every language.
        "%1$s (ID %2$s)": "two placeholders and the abbreviation ID, the same in every language of this tree",
        # Since plan 45-05 (EXCL-04): the id that tells two external storages
        # with the same mount point and type apart.
        "ID %s": "a placeholder and the abbreviation ID, the same in every language of this tree",
        **UNIT_SYMBOLS_THAT_STAY_ENGLISH,
    },
    # Dutch, read off the file on 25.09.2026 rather than guessed: the gate was
    # run once with an empty list and reported eight findings, four keys over
    # two files. That is one more key than Italian and two more than Spanish,
    # and the reason is a property of the language rather than a forgotten line:
    # Dutch has taken more English technical words into its own vocabulary than
    # the Romance languages have. Each of the four is argued here, because a
    # language that writes a word the English way needs the argument exactly as
    # much as one that forgot to translate it.
    "nl": {
        "Findling": "the name of the app, the same word in every language of this tree",
        "%1$s in %2$s": "two placeholders and the preposition between them, which Dutch spells the same way",
        "PDF": "the proper name of a file format, the same abbreviation in every language of this tree",
        "Spreadsheets": "the word the Dutch Nextcloud interface itself uses for this file type chip",
        # Since plan 25-04: Dutch writes the noun and the colon exactly as
        # English does, and the placeholder is a model name that is not
        # translated in any language of this tree.
        "Model: %1$s": "model is the same word in Dutch, and an invented difference would be a mistranslation",
        # Since quick task 260929-s7p (issue #14): the error list shows the id
        # of every file, and ID is the same abbreviation in every language.
        "%1$s (ID %2$s)": "two placeholders and the abbreviation ID, the same in every language of this tree",
        # Since plan 45-05 (EXCL-04): the id that tells two external storages
        # with the same mount point and type apart.
        "ID %s": "a placeholder and the abbreviation ID, the same in every language of this tree",
        # Since plan 36-06: the detail line of a refused file; Dutch writes the
        # noun detail and the colon exactly as English does.
        "Detail: %s": "detail is the same word in Dutch, and an invented difference would be a mistranslation",
        **UNIT_SYMBOLS_THAT_STAY_ENGLISH,
    },
    # European Portuguese, read off the file on 25.09.2026 rather than guessed:
    # the gate was run once with an empty list and reported four findings, two
    # keys over two files. That is the shortest list of this tree, as short as
    # the Spanish one, and the reason is a property of the language rather than
    # a thorough translation round: Portuguese writes the preposition between
    # the two placeholders as ``em`` and not as ``in``, so the key the German,
    # Italian and Dutch lists all carry is not an exception here. Both entries
    # are proper names, and both would be a mistranslation if a difference were
    # invented for them.
    "pt_PT": {
        "Findling": "the name of the app, the same word in every language of this tree",
        "PDF": "the proper name of a file format, the same abbreviation in every language of this tree",
        # Since quick task 260929-s7p (issue #14): the error list shows the id
        # of every file, and ID is the same abbreviation in every language.
        "%1$s (ID %2$s)": "two placeholders and the abbreviation ID, the same in every language of this tree",
        # Since plan 45-05 (EXCL-04): the id that tells two external storages
        # with the same mount point and type apart.
        "ID %s": "a placeholder and the abbreviation ID, the same in every language of this tree",
        **UNIT_SYMBOLS_THAT_STAY_ENGLISH,
    },
    # Brazilian Portuguese, read off the file on 25.09.2026 rather than guessed
    # and rather than copied from the pt_PT entry above: the gate was run once
    # without an entry, which names the code, and once with an empty mapping,
    # which reported four findings, two keys over two files. They are the same
    # two keys as for pt_PT, and for the same reason: both are proper names.
    # That the two lists agree is a finding about two varieties that both write
    # ``em`` between the placeholders, not a sign that one list was carried over.
    "pt_BR": {
        "Findling": "the name of the app, the same word in every language of this tree",
        "PDF": "the proper name of a file format, the same abbreviation in every language of this tree",
        # Since quick task 260929-s7p (issue #14): the error list shows the id
        # of every file, and ID is the same abbreviation in every language.
        "%1$s (ID %2$s)": "two placeholders and the abbreviation ID, the same in every language of this tree",
        # Since plan 45-05 (EXCL-04): the id that tells two external storages
        # with the same mount point and type apart.
        "ID %s": "a placeholder and the abbreviation ID, the same in every language of this tree",
        **UNIT_SYMBOLS_THAT_STAY_ENGLISH,
    },
    # Traditional Chinese (Taiwan), read off the file on 15.11.2026 rather than
    # guessed: the gate was run once without an entry, which names the code,
    # and once with an empty mapping, which reported sixteen findings, eight
    # keys over two files. They are the name of the app, the name of a format
    # and the six unit symbols, the same as for Spanish. ``%1$s (ID %2$s)`` is
    # not among them although every other language of this tree lists it:
    # Chinese prose takes the full width parentheses (U+FF08 and U+FF09), so
    # the value differs from its key by those two characters. Every other value
    # of zh_TW.json carries Han characters.
    "zh_TW": {
        "Findling": "the name of the app, the same word in every language of this tree",
        # Since plan 45-05 (EXCL-04): no parentheses around it, so unlike
        # %1$s (ID %2$s) the value equals its key, as Nextcloud writes ID.
        "ID %s": "a placeholder and the abbreviation ID, the same in every language of this tree",
        "PDF": "the proper name of a file format, the same abbreviation in every language of this tree",
        **UNIT_SYMBOLS_THAT_STAY_ENGLISH,
    },
    "fr": {
        "Findling": "the name of the app, the same word in all three languages",
        "Page %s": "Page is the same word in French, and a difference would be a loss",
        "PDF": "the proper name of a file format, the same abbreviation in all three languages",
        "Documents": "the same word in French, and an invented difference would be a mistranslation",
        "Images": "the same word in French, and an invented difference would be a mistranslation",
        # Since the review of phase 20, when G2 learnt to hold a plural value
        # against the two halves of its key. Before that no plural value could be
        # a finding at all, which is why this entry was never needed and is not a
        # wording that changed.
        "_%n minute_::_%n minutes_": "the same words in French in both forms, a difference would be a mistranslation",
        # Since plan 26-05: two names of profiles that French writes exactly as
        # English does.
        "Standard": "the name of a profile, the same word in French",
        "Performance": "the name of a profile, the same word in French",
        # Since quick task 260929-s7p (issue #14): the error list shows the id
        # of every file, and ID is the same abbreviation in every language.
        "%1$s (ID %2$s)": "two placeholders and the abbreviation ID, the same in every language of this tree",
        # Since plan 45-05 (EXCL-04): the id that tells two external storages
        # with the same mount point and type apart.
        "ID %s": "a placeholder and the abbreviation ID, the same in every language of this tree",
    },
}

# ``de_DE`` carries the same words as ``de`` by the decision written above
# ``L10N_DE_DE_JSON``, so it carries the same exceptions. It is bound to the
# German entry instead of being spelled out a second time, because two copies of
# one list are two things that have to stay equal and
# ``test_the_german_catalogue_covers_both_german_language_codes`` already holds
# the sameness of the words themselves.
VALUES_THAT_MAY_EQUAL_THEIR_KEY["de_DE"] = VALUES_THAT_MAY_EQUAL_THEIR_KEY["de"]

# The printf directives a value has to carry in the same number as its key: the
# numbered form with the dollar sign, the plain one, the %n of the plural forms
# and the doubled percent sign. Nextcloud fills them with vsprintf, so a lost
# %2$s is not a typo but a call whose argument goes nowhere.
PRINTF_DIRECTIVE = re.compile(r"%%|%\d+\$[sd]|%[sdn]")


def forms_of(value: str | list[str]) -> list[str]:
    """Every form of a catalogue value: one for a sentence, two for a plural."""
    return value if isinstance(value, list) else [value]


def catalogue_of(path: Path) -> dict[str, str | list[str]]:
    """The mapping of one catalogue, read the way Nextcloud reads it.

    The JSON straight from PHP, and out of the ``.js`` the object between the
    first brace and the last, because the file is a call of ``OC.L10N.register``
    and not an object. That cut is the one
    ``test_the_two_translation_files_carry_the_same_keys`` already makes; a
    second way of finding the same object would be a second thing to keep right.
    """
    source = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        return json.loads(source)["translations"]
    return json.loads(source[source.index("{") : source.rindex("}") + 1])


# A line of the rule block of the documentation: a language code, at least two
# spaces, and the rule that language ships, to the end of the line. The two
# spaces are what tells this block from the table above it, where the code is
# followed by the number of forms and by a column saying whether both Nextclouds
# of the version window agree; there the word ``nplurals`` stands in the fourth
# column and not in the second.
DECLARED_RULE = re.compile(r"^(\w+) {2,}(nplurals=.+;)$", re.MULTILINE)


def rules_declared_in(text: str) -> dict[str, str]:
    """The plural rule per language code as the documentation writes it down."""
    return dict(DECLARED_RULE.findall(text))


def language_code_of(path: Path) -> str:
    """The language code a catalogue file belongs to, read off its name.

    ``fr.json`` is ``fr`` and ``pt_BR.js`` is ``pt_BR``: the code is everything
    before the suffix, and the underscore of a regional code is part of it. This
    is one line and stands here all the same, because the alternative is a second
    table from file to code next to ``L10N_CATALOGUES``, and a second table is a
    second place where a new language is forgotten.
    """
    return path.stem


# The keys whose two Portuguese wordings have to differ, since plan 20-08, each
# with the pair of words that makes the difference and the reason it is real.
# This is the positive counterpart of the text equality of ``de`` and
# ``de_DE``: there sameness is the promise, here it is the mistake. A pt_BR.json
# that started life as a copy of pt_PT.json would pass every other gate of this
# file, because it carries the right keys, the right placeholders and the right
# plural rule, and it would still greet a Brazilian user with ``ficheiro``.
#
# A list and deliberately not a number, for the reason the exception lists
# above give. A minimum count of differing values is exactly the threshold this
# file avoids everywhere else, and it would be met by four accidental
# differences anywhere in the catalogue while the everyday words stayed
# European. A list names the words that have to differ and nothing else.
#
# Each entry is a real difference of the two varieties and was taken from the
# two catalogues, not invented to reach a length. Of the four pairs plan 20-07
# named, three have a key here: ``ficheiro`` against ``arquivo``,
# ``utilizador`` against ``usuário``, and the screen, where Brazil says
# ``tela`` for the page of an app and Portugal says ``página`` rather than
# ``ecrã``. The fourth pair, ``a transferir`` against ``baixando``, has no key in
# this catalogue, because no sentence of Findling speaks of a download; it is
# named here so that the first such sentence arrives with an entry. The other
# entries are the further everyday words both catalogues really carry.
PORTUGUESE_WORDINGS_THAT_MUST_DIFFER = {
    "File contents": "ficheiros against arquivos, the most frequent word of both catalogues",
    "Files": "Ficheiros against Arquivos, the column head of the list of files that were not indexed",
    "Findling reads the home directories of your users. Team Folders and external storage are settings of their own.": (
        "utilizadores against usuários, the one sentence of the catalogue that names the users"
    ),
    "The numbers could not be refreshed. The figures below are the last ones this page received.": (
        "página against tela: Brazil calls the page of an app a screen, Portugal does not say ecrã there"
    ),
    "Password protected": "palavra-passe against senha",
    "In the trash bin": "reciclagem against lixeira, the name each variety gives the same place",
    "The backend could not start Tesseract. Check the log of the External App.": (
        "registo against registro, and aplicação externa against aplicativo externo"
    ),
    "Spreadsheets": "Folhas de cálculo against Planilhas, a file type chip of the filter row",
    "The model is in memory, the semantic search is answering.": (
        "está a responder against está respondendo, the continuous form of each variety"
    ),
    "The semantic half is switched off in the settings of the container.": (
        "definições do contentor against configurações do contêiner"
    ),
    "Save rules": "Guardar against Salvar, the verb of the save button",
}


def scan_named_difference(
    name_a: str,
    catalogue_a: Mapping[str, str | list[str]],
    name_b: str,
    catalogue_b: Mapping[str, str | list[str]],
    expected: Mapping[str, str],
) -> list[str]:
    """Findings over two catalogues: a key of the list whose wordings are equal.

    A key of the list that is missing from either catalogue is a finding as
    well, and it names the catalogue. Otherwise a key renamed in both files
    would drop out of the comparison without a word, and the list would slowly
    turn into a list of keys that no longer exist.
    """
    violations: list[str] = []
    for key, reason in expected.items():
        missing = [name for name, catalogue in ((name_a, catalogue_a), (name_b, catalogue_b)) if key not in catalogue]
        if missing:
            violations.append(f"{key!r} is not in {missing}, so its difference ({reason}) cannot be checked")
        elif catalogue_a[key] == catalogue_b[key]:
            violations.append(f"{name_a} and {name_b} carry the same wording for {key!r}, which must differ: {reason}")
    return violations


def scan_key_sets(keys_of: Mapping[str, frozenset[str]]) -> list[str]:
    """Findings over the catalogues: a file whose key set differs from the first."""
    reference_name = next(iter(keys_of))
    reference = keys_of[reference_name]
    return [
        f"{name}: differs from {reference_name} in {sorted(keys ^ reference)}"
        for name, keys in keys_of.items()
        if keys != reference
    ]


def scan_value_equality(
    name: str,
    json_half: Mapping[str, str | list[str]],
    js_half: Mapping[str, str | list[str]],
) -> list[str]:
    """Findings over the two files of one language: a key whose values differ.

    The ``.json`` is what the server reads and the ``.js`` is what the browser
    reads, so a value that drifted in one half only is a page on which PHP says
    one sentence and the script another. A key that stands in only one half is a
    finding here as well, and not left to the key set gate alone, so that this
    scan says something true about every key it was handed.
    """
    return [
        f"{name}: .json and .js carry different values for {key!r}"
        for key in sorted(set(json_half) | set(js_half))
        if json_half.get(key) != js_half.get(key)
    ]


def scan_completeness(
    name: str,
    catalogue: Mapping[str, str | list[str]],
    exceptions: Mapping[str, str],
) -> list[str]:
    """Findings of one catalogue: a value empty or still in English.

    The emptiness runs over every form, because an empty second plural form is
    a blank line on the page for every number above one. The identity with the
    source string is judged on the value and not on the single form, and that is
    a decision rather than an oversight: the singular of ``%n minute`` is ``%n
    minute`` in French, correctly so, and a per form comparison would demand a
    further exception for a value that is translated. It is the same reading the
    machine checks of docs/l10n-french.md take, where the count of values equal
    to their source string is five, every one of them named.

    The exceptions arrive as a parameter since plan 20-03, and that is the whole
    difference to the French scanner this one used to be. A module constant made
    this function one that happened to run over French; a parameter makes it the
    same function for every language, and the caller is the one place that
    decides which language it is judging.

    A plural value is held against the two halves of its key since the review of
    phase 20. Plan 20-01 renamed the plural keys to ``_<singular>_::_<plural>_``,
    and a list never equals a string, so from that plan on the identity check
    could not report a plural value at all: ``["%n day", "%n days", "%n days"]``
    in es.json passed it. The key is cut at the mark the way
    ``expected_directives_per_form`` cuts it, form 0 is compared with the
    singular half and every further form with the plural half, and the value is
    a finding when every form is the English one. Every form and not any form,
    for the reason of the paragraph above: a single form that English and the
    target language write alike is a translation and not a forgotten line. A
    plural that is English in every form and is so on purpose, like the French
    ``%n minute`` / ``%n minutes``, needs a named exception like any other value.
    """
    violations: list[str] = []
    for key, value in catalogue.items():
        violations.extend(f"{name}: {key!r} has an empty value" for form in forms_of(value) if form.strip() == "")
        if key in exceptions:
            continue
        if value == key:
            violations.append(f"{name}: {key!r} is still the English source string")
        elif isinstance(value, list) and "_::_" in key:
            singular, plural = key.split("_::_", 1)
            english = [singular.removeprefix("_")] + [plural.removesuffix("_")] * (len(value) - 1)
            if value == english:
                violations.append(f"{name}: {key!r} is still the English source string in every form")
    return violations


def expected_directives_per_form(key: str) -> tuple[list[str], list[str]]:
    """The directives a key demands of its first form and of every further one.

    Nextcloud keeps a plural under ``_<singular>_::_<plural>_``, so such a key is
    the concatenation of two source strings and not one. It therefore carries
    every directive twice while each form carries it once, and a comparison
    against the whole key would hold every translated plural for incomplete. Cut
    at the mark, drop the leading underscore of the left half and the trailing
    one of the right, and each form is judged against the source string it really
    translates: the singular half against form 0, the plural half against the
    rest.

    A key without the mark keeps the reading of before: one expectation for all
    forms. The cut lives here and only here, so that the scanner below reads as
    one comparison and a second shape of the same split cannot drift in.
    """
    if "_::_" not in key:
        expected = sorted(PRINTF_DIRECTIVE.findall(key))
        return expected, expected

    singular, plural = key.split("_::_", 1)
    return (
        sorted(PRINTF_DIRECTIVE.findall(singular.removeprefix("_"))),
        sorted(PRINTF_DIRECTIVE.findall(plural.removesuffix("_"))),
    )


def scan_placeholder_parity(name: str, catalogue: Mapping[str, str | list[str]]) -> list[str]:
    """Findings of a catalogue: a value whose directives are not those of its key.

    The expectation comes from ``expected_directives_per_form`` and is two
    expectations rather than one, because a plural key is two source strings
    glued together; the reason stands in that docstring. The finding names the
    form it was made in, so that a loss in the second form does not read like a
    loss in the first.
    """
    violations: list[str] = []
    for key, value in catalogue.items():
        first_form, further_forms = expected_directives_per_form(key)
        for index, form in enumerate(forms_of(value)):
            expected = first_form if index == 0 else further_forms
            found = sorted(PRINTF_DIRECTIVE.findall(form))
            if found != expected:
                violations.append(f"{name}: {key!r} form {index} carries {found} where its key carries {expected}")
    return violations


# The hint every finding of the percent scanner ends with. It stands here once
# because both shapes of the finding, the one about a key and the one about a
# form, have to say the same thing: the fix is not to remove the percent sign
# but to double it.
PERCENT_HINT = "a literal percent sign is written %%"

# The same for the pipe scanner, and it names the cause rather than the fix,
# because there is no spelling that works: the character is the separator
# Nextcloud joins the plural forms with, and a wording that needs one has to say
# it with another word.
PIPE_HINT = "a pipe character, which Nextcloud reserves as the plural separator"


def _carries_a_bare_percent(text: str) -> bool:
    """Whether a text carries a percent sign outside a recognised directive.

    A counting comparison and deliberately no second regular expression: the
    number of ``%`` characters of the text has to equal the number of ``%``
    characters the directives of ``PRINTF_DIRECTIVE`` consume in it. ``%%`` is
    two and is consumed as two, ``%1$s`` and ``%s`` are one each, and anything
    left over is a percent sign that stands on its own.

    A second regular expression for "a percent sign that is not a directive"
    would be a second definition of a directive, and the two would drift on the
    day somebody adds ``%1$d`` to the first one.
    """
    return text.count("%") != sum(match.count("%") for match in PRINTF_DIRECTIVE.findall(text))


def scan_percent_discipline(name: str, catalogue: Mapping[str, str | list[str]]) -> list[str]:
    """Findings of a catalogue: a percent sign that is not part of a directive.

    The measured reason, and it is not a matter of taste.
    ``OC\\L10N\\L10NString::__toString`` ends in ``vsprintf($text, $parameters)``,
    and ``vsprintf("50 % de los archivos", [])`` throws
    ``ValueError: The arguments array must contain 1 items, 0 given`` under PHP
    8.5.9 (20-RESEARCH.md, pitfall 3, measured 24.09.2026). That is not a wrong
    sentence on the page, it is no page at all, and the four languages this phase
    is written for write percent exactly that way: Spanish and Portuguese put a
    space between the number and the sign.

    ``scan_placeholder_parity`` cannot see this. It counts the directives it
    recognises on both sides and finds none on either, so a value with a bare
    percent sign is parity perfect and lethal at the same time.

    The scan runs over the **key** as well as over every form of the value. An
    English source string with a bare percent sign is the same broken page one
    level earlier, and it would reach the page through ``de.json`` before any
    translation of it exists.
    """
    violations: list[str] = []
    for key, value in catalogue.items():
        if _carries_a_bare_percent(key):
            violations.append(f"{name}: the key {key!r} carries a bare percent sign; {PERCENT_HINT}")
        violations.extend(
            f"{name}: {key!r} form {index} carries a bare percent sign; {PERCENT_HINT}"
            for index, form in enumerate(forms_of(value))
            if _carries_a_bare_percent(form)
        )
    return violations


def scan_pipe_character(name: str, catalogue: Mapping[str, str | list[str]]) -> list[str]:
    """Findings of a catalogue: a value or a key carrying a pipe character.

    ``L10NString::__toString`` joins the plural forms with ``|`` and gives up
    before it starts if the text already carries one:
    ``if (str_contains($pipeCheck, '|')) return 'Can not use pipe character in
    translations';``. The user then reads that English sentence instead of the
    translation, on a page that is otherwise entirely in their language
    (20-RESEARCH.md, pitfall 4).

    The tree carries zero pipes today, so this gate is green from its first day,
    and that is exactly why the staged lines of its gate matter more here than
    anywhere else: a scan over a clean tree and a scan whose body was deleted
    report the same empty list.
    """
    violations: list[str] = []
    for key, value in catalogue.items():
        if "|" in key:
            violations.append(f"{name}: the key {key!r} carries {PIPE_HINT}")
        violations.extend(
            f"{name}: {key!r} form {index} carries {PIPE_HINT}"
            for index, form in enumerate(forms_of(value))
            if "|" in form
        )
    return violations


def scan_plural_rule(name: str, code: str, plural_form: str) -> list[str]:
    """Findings of one catalogue: the plural rule it declares for its language.

    Two findings and not one, because a wrong rule and a rule copied out of the
    German catalogue are two different mistakes and the second one names its
    cause: German answers n = 0 with the plural, and a file that took its rule
    from de.js is wrong at exactly that one number and right everywhere else,
    which is how it survives every diff.

    The German check is language aware, and Dutch is the case that forced it to
    be. ``nl`` declares ``nplurals=2; plural=(n != 1);``, the same string as
    German, character for character, because that is the rule of both languages.
    A scan that reported "carries the German plural rule" on sight would be red
    forever on a Dutch catalogue in which nothing whatsoever is wrong, and a red
    gate that is right to be ignored is worse than no gate. The German rule is
    therefore only a finding when it is the German one *and* not the one this
    code is supposed to carry.
    """
    expected = PLURAL_FORM_OF[code]
    violations: list[str] = []
    if GERMAN_PLURAL_FORM in plural_form and expected != GERMAN_PLURAL_FORM:
        violations.append(f"{name}: carries the German plural rule, which is not the rule of {code}")
    if plural_form != expected:
        violations.append(f"{name}: carries {plural_form!r} and not the {expected!r} of {code}")
    return violations


# The two names the second coverage figure travels under, and every half of the
# page has to carry both (D-16). The container reports ``embedded``,
# AdminViewService turns it into ``embeddedPercent``, and the template and the
# script render the pair. A half that loses one of them does not break: it shows
# a figure that never moves, or none at all, next to a first figure that is
# live, which is a page that lies while looking healthy.
#
# Matched with word boundaries, because ``embedded`` is a prefix of
# ``embeddedPercent`` and a plain substring test would accept a file that
# carries only the second one.
COVERAGE_KEYS = ("embedded", "embeddedPercent")


def scan_coverage_keys(name: str, source: str) -> list[str]:
    """Findings of one half of the page: a key of the second figure it lost."""
    return [
        f"{name}: does not carry {key} of the second coverage figure"
        for key in COVERAGE_KEYS
        if re.search(rf"\b{key}\b", source) is None
    ]


# The three places the state of the engine has to appear in, and what each of
# them has to carry (plan 07-04). AdminViewService judges the word, the template
# renders the sentence for it on the first paint, and the script rewrites the
# same line on every poll. The identifier is spelled once here and matched in
# all three, because the failure this catches is a half that stops naming it.
ENGINE_MARKERS = {
    ADMIN_VIEW.name: ("engineState",),
    TEMPLATE.name: ("engineState", "findling-semantic-engine"),
    SCRIPT.name: ("engineState", "findling-semantic-engine"),
}

# The sentence for the sixth situation, the one that is not a state of the
# engine at all: the container did not report one. Written out because it is the
# one of the six that no mapping below can produce, both halves reach it through
# their default, and a half that lost it would silently show one of the five.
ENGINE_UNKNOWN_SENTENCE = "This container does not report the state of the model yet."


def scan_engine_state(name: str, source: str) -> list[str]:
    """Findings of one half of the page: a marker of the engine line it lost."""
    markers = ENGINE_MARKERS.get(name)
    if markers is None:
        return [f"{name}: is not one of the three files the state of the engine lives in"]
    return [
        f"{name}: does not carry {marker} of the engine state line"
        for marker in markers
        if re.search(rf"\b{re.escape(marker)}\b", source) is None
    ]


def engine_sentences_of_the_template(source: str) -> dict[str, str]:
    """The word to sentence mapping the template renders the first paint from."""
    block = re.search(r"\$engineSentences = \[(.*?)\];", source, re.DOTALL)
    if block is None:
        return {}
    return dict(re.findall(r"'([a-z_]+)' => \$l->t\('([^']+)'\)", block.group(1)))


def engine_sentences_of_the_script(source: str) -> dict[str, str]:
    """The same mapping as the script writes it on every poll."""
    block = re.search(r"function engineSentence \(state\) \{(.*?)\n  \}", source, re.DOTALL)
    if block is None:
        return {}
    return dict(re.findall(r"case '([a-z_]+)':\s*\n\s*return t\('findling', '([^']+)'\)", block.group(1)))


# The tree of PHP sources of the companion app, and the one interface name that
# must not appear anywhere in it. SearchComposer switches a button "Search in
# Findling" into the unified search dialog for a provider that implements it,
# and that button has neither a click handler nor an href in stable33, stable34,
# stable35 or master. A dead button is worse than no button, so the entry point
# to the result page is an ordinary result entry at the end of the group and
# this interface is implemented nowhere (09-UI-SPEC, verification table).
APP_PHP_ROOT = REPO_ROOT / "php" / "lib"
IN_APP_SEARCH = "IInAppSearch"


def scan_app_php_sources(name: str, source: str) -> list[str]:
    """Findings of one PHP source of the app: the interface that draws a dead button."""
    if IN_APP_SEARCH in source:
        return [
            (
                f"{name}: names {IN_APP_SEARCH}, which switches a button without a click handler "
                "and without an href into the search dialog"
            )
        ]
    return []


def _app_php_sources() -> list[tuple[str, str]]:
    """Every PHP source of the app below ``php/lib``, as (path below php, source)."""
    return [
        (path.relative_to(REPO_ROOT / "php").as_posix(), path.read_text(encoding="utf-8"))
        for path in sorted(APP_PHP_ROOT.glob("**/*.php"))
    ]


# The empty state of the result page, and the banner it must not contradict.
#
# Block 4 of ``search.php`` used to render whenever the hit list was empty, and
# with a term it says "no file contains X". That is a statement about a search
# that happened and came back with nothing, so it is untrue in every state where
# a banner above it says that the search did not happen at all (silent backend,
# version drift, no home folder) or that it did not go all the way (the paging
# ceiling, an index still being built). Both blocks on one screen then tell the
# user two different things to do, wait and retype, and only one of them can be
# right. Reachable without any hand editing: a stopped backend, and the ceiling
# after a dozen clicks on "next page".
#
# The template therefore decides once, in ``$showEmpty``, next to the banner
# decision it depends on, and this gate holds that decision. The variant without
# a term is an invitation and never a claim, which is why the decision has to
# read ``$hasQuery`` as well: a page that a hint reached before the user typed
# anything must still say what it is for. Bug audit A of phase 9, 09.09.2026.
_EMPTY_STATE = re.compile(r'class="findling-empty"')
_EMPTY_STATE_BRANCH = re.compile(r"\}\s*elseif\s*\(\$showEmpty\)\s*\{")
_EMPTY_STATE_DECISION = re.compile(r"\$showEmpty\s*=(?P<body>[^;]*);", re.DOTALL)


def scan_page_template_for_an_unguarded_empty_state(name: str, source: str) -> list[str]:
    """Findings of the result page template: an empty state that speaks over a banner."""
    if not _EMPTY_STATE.search(source):
        return []

    findings: list[str] = []
    if not _EMPTY_STATE_BRANCH.search(source):
        findings.append(
            f"{name}: the empty state does not sit behind elseif ($showEmpty), so it renders "
            "under a banner that has already explained the emptiness"
        )

    decision = _EMPTY_STATE_DECISION.search(source)
    if decision is None:
        findings.append(
            f"{name}: no $showEmpty decision, so nothing keeps the sentence about a search "
            "that came back empty away from a page whose search never happened"
        )
    else:
        missing = [marker for marker in ("$hasError", "$hasHint", "$hasQuery") if marker not in decision.group("body")]
        if missing:
            findings.append(f"{name}: the $showEmpty decision does not read {', '.join(missing)}")

    return findings


# -- the prohibitions of phase 13 that text can judge ----------------------
#
# 13-UI-SPEC marks six points of its prohibition list with [G], which means
# "this one can be read off a file". A prohibition without a gate is an
# intention: it holds until the next rebuild, and nothing says a word on the day
# it stops holding. The ones below are the ones the contract itself declared
# checkable, and they are held in the shape the rest of this file has: a scanner
# that reads a source and names every finding, an anti vacuity clause that
# proves the scanner read something, and a self test that proves the scanner can
# still go red. Two of the six are not here: the literal colour and the removed
# focus ring are already ``scan_stylesheet``, the inline script and the style
# attribute are already ``scan_template``, and the dash and the emoji in the new
# catalogue values are ``scan_prose`` and arrive with plan 13-11.

# The class names of the filter row, all of them. The script of the result page
# must not know a single one: every one of the fourteen controls is a link that
# carries a finished address out of the controller, so the row works with script
# switched off, a middle click opens any of them in a tab, and the back button
# means what it always meant (13-CONTEXT D-02, D-03 and D-05). ``aria-current``
# travels with them because it is the attribute a script would reach for if it
# ever started to move the state around in the browser instead of asking the
# server for the next page.
FILTER_ROW_MARKERS = (
    "findling-filters",
    "findling-chip-link",
    "findling-sort",
    "aria-current",
)


def scan_page_script_for_the_filter_row(name: str, source: str) -> list[str]:
    """Findings of the result page script: any sign that it knows the filter row."""
    return [
        f"{name}: names {marker}, and the filter row is served by the server and not by a script"
        for marker in FILTER_ROW_MARKERS
        if marker in source
    ]


# The two elements that would turn the type choice into a form, and the count of
# the one form this page has. A select is the obvious way to offer ten choices
# and the wrong one here: it needs a submit or a listener, it hides the whole
# set of choices behind a closed control, and it cannot show which of them are
# in force, which is the one thing FILT-04 asks of this row (D-02).
_SELECT_ELEMENT = re.compile(r"<\s*(select|option)\b", re.IGNORECASE)
_FORM_ELEMENT = re.compile(r"<\s*form\b", re.IGNORECASE)


def scan_page_template_for_a_second_control_channel(name: str, source: str) -> list[str]:
    """Findings of the result page template: a select, an option, or a second form."""
    findings = [
        f"{name}: carries a <{element}> element, and the choices of this page are links"
        for element in sorted({found.lower() for found in _SELECT_ELEMENT.findall(source)})
    ]

    forms = len(_FORM_ELEMENT.findall(source))
    if forms != 1:
        findings.append(f"{name}: carries {forms} form elements, and this page has exactly one, the search field")

    return findings


# The state marker of a button, on a page whose every control is a link.
# ``aria-pressed`` belongs to ``role="button"``; an ``a`` element with an href
# is a link, and a pressed link is nothing. What the chips and the sort links
# announce instead is ``aria-current="true"``, the marker for "this one of the
# group is the one in force" (13-RESEARCH finding 11).
PRESSED_STATE = "aria-pressed"

APP_TEMPLATE_ROOT = REPO_ROOT / "php" / "templates"


def scan_template_for_a_pressed_link(name: str, source: str) -> list[str]:
    """Findings of one template of the app: the pressed marker of a button."""
    if PRESSED_STATE in source:
        return [f"{name}: carries {PRESSED_STATE}, which belongs to a button role, and a pressed link is nothing"]
    return []


def _app_templates() -> list[tuple[str, str]]:
    """Every template of the companion app, as (name, source)."""
    return [(path.name, path.read_text(encoding="utf-8")) for path in sorted(APP_TEMPLATE_ROOT.glob("*.php"))]


# The two markers that cut the filter row out of the template, and both of them
# are the comment opener of a block rather than a class name. Cutting on the
# opener is what lets the comments inside the region be stripped: the region
# then begins with a ``/*`` of its own, and the expression below closes it on
# the first ``*/``.
FILTER_ROW_START = "<?php /* Block 2b:"
FILTER_ROW_END = "<?php /* Block 3:"

_PHP_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)

# Every shape a count beside a chip could take, and the reason they are one
# prohibition and not four: a number, a dot, a greyed out chip and a plural
# sentence are the same piece of information, namely how many files of that kind
# this user would see. It would be worked out in front of the permission
# recheck, which is the one place that knows what the user may open, so it would
# be an answer about other people's files (T-02-93, T-13-47). The plural call is
# in the list because a counted sentence cannot be built without it, and
# ``disabled`` because greying a chip out says "nothing behind this one" as
# loudly as a nought would.
COUNT_ORACLE_MARKERS = ("count", "total", "badge", "disabled", "$l->n(")


def filter_row_of(source: str) -> str:
    """The region of the template between the two block markers, or the empty string."""
    start = source.find(FILTER_ROW_START)
    end = source.find(FILTER_ROW_END)
    if start == -1 or end == -1 or end <= start:
        return ""
    return source[start:end]


def scan_filter_row_for_a_counting_oracle(name: str, source: str) -> list[str]:
    """Findings of the filter row: any shape of an answer about what is behind a chip."""
    region = filter_row_of(source)
    if region == "":
        return [f"{name}: the filter row is no longer between {FILTER_ROW_START!r} and {FILTER_ROW_END!r}"]

    # The comments of the region are stripped first, and that is the whole
    # reason the region is cut on a comment opener. The block comment of the row
    # explains why there is no count, no dot and no greyed out chip, so a scan
    # over the raw text would go red on the very sentence that promises what
    # this gate holds.
    code = _PHP_BLOCK_COMMENT.sub("", region).lower()

    return [
        f"{name}: the filter row carries {marker!r}, which answers what is behind a chip before it is clicked"
        for marker in COUNT_ORACLE_MARKERS
        if marker in code
    ]


# The three controls of the row that a thumb aims at, and the three containers
# that wrap instead of scrolling sideways. Two halves of one promise: every
# control of the row is reachable, with a mouse, with a thumb and with a
# keyboard. A row out of which part of the choice has been pushed hides controls
# behind a gesture, and on a keyboard it cannot be found at all (T-13-51).
TOUCH_CONTROLS = (".findling-chip-link", ".findling-sort__link", ".findling-filters__reset")
WRAPPING_ROWS = (".findling-filters__row", ".findling-filters__group", ".findling-sort")

COARSE_QUERY = "@media (pointer: coarse)"


def block_body_of(source: str, opener: str) -> str:
    """The body of the rule or the query that begins at column zero with ``opener``."""
    match = re.search(rf"(?m)^{re.escape(opener)} \{{\n(?P<body>.*?)^\}}", source, re.DOTALL)
    return "" if match is None else match.group("body")


def scan_page_stylesheet_for_a_reachable_row(name: str, source: str) -> list[str]:
    """Findings of the result page stylesheet: a control too small or a row that scrolls."""
    findings: list[str] = []

    for selector in TOUCH_CONTROLS:
        body = block_body_of(source, selector)
        if body == "":
            findings.append(f"{name}: has no rule for {selector}")
        elif "min-height: var(--default-clickable-area)" not in body:
            findings.append(f"{name}: {selector} is not as tall as a clickable area of the theme")

    coarse = block_body_of(source, COARSE_QUERY)
    if coarse == "":
        findings.append(f"{name}: has no {COARSE_QUERY} query, so nothing on this page grows for a thumb")
    else:
        findings.extend(
            f"{name}: {selector} does not grow to 44px under a coarse pointer"
            for selector in TOUCH_CONTROLS
            if re.search(rf"{re.escape(selector)}[,\s][^}}]*min-height: 44px", coarse, re.DOTALL) is None
        )

    findings.extend(
        f"{name}: {selector} does not wrap, so the row would have to be scrolled sideways"
        for selector in WRAPPING_ROWS
        if "flex-wrap: wrap" not in block_body_of(source, selector)
    )

    if "overflow-x" in source:
        findings.append(f"{name}: carries overflow-x, and ten short words wrap rather than scroll out of sight")

    return findings


# The scroll container of the result page (issue #27). Nextcloud puts the output
# of a user page into #content, and core/css/apps.scss gives #content a fixed
# height and "overflow: clip" (seen from v32.0.0 to v34.0.4). The one element
# that scrolls inside it is #app-content ("overflow: auto", "height: 100%"),
# and the server does not supply it: a page that does not open it itself cannot
# be scrolled at all, and every hit below the fold is out of reach. search.css
# and search.js were written for that container from the start; the template
# was the half that never opened it.
SCROLL_CONTAINER_OPENER = '<div id="app-content">'
PAGE_BLOCK_CLASS = 'class="findling-search"'

_PHP_SECTION = re.compile(r"<\?php.*?\?>", re.DOTALL)
_CSS_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
_DIV_TAG = re.compile(r"<div\b[^>]*>|</div\s*>")


def scan_page_template_for_the_scroll_container(name: str, source: str) -> list[str]:
    """Findings of the result page: the page block has to sit in an #app-content of its own.

    The PHP sections are cut out first, comments and conditions with them, so
    what is judged is the markup the browser receives. Its first div has to be
    the container, the second the page block, and the div that closes the
    container has to be the last element of the file.
    """
    markup = _PHP_SECTION.sub("", source)
    tags = [match.group(0) for match in _DIV_TAG.finditer(markup)]
    opened = markup.count('id="app-content"')
    if opened != 1:
        return [f"{name}: opens #app-content {opened} times, the page needs it once"]
    if len(tags) < 2 or tags[0] != SCROLL_CONTAINER_OPENER or PAGE_BLOCK_CLASS not in tags[1]:
        return [f"{name}: the page block is not the first child of {SCROLL_CONTAINER_OPENER!r}, so nothing scrolls"]

    findings: list[str] = []
    depth = 0
    closed_at = -1
    for position, tag in enumerate(tags):
        depth += -1 if tag.startswith("</") else 1
        if depth == 0:
            closed_at = position
            break
    if closed_at != len(tags) - 1:
        findings.append(f"{name}: #app-content is closed before the end of the page, so part of it cannot scroll")
    elif markup[markup.rfind("</div") :].split(">", 1)[1].strip() != "":
        findings.append(f"{name}: markup follows the closing #app-content, outside the scroll container")
    return findings


def scan_page_stylesheet_for_the_scroll_container(name: str, source: str) -> list[str]:
    """Findings of the result page stylesheet: #app-content keeps the rules of the server."""
    if "#app-content" in _CSS_COMMENT.sub("", source):
        return [f"{name}: styles #app-content, whose overflow and height are the scrolling of the page"]
    return []


Scanner = Callable[[str, str], list[str]]


def _sources() -> list[tuple[str, str, Scanner]]:
    """The six files of the two pages, as (name, source, scanner).

    The scanner is typed as what it is rather than as an object. With ``object``
    the call in the comprehension below is not a call any type checker can
    verify, and the gate would only fail on the release that starts to care.

    Six since plan 09-06, and the three of the result page were added the day
    they were on disk and not earlier: every scanner returns an empty list for a
    file it cannot read, so a name in this list without a file behind it is not
    a red gate, it is a green one that reads nothing.

    **What was deliberately not extended with it.** The special tests further
    down stay literally on the administration files, and the three that would be
    tempting to "make consistent" are
    ``test_the_script_reads_the_token_inside_the_call``,
    ``test_the_script_polls_politely`` and
    ``test_both_halves_of_the_page_write_the_same_percent_separator``, together
    with every pair test after them. All of them describe a page that watches a
    running process: it reads a rotating token, it holds an abort controller, it
    asks whether the tab is visible, and it renders one value twice, once server
    side and once on every poll. The result page does none of that, because a
    search result is an answer to a question and not an observation. Widening
    those tests onto ``search.js`` turns the tree red for a property the new
    file deliberately does not have (pitfall 4 of the phase 9 research). What
    the new script has to hold instead is asserted in its own two tests, and
    they assert the absence of exactly those markers.
    """
    return [
        (TEMPLATE.name, TEMPLATE.read_text(encoding="utf-8"), scan_template),
        (STYLESHEET.name, STYLESHEET.read_text(encoding="utf-8"), scan_stylesheet),
        (SCRIPT.name, SCRIPT.read_text(encoding="utf-8"), scan_script),
        (PAGE_TEMPLATE.name, PAGE_TEMPLATE.read_text(encoding="utf-8"), scan_template),
        (PAGE_STYLESHEET.name, PAGE_STYLESHEET.read_text(encoding="utf-8"), scan_stylesheet),
        (PAGE_SCRIPT.name, PAGE_SCRIPT.read_text(encoding="utf-8"), scan_script),
    ]


# -- the real tree ---------------------------------------------------------


def test_every_file_of_the_two_pages_exists() -> None:
    # The anti vacuity clause. Every scanner below returns an empty list for a
    # file that is not there, so a gate that lost its files would look perfect.
    # Six paths since plan 09-06, and the count is the point of the clause: a
    # gate that reads nothing reports nothing, so the cleanest possible run of
    # this file is also the one in which it has stopped judging anything at all.
    #
    # The number left the name with plan 20-03. It was the last one in this file
    # that would have to be dragged along at a change nobody makes for its sake:
    # a third page brings eight paths, and a name that still said six would be
    # the note the next reader trusts instead of the tuple. The count itself
    # stays where it belongs, in the list below, which is the only place it can
    # be wrong and be seen.
    missing = [
        path.name
        for path in (TEMPLATE, STYLESHEET, SCRIPT, PAGE_TEMPLATE, PAGE_STYLESHEET, PAGE_SCRIPT)
        if not path.is_file()
    ]

    assert missing == []


def test_the_page_breaks_none_of_the_checkable_prohibitions() -> None:
    violations = [message for name, source, scan in _sources() for message in scan(name, source)]

    assert violations == []


def test_no_file_of_the_page_carries_a_dash_or_an_emoji() -> None:
    """The prohibition of the contract, over the six files of the pages and the six catalogues.

    The catalogues joined this scan with plan 11-08, and French is the reason.
    French typography brings guillemets and apostrophes with it and both are
    harmless here, but the em dash is common in French typesetting and would
    come in with the next wording, in a file that no gate of this repository had
    ever read. The German catalogues are read along with them: a rule that holds
    for one language and not for the others is the kind of asymmetry nobody
    remembers a year later.
    """
    violations = [message for name, source, _ in _sources() for message in scan_prose(name, source)]
    violations += [
        message for path in L10N_CATALOGUES for message in scan_prose(path.name, path.read_text(encoding="utf-8"))
    ]

    assert violations == []


def test_no_php_source_of_the_app_names_the_in_app_search_interface() -> None:
    violations = [message for name, source in _app_php_sources() for message in scan_app_php_sources(name, source)]

    assert violations == []


def test_the_scan_over_the_php_sources_reads_files() -> None:
    # The anti vacuity clause of the scan above. A glob that stopped matching,
    # or a root that moved, would report nothing over nothing and look like the
    # cleanest tree in the world. The controllers are named as well, because an
    # empty list is not the only way to read the wrong tree.
    names = [name for name, _ in _app_php_sources()]

    assert names != []
    assert [name for name in names if name.startswith("lib/Controller/")] != []


def test_the_script_reads_the_token_inside_the_call() -> None:
    # Not a prohibition of the contract but the mechanism behind one of them:
    # the token is rotated when the session is renewed, so a copy taken at load
    # time leaves the page on old numbers without an error anywhere. Read inside
    # a function means indented, and top level means column zero.
    source = SCRIPT.read_text(encoding="utf-8")
    lines = [line for line in source.splitlines() if "dataset.requesttoken" in line]

    assert lines != []
    assert [line for line in lines if not line.startswith((" ", "\t"))] == []


def test_the_script_polls_politely() -> None:
    # The three halves of the interaction contract that keep a forgotten tab
    # from questioning the instance for a week. admin.js and no other file: the
    # result page script is asserted to carry none of these markers, two tests
    # below.
    source = SCRIPT.read_text(encoding="utf-8")

    assert "AbortController" in source
    assert "visibilityState" in source


def test_the_page_script_does_no_polling() -> None:
    """The other side of the test above, over the other script.

    There is no polling on the result page, and the four markers are the ones
    that would show it: an abort controller, the visibility of the tab and the
    two timers. The page renders once, server side, and then stands still until
    somebody asks another question.
    """
    findings = scan_page_script_for_polling(PAGE_SCRIPT.name, PAGE_SCRIPT.read_text(encoding="utf-8"))

    assert findings == []
    # And the assertion can go red. Without this line a scanner whose body was
    # deleted would report a clean page over a script that polls every second.
    dirty = "const controller = new AbortController()\nwindow.setInterval(ask, 3000)\n"
    assert len(scan_page_script_for_polling("sample.js", dirty)) == 2


def test_the_page_script_does_not_intercept_a_click() -> None:
    """The return mark is written on the way out, and the link still travels.

    The interaction contract allows the script to listen for a click and write
    the mark, and forbids it to take the click away. A prevented default would
    make the script the owner of the navigation, and everything the return
    contract promises about the back button rests on the browser owning it.
    """
    findings = scan_page_script_for_interception(PAGE_SCRIPT.name, PAGE_SCRIPT.read_text(encoding="utf-8"))

    assert findings == []
    dirty = "link.addEventListener('click', function (event) { event.preventDefault() })\n"
    assert len(scan_page_script_for_interception("sample.js", dirty)) == 1


def test_the_empty_state_of_the_page_does_not_speak_over_a_banner() -> None:
    """The page says one thing about why a list is empty, not two.

    Probed on the running instance on 09.09.2026, in all five states: hits, a
    real empty result, no term, past the paging ceiling and a version drift. The
    two that produced the finding this gate now holds were the error block and
    the ceiling, both of which carried "no file contains X" underneath them.
    """
    findings = scan_page_template_for_an_unguarded_empty_state(
        PAGE_TEMPLATE.name, PAGE_TEMPLATE.read_text(encoding="utf-8")
    )

    assert findings == []

    # And it goes red on the shape it replaced, which is what makes this a gate
    # and not a decoration: a bare else that renders the empty state whatever
    # the banner above it says, and no decision anywhere.
    dirty = '<?php } else { ?>\n\t<div class="findling-empty">\n\t</div>\n<?php } ?>\n'
    assert len(scan_page_template_for_an_unguarded_empty_state("sample.php", dirty)) == 2

    # And on the half measure: the branch is there, the decision forgets the
    # hint, so the ceiling would go on contradicting itself while the error
    # block behaved.
    half = (
        "<?php $showEmpty = $hits === [] && !$hasError; ?>\n"
        "<?php } elseif ($showEmpty) { ?>\n"
        '\t<div class="findling-empty"></div>\n'
        "<?php } ?>\n"
    )
    assert scan_page_template_for_an_unguarded_empty_state("sample.php", half) == [
        "sample.php: the $showEmpty decision does not read $hasHint, $hasQuery"
    ]


def test_the_page_script_knows_nothing_about_the_filter_row() -> None:
    """The first [G] prohibition of phase 13: no script for filter or sort.

    The promise of D-02, D-03 and D-05 in one sentence: the filter row is served
    by the server. Every chip, every sort link and the reset link is an ordinary
    link on a finished address, so the whole row works with script switched off,
    a middle click opens any of them in a tab, and the back button means what it
    always meant. The one purpose of this file stays the return mark.

    **What this gate does not prove.** It reads names and not behaviour. A
    listener bound to a bare ``a`` element would carry none of these strings and
    would still take the row away from the browser; what keeps that out is
    ``test_the_page_script_does_not_intercept_a_click`` above, which forbids the
    one call that would be needed to make such a listener matter.
    """
    findings = scan_page_script_for_the_filter_row(PAGE_SCRIPT.name, PAGE_SCRIPT.read_text(encoding="utf-8"))

    assert findings == []
    # The anti vacuity clause: the file was read and it is not empty, so a clean
    # answer is an answer about a script and not about nothing.
    assert PAGE_SCRIPT.read_text(encoding="utf-8").strip() != ""
    # And it can go red, in the shape it would really arrive in: somebody wires
    # the chips up client side to save a page load.
    dirty = "document.querySelectorAll('.findling-chip-link').forEach(function (chip) {})\n"
    assert len(scan_page_script_for_the_filter_row("sample.js", dirty)) == 1


def test_the_filter_row_is_not_a_form_and_carries_no_select() -> None:
    """The second [G] prohibition: no select, no option and no second form.

    A select is the obvious way to offer ten choices and the wrong one on this
    page. It needs a submit button or a listener, it hides the whole set of
    choices behind a closed control, and it cannot show which of them are in
    force. The page answers with links instead, and it keeps exactly one form:
    the search field, which carries the active filters as hidden fields so that
    a sharpened term does not lose the narrowing.

    **What this gate does not prove.** It counts elements and does not read what
    the one form sends. Which fields travel with it is decided in
    ``PageController::formFilters()`` and asserted on the PHP side.
    """
    findings = scan_page_template_for_a_second_control_channel(
        PAGE_TEMPLATE.name, PAGE_TEMPLATE.read_text(encoding="utf-8")
    )

    assert findings == []
    # The anti vacuity clause, and it is the count itself: a template that lost
    # its form is reported, so a clean answer means one form was found.
    assert "<form" in PAGE_TEMPLATE.read_text(encoding="utf-8")
    # And it can go red on both halves, the element and the count.
    dirty = '<form action="/"><select name="types"><option value="pdf">PDF</option></select></form>\n<form></form>\n'
    assert len(scan_page_template_for_a_second_control_channel("sample.php", dirty)) == 3


def test_no_template_of_the_app_presses_a_link() -> None:
    """The third [G] prohibition: no aria-pressed on an a element.

    ``aria-pressed`` belongs to ``role="button"``. An ``a`` element with an href
    is a link, and a pressed link is nothing: a screen reader either says
    something meaningless or says nothing at all, and the state of the chip is
    then carried by its colour alone. The row uses ``aria-current="true"``,
    which is announced as "current".

    **What this gate does not prove.** It forbids the string in every template
    and does not ask which element carried it. That is deliberate: neither page
    has a control that would legitimately be pressed, so there is no case to
    make an exception for, and a scan that paired the attribute with its element
    would be a small HTML parser nobody wants to maintain here.
    """
    findings = [
        message for name, source in _app_templates() for message in scan_template_for_a_pressed_link(name, source)
    ]

    assert findings == []
    # The anti vacuity clause of the scan: a glob that stopped matching, or a
    # directory that moved, would report nothing over nothing.
    assert sorted(name for name, _ in _app_templates()) == ["admin.php", "search.php"]
    # And it can go red.
    dirty = '<a class="findling-chip-link" aria-pressed="true" href="/">PDF</a>\n'
    assert len(scan_template_for_a_pressed_link("sample.php", dirty)) == 1


def test_no_chip_of_the_filter_row_says_what_is_behind_it() -> None:
    """The prohibition of the counting oracle, over the region of the row itself.

    A number beside a chip, a dot, a greyed out chip and a plural sentence are
    the same piece of information: how many files of that kind this user would
    see. It would be worked out before the permission recheck, which is the one
    place that knows what the user may open, so it would be an answer about
    other people's files (T-02-93, and T-13-47 of this phase). All ten chips
    therefore look alike, including the ones behind which there is nothing, and
    a chip over an empty group leads to the empty state.

    The comments of the region are stripped before the scan, and that is why the
    region is cut on a comment opener rather than on a class name: the block
    comment of the row explains why there is no count and no greyed out chip, so
    a scan over the raw text would go red on the sentence that promises exactly
    what this gate holds.

    **What this gate does not prove.** It reads the template and not the
    controller. A count worked out in PHP and handed over under a harmless name
    would pass here and would have to be caught where the chips are built, in
    ``PageControllerTest``. What this gate holds is the rendering: no word of
    counting reaches the row.
    """
    findings = scan_filter_row_for_a_counting_oracle(PAGE_TEMPLATE.name, PAGE_TEMPLATE.read_text(encoding="utf-8"))

    assert findings == []
    # The anti vacuity clause: the region was found and it really is the row.
    region = filter_row_of(PAGE_TEMPLATE.read_text(encoding="utf-8"))
    assert region.count("findling-chip-link") >= 4
    # And it can go red, in three of the shapes the contract names at once, and
    # on the fourth failure this scan has: a region it can no longer find.
    dirty = (
        f"{FILTER_ROW_START} the filter row */ ?>\n"
        '<a class="findling-chip-link findling-chip-link--disabled">PDF'
        '<span class="findling-chip__count">$l->n(</span><span>$totalHits</span></a>\n'
        f"{FILTER_ROW_END}"
    )
    assert len(scan_filter_row_for_a_counting_oracle("sample.php", dirty)) == 4
    assert len(scan_filter_row_for_a_counting_oracle("sample.php", "<?php // no row here")) == 1


def test_every_control_of_the_filter_row_can_be_reached() -> None:
    """The last [G] prohibition, and the responsive promise behind it.

    Two halves of one sentence. Every chip, every sort link and the reset link
    is at least as tall as a clickable area of the theme and grows to 44px under
    a coarse pointer, because thirty four pixels is enough for a cursor and not
    for a thumb. And the three containers of the row wrap rather than scroll: a
    row out of which part of the choice has been pushed hides controls behind a
    gesture, and on a keyboard it cannot be found at all, so ten short words
    wrap instead (13-UI-SPEC, Responsive).

    **What this gate does not prove.** It reads declarations and cannot lay a
    page out. A rule that is present and overridden further down, or a container
    that wraps while its parent clips it, would pass here; the sight check on a
    narrow screen is acceptance probe 16 and stays a human one.
    """
    findings = scan_page_stylesheet_for_a_reachable_row(
        PAGE_STYLESHEET.name, PAGE_STYLESHEET.read_text(encoding="utf-8")
    )

    assert findings == []
    # The anti vacuity clause: the reader really found the blocks it judges, so
    # a clean answer is not an answer about two empty strings.
    stylesheet = PAGE_STYLESHEET.read_text(encoding="utf-8")
    assert block_body_of(stylesheet, ".findling-chip-link") != ""
    assert block_body_of(stylesheet, COARSE_QUERY) != ""
    # And it can go red on every half: a chip at the height of a label, a coarse
    # query that forgot it, and a row that scrolls instead of wrapping.
    dirty = (
        ".findling-chip-link {\n\tfont-size: 13px;\n}\n"
        ".findling-sort__link {\n\tmin-height: var(--default-clickable-area);\n}\n"
        ".findling-filters__reset {\n\tmin-height: var(--default-clickable-area);\n}\n"
        ".findling-filters__row {\n\toverflow-x: auto;\n}\n"
        ".findling-filters__group {\n\tflex-wrap: wrap;\n}\n"
        ".findling-sort {\n\tflex-wrap: wrap;\n}\n"
        "@media (pointer: coarse) {\n\t.findling-sort__link,\n\t.findling-filters__reset {\n"
        "\t\tmin-height: 44px;\n\t}\n}\n"
    )
    assert len(scan_page_stylesheet_for_a_reachable_row("sample.css", dirty)) == 4


def test_the_result_page_brings_its_own_scroll_container() -> None:
    """Issue #27: a result list longer than the window has to scroll.

    Reproduced in the browser on 12.10.2026: without the container nothing on
    the page moves under the wheel, the scroll bar or the keyboard; with it the
    page scrolls to the last hit and the pager. The reason is in the comment at
    SCROLL_CONTAINER_OPENER, and search.js depends on it as well: the return
    mark calls scrollIntoView, which moves the nearest scrollable ancestor.

    **What this gate does not prove.** It reads markup and cannot lay a page
    out. A rule of the theme or of a later Nextcloud that clips #app-content
    would pass here; the sight check with more hits than the window holds stays
    a human one.
    """
    template = PAGE_TEMPLATE.read_text(encoding="utf-8")
    stylesheet = PAGE_STYLESHEET.read_text(encoding="utf-8")

    assert scan_page_template_for_the_scroll_container(PAGE_TEMPLATE.name, template) == []
    assert scan_page_stylesheet_for_the_scroll_container(PAGE_STYLESHEET.name, stylesheet) == []
    # The anti vacuity clause: the markup that was judged is the page block.
    assert PAGE_BLOCK_CLASS in template
    # And it goes red on every shape: the page as 1.4.2 shipped it, a container
    # closed too early, markup after it, a second one, and a stylesheet that
    # takes the scrolling over.
    head = '<?php\n/* <div id="app-content"> in a comment does not count */\n?>\n'
    bare = head + '<div class="findling-search">\n\t<div class="findling-search__head"></div>\n</div>\n'
    early = head + '<div id="app-content">\n<div class="findling-search">\n</div>\n</div>\n<div></div>\n'
    trailing = head + '<div id="app-content">\n<div class="findling-search">\n</div>\n</div>\n<p></p>\n'
    twice = head + '<div id="app-content"><div class="findling-search"></div></div><div id="app-content"></div>\n'
    good = head + '<div id="app-content">\n<div class="findling-search">\n\t<?php } ?>\n</div>\n</div>\n'
    assert len(scan_page_template_for_the_scroll_container("sample.php", bare)) == 1
    assert len(scan_page_template_for_the_scroll_container("sample.php", early)) == 1
    assert len(scan_page_template_for_the_scroll_container("sample.php", trailing)) == 1
    assert len(scan_page_template_for_the_scroll_container("sample.php", twice)) == 1
    assert scan_page_template_for_the_scroll_container("sample.php", good) == []
    assert len(scan_page_stylesheet_for_the_scroll_container("sample.css", "#app-content {\n}\n")) == 1
    assert scan_page_stylesheet_for_the_scroll_container("sample.css", "/* #app-content */\n") == []


# -- self tests: the gate has to report every shape it judges --------------

_CLEAN_SCRIPT = """'use strict'

;(function () {
  async function ask (path) {
    const response = await fetch(OC.generateUrl('/apps/findling/admin/' + path), {
      headers: { requesttoken: document.head.dataset.requesttoken }
    })
    return response.json()
  }
})()
"""

_CLEAN_TEMPLATE = """<?php
\\OCP\\Util::addScript('findling', 'admin');
?>
<div id="findling-coverage" class="section"><?php p($l->t('Search coverage')); ?></div>
"""

_CLEAN_STYLESHEET = """#findling-coverage {
\tmax-width: 900px;
\tcolor: var(--color-main-text);
}
"""


def test_the_clean_samples_are_clean() -> None:
    # The counter sample of everything below. Without it a gate that reported
    # every file as broken would pass all the failure tests too. The stylesheet
    # sample also pins the id selector case: a hash followed by letters is not a
    # colour, and a gate that thinks it is would be deleted within a week.
    assert scan_script("sample.js", _CLEAN_SCRIPT) == []
    assert scan_template("sample.php", _CLEAN_TEMPLATE) == []
    assert scan_stylesheet("sample.css", _CLEAN_STYLESHEET) == []
    assert scan_prose("sample.js", _CLEAN_SCRIPT) == []


def test_markup_built_in_the_script_is_reported() -> None:
    source = _CLEAN_SCRIPT.replace("return response.json()", "document.body.innerHTML = path")

    violations = scan_script("sample.js", source)

    assert len(violations) == 1
    assert "text node" in violations[0]


def test_markup_built_with_insert_adjacent_html_is_reported() -> None:
    source = _CLEAN_SCRIPT.replace("return response.json()", "document.body.insertAdjacentHTML('beforeend', path)")

    violations = scan_script("sample.js", source)

    assert len(violations) == 1
    assert "insertAdjacentHTML" in violations[0]


def test_markup_written_with_document_write_is_reported() -> None:
    source = _CLEAN_SCRIPT.replace("return response.json()", "document.write(path)")

    violations = scan_script("sample.js", source)

    assert len(violations) == 1
    assert "document.write" in violations[0]


def test_a_php_source_naming_the_in_app_search_interface_is_reported() -> None:
    # The dirty sample of the scan over php/lib, and the shape it would really
    # arrive in: one more interface on the provider that is already there.
    dirty = "<?php\n\nfinal class Provider implements IProvider, " + IN_APP_SEARCH + " {\n}\n"

    assert scan_app_php_sources("lib/Search/Provider.php", "<?php\n\nfinal class Provider {\n}\n") == []
    violations = scan_app_php_sources("lib/Search/Provider.php", dirty)

    assert len(violations) == 1
    assert IN_APP_SEARCH in violations[0]
    assert "lib/Search/Provider.php" in violations[0]


def test_unescaped_output_in_the_template_is_reported() -> None:
    source = _CLEAN_TEMPLATE.replace("p($l->t(", "print_unescaped($l->t(")

    violations = scan_template("sample.php", source)

    assert len(violations) == 1
    assert "escaping" in violations[0]


def test_an_inline_script_in_the_template_is_reported() -> None:
    source = _CLEAN_TEMPLATE + "<script>alert(1)</script>\n"

    violations = scan_template("sample.php", source)

    assert len(violations) == 1
    assert "inline script" in violations[0]


def test_a_style_attribute_in_the_template_is_reported() -> None:
    """The fourth [G] prohibition, held by the scanner the inline script already uses.

    A style attribute is the CSS counterpart of an inline script: a declaration
    no stylesheet of this app can be read out of, that no theme variable reaches
    and that the next dark mode forgets. It was added to ``scan_template`` in
    plan 13-10 rather than written as a gate of its own for the result page,
    because the rule is the same one for both templates and a second gate would
    be a second place to keep right.

    **What this gate does not prove.** It reads the attribute and nothing about
    a stylesheet. The literal colours and the removed focus ring are the
    business of ``scan_stylesheet``, which runs over both stylesheets.
    """
    styled = scan_template("sample.php", _CLEAN_TEMPLATE + '<span style="color: #1a1a1a"></span>\n')

    assert len(styled) == 1
    assert "style attribute" in styled[0]
    # And the near miss stays clean: an attribute whose name merely ends in the
    # word is not a style attribute.
    assert scan_template("sample.php", _CLEAN_TEMPLATE + '<span data-style="x"></span>\n') == []


def test_a_literal_colour_in_the_stylesheet_is_reported() -> None:
    hexadecimal = scan_stylesheet("sample.css", _CLEAN_STYLESHEET.replace("var(--color-main-text)", "#1a1a1a"))
    functional = scan_stylesheet("sample.css", _CLEAN_STYLESHEET.replace("var(--color-main-text)", "rgb(26, 26, 26)"))

    assert len(hexadecimal) == 1
    assert "literal colour" in hexadecimal[0]
    assert len(functional) == 1
    assert "colour function" in functional[0]


def test_a_removed_focus_ring_is_reported() -> None:
    violations = scan_stylesheet("sample.css", _CLEAN_STYLESHEET.replace("max-width: 900px;", "outline: none;"))

    assert len(violations) == 1
    assert "focus ring" in violations[0]


def test_a_retired_api_is_reported_in_every_file() -> None:
    assert len(scan_script("sample.js", _CLEAN_SCRIPT + "OC.getCanonicalLocale()\n")) == 1
    assert len(scan_template("sample.php", _CLEAN_TEMPLATE + '<span class="icon-info"></span>\n')) == 1
    assert len(scan_stylesheet("sample.css", _CLEAN_STYLESHEET + ".icon-info { display: none }\n")) == 1


def test_a_dash_and_an_emoji_are_reported() -> None:
    assert len(scan_prose("sample.js", _CLEAN_SCRIPT + "// a dash " + EM_DASH + "\n")) == 1
    assert len(scan_prose("sample.js", _CLEAN_SCRIPT + "// a dash " + EN_DASH + "\n")) == 1
    assert len(scan_prose("sample.js", _CLEAN_SCRIPT + "// a face \U0001f600\n")) == 1


def test_both_halves_of_the_page_write_the_same_percent_separator() -> None:
    """IN-03, turned from a review note into a gate.

    The template renders the coverage figure once, server side, and the script
    rewrites it on every poll. If the two spell the separator differently, the
    number visibly changes its shape three seconds after the page opened with
    nothing having happened, and the page promised the opposite: a value does
    not change form when the script takes over.

    Both sides write the escape rather than the character, which is the second
    half of the fix. The literal was there all along and reads as an ordinary
    space in most editors, so the phase 4 review filed a drift that did not
    exist. An invisible agreement is one nobody can review.
    """
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")

    assert '"\\u{00A0}%"' in template
    assert "'\\u00a0%'" in script
    # And neither side smuggles the character in instead of naming it.
    assert NBSP not in template
    assert NBSP not in script


def test_every_half_of_the_page_carries_the_second_coverage_figure() -> None:
    """D-16 as a gate, and the other half of it is the PHPUnit case.

    The semantic figure fills up for hours after the full text figure is
    complete, so it is the one number on this page that moves while everything
    else stands still. That is exactly why it is the one that can be lost
    without anybody noticing: a template without it renders nothing, a service
    without it sends nothing, and a script without it leaves whatever the first
    render put there, and none of the three produces an error.
    """
    findings = (
        scan_coverage_keys(ADMIN_VIEW.name, ADMIN_VIEW.read_text(encoding="utf-8"))
        + scan_coverage_keys(TEMPLATE.name, TEMPLATE.read_text(encoding="utf-8"))
        + scan_coverage_keys(SCRIPT.name, SCRIPT.read_text(encoding="utf-8"))
    )

    assert findings == []


def test_a_half_that_lost_the_second_coverage_figure_is_reported() -> None:
    # The gate has to be able to go red, and the prefix case is the one it would
    # get wrong: a file that carries only embeddedPercent has lost the counter
    # the figure is made of, and a plain substring test would call it clean.
    assert len(scan_coverage_keys("sample.php", "'percent' => $percent,")) == 2
    assert len(scan_coverage_keys("sample.php", "'embeddedPercent' => $share,")) == 1
    assert scan_coverage_keys("sample.php", "'embedded' => 3, 'embeddedPercent' => 25,") == []


def test_the_second_figure_is_a_second_call_and_not_a_second_calculation() -> None:
    """The mechanism behind the pair, held where it is decided.

    One declaration and two calls. Two calculations for one kind of number are
    the beginning of the drift phase 4 avoided by working the denominator out
    exactly once, and the failure they produce is the worst kind this page has:
    two figures that are each plausible and no longer comparable.
    """
    php = ADMIN_VIEW.read_text(encoding="utf-8")

    # The call sites and not every mention of the name: the docblock of
    # coverage() names the method as well, and a count that included prose would
    # go red on an edit that only explained something better.
    assert php.count("public static function coverageShare(") == 1
    assert php.count("self::coverageShare(") == 2
    # And the second call is the one that knows the figure may be absent. Without
    # that guard a container older than this app would be shown as nought per
    # cent semantic coverage, which is a claim about something nobody asked.
    assert "$backendReachable && $embeddedKnown" in php


def test_every_half_of_the_page_carries_the_state_of_the_engine() -> None:
    """Plan 07-04 as a gate, in the shape the second coverage figure has one.

    The same failure mode, one field further on: the state of the engine is
    rendered server side and rewritten on every poll, and a half that loses it
    breaks nothing. The service stops sending a word, or the template stops
    holding a line, or the script stops writing one, and in all three cases the
    page keeps looking healthy while it no longer says whether the semantic half
    is going to work at all.
    """
    findings = [
        message
        for path in (ADMIN_VIEW, TEMPLATE, SCRIPT)
        for message in scan_engine_state(path.name, path.read_text(encoding="utf-8"))
    ]

    assert findings == []


def test_a_half_that_lost_the_state_of_the_engine_is_reported() -> None:
    # The gate has to be able to go red, and a file that is not one of the three
    # has to be a finding rather than a clean answer: a scanner that returned an
    # empty list for an unknown name would report a renamed file as perfect.
    assert len(scan_engine_state(TEMPLATE.name, '<p id="findling-semantic"></p>')) == 2
    assert len(scan_engine_state(ADMIN_VIEW.name, "'note' => $this->text($answer, 'note'),")) == 1
    assert scan_engine_state(SCRIPT.name, "backend.engineState findling-semantic-engine") == []
    assert len(scan_engine_state("somewhere-else.php", "engineState findling-semantic-engine")) == 1


def test_the_engine_line_is_not_hidden_behind_a_denominator_that_does_not_exist_yet() -> None:
    """Bug audit MEDIUM-3 of plan 07-05, as a gate over both halves.

    The line sat inside the block of the second coverage figure, and that block
    is shown only when there is a denominator. A fresh installation has none for
    hours, which is exactly the installation the line says the most to: whether
    there is a model in this image at all decides whether waiting is worth
    anything. It was invisible in the one situation it was written for.

    Held as the rule and not as the rendering, because there is no DOM here. The
    template hides the block on two conditions and the script shows it on two,
    and the second of them is the word about the engine in both.
    """
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")

    assert "$hasEngineWord = $engineState !== '';" in template
    assert "if (!$hasDenominator && !$hasEngineWord) { ?> hidden" in template
    assert "const hasEngineWord = typeof engineState === 'string' && engineState !== ''" in script
    assert "shown('findling-semantic', hasDenominator || hasEngineWord)" in script
    # And the share line inside keeps the denominator of its own, in both
    # halves: a block that appears for the engine line alone must not claim
    # that a figure could not be worked out. Since quick task 260929-kii the
    # line also stays hidden while the recount has not caught up, because the
    # recount sentence of the first block says why no share is shown.
    assert (
        'id="findling-semantic-unknown"<?php if (!$hasDenominator || $hasEmbeddedFraction || $recounting || $counting)'
        in template
    )
    assert (
        "shown('findling-semantic-unknown', hasDenominator && !hasFraction && coverage.recounting !== true "
        "&& coverage.counting !== true)" in script
    )


def test_a_numerator_above_its_denominator_shows_the_recount_sentence_in_both_halves() -> None:
    """Quick task 260929-kii: "607 of 587 indexable files are searchable".

    More indexed than the last count found indexable is the window until the
    next recount. AdminViewService answers null for both shares then and says
    recounting; the page shows neither a figure nor a fraction, not the sentence
    about a silent backend, but the recount sentence. Held in both halves,
    because the script rewrites the block on every poll.

    The sentence is neutral since review WR-02 of phase 27: a numerator above
    its denominator also follows a mass delete the container has not purged yet
    or a new exclusion before its cleanup, and "Files were added" was wrong in
    both. The old wording is gone from both halves and from every catalogue.
    """
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")
    sentence = (
        "%s files are searchable. The count of indexable files is being updated, "
        "and the share is shown again afterwards."
    )
    before = (
        "%s files are searchable. Files were added since the last count, "
        "so the share is shown again once they have been counted."
    )
    assert before not in template
    assert before not in script
    assert before not in catalogue_of(L10N_JSON)
    # Since V-45-10-05 (plan 45-10) the sentence is the plural half of a key
    # with its own singular, so one searchable file no longer reads "1 files".
    plural = sentence.replace("%s", "%n")
    singular = plural.replace("%n files are searchable.", "%n file is searchable.")
    assert f"_{singular}_::_{plural}_" in catalogue_of(L10N_JSON)

    assert "$recounting = ($coverage['recounting'] ?? false) === true;" in template
    # Since plan 43-06 neither sentence stands while the per document count
    # runs: the counting sentence says why no share is shown.
    assert (
        'id="findling-coverage-recounting"<?php if (!$hasDenominator || !$recounting || $counting) { ?> hidden'
        in template
    )
    assert (
        'id="findling-coverage-unknown"<?php if (!$hasDenominator || $hasFraction || $recounting || $counting) { ?> '
        "hidden" in template
    )
    assert f"'{singular}', '{plural}', $searchable)" in template

    assert "const recounting = hasDenominator && coverage.recounting === true" in script
    assert "shown('findling-coverage-recounting', recounting && !counting)" in script
    assert (
        "shown('findling-coverage-unknown', hasDenominator && !hasFraction && coverage.recounting !== true "
        "&& !counting)" in script
    )
    assert f"'{singular}', '{plural}', searchable)" in script
    assert "coverage.percent, coverage.recounting," in script


def test_both_halves_of_the_page_map_the_same_state_to_the_same_sentence() -> None:
    """The pair itself, and not only the presence of the two names.

    The template paints the sentence once and the script rewrites the very same
    element on the first poll. Two halves that agree on the identifier and
    disagree on the wording are worse than a half that lost the line: the page
    opens with one sentence and replaces it with another three seconds later,
    with nothing having happened on the instance.
    """
    template = engine_sentences_of_the_template(TEMPLATE.read_text(encoding="utf-8"))
    script = engine_sentences_of_the_script(SCRIPT.read_text(encoding="utf-8"))

    assert template != {}, "the mapping is no longer where this gate looks for it"
    assert script != {}, "the mapping is no longer where this gate looks for it"
    assert template == script
    # And the words are the ones the container really sends. The set is imported
    # from the container half rather than spelled again here, because a second
    # spelling of a closed set is a second thing to forget (T-07-02).
    assert set(template) == set(ENGINE_STATES)


def test_the_seven_sentences_of_the_engine_line_are_in_the_german_catalogue() -> None:
    """IN-02 for the new line: a sentence in one catalogue only is half German.

    The seventh is the one for a container that reports no state at all. It is
    reached through the default of both halves, so no mapping carries it and
    nothing but this line would notice its absence.

    Seven since 19.09.2026, and the one that came is the sentence for
    ``unloaded``: the container gave the weights back in an idle span, the next
    search answers with full text hits and pays the load again in the
    background. The number word is in the name of this test on purpose, so that
    a raised figure and a name still saying six cannot stand side by side.

    The self check of plan 20-03 read this name and left it standing, with the
    reason here rather than in a commit message. Neither the seven nor the word
    German counts catalogues: the seven counts the states of the engine, and the
    German catalogue is the reference every other one is held against by
    ``test_every_catalogue_carries_the_same_keys``. A sentence that reached
    ``de.json`` reaches every other catalogue through that gate, and a tenth
    language changes nothing in this name.
    """
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")
    catalogue = json.loads(L10N_JSON.read_text(encoding="utf-8"))["translations"]
    sentences = set(engine_sentences_of_the_template(template).values()) | {ENGINE_UNKNOWN_SENTENCE}

    assert len(sentences) == 7

    missing = [f"de.json: {sentence}" for sentence in sorted(sentences) if sentence not in catalogue]
    if ENGINE_UNKNOWN_SENTENCE not in template:
        missing.append(f"admin.php: {ENGINE_UNKNOWN_SENTENCE}")
    if ENGINE_UNKNOWN_SENTENCE not in script:
        missing.append(f"admin.js: {ENGINE_UNKNOWN_SENTENCE}")

    assert missing == []


# The two banners of plan 18-10 and the one line of the language diagnosis, by
# the ids the template gives them and the script flips. Held as a table so that
# a third element of this kind is added in one place and every gate below sees
# it.
REBUILD_BANNERS = ("findling-banner-rebuild", "findling-banner-rebuild-space")

# The advice that must not travel into the new banner, spelled once. It is the
# right advice under the banner it already stands in and the wrong one under a
# rebuild: that run carries the text the index already holds from one directory
# into another, and a reader who follows this command instead pays nineteen
# hours on the hardware this app is built for, for nothing.
RESTART_ADVICE = "occ findling:index --restart"


def scan_rebuild_banners(template: str, script: str) -> list[str]:
    """Findings of the two rebuild banners: an id one half knows and the other does not.

    The same failure mode the two gates above are written for, one element
    further on. A banner the template renders and the script never flips stands
    still for the whole life of the page; a banner the script flips and the
    template never rendered is a write into nothing. Neither produces an error
    anywhere.
    """
    findings: list[str] = []
    for banner in REBUILD_BANNERS:
        if f"'id' => '{banner}'" not in template:
            findings.append(f"admin.php does not render the banner {banner}")
        if f"shown('{banner}'" not in script:
            findings.append(f"admin.js never flips the banner {banner}")
    # The progress banner carries a figure in its sentence, so it needs the
    # second half of the pattern as well: the text is written into the span of
    # the banner and never into the paragraph, which holds the icon.
    if "text('findling-banner-rebuild-text'," not in script:
        findings.append("admin.js does not write the sentence of findling-banner-rebuild")
    return findings


def test_both_halves_of_the_page_carry_the_two_rebuild_banners() -> None:
    """Criterion 2 of phase 18 as a gate over the template and the script."""
    findings = scan_rebuild_banners(
        TEMPLATE.read_text(encoding="utf-8"),
        SCRIPT.read_text(encoding="utf-8"),
    )

    assert findings == []


def test_a_rebuild_banner_only_one_half_knows_about_is_reported() -> None:
    # The gate has to be able to go red, in both of its directions.
    assert len(scan_rebuild_banners("", "")) == 5
    assert len(scan_rebuild_banners("'id' => 'findling-banner-rebuild',", "")) == 4


def test_the_new_banner_does_not_advise_the_full_reindex() -> None:
    """The one sentence of this plan that is about what is NOT written.

    The rebuild banner and the reindex banner look alike from a distance and
    they are opposite advice. The count is asserted rather than the absence of
    the string, because the reindex banner is supposed to keep naming the
    command: a gate that forbade it outright would delete the one place where it
    is right.
    """
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")

    assert template.count(RESTART_ADVICE) == 1
    assert "older text analysis" in template
    # And the sentence that does carry it is the reindex one and not a new one.
    line = next(line for line in template.splitlines() if RESTART_ADVICE in line)
    assert "older text analysis" in line
    assert "rebuilding its index" not in line
    # The script writes the sentence of the new banner and never this command.
    assert RESTART_ADVICE not in script


def test_both_halves_of_the_page_carry_the_language_diagnosis() -> None:
    """Criterion 4 of phase 18: active against filled, and both names visible.

    The names and not the counts, and that is the difference to the startup
    warning of plan 18-09, which deliberately reports a number: a log line names
    the variable and never the value, while a page whose reader has to decide
    whether a search can work at all needs to see which chain is empty.
    """
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")
    view = ADMIN_VIEW.read_text(encoding="utf-8")

    assert 'id="findling-languages"' in template
    assert "text('findling-languages'," in script
    for key in ("languagesActive", "languagesFilled"):
        assert f"'{key}' => $this->text($answer, '{key}')," in view, key
        assert f"${key}" in template, key
        assert f"backend.{key}" in script, key


def test_both_halves_of_the_page_carry_the_model_line() -> None:
    """Plan 25-04 (D-25-08, D-25-13): precision and re-embedding progress.

    One line in the block "Findable by meaning", rendered by the template and
    rewritten by the script on every poll, so both halves carry the id, both
    keys and the same two model names. The names are built on this side out of
    the closed set of AdminViewService and never taken from the container as
    text (T-25-14), and the line hides itself when no precision was reported,
    which is what a container older than plan 25-12 looks like.
    """
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")

    assert "id=\"findling-semantic-model\"<?php if ($modelName === '') { ?> hidden<?php } ?>>" in template
    assert "p($modelLine)" in template
    assert "text('findling-semantic-model'," in script
    assert "shown('findling-semantic-model', name !== '')" in script
    for source in (template, script):
        assert "'Model: %1$s'" in source
        assert "'Model: %1$s, re-embedding %2$s (%3$s of %4$s)'" in source
        assert "'e5-small int8'" in source
        assert "'e5-small fp32'" in source
    # The fingerprint of the poll carries both fields, or a run that starts
    # while nothing else moves would never reach the page.
    assert "(view.backend || {}).precisionActive, (view.backend || {}).reembedRunning," in script
    for catalogue in L10N_CATALOGUES:
        keys = catalogue_of(catalogue)
        assert "Model: %1$s" in keys, catalogue.name
        assert "Model: %1$s, re-embedding %2$s (%3$s of %4$s)" in keys, catalogue.name


def test_every_new_status_key_has_exactly_one_line_in_the_service() -> None:
    """One key, one line, and the line is the whole translation of that key.

    backend() is the only place where a name from the container becomes a name
    of this page. A key read in two places would be judged twice and the two
    judgements would part company on the day one of them is corrected.
    """
    view = ADMIN_VIEW.read_text(encoding="utf-8")

    for key in (
        "languagesActive",
        "languagesFilled",
        "rebuildRunning",
        "rebuildDone",
        "rebuildTotal",
        "rebuildBlockedBytes",
        "precisionActive",
        "reembedRunning",
        "maxCells",
        "extractAddressSpaceBytes",
    ):
        assert view.count(f"'{key}' => ") == 1, key
    # The two limits of plan 33-03 (POL-01, plan 33-06) are optional counters:
    # a container of 1.4.x leaves them out, and a missing limit is a hidden line
    # on the page, never a limit of nought.
    for key in ("maxCells", "extractAddressSpaceBytes"):
        assert f"'{key}' => $this->optionalCounter($answer, '{key}')," in view, key
    assert "'rebuildRunning' => ($answer['rebuildRunning'] ?? false) === true," in view
    for key in ("rebuildDone", "rebuildTotal", "rebuildBlockedBytes"):
        assert f"'{key}' => $this->counter($answer, '{key}')," in view, key
    # The two fields of plan 25-04 come out of the object model of the answer
    # (contract of plan 25-12) and are judged against a closed set and a real
    # boolean, never cast (T-25-13).
    assert "'precisionActive' => self::precision(self::modelField($answer, 'precisionActive'))," in view
    assert "'reembedRunning' => self::strictFlag(self::modelField($answer, 'reembedRunning'))," in view
    assert "private const PRECISIONS = ['int8', 'fp32'];" in view
    # Phase 27, state Z13: the verdict of the precision out of the same object,
    # judged against the closed set of findling.precision without its empty word.
    assert view.count("'precisionVerdict' => ") == 1
    assert "'precisionVerdict' => self::precisionVerdict(self::modelField($answer, 'precisionVerdict'))," in view


def test_the_precision_verdicts_of_the_page_equal_those_of_the_container() -> None:
    """The closed list in PHP is findling.precision.VERDICTS without the empty word."""
    view = ADMIN_VIEW.read_text(encoding="utf-8")
    block = view.split("private const PRECISION_VERDICTS = [", 1)[1].split("];", 1)[0]
    listed = set(re.findall(r"'([a-z0-9_]+)'", block))

    assert listed == set(precision.VERDICTS) - {precision.VERDICT_NONE}


def test_the_guard_lines_are_built_out_of_closed_sets() -> None:
    """Plan 26-05 (D-26-01, D-26-02, D-26-04): chosen, in force, cause, way back.

    The seven fields come out of the object guard of the status answer and are
    judged against closed sets in the service; the template builds every word
    it shows out of its own maps and the catalogue (T-25-14 pattern). PHPUnit
    runs only in CI, so this gate holds the source shape locally.
    """
    view = ADMIN_VIEW.read_text(encoding="utf-8")
    template = TEMPLATE.read_text(encoding="utf-8")

    assert "private const GUARD_PROFILES = ['economy', 'standard', 'performance'];" in view
    assert "private const GUARD_CAUSES = ['memory_max_repeated', 'oom_kill', 'unclean_end'];" in view
    assert "preg_match('/^[0-9a-f]{32}$/D', $value)" in view
    for key, judge, field in (
        ("guardChosen", "profileName", "chosen"),
        ("guardEffective", "profileName", "effective"),
        ("guardCause", "guardCause", "cause"),
        ("guardConfirmable", "hexToken", "token"),
        ("slotsTarget", "guardCounter", "slotsTarget"),
        ("slotsInForce", "guardCounter", "slotsInForce"),
        ("slotsThrottled", "strictFlag", "throttled"),
    ):
        # D-27-12: the token is judged as before, but only whether it holds
        # reaches the page, as a real boolean.
        ending = " !== null," if key == "guardConfirmable" else ","
        assert view.count(f"'{key}' => ") == 1, key
        assert f"'{key}' => self::{judge}(self::guardField($answer, '{field}')){ending}" in view, key
    for element in ("findling-guard", "findling-slots"):
        assert f'id="{element}"<?php if (' in template, element
    # D-27-12: the occ way back is gone with its element, its variables and its
    # sentence; the way back is the button "Check again" of the profile block.
    for gone in (
        "findling-guard-way-back",
        "$wayBackCommand",
        "$wayBackParts",
        "$wayBackMarker",
        "profile_confirmed",
        "To lift the reduction after checking the memory: %1$s",
    ):
        assert gone not in template, gone
    for catalogue in L10N_CATALOGUES:
        keys = catalogue_of(catalogue)
        for key in (
            "Profile: chosen %1$s, in force %2$s (%3$s)",
            "OCR slots: %1$s of %2$s, memory tight",
        ):
            assert key in keys, (catalogue.name, key)


#: The sentence of issue #25, written out here because four places have to
#: carry it or its flag identically: the template renders it, the script only
#: toggles it, the service composes the flag, and every catalogue translates
#: it. The denominator of the coverage figure counts an external storage once
#: per user mount (reproduced with two sftp mounts of one directory: 30 files,
#: denominator 60), and this sentence is what keeps the page honest about it
#: until a dedup answers the ACL question. Since plan 39-01 (Weg C, D-37-03)
#: the figure counts a share of that kind once whenever it can, and the
#: sentence stands only in the fallback of 1.5. Its second half ("The search
#: itself holds every file once") went in the same plan, because it was wrong:
#: the index holds every copy under its own file id (F6 of 35-DEDUP-NOTIZ).
DUPLICATES_SENTENCE = (
    "External storages mounted once per user are counted once per mount here, so the same file can stand "
    "in this figure several times."
)


def test_the_duplicates_sentence_of_issue_25_stands_wherever_it_is_rendered() -> None:
    """The settled gap of issue #25: element, toggle, flag and translations.

    The flag may only come up when every other explanation is used up, so the
    service side is pinned to the composed conditions and not just to the key:
    external storages on, queues idle, every mount counted through, the
    container answering, no recount pending, and the failed files accounted
    for. A flag that fired earlier would name per-user mounts on an instance
    that is simply still working.
    """
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")
    view = ADMIN_VIEW.read_text(encoding="utf-8")

    assert (
        'id="findling-coverage-duplicates"<?php if (!$hasDenominator || !$duplicates) { ?> hidden<?php } ?>' in template
    )
    assert DUPLICATES_SENTENCE in template

    assert "shown('findling-coverage-duplicates', hasDenominator && coverage.duplicates === true)" in script
    # The fingerprint of the poll carries the flag, or a gap that settles while
    # nothing else moves would never reach the page.
    assert "coverage.provisional, coverage.duplicates, coverage.mountsFinished," in script

    assert view.count("'duplicates' => ") == 1
    # Plan 39-01: the flag can only come up while the deduplication did not
    # apply, so the sentence never stands next to a figure that has no
    # duplicates in it.
    assert "$duplicates = !$deduplicated\n\t\t\t&& $externalStorageOn" in view
    assert "&& $indexed + max(0, $failed) < $indexable;" in view

    for catalogue in L10N_CATALOGUES:
        assert DUPLICATES_SENTENCE in catalogue_of(catalogue), catalogue.name
    for checked in (template, script, *(path.read_text(encoding="utf-8") for path in L10N_CATALOGUES)):
        # The removed second half, by its end: no file of the page carries it.
        assert "holds every file once." not in checked


#: The two sentences of plan 39-01 next to "Deliberately left out" (ANZE-01,
#: L-36-05, and ANZE-02, L-36-06), both static and rendered by the template, the
#: script only toggles them.
LEFT_OUT_NONE_SENTENCE = (
    "Nothing is left out on purpose right now. Files that are too large, of a type Findling does not read, "
    "or excluded by a rule would be counted here, and they are not in the denominator above."
)
RULES_PENDING_SENTENCE = (
    "The exclusion rules were changed. The search applies them at once, the counters on this page follow "
    "once they have been worked out again."
)
LEFT_OUT_EXPLAIN_SENTENCE = (
    "Those files are too large, of a type Findling does not read, or excluded by a rule. They are not in "
    "the denominator above, so the coverage figure can reach a hundred per cent."
)


def test_nought_left_out_has_a_sentence_of_its_own() -> None:
    """ANZE-01 (L-36-05): at nought the page says what the figure would count.

    The sentence that explains a figure above nought ("Those files are too
    large ...") reads as if something had been left out when nothing was, so at
    nought it gives way to a sentence of its own. Both carry an id, the template
    renders both with the hidden attribute decided by the same number, and the
    script flips the two on every poll; the number belongs in the fingerprint,
    or a change from nought to five while nothing else moves is never drawn
    (D-16).
    """
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")

    assert template.count('id="findling-coverage-leftout-none"') == 1
    assert template.count('id="findling-coverage-leftout-explain"') == 1
    assert '<span id="findling-coverage-leftout-explain"<?php if ($leftOut === 0) { ?> hidden<?php } ?>>' in template
    assert '<span id="findling-coverage-leftout-none"<?php if ($leftOut !== 0) { ?> hidden<?php } ?>>' in template
    assert LEFT_OUT_NONE_SENTENCE in template
    assert LEFT_OUT_EXPLAIN_SENTENCE in template

    assert "shown('findling-coverage-leftout-explain', leftOut !== 0)" in script
    assert "shown('findling-coverage-leftout-none', leftOut === 0)" in script
    assert "coverage.deliberatelyLeftOut === 0" in script

    for catalogue in L10N_CATALOGUES:
        keys = catalogue_of(catalogue)
        assert LEFT_OUT_NONE_SENTENCE in keys, catalogue.name
    assert str(catalogue_of(L10N_JSON)[LEFT_OUT_NONE_SENTENCE]).startswith("Derzeit ist nichts bewusst ausgelassen.")


def test_a_rule_change_shows_a_hint_until_the_counters_follow() -> None:
    """ANZE-02 (L-36-06): after a save the page says why the counters lag.

    The search applies a new rule at once, the denominator and "Deliberately
    left out" follow with the next recount. The flag comes out of the service
    (a stamp written by saveRules only when the set of rules changed, against
    the start of the last recount and the crawl and sweep jobs in the list),
    and the hint stands next to every other state of the block, provisional
    and recounting included, so it is toggled on its own and travels in the
    fingerprint.
    """
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")
    view = ADMIN_VIEW.read_text(encoding="utf-8")

    assert template.count('id="findling-coverage-rules-pending"') == 1
    assert (
        '<p class="settings-hint" id="findling-coverage-rules-pending"<?php if (!$rulesPending) { ?> hidden<?php } ?>>'
        in template
    )
    assert RULES_PENDING_SENTENCE in template
    assert "shown('findling-coverage-rules-pending', coverage.rulesPending === true)" in script
    assert "coverage.rulesPending," in script
    assert "'rulesPending' => $rulesPending," in view

    for catalogue in L10N_CATALOGUES:
        assert RULES_PENDING_SENTENCE in catalogue_of(catalogue), catalogue.name
    assert str(catalogue_of(L10N_JSON)[RULES_PENDING_SENTENCE]).startswith("Die Ausschlussregeln wurden geändert.")


#: The four sentences of plan 43-06 (D-43-06, D-43-11, D-43-12, W10), character
#: for character the English lines of 43-TEXTE.md the owner accepted. Four places
#: carry each: the template renders it, the script writes and toggles it, the
#: service hands the flag through, and every catalogue translates it.
PER_DOCUMENT_HINT_SENTENCE = (
    "Since version 1.6.3, every document counts only once. Until now, external storage mounted separately "
    "for each user was counted once per mount, which is why the figures can now be lower than before. "
    "This note disappears seven days after the first complete count."
)
COUNTING_SENTENCE = (
    "The coverage is being counted document by document. On large instances this can take some time, and "
    "the search keeps working normally meanwhile. The figure appears here as soon as the count is finished."
)
NOT_READABLE_SENTENCE = (
    "%s files could not be read or got stuck repeatedly. They count as not searchable and lower the coverage figure."
)
# The singular of V-45-10-05 (plan 45-10, owner "Ok" 2026-11-25): one file no
# longer reads "1 files"; the plural above is the accepted line of 43-TEXTE.md.
NOT_READABLE_SINGULAR = (
    "%n file could not be read or got stuck repeatedly. It counts as not searchable and lowers the coverage figure."
)
# The catalogue key carries the count as %n, the placeholder $l->n picks the
# form by; the accepted line keeps its %s.
NOT_READABLE_PLURAL = NOT_READABLE_SENTENCE.replace("%s", "%n")
NOT_READABLE_KEY = f"_{NOT_READABLE_SINGULAR}_::_{NOT_READABLE_PLURAL}_"
LEGACY_SENTENCE = (
    "This instance has more storages than the count per document can handle. The figure is therefore "
    "counted per storage as in version 1.6.2, and a file mounted for several users can stand in it "
    "several times."
)
PHASE_43_TEXTS = REPO_ROOT / ".planning" / "phases" / "43-findling-1-6-3-sweep-und-zaehler" / "43-TEXTE.md"


def test_the_per_document_count_shows_its_four_sentences_in_both_halves() -> None:
    """Plan 43-06: hint, counting, not readable and fallback, the same rules on both sides.

    The hint stands while the service says so (pending, or younger than seven
    days after the first complete count); the counting sentence exactly while
    the container counts, with figure, recount sentence and the sentence about
    a silent backend hidden; the not readable sentence with its number above
    nought; the fallback sentence only for legacyReason limits, because a
    container of 1.6.2 (missing) already has the lockstep banner. German and
    French are character identical with the accepted lines of 43-TEXTE.md.
    """
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")
    view = ADMIN_VIEW.read_text(encoding="utf-8")

    for element in (
        "findling-coverage-per-document",
        "findling-coverage-counting",
        "findling-coverage-not-readable",
        "findling-coverage-legacy",
    ):
        assert template.count(f'id="{element}"') == 1, element
        assert f"shown('{element}', " in script, element
        assert f"text('{element}', " in script, element

    assert (
        '<p class="settings-hint" id="findling-coverage-per-document"'
        "<?php if (!$perDocumentHint) { ?> hidden<?php } ?>>"
        f"<?php p($l->t('{PER_DOCUMENT_HINT_SENTENCE}')); ?></p>" in template
    )
    assert (
        '<p class="settings-hint" id="findling-coverage-counting"<?php if (!$counting) { ?> hidden<?php } ?>>'
        f"<?php p($l->t('{COUNTING_SENTENCE}')); ?></p>" in template
    )
    assert (
        '<p class="settings-hint" id="findling-coverage-not-readable"'
        "<?php if ($notReadable === 0) { ?> hidden<?php } ?>>"
        f"<?php p($counted($l->n('{NOT_READABLE_SINGULAR}', '{NOT_READABLE_PLURAL}', $notReadable), $notReadable));"
        " ?></p>" in template
    )
    assert (
        '<p class="settings-hint" id="findling-coverage-legacy"<?php if (!$legacyLimits) { ?> hidden<?php } ?>>'
        f"<?php p($l->t('{LEGACY_SENTENCE}')); ?></p>" in template
    )
    assert "$counting = ($coverage['counting'] ?? false) === true;" in template
    assert "$perDocumentHint = ($coverage['perDocumentHint'] ?? false) === true;" in template
    assert "$notReadable = $whole($coverage['notReadable'] ?? 0);" in template
    assert "$legacyLimits = ($coverage['legacyReason'] ?? null) === 'limits';" in template
    assert "$hasFraction = $hasDenominator && $percent !== null && !$counting;" in template

    assert "const counting = coverage.counting === true" in script
    assert "const hasFraction = hasDenominator && percent !== null && !counting" in script
    assert "shown('findling-coverage-per-document', coverage.perDocumentHint === true)" in script
    assert "shown('findling-coverage-counting', counting)" in script
    assert "shown('findling-coverage-not-readable', notReadable > 0)" in script
    assert "shown('findling-coverage-legacy', coverage.legacyReason === 'limits')" in script
    assert f"text('findling-coverage-per-document', t('findling', '{PER_DOCUMENT_HINT_SENTENCE}'))" in script
    assert f"text('findling-coverage-counting', t('findling', '{COUNTING_SENTENCE}'))" in script
    assert (
        f"text('findling-coverage-not-readable', counted(n('findling', '{NOT_READABLE_SINGULAR}',"
        f" '{NOT_READABLE_PLURAL}', notReadable), notReadable))" in script
    )
    assert f"text('findling-coverage-legacy', t('findling', '{LEGACY_SENTENCE}'))" in script
    assert "coverage.counting, coverage.perDocumentHint, coverage.notReadable, coverage.legacyReason," in script

    assert "'perDocumentHint' => $perDocumentHint," in view
    assert "'counting' => $perDocument && $counting," in view

    accepted: dict[str, str] = {}
    for line in PHASE_43_TEXTS.read_text(encoding="utf-8").splitlines():
        tag, _, rest = line.partition(": ")
        if tag.count("-") == 1 and tag.split("-")[0] in {"EN", "DE", "FR"}:
            accepted[tag] = rest
    assert "Freigabe: ja" in PHASE_43_TEXTS.read_text(encoding="utf-8")
    english = {
        "HINT": PER_DOCUMENT_HINT_SENTENCE,
        "COUNTING": COUNTING_SENTENCE,
        "UNREADABLE": NOT_READABLE_SENTENCE,
        "LEGACY": LEGACY_SENTENCE,
    }
    for block, sentence in english.items():
        assert accepted[f"EN-{block}"] == sentence, block
        # The accepted line is the plural form of the key since V-45-10-05.
        key = NOT_READABLE_KEY if block == "UNREADABLE" else sentence
        for catalogue in L10N_CATALOGUES:
            assert key in catalogue_of(catalogue), (catalogue.name, block)
        for catalogue, tag in ((L10N_JSON, "DE"), (L10N_DE_DE_JSON, "DE"), (L10N_FR_JSON, "FR")):
            value = catalogue_of(catalogue)[key]
            form = value[-1].replace("%n", "%s") if isinstance(value, list) else value
            assert form == accepted[f"{tag}-{block}"], block


#: The one sentence of plan 40-06 (E-40-06-04, issue #36 Befund D), written out
#: here because four places carry it: the template renders it, the script writes
#: and toggles it, the service hands the figure through, and every catalogue
#: translates it.
GATEWAY_UNAVAILABLE_SENTENCE = (
    "The content gateway did not answer on the last indexing pass. The affected files stay in the queue and "
    "are tried again; the search keeps answering."
)


def test_a_silent_content_gateway_has_a_sentence_on_the_page() -> None:
    """Befund D of issue #36: a pass that ended as gateway_unavailable showed nowhere.

    The container sends gatewayUnavailableSince, the epoch second of the first
    aborted pass or null; the service hands it through as an optional counter,
    the template renders the one static sentence hidden while the gateway
    answers, and the script writes it through t() and textContent and toggles
    it on every poll, the figure in the fingerprint (T-40-26).
    """
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")
    view = ADMIN_VIEW.read_text(encoding="utf-8")

    assert template.count('id="findling-gateway-unavailable"') == 1
    assert (
        '<p class="settings-hint" id="findling-gateway-unavailable"<?php if (!$gatewayDown) { ?> hidden<?php } ?>>'
        in template
    )
    assert f"<?php p($l->t('{GATEWAY_UNAVAILABLE_SENTENCE}')); ?>" in template
    assert "$gatewayDown = is_int($backend['gatewayUnavailableSince'] ?? null)" in template

    line = script[script.index("function gatewayLine (backend)") :]
    line = line[: line.index("\n  }\n")]
    assert f"text('findling-gateway-unavailable', t('findling', '{GATEWAY_UNAVAILABLE_SENTENCE}'))" in line
    assert "shown('findling-gateway-unavailable', down)" in line
    assert "innerHTML" not in line
    assert "gatewayLine(view.backend || {})" in script
    assert "(view.backend || {}).gatewayUnavailableSince," in script

    assert view.count("'gatewayUnavailableSince' => ") == 1
    assert "'gatewayUnavailableSince' => $this->optionalCounter($answer, 'gatewayUnavailableSince')," in view

    assert len(L10N_CATALOGUES) == 18
    for catalogue in L10N_CATALOGUES:
        assert GATEWAY_UNAVAILABLE_SENTENCE in catalogue_of(catalogue), catalogue.name
    assert str(catalogue_of(L10N_JSON)[GATEWAY_UNAVAILABLE_SENTENCE]).startswith("Das Content-Gateway hat")


# Plan 45-24 (issue #25, F2): a long queue holds the comparison run back, and
# from one interval on the page says so. Text 3 of 45-23-PLAN.md, approved by
# the owner on 2026-11-22 18:37 ("Go mit den Empfehlungen", 45-FREIGABEN.md);
# DE and FR are the approved wordings, the six other languages are drafts after
# their documents.
RECONCILE_HELD_SENTENCE = (
    "A long queue has held the comparison run back for longer than its interval. It runs anyway once it has "
    "waited twice as long, and this note stays until it has been through all files; until then, files that only "
    "this run finds, for example new files on external storages, may be missing from the search."
)
APPROVED_25_HELD = {
    "de": (
        "Eine lange Warteschlange hält den Abgleichlauf schon länger als sein Intervall auf. Er läuft trotzdem, "
        "sobald er doppelt so lange gewartet hat, und dieser Hinweis bleibt, bis er alle Dateien durchgesehen hat; "
        "bis dahin können Dateien in der Suche fehlen, die nur er findet, zum Beispiel neue Dateien auf externen "
        "Speichern."
    ),
    "fr": (
        "Une longue file d'attente retient le passage de comparaison depuis plus longtemps que son intervalle. Il "
        "a lieu malgré tout dès qu'il a attendu deux fois plus longtemps, et ce message reste affiché jusqu'à ce "
        "qu'il ait parcouru tous les fichiers ; d'ici là, des fichiers que lui seul trouve, par exemple de nouveaux "
        "fichiers sur des stockages externes, peuvent manquer dans la recherche."
    ),
}


def catalogues_without(sentence: str, catalogues: Mapping[str, Mapping[str, object]]) -> list[str]:
    """The names of the catalogues that do not carry ``sentence`` as a key with a wording."""
    return [name for name, values in catalogues.items() if not str(values.get(sentence) or "").strip()]


def test_a_held_reconcile_has_a_sentence_on_the_page() -> None:
    """F2 of issue #25: the page names the wait of the comparison run.

    The container sends reconcileHeldSince, the epoch second the quiet mark
    began to hold a due walk, from one interval on, or null; the service hands
    it through as an optional counter, the template renders the one static
    sentence hidden while it is null, and the script writes it through t() and
    textContent and toggles it on every poll, the figure in the fingerprint.
    """
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")
    view = ADMIN_VIEW.read_text(encoding="utf-8")

    assert template.count('id="findling-reconcile-held"') == 1
    assert (
        '<p class="settings-hint" id="findling-reconcile-held"<?php if (!$reconcileHeld) { ?> hidden<?php } ?>>'
        in template
    )
    assert f"<?php p($l->t('{RECONCILE_HELD_SENTENCE}')); ?>" in template
    assert (
        "$reconcileHeld = is_int($backend['reconcileHeldSince'] ?? null) && $backend['reconcileHeldSince'] > 0;"
        in template
    )
    # Directly behind the sentence of the silent gateway.
    assert template.index('id="findling-gateway-unavailable"') < template.index('id="findling-reconcile-held"')

    line = script[script.index("function reconcileLine (backend)") :]
    line = line[: line.index("\n  }\n")]
    assert f"text('findling-reconcile-held', t('findling', '{RECONCILE_HELD_SENTENCE}'))" in line
    assert "shown('findling-reconcile-held', held)" in line
    assert "innerHTML" not in line
    assert "reconcileLine(view.backend || {})" in script
    assert "(view.backend || {}).reconcileHeldSince," in script

    assert view.count("'reconcileHeldSince' => ") == 1
    assert "'reconcileHeldSince' => $this->optionalCounter($answer, 'reconcileHeldSince')," in view

    assert len(L10N_CATALOGUES) == 18
    catalogues = {catalogue.name: catalogue_of(catalogue) for catalogue in L10N_CATALOGUES}
    assert catalogues_without(RECONCILE_HELD_SENTENCE, catalogues) == []
    for catalogue in (L10N_JSON, L10N_JS, L10N_DE_DE_JSON, L10N_DE_DE_JS):
        assert catalogues[catalogue.name][RECONCILE_HELD_SENTENCE] == APPROVED_25_HELD["de"], catalogue.name
    for catalogue in (L10N_FR_JSON, L10N_FR_JS):
        assert catalogues[catalogue.name][RECONCILE_HELD_SENTENCE] == APPROVED_25_HELD["fr"], catalogue.name
    for document, _ in LANGUAGE_TABLES:
        assert RECONCILE_HELD_SENTENCE in language_table(document), document.name

    # The failing sample: a catalogue without the sentence is named, and only it.
    lacking = dict(catalogues)
    lacking["es.json"] = {key: value for key, value in lacking["es.json"].items() if key != RECONCILE_HELD_SENTENCE}
    assert catalogues_without(RECONCILE_HELD_SENTENCE, lacking) == ["es.json"]


#: The remedy of gateway_error since plan 41-01 (E-40-07-05, post audit
#: F-40N-02). "The next run tries again." was not true for this reason: a
#: failed(gateway_error) on an unchanged etag was never tried again. Now the
#: reconcile tries it up to GATEWAY_ERROR_RETRIES times, and the sentence says
#: so in a number the test below binds to the constant.
GATEWAY_ERROR_REMEDY = (
    "Nextcloud could not open the file, often because its storage was not available. The nightly comparison "
    "tries it again up to three times, and a change to the file tries it at once."
)

#: The number of retries in words, as the English and the German sentence spell it.
RETRIES_IN_WORDS = {3: ("three times", "dreimal")}


def _reason_entry(view: str, reason: str) -> str:
    """The label and remedy pair of one reason in AdminViewService.php."""
    entry = view[view.index(f"'{reason}' => [") :]
    return entry[: entry.index("],")]


def test_the_remedy_of_a_gateway_error_says_when_it_is_tried_again() -> None:
    view = ADMIN_VIEW.read_text(encoding="utf-8")

    gateway = _reason_entry(view, "gateway_error")
    assert "'File was not retrievable'," in gateway
    assert f"'{GATEWAY_ERROR_REMEDY}'," in gateway
    assert "The next run tries again." not in gateway
    # The old sentence stays where it is true: timeout and ocr_failed are
    # tried again by the next pass that gets the file.
    for reason in ("timeout", "ocr_failed"):
        assert "'The next run tries again.'," in _reason_entry(view, reason), reason

    english, german = RETRIES_IN_WORDS[reconcile.GATEWAY_ERROR_RETRIES]
    assert f"up to {english}" in GATEWAY_ERROR_REMEDY

    assert len(L10N_CATALOGUES) == 18
    for catalogue in L10N_CATALOGUES:
        assert GATEWAY_ERROR_REMEDY in catalogue_of(catalogue), catalogue.name
    translated = str(catalogue_of(L10N_JSON)[GATEWAY_ERROR_REMEDY])
    assert translated.startswith("Nextcloud konnte die Datei nicht")
    assert f"bis zu {german}" in translated

    documents = sorted((REPO_ROOT / "docs").glob("l10n-*.md"))
    carrying = [path.name for path in documents if GATEWAY_ERROR_REMEDY in path.read_text(encoding="utf-8")]
    assert carrying == sorted(document.name for document, _ in LANGUAGE_TABLES)


# Plan 45-18 (issue #59): a refusal by a rule has its own reason, and the remedy
# of unreadable names the owner first. Texts 1 to 3 of 45-17-PLAN.md, approved
# by the owner on 2026-11-22 11:52 ("Go", 45-FREIGABEN.md); DE and FR are the
# approved wordings, the six other languages are drafts after their documents.
POLICY_BLOCKED_LABEL = "Blocked by a rule"
POLICY_BLOCKED_REMEDY = (
    "A rule keeps Findling from reading the file as any of the users asked, for example a watermark of Nextcloud "
    "Office that applies to the owner as well. The nightly comparison tries it again up to three times, and a "
    "change to the file tries it at once."
)
UNREADABLE_REMEDY = (
    "The file is still there. Check the advanced permissions of the Team Folder or the access rights on the "
    "external storage: Findling reads a file only as a user who may open it and asks its owner first, then its "
    "other users in alphabetical order, 20 at most. A file that is locked or offline is tried again a few times."
)
#: The remedy of 1.6.3 it replaces (decision c1: the old key leaves every catalogue).
UNREADABLE_REMEDY_BEFORE = (
    "The file is still there. Check the advanced permissions of the Team Folder or the access rights on the "
    "external storage: Findling reads a file only as a user who may open it and asks the first 20 of its users "
    "in alphabetical order. A file that is locked or offline is tried again a few times."
)
APPROVED_59: dict[str, dict[str, str]] = {
    "de": {
        POLICY_BLOCKED_LABEL: "Durch eine Regel blockiert",
        POLICY_BLOCKED_REMEDY: (
            "Eine Regel verhindert, dass Findling die Datei als einer der gefragten Nutzer liest, zum Beispiel ein "
            "Wasserzeichen von Nextcloud Office, das auch für den Besitzer gilt. Der nächtliche Abgleich versucht es "
            "bis zu dreimal erneut, eine Änderung an der Datei sofort."
        ),
        UNREADABLE_REMEDY: (
            "Die Datei ist noch vorhanden. Die erweiterten Berechtigungen des Team Folders oder die Zugriffsrechte "
            "auf dem externen Speicher prüfen: Findling liest eine Datei nur als Nutzer, der sie öffnen darf, und "
            "fragt zuerst ihren Besitzer, dann ihre übrigen Nutzer in alphabetischer Reihenfolge, höchstens 20. Eine "
            "gesperrte oder ausgelagerte Datei wird noch einige Male erneut versucht."
        ),
    },
    "fr": {
        POLICY_BLOCKED_LABEL: "Bloqué par une règle",
        POLICY_BLOCKED_REMEDY: (
            "Une règle empêche Findling de lire le fichier au nom des utilisateurs interrogés, par exemple un "
            "filigrane de Nextcloud Office qui s'applique aussi au propriétaire. La comparaison nocturne réessaie "
            "jusqu'à trois fois, et une modification du fichier relance la lecture immédiatement."
        ),
        UNREADABLE_REMEDY: (
            "Le fichier existe toujours. Vérifiez les permissions avancées du Team Folder ou les droits d'accès sur "
            "le stockage externe : Findling ne lit un fichier qu'en tant qu'utilisateur autorisé à l'ouvrir et "
            "interroge d'abord son propriétaire, puis ses autres utilisateurs par ordre alphabétique, 20 au plus. "
            "Un fichier verrouillé ou hors ligne est réessayé quelques fois."
        ),
    },
}
READER_CANDIDATES = REPO_ROOT / "php" / "lib" / "Service" / "ReaderCandidates.php"

#: A number of retries in words, per catalogue, as the remedies of gateway_error
#: and policy_blocked spell it. A catalogue is named by its file stem.
RETRY_WORDS: dict[int, dict[str, str]] = {
    3: {
        "en": "three times",
        "de": "dreimal",
        "de_DE": "dreimal",
        "fr": "trois fois",
        "es": "tres veces",
        "it": "tre volte",
        "nl": "drie keer",
        "pt_BR": "três vezes",
        "pt_PT": "três vezes",
        "zh_TW": "三次",
    }
}


def max_reader_tries(source: str) -> int:
    """MAX_READER_TRIES of ReaderCandidates.php, read out of its source."""
    found = re.findall(r"public const MAX_READER_TRIES = (\d+);", source)
    assert len(found) == 1, "MAX_READER_TRIES is no longer where this gate looks for it"
    return int(found[0])


def scan_reader_tries(texts: Mapping[str, str], tries: int) -> list[str]:
    """Every number in the unreadable remedy, per language, has to be ``tries``.

    The sentence promises how many users are asked; the constant decides it.
    One number per sentence and exactly that one, so a 21 in one language or a
    second figure that crept in is a violation of its own.
    """
    violations: list[str] = []
    for name, text in texts.items():
        numbers = re.findall(r"\d+", text)
        if numbers != [str(tries)]:
            violations.append(f"{name}: the remedy of unreadable carries {numbers}, MAX_READER_TRIES is {tries}")
    return violations


def scan_retry_words(texts: Mapping[str, str], retries: int) -> list[str]:
    """Every wording of a remedy that promises retries names ``retries`` in words.

    ``texts`` is named the way ``_wordings`` names it, the language is the part
    of the name before the suffix.
    """
    words = RETRY_WORDS.get(retries)
    if words is None:
        return [f"no words for {retries} retries, the remedies say three"]
    violations: list[str] = []
    for name, text in texts.items():
        word = words.get(name.split(".")[0])
        if word is None or word not in text:
            violations.append(f"{name}: the remedy does not say {word!r} for {retries} retries")
    return violations


def _wordings(english: str) -> dict[str, str]:
    """The sentence in English and in every catalogue, named by file stem and suffix."""
    texts = {"en": english}
    for catalogue in L10N_CATALOGUES:
        texts[f"{catalogue.stem}{catalogue.suffix}"] = str(catalogue_of(catalogue)[english])
    return texts


def test_policy_blocked_has_its_row_and_its_sentences_in_every_catalogue() -> None:
    view = ADMIN_VIEW.read_text(encoding="utf-8")

    entry = _reason_entry(view, "policy_blocked")
    assert f"'{POLICY_BLOCKED_LABEL}'," in entry
    assert f"'{POLICY_BLOCKED_REMEDY}'," in entry

    assert len(L10N_CATALOGUES) == 18
    for catalogue in L10N_CATALOGUES:
        values = catalogue_of(catalogue)
        assert POLICY_BLOCKED_LABEL in values, catalogue.name
        assert POLICY_BLOCKED_REMEDY in values, catalogue.name
    for catalogue in (L10N_JSON, L10N_JS, L10N_DE_DE_JSON, L10N_DE_DE_JS):
        values = catalogue_of(catalogue)
        for english in (POLICY_BLOCKED_LABEL, POLICY_BLOCKED_REMEDY):
            assert values[english] == APPROVED_59["de"][english], catalogue.name
    for catalogue in (L10N_FR_JSON, L10N_FR_JS):
        values = catalogue_of(catalogue)
        for english in (POLICY_BLOCKED_LABEL, POLICY_BLOCKED_REMEDY):
            assert values[english] == APPROVED_59["fr"][english], catalogue.name


def test_the_remedy_of_unreadable_names_the_owner_first_in_every_catalogue() -> None:
    view = ADMIN_VIEW.read_text(encoding="utf-8")

    entry = _reason_entry(view, "unreadable")
    assert f"'{UNREADABLE_REMEDY}'," in entry
    assert UNREADABLE_REMEDY_BEFORE not in view

    for catalogue in L10N_CATALOGUES:
        values = catalogue_of(catalogue)
        assert UNREADABLE_REMEDY in values, catalogue.name
        assert UNREADABLE_REMEDY_BEFORE not in values, catalogue.name
    for code, catalogues in (
        ("de", (L10N_JSON, L10N_JS, L10N_DE_DE_JSON, L10N_DE_DE_JS)),
        ("fr", (L10N_FR_JSON, L10N_FR_JS)),
    ):
        for catalogue in catalogues:
            assert catalogue_of(catalogue)[UNREADABLE_REMEDY] == APPROVED_59[code][UNREADABLE_REMEDY], catalogue.name
    for document, _ in LANGUAGE_TABLES:
        rows = language_table(document)
        assert UNREADABLE_REMEDY in rows, document.name
        assert UNREADABLE_REMEDY_BEFORE not in rows, document.name


def test_the_number_in_the_remedy_of_unreadable_is_max_reader_tries() -> None:
    tries = max_reader_tries(READER_CANDIDATES.read_text(encoding="utf-8"))

    assert tries == 20
    assert scan_reader_tries(_wordings(UNREADABLE_REMEDY), tries) == []


def test_the_reader_tries_gate_reports_a_number_that_is_not_the_constant() -> None:
    texts = _wordings(UNREADABLE_REMEDY)
    texts["es.json"] = texts["es.json"].replace("20", "21")

    violations = scan_reader_tries(texts, 20)

    assert len(violations) == 1
    assert violations[0].startswith("es.json: ")
    assert len(scan_reader_tries(_wordings(UNREADABLE_REMEDY), 21)) == len(texts)


def test_the_three_in_both_retry_remedies_is_gateway_error_retries() -> None:
    retries = reconcile.GATEWAY_ERROR_RETRIES

    assert scan_retry_words(_wordings(POLICY_BLOCKED_REMEDY), retries) == []
    assert scan_retry_words(_wordings(GATEWAY_ERROR_REMEDY), retries) == []


def test_the_retry_gate_reports_another_count() -> None:
    texts = _wordings(POLICY_BLOCKED_REMEDY)
    texts["nl.js"] = texts["nl.js"].replace("drie keer", "vier keer")

    violations = scan_retry_words(texts, 3)

    assert len(violations) == 1
    assert violations[0].startswith("nl.js: ")
    assert scan_retry_words(texts, 4) == ["no words for 4 retries, the remedies say three"]


# Plan 31-02 (D-31-03, Befund 13 of the plan check): every visible sentence of
# phase 31 travels in one bundle, two new ones for the ZIP code archive_limit and
# three changed ones. Each sentence is held in each catalogue as its own test
# case, named by sentence and file, so a red run says which file lacks which
# sentence instead of stopping at the first. The value is the sentence id, the
# sentence and the former key it replaces (None for a new one); a former key
# left in a file would be a dead row nobody renders.
#
# The visible wording avoids the blocked term of the owner's vocabulary rule
# (E-H2, test_store_metadata.py and test_public_artifacts.py): archive_limit is
# reserved for ZIP (plan 31-04), so the label says ZIP file.
REASON_SENTENCES_31_02: dict[str, tuple[str, str | None]] = {
    "archive_limit-label": ("ZIP file over the safety limits", None),
    "archive_limit-help": (
        (
            "None. ZIP files that are nested too deep, too large, too densely packed or hold too many files "
            "are skipped so the container keeps running."
        ),
        None,
    ),
    "unsupported_variant-label": ("Variant of this format that cannot be read", "Image variant that cannot be read"),
    "unsupported_variant-help": (
        (
            "None. The file uses a variant or an encoding Findling cannot read, for example Word 95 or an "
            "unusual image encoding."
        ),
        "None. The image uses an encoding the image library does not support.",
    ),
    "mime_not_allowed-help": (
        "None. Findling reads PDF, Office, OpenDocument, text, mails, ZIP files and images.",
        "None. Findling reads PDF, Office, OpenDocument, text and images.",
    ),
}

# The eighteen files by name, so that no catalogue drops out of L10N_CATALOGUES
# without a red line: nine language codes, each as the JSON PHP reads and the
# script the browser reads. Sixteen over eight until zh_TW joined (issue #53).
EXPECTED_CATALOGUE_NAMES = frozenset(
    f"{code}.{suffix}"
    for code in ("de", "de_DE", "es", "fr", "it", "nl", "pt_BR", "pt_PT", "zh_TW")
    for suffix in ("js", "json")
)

BLOCKED_STEM = "arch" + "iv"


def test_the_catalogue_list_holds_all_eighteen_files() -> None:
    names = [path.name for path in L10N_CATALOGUES]

    assert len(names) == 18
    assert set(names) == EXPECTED_CATALOGUE_NAMES


@pytest.mark.parametrize("catalogue", L10N_CATALOGUES, ids=lambda path: path.name)
@pytest.mark.parametrize("sentence_id", sorted(REASON_SENTENCES_31_02))
def test_the_reason_sentence_of_plan_31_02_stands_translated_in_the_catalogue(
    sentence_id: str, catalogue: Path
) -> None:
    sentence, former = REASON_SENTENCES_31_02[sentence_id]
    values = catalogue_of(catalogue)

    assert sentence in values, (catalogue.name, sentence_id)
    value = values[sentence]
    assert isinstance(value, str), (catalogue.name, sentence_id)
    assert value.strip() != "", (catalogue.name, sentence_id)
    assert value != sentence, (catalogue.name, sentence_id)
    if former is not None:
        assert former not in values, (catalogue.name, sentence_id)
    if catalogue.name.startswith("de"):
        assert BLOCKED_STEM not in value.lower(), (catalogue.name, sentence_id)


def test_the_reason_sentences_of_plan_31_02_stand_in_the_service() -> None:
    view = ADMIN_VIEW.read_text(encoding="utf-8")

    assert "\t\t'archive_limit' => [\n" in view
    for sentence_id, (sentence, former) in REASON_SENTENCES_31_02.items():
        assert view.count(f"'{sentence}'") == 1, sentence_id
        if former is not None:
            assert f"'{former}'" not in view, sentence_id


# Plan 26-08: the service reads the object guard of the status answer key by
# key through guardField, and the container spells those keys in GuardReport.
# Two spellings of one contract, held together here (T-26-28).
GUARD_FIELD_READ = re.compile(r"guardField\(\$answer, '([A-Za-z]+)'\)")
GUARD_CAUSES_CONSTANT = re.compile(r"private const GUARD_CAUSES = \[([^\]]*)\];")


def guard_fields_read_by(source: str) -> set[str]:
    """Every key the service reads out of the object guard."""
    return set(GUARD_FIELD_READ.findall(source))


def scan_guard_fields(name: str, source: str) -> list[str]:
    """Findings for every guard key the service reads that the container never sends."""
    sent = set(GuardReport.model_fields)
    return [
        f"{name}: guardField reads '{key}', which GuardReport does not carry"
        for key in sorted(guard_fields_read_by(source) - sent)
    ]


def guard_causes_of(source: str) -> set[str]:
    """The closed set of causes the service accepts, out of its constant."""
    match = GUARD_CAUSES_CONSTANT.search(source)
    assert match is not None, "AdminViewService.php lost its GUARD_CAUSES constant"
    return set(re.findall(r"'([a-z_]+)'", match.group(1)))


def test_every_guard_field_the_service_reads_is_sent_by_the_container() -> None:
    view = ADMIN_VIEW.read_text(encoding="utf-8")

    read = guard_fields_read_by(view)

    # The seven keys of plan 26-05; a regex that matched nothing would pass
    # every comparison below and prove nothing.
    assert read == {"chosen", "effective", "cause", "token", "slotsTarget", "slotsInForce", "throttled"}
    assert scan_guard_fields(ADMIN_VIEW.name, view) == []


def test_the_causes_of_the_service_are_the_causes_of_the_guard() -> None:
    view = ADMIN_VIEW.read_text(encoding="utf-8")

    assert guard_causes_of(view) == set(guard.CAUSES)


def test_a_guard_field_the_container_does_not_send_is_a_finding(tmp_path: Path) -> None:
    # Red probe: a copy of the service that reads a key GuardReport never
    # carries has to fail the scan, or the scan above guards nothing.
    copy = tmp_path / ADMIN_VIEW.name
    view = ADMIN_VIEW.read_text(encoding="utf-8")
    copy.write_text(
        view.replace(
            "self::guardField($answer, 'slotsInForce')",
            "self::guardField($answer, 'slotsNow')",
            1,
        ),
        encoding="utf-8",
    )

    findings = scan_guard_fields(copy.name, copy.read_text(encoding="utf-8"))

    assert findings == [f"{copy.name}: guardField reads 'slotsNow', which GuardReport does not carry"]


# Plan 27-08: the data side of the profile surface (UI-01). The template of
# plan 27-10 and the script of plan 27-12 read exactly these overview keys.
ADMIN_SETTINGS = REPO_ROOT / "php" / "lib" / "Settings" / "Admin.php"
PROFILE_SURFACE_KEYS = (
    "guardConfirmable",
    "profileStored",
    "profileSaved",
    "profileChosen",
    "profileSuggested",
    "profileEffective",
    "hardwareCores",
    "hardwareMemory",
    "storedPrecision",
    "probeSupported",
    "probeRunning",
    "probeStep",
    "profileCheck",
    "profileEnv",
    "reindexDocuments",
    "reindexSecondsInt8",
    "reindexSecondsFp32",
    "fp32DownloadBytes",
)
FP32_DOWNLOAD_CONSTANT = re.compile(r"public const FP32_DOWNLOAD_BYTES = (\d+);")


def php_list_constant(source: str, name: str) -> list[str]:
    """The words of a one line ``private const NAME = [...]`` of the service."""
    match = re.search(rf"private const {name} = \[([^\]]*)\];", source)
    assert match is not None, f"AdminViewService.php lost its {name} constant"
    return re.findall(r"'([A-Za-z0-9_]+)'", match.group(1))


def test_the_token_never_reaches_the_browser() -> None:
    """D-27-12, T-27-23: the confirmation token stays on the server.

    Until phase 26 the page showed the token inside an occ command. Since the
    probe confirms the way back itself, neither the overview nor the initial
    state nor the script may carry it; the page gets guardConfirmable instead.
    """
    for source in (ADMIN_VIEW, ADMIN_SETTINGS, SCRIPT, TEMPLATE):
        assert "guardToken" not in source.read_text(encoding="utf-8"), source.name
    assert "'guardConfirmable' => self::hexToken(" in ADMIN_VIEW.read_text(encoding="utf-8")
    # Plan 27-10: the template reads the flag and nothing that looks like the
    # token, and no command that would carry it survives in the markup.
    template = TEMPLATE.read_text(encoding="utf-8")
    assert "$backend['guardConfirmable']" in template
    for word in ("'token'", "profile_confirmed", "occ config:app:set"):
        assert word not in template, word
    # Plan 27-12: "Check again" sends the profile and nothing that confirms.
    assert "profile_confirmed" not in SCRIPT.read_text(encoding="utf-8")


def test_every_profile_key_of_the_overview_has_one_line() -> None:
    """UI-01: every key the surface reads is built in exactly one place.

    Two lines for one key would be two answers to one question, and the
    template and the script would each pick one. PHPUnit runs only in CI, so
    this gate holds the shape locally.
    """
    view = ADMIN_VIEW.read_text(encoding="utf-8")

    for key in PROFILE_SURFACE_KEYS:
        assert view.count(f"'{key}' => ") == 1, key


def test_the_env_variables_are_the_variables_of_the_profile() -> None:
    """D-27-14: the names next to an overruled value come out of a PHP map.

    The map has to name the four variables findling.profile reads, or the page
    would tell an admin to change a variable the container ignores.
    """
    view = ADMIN_VIEW.read_text(encoding="utf-8")

    for variable in (
        "FINDLING_OCR_DPI",
        "FINDLING_OCR_MAX_PAGES",
        "FINDLING_EMBED_BATCH_SIZE",
        "FINDLING_WRITER_HEAP_BYTES",
    ):
        assert f"=> '{variable}'," in view, variable
    # The wire keys the map reads are keys the status route really sends.
    for wire in ("ocrDpi", "ocrMaxPages", "embedBatchSize", "writerHeapBytes"):
        assert wire in PROFILE_VALUE_KEYS.values(), wire
        assert f"=> '{wire}'," in view, wire


def test_the_fp32_download_size_is_the_release_size() -> None:
    """D-27-01: the help line of the checkbox names the size of the release file."""
    match = FP32_DOWNLOAD_CONSTANT.search(ADMIN_VIEW.read_text(encoding="utf-8"))

    assert match is not None, "AdminViewService.php lost FP32_DOWNLOAD_BYTES"
    assert int(match.group(1)) == FP32_BYTES


def test_the_view_knows_the_probe_steps() -> None:
    """T-27-24: the view judges the step, verdict, cause and number keys of probe.py.

    The order of the steps counts as well: it is the order the progress line
    runs through.
    """
    view = ADMIN_VIEW.read_text(encoding="utf-8")

    assert tuple(php_list_constant(view, "PROBE_STEPS")) == probe.STEPS
    assert set(php_list_constant(view, "PROBE_VERDICTS")) == set(probe.VERDICTS)
    # The empty cause of "fits" is judged apart, like the empty guard cause.
    assert set(php_list_constant(view, "PROBE_CAUSES")) == set(probe.CAUSES)
    assert set(php_list_constant(view, "PROBE_NUMBERS")) == set(probe.NUMBER_KEYS)


# Plan 27-10: the block "Performance profile" of the template (UI-01, SC1). The
# ids of 27-UI-SPEC "Aufbau", which the script of plan 27-12 reads.
PROFILE_BLOCK_IDS = (
    "findling-profile",
    "findling-profile-hardware",
    "findling-profile-suggested",
    "findling-profile-in-force",
    "findling-profile-shrunk",
    "findling-profile-guard",
    "findling-profile-precision",
    "findling-profile-select",
    "findling-profile-describe-economy",
    "findling-profile-describe-standard",
    "findling-profile-describe-performance",
    "findling-profile-fp32",
    "findling-profile-fp32-help",
    "findling-profile-reindex",
    "findling-profile-env",
    "findling-profile-apply",
    "findling-profile-stay",
    "findling-profile-nochange",
    "findling-profile-progress",
    "findling-profile-progress-hint",
    "findling-profile-error",
    "findling-profile-verdict",
    "findling-profile-feedback",
    "findling-profile-nojs",
    "findling-profile-announce",
)
PROFILE_ENV_VARIABLES = (
    "FINDLING_OCR_DPI",
    "FINDLING_OCR_MAX_PAGES",
    "FINDLING_EMBED_BATCH_SIZE",
    "FINDLING_WRITER_HEAP_BYTES",
)


def cut_between(source: str, start: str, end: str) -> str:
    """The text from ``start`` up to ``end``, both of which must be there once."""
    assert source.count(start) == 1, start
    assert source.count(end) == 1, end
    begin = source.index(start)
    stop = source.index(end)
    assert begin < stop, (start, end)
    return source[begin:stop]


def profile_block_of(template: str) -> str:
    """The markup of the block, from its own id up to the rules block below it."""
    return cut_between(template, 'id="findling-profile"', 'id="findling-rules"')


def test_the_profile_block_has_one_select_with_three_profiles() -> None:
    """SC1, UI-01: one select, exactly three options, economy, standard, performance.

    The block stands directly above the rules block, which cut_between holds
    by demanding the order of the two ids.
    """
    block = profile_block_of(TEMPLATE.read_text(encoding="utf-8"))

    assert block.count("<select") == 1
    assert re.findall(r'<option value="([a-z]+)"', block) == ["economy", "standard", "performance"]
    assert block.count("<option") == 3
    # Without a stored profile the select is preset with the suggestion and
    # nothing is saved without a click (Z2).
    template = TEMPLATE.read_text(encoding="utf-8")
    assert (
        "$profileForm = $profileStored ? $profileSaved : ($profileSuggested !== '' ? $profileSuggested : 'economy');"
        in template
    )
    # The saved profile comes out of appconfig, never out of the container's
    # chosen, which lags one round behind a save (found live in plan 27-15).
    assert "$profileSavedKey = $profileKey($_['profileSaved'] ?? null);" in template
    assert "$profileSaved = $profileStored && $profileSavedKey !== '' ? $profileSavedKey : 'economy';" in template
    assert "$profileSaved = $profileStored && $profileChosen" not in template
    script = SCRIPT.read_text(encoding="utf-8")
    assert "const saved = profileCode(view.profileSaved)" in script
    assert "profile.saved = profile.stored && saved !== '' ? saved : 'economy'" in script
    # The shrink line keeps comparing the container's chosen with the profile
    # in force, so the script defines it next to the saved one.
    assert "const chosen = profileCode(view.profileChosen)" in script
    view = ADMIN_VIEW.read_text(encoding="utf-8")
    assert "'profileSaved' => $this->settingsService->profile()," in view


def test_the_profile_block_has_no_advanced_area() -> None:
    """ADM-04, D-27-11, T-27-33: one select and one checkbox and nothing to unfold."""
    block = profile_block_of(TEMPLATE.read_text(encoding="utf-8"))

    for element in ("<details", "<summary", "<textarea", "aria-expanded"):
        assert element not in block, element
    for word in ("Advanced", "advanced", "Erweitert", "erweitert"):
        assert word not in block, word
    inputs = re.findall(r"<input\b[^>]*>", block, re.DOTALL)
    assert len(inputs) == 1, inputs
    assert 'type="checkbox"' in inputs[0]
    assert 'id="findling-profile-fp32"' in inputs[0]


def test_the_profile_block_carries_every_id_of_the_contract() -> None:
    """27-UI-SPEC "Aufbau": every id once, so the script finds exactly one element."""
    template = TEMPLATE.read_text(encoding="utf-8")

    for element in PROFILE_BLOCK_IDS:
        assert template.count(f'id="{element}"') == 1, element
    # The fp32 tick and its help line are hidden under Economy (D-27-01).
    assert "id=\"findling-profile-fp32-row\"<?php if ($profileForm === 'economy') { ?> hidden" in template
    assert "id=\"findling-profile-fp32-help\"<?php if ($profileForm === 'economy') { ?> hidden" in template
    # Both forms of the reindex line lie in the markup (D-27-03, D-27-18).
    for form in ("findling-profile-reindex-long", "findling-profile-reindex-short"):
        assert f'id="{form}"' in template, form


def test_the_second_button_says_stay_on_economy() -> None:
    """D-27-11: the way down is "Stay on Economy", never the safe Standard."""
    template = TEMPLATE.read_text(encoding="utf-8")
    block = profile_block_of(template)

    assert "<?php p($l->t('Stay on Economy')); ?>" in block
    for source in (TEMPLATE, SCRIPT):
        assert "Stay on the safe Standard" not in source.read_text(encoding="utf-8"), source.name
    # The one primary button of the block is the apply button (accent reserve).
    assert block.count('class="primary"') == 1
    assert 'class="primary" id="findling-profile-apply"' in block


def test_the_verdict_card_has_all_three_icons_and_no_live_region() -> None:
    """D-27-04, D-27-10: the card is rendered server side, the region speaks once.

    All three verdict icons lie in the card, two of them hidden, and the card
    itself carries no aria-live: the one live region of the block is the
    announce span, so nothing is read out twice.
    """
    template = TEMPLATE.read_text(encoding="utf-8")
    block = profile_block_of(template)
    card = cut_between(block, 'id="findling-profile-verdict"', 'id="findling-profile-feedback"')

    assert card.count("<svg") == 1, "the three icons come out of one loop over $verdictIcons"
    assert "<?php foreach ($verdictIcons as $verdictCode => $verdictIcon) { ?>" in card
    assert re.search(r"\$verdictIcons = \['fits' => [^,]+, 'narrow' => [^,]+, 'nofit' => [^\]]+\];", template)
    assert "aria-live" not in card
    assert block.count("aria-live") == 1
    assert (
        '<span class="hidden-visually" id="findling-profile-announce" role="status" aria-live="polite"></span>' in block
    )
    # The verdict survives a reload because it is read out of profileCheck.
    assert "$check = is_array($_['profileCheck'] ?? null) ? $_['profileCheck'] : [];" in template


def test_the_env_lines_name_only_fixed_variables() -> None:
    """D-27-14, T-27-31: the variable next to a value comes out of the template.

    The four names stand in a map of the template keyed by the field the view
    judged; the variable string of the overview entry is never printed, and no
    word of the container answer reaches the markup.
    """
    template = TEMPLATE.read_text(encoding="utf-8")

    for variable in PROFILE_ENV_VARIABLES:
        assert f"=> '{variable}'," in template, variable
    assert "<code><?php p($envVariable); ?></code>" in template
    assert "['variable']" not in template
    assert "$answer" not in template


def test_the_slot_caps_of_the_descriptions_are_the_caps_of_the_profiles() -> None:
    """The descriptions name the upper bound of OCR slots out of config.py."""
    template = TEMPLATE.read_text(encoding="utf-8")

    assert (
        f"$slotCaps = ['standard' => {PROFILE_STANDARD_OCR_SLOTS_MAX}, "
        f"'performance' => {PROFILE_PERFORMANCE_OCR_SLOTS_MAX}];" in template
    )


# Plan 27-12: the script of the block. The maps of the two halves, read the
# way the engine sentence gate reads its pair.
SETTINGS_SERVICE = REPO_ROOT / "php" / "lib" / "Service" / "SettingsService.php"
# The two steps whose figures only the probe route knows: the template leaves
# them out and says "Check running." until the first probe poll.
STEPS_ONLY_THE_SCRIPT_NAMES = frozenset({"download", "ocr_n"})


def template_map(source: str, name: str) -> dict[str, str]:
    """The code to catalogue key mapping of one ``$name = [...]`` of the template."""
    block = re.search(rf"\${name} = \[(.*?)\];", source, re.DOTALL)
    assert block is not None, f"admin.php lost its map ${name}"
    return dict(re.findall(r"'([a-z0-9_]+)' => \$l->t\('([^']+)'", block.group(1)))


def script_map(source: str, name: str) -> dict[str, str]:
    """The same mapping as ``function name () { return {...} }`` of the script."""
    block = re.search(rf"function {name} \(\) \{{\n    return \{{(.*?)\n    \}}\n  \}}", source, re.DOTALL)
    assert block is not None, f"admin.js lost its map {name}"
    return dict(re.findall(r"(\w+): t\('findling', '([^']+)'\)", block.group(1)))


def test_the_hardware_short_sentence_carries_the_thresholds_of_the_config() -> None:
    """The sentence of hardware_short names the suggestion thresholds (D-24-06, D-24-07).

    The figures are read from findling.config, so a change of a threshold fails
    here instead of leaving the sentence of the admin page quietly out of date.
    POL-03, plan 33-07: the wording says what Findling sees, which profile it
    means and that a limit of the backend container counts, instead of "this
    box"; the owner accepted it in 33-WORTLAUT.md on 13.10.2026.
    """
    sentence = (
        "Findling sees fewer CPU cores or less memory than this profile requires. "
        f"Standard requires at least {SUGGEST_STANDARD_CORES} cores and "
        f"{SUGGEST_STANDARD_MEMORY_BYTES // 10**9} GB of memory, "
        f"Performance at least {SUGGEST_PERFORMANCE_CORES} cores and "
        f"{SUGGEST_PERFORMANCE_MEMORY_BYTES // 10**9} GB. "
        "If the backend container has a memory or CPU limit, that limit counts."
    )
    assert template_map(TEMPLATE.read_text(encoding="utf-8"), "probeCauseNames")["hardware_short"] == sentence
    assert script_map(SCRIPT.read_text(encoding="utf-8"), "probeCauseNames")["hardware_short"] == sentence


# POL-03 and the owner's answer G5 (c) of plan 33-01: the seven sentences of the
# page that said "box", each replaced by a key of its own in plan 33-07.
BOX_SENTENCES_BEFORE = (
    (
        "This box has fewer cores or less memory than the profile needs: Standard needs 3 cores and 6 GB, "
        "Performance 6 cores and 12 GB."
    ),
    "How much of this box Findling may use. Without a change Findling stays on Economy.",
    "Suggested for this box: %s",
    "Chosen %1$s, in force %2$s: this box has less hardware than the chosen profile needs.",
    "At most half of this box, up to %s OCR slots.",
    "fp32 is set, but this box has too little memory for it. The search uses int8.",
    "Choose a profile and check it on this box. Until then Economy stays in force.",
)
BOX_KEY = re.compile(r"\bbox\b")


def test_no_sentence_of_the_page_says_box_any_more() -> None:
    """POL-03 and G5 (c): no former box sentence is left behind anywhere.

    A replaced key that stays in a catalogue is an orphan nobody reads, and one
    that stays in a language table is a row the owner approves while the page
    says something else. The search runs over the eighteen catalogues, the
    template, the script and the six language documents, and asks in addition
    that no key of de.json carries the word box at all.
    """
    places = [*L10N_CATALOGUES, TEMPLATE, SCRIPT, *(document for document, _ in LANGUAGE_TABLES)]
    findings = [
        f"{path.name}: {sentence[:40]!r}"
        for path in places
        for sentence in BOX_SENTENCES_BEFORE
        if sentence in path.read_text(encoding="utf-8")
    ]

    assert findings == []
    assert [key for key in catalogue_of(L10N_JSON) if BOX_KEY.search(key)] == []
    # The anti vacuity clause: the places are the twenty six files (twenty three
    # until zh_TW brought two catalogues and a language document), and the
    # search finds a former sentence where one stands.
    assert len(places) == 26
    assert any(sentence in "x " + BOX_SENTENCES_BEFORE[2] + " y" for sentence in BOX_SENTENCES_BEFORE)


def test_the_script_and_the_template_name_every_probe_code_alike() -> None:
    """T-27-39: a code of the probe reads the same in the first paint and after a poll.

    Every step, verdict and cause of probe.py has one catalogue key, and the
    template map and the script map carry the same one. A half with another
    wording would change the sentence two seconds after the page opened, with
    nothing having happened on the box. The figures each cause needs are held
    equal as well, so neither half shows a sentence the other would hide.
    """
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")

    steps_template = template_map(template, "stepNames")
    steps_script = script_map(script, "stepNames")
    assert set(steps_script) == set(probe.STEPS)
    assert set(probe.STEPS) - set(steps_template) == STEPS_ONLY_THE_SCRIPT_NAMES
    assert {code: steps_script[code] for code in steps_template} == steps_template

    for name, codes in (("verdictNames", probe.VERDICTS), ("probeCauseNames", probe.CAUSES)):
        in_template = template_map(template, name)
        in_script = script_map(script, name)
        assert in_template != {}, name
        assert in_template == in_script, name
        assert set(in_script) == set(codes), name

    precision_template = template_map(template, "precisionSentences")
    assert precision_template != {}
    assert precision_template == script_map(script, "precisionSentences")

    needs_block = re.search(r"\$probeCauseNeeds = \[(.*?)\];", template, re.DOTALL)
    assert needs_block is not None
    needs_template = {
        code: re.findall(r"'([a-zA-Z0-9]+)'", keys)
        for code, keys in re.findall(r"'([a-z_]+)' => \[([^\]]*)\]", needs_block.group(1))
    }
    script_block = re.search(r"const PROBE_CAUSE_NEEDS = \{(.*?)\n  \}", script, re.DOTALL)
    assert script_block is not None
    needs_script = {
        code: re.findall(r"\['([a-zA-Z0-9]+)'", keys)
        for code, keys in re.findall(r"(?m)^\s+(\w+): \[(.*)\],?$", script_block.group(1))
    }
    assert needs_template != {}
    assert needs_template == needs_script
    for keys in needs_script.values():
        assert set(keys) <= set(probe.NUMBER_KEYS), keys


def test_the_probe_poll_is_two_seconds() -> None:
    """D-27-16: 2000 ms while a probe runs, never slower than the active status poll."""
    script = SCRIPT.read_text(encoding="utf-8")
    probe_poll = re.search(r"const POLL_PROBE_MS = (\d+)\n", script)
    active_poll = re.search(r"const POLL_ACTIVE_MS = (\d+)\n", script)

    assert probe_poll is not None
    assert active_poll is not None
    assert int(probe_poll.group(1)) == 2000
    assert int(probe_poll.group(1)) <= int(active_poll.group(1))
    # Its own abort controller, so neither poll cancels the other.
    assert "let probeRequest = null" in script
    assert "probeRequest = new AbortController()" in script


def _comparisons(body: str, names: Mapping[str, str]) -> set[str]:
    """The comparisons of the one negated conjunction of a needsProbe body, renamed."""
    match = re.search(r"return !\((.*)\)", body)
    assert match is not None, body
    found: set[str] = set()
    for part in match.group(1).split(" && "):
        left, right = (side.strip() for side in part.split(" === "))
        found.add(f"{names.get(left, left)} === {names.get(right, right)}")
    return found


def test_the_script_decides_the_probe_like_the_service() -> None:
    """D-27-09, T-27-40: the label of the button follows the rule of the server.

    No probe when the target is economy, or when the target is the stored
    profile and the only change is fp32 to int8. The script only picks the
    label; the server decides again. Both bodies are read and their
    comparisons put side by side under common names.
    """
    script = SCRIPT.read_text(encoding="utf-8")
    service = SETTINGS_SERVICE.read_text(encoding="utf-8")
    script_body = re.search(
        r"function needsProbe \(target, precision, stored, storedPrecision\) \{(.*?)\n  \}", script, re.DOTALL
    )
    service_body = re.search(
        r"public function needsProbe\(string \$profile, string \$precision\): bool \{(.*?)\n\t\}", service, re.DOTALL
    )
    default = re.search(r"public const PROFILE_DEFAULT = '([a-z]+)';", service)

    assert script_body is not None
    assert service_body is not None
    assert default is not None
    assert default.group(1) == "economy"
    for body in (script_body.group(1), service_body.group(1)):
        assert "'fp32'" in body
        assert "'int8'" in body
        assert "return false;" in body or "return false\n" in body
    assert "if (target === 'economy') {" in script_body.group(1)
    assert "if ($profile === self::PROFILE_DEFAULT) {" in service_body.group(1)

    script_names = {
        "target": "TARGET",
        "stored": "STORED",
        "storedPrecision": "STORED_PRECISION",
        "precision": "PRECISION",
    }
    service_names = {
        "$profile": "TARGET",
        "$this->profile()": "STORED",
        "$storedPrecision": "STORED_PRECISION",
        "$precision": "PRECISION",
    }
    assert _comparisons(script_body.group(1), script_names) == _comparisons(service_body.group(1), service_names)


def test_the_script_sends_only_profile_and_precision() -> None:
    """T-27-41, 27-UI-SPEC "Sicherheits- und Datenregeln": two values and no token.

    The POST of the probe start and the POST of the way down carry exactly
    profile and precision, and the GET of the probe state carries nothing.
    """
    script = SCRIPT.read_text(encoding="utf-8")
    posts = re.findall(r"send\((ROUTE_PROFILE(?:_CHECK)?), \{ ([^}]*) \}\)", script)

    assert {route for route, _ in posts} == {"ROUTE_PROFILE", "ROUTE_PROFILE_CHECK"}
    for route, body in posts:
        assert re.findall(r"(\w+):", body) == ["profile", "precision"], route
    assert script.count("send(ROUTE_PROFILE") == len(posts)
    reads = re.findall(r"ask\(ROUTE_PROFILE(?:_CHECK)?, ([^,]+),", script)
    assert reads == ["null"]
    for word in ("token", "confirm"):
        assert all(word not in body.lower() for _, body in posts), word


# Plan 27-13 (SC4, UI-01): the part of the template and of the script that is
# the block "Performance profile", cut at markers that stand once in each file.
# The template part starts at the comment above the variables of the block,
# because most of its sentences live in the maps there and not in the markup.
PROFILE_TEMPLATE_START = " * The performance profile of phase 27"
PROFILE_TEMPLATE_END = '<div id="findling-rules" class="section">'
PROFILE_SCRIPT_START = ' * Block "Performance profile" (plan 27-12'
PROFILE_SCRIPT_END = "  function render (view) {"
TEMPLATE_SENTENCE = re.compile(r"\$l->t\(\s*'((?:[^'\\]|\\.)*)'")
SCRIPT_SENTENCE = re.compile(r"\bt\(\s*'findling'\s*,\s*'((?:[^'\\]|\\.)*)'")
TEMPLATE_PLURAL = re.compile(r"\$l->n\(")
SCRIPT_PLURAL = re.compile(r"\bn\(\s*'findling'")
TEMPLATE_PLURAL_SENTENCE = re.compile(r"\$l->n\(\s*'((?:[^'\\]|\\.)*)'\s*,\s*'((?:[^'\\]|\\.)*)'")
SCRIPT_PLURAL_SENTENCE = re.compile(r"\bn\(\s*'findling'\s*,\s*'((?:[^'\\]|\\.)*)'\s*,\s*'((?:[^'\\]|\\.)*)'")


def plain_and_plural_sentences(template: str, script: str) -> set[str]:
    """The catalogue keys of a cut: plain sentences, and plural calls as their composite key."""
    for pattern, plural, part in (
        (TEMPLATE_PLURAL, TEMPLATE_PLURAL_SENTENCE, template),
        (SCRIPT_PLURAL, SCRIPT_PLURAL_SENTENCE, script),
    ):
        assert len(pattern.findall(part)) == len(plural.findall(part)), plural.pattern
    plain = {
        match.replace("\\'", "'")
        for pattern, part in ((TEMPLATE_SENTENCE, template), (SCRIPT_SENTENCE, script))
        for match in pattern.findall(part)
    }
    composite = {
        "_" + singular.replace("\\'", "'") + "_::_" + plural_form.replace("\\'", "'") + "_"
        for pattern, part in ((TEMPLATE_PLURAL_SENTENCE, template), (SCRIPT_PLURAL_SENTENCE, script))
        for singular, plural_form in pattern.findall(part)
    }
    return plain | composite


def profile_block_sentences() -> set[str]:
    """Every catalogue key the template and the script of the profile block ask for."""
    template = cut_between(TEMPLATE.read_text(encoding="utf-8"), PROFILE_TEMPLATE_START, PROFILE_TEMPLATE_END)
    script = cut_between(SCRIPT.read_text(encoding="utf-8"), PROFILE_SCRIPT_START, PROFILE_SCRIPT_END)
    # A plural call asks for its composite key (V-45-10-05 brought the first
    # ones into the blocks); a plural call the pattern cannot read stays a red
    # line here rather than a sentence this gate skips.
    return plain_and_plural_sentences(template, script)


def scan_missing_sentences(sentences: set[str], catalogues: dict[str, frozenset[str]]) -> list[str]:
    """Findings for every sentence a catalogue does not carry."""
    return [
        f"{name}: lacks {sentence!r}"
        for name, keys in sorted(catalogues.items())
        for sentence in sorted(sentences - keys)
    ]


def test_every_sentence_of_the_profile_block_is_in_every_catalogue() -> None:
    """SC4 of phase 27: every text of the block in all eight languages, sixteen files.

    The key set gate holds the sixteen files equal to de.json and says nothing
    about whether de.json carries what the page asks for; a sentence written
    into the template and forgotten in all sixteen files passes it and ships
    English on every page. This gate reads the sentences off the block itself,
    template and script, and asks for each of them in each file.
    """
    sentences = profile_block_sentences()

    # The anti vacuity clause: the cut found the block and its sentences, the
    # bare progress line, the step only the script names and the six codes of
    # D-27-20 among them.
    for sentence in (
        "Apply and check",
        "Stay on Economy",
        "More accurate search model (fp32)",
        "Check running.",
        "OCR with %s slots",
        "downloading the model, %1$s of %2$s",
        "Not enough disk space for the fp32 model.",
        "The available memory could not be read.",
        "The check was interrupted by a restart of the backend.",
        "The running indexing batch did not end within %s.",
        "The check stopped with an error.",
        "The index is being rebuilt right now. The check is possible afterwards.",
    ):
        assert sentence in sentences, sentence
    assert len(sentences) >= 72, len(sentences)

    findings = scan_missing_sentences(sentences, {path.name: frozenset(catalogue_of(path)) for path in L10N_CATALOGUES})

    assert findings == []
    # And the scan can go red: a catalogue that lost one sentence of the block
    # is exactly one finding.
    assert len(scan_missing_sentences({"Apply", "Profile"}, {"a.json": frozenset({"Profile"})})) == 1


# Plan 33-07 (EXCL-01, EXCL-03, POL-01, T-33-24): the parts of the template and
# of the script that are the block "Rules and limits", cut at markers that stand
# once in each file. The template part is two pieces, the variables of block
# five (where the refusal maps, the pattern help and the limit lines live) and
# the markup from the block's own div to the end of the file. The script part
# is two pieces as well, the rules functions up to the profile block and the
# limit lines behind render().
RULES_TEMPLATE_START = " * Block five: the four things an admin may change."
RULES_SCRIPT_START = " * Block five, the four rules, and the one part of this page that writes."
LIMITS_SCRIPT_START = " * One line of the limits per file (plan 33-06)"
LIMITS_SCRIPT_END = "  function cadence (view) {"

# Plan 45-04 (EXCL-05, EXCL-06, D-45-07 to D-45-09): the places each list has
# left, the refusal of * or ? in the folder field, the marking of a stored
# folder entry with one, and the sharper sentence of no_wildcard, which replaces
# the one of 1.6 in every catalogue and every language table.
SLOTS_SENTENCES = (
    "%1$s of %2$s slots free",
    "1 of %s slots free. This is the last one.",
    "0 of %s slots free. Remove an entry to add another one.",
)
WILDCARD_SENTENCE = 'Folders take no * or ?. For a pattern like Backup* use "Excluded patterns".'
NO_WILDCARD_SENTENCE = (
    'This entry has no * or ?. Add whole folders under "Excluded folders", or use a pattern like Name*.'
)
NO_WILDCARD_SENTENCE_BEFORE = 'This entry has no * or ?. Add it under "Excluded folders" instead.'
WILDCARD_ROW_WARNING = (
    "This entry contains * or ?, which folders do not support, so it only matches that exact text. "
    'Remove it and add it under "Excluded patterns".'
)


def rules_block_sentences() -> set[str]:
    """Every catalogue key the template and the script of the rules block ask for."""
    template_source = TEMPLATE.read_text(encoding="utf-8")
    script_source = SCRIPT.read_text(encoding="utf-8")
    assert template_source.count(RULES_BLOCK_START) == 1, RULES_BLOCK_START
    template = (
        cut_between(template_source, RULES_TEMPLATE_START, PROFILE_TEMPLATE_START)
        + template_source[template_source.index(RULES_BLOCK_START) :]
    )
    script = cut_between(script_source, RULES_SCRIPT_START, PROFILE_SCRIPT_START) + cut_between(
        script_source, LIMITS_SCRIPT_START, LIMITS_SCRIPT_END
    )
    # A plural call asks for its composite key (V-45-10-05 brought the first
    # ones into the blocks); a plural call the pattern cannot read stays a red
    # line here rather than a sentence this gate skips.
    return plain_and_plural_sentences(template, script)


def test_every_sentence_of_the_rules_block_is_in_every_catalogue() -> None:
    """T-33-24: every text of the block "Rules and limits" in all sixteen files.

    Until plan 33-07 only the profile block was read against every catalogue,
    so the 28 sentences of plans 33-05 and 33-06 shipped in English without a
    single gate going red. This gate reads the sentences off the rules block
    itself, template and script, and asks for each of them in each file.
    """
    sentences = rules_block_sentences()

    # The anti vacuity clause: the cut found the block, the pattern list, a
    # sentence for every refusal code of both lists, the numberless
    # confirmations and the limits block with its change hint.
    for sentence in (
        "Excluded folders",
        "Excluded patterns",
        PATTERN_HELP,
        FOLDER_HELP,
        "No pattern is set.",
        "Add pattern",
        "Remove pattern %s",
        "Enter a pattern.",
        "A folder path may be at most %s bytes long.",
        "A pattern may be at most %s characters long.",
        "At most %s folders can be excluded.",
        "At most %s patterns are allowed.",
        "This pattern is already in the list.",
        "The entry must not contain . or .. as a folder name.",
        "Use a single *: it already matches across folders.",
        "Brackets, braces and the backslash are not allowed. Only * and ? are wildcards.",
        "A leading ! is not supported. Patterns only exclude.",
        "The entry contains a control character.",
        "A pattern needs at least one character besides * and ?, otherwise it would exclude everything.",
        NO_WILDCARD_SENTENCE,
        WILDCARD_SENTENCE,
        WILDCARD_ROW_WARNING,
        *SLOTS_SENTENCES,
        (
            "Remove indexed content? Excluding %s also removes the already indexed documents that match that "
            "pattern from the index. The files themselves stay untouched on disk."
        ),
        (
            "Remove indexed content? Excluding %s also removes the already indexed documents that match these "
            "patterns from the index. The files themselves stay untouched on disk."
        ),
        *MOUNT_TEMPLATE_SENTENCES,
        *MOUNT_SENTENCES,
        "Limits per file",
        "Largest file the backend reads: %1$s (%2$s)",
        "Pages read per scanned document: %1$s, from the profile %2$s",
        CAP_SENTENCE,
        "Steps in the documentation",
    ):
        assert sentence in sentences, sentence
    assert len(sentences) >= 50, len(sentences)
    # The sentence of 1.6 sent a pattern typed without a wildcard to the folder
    # list and said nothing about the way back (D-45-09); it is gone from the
    # page and from every catalogue, not left behind as a dead key.
    assert NO_WILDCARD_SENTENCE_BEFORE not in sentences
    for path in L10N_CATALOGUES:
        assert NO_WILDCARD_SENTENCE_BEFORE not in catalogue_of(path), path.name

    catalogues = {path.name: frozenset(catalogue_of(path)) for path in L10N_CATALOGUES}
    findings = scan_missing_sentences(sentences, catalogues)

    assert findings == []
    # And the scan can go red on this very block: the German catalogue without
    # the label of the pattern list is exactly one finding, and it names both.
    lost = {"de.json": catalogues["de.json"] - {"Excluded patterns"}}
    assert scan_missing_sentences(sentences, lost) == ["de.json: lacks 'Excluded patterns'"]


def test_the_remedy_of_an_excluded_file_is_in_every_catalogue() -> None:
    """The diagnosis remedy of plan 33-05 names both lists, in all eight languages.

    AdminViewService translates it on the server, outside both cut blocks, so
    the gate above does not see it. The former sentence that named the folder
    list alone is gone from every file.
    """
    service = (REPO_ROOT / "php" / "lib" / "Service" / "AdminViewService.php").read_text(encoding="utf-8")
    assert f"'{EXCLUDED_REMEDY}'" in service
    for path in L10N_CATALOGUES:
        catalogue = catalogue_of(path)
        assert EXCLUDED_REMEDY in catalogue, path.name
        assert 'Remove the matching entry under "Excluded folders".' not in catalogue, path.name


def test_the_two_translation_files_carry_the_same_keys() -> None:
    """IN-02, and the reason it is a gate rather than a single deletion.

    This app has no string extractor: ``l10n/de.json`` and ``l10n/de.js`` are
    written by hand and have to stay identical, because Nextcloud reads the
    first from PHP and the second from the browser. A key removed from one of
    them alone is a sentence that is German on the server and English in the
    page, which is the shape of every half finished cleanup.
    """
    catalogue = json.loads(L10N_JSON.read_text(encoding="utf-8"))
    # de.js is a call of OC.L10N.register with the catalogue as its third
    # argument, so the object is cut out rather than parsed as a whole file.
    script = L10N_JS.read_text(encoding="utf-8")
    keys = set(json.loads(script[script.index("{") : script.rindex("}") + 1]))

    assert keys == set(catalogue["translations"])
    # The dead entry of IN-02 named a sentence the page never showed. Its
    # absence is asserted by name, so that a revert is a red test and not a
    # silent return.
    assert "Indexing, about %s left" not in keys
    # D-27-12: the occ way back of the guard is gone from the page, and so is its
    # sentence, from every one of the sixteen files and asserted by name.
    for path in L10N_CATALOGUES:
        assert "To lift the reduction after checking the memory: %1$s" not in catalogue_of(path), path.name


def test_the_german_catalogue_covers_both_german_language_codes() -> None:
    """Abweichung B of the phase 9 acceptance: de alone leaves de_DE in English.

    Four files, two languages, one set of words. The two ``de_DE`` catalogues
    carry the same text as the two ``de`` ones, and this test is what keeps them
    from drifting: a key added to one German catalogue and forgotten in the
    other is a page that is German for one half of the German speaking users and
    English for the other, and nothing in a diff would show it.

    Compared as text and not only as key sets, because that is the invariant
    that costs nothing to keep and catches a translated value as well as a
    missing key. The comparison runs over the text as Python reads it, so a
    different line ending in a working copy on Windows is not a finding.

    The hard number below stood at 173 until 10.09.2026 and then at 174. It
    rose by exactly one key, and the key is the sentence the result page says
    for a run that was handed candidates and kept none of them: finding
    DI-07-03 of phase 7, decided by the owner as V-1a on 10.09.2026 in
    .planning/phases/11-haertung-und-store-einreichung-v1-1/11-VORENTSCHEIDE.md.
    Without this paragraph the next reader takes a raised number for sloppiness
    and lowers it again. It is raised here rather than in plan 11-08 because
    the tree between the two plans would otherwise be red; 11-08 only reads it
    afterwards, and so does the French table of docs/l10n-french.md, which
    counts its coverage against exactly this key set.

    It stands at 197 since 17.09.2026, and the rise of 23 is the copywriting
    contract of phase 13, section "Copywriting Contract" of
    .planning/phases/13-filter-und-sortierung-auf-der-ergebnisseite/13-UI-SPEC.md.
    The 23 break down as ten chips (six file types and four time ranges), three
    row labels (File type, Time range, Sort by), three sort links, two ways of
    undoing a filter (the accessible name of one active chip and the link that
    drops all of them), two shapes of a date (the line in a hit and the dated
    accessible name of the same hit), and three sentences of the empty state
    under an active filter. That is the visible surface of FILT-01 to FILT-04,
    and every one of the 23 runs through the translation call of
    php/templates/search.php.

    This paragraph carries the same duty as the one above it: without it the
    next reader takes the raised number for sloppiness and lowers it again.
    Whoever raises it next writes the next paragraph.

    It stands at 198 since 19.09.2026, and the rise of one is "File contents",
    the group name Findling reports to the Unified Search
    (php/lib/Search/Provider.php, getName). The key predates phase 13 and was
    the single t() call of the PHP side without a catalogue entry, found by
    sight check 17 of the phase 13 acceptance (13-13-SUMMARY.md): every
    non-English user read that one group name in English. The French wording
    falls under the acceptance point that no French wording of this app has
    been checked by a native speaker yet.

    It stands at 199 since 19.09.2026 as well, later the same day, and the rise
    of one is the sentence of the sixth engine state: the model was released to
    save memory, and the next search answers with full text hits while it is
    read again in the background. The word ``unloaded`` is the owner decision of
    19.09.2026 for branch B of plan 14-09
    (.planning/phases/14-modell-entladung-im-leerlauf/14-CONTEXT.md), taken with
    this very cost written out: two spellings of the closed set, two sentence
    tables, six catalogue files and this figure. The French wording of that
    sentence was read and accepted unchanged by the owner at the phase
    checkpoint on 19.09.2026, and docs/l10n-french.md carries the dated note
    that says so.

    It stands at 202 since 24.09.2026, and the rise of three is plan 18-10 of
    phase 18: the two sentences of the rebuild banners and the one line of the
    language diagnosis. The first names the progress of a run that carries the
    documents of the index from one directory into another and deliberately
    names no command, because the command of the reindex banner next to it
    would cost the reader nineteen hours for nothing; the second names the
    bytes that were missing when that run refused itself, together with
    FINDLING_REBUILD_FALLBACK as the way out that needs no space; the third puts
    the switched on languages next to the ones whose chain really carries text,
    which is criterion 4 of the phase. The French wording of all three is cast
    from the table in docs/l10n-french.md and carries the dated reservation of
    24.09.2026 there: it is machine checked and the owner has not read it yet.

    It still stands at 202 on 25.09.2026, and what moved that day was not the
    figure but five of the names it counts: plan 20-01 of phase 20 put the five
    plural keys into the shape Nextcloud looks them up under,
    ``_<singular>_::_<plural>_``. Findling had carried them as the bare singular
    since the first catalogue, and the price of that was measured against the
    running instance rather than reasoned about: ``de`` and ``fr`` answered
    ``n('%n day', '%n days', 2)`` with ``2 days``, and so did every number above
    one. ``L10N::n`` builds the composite identifier, looks it up, and falls back
    to the English plural when it is not there; the bundled ``@nextcloud/l10n``
    does the same in the browser. Over every app that instance ships, 120 of 120
    plural entries carry the composite form and none carries the bare one. The
    figure is untouched by all of it: five keys renamed in place, in all six
    catalogues in one commit, because half a rename is a red G1.

    This paragraph carries the same duty as the four above it, and it carries it
    for a renamed key as much as for a raised figure. Whoever moves the number,
    or one of the names it counts, writes the next paragraph.

    It still stands at 202 at the end of plan 20-08, on 25.09.2026, and what
    grew that day was the number of files that carry it: from six catalogues
    over three language codes to sixteen over eight. Plans 20-04 to 20-08 added
    es, it, nl, pt_PT and pt_BR, two files each, every one with the same 202 keys
    and none with a key of its own. Their wordings are machine translations,
    cast from the tables of docs/l10n-spanish.md, docs/l10n-italian.md,
    docs/l10n-dutch.md and docs/l10n-portuguese.md, checked by the gates of this
    file and by nobody who speaks the language: each of those documents carries
    a dated reservation saying so, under the accepted process E-17-5 of an open
    community review in the app store. The figure is untouched by all of it, and
    that is the point of writing it down: sixteen files now move whenever it
    moves. Whoever moves it next writes the next paragraph.

    It stands at 204 since 26.09.2026, and the rise of two is issue #14: the
    label and the remedy of the new reason skipped(unreadable), which the queue
    writes for a Team Folder file that is there and that none of the users it
    asked may read. Both keys went into all sixteen files in one commit, the
    tables of the five language documents carry the two rows, and the wordings
    outside German and English are machine translations under the same dated
    reservation as the rest of those tables. Whoever moves it next writes the
    next paragraph.

    It stands at 205 since the review of issue #14 on the same day. The two
    keys of skipped(unreadable) were renamed, which moves no figure, to say
    what the queue checks: the first twenty users of a file in alphabetical
    order, and a file that is still there. The one new key is the sentence the
    result card of the lookup adds when the user typed in front of a path may
    not open the file it names, found through another member of its Team Folder
    or reached without the read bit. It went into all sixteen files in one
    commit, the five tables carry its row, and the wordings outside German and
    English stand under the same dated reservation. Whoever moves it next writes
    the next paragraph.

    It stands at 207 since 28.09.2026, and the rise of two is plan 25-04 of
    phase 25 (D-25-08, D-25-13): the model line of the block "Findable by
    meaning", once with the model alone and once with the progress of a
    re-embedding run. The model name inside it is built on this side out of the
    two precisions and is not translated. Both keys went into all sixteen files
    in one commit; the wordings outside German and English are machine
    translations under the same dated reservation as the rest, and the tables
    of the five language documents do not carry their rows yet. Whoever moves
    it next writes the next paragraph.

    It stands at 287 since 29.09.2026, and the move is plan 27-13 of phase 27:
    72 keys in, one key out. The 72 are the block "Performance profile" of
    27-UI-SPEC.md (UI-01, SC4), every sentence the template and the script of
    that block ask the catalogue for: the facts, the select with its three
    descriptions, the fp32 tick, the reindex line, the env lines, the buttons,
    the eight probe steps with the bare "Check running.", the verdict card, the
    thirteen causes (the five of D-27-20 among them), the start errors with
    the code rebuilding and the five precision verdicts. The one out is "To
    lift the reduction after checking the memory: %1$s", the occ way back of
    the guard, which D-27-12 replaced with the button "Check again". All
    sixteen files moved in one commit; the German wordings are the ones of the
    UI-SPEC the owner approved on 29.09.2026, the six other languages are
    machine translations under the same dated reservation as the rest, and
    the tables of the five language documents do not carry the rows yet.

    It stands at 288 since the same day, and the move is quick task
    260929-kii: one key in, the sentence the coverage block shows while more
    files are searchable than the last count found indexable, instead of a
    share or a fraction with a numerator above its denominator. All sixteen
    files moved in one commit, and the five language documents carry its row.

    It stands at 289 since the same day, and the move is review WR-10 of
    phase 27: one key in, the sentence of digest_mismatch for a file the admin
    placed, which stays on the volume and must not be called deleted. The
    review WR-02 before it renamed the recount sentence and moved no count.
    All sixteen files moved in one commit, and the five language documents
    carry its row, held by the language table gate since review WR-11.
    Whoever moves it next writes the next paragraph.

    It stands at 306 since 13.10.2026, and the rise of four is plan 32-05 of
    phase 32: the sentences of the filter entries php/js/unified-search.js puts
    into the menu of the unified search (D-32-04), the label of a type entry,
    the folder entry, its chip and the title of the folder picker. The six
    group names they build on existed already. All sixteen files moved in one
    commit, the five language documents carry the rows, and the wording is a
    draft the owner reads in plan 32-07. test_unified_search_plugin.py holds
    every key the script uses against every catalogue. Whoever moves it next
    writes the next paragraph.

    It stands at 334 since 14.10.2026, and the rise of 28 is plan 33-07 of
    phase 33: the sentences plans 33-05 and 33-06 put on the page, the pattern
    list with its help, the thirteen refusal sentences of both lists, the two
    numberless confirmations and the block "Limits per file" with its change
    hint (EXCL-01, EXCL-03, POL-01). Ten keys changed in place and moved no
    figure: the folder help, the diagnosis remedy, the ceiling sentence of
    finding B3, hardware_short (POL-03) and the six other sentences that said
    "box" (the owner's answer G5 (c)). All sixteen files moved in one commit,
    the five language documents carry the rows, the German and French wording
    is the one the owner accepted in 33-WORTLAUT.md, the five other languages
    are machine drafts under the same dated reservation as the rest.
    test_every_sentence_of_the_rules_block_is_in_every_catalogue holds the
    block against every catalogue. Whoever moves it next writes the next
    paragraph.

    It stands at 340 since 18.10.2026, and the rise of six is plan 33-10: the
    unit symbols B, KB, MB, GB, TB and PB of every size on the admin page, the
    formatter of the template, the one of the script and the unit label of the
    field "Largest file to read", became keys of their own. The owner's answer
    to O1 of the acceptance round was "fr angleichen sonst abgenommen", with
    the direction "Mo ueberall": French writes o, Ko, Mo, Go, To and Po, every
    other language keeps the English symbol as its value and names the six
    under its exceptions of gate G2. All sixteen files moved in one commit, and
    the five language documents carry the rows. Whoever moves it next writes
    the next paragraph.

    It stands at 341 since 19.10.2026, and the rise of one is plan 34-03: the
    banner of UMST-02, the sentence the coverage block shows while an app of
    the full text search framework (fulltextsearch, files_fulltextsearch) is
    enabled next to Findling. Its link text is the existing key "Steps in the
    documentation" and moved nothing; the link itself is a literal of the
    template and never a catalogue value. All sixteen files moved in one
    commit, the five language documents carry the row, the German and French
    wording is the one the owner accepted in 34-WORTLAUT.md, the five other
    languages are machine drafts under the same dated reservation as the rest.
    Whoever moves it next writes the next paragraph.

    It stands at 348 since 19.10.2026, and the rise of seven is plan 35-13:
    the wording of the similar documents view of STR-01 that plan 35-07 put
    into the template, the link under every hit and its label with the title,
    the heading "Similar to: %s", the way back to the results, the two empty
    states "No similar documents found" with its explanation and "This file is
    not available", the one sentence for an unknown, a foreign, a deleted and
    an unreadable source file alike. All sixteen files moved in one commit, the
    five language documents carry the rows, the German and French wording is
    the one the owner accepted in 35-WORTLAUT.md, the five other languages are
    machine drafts under the same dated reservation as the rest. Whoever moves
    it next writes the next paragraph.

    It stands at 351 since 20.10.2026, plan 36-06 (D-36-03, D-36-04): the
    verdict class blocked_malicious, a file refused for an attack signature,
    brought its label "File blocked as malicious" and its remedy to the status
    page and the lookup card, and the card reads the signature code of a
    skipped file under its own label "Detail: %s" (answer O3 of the owner),
    while a failed file keeps "Error class: %s". The remedy of archive_limit
    stayed as it was (answer O13) and moved nothing. All sixteen files moved in
    one commit, the five language documents carry the rows, the German and
    French wording is the one the owner accepted in 36-WORTLAUT.md, the five
    other languages are machine drafts under the same dated reservation as the
    rest.

    It stands at 353 since 28.10.2026, plan 39-01 (ANZE-01, ANZE-02): a
    sentence of its own when nothing is deliberately left out (L-36-05), and
    the hint after a change of the exclusion rules that the counters follow
    with the next recount (L-36-06). The sentence about shares counted once
    per user mount changed its key in the same plan (Weg C, D-37-03) and so
    moved nothing. All sixteen files moved together, the five language
    documents carry the rows; the German and French wording is derived from
    the accepted sentences next to it and goes to the owner with the product
    in phase 40, the five other languages are machine drafts under the same
    dated reservation as the rest.

    It stands at 354 since 29.10.2026, plan 40-06 (issue #36, Befund D,
    E-40-06-04): the one sentence for a content gateway that did not answer on
    the last indexing pass. All sixteen files moved together, the five language
    documents carry the row; the German and French wording goes to the owner
    in the round of plan 40-04 (block G), the five other languages are machine
    drafts under the same dated reservation as the rest.

    It stands at 355 since 04.11.2026, Plan 41-01 (post audit F-40N-02,
    E-40-07-05): the remedy of gateway_error says that the nightly comparison
    tries the file again up to three times and a change at once, instead of
    "The next run tries again.", which stays for timeout and ocr_failed. All
    sixteen files moved together, the five language documents carry the row;
    the German and French wording goes to the owner in the round of phase 41,
    the five other languages are machine drafts under the same dated
    reservation as the rest.

    It stands at 361 since 04.11.2026, Plan 41-06 (issue #37): six sentences
    of the backup pause, the two labels of the switch ("Pause indexing",
    "Resume indexing") and one sentence per state that is not running:
    paused, pausing, unknown and a backend before 1.6.2 that does not know the
    pause. All sixteen files moved together, the five language documents carry
    the rows; the German and French wording goes to the owner in the round of
    plan 41-10, the five other languages are machine drafts under the same
    dated reservation as the rest.

    It stands at 365 since 07.11.2026, plan 43-06 (D-43-06 hint, counting,
    not readable and fallback sentences): the one time hint after the switch
    to the per document count, the sentence while the container still
    counts, the files that could not be read or got stuck (D-43-11) and the
    visible fallback to the count of 1.6.2 above the limits (W10). All
    sixteen files moved together, the five language documents carry the
    rows; the German and French wording is the one the owner accepted in
    43-TEXTE.md, the five other languages are machine drafts under the same
    dated reservation as the rest.

    It stands at 366 since 2026-11-08, plan 43-19 (D-43-16, addition of 43-18
    fix 2): the one sentence appended to the remedy of unreadable when the PHP
    extension php-smbclient is missing. The remedy of unreadable itself now
    also names the access rights on the external storage and the retried
    locked or offline file, but it changed its key and so moved nothing. All
    sixteen files moved together, the five language documents carry the rows;
    the German and French wording goes to the owner with block V of 43-TEXTE.md
    in the round of plan 43-12, the five other languages are machine drafts
    under the same dated reservation as the rest.

    It stands at 371 since 2026-11-22, plan 45-04 (EXCL-05, EXCL-06): five
    more, because six keys came and one went. New are the refusal of * or ? in
    the folder field (D-45-08), the marking of a stored folder entry with one,
    and the three sentences of the places a list has left (D-45-07); the
    sentence of no_wildcard changed its key (D-45-09), so the old key left
    every catalogue and every language table. All eighteen files moved
    together, zh_TW included (D-45-12), and the six language documents carry
    the rows.

    It stands at 380 since 2026-11-22, plan 45-05 (EXCL-04): nine more, the
    list of the external storage an admin set up (label, help, the sentence
    for the main switch off, the hint about including again, the empty
    sentence, the sentence without files_external and the id that tells two
    equal rows apart) and the two sentences of its line in the confirmation.
    All eighteen files moved together, zh_TW included (D-45-12), and the six
    language documents carry the rows.

    It stands at 382 since 2026-11-22, plan 45-18 (issue #59, COMP-05): two
    more, the label and the remedy of the new reason failed(policy_blocked), a
    file a rule keeps from every user asked. The remedy of unreadable now names
    the owner first; it changed its key, and the old key left every catalogue
    and every language table (owner decision c1), so it moved nothing. All
    eighteen files moved together, the six language documents carry the rows;
    the German and French wording is the one the owner approved on 2026-11-22
    11:52, the six other languages are drafts under the same dated reservation
    as the rest.

    It stands at 383 since 2026-11-22, plan 45-19 (finding V-45-10-03): one
    more, the example path in the field of "Look up one file", which stood in
    the template as fixed German text with a spelled out umlaut. All eighteen
    files moved together with the wordings the owner approved on 2026-11-22
    (text 6 of plan 45-17), and the six language documents carry the row.

    It stands at 384 since 2026-11-23, plan 45-24 (issue #25, F2): one more,
    the note that a long queue has held the comparison run back for longer
    than its interval, shown from reconcileHeldSince. All eighteen files moved
    together, the six language documents carry the row; the German and French
    wording is text 3 of plan 45-23, approved by the owner on 2026-11-22 18:37,
    the six other languages are drafts under the same dated reservation as the
    rest. Whoever moves it next writes the next paragraph.
    """
    for language, twin in ((L10N_JSON, L10N_DE_DE_JSON), (L10N_JS, L10N_DE_DE_JS)):
        assert twin.is_file(), f"{twin.name} is missing, so everybody on de_DE reads this app in English"
        assert twin.read_text(encoding="utf-8") == language.read_text(encoding="utf-8"), (
            f"{twin.name} and {language.name} have drifted apart"
        )

    # And the key set once more from the reading end, because that is the shape
    # Nextcloud actually loads: the JSON from PHP, the object out of the
    # register call from the browser.
    keys_of = {
        path.name: set(json.loads(path.read_text(encoding="utf-8"))["translations"])
        if path.suffix == ".json"
        else set(
            json.loads(
                path.read_text(encoding="utf-8")[
                    path.read_text(encoding="utf-8").index("{") : path.read_text(encoding="utf-8").rindex("}") + 1
                ]
            )
        )
        for path in (L10N_JSON, L10N_JS, L10N_DE_DE_JSON, L10N_DE_DE_JS)
    }

    assert len(set(map(frozenset, keys_of.values()))) == 1, f"the four catalogues disagree: {sorted(keys_of)}"
    # two keys of plan 25-04 (D-25-13), nine of plan 26-05 (D-26-01, D-26-04),
    # 72 in and one out with plan 27-13 (UI-01, D-27-12), one of quick task
    # 260929-kii (the recount sentence), one of review WR-10 of phase 27 (the
    # placed file with another checksum), two of quick task 260929-s7p (the
    # file id on every line of the error list, issue #14), one of quick task
    # 261003-d3y (the threshold cause hardware_short, D-24-07), six of plan
    # 29-01 (label and remedy of system_file, legacy_format, unsupported_variant),
    # one of plan 29-12 (the error class line of the lookup card; the remedy of
    # out_of_memory changed its key and so moved nothing), one of issue #25
    # (the sentence about shares counted once per user mount), two of plan
    # 31-02 (label and remedy of archive_limit; the three changed sentences of
    # unsupported_variant and mime_not_allowed changed their keys and so moved
    # nothing), four of plan 32-05 (the filter entries of the unified search,
    # D-32-04), 28 of plan 33-07 (patterns, refusals, confirmations and limits
    # of plans 33-05 and 33-06; the ten changed sentences, the seven box
    # sentences among them, changed their keys and so moved nothing), six of
    # plan 33-10 (the unit symbols of a size, the owner's answer to O1), one of
    # plan 34-03 (the banner of UMST-02), seven of plan 35-13 (the similar
    # documents view of STR-01, wording of 35-WORTLAUT.md), three of plan 36-06
    # (label and remedy of blocked_malicious and the detail line of a skipped
    # file, D-36-03, D-36-04); the sentence about shares counted once per user
    # mount changed its key in plan 39-01 and so moved nothing; two of plan
    # 39-01 (the sentence for nought left out, L-36-05, and the hint after a
    # rule change, L-36-06); one of plan 40-06 (the sentence for a content
    # gateway that did not answer, issue #36, E-40-06-04); one of plan 41-01
    # (the remedy of gateway_error, F-40N-02, E-40-07-05); six of plan 41-06
    # (the switch and the four state sentences of the backup pause, issue #37);
    # four of plan 43-06 (the one time hint, the counting sentence, the files
    # not readable and the visible fallback, D-43-06, D-43-11, W10); one of
    # plan 43-19 (the SMB hint behind the remedy of unreadable, D-43-16; the
    # remedy of unreadable changed its key and so moved nothing); five of plan
    # 45-04 (six new sentences of the two lists, D-45-07 and D-45-08, less the
    # old key of no_wildcard, whose sentence changed its key, D-45-09); nine of
    # plan 45-05 (the storage selection and its confirmation line, EXCL-04);
    # two of plan 45-18 (label and remedy of policy_blocked, #59; the remedy of
    # unreadable changed its key and so moved nothing); one of plan 45-19 (the
    # example path of the lookup); one of plan 45-24 (the note of the held
    # comparison run, issue #25, F2); one of plan 45-25, task 1 (the banner of
    # file locking that cannot keep the background jobs apart, I-45-23-03 and
    # I-45-23-04, Text 5); one of plan 45-25, task 2 (the example folder of the
    # rules, I-45-19-01); one of plan 45-21 (the sentence of the failed storage
    # list, R-45-21-13)
    assert len(keys_of["de.json"]) == 387


def test_every_catalogue_carries_the_same_keys() -> None:
    """G1 of plan 11-08: which sentences does every language of this app answer?

    Six files since the French catalogue arrived, three language codes, one key
    set. A key written into one language and forgotten in the others is half a
    surface: the page speaks French in one line and English in the next, and a
    user cannot tell which of the two is the complete one.

    The name carried the number six until plan 20-03, and the number was right
    for as long as it was right. A test name that has to be dragged along at
    every new catalogue is a name that will one day not be dragged along, and
    then it says six over sixteen files. ``L10N_CATALOGUES`` stays the one place
    that grows; the name no longer counts along with it.

    This gate stands next to
    ``test_the_german_catalogue_covers_both_german_language_codes`` and does not
    replace it. The text equality asserted there holds for the two German twins
    and expressly not for French: ``fr`` against ``de`` would be a sameness
    nobody wants, and docs/l10n-french.md says so in point 3 of "Bedingung,
    unter der der franzoesische Katalog kommt". What takes its place for French
    is the placeholder parity of G3.

    It will expressly not hold for the two Portuguese files either, and that is
    worth writing down before they arrive. ``pt_PT`` and ``pt_BR`` are two
    varieties with different everyday words, not one language under two codes the
    way ``de`` and ``de_DE`` are; a text equality check over them would look like
    the German one and would in fact nail one of the two to wordings that are
    wrong on its side of the Atlantic.

    A missing file is a failure that names it. Without that line the gate would
    compare five files, or one, and report a clean tree over a catalogue that is
    not shipped at all.
    """
    missing = [path.name for path in L10N_CATALOGUES if not path.is_file()]
    assert missing == [], f"catalogues are missing: {missing}"

    findings = scan_key_sets({path.name: frozenset(catalogue_of(path)) for path in L10N_CATALOGUES})

    assert findings == []
    # And the comparison can go red. A gate whose body was deleted would report
    # six agreeing catalogues over a tree in which one of them lost a sentence.
    drifted = {"a.json": frozenset({"one", "two"}), "b.js": frozenset({"one"})}
    assert len(scan_key_sets(drifted)) == 1


def test_the_two_portuguese_catalogues_are_two() -> None:
    """pt_PT and pt_BR are two sets of words, and this gate keeps them two.

    The explicit opposite of ``test_the_german_catalogue_covers_both_german_language_codes``.
    There two codes carry one set of words and text equality is the assertion;
    here two codes carry two sets of words and equality under a key of
    ``PORTUGUESE_WORDINGS_THAT_MUST_DIFFER`` is the finding. There is
    deliberately no text equality gate for the pair in either direction, and
    this one does not ask for any other difference either: where the two
    varieties agree, the values agree, and that is correct.

    The .json halves are compared and not the .js ones, because
    ``test_the_two_halves_of_every_language_carry_the_same_values`` holds the two
    halves of one language together, key by key and value by value; a second
    comparison over the .js would be the same question asked twice.
    """
    missing = [path.name for path in (L10N_PT_PT_JSON, L10N_PT_BR_JSON) if not path.is_file()]
    assert missing == [], f"catalogues are missing: {missing}"

    findings = scan_named_difference(
        L10N_PT_PT_JSON.name,
        catalogue_of(L10N_PT_PT_JSON),
        L10N_PT_BR_JSON.name,
        catalogue_of(L10N_PT_BR_JSON),
        PORTUGUESE_WORDINGS_THAT_MUST_DIFFER,
    )

    assert findings == []
    # And the scan can go red. Two staged catalogues that carry the same wording
    # under a key of the list are exactly one finding, which is the shape a copy
    # of pt_PT.json would take eleven times over.
    same: dict[str, str | list[str]] = {"Files": "Ficheiros", "Reason": "Motivo"}
    assert len(scan_named_difference("a.json", same, "b.json", same, {"Files": "ficheiros against arquivos"})) == 1
    # A key of the list that one catalogue lost is a finding and not a silent
    # skip, so the list cannot quietly turn into names that no longer exist.
    assert len(scan_named_difference("a.json", same, "b.json", {}, {"Files": "ficheiros against arquivos"})) == 1


def test_the_two_halves_of_every_language_carry_the_same_values() -> None:
    """The .json and the .js of one language code say the same thing, word for word.

    The key set gate compares keys and nothing else, and the plural rule gate
    counts the forms of the .json only. A value corrected in one half, or a third
    plural form lost in the .js alone, passed both of them: same keys, same
    placeholders in every form that is there, same rule. The server then renders
    one sentence and the browser another, which is the drift every other gate of
    this file is written against. The .js files were cast out of their .json,
    and that was a step of their making and never a check; this gate is the check.

    The pairs are taken from ``L10N_CATALOGUES`` and not from a second list, so a
    language that arrives there is compared here without a line of its own. A
    code whose tuple carries only one of its two files is a finding that names
    it, because a pair of one would be compared against nothing and pass.
    """
    missing = [path.name for path in L10N_CATALOGUES if not path.is_file()]
    assert missing == [], f"catalogues are missing: {missing}"

    halves_of: dict[str, dict[str, Path]] = {}
    for path in L10N_CATALOGUES:
        halves_of.setdefault(language_code_of(path), {})[path.suffix] = path
    unpaired = sorted(code for code, halves in halves_of.items() if set(halves) != {".json", ".js"})
    assert unpaired == [], f"language codes without both a .json and a .js: {unpaired}"
    # The anti vacuity clause: a walk over no pairs would report a clean tree.
    assert {"de", "de_DE", "fr"} <= set(halves_of), f"a shipped language lost its files: {sorted(halves_of)}"

    findings = [
        message
        for code, halves in halves_of.items()
        for message in scan_value_equality(code, catalogue_of(halves[".json"]), catalogue_of(halves[".js"]))
    ]

    assert findings == []
    # And the scan can go red, in all three shapes of a drift: a sentence worded
    # differently in the .js, a plural that lost its third form there, and a key
    # that stands in one half only.
    json_half: dict[str, str | list[str]] = {
        "Reason": "Motivo",
        "_%n day_::_%n days_": ["%n día", "%n días", "%n días"],
        "Files": "Archivos",
    }
    js_half: dict[str, str | list[str]] = {
        "Reason": "Motivos",
        "_%n day_::_%n days_": ["%n día", "%n días"],
    }
    assert len(scan_value_equality("es", json_half, js_half)) == 3
    assert scan_value_equality("es", json_half, dict(json_half)) == []


def test_every_catalogue_value_carries_a_wording_of_its_language() -> None:
    """G2 of plan 11-08, over every catalogue since plan 20-03.

    Empty or identical to the English source string are the two shapes an
    untranslated entry takes, and both of them ship a catalogue that claims a
    completeness it does not have. That is the outcome docs/l10n-french.md was
    written to prevent: 24 of 174 strings produce a half French surface.

    The exceptions are named in ``VALUES_THAT_MAY_EQUAL_THEIR_KEY`` per language
    code, with their reason, and they are a list rather than a count on purpose:
    two since plan 11-08, three more with the file type chips of phase 13, and
    four of their own for German since this plan read the tree instead of
    assuming it.

    A language code without an entry in that table is a failure that names the
    code. It would be cheaper to hand an empty mapping to an unknown language and
    let the scan run, and it would be wrong: an empty mapping is a claim that
    this language has no intended sameness with English, and nobody made that
    claim. The gate asks for the claim before it judges the catalogue.
    """
    missing = [path.name for path in L10N_CATALOGUES if not path.is_file()]
    assert missing == [], f"catalogues are missing: {missing}"

    unargued = sorted(
        {language_code_of(path) for path in L10N_CATALOGUES} - set(VALUES_THAT_MAY_EQUAL_THEIR_KEY),
    )
    assert unargued == [], f"languages without a list of exceptions: {unargued}"

    findings = [
        message
        for path in L10N_CATALOGUES
        for message in scan_completeness(
            path.name,
            catalogue_of(path),
            VALUES_THAT_MAY_EQUAL_THEIR_KEY[language_code_of(path)],
        )
    ]

    assert findings == []
    # The exceptions are exceptions of this tree and not of a former one: every
    # key of every list still exists, so no line of any list covers nothing.
    stale = sorted(
        f"{code}: {key}"
        for code, exceptions in VALUES_THAT_MAY_EQUAL_THEIR_KEY.items()
        for key in exceptions
        if key not in catalogue_of(REPO_ROOT / "php" / "l10n" / f"{code}.json")
    )
    assert stale == [], f"exceptions for keys that no longer exist: {stale}"
    # And the scan can go red, in both of its shapes.
    dirty: dict[str, str | list[str]] = {
        "Reason": "Reason",
        "Files": "",
        "_and %n more_::_and %n more_": ["et %n autre", ""],
    }
    assert len(scan_completeness("sample.json", dirty, {})) == 3
    # And the exceptions are read rather than carried along: the same catalogue
    # with "Reason" argued is one finding fewer. Without this line a scanner that
    # ignored its third argument would look exactly as green as this one.
    assert len(scan_completeness("sample.json", dirty, {"Reason": "argued for this sample"})) == 2
    # And a plural value that is English in every form is a finding, in two and
    # in three forms. This is the shape the rename of plan 20-01 had made
    # invisible: a list never equals the string of its key.
    english: dict[str, str | list[str]] = {
        "_%n day_::_%n days_": ["%n day", "%n days", "%n days"],
        "_%n hour_::_%n hours_": ["%n hour", "%n hours"],
    }
    assert len(scan_completeness("sample.json", english, {})) == 2
    # One form that happens to be English is a translation and no finding, like a
    # singular "%n minute" next to a translated plural; and the named exception
    # is read for a plural key exactly as for a sentence.
    one_form: dict[str, str | list[str]] = {"_%n minute_::_%n minutes_": ["%n minute", "%n minuti"]}
    assert scan_completeness("sample.json", one_form, {}) == []
    assert scan_completeness("sample.json", english, dict.fromkeys(english, "argued for this sample")) == []


def test_no_catalogue_value_loses_or_invents_a_placeholder() -> None:
    """G3 of plan 11-08, over every catalogue since plan 20-03.

    The replacement for the text equality of the German twins, and the one
    invariant a translation can keep word for word. Nextcloud fills these values
    with ``vsprintf``: a value that lost its ``%2$s`` renders a sentence with the
    file name missing, and a value that invented one renders an argument that
    does not exist. Neither produces an error anybody sees.

    The walk over every catalogue is not extra work this gate does on the side,
    it is what the gate is for. A lost ``%2$s`` takes from the sentence the file
    it is talking about, and that is the same damage in every language; running
    the check over French alone was the shape of the plan that introduced it and
    never a statement that the other catalogues cannot lose a placeholder. The
    scanner itself is unchanged since plan 20-01, where it learnt to split a
    composite plural key at its mark, and it was language blind before that.

    Multisets and not sets, so two identical directives are two and not one, and
    over every form of a plural value, because the second form is where a
    dropped ``%n`` hides.
    """
    missing = [path.name for path in L10N_CATALOGUES if not path.is_file()]
    assert missing == [], f"catalogues are missing: {missing}"

    findings = [
        message for path in L10N_CATALOGUES for message in scan_placeholder_parity(path.name, catalogue_of(path))
    ]

    assert findings == []
    # The anti vacuity clause: a catalogue without directives would be judged
    # perfect by a scan that has nothing to compare, and it is asked of every
    # file now that every file is scanned.
    without = [
        path.name for path in L10N_CATALOGUES if not any(PRINTF_DIRECTIVE.search(key) for key in catalogue_of(path))
    ]
    assert without == [], f"catalogues without a single directive to compare: {without}"
    # The split of plan 20-01 reads both ways, and these two lines are what say
    # so. A composite key whose two forms are both right is silent; without the
    # split it would report both of them, because the key carries two %n and
    # each form carries one.
    composite: dict[str, str | list[str]] = {"_%n day_::_%n days_": ["%n jour", "%n jours"]}
    assert scan_placeholder_parity("sample.json", composite) == []
    # And the split swallows nothing: the plural half still demands its %n, so a
    # second form without one is exactly one finding.
    lost: dict[str, str | list[str]] = {"_%n day_::_%n days_": ["%n jour", "jours"]}
    assert len(scan_placeholder_parity("sample.json", lost)) == 1
    # And it can go red in the other half too: a lost numbered placeholder, and a
    # plural whose first form dropped its %n while the second one kept it.
    dirty: dict[str, str | list[str]] = {"%1$s in %2$s": "%1$s dans", "_%n day_::_%n days_": ["jour", "%n jours"]}
    assert len(scan_placeholder_parity("sample.json", dirty)) == 2


def test_no_catalogue_value_can_break_the_page() -> None:
    """The two wordings that take the page down rather than get it wrong.

    Every gate above this one judges whether a sentence says the right thing.
    These two judge whether the page survives it at all, and both findings come
    out of the same PHP method: ``L10NString::__toString`` fills a sentence with
    ``vsprintf`` and joins plural forms with ``|``. A bare percent sign makes the
    first throw a ``ValueError`` and leaves a white page, a pipe character makes
    the second give up and replaces the sentence with an English error message.
    The reasons in full stand in the two scanner docstrings.

    One gate for two scanners because they answer one question, "can a wording
    break this page", and because both run over ``L10N_CATALOGUES`` and take
    every later language along by themselves.

    Four staged lines and not one. The tree is clean for both scanners today, and
    a scan that reports nothing over a clean tree looks exactly like a scan whose
    body was deleted; the percent scanner therefore has to report the Spanish
    wording, stay silent on its doubled form, and name the form number when the
    finding is in a plural form, and the pipe scanner has to report a pipe.
    """
    missing = [path.name for path in L10N_CATALOGUES if not path.is_file()]
    assert missing == [], f"catalogues are missing: {missing}"

    findings = [
        message
        for path in L10N_CATALOGUES
        for scan in (scan_percent_discipline, scan_pipe_character)
        for message in scan(path.name, catalogue_of(path))
    ]

    assert findings == []
    # The wording of pitfall 3, word for word: Spanish and Portuguese put a space
    # between the number and the percent sign, and this is the value that would
    # throw in vsprintf.
    bare: dict[str, str | list[str]] = {"Half of the files": "50 % de los archivos"}
    assert len(scan_percent_discipline("sample.json", bare)) == 1
    # And the doubled form is the fix and not a second finding. Without this line
    # a scanner that simply forbade the percent sign would pass, and it would
    # forbid the one spelling that works.
    doubled: dict[str, str | list[str]] = {"Half of the files": "50 %% de los archivos"}
    assert scan_percent_discipline("sample.json", doubled) == []
    # A pipe in a value, reported once.
    piped: dict[str, str | list[str]] = {"Two things": "a | b"}
    assert len(scan_pipe_character("sample.json", piped)) == 1
    # And a plural whose second form carries the bare percent sign: one finding,
    # and it names the form, because "somewhere in this value" is not something
    # anybody can fix without reading the whole catalogue.
    plural: dict[str, str | list[str]] = {"_%n percent_::_%n percent_": ["%n %%", "%n %"]}
    assert scan_percent_discipline("sample.json", plural) == [
        f"sample.json: '_%n percent_::_%n percent_' form 1 carries a bare percent sign; {PERCENT_HINT}"
    ]


def test_every_catalogue_carries_the_plural_rule_of_its_language() -> None:
    """G4 of plan 11-08, judged per language code since plan 20-02.

    The rule stands twice per language, as ``pluralForm`` in the ``.json`` and as
    the fourth argument of ``OC.L10N.register`` in the ``.js``, and the two have
    to be the same string. Until this plan the gate asked one question for
    French and one for German, with the number of forms nailed into the body as
    a literal 2. Spanish, Italian and both Portuguese carry three forms, so the
    literal had to go, and the two constants had to become a table.

    The loop walks the codes of ``PLURAL_FORM_OF`` that have a file today and
    takes the rest along by itself on the day their files arrive. A code of
    ``PLURAL_FORM_OF`` without a file is deliberately not a finding here: a
    missing catalogue is the business of the key set gate over
    ``L10N_CATALOGUES``, and two gates for one question are one question too
    many.
    """
    german = catalogue_of(L10N_JSON)
    german_plural_keys = sorted(key for key, value in german.items() if isinstance(value, list))
    # Five until plan 45-10; V-45-10-05 gave eight counted sentences a singular, V-45-10-06 two more.
    assert len(german_plural_keys) == 15

    present = [code for code in PLURAL_FORM_OF if (REPO_ROOT / "php" / "l10n" / f"{code}.json").is_file()]
    # The anti vacuity clause of the loop: a rename that took the files away
    # would leave the walk with nothing to do and the gate green over a tree
    # without a single catalogue.
    assert {"de", "de_DE", "fr"} <= set(present), f"a shipped catalogue lost its file: {sorted(present)}"

    findings: list[str] = []
    for code in present:
        path_json = REPO_ROOT / "php" / "l10n" / f"{code}.json"
        path_js = REPO_ROOT / "php" / "l10n" / f"{code}.js"
        script = path_js.read_text(encoding="utf-8")
        declared = JS_PLURAL_FORM.search(script)

        findings.extend(
            scan_plural_rule(path_json.name, code, json.loads(path_json.read_text(encoding="utf-8"))["pluralForm"])
        )
        if declared is None:
            findings.append(f"{path_js.name}: declares no rule as the fourth argument of OC.L10N.register")
        else:
            findings.extend(scan_plural_rule(path_js.name, code, declared.group(1)))

        catalogue = catalogue_of(path_json)
        plural_keys = sorted(key for key, value in catalogue.items() if isinstance(value, list))
        if plural_keys != german_plural_keys:
            drift = sorted(set(plural_keys) ^ set(german_plural_keys))
            findings.append(f"{path_json.name}: its plural keys differ from the German ones in {drift}")
        findings.extend(
            f"{path_json.name}: {key!r} carries {len(catalogue[key])} forms where {code} wants {FORM_COUNT_OF[code]}"
            for key in plural_keys
            if len(catalogue[key]) != FORM_COUNT_OF[code]
        )

    assert findings == []
    # And the scan can go red, in both of its shapes. Spanish handed the German
    # rule is reported twice, once as the copied German rule and once as the rule
    # that is not the Spanish one.
    assert len(scan_plural_rule("sample.json", "es", GERMAN_PLURAL_FORM)) == 2
    # Dutch handed the same string is reported not at all, because for Dutch it
    # is the right rule. This line is the one that keeps the gate usable once
    # nl.json exists; without it the language aware check reads like an oversight
    # and the next reader takes it back out.
    assert scan_plural_rule("sample.json", "nl", GERMAN_PLURAL_FORM) == []


def test_the_rule_table_of_the_documentation_and_the_constant_are_one_string() -> None:
    """The proof and the gate it is checked against have to say the same thing.

    ``docs/l10n-catalogues.md`` carries the rules Findling ships, read out of
    ``core/l10n/`` of both Nextclouds of the version window on 25.09.2026, and
    ``PLURAL_FORM_OF`` carries the same eight strings. Plan 20-02 compared them
    once by hand, eight out of eight, and left the comparison as a number in a
    summary; this gate is what keeps it true.

    The drift this prevents is not cosmetic. Plans 20-04 to 20-08 cast ten
    catalogue files from the table in that document, and the gate above judges
    those files against the constant. A document that drifted from the constant
    would put a wrong ``pluralForm`` into ten files and the gate would report it
    as ten broken catalogues, in a phase in which the document is the thing
    everybody trusts. One of the two has to be able to call the other wrong.
    """
    parsed = rules_declared_in(L10N_DOCUMENTATION.read_text(encoding="utf-8"))

    differing = sorted(parsed.items() ^ PLURAL_FORM_OF.items())
    assert differing == [], f"the document and the constant differ: {differing}"
    # The anti vacuity clause: a document whose block was reformatted would parse
    # to nothing, and nothing equals nothing only if the constant is empty too.
    assert len(parsed) == len(PLURAL_FORM_OF)
    # And the reading can go red: the same block with one character changed in
    # the French line is a different mapping.
    assert rules_declared_in("fr     nplurals=2; plural=(n >= 1);\n") == {"fr": "nplurals=2; plural=(n >= 1);"}


def test_every_reason_of_the_closed_list_has_a_label_and_a_remedy() -> None:
    """DI-04-03 from the reading end: a group without words is a blank cell.

    Four of the codes are decided by the container alone, and until plan 05-11
    they never reached this side, so their rows in the label table were never
    rendered by anything. Now they are, and a code without a row would be shown
    as "Unknown reason (code)" to an admin whose files are perfectly ordinary.
    """
    php = ADMIN_VIEW.read_text(encoding="utf-8")
    labelled = set(re.findall(r"^\t\t'([a-z_]+)' => \[$", php, re.MULTILINE))
    block = re.search(r"const REASONS = \[(.*?)\];", FILE_STATE.read_text(encoding="utf-8"), re.DOTALL)

    assert block is not None, "the closed list of reasons is no longer where this test looks for it"
    reasons = set(re.findall(r"'([a-z_]+)'", block.group(1)))
    assert reasons
    assert reasons - labelled == set()
    for decided_here in ("encrypted", "no_text_layer", "empty_text", "image_not_ocrable"):
        assert decided_here in labelled


def test_all_three_files_carry_the_same_sentence_about_a_stall() -> None:
    """DI-05-22 from the reading end: the page has to say what it measures.

    The sentence appears three times, once in the template for the first render,
    once in the script for every poll after it, and once in the German
    catalogue. Two of them agreeing and the third one left behind is a page that
    changes its accusation three seconds after it opened, or one that is German
    on the server and English in the browser.

    The three in the name counts those three places and not the catalogues of
    this app, which is why the self check of plan 20-03 left it standing: a new
    language adds a file to ``L10N_CATALOGUES`` and nothing here, because the
    key set gate over that tuple is what carries the sentence into it.
    """
    catalogue = json.loads(L10N_JSON.read_text(encoding="utf-8"))["translations"]

    assert STALLED_SENTENCE in TEMPLATE.read_text(encoding="utf-8")
    assert STALLED_SENTENCE in SCRIPT.read_text(encoding="utf-8")
    assert STALLED_SENTENCE in catalogue
    assert STALLED_SENTENCE_BEFORE not in catalogue


def test_the_stall_verdict_asks_both_halves_and_reads_the_counter_before_it_writes_it() -> None:
    """The mechanism behind the sentence above, held where it is decided.

    Two properties, and the second one is the trap. The age the page reports has
    to be the age of the LATER of the two movements, otherwise the container
    half is measured and then ignored. And the remembered indexed count has to
    be read BEFORE rememberIndexedCount writes the new one over it: the growth
    between two polls is the whole evidence, and the write destroys it. Both are
    the kind of line a later refactoring moves without noticing, and neither
    produces an error when it goes wrong. It reports a stall for eight hours
    instead, next to a coverage figure that is climbing (plan 05-14).
    """
    php = ADMIN_VIEW.read_text(encoding="utf-8")
    overview = php[php.index("public function overview(") : php.index("public function rules(")]

    assert "backendProgressAt(" in overview
    assert re.search(r"\$movedAt = max\(\s*\$lastJobRun,", overview) is not None
    assert re.search(r"\$stalledFor = \$movedAt === 0 \? 0 : max\(0, \$now - \$movedAt\)", overview) is not None
    assert overview.index("lastIndexedCount()") < overview.index("rememberIndexedCount(")


# The six language documents whose tables the catalogues were cast from, each
# with the catalogues of its value columns in column order. The DE column is
# always de.json. Review WR-05/WR-11 of phase 27: nothing tied these tables to
# the catalogues, so 72 keys of phase 27 and 10 older ones went a whole phase
# without a row while every catalogue gate stayed green, and the owner could no
# longer read the wording of a language in one pass.
LANGUAGE_TABLES = (
    (REPO_ROOT / "docs" / "l10n-french.md", (L10N_FR_JSON,)),
    (REPO_ROOT / "docs" / "l10n-spanish.md", (L10N_ES_JSON,)),
    (REPO_ROOT / "docs" / "l10n-italian.md", (L10N_IT_JSON,)),
    (REPO_ROOT / "docs" / "l10n-dutch.md", (L10N_NL_JSON,)),
    (REPO_ROOT / "docs" / "l10n-portuguese.md", (L10N_PT_PT_JSON, L10N_PT_BR_JSON)),
    (REPO_ROOT / "docs" / "l10n-chinese.md", (L10N_ZH_TW_JSON,)),
)

# The one key a table may leave out: the name of the app, which every document
# names under its exceptions for gate G2 instead of giving it a row.
LANGUAGE_TABLE_EXCEPTIONS = frozenset({"Findling"})

TABLE_ROW = re.compile(r"^\| `(?P<key>.*?)` \| (?P<values>.*) \|$")


def language_table(document: Path) -> dict[str, list[str]]:
    """The rows of the table under "| Schluessel |": key to the value cells."""
    rows: dict[str, list[str]] = {}
    inside = False
    for line in document.read_text(encoding="utf-8").splitlines():
        if line.startswith("| Schluessel |"):
            inside = True
            continue
        if not inside or line.startswith("|---"):
            continue
        if not line.startswith("|"):
            break
        row = TABLE_ROW.match(line)
        assert row is not None, (document.name, line)
        assert row["key"] not in rows, (document.name, row["key"])
        rows[row["key"]] = row["values"].split(" | ")
    return rows


def test_every_language_table_carries_every_key_with_the_catalogue_wording() -> None:
    """Each table has one row per key of de.json, and its cells are the catalogues.

    The key set is held both ways: no key without a row (the gap of phase 27)
    and no row for a key the catalogues no longer carry. The cells are held too,
    plural forms joined with " / " the way the tables write them, because a table
    that differs from the shipped catalogue is a table the owner reads and
    approves while the page says something else.
    """
    german = catalogue_of(L10N_JSON)
    for document, catalogues in LANGUAGE_TABLES:
        rows = language_table(document)
        assert rows != {}, document.name
        missing = [key for key in german if key not in rows and key not in LANGUAGE_TABLE_EXCEPTIONS]
        stale = [key for key in rows if key not in german]
        assert missing == [], (document.name, len(missing), missing[:5])
        assert stale == [], (document.name, stale)
        targets = [catalogue_of(path) for path in catalogues]
        for key, cells in rows.items():
            expected = [" / ".join(forms_of(german[key]))] + [" / ".join(forms_of(t[key])) for t in targets]
            assert cells == expected, (document.name, key)


@pytest.mark.parametrize("document", [document for document, _ in LANGUAGE_TABLES], ids=lambda path: path.name)
def test_every_language_table_names_the_reason_sentences_of_plan_31_02(document: Path) -> None:
    rows = language_table(document)

    for sentence_id, (sentence, former) in REASON_SENTENCES_31_02.items():
        assert sentence in rows, (document.name, sentence_id)
        if former is not None:
            assert former not in rows, (document.name, sentence_id)


def test_the_excluded_tile_names_the_rule_it_counts() -> None:
    """Review WR-03 of phase 27: the tile counts files excluded by a folder rule only.

    Next to "Deliberately left out", which also counts the files that are too
    large or of a type Findling does not read, a bare "Excluded" read as a
    contradiction ("Bewusst ausgelassen: 1" next to "Ausgeschlossen: 0"). The
    owner chose the rename of the tile on 29.09.2026; the chips of the error
    list and of the lookup keep "Excluded", because there the reason code
    excluded already stands for the rule. The key existed already, as the name
    of the reason group excluded in the error list (AdminViewService), with the
    very wording the owner chose in all eight languages, so no catalogue moved.
    """
    template = TEMPLATE.read_text(encoding="utf-8")
    assert "'id' => 'findling-tile-excluded', 'label' => $l->t('Excluded by a rule')" in template
    assert catalogue_of(L10N_JSON)["Excluded by a rule"] == "Durch Regel ausgeschlossen"


def test_the_refused_by_type_term_counts_only_files_that_are_still_there() -> None:
    """Review WR-02 of phase 27: both terms of the denominator from the same moment.

    filesSeen, overCap and excluded are measured again by every recount and
    shrink with a delete; the refused-by-type rows of findling_file_state are
    never deleted with their file. countByReason therefore joins the file cache
    and leaves out the two trash paths the crawl never walks. Checked live on
    the harness as well (27-REVIEW-FIX.md): a row of a file gone from the file
    cache and one of a file in the trash bin counted 3 before and 1 after.
    """
    php = FILE_STATE.read_text(encoding="utf-8")
    method = php[php.index("public function countByReason(") : php.index("private function reject(")]
    assert "->innerJoin('s', 'filecache', 'fc', $qb->expr()->eq('fc.fileid', 's.file_id'))" in method
    assert "'files_trashbin/%'" in method
    assert "'__groupfolders/trash/%'" in method


def test_a_success_report_takes_back_skips_except_the_ocr_memo() -> None:
    """Review WR-04 of phase 27 (issue #14): revokeFailures takes back skips as well.

    A file skipped as unreadable or too large that is indexed later kept its
    row, stayed in the Skipped tile and the error list and got a remedy that
    contradicted a findable file. The delete now covers failed and every
    skipped reason but no_text_layer, the memo of the OCR handover. Checked live
    on the harness as well (27-REVIEW-FIX.md): failed(corrupt),
    skipped(too_large), skipped(unreadable) and skipped(no_text_layer) revoked 1
    before and 3 after, with skipped(no_text_layer) left.
    """
    php = FILE_STATE.read_text(encoding="utf-8")
    method = php[php.index("public function revokeFailures(") : php.index("public function counts(")]
    assert "$qb->expr()->eq('state', $qb->createNamedParameter('failed', IQueryBuilder::PARAM_STR))" in method
    assert "$qb->expr()->eq('state', $qb->createNamedParameter('skipped', IQueryBuilder::PARAM_STR))" in method
    assert "$qb->expr()->neq('reason', $qb->createNamedParameter('no_text_layer', IQueryBuilder::PARAM_STR))" in method


PLACED_MISMATCH = "The model file placed on the volume does not match its checksum. Replace or remove it."


def test_a_placed_file_with_another_checksum_is_not_called_deleted() -> None:
    """Review WR-10 of phase 27: digest_mismatch has two sentences, chosen by fp32Deleted.

    A file the admin placed with the wrong digest stays on the volume (D-27-17),
    and the one sentence of the cause said it was deleted. Both halves now pick
    the placed sentence unless the record says the file was deleted.
    """
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")
    assert (
        "$checkCauseText = $checkCause === 'digest_mismatch' && ($check['fp32Deleted'] ?? false) !== true" in template
    )
    assert f"$l->t('{PLACED_MISMATCH}')" in template
    assert "<?php p($checkCauseText); ?>" in template
    assert "cause === 'digest_mismatch' && result.fp32Deleted !== true" in script
    assert f"t('findling', '{PLACED_MISMATCH}')" in script
    assert str(catalogue_of(L10N_JSON)[PLACED_MISMATCH]).startswith("Die auf dem Volume abgelegte Modelldatei")


# Plan 33-05: the second list of the rules block, "Excluded patterns", and one
# sentence per code a refused save can carry, next to the list it belongs to.
# The codes are read out of ExclusionService.php and not copied here, so a code
# the server learns tomorrow is a red line here until the page can say it.
EXCLUSION_SERVICE = REPO_ROOT / "php" / "lib" / "Service" / "ExclusionService.php"
RULES_BLOCK_START = '<div id="findling-rules" class="section">'
RULES_BLOCK_END = '<template id="findling-rules-row">'
FOLDER_HELP = (
    "Prefix match on the path as the lists on this page show it, without wildcards. "
    'For wildcards use "Excluded patterns". Example: Backups'
)
FOLDER_HELP_BEFORE = (
    "Prefix match on the path as the lists on this page show it, no wildcards and no patterns. Example: Backups"
)
PATTERN_HELP = (
    "Matched against the path as the lists on this page show it. * stands for any number of characters, "
    "also across folders. ? stands for exactly one character within a name. Upper and lower case count. "
    "Examples: %1$s and %2$s"
)
EXCLUDED_REMEDY = 'Remove the matching entry under "Excluded folders" or "Excluded patterns".'
# The two codes whose sentence names the bound of its list, and the only
# placeholder any sentence of the two maps may carry.
BOUNDED_CODES = frozenset({"too_long", "too_many"})


def exclusion_error_codes(source: str) -> dict[str, str]:
    """Every ``ERROR_*`` constant of ExclusionService.php, name to code."""
    return dict(re.findall(r"public const (ERROR_[A-Z_]+) = '([a-z_]+)';", source))


def prefix_validation_codes(source: str) -> set[str]:
    """The codes the prefix validation can answer with, read off its body.

    The folder list keeps the validation of 1.4.2, so it never earns the six
    codes only a pattern can; reading the body rather than listing five codes
    here is what keeps this gate honest the day that changes.
    """
    body = re.search(r"public function validate\(array \$prefixes\): array \{(.*?)\n\t\}\n", source, re.DOTALL)
    assert body is not None, "ExclusionService::validate is no longer where this test looks for it"
    names = set(re.findall(r"self::(ERROR_[A-Z_]+)", body.group(1)))
    codes = exclusion_error_codes(source)
    assert names <= set(codes)
    return {codes[name] for name in names}


def method_body(source: str, name: str) -> str:
    """The body of one ``function name(...): array`` of ExclusionService.php."""
    body = re.search(rf"(?:public|private) function {name}\([^)]*\): array \{{(.*?)\n\t\}}\n", source, re.DOTALL)
    assert body is not None, f"ExclusionService::{name} is no longer where this test looks for it"
    return body.group(1)


def pattern_validation_codes(source: str) -> set[str]:
    """The codes the pattern validation can answer with, read off its two bodies.

    validatePatterns() judges the list and normalisePattern() the shape of one
    entry; together they are every code a refused pattern can earn. Until plan
    45-04 this map had to cover every ``ERROR_*`` constant of the service, which
    stopped being true the day the folder list earned a code of its own
    (``wildcard``, D-45-08) that no pattern can ever get.
    """
    names = set(re.findall(r"self::(ERROR_[A-Z_]+)", method_body(source, "validatePatterns")))
    names |= set(re.findall(r"self::(ERROR_[A-Z_]+)", method_body(source, "normalisePattern")))
    codes = exclusion_error_codes(source)
    assert names <= set(codes)
    return {codes[name] for name in names}


def scan_rule_error_map(
    name: str,
    in_template: Mapping[str, str],
    in_script: Mapping[str, str],
    codes: set[str],
) -> list[str]:
    """Findings of one map of refusal sentences, held against the codes of its list."""
    findings: list[str] = []
    if dict(in_template) != dict(in_script):
        findings.append(f"{name}: the template and the script word the codes differently")
    findings.extend(f"{name}: has no sentence for the code {code}" for code in sorted(codes - set(in_script)))
    findings.extend(f"{name}: has a sentence for the unknown code {code}" for code in sorted(set(in_script) - codes))
    for code, sentence in sorted(in_script.items()):
        expected = ["%s"] if code in BOUNDED_CODES else []
        if PRINTF_DIRECTIVE.findall(sentence) != expected:
            findings.append(f"{name}: the sentence of {code} carries a placeholder other than the bound")
    return findings


def rule_error_maps() -> dict[str, tuple[dict[str, str], dict[str, str], set[str]]]:
    """Both maps of both halves, with the codes each one has to cover."""
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")
    service = EXCLUSION_SERVICE.read_text(encoding="utf-8")
    return {
        "folderErrorSentences": (
            template_map(template, "folderErrorSentences"),
            script_map(script, "folderErrorSentences"),
            prefix_validation_codes(service),
        ),
        "patternErrorSentences": (
            template_map(template, "patternErrorSentences"),
            script_map(script, "patternErrorSentences"),
            pattern_validation_codes(service),
        ),
    }


def test_the_rules_block_carries_the_pattern_list_under_the_folder_list() -> None:
    """EXCL-01: the second list in the shape of the first, words of 33-WORTLAUT.md (A)."""
    template = TEMPLATE.read_text(encoding="utf-8")
    block = cut_between(template, RULES_BLOCK_START, RULES_BLOCK_END)

    for element in (
        "findling-rules-patterns-label",
        "findling-rules-patterns-help",
        "findling-rules-patterns-empty",
        "findling-rules-patterns-list",
        "findling-rules-patterns-new",
        "findling-rules-patterns-add",
        "findling-rules-patterns-new-error",
    ):
        assert block.count(f'id="{element}"') == 1, element
    for sentence in ("Excluded patterns", "No pattern is set.", "Add pattern"):
        assert f"$l->t('{sentence}')" in block, sentence
    assert "$l->t('Remove pattern %s', [$pattern])" in block
    assert f"$l->t('{PATTERN_HELP}', array_keys($exampleMarkers))" in template
    assert "$exampleMarkers = [\"\\u{E001}\" => '*.photoslibrary', \"\\u{E002}\" => '*/node_modules/*'];" in template
    assert "?><code><?php p($exampleMarkers[$helpPart]); ?></code><?php" in block
    assert 'maxlength="<?php p((string)$maxPatternLength); ?>"' in block

    assert f"$l->t('{FOLDER_HELP}')" in block
    assert FOLDER_HELP_BEFORE not in template
    assert (
        block.index('id="findling-rules-list"')
        < block.index('id="findling-rules-patterns-list"')
        < block.index('id="findling-rules-cap"')
    )


def scan_slots_and_row_warning(block: str) -> list[str]:
    """Findings of the slot lines and the row marking of plan 45-04 in one block.

    ``block`` is the rules block of the template from its own div to the end of
    the file, so the row template is part of it.
    """
    findings: list[str] = []
    for slots, add, error in (
        ("findling-rules-slots", 'id="findling-rules-add"', 'id="findling-rules-new-error"'),
        ("findling-rules-patterns-slots", 'id="findling-rules-patterns-add"', 'id="findling-rules-patterns-new-error"'),
    ):
        marker = f'id="{slots}"'
        if block.count(marker) != 1:
            findings.append(f"{slots}: not exactly once")
            continue
        at = block.index(marker)
        if not block.index(add) < at < block.index(error):
            findings.append(f"{slots}: not between the add button and the field error")
        opening = block[block.rindex("<p ", 0, at) : block.index(">", at)]
        if "findling-rules__slots" not in opening or "aria-live" in opening:
            findings.append(f"{slots}: not a quiet line of class findling-rules__slots")
    warnings = [match.start() for match in re.finditer(r'class="findling-rules__row-warning"', block)]
    if len(warnings) != 2:
        findings.append(f"row warning: {len(warnings)} elements, expected the stored row and the row template")
    for start in warnings:
        element = block[start : block.index("</p>", start)]
        if "findling-rules__prefix" in element:
            findings.append("row warning: carries the class the script reads entries from")
        if "<?php p($wildcardRowWarning); ?>" not in element or "<?php p($alertIcon); ?>" not in element:
            findings.append("row warning: lacks its sentence or its icon")
    if "<?php if (str_contains($prefix, '*') || str_contains($prefix, '?')) { ?>" not in block:
        findings.append("row warning: the stored row is not marked by its own value")
    if (
        '<span class="hidden-visually" id="findling-rules-announce" role="status" aria-live="polite"></span>'
        not in block
    ):
        findings.append("announce: the status span of the slot lines is missing")
    return findings


# I-45-10-04 (plan 46-01): the help sentence of the folder list closes on an
# example, and the field right under it shows its own example as placeholder.
# Since plan 45-25 the placeholder comes out of the catalogue ("Backups" ->
# "Sicherungen"), while the help sentence kept the English word, so the page
# named two different examples for one field. The sentence now ends on the
# value its own catalogue gives "Backups"; the msgid stays as it is.
FOLDER_EXAMPLE = "Backups"


def folder_help_example_findings(catalogue: Mapping[str, str | list[str]]) -> list[str]:
    """What keeps the help sentence of one catalogue from naming its placeholder."""
    help_value = catalogue.get(FOLDER_HELP)
    example = catalogue.get(FOLDER_EXAMPLE)
    if not isinstance(help_value, str) or not isinstance(example, str):
        return ["the help sentence or the folder example is missing or not a string"]
    if not help_value.endswith(example):
        return [f"the help sentence ends on {help_value[-24:]!r}, the placeholder reads {example!r}"]
    return []


def test_the_folder_help_names_the_example_of_its_own_placeholder() -> None:
    """EXCL-07: in every catalogue file the help sentence ends on the placeholder of its field."""
    findings = [
        f"{path.name}: {finding}"
        for path in L10N_CATALOGUES
        for finding in folder_help_example_findings(catalogue_of(path))
    ]
    assert findings == []


def test_the_folder_help_gate_sees_the_old_english_example() -> None:
    """Positive control: the help sentence of 1.7.0 next to a translated placeholder is a finding."""
    old = {
        FOLDER_HELP: "Präfix-Vergleich auf dem Pfad ... Beispiel: Backups",
        FOLDER_EXAMPLE: "Sicherungen",
    }
    assert len(folder_help_example_findings(old)) == 1
    assert len(folder_help_example_findings({FOLDER_EXAMPLE: "Sicherungen"})) == 1
    clean = {FOLDER_HELP: "... Beispiel: Sicherungen", FOLDER_EXAMPLE: "Sicherungen"}
    assert folder_help_example_findings(clean) == []


# Owner decision at the joint acceptance of 46-07: the refusal of a wildcard in
# the folder field names its pattern example ("Backup*") in English in every
# language. The example of a catalogue now stems from the placeholder of the
# same catalogue: the part before the * is the start of the value of "Backups"
# ("Sicherung*" next to "Sicherungen", "Sauvegarde*" next to "Sauvegardes").
# The msgid stays as it is. The stem ends at a space or at a corner bracket:
# Chinese writes no spaces between words and sets the example in 「」.
_PATTERN_EXAMPLE = re.compile(r"([^\s「」]+)\*")


def wildcard_example_findings(catalogue: Mapping[str, str | list[str]]) -> list[str]:
    """What keeps the wildcard refusal of one catalogue from naming its own example."""
    sentence = catalogue.get(WILDCARD_SENTENCE)
    example = catalogue.get(FOLDER_EXAMPLE)
    if not isinstance(sentence, str) or not isinstance(example, str):
        return ["the wildcard refusal or the folder example is missing or not a string"]
    stems = [stem for stem in _PATTERN_EXAMPLE.findall(sentence) if stem not in ("*", "?")]
    if len(stems) != 1:
        return [f"the wildcard refusal names {len(stems)} pattern examples, expected one"]
    if not example.startswith(stems[0]):
        return [f"the pattern example {stems[0]}* does not start the placeholder {example!r}"]
    return []


def test_the_wildcard_refusal_names_the_example_of_its_own_placeholder() -> None:
    """Every catalogue file names a pattern example that stems from its own folder example."""
    findings = [
        f"{path.name}: {finding}"
        for path in L10N_CATALOGUES
        for finding in wildcard_example_findings(catalogue_of(path))
    ]
    assert findings == []


def test_the_wildcard_example_gate_sees_the_english_example() -> None:
    """Positive control: "Backup*" next to "Sicherungen" is a finding, "Sicherung*" is not."""
    english = {
        WILDCARD_SENTENCE: "Ordner ohne * oder ?. Für Muster wie Backup* das Feld nutzen.",
        FOLDER_EXAMPLE: "Sicherungen",
    }
    assert len(wildcard_example_findings(english)) == 1
    german = {
        WILDCARD_SENTENCE: "Ordner ohne * oder ?. Für Muster wie Sicherung* das Feld nutzen.",
        FOLDER_EXAMPLE: "Sicherungen",
    }
    assert wildcard_example_findings(german) == []
    # Chinese has no spaces between words, so the example stands in corner
    # brackets; the stem ends at the bracket, not at the start of the sentence.
    chinese = {
        WILDCARD_SENTENCE: "資料夾不支援 * 或 ?。像「備份*」這樣的樣式\uff0c請使用「排除的樣式」。",
        FOLDER_EXAMPLE: "備份",
    }
    assert wildcard_example_findings(chinese) == []
    wrong = {**chinese, WILDCARD_SENTENCE: chinese[WILDCARD_SENTENCE].replace("備份*", "Backup*")}
    assert len(wildcard_example_findings(wrong)) == 1


# Owner decision "Entscheid Name-Beispiel 46-07": the message for a pattern
# without * or ? ends on a pattern example, "Name*", which stood in English in
# every language. It has no placeholder to stem from, so the word of each
# language is written down here, as the owner accepted it.
NAME_EXAMPLE_OF = {
    "de": "Name",
    "de_DE": "Name",
    "es": "Nombre",
    "fr": "Nom",
    "it": "Nome",
    "nl": "Naam",
    "pt_BR": "Nome",
    "pt_PT": "Nome",
    "zh_TW": "名稱",
}


def name_example_findings(language: str, catalogue: Mapping[str, str | list[str]]) -> list[str]:
    """What keeps the message for a pattern without * or ? from naming the example of its language."""
    sentence = catalogue.get(NO_WILDCARD_SENTENCE)
    if not isinstance(sentence, str):
        return ["the message for a pattern without * or ? is missing or not a string"]
    stems = [stem for stem in _PATTERN_EXAMPLE.findall(sentence) if stem not in ("*", "?")]
    expected = NAME_EXAMPLE_OF.get(language)
    if expected is None:
        return [f"no example is set down for the language {language!r}"]
    if stems != [expected]:
        return [f"the message names {stems!r} as pattern example, expected [{expected!r}]"]
    return []


def test_the_pattern_message_names_the_example_of_its_language() -> None:
    """Every catalogue file names the accepted example of its language before the *."""
    findings = [
        f"{path.name}: {finding}"
        for path in L10N_CATALOGUES
        for finding in name_example_findings(path.stem, catalogue_of(path))
    ]
    assert findings == []


def test_the_name_example_gate_sees_the_english_example() -> None:
    """Positive control: "Name*" in French is a finding, "Nom*" is not, and a language without an entry is one."""
    french = {NO_WILDCARD_SENTENCE: "... ou utiliser un motif comme Name*."}
    assert len(name_example_findings("fr", french)) == 1
    assert name_example_findings("fr", {NO_WILDCARD_SENTENCE: "... ou utiliser un motif comme Nom*."}) == []
    assert len(name_example_findings("xx", {NO_WILDCARD_SENTENCE: "... Name*."})) == 1
    chinese = "此項目沒有 * 或 ?。整個資料夾請加到「排除的資料夾」\uff0c或使用像「名稱*」這樣的樣式。"
    assert name_example_findings("zh_TW", {NO_WILDCARD_SENTENCE: chinese}) == []
    wrong = {NO_WILDCARD_SENTENCE: chinese.replace("名稱*", "Name*")}
    assert len(name_example_findings("zh_TW", wrong)) == 1


def test_the_slots_lines_and_the_row_warning_stand_where_the_ui_spec_puts_them() -> None:
    """EXCL-05, EXCL-06: two slot lines, one marking per stored row and in the row template."""
    template = TEMPLATE.read_text(encoding="utf-8")
    block = template[template.index(RULES_BLOCK_START) :]

    assert scan_slots_and_row_warning(block) == []
    assert f"$wildcardRowWarning = $l->t('{WILDCARD_ROW_WARNING}');" in template
    for sentence in SLOTS_SENTENCES:
        assert f"$l->t('{sentence}'" in template, sentence
        assert f"t('findling', '{sentence}')" in SCRIPT.read_text(encoding="utf-8"), sentence

    # Fail samples (B8), each built by hand from the clean block: the folder line
    # under its error element, the marking with the class of an entry, and a
    # page without the status span are one finding each.
    folder_line = block[block.index('<p class="settings-hint findling-rules__slots') :]
    folder_line = folder_line[: folder_line.index("</p>") + len("</p>")]
    moved = block.replace(folder_line, "", 1).replace(
        '<p class="findling-rules__error" id="findling-rules-new-error" hidden></p>',
        '<p class="findling-rules__error" id="findling-rules-new-error" hidden></p>' + folder_line,
        1,
    )
    assert scan_slots_and_row_warning(moved) == ["findling-rules-slots: not between the add button and the field error"]
    wrong_class = block.replace(
        '<p class="findling-rules__row-warning" hidden>',
        '<p class="findling-rules__row-warning" hidden data-x="findling-rules__prefix">',
        1,
    )
    assert scan_slots_and_row_warning(wrong_class) == ["row warning: carries the class the script reads entries from"]
    silent = block.replace('id="findling-rules-announce"', 'id="findling-rules-quiet"', 1)
    assert scan_slots_and_row_warning(silent) == ["announce: the status span of the slot lines is missing"]


def test_the_folder_field_refuses_a_wildcard_and_keeps_what_was_typed() -> None:
    """D-45-08: the local check names ``wildcard``, the field keeps its value and is marked invalid."""
    script = SCRIPT.read_text(encoding="utf-8")
    body = cut_between(script, "  function setupExclusionList () {", "  /** Remove the row a remove button sits in")

    order = ["code = 'empty'", "code = 'wildcard'", "code = 'duplicate'", "code = 'too_long'", "code = 'too_many'"]
    assert [body.index(step) for step in order] == sorted(body.index(step) for step in order)
    refusal = body[body.index("if (code !== '') {") : body.index("clearFieldError(FOLDER_ERROR)")]
    assert "field.value = ''" not in refusal
    assert "refusalSentence(code, folderErrorSentences(), FOLDER_FIELD)" in refusal
    assert "field.setAttribute('aria-invalid', 'true')" in script
    assert "field.removeAttribute('aria-invalid')" in script
    # The slot lines follow every place the empty sentences follow.
    assert "    refreshSlots()\n  }" in script


# I-45-10-06 (plan 46-02): Enter in the field of either rule list adds the entry
# the way the button does. One helper hangs the key on a field; it leaves an
# Enter alone while an input method composes (Zhuyin for zh_TW sends Enter to
# confirm a word, with isComposing set or keyCode 229), and an Enter with a
# modifier, and it calls the very function the click of the button calls, so
# there is one check and one set of messages for both ways.
ENTER_HELPER_START = "  function addOnEnter (field, addEntry) {"
ENTER_HELPER_PARTS = (
    "field.addEventListener('keydown', function (event) {",
    "event.key !== 'Enter'",
    "event.isComposing",
    "event.keyCode === 229",
    "event.shiftKey",
    "event.ctrlKey",
    "event.altKey",
    "event.metaKey",
    "event.preventDefault()",
    "addEntry()",
)
# Per list: where its setup starts and ends, and the two calls that tie the
# button and the key to the same function.
ENTER_LISTS = (
    (
        "  function setupExclusionList () {",
        "  /** Remove the row a remove button sits in",
        ("add.addEventListener('click', addFolderEntry)", "addOnEnter(field, addFolderEntry)"),
    ),
    (
        "  function setupPatternList () {",
        "   * The effect line, shown while something is unsaved.",
        ("add.addEventListener('click', addPatternEntry)", "addOnEnter(field, addPatternEntry)"),
    ),
)


def enter_findings(script: str) -> list[str]:
    """What keeps Enter in either rule field from taking the way of its button."""
    findings: list[str] = []
    if script.count(ENTER_HELPER_START) != 1:
        findings.append("the helper addOnEnter is missing or defined twice")
    else:
        helper = script[script.index(ENTER_HELPER_START) :]
        helper = helper[: helper.index("\n  }\n")]
        findings.extend(f"addOnEnter lacks {part}" for part in ENTER_HELPER_PARTS if part not in helper)
    for start, end, calls in ENTER_LISTS:
        if script.count(start) != 1 or script.count(end) != 1:
            findings.append(f"{start.strip()}: the setup cannot be found")
            continue
        body = script[script.index(start) : script.index(end)]
        findings.extend(f"{start.strip()}: lacks {call}" for call in calls if call not in body)
    return findings


def test_enter_in_either_rule_field_takes_the_way_of_its_button() -> None:
    """EXCL-08: one keydown helper with Enter, input method and modifier guard, same function as the button."""
    assert enter_findings(SCRIPT.read_text(encoding="utf-8")) == []


def test_the_enter_gate_sees_a_missing_guard() -> None:
    """Positive control: a helper without the input method guard and a list without the key are findings."""
    script = SCRIPT.read_text(encoding="utf-8")
    # The script of 1.7.0 had no key at all: the helper is missing and neither
    # list ties its field to the function of its button.
    assert len(enter_findings(script.replace(ENTER_HELPER_START, "  function gone () {"))) >= 1
    if enter_findings(script):
        pytest.skip("the gate above is red already")
    no_guard = script.replace("event.isComposing", "event.repeat", 1)
    assert enter_findings(no_guard) == ["addOnEnter lacks event.isComposing"]
    folder_only = script.replace("addOnEnter(field, addPatternEntry)", "", 1)
    assert enter_findings(folder_only) == ["function setupPatternList () {: lacks addOnEnter(field, addPatternEntry)"]
    no_prevent = script.replace("event.preventDefault()\n      addEntry()", "addEntry()", 1)
    assert enter_findings(no_prevent) == ["addOnEnter lacks event.preventDefault()"]


def test_both_halves_name_every_refusal_code_of_both_lists_alike() -> None:
    """Success criterion 3: every code of either list is a sentence on the page."""
    findings = [
        finding
        for name, (in_template, in_script, codes) in rule_error_maps().items()
        for finding in scan_rule_error_map(name, in_template, in_script, codes)
    ]
    assert findings == []

    maps = rule_error_maps()
    assert len(maps["patternErrorSentences"][2]) == 11
    assert "wildcard" not in maps["patternErrorSentences"][2]
    assert maps["folderErrorSentences"][2] == {"empty", "too_long", "too_many", "duplicate", "traversal", "wildcard"}
    # Every constant of the service is a code of at least one list, so the
    # narrowing of plan 45-04 leaves no code without a sentence anywhere.
    service = EXCLUSION_SERVICE.read_text(encoding="utf-8")
    assert (
        set(exclusion_error_codes(service).values())
        == maps["patternErrorSentences"][2] | maps["folderErrorSentences"][2]
    )
    assert len(exclusion_error_codes(service)) == 12


def test_the_code_readers_see_a_code_the_server_learns() -> None:
    """B8: the two readers of the service go red on a code a list learns tomorrow.

    The samples are built by hand and not out of the service, so this test does
    not share the regular expressions it checks with the code it checks.
    """
    sample = (
        "\tpublic const ERROR_EMPTY = 'empty';\n"
        "\tpublic const ERROR_WILDCARD = 'wildcard';\n"
        "\tpublic const ERROR_NEW_ONE = 'new_one';\n"
        "\tpublic function validate(array $prefixes): array {\n"
        "\t\t$errors[] = self::ERROR_EMPTY;\n"
        "\t\t$errors[] = self::ERROR_WILDCARD;\n"
        "\t}\n"
        "\tpublic function validatePatterns(array $patterns): array {\n"
        "\t\t$errors[] = self::ERROR_EMPTY;\n"
        "\t}\n"
        "\tprivate function normalisePattern(string $pattern): array {\n"
        "\t\treturn [null, self::ERROR_NEW_ONE];\n"
        "\t}\n"
    )
    assert prefix_validation_codes(sample) == {"empty", "wildcard"}
    assert pattern_validation_codes(sample) == {"empty", "new_one"}

    # The pattern map of the page today, held against the sample: the new code
    # is one finding, and the folder code is not asked of the pattern list.
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")
    findings = scan_rule_error_map(
        "patternErrorSentences",
        template_map(template, "patternErrorSentences"),
        script_map(script, "patternErrorSentences"),
        pattern_validation_codes(sample) | {"too_many"},
    )
    assert "patternErrorSentences: has no sentence for the code new_one" in findings
    assert "patternErrorSentences: has no sentence for the code wildcard" not in findings


def test_no_refusal_sentence_carries_a_placeholder_but_the_bound() -> None:
    """PE-7: the value somebody typed has no place in any sentence of the two maps."""
    for name, (_, in_script, _) in rule_error_maps().items():
        for code, sentence in in_script.items():
            directives = PRINTF_DIRECTIVE.findall(sentence)
            assert directives == (["%s"] if code in BOUNDED_CODES else []), (name, code)


def test_the_script_sends_the_pattern_list_and_cuts_the_confirmation_around_it() -> None:
    """The form carries exclusionPatterns, and a pattern is never part of a sentence."""
    script = SCRIPT.read_text(encoding="utf-8")
    body = re.search(r"send\(ROUTE_RULES, \{(.*?)\}\)", script, re.DOTALL)

    assert body is not None
    assert re.findall(r"(\w+):", body.group(1)) == [
        "exclusions",
        "maxFileBytes",
        "indexTeamFolders",
        "indexExternalStorage",
        "exclusionPatterns",
        "excludedExternalMounts",
    ]
    assert "body: JSON.stringify({ exclusions: exclusions, exclusionPatterns: patterns })" in script
    assert "text('findling-rules-confirm-patterns-value', addedPatterns.join(', '))" in script
    for sentence in (
        (
            "Remove indexed content? Excluding %s also removes the already indexed documents that match that "
            "pattern from the index. The files themselves stay untouched on disk."
        ),
        (
            "Remove indexed content? Excluding %s also removes the already indexed documents that match these "
            "patterns from the index. The files themselves stay untouched on disk."
        ),
    ):
        assert f"t('findling', '{sentence}')" in script
        assert f"t('findling', '{sentence}').replace" not in script


MOUNT_SCRIPT_START = "  const MOUNT_LIST = 'findling-rules-mounts-list'"
MOUNT_SCRIPT_END = '  /** Show or hide the two "nothing is set" sentences, after every change. */'
MOUNT_ID_REPLACE = (
    "t('findling', '%1$s (ID %2$s)').replace(/%([12])\\$s/g, function (_, n) { return n === '1' ? point : String(id) })"
)
MOUNT_SENTENCES = (
    (
        "Remove indexed content? Excluding the external storage %s also removes its already indexed documents from "
        "the index. The files themselves stay untouched on the storage."
    ),
    (
        "Remove indexed content? Excluding the external storages %s also removes their already indexed documents "
        "from the index. The files themselves stay untouched on the storage."
    ),
)
MOUNT_TEMPLATE_SENTENCES = (
    "External storage to index",
    (
        "Storage set up by an admin. Clear the tick of a storage to keep it out of the index. New external storage "
        "is included automatically. Storage that users add themselves follows the switch above."
    ),
    (
        '"Index external storage" is off, so no external storage is indexed. The choices below stay saved and apply '
        "again once it is on."
    ),
    "A storage you include again is indexed on the next regular comparison run.",
    "No external storage has been set up by an admin.",
    "External storage is not enabled on this server.",
    (
        "The list of external storage could not be read. Saving the rules keeps every external storage that is "
        "kept out of the index. Reload the page to see the list again."
    ),
    "ID %s",
)


def scan_mount_script(script: str) -> list[str]:
    """Findings of the storage selection in the script (EXCL-04, plan 45-05).

    The id of a row comes out of its data-mount-id attribute and nowhere else,
    a mount point is read as text out of its label and written as text into the
    confirmation, and a page without the list sends the stored ids unchanged.
    """
    findings: list[str] = []
    if script.count(MOUNT_SCRIPT_START) != 1 or script.count(MOUNT_SCRIPT_END) != 1:
        return ["mounts: the part of the storage selection is not found exactly once"]
    part = cut_between(script, MOUNT_SCRIPT_START, MOUNT_SCRIPT_END)
    if "getAttribute('data-mount-id')" not in part:
        findings.append("mounts: the id is not read out of data-mount-id")
    # The one other attribute read is the mark of the server (V-45-10-02, rule
    # c of 45-19), and only its exact value true counts.
    if re.search(r"dataset(?!\.mountDuplicate === 'true')|getAttribute\('(?!data-mount-id')", part) is not None:
        findings.append("mounts: an id or a value is read out of another attribute")
    for writer in ("innerHTML", "outerHTML", "insertAdjacent", "createElement", "innerText"):
        if writer in part:
            findings.append(f"mounts: uses {writer}")
    if "return label === null ? '' : label.textContent" not in part:
        findings.append("mounts: the mount point is not read as the text of its label")
    if "text('findling-rules-confirm-mounts-value', confirmedMounts(newMounts))" not in script:
        findings.append("mounts: the confirmation does not write the mount points as text")
    # The id goes into its sentence in one pass of one expression with a
    # function, so a mount point holding $& or %2$s stays as it is (T-45-65).
    if MOUNT_ID_REPLACE not in part:
        findings.append("mounts: the id is not put into its sentence by one replace with a function")
    if re.search(r"\.replace\('%[12]\$s'", part) is not None:
        findings.append("mounts: the placeholders of the id are replaced one after the other")
    if "const mounts = mountsListed() ? excludedMountsOf() : inForceMounts.slice()" not in script:
        findings.append("mounts: a page without the list does not send the stored ids unchanged")
    return findings


def test_the_script_reads_a_mount_only_out_of_its_row_and_writes_it_as_text() -> None:
    """T-45-19, T-45-21: the storage selection reads ids and names safely and keeps a hidden list."""
    script = SCRIPT.read_text(encoding="utf-8")

    assert scan_mount_script(script) == []
    for sentence in MOUNT_SENTENCES:
        assert f"t('findling', '{sentence}')" in script, sentence
        assert f"t('findling', '{sentence}').replace" not in script, sentence
    assert "excludedExternalMounts" in script
    assert "inForceMounts = mountIdsOf(rules.excludedExternalMounts)" in script

    # Fail samples (B8), each built by hand from the clean script and not with
    # the expressions above: the label read as markup, the id read out of the
    # dataset, and an empty list sent for a page without the list.
    as_markup = script.replace("label.textContent", "label.innerHTML", 1)
    assert scan_mount_script(as_markup) == [
        "mounts: uses innerHTML",
        "mounts: the mount point is not read as the text of its label",
    ]
    from_dataset = script.replace("box.getAttribute('data-mount-id')", "box.dataset.mountId", 1)
    assert scan_mount_script(from_dataset) == [
        "mounts: the id is not read out of data-mount-id",
        "mounts: an id or a value is read out of another attribute",
    ]
    wiped = script.replace("mountsListed() ? excludedMountsOf() : inForceMounts.slice()", "excludedMountsOf()", 1)
    assert scan_mount_script(wiped) == ["mounts: a page without the list does not send the stored ids unchanged"]

    # V-45-10-02 (plan 45-19): the confirmation written as markup, the id put
    # in by two string replaces one after the other, and the mark of the
    # server read as anything but its exact value.
    value_call = "text('findling-rules-confirm-mounts-value', confirmedMounts(newMounts))"
    assert script.count(value_call) == 1
    as_html = script.replace(
        value_call,
        "document.getElementById('findling-rules-confirm-mounts-value').innerHTML = confirmedMounts(newMounts)",
        1,
    )
    assert scan_mount_script(as_html) == ["mounts: the confirmation does not write the mount points as text"]
    assert script.count(MOUNT_ID_REPLACE) == 1
    chained = script.replace(
        MOUNT_ID_REPLACE,
        "t('findling', '%1$s (ID %2$s)').replace('%1$s', point).replace('%2$s', String(id))",
        1,
    )
    assert scan_mount_script(chained) == [
        "mounts: the id is not put into its sentence by one replace with a function",
        "mounts: the placeholders of the id are replaced one after the other",
    ]
    loose = script.replace("box.dataset.mountDuplicate === 'true'", "box.dataset.mountDuplicate !== undefined", 1)
    assert loose != script
    assert scan_mount_script(loose) == ["mounts: an id or a value is read out of another attribute"]


def scan_mount_template(block: str) -> list[str]:
    """Findings of the storage selection in the rules block of the template."""
    findings: list[str] = []
    for element in (
        "findling-rules-mounts",
        "findling-rules-mounts-help",
        "findling-rules-mounts-off",
        "findling-rules-mounts-empty",
        "findling-rules-mounts-list",
        "findling-rules-mounts-again",
        "findling-rules-mounts-disabled",
        "findling-rules-mounts-failed",
        "findling-rules-confirm-mounts",
        "findling-rules-confirm-mounts-value",
    ):
        if block.count(f'id="{element}"') != 1:
            findings.append(f"mounts: {element} is not rendered exactly once")
    if (
        '<fieldset id="findling-rules-mounts" class="findling-rules__mounts"'
        "<?php if (!$externalStorage) { ?> disabled<?php } ?>>" not in block
    ):
        findings.append("mounts: the fieldset does not follow the main switch")
    printed_id = 'data-mount-id="<?php p($mountId); ?>"'
    if printed_id not in block or "$mountId = (string)(int)$externalMount['id'];" not in block:
        findings.append("mounts: the id of a box is not a whole number printed with p()")
    if "<span class=\"findling-path\"><?php p($externalMount['mountPoint']); ?></span>" not in block:
        findings.append("mounts: the mount point is not a text of its own")
    if 'id="findling-rules-external-help"' in block and 'id="findling-rules-effect"' in block:
        help_at = block.index('id="findling-rules-external-help"')
        effect_at = block.index('id="findling-rules-effect"')
        for element in ('id="findling-rules-mounts"', 'id="findling-rules-mounts-disabled"'):
            if element in block and not help_at < block.index(element) < effect_at:
                findings.append(f"mounts: {element} does not stand under the switch")
    if (
        'id="findling-rules-confirm-patterns"' in block
        and 'id="findling-rules-confirm-mounts"' in block
        and block.index('id="findling-rules-confirm-patterns"') > block.index('id="findling-rules-confirm-mounts"')
    ):
        findings.append("mounts: the confirmation line does not follow the pattern line")
    return findings


MOUNT_ID_ATTRIBUTE = 'data-mount-id="<?php p($mountId); ?>"'
DUPLICATE_MARK = "<?php if ($externalMount['duplicate']) { ?> data-mount-duplicate=\"true\"<?php } ?>"


def scan_duplicate_mark(template: str) -> list[str]:
    """Findings of the mark the confirmation reads (V-45-10-02, rule c of 45-19).

    The box of a row carries data-mount-duplicate="true" exactly when the
    server marked the row, so the list and the confirmation follow one rule,
    the one of ExternalMountService. Anywhere else, or under any other
    condition, the confirmation would name an id the list does not show.
    """
    findings: list[str] = []
    count = template.count("data-mount-duplicate")
    if count != 1:
        findings.append(f"duplicate mark: data-mount-duplicate stands {count} times, not once")
    if MOUNT_ID_ATTRIBUTE + DUPLICATE_MARK not in template:
        findings.append("duplicate mark: the mark does not follow the id of the box under the flag of the server")
    if "'duplicate' => ($externalMount['duplicate'] ?? false) === true," not in template:
        findings.append("duplicate mark: the flag of the server is not read as a strict boolean")
    return findings


def test_the_duplicate_mark_only_follows_the_server_flag() -> None:
    """W6 of the plan check of 65528c7b: the mark stands once, under the flag of the server."""
    template = TEMPLATE.read_text(encoding="utf-8")

    assert scan_duplicate_mark(template) == []
    # The list shows its id by the same flag.
    assert "<?php if ($externalMount['duplicate']) { ?> <?php p($l->t('ID %s', [$mountId])); ?><?php } ?>" in template

    # Fail samples (B8), built by hand: the mark without its condition, under
    # another condition, and twice.
    bare = template.replace(DUPLICATE_MARK, ' data-mount-duplicate="true"', 1)
    assert scan_duplicate_mark(bare) == [
        "duplicate mark: the mark does not follow the id of the box under the flag of the server"
    ]
    other = template.replace(
        DUPLICATE_MARK, '<?php if ($externalStorage) { ?> data-mount-duplicate="true"<?php } ?>', 1
    )
    assert scan_duplicate_mark(other) == [
        "duplicate mark: the mark does not follow the id of the box under the flag of the server"
    ]
    twice = template.replace(DUPLICATE_MARK, DUPLICATE_MARK + DUPLICATE_MARK, 1)
    assert scan_duplicate_mark(twice) == ["duplicate mark: data-mount-duplicate stands 2 times, not once"]
    loose = template.replace(
        "'duplicate' => ($externalMount['duplicate'] ?? false) === true,",
        "'duplicate' => (bool)($externalMount['duplicate'] ?? false),",
        1,
    )
    assert scan_duplicate_mark(loose) == ["duplicate mark: the flag of the server is not read as a strict boolean"]


# The example path of "Look up one file" (finding V-45-10-03 of the full test
# of 45-10): it stood in the template as fixed German text with a spelled out
# umlaut, "alice/files/Vertraege/Miete.pdf", under every language. Since plan
# 45-19 it is a key of the catalogue, with the wordings the owner approved on
# 2026-11-22 (text 6 of plan 45-17).
LOOKUP_PLACEHOLDER_KEY = "alice/files/Contracts/Rent.pdf"
LOOKUP_PLACEHOLDER = f"placeholder=\"<?php p($l->t('{LOOKUP_PLACEHOLDER_KEY}')); ?>\""
LOOKUP_PLACEHOLDER_WORDINGS = {
    "de": "alice/files/Verträge/Miete.pdf",
    "de_DE": "alice/files/Verträge/Miete.pdf",
    "fr": "alice/files/Contrats/Loyer.pdf",
    "es": "alice/files/Contratos/Alquiler.pdf",
    "it": "alice/files/Contratti/Affitto.pdf",
    "nl": "alice/files/Contracten/Huur.pdf",
    "pt_BR": "alice/files/Contratos/Aluguel.pdf",
    "pt_PT": "alice/files/Contratos/Renda.pdf",
    "zh_TW": "alice/files/合約/租金.pdf",
}


def scan_lookup_placeholder(template: str) -> list[str]:
    """Findings of the example path in the field of the lookup (V-45-10-03)."""
    findings: list[str] = []
    # The field from its id to the button that follows it; the markup of PHP
    # inside the attribute holds ">" itself, so no character class can end it.
    start = template.find('<input type="text" id="findling-diagnosis-input"')
    end = template.find('<button type="submit" id="findling-diagnosis-submit">', start)
    if start == -1 or end == -1:
        return ["lookup: the field of the lookup is not found"]
    field = template[start:end]
    if re.search(r'placeholder="(?!<\?php p\(\$l->t\()', field) is not None:
        findings.append("lookup: a placeholder is fixed text and not a wording of the catalogue")
    if template.count(LOOKUP_PLACEHOLDER) != 1 or LOOKUP_PLACEHOLDER not in field:
        findings.append("lookup: the example path is not printed once with p() out of the catalogue")
    return findings


def test_the_example_path_of_the_lookup_comes_from_the_catalogue() -> None:
    """V-45-10-03: the example path follows the language of the page, in all eighteen files."""
    template = TEMPLATE.read_text(encoding="utf-8")

    assert scan_lookup_placeholder(template) == []
    assert 'id="findling-diagnosis-input"' in template

    wordings = {path.name: catalogue_of(path).get(LOOKUP_PLACEHOLDER_KEY) for path in L10N_CATALOGUES}
    assert wordings == {
        f"{language}{suffix}": wording
        for language, wording in LOOKUP_PLACEHOLDER_WORDINGS.items()
        for suffix in (".json", ".js")
    }

    # Fail sample (B8), built by hand: the fixed text of 1.6.5 back in place.
    fixed = template.replace(LOOKUP_PLACEHOLDER, 'placeholder="alice/files/Vertraege/Miete.pdf"', 1)
    assert scan_lookup_placeholder(fixed) == [
        "lookup: a placeholder is fixed text and not a wording of the catalogue",
        "lookup: the example path is not printed once with p() out of the catalogue",
    ]


# The examples in the two fields of the rules (finding I-45-19-01 of plan
# 45-19, the same class as V-45-10-03): the folder field carried the fixed
# English word "Backups" under every language. Since plan 45-25, task 2 it is a
# key of the catalogue, with the wordings the owner approved on 2026-11-23
# ("Ok", `Freigabe Platzhalter 45-25` in 45-FREIGABEN.md) for de, de_DE and fr;
# the six other languages are drafts after their documents. The pattern field
# keeps *.photoslibrary in every language: a file pattern holds the same in
# every language, and it is the example of the help sentence of the patterns
# and of docs/admin-page.md.
RULES_FOLDER_PLACEHOLDER_KEY = "Backups"
RULES_FOLDER_PLACEHOLDER = f"placeholder=\"<?php p($l->t('{RULES_FOLDER_PLACEHOLDER_KEY}')); ?>\""
RULES_FOLDER_PLACEHOLDER_WORDINGS = {
    "de": "Sicherungen",
    "de_DE": "Sicherungen",
    "fr": "Sauvegardes",
    "es": "Copias de seguridad",
    "it": "Backup",
    "nl": "Back-ups",
    "pt_BR": "Backup",
    "pt_PT": "Cópias de segurança",
    "zh_TW": "備份",
}
RULES_PATTERN_PLACEHOLDER = 'placeholder="*.photoslibrary"'


def scan_rules_placeholders(template: str) -> list[str]:
    """Findings of the examples in the two fields of the rules (I-45-19-01)."""
    findings: list[str] = []
    # Each field from its id to the button that follows it, as for the lookup.
    start = template.find('<input type="text" id="findling-rules-new"')
    end = template.find('<button type="button" id="findling-rules-add">', start)
    pattern_start = template.find('id="findling-rules-patterns-new"')
    pattern_end = template.find('id="findling-rules-patterns-add"', pattern_start)
    if -1 in (start, end, pattern_start, pattern_end):
        return ["rules: a field of the rules is not found"]
    folder = template[start:end]
    if re.search(r'placeholder="(?!<\?php p\(\$l->t\()', folder) is not None:
        findings.append("rules: the placeholder of the folder field is fixed text and not a wording of the catalogue")
    if template.count(RULES_FOLDER_PLACEHOLDER) != 1 or RULES_FOLDER_PLACEHOLDER not in folder:
        findings.append("rules: the example folder is not printed once with p() out of the catalogue")
    pattern = template[pattern_start:pattern_end]
    if "$l->t(" in pattern:
        findings.append("rules: the example pattern goes through the catalogue, but a file pattern is not translated")
    # The fixed example of the field, the same as the first example of the
    # help sentence of the patterns ($exampleMarkers, "\u{E001}").
    values = re.findall(r'placeholder="([^"<]*)"', pattern)
    if values != ["*.photoslibrary"] or f"$exampleMarkers = [\"\\u{{E001}}\" => '{values[0]}'," not in template:
        findings.append("rules: the example pattern is not the one of the help sentence, *.photoslibrary")
    return findings


def test_the_example_folder_of_the_rules_comes_from_the_catalogue() -> None:
    """I-45-19-01: the example folder follows the language of the page, the example pattern stays."""
    template = TEMPLATE.read_text(encoding="utf-8")

    assert scan_rules_placeholders(template) == []
    assert "stays untranslated" in template

    wordings = {path.name: catalogue_of(path).get(RULES_FOLDER_PLACEHOLDER_KEY) for path in L10N_CATALOGUES}
    assert wordings == {
        f"{language}{suffix}": wording
        for language, wording in RULES_FOLDER_PLACEHOLDER_WORDINGS.items()
        for suffix in (".json", ".js")
    }
    for document, _ in LANGUAGE_TABLES:
        assert RULES_FOLDER_PLACEHOLDER_KEY in language_table(document), document.name

    # Fail samples (B8), built by hand. The fixed word of 1.6.5 back in the
    # folder field: two findings.
    fixed = template.replace(RULES_FOLDER_PLACEHOLDER, 'placeholder="Backups"', 1)
    assert scan_rules_placeholders(fixed) == [
        "rules: the placeholder of the folder field is fixed text and not a wording of the catalogue",
        "rules: the example folder is not printed once with p() out of the catalogue",
    ]
    # The pattern field through the catalogue: two findings, it is no fixed
    # example any more either.
    translated = template.replace(RULES_PATTERN_PLACEHOLDER, "placeholder=\"<?php p($l->t('*.photoslibrary')); ?>\"", 1)
    assert scan_rules_placeholders(translated) == [
        "rules: the example pattern goes through the catalogue, but a file pattern is not translated",
        "rules: the example pattern is not the one of the help sentence, *.photoslibrary",
    ]
    # Another example than the one of the help sentence: one finding.
    other = template.replace(RULES_PATTERN_PLACEHOLDER, 'placeholder="*.tmp"', 1)
    assert scan_rules_placeholders(other) == [
        "rules: the example pattern is not the one of the help sentence, *.photoslibrary",
    ]


_MOUNTS_FAILED_OPEN = "<?php if ($externalMountsFailed) { ?>"
_MOUNTS_FAILED_CLOSE = "<?php } elseif (!$externalMountsEnabled) { ?>"


def scan_failed_mount_state(template: str) -> list[str]:
    """What keeps a failed read of the storage list from lifting the stored exclusions (R-45-21-13).

    Settings\\Admin hands ``failed`` when oc_external_mounts could not be read.
    The page must then render no list element, because the script sends the
    ticks of a rendered list and an empty one is "exclude nothing", and no
    sentence that says files_external is off or that no storage exists.
    """
    findings: list[str] = []
    if "$externalMountsFailed = ($externalMountsData['failed'] ?? false) === true;" not in template:
        findings.append("mounts: the template does not read the failed state")
    start = template.find(_MOUNTS_FAILED_OPEN)
    end = template.find(_MOUNTS_FAILED_CLOSE, start)
    if start < 0 or end < 0:
        return [*findings, "mounts: the failed state is no branch of its own before the others"]
    branch = template[start:end]
    for element in ("findling-rules-mounts-list", "findling-rules-mounts-disabled", "findling-rules-mounts-empty"):
        if f'id="{element}"' in branch:
            findings.append(f"mounts: the failed state renders {element}")
    return findings


def test_a_failed_read_of_the_storage_list_renders_no_list() -> None:
    """R-45-21-13: no list in the failed state, so a save keeps the stored ids."""
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")

    assert scan_failed_mount_state(template) == []
    # The script side of the same rule, held at its one line: without a list
    # it sends the stored ids unchanged.
    assert "const mounts = mountsListed() ? excludedMountsOf() : inForceMounts.slice()" in script

    # Counter samples (B8): the branch gone, and a list rendered inside it.
    gone = template.replace(_MOUNTS_FAILED_OPEN + "\n", "", 1).replace(
        _MOUNTS_FAILED_CLOSE, "<?php if (!$externalMountsEnabled) { ?>", 1
    )
    assert scan_failed_mount_state(gone) == ["mounts: the failed state is no branch of its own before the others"]
    listed = template.replace(
        _MOUNTS_FAILED_OPEN, _MOUNTS_FAILED_OPEN + '\n\t\t<ul id="findling-rules-mounts-list" hidden></ul>', 1
    )
    assert scan_failed_mount_state(listed) == ["mounts: the failed state renders findling-rules-mounts-list"]


# The sentence of the failed state (R-45-21-13, wording approved by the owner
# on 2026-11-24, `Freigabe Texte Review 45-21` in 45-FREIGABEN.md): without it
# the page over a failed read showed nothing where the list stands, so an
# admin could not tell a failed read from a server without external storage.
# The six languages besides de, de_DE and fr are machine drafts.
MOUNTS_FAILED_SENTENCE = (
    "The list of external storage could not be read. Saving the rules keeps every external storage that is "
    "kept out of the index. Reload the page to see the list again."
)
MOUNTS_FAILED_LINE = (
    f'<p class="settings-hint" id="findling-rules-mounts-failed"><?php p($l->t(\'{MOUNTS_FAILED_SENTENCE}\')); ?></p>'
)
MOUNTS_FAILED_WORDINGS = {
    "de": (
        "Die Liste der externen Speicher konnte nicht gelesen werden. Beim Speichern der Regeln bleibt jeder "
        "ausgeschlossene externe Speicher ausgeschlossen. Laden Sie die Seite neu, um die Liste wieder zu sehen."
    ),
    "de_DE": (
        "Die Liste der externen Speicher konnte nicht gelesen werden. Beim Speichern der Regeln bleibt jeder "
        "ausgeschlossene externe Speicher ausgeschlossen. Laden Sie die Seite neu, um die Liste wieder zu sehen."
    ),
    "fr": (
        "La liste des stockages externes n'a pas pu être lue. L'enregistrement des règles conserve chaque "
        "stockage externe exclu de l'index. Rechargez la page pour revoir la liste."
    ),
    "es": (
        "No se ha podido leer la lista de almacenamientos externos. Al guardar las reglas, cada almacenamiento "
        "externo excluido del índice sigue excluido. Vuelva a cargar la página para ver la lista de nuevo."
    ),
    "it": (
        "Non è stato possibile leggere l'elenco delle archiviazioni esterne. Salvando le regole, ogni "
        "archiviazione esterna esclusa dall'indice resta esclusa. Ricarica la pagina per rivedere l'elenco."
    ),
    "nl": (
        "De lijst met externe opslag kon niet worden gelezen. Bij het opslaan van de regels blijft elke externe "
        "opslag die buiten de index is gehouden, uitgesloten. Laad de pagina opnieuw om de lijst weer te zien."
    ),
    "pt_BR": (
        "Não foi possível ler a lista de armazenamentos externos. Ao salvar as regras, cada armazenamento "
        "externo excluído do índice continua excluído. Recarregue a tela para ver a lista novamente."
    ),
    "pt_PT": (
        "Não foi possível ler a lista de armazenamentos externos. Ao guardar as regras, cada armazenamento "
        "externo excluído do índice continua excluído. Recarregue a página para ver a lista novamente."
    ),
    # The full width comma stands as its escape, so the source carries no
    # character the confusables rule reads as a typo.
    "zh_TW": (
        "無法讀取外部儲存空間清單。儲存規則時\uff0c所有已排除在索引之外的外部儲存空間仍會維持排除。"
        "請重新載入頁面以再次查看清單。"
    ),
}


def scan_failed_mount_sentence(template: str) -> list[str]:
    """What keeps the failed state from standing there without a word (R-45-21-13).

    The sentence stands exactly once, through the catalogue with p(), and
    inside the failed branch: anywhere else it would show up on pages whose
    list was read, and as fixed text it would speak English under every
    language.
    """
    findings: list[str] = []
    count = template.count(MOUNTS_FAILED_LINE)
    if count != 1:
        findings.append(
            f"mounts: the sentence of the failed state stands {count} times through the catalogue, not once"
        )
    if count == 0 and 'id="findling-rules-mounts-failed"' in template:
        findings.append(
            "mounts: the element of the failed state does not print its sentence with p() out of the catalogue"
        )
    start = template.find(_MOUNTS_FAILED_OPEN)
    end = template.find(_MOUNTS_FAILED_CLOSE, start)
    if start < 0 or end < 0:
        return [*findings, "mounts: the failed state is no branch of its own before the others"]
    if count == 1 and MOUNTS_FAILED_LINE not in template[start:end]:
        findings.append("mounts: the sentence of the failed state does not stand in the failed branch")
    return findings


def test_the_failed_state_of_the_storage_list_names_itself() -> None:
    """R-45-21-13: the failed state has its own sentence, approved and in all eighteen files."""
    template = TEMPLATE.read_text(encoding="utf-8")

    assert scan_failed_mount_sentence(template) == []

    wordings = {path.name: catalogue_of(path).get(MOUNTS_FAILED_SENTENCE) for path in L10N_CATALOGUES}
    assert wordings == {
        f"{language}{suffix}": wording
        for language, wording in MOUNTS_FAILED_WORDINGS.items()
        for suffix in (".json", ".js")
    }
    for document, _ in LANGUAGE_TABLES:
        assert MOUNTS_FAILED_SENTENCE in language_table(document), document.name

    # Counter samples (B8), built by hand: the sentence gone, as fixed text,
    # outside the failed branch, and twice.
    gone = template.replace("\t\t" + MOUNTS_FAILED_LINE + "\n", "", 1)
    assert scan_failed_mount_sentence(gone) == [
        "mounts: the sentence of the failed state stands 0 times through the catalogue, not once"
    ]
    fixed = template.replace(
        MOUNTS_FAILED_LINE,
        f'<p class="settings-hint" id="findling-rules-mounts-failed">{MOUNTS_FAILED_SENTENCE}</p>',
        1,
    )
    assert scan_failed_mount_sentence(fixed) == [
        "mounts: the sentence of the failed state stands 0 times through the catalogue, not once",
        "mounts: the element of the failed state does not print its sentence with p() out of the catalogue",
    ]
    moved = gone.replace(_MOUNTS_FAILED_OPEN, MOUNTS_FAILED_LINE + "\n\t" + _MOUNTS_FAILED_OPEN, 1)
    assert scan_failed_mount_sentence(moved) == [
        "mounts: the sentence of the failed state does not stand in the failed branch"
    ]
    twice = template.replace(MOUNTS_FAILED_LINE, MOUNTS_FAILED_LINE + MOUNTS_FAILED_LINE, 1)
    assert scan_failed_mount_sentence(twice) == [
        "mounts: the sentence of the failed state stands 2 times through the catalogue, not once"
    ]


def test_the_template_renders_every_state_of_the_mount_list() -> None:
    """EXCL-04, UI-SPEC section 1 and 2: four states, one confirmation line, all text through p()."""
    template = TEMPLATE.read_text(encoding="utf-8")
    block = template[template.index(RULES_BLOCK_START) :]

    assert scan_mount_template(block) == []
    for sentence in MOUNT_TEMPLATE_SENTENCES:
        assert f"$l->t('{sentence}'" in template, sentence
    assert "$_['externalMounts']" in template

    # Fail samples (B8): a fieldset that ignores the switch, a mount point
    # inside the label without a span of its own, and the list moved under the
    # effect line are one finding each.
    unlocked = block.replace("<?php if (!$externalStorage) { ?> disabled<?php } ?>>", ">", 1)
    assert scan_mount_template(unlocked) == ["mounts: the fieldset does not follow the main switch"]
    bare = block.replace(
        "<span class=\"findling-path\"><?php p($externalMount['mountPoint']); ?></span>",
        "<?php p($externalMount['mountPoint']); ?>",
        1,
    )
    assert scan_mount_template(bare) == ["mounts: the mount point is not a text of its own"]
    effect = '<p class="settings-hint" id="findling-rules-effect">'
    moved = block.replace(effect, "<p hidden></p>", 1).replace(
        "<?php if ($externalMountsFailed) { ?>", effect + "</p>\n\t<?php if ($externalMountsFailed) { ?>", 1
    )
    assert scan_mount_template(moved) == [
        'mounts: id="findling-rules-mounts" does not stand under the switch',
        'mounts: id="findling-rules-mounts-disabled" does not stand under the switch',
    ]


SETTINGS_CONTROLLER = REPO_ROOT / "php" / "lib" / "Controller" / "SettingsController.php"
_RULES_ROUTE = re.compile(r"Route\(verb: '(\w+)', url: '(/admin/rules[^']*)'\)")
_PREVIEW_FUNCTION = re.compile(r"async function preview \(.*?\n  \}\n", re.DOTALL)


def scan_rules_routes(controller: str, script: str) -> list[str]:
    """Every rules route of the admin page carries its lists in the body, never in an address.

    Finding L-33-09-01 of plan 33-09: the preview was a GET with every prefix
    and pattern in the query string, and Nextcloud writes the address of a
    request into the url field of each log line it writes for it, so a refused
    preview put the rules of the instance into nextcloud.log and the access
    log. One finding per rules route that is not a POST, one when the script
    has no preview function, and one per way the preview could put the lists
    into its address again.
    """
    findings: list[str] = []
    routes = _RULES_ROUTE.findall(controller)
    if not routes:
        findings.append("the controller declares no rules route")
    findings.extend(f"{url} is a {verb} route" for verb, url in routes if verb != "POST")
    function = _PREVIEW_FUNCTION.search(script)
    if function is None:
        return [*findings, "the script has no preview function"]
    body = function.group(0)
    if "method: 'POST'" not in body:
        findings.append("the preview is not sent as a POST")
    if "body: JSON.stringify(" not in body:
        findings.append("the preview carries no body")
    findings.extend(
        f"the preview builds an address with {marker}" for marker in ("URLSearchParams", "'?'") if marker in body
    )
    return findings


def test_the_rules_preview_never_travels_in_an_address_again() -> None:
    """L-33-09-01, owner decision of 14.10.2026: the rules preview is a POST with a body."""
    controller = SETTINGS_CONTROLLER.read_text(encoding="utf-8")
    assert scan_rules_routes(controller, SCRIPT.read_text(encoding="utf-8")) == []
    # Anti vacuity: both rules routes are seen, the preview and the write.
    assert {url for _, url in _RULES_ROUTE.findall(controller)} == {"/admin/rules", "/admin/rules/preview"}


def test_a_preview_by_get_or_in_the_query_is_one_finding_each() -> None:
    """The self test of the scan: clean is clean, each way back to the address is a finding."""
    attribute = "#[\\OCP\\AppFramework\\Http\\Attribute\\FrontpageRoute"
    controller = (
        f"{attribute}(verb: 'POST', url: '/admin/rules/preview')]\n{attribute}(verb: 'POST', url: '/admin/rules')]\n"
    )
    script = (
        "  async function preview (exclusions, patterns) {\n"
        "    const response = await fetch(url, {\n"
        "      method: 'POST',\n"
        "      body: JSON.stringify({ exclusions: exclusions })\n"
        "    })\n"
        "  }\n"
    )
    assert scan_rules_routes(controller, script) == []

    by_get = controller.replace("'POST', url: '/admin/rules/preview'", "'GET', url: '/admin/rules/preview'")
    assert scan_rules_routes(by_get, script) == ["/admin/rules/preview is a GET route"]

    in_query = script.replace("fetch(url, {", "fetch(url + '?' + new URLSearchParams(params).toString(), {")
    assert scan_rules_routes(controller, in_query) == [
        "the preview builds an address with URLSearchParams",
        "the preview builds an address with '?'",
    ]

    bare = script.replace("      method: 'POST',\n", "").replace(
        "      body: JSON.stringify({ exclusions: exclusions })\n", ""
    )
    assert scan_rules_routes(controller, bare) == ["the preview is not sent as a POST", "the preview carries no body"]
    assert scan_rules_routes(controller, "") == ["the script has no preview function"]


def test_the_remedy_of_an_excluded_file_names_both_lists() -> None:
    """33-WORTLAUT.md (D): the diagnosis sends the admin to both lists."""
    service = ADMIN_VIEW.read_text(encoding="utf-8")
    assert f"'{EXCLUDED_REMEDY}'," in service
    assert 'Remove the matching entry under "Excluded folders".' not in service


def test_a_refusal_map_without_a_code_is_one_finding() -> None:
    """The self test of the scan: clean is clean, one missing code is one finding."""
    codes = {"empty", "too_long", "negation"}
    clean = {"empty": "Enter it.", "too_long": "At most %s.", "negation": "No negation."}
    assert scan_rule_error_map("sample", clean, clean, codes) == []

    missing = {code: sentence for code, sentence in clean.items() if code != "negation"}
    assert len(scan_rule_error_map("sample", missing, missing, codes)) == 1

    valued = {**clean, "negation": "The entry %1$s is refused."}
    assert len(scan_rule_error_map("sample", valued, valued, codes)) == 1

    assert len(scan_rule_error_map("sample", clean, missing, codes)) == 2


# Plan 33-06 (POL-01): the four limits per file, read only, with the deploy
# option of each in a code element, and the change hint that replaces the
# sentence of finding B3. Words of 33-WORTLAUT.md (E), character for character.
ADMIN_PAGE_DOC = REPO_ROOT / "docs" / "admin-page.md"
LIMITS_BLOCK_START = '<div class="findling-limits" id="findling-limits">'
LIMITS_BLOCK_END = "<?php p($l->t('Steps in the documentation')); ?></a></p>"
LIMITS_DOCS_URL = "https://github.com/street1983nk/nextcloud-search/blob/v1.5.0/docs/admin-page.md#limits-per-file"
LIMITS_ANCHOR = '<a id="limits-per-file"></a>'
LIMIT_SENTENCES = (
    "Largest file the backend reads: %1$s (%2$s)",
    "Memory one document may use while it is read: %1$s (%2$s)",
    "Cells read per spreadsheet file: %1$s (%2$s)",
    "Pages read per scanned document: %1$s (%2$s)",
)
LIMIT_PROFILE_SENTENCE = "Pages read per scanned document: %1$s, from the profile %2$s"
LIMIT_VARIABLES = (
    "FINDLING_MAX_FILE_BYTES",
    "FINDLING_EXTRACT_ADDRESS_SPACE_BYTES",
    "FINDLING_MAX_CELLS",
    "FINDLING_OCR_MAX_PAGES",
)
LIMITS_CHANGE_HINT = (
    "These limits are deploy options of Findling Backend. To change one, run %s, which keeps the data, "
    "and deploy Findling Backend again with the new value."
)
CAP_SENTENCE = (
    'The backend of this instance reads at most %s MB. This ceiling is a deploy option, see "Limits per file".'
)
CAP_SENTENCE_BEFORE = "in the app settings of AppAPI"
DOCS_DIR = REPO_ROOT / "docs"
RELEASE_TAG = "v1.5.0"
# Plan 34-03 (UMST-02, PE-34-3): the three migration pages of plan 34-02, one
# full literal per language, chosen in the template through getLanguageCode().
MIGRATION_DOCS_URLS = {
    "de": "https://github.com/street1983nk/nextcloud-search/blob/v1.5.0/docs/migrate-from-fulltextsearch.md",
    "fr": "https://github.com/street1983nk/nextcloud-search/blob/v1.5.0/docs/migrate-from-fulltextsearch.fr.md",
    "en": "https://github.com/street1983nk/nextcloud-search/blob/v1.5.0/docs/migrate-from-fulltextsearch.en.md",
}
# Every link of the template into the documentation, PE-34-5: the link of the
# limits block with its anchor and the three migration pages without one.
EXPECTED_DOCS_LINKS = (LIMITS_DOCS_URL, *MIGRATION_DOCS_URLS.values())
_DOCS_LINK = re.compile(r"https://github\.com/street1983nk/nextcloud-search/blob/[^'\"\s<>]+")
_TAG_LINK = re.compile(
    r"https://github\.com/street1983nk/nextcloud-search/blob/(?P<tag>v\d+\.\d+\.\d+)/docs/"
    r"(?P<file>[a-z0-9-]+(?:\.[a-z]{2})?\.md)(?:#(?P<anchor>[a-z0-9-]+))?"
)


def scan_docs_links(template: str, docs: Path, expected: tuple[str, ...] = EXPECTED_DOCS_LINKS) -> list[str]:
    """Findings of the links into the documentation, held against the files under docs/.

    PE-8, generalised by PE-34-5 in plan 34-03: the template carries exactly
    the expected links, each a URL on the release tag in plain ASCII whose
    target file exists under docs/, and an anchor, where a link has one, exists
    exactly once in that file as a fixed ASCII anchor. The tag URL only
    resolves once the tag exists, so file and anchor are held here against the
    repository.
    """
    findings: list[str] = []
    links = _DOCS_LINK.findall(template)
    if sorted(links) != sorted(expected):
        findings.append(f"the template carries the documentation links {sorted(links)} instead of {sorted(expected)}")
    for link in links:
        if not link.isascii():
            findings.append(f"the link {link} is not plain ASCII")
        match = _TAG_LINK.fullmatch(link)
        if match is None or match.group("tag") != RELEASE_TAG:
            findings.append(f"the link {link} does not point at the release tag {RELEASE_TAG}")
            continue
        target = docs / match.group("file")
        if not target.is_file():
            findings.append(f"the link {link} points at {match.group('file')}, which is not under docs/")
            continue
        if match.group("anchor") is not None:
            anchor = f'<a id="{match.group("anchor")}"></a>'
            if target.read_text(encoding="utf-8").count(anchor) != 1:
                findings.append(f"the anchor {anchor} is not in {target.name} exactly once")
    return findings


def test_the_rules_block_shows_the_four_limits_read_only() -> None:
    """POL-01 (a): four lines, the option of each in a code element, no input."""
    template = TEMPLATE.read_text(encoding="utf-8")
    view = ADMIN_VIEW.read_text(encoding="utf-8")
    block = cut_between(template, LIMITS_BLOCK_START, LIMITS_BLOCK_END)

    assert "$l->t('Limits per file')" in block
    for line in ("file", "address-space", "cells", "pages-env"):
        assert f"'{line}' => [" in template, line
    # Each line is cut at the marker and the option sits in a code element
    # outside the translated sentence; the profile form names no option.
    # The option names come out of a map of the template (D-27-14), and the map
    # names the options the service names, line for line.
    assert "<code><?php p($limitVariables[$limitId]); ?></code>" in block
    template_names = re.search(r"\$limitVariables = \[(.*?)\];", template, re.DOTALL)
    service_names = re.search(r"private const LIMIT_VARIABLES = \[(.*?)\];", view, re.DOTALL)
    assert template_names is not None
    assert service_names is not None
    assert re.findall(r"=> '([A-Z_]+)',", template_names.group(1)) == list(LIMIT_VARIABLES)
    assert re.findall(r"=> '([A-Z_]+)',", service_names.group(1)) == list(LIMIT_VARIABLES)
    assert 'id="findling-limits-<?php p($limitId); ?>-before"' in block
    assert 'id="findling-limits-<?php p($limitId); ?>-after"' in block
    assert 'id="findling-limits-pages-profile"' in block
    for sentence in LIMIT_SENTENCES:
        assert f"$l->t('{sentence}', [" in template, sentence
        assert template.count(f"'{sentence}'") == 1, sentence
    assert f"$l->t('{LIMIT_PROFILE_SENTENCE}', [" in template
    for variable in LIMIT_VARIABLES:
        assert f"=> '{variable}'," in view, variable
        assert variable not in "".join(LIMIT_SENTENCES), variable
    # Nothing in the block can be typed into or chosen.
    assert re.search(r"<\s*(input|select|textarea|button)\b", block) is None
    # Under the field "Largest file to read", which stays as it is.
    assert template.index('id="findling-rules-cap"') < template.index(LIMITS_BLOCK_START)
    assert 'name="maxFileBytes"' in template


def test_the_wrong_appapi_sentence_is_gone_from_both_halves() -> None:
    """POL-01 (b), finding B3: the sentence about AppAPI app settings is replaced."""
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")

    assert CAP_SENTENCE_BEFORE not in template
    assert CAP_SENTENCE_BEFORE not in script
    assert f"$l->t('{CAP_SENTENCE}', [$count($ceilingMb)])" in template
    assert f"$l->t('{LIMITS_CHANGE_HINT}', [$limitsChangeMarker])" in template
    assert "$limitsChangeCommand = 'occ app_api:app:unregister findling_backend';" in template
    assert "--rm-data" not in cut_between(template, LIMITS_BLOCK_START, LIMITS_BLOCK_END)
    assert "$l->t('Steps in the documentation')" in template


def test_the_change_hint_links_the_anchor_of_the_documentation() -> None:
    """POL-01 (c), PE-8: the tag URL, once, and its ASCII anchor once in the docs."""
    template = TEMPLATE.read_text(encoding="utf-8")
    doc = ADMIN_PAGE_DOC.read_text(encoding="utf-8")

    assert scan_docs_links(template, DOCS_DIR) == []
    assert template.count(LIMITS_DOCS_URL) == 1
    assert f"$limitsDocsUrl = '{LIMITS_DOCS_URL}';" in template
    assert '<a href="<?php p($limitsDocsUrl); ?>" target="_blank" rel="noreferrer noopener">' in template
    assert LIMITS_DOCS_URL.isascii()
    assert doc.count(LIMITS_ANCHOR) == 1
    assert LIMITS_ANCHOR.isascii()
    section = doc.split(LIMITS_ANCHOR, 1)[1]
    assert section.lstrip("\r\n").startswith("## Grenzen je Datei ")
    for variable in LIMIT_VARIABLES:
        assert variable in section, variable


def _docs_fixture(root: Path, admin_page: str = f"text\n{LIMITS_ANCHOR}\n## Grenzen je Datei\n") -> Path:
    """A docs directory with the four files the expected links point at."""
    docs = root / "docs"
    docs.mkdir(parents=True)
    (docs / "admin-page.md").write_text(admin_page, encoding="utf-8")
    for suffix in (".md", ".en.md", ".fr.md"):
        (docs / f"migrate-from-fulltextsearch{suffix}").write_text("text\n", encoding="utf-8")
    return docs


def _quoted(links: tuple[str, ...]) -> str:
    return "\n".join(f"'{link}'" for link in links)


def test_a_link_with_another_anchor_or_without_a_tag_is_one_finding(tmp_path: Path) -> None:
    """The self test of the link scan: clean is clean, each fault one finding."""
    docs = _docs_fixture(tmp_path)
    assert scan_docs_links(_quoted(EXPECTED_DOCS_LINKS), docs) == []

    other_anchor = LIMITS_DOCS_URL.replace("#limits-per-file", "#limits")
    assert len(scan_docs_links(f"'{other_anchor}'", docs, (other_anchor,))) == 1

    untagged = LIMITS_DOCS_URL.replace("/blob/v1.5.0/", "/blob/main/")
    assert len(scan_docs_links(f"'{untagged}'", docs, (untagged,))) == 1

    no_anchor = _docs_fixture(tmp_path / "bare", admin_page="no anchor here")
    assert len(scan_docs_links(_quoted(EXPECTED_DOCS_LINKS), no_anchor)) == 1


def test_a_fifth_link_or_a_link_to_a_missing_file_is_one_finding(tmp_path: Path) -> None:
    """PE-34-5: the generalised scan counts the set and finds each target file."""
    docs = _docs_fixture(tmp_path)

    fifth = "https://github.com/street1983nk/nextcloud-search/blob/v1.5.0/docs/admin-page.md"
    assert len(scan_docs_links(_quoted((*EXPECTED_DOCS_LINKS, fifth)), docs)) == 1

    missing = "https://github.com/street1983nk/nextcloud-search/blob/v1.5.0/docs/migrate-from-elsewhere.md"
    assert len(scan_docs_links(_quoted((*EXPECTED_DOCS_LINKS, missing)), docs, (*EXPECTED_DOCS_LINKS, missing))) == 1

    on_main = MIGRATION_DOCS_URLS["en"].replace("/blob/v1.5.0/", "/blob/main/")
    assert len(scan_docs_links(f"'{on_main}'", docs, (on_main,))) == 1

    # Without its third language the set is short by one, which is one finding.
    assert len(scan_docs_links(_quoted(EXPECTED_DOCS_LINKS[:-1]), docs)) == 1


# Plan 34-03 (UMST-02, PE-34-2, PE-34-3): the hint while the full text search
# framework runs next to Findling. The sentence of 34-WORTLAUT.md (B),
# character for character; the link text is the key that already exists.
PARALLEL_BANNER_ID = "findling-banner-parallel"
PARALLEL_SENTENCE = (
    "At least one app of the full text search framework (fulltextsearch, files_fulltextsearch) is enabled next "
    "to Findling. Results from the same file can then appear twice in the search bar. Disable these apps once "
    "Findling has finished its first index run."
)
PARALLEL_BANNER_OPEN = (
    '<p class="findling-banner findling-banner--warning" id="findling-banner-parallel"'
    "<?php if (!$parallelSearch) { ?> hidden<?php } ?>>"
)
PARALLEL_FLAG_READ = "$parallelSearch = ($_['parallelSearch'] ?? false) === true;"
PARALLEL_LINK = (
    # The class reads as a bordered button, the owner's word of 19.10.2026 in
    # the acceptance round of plan 34-05; the rule lives in php/css/admin.css.
    '<a class="findling-banner__link" href="<?php p($migrationDocsUrl); ?>" target="_blank" rel="noreferrer noopener">'
    "<?php p($l->t('Steps in the documentation')); ?></a>"
)
COVERAGE_BANNERS_OPEN = '<div id="findling-coverage-banners">'
BANNER_LOOP_OPEN = "<?php foreach ($banners as $banner) { ?>"
BANNER_LOOP_CLOSE = "\n\t\t<?php } ?>\n"


def scan_parallel_banner(template: str, script: str) -> list[str]:
    """Findings of the banner of UMST-02 in the template and the script.

    One element with its id, of the warning kind, outside the loop over
    $banners and inside the banner block, hidden unless the overview key is
    true, carrying the accepted sentence and a link into a new tab without
    referrer and opener whose text is the existing key. The URL comes out of a
    map of three full literals chosen by the language code, and the script
    never touches the banner, because it is rendered on the server only.
    """
    findings: list[str] = []
    banners = template.count(f'id="{PARALLEL_BANNER_ID}"')
    if banners != 1:
        findings.append(f"the template carries {banners} banners {PARALLEL_BANNER_ID}")
        return findings
    if template.count(PARALLEL_BANNER_OPEN) != 1:
        findings.append("the banner is not a warning paragraph hidden unless parallelSearch is true")
        return findings
    start = template.index(PARALLEL_BANNER_OPEN)
    block = template.index(COVERAGE_BANNERS_OPEN)
    loop_end = template.index(BANNER_LOOP_CLOSE, template.index(BANNER_LOOP_OPEN, block))
    block_end = template.index("\n\t</div>", loop_end)
    if not loop_end < start < block_end:
        findings.append("the banner does not stand after the loop over $banners inside #findling-coverage-banners")
    element = template[start : template.index("</p>", start)]
    text_span = (
        f'<span class="findling-banner__text" id="{PARALLEL_BANNER_ID}-text">'
        f"<?php p($l->t('{PARALLEL_SENTENCE}')); ?></span>"
    )
    if text_span not in element:
        findings.append("the banner does not carry the accepted sentence in its text span")
    if PARALLEL_LINK not in element:
        findings.append("the banner has no link into a new tab with rel noreferrer noopener and the existing link text")
    if PARALLEL_FLAG_READ not in template:
        findings.append("the template does not read parallelSearch as a strict bool")
    if PARALLEL_BANNER_ID in script:
        findings.append(f"the script mentions {PARALLEL_BANNER_ID}")
    return findings


def test_the_parallel_banner_stands_alone_and_links_the_migration_page() -> None:
    """UMST-02: the banner of PE-34-2, rendered on the server, untouched by the script."""
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")
    view = ADMIN_VIEW.read_text(encoding="utf-8")

    assert scan_parallel_banner(template, script) == []
    # The key is built once, out of the detection class of PE-34-1.
    assert view.count("'parallelSearch' => ") == 1
    assert "'parallelSearch' => $this->parallelSearch->active()," in view
    # The sentence stands once in the template, so a second copy cannot drift.
    assert template.count(f"'{PARALLEL_SENTENCE}'") == 1


# Plan 45-25, task 1 (I-45-23-02 to I-45-23-05, `Entscheid Locking 45-23` l1):
# the hint while the locks of the server live in a cache that only one PHP
# process sees (APCu, ArrayCache as memcache.locking). Text 5 of 45-23-PLAN.md,
# approved by the owner on 2026-11-23 02:08 ("Ok", `Freigabe Text 5 45-25` in
# 45-FREIGABEN.md); DE and FR are the approved wordings, the six other
# languages are drafts after their documents.
LOCKING_BANNER_ID = "findling-banner-locking"
LOCKING_SENTENCE = (
    "File locking on this server cannot keep background jobs apart: its locks live in a local cache such as "
    "APCu, which cron jobs and the web server do not share. Part of the indexing can then run twice at the same "
    "time. Redis or the database as the locking backend avoids this."
)
APPROVED_25_LOCKING = {
    "de": (
        "Die Dateisperren dieses Servers können Hintergrundjobs nicht auseinanderhalten: Sie liegen in einem "
        "lokalen Cache wie APCu, den Cron-Jobs und Webserver nicht teilen. Ein Teil der Indexierung kann dann "
        "zweimal gleichzeitig laufen. Mit Redis oder der Datenbank für die Dateisperren passiert das nicht."
    ),
    "fr": (
        "Le verrouillage des fichiers de ce serveur ne peut pas séparer les tâches d'arrière-plan : ses verrous "
        "se trouvent dans un cache local comme APCu, que les tâches cron et le serveur web ne partagent pas. Une "
        "partie de l'indexation peut alors s'exécuter deux fois en même temps. Redis ou la base de données comme "
        "système de verrouillage évite cela."
    ),
}
LOCKING_BANNER_OPEN = (
    '<p class="findling-banner findling-banner--warning" id="findling-banner-locking"'
    "<?php if (!$lockingUnshared) { ?> hidden<?php } ?>>"
)
LOCKING_FLAG_READ = "$lockingUnshared = ($_['lockingUnshared'] ?? false) === true;"


def scan_locking_banner(template: str, script: str, catalogues: Mapping[str, Mapping[str, object]]) -> list[str]:
    """Findings of the banner about file locking in the template, the script and the catalogues.

    One element with its id, of the warning kind, directly after the banner of
    UMST-02 inside the banner block, hidden unless the overview key is true,
    carrying the approved sentence in its text span; the template reads the
    key as a strict bool, the script never touches the banner (the value only
    changes with the server configuration, as for the banner of UMST-02), and
    every catalogue carries the sentence.
    """
    findings: list[str] = []
    banners = template.count(f'id="{LOCKING_BANNER_ID}"')
    if banners != 1:
        findings.append(f"the template carries {banners} banners {LOCKING_BANNER_ID}")
        return findings
    if template.count(LOCKING_BANNER_OPEN) != 1:
        findings.append("the banner is not a warning paragraph hidden unless lockingUnshared is true")
        return findings
    start = template.index(LOCKING_BANNER_OPEN)
    parallel = template.index(PARALLEL_BANNER_OPEN)
    parallel_end = template.index("</p>", parallel) + len("</p>")
    block_end = template.index("\n\t</div>", template.index(COVERAGE_BANNERS_OPEN))
    if not parallel_end <= start < block_end or template[parallel_end:start].strip() != "":
        findings.append("the banner does not stand directly after the banner of UMST-02 inside the banner block")
    element = template[start : template.index("</p>", start)]
    text_span = (
        f'<span class="findling-banner__text" id="{LOCKING_BANNER_ID}-text">'
        f"<?php p($l->t('{LOCKING_SENTENCE}')); ?></span>"
    )
    if text_span not in element:
        findings.append("the banner does not carry the approved sentence in its text span")
    if LOCKING_FLAG_READ not in template:
        findings.append("the template does not read lockingUnshared as a strict bool")
    if LOCKING_BANNER_ID in script:
        findings.append(f"the script mentions {LOCKING_BANNER_ID}")
    findings.extend(f"{name} lacks the sentence" for name in catalogues_without(LOCKING_SENTENCE, catalogues))
    return findings


def test_an_unshared_locking_provider_has_a_banner_on_the_page() -> None:
    """I-45-23-03 and I-45-23-04: the page says when file locking cannot keep the background jobs apart."""
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")
    view = ADMIN_VIEW.read_text(encoding="utf-8")
    assert len(L10N_CATALOGUES) == 18
    catalogues = {catalogue.name: catalogue_of(catalogue) for catalogue in L10N_CATALOGUES}

    assert scan_locking_banner(template, script, catalogues) == []
    # The key is built once, out of the detection class.
    assert view.count("'lockingUnshared' => ") == 1
    assert "'lockingUnshared' => $this->lockingCheck->unshared()," in view
    # The sentence stands once in the template, so a second copy cannot drift.
    assert template.count(f"'{LOCKING_SENTENCE}'") == 1
    for catalogue in (L10N_JSON, L10N_JS, L10N_DE_DE_JSON, L10N_DE_DE_JS):
        assert catalogues[catalogue.name][LOCKING_SENTENCE] == APPROVED_25_LOCKING["de"], catalogue.name
    for catalogue in (L10N_FR_JSON, L10N_FR_JS):
        assert catalogues[catalogue.name][LOCKING_SENTENCE] == APPROVED_25_LOCKING["fr"], catalogue.name
    for document, _ in LANGUAGE_TABLES:
        assert LOCKING_SENTENCE in language_table(document), document.name

    # The failing samples: a banner without its hidden condition, a catalogue
    # without the sentence, a banner the script touches, each one finding.
    always_shown = template.replace(LOCKING_BANNER_OPEN, LOCKING_BANNER_OPEN.replace(" hidden", " data-x"))
    assert len(scan_locking_banner(always_shown, script, catalogues)) == 1
    lacking = dict(catalogues)
    lacking["zh_TW.js"] = {key: value for key, value in lacking["zh_TW.js"].items() if key != LOCKING_SENTENCE}
    assert scan_locking_banner(template, script, lacking) == ["zh_TW.js lacks the sentence"]
    assert len(scan_locking_banner(template, script + f"\nshown('{LOCKING_BANNER_ID}', true)\n", catalogues)) == 1
    start = template.index(LOCKING_BANNER_OPEN)
    banner = template[start : template.index("</p>", start) + len("</p>")]
    moved = template.replace(banner, "").replace(BANNER_LOOP_OPEN, banner + BANNER_LOOP_OPEN, 1)
    assert len(scan_locking_banner(moved, script, catalogues)) == 1


def test_the_migration_link_follows_the_language_of_the_admin() -> None:
    """PE-34-3: three full literals in a map, chosen by the language code, nothing joined."""
    template = TEMPLATE.read_text(encoding="utf-8")

    map_source = re.search(r"\$migrationDocsUrls = \[(.*?)\];", template, re.DOTALL)
    assert map_source is not None, "the template lost its map of migration links"
    entries = dict(re.findall(r"'([a-z]{2})' => '([^']+)',", map_source.group(1)))
    assert entries == MIGRATION_DOCS_URLS
    for url in MIGRATION_DOCS_URLS.values():
        assert template.count(url) == 1, url
    # The choice: a code starting with de reads the German page, with fr the
    # French one, every other code the English one.
    assert "$languageCode = $l->getLanguageCode();" in template
    assert "str_starts_with($languageCode, 'de')" in template
    assert "str_starts_with($languageCode, 'fr')" in template
    assert "$migrationDocsUrl = $migrationDocsUrls[" in template
    # No URL is put together out of pieces, so every one of them is visible
    # to the link scan above.
    assert re.search(r"migrate-from-fulltextsearch['\"]\s*\.", template) is None
    assert re.search(r"\.\s*['\"]\.(?:en\.|fr\.)?md['\"]", template) is None


def test_no_catalogue_value_carries_a_link() -> None:
    """T-34-09: a translator cannot bend the hint or its link through a catalogue value.

    No key and no value carries a URL scheme or a path into this repository.
    The bare host name github.com is allowed, and it has to be: the sentence of
    a failed model download names the two hosts an admin must reach, as words
    and not as a link (plan 27-13). The hint of plan 34-03 names neither.
    """
    for path in L10N_CATALOGUES:
        text = path.read_text(encoding="utf-8")
        start = text.index("{")
        values = json.loads(text[start : text.rindex("}") + 1])
        translations = values.get("translations", values)
        for key, value in translations.items():
            for word in ("http", "street1983nk", "nextcloud-search/"):
                assert word not in str(value), (path.name, key)
                assert word not in key, (path.name, key)
        if path.suffix == ".json":
            assert "github.com" not in str(translations.get(PARALLEL_SENTENCE, "")), path.name


def test_a_banner_in_the_loop_without_rel_or_in_the_script_is_a_finding() -> None:
    """The self test of the banner scan: clean is clean, each fault one finding."""
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")

    assert scan_parallel_banner(template, script) == []
    assert len(scan_parallel_banner(template, script + f"\nshown('{PARALLEL_BANNER_ID}', true)\n")) == 1
    without_rel = template.replace(PARALLEL_LINK, PARALLEL_LINK.replace(' rel="noreferrer noopener"', ""))
    assert len(scan_parallel_banner(without_rel, script)) == 1
    always_shown = template.replace(PARALLEL_BANNER_OPEN, PARALLEL_BANNER_OPEN.replace(" hidden", " data-x"))
    assert len(scan_parallel_banner(always_shown, script)) == 1
    assert len(scan_parallel_banner(template.replace(f'id="{PARALLEL_BANNER_ID}"', 'id="x"'), script)) == 1
    # Moved in front of the loop it is still one banner, at the wrong place.
    start = template.index(PARALLEL_BANNER_OPEN)
    banner = template[start : template.index("</p>", start) + len("</p>")]
    moved = template.replace(banner, "").replace(BANNER_LOOP_OPEN, banner + BANNER_LOOP_OPEN, 1)
    assert len(scan_parallel_banner(moved, script)) == 1


def test_the_script_writes_the_limits_as_text_only() -> None:
    """POL-01 (d): the poll rewrites the two spans of each line through textContent."""
    script = SCRIPT.read_text(encoding="utf-8")
    body = re.search(r"\n  function limitsView \(limits\) \{\n(.*?)\n  \}\n", script, re.DOTALL)
    line = re.search(r"\n  function limitLine \(id, entry, sentence, format\) \{\n(.*?)\n  \}\n", script, re.DOTALL)

    assert body is not None
    assert line is not None
    assert "limitsView(view.limits)" in script
    for sentence in (*LIMIT_SENTENCES, LIMIT_PROFILE_SENTENCE):
        assert f"t('findling', '{sentence}')" in body.group(1), sentence
    for source in (body.group(1), line.group(1)):
        for writer in ("innerHTML", "outerHTML", "insertAdjacent", "createElement", "appendChild", "document.write"):
            assert writer not in source, writer
    assert "text(id + '-before', parts[0])" in line.group(1)
    assert "text(id + '-after', parts.slice(1).join(''))" in line.group(1)
    # The option names stay in the template; the script never writes one.
    for variable in LIMIT_VARIABLES:
        assert variable not in body.group(1), variable


# -- the backup pause of issue #37 (plan 41-06) -------------------------------

PAUSE_SENTENCES = (
    "Pause indexing",
    "Resume indexing",
    "Indexing is paused for a backup. Search keeps working.",
    "Pausing: the current batch finishes first. Start the backup when the status says paused.",
    "The pause state cannot be read yet, so indexing stays stopped.",
    "The backend does not know the pause yet. Update both apps to the same version.",
)

_PAUSE_FUNCTION = re.compile(r"\n  function pauseBlock \(view\) \{\n(.*?)\n  \}\n", re.DOTALL)
_PAUSE_SWITCH = re.compile(r"\n  function setupPause \(\) \{\n(.*?)\n  \}\n", re.DOTALL)


def test_the_pause_sentences_are_in_every_catalogue() -> None:
    """D-41-01, D-41-06: the six sentences of the pause in all sixteen files and five tables.

    Each one is used in admin.js through t('findling', ...), and each one has a
    row in exactly the six language documents (five until zh_TW joined), none in
    the catalogue overview.
    """
    script = SCRIPT.read_text(encoding="utf-8")
    for sentence in PAUSE_SENTENCES:
        assert f"t('findling', '{sentence}')" in script, sentence
        for path in L10N_CATALOGUES:
            assert sentence in catalogue_of(path), f"{path.name}: {sentence}"
        tables = [
            path.name
            for path in sorted(DOCS_DIR.glob("l10n-*.md"))
            if f"`{sentence}`" in path.read_text(encoding="utf-8")
        ]
        assert tables == [
            "l10n-chinese.md",
            "l10n-dutch.md",
            "l10n-french.md",
            "l10n-italian.md",
            "l10n-portuguese.md",
            "l10n-spanish.md",
        ], sentence


def test_the_pause_switch_posts_with_the_request_token() -> None:
    """T-41-25: the switch is a POST on admin/pause through send(), which carries the token."""
    script = SCRIPT.read_text(encoding="utf-8")
    assert "const ROUTE_PAUSE = 'admin/pause'" in script
    switch = _PAUSE_SWITCH.search(script)
    assert switch is not None, "the script has no setupPause function"
    assert "send(ROUTE_PAUSE, { paused: " in switch.group(1)
    send = re.search(r"\n  async function send \(path, payload\) \{\n(.*?)\n  \}\n", script, re.DOTALL)
    assert send is not None
    assert "method: 'POST'" in send.group(1)
    assert "requesttoken: " in send.group(1)
    # The switch and the state line are elements of the template.
    template = TEMPLATE.read_text(encoding="utf-8")
    assert 'id="findling-pause-toggle"' in template
    assert 'id="findling-pause-state"' in template


def test_the_pause_sentences_are_rendered_as_text() -> None:
    """T-41-27: the state is a word of a closed set, and its sentence reaches the page as text only."""
    script = SCRIPT.read_text(encoding="utf-8")
    block = _PAUSE_FUNCTION.search(script)
    switch = _PAUSE_SWITCH.search(script)
    assert block is not None, "the script has no pauseBlock function"
    assert switch is not None
    assert "pauseBlock(view)" in script
    for sentence in PAUSE_SENTENCES[2:]:
        assert f"t('findling', '{sentence}')" in block.group(1), sentence
    for source in (block.group(1), switch.group(1)):
        for writer in ("innerHTML", "outerHTML", "insertAdjacent", "createElement", "appendChild", "document.write"):
            assert writer not in source, writer
    # The text of the state line and of the switch goes through text(), which
    # is textContent, and never a value of the answer itself.
    assert "text('findling-pause-state', " in block.group(1)
    assert "text('findling-pause-toggle', " in block.group(1)
    assert "view.pause +" not in block.group(1)


#: The five counters of StorageService::shareIdentityStats, the only content of
#: coverage.shareIdentity (plan 43-23, A-5, T-43-71).
SHARE_IDENTITY_KEYS = ("parsed", "hashedVerified", "hashedUngrouped", "placeholder", "excluded")


def test_the_share_identity_counters_are_five_whole_numbers_and_no_sentence() -> None:
    """Plan 43-23 (OE-2 a, A-5): coverage.shareIdentity carries numbers only.

    The overview hands the counters of its one shareIdentities() call on as
    five whole numbers of nought or more; no host, share, root or login, and
    the page renders none of it (no new visible sentence). The positive
    control is that the same search finds the field in the view.
    """
    view = ADMIN_VIEW.read_text(encoding="utf-8")
    template = TEMPLATE.read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")

    assert "'shareIdentity' => self::shareIdentityCounters($shareIdentity)," in view
    counters = view[view.index("public static function shareIdentityCounters(") :]
    counters = counters[: counters.index("\n\t}\n")]
    for key in SHARE_IDENTITY_KEYS:
        assert f"'{key}'" in counters, key
    assert "is_int($value) && $value > 0 ? $value : 0" in counters
    assert "share" not in counters.replace("shareIdentityCounters", "").replace("$shareIdentity", "").lower()

    # One call per overview, the counters read right after it (43-22 note).
    assert view.count("->shareIdentities(") == 1
    assert view.count("->shareIdentityStats()") == 1
    shares = view[view.index("private function countingShares(") :]
    shares = shares[: shares.index("\n\t}\n")]
    assert (
        shares.index("->shareIdentities(")
        < shares.index("->shareIdentityStats()")
        < shares.index("->countingKeyGroups(")
    )

    for half in (template, script):
        assert "shareIdentity" not in half
        assert "hashedUngrouped" not in half


# The coloured sentences of the admin page and the colour token each of them is
# drawn in (UI-SPEC of phase 45: field error in the error text colour, a list
# with one or no slot left and the marking of an old folder entry in the warning
# text colour). Nextcloud's own settings.css colours every paragraph of a
# settings section with `.section p { color: var(--color-text-maxcontrast) }`
# (Nextcloud 34.0.3, read in the browser in the full test of plan 45-10), and
# a selector of one class loses against one class and one element: all three
# sentences rendered in the muted grey, the colour of the contract never showed.
COLOURED_SENTENCES: dict[str, str] = {
    "findling-rules__error": "--color-error-text",
    "findling-rules__slots--low": "--color-warning-text",
    "findling-rules__row-warning": "--color-warning-text",
}
SECTION_PARAGRAPH_SPECIFICITY = (0, 1, 1)


def selector_specificity(selector: str) -> tuple[int, int, int]:
    """Ids, classes with attributes and pseudo classes, elements of one plain CSS selector."""
    plain = re.sub(r"::[\w-]+", " x", selector)
    ids = len(re.findall(r"#[\w-]+", plain))
    classes = len(re.findall(r"\.[\w-]+|\[[^\]]*\]|:[\w-]+", plain))
    elements = len(re.findall(r"(?:^|[\s>+~])([a-zA-Z][\w-]*)", plain))
    return ids, classes, elements


def scan_stylesheet_for_outranked_colours(name: str, source: str) -> list[str]:
    """Findings: a coloured sentence whose colour rule loses against `.section p`."""
    without_comments = re.sub(r"/\*.*?\*/", "", source, flags=re.DOTALL)
    rules = [
        (match.group("selectors"), match.group("body"))
        for match in re.finditer(r"(?P<selectors>[^{}]+)\{(?P<body>[^{}]*)\}", without_comments)
    ]
    findings: list[str] = []
    for css_class, token in COLOURED_SENTENCES.items():
        best: tuple[int, int, int] | None = None
        for selectors, body in rules:
            if re.search(rf"(?<![\w-])color:\s*var\({re.escape(token)}\)", body) is None:
                continue
            for selector in (part.strip() for part in selectors.split(",")):
                if re.search(rf"\.{re.escape(css_class)}$", selector) is None:
                    continue
                score = selector_specificity(selector)
                best = score if best is None or score > best else best
        if best is None:
            findings.append(f"{name}: no rule draws .{css_class} in {token}")
        elif best <= SECTION_PARAGRAPH_SPECIFICITY:
            findings.append(
                f"{name}: .{css_class} is drawn in {token} by a selector of specificity {best}, "
                f"which .section p {SECTION_PARAGRAPH_SPECIFICITY} of Nextcloud outranks"
            )
    return findings


def test_the_coloured_sentences_outrank_the_muted_paragraphs_of_a_settings_section() -> None:
    """Finding of the full test 45-10: field errors, low slots and old entries showed grey.

    **What this gate does not prove.** It compares specificities with the one
    rule of Nextcloud that was seen winning; a later rule of the theme with a
    stronger selector would pass here, which is why the full test reads the
    computed colour of every coloured sentence in the browser.
    """
    assert scan_stylesheet_for_outranked_colours(STYLESHEET.name, STYLESHEET.read_text(encoding="utf-8")) == []
    # The specificity reader counts what it should.
    assert selector_specificity(".section p") == SECTION_PARAGRAPH_SPECIFICITY
    assert selector_specificity(".section .findling-rules__error") == (0, 2, 0)
    assert selector_specificity("#findling-rules .findling-rules__row-warning") == (1, 1, 0)
    # And it goes red on the shape the page shipped with, a single class each,
    # and on a rule that forgot the colour; green on two classes.
    single = "".join(
        f".{css_class} {{\n\tcolor: var({token});\n}}\n" for css_class, token in COLOURED_SENTENCES.items()
    )
    assert len(scan_stylesheet_for_outranked_colours("sample.css", single)) == len(COLOURED_SENTENCES)
    two = single.replace("\n.", "\n.section .").replace(
        ".findling-rules__error {", ".section .findling-rules__error {", 1
    )
    assert scan_stylesheet_for_outranked_colours("sample.css", two) == []
    assert len(scan_stylesheet_for_outranked_colours("sample.css", two.replace("--color-error-text", "--x"))) == 1


# Finding V-45-10-07 of the joint acceptance 45-10 (owner: fix it): the remedy
# under a group of the error list stayed on one line, about 3800 px wide, and
# the settings page scrolled sideways at every width. server.css of Nextcloud
# sets `table { white-space: nowrap }`, which every cell, paragraph and button
# of the table inherits; overflow-wrap cannot break a line that may not wrap.
# Once the table wraps, the verdict chip of a row inherits the
# overflow-wrap: anywhere of its cell and broke mid-word at 375 px
# ("Übersp" / "rungen"), so the chip keeps its word whole on its own. The
# count and the state column shrink to their content, so the label gets the
# rest of the row and a long word such as "reconnaissable" fits whole at
# 375 px; overflow-wrap stays the safety net below that.
WRAPPING_RULES: tuple[tuple[str, str, str], ...] = (
    (r"(?:table)?\.findling-errors", "white-space", "normal"),
    (r"\.findling-errors \.findling-chip", "white-space", "nowrap"),
    (r"\.findling-errors__count", "width", "1%"),
    (r"\.findling-errors__state", "width", "1%"),
    (r"\.findling-errors th", "hyphens", "auto"),
    # A shrunk column takes the narrowest width of its head, so the heads keep
    # their single word whole ("Fichiers" stood one letter per line at 375 px).
    (r"\.findling-errors thead th", "white-space", "nowrap"),
    # On a phone the cells take half the inline padding, which leaves the label
    # room for "reconnaissable" at 375 px (read inside the media rule below).
    (r"\.findling-errors td", "padding-inline", r"calc\(var\(--default-grid-baseline\) \* 2\)"),
)
NARROW_ERROR_LIST = re.compile(
    r"@media \(max-width: 512px\) \{\s*\.findling-errors th,\s*\.findling-errors td \{"
    r"\s*padding-inline: calc\(var\(--default-grid-baseline\) \* 2\);\s*\}\s*\}"
)


def scan_stylesheet_for_unwrapped_tables(name: str, source: str) -> list[str]:
    """Findings: the error list keeps the nowrap of Nextcloud, or its chip breaks mid-word."""
    without_comments = re.sub(r"/\*.*?\*/", "", source, flags=re.DOTALL)
    rules = [
        (match.group("selectors"), match.group("body"))
        for match in re.finditer(r"(?P<selectors>[^{}]+)\{(?P<body>[^{}]*)\}", without_comments)
    ]
    findings: list[str] = []
    for selector, prop, value in WRAPPING_RULES:
        declared = any(
            re.search(rf"(?<![\w-]){prop}:\s*{value}\s*(?:;|$)", body) is not None
            for selectors, body in rules
            if any(re.fullmatch(selector, part.strip()) is not None for part in selectors.split(","))
        )
        if not declared:
            findings.append(f"{name}: no rule {selector} sets {prop}: {value} against server.css of Nextcloud")
    return findings


def test_the_error_list_wraps_its_long_sentences_against_the_nowrap_of_every_table() -> None:
    """Finding V-45-10-07: the table itself resets white-space, so all of it wraps.

    **What this gate does not prove.** It reads the stylesheet, not the page;
    the joint acceptance checks in the browser that the settings page does not
    scroll sideways at 1280 and at 375.
    """
    assert scan_stylesheet_for_unwrapped_tables(STYLESHEET.name, STYLESHEET.read_text(encoding="utf-8")) == []
    # The half padding holds on a phone only, the wide page keeps the full one.
    assert NARROW_ERROR_LIST.search(re.sub(r"/\*.*?\*/", "", STYLESHEET.read_text(encoding="utf-8"), flags=re.DOTALL))
    # The two narrow columns carry the classes the rules size.
    template = TEMPLATE.read_text(encoding="utf-8")
    assert 'class="findling-errors__count"' in template
    assert re.search(r'<td class="findling-errors__state">\s*<span class="findling-chip', template) is not None
    # Red on the shape the page shipped with (every rule missing), on a reset
    # that sits on a cell only or is commented out, and on a fixed table whose
    # chip may break; green with both rules.
    shipped = ".findling-errors {\n\twidth: 100%;\n}\n.findling-errors td {\n\toverflow-wrap: anywhere;\n}\n"
    assert len(scan_stylesheet_for_unwrapped_tables("sample.css", shipped)) == len(WRAPPING_RULES)
    chip = (
        ".findling-errors .findling-chip {\n\twhite-space: nowrap;\n}\n"
        ".findling-errors__count,\n.findling-errors__state {\n\twidth: 1%;\n}\n"
        ".findling-errors th,\n.findling-errors td {\n\thyphens: auto;\n}\n"
        ".findling-errors thead th {\n\twhite-space: nowrap;\n}\n"
        ".findling-errors td {\n\tpadding-inline: calc(var(--default-grid-baseline) * 2);\n}\n"
    )
    on_a_cell = shipped + chip + ".findling-errors__detail td {\n\twhite-space: normal;\n}\n"
    assert len(scan_stylesheet_for_unwrapped_tables("sample.css", on_a_cell)) == 1
    commented = shipped.replace("width: 100%;", "width: 100%;\n\t/* white-space: normal; */") + chip
    assert len(scan_stylesheet_for_unwrapped_tables("sample.css", commented)) == 1
    table_only = shipped.replace("width: 100%;", "width: 100%;\n\twhite-space: normal;")
    assert len(scan_stylesheet_for_unwrapped_tables("sample.css", table_only)) == len(WRAPPING_RULES) - 1
    assert scan_stylesheet_for_unwrapped_tables("sample.css", table_only + chip) == []


# Finding I-45-10-08 (plan 46-03, owner decision "Entscheid Layout 46-03" = A):
# at 320 px the column of the state, a chip that never wraps, took the width
# of the reason, and a browser without a hyphenation dictionary broke words
# such as "Nutz|er" in the middle. Below 360 px the state column goes and a
# second copy of the chip stands in the row header under the reason; above it
# that copy goes. Exactly one of the two is rendered at any width, so the state
# stands once in the accessibility tree, and the count keeps its one id.
NARROW_STATE_MEDIA = "@media (max-width: 359px)"
NARROW_STATE_HIDDEN = (".findling-errors thead th:last-child", ".findling-errors__state")
NARROW_STATE_COPY = ".findling-errors__state-narrow"
NARROW_STATE_TEMPLATE = re.compile(
    r'<th scope="row" class="findling-errors__label">.*?'
    r'<span class="findling-errors__state-narrow">\s*'
    r'<span class="findling-chip findling-chip--<\?php p\(\$chipKind\); \?>">.*?'
    r"<\?php p\(\$chipLabel\); \?>.*?</th>",
    re.DOTALL,
)
TABLE_PART = re.compile(r"(?:^|[\s,>])(?:table|tr|th|td)(?:[\s,:.\[{]|$)")


def css_rules(css: str) -> list[tuple[str, str, str]]:
    """(media, selector, body) of every rule, comments removed, one level of @media."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)
    rules: list[tuple[str, str, str]] = []
    position = 0
    while True:
        brace = css.find("{", position)
        if brace == -1:
            return rules
        head = css[position:brace].strip()
        if head.startswith("@media"):
            depth = 1
            cursor = brace + 1
            while depth and cursor < len(css):
                depth += {"{": 1, "}": -1}.get(css[cursor], 0)
                cursor += 1
            inner = css[brace + 1 : cursor - 1]
            rules.extend((head, selector, body) for _, selector, body in css_rules(inner))
            position = cursor
            continue
        close = css.find("}", brace)
        rules.append(("", head, css[brace + 1 : close]))
        position = close + 1


def narrow_state_findings(css: str, template: str) -> list[str]:
    """What keeps the error list from putting the state under the reason below 360 px."""
    findings: list[str] = []
    rules = css_rules(css)
    hidden_below = [s for m, s, b in rules if m == NARROW_STATE_MEDIA and re.search(r"display:\s*none", b)]
    shown_below = [s for m, s, b in rules if m == NARROW_STATE_MEDIA and re.search(r"display:\s*block", b)]
    hidden_always = [s for m, s, b in rules if m == "" and re.search(r"display:\s*none", b)]
    for selector in NARROW_STATE_HIDDEN:
        if not any(selector in group for group in hidden_below):
            findings.append(f"{selector} is not hidden below 360 px")
    if not any(NARROW_STATE_COPY in group for group in shown_below):
        findings.append(f"{NARROW_STATE_COPY} is not shown below 360 px")
    if not any(group.strip() == NARROW_STATE_COPY for group in hidden_always):
        findings.append(f"{NARROW_STATE_COPY} is not hidden from 360 px on")
    for media, selector, body in rules:
        if "findling-errors" not in selector or not re.search(r"display:\s*(?:block|grid|flex)", body):
            continue
        for part in selector.split(","):
            last = part.strip().split()[-1] if part.strip() else ""
            if TABLE_PART.search(" " + last) and not last.startswith("."):
                findings.append(f"{part.strip()} {media}: a table part loses its table display")
    if NARROW_STATE_TEMPLATE.search(template) is None:
        findings.append("the row header carries no second chip from the same $chip() values")
    if template.count('id="findling-errors-count-') != 1:
        findings.append("the count of a group is not one element with one id")
    return findings


def test_the_error_list_puts_the_state_under_the_reason_below_360_px() -> None:
    """ADM-05: one chip per width, the state column gone below 360 px, table parts stay table parts."""
    assert narrow_state_findings(STYLESHEET.read_text(encoding="utf-8"), TEMPLATE.read_text(encoding="utf-8")) == []


def test_the_narrow_state_gate_sees_1_7_0_a_block_cell_and_a_second_id() -> None:
    """Positive control: the shipped sheet, a cell made a block and a second count id are findings."""
    css = STYLESHEET.read_text(encoding="utf-8")
    template = TEMPLATE.read_text(encoding="utf-8")
    shipped = re.sub(r"@media \(max-width: 359px\) \{.*?\n\}\n", "", css, flags=re.DOTALL)
    assert len(narrow_state_findings(shipped, template)) >= 3
    if narrow_state_findings(css, template):
        pytest.skip("the gate above is red already")
    block_cell = css + "\n@media (max-width: 359px) {\n\t.findling-errors td {\n\t\tdisplay: block;\n\t}\n}\n"
    assert len(narrow_state_findings(block_cell, template)) == 1
    second_id = template.replace(
        '<td class="findling-errors__count" id="findling-errors-count-',
        '<td class="x" id="findling-errors-count-a"></td><td class="findling-errors__count" id="findling-errors-count-',
        1,
    )
    assert narrow_state_findings(css, second_id) == ["the count of a group is not one element with one id"]


# Finding V-45-10-05 of the full test 45-10 (owner "Ok" 2026-11-25 17:23 UTC,
# option a): a number directly in front of a plural noun read "1 files could
# not be read" and "also removes 1 already indexed documents" in every language
# (in French also at 0). A sentence that counts a noun goes through n() or
# $l->n with a singular and a plural form; a plain t() may only carry such a
# figure where it can never be one, and that sentence is named below with its
# reason. "x of y <noun>" keeps the plural of the whole and is not judged here.
COUNTED_NOUN = re.compile(
    r"(?<!%s of )(?<!\$s of )(?<![0-9] of )%(?:\d\$)?[sn] (?:[a-z-]+ ){0,2}?"
    r"(?:files|documents|pages|entries|folders|patterns|storages|slots|users|chunks|minutes|hours|days)\b"
)
PLAIN_TRANSLATION_CALL = re.compile(r"(?:\bt\('findling',\s*|\$l->t\()'((?:[^'\\]|\\.)*)'")
COUNTED_NOUN_EXCEPTIONS: dict[str, str] = {
    "At most %s folders can be excluded.": "the bound of the list, a constant of 64",
    "At most %s patterns are allowed.": "the bound of the list, a constant of 32",
    "OCR with %s slots": "the label of two slots and more, one slot has a sentence of its own",
}
COUNTED_NOUN_SOURCES = (SCRIPT, TEMPLATE, PAGE_SCRIPT, PAGE_TEMPLATE, REPO_ROOT / "php" / "js" / "unified-search.js")


def scan_for_counted_nouns_without_plural(name: str, source: str) -> list[str]:
    """Findings: a plain translation whose number stands right before a plural noun."""
    return [
        f"{name}: {match.group(1)!r} counts a noun without a singular form, use n() or $l->n"
        for match in PLAIN_TRANSLATION_CALL.finditer(source)
        if match.group(1) not in COUNTED_NOUN_EXCEPTIONS and COUNTED_NOUN.search(match.group(1)) is not None
    ]


def test_no_number_stands_before_a_plural_noun_without_a_singular_form() -> None:
    """Finding V-45-10-05: every counted noun of the pages has its singular.

    **What this gate does not prove.** It reads the English source strings and
    knows the nouns of this app; a translation that drops the singular form in
    one catalogue is held by the placeholder and plural gates of the catalogues.
    """
    findings = [
        finding
        for path in COUNTED_NOUN_SOURCES
        for finding in scan_for_counted_nouns_without_plural(path.name, path.read_text(encoding="utf-8"))
    ]
    assert findings == []
    # The exceptions are still in the sources, so none of them is a dead entry.
    sources = "".join(path.read_text(encoding="utf-8") for path in COUNTED_NOUN_SOURCES)
    for sentence in COUNTED_NOUN_EXCEPTIONS:
        assert f"'{sentence}'" in sources, sentence
    # Positive controls: the shapes of the finding go red, the ratio and n() stay green.
    dirty = (
        "t('findling', '%s files could not be read.')\n"
        "$l->t('Excluding %1$s also removes %2$s already indexed documents.', [$a, $b])\n"
        "t('findling', 'Re-embedding of %s documents.')\n"
    )
    assert len(scan_for_counted_nouns_without_plural("sample.js", dirty)) == 3
    clean = (
        "t('findling', '%1$s of %2$s indexable files are searchable')\n"
        "n('findling', '%s file could not be read.', '%s files could not be read.', count)\n"
        "$l->n('%s file is searchable.', '%s files are searchable.', $count, [$shown])\n"
    )
    assert scan_for_counted_nouns_without_plural("sample.js", clean) == []


# The second half of V-45-10-05, found live in the full test 45-10: Nextcloud's
# $l->n picks the form only through %n (L10NString hands the count to the
# translator only when the forms carry %n); without it vsprintf got both forms
# at once and the admin page answered 500 while every gate above stayed green.
SERVER_PLURAL_CALL = re.compile(r"\$l->n\(\s*'((?:[^'\\]|\\.)*)'\s*,\s*'((?:[^'\\]|\\.)*)'")
FIRST_DIRECTIVE = re.compile(r"%(?:\d\$)?[sdn]")


def scan_server_plurals_without_count(name: str, source: str) -> list[str]:
    """Findings: a $l->n call whose singular or plural carries no %n."""
    return [
        f"{name}: $l->n({singular!r}, ...) has no %n in both forms, Nextcloud cannot pick the form"
        for singular, plural in SERVER_PLURAL_CALL.findall(source)
        if "%n" not in singular or "%n" not in plural
    ]


def scan_counted_forms(name: str, catalogue: Mapping[str, str | list[str]]) -> list[str]:
    """Findings: a plural key with %n whose form lacks %n or puts another directive first.

    The template and the script swap the first standalone run of the count's
    digits for the figure of the locale (helper counted), which holds only while
    %n is the first directive of every form.
    """
    findings: list[str] = []
    for key, value in catalogue.items():
        if not isinstance(value, list) or "%n" not in key:
            continue
        for index, form in enumerate(value):
            first = FIRST_DIRECTIVE.search(form)
            if first is None or first.group(0) != "%n":
                findings.append(f"{name}: {key[:60]!r} form {index} does not start its directives with %n")
    return findings


def test_every_server_plural_carries_its_count_as_the_first_directive() -> None:
    template = TEMPLATE.read_text(encoding="utf-8")
    assert scan_server_plurals_without_count(TEMPLATE.name, template) == []
    assert len(SERVER_PLURAL_CALL.findall(template)) == template.count("$l->n(")
    findings = [finding for path in L10N_CATALOGUES for finding in scan_counted_forms(path.name, catalogue_of(path))]
    assert findings == []
    # Positive controls: the shape that answered 500, a form that lost its %n
    # and a form that puts another figure first go red.
    assert len(scan_server_plurals_without_count("sample.php", "$l->n('%s file', '%s files', $n, [$c])")) == 1
    assert scan_server_plurals_without_count("sample.php", "$l->n('%n file', '%n files', $n)") == []
    bad: dict[str, str | list[str]] = {
        "_%n file, %2$s with OCR._::_%n files, %2$s of them need OCR._": ["%2$s, %n Datei", "%n Dateien, %2$s"],
        "_%n day_::_%n days_": ["ein Tag", "%n Tage"],
    }
    assert len(scan_counted_forms("sample.json", bad)) == 2
