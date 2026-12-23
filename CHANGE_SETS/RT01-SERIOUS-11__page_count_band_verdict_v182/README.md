# RT01-SERIOUS-11 -- A margin that never settles ends with a FAIL verdict, not a KeyError (closes RT01 SERIOUS-11 in the v1.8.2 build engine)

**Status in this release (r3): APPLIED (v1.8.2 only).**

## The defect
`engine/publish_pipeline_v1.8.2_livegates.py` makes up to three interior renders to settle the inside margin; when the page count kept moving between two margin bands the loop ended without setting `checks['page_count_band']`, and the build crashed with `KeyError: 'page_count_band'`, wrote no PREFLIGHT.json and left seven unapproved files (RT01-SERIOUS-11, SWP-S12; reproduced in r2 by `tests/test_rt01_serious11.py`).

## The change
After the loop: if no verdict was set, `page_count_band` is set to FAIL with the reason. The existing test `tests/test_rt01_serious11.py` is the test (it drives the loop with a scripted renderer stand-in; it needs PyMuPDF, pypdf, Pillow, pandoc and pdftotext and is skipped under WSL here).

| file | kind | sha256 before | sha256 after | bytes before | bytes after |
|---|---|---|---|---|---|
| `source/spiderweb/engine/publish_pipeline_v1.8.2_livegates.py` | modify | `977c5173d5f3dca9` | `37ef9d9c3e0ad15f` | 132945 | 133307 |

Files here: `change.patch` (unified diff), `change_set.json`, `changed_files/` (after), `original_files/` (before), `verify.py`, `RESULTS/` (raw output of `verify.py`, Windows and Linux).

## The check, before and after (MEASURED)
`tests/test_rt01_serious11.py` before and after (Windows counted; Linux skipped for the missing tools).

Command: `python CHANGE_SETS/RT01-SERIOUS-11__page_count_band_verdict_v182/verify.py --root .`

Headline: Windows: RESULT test_rt01_serious11.py: {"FAIL": 2, "PASS": 2} => RESULT test_rt01_serious11.py: {"PASS": 3, "SKIP": 1}<br>Linux: RESULT test_rt01_serious11.py: {"SKIP": 4} => RESULT test_rt01_serious11.py: {"SKIP": 4}

**before, Windows** (`RESULTS/before_windows.txt`)
```
# RT01-SERIOUS-11 before on win | tree base_x | exit 0 | 36 s
RT01-SERIOUS-11 | RESULT test_rt01_serious11.py: {"FAIL": 2, "PASS": 2}; not passing: ['suite_under_test.RT01Serious11.test_02_RT01_margin_never_settles_ends_with_a_verdict_not_a_traceback', 'suite_under_test.RT01Serious11.test_03_S12_a_crash_leaves_no_unquarantined_outputs']
```

**after, Windows** (`RESULTS/after_windows.txt`)
```
# RT01-SERIOUS-11 after on win | tree T_rt01 | exit 0 | 46 s
RT01-SERIOUS-11 | RESULT test_rt01_serious11.py: {"PASS": 3, "SKIP": 1}; not passing: []
```

**before, Linux under WSL** (`RESULTS/before_wsl.txt`)
```
# RT01-SERIOUS-11 before on wsl | tree base_x | exit 0 | 3 s
RT01-SERIOUS-11 | RESULT test_rt01_serious11.py: {"SKIP": 4}; not passing: []
```

**after, Linux under WSL** (`RESULTS/after_wsl.txt`)
```
# RT01-SERIOUS-11 after on wsl | tree T_rt01 | exit 0 | 3 s
RT01-SERIOUS-11 | RESULT test_rt01_serious11.py: {"SKIP": 4}; not passing: []
```

## The whole suite run, before and after (MEASURED; `tools/run_suites.py --adversarial`)

| platform | PASS / FAIL / ERROR (skipped) | suites | assertions executed | suites with no rows | against the baseline |
|---|---|---|---|---|---|
| Windows (Python 3.15.2) | 58 / 19 / 0 (skipped 1) | 10 | 917 | 4 | +1 PASS, -2 FAIL, +0 ERROR, +1 assertions |
| Linux under WSL (Python 3.12.3; no PyMuPDF, Pillow, pypdf, pandoc, playwright, Java) | 16 / 23 / 8 (skipped 4) | 10 | 208 | 4 | +0 PASS, +0 FAIL, +0 ERROR, +0 assertions |

**Suites whose counts changed, Windows (Python 3.15.2):**
```
test_rt01_serious11.py: {"FAIL": 2, "PASS": 2} (13 assertions) -> {"PASS": 3, "SKIP": 1} (14 assertions)
```

**Suites whose counts changed, Linux under WSL (Python 3.12.3; no PyMuPDF, Pillow, pypdf, pandoc, playwright, Java):**
```
none
```

## Apply, reverse
```
python tools/apply_change_set.py CHANGE_SETS/RT01-SERIOUS-11__page_count_band_verdict_v182 --dry-run
python tools/apply_change_set.py CHANGE_SETS/RT01-SERIOUS-11__page_count_band_verdict_v182
python tools/apply_change_set.py CHANGE_SETS/RT01-SERIOUS-11__page_count_band_verdict_v182 --reverse
git -c core.autocrlf=false apply --check --whitespace=nowarn CHANGE_SETS/RT01-SERIOUS-11__page_count_band_verdict_v182/change.patch
```

## Limits, and what only the founder can decide
Only the v1.8.2 engine is changed. The pinned v1.8.1 engine has the same loop (change set RT01-SERIOUS-11-v181, NOT APPLIED). A FAIL verdict then flows through the existing fail-closed path; this change set does not add the general rollback of partial outputs (SWP-S12 stays open).
