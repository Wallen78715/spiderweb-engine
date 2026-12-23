#!/usr/bin/env python3
"""Writes control_arm/PREDECLARED_DEAD_GATES_ADDENDUM_B_2026-12-11.json BEFORE the first Java control-arm run (CA_RUN_005). Every pin is
computed from the bytes on disk at writing time; refuses to overwrite. The criteria file and Addendum A are not edited."""
import hashlib, json, time
from pathlib import Path

ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
TOOLS = Path(r"C:\Users\user\Downloads\_BOOK_PRODUCTION_2026-12-10\WWW_20_EVIDENCE_BEFORE_CONFIDENCE\_work\tools")
OUT = ENG / "control_arm" / "PREDECLARED_DEAD_GATES_ADDENDUM_B_2026-12-11.json"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def tree_hash(root):   # identical to run_control_arm_v3.tree_hash and epubcheck_real_epubs.tree_hash
    h = hashlib.sha256(); n = 0
    for p in sorted(Path(root).rglob("*")):
        if p.is_file():
            h.update(p.relative_to(root).as_posix().encode() + b"\0" + hashlib.sha256(p.read_bytes()).digest()); n += 1
    return h.hexdigest(), n


if OUT.exists():
    raise SystemExit(f"{OUT} exists: refusing to overwrite a predeclaration")
A4 = "L/scratchpad/SWF_005_BULLETPROOF_2026-11-05/out/A4/06_artifact_gate/"
suites = {"adapted": A4 + "test_publish_pipeline_v17_adapted_for_v18.py", "prodart": A4 + "test_production_artifacts_v18.py",
          "e2e": "tests/test_failclosed_e2e_v182j2.py", "units": "tests/test_gate_units_v182j2.py"}
th, n = tree_hash(TOOLS)
doc = {
    "title": "ADDENDUM B to PREDECLARED_DEAD_GATES_2026-12-10.json - the JAVA battery: pins, designated tests for the two EPUBCheck gates, predicted tally. Written " + time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) + " before CA_RUN_005.",
    "why": "The user supplied a portable JRE + EPUBCheck 5.2.1 (sister seat download). epubcheck / epubcheck_traceability were NOT_EXECUTED in CA_RUN_002-004 because no Java existed; now they must be control-armed like the rest.",
    "disclosed_development_runs_before_this_addendum": [
        "dead_gates_evidence/epubcheck_real_3: the gate function on 9 real EPUBs -> 9/9 PASS 0/0/0/0 (AMC III coverless included); spiderweb line 518 FAILs the coverless ones",
        "scratch dev_e2e_java_1 (tests/test_failclosed_e2e_v182j.py): 14/17 - E12, E13 FAIL because the v182 TRIM/BLEED fixtures were never EPUBCheck-clean (RSC-005 <style> in body; RSC-016 bare alt attribute), E15 FAIL because the plant <bogus-element> is legal HTML (exit 0, 'No errors or warnings detected'); raw stdout in dead_gates_evidence/epubcheck_raw",
        "scratch dev_units_java_1 (tests/test_gate_units_v182j.py): 10/11 - U11 FAIL, same cause as E15",
        "dead_gates_evidence/fixture_epub_clean_probe_1: the replacement fixtures through the real CLI with EPUBCheck - each FAILs exactly its one planted gate",
        "runs/DEV_PRECHECK_v182j2_1: NOT USED - the first v3 patch died on a \\U escape before writing, so 'v3' was still a byte copy of v2 and ran the no-Java battery (45/45)",
        "runs/DEV_PRECHECK_v182j2_2 + CA/DEV_PRECHECK_v182j2_2: harness v3 --baseline-only, Java battery 48/48 green (adapted 11, prodart 9, e2e 17, units 11) - a pre-check, never a verdict"],
    "subject": {"file": "engine/publish_pipeline_v1.8.2_livegates.py", "sha256": sha(ENG / "engine/publish_pipeline_v1.8.2_livegates.py"), "note": "UNCHANGED since CA_RUN_003/004"},
    "harness": {"file": "control_arm/run_control_arm_v3.py", "sha256": sha(ENG / "control_arm/run_control_arm_v3.py"), "made_by": "control_arm/make_harness_v3.py from a byte copy of run_control_arm_v2.py (unchanged)"},
    "battery": {"runner": {"file": "tests/unittest_counting_runner_v2.py", "sha256": sha(ENG / "tests/unittest_counting_runner_v2.py")}, "suites": suites,
                "suite_sha256": {k: sha(ENG / v) for k, v in suites.items()},
                "fixtures": {"control_arm/fixtures/FIXTURES.json": sha(ENG / "control_arm/fixtures/FIXTURES.json"),
                             "control_arm/fixtures_v182j2/FIXTURES_V182J2.json": sha(ENG / "control_arm/fixtures_v182j2/FIXTURES_V182J2.json")}},
    "java": {"java_exe": str(TOOLS / "jdk-21.0.13.1+2-jre/bin/java.exe"), "java_exe_sha256": sha(TOOLS / "jdk-21.0.13.1+2-jre/bin/java.exe"),
             "epubcheck_jar": str(TOOLS / "epubcheck-5.2.1/epubcheck.jar"), "epubcheck_jar_sha256": sha(TOOLS / "epubcheck-5.2.1/epubcheck.jar"),
             "tools_tree_sha256": th, "tools_tree_files": n, "use": "in place, JRE bin first on PATH for the battery processes only; nothing installed"},
    "designated_tests_override": {"trim_size": ["U08", "E12"], "single_pages_no_bleed": ["U09", "E13"], "cover_geometry": ["U10", "E14"],
                                  "epubcheck": ["U11", "E16"], "epubcheck_traceability": ["E15"]},
    "designated_note": "epubcheck arm = the checks key forced PASS AND epubcheck() wrapped (so U11 sees it); its designated E16 is the reader-only dangling cross-reference. epubcheck_traceability arm = the key forced PASS; E15 is the traceability-only <bogus> element. E12/E13 now read the EPUBCheck-clean fixtures_v182j2 with UNCHANGED assertions (exactly one gate FAILs).",
    "machinery_designated": {"X_EXIT_ALWAYS_0": [f"E{i:02d}" for i in range(1, 17)], "X_VERDICT_NEVER_FAILS": [f"E{i:02d}" for i in range(1, 17)],
                             "V18_REAL": [f"E{i:02d}" for i in range(1, 17)], "X_NO_QUARANTINE": ["E01", "E02", "E04", "E05", "E06", "E09", "E12", "E13", "E14", "E15", "E16"]},
    "not_executed_rule": "an EPUBCheck arm is NOT_EXECUTED only if, on the unmutated baseline B_PASS build, its gate result is neither PASS nor FAIL (the validator did not run)",
    "expected_verdicts": {"all_arms": "BITES"},
    "predicted_tally": {"BITES": 35, "PARTIAL": 0, "DEAD_CONTROL": 0, "NOT_EXECUTED": 0},
    "if_not_met": "reported as measured; an EPUBCheck arm that cannot be shown failing is DEAD_CONTROL and is reported as such - no assertion is relaxed",
    "determinism_protocol": "CA_RUN_005 then CA_RUN_006, same command, nothing edited between; compare with control_arm/compare_runs.py",
    "run_command": "runtime/venv315/Scripts/python.exe -B control_arm/run_control_arm_v3.py CA_RUN_005 --par 3 (then CA_RUN_006); console teed to runs/<run_id>.console.txt"}
OUT.write_text(json.dumps(doc, indent=1), encoding="utf-8")
print(json.dumps({k: doc[k] for k in ("subject", "harness", "java", "predicted_tally")}, indent=1)); print("suites", doc["battery"]["suite_sha256"])
