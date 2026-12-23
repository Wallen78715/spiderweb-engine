# INSTALLATION_GUIDE.md -- SPIDERWEB (CLT10)

RUN means this seat ran the step on 2026-12-12 in a SCRATCH COPY of this release (Windows 11 with C:\Python315 3.15.2; WSL Ubuntu-24.04 with Python 3.12.3), with no network. NOT RUN means it needs the network or a machine this seat does not have. Nothing here uploads, sends or publishes anything.

## Step 0 -- extract into an empty folder with a SHORT path
The longest path inside the archive is under 150 characters; Windows without LongPathsEnabled stops at 259 in total, so choose a target folder whose own path is under about 100 characters.
- Windows: `Expand-Archive CLT10_SPIDERWEB_STANDALONE_ENGINEERING.zip -DestinationPath C:\spw` -- NOT RUN (the extractions were made with Python's zipfile: RUN, Windows).
- Linux: `python3 -m zipfile -e CLT10_SPIDERWEB_STANDALONE_ENGINEERING.zip ~/spw` (the WSL image used here has no `unzip`) -- RUN in WSL on the first archive (2026-12-12).

## Step 1 -- verify the extraction (standard library only)
`python tools/verify_release.py` -- RUN on a fresh extraction of the first archive on Windows (before and after the tests: VERIFY RESULT OK) and in WSL (OK); the r2 extraction is checked the same way (PRODUCTS_BUILD_LOG.md).

## Step 2 -- create the environment (offline part)
- Windows: `powershell -ExecutionPolicy Bypass -File install\install_windows.ps1 [-Python C:\Python315\python.exe] [-Venv <folder>] [-OfflineOnly]`
- Linux: `bash install/install_linux.sh [--offline-only]` (environment: PYTHON, VENV)
- RUN with `-OfflineOnly` / `--offline-only` in the scratch copy: both created a virtual environment, said NOT RUN for steps 3 and 4, and ended with `check_environment.py` listing the missing items (Windows exit 1, WSL exit 1: a bare venv has none of the packages, which is the designed report). Without the flag the script goes on to steps 3 and 4.

## Step 3 -- install the Python packages
`python -m pip install -r requirements.txt` inside the new environment -- NOT RUN (NEEDS THE NETWORK). UNVERIFIED that the five pins resolve.

## Step 4 -- fetch the browser
`python -m playwright install chromium` -- NOT RUN (NEEDS THE NETWORK). On Linux, if the browser then refuses to start: `python -m playwright install-deps chromium` (needs root and the network) -- NOT RUN.

## Step 5 -- external programs (the scripts install none of them)
pandoc and pdftotext on PATH (present on the Windows build host, absent in WSL); optional Java and EPUBCheck: set `EPUBCHECK_JAR` to an existing `epubcheck.jar` and put `java` on PATH.

## Step 6 -- check the machine (offline)
`python install/check_environment.py --profile verifier|build|all` -- RUN. Measured on the bare virtual environments: PyMuPDF, Pillow, pypdf, playwright MISSING on both platforms; a Playwright browser cache (builds 1259) found on Windows; pandoc and pdftotext found on Windows only; java MISSING (optional) on both.

## Step 7 -- run the checker on the made-up sample book (needs PyMuPDF, Pillow and, for the sample's EPUB, pandoc)
```
cd source/spiderweb
python samples/spw_fixtures.py sample --out samples/synthetic_sample_book/files --books books
python engine/spiderweb_package.py books/SYNTHETIC_SAMPLE_CLEAN.json out/clean_candidate --build-mode CANDIDATE
python engine/spiderweb_package.py books/SYNTHETIC_SAMPLE_CLEAN.json out/clean_release   --build-mode RELEASE
python engine/spiderweb_package.py books/SYNTHETIC_SAMPLE_PENDING.json out/pending      --build-mode CANDIDATE
spiderweb.cmd SYNTHETIC_SAMPLE_CLEAN        (Windows; set SPW_PY to the interpreter that has PyMuPDF and Pillow)
```
RUN on Windows in the scratch copy. Measured: CANDIDATE exit 0 (`PAPERBACK` and `HARDCOVER` CANDIDATE_NOT_FOR_RELEASE, `KINDLE` not PASS only for kindle.epubcheck UNAVAILABLE); RELEASE exit 3 (PAPERBACK READY, HARDCOVER READY, KINDLE BLOCKED); the PENDING profile exit 1 (shared.founder_release_decision FAIL on all three formats); `spiderweb.cmd SYNTHETIC_SAMPLE_CLEAN` exit 3 (it runs the checker without --build-mode, which behaves as RELEASE); the clean sample with PATH lacking pandoc, pdftotext and java: exit 0, identical verdicts. NOT RUN on Linux (no PyMuPDF or Pillow there).

## Step 8 -- run the tests, counted
`python tools/run_suites.py [--adversarial]` (it generates the binary fixtures offline, cleans PYTHONPATH, turns the loopback-only network guard on and writes raw output to TEST_RESULTS/_last_run_<platform>/). Judge the COUNTS, never the exit status. RUN from a FRESH EXTRACTION of the first archive on 2026-12-12 (the tables with all nine suites, the RT01 suite and the WSL numbers are in TEST_RESULTS/TABLES.md; raw files in TEST_RESULTS/FRESH_EXTRACTION_OF_FIRST_ARCHIVE_*):
- Windows, CPython 3.15.2: PASS 55, FAIL 19, ERROR 0, 903 assertions over the nine suites (7 + 10 + 30 PASS in the three that can run; the two end-to-end suites 4 of 12 and 4 of 15; the four Java suites refuse, exit 2); equal to the pre-seal run and to the 2026-12-11 run.
- WSL Ubuntu-24.04, CPython 3.12.3 (no PyMuPDF, Pillow, pypdf, playwright, pandoc, pdftotext): PASS 16, FAIL 23, ERROR 8, 208 assertions. The first archive printed 18 / 21 / 8 here by mistake (ERRATA_TO_FIRST_SEAL.md).
- New in r2: `test_rt01_serious11.py` (4 tests: 2 PASS, 2 FAIL = the defect reproduced) and `tests/adversarial/adv_spiderweb.py` (10 rows: 5 DEFEATED, 4 HELD, 1 OBSERVED); Windows only (they need PyMuPDF and, for RT01, pandoc and pdftotext).
- NOT RE-RUN from the r2 extraction inside this document: a document cannot hold the result of running itself; those counts are in PRODUCTS_BUILD_LOG.md and in the file CLT10_SPIDERWEB_STANDALONE_ENGINEERING_r2_EXTRACTION_RUN.txt beside the archive.

## Known traps
- A stray PYTHONPATH pointing at another interpreter's packages breaks the Pillow import and the checker then reports a cover FAIL (SPW-N13); run_suites.py removes it.
- The e2e fixtures are written into `source/spiderweb/control_arm/fixtures/{covers,db}`; verify_release.py ignores generated paths, so verify BEFORE or AFTER running the tests alike.
- The launcher is Windows-only (SPW-N15): on Linux call `engine/spiderweb_package.py` directly.
