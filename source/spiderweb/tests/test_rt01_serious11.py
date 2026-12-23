#!/usr/bin/env python3
"""RT01 SERIOUS-11 -- 'the page_count_band loop can end without a verdict -> KeyError' (authors' register, status OPEN, NOT TESTED).
The build engine (engine/publish_pipeline_v1.8.2_livegates.py, lines 1347-1355) makes up to three interior renders to settle the inside margin; if the
page count keeps moving between two margin bands the loop ends and checks.page_count_band is never set. These tests drive that loop WITHOUT a browser:
tests/rt01_stub is a stand-in for playwright.sync_api whose page.pdf() writes a PyMuPDF PDF with a SCRIPTED page count (150, 151, 150 = the edge of the
24-150 / 151-300 bands). Every test asserts the behaviour a release needs: a verdict, never a traceback. A FAIL here is the defect, reproduced.
  PP_PATH = the engine under test (default v1.8.2). Needs PyMuPDF, pypdf, Pillow, pandoc and pdftotext (skipped otherwise)."""
import importlib.util, json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ENG = Path(__file__).resolve().parent.parent
STUB = ENG / "tests" / "rt01_stub"
FX = ENG / "control_arm" / "fixtures"
PP = Path(os.environ.get("PP_PATH", ENG / "engine" / "publish_pipeline_v1.8.2_livegates.py"))
COVER = FX / "covers" / "pipe_fx_kindle_cover_1600x2560.jpg"


def _have():
    return all(importlib.util.find_spec(m) for m in ("pymupdf", "pypdf", "PIL")) and shutil.which("pandoc") and shutil.which("pdftotext")


@unittest.skipUnless(_have(), "needs PyMuPDF, pypdf, Pillow, pandoc and pdftotext")
class RT01Serious11(unittest.TestCase):
    R = {}

    @classmethod
    def setUpClass(cls):
        if not COVER.exists():
            subprocess.run([sys.executable, "-B", str(ENG / "samples" / "spw_fixtures.py"), "e2e"], capture_output=True)
        work = Path(tempfile.mkdtemp(prefix="spw_rt01_"))
        for tag, pages in (("stable", "150,150"), ("oscillating", "150,151,150")):
            out, log = work / tag, work / (tag + ".log")
            env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH",)}
            env.update(PYTHONPATH=os.pathsep.join([str(STUB)] + ([os.environ["PYTHONPATH"]] if os.environ.get("PYTHONPATH") else [])), SPW_STUB_PAGES=pages, SPW_STUB_LOG=str(log), PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
            args = [sys.executable, "-B", str(PP), str(FX / "B_PASS" / "pipe_fx_manuscript.md"), str(out), "--title", "Synthetic Control Manuscript", "--author", "Fixture Author",
                    "--register", str(FX / "B_PASS" / "pipe_fx_register.csv"), "--kindle-cover", str(COVER), "--manifest", str(FX / "B_PASS" / "pipe_fx_manifest.json")]
            r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=600)
            pf = None
            if (out / "PREFLIGHT.json").is_file():
                try:
                    pf = json.loads((out / "PREFLIGHT.json").read_text(encoding="utf-8"))
                except Exception:
                    pf = None
            cls.R[tag] = {"rc": r.returncode, "err": r.stderr, "out": r.stdout, "pf": pf, "dir": out, "log": log.read_text(encoding="utf-8").splitlines() if log.exists() else []}

    def test_00_control_stable_band_gives_a_verdict(self):
        r = self.R["stable"]
        self.assertEqual(r["rc"], 0, "control build did not finish: " + r["err"][-300:])
        self.assertIsNotNone(r["pf"], "control build wrote no PREFLIGHT.json")
        pcb = r["pf"]["checks"].get("page_count_band", {})
        self.assertEqual(pcb.get("result"), "PASS")
        self.assertEqual(len([l for l in r["log"] if "interior=True" in l]) >= 2, True)

    def test_01_oscillating_scenario_was_reached(self):
        pages = [int(l.split("pages=")[1].split()[0]) for l in self.R["oscillating"]["log"] if "interior=True" in l][:3]
        self.assertEqual(pages, [150, 151, 150], "the three scripted interior renders did not happen: the test would be vacuous")

    def test_02_RT01_margin_never_settles_ends_with_a_verdict_not_a_traceback(self):
        r = self.R["oscillating"]
        self.assertNotIn("Traceback", r["err"], "the build crashed instead of giving a verdict (exit %s): %s" % (r["rc"], (r["err"].strip().splitlines() or [""])[-1][:160]))
        self.assertIsNotNone(r["pf"], "no PREFLIGHT.json was written (exit %s)" % r["rc"])
        pcb = r["pf"]["checks"].get("page_count_band")
        self.assertTrue(pcb is None or pcb.get("result") != "PASS", "a band that never settled must not read PASS")
        self.assertNotEqual(r["rc"], 0, "a book whose page band never settled must not exit 0")

    def test_03_S12_a_crash_leaves_no_unquarantined_outputs(self):
        r = self.R["oscillating"]
        if r["pf"] is not None:
            self.skipTest("the build wrote a verdict; nothing to quarantine")
        left = sorted(p.name for p in r["dir"].iterdir()) if r["dir"].is_dir() else []
        quarantined = any("BLOCKED_NOT_FOR_UPLOAD" in n for n in left)
        self.assertTrue(not left or quarantined, "after a crash the output folder holds %d unapproved file(s) and no BLOCKED_NOT_FOR_UPLOAD marker" % len(left))


if __name__ == "__main__":
    unittest.main()
