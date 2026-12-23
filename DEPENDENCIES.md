# DEPENDENCIES.md -- SPIDERWEB (CLT10)

Evidence words: MEASURED = this seat ran it (2026-12-12 unless dated); READ = a file says so and it was not re-run; UNKNOWN = not known. Nothing was installed from the network: every step marked NEEDS THE NETWORK is NOT RUN, so it is UNVERIFIED that the pins in requirements.txt resolve on a package index.

## 1. Interpreter
- CPython 3.15.2 (`C:\Python315`): every suite and sample run in this collection used it (MEASURED).
- The recovered environment `runtime/venv315` (not carried, never run) declares `version = 3.15.2`, `include-system-site-packages = false`, created with `C:\Python315\python.exe -m venv` (READ from its pyvenv.cfg).
- WSL Ubuntu-24.04: CPython 3.12.3 with NONE of PyMuPDF, Pillow, pypdf, playwright, and without pandoc, pdftotext, java and node (MEASURED).
- The lowest Python version that works: UNKNOWN.

## 2. Third-party Python packages
| package | pin (requirements.txt) | where the pin comes from | licence field in its own metadata | imported by | what breaks without it |
|---|---|---|---|---|---|
| playwright | 1.65.3 | READ: dist-info folder name in runtime/venv315 | Apache-2.0 (READ from the venv's METADATA) | build engines (render_pdf: v1.8.1 line 319, v1.8.2 line 557), tools/probe_playwright.py | MEASURED: `ModuleNotFoundError`; no interior, traceability or cover PDF can be rendered; end-to-end suites 8 of 12 and 11 of 15 FAIL |
| greenlet | 3.5.6 | READ: dist-info folder name | MIT AND PSF-2.0 | playwright's own dependency | playwright |
| pypdf | 7.3.1 | READ: dist-info folder name (the interpreter that ran the checker here held 7.2.0: MEASURED) | BSD-3-Clause | build engines (page counts, fonts; v1.8.2 lines 270 and following), control_arm instruments | not measured |
| pillow | 13.0.0 | READ (venv) and MEASURED (C:\Python315 holds the same) | MIT-CMU | engine/spiderweb_package.py line 547; build engine v1.8.1 line 1217; samples/spw_fixtures.py | MEASURED: with a broken Pillow import the Kindle cover check reports FAIL (fail-closed) |
| PyMuPDF (import pymupdf / fitz) | 1.28.2 | MEASURED in C:\Python315 -- it is NOT in runtime/venv315, so that venv could not run the checker | 'Dual Licensed - GNU AFFERO GPL 3.0 or Artifex Commercial License' (MEASURED from its METADATA) | engine/spiderweb_package.py line 594; control_arm instruments; tools/peek_www.py; samples/spw_fixtures.py | the checker cannot read PDFs; behaviour when it is absent: not measured |
| pip | 26.2.2 | READ: dist-info folder name | MIT | the venv's own installer; not a dependency | -- |

Licence consequence (UNKNOWN to this seat): PyMuPDF's licence field names the GNU AGPL 3.0 or a commercial licence from its publisher. Whether SPIDERWEB's use of it, if distributed or offered as a service, is covered by the AGPL, or needs the commercial licence, is a licensing question for the founder. The product itself has NO licence file (MEASURED: none in the zone root).

## 3. External programs (not Python packages)
| program | version found | needed by | what breaks without it |
|---|---|---|---|
| pandoc | 3.14 (MEASURED). The engine's own comments name pandoc 3.1.3 and document a version-dependent EPUB behaviour; other versions were not compared: UNKNOWN | build engines (EPUB from markdown; v1.8.2 line 1341, 27 call sites over the zone); samples/spw_fixtures.py (sample EPUB) | no EPUB, so no build. NOT needed by the checker: the clean sample gave the same result with PATH lacking pandoc, pdftotext and java (MEASURED) |
| pdftotext (poppler) | 24.04.0 from MiKTeX (MEASURED) | build engines (text gates; 35 call sites) | the text gates cannot run. Not needed by the checker (same measurement) |
| Java (17 or newer is assumed, UNKNOWN) | none on PATH (MEASURED, Windows and WSL) | EPUBCheck | kindle.epubcheck is UNAVAILABLE: CANDIDATE exits 0, RELEASE blocks the Kindle format; four suites refuse to load |
| EPUBCheck | none set (MEASURED). The estate index lists a jar (epubcheck-5.2.1, 1,219,121 bytes) and a portable JRE (jdk-21.0.13.1+2-jre) in another seat's tools folder under `_BOOK_PRODUCTION_2026-12-10\WWW_20_EVIDENCE_BEFORE_CONFIDENCE\_work\tools\` (READ from the index; NOT copied, NOT run by this seat) | the Kindle gate and the *_v182j* suites | as above. The engine labels every result 'EPUBCheck 5.1.0' (hard-coded) |
| Chromium (Playwright build) | the zone holds `runtime/ms-playwright/chromium_headless_shell-1255` (folder name READ) for playwright 1.65.3; the Windows host's own cache holds builds 1259 (MEASURED), which do not match | playwright | no rendering. Fetch with `python -m playwright install chromium` (NEEDS THE NETWORK) |

## 4. Declared versus imported
- Declared in the zone: nothing (no dependency manifest in 35 Python files; MEASURED 2026-12-11). Declared by this collection: requirements.txt.
- Imported (import census 2026-12-11 over engine, tests, tools): 30 imports, 25 standard library, 5 third party: PIL, fitz, playwright, pymupdf, pypdf. This collection adds samples/spw_fixtures.py, which imports pymupdf and PIL.
- Standard-library only: install/check_environment.py, tools/run_suites.py, tools/verify_release.py, tools/credscan.py, tools/booktext_gate.py.

## 5. Network
Needed once, by a person with a network: `pip install -r requirements.txt`, `python -m playwright install chromium`, and fetching EPUBCheck and a Java runtime if they are wanted. Nothing in this collection uploads, sends or publishes anything; spiderweb_package.py refuses socket connections itself (lines 40-42, READ). requirements.txt carries no hashes, so pip will not verify the downloads against a recorded digest.
