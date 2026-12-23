#!/usr/bin/env python3
"""S2 orchestrator: run one of the authors' suites, UNEDITED, inside the rebuilt layout, against a chosen pipeline file, through the
path-redirect preload, with the per-test assertion-counting runner. Writes runs/S2/<label>.json (refuses to overwrite).
Usage (Windows or WSL): python s2_run.py <label> <suite: adapted|prodart|v17> <pipeline file> [--packages]"""
import json, os, subprocess, sys, time
from pathlib import Path

NT = os.name == "nt"
ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10") if NT else Path("/mnt/c/Users/user/Downloads/_SPIDERWEB_ENGINE_2026-12-10")
L = ENG / "L" / "scratchpad"; OUT = L / "SWF_005_BULLETPROOF_2026-11-05" / "out"
FROM = "/tmp/claude-0/-home-claude/cd00bc73-92bb-5dbc-9a00-d6016094b297/scratchpad/"
TO = ("\\\\?\\" + str(L) + "\\") if NT else (str(L) + "/")
SUITES = {"adapted": OUT / "A4/06_artifact_gate/test_publish_pipeline_v17_adapted_for_v18.py",
          "prodart": OUT / "A4/06_artifact_gate/test_production_artifacts_v18.py",
          "v17": OUT / "A3/phaseE_pipeline/test_publish_pipeline_v17.py"}
label, suite, pipeline = sys.argv[1], sys.argv[2], Path(sys.argv[3]).resolve()
outdir = ENG / "runs" / "S2"; outdir.mkdir(parents=True, exist_ok=True)
res_json = outdir / f"{label}.json"; log = outdir / f"{label}.boot.log"
if res_json.exists():
    raise SystemExit(f"refusing to overwrite {res_json}")
env = dict(os.environ); env.update(PYTHONDONTWRITEBYTECODE="1", PP_PATH=str(pipeline), SWF_REDIRECT_FROM=FROM, SWF_REDIRECT_TO=TO, SWF_REDIRECT_LOG=str(log),
                                   PYTHONPATH=str(ENG / "tests" / "preload") + os.pathsep + env.get("PYTHONPATH", ""))
if NT:
    env["PLAYWRIGHT_BROWSERS_PATH"] = str(ENG / "runtime" / "ms-playwright")
if "--packages" in sys.argv:
    env["PACKAGES_RELEASE"] = ":".join(FROM + "SWF_005_BULLETPROOF_2026-11-05/out/A4/06_artifact_gate/packages/" + d for d in
                                       ("AMC_B12_v0.4.4_RELEASE_GATE_EVIDENCE_MUST_FAIL_2026-11-05T2352Z", "AMC_B21_v0.9.3_RELEASE_GATE_EVIDENCE_MUST_FAIL_2026-11-05T2352Z"))
t0 = time.time()
r = subprocess.run([sys.executable, "-B", str(ENG / "tests" / "unittest_counting_runner.py"), str(SUITES[suite]), str(outdir / f"{label}.raw.json")],
                   env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800, cwd=str(SUITES[suite].parent))
boots = log.read_text(encoding="utf-8").count("BOOT ") if log.exists() else 0
raw = json.loads((outdir / f"{label}.raw.json").read_text(encoding="utf-8")) if (outdir / f"{label}.raw.json").exists() else {}
doc = {"label": label, "suite": suite, "suite_file": str(SUITES[suite]), "pipeline": str(pipeline), "interpreter": sys.executable, "python": sys.version.split()[0],
       "packages_release": "--packages" in sys.argv, "exit_code": r.returncode, "preload_boots": boots, "valid_run": boots > 0, "seconds": round(time.time() - t0, 1),
       "totals": raw.get("totals"), "import_error": raw.get("import_error"), "tests": raw.get("tests"), "stdout_tail": r.stdout[-3000:], "stderr_tail": r.stderr[-2000:]}
res_json.write_text(json.dumps(doc, indent=1), encoding="utf-8")
print(f"[{label}] exit={r.returncode} boots={boots} totals={doc['totals']} import_error={(doc['import_error'] or '')[:200]}")
print(r.stdout[-2500:])
