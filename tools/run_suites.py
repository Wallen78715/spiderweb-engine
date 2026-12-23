#!/usr/bin/env python3
"""run_suites.py -- run the SPIDERWEB suites of this release and COUNT them (standard library only).

    python tools/run_suites.py [--out DIR] [--only NAME[,NAME]] [--no-prepare] [--no-netblock] [--keep-epubcheck-env] [--timeout SECONDS]

0. SUITES: nine suites of the authors plus test_rt01_serious11.py (the test for RT01 SERIOUS-11; it needs PyMuPDF, pypdf, Pillow, pandoc and pdftotext and is skipped without them).
1. PREPARE (unless --no-prepare): binary fixtures do not travel, so samples/spw_fixtures.py generates them offline:
     e2e      -> source/spiderweb/control_arm/fixtures/covers/*.jpg and db/empty_handoff.db  (needed by the end-to-end suites)
     sample   -> one synthetic sample book in a temporary folder
     pkgfix   -> the 30 planted-defect fixtures P00-P29 of the package verifier, in a temporary folder (SPW_PKG_FIXTURES points at them)
2. RUN every suite under the authors' tests/unittest_counting_runner_v2.py (it counts assertions and flags VACUOUS_PASS) with the interpreter that runs THIS script.
   The environment is cleaned: PYTHONPATH is replaced by the loopback-only network guard (tools/netblock) so that a stray PYTHONPATH can not pull in another
   interpreter's packages (that was MEASURED to break the Pillow import), and EPUBCHECK_JAR is removed so the four Java suites show their designed refusal.
3. WRITE one .txt (raw output) and one .json (per-test rows) per suite into --out (default TEST_RESULTS/_last_run_<platform>) and print the counts.
The exit status only says that this script finished. JUDGE THE COUNTS, never the exit status."""
import argparse, json, os, platform, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REL = HERE.parent
ENG = REL / "source" / "spiderweb"
SUITES = ["test_gate_units_v181.py", "test_gate_units_v182.py", "test_package_verifier.py", "test_failclosed_e2e.py", "test_failclosed_e2e_v182.py",
          "test_gate_units_v182j.py", "test_gate_units_v182j2.py", "test_failclosed_e2e_v182j.py", "test_failclosed_e2e_v182j2.py", "test_rt01_serious11.py"]
OPTIONAL_SUITES = ["test_dg51_specialist_gates.py", "test_dg54_decision_reader.py", "test_dg54b_negated_closing.py"]   # r3: counted only when the file is present
DROP = ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "EPUBCHECK_JAR", "PKG_PY", "PKG_PATH", "PKG_WORK", "PP_PATH", "CA_WORK", "SPW_PKG_FIXTURES")


def sh(args, env, cwd, timeout):
    try:
        p = subprocess.run(args, cwd=str(cwd), env=env, capture_output=True, timeout=timeout)
        return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")
    except subprocess.TimeoutExpired as e:
        return "TIMEOUT", ((e.stdout or b"") + (e.stderr or b"")).decode("utf-8", "replace")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out")
    ap.add_argument("--only", default="")
    ap.add_argument("--no-prepare", action="store_true")
    ap.add_argument("--no-netblock", action="store_true")
    ap.add_argument("--keep-epubcheck-env", action="store_true")
    ap.add_argument("--timeout", type=int, default=1500)
    ap.add_argument("--adversarial", action="store_true", help="also run tests/adversarial/adv_spiderweb.py (about 15 s) and print its HELD / DEFEATED / OBSERVED totals")
    a = ap.parse_args()
    plat = "%s_py%s" % (platform.system().lower(), ".".join(map(str, sys.version_info[:3])))
    out = Path(a.out).resolve() if a.out else REL / "TEST_RESULTS" / ("_last_run_" + plat)
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="spw_suites_"))
    env = {k: v for k, v in os.environ.items() if k not in DROP or (k == "EPUBCHECK_JAR" and a.keep_epubcheck_env)}
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    if not a.no_netblock:
        env["PYTHONPATH"] = str(HERE / "netblock")
        env["WBX_NETBLOCK_LOG"] = str(out / "netblock.log")
    if a.no_prepare:
        if os.environ.get("SPW_PKG_FIXTURES"):
            env["SPW_PKG_FIXTURES"] = os.environ["SPW_PKG_FIXTURES"]
    else:
        gen = [sys.executable, "-B", str(ENG / "samples" / "spw_fixtures.py")]
        for label, args in (("e2e fixtures", ["e2e"]), ("sample book", ["sample", "--out", str(work / "sample"), "--books", str(work / "books")]),
                            ("package-verifier fixtures", ["pkgfix", "--sample", str(work / "sample"), "--out", str(work / "pkgfix")])):
            rc, txt = sh(gen + args, env, ENG, 600)
            print("prepare %-26s exit %s" % (label, rc))
            if rc != 0:
                print("   " + txt.strip()[-300:].replace("\n", "\n   "))
        env["SPW_PKG_FIXTURES"] = str(work / "pkgfix")
    only = [x.strip() for x in a.only.split(",") if x.strip()]
    rows = []
    for f in SUITES + [x for x in OPTIONAL_SUITES if (ENG / "tests" / x).is_file()]:
        if only and f not in only and f[:-3] not in only:
            continue
        oj = out / (f[:-3] + ".json")
        if oj.exists():
            oj.unlink()
        t0 = time.time()
        rc, txt = sh([sys.executable, "-B", str(ENG / "tests" / "unittest_counting_runner_v2.py"), str(ENG / "tests" / f), str(oj)], env, ENG, a.timeout)
        (out / (f[:-3] + ".txt")).write_text("exit %s\n%s" % (rc, txt.replace("\r\n", "\n")), encoding="utf-8", newline="\n")
        cnt, asserts, totals = {}, 0, {}
        if oj.exists():
            try:
                j = json.loads(oj.read_text(encoding="utf-8"))
                totals = j.get("totals", {})
                for v in (j.get("tests") or {}).values():
                    if isinstance(v, dict):
                        cnt[v.get("outcome")] = cnt.get(v.get("outcome"), 0) + 1
                        asserts += int(v.get("assertions_executed", 0) or 0)
            except Exception:
                cnt["UNREADABLE_JSON"] = 1
        note = next((l.strip()[:160] for l in txt.splitlines() if "IMPORT_ERROR" in l or "refusing to run" in l or "ModuleNotFoundError" in l), "")
        last = [l.strip()[:140] for l in txt.splitlines() if l.strip()][-1:]
        rows.append({"suite": f, "exit": rc, "tests": sum(cnt.values()), "outcomes": cnt, "totals": totals, "note": note, "assertions": asserts, "seconds": round(time.time() - t0, 1), "last_line": last[0] if last else ""})
        r = rows[-1]
        print("%-36s exit %-7s tests %-3d outcomes %s assertions %d (%.0fs)" % (f, rc, r["tests"], json.dumps(cnt, sort_keys=True), asserts, r["seconds"]))
    if a.adversarial:
        rc, txt = sh([sys.executable, "-B", str(ENG / "tests" / "adversarial" / "adv_spiderweb.py"), "--out", str(out / "adversarial")], env, ENG, 600)
        print("adversarial battery: exit %s | %s" % (rc, [l for l in txt.splitlines() if l.startswith("TOTAL")][-1:] or txt.strip()[-200:]))
    (out / "SUMMARY.json").write_text(json.dumps({"python": sys.version.split()[0], "platform": platform.platform(), "rows": rows}, indent=1), encoding="utf-8", newline="\n")
    tp = sum(r["outcomes"].get("PASS", 0) for r in rows); tf = sum(r["outcomes"].get("FAIL", 0) for r in rows); te = sum(r["outcomes"].get("ERROR", 0) for r in rows)
    print("TOTAL over %d suites: PASS %d  FAIL %d  ERROR %d  assertions %d  | suites with no rows (refused or could not load): %s" % (
        len(rows), tp, tf, te, sum(r["assertions"] for r in rows), [r["suite"] for r in rows if not r["tests"]]))
    print("raw output and rows in", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
