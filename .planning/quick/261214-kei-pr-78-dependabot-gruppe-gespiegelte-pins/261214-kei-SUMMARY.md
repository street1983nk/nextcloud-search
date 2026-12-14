---
phase: quick-261214-kei
plan: 01
status: complete
subsystem: deps / Lizenzrechenschaft
tags: [dependabot, pr-78, third-party, corresponding-source, pillow-heif, nc-py-api]
requires: [PR #78 Kopf fd8b0149]
provides: [gespiegelte Pins in THIRD-PARTY.md, ARCHIVES für pillow-heif 1.9.0, NC_PY_API_VERIFIED_VERSION 0.31.0]
key-files:
  modified:
    - THIRD-PARTY.md
    - scripts/release/corresponding_source.py
    - backend/tests/test_corresponding_source.py
    - backend/src/findling/nc/client.py
decisions:
  - "libheif-Zeile auf 1.23.7 (Quelle A build_libs.py = Quelle B LICENSES_bundled.txt beider Linux-Wheels); libde265 1.1.3 und x265 4.3 unverändert"
  - "NC_PY_API_VERIFIED_VERSION auf 0.31.0 gehoben: __init__.py, ex_app/__init__.py, _session.py, nextcloud.py byte-identisch zu 0.30.3"
metrics:
  completed: 2026-12-14
  commits: 1
  files: 4
---

# Quick 261214-kei: PR #78 gespiegelte Pins Summary

Ein Commit `5876350a` auf `deps/pr78-mirror-pins` zieht THIRD-PARTY.md (10 Versionszeilen, pillow-heif-Abschnitte), `corresponding_source.py` (pillow-heif 1.9.0, libheif 1.23.7), den Corresponding-Source-Test und die nc-py-api-Prüfmarke (0.31.0) nach; alle Werte doppelt gemessen, nichts gepusht.

## Messwerte

### pillow-heif 1.9.0 sdist
| Quelle | sha256 |
|---|---|
| eigene Messung (curl + sha256sum) | `8a13d15106c9dbbd66a65966edee2ee0de3950c18dc3ea42912442cda803ea4c` |
| PyPI-JSON 1.9.0, sdist digests.sha256 | `8a13d15106c9dbbd66a65966edee2ee0de3950c18dc3ea42912442cda803ea4c` |

Lizenz PyPI: `license = BSD-3-Clause` (1.8.1 und 1.9.0 gleich), setup.cfg im sdist ebenso.

### Wheels (cp313 manylinux), sha256 gegen PyPI-JSON gleich
- x86_64 `953de30caa85482ed0d76cc94f9ccb41a4b0c0dddffb0426540462613b054060`
- aarch64 `6a50273262dd7ccce79f7325a5be41bc27506358e972736c8d129755b897436e`

### Bibliotheksversionen
| Bibliothek | Quelle A: build_libs.py (sdist) | Quelle B: LICENSES_bundled.txt (beide Wheels, Text identisch) | .so im Wheel |
|---|---|---|---|
| libheif | 1.23.7 | v1.23.7 | `libheif-<hash>.so.1.23.7` |
| libde265 | 1.1.3 | v1.1.3 | `libde265-<hash>.so.0.2.3` |
| x265 | 4.3 | 4.3 | `libx265-<hash>.so.217`, String `4.3+1-e9b8812` (beide Arch) |

A und B einig. libx265 entpackt: x86_64 22 895 681 Byte (22.9 MB), aarch64 11 434 833 Byte (11.4 MB), also Zahlen im Text unverändert, Satz präzisiert auf "unpacked from the wheel".
Zusatz: `build_libs.py` am Tag v1.9.0 auf GitHub ist byte-identisch zur Datei im sdist.

### libheif-1.23.7.tar.gz (einzige geänderte Bibliothek)
| Quelle | sha256 |
|---|---|
| eigene Messung | `f7483e818503ea6224c8863e4a56ac02c7089021a98472c811c12aa19faf2475` |
| GitHub-Release-Asset-Digest (gh api releases/tags/v1.23.7) | `sha256:f7483e818503ea6224c8863e4a56ac02c7089021a98472c811c12aa19faf2475` |

COPYING im Archiv: Bibliothek unter GNU LGPL Version 3 (LGPL-3.0 bleibt).

### Upstream-Workflow
Tag v1.9.0 von bigcat88/pillow_heif: leichtgewichtiger Tag direkt auf Commit `cc61989ffe163d4e9f1bb2a423800829bb7be84f` (2026-11-24). `.github/workflows/wheels.yml` dort ruft weiter `python3 {package}/libheif/build_libs.py` in `CIBW_BEFORE_ALL_LINUX`.

### Lizenzvergleich alt gegen neu (PyPI-JSON: license, license_expression, License-Classifier)
| Paket | alt | neu | Ergebnis |
|---|---|---|---|
| pypdf | 7.0.1 | 7.2.0 | gleich (BSD-3-Clause) |
| charset-normalizer | 3.5.2 | 3.5.3 | gleich (MIT) |
| lxml | 6.1.3 | 6.2.1 | gleich (BSD-3-Clause); LICENSES.txt an beiden Tags byte-identisch, libxml2/libxslt MIT; 6.2.x bündelt libxml2 2.14.6 und libxslt 1.1.43 mit Backport-Patches |
| pillow-heif | 1.8.1 | 1.9.0 | gleich (BSD-3-Clause) |
| numpy | 2.5.4 | 2.5.5 | gleich (`BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0`, deckt sich mit der Zeile) |
| onnxruntime | 1.31.1 | 1.32.0 | gleich (MIT) |
| semantic-text-splitter | 0.33.2 | 0.33.6 | gleich (MIT) |
| nc-py-api | 0.30.3 | 0.31.0 | gleich (BSD-3-Clause) |
| fastapi | 0.162.5 | 0.165.0 | gleich (MIT) |
| httpx | 0.28.1 | 0.29.0 | Wert gleich (BSD-3-Clause), nur von `license` nach `license_expression` gewandert; Tabelle unverändert |

### nc-py-api 0.30.3 gegen 0.31.0 (beide sdists, sha256 gegen PyPI geprüft)
`diff -rq` nennt nur `_misc.py`, `_version.py`, `ex_app/integration_fastapi.py`, `files/__init__.py`, `files/_files.py`, `notes.py`, `talk.py`, `users.py`.
- (a) `nc_py_api/__init__.py` byte-identisch: AsyncNextcloudApp, NextcloudException weiter exportiert.
- (b) `nc_py_api/ex_app/__init__.py` byte-identisch: AppAPIAuthMiddleware, anc_app, run_app, set_handlers unverändert (`ex_app/misc.py` ebenfalls identisch).
- (c) `_session.py` und `nextcloud.py` byte-identisch: `async def ocs(method, path, *, content, json, response_type, params, files, **kwargs)` unverändert; client.py nutzt `_session.ocs` 11-mal (nicht 6 wie im Plan, Zeilen 617 bis 837) nur mit method, path, json, params.
- (d) Header-Satz AA-VERSION, EX-APP-ID, EX-APP-VERSION, AUTHORIZATION-APP-API und `aa_version`-Fallback "2.2.0" in `_session.py` (identisch).
- (e) CHANGELOG 0.31.0: Python 3.15 dazu, Python 3.10 raus, filelock `>=4.2.10,<5`, getestet gegen NC 33 bis 35, Modell-Download mit Retry. Die Sync-API ist in 0.31.0 NICHT entfernt (anders als in CLAUDE.md erwartet). Andere Diffs: nur `timezone.utc` nach `UTC` und Retry-Logik in `fetch_models_task`, das Findling nicht nutzt.
- Sync-Namen in backend/src: kein Treffer.
Entscheid: `NC_PY_API_VERIFIED_VERSION = "0.31.0"`.

## Gates (backend, CI-Befehle aus .github/workflows/python.yml)
| Gate | Exit |
|---|---|
| ruff check . | 0 |
| ruff format --check . | 0 |
| ruff check --config pyproject.toml ../scripts | 0 |
| ruff format --config pyproject.toml --check ../scripts | 0 |
| PYRIGHT_PYTHON_FORCE_VERSION=latest pyright | 0 (0 errors, 0 warnings) |
| vulture src tests --min-confidence 80 | 0 |
| uv sync --locked | 0 |
| Import-Smoke (python -I), 16 Module, 11 Pins gleich | 0 |
| pytest test_corresponding_source, test_third_party_versions, test_gateway_client, test_files_client, test_queue_client | 0, 249 passed, keine Warnungen (DeprecationWarning ist per pyproject `error`) |

## Commit und Remote
- Neuer HEAD `5876350ade29b7357957c486b7cea54903530c8a`, Autor und Committer street1983nk <k.cherif@outlook.de>, keine Session-Zeile, keine closes/fixes-Wörter.
- `git rev-list --count fd8b0149..HEAD` = 1; pyproject.toml und uv.lock unverändert gegen fd8b0149.
- `git ls-remote origin refs/heads/dependabot/uv/backend/python-minor-and-patch-49e42818ee` = `fd8b0149aecc2440f1dcc73f2fc2165db6b50045` (nichts gepusht).

## Restliche Treffer der Grep-Prüfung
`git grep "1\.8\.1|0\.30\.3|0\.162\.5|7\.0\.1"` in THIRD-PARTY.md, scripts, backend/tests: nur `actions/checkout v7.0.1` in test_workflow_pins.py und die IP 172.17.0.1 in scripts/dev/register-exapp.sh, beide ohne Bezug.

## Deviations from Plan
- Plan nannte sechs `_session.ocs`-Aufrufe, es sind elf; alle über dieselbe identische Methode, Befund ändert sich nicht.
- Erster `uv run` hat das venv auf den Lock von fd8b0149 gesynct (12 Pakete), gewollt für den Beleg.

## Deferred (nicht angefasst, außerhalb des Umfangs)
- `backend/pyproject.toml` Zeile 132: Kommentar "nc-py-api 0.30.3 caps it at <4" ist mit 0.31.0 überholt (0.31.0 verlangt `filelock>=4.2.10,<5`); der Override auf >=4.3.0 bleibt wegen der CVE-Welle sinnvoll, nur der Kommentar ist alt. pyproject gehört Dependabot, deshalb nicht geändert.
- CLAUDE.md sagt, die Sync-API falle in 0.31.0 weg; gemessen ist sie noch da.
- lxml-Zeile nennt nur libxml2/libxslt (MIT); LICENSES.txt der Wheels nennt zusätzlich zlib (zlib-Lizenz) und iconv (LGPL 2.1). Unverändert seit 6.1.3, also kein Effekt dieses PRs, aber eine Lücke zum Gegenlesen.
- Beobachtung: der PR-Zweig weicht stark von origin/main 37528670 ab (55 Dateien), der Merge von main in den Dependabot-Zweig ist älter als main.

## Self-Check: PASSED
- Commit 5876350a vorhanden, vier Dateien geändert, keine Löschungen.
- Alle neuen sha256 mit zwei Quellen belegt, Bibliotheksversionen A = B.
