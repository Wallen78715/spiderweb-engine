#!/usr/bin/env python3
"""Port fidelity on Johan's REAL upload set (read-only, C:\\Python315): WWW_I r15 (books/WWW_I.json as repointed by another seat at 19:45 EST).
spiderweb_package.py interior_trim / interior_margins / cover_pdf_valid+cover_geometry vs publish_pipeline v1.8.2 gate_trim_size /
gate_single_pages_no_bleed / gate_cover_geometry on the very same files."""
import hashlib, importlib.util, json
from pathlib import Path
ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
R15 = Path(r"C:\Users\user\Downloads\_BOOK_PRODUCTION_2026-12-10\WWW_I_r15_KDP_UPLOAD_SET")


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


SW = load("swp", ENG / "engine" / "spiderweb_package.py"); C = SW.load_canonical(); P = load("pp182", ENG / "engine" / "publish_pipeline_v1.8.2_livegates.py")
import pymupdf as fitz
from pypdf import PdfReader
prof = json.loads((ENG / "books" / "WWW_I.json").read_text(encoding="utf-8"))
D = P.declared_print_spec(book_profile=str(ENG / "books" / "WWW_I.json"))
out = {"declaration": {k: D[k] for k in ("trim_in", "paper", "bleed", "source")}, "files": {}}
for k in ("WWW_I_PAPERBACK_FINAL_INTERIOR.pdf", "WWW_I_HARDCOVER_FINAL_INTERIOR.pdf"):
    f = R15 / k; ic = SW.check_interior(str(f), prof, C, fitz, "paperback")[0]
    out["files"][k] = {"sha256": hashlib.sha256(f.read_bytes()).hexdigest(), "pages": len(PdfReader(str(f)).pages),
                       "spiderweb_interior_trim": ic["interior_trim"]["result"], "v182_trim_size": P.gate_trim_size(f, D)["result"],
                       "spiderweb_interior_margins": ic["interior_margins"]["result"], "v182_single_pages_no_bleed": P.gate_single_pages_no_bleed(f, D)["result"]}
cov, inner = R15 / "WWW_I_PAPERBACK_FINAL_COVER.pdf", R15 / "WWW_I_PAPERBACK_FINAL_INTERIOR.pdf"
pages = len(PdfReader(str(inner)).pages); cc = SW.check_cover(str(cov), pages, prof, C, fitz, "cover"); g = P.gate_cover_geometry(cov, inner, D)
out["files"][cov.name] = {"sha256": hashlib.sha256(cov.read_bytes()).hexdigest(), "spiderweb_cover_pdf_valid": cc["cover_pdf_valid"]["result"], "spiderweb_cover_geometry": cc["cover_geometry"]["result"],
                          "spiderweb_delta_in": cc["cover_geometry"].get("delta_in"), "v182_cover_geometry": g["result"], "v182_delta_in": g.get("delta_in")}
print(json.dumps(out, indent=1))
(ENG / "dead_gates_evidence" / "PORT_FIDELITY_WWW_I_r15.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
