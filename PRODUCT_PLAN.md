# PRODUCT_PLAN.md -- SPIDERWEB (CLT10)

Written for an engineer who has never seen this machine. Evidence words: MEASURED, READ, UNKNOWN. No customers, revenue or deployment are claimed; none was found.

## 1. What the product is
SPIDERWEB checks a typeset book against KDP's rules and assembles an upload set for each format (paperback, hardcover, Kindle) that passes. One command, `spiderweb.cmd BOOK`, calls `engine/spiderweb_package.py` (the checker, v1.1) with a book profile (`books/BOOK.json`: paths to the interior and cover PDFs, the EPUB, the Kindle cover, the KDP metadata, an optional founder decision file). It writes PREFLIGHT.json, PREFLIGHT_REPORT.md and, per format, either a READY_* folder of byte copies or a BLOCKED_NOT_FOR_UPLOAD folder. It never uploads (READ in the launcher and the checker). Behind it sits the canonical build engine (`engine/publish_pipeline_v1.8.1_failclosed.py`, newer `v1.8.2_livegates.py`), which builds the EPUB and PDFs from a candidate markdown with its own fail-closed gates; it needs playwright and Chromium to render.

## 2. What works today (MEASURED; the first archive's seal did not re-run these from the extraction)
- The checker on the made-up sample: CANDIDATE exit 0, RELEASE exit 3 (Kindle BLOCKED for want of EPUBCheck), pending decision exit 1.
- 47 of 47 tests in the three suites that run (gate units v1.8.1 7, v1.8.2 10, package verifier 30; 787 assertions), counts equal before and after the path repair.
- The two end-to-end suites fail without a renderer: 4 of 12 and 4 of 15 pass.
- The RT01 suite (stand-in renderer) reproduces the documented crash; the adversarial battery finds five fail-open or unguarded behaviours of the checker (A01, A02a, A02b, A03, A06) and holds against four.

## 3. Ordered steps to a release, each with its acceptance test
| # | step | acceptance test | state now |
|---|---|---|---|
| S1 | Install the environment on a networked machine (Windows and Linux) from this archive alone | `install_windows.ps1` / `install_linux.sh` without the offline flag end with `check_environment.py` exit 0 and `RESULT: every required item of the profile is present` | NOT RUN (network) |
| S2 | Run every suite on a renderer-capable interpreter | `python tools/run_suites.py`: the two e2e suites 12 of 12 and 15 of 15 PASS, or each difference explained; compare with the authors' own '45/45 green, 988 assertions' for an unmutated baseline (READ in 00_DEAD_GATES_FIXED.md, not reproduced) | NOT MET (4/12, 4/15) |
| S3 | Write and run the test for RT01 SERIOUS-11 | the stand-in for `playwright.sync_api` (tests/rt01_stub) returning 150, 151, 150 pages for the three interior renders; expected: a verdict file, no traceback, an exit other than 0. It raises KeyError today: fix in a v1.8.3 copy and re-run | WRITTEN AND RUN: tests/test_rt01_serious11.py, 4 tests, 2 PASS and 2 FAIL; the defect is REPRODUCED in v1.8.1 and v1.8.2 (KeyError: 'page_count_band', exit 1, no verdict file). Repair in a v1.8.3 copy until all four PASS |
| S4 | Choose the engine of record | a written decision: the checker v1.1 (the authors' own advice for a real book, READ in 00_DEAD_GATES_FIXED.md section 6) or a v1.2 copy; the build engine v1.8.x is not the checker | FOUNDER DECISION |
| S5 | Close the checker's fail-open cases in a COPY (v1.2), leaving v1.1 byte-identical | tests/adversarial/adv_spiderweb.py (rows A01, A02a, A02b, A03, A06 are DEFEATED today and must become HELD): a status line 'WAITS FOR YOUR DECISION (SG-101)' must give FAIL, not PASS (DG-5.1); 'Close RT-537? No.' must give FAIL (DG-5.4); the 30 package-verifier tests stay 30 of 30 | NOT MET |
| S6 | Decide Java + EPUBCheck and wire them | with EPUBCHECK_JAR and java set, the four *_v182j* suites load and give counted results; the Kindle gate PASSes the sample EPUB in RELEASE mode | NOT MET (FOUNDER DECISION first) |
| S7 | Release-database gates (SWP-F03..F05, S01..S05) | decide scope; if in scope, one control per defect that FAILS before the repair and PASSes after | OPEN |
| S8 | Licence, version file, user README | the files exist; the PyMuPDF licence question is answered in writing | NOT MET (FOUNDER DECISION) |
| S9 | Install proof from the sealed archive on a clean Windows and a clean Linux machine | follow INSTALLATION_GUIDE.md word for word; `run_suites.py` counts equal S2 | NOT RUN |
| S10 | A real book | the founder's own release decision gate; this collection holds no real book | FOUNDER ONLY |

## 4. Founder decisions
Whether his book text may ever travel (default: out); a licence; Chromium by download or an offline runtime (the recovered runtime is 456,911,703 bytes, 2,004 files); whether Java and EPUBCheck are required; the engine of record; SWP-S22 (series metadata); when the founder_release_decision gate of a real book is satisfied; whether synthetic fixtures may replace the authors' control arm.

## 5. Claim ceiling
Do not describe this product as secure, safe, certified, independently reviewed or commercially ready. Everything here was built and judged by one model family: INDEPENDENTLY_VALIDATED stays empty.
