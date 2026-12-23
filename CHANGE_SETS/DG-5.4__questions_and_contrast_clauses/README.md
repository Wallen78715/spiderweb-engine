# DG-5.4 -- A question is not a decision; 'close A and B but leave C open' leaves C open (closes DG-5.4)

**Status in this release (r3): APPLIED.**

## The defect
`check_founder_decision()` split the decision file into sentences and counted any sentence naming a gate and containing 'close' as an approval: `Close RT-536, RT-537 and RT-538? No.` and the unanswered `Should I close RT-536, RT-537 and RT-538?` passed (A02a, A02b), and `Close RT-536 and RT-538 but leave RT-537 open.` closed all three because 'leave RT-537 open' did not match the hold pattern (A03). 3 adversarial rows DEFEATED in r2.

## The change
Question sentences (ending in `?`) are ignored as evidence; each sentence is judged clause by clause (a contrast word such as but/except/however starts a new clause); a hold phrase may have words between the verb and 'open' (`leave RT-537 open`, `stays open`). New test `tests/test_dg54_decision_reader.py` (7 tests).

| file | kind | sha256 before | sha256 after | bytes before | bytes after |
|---|---|---|---|---|---|
| `source/spiderweb/engine/spiderweb_package.py` | modify | `45b0f1dcab9d7fba` | `c2901b591500b508` | 49180 | 49747 |
| `source/spiderweb/tests/test_dg54_decision_reader.py` | add | `-` | `07c8af0099efca0c` | None | 2675 |

Files here: `change.patch` (unified diff), `change_set.json`, `changed_files/` (after), `original_files/` (before), `verify.py`, `RESULTS/` (raw output of `verify.py`, Windows and Linux).

## The check, before and after (MEASURED)
The seven tests, before and after, both platforms; adversarial rows A02a, A02b, A03 on Windows (README R3-3).

Command: `python CHANGE_SETS/DG-5.4__questions_and_contrast_clauses/verify.py --root .`

Headline: Windows: RESULT test_dg54_decision_reader.py: {"FAIL": 3, "PASS": 4} => RESULT test_dg54_decision_reader.py: {"PASS": 7}<br>Linux: RESULT test_dg54_decision_reader.py: {"FAIL": 3, "PASS": 4} => RESULT test_dg54_decision_reader.py: {"PASS": 7}

**before, Windows** (`RESULTS/before_windows.txt`)
```
# DG-5.4 before on win | tree T_b54 | exit 0 | 2 s
DG-5.4 | RESULT test_dg54_decision_reader.py: {"FAIL": 3, "PASS": 4}; not passing: ['suite_under_test.DG54.test_01_A02a_a_question_with_the_answer_no_is_not_an_approval', 'suite_under_test.DG54.test_02_A02b_an_unanswered_question_is_not_an_approval', 'suite_under_test.DG54.test_03_A03_close_two_but_
```

**after, Windows** (`RESULTS/after_windows.txt`)
```
# DG-5.4 after on win | tree T_a54 | exit 0 | 2 s
DG-5.4 | RESULT test_dg54_decision_reader.py: {"PASS": 7}; not passing: []
```

**before, Linux under WSL** (`RESULTS/before_wsl.txt`)
```
# DG-5.4 before on wsl | tree T_b54 | exit 0 | 5 s
DG-5.4 | RESULT test_dg54_decision_reader.py: {"FAIL": 3, "PASS": 4}; not passing: ['suite_under_test.DG54.test_01_A02a_a_question_with_the_answer_no_is_not_an_approval', 'suite_under_test.DG54.test_02_A02b_an_unanswered_question_is_not_an_approval', 'suite_under_test.DG54.test_03_A03_close_two_but_
```

**after, Linux under WSL** (`RESULTS/after_wsl.txt`)
```
# DG-5.4 after on wsl | tree T_a54 | exit 0 | 3 s
DG-5.4 | RESULT test_dg54_decision_reader.py: {"PASS": 7}; not passing: []
```

## The whole suite run, before and after (MEASURED; `tools/run_suites.py --adversarial`)

| platform | PASS / FAIL / ERROR (skipped) | suites | assertions executed | suites with no rows | against the baseline |
|---|---|---|---|---|---|
| Windows (Python 3.15.2) | 64 / 21 / 0 (skipped 0) | 11 | 960 | 4 | +7 PASS, +0 FAIL, +0 ERROR, +44 assertions |
| Linux under WSL (Python 3.12.3; no PyMuPDF, Pillow, pypdf, pandoc, playwright, Java) | 23 / 23 / 8 (skipped 4) | 11 | 252 | 4 | +7 PASS, +0 FAIL, +0 ERROR, +44 assertions |

**Suites whose counts changed, Windows (Python 3.15.2):**
```
test_dg54_decision_reader.py: "absent" (- assertions) -> {"PASS": 7} (44 assertions)
```

**Suites whose counts changed, Linux under WSL (Python 3.12.3; no PyMuPDF, Pillow, pypdf, pandoc, playwright, Java):**
```
test_dg54_decision_reader.py: "absent" (- assertions) -> {"PASS": 7} (44 assertions)
```

## Apply, reverse
```
python tools/apply_change_set.py CHANGE_SETS/DG-5.4__questions_and_contrast_clauses --dry-run
python tools/apply_change_set.py CHANGE_SETS/DG-5.4__questions_and_contrast_clauses
python tools/apply_change_set.py CHANGE_SETS/DG-5.4__questions_and_contrast_clauses --reverse
git -c core.autocrlf=false apply --check --whitespace=nowarn CHANGE_SETS/DG-5.4__questions_and_contrast_clauses/change.patch
```

## Limits, and what only the founder can decide
Questions are ignored, not read as holds: `Should we close RT-537? Yes. Close RT-536, RT-537 and RT-538.` still releases (a test says so; D-S1 asks the founder whether that is the reading he wants). Conditional wordings ('close it once the review is done') were NOT tested and are UNKNOWN. The decision file remains self-attested (SWP-F04).
