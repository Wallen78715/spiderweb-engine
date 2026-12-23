# DG-5.4b -- 'I do not approve closing RT-537' is no longer read as a close (new defect, found by this seat)

**Status in this release (r3): APPLIED.**

## The defect
The negation pattern ended in the literal `close`, so 'do not approve closing', 'not be closing' were not recognised as negations, while the close pattern accepted `closing`: `I do not approve closing RT-537. Close RT-536 and RT-538.` released all three gates (MEASURED on the r2 tree: PASS). Not in the authors' register.

## The change
The negation pattern ends in `clos(?:e|ed|es|ing)\b`. New test `tests/test_dg54b_negated_closing.py` (5 tests).

| file | kind | sha256 before | sha256 after | bytes before | bytes after |
|---|---|---|---|---|---|
| `source/spiderweb/engine/spiderweb_package.py` | modify | `45b0f1dcab9d7fba` | `15c2d88fb8535554` | 49180 | 49260 |
| `source/spiderweb/tests/test_dg54b_negated_closing.py` | add | `-` | `5d2555025d6f31fa` | None | 1952 |

Files here: `change.patch` (unified diff), `change_set.json`, `changed_files/` (after), `original_files/` (before), `verify.py`, `RESULTS/` (raw output of `verify.py`, Windows and Linux).

## The check, before and after (MEASURED)
The five tests, before and after, both platforms.

Command: `python CHANGE_SETS/DG-5.4b__negated_closing/verify.py --root .`

Headline: Windows: RESULT test_dg54b_negated_closing.py: {"FAIL": 2, "PASS": 3} => RESULT test_dg54b_negated_closing.py: {"PASS": 5}<br>Linux: RESULT test_dg54b_negated_closing.py: {"FAIL": 2, "PASS": 3} => RESULT test_dg54b_negated_closing.py: {"PASS": 5}

**before, Windows** (`RESULTS/before_windows.txt`)
```
# DG-5.4b before on win | tree T_b54b | exit 0 | 2 s
DG-5.4b | RESULT test_dg54b_negated_closing.py: {"FAIL": 2, "PASS": 3}; not passing: ['suite_under_test.DG54b.test_01_I_do_not_approve_closing_holds', 'suite_under_test.DG54b.test_02_we_will_not_be_closing_holds']
```

**after, Windows** (`RESULTS/after_windows.txt`)
```
# DG-5.4b after on win | tree T_a54b | exit 0 | 2 s
DG-5.4b | RESULT test_dg54b_negated_closing.py: {"PASS": 5}; not passing: []
```

**before, Linux under WSL** (`RESULTS/before_wsl.txt`)
```
# DG-5.4b before on wsl | tree T_b54b | exit 0 | 4 s
DG-5.4b | RESULT test_dg54b_negated_closing.py: {"FAIL": 2, "PASS": 3}; not passing: ['suite_under_test.DG54b.test_01_I_do_not_approve_closing_holds', 'suite_under_test.DG54b.test_02_we_will_not_be_closing_holds']
```

**after, Linux under WSL** (`RESULTS/after_wsl.txt`)
```
# DG-5.4b after on wsl | tree T_a54b | exit 0 | 6 s
DG-5.4b | RESULT test_dg54b_negated_closing.py: {"PASS": 5}; not passing: []
```

## The whole suite run, before and after (MEASURED; `tools/run_suites.py --adversarial`)

| platform | PASS / FAIL / ERROR (skipped) | suites | assertions executed | suites with no rows | against the baseline |
|---|---|---|---|---|---|
| Windows (Python 3.15.2) | 62 / 21 / 0 (skipped 0) | 11 | 937 | 4 | +5 PASS, +0 FAIL, +0 ERROR, +21 assertions |
| Linux under WSL (Python 3.12.3; no PyMuPDF, Pillow, pypdf, pandoc, playwright, Java) | 21 / 23 / 8 (skipped 4) | 11 | 229 | 4 | +5 PASS, +0 FAIL, +0 ERROR, +21 assertions |

**Suites whose counts changed, Windows (Python 3.15.2):**
```
test_dg54b_negated_closing.py: "absent" (- assertions) -> {"PASS": 5} (21 assertions)
```

**Suites whose counts changed, Linux under WSL (Python 3.12.3; no PyMuPDF, Pillow, pypdf, pandoc, playwright, Java):**
```
test_dg54b_negated_closing.py: "absent" (- assertions) -> {"PASS": 5} (21 assertions)
```

## Apply, reverse
```
python tools/apply_change_set.py CHANGE_SETS/DG-5.4b__negated_closing --dry-run
python tools/apply_change_set.py CHANGE_SETS/DG-5.4b__negated_closing
python tools/apply_change_set.py CHANGE_SETS/DG-5.4b__negated_closing --reverse
git -c core.autocrlf=false apply --check --whitespace=nowarn CHANGE_SETS/DG-5.4b__negated_closing/change.patch
```

## Limits, and what only the founder can decide
Other negation forms ('I refuse to close', 'closing is not approved') were not tested: UNKNOWN. Fail-closed means more refusals: a decision that is really an approval but is worded with a negation inside three words of 'close' is refused.
