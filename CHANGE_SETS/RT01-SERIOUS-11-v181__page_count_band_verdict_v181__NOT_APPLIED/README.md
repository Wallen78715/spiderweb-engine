# RT01-SERIOUS-11-v181 -- The same repair for the pinned v1.8.1 engine, with its new pin -- NOT APPLIED

**Status in this release (r3): NOT APPLIED (the package engine pins v1.8.1 by sha256 and refuses other bytes; changing the pin is the founder's decision D-S2).**

## The defect
`engine/publish_pipeline_v1.8.1_failclosed.py` has the same loop and the same missing verdict. `engine/spiderweb_package.py` imports that file by path and refuses to run unless its sha256 equals `CANONICAL_SHA256`.

## The change
The same insertion in v1.8.1 (sha256 of the result `3781181479b1ef9a...`) and the new value of `CANONICAL_SHA256` in `spiderweb_package.py`. Both files change together or the checker refuses to start.

| file | kind | sha256 before | sha256 after | bytes before | bytes after |
|---|---|---|---|---|---|
| `source/spiderweb/engine/publish_pipeline_v1.8.1_failclosed.py` | modify | `1b47b7b6f69466b0` | `3781181479b1ef9a` | 113384 | 113746 |
| `source/spiderweb/engine/spiderweb_package.py` | modify | `45b0f1dcab9d7fba` | `87c447118ea01bc2` | 49180 | 49271 |

Files here: `change.patch` (unified diff), `change_set.json`, `changed_files/` (after), `original_files/` (before), `verify.py`, `RESULTS/` (raw output of `verify.py`, Windows and Linux).

## The check, before and after (MEASURED)
With the change set applied to a scratch copy: the RT01 test with `PP_PATH` set to the patched v1.8.1, and the checker on the synthetic sample with the new pin (before = the r2 tree, after = the tree with the change set).

Command: `python CHANGE_SETS/RT01-SERIOUS-11-v181__page_count_band_verdict_v181__NOT_APPLIED/verify.py --root <a tree that has this change set applied>`

Headline: Windows: RESULT test_rt01_serious11.py with PP_PATH = the v1.8.1 engine of this tree: {"FAIL": 2, "PASS": 2} => RESULT test_rt01_serious11.py with PP_PATH = the v1.8.1 engine of this tree: {"PASS": 3, "SKIP": 1}<br>Linux: RESULT test_rt01_serious11.py with PP_PATH = the v1.8.1 engine of this tree: {"SKIP": 4} => RESULT test_rt01_serious11.py with PP_PATH = the v1.8.1 engine of this tree: {"SKIP": 4}

**before, Windows** (`RESULTS/before_windows.txt`)
```
# RT01-SERIOUS-11-v181 before on win | tree base_x | exit 0 | 30 s
RT01-SERIOUS-11-v181 | RESULT test_rt01_serious11.py with PP_PATH = the v1.8.1 engine of this tree: {"FAIL": 2, "PASS": 2}; not passing: ['suite_under_test.RT01Serious11.test_02_RT01_margin_never_settles_ends_with_a_verdict_not_a_traceback', 'suite_under_test.RT01Serious11.test_03_S12_a_crash_leaves
RT01-SERIOUS-11-v181 | RESULT checker on the synthetic sample with this tree's pin: exit 0; SPIDERWEB STATUS: CANDIDATE — no FAILed check — outputs in C:\Users\user\AppData\Local\Temp\spwv__eoxqb9j\o — exit 0
```

**after, Windows** (`RESULTS/after_windows.txt`)
```
# RT01-SERIOUS-11-v181 after on win | tree T_v181 | exit 0 | 37 s
RT01-SERIOUS-11-v181 | RESULT test_rt01_serious11.py with PP_PATH = the v1.8.1 engine of this tree: {"PASS": 3, "SKIP": 1}; not passing: []
RT01-SERIOUS-11-v181 | RESULT checker on the synthetic sample with this tree's pin: exit 0; SPIDERWEB STATUS: CANDIDATE — no FAILed check — outputs in C:\Users\user\AppData\Local\Temp\spwv_i2nkfztf\o — exit 0
```

**before, Linux under WSL** (`RESULTS/before_wsl.txt`)
```
# RT01-SERIOUS-11-v181 before on wsl | tree base_x | exit 0 | 8 s
RT01-SERIOUS-11-v181 | RESULT test_rt01_serious11.py with PP_PATH = the v1.8.1 engine of this tree: {"SKIP": 4}; not passing: []
RT01-SERIOUS-11-v181 | RESULT checker on the synthetic sample with this tree's pin: exit 2; FileNotFoundError: [Errno 2] No such file or directory: '/tmp/spwv_evembew7/b/SYNTHETIC_SAMPLE_CLEAN.json'
```

**after, Linux under WSL** (`RESULTS/after_wsl.txt`)
```
# RT01-SERIOUS-11-v181 after on wsl | tree T_v181 | exit 0 | 6 s
RT01-SERIOUS-11-v181 | RESULT test_rt01_serious11.py with PP_PATH = the v1.8.1 engine of this tree: {"SKIP": 4}; not passing: []
RT01-SERIOUS-11-v181 | RESULT checker on the synthetic sample with this tree's pin: exit 2; FileNotFoundError: [Errno 2] No such file or directory: '/tmp/spwv_dwuv60eh/b/SYNTHETIC_SAMPLE_CLEAN.json'
```

## Apply, reverse
```
python tools/apply_change_set.py CHANGE_SETS/RT01-SERIOUS-11-v181__page_count_band_verdict_v181__NOT_APPLIED --dry-run
python tools/apply_change_set.py CHANGE_SETS/RT01-SERIOUS-11-v181__page_count_band_verdict_v181__NOT_APPLIED
python tools/apply_change_set.py CHANGE_SETS/RT01-SERIOUS-11-v181__page_count_band_verdict_v181__NOT_APPLIED --reverse
git -c core.autocrlf=false apply --check --whitespace=nowarn CHANGE_SETS/RT01-SERIOUS-11-v181__page_count_band_verdict_v181__NOT_APPLIED/change.patch
```

## Limits, and what only the founder can decide
Not applied in r3 because the canonical v1.8.1 bytes are what the checker pins; the founder decides whether to move the pin.
