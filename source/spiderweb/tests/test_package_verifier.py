#!/usr/bin/env python3
"""Planted-defect suite for the package verifier (engine/spiderweb_package.py), 10 Dec 2026. Each fixture is a copy of World Wild Web I
with ONE planted defect (control_arm/make_pkg_fixtures.py). Every test runs the verifier's real command line and asserts: the exit code,
the planted check's own verdict, the affected format's status, and where its files landed (READY_* or BLOCKED_NOT_FOR_UPLOAD/*).
  PKG_PATH = the verifier under test (default engine/spiderweb_package.py)    PKG_WORK = a NEW output root    PKG_PY = interpreter"""
import concurrent.futures as cf, hashlib, json, os, subprocess, sys, unittest
from pathlib import Path

import tempfile
ENG = Path(__file__).resolve().parent.parent
PKG = Path(os.environ.get("PKG_PATH", ENG / "engine" / "spiderweb_package.py"))
WORK = Path(os.environ.get("PKG_WORK", Path(tempfile.gettempdir()) / f"spw_pkg_{os.getpid()}"))
PYX = os.environ.get("PKG_PY", sys.executable)
FXD = Path(os.environ.get("SPW_PKG_FIXTURES", ENG / "control_arm" / "pkg_fixtures"))
FIX = sorted(p.stem for p in FXD.glob("P[0-9][0-9]_*.json"))
RES = {}


def run_one(fid):
    prof = json.loads((FXD / f"{fid}.json").read_text(encoding="utf-8"))
    out = WORK / fid
    r = subprocess.run([PYX, "-B", str(PKG), str(FXD / f"{fid}.json"), str(out), "--build-mode", prof["_build_mode"]], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=900, env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1"))
    pf = None
    try:
        pf = json.loads((out / "PREFLIGHT.json").read_text(encoding="utf-8"))
    except Exception:
        pass
    return fid, {"exit": r.returncode, "pf": pf, "prof": prof, "out": out, "stdout": r.stdout[-1500:], "stderr": r.stderr[-1500:]}


class PackageVerifierPlantedDefects(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        WORK.mkdir(parents=True, exist_ok=False)
        with cf.ThreadPoolExecutor(max_workers=int(os.environ.get("PKG_PAR", "6"))) as ex:
            for fid, res in ex.map(run_one, FIX):
                RES[fid] = res

    def R(self, fid):
        r = RES[fid]
        self.assertIsNotNone(r["pf"], f"{fid}: PREFLIGHT.json missing (exit {r['exit']}): {r['stderr'][-400:]}")
        return r

    def planted(self, fid):
        r = self.R(fid); exp = r["prof"]["_expect_fail"]
        self.assertEqual(r["exit"], 1, f"{fid}: exit code (CANDIDATE with a FAIL must exit 1)")
        for key in exp:
            self.assertEqual((r["pf"]["checks"].get(key) or {}).get("result"), "FAIL", f"{fid}: {key}")
            fmts = r["prof"]["formats"] if key.startswith("shared.") else [key.split(".")[0]]
            for f in fmts:
                v = r["pf"]["verdicts"][f]
                self.assertEqual(v["status"], "FAILED", f"{fid}: {f} status"); self.assertIn(key, v["fail"], f"{fid}: {f} fail list")
                self.assertTrue((r["out"] / "BLOCKED_NOT_FOR_UPLOAD" / f.upper()).is_dir(), f"{fid}: {f} files must be under BLOCKED_NOT_FOR_UPLOAD")
                self.assertFalse((r["out"] / f"READY_{f.upper()}_NOT_UPLOADED").exists(), f"{fid}: {f} must not have a READY folder")
        self.assertTrue((r["out"] / "BLOCKED_NOT_FOR_UPLOAD.txt").is_file())

    def test_P00_clean_copy_passes_every_check(self):
        r = self.R("P00_CLEAN")
        self.assertEqual(r["exit"], 0)
        bad = {k: v["result"] for k, v in r["pf"]["checks"].items() if v["result"] not in ("PASS", "UNAVAILABLE")}
        self.assertEqual(bad, {}, "clean copy has non-PASS checks")
        self.assertEqual({f: v["status"] for f, v in r["pf"]["verdicts"].items()}, {f: "CANDIDATE_NOT_FOR_RELEASE" for f in ("paperback", "hardcover", "kindle")})
        man = (r["out"] / "SHA256_MANIFEST.txt").read_bytes(); self.assertNotIn(b"\r", man)
        lines = man.decode("utf-8").splitlines(); self.assertGreater(len(lines), 10)
        okc = sum(1 for l in lines if hashlib.sha256((r["out"] / l.split("  ", 1)[1]).read_bytes()).hexdigest() == l.split("  ", 1)[0])
        self.assertEqual(okc, len(lines), "manifest lines that verify")
        for k, o in r["pf"]["outputs"].items():   # every output is a byte copy of its source
            self.assertEqual(hashlib.sha256(Path(o["path"]).read_bytes()).hexdigest(), r["pf"]["checks"]["shared.inputs_present"]["files"][k.split(".", 1)[1]]["sha256"])

    def test_P25_release_mode_unavailable_validator_blocks_kindle_only(self):
        r = self.R("P25_CLEAN_RELEASE_MODE")
        self.assertEqual(r["exit"], 3)
        v = r["pf"]["verdicts"]
        self.assertEqual(v["paperback"]["status"], "READY"); self.assertEqual(v["hardcover"]["status"], "READY")
        self.assertEqual(v["kindle"]["status"], "BLOCKED"); self.assertEqual(v["kindle"]["mandatory_not_pass"], {"kindle.epubcheck": "UNAVAILABLE"})
        self.assertTrue((r["out"] / "READY_PAPERBACK_NOT_UPLOADED").is_dir()); self.assertTrue((r["out"] / "BLOCKED_NOT_FOR_UPLOAD" / "KINDLE").is_dir())


def _make(fid):
    def t(self):
        self.planted(fid)
    t.__name__ = f"test_{fid}"
    return t


def test_P29_positive_decision_parser_control(self):
    r = self.R("P29_DECISION_CLOSES_ALL_PARSER_CONTROL")
    self.assertEqual(r["exit"], 0, "a decision naming and closing every open gate must let the CANDIDATE pass")
    d = r["pf"]["checks"]["shared.founder_release_decision"]
    self.assertEqual(d["result"], "PASS"); self.assertEqual(d["closed_by_decision"], ["RT-536", "RT-537", "RT-538"])


PackageVerifierPlantedDefects.test_P29_positive_decision_parser_control = test_P29_positive_decision_parser_control

for _fid in FIX:
    if _fid not in ("P00_CLEAN", "P25_CLEAN_RELEASE_MODE", "P29_DECISION_CLOSES_ALL_PARSER_CONTROL"):
        setattr(PackageVerifierPlantedDefects, f"test_{_fid}", _make(_fid))

if __name__ == "__main__":
    unittest.main(verbosity=2)
