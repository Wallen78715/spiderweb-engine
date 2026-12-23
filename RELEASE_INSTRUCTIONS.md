# RELEASE_INSTRUCTIONS.md -- SPIDERWEB (CLT10)

**Verdict today: NOT RELEASABLE.** Conditions not met are listed below. This is an engineering verdict; the word commercially ready is not used and no customer, revenue or deployment exists in the evidence.

## 1. What must be true before a release
| id | condition | how to check | state (2026-12-12) |
|---|---|---|---|
| R1 | the archive installs on a clean Windows and a clean Linux machine | INSTALLATION_GUIDE.md steps 0-6, then `check_environment.py` exit 0 | NOT RUN |
| R2 | every suite runs and is counted; the e2e suites pass on a renderer | `python tools/run_suites.py` | NOT MET: 55 PASS / 19 FAIL on Windows, 4 suites refuse |
| R3 | if Java and EPUBCheck are required: the four *_v182j* suites load and pass | `EPUBCHECK_JAR=... python tools/run_suites.py --keep-epubcheck-env` | NOT MET |
| R4 | the checker's fail-open cases are closed, each with a control that failed first (DG-5.1, DG-5.4) | adversarial tests; the v1.1 file stays byte-identical | NOT MET |
| R5 | RT01 SERIOUS-11 has a test and it passes | `python tools/run_suites.py --only test_rt01_serious11` | NOT MET: the test is written and FAILS 2 of 4 (defect reproduced) |
| R6 | no credential-shaped text, no key file name | `python tools/credscan.py scan <folder> --gate <gate tools folder>`; plant a control, see it found, remove it | MET at the seal: SECURITY_FINDINGS.md section 6 |
| R7 | no text of the founder's books | `python tools/booktext_gate.py --corpus <his files> --target <folder>` (counts only) | MET at the seal; his decision on his text is open |
| R8 | a licence and a version file exist; the PyMuPDF licence question is answered | files in the root | NOT MET |
| R9 | an adversarial battery of at least five attacks, each HELD or recorded as a defect | `python tests/adversarial/adv_spiderweb.py` | RUN: 10 rows, 5 DEFEATED (A01, A02a, A02b, A03, A06), 4 HELD, 1 OBSERVED: NOT MET until the DEFEATED rows hold |
| R10 | an install proof from the sealed archive's extraction on both platforms | see R1 | NOT RUN |
| R11 | independent validation | a person or tool outside the model family that built this | NOT DONE; the column stays empty |

## 2. The gates and how to run them
- Checker, candidate: `python engine/spiderweb_package.py books/BOOK.json OUT --build-mode CANDIDATE` -- exit 0 every format passes its checks (UNAVAILABLE checks allowed); 1 a CANDIDATE check failed; 2 the engine could not run (says nothing about the book); 3 at least one format BLOCKED.
- Checker, release: the same with `--build-mode RELEASE` (this is also what `spiderweb.cmd` does): every mandatory check must be exactly PASS; UNAVAILABLE is never PASS.
- Output folder: must not exist or be empty (the checker refuses a non-empty one, READ). Nothing is uploaded.
- Suites: `python tools/run_suites.py`; before-and-after comparison file: TEST_RESULTS/BEFORE_AFTER_COMPARISON.tsv.
- Integrity: `python tools/verify_release.py`.

## 3. What only the founder decides
His book text (default out); the licence; browser by download or offline runtime; whether Java and EPUBCheck are required; the engine of record; series metadata (SWP-S22); the release decision of a real book; whether synthetic fixtures may stand in for the authors' control arm.

## 4. What this collection does not prove
No network step; no Java run; no real render (the RT01 and adversarial work uses a stand-in renderer and made-up books); nothing from a machine other than one Windows host and one WSL image. See KNOWN_LIMITATIONS.md.
