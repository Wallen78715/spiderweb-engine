#!/usr/bin/env python3
"""End-to-end fail-closed suite for the canonical build engine (publish_pipeline v1.8.1), written 10 Dec 2026 for the control arm.
Every test runs the engine's REAL command line on a synthetic fixture and asserts three things: the exit code, the on-disk state of the
output folder (quarantined or not), and the specific gate's own verdict in PREFLIGHT.json. Error codes and verdict words are asserted,
never message prose.
  PP_PATH  = the pipeline file under test (default: engine/publish_pipeline_v1.8.1_failclosed.py)
  CA_WORK  = a NEW folder for the build outputs (default: CA/<pid>)
Builds run in parallel in setUpClass; each test reads its own build's result."""
import concurrent.futures as cf, hashlib, json, os, subprocess, sys, unittest
from pathlib import Path

import tempfile
ENG = Path(__file__).resolve().parent.parent
PP = Path(os.environ.get("PP_PATH", ENG / "engine" / "publish_pipeline_v1.8.1_failclosed.py"))
WORK = Path(os.environ.get("CA_WORK", Path(tempfile.gettempdir()) / f"spw_e2e_{os.getpid()}"))
FX = ENG / "control_arm" / "fixtures"
NAME = "pipe_fx_manuscript.md"
COVER_OK = FX / "covers" / "pipe_fx_kindle_cover_1600x2560.jpg"
COVER_BAD = FX / "covers" / "pipe_fx_kindle_cover_1600x2400.jpg"
BASE = ["--title", "Synthetic Control Manuscript", "--author", "Fixture Author", "--register", str(FX / "B_PASS" / "pipe_fx_register.csv"), "--kindle-cover", str(COVER_OK)]
BLOCKED = "BLOCKED_NOT_FOR_UPLOAD"


def args_for(build):
    d = {"F2": "F2", "F3": "F3", "F5": "F5", "SHORT": "SHORT", "TINY": "TINY"}.get(build, "B_PASS")
    a = list(BASE)
    if build not in ("SHORT", "TINY"):
        a += ["--manifest", str(FX / d / "pipe_fx_manifest.json")]
    if build == "F1":
        a[a.index("--title") + 1] = "Synthetic Control Manuscript, Book 3"
    if build == "F4":
        a[a.index("--kindle-cover") + 1] = str(COVER_BAD)
    if build == "RB":
        a += ["--build-mode", "RELEASE"]
    if build == "AUTHOR":
        a[a.index("--author") + 1] = "PLACEHOLDER"
    if build == "FROZEN":
        a[a.index("--title") + 1] = "Follow the Money"
    if build == "DBID":
        a += ["--db", str(FX / "db" / "empty_handoff.db")]
    return FX / d / NAME, a


BUILDS = ("B_PASS", "F1", "F2", "F3", "F4", "F5", "RB", "AUTHOR", "FROZEN", "SHORT", "TINY", "DBID")
RESULTS = {}


def run_build(build):
    cand, a = args_for(build)
    out = WORK / build
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PLAYWRIGHT_BROWSERS_PATH=str(ENG / "runtime" / "ms-playwright"), PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-B", str(PP), str(cand), str(out)] + a, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=900)
    pf = None
    if (out / "PREFLIGHT.json").is_file():
        try:
            pf = json.loads((out / "PREFLIGHT.json").read_text(encoding="utf-8"))
        except Exception:
            pf = None
    top = sorted(p.name for p in out.iterdir()) if out.is_dir() else []
    allfiles = [str(p.relative_to(out)) for p in out.rglob("*") if p.is_file()] if out.is_dir() else []
    last = [l for l in r.stdout.splitlines() if l.strip()][-1:] or [""]
    return build, {"exit": r.returncode, "stdout_last": last[0], "stderr_tail": r.stderr[-1500:], "pf": pf, "top": top, "all": allfiles, "out": out}


class FailClosedE2E(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        WORK.mkdir(parents=True, exist_ok=False)
        with cf.ThreadPoolExecutor(max_workers=int(os.environ.get("CA_PAR", "4"))) as ex:
            for b, res in ex.map(run_build, BUILDS):
                RESULTS[b] = res

    # ---- helpers ------------------------------------------------------------------------------------------------------------------
    def R(self, b):
        r = RESULTS[b]
        self.assertIsNotNone(r["pf"], f"{b}: PREFLIGHT.json missing or unparseable (exit {r['exit']}; stderr {r['stderr_tail'][-300:]})")
        return r

    def gate(self, b, key, want):
        r = self.R(b)
        self.assertEqual((r["pf"]["checks"].get(key) or {}).get("result"), want, f"{b}: checks[{key}]")

    def quarantined(self, b):
        r = self.R(b)
        self.assertEqual(set(r["top"]), {"PREFLIGHT.json", "BLOCKED_NOT_FOR_UPLOAD.txt", BLOCKED}, f"{b}: top level must hold only the notice, PREFLIGHT and the quarantine folder")
        self.assertFalse(any(n.endswith(".epub") or n.endswith(".pdf") for n in r["top"]), f"{b}: a deliverable is at the top level")

    def failed(self, b, code=1):
        r = self.R(b)
        self.assertEqual(r["exit"], code, f"{b}: exit code")
        self.assertEqual(r["pf"]["preflight"]["exit_code"], code, f"{b}: preflight exit_code")
        self.assertIn(r["pf"]["preflight"]["release_status"], ("FAILED", "BLOCKED"), f"{b}: release_status")

    # ---- the passing build ------------------------------------------------------------------------------------------------------
    def test_E00_pass_build_is_green_and_complete(self):
        r = self.R("B_PASS")
        self.assertEqual(r["exit"], 0, "B_PASS exit")
        self.assertEqual(r["pf"]["preflight"]["fail"], [], "B_PASS has a FAILed check")
        self.assertNotIn(BLOCKED, r["top"])
        self.assertTrue(any(n.endswith(".epub") for n in r["top"]) and any(n.endswith("_INTERIOR_6x9.pdf") for n in r["top"]), "deliverables at top level")
        self.assertTrue(r["stdout_last"].startswith("BUILD STATUS: CANDIDATE"), r["stdout_last"])
        man = [l for l in (r["out"] / "SHA256_MANIFEST.txt").read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")]
        okc = sum(1 for l in man if hashlib.sha256((r["out"] / l.split("  ", 1)[1]).read_bytes()).hexdigest() == l.split("  ", 1)[0])
        self.assertGreater(len(man), 5); self.assertEqual(okc, len(man), "manifest lines that verify")
        # a validator that did not run must never read PASS (no Java on this host)
        self.assertEqual(r["pf"]["checks"]["epubcheck"]["result"], "UNAVAILABLE")
        self.assertEqual(r["pf"]["checks"]["epubcheck_traceability"]["result"], "UNAVAILABLE")

    # ---- one refusal per gate ---------------------------------------------------------------------------------------------------
    def test_E01_series_position_in_title_refused(self):
        self.failed("F1"); self.quarantined("F1"); self.gate("F1", "series_position_guard", "FAIL"); self.gate("F1", "series_numbering", "FAIL")
        self.assertTrue(RESULTS["F1"]["stdout_last"].startswith("BUILD STATUS: FAILED"))

    def test_E02_unresolved_citation_refused(self):
        self.failed("F2"); self.quarantined("F2"); self.gate("F2", "leftover_bracket_keys", "FAIL"); self.gate("F2", "reader_numbering", "FAIL")

    def test_E03_checksum_mismatch_refused_before_build(self):
        self.failed("F3"); self.gate("F3", "candidate_identity_manifest", "FAIL")
        self.assertTrue(RESULTS["F3"]["pf"]["preflight"].get("refused_before_build"))
        self.assertFalse(any(f.endswith(".epub") or f.endswith(".pdf") for f in RESULTS["F3"]["all"]), "nothing may be built")

    def test_E04_wrong_size_kindle_cover_refused(self):
        self.failed("F4"); self.quarantined("F4"); self.gate("F4", "kindle_cover_image", "FAIL")

    def test_E05_script_in_manuscript_refused(self):
        self.failed("F5"); self.quarantined("F5"); self.gate("F5", "active_content", "FAIL")

    def test_E06_release_without_evidence_blocked(self):
        self.failed("RB", 3); self.quarantined("RB")
        for g in ("production_artifacts", "manuscript_version", "rights_clearance", "cover_asset_approval", "human_review_signatures"):
            self.gate("RB", g, "FAIL")
        self.assertTrue(RESULTS["RB"]["stdout_last"].startswith("RELEASE STATUS: BLOCKED"))

    def test_E07_placeholder_author_refused(self):
        self.failed("AUTHOR"); self.gate("AUTHOR", "author_identity", "FAIL"); self.assertTrue(RESULTS["AUTHOR"]["pf"]["preflight"].get("refused_before_build"))

    def test_E08_published_title_refused(self):
        self.failed("FROZEN"); self.gate("FROZEN", "working_title_guard", "FAIL")

    def test_E09_short_book_refused_for_hardcover_and_spine(self):
        self.failed("SHORT"); self.quarantined("SHORT")
        self.gate("SHORT", "hardcover_page_range_75_550", "FAIL"); self.gate("SHORT", "spine_text_allowed_ge_79", "FAIL"); self.gate("SHORT", "page_count_band", "PASS")

    def test_E10_tiny_book_outside_kdp_page_range_refused(self):
        self.failed("TINY"); self.gate("TINY", "page_count_band", "FAIL")

    def test_E11_candidate_not_registered_in_db_refused(self):
        self.failed("DBID"); self.gate("DBID", "candidate_identity_db", "FAIL")


if __name__ == "__main__":
    unittest.main(verbosity=2)
