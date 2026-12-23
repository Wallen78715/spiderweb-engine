#!/usr/bin/env python3
"""v2 (10 Dec 2026): identical to v1 except that a class-level error is recorded as an ERROR row instead of crashing the runner.
Child runner: load ONE unittest file by path (no edits), run every test, and record per test the outcome AND the number of assertion
calls it executed. A test that passes with 0 assertions executed is reported VACUOUS_PASS (it could not have failed).
Usage: python -B unittest_counting_runner.py <test_file.py> <out.json>"""
import importlib.util, json, sys, time, traceback, unittest
from pathlib import Path

test_file, out_json = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
COUNT = {}
CUR = {"id": None}
for name in [n for n in dir(unittest.TestCase) if n.startswith("assert") and callable(getattr(unittest.TestCase, n))]:
    orig = getattr(unittest.TestCase, name)

    def make(orig, name):
        def wrapped(self, *a, **k):
            if CUR["id"]:
                COUNT[CUR["id"]] = COUNT.get(CUR["id"], 0) + 1
            return orig(self, *a, **k)
        return wrapped
    setattr(unittest.TestCase, name, make(orig, name))
# skipTest is not an assertion; fail() is
_fail = unittest.TestCase.fail
def _fail_counted(self, *a, **k):
    if CUR["id"]:
        COUNT[CUR["id"]] = COUNT.get(CUR["id"], 0) + 1
    return _fail(self, *a, **k)
unittest.TestCase.fail = _fail_counted


class R(unittest.TestResult):
    def __init__(self):
        super().__init__(); self.rows = {}

    def startTest(self, test):
        super().startTest(test); CUR["id"] = test.id(); self.rows[test.id()] = {"outcome": "PASS", "detail": ""}; self._t0 = time.time()

    def stopTest(self, test):
        r = self.rows[test.id()]; r["assertions_executed"] = COUNT.get(test.id(), 0); r["seconds"] = round(time.time() - self._t0, 2)
        if r["outcome"] == "PASS" and r["assertions_executed"] == 0:
            r["outcome"] = "VACUOUS_PASS"
        CUR["id"] = None; super().stopTest(test)

    def _row(self, test):   # v2: a class-level error (setUpClass) has no startTest row; record it instead of crashing
        return self.rows.setdefault(test.id(), {"outcome": "PASS", "detail": "", "assertions_executed": 0, "seconds": 0})

    def addFailure(self, test, err):
        super().addFailure(test, err); self._row(test).update(outcome="FAIL", detail="".join(traceback.format_exception_only(err[0], err[1])).strip()[:600])

    def addError(self, test, err):
        super().addError(test, err); self._row(test).update(outcome="ERROR", detail="".join(traceback.format_exception_only(err[0], err[1])).strip()[:600])

    def addSkip(self, test, reason):
        super().addSkip(test, reason); self._row(test).update(outcome="SKIP", detail=reason)


res = {"test_file": str(test_file), "python": sys.version.split()[0], "executable": sys.executable, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
try:
    spec = importlib.util.spec_from_file_location("suite_under_test", test_file); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
except BaseException as e:   # an import-time crash means 0 tests executed
    res.update(import_error="".join(traceback.format_exception_only(type(e), e)).strip()[:800], tests={}, totals={"collected": 0})
    out_json.write_text(json.dumps(res, indent=1), encoding="utf-8"); print("IMPORT_ERROR", res["import_error"][:300]); sys.exit(2)
suite = unittest.TestLoader().loadTestsFromModule(mod); r = R(); suite.run(r)
tot = {}
for row in r.rows.values():
    tot[row["outcome"]] = tot.get(row["outcome"], 0) + 1
res.update(tests=r.rows, totals={"collected": suite.countTestCases(), **tot})
out_json.write_text(json.dumps(res, indent=1), encoding="utf-8")
print("TOTALS", json.dumps(res["totals"]))
for k, v in r.rows.items():
    print(f"  {v['outcome']:12} asserts={v['assertions_executed']:4} {k.split('.')[-1]} {v['detail'][:160]}")
sys.exit(0 if all(v["outcome"] in ("PASS",) for v in r.rows.values()) and r.rows else 1)
