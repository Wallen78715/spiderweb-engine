# README_START_HERE.md -- CLT10_SPIDERWEB_STANDALONE_ENGINEERING_r3b

**r3b is the sealed r2 collection plus 5 change sets, one per defect (four repairs in the book checker and the v1.8.2 build engine, one runner change), and one written-but-not-applied change set.** r2 (`CLT10_SPIDERWEB_STANDALONE_ENGINEERING_r2.zip`, sha256 `2e7110324c3ecbc53c45e5d68f59eca5b6ed02e9332105cd5479935eb87e74e0`, 2,218,652 bytes) and the first seal are not touched. Verdict unchanged: **NOT RELEASABLE**; maturity: the checker `spiderweb_package.py` INTERNALLY_TESTED, the build engine SOURCE_RECOVERED; INDEPENDENTLY_VALIDATED empty (one model family built and judged this). Nothing here publishes, uploads or contacts anything; nothing child-facing is part of it (package 04 with CYBERLOCK is not started).

**r3b supersedes r3** (`CLT10_SPIDERWEB_STANDALONE_ENGINEERING_r3.zip`, sha256 `774f06e47ac1d990da4171a1a37c881c7e203a2038b11e64fd06d4a5b9ced122`, 2795782 bytes, not touched). The product files and every count are the same. What changed is the packaging of the change sets: in r3 the patches of DG-5.4 and DG-5.4b carried three lines of context and overlapped, so `tools/apply_change_set.py` (v1.0) refused DG-5.4b after DG-5.4, and it printed REFUSED for a change set that was already applied when another applied change set had also changed its file. r3b re-cuts the patches with one line of context and ships the tool as v1.1 (R3-6).

Built 2026-12-12 by the STANDALONE PRODUCTS seat. MEASURED = I ran it and counted; READ = a file says so; INFERRED; UNKNOWN. The r2 text follows this block unchanged; where it differs, this block wins. No text of the founder's books is in this archive (book-text gate result: `TEST_RESULTS/r3/SEAL_SCANS.md`).

## R3-1 What r3 changes (details and raw output in `CHANGE_SETS/<id>/README.md`)
| id | what | status | the check, counted: before => after |
|---|---|---|---|
| SW-00 | The suite runner counts optional new suites (the instrument) | APPLIED | the runner counts 13 suites instead of 10 (R3-2) |
| DG-5.1 | Specialist gates SG-### are visible to the founder-decision check (closes DG-5.1 for the status-line reader) | APPLIED | Windows: RESULT test_dg51_specialist_gates.py: {"FAIL": 4, "PASS": 2} => RESULT test_dg51_specialist_gates.py: {"PASS": 6}<br>Linux: RESULT test_dg51_specialist_gates.py: {"FAIL": 4, "PASS": 2} => RESULT test_dg51_specialist_gates.py: {"PASS": 6} |
| DG-5.4 | A question is not a decision; 'close A and B but leave C open' leaves C open (closes DG-5.4) | APPLIED | Windows: RESULT test_dg54_decision_reader.py: {"FAIL": 3, "PASS": 4} => RESULT test_dg54_decision_reader.py: {"PASS": 7}<br>Linux: RESULT test_dg54_decision_reader.py: {"FAIL": 3, "PASS": 4} => RESULT test_dg54_decision_reader.py: {"PASS": 7} |
| DG-5.4b | 'I do not approve closing RT-537' is no longer read as a close (new defect, found by this seat) | APPLIED | Windows: RESULT test_dg54b_negated_closing.py: {"FAIL": 2, "PASS": 3} => RESULT test_dg54b_negated_closing.py: {"PASS": 5}<br>Linux: RESULT test_dg54b_negated_closing.py: {"FAIL": 2, "PASS": 3} => RESULT test_dg54b_negated_closing.py: {"PASS": 5} |
| RT01-SERIOUS-11 | A margin that never settles ends with a FAIL verdict, not a KeyError (closes RT01 SERIOUS-11 in the v1.8.2 build engine) | APPLIED | Windows: RESULT test_rt01_serious11.py: {"FAIL": 2, "PASS": 2} => RESULT test_rt01_serious11.py: {"PASS": 3, "SKIP": 1}<br>Linux: RESULT test_rt01_serious11.py: {"SKIP": 4} => RESULT test_rt01_serious11.py: {"SKIP": 4} |
| RT01-SERIOUS-11-v181 | The same repair for the pinned v1.8.1 engine, with its new pin -- NOT APPLIED | NOT APPLIED | Windows: RESULT test_rt01_serious11.py with PP_PATH = the v1.8.1 engine of this tree: {"FAIL": 2, "PASS": 2} => RESULT test_rt01_serious11.py with PP_PATH = the v1.8.1 engine of this tree: {"PASS": 3, "SKIP": 1}<br>Linux: RESULT test_rt01_serious11.py with PP_PATH = the v1.8.1 engine of this tree: {"SKIP": 4} => RESULT test_rt01_serious11.py with PP_PATH = the v1.8.1 engine of this tree: {"SKIP": 4} |

## R3-2 The whole suite run, before and after (`tools/run_suites.py --adversarial`; r2 = 10 suites, r3 = 13)
Baseline = a fresh extraction of the sealed r2 zip, run now. The Linux image has none of PyMuPDF, Pillow, pypdf, pandoc, playwright or Java, so its counts are Linux counts, are far lower than Windows, and are never a Windows result. The Linux runs were made on clean per-platform copies of the r2 content plus the change; a first set made on trees that a Windows run had already filled with generated end-to-end fixtures gave different Linux counts (the cause the r2 erratum already names) and is not packaged.

| platform | PASS / FAIL / ERROR (skipped) | suites | assertions executed | suites with no rows | against the baseline |
|---|---|---|---|---|---|
| Windows (Python 3.15.2) | 57 / 21 / 0 (skipped 0) | 10 | 916 | 4 | baseline |
| Linux under WSL (Python 3.12.3; no PyMuPDF, Pillow, pypdf, pandoc, playwright, Java) | 16 / 23 / 8 (skipped 4) | 10 | 208 | 4 | baseline |

The r3 tree (all applied change sets):

| platform | PASS / FAIL / ERROR (skipped) | suites | assertions executed | suites with no rows | against the baseline |
|---|---|---|---|---|---|
| Windows (Python 3.15.2) | 76 / 19 / 0 (skipped 1) | 13 | 1006 | 4 | +19 PASS, -2 FAIL, +0 ERROR, +90 assertions |
| Linux under WSL (Python 3.12.3; no PyMuPDF, Pillow, pypdf, pandoc, playwright, Java) | 34 / 23 / 8 (skipped 4) | 13 | 297 | 4 | +18 PASS, +0 FAIL, +0 ERROR, +89 assertions |

Single-change runs (each tree = r2 + SW-00 + that change set): DG-5.1, DG-5.4, DG-5.4b, RT01-SERIOUS-11:
- DG-5.1: Windows 63 / 21 / 0 (skipped 0); Linux 22 / 23 / 8 (skipped 4)
- DG-5.4: Windows 64 / 21 / 0 (skipped 0); Linux 23 / 23 / 8 (skipped 4)
- DG-5.4b: Windows 62 / 21 / 0 (skipped 0); Linux 21 / 23 / 8 (skipped 4)
- RT01-SERIOUS-11: Windows 58 / 19 / 0 (skipped 1); Linux 16 / 23 / 8 (skipped 4)

## R3-3 The adversarial battery on the checker (Windows; `tests/adversarial/adv_spiderweb.py`, 10 rows)
| attack (tests/adversarial/adv_spiderweb.py) | r2 tree | r3 tree |
|---|---|---|
| A01 | DEFEATED | HELD |
| A02a | DEFEATED | HELD |
| A02b | DEFEATED | HELD |
| A03 | DEFEATED | HELD |
| A04 | HELD | HELD |
| A05 | HELD | HELD |
| A06 | DEFEATED | DEFEATED |
| A07 | HELD | HELD |
| A08 | HELD | HELD |
| A09 | OBSERVED | OBSERVED |
| **DEFEATED / HELD / OBSERVED** | 5 / 4 / 1 | 1 / 8 / 1 |

## R3-4 Not run, not closed
- NOT RUN: Java, EPUBCheck 5.2.1, playwright and Chromium (nothing installed; the four Java suites refuse to load and the end-to-end suites fail for the missing renderer, as in r2). The adversarial battery and the RT01 test under Linux (they need PyMuPDF, pandoc, pdftotext).
- Open after r3, with the reason: A06 (a PDF with a JavaScript OpenAction passes the PDF gates: a new gate and a changed required-gate list, not attempted for want of budget); A07 (an empty format list ends in a traceback with a non-zero exit: fail-closed but not a clean refusal); A09 homoglyph author (OBSERVED); DG-5.2 (SPECIALIST_GATES.csv never read), DG-5.3, SWP-F03 to F05, S01 to S22, X01 to X03 (not addressed; see DEFECT_REGISTER.tsv).
- Not applied: RT01-SERIOUS-11-v181 (it moves the engine pin).

## R3-5 Decisions only the founder can make (r3 additions)
D-S1 Questions in a decision file are ignored as evidence (a question followed by a plain 'close' still releases): is that the reading wanted? D-S2 Move the v1.8.1 pin (apply RT01-SERIOUS-11-v181) or keep the pinned bytes and fix only v1.8.2. D-S3 Whether SG-### gates should be read from `SPECIALIST_GATES.csv` instead of the status line (DG-5.2). The r2 decisions stay open.

## R3-6 Composition of the change sets (MEASURED 2026-12-12 with `tools/apply_change_set.py` v1.1 on a fresh extraction of the r2 zip)
SW-00, DG-5.1, DG-5.4, DG-5.4b, RT01-SERIOUS-11 applied in this order give this tree file for file (0 files differ); applied in the order SW-00, DG-5.4b, DG-5.4, DG-5.1, RT01-SERIOUS-11 they give the same tree; every change set alone passes `git -c core.autocrlf=false apply --check` on the r2 tree; a dry run of each applied change set on the composed tree says ALREADY_APPLIED; reversing all of them returns the r2 content exactly (0 files differ).

---
<!-- the r2 README text, as sealed, follows; where it differs from the r3 block above, the r3 block wins -->

# SPIDERWEB -- standalone engineering collection CLT10_SPIDERWEB_STANDALONE_ENGINEERING_r2 (2026-12-12T08:23:34Z)

**Read this paragraph first.** This r2 archive supersedes the first seal `CLT10_SPIDERWEB_STANDALONE_ENGINEERING.zip` (sha256 begins e0375ccc85f74b07; it is untouched; its corrections are in ERRATA_TO_FIRST_SEAL.md). SPIDERWEB checks a typeset book against KDP's rules and assembles an upload set (`engine/spiderweb_package.py`, started on Windows by `spiderweb.cmd`), on top of a canonical build engine (`engine/publish_pipeline_v1.8.1_failclosed.py`, newer `v1.8.2_livegates.py`). **RUNS** (MEASURED on 2026-12-12 from a FRESH EXTRACTION of the first archive; Windows, CPython 3.15.2, no network, no Java, no playwright): the checker on a made-up sample book (CANDIDATE exit 0; RELEASE exit 3 because the Kindle EPUBCheck is unavailable; a pending founder decision exit 1) and 47 of 47 tests in the three suites that can run (7 + 10 + 30; 787 assertions); the counts are equal before the path-literal repair (2026-12-11), after it, and from the fresh extraction. **FAILS:** the build engine cannot render because `playwright` is neither installed nor declared in the zone (the two end-to-end suites pass 4 of 12 and 4 of 15 tests); the four Java suites refuse to load without Java and EPUBCheck; under WSL (Python 3.12.3, no PyMuPDF or Pillow) the nine suites give 16 PASS / 23 FAIL / 8 ERROR (the first archive's 18/21/8 was wrong). **NEW IN r2:** the test for RT01 SERIOUS-11 (a stand-in for the renderer scripts the page counts 150, 151, 150) REPRODUCES the documented defect in both build engines: the margin loop ends without a verdict and the build crashes with `KeyError: 'page_count_band'` (exit 1, no PREFLIGHT.json, seven unapproved files left, no quarantine marker; 2 of 4 tests FAIL, 2 PASS); an adversarial battery against the checker gives 5 DEFEATED (a specialist gate SG-101 is invisible; 'Close ...? No.' and an unanswered question read as approvals; 'but leave RT-537 open' reads as an approval; a PDF with a JavaScript action passes), 4 HELD and 1 OBSERVED. **MISSING:** a renderer environment, Java and EPUBCheck, a licence, any independent validation, the repair of the defects above. **Maturity I can defend:** INTERNALLY_TESTED for the checker (`spiderweb_package.py`), SOURCE_RECOVERED for the build engine; INDEPENDENTLY_VALIDATED stays empty. **NOT RELEASABLE.** No customer, revenue or deployment is claimed.

**What was and was not re-run (plain words).** Counts in this document come from a fresh extraction of the FIRST archive (nine suites, Windows and WSL) and, for the RT01 suite and the adversarial battery, from a scratch extraction of it with the new files copied in. The r2 archive's own extraction was re-checked by the seal (zip test, member list, SHA256SUMS, verify_release.py, credscan, withdrawn-name count, private-author check, book-text gate, the suites on both platforms, the transport gate); a document cannot hold the result of running itself, so those results are in PRODUCTS_BUILD_LOG.md and in the file CLT10_SPIDERWEB_STANDALONE_ENGINEERING_r2_EXTRACTION_RUN.txt beside the archive. NOT RUN anywhere: pip install, the browser download, any Java or EPUBCheck run, any real render; the install scripts were run only in their offline mode.

## Evidence words
MEASURED = this seat ran it and counted; READ = a document or file says so and it was not re-run; INFERRED; UNKNOWN. Maturity words: CONCEPT, SOURCE_RECOVERED, IMPLEMENTED, INTERNALLY_TESTED, INTEGRATION_TESTED, RELEASE_CANDIDATE.

## Where to start
```
python tools/verify_release.py                      # integrity of the extraction (standard library only)
python install/check_environment.py --profile all   # what this machine has and what each missing piece breaks (offline)
python tools/run_suites.py --adversarial            # the nine suites, the RT01 suite and the adversarial battery, counted (binary fixtures are generated offline)
```
then INSTALLATION_GUIDE.md (steps, each marked RUN or NOT RUN), PRODUCT_PLAN.md (what the product is and the ordered steps with acceptance tests), RELEASE_INSTRUCTIONS.md (the conditions of a release and who decides), DEFECT_REGISTER.tsv (47 rows: id, evidence tier, evidence, how to reproduce, status), KNOWN_LIMITATIONS.md, SECURITY_FINDINGS.md, DEPENDENCIES.md and requirements.txt.

## Map
- `source/spiderweb/` -- the zone's source, byte-identical to the live zone except ten path-literal patches: `engine/` (both build-engine versions, `spiderweb_package.py` v1.1, and `engine/lineage/`), `tests/` (nine runnable suites, `test_rt01_serious11.py` with its stand-in renderer `rt01_stub/`, `adversarial/adv_spiderweb.py`, the authors' counting runner, `tests/S1_work/` with the older lineage v1.7, v1.7.1, v1.8, and the authors' harness scripts, carried as evidence), `tools/`, `control_arm/` (generators, predeclared plans and the synthetic text fixtures), `dead_gates_evidence/` (the authors' measurements of the gates), `00_DEAD_GATES_FIXED.md`, `spiderweb.cmd`; and new: `samples/spw_fixtures.py` (generates the binary fixtures and the made-up sample book offline).
- `install/` -- install_windows.ps1, install_linux.sh, check_environment.py. `tools/` -- run_suites.py, verify_release.py, credscan.py (+ the gate's patterns), booktext_gate.py, netblock/ (loopback-only network guard).
- `patches/applied/` -- the ten diffs of the path-literal repair (release copy only; the zone is untouched: hashes in SOURCE_PROVENANCE.tsv).
- `not_carried/NOT_CARRIED.tsv` -- everything left out, with sizes and reasons. `provenance/P10_VS_LIVE.tsv` -- the hash comparison with package 10. `TEST_RESULTS/` -- raw results before (2026-12-11), pre-seal and from a fresh extraction (2026-12-12), TABLES.md, BEFORE_AFTER_COMPARISON.tsv, the RT01 and adversarial results and the transport-gate receipts. `ERRATA_TO_FIRST_SEAL.md` -- what the first archive got wrong. `SECURITY/` -- seal-time scan results.

## Which engine is the baseline (newest, most complete, what runs)
Newest: `publish_pipeline_v1.8.2_livegates.py` (132,945 bytes). Most functionally complete: v1.8.2 together with `spiderweb_package.py` v1.1, which carries the ports of the three print-geometry gates (READ in 00_DEAD_GATES_FIXED.md; they were dead in v1.8.1 and bite in v1.8.2). What runs here: the checker, and the unit suites of both build-engine versions (v1.8.1 7 of 7, v1.8.2 10 of 10); both versions fail their end-to-end suites without a renderer. So the newest and the most complete are the same code line, and by what runs here the two build versions are level. For a real book the zone's own status note advises the checker `spiderweb_package.py` v1.1 and not publish_pipeline v1.8.1, with a hand check of every SG gate (READ, section 6). All three files are carried.

## Package 10
The copy of the zone inside `10_SOFTWARE_COMPLETION_OPPORTUNITIES.zip` (read in place at the held location; 158,485,315 bytes; sha256 begins db6ae11c220a2bf1; 1,863 members) holds 82 members of this zone. MEASURED: 65 are byte-identical to the live files, 0 differ, 17 exist only in package 10 (`RELEASE_INSTRUCTIONS.md` and a blocked test run `out_test1/`). The live zone holds 55,363 files (5,615,066,551 bytes). Nothing was copied out of package 10; `provenance/P10_VS_LIVE.tsv` holds hashes only.

## Not carried (sizes MEASURED from the live zone; every file is listed in not_carried/NOT_CARRIED.tsv, 305 rows)
| folder | bytes | what and why |
|---|---|---|
| `CA/` | 4,510,749,095 | 52322 files: control-arm run outputs (52,322 files: PDF/EPUB/MD/JSON renders of earlier runs, derived from synthetic and from the founder's  |
| `out/` | 266,366,621 | 255 files: build outputs of earlier runs (include renders of his book) |
| `runs/` | 123,497 | 66 files: run logs and hashes of earlier seats (66 small files) |
| `runtime/` | 456,911,703 | 2004 files: the earlier environment: venv315 + Chromium headless shell (not source; re-created by install/) |
| `L/` | 77,614,632 | 123 files: old work folder (scratchpad copy of the authors' layout, databases, PDFs) |
| `books/` | 382,058 | 4 files: founder's book profiles and the editable master of WWW_I (his text; staying out is the default, his decision is open) |
| `inputs/` | 47,744,644 | 16 files: founder's typeset WWW_I files (interiors, covers, EPUB, DOCX, a submitted-files zip: his text) |
| `evidence/` | 54,118 | 2 files: two PDF probes of the renderer (binary): regenerate with tools/probe_playwright.py |
| `tests/S2_dbcand/` | 173,154,304 | 3 files: old work folder: three SQLite databases of the authors' S2 harness |
| `tests/S1_work/ (CARRIED, text only)` | 0 | 24 files: carried: it holds the lineage v1.7, v1.7.1 and v1.8 of the build engine and the authors' own suites |
Besides the folders, individual files are listed (245,639,721 bytes): the founder's book-derived fixtures (`control_arm/pkg_fixtures`) and `tools/write_final_report.py` (two lines quote his text), the binary evidence of the gates, and three binary fixtures that `samples/spw_fixtures.py e2e` regenerates. His book text stays out; his decision on that is open and staying out is the default.

## Binary files
In this archive: 0 (NUL-byte census at the seal). Binary files that the tests need are regenerated offline by `samples/spw_fixtures.py`: `e2e` (two Kindle cover JPEGs, one SQLite file), `sample` (the made-up book: PDFs, EPUB, JPEG, metadata, two profiles) and `pkgfix` (the 30 planted-defect fixtures of the checker). Regenerating needs PyMuPDF and Pillow, and pandoc for the sample EPUB.

## Reused, and written new
Reused: the zone's source and its `unittest_counting_runner_v2.py`; from the earlier WHITEBOXX release: the loopback-only network guard, `verify_release.py`, `credscan.py` and the gate's patterns (adapted). Written new in this seat: `samples/spw_fixtures.py`, `install/*`, `tools/run_suites.py`, `tools/booktext_gate.py`, `tests/test_rt01_serious11.py`, `tests/rt01_stub/`, `tests/adversarial/adv_spiderweb.py`, `requirements.txt` and every document in the root.

## Rules kept
Nothing in the zone or in package 10 was modified, moved or copied out; nothing was uploaded or sent; no network was used; no credential, key or private name appears (scans in SECURITY_FINDINGS.md section 6); nothing child-facing or clinical is present or enabled; INDEPENDENTLY_VALIDATED is empty.
