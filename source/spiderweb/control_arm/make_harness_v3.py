#!/usr/bin/env python3
"""Makes control_arm/run_control_arm_v3.py from a byte copy of run_control_arm_v2.py by exact, asserted replacements (v2 is never touched).
The first attempt (a shell heredoc) died on a \\U escape before writing anything, so v3 stayed a byte copy of v2; this file replaces it."""
import hashlib
from pathlib import Path

ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
V2 = ENG / "control_arm" / "run_control_arm_v2.py"; V3 = ENG / "control_arm" / "run_control_arm_v3.py"
s = V2.read_text(encoding="utf-8")
assert hashlib.sha256(V3.read_bytes()).hexdigest() == hashlib.sha256(V2.read_bytes()).hexdigest(), "v3 is not a byte copy of v2 - stop"
TOOLS_LINE = r'TOOLS = Path(r"C:\Users\user\Downloads\_BOOK_PRODUCTION_2026-12-10\WWW_20_EVIDENCE_BEFORE_CONFIDENCE\_work\tools")   # sister seat download, used in place'
R = [
    ('"""Control-arm harness v2 (10 Dec 2026) - a COPY of control_arm/run_control_arm.py (v1, kept byte-identical) with four changes:',
     '"""Control-arm harness v3 (11 Dec 2026) - a COPY of run_control_arm_v2.py (kept byte-identical) for the JAVA battery. Changes from v2:\n'
     '  a pins + designated tests come from PREDECLARED_DEAD_GATES_ADDENDUM_B_2026-12-11.json; suites e2e/units = the v182j2 copies;\n'
     '  b the e2e/units suites get EPUBCHECK_JAR and the sister seat portable JRE first on PATH (used in place; nothing installed); java.exe,\n'
     '    epubcheck.jar and the whole tools tree are hash-pinned at the start and re-hashed at the end (a changed tool voids the run);\n'
     '  c epubcheck / epubcheck_traceability are NOT_EXECUTED only if the validator did not run on the unmutated baseline (v1/v2 forced it);\n'
     '  d FUNC also wraps epubcheck() for the epubcheck arm, so the direct-call unit test U11 sees the mutant too.\n'
     'v2 docstring follows.\n'
     'Control-arm harness v2 (10 Dec 2026) - a COPY of control_arm/run_control_arm.py (v1, kept byte-identical) with four changes:'),
    ('DG_A = ENG / "control_arm" / "PREDECLARED_DEAD_GATES_ADDENDUM_A_2026-12-10.json"    # subject pin, battery, designated tests for the 3 gates\n',
     'DG_A = ENG / "control_arm" / "PREDECLARED_DEAD_GATES_ADDENDUM_A_2026-12-10.json"    # subject pin, battery, designated tests for the 3 gates\n'
     'DG_B = ENG / "control_arm" / "PREDECLARED_DEAD_GATES_ADDENDUM_B_2026-12-11.json"    # v3: Java battery pins, designated tests for the 2 EPUBCheck gates\n'
     + TOOLS_LINE + '\n'
     'JAVA_BIN = TOOLS / "jdk-21.0.13.1+2-jre" / "bin"; JAVA = JAVA_BIN / "java.exe"; JAR = TOOLS / "epubcheck-5.2.1" / "epubcheck.jar"\n'
     'EXECUTED = {}   # v3: did the validator run on the unmutated baseline?\n'),
    ('CFG = json.loads(DG_A.read_text(encoding="utf-8")) if DG_A.exists() else None', 'CFG = json.loads(DG_B.read_text(encoding="utf-8")) if DG_B.exists() else None'),
    ('    raise SystemExit(f"{DG_A} missing: refusing to run a control arm without its predeclared subject pin")', '    raise SystemExit(f"{DG_B} missing: refusing to run a control arm without its predeclared pins")'),
    ('"e2e": "tests/test_failclosed_e2e_v182.py", "units": "tests/test_gate_units_v182.py"}', '"e2e": "tests/test_failclosed_e2e_v182j2.py", "units": "tests/test_gate_units_v182j2.py"}'),
    ('"cover_geometry": ("gate_cover_geometry", None)}', '"cover_geometry": ("gate_cover_geometry", None),\n        "epubcheck": ("epubcheck", None)}   # v3'),
    ('        env.update(CA_WORK=str(work / f"{tag}_e2e_out"), CA_PAR=os.environ.get("CA_PAR", "3"))',
     '        env.update(CA_WORK=str(work / f"{tag}_e2e_out"), CA_PAR=os.environ.get("CA_PAR", "3"),\n'
     '                   EPUBCHECK_JAR=str(JAR), PATH=str(JAVA_BIN) + os.pathsep + os.environ.get("PATH", ""))   # v3: portable JRE for this process tree only'),
    ('    if arm in ("epubcheck", "epubcheck_traceability"):\n        v = "NOT_EXECUTED"',
     '    if arm in ("epubcheck", "epubcheck_traceability") and not EXECUTED.get(arm):\n        v = "NOT_EXECUTED"   # v3: only when the validator could not run on the unmutated baseline'),
    ('    for p in (PRED, ADD_A, DG, DG_A):', '    for p in (PRED, ADD_A, DG, DG_A, DG_B):'),
    ('    if off:\n        raise SystemExit(f"battery / harness files differ from the predeclared pins in {DG_A.name}: {off} - refusing")',
     '    if off:\n        raise SystemExit(f"battery / harness files differ from the predeclared pins in {DG_B.name}: {off} - refusing")\n'
     '    jv = {"java_exe": sha(JAVA), "epubcheck_jar": sha(JAR), "tools_tree": tree_hash(TOOLS)[0]}\n'
     '    if jv != {"java_exe": CFG["java"]["java_exe_sha256"], "epubcheck_jar": CFG["java"]["epubcheck_jar_sha256"], "tools_tree": CFG["java"]["tools_tree_sha256"]}:\n'
     '        raise SystemExit(f"java / epubcheck / tools tree differ from the pins in {DG_B.name}: {jv} - refusing")'),
    ('    base = battery(SUBJECT, work, "BASELINE"); res["baseline"] = base; res["unmutated_all_pass"] = all_green(base)\n',
     '    res["java_versions"] = {"java": subprocess.run([str(JAVA), "-version"], capture_output=True, text=True).stderr.strip().splitlines()[:1],\n'
     '                            "epubcheck": subprocess.run([str(JAVA), "-jar", str(JAR), "--version"], capture_output=True, text=True).stdout.strip().splitlines()[:1], "tools_start": jv}\n'
     '    base = battery(SUBJECT, work, "BASELINE"); res["baseline"] = base; res["unmutated_all_pass"] = all_green(base)\n'
     '    bp = work / "BASELINE_e2e_out" / "B_PASS" / "PREFLIGHT.json"\n'
     '    chk = json.loads(bp.read_text(encoding="utf-8"))["checks"] if bp.is_file() else {}\n'
     '    EXECUTED.update({k: chk.get(k, {}).get("result") in ("PASS", "FAIL") for k in ("epubcheck", "epubcheck_traceability")})\n'
     '    res["epubcheck_executed_on_baseline"] = {k: [EXECUTED[k], chk.get(k, {}).get("result"), chk.get(k, {}).get("errors")] for k in EXECUTED}\n'
     '    print("EPUBCheck executed on the unmutated baseline:", res["epubcheck_executed_on_baseline"], "| versions:", res["java_versions"]["java"], res["java_versions"]["epubcheck"], flush=True)\n'),
    ('    res["subject_unchanged_during_run"] = res["subject_sha256_end"] == res["subject_sha256_start"] == SUBJECT_SHA\n',
     '    res["subject_unchanged_during_run"] = res["subject_sha256_end"] == res["subject_sha256_start"] == SUBJECT_SHA\n'
     '    res["tools_end"] = {"java_exe": sha(JAVA), "epubcheck_jar": sha(JAR), "tools_tree": tree_hash(TOOLS)[0]}\n'
     '    res["tools_unchanged_during_run"] = res["tools_end"] == res["java_versions"]["tools_start"]\n'),
    ('    if not (res["subject_unchanged_during_run"] and res["battery_unchanged_during_run"]):',
     '    if not (res["subject_unchanged_during_run"] and res["battery_unchanged_during_run"] and res["tools_unchanged_during_run"]):'),
    ('"verdicts_void", "all_applied_verified", "tally", "harness_exit", "determinism")}',
     '"verdicts_void", "all_applied_verified", "tally", "harness_exit", "determinism", "java_versions", "tools_end",\n'
     '                               "tools_unchanged_during_run", "epubcheck_executed_on_baseline")}'),
    ('    if DG_A.exists():\n        files["predeclared_dead_gates_addendum_a"] = DG_A\n',
     '    if DG_A.exists():\n        files["predeclared_dead_gates_addendum_a"] = DG_A\n'
     '    files["fixtures_v182j2_index"] = ENG / "control_arm" / "fixtures_v182j2" / "FIXTURES_V182J2.json"\n'
     '    if DG_B.exists():\n        files["predeclared_dead_gates_addendum_b"] = DG_B\n'),
    ('def utc():\n',
     'def tree_hash(root):\n    h = hashlib.sha256(); n = 0\n    for p in sorted(Path(root).rglob("*")):\n        if p.is_file():\n'
     '            h.update(p.relative_to(root).as_posix().encode() + b"\\0" + hashlib.sha256(p.read_bytes()).digest()); n += 1\n'
     '    return h.hexdigest(), n\n\n\ndef utc():\n'),
    ('"harness": "control_arm/run_control_arm_v2.py"', '"harness": "control_arm/run_control_arm_v3.py"'),
    ('Usage: runtime/venv315/Scripts/python.exe -B control_arm/run_control_arm_v2.py', 'Usage: runtime/venv315/Scripts/python.exe -B control_arm/run_control_arm_v3.py'),
]
for a, b in R:
    assert s.count(a) == 1, ("MISSING", a[:100])
    s = s.replace(a, b)
V3.write_text(s, encoding="utf-8", newline="")
print("v3 written", hashlib.sha256(V3.read_bytes()).hexdigest())
