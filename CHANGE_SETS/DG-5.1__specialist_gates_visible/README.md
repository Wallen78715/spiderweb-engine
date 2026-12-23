# DG-5.1 -- Specialist gates SG-### are visible to the founder-decision check (closes DG-5.1 for the status-line reader)

**Status in this release (r3): APPLIED.**

## The defect
`engine/spiderweb_package.py` `open_gates_from()` collected only `RT-###` after 'WAITS FOR YOUR (GATE) DECISION(S)'. A gate named `SG-###` was invisible, `check_founder_decision()` received an empty list and returned PASS: the checker failed open (authors' DG-5.1, FATAL; adversarial row A01 DEFEATED in r2).

## The change
One regular expression: `\b(?:RT|SG)-\d{3}\b`. New test `tests/test_dg51_specialist_gates.py` (6 tests, standard library only).

| file | kind | sha256 before | sha256 after | bytes before | bytes after |
|---|---|---|---|---|---|
| `source/spiderweb/engine/spiderweb_package.py` | modify | `45b0f1dcab9d7fba` | `304b9c0e99302b36` | 49180 | 49242 |
| `source/spiderweb/tests/test_dg51_specialist_gates.py` | add | `-` | `d2f20bb226d9cd6b` | None | 2598 |

Files here: `change.patch` (unified diff), `change_set.json`, `changed_files/` (after), `original_files/` (before), `verify.py`, `RESULTS/` (raw output of `verify.py`, Windows and Linux).

## The check, before and after (MEASURED)
The six tests of the new suite, before (change not applied, test file present) and after, on both platforms; and, on Windows, the adversarial row A01 of the full run (README R3-3).

Command: `python CHANGE_SETS/DG-5.1__specialist_gates_visible/verify.py --root .`

Headline: Windows: RESULT test_dg51_specialist_gates.py: {"FAIL": 4, "PASS": 2} => RESULT test_dg51_specialist_gates.py: {"PASS": 6}<br>Linux: RESULT test_dg51_specialist_gates.py: {"FAIL": 4, "PASS": 2} => RESULT test_dg51_specialist_gates.py: {"PASS": 6}

**before, Windows** (`RESULTS/before_windows.txt`)
```
# DG-5.1 before on win | tree T_b51 | exit 0 | 2 s
DG-5.1 | RESULT test_dg51_specialist_gates.py: {"FAIL": 4, "PASS": 2}; not passing: ['suite_under_test.DG51.test_01_a_specialist_gate_in_the_status_line_is_seen', 'suite_under_test.DG51.test_02_both_kinds_together_are_seen_and_sorted', 'suite_under_test.DG51.test_03_an_open_specialist_gate_with_no_d
```

**after, Windows** (`RESULTS/after_windows.txt`)
```
# DG-5.1 after on win | tree T_a51 | exit 0 | 3 s
DG-5.1 | RESULT test_dg51_specialist_gates.py: {"PASS": 6}; not passing: []
```

**before, Linux under WSL** (`RESULTS/before_wsl.txt`)
```
# DG-5.1 before on wsl | tree T_b51 | exit 0 | 3 s
DG-5.1 | RESULT test_dg51_specialist_gates.py: {"FAIL": 4, "PASS": 2}; not passing: ['suite_under_test.DG51.test_01_a_specialist_gate_in_the_status_line_is_seen', 'suite_under_test.DG51.test_02_both_kinds_together_are_seen_and_sorted', 'suite_under_test.DG51.test_03_an_open_specialist_gate_with_no_d
```

**after, Linux under WSL** (`RESULTS/after_wsl.txt`)
```
# DG-5.1 after on wsl | tree T_a51 | exit 0 | 3 s
DG-5.1 | RESULT test_dg51_specialist_gates.py: {"PASS": 6}; not passing: []
```

## The whole suite run, before and after (MEASURED; `tools/run_suites.py --adversarial`)

| platform | PASS / FAIL / ERROR (skipped) | suites | assertions executed | suites with no rows | against the baseline |
|---|---|---|---|---|---|
| Windows (Python 3.15.2) | 63 / 21 / 0 (skipped 0) | 11 | 940 | 4 | +6 PASS, +0 FAIL, +0 ERROR, +24 assertions |
| Linux under WSL (Python 3.12.3; no PyMuPDF, Pillow, pypdf, pandoc, playwright, Java) | 22 / 23 / 8 (skipped 4) | 11 | 232 | 4 | +6 PASS, +0 FAIL, +0 ERROR, +24 assertions |

**Suites whose counts changed, Windows (Python 3.15.2):**
```
test_dg51_specialist_gates.py: "absent" (- assertions) -> {"PASS": 6} (24 assertions)
```

**Suites whose counts changed, Linux under WSL (Python 3.12.3; no PyMuPDF, Pillow, pypdf, pandoc, playwright, Java):**
```
test_dg51_specialist_gates.py: "absent" (- assertions) -> {"PASS": 6} (24 assertions)
```

## Apply, reverse
```
python tools/apply_change_set.py CHANGE_SETS/DG-5.1__specialist_gates_visible --dry-run
python tools/apply_change_set.py CHANGE_SETS/DG-5.1__specialist_gates_visible
python tools/apply_change_set.py CHANGE_SETS/DG-5.1__specialist_gates_visible --reverse
git -c core.autocrlf=false apply --check --whitespace=nowarn CHANGE_SETS/DG-5.1__specialist_gates_visible/change.patch
```

## Limits, and what only the founder can decide
`SPECIALIST_GATES.csv`, which links SG numbers to RT numbers, is still never read (DG-5.2, open); ids with other than three digits are not collected; only the status-line phrase is read.
