# Third party material shipped with Findling

Findling itself is AGPL-3.0-or-later. This file lists every third party artifact
that is *distributed* with it, either inside the backend container image or
inside the app store release archives, together with its origin, its version, its
licence and the place it can be found in the image.

Two sentences up front, because they are the reason this file exists at all:

- **The recipe that derives data from the German word list stays in this
  repository.** `backend/src/findling/index/wordlist.py` reduces
  `/usr/share/dict/ngerman` to the length window, lowercases it, adds the linking
  elements and writes `dict/de.txt` into the app volume. That file is derived
  data from a GPL-2+ work and it is distributed inside the image, so the script
  that produces it is kept where anybody can read it, next to the measurement in
  `docs/german-analyzer.md` and the reproducible run in
  `scripts/dev/measure_wordlist.sh`.
- **GPL-2+ and AGPL-3.0 are compatible here.** GPL-2+ means "version 2 or, at
  your option, any later version", so the word list may be used under GPLv3, and
  GPLv3 and AGPLv3 are explicitly combinable (AGPLv3 section 13). Nothing in this
  list is copyleft in a way that reaches further than that, and nothing in it is
  non-commercial or share-alike on the data level.

## The word list

| Item | Value |
|---|---|
| Debian package | `wngerman`, version `20161207-15`, `Architecture: all` |
| Source package | `igerman98`, upstream Björn Jacke, Debian maintainer Roland Rosenfeld |
| Origin | Debian trixie archive, installed with `apt-get` during the image build |
| File in the image | `/usr/share/dict/ngerman` (356010 lines, 4725887 bytes) |
| Licence | **GPL-2+** (`debian/copyright`, `Files: *`, `Copyright: 1999-2016 Björn Jacke`); upstream additionally offers an OASIS distribution licence as an alternative |
| Licence text in the image | `/usr/local/share/findling/COPYING.wngerman`, copied from `/usr/share/doc/wngerman/copyright` |
| Derived artifact | `$APP_PERSISTENT_STORAGE/dict/de.txt`, produced at start up, SHA-256 recorded in the meta table |

`wngerman` pulls one dependency into the image even with
`--no-install-recommends`, and it is listed here because it is distributed too:

| Item | Value |
|---|---|
| Debian package | `dictionaries-common` 1.30.10, 711 kB installed |
| Why it is there | hard `Depends` of `wngerman`; it registers the word list with the ispell machinery. Findling reads the plain file and never calls any of it |
| Licence | GPL-2+ and GPL-3+ in parts (`/usr/share/doc/dictionaries-common/copyright`), both reachable from AGPL-3.0 through GPLv3 |

Measured: the whole apt layer, both packages and the dpkg metadata together, is
8.2 MB, of which 4.6 MB is `/usr/share/dict`.

The licence text is copied to a path of our own on purpose. Debian slim images
carry `path-exclude /usr/share/doc/*` in `/etc/dpkg/dpkg.cfg.d`, and only a
`path-include` for `copyright` keeps that one file alive today. A licence
obligation must not depend on a dpkg configuration line in a base image somebody
else maintains, so the build copies the file and fails if it is missing.

## The Dutch word list

Added in phase 21. Same construction as the German word list above: the list is
installed from a pinned Debian package, its licence text is copied to a path of
our own, and the build fails if either is missing.

| Item | Value |
|---|---|
| Debian package | `wdutch`, version `1:2.20.19+1-3`, `Architecture: all` |
| Source package | `dutch`, upstream OpenTaal |
| Origin | Debian trixie archive, installed with `apt-get` during the image build |
| File in the image | `/usr/share/dict/dutch` (413288 lines, 5096240 bytes) |
| Licence | **CC-BY-3.0** (`debian/copyright`, `Files: wordlist/*`); upstream `wordlist/LICENSE.txt` leaves the choice between BSD-3-Clause and/or CC BY 3.0, and Findling ships it under CC-BY-3.0 as the Debian package declares |
| Attribution | OpenTaal, https://www.opentaal.org |
| Licence text in the image | `/usr/local/share/findling/COPYING.wdutch`, copied from `/usr/share/doc/wdutch/copyright`, mode 0444 |
| Derived artifact | `$APP_PERSISTENT_STORAGE/dict/nl-full.txt`, produced at start up only when Dutch is active; it is an adaptation of the list (filtered to length 4 to 14 and alphabetic entries, then ASCII folded), and its SHA-256 is recorded as the meta mark `wordlist_hash_nl` |

`wdutch` depends on `dictionaries-common` as well, which is already listed above
under the German word list; no further package enters the image with it.

## The OCR engine and its language data

Added in phase 3. Same construction as the word list above and for the same
reason: the data has to be in the image, because a first start that downloads a
model is not zero-config.

| Item | Value |
|---|---|
| Debian package | `tesseract-ocr`, version `5.5.0-1+b1`, architecture dependent |
| Source package | `tesseract`, upstream `github.com/tesseract-ocr/tesseract` |
| Origin | Debian trixie archive, installed with `apt-get` during the image build |
| Files in the image | `/usr/bin/tesseract` plus `libtesseract5` and `libleptonica6` |
| Licence | **Apache-2.0** (`debian/copyright`, `Files: *`, `Copyright: 1988-1995 Hewlett Packard Company, 2006-2024 Google Inc.`) |
| Licence text in the image | `/usr/local/share/findling/COPYING.tesseract`, copied from `/usr/share/doc/tesseract-ocr/copyright` |
| Version pin | **none on purpose.** The package is architecture dependent and carries the binary NMU suffix `+b1` on amd64 and on arm64. A hard pin breaks the multi-arch build; the anchor is the digest of the base image |

| Item | Value |
|---|---|
| Debian packages | `tesseract-ocr-deu`, `tesseract-ocr-eng`, `tesseract-ocr-osd`, all version `1:4.1.0-2`, all `Architecture: all` |
| Source package | `tesseract-lang`, upstream `github.com/tesseract-ocr/tessdata_fast` |
| Files in the image | `/usr/share/tesseract-ocr/5/tessdata/deu.traineddata` (1525436 bytes), `eng.traineddata` (4113088 bytes), `osd.traineddata` (10562727 bytes) |
| Licence | **Apache-2.0** (`debian/copyright`, `Upstream-Name: tessdata_fast`) |
| Licence text in the image | `/usr/local/share/findling/COPYING.tesseract-langdata`, copied from `/usr/share/doc/tesseract-ocr-deu/copyright` |
| Version pin | `1:4.1.0-2`, hard. `Architecture: all`, so amd64 and arm64 read byte identical models and no scan is read differently on the ARM box than on the x86 one |

Two licence files cover five packages, and that is measured, not assumed: on
2026-09-01 the copyright files of `tesseract-ocr` and `libtesseract5` were byte
identical (`md5 cd5e791f…`), and so were the three of `tesseract-ocr-deu`,
`-eng` and `-osd` (`md5 63a049f5…`).

Nine more language packs joined the image after that measurement, and they are
listed here separately because the table above states what was measured on
2026-09-01 and this one states what was read out of the Debian package index:

| Item | Value |
|---|---|
| Debian packages | `tesseract-ocr-fra` (added 2026-09-06), `tesseract-ocr-spa`, `tesseract-ocr-ita`, `tesseract-ocr-nld`, `tesseract-ocr-por`, `tesseract-ocr-dan`, `tesseract-ocr-est` (the six added 2026-09-21), `tesseract-ocr-ces` (added 2026-10, plan 30-02, issue #26), `tesseract-ocr-chi-tra` (added 2026-11-15, issue #53), all version `1:4.1.0-2`, all `Architecture: all`, all component `main` |
| Source package | `tesseract-lang`, the same one the three above come from, upstream `github.com/tesseract-ocr/tessdata_fast` |
| Files in the image | `/usr/share/tesseract-ocr/5/tessdata/` plus `fra`, `spa`, `ita`, `nld`, `por`, `dan`, `est`, `ces` and `chi_tra` `.traineddata` (`chi_tra.traineddata` 2366642 bytes) |
| Licence | **Apache-2.0**, the same `debian/copyright` of the same source package (`Upstream-Name: tessdata_fast`) |
| Licence text in the image | `/usr/local/share/findling/COPYING.tesseract-langdata`, the file already copied for `tesseract-ocr-deu` |
| Version pin | `1:4.1.0-2`, hard, like the three above |
| Installed size | `fra` 1119.0 kB, `spa` 2256.0 kB, `ita` 2654.0 kB, `nld` 5924.0 kB, `por` 1952.0 kB, `dan` 2535.0 kB, `est` 4369.0 kB, together 20.8 MB; `ces` 3722.0 kB (download 1411716 bytes); `chi-tra` 2327 kB (download 1587616 bytes) |
| Verified | 2026-09-21 against `api.ftp-master.debian.org` (suite `stable`) and `packages.debian.org/trixie`: version, component, architecture, source package and both sizes per package; `ces` verified 2026-10-10 the same way (madison and `packages.debian.org/trixie/tesseract-ocr-ces`); `chi-tra` verified 2026-11-15 with `apt-cache show` inside the pinned base image of `backend/Dockerfile` (version, architecture, source package, both sizes, `SHA256` of the `.deb` `b4b08ba6e2b90cf1b6b472ae770a1dea26c03f003183862440e535f74cb7d45d`) |

The licence statement of these nine is an argument about the source package and
not a second byte comparison: `tesseract-lang` carries one `debian/copyright`,
every binary package it builds carries that one, and the copy the image already
makes for `tesseract-ocr-deu` is therefore the licence text of all twelve language
packs. A byte comparison inside the image would need a build, and the build is
in CI, not in this repository. `tesseract-ocr-fra` was missing from this file
between 2026-09-06 and 2026-09-21; the line above closes that gap rather than
hiding it. For `tesseract-ocr-chi-tra` one comparison was made after all, in a
throwaway image of the same base on 2026-11-15: its `copyright` file and the one
of `tesseract-ocr-deu` are byte identical (md5 `63a049f5eeaf97ed32fcb2a61e01c016`).

Why the six of 2026-09-21 are in the image although the default reads only three
languages: they are offered, not switched on. `OCR_DEFAULT_LANGUAGES` in
`backend/src/findling/config.py` stays `deu+eng+fra`, and an instance that wants
one of the six says so through `FINDLING_OCR_LANGUAGES`. The image pays 20.8 MB
once, a page of OCR pays nothing it was not already paying.

The optional Fraktur model `tesseract-ocr-frk` `1:4.1.0-2` is **not** installed
today. It carries the same licence and would be listed here the moment the line
in the Dockerfile is uncommented.

`tesseract-ocr` pulls a large dependency closure into the image even with
`--no-install-recommends`, and all of it is distributed too:

| Item | Value |
|---|---|
| Count | 71 new Debian packages, 104415 kB installed size, measured on 2026-09-01 in the pinned base image |
| The heavy ones | `tesseract-ocr-osd` (10331 kB, the orientation model), `libtesseract5` (3948 kB), `libicu76` (37371 kB, via `libxml2` and `libharfbuzz`), the pango, cairo, freetype and X11 client libraries that `libtesseract5` links, and the image codecs `libtiff6`, `libwebp7`, `libopenjp2-7`, `libpng16-16t64`, `libjpeg62-turbo`, `libgif7` |
| Licences | all Debian main, therefore DFSG free, per package under `/usr/share/doc/*/copyright`; the closure is MIT, BSD, LGPL-2.1+, X11/MIT-X, Apache-2.0 and, for `libgnutls30t64`, LGPL-2.1+ with the usual GPL-3+ tools split. Nothing in it is copyleft beyond LGPL, and nothing reaches further than the AGPL-3.0 of Findling |

That closure is why the OCR feature is not free in image size. It is the price
of not shipping our own build of tesseract, which would mean owning its security
updates ourselves.

## Python packages of the extraction and index path

All thirteen are installed from PyPI into `/app/.venv` and are pinned exactly in
`backend/pyproject.toml` and `backend/uv.lock`. All thirteen ship wheels; no
`setup.py` runs at installation time. `backend/tests/test_third_party_versions.py`
holds every version in the three Python tables of this file to its pin, since
plan 31-01 found seven of them one or more releases behind.

| Package | Version | Licence | Source repository | Place in the image |
|---|---|---|---|---|
| `tantivy` | 0.26.2 | MIT | github.com/quickwit-oss/tantivy-py | `/app/.venv/lib/python3.13/site-packages/tantivy` |
| `pypdfium2` | 5.15.2 | Apache-2.0 or BSD-3-Clause (wrapper), BSD-3-Clause (bundled PDFium) | github.com/pypdfium2-team/pypdfium2 | `/app/.venv/lib/python3.13/site-packages/pypdfium2` |
| `pypdf` | 7.2.0 | BSD-3-Clause | github.com/py-pdf/pypdf | `/app/.venv/lib/python3.13/site-packages/pypdf` |
| `python-docx` | 1.2.0 | MIT | github.com/python-openxml/python-docx | `/app/.venv/lib/python3.13/site-packages/docx` |
| `python-pptx` | 1.0.2 | MIT | github.com/scanny/python-pptx | `/app/.venv/lib/python3.13/site-packages/pptx` |
| `openpyxl` | 3.1.5 | MIT | foss.heptapod.net/openpyxl/openpyxl | `/app/.venv/lib/python3.13/site-packages/openpyxl` |
| `striprtf` | 0.0.35 | BSD-3-Clause | github.com/joshy/striprtf | `/app/.venv/lib/python3.13/site-packages/striprtf` |
| `charset-normalizer` | 3.5.3 | MIT | github.com/jawah/charset_normalizer | `/app/.venv/lib/python3.13/site-packages/charset_normalizer` |
| `lxml` | 6.2.1 | BSD-3-Clause (bundled libxml2 and libxslt: MIT) | github.com/lxml/lxml | `/app/.venv/lib/python3.13/site-packages/lxml` |
| `pillow` | 13.0.0 | MIT-CMU | github.com/python-pillow/Pillow | `/app/.venv/lib/python3.13/site-packages/PIL` |
| `olefile` | 0.47 | BSD-2-Clause | github.com/decalage2/olefile | `/app/.venv/lib/python3.13/site-packages/olefile` |
| `xlrd` | 2.0.2 | BSD-3-Clause | github.com/python-excel/xlrd | `/app/.venv/lib/python3.13/site-packages/xlrd` |
| `pillow-heif` | 1.9.0 | BSD-3-Clause (source); binary wheel GPL-2.0-or-later, see below | github.com/bigcat88/pillow_heif | `/app/.venv/lib/python3.13/site-packages/pillow_heif` and `pillow_heif.libs` |

`tantivy` was the one entry whose licence was **not** readable from its PyPI
metadata: the 0.26.0 release carried neither a `license` field nor a licence
classifier, so the MIT text had to be read out of `LICENSE` of the tagged
upstream repository. The 0.26.2 release closes that gap and was read on
2026-09-23: its wheel metadata carries `License-Expression: MIT` and ships the
MIT text as `licenses/LICENSE` in the `dist-info`, while licence classifiers are
still absent. The same text is in `LICENSE` of the tagged upstream repository
(`quickwit-oss/tantivy-py`, tag `0.26.2`), and the Rust crate the bindings wrap
is MIT as well. The history is written down here so the next reader does not
repeat the search, and so a reader of an older image knows why the entry once
needed one.

The stop word lists the analyzers of this app use come from two origins, and the
sentence that named all six of them as Snowball was wrong until it was corrected
on 2026-09-23. The lists for German, Spanish, Italian, Dutch and Portuguese are
the Snowball lists, BSD-3-Clause; they stand as `pub const` slices in
`src/tokenizer/stop_word_filter/stopwords.rs` of tantivy. The English list is
not a Snowball list: it stands inline in the match arm of
`src/tokenizer/stop_word_filter/mod.rs` of the same tag and was copied there
from Apache Lucene, which is Apache-2.0. The tool of this repository that reads
both files says so at the line that reads the English one
(`scripts/dev/stopword_supplement.py`, `ENGLISH_MARKER`).

All six are compiled into the same extension module and are not a separate
dependency, and the folded supplementary list shipped in this repository
(`backend/src/findling/index/stopwords.py`) is derived from them. Both origins
were read at tantivy tag 0.26.2 on 2026-09-23; before the next store submission
they are read again at whatever tag is pinned then, and the date here is moved
with them.

### pillow-heif and the libraries in its wheels

Added in phase 31 (plan 31-01) for HEIC and HEIF photos. pillow-heif replaces
pi-heif, its decode only sibling, which upstream discontinued with pillow-heif
1.5.0. The source code of pillow-heif is BSD-3-Clause; its binary wheels are
not, because they bundle three native libraries. The list below is read out of
`LICENSES_bundled.txt` of the pinned 1.9.0 wheel (cp313, manylinux x86_64 and
aarch64, identical text) and checked against the files in `pillow_heif.libs`
and the version strings compiled into them on 2026-12-14 (quick 261214-kei).

| Library | Version | Licence | File in the wheel |
|---|---|---|---|
| libheif | 1.23.7 | LGPL-3.0 | `pillow_heif.libs/libheif-<hash>.so.1.23.7` |
| libde265 | 1.1.3 | LGPL-3.0 | `pillow_heif.libs/libde265-<hash>.so.0.2.3` |
| x265 | 4.3 (`4.3+1-e9b8812`) | GPL-2.0-or-later | `pillow_heif.libs/libx265-<hash>.so.217` |

`LICENSES_bundled.txt` says "GPLv2" for x265 and for the wheel as a whole; the
source files of x265 say "either version 2 of the License, or (at your option)
any later version", so the precise identifier is GPL-2.0-or-later. That is the
licence of the wheel as a whole, and it is compatible with the AGPL-3.0 of
Findling the same way the word list is: GPL-2.0-or-later may be used under
GPLv3, and GPLv3 and AGPLv3 are explicitly combinable (AGPLv3 section 13).
libheif and libde265 are LGPL-3.0 and are linked dynamically, as separate shared
objects next to the extension module, so they stay replaceable.

Findling only ever decodes. The x265 encoder is never called, but it lies in the
image (about 11.4 MB on arm64 and 22.9 MB on amd64, unpacked from the wheel), so it is
distributed and its licence obligations apply in full, including the duty to
offer the complete corresponding source. `LICENSES_bundled.txt` points at the
upstream tags (libheif `v1.23.7`, libde265 `v1.1.3`, x265 `4.3`); the exact
archives, their checksums and the mirror that keeps them available are the next
section.

The Windows wheel of the same release carries a different x265 build (it is
built from an MSYS2 recipe, not from `libheif/build_libs.py`); it never reaches
the image and is not the subject of this file.

### Corresponding source of the native libraries in the image

A pointer to an upstream tag is not a lasting way to meet the source duty of
GPL-2.0-or-later and LGPL-3.0: tags move, download pages go away. So the exact
archives the manylinux wheels were built from are pinned here by SHA-256 and
mirrored as release assets. The build recipe that turns them into the wheels is
`libheif/build_libs.py` inside the pillow-heif sdist (it holds the three
download URLs below and the cmake options); the upstream wheel workflow
(`.github/workflows/wheels.yml` at tag `v1.9.0`, commit
`cc61989ffe163d4e9f1bb2a423800829bb7be84f`) runs exactly that script as
`CIBW_BEFORE_ALL_LINUX`. The sdist is therefore the carrier of the build
scripts, and it is one of the four archives.

| Archive | Version | URL | SHA-256 | Licence |
|---|---|---|---|---|
| `pillow_heif-1.9.0.tar.gz` | 1.9.0 | https://files.pythonhosted.org/packages/source/p/pillow_heif/pillow_heif-1.9.0.tar.gz | `8a13d15106c9dbbd66a65966edee2ee0de3950c18dc3ea42912442cda803ea4c` | BSD-3-Clause |
| `x265_4.3.tar.gz` | 4.3 | https://github.com/Multicorewareinc/x265/releases/download/4.3/x265_4.3.tar.gz | `83c53e4c8bbb8f1e33ed59e10a7d621d1d7801ca853910c3eb41f038b8ffb121` | GPL-2.0-or-later |
| `libde265-1.1.3.tar.gz` | 1.1.3 | https://github.com/strukturag/libde265/releases/download/v1.1.3/libde265-1.1.3.tar.gz | `554228bd17788c99a7e63b37ab5634722190e6e2bf60c1dcb01cef328e133905` | LGPL-3.0 |
| `libheif-1.23.7.tar.gz` | 1.23.7 | https://github.com/strukturag/libheif/releases/download/v1.23.7/libheif-1.23.7.tar.gz | `f7483e818503ea6224c8863e4a56ac02c7089021a98472c811c12aa19faf2475` | LGPL-3.0 |

`scripts/release/corresponding_source.py` carries the same four rows as its
constant `ARCHIVES` (`backend/tests/test_corresponding_source.py` holds table and
script to each other and the pillow-heif row to the pin). `fetch` downloads and
checks them, `--verify-only` checks a directory that already holds them, and
`publish --tag <tag>` creates a GitHub pre-release with exactly these four
files in the same call. That matters because this repository publishes
immutable releases: a published release takes no further asset. Every Findling
release carries these archives as assets, attached in the create call of
`release.yml` (release checklist REL-05 in `docs/store-listing.md`). Until the
first release that does, the mirror for the development image
`ghcr.io/street1983nk/findling_backend:dev` is the pre-release
https://github.com/street1983nk/nextcloud-search/releases/tag/source-1.5-dev.3.

## Czech stop word list (Apache Lucene)

Added in plan 30-01. tantivy 0.26.2 carries no Czech stop word list, so the
stemmerless chain `cs` filters through a list derived from the one of Apache
Lucene's CzechAnalyzer. The derived list is compiled into the package; the
original is vendored unchanged as test data.

| Item | Value |
|---|---|
| Source | `https://raw.githubusercontent.com/apache/lucene/releases/lucene/10.5.2/lucene/analysis/common/src/resources/org/apache/lucene/analysis/cz/stopwords.txt` |
| Tag | `releases/lucene/10.5.2` |
| Last commit touching the file | `e8e4245d9b36123446546ff15967ac95429ea2b0` |
| SHA-256 of the original | `61f06aa1e7567ee8c72e895ea33229033669ac1cc52c6d40369a9ee2b76ad915` (172 lines, 171 unique) |
| Licence | **Apache-2.0**, compatible with the AGPL-3.0 of Findling; text in `LICENSES/Apache-2.0.txt` |
| NOTICE | Apache Lucene, Copyright 2001-2025 The Apache Software Foundation. This product includes software developed at The Apache Software Foundation (http://www.apache.org/). |
| Original in the repository | `backend/tests/fixtures/lucene_cz_stopwords_10_5_2.txt`, byte for byte, protected by `-text` in `.gitattributes` |
| Producer | `scripts/dev/czech_stopwords.py`, which refuses to run on any other bytes |
| Derived artifact | `backend/src/findling/index/stopwords_cs.py`, `CZECH_STOPWORDS_FOLDED` (167 entries) and `CZECH_EXCEPTIONS` |

Changes against the original (Apache-2.0 section 4(b)): every entry is folded to
ASCII by the same tantivy chain the index runs (lowercase, ascii_fold), the
duplicates the fold creates are dropped (171 unique entries become 169 folded
forms), the order of first appearance is kept, and two folded forms are removed
as named exceptions:

- `byt`, folded from `být` ("to be"): `byt` is the noun "flat, apartment", a
  common word in leases. Lucene filters unfolded and never meets this collision.
- `jez`, folded from `jež` ("which", relative pronoun): `jez` is the noun
  "weir", a plain content word.

The review behind the exceptions covers every folded form that is no entry of
the original, 67 of them (the research had counted 66; the generator and an
independent unicodedata recount both give 67). Criterion, the only one: a form
is an exception exactly when the folded form is at the same time a common,
standalone Czech content word with a different meaning than the original entry,
one that users really search without accents. A folded form that is only the
flat spelling of the same word stays. Content words of the original itself
(`strana`, `zprávy`, `první` and so on) stay as Lucene ships them. Meanings of
the flat forms were looked up on en.wiktionary.org on 2026-10-10 ("wikt").

| form | original | verdict | reason |
|---|---|---|---|
| timto | tímto | keep | same word, "hereby, by this"; wikt: no cs entry for the flat form |
| budes | budeš | keep | same word, "you will"; wikt: no cs entry for the flat form |
| jses | jseš | keep | same word, "you are (colloquial)"; wikt: no cs entry for the flat form |
| muj | můj | keep | same word, "my"; wikt: no cs entry for the flat form |
| svym | svým | keep | same word, "one's own"; wikt: no cs entry for the flat form |
| proc | proč | keep | same word, "why"; wikt: no cs entry for the flat form |
| mate | máte | keep | same word, "you have"; flat form also 3sg of mast, to confuse (wikt), rare |
| kteri | kteří | keep | same word, "who, which (pl.)"; wikt: no cs entry for the flat form |
| nam | nám | keep | same word, "to us"; wikt: no cs entry for the flat form |
| mit | mít | keep | same word, "to have"; wikt: no cs entry for the flat form |
| protoze | protože | keep | same word, "because"; wikt: no cs entry for the flat form |
| nasi | naši | keep | same word, "our"; wikt: no cs entry for the flat form |
| napiste | napište | keep | same word, "write (imperative)"; wikt: no cs entry for the flat form |
| coz | což | keep | same word, "which"; wikt: no cs entry for the flat form |
| tim | tím | keep | same word, "by that"; wikt: no cs entry for the flat form |
| takze | takže | keep | same word, "so"; wikt: no cs entry for the flat form |
| svych | svých | keep | same word, "one's own"; wikt: no cs entry for the flat form |
| jeji | její | keep | same word, "her"; wikt: no cs entry for the flat form |
| svymi | svými | keep | same word, "one's own"; wikt: no cs entry for the flat form |
| prave | pravé | keep | same word, "right, genuine"; wikt: no cs entry for the flat form |
| ci | či | keep | same word, "or"; wikt: no cs entry for the flat form |
| tema | téma | keep | same word, "topic"; wikt: no cs entry for the flat form |
| pres | přes | keep | same word, "across, over"; flat form also informal pres, press (wikt), rare |
| vam | vám | keep | same word, "to you"; wikt: no cs entry for the flat form |
| kdyz | když | keep | same word, "when"; wikt: no cs entry for the flat form |
| vsak | však | keep | same word, "however"; wikt: no cs entry for the flat form |
| clanku | článku | keep | same word, "article (gen./loc.)"; wikt: no cs entry for the flat form |
| clanky | články | keep | same word, "articles"; wikt: no cs entry for the flat form |
| pred | před | keep | same word, "before"; wikt: no cs entry for the flat form |
| jeste | ještě | keep | same word, "still, yet"; wikt: no cs entry for the flat form |
| az | až | keep | same word, "until"; wikt: no cs entry for the flat form |
| take | také | keep | same word, "also"; wikt: no cs entry for the flat form |
| prvni | první | keep | same word, "first"; wikt: no cs entry for the flat form |
| vase | vaše | keep | same word, "your"; wikt: no cs entry for the flat form |
| ktera | která | keep | same word, "which (f.)"; wikt: no cs entry for the flat form |
| nas | nás | keep | same word, "us"; wikt: no cs entry for the flat form |
| novy | nový | keep | same word, "new"; wikt: no cs entry for the flat form |
| muze | může | keep | same word, "can"; wikt: no cs entry for the flat form |
| sve | své | keep | same word, "one's own"; wikt: no cs entry for the flat form |
| jine | jiné | keep | same word, "other"; wikt: no cs entry for the flat form |
| zpravy | zprávy | keep | same word, "news, messages"; wikt: no cs entry for the flat form |
| nove | nové | keep | same word, "new"; wikt: no cs entry for the flat form |
| neni | není | keep | same word, "is not"; wikt: no cs entry for the flat form |
| vas | vás | keep | same word, "you (acc.)"; wikt: no cs entry for the flat form |
| uz | už | keep | same word, "already"; wikt: no cs entry for the flat form |
| byt | být | exception | "to be"; flat form is the noun byt, flat/apartment (wikt), common in leases |
| vice | více | keep | same word, "more"; wikt: no cs entry for the flat form |
| jiz | již | keep | same word, "already"; wikt: no cs entry for the flat form |
| nez | než | keep | same word, "than"; wikt: no cs entry for the flat form |
| ktery | který | keep | same word, "which (m.)"; wikt: no cs entry for the flat form |
| ktere | které | keep | same word, "which"; wikt: no cs entry for the flat form |
| ma | má | keep | same word, "has, my"; wikt: no cs entry for the flat form |
| pri | při | keep | same word, "at, during"; wikt: no cs entry for the flat form |
| dalsi | další | keep | same word, "next, further"; wikt: no cs entry for the flat form |
| zpet | zpět | keep | same word, "back"; wikt: no cs entry for the flat form |
| pricemz | přičemž | keep | same word, "whereby"; wikt: no cs entry for the flat form |
| ja | já | keep | same word, "I"; wikt: no cs entry for the flat form |
| me | mě | keep | same word, "me"; wikt: no cs entry for the flat form |
| tem | těm | keep | same word, "to those"; wikt: no cs entry for the flat form |
| temu | těmu | keep | same word, "to that (archaic)"; wikt: no cs entry for the flat form |
| nemu | němu | keep | same word, "to him"; wikt: no cs entry for the flat form |
| nemuz | němuž | keep | same word, "to which"; wikt: no cs entry for the flat form |
| jehoz | jehož | keep | same word, "whose"; wikt: no cs entry for the flat form |
| jelikoz | jelikož | keep | same word, "since, because"; wikt: no cs entry for the flat form |
| jez | jež | exception | "which (relative)"; flat form is the noun jez, weir (wikt), a plain content word |
| jakoz | jakož | keep | same word, "as well as"; wikt: no cs entry for the flat form |
| nacez | načež | keep | same word, "whereupon"; wikt: no cs entry for the flat form |

## Python packages of the semantic path, and the model they run

Added in phase 6. Five packages and one model, all pinned exactly in
`backend/pyproject.toml` and `backend/uv.lock`. All five ship wheels; no
`setup.py` runs at installation time. Phase 23 removed `fastembed`, which no
module imported, and made its two dependencies that the code does import,
`tokenizers` and `numpy`, direct entries on the versions the lockfile already
held.

| Package | Version | Licence | Source repository | Place in the image |
|---|---|---|---|---|
| `tokenizers` | 0.23.3 | Apache-2.0 | github.com/huggingface/tokenizers | `/app/.venv/lib/python3.13/site-packages/tokenizers` |
| `numpy` | 2.5.5 | BSD-3-Clause (wheel metadata: `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0` for bundled parts) | github.com/numpy/numpy | `/app/.venv/lib/python3.13/site-packages/numpy` |
| `onnxruntime` | 1.32.0 | MIT | github.com/microsoft/onnxruntime | `/app/.venv/lib/python3.13/site-packages/onnxruntime` |
| `sqlite-vec` | 0.1.9 | Apache-2.0 | github.com/asg017/sqlite-vec | `/app/.venv/lib/python3.13/site-packages/sqlite_vec`, and the extension itself a second time at `/usr/local/lib/findling/vec0.so` |
| `semantic-text-splitter` | 0.33.6 | MIT | github.com/benbrandt/text-splitter | `/app/.venv/lib/python3.13/site-packages/semantic_text_splitter` |

`sqlite-vec` is the entry with the second copy, and the copy is the point. The
package ships a prebuilt shared library inside its wheel, and that library is
what SQLite loads into the process. The build copies it out of the wheel to a
path of our own, checks its SHA-256 in the same `RUN` and exports the path as
`FINDLING_VEC0_PATH`, so the thing that gets loaded is a property of the image
and not a property of a package layout that may move in the next release. The
Apache-2.0 text travels with it as
`/usr/local/share/findling/COPYING.sqlite-vec`, for the same reason the word
list and the OCR data carry theirs: the image is what is distributed.

The model is not a package, so it gets its own table:

| Item | Value |
|---|---|
| Model | `intfloat/multilingual-e5-small`, 384 dimensions, 512 token context |
| Origin | HuggingFace, repository `intfloat/multilingual-e5-small`, read on 2026-09-04 |
| Licence | **MIT** (HuggingFace API, `cardData.license = "mit"`, tag `license:mit`) |
| Licence text in the image | `/usr/local/share/findling/COPYING.multilingual-e5-small` |
| What is fetched at build time | `onnx/model.onnx` (470268510 bytes, fp32), `onnx/tokenizer.json`, `onnx/sentencepiece.bpe.model`, `config.json`, `tokenizer_config.json`, `special_tokens_map.json`, each checked against a SHA-256 written in `backend/Dockerfile` |
| What is distributed | the **self quantised** int8 ONNX file plus the tokenizer and the configuration, under `/usr/local/share/findling/model`. The fp32 original stays in the build stage and never reaches the runtime image |
| Why self quantised | the int8 file the upstream repository ships is `onnx/model_qint8_avx512_vnni.onnx`, and AVX512-VNNI is x86 only. On the ARM box this app targets it is unusable, so the build quantises `onnx/model.onnx` itself with `scripts/dev/quantize_model.py` |

One network library enters the image through `tokenizers` and is listed here
because it is distributed too: `huggingface-hub` 1.30.0 (Apache-2.0). It is not
called at run time. `requests` is no longer in the image; it came in with
`fastembed` and left with it. The model and the tokenizer sit at fixed paths in
the image, `HF_HUB_OFFLINE=1` stays set in the runtime stage because
`huggingface-hub` is still there, and the probe of plan 06-01 as well as the
offline test of plan 06-10 run the container with `--network none`. The image
check of `.github/workflows/docker.yml` asserts on every build that neither
`fastembed` nor `requests` is importable in the image and that `tokenizers` and
`numpy` are. `protobuf`, `flatbuffers` and the rest of the closure are resolved
and pinned in `backend/uv.lock`, which stays the authoritative list of what
lands in `/app/.venv`.

`usearch` is deliberately **not** installed. It is the documented way out if
brute force KNN stops scaling, plan 06-04 writes that way out down in
`docs/embeddings.md`, and a
fallback path that nobody imports is not a dependency and does not belong in a
list of distributed material.

## The rest of what the image carries

| Item | Version | Licence | Origin | Place in the image |
|---|---|---|---|---|
| `python:3.13-slim-trixie` base image | digest `sha256:ffb752e1…c6e30a` | Debian base: mixed free licences, per package under `/usr/share/doc/*/copyright`; CPython: PSF-2.0 | docker-library/python | the image itself |
| `nc-py-api[app]` | 0.31.0 | BSD-3-Clause | github.com/cloud-py-api/nc_py_api | `/app/.venv` |
| `fastapi` | 0.165.0 | MIT | github.com/fastapi/fastapi | `/app/.venv` |
| `httpx` | 0.29.0 | BSD-3-Clause | github.com/encode/httpx | `/app/.venv` |
| `frpc` | frp 0.61.1 | Apache-2.0 | fatedier/frp, fetched from the pinned commit of nextcloud/HaRP that vendors the byte identical tarball | `/usr/local/bin/frpc` |

The transitive dependencies of the packages above (starlette, uvicorn, pydantic
and their own dependencies) are resolved and pinned in `backend/uv.lock`, which
is the authoritative list of what actually lands in `/app/.venv`. They are not
repeated here one by one; this file names the direct edges, the lock file names
the closure.

`uv` 0.11.7 and the build stage tools (`curl`, `ca-certificates`) are build time
only. They are not part of the runtime image and are therefore not distributed.

## The icon path data of the two pages of the companion app

Added in phase 4 for the administration page and grown in phase 9 by the three
icons of the result page. This one is not in the container image, it travels in
the app store archive of the PHP companion app, which is why it is listed among
the distributed material and not further down.

| Item | Value |
|---|---|
| Project | Material Design Icons by Pictogrammers |
| Source repository | `github.com/Templarian/MaterialDesign-SVG` |
| Pinned commit | `9e04201d4557e729822fb57f62a316c3dea1d4a8` (tag `v7.4.47`), read on 2026-09-02 |
| Licence | **Apache-2.0** (`LICENSE` of the repository), compatible with the AGPL-3.0 of Findling |
| What is used | the `d` attribute of thirteen icons and nothing else: `magnify`, `alert-circle-outline`, `clock-outline`, `minus-circle-outline`, `content-cut`, `folder-off-outline`, `check-circle-outline`, `information-outline`, `close`, `close-circle-outline`, `chevron-left`, `chevron-right` and `file-search-outline` |
| Where it lands | `php/img/app-dark.svg` and `php/img/app.svg` carry `magnify`, the first as the section icon of the settings, the second as the icon of the app menu; the two files are byte identical copies of one glyph, because the icon lookup of the server asks for the dark name in a dark theme and for the plain one everywhere else. `php/img/app-white.svg` carries the same `magnify` in white, as the icon of the seven Findling entries in the menu of the unified search, which shows an icon as an image and inverts it on a bright background, as it does with its own white icons. `php/img/findling.svg` carries the same white `magnify` under the id of the search provider, because the server looks for that name first when it picks the icon of the entry "File contents" in the same menu; the theming app asks for that name first as well, for the favicon and the touch icon of the Findling pages. `php/templates/admin.php` carries nine: `alert-circle-outline` in the banners of the coverage block, the failed chip and the chip "Fits narrowly" of the performance profile, `close-circle-outline` in the chip "Does not fit" of the same card, `clock-outline` in the chip of the waiting queue and the queued chip of the lookup, `minus-circle-outline` for skipped, `content-cut` for a truncated document, `folder-off-outline` for an excluded file, `check-circle-outline` for an indexed one, `information-outline` in the hint banners and the unknown chip, and `close` on the button that removes one folder exclusion. `php/templates/search.php` carries seven, three of them new here: `chevron-left` and `chevron-right` on the two pagination buttons, `file-search-outline` in the empty state without a hit, and `magnify`, `alert-circle-outline` and `information-outline` a second time, in the search button and the empty state without a term, in the error block and in the hint line, and `close` a second time as well, on every active chip of the filter row, where it is the visible half of "click this to remove the filter" |

The commit is pinned instead of `master` because a path is data, and data that
is quoted has to be quotable. Every string in this repository is byte identical
to the `svg/<name>.svg` of the same name at that commit, which is a claim
anybody can check with the command at the end of this file.

The table is kept complete rather than growing a row per plan. It said for two
plans that the remaining icons of the phase four design contract "get their row
here in the plan that first renders one of them", and that is what happened now:
plan 04-08 renders `close`, which is the one icon of this page that the design
contract does not list at all, because the contract names eight states and this
is a control. An attribution table that lags behind the markup by two plans is a
table nobody can check, so the whole list is named here at once.

No package, no icon font, no build step and no runtime dependency. What is
copied here is roughly two and a half thousand characters of curve data, which
is why the app has no `package.json` at all: the design contract of phase 4
forbids a bundler in the companion app, and an icon set was the only reason to
want one.

A thirteenth icon would need no new row either, only a new name in the table
above: the licence, the repository and the pinned commit are the same for all of
them, and what is copied is the curve data of one glyph.

The data is written in two spellings, and the command below has to know both.
The two SVG files and `admin.php` carry it as a `d` attribute; `search.php`
holds it in seven PHP variables at the top of the file, because the template
renders the same glyph in more than one place and a value with a name is read
once. Matching on the leading `M` of a path rather than on `d="` covers both,
and it also keeps `id="` out of the answer, which the old form of the command
matched as well.

## Material in the repository that is not in the image

One entry, added in phase 3, and it is listed although it travels with neither
the container image nor the app store archives: it is committed to a public
repository, and a font carries a licence whether it is shipped or not.

| Item | Value |
|---|---|
| File | `testdata/fonts/DejaVuSans.ttf`, 759720 bytes, SHA-256 `57f73e11f51999432bf7ab22ce55b6f945d5eca1bf824404cfa9ec2e3718c84e` |
| Debian package | `fonts-dejavu-core` 2.37-8, `Architecture: all` |
| Origin | read out of the base image pinned in `backend/Dockerfile`, not downloaded from anywhere else |
| Licence | Bitstream Vera Fonts Licence (permissive, redistribution and modification allowed); the DejaVu changes are public domain |
| Licence text | `testdata/fonts/COPYING.dejavu`, the `debian/copyright` of the package verbatim |
| Why it is here | `scripts/dev/build_corpus.py` renders the scanned pages of the OCR corpus with it. The pixels have to be identical on every machine and in every year, so the typeface is pinned by checksum instead of taken from whatever the build host happens to have installed |

The Bitstream Vera licence asks that the fonts not be sold on their own and that
the names "Bitstream" and "DejaVu" not be used to promote derived work without
permission. Neither applies here: the file is unmodified, it is not sold, and it
is not part of any release artifact.

## How to check this file against reality

The first of the commands below no longer waits for somebody to remember it: the
step **"The word list, its version and its licence in this image"** in
`.github/workflows/docker.yml` asks the same four questions of the image this
run just pushed, for both word lists (German and Dutch) and on both
architectures, and fails the build when the package
version, the line count, the byte count, the licence text or its read only mode
do not match what this file states. The hand version stays here because a reader
of this file should be able to check it without a pipeline.

```bash
# both word lists and their licences, inside the built image
docker run --rm ghcr.io/street1983nk/findling_backend:dev \
    sh -c 'wc -lc /usr/share/dict/ngerman; head -3 /usr/local/share/findling/COPYING.wngerman; wc -lc /usr/share/dict/dutch; head -3 /usr/local/share/findling/COPYING.wdutch'

# the OCR engine, its models and both licence texts, inside the built image
docker run --rm --entrypoint sh ghcr.io/street1983nk/findling_backend:dev \
    -c 'tesseract --list-langs; ls -l /usr/local/share/findling/'

# the pinned versions of the Python side
grep -A 20 '^dependencies' backend/pyproject.toml

# olefile, xlrd and pillow-heif as installed (plan 31-01), and the bundled
# libraries of the pillow-heif wheel with their licences, inside the built image
(cd backend && uv pip show olefile xlrd pillow-heif)
docker run --rm --entrypoint sh ghcr.io/street1983nk/findling_backend:dev -c \
    'd=/app/.venv/lib/python3.13/site-packages;
     cat $d/pillow_heif-*.dist-info/licenses/LICENSES_bundled.txt;
     ls -l $d/pillow_heif.libs/;
     python -c "import pillow_heif; print(pillow_heif.libheif_info())"'

# the icon path data against the pinned upstream commit
mdi=9e04201d4557e729822fb57f62a316c3dea1d4a8
for icon in magnify alert-circle-outline clock-outline minus-circle-outline \
            content-cut folder-off-outline check-circle-outline \
            information-outline close close-circle-outline \
            chevron-left chevron-right file-search-outline; do
    curl -sf "https://raw.githubusercontent.com/Templarian/MaterialDesign-SVG/${mdi}/svg/${icon}.svg" \
        | grep -oE '"M[0-9][^"]*' | tr -d '"'
done | sort -u

# and the same thirteen as this repository ships them, in both spellings
grep -ohE "[\"']M[0-9][^\"']*" php/img/app.svg php/img/app-dark.svg php/img/app-white.svg php/img/findling.svg \
    php/templates/admin.php php/templates/search.php | tr -d "\"'" | sort -u
```

Both halves print one path per line and nothing else, so the two outputs are
compared with `diff` rather than by eye. Thirteen lines on each side, and the same
thirteen.
