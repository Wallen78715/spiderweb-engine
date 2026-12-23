#!/usr/bin/env python3
"""v182j2 COPY of tests/test_gate_units_v182j.py (11 Dec 2026). ONLY CHANGE: the U11 plant <bogus-element> was LEGAL markup (a hyphenated
name is a valid HTML custom element - EPUBCheck 5.2.1 gave it 0/0/0/0), so it is replaced by <bogus>, which is not; the legal custom
element is kept as an extra POSITIVE control (it must PASS). No assertion is removed or relaxed.
v182j COPY of tests/test_gate_units_v182.py (11 Dec 2026): U01-U10 unchanged; U11 is new - the EPUBCheck gate function epubcheck(jar, epub)
(behind both gates epubcheck and epubcheck_traceability) called on a small VALID EPUB 3 built here, on four planted defects of it that MUST
FAIL, and on three "cannot run" cases that MUST read UNAVAILABLE (never PASS). It also pins the known limit: EPUBCheck PASSes an EPUB that
declares no cover. REQUIRES EPUBCHECK_JAR + java on PATH (refuses to load otherwise). Crafted files: CA/units182j_<pid>/.
Unit-level designated tests for publish_pipeline v1.8.2 (written 10 Dec 2026). U01-U07 are copied VERBATIM in substance from
tests/test_gate_units_v181.py (the five gates revived under ADDENDUM A plus figure_assets / internal_identifiers_body). U08-U10 are new:
the three print-geometry gates that CA_RUN_002 found DEAD_CONTROL, each called directly on small crafted PDFs - planted defects that MUST
FAIL and clean inputs that MUST PASS (the positive controls prove the gate can open). Expected values come from the declaration
(declared_print_spec), never from the file under test.
PP_PATH = pipeline under test. Crafted files are written to CA/units182_<pid>/ (synthetic, never a book)."""
import importlib.util, json, os, shutil, unittest, zipfile
from pathlib import Path

import tempfile
ENG = Path(__file__).resolve().parent.parent
PP = Path(os.environ.get("PP_PATH", ENG / "engine" / "publish_pipeline_v1.8.2_livegates.py"))
_s = importlib.util.spec_from_file_location("pp_units", PP); P = importlib.util.module_from_spec(_s); _s.loader.exec_module(P)
TMP = Path(tempfile.gettempdir()) / f"spw_units182j2_{os.getpid()}"; TMP.mkdir(parents=True, exist_ok=True)
JAR = os.environ.get("EPUBCHECK_JAR", "")   # v182j: required
if not (JAR and Path(JAR).is_file() and shutil.which("java")):
    raise SystemExit(f"v182j needs EPUBCHECK_JAR (an existing jar) and java on PATH: jar={JAR!r} java={shutil.which('java')!r} - refusing to run")
CONTAINER = ('<?xml version="1.0" encoding="UTF-8"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
             '<rootfiles><rootfile full-path="EPUB/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
OPF = ('<?xml version="1.0" encoding="UTF-8"?>\n<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="en">\n'
       '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">urn:uuid:5e1f0c2a-7b3d-4c8e-9a61-2f4b8d0e6c17</dc:identifier>'
       '<dc:title>Synthetic Unit EPUB</dc:title><dc:language>en</dc:language><meta property="dcterms:modified">2026-12-11T00:00:00Z</meta></metadata>\n'
       '<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
       '<item id="ch1" href="ch1.xhtml" media-type="application/xhtml+xml"/></manifest>\n<spine><itemref idref="ch1"/></spine>\n</package>')
NAV = ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">'
       '<head><title>Contents</title></head><body><nav epub:type="toc" id="toc"><h1>Contents</h1><ol><li><a href="ch1.xhtml">Chapter 1</a></li></ol></nav></body></html>')
CH1 = ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="en" lang="en"><head><title>Chapter 1</title></head>'
       '<body><section id="c1"><h1>Chapter 1</h1><p id="p1">Synthetic text for a unit test.</p>{extra}</section></body></html>')


def valid_epub(name, opf=OPF, extra="", drop=()):
    """A small EPUB 3 that EPUBCheck accepts (U11 proves it); mutations: extra markup in ch1, a different OPF, or files left out."""
    p = TMP / name
    with zipfile.ZipFile(p, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip")   # stored, first
        for k, v in (("META-INF/container.xml", CONTAINER), ("EPUB/content.opf", opf), ("EPUB/nav.xhtml", NAV), ("EPUB/ch1.xhtml", CH1.format(extra=extra))):
            if k not in drop:
                z.writestr(k, v, compress_type=zipfile.ZIP_DEFLATED)
    return p


def epub(name, body, nav=True, version="3.0"):
    p = TMP / name
    with zipfile.ZipFile(p, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip")
        z.writestr("META-INF/container.xml", '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="EPUB/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr("EPUB/content.opf", f'<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="{version}" unique-identifier="id"><metadata/><manifest/><spine/></package>')
        if nav:
            z.writestr("EPUB/nav.xhtml", '<html xmlns:epub="http://www.idpf.org/2007/ops"><body><nav epub:type="toc"><ol><li><a href="ch1.xhtml">Chapter 1</a></li></ol></nav></body></html>')
        z.writestr("EPUB/ch1.xhtml", f"<html><body><h1>Chapter 1 — Synthetic</h1><p>{body}</p></body></html>")
    return p


def pdf(name, font_dict, text="Synthetic text"):
    """A minimal one-page PDF whose only font is font_dict (raw PDF dictionary text); offsets computed, so pypdf and pdftotext read it."""
    content = f"BT /F1 12 Tf 72 700 Td ({text}) Tj ET".encode()
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 432 648] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
            font_dict.encode(), b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream"]
    if "/FontDescriptor 6 0 R" in font_dict:
        objs.append(b"<< /Type /FontDescriptor /FontName /ArialMT /Flags 32 /FontBBox [0 0 1000 1000] /ItalicAngle 0 /Ascent 900 /Descent -200 /CapHeight 700 /StemV 80 >>")
    return _write(name, objs)


def _write(name, objs):
    out = bytearray(b"%PDF-1.4\n"); offs = []
    for i, o in enumerate(objs, 1):
        offs.append(len(out)); out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    x = len(out); out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offs)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, x)
    p = TMP / name; p.write_bytes(bytes(out)); return p


def book(name, n, size=(432, 648), special=None):
    """n-page PDF. special = {page_no: {"media": [w, h], "trim": [w, h], "bleed": [w, h], "rotate": deg, "images": [(x, y, w, h)],
    "form_images": [(x, y, w, h)], "inline": [(x, y, w, h)]}}. Every page carries one line of Helvetica text inside the margins. Image boxes are
    in points from the lower-left corner of the MediaBox."""
    special = special or {}
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", None, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
            b"<< /Type /XObject /Subtype /Image /Width 2 /Height 2 /ColorSpace /DeviceRGB /BitsPerComponent 8 /Length 12 >>\nstream\n" + bytes(range(12)) + b"\nendstream"]
    kids = []
    for i in range(1, n + 1):
        sp = special.get(i, {}); mw, mh = sp.get("media", size)
        ops = [b"BT /F1 10 Tf 72 300 Td (Synthetic page %d) Tj ET" % i]
        for (x, y, w, h) in sp.get("images", []):
            ops.append(b"q %g 0 0 %g %g %g cm /Im1 Do Q" % (w, h, x, y))
        xo = b"/Im1 4 0 R"
        for k, (x, y, w, h) in enumerate(sp.get("form_images", [])):   # an image drawn INSIDE a Form XObject placed with a /Matrix
            fbody = b"q %g 0 0 %g 0 0 cm /Im1 Do Q" % (w, h)
            objs.append(b"<< /Type /XObject /Subtype /Form /BBox [0 0 %g %g] /Matrix [1 0 0 1 %g %g] /Resources << /XObject << /Im1 4 0 R >> >> /Length %d >>\nstream\n" % (w, h, x, y, len(fbody)) + fbody + b"\nendstream")
            xo += b" /Fm%d %d 0 R" % (k, len(objs)); ops.append(b"/Fm%d Do" % k)
        for (x, y, w, h) in sp.get("inline", []):
            ops.append(b"q %g 0 0 %g %g %g cm BI /W 2 /H 2 /CS /RGB /BPC 8 ID " % (w, h, x, y) + bytes(range(12)) + b" EI Q")
        content = b"\n".join(ops)
        objs.append(b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream"); cid = len(objs)
        boxes = b"/MediaBox [0 0 %g %g]" % (mw, mh)
        if "trim" in sp:
            boxes += b" /TrimBox [0 0 %g %g]" % tuple(sp["trim"])
        if "bleed" in sp:
            boxes += b" /BleedBox [0 0 %g %g]" % tuple(sp["bleed"])
        if "rotate" in sp:
            boxes += b" /Rotate %d" % sp["rotate"]
        objs.append(b"<< /Type /Page /Parent 2 0 R " + boxes + b" /Resources << /Font << /F1 3 0 R >> /XObject << " + xo + b" >> >> /Contents %d 0 R >>" % cid)
        kids.append(len(objs))
    objs[1] = b"<< /Type /Pages /Kids [" + b" ".join(b"%d 0 R" % k for k in kids) + b"] /Count %d >>" % n
    return _write(name, objs)


def cover(name, w_in, h_in, pages=1):
    return book(name, pages, size=(round(w_in * 72, 4), round(h_in * 72, 4)))


def profile(name, **kw):
    p = TMP / name; p.write_text(json.dumps(kw), encoding="utf-8"); return str(p)


D69 = P.declared_print_spec() if hasattr(P, "declared_print_spec") else None   # the store default 6 x 9 declaration (no profile, no --trim)


class GateUnits(unittest.TestCase):
    def test_U01_epub_nav_check(self):
        self.assertEqual(P.epub_nav_check(str(epub("nav_ok.epub", "clean")))["result"], "PASS")
        self.assertEqual(P.epub_nav_check(str(epub("nav_missing.epub", "clean", nav=False)))["result"], "FAIL")
        self.assertEqual(P.epub_nav_check(str(epub("nav_epub2.epub", "clean", version="2.0")))["result"], "FAIL")

    def test_U02_pdf_fonts_embedded(self):
        names, missing, _t3 = P.pdf_fonts_embedded(str(pdf("font_unembedded.pdf", "<< /Type /Font /Subtype /TrueType /BaseFont /ArialMT /FontDescriptor 6 0 R >>")))
        self.assertIn("/ArialMT", names); self.assertIn("/ArialMT", missing)
        names, missing, _t3 = P.pdf_fonts_embedded(str(pdf("font_base14.pdf", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")))
        self.assertEqual(missing, [])   # recorded behaviour (line 284 in v1.8.1): an un-embedded base-14 font is accepted

    def test_U03_reader_text_clean(self):
        clean = pdf("rtc_clean.pdf", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>", "Clean reader text")
        self.assertEqual(P.reader_text_clean(str(epub("rtc_clean.epub", "Clean reader text.")), str(clean))["result"], "PASS")
        self.assertEqual(P.reader_text_clean(str(epub("rtc_key.epub", "A claim [C01.02-03] survived.")), str(clean))["result"], "FAIL")

    def test_U04_production_residue(self):
        empty = {"epub": "", "pdf": ""}
        self.assertEqual(P.gate_production_residue("Plain reader text.", empty, "RELEASE")["result"], "PASS")
        self.assertEqual(P.gate_production_residue("A sentence [UNVERIFIED: source pending].", empty, "RELEASE")["result"], "FAIL")
        self.assertEqual(P.gate_production_residue("A sentence [UNVERIFIED: source pending].", empty, "CANDIDATE")["result"], "FLAG")

    def test_U05_figure_assets(self):
        self.assertEqual(P.gate_figure_assets("Text\n\nFigure 1 — A chart\n\n![chart](fig1.png)\n", str(TMP / "none.epub"), "RELEASE")["result"], "PASS")
        self.assertEqual(P.gate_figure_assets("Text\n\nFigure 1 — A chart\n\nMore text\n\n\n\nEnd\n", str(TMP / "none.epub"), "RELEASE")["result"], "FAIL")

    def test_U06_internal_identifiers_body(self):
        body = "Front matter\nChapter 1 — Synthetic\nThe body text cites decision FD-0042 here.\n"
        self.assertEqual(P.gate_internal_ids_body({"epub": "Front\nChapter 1 — Synthetic\nClean body.\n", "pdf": ""}, "RELEASE")["result"], "PASS")
        self.assertEqual(P.gate_internal_ids_body({"epub": body, "pdf": ""}, "RELEASE")["result"], "FAIL")

    def test_U07_placeholder_author_scan(self):
        d1 = TMP / "pa_clean"; d1.mkdir(exist_ok=True); (d1 / "a.txt").write_text("By Fixture Author", encoding="utf-8")
        d2 = TMP / "pa_bad"; d2.mkdir(exist_ok=True); (d2 / "a.txt").write_text("By PLACEHOLDER AUTHOR", encoding="utf-8")
        self.assertEqual(P.placeholder_author_scan(d1)["result"], "PASS")
        self.assertEqual(P.placeholder_author_scan(d2)["result"], "FAIL")

    # ---- v1.8.2: the three print-geometry gates (designated tests for trim_size, single_pages_no_bleed, cover_geometry) ----------------
    def test_U08_trim_size(self):
        g = P.gate_trim_size
        self.assertEqual(g(book("t_clean.pdf", 30), D69)["result"], "PASS")                                       # positive control
        r = g(book("t_p5_small.pdf", 30, special={5: {"media": [396, 612]}}), D69)                                # page 5: beyond v1.8.1's pages[:3]
        self.assertEqual(r["result"], "FAIL"); self.assertEqual(sorted({w["page"] for w in r["wrong_pages"]}), [5])
        r = g(book("t_p7_trimbox.pdf", 30, special={7: {"trim": [425, 641]}}), D69)                               # MediaBox right, TrimBox wrong
        self.assertEqual(r["result"], "FAIL"); self.assertEqual([(w["page"], w["box"]) for w in r["wrong_pages"]], [(7, "trim")])
        self.assertEqual(g(book("t_clean2.pdf", 30), P.declared_print_spec(trim="5.5x8.5"))["result"], "FAIL")    # same bytes, other declaration
        self.assertEqual(g(book("t_55.pdf", 20, size=(396, 612)), P.declared_print_spec(trim="5.5x8.5"))["result"], "PASS")   # opens for 5.5 x 8.5
        self.assertEqual(g(book("t_clean3.pdf", 30), P.declared_print_spec(book_profile=profile("p69.json", trim_in=[6, 9])))["result"], "PASS")
        self.assertEqual(g(book("t_clean4.pdf", 30), P.declared_print_spec(book_profile=profile("p58.json", trim_in=[5, 8])))["result"], "FAIL")

    def test_U09_single_pages_no_bleed(self):
        g = P.gate_single_pages_no_bleed
        self.assertEqual(g(book("s_clean.pdf", 30, special={4: {"images": [(72, 300, 216, 144)]}}), D69)["result"], "PASS")   # image well inside
        self.assertEqual(g(book("s_edge_ok.pdf", 30, special={4: {"images": [(21.6, 300, 100, 50)]}}), D69)["result"], "PASS")  # 0.30 in from the edge
        r = g(book("s_bleed_img.pdf", 30, special={4: {"images": [(-20, 300, 300, 120)]}}), D69)                 # runs off the left edge
        self.assertEqual(r["result"], "FAIL"); self.assertEqual([b["page"] for b in r["bleeding_image_pages"]], [4])
        r = g(book("s_form_img.pdf", 30, special={9: {"form_images": [(100, 640, 100, 30)]}}), D69)             # inside a Form XObject, top edge
        self.assertEqual(r["result"], "FAIL"); self.assertEqual([b["page"] for b in r["bleeding_image_pages"]], [9])
        r = g(book("s_inline_img.pdf", 30, special={2: {"inline": [(100, 3, 80, 40)]}}), D69)                    # inline image, bottom edge
        self.assertEqual(r["result"], "FAIL"); self.assertEqual([b["page"] for b in r["bleeding_image_pages"]], [2])
        r = g(book("s_spread.pdf", 30, special={6: {"media": [864, 648]}}), D69)                                  # a two-page spread
        self.assertEqual(r["result"], "FAIL"); self.assertEqual([s["page"] for s in r["spread_or_rotated_pages"]], [6])
        r = g(book("s_rotated.pdf", 30, special={8: {"rotate": 90}}), D69)                                        # a rotated page
        self.assertEqual(r["result"], "FAIL"); self.assertEqual([s["page"] for s in r["spread_or_rotated_pages"]], [8])
        r = g(book("s_bleedbox.pdf", 30, special={10: {"media": [441, 666], "trim": [432, 648]}}), D69)           # a bleed set-up on page 10
        self.assertEqual(r["result"], "FAIL"); self.assertEqual([s["page"] for s in r["beyond_trim_pages"]], [10])
        self.assertEqual(g(book("s_clean2.pdf", 30), P.declared_print_spec(book_profile=profile("pbleed.json", trim_in=[6, 9], bleed=True)))["result"], "FAIL")
        self.assertEqual(g(book("s_p5_small.pdf", 30, special={5: {"media": [396, 612]}}), D69)["result"], "PASS")   # a smaller page is trim_size's defect only

    def test_U10_cover_geometry(self):
        g = P.gate_cover_geometry; inner = book("c_interior_132.pdf", 132)
        w_white = 0.125 + 6 + 132 * 0.002252 + 6 + 0.125; w_cream = 0.125 + 6 + 132 * 0.0025 + 6 + 0.125
        self.assertEqual(g(cover("c_exact.pdf", w_white, 9.25), inner, D69)["result"], "PASS")                    # the formula exactly
        self.assertEqual(g(book("c_chromium.pdf", 1, size=(902.88, 666.0)), inner, D69)["result"], "PASS")       # the engine's own Chromium cover (CA_RUN_002 B_PASS)
        r = g(cover("c_stale_100pp.pdf", 0.125 + 6 + 100 * 0.002252 + 6 + 0.125, 9.25), inner, D69)            # built for another page count
        self.assertEqual(r["result"], "FAIL"); self.assertEqual(r["interior_pages_remeasured"], 132)
        self.assertEqual(g(cover("c_cream.pdf", w_cream, 9.25), inner, D69)["result"], "FAIL")                   # cream spine, white declared
        self.assertEqual(g(cover("c_cream2.pdf", w_cream, 9.25), inner, P.declared_print_spec(book_profile=profile("pcream.json", trim_in=[6, 9], paper="cream")))["result"], "PASS")
        self.assertEqual(g(cover("c_two_pages.pdf", w_white, 9.25, pages=2), inner, D69)["result"], "FAIL")      # two pages
        self.assertEqual(g(cover("c_no_bleed.pdf", w_white - 0.25, 9.0), inner, D69)["result"], "FAIL")          # no bleed
        self.assertEqual(g(cover("c_exact2.pdf", w_white, 9.25), inner, P.declared_print_spec(trim="5.5x8.5"))["result"], "FAIL")   # declared trim differs

    # ---- v182j: the EPUBCheck gate function ---------------------------------------------------------------------------------------------
    def test_U11_epubcheck(self):
        clean = valid_epub("e_clean.epub")
        r = P.epubcheck(JAR, str(clean))   # positive control: the gate can open
        self.assertEqual(r["result"], "PASS", r); self.assertEqual((r.get("fatals"), r.get("errors")), (0, 0), r)
        # the known limit, pinned: this EPUB declares NO cover and EPUBCheck still passes it (spiderweb_package.py line 518 is the cover check)
        opf = zipfile.ZipFile(clean).read("EPUB/content.opf").decode()
        self.assertNotIn("cover-image", opf); self.assertNotIn('name="cover"', opf)
        legal = P.epubcheck(JAR, str(valid_epub("e_custom_element_is_legal.epub", extra="<bogus-element>a legal custom element</bogus-element>")))
        self.assertEqual(legal["result"], "PASS", f"a hyphenated custom element is valid HTML: {legal}")
        planted = {"e_unknown_element.epub": dict(extra="<p><bogus>not an HTML element and not a custom element</bogus></p>"),
                   "e_dangling_fragment.epub": dict(extra='<p><a href="ch1.xhtml#no-such-id">a cross-reference to nothing</a></p>'),
                   "e_missing_spine_file.epub": dict(drop=("EPUB/ch1.xhtml",)),
                   "e_no_nav_declared.epub": dict(opf=OPF.replace(' properties="nav"', ""))}
        for name, kw in planted.items():
            r = P.epubcheck(JAR, str(valid_epub(name, **kw)))
            self.assertEqual(r["result"], "FAIL", f"{name}: {r}")
            self.assertGreater((r.get("fatals") or 0) + (r.get("errors") or 0), 0, f"{name}: {r}")
        # a validator that cannot run must never read PASS
        self.assertEqual(P.epubcheck(None, str(clean))["result"], "UNAVAILABLE")
        self.assertEqual(P.epubcheck(str(TMP / "no_such_epubcheck.jar"), str(clean))["result"], "UNAVAILABLE")
        old = os.environ["PATH"]
        try:
            os.environ["PATH"] = os.pathsep.join(d for d in old.split(os.pathsep) if d and not (Path(d) / "java.exe").exists() and not (Path(d) / "java").exists())
            self.assertIsNone(shutil.which("java"), "java still reachable after removing it from PATH")
            self.assertEqual(P.epubcheck(JAR, str(clean))["result"], "UNAVAILABLE")
        finally:
            os.environ["PATH"] = old


if __name__ == "__main__":
    unittest.main(verbosity=2)
