#!/usr/bin/env python3
"""v182j2 COPY of tests/test_failclosed_e2e_v182j.py (11 Dec 2026). ONLY CHANGE: the four planted builds (TRIM_NP, BLEED_IMG, EPUB_TRACE,
EPUB_READER) read the EPUBCheck-clean fixtures in control_arm/fixtures_v182j2 (make_fixtures_v182j2.py says why). Every assertion is the
same as in v182j: E12/E13/E15/E16 still demand that EXACTLY their one gate FAILs - with EPUBCheck running on every build.
v182j COPY of tests/test_failclosed_e2e_v182.py (11 Dec 2026): the SAME suite run WITH EPUBCheck. It REQUIRES the environment variable
EPUBCHECK_JAR (an existing epubcheck.jar) and a java on PATH, and refuses to load otherwise (a suite that silently fell back to the no-Java
assertions would hide a missing validator). Every build gets --epubcheck <jar>. E00 now asserts both EPUBCheck gates PASS on the clean build
(it asserted UNAVAILABLE without Java). E15 / E16 are new: one single-defect build per EPUBCheck gate, planted through the manuscript
(fixtures: control_arm/fixtures_v182j, make_fixtures_v182j.py). Everything else is unchanged from v182.
v182 COPY of tests/test_failclosed_e2e.py (10 Dec 2026). E00-E11 are unchanged; E12-E14 are new: one single-defect build per print-geometry
gate that v1.8.1 could not fail (trim_size, single_pages_no_bleed, cover_geometry), each planted through a REAL engine input (manuscript raw HTML,
or the book profile declaration) - never by editing a produced file. Fixtures: control_arm/fixtures_v182 (make_fixtures_v182.py).
End-to-end fail-closed suite for the canonical build engine (publish_pipeline v1.8.1), written 10 Dec 2026 for the control arm.
Every test runs the engine's REAL command line on a synthetic fixture and asserts three things: the exit code, the on-disk state of the
output folder (quarantined or not), and the specific gate's own verdict in PREFLIGHT.json. Error codes and verdict words are asserted,
never message prose.
  PP_PATH  = the pipeline file under test (default: engine/publish_pipeline_v1.8.1_failclosed.py)
  CA_WORK  = a NEW folder for the build outputs (default: CA/<pid>)
Builds run in parallel in setUpClass; each test reads its own build's result."""
import concurrent.futures as cf, hashlib, json, os, shutil, subprocess, sys, unittest
from pathlib import Path

import tempfile
ENG = Path(__file__).resolve().parent.parent
PP = Path(os.environ.get("PP_PATH", ENG / "engine" / "publish_pipeline_v1.8.2_livegates.py"))
WORK = Path(os.environ.get("CA_WORK", Path(tempfile.gettempdir()) / f"spw_e2e_{os.getpid()}"))
FX = ENG / "control_arm" / "fixtures"
FX2 = ENG / "control_arm" / "fixtures_v182"   # v182
FX3 = ENG / "control_arm" / "fixtures_v182j2"  # v182j2: EPUBCheck-clean fixtures
JAR = os.environ.get("EPUBCHECK_JAR", "")   # v182j: required
if not (JAR and Path(JAR).is_file() and shutil.which("java")):
    raise SystemExit(f"v182j needs EPUBCHECK_JAR (an existing jar) and java on PATH: jar={JAR!r} java={shutil.which('java')!r} - refusing to run")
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
    # ---- v182: one planted defect per print-geometry gate (no --manifest for a changed manuscript, as for SHORT / TINY) ------------------
    if build == "TRIM_NP":      # Chapter 6 puts ONE page on a 5.5 x 8.5 in named page, far beyond page 3
        return FX3 / "TRIM_NAMED_PAGE" / NAME, list(BASE)   # v182j2: clean fixture
    if build == "BLEED_IMG":    # Chapter 2 carries an image pulled 1 in past the left margin, off the page edge
        return FX3 / "BLEED_IMAGE" / NAME, list(BASE)   # v182j2: clean fixture
    if build == "PAPER_DECL":   # the book profile declares cream paper; the covers are built with --paper white (default)
        a += ["--book-profile", str(FX2 / "profiles" / "profile_cream.json")]
    if build == "EPUB_TRACE":   # v182j: invalid XHTML only in a section the reader edition drops (traceability EPUB only)
        return FX3 / "TRACE_ONLY_INVALID" / NAME, list(BASE)
    if build == "EPUB_READER":  # v182j: a cross-reference into a section the reader edition drops (reader EPUB only)
        return FX3 / "READER_ONLY_INVALID" / NAME, list(BASE)
    if build == "PROFILE_OK":   # positive control: the same profile path with white paper must PASS
        a += ["--book-profile", str(FX2 / "profiles" / "profile_white.json")]
    return FX / d / NAME, a


BUILDS = ("B_PASS", "F1", "F2", "F3", "F4", "F5", "RB", "AUTHOR", "FROZEN", "SHORT", "TINY", "DBID", "TRIM_NP", "BLEED_IMG", "PAPER_DECL", "PROFILE_OK", "EPUB_TRACE", "EPUB_READER")
RESULTS = {}


def run_build(build):
    cand, a = args_for(build)
    a = list(a) + ["--epubcheck", JAR]   # v182j: every build runs EPUBCheck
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
        # v182j: EPUBCheck RAN on both EPUBs and found no fatal and no error (v182 asserted UNAVAILABLE: no Java on the host then)
        for k in ("epubcheck", "epubcheck_traceability"):
            c = r["pf"]["checks"][k]
            self.assertEqual(c["result"], "PASS", f"{k}: {c}"); self.assertEqual((c.get("fatals"), c.get("errors")), (0, 0), f"{k}: {c}")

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

    # ---- v182: the three print-geometry gates, one single-defect build each ------------------------------------------------------
    def only_fail(self, b, key):
        self.assertEqual(self.R(b)["pf"]["preflight"]["fail"], [key], f"{b}: single-defect build must FAIL exactly {key}")

    def test_E12_page_of_another_size_refused(self):
        self.failed("TRIM_NP"); self.quarantined("TRIM_NP"); self.gate("TRIM_NP", "trim_size", "FAIL")
        self.gate("TRIM_NP", "single_pages_no_bleed", "PASS"); self.gate("TRIM_NP", "cover_geometry", "PASS"); self.only_fail("TRIM_NP", "trim_size")
        wrong = RESULTS["TRIM_NP"]["pf"]["checks"]["trim_size"].get("wrong_pages") or [{"page": 0}]
        self.assertTrue(all(w["page"] > 3 for w in wrong), f"the odd page must lie beyond page 3 (v1.8.1 read pages[:3]): {wrong}")

    def test_E13_bleeding_image_refused(self):
        self.failed("BLEED_IMG"); self.quarantined("BLEED_IMG"); self.gate("BLEED_IMG", "single_pages_no_bleed", "FAIL")
        self.gate("BLEED_IMG", "trim_size", "PASS"); self.gate("BLEED_IMG", "cover_geometry", "PASS"); self.only_fail("BLEED_IMG", "single_pages_no_bleed")

    def test_E14_cover_built_for_the_wrong_paper_refused(self):
        self.failed("PAPER_DECL"); self.quarantined("PAPER_DECL"); self.gate("PAPER_DECL", "cover_geometry", "FAIL")
        self.gate("PAPER_DECL", "trim_size", "PASS"); self.gate("PAPER_DECL", "single_pages_no_bleed", "PASS"); self.only_fail("PAPER_DECL", "cover_geometry")
        ok = self.R("PROFILE_OK")   # positive control: the profile path can PASS, so the FAIL above is the paper, not the profile
        self.assertEqual(ok["exit"], 0, "PROFILE_OK exit"); self.assertEqual(ok["pf"]["preflight"]["fail"], [], "PROFILE_OK fail list")
        self.gate("PROFILE_OK", "cover_geometry", "PASS")
        self.assertIn("book profile", ok["pf"]["checks"]["cover_geometry"]["expected_from"]["paper"])



    # ---- v182j: the two EPUBCheck gates, one single-defect build each --------------------------------------------------------------
    def test_E15_invalid_markup_in_the_traceability_edition_refused(self):
        self.failed("EPUB_TRACE"); self.quarantined("EPUB_TRACE"); self.gate("EPUB_TRACE", "epubcheck_traceability", "FAIL")
        self.gate("EPUB_TRACE", "epubcheck", "PASS"); self.only_fail("EPUB_TRACE", "epubcheck_traceability")
        self.assertGreater(RESULTS["EPUB_TRACE"]["pf"]["checks"]["epubcheck_traceability"].get("errors", 0) + RESULTS["EPUB_TRACE"]["pf"]["checks"]["epubcheck_traceability"].get("fatals", 0), 0)

    def test_E16_dangling_cross_reference_in_the_reader_edition_refused(self):
        self.failed("EPUB_READER"); self.quarantined("EPUB_READER"); self.gate("EPUB_READER", "epubcheck", "FAIL")
        self.gate("EPUB_READER", "epubcheck_traceability", "PASS"); self.only_fail("EPUB_READER", "epubcheck")
        self.assertGreater(RESULTS["EPUB_READER"]["pf"]["checks"]["epubcheck"].get("errors", 0) + RESULTS["EPUB_READER"]["pf"]["checks"]["epubcheck"].get("fatals", 0), 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
