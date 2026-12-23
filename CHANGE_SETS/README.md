# CHANGE_SETS -- one folder per defect

Apply with `python tools/apply_change_set.py CHANGE_SETS/<folder>` (`--dry-run`, `--reverse`). Order used for r3: SW-00, DG-5.1, DG-5.4, DG-5.4b, RT01-SERIOUS-11. Not applied: RT01-SERIOUS-11-v181.

| id | folder | status | files |
|---|---|---|---|
| DG-5.1 | `DG-5.1__specialist_gates_visible` | APPLIED | `source/spiderweb/engine/spiderweb_package.py`, `source/spiderweb/tests/test_dg51_specialist_gates.py` |
| DG-5.4 | `DG-5.4__questions_and_contrast_clauses` | APPLIED | `source/spiderweb/engine/spiderweb_package.py`, `source/spiderweb/tests/test_dg54_decision_reader.py` |
| DG-5.4b | `DG-5.4b__negated_closing` | APPLIED | `source/spiderweb/engine/spiderweb_package.py`, `source/spiderweb/tests/test_dg54b_negated_closing.py` |
| RT01-SERIOUS-11-v181 | `RT01-SERIOUS-11-v181__page_count_band_verdict_v181__NOT_APPLIED` | NOT APPLIED | `source/spiderweb/engine/publish_pipeline_v1.8.1_failclosed.py`, `source/spiderweb/engine/spiderweb_package.py` |
| RT01-SERIOUS-11 | `RT01-SERIOUS-11__page_count_band_verdict_v182` | APPLIED | `source/spiderweb/engine/publish_pipeline_v1.8.2_livegates.py` |
| SW-00 | `SW-00__runner_optional_suites` | APPLIED | `tools/run_suites.py` |
