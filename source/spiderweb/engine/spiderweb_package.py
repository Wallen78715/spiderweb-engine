#!/usr/bin/env python3
"""Spiderweb package verifier v1.0 (10 Dec 2026) — for a book whose files are ALREADY TYPESET (interior PDF, cover PDFs, EPUB, Kindle cover,
KDP metadata). It measures every file against KDP's print and e-book rules and the book's own metadata, then assembles an upload set for each
format that passes. It NEVER uploads, sends, publishes or shares anything: this process refuses every network connection, and nothing here
talks to KDP. It never edits a book file: every output is a byte-identical copy whose sha256 is checked against the source.

    C:\\Python315\\python.exe spiderweb_package.py <book profile .json> <new output folder> [--build-mode RELEASE|CANDIDATE]

Fail-closed rules (the same as the canonical build engine publish_pipeline v1.8.1 / v1.7.1 release_verdict):
  * every check returns PASS, FAIL, UNAVAILABLE (could not measure) or NOTE (information only, never decides anything);
  * RELEASE (default): a format is READY only when EVERY mandatory check of that format is exactly PASS — UNAVAILABLE is never PASS;
    otherwise the format is BLOCKED and its files go under BLOCKED_NOT_FOR_UPLOAD/<FORMAT>/ with a notice;
  * CANDIDATE: a format with any FAIL (or a required check that never ran) is FAILED (exit 1); UNAVAILABLE does not fail a candidate;
  * MANUAL checks (KDP's hardcover template, Kindle Previewer, a printed proof) cannot run here; they are listed, never counted as passed.
Exit codes: 0 = every requested format READY (or CANDIDATE with no FAIL); 1 = CANDIDATE FAILED; 3 = at least one format BLOCKED;
            2 = the engine could not run (bad profile, unreadable input, crash) — that is not a verdict on the book.
The canonical build engine is imported by path and pinned by sha256 (one engine, one fix site): its pdf_fonts_embedded, epub_nav_check,
gate_active_content, epubcheck and its KDP constants are reused unchanged.
"""
import argparse, hashlib, importlib.util, json, os, re, shutil, socket, sys, time, traceback, unicodedata, zipfile
from pathlib import Path

ENGINE_VERSION = "spiderweb_package v1.1"   # v1.1: founder-decision parser negation/hold aware; own sha256 recorded in PREFLIGHT
EXIT_READY, EXIT_FAILED, EXIT_ERROR, EXIT_BLOCKED = 0, 1, 2, 3
BLOCKED_DIR = "BLOCKED_NOT_FOR_UPLOAD"
HERE = Path(__file__).resolve().parent
CANONICAL = HERE / "publish_pipeline_v1.8.1_failclosed.py"
CANONICAL_SHA256 = "1b47b7b6f69466b06b85b588602255c8ce23195038458b49c0da36907f572c88"


# ---- never transmit -------------------------------------------------------------------------------------------------------------------
class NetworkRefused(RuntimeError):
    pass


def _refuse_network(*a, **k):
    raise NetworkRefused("Spiderweb never sends anything: network access is disabled in this process")


socket.socket.connect = _refuse_network
socket.socket.connect_ex = _refuse_network
socket.create_connection = _refuse_network


# ---- helpers ----------------------------------------------------------------------------------------------------------------------------
def lp(p):
    """Windows MAX_PATH: use the \\\\?\\ prefix for every file operation (LongPathsEnabled = 0 on this host)."""
    s = os.path.abspath(str(p))
    return s if (os.name != "nt" or s.startswith("\\\\?\\")) else "\\\\?\\" + s


def sha(p):
    h = hashlib.sha256()
    with open(lp(p), "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def load_canonical():
    got = sha(CANONICAL)
    if got != CANONICAL_SHA256:
        raise SystemExit(f"canonical engine {CANONICAL} has sha256 {got}, expected {CANONICAL_SHA256}: refusing to run on an unpinned engine")
    spec = importlib.util.spec_from_file_location("spiderweb_canonical_v181", CANONICAL); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


CF_RE = re.compile("[\u00ad\u200b-\u200f\u2060-\u2064\ufeff]")
CONFUSABLES = str.maketrans({"\u0410": "A", "\u0412": "B", "\u0421": "C", "\u0415": "E", "\u041d": "H", "\u0406": "I", "\u0408": "J", "\u041a": "K", "\u041c": "M",
                             "\u041e": "O", "\u0420": "P", "\u0405": "S", "\u0422": "T", "\u0425": "X", "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p",
                             "\u0441": "c", "\u0443": "y", "\u0445": "x", "\u0456": "i", "\u2024": ".", "\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-", "\u2014": "-"})


def fold(t):
    """For COMPARISON only (the book file is never changed): NFKC, strip format characters, fold common homoglyphs and dashes, collapse space."""
    return re.sub(r"\s+", " ", CF_RE.sub("", unicodedata.normalize("NFKC", t or "")).translate(CONFUSABLES)).strip()


def ok(**kw):
    return {"result": "PASS", **kw}


def bad(**kw):
    return {"result": "FAIL", **kw}


def unavailable(**kw):
    return {"result": "UNAVAILABLE", **kw}


def note(**kw):
    return {"result": "NOTE", **kw}


# ---- KDP rules (figures: canonical engine constants + the estate's KDP spec snapshot cited in SPIDERWEB_CAPABILITY_EXPANSION_PLAN D2) -----
PAGE_RANGE = {"white": (24, 828), "cream": (24, 776), "premium_colour": (24, 828), "standard_colour": (72, 600)}
HARDCOVER_RANGE = (75, 550)
HARDCOVER_TRIMS = {(5.5, 8.5), (6.0, 9.0), (6.14, 9.21), (7.0, 10.0), (8.25, 11.0)}
MIN_OUTSIDE_IN = 0.25            # no-bleed outside / top / bottom minimum
COVER_TOLERANCE_IN = 0.01         # cover size against the KDP formula
MIN_COVER_PPI = 295               # KDP asks 300 ppi; 295 tolerates rounding of the placed size, never less
MIN_CHARS_PER_TEXT_PAGE = 200     # FATAL-2 class: a book whose text cannot be extracted is not checked, it is refused
RESIDUE_RULES = [  # reader-visible production residue, matched on folded text; markers are matched in CAPITALS only, so ordinary prose
    # ("a placeholder for", "to do") is not flagged
    ("placeholder_marker", re.compile(r"\bPLACEHOLDER\b|\bTODO\b|\bTBD\b|\bTBC\b|\bFIXME\b|\bXXX+\b")),
    ("lorem_ipsum", re.compile(r"\blorem ipsum\b", re.I)),
    ("to_be_supplied", re.compile(r"\[(?:[^\]\n]{0,40})?(?:to be (?:supplied|confirmed|added|inserted|written)|insert|add (?:text|here)|supply)[^\]\n]{0,80}\]", re.I)),
    ("production_note", re.compile(r"\[\s*production\b[^\]\n]{0,120}\]|\bproduction note\s*:", re.I)),
    ("review_marker", re.compile(r"\[\s*HUMAN[\s-]*CHECK\b|\bHUMAN[\s-]*CHECK\s*:|\[\s*UNVERIFIED\b", re.I)),
    ("broken_reference", re.compile(r"Error! (?:Reference source|Bookmark) not (?:found|defined)", re.I)),
    ("unresolved_author", re.compile(r"\bauthor (?:to be confirmed|name here|tbc)\b", re.I)),
]
CHAPTER_RE = re.compile(r"^\s*chapter\s+(\d{1,3})\s*(?:-|:|\.|\s)\s*(.*)$", re.I)

PLAIN = {   # what each check protects, and what a refusal means for you, in plain words
    "inputs_present": "Every file the book profile names must exist on this computer, be non-empty, and be fully downloaded (not a cloud or phone placeholder).",
    "metadata_required_fields": "The KDP details you will type in (title, author, language, description, keywords, categories, rights, territories) must all be filled in your metadata file.",
    "founder_release_decision": "Your own metadata says the release waits for YOUR decision on named gates. The engine never decides for you: it needs your decision written in your decision file.",
    "interior_pdf_valid": "The interior PDF must open, not be password-protected, and have at least 24 pages.",
    "interior_trim": "Every page of the interior must be exactly the trim size you chose (no bleed).",
    "interior_page_count_range": "KDP only prints page counts inside a range that depends on the paper.",
    "interior_fonts_embedded": "Every font must be embedded in the PDF, or KDP rejects the file or substitutes fonts.",
    "interior_margins": "No text or image may sit closer to the edge than KDP allows; the inside (gutter) margin grows with the page count.",
    "interior_text_extractable": "The text must be real text, not pictures of text; otherwise none of the text checks could see anything and a defect would pass unseen.",
    "interior_no_production_residue": "No placeholder, TODO, production note or review marker may be left in the printed text.",
    "chapter_sequence": "Chapters must run 1, 2, 3 ... with none missing, the contents page must list exactly the chapters that are printed, and the e-book must carry the same chapters as the print book.",
    "title_author_on_title_page": "The title and author printed in the first pages must be the ones in your KDP metadata.",
    "cover_pdf_valid": "The cover PDF must open and be exactly one page.",
    "cover_geometry": "The cover must be exactly the size KDP's formula gives for this page count and paper (back + spine + front + bleed).",
    "cover_image_resolution": "Every picture on the cover must be at least 300 dots per inch at its printed size.",
    "hardcover_interior_rules": "Hardcover needs 75-550 pages and one of KDP's hardcover trim sizes.",
    "hardcover_cover_valid": "The hardcover case cover must be one page and larger than the paperback cover (board and wrap allowance).",
    "kdp_hardcover_template": "MANUAL: compare the case cover with the template KDP generates at upload; this computer cannot generate it.",
    "epub_structure": "The e-book must be a valid EPUB 3 package: mimetype first, a package file, a navigation document, every listed file present, a cover image declared.",
    "epub_active_content": "No scripts, event handlers, iframes or javascript links in the e-book (the canonical engine's own active-content gate).",
    "epub_metadata_matches": "The title and author inside the e-book must equal your KDP metadata.",
    "epub_no_production_residue": "No placeholder, TODO, production note or review marker in the e-book text.",
    "kindle_cover_image": "The Kindle cover must be a JPEG, RGB, 1600 x 2560 pixels (the canonical engine's rule).",
    "epubcheck": "The official EPUBCheck validator must pass. It needs Java; without it this check is UNAVAILABLE, which never counts as passed.",
    "kindle_previewer": "MANUAL: open the EPUB in Amazon's Kindle Previewer before upload; it cannot run here.",
    "printed_proof": "MANUAL: order and read a printed proof from KDP before you publish the print edition.",
}
MANUAL = {"kdp_hardcover_template", "kindle_previewer", "printed_proof"}


# ---- the profile ------------------------------------------------------------------------------------------------------------------------
REQUIRED_PROFILE = ("book_id", "files", "trim_in", "paper", "formats")


def load_profile(path):
    prof = json.loads(Path(path).read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED_PROFILE if k not in prof]
    if missing:
        raise SystemExit(f"book profile {path} lacks {missing}")
    for f in prof["formats"]:
        if f not in ("paperback", "hardcover", "kindle"):
            raise SystemExit(f"unknown format {f!r} in {path}")
    if prof["paper"] not in PAGE_RANGE:
        raise SystemExit(f"paper {prof['paper']!r} not one of {sorted(PAGE_RANGE)}")
    return prof


NEEDS = {"paperback": ("interior_paperback", "cover_paperback", "metadata"), "hardcover": ("interior_hardcover", "cover_hardcover", "metadata"),
         "kindle": ("epub", "kindle_cover", "metadata")}


# ---- checks -----------------------------------------------------------------------------------------------------------------------------
def check_inputs(prof):
    rows, probs = {}, []
    wanted = sorted({k for f in prof["formats"] for k in NEEDS[f]} | ({"gate_decision"} if prof["files"].get("gate_decision") else set()))
    for k in wanted:
        p = prof["files"].get(k)
        if not p:
            probs.append(f"{k}: not named in the profile"); continue
        try:
            st = os.stat(lp(p))
        except OSError as e:
            probs.append(f"{k}: {p} cannot be read ({type(e).__name__})"); continue
        attrs = getattr(st, "st_file_attributes", 0)
        if attrs & 0x400000 or attrs & 0x1000:
            probs.append(f"{k}: {p} is a cloud/phone placeholder (attributes 0x{attrs:x}); its bytes are not on this computer"); continue
        if st.st_size == 0:
            probs.append(f"{k}: {p} is empty (0 bytes)"); continue
        rows[k] = {"path": str(p), "bytes": st.st_size, "sha256": sha(p), "mtime_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(st.st_mtime))}
    return (bad if probs else ok)(files=rows, problems=probs, files_checked=len(wanted))


def parse_metadata_md(text):
    """Reads Johan's KDP metadata file: the '| KDP field | Enter |' table, the Description section, numbered keyword and category lists."""
    fields = {}
    for line in text.splitlines():
        m = re.match(r"^\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|\s*$", line)
        if m and not re.match(r"^-+$", m.group(1).replace(" ", "")) and m.group(1) not in ("KDP field", "Item", "Format", "Edition"):
            fields.setdefault(m.group(1).strip(), m.group(2).strip())
    secs, cur = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            cur = line[3:].strip(); secs[cur] = []
        elif cur is not None:
            secs[cur].append(line)
    def sec(word):
        for k, v in secs.items():
            if word.lower() in k.lower():
                return v
        return None
    desc = sec("Description"); kw = sec("keyword"); cat = sec("Categor"); ai = sec("AI-generated")
    items = lambda ls: [re.sub(r"^\d+\.\s*", "", x).strip() for x in (ls or []) if re.match(r"^\d+\.\s*", x)]
    status = next((l for l in text.splitlines() if l.lower().startswith("status:")), "")
    return {"fields": fields, "description": "\n".join(desc).strip() if desc is not None else None, "keywords": items(kw) if kw is not None else None,
            "categories": items(cat) if cat is not None else None, "ai_section_present": bool(ai and "\n".join(ai).strip()), "status_line": status}


REQUIRED_FIELDS = ("Language", "Book title", "Author", "Publishing rights", "Territories")


def check_metadata(meta_path):
    md = parse_metadata_md(Path(lp(meta_path)).read_text(encoding="utf-8", errors="replace"))
    probs = []
    for f in REQUIRED_FIELDS:
        v = md["fields"].get(f)
        if v is None:
            probs.append(f"field '{f}' is missing from the metadata table")
        elif not fold(v):
            probs.append(f"field '{f}' is EMPTY")
    if md["description"] is None:
        probs.append("no Description section")
    elif len(fold(md["description"])) < 100:
        probs.append(f"Description is empty or too short ({len(fold(md['description']))} characters)")
    kws = md["keywords"]
    if not kws:
        probs.append("no keywords listed")
    else:
        if len(kws) > 7:
            probs.append(f"{len(kws)} keywords; KDP allows 7")
        probs += [f"keyword {i} is EMPTY" for i, k in enumerate(kws, 1) if not fold(k)]
    cats = md["categories"]
    if not cats:
        probs.append("no categories listed")
    elif len(cats) > 3:
        probs.append(f"{len(cats)} categories; KDP allows 3")
    if not md["ai_section_present"]:
        probs.append("no AI-generated content answer section (KDP asks this at submission)")
    return (bad if probs else ok)(problems=probs, title=md["fields"].get("Book title"), subtitle=md["fields"].get("Subtitle"), author=md["fields"].get("Author"),
                                  keywords=len(kws or []), categories=len(cats or []), description_chars=len(fold(md["description"] or "")),
                                  status_line=md["status_line"]), md


def open_gates_from(md, gate_decision_path):
    texts = [md.get("status_line") or ""]
    if gate_decision_path and os.path.exists(lp(gate_decision_path)):
        texts.append(Path(lp(gate_decision_path)).read_text(encoding="utf-8", errors="replace"))
    ids = set()
    for t in texts:
        for m in re.finditer(r"WAITS? FOR YOUR (?:GATE )?DECISIONS?\s*\(([^)]*)\)", t, re.I):
            ids |= set(re.findall(r"\b(?:RT|SG)-\d{3}\b", m.group(1)))   # DG-5.1 (r3): specialist gates SG-### are gates too
    return sorted(ids)


NEGATED_CLOSE = re.compile(r"\b(?:not|never|don't|dont|do not|cannot|can't|won't|no)\b\W+(?:\w+\W+){0,2}clos(?:e|ed|es|ing)\b", re.I)   # DG-5.4b (r3): "closing", "closed", "closes" are negated too
HOLD_WORD = re.compile(r"\b(?:hold|held|keep\s+(?:it\s+|them\s+)?open|leave\s+(?:it\s+|them\s+)?open|reopen)\b", re.I)
CLOSE_WORD = re.compile(r"\bclos(?:e|ed|es|ing)\b", re.I)
# DG-5.4 (r3): "leave RT-537 open", "keep it open", "stays open" (words may sit between the verb and 'open'), and a contrast word that starts a new clause
HOLD_PHRASE = re.compile(r"\b(?:leave|keep|stay|stays|remain|remains|left)\b(?:\W+\w+){0,4}?\W+open\b", re.I)
CONTRAST = re.compile(r"\b(?:but|except|however|though|although|whereas|unless)\b", re.I)


def check_founder_decision(open_ids, decision_path):
    """A gate counts as closed only if a sentence of the decision file names it (e.g. RT-537) with 'close' and with no hold and no negated
    'close' ('do not close', 'not yet close'). Anything else - not named, held, negated, or a file marked as a test - leaves it open (FAIL)."""
    if not open_ids:
        return ok(open_gates=[], detail="the metadata names no gate that waits for a founder decision")
    if not decision_path or not os.path.exists(lp(decision_path)):
        return bad(open_gates=open_ids, decision_file=str(decision_path), detail="no founder decision file: the release waits for your written decision on " + ", ".join(open_ids))
    raw = Path(lp(decision_path)).read_text(encoding="utf-8", errors="replace"); t = fold(raw)
    if re.search(r"TEST[_ ]ONLY|SYNTHETIC|NOT JOHAN", t, re.I):
        return bad(open_gates=open_ids, decision_file=str(decision_path), detail="the decision file says it is a test or synthetic file; it cannot release a book")
    sentences = [x for x in re.split(r"(?<=[.;!?])\s+|\n+", raw) if x.strip() and not x.rstrip().endswith("?")]   # DG-5.4 (r3): a question is never a decision
    closed, held = [], []
    for g in open_ids:
        gx = re.compile(r"\b" + g.replace("-", r"\W?") + r"\b", re.I)
        mention = [fold(c) for x in sentences for c in CONTRAST.split(x) if gx.search(fold(c))]   # DG-5.4 (r3): clause by clause, so "close A and B but leave C open" holds C
        if any(HOLD_WORD.search(x) or HOLD_PHRASE.search(x) or NEGATED_CLOSE.search(x) for x in mention):
            held.append(g)
        elif any(CLOSE_WORD.search(x) for x in mention):
            closed.append(g)
    missing = [g for g in open_ids if g not in closed and g not in held]
    st = os.stat(lp(decision_path))
    info = {"open_gates": open_ids, "closed_by_decision": closed, "held_by_decision": held, "not_decided": missing, "decision_file": str(decision_path),
            "decision_file_sha256": sha(decision_path), "decision_file_mtime_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(st.st_mtime)),
            "rule": "each gate must be named in a sentence with 'close', with no hold and no negation; anything else keeps it open",
            "limit": "self-attested: the engine cannot prove who wrote this file (defect class SWP-F04); it never writes it itself"}
    return (bad if (held or missing) else ok)(**info)


def pdf_text_pages(doc):
    return [doc[i].get_text("text") for i in range(doc.page_count)]


def check_interior(pdf_path, prof, eng, fitz, label):
    """All interior checks on one PDF. Returns {gate: result} plus the measured page count and chapter list."""
    out = {}; trim_w, trim_h = map(float, prof["trim_in"]); paper = prof["paper"]
    try:
        doc = fitz.open(lp(pdf_path))
    except Exception as e:
        out["interior_pdf_valid"] = bad(detail=f"cannot open: {type(e).__name__}: {e}"); return out, None, None, ""
    pages = doc.page_count
    out["interior_pdf_valid"] = (ok if (not doc.needs_pass and pages >= 1) else bad)(pages=pages, encrypted=bool(doc.needs_pass), detail="opens, not password-protected, has pages (the page-count range is its own check)")
    if doc.needs_pass:
        return out, None, None, ""
    # trim
    wrong = []
    for i in range(pages):
        pg = doc[i]; boxes = {"media": pg.mediabox, "trim": pg.trimbox}
        for nm, r in boxes.items():
            if abs(r.width - trim_w * 72) > 0.5 or abs(r.height - trim_h * 72) > 0.5:
                wrong.append({"page": i + 1, "box": nm, "pt": [round(r.width, 2), round(r.height, 2)]})
    out["interior_trim"] = (bad if wrong else ok)(expected_pt=[trim_w * 72, trim_h * 72], wrong_pages=wrong[:20], wrong_count=len(wrong), pages_measured=pages)
    lo, hi = PAGE_RANGE[paper]
    out["interior_page_count_range"] = (ok if lo <= pages <= hi else bad)(pages=pages, allowed=[lo, hi], paper=paper)
    # fonts (canonical engine function, unchanged)
    try:
        names, missing, type3 = eng.pdf_fonts_embedded(lp(pdf_path))
        # second instrument: the canonical function lets an un-embedded Helvetica / Times-Roman / Courier through (its line 284) and reads only
        # page-level font resources; KDP requires EVERY font embedded, so every font PyMuPDF sees with no font file (ext 'n/a') also fails
        unembedded = set()
        for i in range(pages):
            for f in doc.get_page_fonts(i, full=True):
                if f[1] == "n/a" and f[2] != "Type3":
                    unembedded.add(f[3] or f[4] or "?")
        allbad = sorted(set(missing) | unembedded)
        out["interior_fonts_embedded"] = (bad if (allbad or not names) else ok)(fonts=names[:20], not_embedded=allbad, not_embedded_canonical=missing,
                                                                            not_embedded_pymupdf=sorted(unembedded), type3_fonts=sorted(type3),
                                                                            detail="canonical v1.8.1 pdf_fonts_embedded AND PyMuPDF font scan (base-14 fonts must be embedded too)")
    except Exception as e:
        out["interior_fonts_embedded"] = bad(detail=f"could not read fonts: {type(e).__name__}: {e}")
    # text + margins
    texts = pdf_text_pages(doc)
    gutter_req, band = eng.band_for(pages)
    viol, mins = [], {"gutter": 99.0, "outside": 99.0, "top": 99.0, "bottom": 99.0}
    text_pages = 0; total_chars = 0; image_only = []
    for i in range(pages):
        pg = doc[i]; W, H = pg.rect.width, pg.rect.height; rects = []
        for b in pg.get_text("blocks"):
            if b[4].strip():
                rects.append(fitz.Rect(b[:4]))
        imgs = pg.get_image_info()
        for im in imgs:
            r = fitz.Rect(im["bbox"])
            if r.width > 1 and r.height > 1:
                rects.append(r & pg.rect)
        n = len(fold(texts[i]))
        if n:
            text_pages += 1; total_chars += n
        elif imgs:
            image_only.append(i + 1)
        if not rects:
            continue
        u = rects[0]
        for r in rects[1:]:
            u |= r
        left, right, top, bottom = u.x0 / 72, (W - u.x1) / 72, u.y0 / 72, (H - u.y1) / 72
        recto = (i % 2 == 0)              # page 1 is a right-hand page: its gutter is on the LEFT
        gutter, outside = (left, right) if recto else (right, left)
        mins["gutter"] = min(mins["gutter"], gutter); mins["outside"] = min(mins["outside"], outside); mins["top"] = min(mins["top"], top); mins["bottom"] = min(mins["bottom"], bottom)
        need_g = gutter_req or 99
        bad_sides = [s for s, v, req in (("gutter", gutter, need_g), ("outside", outside, MIN_OUTSIDE_IN), ("top", top, MIN_OUTSIDE_IN), ("bottom", bottom, MIN_OUTSIDE_IN)) if v + 0.01 < req]
        if bad_sides:
            viol.append({"page": i + 1, "sides": bad_sides, "in": [round(gutter, 3), round(outside, 3), round(top, 3), round(bottom, 3)]})
    out["interior_margins"] = (bad if (viol or gutter_req is None) else ok)(required_gutter_in=gutter_req, band=band, required_outside_top_bottom_in=MIN_OUTSIDE_IN,
                                                                            measured_min_in={k: round(v, 3) for k, v in mins.items()}, violations=viol[:20], violation_count=len(viol),
                                                                            detail="content box = union of text blocks and placed images per page; page 1 is a right-hand page")
    avg = total_chars / text_pages if text_pages else 0
    fail_text = text_pages == 0 or avg < MIN_CHARS_PER_TEXT_PAGE or text_pages < 0.5 * pages
    out["interior_text_extractable"] = (bad if fail_text else ok)(pages=pages, pages_with_text=text_pages, avg_chars_per_text_page=round(avg), total_chars=total_chars,
                                                                  image_only_pages=image_only[:30], floor=MIN_CHARS_PER_TEXT_PAGE)
    full = "\n".join(texts)
    hits = residue_hits(full, "interior_pdf")
    out["interior_no_production_residue"] = (bad if hits else ok)(hits=hits[:25], hit_count=len(hits), rules=[r for r, _ in RESIDUE_RULES])
    chapters = chapters_from_pdf(texts)
    return out, pages, chapters, full


def residue_hits(text, where):
    t = fold(text); hits = []
    for name, rx in RESIDUE_RULES:
        for m in rx.finditer(t):
            hits.append({"rule": name, "match": m.group(0)[:80], "where": where, "context": t[max(0, m.start() - 50): m.end() + 50]})
    return hits


def chapters_from_pdf(texts):
    """Chapter headings = a page whose FIRST text line reads 'Chapter N ...' and that is not a contents page. A page with 3 or more
    'Chapter N' lines, or whose first line is 'Contents', is a contents page: its entries are collected separately."""
    heads, contents, in_contents = [], [], False
    for i, t in enumerate(texts):
        lines = [fold(l) for l in t.splitlines() if fold(l)]
        if not lines:
            continue
        matches = [CHAPTER_RE.match(l) for l in lines]
        nmatch = sum(1 for m in matches if m)
        if lines[0].lower() in ("contents", "table of contents") or nmatch >= 3:
            contents += [int(m.group(1)) for m in matches if m]
            continue
        m = matches[0]
        if m and (not heads or heads[-1][0] != int(m.group(1))):
            heads.append((int(m.group(1)), m.group(2)[:80], i + 1))
    return {"headings": heads, "contents": contents}


def chapters_from_epub(epub_path):
    with zipfile.ZipFile(lp(epub_path)) as z:
        nav = [n for n in z.namelist() if n.endswith((".xhtml", ".html")) and b'epub:type="toc"' in z.read(n)]
        if not nav:
            return None
        s = z.read(nav[0]).decode("utf-8", "replace")
    labels = [fold(re.sub(r"<[^>]+>", " ", x)) for x in re.findall(r"<a\b[^>]*>(.*?)</a>", s, re.S)]
    return [int(m.group(1)) for m in (CHAPTER_RE.match(x) for x in labels) if m]


def check_chapter_sequence(pdf_ch, epub_ch):
    probs = []
    heads = [n for n, _, _ in pdf_ch["headings"]] if pdf_ch else []
    if pdf_ch is not None:
        if not heads:
            probs.append("no 'Chapter N' heading found in the interior: the chapter sequence cannot be checked")
        elif heads != list(range(1, len(heads) + 1)):
            gaps = sorted(set(range(1, max(heads) + 1)) - set(heads))
            probs.append(f"interior chapters run {heads}; missing {gaps}" if gaps else f"interior chapters out of order: {heads}")
        if pdf_ch["contents"] and sorted(set(pdf_ch["contents"])) != sorted(set(heads)):
            probs.append(f"the Contents page lists chapters {sorted(set(pdf_ch['contents']))} but the interior prints {sorted(set(heads))}")
    if epub_ch is not None:
        if not epub_ch:
            probs.append("the e-book's navigation lists no 'Chapter N' entry")
        elif epub_ch != list(range(1, len(epub_ch) + 1)):
            probs.append(f"e-book chapters run {epub_ch}; missing {sorted(set(range(1, max(epub_ch) + 1)) - set(epub_ch))}")
        if heads and epub_ch and epub_ch != heads:
            probs.append(f"the e-book has chapters {epub_ch} but the print interior has {heads}")
    return (bad if probs else ok)(interior_headings=[[n, t, p] for n, t, p in (pdf_ch or {}).get("headings", [])], contents_page=(pdf_ch or {}).get("contents"),
                                  epub_nav=epub_ch, problems=probs)


def check_title_page(full_first_pages, title, author):
    t = fold(full_first_pages).lower(); probs = []
    if not title or fold(title).lower() not in t:
        probs.append(f"title {title!r} not found in the first pages")
    if not author or fold(author).lower() not in t:
        probs.append(f"author {author!r} not found in the first pages")
    return (bad if probs else ok)(title=title, author=author, problems=probs, detail="first 6 pages of the interior, folded text")


def check_cover(pdf_path, pages, prof, eng, fitz, kind):
    out = {}; trim_w, trim_h = map(float, prof["trim_in"]); paper = prof["paper"]
    try:
        doc = fitz.open(lp(pdf_path)); pg = doc[0]
    except Exception as e:
        out[f"{kind}_valid" if kind != "cover" else "cover_pdf_valid"] = bad(detail=f"cannot open: {type(e).__name__}: {e}"); return out
    w_in, h_in = pg.rect.width / 72, pg.rect.height / 72
    vkey = "cover_pdf_valid" if kind == "cover" else "hardcover_cover_valid"
    if kind == "cover":
        out[vkey] = (ok if doc.page_count == 1 else bad)(pages_in_file=doc.page_count, size_in=[round(w_in, 4), round(h_in, 4)])
        spine = pages * eng.SPINE_FACTOR[paper]; ew = eng.BLEED + trim_w + spine + trim_w + eng.BLEED; eh = eng.BLEED + trim_h + eng.BLEED
        dw, dh = w_in - ew, h_in - eh
        out["cover_geometry"] = (ok if abs(dw) <= COVER_TOLERANCE_IN and abs(dh) <= COVER_TOLERANCE_IN else bad)(
            measured_in=[round(w_in, 4), round(h_in, 4)], expected_in=[round(ew, 4), round(eh, 4)], delta_in=[round(dw, 4), round(dh, 4)], tolerance_in=COVER_TOLERANCE_IN,
            spine_in=round(spine, 4), formula=f"0.125 + {trim_w} + {pages} pages x {eng.SPINE_FACTOR[paper]} ({paper}) + {trim_w} + 0.125; height 0.125 + {trim_h} + 0.125",
            bound_to_interior_pages=pages)
    else:
        pb = prof.get("_paperback_cover_size_in")
        bigger = (pb is None) or (w_in > pb[0] and h_in > pb[1])
        out[vkey] = (ok if doc.page_count == 1 and bigger else bad)(pages_in_file=doc.page_count, size_in=[round(w_in, 4), round(h_in, 4)], paperback_cover_in=pb,
                                                                    detail="one page and larger than the paperback cover in both directions (case board + wrap)")
    low = []
    infos = pg.get_image_info()
    for im in infos:
        r = fitz.Rect(im["bbox"]) & pg.rect
        if r.width < 1 or r.height < 1:
            continue
        ppi = min(im["width"] / (r.width / 72), im["height"] / (r.height / 72))
        if ppi < MIN_COVER_PPI:
            low.append({"pixels": [im["width"], im["height"]], "placed_in": [round(r.width / 72, 3), round(r.height / 72, 3)], "ppi": round(ppi, 1)})
    rkey = "cover_image_resolution" if kind == "cover" else "hardcover_cover_image_resolution"
    out[rkey] = (bad if low else ok)(images=len(infos), below_floor=low, floor_ppi=MIN_COVER_PPI)
    return out


def check_epub(epub_path, eng, title, author):
    out = {}; probs = []
    try:
        with zipfile.ZipFile(lp(epub_path)) as z:
            names = z.namelist(); infos = z.infolist()
            if not names or names[0] != "mimetype":
                probs.append("the first entry is not 'mimetype'")
            elif infos[0].compress_type != zipfile.ZIP_STORED:
                probs.append("'mimetype' is compressed (must be stored)")
            if "mimetype" in names and z.read("mimetype") != b"application/epub+zip":
                probs.append("mimetype content is not application/epub+zip")
            cont = z.read("META-INF/container.xml").decode("utf-8", "replace") if "META-INF/container.xml" in names else ""
            m = re.search(r'full-path="([^"]+)"', cont)
            if not m:
                probs.append("META-INF/container.xml does not name the package file")
                opf_name, opf = None, ""
            else:
                opf_name = m.group(1); opf = z.read(opf_name).decode("utf-8", "replace") if opf_name in names else ""
                if not opf:
                    probs.append(f"package file {opf_name} is missing")
            base = opf_name.rsplit("/", 1)[0] + "/" if opf_name and "/" in opf_name else ""
            hrefs = dict(re.findall(r'<item\b[^>]*\bid="([^"]+)"[^>]*\bhref="([^"]+)"', opf)) | {i: h for h, i in re.findall(r'<item\b[^>]*\bhref="([^"]+)"[^>]*\bid="([^"]+)"', opf)}
            absent = [h for h in hrefs.values() if (base + h.split("#")[0]).replace("%20", " ") not in names]
            if absent:
                probs.append(f"{len(absent)} manifest file(s) missing: {absent[:5]}")
            spine = re.findall(r'<itemref\b[^>]*\bidref="([^"]+)"', opf)
            if not spine:
                probs.append("empty spine (no reading order)")
            unknown = [i for i in spine if i not in hrefs]
            if unknown:
                probs.append(f"spine names unknown items {unknown[:5]}")
            if not (re.search(r'properties="[^"]*cover-image', opf) or re.search(r'<meta\b[^>]*name="cover"', opf)):
                probs.append("no cover image declared in the package")
            dc = {}
            for k, v in re.findall(r"<dc:(title|creator|language)\b[^>]*>(.*?)</dc:\1>", opf, re.S):
                dc.setdefault(k, fold(re.sub(r"<[^>]+>", "", v)))   # the FIRST dc:title / dc:creator is the book's
            for k in ("title", "creator", "language"):
                if not dc.get(k):
                    probs.append(f"dc:{k} is missing or empty")
            text = " ".join(re.sub(r"<[^>]+>", " ", z.read(n).decode("utf-8", "replace")) for n in names if n.endswith((".xhtml", ".html")))
    except Exception as e:
        out["epub_structure"] = bad(detail=f"cannot read the EPUB: {type(e).__name__}: {e}"); return out, ""
    nav = eng.epub_nav_check(lp(epub_path))
    if nav["result"] != "PASS":
        probs.append(f"canonical epub_nav_check: {nav}")
    out["epub_structure"] = (bad if probs else ok)(problems=probs, files=len(names), package=opf_name, nav=nav.get("nav_documents"), version=nav.get("package_version"))
    out["epub_active_content"] = eng.gate_active_content(lp(epub_path))
    mm = []
    if fold(dc.get("title", "")).lower() != fold(title or "").lower():
        mm.append(f"EPUB title {dc.get('title')!r} != metadata Book title {title!r}")
    if fold(dc.get("creator", "")).lower() != fold(author or "").lower():
        mm.append(f"EPUB author {dc.get('creator')!r} != metadata Author {author!r}")
    out["epub_metadata_matches"] = (bad if mm else ok)(epub_title=dc.get("title"), epub_creator=dc.get("creator"), epub_language=dc.get("language"), problems=mm)
    hits = residue_hits(text, "epub")
    out["epub_no_production_residue"] = (bad if hits else ok)(hits=hits[:25], hit_count=len(hits))
    return out, text


def check_kindle_cover(path):
    try:
        from PIL import Image
        with Image.open(lp(path)) as im:
            info = {"format": im.format, "mode": im.mode, "size": list(im.size)}
        good = info["format"] == "JPEG" and info["mode"] == "RGB" and tuple(info["size"]) == (1600, 2560)
        return (ok if good else bad)(**info, detail="canonical v1.8 rule: JPEG, RGB, 1600 x 2560 px (KDP's ideal size)")
    except Exception as e:
        return bad(detail=f"cannot read the image: {type(e).__name__}: {e}")


# ---- the decision (same rules as v1.8.1 release_verdict, applied per format) --------------------------------------------------------------
REQUIRED = {
    "shared": ("inputs_present", "metadata_required_fields", "founder_release_decision"),
    "paperback": ("interior_pdf_valid", "interior_trim", "interior_page_count_range", "interior_fonts_embedded", "interior_margins", "interior_text_extractable",
                  "interior_no_production_residue", "title_author_on_title_page", "chapter_sequence", "cover_pdf_valid", "cover_geometry", "cover_image_resolution", "printed_proof"),
    "hardcover": ("interior_pdf_valid", "interior_trim", "interior_page_count_range", "interior_fonts_embedded", "interior_margins", "interior_text_extractable",
                  "interior_no_production_residue", "title_author_on_title_page", "chapter_sequence", "hardcover_interior_rules", "hardcover_cover_valid",
                  "hardcover_cover_image_resolution", "kdp_hardcover_template", "printed_proof"),
    "kindle": ("epub_structure", "epub_active_content", "epub_metadata_matches", "epub_no_production_residue", "chapter_sequence", "kindle_cover_image", "epubcheck",
               "kindle_previewer"),
}


def format_verdict(checks, keys, build_mode, fmt=None):
    """A required check that never ran (because an earlier step could not open its file) is NOT RUN, and NOT RUN is never PASS."""
    if fmt:
        keys = list(dict.fromkeys(list(keys) + [f"shared.{k}" for k in REQUIRED["shared"]] + [f"{fmt}.{k}" for k in REQUIRED[fmt]]))
    res = {k: (checks.get(k) or {}).get("result") or "NOT RUN" for k in keys}
    manual = [k for k in keys if k.split(".")[-1] in MANUAL]
    mandatory = [k for k in keys if k not in manual and res[k] != "NOTE"]
    not_pass = {k: res[k] for k in mandatory if res[k] != "PASS"}
    fails = [k for k in mandatory if res[k] in ("FAIL", "NOT RUN")]
    if build_mode == "RELEASE":
        status = "BLOCKED" if not_pass else "READY"
        code = EXIT_BLOCKED if not_pass else EXIT_READY
    else:
        status = "FAILED" if fails else "CANDIDATE_NOT_FOR_RELEASE"
        code = EXIT_FAILED if fails else EXIT_READY
    return {"status": status, "exit_code": code, "mandatory": mandatory, "mandatory_not_pass": not_pass, "fail": fails, "manual_checks_not_run": manual,
            "rule": "RELEASE: every mandatory check must be exactly PASS (UNAVAILABLE and NOT RUN are never PASS); CANDIDATE: any FAIL or NOT RUN fails; MANUAL checks are listed, never counted as passed"}


def run(profile_path, out_dir, build_mode="RELEASE"):
    out = Path(out_dir)
    if os.path.exists(lp(out)) and os.listdir(lp(out)):
        raise SystemExit(f"output folder {out} exists and is not empty: use a new folder for every run (nothing is ever overwritten)")
    os.makedirs(lp(out), exist_ok=True)
    prof = load_profile(profile_path); eng = load_canonical()
    import pymupdf as fitz
    rep = {"engine": ENGINE_VERSION, "engine_file": str(Path(__file__).resolve()), "engine_sha256": sha(Path(__file__).resolve()), "python": sys.version.split()[0],
           "canonical_engine": {"path": str(CANONICAL), "sha256": CANONICAL_SHA256, "version": eng.PIPELINE_VERSION},
           "built_utc": utc(), "build_mode": build_mode, "book_id": prof["book_id"], "profile": {"path": str(profile_path), "sha256": sha(profile_path)},
           "formats": prof["formats"], "checks": {}, "never": "nothing was uploaded, sent, published or shared; no book file was changed"}
    C = rep["checks"]
    C["shared.inputs_present"] = check_inputs(prof)
    have = C["shared.inputs_present"]["files"]
    md = {}
    if "metadata" in have:
        C["shared.metadata_required_fields"], md = check_metadata(prof["files"]["metadata"])
    else:
        C["shared.metadata_required_fields"] = bad(detail="metadata file not readable")
    title, author = (md.get("fields") or {}).get("Book title"), (md.get("fields") or {}).get("Author")
    if md:
        C["shared.founder_release_decision"] = check_founder_decision(open_gates_from(md, prof["files"].get("gate_decision")), prof.get("founder_decision_file"))
    else:   # fail closed: without the metadata nobody can tell whether a founder decision is pending
        C["shared.founder_release_decision"] = bad(detail="the metadata file could not be read, so a pending founder decision cannot be ruled out")
    pdf_ch = {}; epub_ch = None; measured = {}
    for fmt, ikey, ckey in (("paperback", "interior_paperback", "cover_paperback"), ("hardcover", "interior_hardcover", "cover_hardcover")):
        if fmt not in prof["formats"]:
            continue
        if ikey in have:
            ic, pages, ch, full = check_interior(prof["files"][ikey], prof, eng, fitz, fmt)
            for k, v in ic.items():
                C[f"{fmt}.{k}"] = v
            pdf_ch[fmt] = ch; measured[fmt] = pages
            first = "\n".join(pdf_text_pages(fitz.open(lp(prof["files"][ikey])))[:6]) if pages else ""
            C[f"{fmt}.title_author_on_title_page"] = check_title_page(first, title, author)
        else:
            C[f"{fmt}.interior_pdf_valid"] = bad(detail=f"{ikey} not readable"); pages = None
        C[f"{fmt}.printed_proof"] = unavailable(detail="MANUAL: order a printed proof from KDP and read it before publishing")
        if fmt == "hardcover":
            trim = tuple(round(float(x), 2) for x in prof["trim_in"])
            C["hardcover.hardcover_interior_rules"] = (ok if pages and HARDCOVER_RANGE[0] <= pages <= HARDCOVER_RANGE[1] and trim in HARDCOVER_TRIMS else bad)(
                pages=pages, allowed_pages=list(HARDCOVER_RANGE), trim_in=list(trim), allowed_trims=sorted(HARDCOVER_TRIMS))
            C["hardcover.kdp_hardcover_template"] = unavailable(detail="MANUAL: KDP generates the case-cover template only at upload; compare there")
        if ckey in have and pages:
            for k, v in check_cover(prof["files"][ckey], pages, prof, eng, fitz, "cover" if fmt == "paperback" else "hardcover").items():
                C[f"{fmt}.{k}"] = v
            if fmt == "paperback":
                prof["_paperback_cover_size_in"] = C["paperback.cover_pdf_valid"].get("size_in")
        elif ckey not in have:
            C[f"{fmt}.{'cover_pdf_valid' if fmt == 'paperback' else 'hardcover_cover_valid'}"] = bad(detail=f"{ckey} not readable")
    if "kindle" in prof["formats"]:
        if "epub" in have:
            ec, _txt = check_epub(prof["files"]["epub"], eng, title, author)
            for k, v in ec.items():
                C[f"kindle.{k}"] = v
            epub_ch = chapters_from_epub(prof["files"]["epub"])
            jar = prof.get("epubcheck_jar")
            C["kindle.epubcheck"] = eng.epubcheck(jar, lp(prof["files"]["epub"])) if jar else unavailable(detail="no EPUBCheck jar named in the profile, and no Java on this computer")
        else:
            C["kindle.epub_structure"] = bad(detail="epub not readable")
        C["kindle.kindle_cover_image"] = check_kindle_cover(prof["files"]["kindle_cover"]) if "kindle_cover" in have else bad(detail="kindle_cover not readable")
        C["kindle.kindle_previewer"] = unavailable(detail="MANUAL: Kindle Previewer is a desktop application; run it before upload")
    for fmt in ("paperback", "hardcover"):
        if fmt in prof["formats"]:
            if pdf_ch.get(fmt) is None:   # fail closed: an interior that could not be read has no checked chapter sequence
                C[f"{fmt}.chapter_sequence"] = bad(detail="the interior PDF could not be read, so the chapter sequence was not checked")
            else:
                C[f"{fmt}.chapter_sequence"] = check_chapter_sequence(pdf_ch.get(fmt), None)
    if "kindle" in prof["formats"]:
        ref = pdf_ch.get("paperback") or pdf_ch.get("hardcover")
        C["kindle.chapter_sequence"] = check_chapter_sequence(ref, epub_ch if epub_ch is not None else [])
    # ---- verdict per format -------------------------------------------------------------------------------------------------------
    verdicts = {}
    for fmt in prof["formats"]:
        keys = [k for k in C if k.startswith("shared.") or k.startswith(fmt + ".")]
        verdicts[fmt] = format_verdict(C, keys, build_mode, fmt)
    worst = max((v["exit_code"] for v in verdicts.values()), key=lambda c: {0: 0, 1: 1, 3: 3}[c])
    rep["verdicts"] = verdicts; rep["exit_code"] = worst
    rep["overall"] = {0: "READY — every requested format passed every mandatory check; NOT uploaded" if build_mode == "RELEASE" else "CANDIDATE — no FAILed check",
                      1: "FAILED — at least one format has a FAILed check", 3: "BLOCKED — at least one format must not be uploaded"}[worst]
    # ---- assemble (copies only; sha verified) ----------------------------------------------------------------------------------------
    rep["outputs"] = {}
    for fmt in prof["formats"]:
        v = verdicts[fmt]; good = v["exit_code"] == 0
        folder = out / (f"READY_{fmt.upper()}_NOT_UPLOADED" if good else f"{BLOCKED_DIR}/{fmt.upper()}")
        os.makedirs(lp(folder), exist_ok=True)
        for k in NEEDS[fmt]:
            if k in have:
                src = prof["files"][k]; dst = folder / Path(src).name
                shutil.copyfile(lp(src), lp(dst))
                if sha(dst) != have[k]["sha256"]:
                    raise SystemExit(f"copy of {src} does not match its source sha256: refusing")
                rep["outputs"][f"{fmt}.{k}"] = {"path": str(dst), "sha256": have[k]["sha256"], "bytes": have[k]["bytes"]}
        lines = [f"# {fmt.upper()} — {('READY TO UPLOAD BY YOU (not uploaded)' if good else 'BLOCKED — DO NOT UPLOAD')} — {prof['book_id']} — {rep['built_utc']}", ""]
        if not good:
            lines += ["Why it is blocked (each line is one check that is not PASS):", ""]
            for k, r in v["mandatory_not_pass"].items():
                g = k.split(".")[-1]; d = C.get(k, {})
                lines.append(f"- **{g}** = {r}. {PLAIN.get(g, '')} Measured: {json.dumps({x: y for x, y in d.items() if x in ('problems', 'detail', 'violations', 'wrong_pages', 'measured_in', 'expected_in', 'delta_in', 'below_floor', 'not_embedded', 'hits', 'not_decided', 'open_gates', 'size', 'format', 'mode')}, ensure_ascii=False)[:600]}")
        lines += ["", "Manual checks this computer cannot run (do them yourself before upload): " + (", ".join(x.split('.')[-1] for x in v["manual_checks_not_run"]) or "none")]
        Path(lp(folder / f"{fmt.upper()}_{'CHECKLIST' if good else 'BLOCKED_NOT_FOR_UPLOAD'}.md")).write_text("\n".join(lines) + "\n", encoding="utf-8")
    if worst != 0:
        Path(lp(out / "BLOCKED_NOT_FOR_UPLOAD.txt")).write_text(rep["overall"] + "\nEvery file under BLOCKED_NOT_FOR_UPLOAD/ belongs to a format that failed a check. None of it is an upload.\n", encoding="utf-8")
    Path(lp(out / "PREFLIGHT.json")).write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    Path(lp(out / "PREFLIGHT_REPORT.md")).write_text(report_md(rep), encoding="utf-8")
    seal(out)
    return rep


def report_md(rep):
    L = [f"# Spiderweb preflight — {rep['book_id']} — {rep['overall']}", "",
         f"Built {rep['built_utc']} by {rep['engine']} (sha256 {rep['engine_sha256'][:16]}…; canonical engine {rep['canonical_engine']['version']}, sha256 {rep['canonical_engine']['sha256'][:16]}…), mode **{rep['build_mode']}**. "
         "Nothing was uploaded, sent, published or shared. No book file was changed; the files in this folder are byte copies.", ""]
    for fmt, v in rep["verdicts"].items():
        L.append(f"## {fmt.upper()}: {v['status']}")
        if v["mandatory_not_pass"]:
            for k, r in v["mandatory_not_pass"].items():
                g = k.split(".")[-1]; L.append(f"- **{g}** is {r}: {PLAIN.get(g, '')}")
        else:
            L.append(f"- all {len(v['mandatory'])} mandatory checks PASS")
        L.append(f"- manual checks not run here: {', '.join(x.split('.')[-1] for x in v['manual_checks_not_run']) or 'none'}"); L.append("")
    L += ["## Every check, with what was measured", "", "| check | result | measured |", "|---|---|---|"]
    for k, v in rep["checks"].items():
        d = {x: y for x, y in v.items() if x != "result"}
        L.append(f"| {k} | {v.get('result')} | {json.dumps(d, ensure_ascii=False)[:400].replace('|', '/')} |")
    return "\n".join(L) + "\n"


def seal(out):
    """SHA256_MANIFEST.txt: LF line endings, two spaces, relative forward-slash paths, every file except itself; then re-read and re-hash."""
    files = sorted(p for p in Path(lp(out)).rglob("*") if p.is_file() and p.name != "SHA256_MANIFEST.txt")
    root = Path(lp(out))
    lines = [f"{sha(p)}  {p.relative_to(root).as_posix()}" for p in files]
    with open(lp(out / "SHA256_MANIFEST.txt"), "wb") as f:
        f.write(("\n".join(lines) + "\n").encode("utf-8"))
    back = (root / "SHA256_MANIFEST.txt").read_bytes().decode("utf-8").splitlines()
    okc = sum(1 for l in back if sha(root / l.split("  ", 1)[1]) == l.split("  ", 1)[0])
    if okc != len(files) or len(back) != len(files) or b"\r" in (root / "SHA256_MANIFEST.txt").read_bytes():
        raise SystemExit(f"manifest verification failed: {okc}/{len(files)} lines verify")
    return okc


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("profile"); ap.add_argument("out_dir"); ap.add_argument("--build-mode", default="RELEASE", choices=("RELEASE", "CANDIDATE"))
    a = ap.parse_args(argv)
    try:
        rep = run(a.profile, a.out_dir, a.build_mode)
    except SystemExit as e:
        if isinstance(e.code, int):
            raise
        print(f"ENGINE STATUS: COULD NOT RUN — {e.code} — exit {EXIT_ERROR}"); sys.exit(EXIT_ERROR)
    except Exception as e:
        print(f"ENGINE STATUS: CRASHED — {type(e).__name__}: {e} — exit {EXIT_ERROR}"); traceback.print_exc(); sys.exit(EXIT_ERROR)
    for fmt, v in rep["verdicts"].items():
        print(f"{fmt.upper():9} {v['status']:26} not PASS: {v['mandatory_not_pass'] or 'none'}")
    print(f"SPIDERWEB STATUS: {rep['overall']} — outputs in {a.out_dir} — exit {rep['exit_code']}")
    sys.exit(rep["exit_code"])


if __name__ == "__main__":
    main()
