# The Snowball analysis chains

This page describes the analysis chains of the five languages that come out of
one factory: Spanish, Italian, Dutch, Portuguese and, because it is the same
factory, English. German is the reasoned exception and has a page of its own in
`docs/german-analyzer.md`: it carries a compound splitter and no folding filter,
and neither of those decisions survives being copied here. Czech, available since
1.5.0, is the second exception: tantivy carries no Czech stemmer, so its chain
has none and comes out of a factory of its own, described in the section
"Czech" below. Chinese (issue #53) is the third: it does not inflect, writes no
spaces between words and gets a chain that cuts one token per Han character,
described in the section "Chinese" below.

Everything below was measured rather than reasoned about. The run is
`docs/measurements/2026-09-analyseketten/` of 2026-09-23, rerun on 2026-09-24
after one Italian inflection family entered the fixture (section 9 of that
report), and every number on this page can be traced to a line of
`docs/measurements/2026-09-analyseketten/rohdaten/kennzahlen.txt`, except in the
sections "Czech" and "Chinese", which name the runs their numbers come from.

## Switching a language on, and when it takes effect

`FINDLING_LANGUAGES` takes a comma separated list out of `de`, `en`, `es`, `it`,
`nl`, `pt`, since 1.5.0 `cs`, and since issue #53 `zh`, and the factory setting
is `de,en`. Since plan
18-02 the value is filtered against the set this build has a body field and a
chain for, so all eight codes are real choices and none of them falls out in
silence. The order you type
does not matter: the resolved set is always in schema field order, so `es,de` and
`de,es` are the same setting and neither of them rebuilds an index the other one
would have left alone. An empty or unknown value keeps `de,en` and logs a warning
that names the variable and never its value.

Two things are worth knowing before the variable is touched.

**The change takes effect when the container restarts, not when the value is
saved.** `findling.config.settings()` is resolved once per process and cached,
and the drift check that starts the rebuild sits in the start path of the poller.
A running container therefore keeps working on the set it started with. This is
the same behaviour every other `FINDLING_` variable has, it is not a defect, and
it is written here so that an admin who edits the value and watches nothing
happen knows that the restart is the missing step and not a broken setting.

**The upgrade to 1.3.0 leaves an unchanged installation alone, with one named
gap.** Since 2026-09-24 the language set is a version mark of its own (owner
decision E-17-4 option a). An installation coming from 1.2.0 carries no such
mark yet, and its absence is read as the pair `de,en` rather than as a
difference, because no release up to 1.2.0 could build a body field outside that
pair. So an installation on the factory setting and an installation pinned to
`de` both upgrade without a rebuild, while switching `es`, `it`, `nl` or `pt` on
is a difference and starts one. The gap this leaves open on purpose: an
installation running `de` alone that switches `en` on at the same upgrade gets no
rebuild either, because `de,en` is still inside the pair. That is the behaviour
of 1.2.0, where no mark exists at all, so nothing gets worse; it closes itself
the first time any other mark moves, because the first stamp writes the language
mark and from then on it is compared like every other one.

**The schema mark of an unchanged installation stays at 1, and that is the
upgrade working.** The tantivy schema went from nine fields to thirteen with
1.3.0, so `findling.config.SCHEMA_VERSION` became 2 (it is 4 today, after the
steps for Czech and Chinese described in their sections), while the mark in the state
database of an installation that upgraded still says 1. It says the truth: the
directory on disk was written under the old layout, the container reads that
layout back when it opens the index, and the mark is rewritten only once a
rebuild has really produced a new directory. Every field a search names exists
in both layouts, so nothing is lost in the meantime, and the four body fields
the old layout lacks stay empty until a language outside `de,en` is switched on,
which is a difference of the language mark and starts the rebuild by itself. A
container that treated the stored 1 as a difference would raise the reindex
banner on every installation in the field and read every document again for
nothing; since 2026-09-24 it does not (`findling.store.repo._schema_is_legacy`).
The mark moves to 2 at the end of the rebuild and at no earlier moment, so an
admin who sees 1 on the status page after an upgrade is looking at an
installation that was left alone, not at one that failed to migrate.

**The body languages and the OCR languages are two settings, and they are set
separately.** `FINDLING_LANGUAGES` decides which analysis chains an index
carries: `de`, `en`, `es`, `it`, `nl`, `pt`, `cs`, `zh`, factory setting `de,en`.
`FINDLING_OCR_LANGUAGES` decides which models tesseract loads when it reads a
scan: `deu`, `eng`, `fra`, `spa`, `ita`, `nld`, `por`, `dan`, `est`, `ces`,
`chi_tra`, factory setting `deu+eng+fra`. Neither follows the other, and that is deliberate: an
instance with born digital Spanish documents needs the Spanish chain and no
Spanish scanner, and an instance that scans French post needs the French scanner
while French has no chain in this build at all.

**French has no full text analysis chain for document text.** There is no
`body_fr` field, so French document text is analysed by the chains that are
switched on and never by a French one: no French stemming, no French stop
words. The French scanner makes a French scan readable, and it does not make
French a search language. This is the fourth entry of the known limitations
short list below.

The combination that goes wrong quietly is the other one: a body language whose
scanner is missing. Tesseract does not refuse a page in a language it was not
asked for, it reads it with the wrong model and returns plausible looking
rubbish, and that rubbish is extracted, indexed and searchable while nothing
says the document was never readable. Since 2026-09-24 the container says one
line about it at startup, it names the count and not the codes, and it refuses
nothing: an instance without scans is not broken by the combination. The names
of the uncovered languages are on the admin page.

Switching Spanish on therefore means two variables, not one:
`FINDLING_LANGUAGES=de,en,es` and `FINDLING_OCR_LANGUAGES=deu+eng+spa`. Every
additional OCR language loads another traineddata and makes every scanned page
slower, so the list stays as short as the documents on that instance allow.

**`body_de` is stored whatever the set says.** It is the only stored copy of the
extracted text in the whole system and the snippet generator cuts out of it, so
an instance running on `es` alone still writes it. Being stored and being
analysed by the German chain are two properties of that one field, and only the
second one follows the language set.

**The index directory may not be a symbolic link.** Laying the index on a bigger
volume is a legitimate thing to do, and the way to do it is
`APP_PERSISTENT_STORAGE`, which points the whole volume of the container at that
disk. A symbolic link under the name `index` is the other way, and since
2026-09-24 the rebuild refuses it and says so in one line instead of running.
Three things go wrong on a linked directory and none of them can be repaired
from inside the run: the space check measures the file system the link points
at while the second directory is created next to the link, so it checks the
wrong disk; the swap renames the link out of the way and puts a real directory
in its place, so the index moves onto the parent volume without anybody asking;
and the removal behind the swap refuses a link outright, so the version marks
are never written and the whole run starts again at every container start. The
refusal costs the new chains until the link is replaced; nothing is created,
nothing is renamed and the search goes on answering out of the directory that is
there.

## What a question searches

A search line without a field name runs against the body fields of the languages
the index directory carries in its own stored language mark, and against the file
name and the title. Which fields those are and what each of them weighs is one
value, a `FieldPlan`, and `findling.api.resources.field_plan_for` computes it once
per opening of the reading half out of exactly two marks of that directory.

Four things are worth knowing about that.

**The mark of the directory decides, not the variable of the container.**
`FINDLING_LANGUAGES` is the wish of the container that happens to be running, the
`languages` mark is what the directory was really built with, and a question can
only be answered out of what was written. The two differ for as long as a rebuild
takes: whoever switches a language on searches in it once the rebuild is through
and not a moment earlier. That is not a delay somebody forgot to remove. It is
the only reading that cannot name a field the index does not carry, and naming a
field the index does not carry is the `ValueError` that leaves the search bar of
a live installation empty (measurement M-1 of the phase 19 research).

**The field list hangs on `schema_version`, and that gate falls closed.** If the
schema mark of the directory does not stand on a generation this code can query
(2 and 3 since 1.5.0, 2, 3 and 4 since issue #53,
`findling.api.resources.QUERYABLE_SCHEMA_GENERATIONS`), a
question searches exactly the fields every release up to 1.2.0 carried:
`body_de`, `body_en`, the file name and the title, held as
`findling.query.rewrite.LEGACY_PLAN`. Anything that is not literally one of those
two marks is read that way, which covers an absent mark, the intermediate `1` of every
installation that has not rebuilt yet, and any generation this code has never
seen. A state that cannot be read is no permission. Behind the marks the same
gate stands a second time: one `doc_freq(field, "")` per body field asks the
directory itself whether the field the mark promises is really in it, and one
field that raises drops the whole plan back to the legacy one, because half a
plan is not a plan. A `state.db` restored from a backup next to an older index
directory is exactly the shape that probe is there for.

**There is no language detection, neither of the document nor of the question.**
The field plan is the reason none is needed: the question runs through all active
fields and each of them analyses it with its own chain, so a Spanish word meets
the Spanish chain without anybody having to decide that it is Spanish. What
orders the results is the field boost, `body_de` 1.0, `body_en` 0.8 and the other
languages of this build, Czech included, 0.6, so the new chains rank below
English rather than beside it. The absence is structural rather than a matter of discipline:
`field_plan_for` takes no search text in any shape, so a detector is not
forbidden here, it has nothing to attach to
(`backend/tests/test_no_language_detection.py`).

**A question of one word is answered out of the word index alone.** The search is
hybrid, and `findling.api.search` builds no vector half for a single word at all
(`lexical_only`, the one term rule of plan 06.1-20). Two things follow. A one
word question shows the plain field behaviour described above, while a longer one
shows the fused behaviour of both halves. And the before and after proof of the
upgrade path rests on exactly that condition: the CI step that asks `alemanes`
against a Spanish document and demands nothing before the rebuild and one hit
after it is a statement about body fields only while the question stays one word.
With two words the vector half joins in, the Spanish document is a near neighbour
of the question whatever the fields say, measured at 68 to 77 on the int8 L2
scale against an upper bound of 86.5
(`docs/measurements/2026-09-06-vektordistanzen`), and the proof would turn into a
statement about distances without saying so.

## The supplement list

The built in Snowball stop word lists compare strings exactly and they carry
real accents. The chain folds before it filters, so once the fold has run, an
accented entry never matches again and the flat form it folded into stands in no
list at all. The supplement closes that hole, and nothing else.

| Property | Value |
|---|---|
| Source | `quickwit-oss/tantivy`, tag 0.26.2, `src/tokenizer/stop_word_filter/stopwords.rs` |
| Licence of the source | BSD-3-Clause |
| Generated by | `scripts/dev/stopword_supplement.py`, never edited by hand |
| Shipped in | `backend/src/findling/index/stopwords.py`, as `FOLDED_STOPWORDS` |
| Built in list sizes of that tag | spanish 308, italian 279, portuguese 203, dutch 101, together 891 |

| Language | Supplement entries |
|---|---:|
| Spanish | 77 |
| Italian | 10 |
| Portuguese | 30 |
| Dutch | 0 |
| English | 0 |
| **Together** | **117** |

SHA-256 of the flattened list, in sorted language order:
`d056d4597f989c7e03113c529c92cef980254f72c4d4e5deace4588ea033311a`.

**This digest is not a version mark and it may never become one.** It describes
the supplement and it lives in `backend/tests/test_language_analyzers.py` as
`FOLDED_SUPPLEMENT_SHA256`. It must not reach `expected_versions()` of
`findling.index.open`: there it would be a sixth mark, a sixth mark exists on no
installation in the field, and `Store.version_mismatch` reads a missing mark as
a difference. Every stock installation would then reindex, measured at 19 h 20
min, for a constant that changes the tokenisation of no index already written.

Dutch and English have no accented entry in their built in list, so their
supplement is empty, and an empty `custom_stopword` filter is measured to be a
no-op over thirteen test words. That is the reason one factory can serve English
without moving the English tokenisation by a single byte.

## Measured numbers

Measured on 2026-09-23 and rerun on 2026-09-24 with
`scripts/dev/measure_chains.sh`, which runs `scripts/dev/chain_probe.py`. The
Italian row and the totals are the ones of the rerun; every other number is the
one of 2026-09-23, unmoved. No container is involved: all four Snowball stop
word lists and all four stemmers are compiled into tantivy, so `uv run` from
`backend/` is the whole harness. The full report is in
`docs/measurements/2026-09-analyseketten/`.

The metric counts form families. For every lemma, all spellings a human may type
or a document may carry, accented and flat, singular and plural, and counted are
the ordered pairs (typed form, form in the document) that share at least one
term. One hundred percent means every spelling finds every other one.

| Language | Families | Ordered pairs | `fold early` (A+) | `fold late` (C+) |
|---|---:|---:|---:|---:|
| es | 20 | 208 | **174** | 178 |
| it | 15 | 60 | **60** | 58 |
| nl | 13 | 81 | **57** | 57 |
| pt | 18 | 228 | **180** | 174 |
| **Together** | **66** | **577** | **471** | **467** |

Stop word leaks, counted as words of the built in list that still produce a term,
accented spelling and flat spelling separately:

| Language | Shipped chain (A+) | Same chain without the supplement (A) |
|---|---|---|
| es | **0 / 0** | 77 / 77 |
| it | **0 / 0** | 10 / 10 |
| nl | **0 / 0** | 0 / 0 |
| pt | **0 / 0** | 30 / 30 |

The supplement is therefore not a nicety. Without it, 117 published stop words
stand in the index as ordinary terms, in both spellings, and that is the one
result of the measurement that needed no trade-off at all.

Two numbers of phase 19 belong here as well. They come out of runs of their own,
so each of them carries its own date and its own harness.

**The boost at which the ranking turns over: 0.81.** Measured on 2026-09-24
against tantivy 0.26.2 by the ranking probe
`backend/tests/test_field_plan_ranking.py`, a sweep over 101 values on a real
index of three documents with six filled body fields. Below that value the better
English hit stays in front of a document that meets the same question through
three additional chains; from it on the ranking turns over. The shipped weight of
the four new body fields is 0.6, so it stands 0.21 below the measured edge, which
is why plan 19-04 moved no weight. The figure is the input for the
`disjunction_max` decision of phase 22 (MESS-09), and it is worth exactly what it
says and no more: tantivy adds the field contributions up (measurement M-3 of the
phase 19 research), so a boost damps a multi field hit and never removes it, and
an index with more filled body fields moves the edge.

**The same question on real data: per word `disjunction_max` against the sum.**
Measured on 2026-09-26 on the v1.3 measurement box, after the rebuild to six body
fields, by `98d-dismax-probe.py` inside the product container: 60 questions (10
fixed terms, 10 language cases, 40 drawn out of the load corpus), a plan of eight
fields, depth 100, five repetitions per question and form. Every rank figure is
taken against the legacy plan (`body_de`, `body_en`, file name, title), and the
hit set was the same under every form. Where the 0.81 above is a property of a
three document probe, this is the stock of a real installation, 52,137 files.

| Median over all questions | sum (shipped) | dismax, tie 0.0 | dismax, tie 0.1 |
|---|---:|---:|---:|
| RBO@10 against the legacy plan | 0.9531 | 0.8399 | 0.9633 |
| of which one word | 0.9720 | 0.8745 | 0.9849 |
| of which several words | 0.8805 | 0.8297 | 0.9040 |
| overlap@10 against the legacy plan | 1.0000 | 0.9000 | 1.0000 |
| lexical latency, ms | 4.7667 | 4.2832 | 4.7697 |

The legacy plan itself answered in 3.8983 ms. Raw data, the rule and its
application are in `docs/measurements/2026-09-v13-messung/`, section 6.10 of its
README, and the raw file is `rohdaten/98d-dismax-probe.txt`.

**disjunction_max was measured and rejected on 2026-09-26.** The rule was fixed
by the owner before the box started (`skripte/00-ablauf.md` of that measurement,
section 6, question 3): dismax only if, for tie 0.0 or tie 0.1, the median RBO@10
against the legacy plan lies at least 0.05 above the one of the sum, no language
case ranks its own file worse, and the median latency stays at or below 1.20
times the one of the sum. Neither tie value meets the first condition: tie 0.0
lies 0.1132 below the sum and tie 0.1 only 0.0102 above it. The other two
conditions hold for both (no own file ranks worse, latency 0.90 and 1.00 times
the sum). A search line therefore keeps running through one
`parse_query_lenient` over all fields of the plan, with the field contributions
added up as described above, and `findling.query.rewrite` is unchanged. One
observation belongs next to the verdict without moving it: at 0.9531 the sum
already stands so close to the legacy plan that the threshold of 1.0031 lay
above the largest value an RBO can take. Any other rule would be a new decision
before a new measurement.

**The cost of the field plan: one `read_meta()` plus one `doc_freq` probe per
body field, at 0.26 us a call.** Measurement M-2 of the phase 19 research,
2026-09-24, 20000 runs against tantivy 0.26.2, next to 2.26 us for
`parse_query_lenient` on the same index. It is paid once per opening of the
reading half and never once per question, which is the whole reason the field
plan hangs on `ReadSide` and carries no cache of its own.

## The filter order

```text
simple -> lowercase -> ascii_fold -> stopword(lang)
       -> custom_stopword(folded) -> remove_long(48) -> stemmer(lang)
```

| Position | Filter | Why exactly here |
|---|---|---|
| 1 | `lowercase` | Everything after it compares strings exactly, and both stop word lists are lowercase |
| 2 | `ascii_fold` | In front of the stop word list and thereby in front of the stemmer. Measured 471 of 577 ordered pairs against 467 for a late fold, and it is the only position that is tight in both spellings |
| 3 | `stopword(lang)` | The built in Snowball list of the language, which compares exactly and carries real accents |
| 4 | `custom_stopword(folded)` | Directly behind it, because the fold has just made the built in list miss its own accented entries. Without it 77 Spanish, 10 Italian and 30 Portuguese stop words reach the index |
| 5 | `remove_long(48)` | The same limit as every other chain. Nothing splits here, so there is no splitter it would have to stand behind |
| 6 | `stemmer(lang)` | Last, as in every chain of this project |

**Why these four chains fold at all, and why at the front.** The German chain has
no folding filter, because the German Snowball stemmer folds umlauts and sharp s
by itself and because folding would devalue the constituent list. Spanish,
Italian, Dutch and Portuguese are the opposite case: their stemmers do not fold,
so without the filter the accented and the flat spelling of the same word become
two terms, and a user who does not type accents finds nothing. The product also
reads OCR, and a scan that lost its accents is a document that has to remain
findable under the correct spelling.

The alternative was measured and it is `fold late`, the chain that folds behind
the stemmer. It wins in Spanish by 4 of 208 ordered pairs, 1.9 points, and in a
second independent Spanish sample by 4 of 137, 2.9 points. It loses in Italian by
2 of 56, in Portuguese by 6 of 228, and it is level in Dutch. Four reasons
decided the uniform chain against that small Spanish lead:

1. The Spanish lead rests on exactly one word class, the accented Snowball
   ending, and the orphan does not disappear under either chain. It only moves:
   with `fold early` the correctly spelled plural is the orphan, with `fold late`
   the flatly typed singular.
2. `fold early` is the shape of the already shipped English chain, so one factory
   serves five languages instead of two factories with opposite orders.
3. The product reads OCR, and `fold late` gives up exactly the direction a scan
   needs.
4. `fold late` writes terms into the index that no question can reach. Measured
   on `één`: the shipped chain drops the word, the late fold stores `een` while
   the same query falls as a stop word on the question side.

Two candidates were measured and dropped. Folding twice, once in front and once
behind the stemmer, is token for token identical with the shipped chain in every
language and every word, so the second fold is dead weight. Folding between the
stop word filter and the stemmer scores the same as the shipped chain in the
family metric and differs only on the Dutch stress accents, where it is the
dirtier of the two.

None of these chains carries a word list, so none of them owns an automaton and
none of them costs resident memory worth budgeting. That is the whole reason
`snowball_analyzer` is not a cached singleton while `german_analyzer` has to be
one.

## The merged test table

The verdict per case, measured on 2026-09-23 under the shipped chain. Every row
is held by `backend/tests/test_language_analyzers.py`: rows 1, 3, 5, 6, 13, 14
and 15 as "same term", rows 7, 8 and 9 as "no token at all", rows 2 and 4 as a
loss with the exact measured terms, and rows 10 to 12 by the density gate, which
runs all 891 built in entries of the four languages in both spellings.

| # | Case | Source | Result under the shipped chain | green |
|---|---|---|---|---|
| 1 | `información` / `informacion` | STACK, LEX-01 | both `informacion` | yes |
| 2 | `información` / `informaciones` | PITFALLS, LEX-01 | `informacion` against `inform` | **no, documented loss** |
| 3 | `informação` / `informacao` | STACK, LEX-01 | both `informaca` | yes |
| 4 | `informação` / `informações` | PITFALLS, LEX-01 | `informaca` against `informaco` | **no, in every chain** |
| 5 | `informações` / `informacoes` | STACK | both `informaco` | yes |
| 6 | `año` / `ano` | PITFALLS, LEX-01 | both `ano`, a bought recall | yes |
| 7 | `perché` as a stop word, both spellings | FEATURES, PITFALLS, LEX-01 | both empty | yes |
| 8 | `più` as a stop word, both spellings | PITFALLS | both empty | yes |
| 9 | `één` / `een` | FEATURES, LEX-01 | both empty, no rubbish token | yes |
| 10 | accented Spanish stop words, all of them | FEATURES, LEX-01 | 0 leaks, accented and flat | yes |
| 11 | accented Portuguese stop words, all of them | FEATURES, LEX-01 | 0 leaks | yes |
| 12 | accented Italian stop words, all of them | FEATURES | 0 leaks | yes |
| 13 | `qualità` / `qualita` | new from this measurement | both `qual` | yes |
| 14 | `città` / `citta`, `società`, `università` | STACK | same term per pair | yes |
| 15 | `coördinatie` / `coordinatie`, `financiën` / `financien` | FEATURES | same term per pair | yes |

The two red rows are the price of the chain. They are not repairable without
making another row red, and the section below says what each of them costs.

## Czech

Since 1.5.0 (phase 30, issue #26) `cs` is the seventh search language. It is the
first one without a stemmer, because tantivy 0.26.2 carries no Czech Snowball
stemmer and no Czech stop word list, so it does not come out of the factory of
this page but out of `findling.index.analyzer.czech_analyzer`, a chain of its
own that is registered whatever the language set says.

**Switching it on.** `FINDLING_LANGUAGES=de,en,cs` (or `de,cs`) and a container
restart, exactly as for every other language above. The difference of the
language mark starts the rebuild, and the rebuild re-analyses the stored German
body text (`body_de`, the only stored copy of the extracted text) into the
fourteenth field `body_cs`. No file is read from Nextcloud again, no page goes
through OCR again and no vector is computed again: `vectors.db` stays byte for
byte the same, proved on a real index in `backend/tests/test_czech_switch.py`
(plan 30-05) and on a real Nextcloud in the upgrade proof of
`.github/workflows/deploy-harp.yml` (plan 30-07). Czech scans need the second
variable as well: `FINDLING_OCR_LANGUAGES=deu+eng+ces`.

**Switching it off rebuilds as well.** Taking `cs` out of the set is a
difference of the language mark like any other, so the rebuild runs again, the
index directory keeps the field `body_cs` in its schema and leaves it empty, and
the vectors are again not touched.

**An installation that never names `cs` is left alone.** The fourteenth field
moves `findling.config.SCHEMA_VERSION` from 2 to 3, and the upgrade to 1.5.0
still starts no rebuild on its own: the stored mark 2 is no difference, and the
reading side accepts the generations 2 and 3 (section "What a question searches"
above). The schema mark moves to 3 at the end of the first rebuild and at no
earlier moment, which is the same rule 1.3.0 introduced for the step from 1 to 2.

**The chain.**

```text
simple -> lowercase -> ascii_fold -> custom_stopword(Czech, folded) -> remove_long(48)
```

There is no stemmer because there is none in tantivy, and a home made one would
be a second piece of language data with its own maintenance and a version mark
that rebuilds every Czech index whenever it moves. The fold stands in front of
the stop word filter for the same reason as in the Snowball chains: it puts the
accented and the flat spelling of one word form on one term, and one folded list
then closes the stop words in both spellings. What that means for a search,
held by `backend/tests/test_czech_analyzer.py` and
`backend/tests/test_czech_switch.py`:

| Case | Terms under the shipped chain | Meet |
|---|---|---|
| `smlouvě` / `smlouve` / `SMLOUVĚ` | `smlouve` three times | yes, the accent pair of one form |
| `smlouva` / `smlouvě` | `smlouva` against `smlouve` | **no, an inflection pair (CZ-03)** |
| `proč`, `už`, `jsem`, both spellings | no token | stop words |
| `Nájemní smlouva na byt` | `najemni`, `smlouva`, `byt` | `byt` is a named exception |

**The stop word list.** Source: `cz/stopwords.txt` of the CzechAnalyzer of
Apache Lucene, tag `releases/lucene/10.5.2` (owner decisions D-30-02 and
D-30-05). The original is folded by the same lowercase and fold the chain runs,
the duplicates the fold creates are dropped (171 unique entries become 169
folded forms), and two folded forms are removed as named exceptions, because
the fold turns them into a different Czech content word:

- `byt`, folded from `být` ("to be"): `byt` is "flat, apartment", a common word
  in leases.
- `jez`, folded from `jež` ("which"): `jez` is "weir".

167 entries remain. They live in `backend/src/findling/index/stopwords_cs.py`
as `CZECH_STOPWORDS_FOLDED` and are produced by `scripts/dev/czech_stopwords.py`,
never by hand. The review of all 67 folded forms that are no entry of the
original stands in `THIRD-PARTY.md`. Content words that the original itself
carries, such as `strana`, `zprávy` or `první`, stay on the list as Lucene ships
them (D-30-05): a proven list is kept rather than edited into a list of our own,
and the price is named under "Known limits" below.

**Space.** One more filled chain, measured on 2026-10-10 (plan 30-05) over 2000
documents and 9.88 million characters of text: the index directory grows by 0.358
of what it held under `de,en`, against 0.361 for Spanish on the same text. The
rebuild reserves 0.40 per newly filled language before it starts
(`findling.index.rebuild.GROWTH_PER_LANGUAGE`), so the space check for Czech is
the same as for every other language, and a chain without a stemmer turned out
to cost no more than a Snowball chain.

**A half filled rebuild target from older code is discarded.** A rebuild that
was interrupted under 1.4.x leaves a target directory behind whose fingerprint
names schema 2. Under 1.5.0 that fingerprint no longer matches the marks the
code expects, so the target is thrown away and the run starts from the
beginning; nothing of it is mixed into the new directory
(`_make_the_target_fit_this_code` in `findling.index.rebuild`, held by
`backend/tests/test_czech_switch.py`).

**Going back from 1.5 to 1.4.2 is not tested and not supported.** Nobody has
measured what a 1.4.2 container does with an index directory or a `state.db`
written by 1.5.0, and this page therefore makes no statement about it, in either
direction. The way back is the usual backup of the app data volume
(`APP_PERSISTENT_STORAGE`) taken before the upgrade.

## Chinese

Since issue #53 `zh` is the eighth search language. It is built for and tested on
Traditional Chinese as written in Taiwan; Simplified Chinese text is indexed and
found the same way, character for character, but the two scripts are not
converted into each other. Its chain comes out of
`findling.index.analyzer.chinese_analyzer` and is registered whatever the
language set says, like the Czech one.

**Switching it on.** `FINDLING_LANGUAGES=de,en,zh` and a container restart,
exactly as for every other language on this page. The difference of the
language mark starts the rebuild, and the rebuild re-analyses the stored German
body text (`body_de`) into the fifteenth field `body_zh`. No file is read from
Nextcloud again, no page goes through OCR again and no vector is computed
again, held on a real index by `backend/tests/test_chinese_switch.py`, which
also proves that the Chinese word is not found before the switch and is found
after it. Switching `zh` off is a rebuild as well and leaves `body_zh` empty.

**Scanned Chinese pages need `chi_tra`.** The image carries the
Tesseract model for Traditional Chinese, `chi_tra`, offered and not a default
like every model beyond `deu+eng+fra`. The factory setting does not write a
single Han character on a Chinese page, so an instance with Chinese scans names
the model in the second variable:
`FINDLING_OCR_LANGUAGES=chi_tra` for Chinese scans alone, `chi_tra+eng` with
English. With German as well, the language most scans are in goes first:
`chi_tra+deu+eng+fra` costs the German pages two misread umlauts in 3,148
characters, `deu+eng+fra+chi_tra` costs the stored Chinese text a space
between most pairs of characters. Until `chi_tra` is on the list, the startup
line about uncovered languages counts `zh`. What each order costs on Chinese
and on German pages is in `docs/ocr.md` (addendum of 15.11.2026) and measured
in `docs/measurements/2026-11-zh-ocr`. Chinese text that reaches the
index without OCR (the text layer of a PDF, an office document, plain text)
needs no model at all.

A scan that is already in the index is not read again because the OCR list
changed: its verdict sticks to the content of the file
(`findling.store.repo.Store.is_unchanged`), and the re-analysis rebuild works
from the stored text. Chinese scans read before `chi_tra` was named keep what
the Latin models made of them until the file changes, or until the index is
built again from the files. `FINDLING_REBUILD_FALLBACK=fullreindex` does that
with the rebuild that switching `zh` on starts: the generation is raised, every
stored verdict goes stale, and the crawl the reindex banner names
(`occ findling:index --restart`) reads every document again, OCR included
(`findling.index.rebuild`). It costs the whole extraction of the instance, and
the combination has not been run for this case.

**An installation that never names `zh` is left alone.** The fifteenth field
moves `findling.config.SCHEMA_VERSION` from 3 to 4, and the update still starts
no rebuild on its own: the stored marks 3, 2 and 1 are no difference, because
`findling.store.repo.LEGACY_SCHEMA_STEPS` carries the pairs `("3", "4")`,
`("2", "4")` and `("1", "4")`, and the reading side accepts the generations 2,
3 and 4. The schema mark moves to 4 at the end of the first rebuild and at no
earlier moment, the rule 1.3.0 introduced and 1.5.0 kept.

**The chain.**

```text
regex(\p{Han} | other letters and digits) -> lowercase -> ascii_fold -> remove_long(48)
```

The tokenizer is the one change against every other chain: `Tokenizer.simple`
splits on what is not a letter or a digit, and Han characters are letters, so
it keeps a whole run between two punctuation marks as one token. Measured on
the German chain, the sentence 今天台北的天氣很好，我們去開會。 becomes the two
tokens `今天台北的天氣很好` and `我們去開會`, a search for 天氣 finds nothing, and
a run of sixteen or more Han characters is 48 bytes or more and dropped. The
Chinese chain cuts one token per Han character and keeps a run of other letters
and digits as one word. `ascii_fold` turns full width letters and digits into
ASCII (ＡＢＣ１２３ becomes `abc123`), so a search typed in half width finds the
full width spelling. There is no stop word list and no stemmer: Chinese does
not inflect.

**What makes it a word search.** When one search term analyses into several
tokens, the query parser of tantivy turns it into a phrase query with slop 0,
so 天氣 asks for 天 directly followed by 氣. That is why `body_zh` keeps
positions. Held by `backend/tests/test_chinese_search.py`:

| Search | Finds | Does not find |
|---|---|---|
| `天氣` | 今天台北的天氣很好 | 氣象報告：台中天晴 (both characters, never side by side) |
| `會議` | 會議記錄 | 我們去開會 |
| `台北 天氣` | documents with both words | documents with only one of them |
| `"台北的天氣"` | the five characters in this order | |
| `2026年` | 2026年度預算 | 年度報告 (年 without the year) |

**Han and Latin, or Han only.** The chain keeps runs of Latin letters and digits
as words in `body_zh`. The alternative is a chain that indexes Han characters
and nothing else. The choice is the one line `ZH_PATTERN` in
`findling.index.analyzer`, and it was measured on 2026-11-15:

| | Han and Latin (shipped) | Han only |
|---|---|---|
| `2026年` as a search term | the phrase 2026 followed by 年 | 年 alone, which matches every document with that character |
| English words in a `zh` only installation | searchable | not searchable |
| English queries, `en` against `en,zh`, 530 English documents, 20 queries | mean overlap of the top ten 0.715, same first hit in 10 of 20 | top ten identical in 20 of 20 |
| the same, `de,en` against `de,en,zh` | mean overlap 0.925, same first hit in 19 of 20 | top ten identical in 20 of 20 |

The ranking cost of the shipped variant is the summing of field scores this
page describes for words that pass several chains unchanged: an English word
also scores on `body_zh`, unstemmed, which favours documents with the exact
form. A lower weight for `body_zh` reduces it, which is why `body_zh` weighs 0.3
and not 0.6 like the other languages that joined later. At 0.6 the figures are
0.685 and 9 of 20 for `en,zh`, 0.900 and 17 of 20 for `de,en,zh`; at 0.15 they
are 0.775 and 13 of 20, 0.965 and 20 of 20. The final weight, and a disjunction
max over the body fields as the other lever, belong to the full measurement
report of issue #53. Method, corpus and raw data of these figures:
`docs/measurements/2026-11-zh-kette/`, section 2.

**臺 and 台.** Taiwanese text writes 臺灣 and 台灣, 臺北 and 台北 for the same
names. The index keeps the shape the document carries; the query side adds the
other one, the way it adds the umlaut to a written out umlaut
(`findling.query.rewrite.han_variants`): 台灣 is searched as
`(台灣 OR 臺灣)`. The table holds this one pair and grows only with a word it
was needed for. A changed table needs no rebuild. Quoted segments are left as
typed, like for the umlaut, and so is a term with a bracket attached to it: the
rewrite cuts at spaces and looks at plain tokens only. `(台灣)` and `(a 台灣)` are
left alone, while `(a 台灣 b)` becomes `(a (台灣 OR 臺灣) b)`, the same limit the
umlaut variant has. The other gap: a term that mixes the shapes the other way
round than the document (台灣臺北 against 臺灣台北) is not found through that term.
A term that nothing asked keeps gets no second shape: 20 Han characters are 60
bytes, which only the Chinese chain keeps, and a field the schema does not know
keeps nothing. The parser reads a group whose branches are all empty as every
document, so such a line is sent as typed and finds nothing, as it did before.

**Space.** One more filled chain, measured on 2026-11-15 through the real
writer, `de,en` against `de,en,zh` on the same documents: the directory grows
by 0.253 of what it held over 152 documents of Taiwanese statutes (478,164
characters), where `cs` grows the same directory by 0.371, and by 0.280 for
`zh` and for `cs` alike over 2000 documents of word list text
(`docs/measurements/2026-11-zh-kette/`, section 1). The rebuild reserves 0.40
per newly filled language (`GROWTH_PER_LANGUAGE`), which holds.
The size of `body_zh` against the extracted text on a realistic corpus is the
subject of the measurement report of issue #53.

**Snippets.** The excerpt is cut out of `body_de` by the German chain, which
knows a Chinese word only when it is a whole run between two punctuation marks.
A Chinese hit therefore gets an empty excerpt in most cases today, and the hit
stays a hit; `backend/tests/test_chinese_search.py` holds that state. Which of
the options replaces it is decided after the measurement report.

**Limits.** The first four are held by `backend/tests/test_chinese_search.py`.

- No conversion between Traditional and Simplified characters: 天氣 does not
  find 天气.
- A two character search can match across a word boundary: 日本 is found in
  今日本店.
- A search term written without spaces is one exact phrase: 台北天氣 finds
  台北天氣預報 and not 台北的天氣預報. Writing 台北 天氣 finds both.
- A search line without a space is one term, however long it is, and a line
  of one term is answered by the word index alone: 颱風農損救助 never reaches
  the semantic half, 颱風 農損 救助 does. The rule (`carries_one_term`) was
  measured on German; whether it fits Chinese is a question for the
  measurement report.
- Japanese Kana and Korean Hangul are letters and not Han characters, so a run
  of them stays one word: Japanese and Korean are not served by this chain.
- File names and titles are not split yet: `name` and `title` keep their
  chains, so a Chinese file name is found only as a whole. That is a separate
  step of issue #53.

## Known limits

These are measured, documented and deliberately not fixed here. Each one names
the alternative and why the alternative is more expensive.

**A hit found through a new language field alone comes back without an excerpt.**
Measured on 2026-09-24 (measurement M-4 of the phase 19 research): an index with
`body_de`, `body_en` and `body_es`, one document carrying "Esta es una carta de la
empresa alemana sobre el contrato de arrendamiento." in all three fields, and the
question `alemanes` over the full field plan. It is one hit, and
`SnippetGenerator.create(..., FIELD_BODY_DE)` (`index/search.py:875`) answers with
`fragment() == ''` and no highlight at all, while the control question `contrato`,
which the German chain meets as a raw token, returns the full fragment. The reason
is that `body_de` is the only stored copy of the extracted text, so a question that
meets the document term through the Spanish chain alone has nothing to mark in the
German one. The hit itself is not lost: "a hit without a snippet is still a hit,
and the subline falls back to the path on the PHP side", as the docstring of that
function puts it, and the companion does exactly that. The alternative is an
excerpt path per body field, which means six stored copies of every text instead
of one, and the price is the size of the index on the machines this product is
built for. Because of that price the limit is documented rather than repaired. It
stays in this documentation and is not part of the store text: the owner decision
D-06 of phase 23 fixed the short list below, D-30-06 of phase 30 extends it by
the Czech entry to five points and no further, and on 27.09.2026 the owner
confirmed that this limit is not added to it.

**Czech: no stemming, inflected forms are separate words (CZ-03).** `smlouva`
(the contract, nominative) and `smlouvě` (dative and locative) produce the two
terms `smlouva` and `smlouve`, so a full text search for one form does not find
a document that carries only the other one. Czech inflects nouns, adjectives and
pronouns over seven cases, so for Czech this is the normal case and not an edge.
What does meet is the accent pair of one form: `smlouvě`, `smlouve` and
`SMLOUVĚ` are one term. The semantic half of the hybrid search makes up for part
of it: from two words on the vector side joins in and meets a document through
its meaning rather than through a term, while a question of one word stays
purely lexical (section "What a question searches"). The alternative is a Czech
stemmer, and tantivy 0.26.2 carries none; a home made stemmer or a lemma list
would be a second piece of language data with its own maintenance and a version
mark that rebuilds every Czech index whenever it moves. This is the fifth entry
of the short list (D-30-06).

**Czech content words on the stop word list.** The Lucene list carries a few
words that are content words in their own right, `strana` (page, side, party),
`zprávy` (news) and `první` (first) among them. Under `body_cs` they produce no
term, so a question of that word alone finds nothing through the Czech field.
The other chains catch it only in part. `en` folds the accents and indexes such
a word in both spellings (`zprávy` and `zpravy` both meet `zpravi`). `de` does
not fold Czech accents, so it indexes the word only as written: a word without
accents such as `strana` is found either way, but on `de,cs`, one of the two
sets named under "Switching it on" above, a question without accents
(`zpravy`, `prvni`) finds a document with `zprávy` or `první` through no body
field at all. Typing the
accents finds it through `body_de`; an instance that wants the accentless
question to work as well adds `en` to the language set (`de,en,cs`).
The alternative is a list edited by this project, which needs a criterion, a
maintainer and a review against every later Lucene release. D-30-05 keeps the
Lucene state and removes only the two forms the fold creates (`byt`, `jez`),
because those are collisions this project introduced and Lucene never meets.

**The number class with an accented suffix, Spanish.** `información` and
`informacion` share the term `informacion`, and `informaciones` produces
`inform`, so the plural does not meet its own singular. The Spanish Snowball
algorithm carries the ending with the accent in its suffix list and the plural
ending without it, so any fold that unites the two spellings separates the
number pair. The whole `-ción` class is affected: `administración`,
`facturación`, `resolución`, `notificación`. So is `alemán` against `alemanes`
(`alem` against `aleman`) and `capitán` against `capitanes` (`capit` against
`capitan`). The alternative is the late fold, which buys 4 of 208 pairs and
pays with the OCR direction, with Italian and Portuguese, and with terms in the
index that no question reaches. A second alternative would be an own stemmer,
which changes every term of every index and forces a full reindex.

**The number class with an accented suffix, Portuguese.** `informação` produces
`informaca`, `informações` produces `informaco`, and no measured chain brings the
two together, because the stem itself differs before any fold runs.
`administração` against `administrações` is the same case. Here even the late
fold does not help, so the only alternative would be a different stemmer, at the
price named above. The flat spellings behave exactly like the accented ones, so
a document written without accents is no worse off than a correct one.

**`año` equals `ano`, a bought recall.** The fold puts `año` and `ano` on the
term `ano`, so a search for "year" also finds the word for "anus". This is
deliberate. The alternative is to keep the tilde, which would mean no fold at
all in Spanish, and that would cost the accent convergence of the whole `-ción`
class and every OCR document that lost its accents. One ambiguous word against a
language wide loss is not a close call.

**Irregular Spanish plurals.** `ciudad` produces `ciud` and `ciudades` produces
`ciudad`; `joven` produces `jov` and `jóvenes` produces `joven`; `imagen`
produces `imag` and `imágenes` produces `imagen`; `examen` produces `exam` and
`exámenes` produces `examen`. These fall apart in every one of the seven
measured chains, because the stemmer removes a different suffix from the two
forms. The alternative is a synonym or lemma list, which is a second data file
with a second licence acting on every query of every language, and the first
entry always drags a hundred more behind it.

**Dutch plurals with a vowel change.** `huis` produces `huis` and `huizen`
produces `huiz`; `bedrijf` produces `bedrijf` and `bedrijven` produces
`bedrijv`; `gemeente` produces `gemeent` and `gemeentes` produces `gemeentes`.
The Dutch Snowball stemmer does not undo the consonant change, and no fold
position changes that: Dutch scores the same in all seven candidates because its
stemmer already folds by itself. The alternative is again a lemma list, at the
same price as above.

**`café` and `cafés` in Dutch.** `café` produces `caf` and `cafés` produces
`cafes`, so the two do not meet. The same word pair is unproblematic in
Portuguese, where both produce `caf`, which is why this limit is named with its
language and not in general. The alternative would be a Dutch specific rule in
front of the stemmer, and a per language exception rule is the beginning of a
second stemmer.

**No Portuguese orthographic unification.** The chains do not translate between
the spellings of the pre-reform and post-reform orthography, and they do not
unify European and Brazilian variants beyond what the shared stemmer does
anyway. A mapping table would be a data file with its own provenance, its own
maintenance and its own licence, for a class of documents this product has not
measured. The pair that matters most in practice, accented against flat, is
handled by the fold and is asserted in rows 3 and 5 of the table above.

**Compounds are German and Dutch.** Since phase 21 the Dutch chain carries its
own constituent list (`wdutch`, recipe B 4-14, folded) and its own splitter, and
it splits only while `nl` is active; without `nl` the Dutch field keeps the
plain Snowball chain of this page. The German list is never applied to Dutch
text, because it produces wrong splits rather than missing ones, and a wrong
split is harder to notice than an unsplit word. List, filter order, version mark
and the seven named limits stand in `docs/dutch-analyzer.md`.

**Five words that fall through every list.** `già`, `però` and `così` in
Italian and `aún` and `sólo` in Spanish are in no built in Snowball list, so
they produce the terms `gia`, `per`, `cos`, `aun` and `sol` in every chain. They
are function words, and seeing them as terms looks like a leak of the density
gate, which is why they are named here: the gate covers the published lists and
these words are not on them. An own stop word list would close it, and that list
would be a product decision rather than a chain problem: it needs a maintainer,
it needs a provenance, it moves the supplement digest, and from the moment it
exists, every later Snowball update has to be compared against it. Five words do
not pay for that.

### Known limitations (short list, HART-05)

The short version of this section, in the wording the store text carries (owner
decision D-06 of phase 23, extended to five entries by D-30-06 of phase 30). The
list below is character for character the section "Known limitations" of
README.en.md, and README.md and README.fr.md carry the same five entries in
their language. The wording was drafted in `docs/store-listing.md`, section
"Entwurf v1.3.0", and for the fifth entry section "Entwurf v1.5.0 (Teil Phase
30)"; a change here is a change in the three READMEs. Since owner decision
D-45-14 of phase 45 the list lives in the READMEs and no longer has to stand in
the store descriptions; backend/tests/test_store_metadata.py holds it there.

- Spanish: año and ano are treated as the same word
- Portuguese: spellings before and after the spelling reform are not unified
- Compound words are split for German and Dutch only
- French has no full text analysis chain for document text
- Czech: no stemming, inflected forms count as separate words

The five entries point back to the long form: `año` equals `ano` above, no
Portuguese orthographic unification above, compounds are German and Dutch
above, the paragraph on French next to the two language settings at the top of
this page, and the Czech inflection limit above together with the section
"Czech".

**Footnote on the length of this page.** The owner rule of 07.09.2026 applies to
store descriptions and READMEs, which are short lists of facts. This file is
`docs/`, where the reasoning belongs, so it is allowed to be long. The short
version for HART-05 is the list above, redeemed in phase 23 and accepted by the
owner on 27.09.2026.

## Licence and provenance

The Snowball stop word lists and the Snowball stemmers are compiled into
tantivy. They are not downloaded, not unpacked at runtime and not shipped as a
separate artifact. tantivy is BSD-3-Clause, which is compatible with the
AGPL-3.0 of this project.

The supplement adds no new word list either. It is derived mechanically from
those same built in lists by `scripts/dev/stopword_supplement.py`, it contains
only folded forms of entries that already exist there, and it is therefore
covered by the same licence and the same provenance. No new PyPI package, no new
data file and no own vocabulary enters the image because of the Snowball chains.

The Czech stop word list is the one word list of this page that tantivy does not
carry. It comes from Apache Lucene 10.5.2, file
`lucene/analysis/common/src/resources/org/apache/lucene/analysis/cz/stopwords.txt`,
under the **Apache-2.0** licence, which is compatible with the AGPL-3.0 of this
project; the licence text is `LICENSES/Apache-2.0.txt` and the NOTICE of Apache
Lucene is carried in `THIRD-PARTY.md`. Change notice in the sense of section
4(b) of that licence: the entries are folded to ASCII, the duplicates of the
fold are dropped and the folded forms `byt` and `jez` are removed. The original
lies byte for byte in `backend/tests/fixtures/lucene_cz_stopwords_10_5_2.txt`,
the producer `scripts/dev/czech_stopwords.py` refuses to run on any other bytes,
and the full provenance, the SHA-256 of the original and the review table stand
in `THIRD-PARTY.md`, section "Czech stop word list (Apache Lucene)".

The preparation and measurement code stays in the repository:
`backend/src/findling/index/analyzer.py`,
`backend/src/findling/index/stopwords.py`, `scripts/dev/stopword_supplement.py`,
`scripts/dev/chain_probe.py` and `scripts/dev/measure_chains.sh`, and for Czech
`backend/src/findling/index/stopwords_cs.py` and `scripts/dev/czech_stopwords.py`.
