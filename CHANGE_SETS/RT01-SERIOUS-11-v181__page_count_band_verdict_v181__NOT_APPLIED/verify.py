
import json, os, re, subprocess, sys, tempfile
CS = "RT01-SERIOUS-11-v181"; SUITE = "test_rt01_serious11.py"; MODE = "v181"
CLEAN = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "EPUBCHECK_JAR", "VIRTUAL_ENV", "PP_PATH")}
CLEAN.update(PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
def counts(j):
    c = {}
    for name, t in (j.get("tests") or {}).items():
        o = t.get("outcome", "?") if isinstance(t, dict) else str(t); c[o] = c.get(o, 0) + 1
    return c, [n for n, t in (j.get("tests") or {}).items() if (t.get("outcome") if isinstance(t, dict) else t) not in ("PASS", "SKIP", "SKIPPED", "VACUOUS_PASS")]
def main():
    root = os.path.abspath(sys.argv[sys.argv.index("--root") + 1]); out = tempfile.mkdtemp(prefix="spwv_"); eng = os.path.join(root, "source", "spiderweb"); env = dict(CLEAN)
    if MODE == "v181":
        env["PP_PATH"] = os.path.join(eng, "engine", "publish_pipeline_v1.8.1_failclosed.py"); oj = os.path.join(out, "rt01.json")
        r = subprocess.run([sys.executable, "-B", os.path.join(eng, "tests", "unittest_counting_runner_v2.py"), os.path.join(eng, "tests", "test_rt01_serious11.py"), oj], cwd=eng, env=env, capture_output=True, timeout=1500)
        txt = (r.stdout + r.stderr).decode("utf-8", "replace")
    else:
        r = subprocess.run([sys.executable, "-B", os.path.join(root, "tools", "run_suites.py"), "--only", SUITE, "--no-prepare", "--out", out], env=env, capture_output=True, timeout=1500)
        txt = (r.stdout + r.stderr).decode("utf-8", "replace"); oj = os.path.join(out, SUITE[:-3] + ".json")
    if os.path.isfile(oj):
        j = json.load(open(oj, encoding="utf-8")); c, bad = counts(j)
        print("%s | RESULT %s: %s; not passing: %s" % (CS, SUITE if MODE != "v181" else "test_rt01_serious11.py with PP_PATH = the v1.8.1 engine of this tree", json.dumps(c, sort_keys=True), bad[:8]))
    else:
        print("%s | RESULT %s: suite not present or produced no rows (%s)" % (CS, SUITE, " ".join(txt.strip().split())[-160:]))
    if MODE == "v181":
        pk = os.path.join(eng, "engine", "spiderweb_package.py"); g = subprocess.run([sys.executable, "-B", os.path.join(eng, "samples", "spw_fixtures.py"), "sample", "--out", os.path.join(out, "s"), "--books", os.path.join(out, "b")], capture_output=True, env=CLEAN, timeout=600)
        r2 = subprocess.run([sys.executable, "-B", pk, os.path.join(out, "b", "SYNTHETIC_SAMPLE_CLEAN.json"), os.path.join(out, "o"), "--build-mode", "CANDIDATE"], capture_output=True, env=CLEAN, timeout=600)
        print("%s | RESULT checker on the synthetic sample with this tree's pin: exit %s; %s" % (CS, r2.returncode, (r2.stdout + r2.stderr).decode("utf-8", "replace").strip().splitlines()[-1][:160] if (r2.stdout + r2.stderr) else ""))
main()
