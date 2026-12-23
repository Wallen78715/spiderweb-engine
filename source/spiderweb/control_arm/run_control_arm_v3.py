#!/usr/bin/env python3
"""Control-arm harness v3 (11 Dec 2026) - a COPY of run_control_arm_v2.py (kept byte-identical) for the JAVA battery. Changes from v2:
  a pins + designated tests come from PREDECLARED_DEAD_GATES_ADDENDUM_B_2026-12-11.json; suites e2e/units = the v182j2 copies;
  b the e2e/units suites get EPUBCHECK_JAR and the sister seat portable JRE first on PATH (used in place; nothing installed); java.exe,
    epubcheck.jar and the whole tools tree are hash-pinned at the start and re-hashed at the end (a changed tool voids the run);
  c epubcheck / epubcheck_traceability are NOT_EXECUTED only if the validator did not run on the unmutated baseline (v1/v2 forced it);
  d FUNC also wraps epubcheck() for the epubcheck arm, so the direct-call unit test U11 sees the mutant too.
v2 docstring follows.
Control-arm harness v2 (10 Dec 2026) - a COPY of control_arm/run_control_arm.py (v1, kept byte-identical) with four changes:
  1 the subject, its pinned sha256, the battery and the designated tests come from PREDECLARED files (v1 hard-coded v1.8.1);
  2 the subject sha256 is re-hashed at the START and at the END of every run and both are written into the run record (a run whose subject
    changed underneath it is VOID), together with the sha256 of this harness, the runner, every suite file and every predeclared file;
  3 every arm records applied_verified (instrumentation present, target wrap present when the gate is function-backed, mutant on disk hashes to
    the recorded sha, mutant sha != subject sha) and the three v1.8.2 gate functions are in the FUNC map;
  4 determinism vectors: sha256 over the sorted (arm, verdict, designated red/total, red tests) rows and over every (arm, suite, test, outcome).
The mutation operator, the verdict rules, the battery runner and the controls (BASELINE / NOOP / KILL) are v1's, unchanged.
VOCABULARY (printed in every run): BITES = every designated test went red on the mutant; PARTIAL = some designated or only undesignated tests
went red; DEAD_CONTROL = the arm ran and nothing went red; NOT_EXECUTED = the arm did not run, or the gate's tool cannot run on this host.
Usage: runtime/venv315/Scripts/python.exe -B control_arm/run_control_arm_v3.py <run_id> [--par 3] [--only a,b] [--baseline-only]
  --baseline-only = DEVELOPMENT PRE-CHECK: unmutated battery only; never a control-arm verdict."""
import concurrent.futures as cf, hashlib, json, os, subprocess, sys, time
from pathlib import Path

ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
PRED = ENG / "control_arm" / "PREDECLARED_CONTROL_ARM_2026-12-10.json"              # v1 predeclaration (designated tests of the 31 gates)
ADD_A = ENG / "control_arm" / "PREDECLARED_CONTROL_ARM_ADDENDUM_A_2026-12-10.json"  # v1 addendum A (unit tests U01-U07)
DG = ENG / "control_arm" / "PREDECLARED_DEAD_GATES_2026-12-10.json"                 # dead-gates criteria (written before any v1.8.2 code)
DG_A = ENG / "control_arm" / "PREDECLARED_DEAD_GATES_ADDENDUM_A_2026-12-10.json"    # subject pin, battery, designated tests for the 3 gates
DG_B = ENG / "control_arm" / "PREDECLARED_DEAD_GATES_ADDENDUM_B_2026-12-11.json"    # v3: Java battery pins, designated tests for the 2 EPUBCheck gates
TOOLS = Path(r"C:\Users\user\Downloads\_BOOK_PRODUCTION_2026-12-10\WWW_20_EVIDENCE_BEFORE_CONFIDENCE\_work\tools")   # sister seat download, used in place
JAVA_BIN = TOOLS / "jdk-21.0.13.1+2-jre" / "bin"; JAVA = JAVA_BIN / "java.exe"; JAR = TOOLS / "epubcheck-5.2.1" / "epubcheck.jar"
EXECUTED = {}   # v3: did the validator run on the unmutated baseline?
V18 = ENG / "L/scratchpad/SWF_005_BULLETPROOF_2026-11-05/out/A4/06_artifact_gate/publish_pipeline_v1.8.py"
V18_SHA = "78e2ed05c32548037b27386a282ea30cfa01fac564fc2a7648d7f4fac960414d"
L = ENG / "L" / "scratchpad"; OUT = L / "SWF_005_BULLETPROOF_2026-11-05" / "out"
FROM = "/tmp/claude-0/-home-claude/cd00bc73-92bb-5dbc-9a00-d6016094b297/scratchpad/"
RUNNER = ENG / "tests" / "unittest_counting_runner_v2.py"
PY = sys.executable


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def tree_hash(root):
    h = hashlib.sha256(); n = 0
    for p in sorted(Path(root).rglob("*")):
        if p.is_file():
            h.update(p.relative_to(root).as_posix().encode() + b"\0" + hashlib.sha256(p.read_bytes()).digest()); n += 1
    return h.hexdigest(), n


def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


CFG = json.loads(DG_B.read_text(encoding="utf-8")) if DG_B.exists() else None
BASELINE_ONLY = "--baseline-only" in sys.argv
if CFG is None and not BASELINE_ONLY:
    raise SystemExit(f"{DG_B} missing: refusing to run a control arm without its predeclared pins")
SUBJECT = ENG / (CFG["subject"]["file"] if CFG else "engine/publish_pipeline_v1.8.2_livegates.py")
SUBJECT_SHA = CFG["subject"]["sha256"] if CFG else None
SUITES = {k: ENG / v for k, v in (CFG["battery"]["suites"] if CFG else {"adapted": str(OUT.relative_to(ENG) / "A4/06_artifact_gate/test_publish_pipeline_v17_adapted_for_v18.py"),
                                                                         "prodart": str(OUT.relative_to(ENG) / "A4/06_artifact_gate/test_production_artifacts_v18.py"),
                                                                         "e2e": "tests/test_failclosed_e2e_v182j2.py", "units": "tests/test_gate_units_v182j2.py"}).items()}

FUNC = {"epub3_nav_document": ("epub_nav_check", None), "reader_text_clean": ("reader_text_clean", None), "reader_numbering": ("gate_reader_numbering", None),
        "series_numbering": ("gate_series_numbering", None), "production_residue": ("gate_production_residue", None),
        "disclaimer_drafting_notes": ("gate_disclaimer_drafting_notes", None), "leftover_bracket_keys": ("gate_leftover_keys", None),
        "figure_assets": ("gate_figure_assets", None), "internal_identifiers_body": ("gate_internal_ids_body", None),
        "production_artifacts": ("gate_production_artifacts", None), "active_content": ("gate_active_content", None),
        "no_placeholder_author": ("placeholder_author_scan", None), "manuscript_version": ("gate_release_db", "manuscript_version"),
        "rights_clearance": ("gate_release_db", "rights_clearance"), "cover_asset_approval": ("gate_release_db", "cover_asset_approval"),
        "human_review_signatures": ("gate_release_db", "human_review_signatures"),
        # v2: the three print-geometry gates are functions in v1.8.2
        "trim_size": ("gate_trim_size", None), "single_pages_no_bleed": ("gate_single_pages_no_bleed", None), "cover_geometry": ("gate_cover_geometry", None),
        "epubcheck": ("epubcheck", None)}   # v3

BLOCK = '''
# ==== CONTROL-ARM MUTANT {arm} (generated by control_arm/run_control_arm_v2.py; never a production file) ====
_CA_TARGET = {target!r}
class _CA_ForceDict(dict):
    def __setitem__(self, k, v):
        if k == _CA_TARGET and isinstance(v, dict):
            v = dict(v); v["result"] = "PASS"; v["control_arm_mutant"] = "gate disabled"
        dict.__setitem__(self, k, v)
    def setdefault(self, k, v=None):
        if k not in self:
            self[k] = v
        return dict.__getitem__(self, k)
def _ca_force(r, subkey=None):
    if subkey is not None:
        if isinstance(r, dict) and isinstance(r.get(subkey), dict):
            r = dict(r); r[subkey] = dict(r[subkey], result="PASS", control_arm_mutant="gate disabled")
        return r
    return dict(r, result="PASS", control_arm_mutant="gate disabled") if isinstance(r, dict) else r
def _ca_wrap(fn, subkey=None):
    def _w(*a, **k):
        return _ca_force(fn(*a, **k), subkey)
    return _w
{extra}
# ==== END CONTROL-ARM MUTANT ====

'''
EXTRA = {
    "fonts_embedded": "_ca_pfe = pdf_fonts_embedded\ndef pdf_fonts_embedded(p):\n    names, missing, type3 = _ca_pfe(p)\n    return names, [], set()",
    "X_NO_QUARANTINE": "def quarantine_blocked(out, rep):\n    return None",
    "X_VERDICT_NEVER_FAILS": "_ca_rv = release_verdict\ndef release_verdict(checks, build_mode):\n    pf = _ca_rv(checks, build_mode)\n    pf.update(release_status='CANDIDATE_NOT_FOR_RELEASE', exit_code=0, outputs_folder='.')\n    return pf",
    "KILL": "raise RuntimeError('CONTROL-ARM KILL: this module refuses to load')",
}
REP_LINE = '    rep = {"pipeline": PIPELINE_VERSION, "built_utc": utc(), "build_mode": build_mode, "candidate": str(cand), "candidate_sha256": sha(cand)'
INSTR = '    rep["checks"] = _CA_ForceDict(rep["checks"])   # CONTROL-ARM instrumentation'
FROZEN_LIT = '"checks": {"working_title_guard": {"result": "FAIL", "detail": "frozen/published volume: refused before the candidate was read"}}'
EXIT_LINE = '    sys.exit(pf["exit_code"])'
MAIN = 'if __name__ == "__main__":'


def make_mutant(arm, target, dst):
    s = SUBJECT.read_text(encoding="utf-8")
    lines = s.split("\n")
    idx = [i for i, l in enumerate(lines) if l.startswith(REP_LINE)]
    assert len(idx) == 1, ("rep line", idx)
    lines.insert(idx[0] + 1, INSTR)
    s = "\n".join(lines)
    if target == "working_title_guard":
        assert s.count(FROZEN_LIT) == 1; s = s.replace(FROZEN_LIT, FROZEN_LIT.replace('"result": "FAIL"', '"result": "PASS"'))
    if arm == "X_EXIT_ALWAYS_0":
        assert s.count(EXIT_LINE) == 1; s = s.replace(EXIT_LINE, '    sys.exit(0)   # CONTROL-ARM: re-planted SWP-F01')
    extra = EXTRA.get(arm, "")
    if target in FUNC:
        fn, sub = FUNC[target]; extra = f"{fn} = _ca_wrap({fn}, {sub!r})"
    assert s.count("\n" + MAIN) == 1
    s = s.replace("\n" + MAIN, BLOCK.format(arm=arm, target=target, extra=extra) + MAIN, 1)
    dst.write_text(s, encoding="utf-8", newline="")
    return sha(dst)


def applied(arm, target, path, recorded):
    """v2: was the mutation really applied to the file the battery ran?"""
    s = Path(path).read_text(encoding="utf-8")
    chk = {"on_disk_sha_equals_recorded": sha(path) == recorded, "differs_from_subject": recorded != SUBJECT_SHA, "instrumentation_present": s.count(INSTR) == 1,
           "target_wrap_present": (f"{FUNC[target][0]} = _ca_wrap({FUNC[target][0]}, {FUNC[target][1]!r})" in s) if target in FUNC else None,
           "extra_override_present": (EXTRA[arm] in s) if arm in EXTRA else None,
           "frozen_literal_flipped": (FROZEN_LIT.replace('"result": "FAIL"', '"result": "PASS"') in s) if target == "working_title_guard" else None,
           "exit_replant_present": ("sys.exit(0)   # CONTROL-ARM: re-planted SWP-F01" in s) if arm == "X_EXIT_ALWAYS_0" else None}
    chk["applied_verified"] = all(v for v in chk.values() if v is not None)
    return chk


def run_suite(suite, pp, work, tag):
    raw = work / f"{tag}.{suite}.raw.json"; log = work / f"{tag}.{suite}.boot.log"
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PP_PATH=str(pp), PLAYWRIGHT_BROWSERS_PATH=str(ENG / "runtime" / "ms-playwright"), PYTHONIOENCODING="utf-8")
    if suite in ("adapted", "prodart"):
        env.update(SWF_REDIRECT_FROM=FROM, SWF_REDIRECT_TO="\\\\?\\" + str(L) + "\\", SWF_REDIRECT_LOG=str(log),
                   PYTHONPATH=str(ENG / "tests" / "preload") + os.pathsep + os.environ.get("PYTHONPATH", ""))
        if suite == "adapted":
            env["PACKAGES_RELEASE"] = ":".join(FROM + "SWF_005_BULLETPROOF_2026-11-05/out/A4/06_artifact_gate/packages/" + d for d in
                                               ("AMC_B12_v0.4.4_RELEASE_GATE_EVIDENCE_MUST_FAIL_2026-11-05T2352Z", "AMC_B21_v0.9.3_RELEASE_GATE_EVIDENCE_MUST_FAIL_2026-11-05T2352Z"))
    else:
        env.update(CA_WORK=str(work / f"{tag}_e2e_out"), CA_PAR=os.environ.get("CA_PAR", "3"),
                   EPUBCHECK_JAR=str(JAR), PATH=str(JAVA_BIN) + os.pathsep + os.environ.get("PATH", ""))   # v3: portable JRE for this process tree only
    t0 = time.time()
    r = subprocess.run([PY, "-B", str(RUNNER), str(SUITES[suite]), str(raw)], env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=1800, cwd=str(SUITES[suite].parent))
    doc = json.loads(raw.read_text(encoding="utf-8")) if raw.exists() else {}
    tests = {k.split(".")[-1]: v.get("outcome") for k, v in (doc.get("tests") or {}).items()}
    asserts = {k.split(".")[-1]: v.get("assertions_executed") for k, v in (doc.get("tests") or {}).items()}
    boots = log.read_text(encoding="utf-8").count("BOOT ") if log.exists() else None
    return {"exit": r.returncode, "tests": tests, "asserts": asserts, "import_error": doc.get("import_error"), "totals": doc.get("totals"),
            "boots": boots, "seconds": round(time.time() - t0, 1), "stderr_tail": r.stderr[-600:]}


def battery(pp, work, tag):
    return {s: run_suite(s, pp, work, tag) for s in ("adapted", "prodart", "e2e", "units")}


def red_set(b):
    return {f"{s}:{t}" for s, r in b.items() for t, o in r["tests"].items() if o not in ("PASS",)} | {f"{s}:<suite>" for s, r in b.items() if r["exit"] != 0 and not r["tests"]}


def all_green(b):
    return all(r["exit"] == 0 and r["tests"] and all(o == "PASS" for o in r["tests"].values()) and all((n or 0) > 0 for n in r["asserts"].values()) for r in b.values())


def verdict(arm, b, pred, mach):
    red = red_set(b)
    des = mach.get(arm) or (pred["designated_tests"].get(arm) if arm in pred["designated_tests"] else None)
    if des == "ANY" or des is None:
        v = "BITES" if red else "DEAD_CONTROL"; d_red, d_tot = len(red), "ANY"
    else:
        names = {t: o for su in b.values() for t, o in su["tests"].items()}
        hit = [d for d in des if any(t.startswith(f"test_{d}_") and o != "PASS" for t, o in names.items())]
        d_red, d_tot = len(hit), len(des)
        v = "BITES" if len(hit) == len(des) else ("PARTIAL" if (hit or red) else "DEAD_CONTROL")
    if arm in ("epubcheck", "epubcheck_traceability") and not EXECUTED.get(arm):
        v = "NOT_EXECUTED"   # v3: only when the validator could not run on the unmutated baseline
    return {"verdict": v, "designated": des, "designated_red": d_red, "designated_total": d_tot, "red_tests": sorted(red)}


def hashes():
    files = {"harness": Path(__file__).resolve(), "runner": RUNNER, "predeclared_v1": PRED, "predeclared_v1_addendum_a": ADD_A, "predeclared_dead_gates": DG,
             "fixtures_index": ENG / "control_arm" / "fixtures" / "FIXTURES.json", "fixtures_v182_index": ENG / "control_arm" / "fixtures_v182" / "FIXTURES_V182.json",
             **{f"suite_{k}": v for k, v in SUITES.items()}}
    if DG_A.exists():
        files["predeclared_dead_gates_addendum_a"] = DG_A
    files["fixtures_v182j2_index"] = ENG / "control_arm" / "fixtures_v182j2" / "FIXTURES_V182J2.json"
    if DG_B.exists():
        files["predeclared_dead_gates_addendum_b"] = DG_B
    return {k: {"path": str(v), "sha256": sha(v)} for k, v in files.items()}


def vectors(res):
    rows = sorted(f"{a}|{r.get('verdict')}|{r.get('designated_red')}|{r.get('designated_total')}|{','.join(r.get('red_tests', []))}" for a, r in res["arms"].items())
    outc = sorted(f"{a}|{s}|{t}|{o}" for a, r in list(res["arms"].items()) + [("BASELINE", {"battery": res["baseline"]})]
                  for s, su in (r.get("battery") or {}).items() for t, o in su["tests"].items())
    return {"verdict_vector_sha256": hashlib.sha256("\n".join(rows).encode()).hexdigest(), "verdict_rows": len(rows),
            "outcome_vector_sha256": hashlib.sha256("\n".join(outc).encode()).hexdigest(), "outcome_rows": len(outc)}


def main():
    run_id = sys.argv[1]
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    par = int(sys.argv[sys.argv.index("--par") + 1]) if "--par" in sys.argv else 3
    print("VOCABULARY: BITES = every designated test red on the mutant | PARTIAL = some designated, or only undesignated, tests red | DEAD_CONTROL = ran, nothing red | "
          "NOT_EXECUTED = did not run, or the gate's tool cannot run on this host. Verdicts count only if the UNMUTATED baseline is all green.", flush=True)
    s0 = sha(SUBJECT)
    if BASELINE_ONLY:
        work = ENG / "CA" / run_id; work.mkdir(parents=True, exist_ok=False)
        print(f"DEVELOPMENT PRE-CHECK (--baseline-only) - NOT A CONTROL-ARM RUN. subject {SUBJECT.name} sha256 {s0}", flush=True)
        base = battery(SUBJECT, work, "BASELINE"); s1 = sha(SUBJECT)
        doc = {"run_id": run_id, "kind": "DEVELOPMENT PRE-CHECK - baseline only, never a verdict", "subject": str(SUBJECT), "subject_sha256_start": s0, "subject_sha256_end": s1,
               "baseline": base, "unmutated_all_pass": all_green(base), "hashes": hashes(), "utc": utc()}
        (work / "BASELINE_ONLY.json").write_text(json.dumps(doc, indent=1), encoding="utf-8")
        print("BASELINE all_pass", doc["unmutated_all_pass"], {s: r["totals"] for s, r in base.items()}, "| subject unchanged", s0 == s1)
        for s, r in base.items():
            for t, o in r["tests"].items():
                if o != "PASS":
                    print("  NOT PASS", s, t, o)
        sys.exit(0 if doc["unmutated_all_pass"] and s0 == s1 else 2)
    for p in (PRED, ADD_A, DG, DG_A, DG_B):
        if not p.exists():
            raise SystemExit(f"PREDECLARED file missing: {p} - refusing to run")
    if s0 != SUBJECT_SHA or sha(V18) != V18_SHA:
        raise SystemExit(f"subject sha {s0} != pinned {SUBJECT_SHA} (or v1.8 sha mismatch): refusing")
    pins = {"harness": (Path(__file__).resolve(), CFG["harness"]["sha256"]), "runner": (RUNNER, CFG["battery"]["runner"]["sha256"]),
            **{f"suite_{k}": (SUITES[k], v) for k, v in CFG["battery"]["suite_sha256"].items()}, **{f: (ENG / f, v) for f, v in CFG["battery"]["fixtures"].items()}}
    off = {k: {"pinned": v, "found": sha(p)} for k, (p, v) in pins.items() if sha(p) != v}
    if off:
        raise SystemExit(f"battery / harness files differ from the predeclared pins in {DG_B.name}: {off} - refusing")
    jv = {"java_exe": sha(JAVA), "epubcheck_jar": sha(JAR), "tools_tree": tree_hash(TOOLS)[0]}
    if jv != {"java_exe": CFG["java"]["java_exe_sha256"], "epubcheck_jar": CFG["java"]["epubcheck_jar_sha256"], "tools_tree": CFG["java"]["tools_tree_sha256"]}:
        raise SystemExit(f"java / epubcheck / tools tree differ from the pins in {DG_B.name}: {jv} - refusing")
    pred = json.loads(PRED.read_text(encoding="utf-8"))
    pred["designated_tests"].update(json.loads(ADD_A.read_text(encoding="utf-8"))["designated_tests_override"])
    pred["designated_tests"].update(CFG["designated_tests_override"])
    mach = CFG["machinery_designated"]
    work = ENG / "CA" / run_id; work.mkdir(parents=True, exist_ok=False)
    mdir = work / "mutants"; mdir.mkdir()
    (work / "SUBJECT.sha256").write_text(f"{s0}  {SUBJECT.relative_to(ENG).as_posix()}\n", encoding="utf-8", newline="")
    res = {"run_id": run_id, "harness": "control_arm/run_control_arm_v3.py", "started_utc": utc(), "python": sys.version.split()[0], "interpreter": PY,
           "subject": str(SUBJECT), "subject_sha256_pinned": SUBJECT_SHA, "subject_sha256_start": s0, "hashes_start": hashes(), "arms": {}}
    print(f"RUN {run_id} subject {SUBJECT.relative_to(ENG)} sha256 {s0} (pinned {SUBJECT_SHA[:16]}...) harness sha256 {res['hashes_start']['harness']['sha256'][:16]}...", flush=True)
    res["java_versions"] = {"java": subprocess.run([str(JAVA), "-version"], capture_output=True, text=True).stderr.strip().splitlines()[:1],
                            "epubcheck": subprocess.run([str(JAVA), "-jar", str(JAR), "--version"], capture_output=True, text=True).stdout.strip().splitlines()[:1], "tools_start": jv}
    base = battery(SUBJECT, work, "BASELINE"); res["baseline"] = base; res["unmutated_all_pass"] = all_green(base)
    bp = work / "BASELINE_e2e_out" / "B_PASS" / "PREFLIGHT.json"
    chk = json.loads(bp.read_text(encoding="utf-8"))["checks"] if bp.is_file() else {}
    EXECUTED.update({k: chk.get(k, {}).get("result") in ("PASS", "FAIL") for k in ("epubcheck", "epubcheck_traceability")})
    res["epubcheck_executed_on_baseline"] = {k: [EXECUTED[k], chk.get(k, {}).get("result"), chk.get(k, {}).get("errors")] for k in EXECUTED}
    print("EPUBCheck executed on the unmutated baseline:", res["epubcheck_executed_on_baseline"], "| versions:", res["java_versions"]["java"], res["java_versions"]["epubcheck"], flush=True)
    print("BASELINE all_pass", res["unmutated_all_pass"], {s: r["totals"] for s, r in base.items()}, flush=True)
    for arm, target in (("NOOP", "__none__"), ("KILL", "__none__")):
        p = mdir / f"M_{arm}.py"; h = make_mutant(arm, target, p); b = battery(p, work, arm)
        res["arms"][arm] = {"mutant_sha256": h, **applied(arm, target, p, h), "battery": b, "red_tests": sorted(red_set(b))}
        print(arm, "red:", len(red_set(b)), {s: r["totals"] for s, r in b.items()}, flush=True)
    noop_ok = all_green(res["arms"]["NOOP"]["battery"])
    kill_ok = all((r["exit"] != 0) for r in res["arms"]["KILL"]["battery"].values())
    res["noop_all_green"], res["kill_all_red"] = noop_ok, kill_ok
    res["verdicts_void"] = not (res["unmutated_all_pass"] and noop_ok and kill_ok)
    if res["verdicts_void"]:
        res["subject_sha256_end"] = sha(SUBJECT)
        (work / "CONTROL_ARM_RESULTS.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        print("VERDICTS VOID: baseline/NOOP/KILL control failed - no verdict is trusted"); sys.exit(2)
    gates = [g for g in pred["designated_tests"]]
    arms = [(g, g) for g in gates] + [("X_EXIT_ALWAYS_0", "__none__"), ("X_NO_QUARANTINE", "__none__"), ("X_VERDICT_NEVER_FAILS", "__none__"), ("V18_REAL", None)]
    if only:
        arms = [a for a in arms if a[0] in only]
    expect = CFG.get("expected_verdicts", {})

    def one(a):
        arm, target = a
        if arm == "V18_REAL":
            p, h = V18, V18_SHA; chk = {"applied_verified": sha(V18) == V18_SHA, "note": "the preserved v1.8 file itself is the subject of this arm"}
        else:
            p = mdir / f"M_{arm}.py"; h = make_mutant(arm, target, p); chk = applied(arm, target, p, h)
        try:
            b = battery(p, work, arm)
        except Exception as e:
            return arm, {"mutant_sha256": h, **chk, "verdict": "NOT_EXECUTED", "error": f"{type(e).__name__}: {e}"}
        return arm, {"mutant_sha256": h, **chk, "battery": b, **verdict(arm, b, pred, mach)}

    with cf.ThreadPoolExecutor(max_workers=par) as ex:
        for arm, r in ex.map(one, arms):
            res["arms"][arm] = r
            print(f"{arm:30} {r['verdict']:13} designated {r.get('designated_red')}/{r.get('designated_total')} red={len(r.get('red_tests', []))} applied_verified={r.get('applied_verified')}"
                  f" | predeclared: {expect.get(arm, 'BITES')}", flush=True)
    gate_arms = {k: v for k, v in res["arms"].items() if k not in ("NOOP", "KILL")}
    tally = {k: sum(1 for v in gate_arms.values() if v.get("verdict") == k) for k in ("BITES", "PARTIAL", "DEAD_CONTROL", "NOT_EXECUTED")}
    res["tally"] = tally; res["finished_utc"] = utc()
    res["subject_sha256_end"] = sha(SUBJECT); res["hashes_end"] = hashes()
    res["subject_unchanged_during_run"] = res["subject_sha256_end"] == res["subject_sha256_start"] == SUBJECT_SHA
    res["tools_end"] = {"java_exe": sha(JAVA), "epubcheck_jar": sha(JAR), "tools_tree": tree_hash(TOOLS)[0]}
    res["tools_unchanged_during_run"] = res["tools_end"] == res["java_versions"]["tools_start"]
    res["battery_unchanged_during_run"] = res["hashes_end"] == res["hashes_start"]
    res["all_applied_verified"] = all(v.get("applied_verified") for v in res["arms"].values())
    if not (res["subject_unchanged_during_run"] and res["battery_unchanged_during_run"] and res["tools_unchanged_during_run"]):
        res["verdicts_void"] = True
    res["determinism"] = vectors(res)
    res["harness_exit"] = 2 if res["verdicts_void"] else (0 if tally["BITES"] == len(gate_arms) else 1)
    (work / "CONTROL_ARM_RESULTS.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    rec = {k: res[k] for k in ("run_id", "harness", "started_utc", "finished_utc", "python", "interpreter", "subject", "subject_sha256_pinned", "subject_sha256_start",
                               "subject_sha256_end", "subject_unchanged_during_run", "battery_unchanged_during_run", "unmutated_all_pass", "noop_all_green", "kill_all_red",
                               "verdicts_void", "all_applied_verified", "tally", "harness_exit", "determinism", "java_versions", "tools_end",
                               "tools_unchanged_during_run", "epubcheck_executed_on_baseline")}
    rec["hashes"] = res["hashes_start"]
    rec["verdicts"] = {a: {"verdict": r.get("verdict"), "designated_red": r.get("designated_red"), "designated_total": r.get("designated_total")} for a, r in gate_arms.items()}
    (work / "RUN_RECORD.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print("TALLY", json.dumps(tally), "| unmutated all_pass", res["unmutated_all_pass"], "| verdicts_void", res["verdicts_void"], "| harness exit", res["harness_exit"])
    print(f"SUBJECT sha256 start {res['subject_sha256_start']} end {res['subject_sha256_end']} unchanged={res['subject_unchanged_during_run']} | battery unchanged={res['battery_unchanged_during_run']}"
          f" | all applied_verified={res['all_applied_verified']}")
    print(f"DETERMINISM verdict_vector {res['determinism']['verdict_vector_sha256']} ({res['determinism']['verdict_rows']} rows) | outcome_vector {res['determinism']['outcome_vector_sha256']} ({res['determinism']['outcome_rows']} rows)")
    sys.exit(res["harness_exit"])


if __name__ == "__main__":
    main()
