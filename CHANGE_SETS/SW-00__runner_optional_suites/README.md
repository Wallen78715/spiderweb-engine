# SW-00 -- The suite runner counts optional new suites (the instrument)

**Status in this release (r3): APPLIED.**

## The defect
`tools/run_suites.py` holds its suites in one fixed list, so a test file added by a change set is never run or counted.

## The change
`OPTIONAL_SUITES` (three names); a suite on that list is run only when its file exists. With none of the new files present the runner behaves as in r2 (10 suites).

| file | kind | sha256 before | sha256 after | bytes before | bytes after |
|---|---|---|---|---|---|
| `tools/run_suites.py` | modify | `f3566fa3849854ee` | `e935e6eef8565f95` | 7332 | 7559 |

Files here: `change.patch` (unified diff), `change_set.json`, `changed_files/` (after), `original_files/` (before), `verify.py`, `RESULTS/` (raw output of `verify.py`, Windows and Linux).

## The check
The baseline run of the r2 extraction (10 suites) and the r3 tree (13 suites) in README R3-2; the three new suites' own before/after is in the change sets that add them.

## Apply, reverse
```
python tools/apply_change_set.py CHANGE_SETS/SW-00__runner_optional_suites --dry-run
python tools/apply_change_set.py CHANGE_SETS/SW-00__runner_optional_suites
python tools/apply_change_set.py CHANGE_SETS/SW-00__runner_optional_suites --reverse
git -c core.autocrlf=false apply --check --whitespace=nowarn CHANGE_SETS/SW-00__runner_optional_suites/change.patch
```

## Limits, and what only the founder can decide
A tool change; no product file touched.
