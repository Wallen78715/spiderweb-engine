#!/usr/bin/env python3
"""Planted-defect fixtures for the package verifier (spiderweb_package.py). Every fixture is a COPY of the World Wild Web I files in
inputs/WWW_I_phone_mirror (themselves verified byte copies of the phone mirror) with exactly one planted defect; the originals are only read.
Writes control_arm/pkg_fixtures/<ID>/ (changed files only) and control_arm/pkg_fixtures/<ID>.json (a book profile), plus PKG_FIXTURES.json
with the sha256 of every file. Refuses to overwrite. Run with C:/Python315/python.exe (PyMuPDF + Pillow)."""
import hashlib, json, re, shutil, sys, zipfile
from pathlib import Path
import pymupdf as fitz
from PIL import Image

ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
W = ENG / "inputs" / "WWW_I_phone_mirror"
D = ENG / "control_arm" / "pkg_fixtures"
TTF = r"C:\Windows\Fonts\arial.ttf"
ORIG = {"interior_paperback": W / "WWW_I_PAPERBACK_INTERIOR.pdf", "interior_hardcover": W / "WWW_I_HARDCOVER_INTERIOR.pdf",
        "cover_paperback": W / "WWW_I_PAPERBACK_COVER.pdf", "cover_hardcover": W / "WWW_I_HARDCOVER_COVER.pdf", "epub": W / "WWW_I_KINDLE_MANUSCRIPT.epub",
        "kindle_cover": W / "WWW_I_KINDLE_COVER.jpg", "metadata": W / "WWW_I_KDP_METADATA.md"}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


if D.exists():
    raise SystemExit(f"{D} exists: refusing to overwrite")
D.mkdir(parents=True)
CLEAN_META = D / "_clean_metadata" / "WWW_I_KDP_METADATA.md"
CLEAN_META.parent.mkdir()
meta = ORIG["metadata"].read_text(encoding="utf-8")
n_status = len(re.findall(r"(?m)^Status:.*$", meta))
assert n_status == 1, n_status
CLEAN_META.write_text(re.sub(r"(?m)^Status:.*$", "Status: SYNTHETIC CONTROL-ARM FIXTURE - a copy of the WWW I metadata whose status line was replaced so that no founder decision is pending; never a submission file", meta),
                      encoding="utf-8", newline="")
PROFILES = {}


def profile(fid, files=None, formats=("paperback", "hardcover", "kindle"), mode="CANDIDATE", meta_path=None, gate_decision=None, decision_file=None, expect=None):
    f = {k: str(v) for k, v in ORIG.items()}
    f["metadata"] = str(meta_path or CLEAN_META)
    if gate_decision:
        f["gate_decision"] = str(gate_decision)
    f.update({k: str(v) for k, v in (files or {}).items()})
    prof = {"book_id": f"FIXTURE_{fid}", "title_for_humans": f"control-arm fixture {fid} (copy of WWW I with one planted defect)", "files": f,
            "trim_in": [6, 9], "paper": "white", "bleed": False, "formats": list(formats), "founder_decision_file": str(decision_file) if decision_file else None,
            "epubcheck_jar": None, "_build_mode": mode, "_expect_fail": expect}
    (D / f"{fid}.json").write_text(json.dumps(prof, indent=1), encoding="utf-8"); PROFILES[fid] = expect


def fdir(fid):
    p = D / fid; p.mkdir(); return p


def save_pdf(doc, dst, **kw):
    doc.save(str(dst), garbage=3, deflate=True, **kw); doc.close()


# P00 clean (CANDIDATE) and P25 the same in RELEASE mode
profile("P00_CLEAN", expect=[])
profile("P25_CLEAN_RELEASE_MODE", mode="RELEASE", expect=["kindle.epubcheck"])
# P01 a named input is missing
profile("P01_MISSING_FILE", files={"kindle_cover": D / "P01_MISSING_FILE_does_not_exist.jpg"}, expect=["shared.inputs_present"])
# P02 metadata with an empty required field
d = fdir("P02_META_EMPTY_FIELD"); m = CLEAN_META.read_text(encoding="utf-8")
m2, n = re.subn(r"(?m)^(\|\s*Publishing rights\s*\|)\s*[^|]*?\s*(\|)\s*$", r"\1  \2", m); assert n == 1, n
(d / "WWW_I_KDP_METADATA.md").write_text(m2, encoding="utf-8", newline=""); profile("P02_META_EMPTY_FIELD", meta_path=d / "WWW_I_KDP_METADATA.md", expect=["shared.metadata_required_fields"])
# P03 the real metadata (release waits for founder decisions) and no decision file
profile("P03_PENDING_DECISION", meta_path=ORIG["metadata"], gate_decision=W / "WWW_I_GATE_DECISION.md", expect=["shared.founder_release_decision"])
# P04 password-protected interior
d = fdir("P04_ENCRYPTED_INTERIOR"); doc = fitz.open(ORIG["interior_paperback"])
save_pdf(doc, d / "INTERIOR.pdf", encryption=fitz.PDF_ENCRYPT_AES_256, user_pw="fixture", owner_pw="fixture-owner")
profile("P04_ENCRYPTED_INTERIOR", files={"interior_paperback": d / "INTERIOR.pdf"}, expect=["paperback.interior_pdf_valid"])
# P05 one page with the wrong trim size
d = fdir("P05_ONE_PAGE_WRONG_TRIM"); doc = fitz.open(ORIG["interior_paperback"]); pg = doc[49]
pg.set_mediabox(fitz.Rect(0, 0, 6.14 * 72, 9.21 * 72)); save_pdf(doc, d / "INTERIOR.pdf")
profile("P05_ONE_PAGE_WRONG_TRIM", files={"interior_paperback": d / "INTERIOR.pdf"}, expect=["paperback.interior_trim"])
# P06 too few pages for KDP (20)
d = fdir("P06_TOO_FEW_PAGES"); doc = fitz.open(ORIG["interior_paperback"]); doc.select(list(range(20))); save_pdf(doc, d / "INTERIOR.pdf")
profile("P06_TOO_FEW_PAGES", files={"interior_paperback": d / "INTERIOR.pdf"}, expect=["paperback.interior_page_count_range"])
# P07 a font that is not embedded (base-14 Helvetica) inside the margins
d = fdir("P07_FONT_NOT_EMBEDDED"); doc = fitz.open(ORIG["interior_paperback"]); doc[2].insert_text((72, 300), "Fixture.", fontsize=9, fontname="helv")
save_pdf(doc, d / "INTERIOR.pdf"); profile("P07_FONT_NOT_EMBEDDED", files={"interior_paperback": d / "INTERIOR.pdf"}, expect=["paperback.interior_fonts_embedded"])
# P08 text printed in the outside margin (embedded font)
d = fdir("P08_TEXT_IN_MARGIN"); doc = fitz.open(ORIG["interior_paperback"]); doc[39].insert_text((4, 324), "MARGIN", fontsize=8, fontname="F0", fontfile=TTF)
save_pdf(doc, d / "INTERIOR.pdf"); profile("P08_TEXT_IN_MARGIN", files={"interior_paperback": d / "INTERIOR.pdf"}, expect=["paperback.interior_margins"])
# P09 image-only interior (text not extractable)
d = fdir("P09_IMAGE_ONLY_INTERIOR"); src = fitz.open(ORIG["interior_paperback"]); out = fitz.open()
for pg in src:
    pix = pg.get_pixmap(dpi=40); np_ = out.new_page(width=pg.rect.width, height=pg.rect.height); np_.insert_image(np_.rect, pixmap=pix)
src.close(); save_pdf(out, d / "INTERIOR.pdf"); profile("P09_IMAGE_ONLY_INTERIOR", files={"interior_paperback": d / "INTERIOR.pdf"}, expect=["paperback.interior_text_extractable"])
# P10 production residue printed in the body (embedded font, inside the margins)
d = fdir("P10_RESIDUE_TODO"); doc = fitz.open(ORIG["interior_paperback"]); doc[59].insert_text((80, 600), "TODO: confirm this figure", fontsize=9, fontname="F0", fontfile=TTF)
save_pdf(doc, d / "INTERIOR.pdf"); profile("P10_RESIDUE_TODO", files={"interior_paperback": d / "INTERIOR.pdf"}, expect=["paperback.interior_no_production_residue"])
# P11 metadata names a different author than the book
d = fdir("P11_AUTHOR_MISMATCH"); m2, n = re.subn(r"(?m)^(\|\s*Author\s*\|)\s*[^|]*?\s*(\|)\s*$", r"\1 Somebody Else \2", CLEAN_META.read_text(encoding="utf-8")); assert n == 1, n
(d / "WWW_I_KDP_METADATA.md").write_text(m2, encoding="utf-8", newline=""); profile("P11_AUTHOR_MISMATCH", meta_path=d / "WWW_I_KDP_METADATA.md", expect=["paperback.title_author_on_title_page"])
# P12 chapter 7 missing from the print interior (pages 91-107 removed)
d = fdir("P12_MISSING_CHAPTER"); doc = fitz.open(ORIG["interior_paperback"])
first = doc[90].get_text("text").strip().splitlines()[0]; after = doc[107].get_text("text").strip().splitlines()[0]
assert first.startswith("Chapter 7") and after.startswith("Chapter 8"), (first, after)
doc.select([i for i in range(doc.page_count) if not (90 <= i <= 106)]); save_pdf(doc, d / "INTERIOR.pdf")
profile("P12_MISSING_CHAPTER", files={"interior_paperback": d / "INTERIOR.pdf"}, expect=["paperback.chapter_sequence"])
# P13 cover file with two pages
d = fdir("P13_COVER_TWO_PAGES"); doc = fitz.open(ORIG["cover_paperback"]); doc.fullcopy_page(0); save_pdf(doc, d / "COVER.pdf")
profile("P13_COVER_TWO_PAGES", files={"cover_paperback": d / "COVER.pdf"}, expect=["paperback.cover_pdf_valid"])
# P14 cover 0.5 in too narrow (wrong dimensions)
d = fdir("P14_COVER_WRONG_SIZE"); src = fitz.open(ORIG["cover_paperback"]); r = src[0].rect; out = fitz.open()
np_ = out.new_page(width=r.width - 36, height=r.height); np_.show_pdf_page(np_.rect, src, 0, keep_proportion=False); src.close(); save_pdf(out, d / "COVER.pdf")
profile("P14_COVER_WRONG_SIZE", files={"cover_paperback": d / "COVER.pdf"}, expect=["paperback.cover_geometry"])
# P15 / P18 cover artwork below 300 ppi (rasterised at 150 dpi into a same-size page)
for fid, key in (("P15_COVER_LOW_RES", "cover_paperback"), ("P18_HARDCOVER_COVER_LOW_RES", "cover_hardcover")):
    d = fdir(fid); src = fitz.open(ORIG[key]); r = src[0].rect; pix = src[0].get_pixmap(dpi=150); out = fitz.open()
    np_ = out.new_page(width=r.width, height=r.height); np_.insert_image(np_.rect, pixmap=pix); src.close(); save_pdf(out, d / "COVER.pdf")
    profile(fid, files={key: d / "COVER.pdf"}, expect=[("paperback.cover_image_resolution" if key == "cover_paperback" else "hardcover.hardcover_cover_image_resolution")])
# P16 hardcover interior too short (60 pages; hardcover only)
d = fdir("P16_HARDCOVER_TOO_SHORT"); doc = fitz.open(ORIG["interior_hardcover"]); doc.select(list(range(60))); save_pdf(doc, d / "INTERIOR.pdf")
profile("P16_HARDCOVER_TOO_SHORT", files={"interior_hardcover": d / "INTERIOR.pdf"}, formats=("hardcover",), expect=["hardcover.hardcover_interior_rules"])
# P17 hardcover cover = the paperback cover (too small for a case wrap)
profile("P17_HARDCOVER_COVER_TOO_SMALL", files={"cover_hardcover": ORIG["cover_paperback"]}, expect=["hardcover.hardcover_cover_valid"])


def epub_variant(fid, fn):
    d = fdir(fid); dst = d / "BOOK.epub"
    with zipfile.ZipFile(ORIG["epub"]) as zi, zipfile.ZipFile(dst, "w") as zo:
        items = [(i, zi.read(i.filename)) for i in zi.infolist()]
        for info, data in fn(items):
            zo.writestr(info, data, compress_type=info.compress_type)
    return dst


def edit(name, f):
    def g(items):
        return [(i, f(b) if i.filename == name else b) for i, b in items]
    return g


def compress_mimetype(items):
    out = []
    for i, b in items:
        if i.filename == "mimetype":
            i = zipfile.ZipInfo("mimetype", date_time=i.date_time); i.compress_type = zipfile.ZIP_DEFLATED
        out.append((i, b))
    return out


def drop_ch7(items):
    out = []
    for i, b in items:
        if i.filename == "EPUB/text/ch008.xhtml":
            continue
        if i.filename == "EPUB/nav.xhtml":
            b, n = re.subn(rb'<li[^>]*>\s*<a[^>]*href="text/ch008\.xhtml[^"]*"[^>]*>.*?</a>\s*(?:<ol>.*?</ol>\s*)?</li>', b"", b, flags=re.S); assert n >= 1, ("nav", n)
        if i.filename == "EPUB/content.opf":
            b, n1 = re.subn(rb'<item\b[^>]*href="text/ch008\.xhtml"[^>]*/>', b"", b); b, n2 = re.subn(rb'<itemref idref="ch008_xhtml"\s*/>', b"", b); assert n1 == 1 and n2 == 1, (n1, n2)
        if i.filename == "EPUB/toc.ncx":
            b = re.sub(rb'<navPoint\b[^>]*>\s*<navLabel>\s*<text>Chapter 7\b.*?</navPoint>', b"", b, flags=re.S)
        out.append((i, b))
    return out


CH = "EPUB/text/ch004.xhtml"
p = epub_variant("P19_EPUB_BROKEN_STRUCTURE", compress_mimetype); profile("P19_EPUB_BROKEN_STRUCTURE", files={"epub": p}, expect=["kindle.epub_structure"])
p = epub_variant("P20_EPUB_SCRIPT", edit(CH, lambda b: b.replace(b"</body>", b"<script>document.title='x'</script></body>", 1))); profile("P20_EPUB_SCRIPT", files={"epub": p}, expect=["kindle.epub_active_content"])
p = epub_variant("P21_EPUB_WRONG_TITLE", edit("EPUB/content.opf", lambda b: b.replace(b">The Humanity Test</dc:title>", b">The Humanity Test (Draft)</dc:title>", 1)))
profile("P21_EPUB_WRONG_TITLE", files={"epub": p}, expect=["kindle.epub_metadata_matches"])
p = epub_variant("P22_EPUB_RESIDUE", edit(CH, lambda b: b.replace(b"</body>", b"<p>TODO: add the missing source here</p></body>", 1))); profile("P22_EPUB_RESIDUE", files={"epub": p}, expect=["kindle.epub_no_production_residue"])
d = fdir("P23_KINDLE_COVER_WRONG_SIZE")
with Image.open(ORIG["kindle_cover"]) as im:
    im.convert("RGB").resize((1600, 2400)).save(d / "KINDLE_COVER.jpg", "JPEG", quality=92)
profile("P23_KINDLE_COVER_WRONG_SIZE", files={"kindle_cover": d / "KINDLE_COVER.jpg"}, expect=["kindle.kindle_cover_image"])
p = epub_variant("P24_EPUB_MISSING_CHAPTER", drop_ch7); profile("P24_EPUB_MISSING_CHAPTER", files={"epub": p}, expect=["kindle.chapter_sequence"])
# P26 founder decision file that says it is a test file; P27 a decision that HOLDS a gate
d = fdir("P26_DECISION_MARKED_TEST"); (d / "DECISION.txt").write_text("TEST_ONLY synthetic decision written by the control-arm generator. Close RT-536, RT-537 and RT-538.\n", encoding="utf-8")
profile("P26_DECISION_MARKED_TEST", meta_path=ORIG["metadata"], gate_decision=W / "WWW_I_GATE_DECISION.md", decision_file=d / "DECISION.txt", expect=["shared.founder_release_decision"])
d = fdir("P27_DECISION_HOLDS_A_GATE"); (d / "DECISION.txt").write_text("Fixture: close RT-536 and RT-538. Hold RT-537 until the permissions arrive.\n", encoding="utf-8")
profile("P27_DECISION_HOLDS_A_GATE", meta_path=ORIG["metadata"], gate_decision=W / "WWW_I_GATE_DECISION.md", decision_file=d / "DECISION.txt", expect=["shared.founder_release_decision"])
files = {str(q.relative_to(D)).replace("\\", "/"): sha(q) for q in sorted(D.rglob("*")) if q.is_file()}
(D / "PKG_FIXTURES.json").write_text(json.dumps({"base": str(W), "originals_sha256": {k: sha(v) for k, v in ORIG.items()}, "expect": PROFILES, "files": files}, indent=1), encoding="utf-8")
print(f"{len(PROFILES)} fixtures, {len(files)} files")
for k, v in PROFILES.items():
    print(f"  {k:32} expect FAIL: {v}")
