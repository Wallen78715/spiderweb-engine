#!/usr/bin/env python3
"""S1: run the three PRESERVED test files exactly as shipped (byte copies, no edits, no fixtures supplied).

Each test file is copied byte-for-byte into its own fresh directory together with the pipeline file it loads by default
(test_v17 -> publish_pipeline_v1.7.py; test_v171 -> publish_pipeline_v1.7.1.py; the adapted file -> PP_PATH = v1.8).
Nothing in _SPIDERWEB_PHOENIX is written: copies only, PYTHONDONTWRITEBYTECODE=1 and -B.
Usage: python s1_as_shipped.py <label> <out_json>
"""
import hashlib, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

BASE = Path(r"C:\Users\user\Downloads\_SPIDERWEB_PHOENIX\00_PRESERVED_BASELINE") if os.name == "nt" else Path("/mnt/c/Users/user/Downloads/_SPIDERWEB_PHOENIX/00_PRESERVED_BASELINE")
HERE = Path(__file__).resolve().parent
label, out_json = sys.argv[1], Path(sys.argv[2])
WORK = HERE / "S1_work" / label
if WORK.exists():
    raise SystemExit(f"refusing to reuse {WORK}")
WORK.mkdir(parents=True)

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

CASES = [
    ("test_v17", "test_publish_pipeline_v17__7bd68c85d983.py", "test_publish_pipeline_v17.py", {"publish_pipeline_v1.7__ee8f3e911f72.py": "publish_pipeline_v1.7.py"}, [], {}),
    ("test_v17_adapted_for_v18", "test_publish_pipeline_v17_adapted_for_v18__8365d41149f5.py", "test_publish_pipeline_v17_adapted_for_v18.py", {"publish_pipeline_v1.8__78e2ed05c325.py": "publish_pipeline_v1.8.py"}, [], {"PP_PATH": "publish_pipeline_v1.8.py"}),
    ("test_v171", "test_publish_pipeline_v171__5d8df5cf5a6e.py", "test_publish_pipeline_v171.py", {"publish_pipeline_v1.7.1__09dffcfc1041.py": "publish_pipeline_v1.7.1.py"}, ["--work", "WORKDIR"], {}),
]
rows = []
for name, src, dst, pipes, args, env_extra in CASES:
    d = WORK / name; d.mkdir()
    shutil.copyfile(BASE / src, d / dst)
    assert sha(BASE / src) == sha(d / dst)
    for ps, pd in pipes.items():
        shutil.copyfile(BASE / ps, d / pd)
    env = dict(os.environ); env["PYTHONDONTWRITEBYTECODE"] = "1"
    for k, v in env_extra.items():
        env[k] = str(d / v)
    a = [str(d / "work") if x == "WORKDIR" else x for x in args]
    t0 = time.time()
    r = subprocess.run([sys.executable, "-B", str(d / dst)] + a, cwd=str(d), capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=600)
    out = r.stdout + "\n" + r.stderr
    ran = re.findall(r"^Ran (\d+) tests?", out, re.M)
    tail = [l for l in r.stderr.splitlines() if l.strip()][-1:] or [l for l in r.stdout.splitlines() if l.strip()][-1:]
    rows.append({"case": name, "file": src, "file_sha256": sha(BASE / src), "interpreter": sys.executable, "python": sys.version.split()[0],
                 "command": " ".join([Path(sys.executable).name, "-B", dst] + a), "env_extra": {k: str(d / v) for k, v in env_extra.items()},
                 "exit_code": r.returncode, "tests_ran": int(ran[-1]) if ran else 0, "ran_line_present": bool(ran),
                 "last_line": tail[0][:400] if tail else "", "seconds": round(time.time() - t0, 2)})
    (d / "stdout.txt").write_text(r.stdout, encoding="utf-8"); (d / "stderr.txt").write_text(r.stderr, encoding="utf-8")
out_json.write_text(json.dumps({"label": label, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "rows": rows}, indent=1), encoding="utf-8")
for x in rows:
    print(f"{x['case']:28} exit={x['exit_code']} tests_ran={x['tests_ran']} :: {x['last_line'][:200]}")
