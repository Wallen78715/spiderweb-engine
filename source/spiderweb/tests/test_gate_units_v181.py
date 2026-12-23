#!/usr/bin/env python3
"""Unit-level designated tests for gates of publish_pipeline v1.8.1 that the first control-arm run (CA_RUN_001) found UNPROTECTED
(DEAD_CONTROL): their functions are called directly on small crafted inputs, once with a planted defect (must FAIL) and once clean
(must PASS), so a disabled gate turns a test red. Added after CA_RUN_001 under control_arm/PREDECLARED_CONTROL_ARM_ADDENDUM_A_2026-12-10.json.
PP_PATH = pipeline under test. Crafted files are written to CA/units_<pid>/ (synthetic, never a book)."""
import importlib.util, os, unittest, zipfile
from pathlib import Path

import tempfile
ENG = Path(__file__).resolve().parent.parent
PP = Path(os.environ.get("PP_PATH", ENG / "engine" / "publish_pipeline_v1.8.1_failclosed.py"))
_s = importlib.util.spec_from_file_location("pp_units", PP); P = importlib.util.module_from_spec(_s); _s.loader.exec_module(P)
TMP = Path(tempfile.gettempdir()) / f"spw_units_{os.getpid()}"; TMP.mkdir(parents=True, exist_ok=True)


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
    out = bytearray(b"%PDF-1.4\n"); offs = []
    for i, o in enumerate(objs, 1):
        offs.append(len(out)); out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    x = len(out); out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offs)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, x)
    p = TMP / name; p.write_bytes(bytes(out)); return p


class GateUnits(unittest.TestCase):
    def test_U01_epub_nav_check(self):
        self.assertEqual(P.epub_nav_check(str(epub("nav_ok.epub", "clean")))["result"], "PASS")
        self.assertEqual(P.epub_nav_check(str(epub("nav_missing.epub", "clean", nav=False)))["result"], "FAIL")
        self.assertEqual(P.epub_nav_check(str(epub("nav_epub2.epub", "clean", version="2.0")))["result"], "FAIL")

    def test_U02_pdf_fonts_embedded(self):
        names, missing, _t3 = P.pdf_fonts_embedded(str(pdf("font_unembedded.pdf", "<< /Type /Font /Subtype /TrueType /BaseFont /ArialMT /FontDescriptor 6 0 R >>")))
        self.assertIn("/ArialMT", names); self.assertIn("/ArialMT", missing)
        names, missing, _t3 = P.pdf_fonts_embedded(str(pdf("font_base14.pdf", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")))
        self.assertEqual(missing, [])   # recorded behaviour (line 284): an un-embedded base-14 font is accepted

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


if __name__ == "__main__":
    unittest.main(verbosity=2)
