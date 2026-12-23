# RC3.3 ADAPTED COPY (3 documented adaptations: V08 fixture human_approval gains created_at and its INSERT names columns; V09 expected fail sets gain the NEW v1.8 gate production_artifacts) of out/A3/phaseE_pipeline/test_publish_pipeline_v17.py: the ONLY change is that the V08 synthetic fixture human_approval table gains a created_at column (v1.8 requires it and fails closed without it).
"""Tests for publish_pipeline v1.7 release gates (SWF-005 batch 3, Agent A, Phase E). stdlib unittest; no network; the canonical db is opened READ-ONLY.
    PP_PATH=<pipeline> [PACKAGES_RELEASE="dirB12:dirB21"] [OLD_B21_PKG=<v1.6 B21 package>] python3 -I -B test_publish_pipeline_v17.py
V01 R-series keys: the B21 v0.9.3 reader edition leaves 0 keys and 0 unresolved; the R1..R6 rows become notes (v1.6's KEY_RE leaves [R1] in place)
V02 leftover_bracket_keys on REAL rendered output: the v1.6 B21 package FAILs with [R1]..[R6] (13 per layer); the v1.7 packages PASS (0)
V03 leftover-key input mutants ([R1], [C12.08-01], [B05-12], [L09-01; L09-02], [SUB-21-001]) FAIL; [1], [sic], [UNVERIFIED — x] do not
V04 figure_assets: caption without an image -> FLAG/FAIL; with an image -> PASS
V05 internal_identifiers_body: FD-/SWF-nnn/file names in the body -> FLAG/FAIL; same tokens in front matter -> not this gate
V06 DB gates on the canonical db (read-only): v0.4.4 / v0.4.3 / v0.9.3 PASS the version gate; v0.4.2 (superseded) and an unknown sha FAIL; rights,
    cover (v3 proof AND the reported-approved original) and human signatures FAIL today (0 clearances, 0/68 and 0/96 human checks, 0 approvals)
V07 fail closed: RELEASE without --release-db -> 4 FAIL; CANDIDATE -> NOTE; a db without the tables -> FAIL
V08 a SYNTHETIC db (new file, never the canonical one) where everything is in place -> 4 PASS; removing each element -> that gate FAILs
V09 (PACKAGES_RELEASE) RELEASE builds of B12 v0.4.4 and B21 v0.9.3 FAIL for exactly the expected reasons, and PASS numbering / keys / version /
    identity / EPUB checks
V10 the placeholder author is still refused before anything is built"""
import hashlib, json, os, sqlite3, sys, tempfile, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parents[2] / "A3" / "phaseE_pipeline"   # adapted copy: fixtures resolve as in the original
PP_PATH = Path(os.environ.get("PP_PATH", HERE / "publish_pipeline_v1.7.py"))
import importlib.util
_s = importlib.util.spec_from_file_location("pp17", PP_PATH); PP = importlib.util.module_from_spec(_s); _s.loader.exec_module(PP)
_s6 = importlib.util.spec_from_file_location("pp16", HERE.parent / "task1_pipeline" / "publish_pipeline_v1.6.py"); P16 = importlib.util.module_from_spec(_s6); _s6.loader.exec_module(P16)
OUT = HERE.parents[1]; SPR = OUT.parents[1]; Q = SPR / "SWF_004_2026-11-05" / "factory" / "queue"; CANON = SPR / "SWF_004_2026-11-05" / "work" / "db" / "swf_poc_v7.db"
B21 = OUT / "B4" / "AMC_B21_THE_HUMAN_ADVANTAGE_v0.9.3_WORKING_COPY_UNAPPROVED.md"; REG21 = Q / "0028_AMC_B21_BOOK_v0.9" / "B21_EVIDENCE_REGISTER_v4.csv"
SHA = {"v0.4.4": "4bf7bdfbbf25f00de19bbdede92f98250dd2b93733db92d013b9dd0348184ee1", "v0.4.3": "7b9d356e303b162a834ad821301b96c5d24d4d1c9a9f52b074dfe9925da8771c",
       "v0.9.3": "ec2567db8b4aeef99c37cd9ee65f399238182cc0edee0bf3d3009b7fd28b94fc"}
V3_B12 = "80c2b543eeb042d743b7c56ca55fa76ccf76109d6b84d15e8d69275bcaac1f68"; ORIG_B12 = "e1b3f4b45621d738343dd43d6ca2ec8362442af73008110eb2624d9cfb2bfb4c"
TMP = Path(os.environ.get("A3_TMP", OUT / "A3" / "_tmp")); TMP.mkdir(exist_ok=True)
PKR = [Path(p) for p in os.environ.get("PACKAGES_RELEASE", "").split(":") if p]; OLD21 = Path(os.environ.get("OLD_B21_PKG", OUT / "A3" / "task2_packages" / "packages" / "AMC_B21_v0.9.3_UNAPPROVED_CANDIDATE_PACKAGE_2026-11-05T2100Z"))


def tx(front="", body=""):
    t = PP._norm(front + " Chapter 1 — Synthetic " + body); return {"epub": t, "pdf": t, "epub_nav": ""}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class T(unittest.TestCase):
    def test_V01_r_keys(self):
        text = B21.read_text(encoding="utf-8"); reg = PP.load_register(REG21)
        md, rep = PP.reader_edition(text, reg)
        self.assertEqual(rep["keys_left_in_reader_markdown"], []); self.assertEqual(sorted(set(rep["unresolved_keys"])), [])
        self.assertNotIn("[R1", md.replace("\\[", "["))
        md16, rep16 = P16.reader_edition(text, P16.load_register(REG21))
        self.assertIn("[R1]", md16.replace("\\[", "[").replace("\\]", "]")); self.assertGreater(rep["notes_total"], rep16["notes_total"])

    def test_V02_real_output(self):
        if OLD21.is_dir():
            pre = json.loads((OLD21 / "PREFLIGHT.json").read_text(encoding="utf-8")); t = PP.rendered_texts(pre["outputs"]["epub"]["path"], pre["outputs"]["interior_pdf"]["path"])
            g = PP.gate_leftover_keys(Path(pre["outputs"]["reader_edition_source_md"]["path"]).read_text(encoding="utf-8"), t)
            self.assertEqual(g["result"], "FAIL"); self.assertEqual(g["counts_by_layer"], {"R": 13, "E": 13, "P": 13}); self.assertEqual(sorted({h["match"] for h in g["hits"]}), [f"[R{i}]" for i in range(1, 7)])
        for p in PKR:
            pre = json.loads((p / "PREFLIGHT.json").read_text(encoding="utf-8"))
            self.assertEqual(pre["checks"]["leftover_bracket_keys"]["result"], "PASS", p.name); self.assertEqual(pre["checks"]["leftover_bracket_keys"]["hit_total"], 0)

    def test_V03_leftover_mutants(self):
        for tok in ("[R1]", "[C12.08-01]", "[B05-12]", "[L09-01; L09-02]", "[SUB-21-001]", "[R6, p. 4]"):
            for layer in ("epub", "pdf"):
                t = tx(body="text"); t[layer] = PP._norm(t[layer] + " a claim " + tok + " ends.")
                self.assertEqual(PP.gate_leftover_keys("", t)["result"], "FAIL", (tok, layer))
            self.assertEqual(PP.gate_leftover_keys("x \\" + tok[:-1] + "\\] y", tx())["result"], "FAIL", tok)
        for tok in ("[1]", "[sic]", "[UNVERIFIED — check]", "[and other series marks]"):
            self.assertEqual(PP.gate_leftover_keys("", tx(body="a " + tok))["result"], "PASS", tok)

    def test_V04_figures(self):
        md0 = "# Chapter 1 — X\n\n*Figure 1 — A caption.* [production: restore]\n\nText.\n"
        md1 = "# Chapter 1 — X\n\n![Figure 1](images/fig1.png)\n\n*Figure 1 — A caption.*\n\nText.\n"
        self.assertEqual(PP.gate_figure_assets(md0, "/nonexistent.epub", "CANDIDATE")["result"], "FLAG"); self.assertEqual(PP.gate_figure_assets(md0, "/nonexistent.epub", "RELEASE")["result"], "FAIL")
        self.assertEqual(PP.gate_figure_assets(md1, "/nonexistent.epub", "RELEASE")["result"], "PASS")

    def test_V05_internal_ids(self):
        for tok in ("FD-B-03", "SWF-005", "notes_v2.csv", "build.py"):
            self.assertEqual(PP.gate_internal_ids_body(tx(body="see " + tok), "RELEASE")["result"], "FAIL", tok)
            self.assertEqual(PP.gate_internal_ids_body(tx(front="see " + tok, body="clean"), "RELEASE")["result"], "PASS", tok)
        self.assertEqual(PP.gate_internal_ids_body(tx(body="see FD-B-03"), "CANDIDATE")["result"], "FLAG")

    def test_V06_db_gates_canonical(self):
        for bp, v in (("AMC-B12", "v0.4.4"), ("AMC-B12", "v0.4.3"), ("AMC-B21", "v0.9.3")):
            self.assertEqual(PP.gate_release_db(CANON, bp, SHA[v], V3_B12, "RELEASE")["manuscript_version"]["result"], "PASS", v)
        v042 = sha(OUT / "B3" / "AMC_B12_THE_AUTOMATION_ECONOMY_v0.4.2_WORKING_COPY_UNAPPROVED.md")
        g = PP.gate_release_db(CANON, "AMC-B12", v042, V3_B12, "RELEASE"); self.assertEqual(g["manuscript_version"]["result"], "FAIL"); self.assertIn("SUPERSEDED", g["manuscript_version"]["why"])
        g = PP.gate_release_db(CANON, "AMC-B12", "0" * 64, ORIG_B12, "RELEASE")
        self.assertEqual({k: v["result"] for k, v in g.items()}, {"manuscript_version": "FAIL", "rights_clearance": "FAIL", "cover_asset_approval": "FAIL", "human_review_signatures": "FAIL"})
        self.assertIn("0/68", g["human_review_signatures"]["why"])
        self.assertIn("0/96", PP.gate_release_db(CANON, "AMC-B21", SHA["v0.9.3"], None, "RELEASE")["human_review_signatures"]["why"])
        self.assertIn("UPSCALED_PROOF_UNAPPROVED", PP.gate_release_db(CANON, "AMC-B12", SHA["v0.4.4"], V3_B12, "RELEASE")["cover_asset_approval"]["why"])
        self.assertEqual(PP.gate_release_db(CANON, "AMC-B12", SHA["v0.4.4"], V3_B12, "CANDIDATE")["rights_clearance"]["result"], "FLAG")

    def test_V07_fail_closed(self):
        self.assertEqual({v["result"] for v in PP.gate_release_db(None, "AMC-B12", "x", None, "RELEASE").values()}, {"FAIL"})
        self.assertEqual({v["result"] for v in PP.gate_release_db(None, "AMC-B12", "x", None, "CANDIDATE").values()}, {"NOTE"})
        d = Path(tempfile.mkdtemp(prefix="v17_", dir=TMP)); e = d / "empty.db"; sqlite3.connect(e).close()
        self.assertEqual({v["result"] for v in PP.gate_release_db(e, "AMC-B12", "x", None, "RELEASE").values()}, {"FAIL"}); e.unlink(); d.rmdir()

    def _synth(self, drop=None):
        d = Path(tempfile.mkdtemp(prefix="v17s_", dir=TMP)); db = d / "synthetic_release_gate_fixture.db"; c = sqlite3.connect(db)
        c.executescript("""CREATE TABLE actor (actor_id TEXT PRIMARY KEY, kind TEXT, is_synthetic INTEGER);
          CREATE TABLE manuscript_baseline (blueprint_id TEXT, version TEXT, sha256 TEXT, file_name TEXT, status TEXT, basis TEXT, actor_id TEXT, at_utc TEXT);
          CREATE TABLE rights_record (rights_id TEXT, book_id TEXT, item_type TEXT, item_ref TEXT, status TEXT, supersedes TEXT, actor_id TEXT);
          CREATE TABLE intake_item (item_id TEXT, raw_sha256 TEXT); CREATE TABLE asset_intake_detail (item_id TEXT, approval_status TEXT, asset_class TEXT);
          CREATE TABLE human_check_task (task_id TEXT, book_id TEXT); CREATE TABLE human_check_result (task_id TEXT, outcome TEXT, checker_actor_id TEXT);
          CREATE TABLE human_approval (entity_type TEXT, entity_id TEXT, decision TEXT, actor_id TEXT, created_at TEXT DEFAULT '2026-11-05');
          INSERT INTO actor VALUES ('H','HUMAN',0),('AI','AI',0),('S','HUMAN',1);
          INSERT INTO manuscript_baseline VALUES ('SYN-B1','v1','""" + "a" * 64 + """','f.md','BASELINE_WORKING_COPY','t','AI','2026');
          INSERT INTO rights_record VALUES ('R1','SYN-B1','COVER_ART','cover','CLEARED_BY_HUMAN',NULL,'H');
          INSERT INTO intake_item VALUES ('I1','""" + "c" * 64 + """'); INSERT INTO asset_intake_detail VALUES ('I1','REPORTED_APPROVED_BY_FOUNDER_NOT_RECORDED_AS_HUMAN_APPROVAL','COVER_ORIGINAL');
          INSERT INTO human_check_task VALUES ('T1','SYN-B1'),('T2','SYN-B1'); INSERT INTO human_check_result VALUES ('T1','CONFIRMED','H'),('T2','CONFIRMED','H');
          INSERT INTO human_approval (entity_type, entity_id, decision, actor_id) VALUES ('manuscript_version','""" + "a" * 64 + """','APPROVE','H');""")
        if drop:
            c.executescript(drop)
        c.commit(); c.close(); return db

    def test_V08_synthetic_positive_and_mutants(self):
        db = self._synth(); g = PP.gate_release_db(db, "SYN-B1", "a" * 64, "c" * 64, "RELEASE")
        self.assertEqual({k: v["result"] for k, v in g.items()}, dict.fromkeys(g, "PASS")); db.unlink(); db.parent.rmdir()
        for gate, drop in (("manuscript_version", "UPDATE manuscript_baseline SET status='SUPERSEDED_WORKING_COPY';"), ("rights_clearance", "UPDATE rights_record SET status='PERMISSION_REQUESTED';"),
                           ("rights_clearance", "UPDATE rights_record SET actor_id='AI';"), ("cover_asset_approval", "UPDATE rights_record SET actor_id='AI';"),
                           ("human_review_signatures", "UPDATE human_check_result SET checker_actor_id='S';"), ("cover_asset_approval", "UPDATE asset_intake_detail SET approval_status='UPSCALED_PROOF_UNAPPROVED';"),
                           ("human_review_signatures", "DELETE FROM human_check_result WHERE task_id='T2';"), ("human_review_signatures", "UPDATE actor SET is_synthetic=1 WHERE actor_id='H';"),
                           ("human_review_signatures", "DELETE FROM human_approval;")):
            db = self._synth(drop); g = PP.gate_release_db(db, "SYN-B1", "a" * 64, "c" * 64, "RELEASE")
            self.assertEqual(g[gate]["result"], "FAIL", (gate, drop)); db.unlink(); db.parent.rmdir()

    def test_V09_release_builds_fail_for_the_right_reasons(self):
        if not PKR:
            self.skipTest("PACKAGES_RELEASE not given")
        exp = {"AMC_B12": {"production_residue", "disclaimer_drafting_notes", "figure_assets", "internal_identifiers_body", "rights_clearance", "cover_asset_approval", "human_review_signatures", "production_artifacts"},
               "AMC_B21": {"production_residue", "disclaimer_drafting_notes", "rights_clearance", "cover_asset_approval", "human_review_signatures", "production_artifacts"}}
        for p in PKR:
            pre = json.loads((p / "PREFLIGHT.json").read_text(encoding="utf-8")); key = "AMC_B12" if "B12" in p.name else "AMC_B21"
            self.assertEqual(pre["build_mode"], "RELEASE"); self.assertEqual(pre["preflight"]["overall"], "FAIL")
            self.assertEqual(set(pre["preflight"]["fail"]), exp[key], p.name)
            for k in ("reader_numbering", "series_numbering", "leftover_bracket_keys", "manuscript_version", "author_identity", "reader_text_clean", "no_placeholder_author") + (("internal_identifiers_body",) if key == "AMC_B21" else ()):
                self.assertEqual(pre["checks"][k]["result"], "PASS", (p.name, k))

    def test_V10_placeholder_author(self):
        d = Path(tempfile.mkdtemp(prefix="v17a_", dir=TMP)); c = d / "c.md"; c.write_text("# Chapter 1\n\nx\n", encoding="utf-8")
        r = PP.build(c, d / "o", "X", "PLACEHOLDER AUTHOR", blueprint_id="AMC-B12", build_mode="RELEASE")
        self.assertEqual(r["checks"]["author_identity"]["result"], "FAIL"); self.assertFalse(any(x.suffix in (".epub", ".pdf") for x in (d / "o").iterdir()))
        for x in sorted(d.rglob("*"), reverse=True):
            x.unlink() if x.is_file() else x.rmdir()
        d.rmdir()

    def test_V11_legal_bracket_placeholder(self):
        md = "# Important information about this book\n\nNotice [Add the reviewer names only when that has happened].\n\n# Chapter 1 — X\n\nBody.\n"
        t = tx(front="Notice [Add the reviewer names only when that has happened].")
        g = PP.gate_disclaimer_drafting_notes(md, t, "RELEASE"); self.assertEqual(g["result"], "FAIL"); self.assertTrue(any(h["rule"] == "bracket_placeholder" for h in g["hits"]))
        self.assertEqual(PP.gate_disclaimer_drafting_notes(md.replace(" [Add the reviewer names only when that has happened]", ""), tx(front="Notice."), "RELEASE")["result"], "PASS")


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], "-v"])
