#!/usr/bin/env python3
"""Minimum viable publishing infrastructure (SWF-004 Phase 4) — builds a PRODUCTION PACKAGE from ONE Factory candidate file; never uploads.
    python3 -I publish_pipeline.py <candidate.md> <out_dir> --title T --author A [--paper white|cream] [--epubcheck JAR] [--manifest MANIFEST.json]
                                   [--title-status "LOCKED WORKING TITLE ..."] [--db swf_poc_v7.db] [--categories ...] [--keywords ...]
  Every file name carries UNAPPROVED_CANDIDATE; author and ISBN are PLACEHOLDER; categories/keywords are PROPOSED; a package is never an upload.
Steps (every output is tied to the candidate's sha256; every figure is measured on the produced file):
  1 candidate hash + working-title guard (refuses a path under 01_PUBLISHED_BOOKS_I_II_READ_ONLY or a title of a frozen/published volume)
  2 EPUB via pandoc (EPUB3, navigation document) + EPUBCheck 5.1.0 when the jar is given (else UNAVAILABLE)
  3 interior PDF 6x9 via Chromium (Playwright) print: single pages, MIRRORED margins per KDP page-count band (measured page count -> band ->
    rebuild once if the band changes), fonts embedded by Chromium, no bleed
  4 cover PDF (paperback full wrap) sized from the MEASURED page count: spine = pages x factor(paper); width = 0.125 + 6 + spine + 6 + 0.125;
    height = 9.25; text kept inside safe areas; a 2" x 1.2" barcode box is left white at the lower right of the back cover
  5 metadata package (JSON) + preflight report (PASS / FAIL / UNAVAILABLE per check) + SHA-256 manifest of the archive
KDP figures from W4/work/KDP_SPECIFICATIONS_VERIFIED_2026-11-05.md (coordinator, verified on kdp.amazon.com 2026-11-05). Hardcover spine factor
and the EPUB version KDP expects are NOT STATED there -> hardcover cover is NOT produced (UNAVAILABLE); EPUB is produced as EPUB3 and marked
'KDP EPUB version requirement: NOT STATED'. Kindle Previewer: UNAVAILABLE (manual step).
v1.2 (instance #8, ADDENDUM E a) — three minimal changes, otherwise identical to v1.1:
  * check `cover_page_size_rounding` = NOTE (never FAIL/PASS) whenever the MEASURED cover page size differs from the formula: Chromium's print path
    quantises the paper size (measured 900.00 pt for a 899.51 pt request on Book 12; 900.96 pt = 3754/300 in for a 901.45 pt request on Book 21;
    both within 0.5 pt); KDP states no tolerance on the pages read -> the placeholder cover is a geometry proof and the final cover art must be
    produced at the exact formula size. Preflight gains a `notes` list.
  * the db identity lookup orders INGESTED editorial_handoff rows first (a register-only supplement may share the candidate sha) and reports all rows.
  * the KDP checklist reads its figures (OPEN editorial review items for this book and in total, non-synthetic human approvals, human-reviewed
    sources) from the db at render time instead of the v1.1 hard-coded "14 OPEN … 0 approved" text (defect D15); without --db they are NOT MEASURED.
  * D16 (found on the Book 21 run): a Chromium Type3 fallback font (glyph procedures in /CharProcs, used for U+2713 missing from DejaVu Serif) was
    reported as font '?' NOT embedded -> false FAIL. Type3 fonts with /CharProcs are embedded by construction; they are now listed and the fallback
    characters/pages are reported as check `glyph_fallback_fonts` = NOTE.
v1.3 (instance #11, Founder ruling 2026-11-05 17:04Z on AMC publication numbering) — minimal changes, otherwise identical to v1.2:
  * metadata JSON carries canonical_blueprint_id (--blueprint-id, default = Factory manifest book_id), publication_sequence_number = UNASSIGNED
    and series_volume_number = PLACEHOLDER (set at Founder release); no series position is printed or set anywhere.
  * the interior provenance (copyright) block says "Blueprint ID <id>" and "Publication sequence: UNASSIGNED" — never "Book N".
  * check `series_position_guard` (measured on the produced files): FAIL if the title, the cover HTML/title page or the EPUB OPF carries a series
    position ("Book N" / "Volume N" in title or cover; belongs-to-collection / group-position / calibre:series_index in the OPF).
    It also scans the candidate's own header block (first 60 lines) for "Book N of …" (found on the v0.8 regression run: "Book 21 of AI MONEY CODE").
  * check `reader_facing_book_n_mentions` = NOTE: counts "Book <number>" strings in the candidate text (blueprint identity per the ruling; the
    Factory/Founder decide any wording — the pipeline never renumbers).
v1.4 (instance #11, coordinator 2026-11-05 after the measured print blocker: 176/292 inline keys printed) — READER EDITION at render time, the Factory
  text is never modified: HTML comments and NEW/REVISED/INTEGRATED markers stripped; top-level sections headed 'remove before typesetting' / 'not for
  print' dropped; every citation bracket ([C12.08-01], [SUB-…], [L09-…], [P16-S01], with § locators) becomes a per-chapter numbered endnote (superscript,
  back-linked Notes list at the chapter end; endnotes in print) whose text is the evidence register's cited_source_as_written (+ locator); keys whose
  register level is NOT_APPLICABLE_* get no note and are listed; an unresolved key is left visible (never an invented note). New check
  reader_text_clean (FAIL if any key/marker/comment survives in the EPUB or PDF text). The v1.3 render is kept as separate *_TRACEABILITY files
  (EPUBCheck'd too). Register: --register or the highest *_EVIDENCE_REGISTER_v<N>.csv beside the manifest. Cover geometry follows the READER interior.
v1.5 (SWF-005 batch 2, Agent A; v1.4 file kept unchanged) — IDENTITY METADATA fix (packages said 'PLACEHOLDER AUTHOR'):
  * --identity IDENTITY.json (locked identity table: blueprint_id -> title, subtitle, author, sources) fills/verifies title, subtitle and author;
    --subtitle may be given directly. The author is printed on the title page, cover and EPUB metadata; the subtitle on the title page, cover,
    EPUB (pandoc metadata subtitle) and metadata JSON. Metadata author/subtitle status = the identity table's status (e.g. LOCKED, Founder
    confirmation time); the ISBN and imprint line stay PLACEHOLDER/OPEN (not decided).
  * HARD GUARD: an author or subtitle containing "PLACEHOLDER" is refused before anything is built (check author_identity = FAIL).
  * NEW CHECK no_placeholder_author (measured on every produced file: JSON/MD/TXT text, every EPUB member, PDF text via pdftotext):
    FAIL on any "PLACEHOLDER AUTHOR" string (case-insensitive).
  * --kindle-cover JPG: an (unapproved) Kindle cover candidate image is copied into the package and measured (check kindle_cover_image:
    JPEG, RGB, 1600x2560 -> PASS; otherwise FAIL). Nothing is uploaded; publication_sequence stays UNASSIGNED.
v1.6 (SWF-005 batch 3, Agent A; v1.5 file kept unchanged) — RENDERED-OUTPUT GATES + build mode + Windows UTF-8 port:
  * --build-mode CANDIDATE (default) | RELEASE. RELEASE is a stricter GATE MODE only: it never approves, uploads or removes the UNAPPROVED
    labels (no human approval exists); it turns release blockers into FAIL.
  * NEW FAIL GATE reader_numbering (both modes): Agent B's check_reader_numbering rules N1-N4 (out/B4/scripts, sha 64914418…; vendored
    here verbatim so an installed Factory needs no B4 path) on layer S (candidate, renderer reader scope), layer R (reader markdown) and the
    RENDERED files: layer E (EPUB text, spine order) and layer P (interior PDF text). N4 exempts front matter (before 'Chapter 1') as B does.
    It also FAILs if the renderer leaves a citation key or an unresolved key (B's 'renderer_strips_keys').
  * NEW FAIL GATE series_numbering (both modes): Agent B's batch-3 check_series_numbering rules (out/B3/scripts, sha 2cf0af1c…) R1 'Book N',
    R2 'Books N', R3 first italic mention of an unpublished series title needs 'planned title' — on the candidate in B's scope, and R1/R2 on
    the rendered EPUB and PDF text.
  * NEW GATE production_residue: '[production:' notes, HC-<n>-<n> ids, '[UNVERIFIED', '[HUMAN CHECK' markers and the manuscript's own
    working-copy header ('WORKING COPY v…', 'sha256 <hex>') in the reader markdown / EPUB / PDF text. RELEASE -> FAIL; CANDIDATE -> FLAG
    (loud: listed in preflight.release_blockers, on top of PREFLIGHT_REPORT.md and in the KDP checklist).
  * NEW GATE disclaimer_drafting_notes: in the front-matter legal notices ('Important information about this book', 'Note on the use of
    artificial intelligence') any internal blueprint ID (AMC-B<n>), file name (*.md/.csv/.json/...) or internal decision ID (FD-…) printed
    in the rendered output. RELEASE -> FAIL; CANDIDATE -> FLAG.
  * human_check_markers_visible now also counts '[HUMAN CHECK …]' markers (v1.5 counted only '[UNVERIFIED …]': B21's 2 markers were missed).
  * Frozen-path guard runs FIRST, before the candidate is read or hashed and before the author guard (v1.5 order made an author refusal mask the
    frozen refusal: the installer's frozen-guard test calls build(..., 'PLACEHOLDER')).
  * Porter P-03 (Windows cp1252) ported: every subprocess text pipe is decoded UTF-8 (errors=replace); every PREFLIGHT write is UTF-8.
  A result 'FLAG' is neither PASS nor FAIL; it never hides: overall = 'PARTIAL — CANDIDATE WITH <n> RELEASE BLOCKER(S) FLAGGED'.
v1.7 (SWF-005 batch 3, Agent A, Phase E; v1.6 kept unchanged) — RELEASE GATES FAIL CLOSED + R-series keys:
  * KEY_RE also matches the B21 register's R-series keys R1..R99 (Agent B batch 5: 13 x [R1]-[R6] in B21 Ch. 11 survived the v1.6 render). They
    now resolve to endnotes through the register (or are dropped when the row is NOT_APPLICABLE_*), exactly like the other keys.
  * NEW FAIL GATE leftover_bracket_keys (every mode): any '[<LETTERS><digits>…]' key-like bracket that survives in the rendered EPUB / PDF text or
    the reader markdown.
  * NEW GATE figure_assets: a 'Figure N —' caption without an image beside it (RELEASE FAIL / CANDIDATE FLAG).
  * NEW GATE internal_identifiers_body: decision IDs (FD-…), programme IDs (SWF-nnn) and internal file names (*.md/.csv/.json/.py) in the
    rendered body (RELEASE FAIL / CANDIDATE FLAG); front matter is covered by disclaimer_drafting_notes, which now also flags any bracketed
    placeholder in the legal notices ('[Add …]', '[owner — …]', '[URL]').
  * NEW DB RELEASE GATES (--release-db DB, read-only): manuscript_version (candidate sha = a BASELINE_WORKING_COPY row of manuscript_baseline),
    rights_clearance (0009 rights_record: a human-cleared COVER_ART and every rights row of the book cleared), cover_asset_approval (the Kindle
    cover is a registered asset whose approval status is not an unapproved/proof state AND its COVER_ART rights are cleared by a human),
    human_review_signatures (every human_check_task of the book CONFIRMED by a non-synthetic HUMAN in human_check_result AND a non-synthetic
    human_approval APPROVE for the manuscript version / release). RELEASE: FAIL — and FAIL CLOSED when --release-db is absent or a table is
    missing. CANDIDATE: FLAG with --release-db; NOTE ('NOT MEASURED') without it.
v1.8 (SWF-005 RC3.3, Agent A; v1.7 kept unchanged) — GENERALISED PRODUCTION-ARTIFACT GATE (independent review finding: the title page printed
  'AI MONEY CODE™ · Blueprint ID AMC-B21 · Publication sequence number: UNASSIGNED' and no gate failed it):
  * NEW GATE production_artifacts, measured on the FINAL RENDERED FILES ONLY: every EPUB content document INCLUDING the title page and the
    navigation document, the OPF metadata, the interior PDF text and the paperback cover PDF text. Categories: blueprint_id, internal manuscript /
    intake / task IDs, draft and editorial labels, internal paths and file names, review markers, production instructions, placeholder text,
    internal source / claim / decision / sequence identifiers. NO front-matter exemption. A documented allowlist (PRODUCTION_ARTIFACT_ALLOWLIST)
    masks only legitimate reader-facing forms (URLs and DOIs in references). RELEASE -> FAIL; CANDIDATE -> FLAG.
  * RELEASE mode no longer prints the pipeline's OWN internal lines in the reader interior (title-page status banner; 'Blueprint ID … /
    Publication sequence' copyright block), so a RELEASE failure points at the manuscript or cover, not at the pipeline. CANDIDATE output is
    unchanged. The placeholder paperback cover remains a geometry proof and is reported by the gate (placeholder text) in RELEASE.
v1.8.2 (10 Dec 2026; v1.8.1 kept byte-identical, sha256 1b47b7b6..., because spiderweb_package.py pins it) — THE THREE PRINT-GEOMETRY GATES CAN FAIL.
  The v1.8.1 control arm (CA_RUN_002) found trim_size, single_pages_no_bleed and cover_geometry DEAD_CONTROL ('designated 0/ANY red=0'): no input
  could turn them red, because they had nothing independent to disagree with (v1.8.1 line 1117: the literal 432 x 648 pt against the first 3
  pages of a PDF this engine rendered from the same 6in 9in; line 1147: the literal PASS; line 1155: the cover compared with the width/height it
  had just been rendered at). Ported from spiderweb_package.py v1.1 (interior_trim lines 311-318, the no-bleed minimum of interior_margins lines
  103/340-372, cover_geometry lines 452-467), now three functions measured on the produced files:
  * gate_trim_size: EVERY page's MediaBox AND TrimBox against the DECLARED trim (0.5 pt).
  * gate_single_pages_no_bleed: no spread / landscape / rotated page, no page carrying a bleed area, no placed image within 0.25 in of an edge,
    and a book that declares bleed is refused (this engine renders no-bleed interiors only).
  * gate_cover_geometry: one page, KDP full-wrap formula within 0.01 in, from the DECLARED trim and paper, the store table's bleed and spine factor,
    and the interior page count RE-MEASURED from the interior PDF file.
  EXPECTED comes from the book's declaration (--book-profile: trim_in / paper / bleed, the same profile file spiderweb_package reads; else --trim /
  --paper; else the store default 6 x 9), recorded with its provenance in PREFLIGHT.print_declaration, and from STORE_PRINT_SPEC, a KDP table held
  apart from the renderer's own constants (SPINE_FACTOR, BLEED, the @page CSS). The renderer is unchanged: it still produces 6 x 9 only, so a book
  declared at another trim FAILs instead of passing by fiat. PREFLIGHT also records the engine's own sha256 (as spiderweb_package v1.1 does)."""
import argparse, hashlib, html, json, os, re, shutil, sqlite3, subprocess, sys, time, zipfile
from pathlib import Path

SPINE_FACTOR = {"white": 0.002252, "cream": 0.0025, "premium_colour": 0.002347, "standard_colour": 0.002252}   # inches per page (KDP paperback)
MARGIN_BANDS = [(24, 150, 0.375), (151, 300, 0.5), (301, 500, 0.625), (501, 700, 0.75), (701, 828, 0.875)]        # pages -> inside (gutter) margin
OUTSIDE_MIN = 0.25; TOP_BOTTOM = 0.75; BLEED = 0.125
FROZEN_MARK = "01_PUBLISHED_BOOKS_I_II_READ_ONLY"
FROZEN_TITLES = ("navigate the unknown", "follow the money")   # AMC Books I and II: never a working title here
PLACEHOLDER_AUTHOR_RE = re.compile(r"PLACEHOLDER\s+AUTHOR", re.I)
PIPELINE_VERSION = "SWF-005 publish_pipeline v1.8.2"
BUILD_MODES = ("CANDIDATE", "RELEASE")
# ---- v1.8.1 (fail-closed repair, 10 Dec 2026; v1.8 kept byte-identical in 00_PRESERVED_BASELINE). v1.8 plus ONLY the release-status changes
#  below; no gate logic is changed. v1.8 forked from v1.7 and never inherited v1.7.1's release status: its __main__ never called sys.exit, so a
#  build that FAILED its own gates exited 0 in both build modes. Restored from v1.7.1 verbatim: EXIT_BLOCKED, BLOCKED_DIR, ADVISORY_CHECKS,
#  MANUAL_CHECKS, REQUIRED_RELEASE_GATES (+ v1.8's own production_artifacts and active_content), release_verdict(), quarantine_blocked(), the
#  re-derivation before return, the printed status line and sys.exit(pf["exit_code"]). One extension beyond v1.7.1: a CANDIDATE build with >= 1
#  FAILed check gets release_status FAILED, exit 1 (EXIT_FAILED) and quarantined outputs (v1.7.1 exited 0 there); refusals before the build are
#  decided and quarantined the same way. Exit codes: 0 = CANDIDATE with no FAILed check, or RELEASE-READY; 1 = CANDIDATE FAILED; 3 = RELEASE BLOCKED.
EXIT_BLOCKED = 3
EXIT_FAILED = 1   # v1.8.1: a CANDIDATE build with >= 1 FAILed check
BLOCKED_DIR = "BLOCKED_NOT_FOR_UPLOAD"
ADVISORY_CHECKS = ("human_check_markers_visible", "reader_notes_quality", "reader_facing_book_n_mentions", "cover_page_size_rounding")   # NOTE-type measurements; never gates
MANUAL_CHECKS = ("kindle_previewer", "cover_dpi_cmyk")   # cannot run in the Factory; always reported UNAVAILABLE; a person does them outside
REQUIRED_RELEASE_GATES = ("author_identity", "working_title_guard", "epub3_nav_document", "epubcheck", "page_count_band", "trim_size", "fonts_embedded", "reader_text_clean",
                          "reader_numbering", "series_numbering", "production_residue", "disclaimer_drafting_notes", "leftover_bracket_keys", "figure_assets", "internal_identifiers_body",
                          "epubcheck_traceability", "single_pages_no_bleed", "hardcover_page_range_75_550", "spine_text_allowed_ge_79", "cover_geometry", "series_position_guard",
                          "kindle_cover_image", "manuscript_version", "rights_clearance", "cover_asset_approval", "human_review_signatures", "no_placeholder_author",
                          "production_artifacts", "active_content")   # v1.8.1: v1.8's own two gates are mandatory too
# ---- v1.8.2: the KDP print rules the three geometry gates measure against. Held APART from the renderer's own constants (SPINE_FACTOR, BLEED and
#  the @page CSS of interior_html / cover_html), so a renderer that drifts has something to be wrong against. Figures as carried by
#  spiderweb_package.py v1.1 (COVER_TOLERANCE_IN, MIN_OUTSIDE_IN, interior_trim's 0.5 pt) and by this engine's KDP snapshot (docstring: W4/work/
#  KDP_SPECIFICATIONS_VERIFIED_2026-11-05.md). Re-verify on the upload date.
STORE_PRINT_SPEC = {
    "bleed_in": 0.125,                                                                              # full-wrap cover bleed on every outer edge
    "spine_in_per_page": {"white": 0.002252, "cream": 0.0025, "premium_colour": 0.002347, "standard_colour": 0.002252},
    "trim_tolerance_pt": 0.5,                                                                       # spiderweb_package interior_trim
    "cover_tolerance_in": 0.01,                                                                     # spiderweb_package COVER_TOLERANCE_IN
    "no_bleed_min_in": 0.25,                                                                        # spiderweb_package MIN_OUTSIDE_IN (no-bleed minimum)
    "default_trim_in": (6.0, 9.0),                                                                  # used ONLY when the book declares no trim (recorded)
}
RENDER_TRIM_IN = (6.0, 9.0)   # what the renderer is told (interior_html @page, render_pdf defaults, cover panels); never used as EXPECTED
try:   # v1.8.2: every PREFLIGHT records the sha256 of the engine file that produced it (ported from spiderweb_package v1.1 'engine_sha256')
    ENGINE_FILE = str(Path(__file__).resolve()); ENGINE_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
except Exception as _e:
    ENGINE_FILE, ENGINE_SHA256 = "UNKNOWN", f"UNKNOWN ({type(_e).__name__})"


def release_verdict(checks, build_mode):
    """v1.7.1: the single decision point. Returns the preflight dict. A mandatory gate is every check that is not ADVISORY and not MANUAL, plus every name in
    REQUIRED_RELEASE_GATES (a required gate that is absent counts as NOT RUN). In RELEASE mode a mandatory gate that is not exactly PASS blocks the release."""
    res = {k: (v or {}).get("result") for k, v in checks.items()}
    fails = [k for k, r in res.items() if r == "FAIL"]; unav = [k for k, r in res.items() if r == "UNAVAILABLE"]; notes = [k for k, r in res.items() if r == "NOTE"]; flags = [k for k, r in res.items() if r == "FLAG"]
    mandatory = [k for k in res if k not in ADVISORY_CHECKS and k not in MANUAL_CHECKS] + [k for k in REQUIRED_RELEASE_GATES if k not in res]
    not_pass = {k: (res.get(k) or "NOT RUN") for k in mandatory if res.get(k) != "PASS"}
    manual = [k for k in MANUAL_CHECKS if res.get(k) != "PASS"]
    old = "FAIL" if fails else (f"PARTIAL — CANDIDATE WITH {len(flags)} RELEASE BLOCKER(S) FLAGGED" if flags else "PARTIAL")
    if build_mode == "RELEASE":
        status = "BLOCKED" if not_pass else "RELEASE-READY"
        overall = (f"BLOCKED — {len(not_pass)} MANDATORY GATE(S) NOT PASS: {', '.join(sorted(not_pass))} — NOT FOR UPLOAD" if not_pass
                   else f"RELEASE-READY — all {len(mandatory)} mandatory gates PASS; not an approval and not an upload; manual checks outside the Factory still UNAVAILABLE: {', '.join(manual) or 'none'}")
        fails = sorted(set(fails) | {k for k, r in not_pass.items() if r in ("FAIL", "FLAG")})
    else:
        status = "FAILED" if fails else "CANDIDATE_NOT_FOR_RELEASE"; overall = ("FAILED — " if fails else "") + "CANDIDATE — NOT FOR RELEASE: " + old   # v1.8.1: a FAILed check is never exit 0
    return {"overall": overall, "release_status": status, "exit_code": EXIT_BLOCKED if status == "BLOCKED" else (EXIT_FAILED if status == "FAILED" else 0), "build_mode": build_mode,
            "pass": sum(1 for r in res.values() if r == "PASS"), "fail": fails, "unavailable": unav, "notes": notes, "release_blockers": flags,
            "mandatory_gates": sorted(mandatory), "mandatory_not_pass": dict(sorted(not_pass.items())) if build_mode == "RELEASE" else {}, "manual_checks_unavailable": manual,
            "outputs_folder": BLOCKED_DIR if status in ("BLOCKED", "FAILED") else ".",
            "rule": "v1.7.1: in RELEASE mode every mandatory gate must be PASS or the release is BLOCKED (exit 3, outputs under BLOCKED_NOT_FOR_UPLOAD); RELEASE-READY is not an approval or an upload; "
                    "UNAVAILABLE is never PASS; a NOTE never changes the result; a FLAG is a RELEASE BLOCKER allowed only in a CANDIDATE build; a CANDIDATE is never a release; v1.8.1: a CANDIDATE build with a FAILed check is FAILED (exit 1, outputs under BLOCKED_NOT_FOR_UPLOAD)"}


def quarantine_blocked(out, rep):
    """v1.7.1: move every file of a BLOCKED release into <out>/BLOCKED_NOT_FOR_UPLOAD/, fix the recorded paths, rebuild the manifest there, keep PREFLIGHT.json at the top too."""
    shown = out / BLOCKED_DIR   # v1.8.1: the path recorded in PREFLIGHT
    if os.name == "nt" and not os.path.abspath(out).startswith("\\"):   # v1.8.1: Windows MAX_PATH (260); quarantined names are 23 characters longer
        out = Path("\\\\?\\" + os.path.abspath(out))
    q = out / BLOCKED_DIR; q.mkdir(exist_ok=True)
    head = [l for l in (out / "SHA256_MANIFEST.txt").read_text(encoding="utf-8").splitlines() if l.startswith("#")] if (out / "SHA256_MANIFEST.txt").is_file() else []
    for p in sorted(out.iterdir()):
        if p.is_file():
            (q / p.name).unlink(missing_ok=True); shutil.move(str(p), str(q / p.name))
    for v in rep.get("outputs", {}).values():
        if isinstance(v, dict) and v.get("path"):
            v["path"] = str(shown / Path(v["path"]).name)   # v1.8.1: was q (q is a \\?\ path on Windows)
    (q / "PREFLIGHT.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    notice = f"RELEASE BLOCKED — NOT FOR UPLOAD. {rep['preflight']['overall']}\nEvery file in {BLOCKED_DIR}/ is evidence of a blocked release build. None of it is a release.\n"
    (q / "BLOCKED_NOT_FOR_UPLOAD.txt").write_text(notice, encoding="utf-8")
    lines = [f"{sha(p)}  {p.name}" for p in sorted(q.iterdir()) if p.is_file() and p.name != "SHA256_MANIFEST.txt"]
    (q / "SHA256_MANIFEST.txt").write_text("\n".join(["# RELEASE BLOCKED — NOT FOR UPLOAD"] + head + lines) + "\n", encoding="utf-8")
    shutil.copyfile(q / "PREFLIGHT.json", out / "PREFLIGHT.json"); (out / "BLOCKED_NOT_FOR_UPLOAD.txt").write_text(notice, encoding="utf-8")


def _refused(out, rep, build_mode):
    """v1.8.1: a refusal before the build goes through the same single decision point and quarantine as a full build."""
    rep.setdefault("engine_file", ENGINE_FILE); rep.setdefault("engine_sha256", ENGINE_SHA256)   # v1.8.2
    rep["preflight"] = release_verdict(rep["checks"], build_mode); rep["preflight"]["refused_before_build"] = True
    (out / "PREFLIGHT.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    if rep["preflight"]["exit_code"] != 0:
        quarantine_blocked(out, rep)
    return rep




def placeholder_author_scan(out_dir, extra_texts=()):
    """v1.5: every produced file is scanned for 'PLACEHOLDER AUTHOR' (text files, EPUB members, PDF text). Returns a check dict."""
    hits = []
    for p in sorted(Path(out_dir).iterdir()):
        if not p.is_file():
            continue
        try:
            if p.suffix.lower() in (".json", ".md", ".txt", ".csv", ".html", ".xhtml"):
                if PLACEHOLDER_AUTHOR_RE.search(p.read_text(encoding="utf-8", errors="replace")):
                    hits.append(p.name)
            elif p.suffix.lower() == ".epub":
                with zipfile.ZipFile(p) as z:
                    for n in z.namelist():
                        if PLACEHOLDER_AUTHOR_RE.search(z.read(n).decode("utf-8", "replace")):
                            hits.append(f"{p.name}!{n}")
            elif p.suffix.lower() == ".pdf":
                t = subprocess.run(["pdftotext", str(p), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
                if PLACEHOLDER_AUTHOR_RE.search(t):
                    hits.append(p.name)
        except Exception as e:
            hits.append(f"{p.name} (unreadable: {type(e).__name__})")
    for label, t in extra_texts:
        if PLACEHOLDER_AUTHOR_RE.search(t):
            hits.append(label)
    return {"result": "FAIL" if hits else "PASS", "hits": hits, "detail": "regex PLACEHOLDER\\s+AUTHOR (case-insensitive) over every produced file (text, EPUB members, PDF text)"}


def load_identity(path, blueprint_id):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    row = data.get("books", {}).get(blueprint_id)
    if not row:
        raise SystemExit(f"identity table {path} has no entry for {blueprint_id}")
    return row, data


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def band_for(pages):
    for lo, hi, m in MARGIN_BANDS:
        if lo <= pages <= hi:
            return m, f"{lo}-{hi}"
    return None, "outside 24-828"


def pdf_pages(p):
    from pypdf import PdfReader
    r = PdfReader(str(p)); return len(r.pages), [(float(pg.mediabox.width), float(pg.mediabox.height)) for pg in r.pages[:3]]


def _tounicode_chars(f):
    """Characters a font's ToUnicode CMap maps to (for the fallback NOTE); best effort, never raises."""
    try:
        tu = f["/ToUnicode"].get_object().get_data().decode("latin-1"); out = set()
        for _src, dst in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", tu):
            try:
                out.add(bytes.fromhex(dst).decode("utf-16-be"))
            except Exception:
                pass
        return sorted(c for c in out if c.strip())
    except Exception:
        return []


def pdf_fonts_embedded(p):
    """Returns (font names, fonts NOT embedded, Type3 fallback fonts {name: {pages, chars}}).
    v1.2 (D16): a /Type3 font carries its glyphs as PDF content streams in /CharProcs — it IS embedded by construction; Chromium uses one for glyphs
    it takes from a fallback family (e.g. U+2713 missing from DejaVu Serif). v1.1 reported it as '?' not embedded (false FAIL)."""
    from pypdf import PdfReader
    r = PdfReader(str(p)); names, missing, type3 = set(), set(), {}
    for i, pg in enumerate(r.pages, 1):
        res = pg.get("/Resources") or {}
        fonts = res.get("/Font") or {}
        for k in fonts:
            f = fonts[k].get_object()
            desc = f.get("/FontDescriptor"); d = desc.get_object() if desc is not None else None
            nm = str(f.get("/BaseFont") or (d.get("/FontName") if d is not None else None) or "?"); names.add(nm)
            if str(f.get("/Subtype")) == "/Type3":
                if "/CharProcs" in f:
                    t = type3.setdefault(nm, {"family": str(d.get("/FontFamily", "?")) if d is not None else "?", "pages": [], "chars": set()})
                    t["pages"].append(i); t["chars"].update(_tounicode_chars(f))
                else:
                    missing.add(nm)
                continue
            if d is not None:
                if not any(x in d for x in ("/FontFile", "/FontFile2", "/FontFile3")):
                    missing.add(nm)
            else:
                df = f.get("/DescendantFonts")
                if df:
                    d0 = df[0].get_object(); dd = d0.get("/FontDescriptor")
                    if dd is None or not any(x in dd.get_object() for x in ("/FontFile", "/FontFile2", "/FontFile3")):
                        missing.add(nm)
                elif nm.lstrip("/") not in ("Helvetica", "Times-Roman", "Courier"):
                    missing.add(nm)
    for t in type3.values():
        t["pages"] = sorted(set(t["pages"])); t["chars"] = sorted(t["chars"])
    return sorted(names), sorted(missing), type3


# ---- v1.8.2: the book's print DECLARATION and the three geometry gates (ported from spiderweb_package.py v1.1) ---------------------------------
def _lp(p):
    """Windows MAX_PATH (LongPathsEnabled = 0 on this host): the \\\\?\\ prefix for reading a produced file (spiderweb_package.py lp(), lines 46-49)."""
    s = os.path.abspath(str(p))
    return s if (os.name != "nt" or s.startswith("\\\\?\\")) else "\\\\?\\" + s


def parse_trim(s):
    """'6x9', '5.5 x 8.5', '6.14x9.21in' -> (width_in, height_in). Anything else stops the engine before a file is built."""
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*[xX\u00d7]\s*(\d+(?:\.\d+)?)\s*(?:in)?\s*", str(s))
    if not m or not (2.0 <= float(m.group(1)) <= 20.0 and 2.0 <= float(m.group(2)) <= 20.0):
        raise SystemExit(f"--trim must be WIDTHxHEIGHT in inches between 2 and 20 (e.g. 6x9, 5.5x8.5), not {s!r}")
    return (float(m.group(1)), float(m.group(2)))


def declared_print_spec(book_profile=None, trim=None, paper="white"):
    """The book's DECLARED trim / paper / bleed with the provenance of each value. Precedence: --book-profile (the book's own metadata: trim_in, paper,
    bleed - the same profile file spiderweb_package.py reads) > --trim / --paper on the command line > the store default trim. Never taken from the
    renderer or from a produced file: this is what a wrong PDF is wrong AGAINST. An unreadable or malformed declaration stops the engine."""
    prof, src = {}, {}
    if book_profile:
        try:
            prof = json.loads(Path(book_profile).read_text(encoding="utf-8"))
        except Exception as e:
            raise SystemExit(f"--book-profile {book_profile} cannot be read as JSON: {type(e).__name__}: {e}")
        if not isinstance(prof, dict):
            raise SystemExit(f"--book-profile {book_profile} is not a JSON object")
    t = prof.get("trim_in")
    if t is not None:
        if not (isinstance(t, (list, tuple)) and len(t) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) and 2 <= x <= 20 for x in t)):
            raise SystemExit(f"book profile {book_profile}: trim_in must be [width, height] in inches, not {t!r}")
        tw, th = float(t[0]), float(t[1]); src["trim_in"] = f"book profile {book_profile} (trim_in)"
    elif trim:
        tw, th = parse_trim(trim); src["trim_in"] = "--trim on the command line"
    else:
        tw, th = STORE_PRINT_SPEC["default_trim_in"]; src["trim_in"] = "store default (the book declared no trim): STORE_PRINT_SPEC default_trim_in"
    pp = prof.get("paper") if prof.get("paper") is not None else paper
    src["paper"] = f"book profile {book_profile} (paper)" if prof.get("paper") is not None else "--paper on the command line (default white)"
    if pp not in STORE_PRINT_SPEC["spine_in_per_page"]:
        raise SystemExit(f"declared paper {pp!r} is not one of {sorted(STORE_PRINT_SPEC['spine_in_per_page'])}")
    bl = prof.get("bleed", False)
    if not isinstance(bl, bool):
        raise SystemExit(f"book profile {book_profile}: bleed must be true or false, not {bl!r}")
    src["bleed"] = f"book profile {book_profile} (bleed)" if "bleed" in prof else "not declared (no bleed)"
    notes = []
    if t is not None and trim and parse_trim(trim) != (tw, th):
        notes.append(f"--trim {trim} ignored: the book profile declares {tw} x {th} in")
    if prof.get("paper") is not None and paper != pp:
        notes.append(f"the covers are rendered for --paper {paper} but the book profile declares {pp}: cover_geometry measures against {pp}")
    if (tw, th) != RENDER_TRIM_IN:
        notes.append(f"this engine renders {RENDER_TRIM_IN[0]:g} x {RENDER_TRIM_IN[1]:g} in only; a book declared at {tw:g} x {th:g} in cannot pass trim_size / cover_geometry here")
    return {"trim_in": [tw, th], "paper": pp, "bleed": bl, "source": src, "notes": notes,
            "book_profile": ({"path": str(book_profile), "sha256": sha(book_profile)} if book_profile else None),
            "rule": "EXPECTED for trim_size / single_pages_no_bleed / cover_geometry; never derived from the renderer or a produced file"}


def _rotation(pg):
    try:
        return int(pg.get("/Rotate", 0) or 0) % 360
    except Exception:
        return 0


def _shown_pt(box, rot):
    w, h = float(box.width), float(box.height)
    return (h, w) if rot in (90, 270) else (w, h)


def gate_trim_size(pdf, declared):
    """v1.8.2 port of spiderweb_package.py interior_trim (lines 311-318): EVERY page's MediaBox AND TrimBox must equal the DECLARED trim within 0.5 pt.
    v1.8.1 (line 1117) read only the first three MediaBoxes and compared them with the literal 432 x 648 pt the renderer had also been given."""
    from pypdf import PdfReader
    tw, th = declared["trim_in"]; tol = STORE_PRINT_SPEC["trim_tolerance_pt"]
    base = {"expected_pt": [round(tw * 72, 3), round(th * 72, 3)], "declared_trim_in": [tw, th], "expected_from": declared["source"]["trim_in"], "tolerance_pt": tol,
            "rule": "every page: MediaBox and TrimBox equal the declared trim (no bleed)", "ported_from": "spiderweb_package.py v1.1 interior_trim (lines 311-318)"}
    try:
        r = PdfReader(_lp(pdf)); n = len(r.pages); wrong = []
        for i, pg in enumerate(r.pages, 1):
            for nm, box in (("media", pg.mediabox), ("trim", pg.trimbox)):
                w, h = float(box.width), float(box.height)
                if abs(w - tw * 72) > tol or abs(h - th * 72) > tol:
                    wrong.append({"page": i, "box": nm, "pt": [round(w, 2), round(h, 2)]})
    except Exception as e:   # never a fabricated PASS
        return {"result": "FAIL", **base, "detail": f"could not measure the interior PDF (fail closed): {type(e).__name__}: {e}"}
    return {"result": "PASS" if n and not wrong else "FAIL", **base, "pages_measured": n, "wrong_count": len(wrong), "wrong_pages": wrong[:20]}


def _placed_images(reader, pg):
    """Boxes (default user space) of every image this page draws: image XObjects, also inside nested Form XObjects, and inline images, following
    q / Q / cm through the content streams (pypdf). Vector fills and pattern images are not measured."""
    from pypdf.generic import ContentStream
    obj = lambda o: o.get_object() if hasattr(o, "get_object") else o
    found = []

    def mul(m, n):
        a, b, c, d, e, f = m; A, B, C, D, E, F = n
        return (a * A + b * C, a * B + b * D, c * A + d * C, c * B + d * D, e * A + f * C + E, e * B + f * D + F)

    def unit_box(m):
        xs = (m[4], m[4] + m[0], m[4] + m[2], m[4] + m[0] + m[2]); ys = (m[5], m[5] + m[1], m[5] + m[3], m[5] + m[1] + m[3])
        return (min(xs), min(ys), max(xs), max(ys))

    def walk(cs, resources, ctm, depth):
        resources = obj(resources) if resources is not None else None
        xo = obj(resources.get("/XObject")) if resources is not None and resources.get("/XObject") is not None else {}
        stack = []
        for operands, op in cs.operations:
            if op == b"q":
                stack.append(ctm)
            elif op == b"Q":
                ctm = stack.pop() if stack else ctm
            elif op == b"cm" and len(operands) == 6:
                ctm = mul(tuple(float(v) for v in operands), ctm)
            elif op == b"Do" and operands:
                x = xo.get(operands[0]) if hasattr(xo, "get") else None
                x = obj(x) if x is not None else None
                if x is None:
                    continue
                if x.get("/Subtype") == "/Image":
                    found.append(unit_box(ctm))
                elif x.get("/Subtype") == "/Form" and depth < 12:
                    mtx = tuple(float(v) for v in (x.get("/Matrix") or [1, 0, 0, 1, 0, 0]))
                    walk(ContentStream(x, reader), x.get("/Resources") if x.get("/Resources") is not None else resources, mul(mtx, ctm), depth + 1)
            elif op == b"INLINE IMAGE":
                found.append(unit_box(ctm))

    cs = pg.get_contents()
    if cs is not None:
        walk(cs, pg.get("/Resources"), (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), 0)
    return found


def gate_single_pages_no_bleed(pdf, declared):
    """v1.8.2: 'one page per PDF page at trim size; no bleed (no bleeding images)' - v1.8.1 wrote that sentence with the literal result PASS (line 1147).
    Measured on EVERY page now: (1) single pages: none is a spread (shown width >= 1.5 x the declared width) or in the wrong orientation (/Rotate
    honoured); (2) nothing beyond the trim: no MediaBox or BleedBox extends beyond the page's TrimBox or the declared trim (0.5 pt) - a bleed area or an
    oversize page; (3) no bleeding image:
    no placed image comes within 0.25 in of a page edge (spiderweb_package.py MIN_OUTSIDE_IN, line 103, applied to placed images as its
    interior_margins does, lines 347-351); (4) the book does not declare bleed (this engine renders no-bleed interiors only).
    Not measured here: text in the margins (spiderweb_package interior_margins), vector fills."""
    from pypdf import PdfReader
    tw, th = declared["trim_in"]; tol = STORE_PRINT_SPEC["trim_tolerance_pt"]; mn = STORE_PRINT_SPEC["no_bleed_min_in"]
    base = {"declared_trim_in": [tw, th], "declared_bleed": bool(declared.get("bleed")), "expected_from": declared["source"], "no_bleed_min_in": mn, "tolerance_pt": tol,
            "rule": "every page: single portrait/landscape page as declared, not a spread, no bleed area, no placed image within 0.25 in of an edge; declared bleed refused",
            "ported_from": "spiderweb_package.py v1.1 interior_trim (both boxes, every page) + interior_margins no-bleed minimum for placed images (lines 103, 347-351, 367)"}
    if declared.get("bleed"):
        return {"result": "FAIL", **base, "detail": "the book declares bleed; this engine renders no-bleed interiors only (KDP bleed interiors are trim + 0.125 in wide, + 0.25 in tall)"}
    try:
        r = PdfReader(_lp(pdf)); n = len(r.pages); spreads, beyond_trim, bleeding = [], [], []
        portrait = th >= tw
        for i, pg in enumerate(r.pages, 1):
            rot = _rotation(pg); sw, sh = _shown_pt(pg.mediabox, rot)
            if sw >= 1.5 * tw * 72 or (portrait and sw > sh + tol) or (not portrait and sh > sw + tol):
                spreads.append({"page": i, "shown_pt": [round(sw, 2), round(sh, 2)], "rotate": rot}); continue
            tb = pg.trimbox; tbw, tbh = float(tb.width), float(tb.height)
            for nm, box in (("media", pg.mediabox), ("bleed", pg.bleedbox)):
                bw, bh = float(box.width), float(box.height)
                if bw > tbw + tol or bh > tbh + tol or bw > tw * 72 + tol or bh > th * 72 + tol:
                    beyond_trim.append({"page": i, "box": nm, "pt": [round(bw, 2), round(bh, 2)], "trimbox_pt": [round(tbw, 2), round(tbh, 2)]}); break
            mb = pg.mediabox; L, B, R, T = float(mb.left), float(mb.bottom), float(mb.right), float(mb.top)
            worst = None
            for x0, y0, x1, y1 in _placed_images(r, pg):
                x0, y0, x1, y1 = max(x0, L), max(y0, B), min(x1, R), min(y1, T)   # the part that can print
                if x1 - x0 < 1 or y1 - y0 < 1:
                    continue
                d = {"left": (x0 - L) / 72, "right": (R - x1) / 72, "bottom": (y0 - B) / 72, "top": (T - y1) / 72}
                side = min(d, key=d.get)
                if d[side] + 0.01 < mn and (worst is None or d[side] < worst["edge_in"]):
                    worst = {"page": i, "side": side, "edge_in": round(d[side], 3), "image_box_pt": [round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)]}
            if worst:
                bleeding.append(worst)
    except Exception as e:   # never a fabricated PASS
        return {"result": "FAIL", **base, "detail": f"could not measure the interior PDF (fail closed): {type(e).__name__}: {e}"}
    bad = bool(spreads or beyond_trim or bleeding) or not n
    return {"result": "FAIL" if bad else "PASS", **base, "pages_measured": n, "spread_or_rotated_pages": spreads[:20], "beyond_trim_pages": beyond_trim[:20],
            "bleeding_image_pages": bleeding[:20], "counts": {"spread_or_rotated": len(spreads), "beyond_trim": len(beyond_trim), "bleeding_image": len(bleeding)}}


def gate_cover_geometry(cover_pdf, interior_pdf, declared):
    """v1.8.2 port of spiderweb_package.py check_cover (cover_pdf_valid line 461 + cover_geometry lines 462-467): the cover PDF must be ONE page whose
    size is KDP's full wrap 0.125 + trim_w + spine + trim_w + 0.125 by 0.125 + trim_h + 0.125 within 0.01 in, spine = interior pages x spine factor.
    EXPECTED: the DECLARED trim and paper, STORE_PRINT_SPEC's bleed and spine factor, and the page count RE-MEASURED from the interior PDF file.
    ACTUAL: the cover's page box. v1.8.1 (lines 1151-1155) compared the cover with the very width/height it had just rendered it at."""
    from pypdf import PdfReader
    S = STORE_PRINT_SPEC; tw, th = declared["trim_in"]; paper = declared["paper"]; tol = S["cover_tolerance_in"]
    base = {"declared_trim_in": [tw, th], "declared_paper": paper, "tolerance_in": tol,
            "expected_from": {"trim_in": declared["source"]["trim_in"], "paper": declared["source"]["paper"], "bleed_and_spine_factor": "STORE_PRINT_SPEC (held apart from the renderer's SPINE_FACTOR / BLEED)",
                              "interior_pages": "re-measured from the interior PDF file"},
            "ported_from": "spiderweb_package.py v1.1 check_cover: cover_pdf_valid (line 461) + cover_geometry (lines 462-467)"}
    try:
        ipages = len(PdfReader(_lp(interior_pdf)).pages)
        cr = PdfReader(_lp(cover_pdf)); cp = len(cr.pages); pg = cr.pages[0]
        sw, sh = _shown_pt(pg.cropbox, _rotation(pg)); w_in, h_in = sw / 72, sh / 72
    except Exception as e:   # never a fabricated PASS
        return {"result": "FAIL", **base, "detail": f"could not measure the cover / interior PDF (fail closed): {type(e).__name__}: {e}"}
    spine = ipages * S["spine_in_per_page"][paper]
    ew = S["bleed_in"] + tw + spine + tw + S["bleed_in"]; eh = S["bleed_in"] + th + S["bleed_in"]
    dw, dh = w_in - ew, h_in - eh
    ok = cp == 1 and abs(dw) <= tol and abs(dh) <= tol
    return {"result": "PASS" if ok else "FAIL", **base, "pages_in_cover_file": cp, "interior_pages_remeasured": ipages, "spine_in": round(spine, 4),
            "measured_in": [round(w_in, 4), round(h_in, 4)], "expected_in": [round(ew, 4), round(eh, 4)], "delta_in": [round(dw, 4), round(dh, 4)],
            "measured_pt": [round(sw, 3), round(sh, 3)], "expected_pt": [round(ew * 72, 3), round(eh * 72, 3)],
            "formula": f"{S['bleed_in']} + {tw:g} + {ipages} pages x {S['spine_in_per_page'][paper]} ({paper}) + {tw:g} + {S['bleed_in']}; height {S['bleed_in']} + {th:g} + {S['bleed_in']}"}


def md_to_html(md_path, title, author):
    r = subprocess.run(["pandoc", str(md_path), "-f", "gfm", "-t", "html5", "--wrap=none"], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)   # P-03
    return r.stdout


SERIES_POS_RE = re.compile(r"\b(Book|Volume|Vol\.)\s+(\d+|[IVXLC]+)\b")
HEADER_SERIES_RE = re.compile(r"\b(Book|Volume|Vol\.)\s+(\d+|[IVXLC]+)\s+of\b", re.I)   # "Book 21 of AI MONEY CODE" in the candidate's own header block
OPF_SERIES_RE = re.compile(r"belongs-to-collection|group-position|calibre:series", re.I)


def interior_html(body_html, title, author, inside, outside, blueprint_id="NOT SUPPLIED", subtitle="", release=False):
    css = f"""@page {{ size: 6in 9in; margin: {TOP_BOTTOM}in {outside}in {TOP_BOTTOM}in {inside}in; }}
@page :left {{ margin-left: {outside}in; margin-right: {inside}in; }}
@page :right {{ margin-left: {inside}in; margin-right: {outside}in; }}
html, body {{ font-family: 'DejaVu Serif', 'Liberation Serif', Georgia, serif; font-size: 10.5pt; line-height: 1.42; color: #000; background: #fff; }}
h1 {{ page-break-before: always; font-size: 20pt; margin-top: 2.2in; }} h1:first-of-type {{ page-break-before: avoid; }}
h2 {{ font-size: 13.5pt; margin-top: 1.4em; }} p {{ text-align: justify; margin: 0 0 0.55em 0; orphans: 2; widows: 2; }}
blockquote {{ margin: 0.6em 1.2em; font-style: italic; }} table {{ font-size: 9pt; border-collapse: collapse; }} td, th {{ border: 0.5pt solid #000; padding: 2pt 4pt; }}
.titlepage {{ text-align: center; margin-top: 2.6in; }} .titlepage h1 {{ page-break-before: avoid; margin-top: 0; font-size: 24pt; }} .status {{ font-size: 9pt; margin-top: 2in; }}
.copyright {{ page-break-before: always; font-size: 9pt; margin-top: 5in; }}
.chapter-notes {{ font-size: 8.5pt; line-height: 1.3; }} .chapter-notes a[href^="#nr-"] {{ display: none; }} sup.noteref {{ font-size: 7pt; }} sup.noteref a {{ color: #000; text-decoration: none; }}"""
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(title)}</title><style>{css}</style></head><body>
<div class="titlepage"><h1>{html.escape(title)}</h1>{f'<p class="subtitle">{html.escape(subtitle)}</p>' if subtitle else ''}<p>{html.escape(author)}</p>{'' if release else '<p class="status">WORKING TITLE — AI-DRAFTED UNAPPROVED EDITORIAL CANDIDATE — NOT FOR DISTRIBUTION</p>'}</div>
{'' if release else f'''<div class="copyright"><p>Production package built by the Spider Web publishing pipeline from one named candidate version. Not published. Not approved.</p><p>Blueprint ID {html.escape(blueprint_id)} · Publication sequence: UNASSIGNED (assigned only when the title passes every gate, including Founder approval).</p></div>'''}
{body_html}</body></html>"""


def render_pdf(html_text, out_pdf, width="6in", height="9in"):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(); pg.set_content(html_text, wait_until="load")
        pg.pdf(path=str(out_pdf), width=width, height=height, print_background=True, prefer_css_page_size=True, margin={"top": "0", "bottom": "0", "left": "0", "right": "0"}); b.close()


def cover_html(title, author, pages, spine, width, height, cand_sha, subtitle=""):
    spine_text = html.escape(title) if pages >= 79 else ""
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@page {{ size: {width:.4f}in {height:.4f}in; margin: 0; }} body {{ margin:0; width:{width:.4f}in; height:{height:.4f}in; background:#1b2a41; color:#fff; font-family:'DejaVu Sans', sans-serif; position:relative; overflow:hidden; }}
.back {{ position:absolute; left:{BLEED}in; top:{BLEED}in; width:6in; height:9in; }} .spine {{ position:absolute; left:{BLEED+6:.4f}in; top:{BLEED}in; width:{spine:.4f}in; height:9in; background:#13203a; }}
.front {{ position:absolute; left:{BLEED+6+spine:.4f}in; top:{BLEED}in; width:6in; height:9in; }}
.safe {{ position:absolute; inset:0.375in; }} .front h1 {{ font-size:30pt; margin-top:2.4in; }} .front p {{ font-size:14pt; }} .back p {{ font-size:10pt; line-height:1.4; }}
.spine div {{ position:absolute; top:50%; left:50%; transform:translate(-50%,-50%) rotate(90deg); white-space:nowrap; font-size:{min(11, max(6, spine*20)):.1f}pt; }}
.barcode {{ position:absolute; right:0.375in; bottom:0.375in; width:2in; height:1.2in; background:#fff; }} .mark {{ font-size:8pt; opacity:.8; }}
</style></head><body>
<div class="back"><div class="safe"><p>WORKING TITLE — AI-DRAFTED UNAPPROVED EDITORIAL CANDIDATE. Back-cover copy is a placeholder; no claim here is approved.</p><p class="mark">candidate sha256 {cand_sha[:16]} · interior {pages} pages · spine {spine:.4f} in</p></div><div class="barcode"></div></div>
<div class="spine"><div>{spine_text}</div></div>
<div class="front"><div class="safe"><h1>{html.escape(title)}</h1>{f'<p>{html.escape(subtitle)}</p>' if subtitle else ''}<p>{html.escape(author)}</p><p class="mark">NOT FOR DISTRIBUTION</p></div></div></body></html>"""


def epub_nav_check(epub):
    """Measured on the produced file: EPUB3 package version + a navigation document with epub:type=toc."""
    try:
        with zipfile.ZipFile(epub) as z:
            names = z.namelist(); opf = [n for n in names if n.endswith(".opf")]
            ver = re.search(r'<package[^>]*version="([^"]+)"', z.read(opf[0]).decode("utf-8", "replace")).group(1) if opf else None
            navs = [n for n in names if n.endswith(".xhtml") and b'epub:type="toc"' in z.read(n)]
            mt = z.read("mimetype").decode() if "mimetype" in names else None
        ok = ver == "3.0" and bool(navs) and mt == "application/epub+zip"
        return {"result": "PASS" if ok else "FAIL", "package_version": ver, "nav_documents": navs, "mimetype": mt, "files": len(names)}
    except Exception as e:   # never a fabricated PASS
        return {"result": "FAIL", "detail": f"{type(e).__name__}: {e}"}


def epubcheck(jar, epub):
    if not jar or not Path(jar).exists() or not shutil.which("java"):
        return {"result": "UNAVAILABLE", "detail": "epubcheck jar or java not available"}
    r = subprocess.run(["java", "-jar", str(jar), str(epub)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)   # P-03
    m = re.search(r"Messages: (\d+) fatal[s]? / (\d+) error[s]? / (\d+) warning[s]? / (\d+) info", r.stdout + r.stderr)
    if not m:
        return {"result": "UNAVAILABLE", "detail": (r.stdout + r.stderr)[-400:]}
    f, e, w, i = map(int, m.groups())
    return {"result": "PASS" if f == 0 and e == 0 else "FAIL", "fatals": f, "errors": e, "warnings": w, "infos": i, "tool": "EPUBCheck 5.1.0"}


def db_counts(db, book_id):
    """Figures for the checklist, read from the canonical db at render time (read-only). None -> NOT MEASURED."""
    if not db:
        return None
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        c = {"db": str(db), "read_utc": utc()}
        c["open_editorial_items_this_book"] = con.execute("SELECT count(*) FROM review_queue_item WHERE queue='EDITORIAL' AND status='OPEN' AND entity_id IN (SELECT imported_manuscript_id FROM editorial_handoff WHERE book_id=?)", (book_id,)).fetchone()[0] if book_id else None
        c["open_review_items_total_by_queue"] = dict(con.execute("SELECT queue, count(*) FROM review_queue_item WHERE status='OPEN' GROUP BY queue").fetchall())
        c["human_approval_non_synthetic"] = con.execute("SELECT count(*) FROM human_approval WHERE actor_id NOT LIKE 'SYNTHETIC%' AND rationale NOT LIKE '%[SYNTHETIC]%'").fetchone()[0]
        c["human_approval_rows_total"] = con.execute("SELECT count(*) FROM human_approval").fetchone()[0]
        c["sources_human_reviewed"] = con.execute("SELECT count(*) FROM source_v2 WHERE human_review_status NOT IN ('NOT_REVIEWED','QUEUED','')").fetchone()[0]
        c["sources_total"] = con.execute("SELECT count(*) FROM source_v2").fetchone()[0]
        c["governance_outcomes"] = con.execute("SELECT count(*) FROM governance_outcome").fetchone()[0]
        return c
    finally:
        con.close()


# ---- v1.4 reader edition (render-time only; the Factory candidate file is never modified) -------------------------------------------
KEY_RE = re.compile(r"(?<![A-Za-z0-9])(C\d{2}\.\d{2}-(?:NEW-)?\d{2}[a-z]?|SUB-\d{2}-\d{3}(?:-?[A-Za-z][A-Za-z0-9]*(?:-\d+)?)?|L\d{2}-\d{2}|P\d{2}-(?:S\d{2}|TOOL-\d{2})|R\d{1,2})(?![A-Za-z0-9])")   # v1.7: R-series keys (B21 register R1..R6)
MARKER_RE = re.compile(r"\b(NEW|REVISED|INTEGRATED) v0\.\d+(?:\.\d+)*\b")
BRACKET_RE = re.compile(r"\\?\[([^\[\]\n]{1,240}?)\\?\]")
LOCATOR_REST_RE = re.compile(r"^[\s,;]*(?:(?:§\s*\d+(?:\s*[–-]\s*§?\s*\d+)?|step\s+\d+|pp?\.\s*\d+(?:[–-]\d+)?)[\s,;]*)*$")
DROP_SECTION_RE = re.compile(r"remove before typesetting|not for print", re.I)
DROP_SUBSECTION_RE = re.compile(r"^##\s+(Evidence levels\b.*|.*(remove before typesetting|not for print).*)$", re.I)
PAREN_KEY_RE = re.compile(r"\s*\((?:see\s+)?(?:register entry|claim|claim id|register)\s+((?:C\d{2}\.\d{2}-(?:NEW-)?\d{2}[a-z]?|SUB-\d{2}-\d{3}|L\d{2}-\d{2}|P\d{2}-S\d{2}))\)")


def find_register(manifest_path):
    """Latest *_EVIDENCE_REGISTER_v<N>.csv beside the Factory manifest (highest N)."""
    if not manifest_path:
        return None
    regs = sorted(Path(manifest_path).parent.glob("*_EVIDENCE_REGISTER_v*.csv"), key=lambda p: int(re.search(r"_v(\d+)\.csv$", p.name).group(1)) if re.search(r"_v(\d+)\.csv$", p.name) else -1)
    return regs[-1] if regs else None


def load_register(path):
    import csv
    if not path:
        return {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {r["claim_id"].strip(): r for r in csv.DictReader(f) if r.get("claim_id")}


def resolve_key(key, reg):
    """exact id; else without a trailing letter suffix (C12.09-04a -> C12.09-04); else the unsuffixed base of a suffixed register family."""
    if key in reg:
        return key
    base = re.sub(r"(-?[a-z])$", "", key)
    if base in reg:
        return base
    fam = sorted(k for k in reg if k.startswith(key) and re.fullmatch(re.escape(key) + r"-?[A-Za-z]", k))
    return fam[0] if fam else None


def _is_editorial(row):
    lvl = (row.get("evidence_level_today") or "").upper()
    return lvl.startswith("NOT_APPLICABLE")


def reader_edition(md_text, reg):
    """Return (reader_markdown, report). Strips HTML comments and NEW/REVISED/INTEGRATED markers, drops sections headed 'remove before typesetting' /
    'not for print', converts each citation bracket into per-chapter numbered endnotes (text = the register's cited_source_as_written + locator);
    keys whose register level is NOT_APPLICABLE_* (editorial/illustrative) are removed without a note and listed."""
    rep = {"comments_removed": len(re.findall(r"<!--.*?-->", md_text, flags=re.S)), "dropped_sections": [], "chapters": [], "removed_without_note": [], "unresolved_keys": [], "markers_removed_outside_comments": 0}
    text = re.sub(r"<!--.*?-->", "", md_text, flags=re.S)
    refs_full = _reference_entries(text); rep["reference_entries_found"] = len(refs_full)
    rep["markers_removed_outside_comments"] = len(MARKER_RE.findall(text))
    text = MARKER_RE.sub("", text)
    # split into top-level sections at '# ' headings
    parts, cur, head = [], [], None
    for line in text.split("\n"):
        if line.startswith("# "):
            parts.append((head, cur)); head, cur = line, []
        else:
            cur.append(line)
    parts.append((head, cur))
    out, chap_no = [], 0
    for head, lines in parts:
        if head and DROP_SECTION_RE.search(head):
            rep["dropped_sections"].append(head[2:].strip()[:120]); continue
        kept, drop = [], False
        for ln in lines:                      # drop editorial H2 subsections (e.g. "## Evidence levels as of this candidate")
            if ln.startswith("## "):
                drop = bool(DROP_SUBSECTION_RE.match(ln))
                if drop:
                    rep["dropped_sections"].append(((head or "")[2:].strip()[:40] + " > " + ln[3:].strip())[:120])
            if not drop:
                kept.append(ln)
        body = "\n".join(kept)
        is_chapter = bool(head and re.match(r"#\s+Chapter\s+\d+", head))
        if is_chapter:
            chap_no += 1
        notes, order = {}, []          # resolved register id -> note number (per chapter)
        occ = [0]

        def sub(m):
            inner = m.group(1)
            keys = list(KEY_RE.finditer(inner))
            if not keys:
                return m.group(0)
            # the bracket is a citation only if, after the keys, nothing but locators/separators remains
            rest = KEY_RE.sub("", inner)
            if not LOCATOR_REST_RE.match(rest):
                return m.group(0)
            refs = []
            for i, k in enumerate(keys):
                loc = inner[k.end(): keys[i + 1].start() if i + 1 < len(keys) else len(inner)].strip(" ,;")
                rid = resolve_key(k.group(1), reg)
                if rid is None:
                    rep["unresolved_keys"].append(k.group(1)); refs.append(None); continue
                row = reg[rid]
                if _is_editorial(row):
                    rep["removed_without_note"].append({"key": k.group(1), "register_id": rid, "level": row.get("evidence_level_today", "")[:60]}); continue
                src = _complete_src(_expand_src((row.get("cited_source_as_written") or "").strip(), reg, rep), refs_full, rep, k.group(1))
                if src.strip().lower().startswith("hypothetical"):
                    rep.setdefault("hypothetical_notes", []).append(k.group(1))
                nkey = (src, loc)                     # same source (+ locator) in one chapter -> one note number
                if nkey not in notes:
                    notes[nkey] = len(notes) + 1; order.append((nkey, src + (f", {loc}" if loc else "")))
                refs.append(notes[nkey])
            if any(r is None for r in refs):
                return m.group(0)      # leave the bracket visibly in place -> reader_text_clean FAILs; never invent a note
            nums = list(dict.fromkeys(r for r in refs if r is not None))   # two keys with the same source in one bracket -> one link (unique ids)
            if not nums:
                return ""
            occ[0] += 1
            links = ",".join(f'<a id="nr-{chap_no}-{n}-{occ[0]}" href="#n-{chap_no}-{n}">{n}</a>' for n in nums)
            return f'<sup class="noteref">{links}</sup>'

        if is_chapter:
            body = PAREN_KEY_RE.sub(lambda m: "[" + m.group(1) + "]", body)   # "(register entry C21.07-03)" -> citation bracket -> note
            body = BRACKET_RE.sub(sub, body)
            body = re.sub(r"[ \t]+(<sup class=\"noteref\">)", r"\1", body)   # no space before the superscript
            body = re.sub(r"[ \t]{2,}", " ", body)
            if order:
                items = "".join(f'<li id="n-{chap_no}-{n}">{html.escape(src)} <a href="#nr-{chap_no}-{n}-{_first_occ(body, chap_no, n)}">back</a></li>' for (nk, src), n in zip(order, range(1, len(order) + 1)))
                body += f'\n\n<div class="chapter-notes"><p><strong>Notes</strong></p><ol>{items}</ol></div>\n'
            rep["chapters"].append({"chapter": head[2:].strip()[:80], "notes": len(order)})
        out.append(((head + "\n") if head else "") + body)
    md = "\n".join(out)
    rep["notes_total"] = sum(c["notes"] for c in rep["chapters"])
    rep["keys_left_in_reader_markdown"] = sorted(set(KEY_RE.findall(md)))
    rep["markers_left_in_reader_markdown"] = len(MARKER_RE.findall(md))
    rep["removed_without_note_count"] = len(rep["removed_without_note"])
    return md, rep


def _expand_src(src, reg, rep):
    """A register source that points at another key ('…, as C12.08-02') is expanded to that key's own source text; never left as a key."""
    def r(m):
        rid = resolve_key(m.group(1), reg)
        if rid and rid in reg and not KEY_RE.search(reg[rid].get("cited_source_as_written") or ""):
            rep.setdefault("note_sources_expanded", []).append(m.group(1)); return (reg[rid].get("cited_source_as_written") or "").strip()
        return m.group(0)
    m = re.match(r"^(.*?),?\s+as\s+(" + KEY_RE.pattern + r")\s*$", src)
    if m:
        rid = resolve_key(m.group(2), reg)
        if rid and not KEY_RE.search(reg[rid].get("cited_source_as_written") or ""):
            rep.setdefault("note_sources_expanded", []).append(m.group(2)); return (reg[rid].get("cited_source_as_written") or "").strip()
    return KEY_RE.sub(r, src)


def _reference_entries(text):
    """Full reference strings from the candidate's own 'References' section: table rows '| key | reference |' and list items."""
    out, in_refs = [], False
    for ln in text.split("\n"):
        if ln.startswith("# "):
            in_refs = ln.lower().startswith("# references")
            continue
        if not in_refs:
            continue
        m = re.match(r"^\|\s*[^|]+?\s*\|\s*(.+?)\s*\|\s*$", ln)
        if m and not re.match(r"^[-:\s|*]+$", m.group(1)) and "Reference**" not in m.group(1):
            out.append(m.group(1).strip())
        elif re.match(r"^\s*[-*]\s+\S", ln):
            out.append(re.sub(r"^\s*[-*]\s+", "", ln).strip())
    return out


def _complete_src(src, refs_full, rep, key):
    """A register source cut off at a fixed length (inherited rows end mid-token at ~160 chars) is completed from the candidate's own References
    entry that starts with the same text; each completion is reported. Nothing is invented: no match -> the text stays as it is and is listed."""
    looks_cut = len(src) >= 150 and not re.search(r"[.)\]]\s*$", src)
    if not looks_cut:
        return src
    stem = re.sub(r"\s+", " ", src).rstrip(" .")[:-6]
    cands = [r for r in refs_full if re.sub(r"\s+", " ", r).startswith(stem)]
    if cands:
        full = max(cands, key=len); rep.setdefault("notes_completed_from_references", []).append(key); return full
    rep.setdefault("notes_possibly_truncated", []).append(key)
    return src


def _first_occ(body, chap_no, n):
    m = re.search(rf'id="nr-{chap_no}-{n}-(\d+)"', body)
    return m.group(1) if m else "1"


def reader_text_clean(epub, pdf):
    """FAIL if any citation key, NEW/REVISED/INTEGRATED marker or HTML comment text survives in the produced EPUB text or PDF text."""
    try:
        with zipfile.ZipFile(epub) as z:
            et = " ".join(re.sub(r"<[^>]+>", " ", z.read(n).decode("utf-8", "replace")) for n in z.namelist() if n.endswith(".xhtml") and not n.endswith("nav.xhtml"))
        pt = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout   # P-03
    except Exception as e:
        return {"result": "UNAVAILABLE", "detail": f"{type(e).__name__}: {e}"}
    hits = {}
    for name, t in (("epub", et), ("pdf", pt)):
        hits[name] = {"keys": sorted(set(KEY_RE.findall(t)))[:20], "key_count": len(KEY_RE.findall(t)), "markers": len(MARKER_RE.findall(t)), "comment_text": t.count("<!--")}
    bad = any(h["key_count"] or h["markers"] or h["comment_text"] for h in hits.values())
    return {"result": "FAIL" if bad else "PASS", "measured": hits, "detail": "patterns: citation keys (C##.##-##, SUB-##-###, L##-##, P##-S##/TOOL), NEW/REVISED/INTEGRATED v0.x markers, HTML comments"}


# ---- v1.6 rendered-output gates ----------------------------------------------------------------------------------------------------------
# Rules vendored VERBATIM from Agent B (so an installed Factory needs no out/B3, out/B4 or /mnt path); test_publish_pipeline_v16.py proves
# equivalence against B's own scripts on the real manuscripts (v0.4.2/v0.9.2 FAIL counts, v0.4.3/v0.9.3 PASS) and on B's 18 synthetic cases.
VENDORED_RULES = {"check_reader_numbering.py": "out/B4/scripts/check_reader_numbering.py sha256 64914418…d780 (rules N1-N4, scope from reader_scope.py sha256 6aab911c…fb3e)",
                  "check_series_numbering.py": "out/B3/scripts/check_series_numbering.py sha256 2cf0af1c…5109 (rules R1-R3, TITLES_UNPUBLISHED = AMC-DOC1 v0.2 §4)"}
RN_N1 = re.compile(r'(?<![\w.,£$€])(12|21)\.\d{2}(?:\.\d+)*\b(?!\s*%|\s*per cent|\.?\d)')
RN_N2 = re.compile(r'\b(?:Chapters?|Sections?)\s+(?:12|21)\.\d{2}\b|§\s*(?:12|21)\.\d{2}\b')
RN_N3 = re.compile(r'\b(?:Figure|Table|Exhibit|Box)s?\s+(?:12|21)\.\d+')
RN_N4 = re.compile(r'\bAMC-B\d+')
SN_R1 = re.compile(r'\bBook (\d+|[IVX]+)\b'); SN_R2 = re.compile(r'\bBooks (\d+|[IVX]+)\b')
SN_TITLES_UNPUBLISHED = ['The Reverse Turnaround', 'AI Color Code', 'The New Wealth Code', 'The Intelligence Economy', 'The Value Code',
    'The Digital Money Machine', 'The Ownership Code', 'The Capital Code', 'The One-Person Empire', 'The Automation Economy',
    'The Agent Economy', 'The Zero-to-One Code', 'The AI Entrepreneur', 'The Income Engine', 'The Freedom Formula',
    'The Compounding Code', 'The Creator Economy Code', 'The Wealth Trap', 'The Human Advantage', 'The Human Capital Code',
    'The Trust Economy', 'The Borderless Economy', 'The Next Billion Builders', 'The Post-Work Economy', 'The Future We Own',
    'The Digital Civilisation Code']
CHAPTER_HEAD_RE = re.compile(r'#\s+Chapter\s+\d+')
RENDERED_CH1_RE = re.compile(r'(?<![\w])Chapter 1\s*[—–-]')        # first chapter heading in rendered text = end of front matter
BLUEPRINT_META_RE = re.compile(r'Blueprint ID\s+AMC-B\d+')          # the metadata form allowed by the Founder ruling of 2026-11-05 17:04Z
RESIDUE_RULES = [("production_note", re.compile(r'\[\s*production\s*:', re.I)), ("hc_id", re.compile(r'\bHC-\d+-\d+\b')),
                 ("unverified_marker", re.compile(r'\[\s*UNVERIFIED', re.I)), ("human_check_marker", re.compile(r'\[\s*HUMAN\s+CHECK', re.I)),
                 ("working_copy_header", re.compile(r'\bWORKING\s+COPY\s+v\d|\bsha256\s+[0-9a-f]{6,}', re.I))]
HC_MARKER_RE = re.compile(r"\[(?:UNVERIFIED|HUMAN\s+CHECK)[^\]]*\]", re.I)   # v1.5 counted only '[UNVERIFIED …]'
LEGAL_HEAD_RE = re.compile(r'^#\s+(Important information about this book|Note on the use of artificial intelligence|Disclaimer\b|Legal notice\b).*$', re.I)
DRAFTING_ID_RULES = [("bracket_placeholder", re.compile(r"\[[^\]\n]{2,200}\]")), ("blueprint_id", RN_N4), ("file_name", re.compile(r'\b[\w][\w.-]*\.(?:md|csv|json|py|txt|docx?|xlsx|pdf|zip|sqlite|db)\b', re.I)),
                     ("decision_id", re.compile(r'\bFD-[A-Z0-9]+(?:-[A-Z0-9]+)*\b'))]


def _mask(s, spans):
    s = list(s)
    for a, b in spans:
        for k in range(a, b):
            s[k] = ' '
    return ''.join(s)


def rn_scan_line(vis, front):
    """Agent B's scan_line: N1-N3 everywhere, N4 outside front matter."""
    out = []
    for rx, rule in ((RN_N1, 'N1'), (RN_N2, 'N2'), (RN_N3, 'N3')) + (() if front else ((RN_N4, 'N4'),)):
        for m in rx.finditer(vis):
            out.append((rule, m.group(0), m.start(), m.end()))
    return out


def reader_scope_segments(text):
    """Agent B's reader_scope.segments with this renderer's own DROP_SECTION_RE / DROP_SUBSECTION_RE (scope cannot drift from the render)."""
    in_comment = False; drop_top = False; drop_sub = False; front = True
    for i, ln in enumerate(text.split('\n'), 1):
        if not in_comment:
            if ln.startswith('# '):
                drop_top = bool(DROP_SECTION_RE.search(ln)); drop_sub = False
                if CHAPTER_HEAD_RE.match(ln):
                    front = False
            elif ln.startswith('## '):
                drop_sub = bool(DROP_SUBSECTION_RE.match(ln))
        spans, pos = [], 0
        while pos <= len(ln):
            if in_comment:
                j = ln.find('-->', pos)
                if j < 0:
                    pos = len(ln) + 1; break
                in_comment = False; pos = j + 3
            else:
                j = ln.find('<!--', pos)
                if j < 0:
                    spans.append((pos, len(ln))); break
                spans.append((pos, j)); in_comment = True; pos = j + 4
        if drop_top or drop_sub:
            continue
        yield i, ln, [(a, b) for a, b in spans if b > a], front


def rn_scan_source(text):
    """Layer S (Agent B): every reader-scope line of the candidate; keys masked; N1-N4 + R1/R2."""
    hits = []
    for i, ln, spans, front in reader_scope_segments(text):
        vis = ''.join(ch if any(a <= k < b for a, b in spans) else ' ' for k, ch in enumerate(ln))
        vis = _mask(vis, [(m.start(), m.end()) for m in KEY_RE.finditer(vis)])
        for rule, g, a, b in rn_scan_line(vis, front):
            hits.append({"layer": "S", "rule": rule, "line": i, "match": g, "context": ln[max(0, a - 60):b + 50]})
        for rx, rule in ((SN_R1, 'R1'), (SN_R2, 'R2')):
            for m in rx.finditer(vis):
                hits.append({"layer": "S", "rule": rule, "line": i, "match": m.group(0), "context": ln[max(0, m.start() - 60):m.end() + 50]})
    return hits


def rn_scan_reader_md(md):
    """Layer R (Agent B scan_render on the reader markdown actually rendered): keys and noteref markup masked."""
    hits, front = [], True
    for i, ln in enumerate(md.split('\n'), 1):
        if CHAPTER_HEAD_RE.match(ln):
            front = False
        vis = _mask(ln, [(m.start(), m.end()) for m in KEY_RE.finditer(ln)])
        vis = re.sub(r'<[^>]+>', lambda m: ' ' * len(m.group(0)), vis)
        for rule, g, a, b in rn_scan_line(vis, front):
            hits.append({"layer": "R", "rule": rule, "reader_md_line": i, "match": g, "context": ln[max(0, a - 60):b + 50]})
    return hits


def _norm(t):
    return re.sub(r'\s+', ' ', t)


def split_front(t):
    """(front, body) of a rendered text: front matter ends at the first 'Chapter 1 —' heading; no such heading -> everything is body (strict)."""
    m = RENDERED_CH1_RE.search(t)
    return (t[:m.start()], t[m.start():]) if m else ("", t)


def rendered_texts(epub, pdf):
    """Text of the RENDERED reader edition: EPUB content documents in spine order (nav document separately) and the interior PDF via pdftotext.
    Tags become spaces; whitespace is normalised (a PDF line break never hides a match)."""
    out = {}
    with zipfile.ZipFile(epub) as z:
        names = z.namelist(); opf_n = [n for n in names if n.endswith(".opf")][0]; opf = z.read(opf_n).decode("utf-8", "replace")
        base = opf_n.rsplit("/", 1)[0] + "/" if "/" in opf_n else ""
        items = dict(re.findall(r'<item\b[^>]*\bid="([^"]+)"[^>]*\bhref="([^"]+)"', opf)); items.update({i: h for h, i in re.findall(r'<item\b[^>]*\bhref="([^"]+)"[^>]*\bid="([^"]+)"', opf)})
        spine = [items[i] for i in re.findall(r'<itemref\b[^>]*\bidref="([^"]+)"', opf) if i in items]
        def txt(n):
            body = re.sub(r"<head\b.*?</head>", " ", z.read(n).decode("utf-8", "replace"), flags=re.S | re.I)   # <title>ch004.xhtml</title> is not reader text
            return html.unescape(re.sub(r"<[^>]+>", " ", body))
        docs = [base + h for h in spine]
        out["epub"] = _norm(" ".join(txt(n) for n in docs if n in names and not n.endswith("nav.xhtml")))
        out["epub_nav"] = _norm(" ".join(txt(n) for n in names if n.endswith("nav.xhtml")))
        out["epub_spine"] = docs
    # -raw: poppler's default reading-order mode DE-HYPHENATES line ends ('AMC-' + 'B21' -> 'AMCB21'), which hid 1 blueprint ID and 1 decision ID
    # in the B21 interior (measured during this batch); -raw keeps the hyphen. A hard hyphen at a line end is then the line break of one token
    # (the interior CSS sets no automatic hyphenation, so every line-end hyphen is a real character) -> rejoin without the break.
    raw = subprocess.run(["pdftotext", "-raw", str(pdf), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout
    out["pdf"] = pdf_text_join(raw)
    return out


def pdf_text_join(raw):
    """Rejoin a token broken after a hard hyphen at a line end, then normalise whitespace."""
    return _norm(re.sub(r"(?<=\w)-[ \t]*\r?\n[ \t\f]*(?=\w)", "-", raw))


def rn_scan_rendered(t, layer):
    front, body = split_front(t); hits = []
    for part, is_front in ((front, True), (body, False)):
        for rule, g, a, b in rn_scan_line(part, is_front):
            hits.append({"layer": layer, "rule": rule, "match": g, "context": part[max(0, a - 70):b + 50]})
    return hits


def series_scan_source(text):
    """Agent B batch-3 check_series_numbering (R1, R2, R3) on the candidate in B's scope (all but the header block and the Provenance section)."""
    lines = text.split('\n'); own = None
    m = re.match(r'\*AI MONEY CODE · ([A-Z \-]+) ·', lines[0]) if lines else None
    if m:
        own = m.group(1).strip().title().replace('Ai ', 'AI ')
    hits, misses, chap, seen = [], [], None, set(); in_header, in_prov = True, False
    for i, ln in enumerate(lines, 1):
        if ln.startswith('# '):
            in_header = False; in_prov = ln.startswith('# Provenance and status')
            mc = re.match(r'# Chapter (\d+)', ln); chap = mc.group(1) if mc else None; seen = set()
        if in_header or in_prov:
            continue
        for rx, rule in ((SN_R1, 'R1'), (SN_R2, 'R2')):
            for mm in rx.finditer(ln):
                hits.append({"layer": "S", "rule": rule, "line": i, "match": mm.group(0), "context": ln[max(0, mm.start() - 60):mm.end() + 60]})
        if chap:
            for sent in re.split(r'(?<=[.!?])\s+', ln):
                for t in SN_TITLES_UNPUBLISHED:
                    if t == own:
                        continue
                    if f'*{t}*' in sent and t not in seen:
                        seen.add(t)
                        if 'planned title' not in sent:
                            misses.append({"layer": "S", "rule": "R3", "line": i, "chapter": chap, "title": t, "sentence": sent[:200]})
    return hits + misses


def gate_reader_numbering(cand_text, reader_md, rrep, texts):
    hs = rn_scan_source(cand_text); hr = rn_scan_reader_md(reader_md)
    he = rn_scan_rendered(texts["epub"], "E") + [h for h in rn_scan_rendered(texts.get("epub_nav", ""), "E-nav") if h["rule"] != "N4"]
    hp = rn_scan_rendered(texts["pdf"], "P")
    keys_left = rrep.get("keys_left_in_reader_markdown") or []; unresolved = sorted(set(rrep.get("unresolved_keys") or []))
    allh = hs + hr + he + hp
    cnt = {L: {r: sum(1 for h in allh if h["layer"] == L and h["rule"] == r) for r in ("N1", "N2", "N3", "N4", "R1", "R2")} for L in ("S", "R", "E", "E-nav", "P")}
    bad = bool(allh) or bool(keys_left) or bool(unresolved)
    return {"result": "FAIL" if bad else "PASS", "counts_by_layer": cnt, "renderer_strips_keys": not keys_left and not unresolved, "keys_left": keys_left[:20], "unresolved_keys": unresolved[:20],
            "hits": allh[:40], "hit_total": len(allh), "rules_from": VENDORED_RULES["check_reader_numbering.py"],
            "detail": "N1 blueprint number (12|21).dd, N2 Chapter/Section/§ + blueprint prefix, N3 Figure/Table/Exhibit/Box + prefix, N4 AMC-B<n> outside front matter; layers S candidate reader scope (+R1/R2), R reader markdown, E EPUB text (spine order; nav: N1-N3), P interior PDF text. FAIL gate in every build mode"}


def gate_series_numbering(cand_text, texts):
    hs = series_scan_source(cand_text); hr = []
    for layer in ("epub", "pdf"):
        for rx, rule in ((SN_R1, 'R1'), (SN_R2, 'R2')):
            for m in rx.finditer(texts[layer]):
                hr.append({"layer": "E" if layer == "epub" else "P", "rule": rule, "match": m.group(0), "context": texts[layer][max(0, m.start() - 70):m.end() + 50]})
    allh = hs + hr
    cnt = {L: {r: sum(1 for h in allh if h["layer"] == L and h["rule"] == r) for r in ("R1", "R2", "R3")} for L in ("S", "E", "P")}
    return {"result": "FAIL" if allh else "PASS", "counts_by_layer": cnt, "hits": allh[:40], "hit_total": len(allh), "rules_from": VENDORED_RULES["check_series_numbering.py"],
            "detail": "R1 'Book N', R2 'Books N' (candidate outside header/provenance, and the rendered EPUB/PDF text), R3 first italic mention of an unpublished series title per chapter carries 'planned title' (candidate). FAIL gate in every build mode"}


def _blocker_result(found, mode):
    return "PASS" if not found else ("FAIL" if mode == "RELEASE" else "FLAG")


def gate_production_residue(reader_md, texts, mode):
    hits = []
    for layer, t in (("R", _norm(reader_md)), ("E", texts["epub"]), ("P", texts["pdf"])):
        for name, rx in RESIDUE_RULES:
            for m in rx.finditer(t):
                hits.append({"layer": layer, "rule": name, "match": m.group(0), "context": t[max(0, m.start() - 90):m.end() + 70]})
    cnt = {L: {n: sum(1 for h in hits if h["layer"] == L and h["rule"] == n) for n, _ in RESIDUE_RULES} for L in ("R", "E", "P")}
    return {"result": _blocker_result(hits, mode), "build_mode": mode, "counts_by_layer": cnt, "hits": hits[:60], "hit_total": len(hits),
            "detail": "reader-visible production residue: '[production:' notes, HC-<n>-<n> ids, '[UNVERIFIED' and '[HUMAN CHECK' markers, the manuscript's working-copy header ('WORKING COPY v…', 'sha256 <hex>'); RELEASE -> FAIL, CANDIDATE -> FLAG (allowed, loudly reported)"}


def legal_sections(md):
    """{heading: text} of the front-matter legal notices in the reader markdown (before the first chapter)."""
    out, cur = {}, None
    for ln in md.split("\n"):
        if ln.startswith("# "):
            if CHAPTER_HEAD_RE.match(ln):
                break
            cur = ln[2:].strip() if LEGAL_HEAD_RE.match(ln) else None
            if cur:
                out[cur] = ""
            continue
        if cur:
            out[cur] += ln + "\n"
    return out


def gate_disclaimer_drafting_notes(reader_md, texts, mode):
    """Measured on the RENDERED front matter (EPUB, PDF; before 'Chapter 1'); the allowed metadata form 'Blueprint ID AMC-B<n>' is masked.
    Each hit is attributed to a legal-notice section of the reader markdown when it occurs there."""
    secs = legal_sections(reader_md); hits = []
    for layer in ("epub", "pdf"):
        front, _ = split_front(texts[layer]); vis = _mask(front, [(m.start(), m.end()) for m in BLUEPRINT_META_RE.finditer(front)])
        for name, rx in DRAFTING_ID_RULES:
            for m in rx.finditer(vis):
                where = [h for h, t in secs.items() if m.group(0) in t]
                hits.append({"layer": "E" if layer == "epub" else "P", "rule": name, "match": m.group(0), "section": " / ".join(where) if where else "front matter (outside the legal notices)", "context": front[max(0, m.start() - 80):m.end() + 60]})
    in_legal = [h for h in hits if h["section"] != "front matter (outside the legal notices)"]
    cnt = {L: {n: sum(1 for h in hits if h["layer"] == L and h["rule"] == n) for n, _ in DRAFTING_ID_RULES} for L in ("E", "P")}
    return {"result": _blocker_result(hits, mode), "build_mode": mode, "legal_sections_found": list(secs), "counts_by_layer": cnt, "hits_in_legal_notices": len(in_legal), "hits": hits[:60], "hit_total": len(hits),
            "detail": "internal blueprint IDs (AMC-B<n>, except the metadata form 'Blueprint ID AMC-B<n>'), file names (*.md/.csv/.json/.py/.txt/.docx/.xlsx/.pdf/.zip/.db) and decision IDs (FD-…) printed in the rendered front matter / legal notices; RELEASE -> FAIL, CANDIDATE -> FLAG"}


# ---- v1.8 generalised production-artifact gate -------------------------------------------------------------------------------------------
PRODUCTION_ARTIFACT_RULES = [
    ("blueprint_id", re.compile(r"\bBlueprint ID\b|\bAMC-B\d{2}\b")),
    ("internal_manuscript_or_item_id", re.compile(r"\b(?:MS|INT|HCT|CIR|RQ)-[0-9A-Fa-f]{12,16}\b|\bMS-[0-9a-f]{16}\b")),
    ("draft_or_editorial_label", re.compile(r"WORKING (?:COPY|TITLE)|AI-DRAFTED|\bUNAPPROVED\b|NOT FOR DISTRIBUTION|NOT FOR KDP UPLOAD|PRODUCTION CANDIDATE|NOT APPROVED FOR PRINT|SUBJECT TO LEGAL REVIEW|NOT FACT-CHECKED|APPROVALS PENDING|\bDRAFT\b(?=\s*[—:-])|TRACEABILITY EDITION")),
    ("internal_path_or_file", re.compile(r"/tmp/|/mnt/|/home/|scratchpad|\bout/[AB]\d?/|\bSWF_00\d_|\b[\w][\w.-]*\.(?:md|csv|json|jsonl|py|db|sqlite)\b", re.I)),
    ("review_marker", re.compile(r"(?i:\[\s*(?:HUMAN\s+CHECK|UNVERIFIED|TODO|TBC|CHECK\b))|\bHC-\d+-\d+\b|\bNOT CHECKED\b|\bNOT REVIEWED\b")),   # upper-case labels only: prose such as 'were not reviewed here' is not a marker
    ("production_instruction", re.compile(r"\[\s*production\s*:|remove before typesetting|not for print|restore figure image", re.I)),
    ("placeholder_text", re.compile(r"\bPLACEHOLDER\b|(?i:\[(?:URL|owner|Add|insert|month year|TBD|name)\b[^\]]*\]|lorem ipsum|copy is a placeholder)|\bTBD\b|\bXXX+\b")),
    ("internal_source_claim_or_decision_id", re.compile(r"\bSRC-(?:RAW-)?[0-9a-f]{12}\b|\bS5[AB]:|\bB\d{2}-CL-\d{4}\b|\bC\d{2}\.\d{2}-(?:NEW-)?\d{2}[a-z]?\b|\bSUB-\d{2}-\d{3}\b|\bFD-[A-Z0-9]+(?:-[A-Z0-9]+)*\b|\bSWF-\d{3}\b|\bPublication sequence\b|\bUNASSIGNED\b|\bcandidate sha256\b"))]
# Documented allowlist: ONLY these reader-facing forms are masked before the rules run. Each entry: (category or '*', regex, reason).
PRODUCTION_ARTIFACT_ALLOWLIST = [
    ("internal_path_or_file", r"https?://\S+", "URLs printed in references / notes are reader-facing citations (a file name inside a URL is part of the citation)"),
    ("internal_path_or_file", r"\bdoi:\s*\S+|\b10\.\d{4,9}/\S+", "DOIs are reader-facing citations"),
    ("*", r"\bAI MONEY CODE(?:™)?", "the series name is reader-facing"),
]


def rendered_texts_full(epub, pdf, cover_pdf=None):
    """All reader-facing rendered text: EVERY EPUB member that is (x)html / opf / ncx (title page and nav included; <head> removed except the OPF
    metadata, which is kept as metadata text), the interior PDF and the cover PDF. No front-matter exemption."""
    out = {"epub_documents": {}, "pdf": "", "cover_pdf": ""}
    with zipfile.ZipFile(epub) as z:
        for n in z.namelist():
            if re.search(r"\.(x?html?|opf|ncx)$", n, re.I):
                raw = z.read(n).decode("utf-8", "replace")
                if not n.endswith(".opf"):
                    raw = re.sub(r"<head\b.*?</head>", " ", raw, flags=re.S | re.I)
                out["epub_documents"][n] = _norm(html.unescape(re.sub(r"<[^>]+>", " ", raw)))
    raw = subprocess.run(["pdftotext", "-raw", str(pdf), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout
    out["pdf"] = pdf_text_join(raw)
    if cover_pdf:
        out["cover_pdf"] = pdf_text_join(subprocess.run(["pdftotext", "-raw", str(cover_pdf), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout)
    return out


def scan_production_artifacts(text, where):
    hits = []
    for cat, rx in PRODUCTION_ARTIFACT_RULES:
        vis = text
        for acat, arx, _why in PRODUCTION_ARTIFACT_ALLOWLIST:
            if acat in ("*", cat):
                vis = re.sub(arx, lambda m: " " * len(m.group(0)), vis)
        for m in rx.finditer(vis):
            hits.append({"where": where, "category": cat, "match": m.group(0), "context": text[max(0, m.start() - 80):m.end() + 60]})
    return hits


def gate_production_artifacts(full, mode):
    hits = []
    for n, t in full["epub_documents"].items():
        hits += scan_production_artifacts(t, f"epub:{n}")
    hits += scan_production_artifacts(full["pdf"], "interior_pdf")
    if full.get("cover_pdf"):
        hits += scan_production_artifacts(full["cover_pdf"], "cover_pdf")
    cats = {}
    for h in hits:
        cats.setdefault(h["category"], 0); cats[h["category"]] += 1
    where = {}
    for h in hits:
        k = h["where"].split(":")[0]; where[k] = where.get(k, 0) + 1
    return {"result": _blocker_result(hits, mode), "build_mode": mode, "by_category": cats, "by_output": where, "hit_total": len(hits), "hits": hits[:80],
            "allowlist": [{"category": c, "regex": r, "reason": w} for c, r, w in PRODUCTION_ARTIFACT_ALLOWLIST],
            "inspected": {"epub_documents": sorted(full["epub_documents"]), "interior_pdf_chars": len(full["pdf"]), "cover_pdf_chars": len(full.get("cover_pdf") or "")},
            "detail": "generalised production-artifact gate on the FINAL rendered EPUB (all documents incl. title page, nav, OPF), interior PDF and cover PDF; no front-matter exemption; RELEASE -> FAIL, CANDIDATE -> FLAG"}


# ---- v1.7 release gates ------------------------------------------------------------------------------------------------------------------
LEFTOVER_KEY_RE = re.compile(r"\[\s*[A-Z]{1,6}-?\d+(?:[.\-][A-Za-z0-9]+)*\s*(?:[;,][^\]\n]{0,80})?\]")
FIG_CAPTION_RE = re.compile(r"^\s*\*{0,2}(?:Figure|Exhibit|Chart)\s+\d+\s*[—–:-]", re.I)
BODY_ID_RULES = [("decision_id", re.compile(r"\bFD-[A-Z0-9]+(?:-[A-Z0-9]+)*\b")), ("programme_id", re.compile(r"\bSWF-\d{3}\b")),
                 ("internal_file_name", re.compile(r"\b[\w][\w.-]*\.(?:md|csv|json|py)\b", re.I))]
LEGAL_BRACKET_RE = re.compile(r"\[[^\]\n]{2,200}\]")
CLEARED = ("PERMISSION_GRANTED", "CLEARED_BY_HUMAN")
UNAPPROVED_ASSET = ("UNAPPROVED_CANDIDATE", "UPSCALED_PROOF_UNAPPROVED", "UNAPPROVED_CONCEPT_REFERENCE")


def gate_leftover_keys(reader_md, texts):
    hits = []
    for layer, t in (("R", _norm(reader_md.replace("\\[", "[").replace("\\]", "]"))), ("E", texts["epub"]), ("P", texts["pdf"])):
        for m in LEFTOVER_KEY_RE.finditer(t):
            hits.append({"layer": layer, "match": m.group(0), "context": t[max(0, m.start() - 70):m.end() + 40]})
    cnt = {L: sum(1 for h in hits if h["layer"] == L) for L in ("R", "E", "P")}
    return {"result": "FAIL" if hits else "PASS", "counts_by_layer": cnt, "hits": hits[:40], "hit_total": len(hits),
            "detail": "any bracketed key-like token ([R1], [C12.08-01], [B05-12], [L09-01] …) left in the rendered output; FAIL gate in every build mode"}


def gate_figure_assets(reader_md, epub, mode):
    lines = reader_md.split("\n"); missing = []; captions = 0
    for i, ln in enumerate(lines):
        if FIG_CAPTION_RE.match(ln):
            captions += 1; win = "\n".join(lines[max(0, i - 3):i + 4])
            if not re.search(r"!\[[^\]]*\]\([^)]+\)|<img\b", win):
                missing.append({"reader_md_line": i + 1, "caption": ln.strip()[:160]})
    try:
        with zipfile.ZipFile(epub) as z:
            imgs = [n for n in z.namelist() if re.search(r"\.(png|jpe?g|gif|svg|webp)$", n, re.I) and "cover" not in n.lower()]
    except Exception:
        imgs = None
    return {"result": _blocker_result(missing, mode), "build_mode": mode, "captions": captions, "captions_without_image": len(missing), "missing": missing[:20], "epub_images": imgs,
            "detail": "every 'Figure N —' caption must have its image (markdown image or <img>) within 3 lines; RELEASE -> FAIL, CANDIDATE -> FLAG"}


def gate_internal_ids_body(texts, mode):
    hits = []
    for layer in ("epub", "pdf"):
        _front, body = split_front(texts[layer])
        for name, rx in BODY_ID_RULES:
            for m in rx.finditer(body):
                hits.append({"layer": "E" if layer == "epub" else "P", "rule": name, "match": m.group(0), "context": body[max(0, m.start() - 70):m.end() + 40]})
    cnt = {L: {n: sum(1 for h in hits if h["layer"] == L and h["rule"] == n) for n, _ in BODY_ID_RULES} for L in ("E", "P")}
    return {"result": _blocker_result(hits, mode), "build_mode": mode, "counts_by_layer": cnt, "hits": hits[:40], "hit_total": len(hits),
            "detail": "decision IDs, SWF programme IDs and internal file names in the rendered body; RELEASE -> FAIL, CANDIDATE -> FLAG"}


ACTIVE_CONTENT_RE = re.compile(r"<\s*(script|iframe|object|embed|form|base)\b|\son[a-z]+\s*=|javascript\s*:|vbscript\s*:|data\s*:\s*text/html", re.I)


def gate_active_content(epub):
    """RC3.3 A10: a reader e-book carries no active content. Every EPUB document is scanned for script/iframe/object/embed/form/base elements,
    on* event handlers and javascript:/vbscript:/data:text/html URLs (e.g. raw HTML passed through from a malicious manuscript). FAIL in BOTH modes."""
    hits = []
    with zipfile.ZipFile(epub) as z:
        for n in z.namelist():
            if re.search(r"\.(x?html?|opf|ncx|svg|xml)$", n, re.I):
                t = z.read(n).decode("utf-8", "replace")
                for m in ACTIVE_CONTENT_RE.finditer(t):
                    hits.append({"where": n, "match": m.group(0)[:60], "context": t[max(0, m.start() - 60):m.end() + 60]})
    return {"result": "FAIL" if hits else "PASS", "hits": hits[:20], "hit_total": len(hits), "detail": "no script, event handler, embedded object or script URL in any EPUB document (both modes)"}


def gate_release_db(db, blueprint_id, cand_sha, cover_sha, mode):
    """The four database release gates. Fail closed: RELEASE without a db, or with a table missing -> FAIL."""
    names = ("manuscript_version", "rights_clearance", "cover_asset_approval", "human_review_signatures")
    if not db:
        r = "FAIL" if mode == "RELEASE" else "NOTE"
        return {n: {"result": r, "detail": "NOT MEASURED: no --release-db given" + (" — RELEASE fails closed" if mode == "RELEASE" else "")} for n in names}
    out = {}; con = sqlite3.connect(f"file:{Path(db).resolve().as_posix()}?mode=ro", uri=True)
    def bad(n, why, **kw):
        out[n] = {"result": _blocker_result([why], mode), "why": why, **kw}
    try:
        tabs = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')")}
        need = {"manuscript_baseline", "rights_record", "asset_intake_detail", "intake_item", "human_check_task", "human_check_result", "human_approval", "actor"}
        if need - tabs:
            return {n: {"result": "FAIL" if mode == "RELEASE" else "FLAG", "why": f"tables missing (fail closed): {sorted(need - tabs)}"} for n in names}
        cols = {r[1] for r in con.execute("PRAGMA table_info(human_approval)")}
        if "created_at" not in cols:   # RC3.3: approvals must carry a time so a later REJECT can void them; an older schema fails closed
            return {n: {"result": "FAIL" if mode == "RELEASE" else "FLAG", "why": "human_approval.created_at missing (fail closed)"} for n in names}
        row = con.execute("SELECT version, status FROM manuscript_baseline WHERE blueprint_id=? AND sha256=?", (blueprint_id, cand_sha)).fetchone()
        base = con.execute("SELECT version FROM manuscript_baseline WHERE blueprint_id=? AND status='BASELINE_WORKING_COPY' ORDER BY at_utc, version", (blueprint_id,)).fetchall()
        if row and row[1] == "BASELINE_WORKING_COPY":
            out["manuscript_version"] = {"result": "PASS", "version": row[0], "baselines": [b[0] for b in base]}
        else:
            bad("manuscript_version", f"candidate sha {cand_sha[:12]}… is " + (f"recorded as {row[0]} with status {row[1]} (not a baseline)" if row else "not a recorded version of " + blueprint_id), baselines=[b[0] for b in base])
        rr = con.execute("""SELECT r.item_type, r.item_ref, r.status, a.kind, a.is_synthetic FROM rights_record r JOIN actor a ON a.actor_id = r.actor_id
                            WHERE r.book_id=? AND NOT EXISTS (SELECT 1 FROM rights_record s WHERE s.supersedes = r.rights_id)""", (blueprint_id,)).fetchall()
        cover_ok = [x for x in rr if x[0] == "COVER_ART" and x[2] in CLEARED and x[3] == "HUMAN" and x[4] == 0]
        open_items = [x for x in rr if x[2] not in CLEARED + ("OWN_WORK_CLAIMED", "PUBLIC_DOMAIN_CLAIMED", "LICENCE_IDENTIFIED", "QUOTATION_EXCEPTION_CLAIMED") or (x[2] in CLEARED and (x[3] != "HUMAN" or x[4]))]
        if cover_ok and not open_items:
            out["rights_clearance"] = {"result": "PASS", "rights_rows": len(rr)}
        else:
            bad("rights_clearance", f"{len(rr)} current rights rows for {blueprint_id}; human-cleared COVER_ART: {len(cover_ok)}; not cleared: {len(open_items)}", rights_rows=len(rr))
        a = con.execute("SELECT d.approval_status, d.asset_class FROM intake_item i JOIN asset_intake_detail d ON d.item_id = i.item_id WHERE i.raw_sha256=?", (cover_sha or "",)).fetchone()
        if not cover_sha:
            bad("cover_asset_approval", "no Kindle cover supplied")
        elif not a:
            bad("cover_asset_approval", f"cover sha {cover_sha[:12]}… is not a registered asset")
        elif a[0] in UNAPPROVED_ASSET or not cover_ok:
            bad("cover_asset_approval", f"cover asset status {a[0]} ({a[1]}); human-cleared COVER_ART rights: {len(cover_ok)}")
        else:
            out["cover_asset_approval"] = {"result": "PASS", "asset_status": a[0]}
        tasks = con.execute("SELECT count(*) FROM human_check_task WHERE book_id=?", (blueprint_id,)).fetchone()[0]
        conf = con.execute("""SELECT count(DISTINCT t.task_id) FROM human_check_task t JOIN human_check_result r ON r.task_id = t.task_id JOIN actor a ON a.actor_id = r.checker_actor_id
                              WHERE t.book_id=? AND r.outcome='CONFIRMED' AND a.kind='HUMAN' AND a.is_synthetic=0""", (blueprint_id,)).fetchone()[0]
        # RC3.3 A11: an approval counts only when it is bound to THIS exact candidate sha (entity_type manuscript_version). A book-level 'release'
        # approval or an approval of an earlier version is never reused, and a later human REJECT of this version or book voids it.
        appr = con.execute("""SELECT count(*) FROM human_approval h JOIN actor a ON a.actor_id = h.actor_id WHERE h.decision='APPROVE' AND h.entity_type='manuscript_version'
                              AND h.entity_id = ? AND a.kind='HUMAN' AND a.is_synthetic=0
                              AND NOT EXISTS (SELECT 1 FROM human_approval r WHERE r.decision='REJECT' AND r.entity_id IN (?, ?) AND r.created_at >= h.created_at)""", (cand_sha, cand_sha, blueprint_id)).fetchone()[0]
        if tasks > 0 and conf == tasks and appr >= 1:
            out["human_review_signatures"] = {"result": "PASS", "tasks": tasks, "confirmed": conf, "approvals": appr}
        else:
            bad("human_review_signatures", f"human checks confirmed {conf}/{tasks}; non-synthetic human approvals of this version/release: {appr}", tasks=tasks, confirmed=conf, approvals=appr)
    except sqlite3.Error as e:   # RC3.3: any database error fails closed instead of aborting the build
        return {n: {"result": "FAIL" if mode == "RELEASE" else "FLAG", "why": f"database error (fail closed): {type(e).__name__}: {e}"} for n in names}
    finally:
        con.close()
    for n in names:
        out[n]["db"] = str(db); out[n]["build_mode"] = mode
    return out


def build(candidate, out_dir, title, author, paper="white", epubcheck_jar=None, manifest=None, title_status="WORKING TITLE (status not supplied)", db=None, categories=None, keywords=None, blueprint_id=None, register=None, subtitle=None, identity=None, kindle_cover=None, candidate_version=None, build_mode="CANDIDATE", release_db=None, trim=None, book_profile=None):
    cand = Path(candidate).resolve(); out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    build_mode = (build_mode or "CANDIDATE").upper()
    if build_mode not in BUILD_MODES:
        raise SystemExit(f"--build-mode must be one of {BUILD_MODES}, not {build_mode!r}")
    # v1.6: frozen-path / frozen-title guard FIRST — before the candidate is read or hashed and before any other guard
    if FROZEN_MARK in str(cand) or FROZEN_MARK in str(Path(candidate)) or any(t in (title or "").lower() for t in FROZEN_TITLES):
        rep = {"pipeline": PIPELINE_VERSION, "built_utc": utc(), "candidate": str(cand), "candidate_sha256": "NOT READ (frozen path or frozen title refused before reading)", "title": title, "build_mode": build_mode,
               "checks": {"working_title_guard": {"result": "FAIL", "detail": "frozen/published volume: refused before the candidate was read"}}, "outputs": {}, "label": "UNAPPROVED CANDIDATE"}
        return _refused(out, rep, build_mode)   # v1.8.1
    ident = None
    if identity:
        bid = blueprint_id or (json.loads(Path(manifest).read_text(encoding="utf-8")).get("book_id") if manifest else None)
        ident, _tbl = load_identity(identity, bid)
        title = title or ident["title"]; author = author or ident["author"]; subtitle = subtitle or ident.get("subtitle")
    subtitle = subtitle or ""
    rep = {"pipeline": PIPELINE_VERSION, "built_utc": utc(), "build_mode": build_mode, "candidate": str(cand), "candidate_sha256": sha(cand), "title": title, "title_status": title_status, "author": author, "subtitle": subtitle, "identity_table": ({"path": str(identity), "sha256": sha(identity), "entry": ident} if identity else None), "paper": paper, "trim": "6x9", "checks": {}, "outputs": {}, "never": "no upload, no KDP account action; the package is for Founder review", "label": "UNAPPROVED CANDIDATE"}
    rep["engine_file"], rep["engine_sha256"] = ENGINE_FILE, ENGINE_SHA256   # v1.8.2 (spiderweb_package v1.1 records its own sha256 the same way)
    # 1a v1.5 author / subtitle identity guard (before anything is built)
    probs = []
    if not author or "PLACEHOLDER" in author.upper():
        probs.append(f"author {author!r} is empty or a PLACEHOLDER")
    if "PLACEHOLDER" in subtitle.upper():
        probs.append(f"subtitle {subtitle!r} is a PLACEHOLDER")
    if ident:
        for k, v in (("title", title), ("author", author), ("subtitle", subtitle)):
            if ident.get(k) and ident[k] != v:
                probs.append(f"{k} {v!r} != identity table {ident[k]!r}")
    rep["checks"]["author_identity"] = {"result": "FAIL" if probs else "PASS", "author": author, "subtitle": subtitle, "problems": probs,
                                        "detail": "author/subtitle present, not PLACEHOLDER, and equal to the identity table when one is given"}
    if probs:
        return _refused(out, rep, build_mode)   # v1.8.1
    # 1b identity binding: the candidate's sha must equal the Factory MANIFEST.json sha and the editorial_handoff row in the canonical db (when given)
    if manifest:
        m = json.loads(Path(manifest).read_text(encoding="utf-8")); same = m.get("sha256") == rep["candidate_sha256"] and m.get("candidate_file") == cand.name
        rep["checks"]["candidate_identity_manifest"] = {"result": "PASS" if same else "FAIL", "manifest": str(manifest), "manifest_sha256": m.get("sha256"), "candidate_version": m.get("candidate_version"), "editorial_status": m.get("editorial_status"), "source_manuscript_id": m.get("source_manuscript_id")}
        rep["factory_manifest"] = {k: m.get(k) for k in ("programme", "book_id", "chapter_id", "canonical_title", "candidate_version", "editorial_status", "created_utc", "words_candidate", "evidence_gaps")}
        if not same:
            return _refused(out, rep, build_mode)   # v1.8.1
    if db:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        rows = con.execute("SELECT queue_entry, imported_manuscript_id, candidate_version, import_status FROM editorial_handoff WHERE candidate_sha256=? ORDER BY CASE import_status WHEN 'INGESTED' THEN 0 ELSE 1 END, queue_entry", (rep["candidate_sha256"],)).fetchall(); con.close()
        row = rows[0] if rows else None
        rep["checks"]["candidate_identity_db"] = {"result": "PASS" if row else "FAIL", "db": str(db), "editorial_handoff": dict(zip(("queue_entry", "imported_manuscript_id", "candidate_version", "import_status"), row)) if row else None,
                                                  "all_rows_with_this_sha": [dict(zip(("queue_entry", "imported_manuscript_id", "candidate_version", "import_status"), x)) for x in rows],
                                                  "detail": f"sha256 of the candidate found in editorial_handoff ({len(rows)} row(s); INGESTED row bound)" if row else "candidate sha256 not registered in the canonical db"}
        if not row:
            return _refused(out, rep, build_mode)   # v1.8.1
    counts = db_counts(db, rep.get("factory_manifest", {}).get("book_id")) if db else None
    blueprint_id = blueprint_id or rep.get("factory_manifest", {}).get("book_id") or "NOT SUPPLIED"
    rep["identifiers"] = {"canonical_blueprint_id": blueprint_id, "publication_sequence_number": "UNASSIGNED", "series_volume_number": "PLACEHOLDER (set at Founder release)", "rule": "Founder ruling 2026-11-05 17:04Z: no series position printed or set until the title passes every gate"}
    rep["db_figures_at_render"] = counts or "NOT MEASURED (no --db given)"
    if FROZEN_MARK in str(cand) or any(t in title.lower() for t in FROZEN_TITLES):
        rep["checks"]["working_title_guard"] = {"result": "FAIL", "detail": "frozen/published volume: refused"}; return _refused(out, rep, build_mode)   # v1.8.1
    rep["checks"]["working_title_guard"] = {"result": "PASS", "detail": "non-frozen working title; path outside the frozen folder"}
    # v1.8.2: the book's print declaration (EXPECTED for trim_size / single_pages_no_bleed / cover_geometry) - read before anything is rendered
    declared = declared_print_spec(book_profile, trim, paper); rep["print_declaration"] = declared
    if candidate_version and not rep.get("factory_manifest", {}).get("candidate_version"):
        rep.setdefault("factory_manifest", {})["candidate_version"] = candidate_version; rep["factory_manifest"]["note"] = "version label from --candidate-version (no Factory MANIFEST: working copy outside the queue)"
    stem = "UNAPPROVED_CANDIDATE_" + re.sub(r"[^A-Za-z0-9]+", "_", title).strip("_")[:60] + "_v" + (rep.get("factory_manifest", {}).get("candidate_version") or "x").lstrip("v") + "_" + rep["candidate_sha256"][:12]
    # 1c v1.4 reader edition: rendered from the candidate at build time; the candidate file itself is never modified
    reg_path = Path(register) if register else find_register(manifest)
    reader_md, rrep = reader_edition(cand.read_text(encoding="utf-8"), load_register(reg_path))
    # v1.5: a title block in the candidate that repeats the metadata title/subtitle/author (first 30 lines) is not rendered twice: the title
    # page is generated from the metadata. (Measured: pandoc 3.1.3 emits a nav/NCX link to a dropped heading id when the first h1 equals the
    # metadata title -> EPUBCheck RSC-012 x2.) Render-time only; the candidate file is never modified.
    lines = reader_md.split("\n"); removed = []
    pats = [re.compile(r"^#\s+" + re.escape(title) + r"\s*$", re.I)] + ([re.compile(r"^##\s+" + re.escape(subtitle) + r"\s*$", re.I)] if subtitle else []) + [re.compile(r"^\*\*" + re.escape(author) + r"\*\*\s*$")]
    for i in range(min(30, len(lines))):
        if any(pt.match(lines[i].strip()) for pt in pats):
            removed.append(lines[i]); lines[i] = ""
    reader_md = "\n".join(lines); rrep["duplicate_title_block_removed"] = removed
    rrep["register"] = str(reg_path) if reg_path else None; rrep["register_sha256"] = sha(reg_path) if reg_path else None; rrep["candidate_sha256"] = rep["candidate_sha256"]
    reader_src = out / f"{stem}_READER_EDITION_SOURCE.md"; reader_src.write_text(reader_md, encoding="utf-8")
    (out / f"{stem}_READER_EDITION_REPORT.json").write_text(json.dumps(rrep, indent=1, ensure_ascii=False), encoding="utf-8")
    rep["reader_edition"] = {k: rrep.get(k) for k in ("register", "register_sha256", "notes_total", "removed_without_note_count", "dropped_sections", "comments_removed", "markers_removed_outside_comments", "keys_left_in_reader_markdown", "markers_left_in_reader_markdown")}
    rep["reader_edition"]["unresolved_keys"] = sorted(set(rrep["unresolved_keys"]))
    rep["reader_edition"]["duplicate_title_block_removed"] = rrep.get("duplicate_title_block_removed")
    hc = HC_MARKER_RE.findall(reader_md)   # v1.6: '[HUMAN CHECK …]' counted too
    rep["checks"]["human_check_markers_visible"] = {"result": "NOTE" if hc else "PASS", "count": len(hc), "examples": hc[:5],
                                                    "detail": "Factory/Agent-B markers that must be resolved by a human before typesetting; left visible on purpose (never silently removed)"}
    rep["outputs"]["reader_edition_source_md"] = {"path": str(reader_src), "sha256": sha(reader_src), "note": "derived render input (not a manuscript version); bound to candidate_sha256"}
    # 2 EPUB (reader edition)
    epub = out / f"{stem}.epub"
    subprocess.run(["pandoc", str(reader_src), "-f", "gfm", "-t", "epub3", "-o", str(epub), "--metadata", f"title={title}", "--metadata", f"author={author}", *(["--metadata", f"subtitle={subtitle}"] if subtitle else []), "--metadata", "lang=en-GB", "--toc", "--toc-depth=2"], check=True, capture_output=True)
    rep["outputs"]["epub"] = {"path": str(epub), "sha256": sha(epub), "bytes": epub.stat().st_size, "format": "EPUB3 (pandoc 3.1.3, nav document)", "kdp_epub_version_requirement": "NOT STATED on the KDP pages read 2026-11-05"}
    rep["checks"]["epub3_nav_document"] = epub_nav_check(epub)
    rep["checks"]["epubcheck"] = epubcheck(epubcheck_jar, epub)
    rep["checks"]["kindle_previewer"] = {"result": "UNAVAILABLE", "detail": "Kindle Previewer not available in this environment; manual step before any upload"}
    # 3 interior with mirrored margins per band (measure, rebuild if band changes)
    body = md_to_html(reader_src, title, author); inside, band = MARGIN_BANDS[1][2], "151-300 (initial assumption)"; pages = None
    for attempt in range(3):
        pdf = out / f"{stem}_INTERIOR_6x9.pdf"; render_pdf(interior_html(body, title, author, inside, OUTSIDE_MIN + 0.125, blueprint_id, subtitle=subtitle, release=(build_mode == "RELEASE")), pdf)
        pages, sizes = pdf_pages(pdf); m, band_now = band_for(pages)
        if m is None:
            rep["checks"]["page_count_band"] = {"result": "FAIL", "pages": pages, "detail": "outside KDP 24-828 pages"}; break
        if abs(m - inside) < 1e-9:
            rep["checks"]["page_count_band"] = {"result": "PASS", "pages": pages, "band": band_now, "inside_margin_in": m, "outside_margin_in": OUTSIDE_MIN + 0.125, "top_bottom_in": TOP_BOTTOM, "attempts": attempt + 1}; break
        inside = m
    if "page_count_band" not in rep["checks"]:   # RT01 SERIOUS-11 (r3): three renders without a settled inside margin are a verdict (FAIL), never a missing key
        rep["checks"]["page_count_band"] = {"result": "FAIL", "pages": pages, "detail": "the inside margin did not settle in 3 renders: the page count kept moving between margin bands", "attempts": 3}
    fonts, missing, type3 = pdf_fonts_embedded(pdf)
    rep["outputs"]["interior_pdf"] = {"path": str(pdf), "sha256": sha(pdf), "bytes": pdf.stat().st_size, "pages": pages, "page_size_pt": sizes[0] if sizes else None}
    rep["checks"]["trim_size"] = gate_trim_size(pdf, declared)   # v1.8.2 (v1.8.1: first 3 pages against the literal 432 x 648 pt)
    rep["checks"]["fonts_embedded"] = {"result": "PASS" if fonts and not missing else ("FAIL" if missing else "UNAVAILABLE"), "fonts": fonts[:12], "not_embedded": missing, "type3_glyph_procedure_fonts": sorted(type3)}
    if type3:
        rep["checks"]["glyph_fallback_fonts"] = {"result": "NOTE", "detail": "Chromium drew these characters from a fallback family because the interior font lacks the glyph; embedded as Type3 glyph procedures (self-contained, prints) — the typesetter should choose a body font that covers them or replace the characters",
                                                "fonts": {k: {"family": v["family"], "pages": v["pages"], "chars": v["chars"]} for k, v in type3.items()}}
    rep["checks"]["reader_text_clean"] = reader_text_clean(epub, pdf)
    # v1.6 gates measured on the RENDERED reader edition (EPUB + interior PDF) plus the candidate and the reader markdown
    try:
        texts = rendered_texts(epub, pdf); cand_text = cand.read_text(encoding="utf-8")
        rep["checks"]["reader_numbering"] = gate_reader_numbering(cand_text, reader_md, rrep, texts)
        rep["checks"]["series_numbering"] = gate_series_numbering(cand_text, texts)
        rep["checks"]["production_residue"] = gate_production_residue(reader_md, texts, build_mode)
        rep["checks"]["disclaimer_drafting_notes"] = gate_disclaimer_drafting_notes(reader_md, texts, build_mode)
        rep["checks"]["leftover_bracket_keys"] = gate_leftover_keys(reader_md, texts)
        rep["checks"]["figure_assets"] = gate_figure_assets(reader_md, epub, build_mode)
        rep["checks"]["internal_identifiers_body"] = gate_internal_ids_body(texts, build_mode)
    except Exception as e:   # a gate that cannot measure is a FAIL, never a silent PASS
        for k in ("reader_numbering", "series_numbering", "production_residue", "disclaimer_drafting_notes", "leftover_bracket_keys", "figure_assets", "internal_identifiers_body"):
            rep["checks"].setdefault(k, {"result": "FAIL", "detail": f"gate could not measure the rendered output: {type(e).__name__}: {e}"})
    rep["checks"]["reader_notes_quality"] = {"result": "NOTE", "notes_total": rrep["notes_total"], "completed_from_candidate_references": sorted(set(rrep.get("notes_completed_from_references", []))),
        "possibly_truncated_register_text": sorted(set(rrep.get("notes_possibly_truncated", []))), "notes_reading_hypothetical": sorted(set(rrep.get("hypothetical_notes", []))),
        "removed_without_note": rrep["removed_without_note_count"], "detail": "note text = register cited_source_as_written; inherited register rows cut at ~160 chars are completed from the candidate's own References entries; rows whose source is 'Hypothetical' but whose level is not NOT_APPLICABLE_* still get a note (the Factory should relabel them NOT_APPLICABLE_ILLUSTRATIVE); citation style is a Founder decision"}
    # traceability edition (the v1.3 render of the unmodified candidate, keys and apparatus visible) — separate, clearly named files
    tepub = out / f"{stem}_TRACEABILITY.epub"
    subprocess.run(["pandoc", str(cand), "-f", "gfm", "-t", "epub3", "-o", str(tepub), "--metadata", f"title={title} (TRACEABILITY EDITION)", "--metadata", f"author={author}", *(["--metadata", f"subtitle={subtitle}"] if subtitle else []), "--metadata", "lang=en-GB", "--toc", "--toc-depth=2"], check=True, capture_output=True)
    tpdf = out / f"{stem}_TRACEABILITY_INTERIOR_6x9.pdf"; render_pdf(interior_html(md_to_html(cand, title, author), title + " (TRACEABILITY EDITION)", author, inside, OUTSIDE_MIN + 0.125, blueprint_id, subtitle=subtitle), tpdf)
    tpages, _ = pdf_pages(tpdf)
    rep["outputs"]["traceability_epub"] = {"path": str(tepub), "sha256": sha(tepub), "bytes": tepub.stat().st_size, "note": "editorial traceability only; never for upload"}
    rep["outputs"]["traceability_interior_pdf"] = {"path": str(tpdf), "sha256": sha(tpdf), "bytes": tpdf.stat().st_size, "pages": tpages, "note": "editorial traceability only; never for upload"}
    rep["checks"]["epubcheck_traceability"] = epubcheck(epubcheck_jar, tepub)
    rep["checks"]["single_pages_no_bleed"] = gate_single_pages_no_bleed(pdf, declared)   # v1.8.2 (v1.8.1: the literal result PASS)
    rep["checks"]["hardcover_page_range_75_550"] = {"result": "PASS" if pages and 75 <= pages <= 550 else "FAIL", "pages": pages}
    rep["checks"]["spine_text_allowed_ge_79"] = {"result": "PASS" if pages and pages >= 79 else "FAIL", "pages": pages, "detail": "spine text omitted when below 79 pages"}
    # 4 paperback cover from the MEASURED page count
    spine = round(pages * SPINE_FACTOR[paper], 4); width = round(BLEED + 6 + spine + 6 + BLEED, 4); height = round(BLEED + 9 + BLEED, 4)
    cover = out / f"{stem}_PAPERBACK_COVER_{pages}pp_{paper}.pdf"; render_pdf(cover_html(title, author, pages, spine, width, height, rep["candidate_sha256"], subtitle=subtitle), cover, width=f"{width}in", height=f"{height}in")
    cp, csz = pdf_pages(cover)
    rep["outputs"]["paperback_cover_pdf"] = {"path": str(cover), "sha256": sha(cover), "bytes": cover.stat().st_size, "pages_in_file": cp, "size_pt": csz[0], "spine_in": spine, "width_in": width, "height_in": height, "formula": f"0.125 + 6 + {pages} x {SPINE_FACTOR[paper]} + 6 + 0.125; height 0.125 + 9 + 0.125", "bound_to_interior_sha256": rep["outputs"]["interior_pdf"]["sha256"]}
    rep["checks"]["cover_geometry"] = gate_cover_geometry(cover, pdf, declared)   # v1.8.2 (v1.8.1: measured size against the width/height it was rendered at)
    dw, dh = csz[0][0] - width * 72, csz[0][1] - height * 72
    if abs(dw) > 0.005 or abs(dh) > 0.005:
        rep["checks"]["cover_page_size_rounding"] = {"result": "NOTE", "measured_pt": csz[0], "formula_pt": (round(width * 72, 4), round(height * 72, 4)), "delta_pt": (round(dw, 4), round(dh, 4)), "delta_in": (round(dw / 72, 5), round(dh / 72, 5)),
                                                     "cause": f"Chromium's print path quantises the paper size: the measured width {csz[0][0]:.4f} pt = {csz[0][0] / 72 * 300:.2f}/300 in, i.e. a whole 1/300-inch device unit, after an apparent whole-point rounding of the requested {width * 72:.4f} pt (observed on both packages: 899.51 -> 900.00 pt; 901.45 -> 900.96 pt). Chromium-internal; mechanism not verified beyond these measurements",
                                                     "consequence": "KDP states no tolerance on the pages read 2026-11-05; the placeholder cover proves the layout geometry only — the final cover art must be produced at the exact formula size (width_in x height_in above) by the cover tool, or KDP's template used; NOTE, not a defect of the interior or the formula"}
    else:
        rep["checks"]["cover_page_size_rounding"] = {"result": "PASS", "measured_pt": csz[0], "formula_pt": (round(width * 72, 4), round(height * 72, 4)), "detail": "measured page size equals the formula within 0.005 pt"}
    # v1.3 series-position guard, measured on the produced title, cover HTML/title page and EPUB OPF
    with zipfile.ZipFile(epub) as z:
        opf_txt = "".join(z.read(n).decode("utf-8", "replace") for n in z.namelist() if n.endswith(".opf"))
    hits = {"title": SERIES_POS_RE.findall(title), "cover_html": SERIES_POS_RE.findall(cover_html(title, author, pages, spine, width, height, rep["candidate_sha256"], subtitle=subtitle)),
            "title_page_html": SERIES_POS_RE.findall(interior_html("", title, author, inside, OUTSIDE_MIN + 0.125, blueprint_id, subtitle=subtitle)), "opf_series_markup": OPF_SERIES_RE.findall(opf_txt),
            "candidate_header_block": [m.group(0) for m in HEADER_SERIES_RE.finditer("\n".join(cand.read_text(encoding="utf-8", errors="replace").splitlines()[:60]))]}
    rep["checks"]["series_position_guard"] = {"result": "FAIL" if any(hits.values()) else "PASS", "hits": hits, "detail": "no Book/Volume N in title, cover or title page; no 'Book N of' in the candidate's header block (first 60 lines, printed on the interior); no belongs-to-collection/group-position/calibre:series in the OPF. A candidate_header_block hit is a Factory text fix — the pipeline never edits the candidate"}
    bn = SERIES_POS_RE.findall(reader_md)
    from collections import Counter
    rep["checks"]["reader_facing_book_n_mentions"] = {"result": "NOTE", "count": len(bn), "distinct": dict(Counter(" ".join(x) for x in bn).most_common(15)), "detail": "blueprint identity per the ruling (e.g. Book 12 = blueprint AMC-B12); where reader-facing text means a RELEASE position the Founder decides the wording; the pipeline never renumbers"}
    rep["checks"]["cover_dpi_cmyk"] = {"result": "UNAVAILABLE", "detail": "vector/text cover rendered by Chromium (RGB); KDP's 300 DPI / CMYK image rule is checkable only on raster artwork, none is embedded"}
    rep["outputs"]["hardcover_cover_pdf"] = {"result": "UNAVAILABLE", "detail": "hardcover spine factor NOT STATED on the KDP pages read 2026-11-05; use KDP's cover calculator/template; not produced"}
    # 5 metadata + manifest
    meta = {"label": "UNAPPROVED CANDIDATE — NOT FOR UPLOAD", "title": title, "title_status": title_status, "canonical_blueprint_id": blueprint_id, "publication_sequence_number": "UNASSIGNED", "series": {"volume_number": "PLACEHOLDER — set at Founder release", "status": "no series position set in the EPUB/OPF, cover, title page or running heads (Founder ruling 2026-11-05 17:04Z)"}, "subtitle": {"value": subtitle or None, "status": (ident or {}).get("subtitle_status", "SUPPLIED ON THE COMMAND LINE (status not recorded)") if subtitle else "NONE"}, "author": {"value": author, "status": (ident or {}).get("author_status", "SUPPLIED ON THE COMMAND LINE (status not recorded)")}, "imprint": {"value": None, "status": "OPEN — Founder decides the imprint/publisher line"},
            "isbn": {"value": None, "status": "PLACEHOLDER — not assigned; KDP free ISBN or Founder's own ISBN to be decided"}, "language": "en-GB", "edition": rep.get("factory_manifest", {}).get("candidate_version"),
            "editorial_status": "AI-DRAFTED UNAPPROVED EDITORIAL CANDIDATE", "candidate_sha256": rep["candidate_sha256"], "interior_sha256": rep["outputs"]["interior_pdf"]["sha256"], "cover_sha256": rep["outputs"]["paperback_cover_pdf"]["sha256"], "epub_sha256": rep["outputs"]["epub"]["sha256"],
            "trim": "6 x 9 in", "paper": paper, "pages_measured": pages, "spine_in": spine, "words_candidate": rep.get("factory_manifest", {}).get("words_candidate"),
            "categories": {"status": "PROPOSED (Founder confirms; KDP browse categories are chosen at upload)", "values": categories or []},
            "keywords": {"status": "PROPOSED (max 7 at KDP; Founder confirms)", "values": keywords or []},
            "description": {"status": "NOT WRITTEN — back-cover/listing copy requires approved claims; none exist"},
            "price": "NOT SET", "territories": "NOT SET", "ai_disclosure": "Founder entry at the submission screen (NOT answered here); the text is AI-drafted", "built_utc": rep["built_utc"]}
    checklist = f"""# KDP UPLOAD CHECKLIST — {title} ({title_status}) — UNAPPROVED CANDIDATE, NOT AN UPLOAD

Package built {rep['built_utc']} from candidate sha256 {rep['candidate_sha256']} (Factory version {meta['edition']}). Nothing here has been uploaded, and
nothing may be until every box below is ticked by a human. Figures in brackets are measured on this package.

- [ ] Founder approval of the candidate text — NONE EXISTS ({f"{counts['human_approval_non_synthetic']} non-synthetic human approvals of any kind in the canonical db ({counts['human_approval_rows_total']} rows in total, the rest synthetic test actors); {counts['sources_human_reviewed']} of {counts['sources_total']} sources human-reviewed; {counts['governance_outcomes']} governance outcomes — read from {counts['db']} at {counts['read_utc']}" if counts else "approval and source-review counts NOT MEASURED: no --db given"}; see the Factory's FOUNDER_DECISIONS_NEEDED file in the queue entry)
- [ ] Specialist/editorial review of the OPEN editorial review items in the canonical db ({f"{counts['open_editorial_items_this_book']} OPEN EDITORIAL items for {rep.get('factory_manifest', {}).get('book_id')}; all OPEN items by queue: {counts['open_review_items_total_by_queue']}" if counts else "count NOT MEASURED: no --db given"}); evidence gaps listed in the Factory manifest resolved or accepted
- [ ] Rights adviser pass on quotations (RESTRICTED_COPYRIGHT sources; gate G5)
- [ ] Title decision: {title_status}
- [ ] Publication sequence number: UNASSIGNED (canonical blueprint ID {blueprint_id}); series volume PLACEHOLDER — assigned at Founder release only after every gate passes; series-position guard [{rep['checks']['series_position_guard']['result']}]
- [ ] Author: "{author}" ({(ident or {}).get("author_status", "status not recorded")}); subtitle: "{subtitle or 'NONE'}"; imprint/publisher line OPEN
- [ ] ISBN: KDP-assigned or own (PLACEHOLDER now)
- [ ] Categories and up to 7 keywords confirmed (PROPOSED list in the metadata JSON)
- [ ] Listing description written from approved claims only (NOT WRITTEN)
- [ ] Interior PDF: {pages} pages, 6 x 9 in (declared {declared['trim_in'][0]:g} x {declared['trim_in'][1]:g} in, {declared['paper']}; trim_size [{rep['checks']['trim_size']['result']}]), inside margin {rep['checks']['page_count_band'].get('inside_margin_in')} in for the {rep['checks']['page_count_band'].get('band')} band, fonts embedded [{rep['checks']['fonts_embedded']['result']}], single pages, no bleed [{rep['checks']['single_pages_no_bleed']['result']}] — re-check in KDP's previewer after upload
- [ ] Paperback cover: full wrap {width} x {height} in for {pages} pages on {paper} paper (spine {spine} in) — PLACEHOLDER layout, no artwork; replace with approved cover art of the SAME geometry; KDP adds a barcode in the white 2 x 1.2 in box if none is supplied. NOTE: the placeholder PDF measures {csz[0][0]:.2f} x {csz[0][1]:.2f} pt against the formula {width * 72:.2f} x {height * 72:.2f} pt (Chromium whole-pixel page size, see PREFLIGHT cover_page_size_rounding [{rep['checks']['cover_page_size_rounding']['result']}]); produce the final cover at the exact formula size
- [ ] Hardcover (eligible: {rep['checks']['hardcover_page_range_75_550']['result']} for 75-550 pages): cover NOT PRODUCED — spine factor NOT STATED on the KDP pages read 2026-11-05; use KDP's cover calculator/template
- [ ] Kindle eBook: EPUB3 with navigation document [{rep['checks']['epub3_nav_document']['result']}]; EPUBCheck [{rep['checks']['epubcheck']['result']}]; Kindle Previewer validation UNAVAILABLE here — run it manually; marketing cover image 2560 x 1600 px NOT PRODUCED
- [ ] Upload ONLY the reader-edition files (no _TRACEABILITY file is ever uploaded); reader_text_clean [{rep['checks']['reader_text_clean']['result']}]; {rep['reader_edition']['notes_total']} endnotes from the evidence register (citation style still a Founder decision)
- [ ] v1.6 rendered-output gates (build mode {build_mode}): reader_numbering [{rep['checks']['reader_numbering']['result']}], series_numbering [{rep['checks']['series_numbering']['result']}], production_residue [{rep['checks']['production_residue']['result']}: {rep['checks']['production_residue'].get('hit_total', '?')} hits], disclaimer_drafting_notes [{rep['checks']['disclaimer_drafting_notes']['result']}: {rep['checks']['disclaimer_drafting_notes'].get('hit_total', '?')} hits] — FLAG = RELEASE BLOCKER (allowed only in a CANDIDATE build); every FLAG must be PASS in a RELEASE-mode build before any upload
- [ ] AI-generated content disclosure answered at the submission screen (the text is AI-drafted)
- [ ] Price, territories, royalty plan
- [ ] Re-verify KDP specifications on the upload date (W4/work/KDP_SPECIFICATIONS_VERIFIED_2026-11-05.md is a 2026-11-05 snapshot)
- [ ] SHA256_MANIFEST.txt of this package re-verified immediately before upload (interior sha <-> cover sha <-> page count binding)
"""
    (out / f"{stem}_KDP_UPLOAD_CHECKLIST.md").write_text(checklist, encoding="utf-8"); rep["outputs"]["kdp_upload_checklist_md"] = {"path": str(out / f"{stem}_KDP_UPLOAD_CHECKLIST.md")}
    (out / f"{stem}_METADATA.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    rep["outputs"]["metadata_json"] = {"path": str(out / f"{stem}_METADATA.json"), "sha256": sha(out / f"{stem}_METADATA.json")}
    if kindle_cover:
        kc = Path(kindle_cover); up = "UPSCALED_PROOF" in kc.name.upper()
        dstc = out / f"{stem}_KINDLE_COVER_CANDIDATE_{'NO-BADGE' if 'NO-BADGE' in kc.name else 'WITH-BADGE' if 'WITH-BADGE' in kc.name else 'IMAGE'}{'_UPSCALED_PROOF' if up else ''}_UNAPPROVED.jpg"
        shutil.copyfile(kc, dstc)
        try:
            from PIL import Image
            im = Image.open(dstc); ok = im.format == "JPEG" and im.mode == "RGB" and im.size == (1600, 2560); info = {"format": im.format, "mode": im.mode, "size": list(im.size)}; im.close()   # v1.8.1: release the file so quarantine can move it on Windows (WinError 32)
        except Exception as e:
            ok = False; info = {"error": f"{type(e).__name__}: {e}"}
        rep["outputs"]["kindle_cover_jpg"] = {"path": str(dstc), "sha256": sha(dstc), "source": str(kc), "source_sha256": sha(kc), **info, "status": "UNAPPROVED CANDIDATE cover image (art enlarged from a 756x1024 proof; not native high-res)"}
        rep["checks"]["kindle_cover_image"] = {"result": "PASS" if ok else "FAIL", **info, "detail": "KDP e-book cover ideal 1600 x 2560 px, JPEG, RGB (KDP spec snapshot 2026-11-05)"}
        meta["kindle_cover"] = {"file": dstc.name, "sha256": sha(dstc), "source_file": kc.name, "status": ("UPSCALED PROOF — UNAPPROVED CANDIDATE; source art 768x1024 enlarged; final artwork production BLOCKED" if up else "UNAPPROVED CANDIDATE")}
        (out / f"{stem}_METADATA.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
        rep["outputs"]["metadata_json"] = {"path": str(out / f"{stem}_METADATA.json"), "sha256": sha(out / f"{stem}_METADATA.json")}
    try:   # v1.8: generalised production-artifact gate on the final rendered files (EPUB incl. title page / nav / OPF, interior PDF, cover PDF)
        rep["checks"]["production_artifacts"] = gate_production_artifacts(rendered_texts_full(epub, pdf, cover), build_mode)
    except Exception as e:
        rep["checks"]["production_artifacts"] = {"result": "FAIL", "detail": f"gate could not measure the rendered output: {type(e).__name__}: {e}"}
    try:   # RC3.3: active content (script / handlers / embedded objects) in the EPUB
        rep["checks"]["active_content"] = gate_active_content(epub)
    except Exception as e:
        rep["checks"]["active_content"] = {"result": "FAIL", "detail": f"gate could not read the EPUB: {type(e).__name__}: {e}"}
    for k, v in gate_release_db(release_db, blueprint_id, rep["candidate_sha256"], (rep["outputs"].get("kindle_cover_jpg") or {}).get("sha256"), build_mode).items():
        rep["checks"][k] = v
    rep["checks"]["no_placeholder_author"] = placeholder_author_scan(out, (("PREFLIGHT (in memory)", json.dumps(rep, ensure_ascii=False)),))
    fails = [k for k, v in rep["checks"].items() if v.get("result") == "FAIL"]; unav = [k for k, v in rep["checks"].items() if v.get("result") == "UNAVAILABLE"]
    notes = [k for k, v in rep["checks"].items() if v.get("result") == "NOTE"]
    flags = [k for k, v in rep["checks"].items() if v.get("result") == "FLAG"]
    rep["preflight"] = release_verdict(rep["checks"], build_mode)   # v1.8.1 (v1.7.1): single decision point (v1.8 computed FAIL / PARTIAL here)
    (out / "PREFLIGHT.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    pre = [f"# UNAPPROVED CANDIDATE production package — {title} ({title_status}); built {rep['built_utc']}; never an upload",
           f"# BINDING candidate_sha256={rep['candidate_sha256']} interior_sha256={rep['outputs']['interior_pdf']['sha256']} pages={pages} cover_sha256={rep['outputs']['paperback_cover_pdf']['sha256']} spine_in={spine} paper={paper} epub_sha256={rep['outputs']['epub']['sha256']}",
           "# Verify: sha256sum -c SHA256_MANIFEST.txt (comment lines are ignored)"]
    rep["outputs"]["kdp_upload_checklist_md"]["sha256"] = sha(out / f"{stem}_KDP_UPLOAD_CHECKLIST.md")
    report_md = ["# PREFLIGHT REPORT — UNAPPROVED CANDIDATE — " + title, "", f"Built {rep['built_utc']} ({PIPELINE_VERSION}, build mode **{build_mode}**); candidate sha256 `{rep['candidate_sha256']}`; overall **{rep['preflight']['overall']}** (UNAVAILABLE is never PASS)."]
    if flags:
        report_md += ["", f"> **RELEASE BLOCKERS FLAGGED ({len(flags)}): {', '.join(flags)}.** Allowed only because this is a CANDIDATE build; a RELEASE-mode build FAILs on them. "
                      + "; ".join(f"{k}: {rep['checks'][k].get('hit_total', '?')} hit(s), e.g. " + " | ".join(repr(h.get('match')) for h in rep['checks'][k].get('hits', [])[:4]) for k in flags)]
    report_md += ["", "| Check | Result | Measured detail |", "| --- | --- | --- |"]
    for k, v in rep["checks"].items():
        d = {kk: vv for kk, vv in v.items() if kk != "result"}; report_md.append(f"| {k} | {v.get('result')} | {json.dumps(d, ensure_ascii=False)[:300]} |")
    report_md += ["", "| Output | sha256 | Detail |", "| --- | --- | --- |"]
    for k, v in rep["outputs"].items():
        report_md.append(f"| {k} | {v.get('sha256', v.get('result', ''))} | {json.dumps({kk: vv for kk, vv in v.items() if kk not in ('sha256', 'path')}, ensure_ascii=False)[:300]} |")
    (out / "PREFLIGHT_REPORT.md").write_text("\n".join(report_md) + "\n", encoding="utf-8")
    lines = [f"{sha(p)}  {p.name}" for p in sorted(out.iterdir()) if p.is_file() and p.name != "SHA256_MANIFEST.txt"]
    (out / "SHA256_MANIFEST.txt").write_text("\n".join(pre + lines) + "\n", encoding="utf-8")
    # v1.5 final pass: re-scan the COMPLETE package (incl. PREFLIGHT files and manifest written above); a hit flips the result to FAIL
    final = placeholder_author_scan(out)
    if final["result"] == "FAIL":
        rep["checks"]["no_placeholder_author"] = final; rep["preflight"] = release_verdict(rep["checks"], build_mode)   # v1.8.1 (v1.7.1): re-decided, never patched by hand
        (out / "PREFLIGHT.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    rep["checks"]["no_placeholder_author"]["final_pass_over_complete_package"] = final["result"]
    # v1.8.1 (v1.7.1): re-derive the verdict from the final check results; a status that disagrees is a defect, and RELEASE-READY is impossible while a mandatory gate is not PASS
    again = release_verdict(rep["checks"], build_mode)
    if again["release_status"] != rep["preflight"]["release_status"] or (rep["preflight"]["release_status"] == "RELEASE-READY" and again["mandatory_not_pass"]):
        rep["preflight"] = again; (out / "PREFLIGHT.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    if rep["preflight"]["exit_code"] != 0:   # v1.8.1: every non-zero verdict (RELEASE BLOCKED, CANDIDATE FAILED) is quarantined
        quarantine_blocked(out, rep)
    return rep


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("candidate"); ap.add_argument("out_dir"); ap.add_argument("--title"); ap.add_argument("--author"); ap.add_argument("--subtitle"); ap.add_argument("--identity"); ap.add_argument("--kindle-cover"); ap.add_argument("--candidate-version"); ap.add_argument("--paper", default="white", choices=sorted(SPINE_FACTOR)); ap.add_argument("--epubcheck")
    ap.add_argument("--manifest"); ap.add_argument("--title-status", default="WORKING TITLE (status not supplied)"); ap.add_argument("--db"); ap.add_argument("--categories", nargs="*", default=[]); ap.add_argument("--keywords", nargs="*", default=[]); ap.add_argument("--blueprint-id"); ap.add_argument("--register")
    ap.add_argument("--release-db", help="v1.7: database for the release gates (read-only); RELEASE without it fails closed")
    ap.add_argument("--build-mode", default="CANDIDATE", choices=BUILD_MODES, help="CANDIDATE (default): release blockers are FLAGged; RELEASE: they FAIL. Neither approves or uploads anything.")
    ap.add_argument("--trim", help="v1.8.2: the book's declared trim WIDTHxHEIGHT in inches (e.g. 6x9); EXPECTED for the geometry gates; default: the store default 6x9")
    ap.add_argument("--book-profile", help="v1.8.2: the book's profile JSON (the same file spiderweb_package.py reads); its trim_in / paper / bleed are the declaration the geometry gates measure against")
    a = ap.parse_args(); r = build(a.candidate, a.out_dir, a.title, a.author, a.paper, a.epubcheck, a.manifest, a.title_status, a.db, a.categories, a.keywords, a.blueprint_id, a.register, a.subtitle, a.identity, a.kindle_cover, a.candidate_version, a.build_mode, a.release_db, a.trim, a.book_profile)
    pf = r.get("preflight") or release_verdict(r.get("checks", {}), a.build_mode)   # v1.8.1 (v1.7.1)
    print(json.dumps({"preflight": pf, "checks": {k: v.get("result") for k, v in r["checks"].items()}, "outputs": {k: (v.get("sha256", v.get("result")) or "")[:16] for k, v in r["outputs"].items()}, "pages": r["outputs"].get("interior_pdf", {}).get("pages")}, indent=1))
    # v1.8.1 (v1.7.1): the status is printed explicitly and the exit code is honest
    if pf["release_status"] == "BLOCKED":
        print(f"RELEASE STATUS: BLOCKED — NOT FOR UPLOAD — mandatory gates not PASS: {pf['mandatory_not_pass']} — outputs in {Path(a.out_dir) / BLOCKED_DIR} — exit {EXIT_BLOCKED}")
    elif pf["release_status"] == "RELEASE-READY":
        print(f"RELEASE STATUS: RELEASE-READY — all {len(pf['mandatory_gates'])} mandatory gates PASS — not an approval, not an upload — manual checks still UNAVAILABLE: {pf['manual_checks_unavailable']} — exit 0")
    elif pf["release_status"] == "FAILED":   # v1.8.1
        print(f"BUILD STATUS: FAILED — CANDIDATE WITH {len(pf['fail'])} FAILED CHECK(S): {pf['fail']} — NOT FOR UPLOAD — outputs in {Path(a.out_dir) / BLOCKED_DIR} — exit {EXIT_FAILED}")
    else:
        print(f"BUILD STATUS: CANDIDATE — NOT FOR RELEASE — {len(pf['release_blockers'])} release blocker(s) flagged, {len(pf['fail'])} failed check(s) — exit 0")
    sys.exit(pf["exit_code"])
