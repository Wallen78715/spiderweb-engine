#!/usr/bin/env python3
"""spw_fixtures.py -- generates, offline and from this folder alone, the binary fixtures the SPIDERWEB tests need.

  python samples/spw_fixtures.py e2e     [--eng DIR]                   two Kindle-cover JPEGs and one SQLite file for the end-to-end suites (control_arm/fixtures/covers, db)
  python samples/spw_fixtures.py sample  [--out DIR] [--books DIR]     ONE SYNTHETIC sample book (made-up text that says so): two interior PDFs, two cover PDFs, an EPUB,
                                                                        a Kindle cover JPEG, KDP metadata (clean and pending), and two book profiles
  python samples/spw_fixtures.py pkgfix  --sample DIR --out DIR        the planted-defect fixtures of the package verifier (P00-P29), built from the synthetic sample

The original fixtures were built from the founder's book and are not shipped. Needs PyMuPDF (import pymupdf) and Pillow; the sample EPUB needs pandoc on PATH.
No network. Refuses to overwrite. Nothing here contains text of any real book."""
import argparse, hashlib, importlib.util, json, os, re, shutil, sqlite3, subprocess, sys, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENG = HERE.parent
TITLE = "The Synthetic Sample Book"
SUBTITLE = "A Made-Up Book for Testing the Spiderweb Verifier"
AUTHOR = "Sample Author"
PAGES = 130
CH_TITLES = ["The Made-Up Beginning", "A Second Invented Part", "Numbers Without Meaning", "The Third Pretend Idea", "Filler For The Margins", "Words Placed By A Script",
             "The Seventh Synthetic Stretch", "A Short Eighth Piece", "Nearly The End", "The Last Made-Up Words"]
CH_START = [3, 17, 31, 45, 59, 74, 90, 107, 116, 123]      # page index (0-based) where chapter k starts; chapter 7 = 90..106, chapter 8 starts at 107
SENT = ["This paragraph is made up. It belongs to the synthetic sample book that ships with the Spiderweb verifier and means nothing at all.",
        "Nobody wrote these words for a reader: a script generated them so that every page has real, extractable text to measure.",
        "The margins, the fonts and the headings of this file are the things under test; the sentences are only filler.",
        "If you can read this, the sample book is doing its job: it lets the verifier run on a machine that holds none of the founder's books.",
        "Any resemblance to a real book is an accident of the generator. The people and places named here do not exist.",
        "A made-up sentence can still be measured: its width, its line height and its distance from the edge of the page.",
        "The verifier checks the trim size, the page count, the embedded fonts, the margins and the order of the headings.",
        "Nothing in this book has been published, sent or shared, and nothing in it is a submission to any store."]


def load_canonical():
    p = ENG / "engine" / "publish_pipeline_v1.8.1_failclosed.py"
    spec = importlib.util.spec_from_file_location("spw_canonical_v181", p); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def font_buffer():
    import pymupdf as fitz
    for name in ("notos", "figo", "spacemo", "tiro", "helv"):
        try:
            f = fitz.Font(name); b = f.buffer
            if b and len(b) > 5000: return bytes(b), "pymupdf-builtin:" + name
        except Exception:
            pass
    for p in (os.environ.get("SPW_TTF", ""), "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"):
        if p and os.path.exists(p): return open(p, "rb").read(), p
    raise SystemExit("no embeddable font found: set SPW_TTF to a .ttf file")


def body(k, j, n=8):
    return " ".join(SENT[(k * 3 + j + i) % len(SENT)] for i in range(n))


def interior(path, pages, fbuf):
    import pymupdf as fitz
    eng = load_canonical(); gutter, band = eng.band_for(pages); gx = gutter * 72 + 8; ox = 0.55 * 72; W, H = 432.0, 648.0
    doc = fitz.open(); starts = {s: k for k, s in enumerate(CH_START)}
    for i in range(pages):
        pg = doc.new_page(width=W, height=H); pg.insert_font(fontname="SBF", fontbuffer=fbuf)
        recto = (i % 2 == 0); x0, x1 = (gx, W - ox) if recto else (ox, W - gx)
        top = fitz.Rect(x0, 0.8 * 72, x1, 0.8 * 72 + 120); main = fitz.Rect(x0, 0.8 * 72, x1, H - 0.8 * 72)
        if i == 0:
            pg.insert_textbox(fitz.Rect(x0, 150, x1, 200), TITLE, fontsize=22, fontname="SBF", align=1)
            pg.insert_textbox(fitz.Rect(x0, 205, x1, 270), SUBTITLE, fontsize=13, fontname="SBF", align=1)
            pg.insert_textbox(fitz.Rect(x0, 300, x1, 330), AUTHOR, fontsize=14, fontname="SBF", align=1)
            pg.insert_textbox(fitz.Rect(x0, 360, x1, 440), "A synthetic sample book. Every word in it is made up, and the book says so on every page that matters.", fontsize=10, fontname="SBF", align=1)
        elif i == 1:
            pg.insert_textbox(main, "Synthetic sample book. Copyright: none; the text is made up for testing. No ISBN. This file was generated by samples/spw_fixtures.py. It is not a real book and must never be uploaded anywhere.", fontsize=10, fontname="SBF")
        elif i == 2:
            pg.insert_textbox(fitz.Rect(x0, 0.8 * 72, x1, 0.8 * 72 + 30), "Contents", fontsize=16, fontname="SBF")
            pg.insert_textbox(fitz.Rect(x0, 0.8 * 72 + 40, x1, H - 0.8 * 72), "\n".join("Chapter %d: %s" % (k + 1, t) for k, t in enumerate(CH_TITLES)), fontsize=11, fontname="SBF")
        elif i in starts:
            k = starts[i]
            pg.insert_textbox(top, "Chapter %d: %s" % (k + 1, CH_TITLES[k]), fontsize=16, fontname="SBF")
            pg.insert_textbox(fitz.Rect(x0, 0.8 * 72 + 40, x1, H - 0.8 * 72), body(k, 0), fontsize=10, fontname="SBF")
        else:
            k = max(j for j, s in enumerate(CH_START) if s <= i) if i >= CH_START[0] else 0
            pg.insert_textbox(main, body(k, i - CH_START[k]), fontsize=10, fontname="SBF")
    doc.set_metadata({"title": TITLE, "author": AUTHOR, "creator": "samples/spw_fixtures.py (synthetic)"})
    doc.save(str(path), garbage=4, deflate=True); doc.close()


def cover(path, pages, extra=0.0):
    import pymupdf as fitz
    eng = load_canonical(); spine = pages * eng.SPINE_FACTOR["white"]
    w = eng.BLEED + 6 + spine + 6 + eng.BLEED + extra; h = eng.BLEED + 9 + eng.BLEED + extra
    doc = fitz.open(); pg = doc.new_page(width=w * 72, height=h * 72)
    pg.draw_rect(pg.rect, color=None, fill=(0.08, 0.16, 0.32))
    fx = (eng.BLEED + extra / 2 + 6 + spine) * 72 + 36
    pg.insert_text((fx, 250), TITLE, fontsize=26, fontname="helv", color=(1, 1, 1)); pg.insert_text((fx, 290), "SYNTHETIC SAMPLE - MADE UP", fontsize=12, fontname="helv", color=(1, 1, 1))
    pg.insert_text((60, 300), "Made-up back cover. Nothing here is a real book.", fontsize=11, fontname="helv", color=(1, 1, 1))
    doc.save(str(path), garbage=3, deflate=True); doc.close()


def kindle_jpg(path, size=(1600, 2560)):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", size, (20, 40, 90)); d = ImageDraw.Draw(im)
    d.rectangle([80, 80, size[0] - 80, size[1] - 80], outline=(255, 255, 255), width=12)
    d.rectangle([160, 600, size[0] - 160, 700], fill=(200, 60, 60))
    try:
        from PIL import ImageFont
        f = ImageFont.load_default(size=90)
    except Exception:
        f = None
    d.text((180, 900), "THE SYNTHETIC SAMPLE BOOK", fill=(255, 255, 255), font=f); d.text((180, 1050), "MADE UP FOR TESTING", fill=(255, 255, 255), font=f)
    im.save(str(path), "JPEG", quality=90)


def metadata_md(pending):
    status = ("Status: SYNTHETIC SAMPLE (pending variant). The release WAITS FOR YOUR GATE DECISIONS (RT-536, RT-537, RT-538); these identifiers are made up for testing."
              if pending else "Status: SYNTHETIC SAMPLE: a made-up record for testing the Spiderweb verifier; no founder decision is pending; never a submission file")
    return "\n".join(["# KDP metadata - SYNTHETIC SAMPLE BOOK (made up)", "", status, "", "| KDP field | Enter |", "|---|---|", "| Language | English |", "| Book title | %s |" % TITLE,
                      "| Subtitle | %s |" % SUBTITLE, "| Author | %s |" % AUTHOR, "| Publishing rights | I own the copyright and I hold necessary publishing rights |",
                      "| Territories | All territories (worldwide rights) |", "", "## Description", "",
                      "This description is made up. The Synthetic Sample Book exists only so that the Spiderweb verifier can be run by someone who holds none of the founder's books. It has ten made-up chapters and no real content.",
                      "", "## Keywords", ""] + ["%d. synthetic sample %d" % (i, i) for i in range(1, 8)] + ["", "## Categories", "", "1. Reference / Test Data", "2. Computers / Software Testing", "", "## AI-generated content", "",
                      "Yes. Every word of the sample book was generated by a script for testing; no person wrote it.", ""])


def epub(path, cover_jpg):
    md = ["---", "title: " + TITLE, "subtitle: " + SUBTITLE, "author: " + AUTHOR, "lang: en-GB", "---", "", "This is the front matter of a synthetic sample book. Every word is made up for testing.", ""]
    for k in range(len(CH_TITLES)):
        md += ["# Chapter %d: %s" % (k + 1, CH_TITLES[k]), "", body(k, 0, 5), "", body(k, 1, 5), ""]
    src = Path(path).with_suffix(".src.md"); src.write_text("\n".join(md), encoding="utf-8", newline="\n")
    env = dict(os.environ, SOURCE_DATE_EPOCH="1767225600")
    r = subprocess.run(["pandoc", str(src), "-f", "markdown", "-t", "epub3", "-o", str(path), "--toc", "--epub-cover-image", str(cover_jpg)], capture_output=True, text=True, env=env)
    src.unlink()
    if r.returncode: raise SystemExit("pandoc failed: " + r.stderr[-400:])


def cmd_sample(a):
    out = Path(a.out).resolve()
    if out.exists() and any(out.iterdir()): raise SystemExit("%s exists and is not empty: refusing to overwrite" % out)
    out.mkdir(parents=True, exist_ok=True); fbuf, fsrc = font_buffer(); P = "SYNTHETIC_SAMPLE_"
    interior(out / (P + "PAPERBACK_INTERIOR.pdf"), PAGES, fbuf); shutil.copyfile(out / (P + "PAPERBACK_INTERIOR.pdf"), out / (P + "HARDCOVER_INTERIOR.pdf"))
    cover(out / (P + "PAPERBACK_COVER.pdf"), PAGES); cover(out / (P + "HARDCOVER_COVER.pdf"), PAGES, extra=1.2)
    kindle_jpg(out / (P + "KINDLE_COVER.jpg")); epub(out / (P + "KINDLE_MANUSCRIPT.epub"), out / (P + "KINDLE_COVER.jpg"))
    (out / (P + "KDP_METADATA.md")).write_text(metadata_md(True), encoding="utf-8", newline="\n")
    (out / (P + "KDP_METADATA_CLEAN.md")).write_text(metadata_md(False), encoding="utf-8", newline="\n")
    (out / (P + "GATE_DECISION.md")).write_text("# Synthetic gate decision record\n\nThe release WAITS FOR YOUR GATE DECISIONS (RT-536, RT-537, RT-538). The identifiers are made up. No decision has been written.\n", encoding="utf-8", newline="\n")
    files = {"interior_paperback": out / (P + "PAPERBACK_INTERIOR.pdf"), "interior_hardcover": out / (P + "HARDCOVER_INTERIOR.pdf"), "cover_paperback": out / (P + "PAPERBACK_COVER.pdf"),
             "cover_hardcover": out / (P + "HARDCOVER_COVER.pdf"), "epub": out / (P + "KINDLE_MANUSCRIPT.epub"), "kindle_cover": out / (P + "KINDLE_COVER.jpg")}
    bdir = Path(a.books).resolve() if a.books else out
    bdir.mkdir(parents=True, exist_ok=True)
    for name, meta, gate in (("SYNTHETIC_SAMPLE_CLEAN", P + "KDP_METADATA_CLEAN.md", None), ("SYNTHETIC_SAMPLE_PENDING", P + "KDP_METADATA.md", P + "GATE_DECISION.md")):
        f = {k: str(v) for k, v in files.items()}; f["metadata"] = str(out / meta)
        if gate: f["gate_decision"] = str(out / gate)
        prof = {"book_id": name, "title_for_humans": "SYNTHETIC SAMPLE BOOK (made up; not a real book)", "files": f, "trim_in": [6, 9], "paper": "white", "bleed": False,
                "formats": ["paperback", "hardcover", "kindle"], "founder_decision_file": None, "epubcheck_jar": None}
        (bdir / (name + ".json")).write_text(json.dumps(prof, indent=1), encoding="utf-8", newline="\n")
    print("sample written to %s | font source: %s | profiles in %s" % (out, fsrc, bdir))
    for f in sorted(out.iterdir()): print("  %-48s %9d" % (f.name, f.stat().st_size))


def cmd_e2e(a):
    from PIL import Image
    eng = Path(a.eng).resolve() if a.eng else ENG; fx = eng / "control_arm" / "fixtures"
    (fx / "covers").mkdir(parents=True, exist_ok=True); (fx / "db").mkdir(parents=True, exist_ok=True)
    for sz in ((1600, 2560), (1600, 2400)):
        p = fx / "covers" / ("pipe_fx_kindle_cover_%dx%d.jpg" % sz)
        if not p.exists(): kindle_jpg(p, sz)
    p = fx / "db" / "empty_handoff.db"
    if not p.exists():
        con = sqlite3.connect(str(p)); con.execute("CREATE TABLE editorial_handoff (queue_entry TEXT, imported_manuscript_id TEXT, candidate_version TEXT, import_status TEXT, candidate_sha256 TEXT)")
        con.execute("INSERT INTO editorial_handoff VALUES ('Q-SYNTH', 'M-SYNTH', 'v0', 'INGESTED', '0000000000000000000000000000000000000000000000000000000000000000')"); con.commit(); con.close()
    print("e2e binary fixtures ready in", fx)


def cmd_pkgfix(a):
    import pymupdf as fitz
    from PIL import Image
    W = Path(a.sample).resolve(); D = Path(a.out).resolve(); P = "SYNTHETIC_SAMPLE_"
    if D.exists(): raise SystemExit("%s exists: refusing to overwrite" % D)
    D.mkdir(parents=True); fbuf, _ = font_buffer()
    ORIG = {"interior_paperback": W / (P + "PAPERBACK_INTERIOR.pdf"), "interior_hardcover": W / (P + "HARDCOVER_INTERIOR.pdf"), "cover_paperback": W / (P + "PAPERBACK_COVER.pdf"),
            "cover_hardcover": W / (P + "HARDCOVER_COVER.pdf"), "epub": W / (P + "KINDLE_MANUSCRIPT.epub"), "kindle_cover": W / (P + "KINDLE_COVER.jpg"), "metadata": W / (P + "KDP_METADATA.md")}
    GATE = W / (P + "GATE_DECISION.md"); CLEAN_META = D / "_clean_metadata" / (P + "KDP_METADATA.md"); CLEAN_META.parent.mkdir()
    meta = ORIG["metadata"].read_text(encoding="utf-8"); assert len(re.findall(r"(?m)^Status:.*$", meta)) == 1
    CLEAN_META.write_text(re.sub(r"(?m)^Status:.*$", "Status: SYNTHETIC CONTROL-ARM FIXTURE - a copy of the synthetic sample metadata whose status line was replaced so that no founder decision is pending; never a submission file", meta), encoding="utf-8", newline="")
    PROFILES = {}

    def profile(fid, files=None, formats=("paperback", "hardcover", "kindle"), mode="CANDIDATE", meta_path=None, gate_decision=None, decision_file=None, expect=None):
        f = {k: str(v) for k, v in ORIG.items()}; f["metadata"] = str(meta_path or CLEAN_META)
        if gate_decision: f["gate_decision"] = str(gate_decision)
        f.update({k: str(v) for k, v in (files or {}).items()})
        prof = {"book_id": "FIXTURE_" + fid, "title_for_humans": "control-arm fixture %s (copy of the synthetic sample with one planted defect)" % fid, "files": f, "trim_in": [6, 9], "paper": "white", "bleed": False,
                "formats": list(formats), "founder_decision_file": str(decision_file) if decision_file else None, "epubcheck_jar": None, "_build_mode": mode, "_expect_fail": expect}
        (D / (fid + ".json")).write_text(json.dumps(prof, indent=1), encoding="utf-8"); PROFILES[fid] = expect

    def fdir(fid):
        p = D / fid; p.mkdir(); return p

    def save(doc, dst, **kw):
        doc.save(str(dst), garbage=3, deflate=True, **kw); doc.close()

    profile("P00_CLEAN", expect=[]); profile("P25_CLEAN_RELEASE_MODE", mode="RELEASE", expect=["kindle.epubcheck"])
    profile("P01_MISSING_FILE", files={"kindle_cover": D / "P01_MISSING_FILE_does_not_exist.jpg"}, expect=["shared.inputs_present"])
    d = fdir("P02_META_EMPTY_FIELD"); m = CLEAN_META.read_text(encoding="utf-8"); m2, n = re.subn(r"(?m)^(\|\s*Publishing rights\s*\|)\s*[^|]*?\s*(\|)\s*$", r"\1  \2", m); assert n == 1, n
    (d / (P + "KDP_METADATA.md")).write_text(m2, encoding="utf-8", newline=""); profile("P02_META_EMPTY_FIELD", meta_path=d / (P + "KDP_METADATA.md"), expect=["shared.metadata_required_fields"])
    profile("P03_PENDING_DECISION", meta_path=ORIG["metadata"], gate_decision=GATE, expect=["shared.founder_release_decision"])
    d = fdir("P04_ENCRYPTED_INTERIOR"); doc = fitz.open(ORIG["interior_paperback"]); save(doc, d / "INTERIOR.pdf", encryption=fitz.PDF_ENCRYPT_AES_256, user_pw="fixture", owner_pw="fixture-owner")
    profile("P04_ENCRYPTED_INTERIOR", files={"interior_paperback": d / "INTERIOR.pdf"}, expect=["paperback.interior_pdf_valid"])
    d = fdir("P05_ONE_PAGE_WRONG_TRIM"); doc = fitz.open(ORIG["interior_paperback"]); doc[49].set_mediabox(fitz.Rect(0, 0, 6.14 * 72, 9.21 * 72)); save(doc, d / "INTERIOR.pdf")
    profile("P05_ONE_PAGE_WRONG_TRIM", files={"interior_paperback": d / "INTERIOR.pdf"}, expect=["paperback.interior_trim"])
    d = fdir("P06_TOO_FEW_PAGES"); doc = fitz.open(ORIG["interior_paperback"]); doc.select(list(range(20))); save(doc, d / "INTERIOR.pdf")
    profile("P06_TOO_FEW_PAGES", files={"interior_paperback": d / "INTERIOR.pdf"}, expect=["paperback.interior_page_count_range"])
    d = fdir("P07_FONT_NOT_EMBEDDED"); doc = fitz.open(ORIG["interior_paperback"]); doc[2].insert_text((72, 300), "Fixture.", fontsize=9, fontname="helv"); save(doc, d / "INTERIOR.pdf")
    profile("P07_FONT_NOT_EMBEDDED", files={"interior_paperback": d / "INTERIOR.pdf"}, expect=["paperback.interior_fonts_embedded"])
    d = fdir("P08_TEXT_IN_MARGIN"); doc = fitz.open(ORIG["interior_paperback"]); doc[39].insert_font(fontname="F0", fontbuffer=fbuf); doc[39].insert_text((4, 324), "MARGIN", fontsize=8, fontname="F0"); save(doc, d / "INTERIOR.pdf")
    profile("P08_TEXT_IN_MARGIN", files={"interior_paperback": d / "INTERIOR.pdf"}, expect=["paperback.interior_margins"])
    d = fdir("P09_IMAGE_ONLY_INTERIOR"); src = fitz.open(ORIG["interior_paperback"]); out = fitz.open()
    for pg in src:
        pix = pg.get_pixmap(dpi=40); np_ = out.new_page(width=pg.rect.width, height=pg.rect.height); np_.insert_image(np_.rect, pixmap=pix)
    src.close(); save(out, d / "INTERIOR.pdf"); profile("P09_IMAGE_ONLY_INTERIOR", files={"interior_paperback": d / "INTERIOR.pdf"}, expect=["paperback.interior_text_extractable"])
    d = fdir("P10_RESIDUE_TODO"); doc = fitz.open(ORIG["interior_paperback"]); doc[59].insert_font(fontname="F0", fontbuffer=fbuf); doc[59].insert_text((80, 600), "TODO: confirm this figure", fontsize=9, fontname="F0"); save(doc, d / "INTERIOR.pdf")
    profile("P10_RESIDUE_TODO", files={"interior_paperback": d / "INTERIOR.pdf"}, expect=["paperback.interior_no_production_residue"])
    d = fdir("P11_AUTHOR_MISMATCH"); m2, n = re.subn(r"(?m)^(\|\s*Author\s*\|)\s*[^|]*?\s*(\|)\s*$", r"\1 Somebody Else \2", CLEAN_META.read_text(encoding="utf-8")); assert n == 1, n
    (d / (P + "KDP_METADATA.md")).write_text(m2, encoding="utf-8", newline=""); profile("P11_AUTHOR_MISMATCH", meta_path=d / (P + "KDP_METADATA.md"), expect=["paperback.title_author_on_title_page"])
    d = fdir("P12_MISSING_CHAPTER"); doc = fitz.open(ORIG["interior_paperback"]); first = doc[CH_START[6]].get_text("text").strip().splitlines()[0]; after = doc[CH_START[7]].get_text("text").strip().splitlines()[0]
    assert first.startswith("Chapter 7") and after.startswith("Chapter 8"), (first, after)
    doc.select([i for i in range(doc.page_count) if not (CH_START[6] <= i < CH_START[7])]); save(doc, d / "INTERIOR.pdf"); profile("P12_MISSING_CHAPTER", files={"interior_paperback": d / "INTERIOR.pdf"}, expect=["paperback.chapter_sequence"])
    d = fdir("P13_COVER_TWO_PAGES"); doc = fitz.open(ORIG["cover_paperback"]); doc.fullcopy_page(0); save(doc, d / "COVER.pdf"); profile("P13_COVER_TWO_PAGES", files={"cover_paperback": d / "COVER.pdf"}, expect=["paperback.cover_pdf_valid"])
    d = fdir("P14_COVER_WRONG_SIZE"); src = fitz.open(ORIG["cover_paperback"]); r = src[0].rect; out = fitz.open(); np_ = out.new_page(width=r.width - 36, height=r.height)
    np_.show_pdf_page(np_.rect, src, 0, keep_proportion=False); src.close(); save(out, d / "COVER.pdf"); profile("P14_COVER_WRONG_SIZE", files={"cover_paperback": d / "COVER.pdf"}, expect=["paperback.cover_geometry"])
    for fid, key in (("P15_COVER_LOW_RES", "cover_paperback"), ("P18_HARDCOVER_COVER_LOW_RES", "cover_hardcover")):
        d = fdir(fid); src = fitz.open(ORIG[key]); r = src[0].rect; pix = src[0].get_pixmap(dpi=150); out = fitz.open(); np_ = out.new_page(width=r.width, height=r.height); np_.insert_image(np_.rect, pixmap=pix); src.close(); save(out, d / "COVER.pdf")
        profile(fid, files={key: d / "COVER.pdf"}, expect=[("paperback.cover_image_resolution" if key == "cover_paperback" else "hardcover.hardcover_cover_image_resolution")])
    d = fdir("P16_HARDCOVER_TOO_SHORT"); doc = fitz.open(ORIG["interior_hardcover"]); doc.select(list(range(60))); save(doc, d / "INTERIOR.pdf")
    profile("P16_HARDCOVER_TOO_SHORT", files={"interior_hardcover": d / "INTERIOR.pdf"}, formats=("hardcover",), expect=["hardcover.hardcover_interior_rules"])
    profile("P17_HARDCOVER_COVER_TOO_SMALL", files={"cover_hardcover": ORIG["cover_paperback"]}, expect=["hardcover.hardcover_cover_valid"])

    def epub_variant(fid, fn):
        d = fdir(fid); dst = d / "BOOK.epub"
        with zipfile.ZipFile(ORIG["epub"]) as zi, zipfile.ZipFile(dst, "w") as zo:
            for info, data in fn([(i, zi.read(i.filename)) for i in zi.infolist()]): zo.writestr(info, data, compress_type=info.compress_type)
        return dst

    def edit(name, f):
        return lambda items: [(i, f(b) if i.filename == name else b) for i, b in items]

    def compress_mimetype(items):
        out = []
        for i, b in items:
            if i.filename == "mimetype": i = zipfile.ZipInfo("mimetype", date_time=i.date_time); i.compress_type = zipfile.ZIP_DEFLATED
            out.append((i, b))
        return out

    def drop_ch7(items):
        out = []
        for i, b in items:
            if i.filename == "EPUB/text/ch008.xhtml": continue
            if i.filename == "EPUB/nav.xhtml":
                b, n = re.subn(rb'<li[^>]*>\s*<a[^>]*href="text/ch008\.xhtml[^"]*"[^>]*>.*?</a>\s*(?:<ol>.*?</ol>\s*)?</li>', b"", b, flags=re.S); assert n >= 1, ("nav", n)
            if i.filename == "EPUB/content.opf":
                b, n1 = re.subn(rb'<item\b[^>]*href="text/ch008\.xhtml"[^>]*/>', b"", b); b, n2 = re.subn(rb'<itemref idref="ch008_xhtml"\s*/>', b"", b); assert n1 == 1 and n2 == 1, (n1, n2)
            if i.filename == "EPUB/toc.ncx": b = re.sub(rb'<navPoint\b[^>]*>\s*<navLabel>\s*<text>Chapter 7\b.*?</navPoint>', b"", b, flags=re.S)
            out.append((i, b))
        return out
    CH = "EPUB/text/ch004.xhtml"
    p = epub_variant("P19_EPUB_BROKEN_STRUCTURE", compress_mimetype); profile("P19_EPUB_BROKEN_STRUCTURE", files={"epub": p}, expect=["kindle.epub_structure"])
    p = epub_variant("P20_EPUB_SCRIPT", edit(CH, lambda b: b.replace(b"</body>", b"<script>document.title='x'</script></body>", 1))); profile("P20_EPUB_SCRIPT", files={"epub": p}, expect=["kindle.epub_active_content"])
    p = epub_variant("P21_EPUB_WRONG_TITLE", edit("EPUB/content.opf", lambda b: b.replace(b">" + TITLE.encode() + b"</dc:title>", b">" + TITLE.encode() + b" (Draft)</dc:title>", 1))); profile("P21_EPUB_WRONG_TITLE", files={"epub": p}, expect=["kindle.epub_metadata_matches"])
    p = epub_variant("P22_EPUB_RESIDUE", edit(CH, lambda b: b.replace(b"</body>", b"<p>TODO: add the missing source here</p></body>", 1))); profile("P22_EPUB_RESIDUE", files={"epub": p}, expect=["kindle.epub_no_production_residue"])
    d = fdir("P23_KINDLE_COVER_WRONG_SIZE")
    with Image.open(ORIG["kindle_cover"]) as im: im.convert("RGB").resize((1600, 2400)).save(d / "KINDLE_COVER.jpg", "JPEG", quality=92)
    profile("P23_KINDLE_COVER_WRONG_SIZE", files={"kindle_cover": d / "KINDLE_COVER.jpg"}, expect=["kindle.kindle_cover_image"])
    p = epub_variant("P24_EPUB_MISSING_CHAPTER", drop_ch7); profile("P24_EPUB_MISSING_CHAPTER", files={"epub": p}, expect=["kindle.chapter_sequence"])
    for fid, txt, exp, mode in (("P26_DECISION_MARKED_TEST", "TEST_ONLY synthetic decision written by the control-arm generator. Close RT-536, RT-537 and RT-538.\n", ["shared.founder_release_decision"], "CANDIDATE"),
                                ("P27_DECISION_HOLDS_A_GATE", "Fixture: close RT-536 and RT-538. Hold RT-537 until the permissions arrive.\n", ["shared.founder_release_decision"], "CANDIDATE"),
                                ("P28_DECISION_NEGATED", "Fixture for the control arm: do not close RT-537 yet. Close RT-536 and RT-538.\n", ["shared.founder_release_decision"], "CANDIDATE"),
                                ("P29_DECISION_CLOSES_ALL_PARSER_CONTROL", "Parser fixture for the control arm, not a decision about any book: close RT-536, RT-537 and RT-538 with the stated limitations.\n", [], "CANDIDATE")):
        d = fdir(fid); (d / "DECISION.txt").write_text(txt, encoding="utf-8"); profile(fid, meta_path=ORIG["metadata"], gate_decision=GATE, decision_file=d / "DECISION.txt", expect=exp, mode=mode)
    def sha(q): return hashlib.sha256(Path(q).read_bytes()).hexdigest()
    files = {str(q.relative_to(D)).replace("\\", "/"): sha(q) for q in sorted(D.rglob("*")) if q.is_file()}
    (D / "PKG_FIXTURES.json").write_text(json.dumps({"base": str(W), "originals_sha256": {k: sha(v) for k, v in ORIG.items()}, "expect": PROFILES, "files": files}, indent=1), encoding="utf-8")
    print("%d fixtures, %d files in %s" % (len(PROFILES), len(files), D))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("cmd", choices=("e2e", "sample", "pkgfix"))
    ap.add_argument("--eng"); ap.add_argument("--out", default=str(HERE / "synthetic_sample_book" / "files")); ap.add_argument("--books"); ap.add_argument("--sample", default=str(HERE / "synthetic_sample_book" / "files"))
    a = ap.parse_args(); {"e2e": cmd_e2e, "sample": cmd_sample, "pkgfix": cmd_pkgfix}[a.cmd](a)


if __name__ == "__main__":
    main()
