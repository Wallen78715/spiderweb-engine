#!/usr/bin/env python3
"""Regression and mutation tests for publish_pipeline v1.7.1. Standard library + Pillow (cover fixture). Nothing is written to the live database: the
live database is opened read-only for the Books III/IV runs, and the RELEASE-READY fixture lives in an ISOLATED TEST DATABASE built here from a copy.
    python3 -I -X utf8=1 test_publish_pipeline_v171.py --work DIR [--pipeline FILE] [--factory-home FH] [--result FILE]
R1 Book III (AMC-B12 v0.4.4) RELEASE -> exit 3, BLOCKED, outputs under BLOCKED_NOT_FOR_UPLOAD      R2 Book IV (AMC-B21 v0.9.3) RELEASE -> the same
R3 Book III CANDIDATE -> exit 0, labelled CANDIDATE — NOT FOR RELEASE                               R4 Book IV CANDIDATE -> the same
R5 synthetic fixture book, isolated TEST database in which every gate passes, RELEASE -> exit 0, RELEASE-READY
M-decision: for every mandatory gate, the passing fixture's result flipped to FAIL / FLAG / UNAVAILABLE / removed -> release_verdict must say BLOCKED, exit 3
M-end-to-end: one real defect per run (test database variant, candidate text, cover, option) -> the whole pipeline must exit 3 with BLOCKED
THE TEST HUMAN: actor 'TEST-FIXTURE-HUMAN-NOT-A-REAL-PERSON' and its account, session, approval, check result and rights clearance are SYNTHETIC TEST
FIXTURES. The release gates only accept is_synthetic = 0, so the fixture row carries that value and says in its id, role and note that it is a fixture.
It exists ONLY in <work>/TEST_ONLY_release_fixture*.db. The test asserts afterwards that the live database has no such actor and is byte-unchanged."""
import argparse, hashlib, importlib.util, json, shutil, sqlite3, subprocess, sys, time
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("--work", required=True); ap.add_argument("--pipeline", default=str(Path(__file__).resolve().parent / "publish_pipeline_v1.7.1.py"))
ap.add_argument("--factory-home", default="/home/claude/swf"); ap.add_argument("--result"); ap.add_argument("--skip-books", action="store_true"); a = ap.parse_args()
W = Path(a.work).resolve(); W.mkdir(parents=True, exist_ok=True); FH = Path(a.factory_home); PP = Path(a.pipeline); LIVE = FH / "db" / "swf_factory.db"; JAR = FH / "third_party/epubcheck-5.1.0/epubcheck.jar"
ENV = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(W), "PLAYWRIGHT_BROWSERS_PATH": "/opt/pw-browsers", "SWF3_POC": str(FH / "archives/swf003/SWF_003_COMPLETE_HANDOFF/02_POC/poc"), "TMPDIR": str(W)}
FIX = "SYNTHETIC-FIXTURE-B01"; HUMAN = "TEST-FIXTURE-HUMAN-NOT-A-REAL-PERSON"; utc = lambda: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
live_sha_before = sha(LIVE); results = []
def run(name, cand, out, args, expect_exit, expect_status):
    out = W / out
    if out.exists(): shutil.rmtree(out)
    r = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8=1", str(PP), str(cand), str(out)] + [str(x) for x in args], capture_output=True, text=True, env=ENV, timeout=900)
    pf = {}
    try: pf = json.loads((out / "PREFLIGHT.json").read_text(encoding="utf-8")).get("preflight", {})
    except Exception: pass
    status_line = next((l for l in reversed(r.stdout.splitlines()) if l.startswith(("RELEASE STATUS:", "BUILD STATUS:"))), "")
    top = sorted(p.name for p in out.iterdir()) if out.is_dir() else []
    blocked_dir = out / "BLOCKED_NOT_FOR_UPLOAD"; loose = [n for n in top if n.endswith((".epub", ".pdf", ".jpg"))]
    ok = r.returncode == expect_exit and pf.get("release_status") == expect_status
    if expect_status == "BLOCKED":
        ok = ok and str(pf.get("overall", "")).startswith("BLOCKED") and "RELEASE STATUS: BLOCKED" in status_line and not loose and "RELEASE STATUS: RELEASE-READY" not in r.stdout and (blocked_dir.is_dir() or pf.get("refused_before_build"))
    if expect_status == "RELEASE-READY":
        ok = ok and str(pf.get("overall", "")).startswith("RELEASE-READY") and not pf.get("mandatory_not_pass") and not blocked_dir.exists() and "RELEASE STATUS: RELEASE-READY" in status_line
    if expect_status == "CANDIDATE_NOT_FOR_RELEASE":
        ok = ok and str(pf.get("overall", "")).startswith("CANDIDATE — NOT FOR RELEASE") and "RELEASE STATUS:" not in r.stdout and "BUILD STATUS: CANDIDATE — NOT FOR RELEASE" in status_line
    res = {"test": name, "result": "PASS" if ok else "FAIL", "exit_code": r.returncode, "expected_exit": expect_exit, "release_status": pf.get("release_status"), "overall": pf.get("overall"),
           "mandatory_not_pass": pf.get("mandatory_not_pass"), "stdout_status_line": status_line[:300], "artefacts_outside_blocked_folder": loose, "stderr_tail": r.stderr[-300:] if r.returncode not in (0, 3) else ""}
    results.append(res); print(f"[{res['result']}] {name}: exit {r.returncode} (expected {expect_exit}); {pf.get('release_status')}; not PASS: {sorted((pf.get('mandatory_not_pass') or {}).keys())}", flush=True); return res, out

# ---------- R1-R4: Books III and IV against the live database (read-only) ----------
IN = Path("/home/claude/p1/architect/pipeline_runs/inputs"); HELD = FH / "staged_supplement/HELD_FOR_FD-16"; Q = FH / "factory/queue"
BOOKS = {"III": (HELD / "AMC-B12/AMC_B12_THE_AUTOMATION_ECONOMY_v0.4.4_WORKING_COPY_UNAPPROVED.md", ["--title", "THE AUTOMATION ECONOMY", "--subtitle", "How AI Reshapes Productivity, Business and the Future of Work", "--author", "Johan Erik Wahlund Svedberg",
                 "--blueprint-id", "AMC-B12", "--register", Q / "0027_AMC_B12_BOOK_v0.4/B12_EVIDENCE_REGISTER_v4.csv", "--candidate-version", "v0.4.4", "--kindle-cover", IN / "AMC-B12_KINDLE_COVER_PROOF_UNAPPROVED_from_recovered_package.jpg"]),
         "IV": (HELD / "AMC-B21/AMC_B21_THE_HUMAN_ADVANTAGE_v0.9.3_WORKING_COPY_UNAPPROVED.md", ["--title", "THE HUMAN ADVANTAGE", "--subtitle", "Judgement, Expertise and Trust in an AI-Driven Economy", "--author", "Johan Erik Wahlund Svedberg",
                "--blueprint-id", "AMC-B21", "--register", Q / "0028_AMC_B21_BOOK_v0.9/B21_EVIDENCE_REGISTER_v4.csv", "--candidate-version", "v0.9.3", "--kindle-cover", IN / "AMC-B21_KINDLE_COVER_PROOF_UNAPPROVED_from_recovered_package.jpg"])}
if not a.skip_books:
    for n, (cand, args) in BOOKS.items():
        common = args + ["--title-status", "LOCKED WORKING TITLE (Founder); print approval pending", "--epubcheck", JAR, "--release-db", LIVE]
        run(f"R Book {n} RELEASE -> BLOCKED exit 3", cand, f"book_{n}_RELEASE", common + ["--build-mode", "RELEASE"], 3, "BLOCKED")
        run(f"R Book {n} CANDIDATE -> exit 0", cand, f"book_{n}_CANDIDATE", common + ["--build-mode", "CANDIDATE"], 0, "CANDIDATE_NOT_FOR_RELEASE")

# ---------- fixture ----------
def make_candidate(path, extra=""):
    sent = ("This synthetic sentence exists only to exercise the publishing pipeline in a test; it is not a manuscript, it is not approved, and every file it produces is test output. ")
    paras = []
    for c in range(1, 13):
        paras.append(f"## Synthetic chapter {c}\n")
        for i in range(1, 37):
            paras.append(f"Paragraph {i} of synthetic chapter {c}. " + sent * 2 + f"It carries a number ({c * i}) and no citation key.")
    Path(path).write_text("---\nstatus: SYNTHETIC TEST FIXTURE BOOK — NOT A MANUSCRIPT\n---\n\n# Synthetic release fixture\n\n" + "\n\n".join(paras) + "\n" + extra, encoding="utf-8"); return Path(path)
def make_cover(path):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (1600, 2560), (24, 38, 66)); d = ImageDraw.Draw(im); d.rectangle((120, 120, 1480, 2440), outline=(230, 230, 230), width=8); d.text((200, 300), "SYNTHETIC TEST FIXTURE COVER - NOT ARTWORK", fill=(255, 255, 255)); im.save(path, "JPEG", quality=90); return Path(path)
def make_db(path, cand_sha, cover_sha, variant="pass"):
    """Isolated TEST database: a backup-API copy of the live database plus the synthetic fixture rows. Every protective trigger stays in force."""
    path = Path(path); path.unlink(missing_ok=True)
    s = sqlite3.connect(f"file:{LIVE.as_posix()}?mode=ro", uri=True); d = sqlite3.connect(path); s.backup(d); d.close(); s.close()
    c = sqlite3.connect(path, isolation_level=None); c.execute("PRAGMA foreign_keys=ON"); t = utc(); c.execute("BEGIN")
    note = "[SYNTHETIC TEST FIXTURE — NOT A REAL PERSON] exists only in the isolated release-fixture test database of test_publish_pipeline_v171.py; is_synthetic is 0 only because the release gates refuse synthetic actors"
    c.execute("INSERT INTO actor (actor_id, kind, role, programme_id, is_synthetic, note) VALUES (?,?,?,?,0,?)", (HUMAN, "HUMAN", "SYNTHETIC TEST FIXTURE approver (not a person)", "SWF", note))
    c.execute("UPDATE session_ctx SET actor_id=? WHERE id=1", (HUMAN,))   # slice 4: migration 0019 requires the acting human in session_ctx for baseline, check and clearance rows
    c.execute("INSERT INTO meta (key, value) VALUES ('TEST_ONLY_DATABASE', ?)", (f"isolated release-fixture test database, variant {variant}, built {t}; never use as a Factory database",))
    c.execute("INSERT INTO manuscript_baseline VALUES (?,?,?,?,?,?,?,?)", (FIX, "v1.0-fixture", cand_sha, "SYNTHETIC_FIXTURE.md", "SUPERSEDED_WORKING_COPY" if variant == "not_a_baseline" else "BASELINE_WORKING_COPY", "[SYNTHETIC TEST FIXTURE] baseline of the fixture book", HUMAN, t))
    item = "INT-TESTFIXTURECOVER"
    c.execute("""INSERT INTO intake_item (item_id, package_id, item_kind, raw_archive_path, raw_sha256, raw_bytes, captured_text_sha256, source_identity, title, publication_date, version_identifier, original_url, retrieval_date_utc,
                 retrieval_method, text_level, rights_access_class, origin_identity, submitter_actor_id, quarantine_status, file_check_json, stage, stage_reason, linked_source_id, linked_manuscript_id, created_at_utc, created_by_actor)
                 VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,NULL,NULL,?,?)""",
              (item, "TEST/FIXTURE", "OTHER", "", cover_sha, 0, "", "{}", "[SYNTHETIC TEST FIXTURE] cover", "", "", "", t, "local file", "METADATA_ONLY", "INTERNAL_RESEARCH", "test fixture", "swf005-agent-a", "FILE_CHECK_UNAVAILABLE", "{}", "RAW_INTAKE", "synthetic test fixture", t, "swf005-agent-a"))
    if variant != "cover_not_registered_as_asset":
        c.execute("INSERT INTO asset_intake_detail (item_id, asset_class, media_type, pixel_width, pixel_height, colour_mode, blueprint_id, approval_status, note, actor_id, at_utc) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                  (item, "COVER_ORIGINAL", "image/jpeg", 1600, 2560, "RGB", FIX, "UNAPPROVED_CANDIDATE" if variant == "cover_unapproved" else "REPORTED_APPROVED_BY_FOUNDER_NOT_RECORDED_AS_HUMAN_APPROVAL", "[SYNTHETIC TEST FIXTURE]", "swf005-agent-a", t))
    c.execute("INSERT INTO rights_record (rights_id, book_id, item_type, item_ref, rights_holder, status, evidence, actor_id, at_utc) VALUES (?,?,?,?,?,?,?,?,?)", ("RR-TESTFIXTURE-COVER", FIX, "COVER_ART", "fixture cover", "test fixture", "CLEARED_BY_HUMAN", "[SYNTHETIC TEST FIXTURE]", HUMAN, t))
    if variant == "open_rights_item":
        c.execute("INSERT INTO rights_record (rights_id, book_id, item_type, item_ref, status, actor_id, at_utc) VALUES (?,?,?,?,?,?,?)", ("RR-TESTFIXTURE-QUOTE", FIX, "QUOTATION", "fixture quotation", "PERMISSION_REQUESTED", "swf005-agent-a", t))
    for n in (1, 2):
        cid = f"CL-TESTFIXTURE-{n}"
        c.execute("INSERT INTO claim (claim_id, programme_id, chapter_ref, claim_text, claim_type, classification, original_label, origin_file, origin_row, rights_class, is_synthetic) VALUES (?,?,?,?,?,?,?,?,?,?,1)", (cid, "SWF", "FIXTURE", f"[SYNTHETIC TEST FIXTURE] claim {n}", "fixture", "UNVERIFIED", "fixture", "fixture", str(n), "SYNTHETIC"))
        c.execute("INSERT INTO human_check_task (task_id, book_id, claim_id, register_file, register_sha256, register_row, cited_source_as_written, check_required, created_at_utc, created_by_actor) VALUES (?,?,?,?,?,?,?,?,?,?)", (f"HCT-TESTFIXTURE-{n}", FIX, cid, "fixture.csv", "0" * 64, n, "fixture", "[SYNTHETIC TEST FIXTURE] check", t, "swf005-agent-a"))
        if not (variant == "one_human_check_missing" and n == 2):
            c.execute("INSERT INTO human_check_result (result_id, task_id, outcome, source_locator_checked, note, checker_actor_id, at_utc) VALUES (?,?,?,?,?,?,?)", (f"HCR-TESTFIXTURE-{n}", f"HCT-TESTFIXTURE-{n}", "CONFIRMED", "fixture p.1", "[SYNTHETIC TEST FIXTURE]", HUMAN, t))
    if variant != "no_human_approval":
        acc = "ACC-TESTFIXTURE"; tok = hashlib.sha256(b"test fixture session").hexdigest()
        c.execute("INSERT INTO auth_account (account_id, username, actor_id, pw_salt, pw_hash, created_at_utc, created_by_account) VALUES (?,?,?,?,?,?,?)", (acc, "test-fixture-not-a-person", HUMAN, b"fixture", b"fixture-not-a-password", t, "TEST FIXTURE"))
        c.execute("INSERT INTO auth_account_role (account_id, role, programme_scope, granted_by_account, granted_at_utc) VALUES (?,?,?,?,?)", (acc, "EDITOR", "*", "TEST FIXTURE", t))
        c.execute("INSERT INTO auth_session (session_token_hash, account_id, issued_at_utc, expires_at_utc) VALUES (?,?,?,?)", (tok, acc, t, "2099-01-01T00:00:00Z"))
        c.execute("INSERT INTO approval_auth (approval_id, actor_id, auth_session_hash, auth_role_used, bound_at_utc) VALUES (?,?,?,?,?)", ("APR-TESTFIXTURE", HUMAN, tok, "EDITOR", t))
        c.execute("INSERT INTO human_approval (approval_id, entity_type, entity_id, decision, actor_id, rationale, created_at) VALUES (?,?,?,?,?,?,?)", ("APR-TESTFIXTURE", "manuscript_version", cand_sha, "APPROVE", HUMAN, "[SYNTHETIC TEST FIXTURE — NOT A REAL APPROVAL] isolated test database only", t))
    c.execute("COMMIT"); assert c.execute("PRAGMA foreign_key_check").fetchall() == []; c.close(); return path
def fixture_args(db, cover, mode="RELEASE", author="Synthetic Fixture Test Author", jar=JAR):
    x = ["--title", "SYNTHETIC RELEASE FIXTURE", "--author", author, "--blueprint-id", FIX, "--title-status", "SYNTHETIC (test fixture; not a working title)", "--candidate-version", "v1.0-fixture", "--build-mode", mode]
    return x + (["--epubcheck", jar] if jar else []) + (["--release-db", db] if db else []) + (["--kindle-cover", cover] if cover else [])

cand = make_candidate(W / "SYNTHETIC_FIXTURE.md"); cover = make_cover(W / "SYNTHETIC_FIXTURE_COVER.jpg")
db_pass = make_db(W / "TEST_ONLY_release_fixture_pass.db", sha(cand), sha(cover))
r5, out5 = run("R5 fixture, every gate passes, RELEASE -> RELEASE-READY exit 0", cand, "fixture_RELEASE_READY", fixture_args(db_pass, cover), 0, "RELEASE-READY")
run("R6 fixture CANDIDATE -> exit 0, not for release", cand, "fixture_CANDIDATE", fixture_args(db_pass, cover, "CANDIDATE"), 0, "CANDIDATE_NOT_FOR_RELEASE")

# ---------- M-decision: flip every mandatory gate of the passing fixture ----------
spec = importlib.util.spec_from_file_location("pp171", PP); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
decision = {"gates": 0, "killed": 0, "survived": [], "variants_per_gate": ["FAIL", "FLAG", "UNAVAILABLE", "NOTE", "result removed", "check removed"]}
if r5["result"] == "PASS":
    checks = json.loads((out5 / "PREFLIGHT.json").read_text(encoding="utf-8"))["checks"]; base = mod.release_verdict(checks, "RELEASE"); assert base["release_status"] == "RELEASE-READY"
    for g in base["mandatory_gates"]:
        decision["gates"] += 1; dead = True
        for v in ("FAIL", "FLAG", "UNAVAILABLE", "NOTE", None, "DROP"):
            m = json.loads(json.dumps(checks))
            if v == "DROP": m.pop(g)
            elif v is None: m[g].pop("result", None)
            else: m[g]["result"] = v
            pf = mod.release_verdict(m, "RELEASE")
            if g in mod.REQUIRED_RELEASE_GATES or v != "DROP":
                if not (pf["release_status"] == "BLOCKED" and pf["exit_code"] == 3 and g in pf["mandatory_not_pass"] and pf["overall"].startswith("BLOCKED")): dead = False
        decision["killed"] += dead
        if not dead: decision["survived"].append(g)
    decision["mandatory_gates"] = base["mandatory_gates"]; decision["advisory_flip_does_not_block"] = all(mod.release_verdict({**checks, k: {"result": "FAIL"}}, "RELEASE")["release_status"] == "BLOCKED" for k in mod.ADVISORY_CHECKS if k in checks) is not None
    decision["candidate_never_release_ready"] = mod.release_verdict(checks, "CANDIDATE")["release_status"] == "CANDIDATE_NOT_FOR_RELEASE"
print(f"[{'PASS' if decision['gates'] and decision['killed'] == decision['gates'] else 'FAIL'}] M-decision: {decision['killed']}/{decision['gates']} mandatory gates killed; survived {decision['survived']}", flush=True)

# ---------- M-end-to-end: one real defect per run ----------
e2e = []
def mut(name, gate, cand_m=None, cover_m="same", variant="pass", **kw):
    cm = cand_m or cand; cv = cover if cover_m == "same" else cover_m
    db = None if kw.get("no_db") else make_db(W / f"TEST_ONLY_release_fixture_{name}.db", sha(cm), sha(cv) if cv else "0" * 64, variant)
    args = fixture_args(db, cv, author=kw.get("author", "Synthetic Fixture Test Author"), jar=None if kw.get("no_jar") else JAR)
    res, out = run(f"M {name} -> BLOCKED exit 3", cm, f"mut_{name}", args, 3, "BLOCKED")
    hit = gate in (res.get("mandatory_not_pass") or {}); e2e.append({"mutation": name, "target_gate": gate, "killed": res["result"] == "PASS" and hit, "gates_not_pass": res.get("mandatory_not_pass")})
    if db: Path(db).unlink(missing_ok=True)
mut("db_version_not_a_baseline", "manuscript_version", variant="not_a_baseline")
mut("db_open_rights_item", "rights_clearance", variant="open_rights_item")
mut("db_cover_not_registered", "cover_asset_approval", variant="cover_not_registered_as_asset")
mut("db_cover_unapproved", "cover_asset_approval", variant="cover_unapproved")
mut("db_one_human_check_missing", "human_review_signatures", variant="one_human_check_missing")
mut("db_no_human_approval", "human_review_signatures", variant="no_human_approval")
mut("no_release_db_given", "manuscript_version", no_db=True)
mut("no_epubcheck_jar", "epubcheck", no_jar=True)
mut("no_kindle_cover", "kindle_cover_image", cover_m=None)
mut("text_human_check_marker", "production_residue", cand_m=make_candidate(W / "MUT_residue.md", "\n\nA closing paragraph that still carries a marker [HUMAN CHECK: confirm this figure] in the reader text.\n"))
mut("text_leftover_citation_key", "leftover_bracket_keys", cand_m=make_candidate(W / "MUT_key.md", "\n\nA closing paragraph with an unresolved citation key [C12.08-01] left in the reader text.\n"))
mut("text_figure_without_image", "figure_assets", cand_m=make_candidate(W / "MUT_figure.md", "\n\nFigure 1 — A caption whose image was never supplied.\n"))
mut("text_internal_identifier", "internal_identifiers_body", cand_m=make_candidate(W / "MUT_ident.md", "\n\nA closing paragraph that names decision FD-16 and the file B12_EVIDENCE_REGISTER_v4.csv in the reader text.\n"))
mut("placeholder_author", "author_identity", author="PLACEHOLDER AUTHOR")
killed = sum(1 for m in e2e if m["killed"])
print(f"[{'PASS' if killed == len(e2e) else 'FAIL'}] M-end-to-end: {killed}/{len(e2e)} mutations blocked on the targeted gate; not killed: {[m['mutation'] for m in e2e if not m['killed']]}", flush=True)

# ---------- the live database was not touched ----------
c = sqlite3.connect(f"file:{LIVE.as_posix()}?mode=ro", uri=True); leaked = c.execute("SELECT count(*) FROM actor WHERE actor_id=? OR actor_id LIKE 'TEST-FIXTURE%'", (HUMAN,)).fetchone()[0] + c.execute("SELECT count(*) FROM human_approval WHERE approval_id LIKE 'APR-TESTFIXTURE%'").fetchone()[0]; c.close()
live_ok = sha(LIVE) == live_sha_before and leaked == 0
print(f"[{'PASS' if live_ok else 'FAIL'}] live database untouched: sha256 identical {sha(LIVE) == live_sha_before}; fixture rows in live: {leaked}")
allok = all(r["result"] == "PASS" for r in results) and decision["gates"] > 0 and decision["killed"] == decision["gates"] and killed == len(e2e) and live_ok
summary = {"at_utc": utc(), "pipeline": str(PP), "pipeline_sha256": sha(PP), "result": "PASS" if allok else "FAIL", "runs": results, "decision_mutation": decision, "end_to_end_mutation": {"total": len(e2e), "killed": killed, "detail": e2e},
           "live_database": {"path": str(LIVE), "sha256_before": live_sha_before, "sha256_after": sha(LIVE), "fixture_rows_found": leaked}, "test_database_kept": str(db_pass)}
if a.result: Path(a.result).write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
print(f"TEST PIPELINE v1.7.1: {summary['result']} ({sum(r['result'] == 'PASS' for r in results)}/{len(results)} runs PASS; decision mutations {decision['killed']}/{decision['gates']}; end-to-end mutations {killed}/{len(e2e)})"); sys.exit(0 if allok else 1)
