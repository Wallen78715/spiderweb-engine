# Test counts (MEASURED 2026-12-12). Command: `python tools/run_suites.py`; counting runner tests/unittest_counting_runner_v2.py; loopback-only network guard on

## Windows 11, CPython 3.15.2, FRESH EXTRACTION of the first archive CLT10_SPIDERWEB_STANDALONE_ENGINEERING.zip (PyMuPDF 1.28.2, pypdf 7.2.0, Pillow 13.0.0; no playwright, no Java). Equal to the pre-seal run and to the 2026-12-11 run for every suite (BEFORE_AFTER_COMPARISON.tsv).

| suite | tests | PASS | FAIL | ERROR | assertions | exit | note |
|---|---|---|---|---|---|---|---|
| `test_gate_units_v181.py` | 7 | 7 | 0 | 0 | 61 | 0 |  |
| `test_gate_units_v182.py` | 10 | 10 | 0 | 0 | 186 | 0 |  |
| `test_package_verifier.py` | 30 | 30 | 0 | 0 | 540 | 0 |  |
| `test_failclosed_e2e.py` | 12 | 4 | 8 | 0 | 55 | 1 |  |
| `test_failclosed_e2e_v182.py` | 15 | 4 | 11 | 0 | 61 | 1 |  |
| `test_gate_units_v182j.py` | 0 | 0 | 0 | 0 | 0 | 2 | IMPORT_ERROR SystemExit: v182j needs EPUBCHECK_JAR (an existing jar) and java on PATH: jar='' java=N |
| `test_gate_units_v182j2.py` | 0 | 0 | 0 | 0 | 0 | 2 | IMPORT_ERROR SystemExit: v182j needs EPUBCHECK_JAR (an existing jar) and java on PATH: jar='' java=N |
| `test_failclosed_e2e_v182j.py` | 0 | 0 | 0 | 0 | 0 | 2 | IMPORT_ERROR SystemExit: v182j needs EPUBCHECK_JAR (an existing jar) and java on PATH: jar='' java=N |
| `test_failclosed_e2e_v182j2.py` | 0 | 0 | 0 | 0 | 0 | 2 | IMPORT_ERROR SystemExit: v182j needs EPUBCHECK_JAR (an existing jar) and java on PATH: jar='' java=N |

## WSL Ubuntu-24.04, CPython 3.12.3, FRESH EXTRACTION of the first archive (none of PyMuPDF, Pillow, pypdf, playwright; no pandoc, pdftotext, java). The first archive printed 18 PASS / 21 FAIL / 8 ERROR here: that run shared a folder with fixtures made by the Windows run and is SUPERSEDED (ERRATA_TO_FIRST_SEAL.md).

| suite | tests | PASS | FAIL | ERROR | assertions | exit | note |
|---|---|---|---|---|---|---|---|
| `test_gate_units_v181.py` | 7 | 5 | 1 | 1 | 53 | 1 | ERROR        asserts=   0 test_U02_pdf_fonts_embedded ModuleNotFoundError: No module named 'pypdf' |
| `test_gate_units_v182.py` | 10 | 5 | 1 | 4 | 53 | 1 | ERROR        asserts=   0 test_U02_pdf_fonts_embedded ModuleNotFoundError: No module named 'pypdf' |
| `test_package_verifier.py` | 3 | 0 | 0 | 3 | 0 | 1 |  |
| `test_failclosed_e2e.py` | 12 | 3 | 9 | 0 | 48 | 1 |  |
| `test_failclosed_e2e_v182.py` | 15 | 3 | 12 | 0 | 54 | 1 |  |
| `test_gate_units_v182j.py` | 0 | 0 | 0 | 0 | 0 | 2 | IMPORT_ERROR SystemExit: v182j needs EPUBCHECK_JAR (an existing jar) and java on PATH: jar='' java=N |
| `test_gate_units_v182j2.py` | 0 | 0 | 0 | 0 | 0 | 2 | IMPORT_ERROR SystemExit: v182j needs EPUBCHECK_JAR (an existing jar) and java on PATH: jar='' java=N |
| `test_failclosed_e2e_v182j.py` | 0 | 0 | 0 | 0 | 0 | 2 | IMPORT_ERROR SystemExit: v182j needs EPUBCHECK_JAR (an existing jar) and java on PATH: jar='' java=N |
| `test_failclosed_e2e_v182j2.py` | 0 | 0 | 0 | 0 | 0 | 2 | IMPORT_ERROR SystemExit: v182j needs EPUBCHECK_JAR (an existing jar) and java on PATH: jar='' java=N |

## RT01 SERIOUS-11 suite (new; Windows, engine v1.8.2 and, with PP_PATH, v1.8.1 give the same four rows)

| suite | tests | PASS | FAIL | ERROR | assertions | exit | note |
|---|---|---|---|---|---|---|---|
| `test_rt01_serious11.py` | 4 | 2 | 2 | 0 | 13 | 1 |  |

## Adversarial battery (new; Windows): see RT01_AND_ADVERSARIAL_2026-12-12_windows_py3.15.2/ADVERSARIAL_RESULTS.txt and SECURITY_FINDINGS.md section 3.
