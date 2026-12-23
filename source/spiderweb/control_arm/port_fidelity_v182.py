#!/usr/bin/env python3
"""C8 port fidelity (10 Dec 2026). Runs under C:\\Python315 (PyMuPDF 1.28.2 + pypdf 7.2.0). For the same PDFs, compares
  (1) spiderweb_package.py's interior_trim (PyMuPDF)        with publish_pipeline v1.8.2 gate_trim_size (pypdf)
  (2) spiderweb_package.py's cover_pdf_valid+cover_geometry with v1.8.2 gate_cover_geometry
  (3) the image boxes PyMuPDF reports (page.get_image_info, the instrument of spiderweb's interior_margins) with v1.8.2's own
      content-stream walker _placed_images, and the 'image within 0.25 in of an edge' reading derived from each.
Both engines are loaded by path; nothing is modified; the PDFs are only read. Writes a JSON report (argv[1])."""
import glob, importlib.util, json, sys
from pathlib import Path

ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
OUTP = Path(sys.argv[1]); UNITS = Path(sys.argv[2]); PROBE = Path(sys.argv[3])


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


SW = load("sw_pkg", ENG / "engine" / "spiderweb_package.py")
P = load("pp182", ENG / "engine" / "publish_pipeline_v1.8.2_livegates.py")
EngC = SW.load_canonical()          # v1.8.1, sha-pinned by spiderweb_package itself
import pymupdf as fitz
from pypdf import PdfReader

rep = {"trim": [], "cover": [], "images": [], "engines": {"spiderweb_package": SW.sha(ENG / "engine" / "spiderweb_package.py"), "v182": SW.sha(ENG / "engine" / "publish_pipeline_v1.8.2_livegates.py")},
       "python": sys.version.split()[0], "pymupdf": fitz.VersionBind}


def decl(trim=(6, 9), paper="white"):
    return P.declared_print_spec(trim=f"{trim[0]}x{trim[1]}", paper=paper)


def interior_pairs():
    L = [(p, (6, 9)) for p in sorted(UNITS.glob("t_*.pdf")) + sorted(UNITS.glob("s_*.pdf")) if p.name != "t_55.pdf"]
    L.append((UNITS / "t_55.pdf", (5.5, 8.5)))
    L += [(p, (6, 9)) for p in sorted(PROBE.glob("*.pdf"))]
    for b in ("B_PASS", "SHORT", "TINY", "RB"):
        L += [(Path(p), (6, 9)) for p in glob.glob(str(ENG / "CA" / "CA_RUN_002" / "BASELINE_e2e_out" / b / "**" / "*_INTERIOR_6x9.pdf"), recursive=True) if "TRACEABILITY" not in p]
    L += [(Path(p), (6, 9)) for p in glob.glob(str(ENG / "L" / "scratchpad" / "SWF_005_BULLETPROOF_2026-11-05" / "out" / "A4" / "06_artifact_gate" / "packages" / "*" / "*_INTERIOR_6x9.pdf")) if "TRACEABILITY" not in p]
    L += [(ENG / "inputs" / "WWW_I_phone_mirror" / n, (6, 9)) for n in ("WWW_I_PAPERBACK_INTERIOR.pdf", "WWW_I_HARDCOVER_INTERIOR.pdf")]
    return L


for pdf, trim in interior_pairs():
    prof = {"trim_in": list(trim), "paper": "white"}
    sw = SW.check_interior(str(pdf), prof, EngC, fitz, "paperback")[0].get("interior_trim", {}).get("result")
    mine = P.gate_trim_size(pdf, decl(trim))["result"]
    rep["trim"].append({"file": str(pdf.relative_to(ENG)) if ENG in pdf.parents else str(pdf), "trim_in": list(trim), "spiderweb_interior_trim": sw, "v182_trim_size": mine, "agree": sw == mine})
    # (3) image boxes: PyMuPDF get_image_info vs the v1.8.2 walker
    d = fitz.open(SW.lp(pdf)); r = PdfReader(P._lp(pdf)); m_in = s_in = 0; unmatched = []; zone_mu = set(); zone_my = set()
    for i in range(d.page_count):
        pg = d[i]; H = pg.rect.height; W = pg.rect.width
        mu = []
        for im in pg.get_image_info():
            rr = fitz.Rect(im["bbox"]) & pg.rect
            if rr.width >= 1 and rr.height >= 1:
                mu.append((rr.x0, H - rr.y1, rr.x1, H - rr.y0))
        mb = r.pages[i].mediabox; Lx, Bx, Rx, Tx = float(mb.left), float(mb.bottom), float(mb.right), float(mb.top)
        my = []
        for x0, y0, x1, y1 in P._placed_images(r, r.pages[i]):
            x0, y0, x1, y1 = max(x0, Lx), max(y0, Bx), min(x1, Rx), min(y1, Tx)
            if x1 - x0 >= 1 and y1 - y0 >= 1:
                my.append((x0 - Lx, y0 - Bx, x1 - Lx, y1 - Bx))
        for b in mu:
            if min((b[0], b[1], W - b[2], H - b[3])) / 72 + 0.01 < 0.25:
                zone_mu.add(i + 1)
        for b in my:
            if min((b[0], b[1], W - b[2], H - b[3])) / 72 + 0.01 < 0.25:
                zone_my.add(i + 1)
        for b in mu:
            if any(all(abs(b[k] - c[k]) <= 1.0 for k in range(4)) for c in my):
                m_in += 1
            else:
                unmatched.append({"page": i + 1, "pymupdf_box": [round(v, 1) for v in b]})
        s_in += len(mu)
        for c in my:
            if not any(all(abs(b[k] - c[k]) <= 1.0 for k in range(4)) for b in mu):
                unmatched.append({"page": i + 1, "walker_box": [round(v, 1) for v in c]})
    rep["images"].append({"file": pdf.name, "pymupdf_images": s_in, "matched_within_1pt": m_in, "unmatched": unmatched[:10], "unmatched_count": len(unmatched),
                          "edge_zone_pages_pymupdf": sorted(zone_mu), "edge_zone_pages_v182_walker": sorted(zone_my), "edge_zone_agree": zone_mu == zone_my})


def cover_cases():
    inner = UNITS / "c_interior_132.pdf"
    L = [(p, inner, "white") for p in sorted(UNITS.glob("c_*.pdf")) if p.name not in ("c_interior_132.pdf", "c_cream2.pdf")]
    L.append((UNITS / "c_cream2.pdf", inner, "cream"))
    for b in ("B_PASS", "SHORT", "TINY", "RB"):
        base = ENG / "CA" / "CA_RUN_002" / "BASELINE_e2e_out" / b
        ints = [p for p in glob.glob(str(base / "**" / "*_INTERIOR_6x9.pdf"), recursive=True) if "TRACEABILITY" not in p]
        covs = glob.glob(str(base / "**" / "*_PAPERBACK_COVER_*.pdf"), recursive=True)
        if ints and covs:
            L.append((Path(covs[0]), Path(ints[0]), "white"))
    for d in glob.glob(str(ENG / "L" / "scratchpad" / "SWF_005_BULLETPROOF_2026-11-05" / "out" / "A4" / "06_artifact_gate" / "packages" / "*")):
        ints = [p for p in glob.glob(d + "/*_INTERIOR_6x9.pdf") if "TRACEABILITY" not in p]; covs = glob.glob(d + "/*_PAPERBACK_COVER_*.pdf")
        if ints and covs:
            L.append((Path(covs[0]), Path(ints[0]), "white"))
    L.append((ENG / "inputs" / "WWW_I_phone_mirror" / "WWW_I_PAPERBACK_COVER.pdf", ENG / "inputs" / "WWW_I_phone_mirror" / "WWW_I_PAPERBACK_INTERIOR.pdf", "white"))
    return L


for cov, inner, paper in cover_cases():
    pages = len(PdfReader(P._lp(inner)).pages)
    out = SW.check_cover(str(cov), pages, {"trim_in": [6, 9], "paper": paper}, EngC, fitz, "cover")
    sw = "PASS" if out.get("cover_pdf_valid", {}).get("result") == "PASS" and out.get("cover_geometry", {}).get("result") == "PASS" else "FAIL"
    mine = P.gate_cover_geometry(cov, inner, decl((6, 9), paper))
    rep["cover"].append({"cover": cov.name, "interior_pages": pages, "paper": paper, "spiderweb_valid_and_geometry": sw, "spiderweb_delta_in": out.get("cover_geometry", {}).get("delta_in"),
                         "v182_cover_geometry": mine["result"], "v182_delta_in": mine.get("delta_in"), "agree": sw == mine["result"]})

summ = {k: {"cases": len(rep[k]), "agree": sum(1 for x in rep[k] if x.get("agree", x.get("edge_zone_agree")))} for k in ("trim", "cover")}
summ["images"] = {"files": len(rep["images"]), "pymupdf_boxes": sum(x["pymupdf_images"] for x in rep["images"]), "matched_within_1pt": sum(x["matched_within_1pt"] for x in rep["images"]),
                  "unmatched_total": sum(x["unmatched_count"] for x in rep["images"]), "edge_zone_agree_files": sum(1 for x in rep["images"] if x["edge_zone_agree"])}
summ["trim_fail_cases"] = sum(1 for x in rep["trim"] if x["v182_trim_size"] == "FAIL"); summ["cover_fail_cases"] = sum(1 for x in rep["cover"] if x["v182_cover_geometry"] == "FAIL")
rep["summary"] = summ
OUTP.write_text(json.dumps(rep, indent=1), encoding="utf-8")
print(json.dumps(summ, indent=1))
for x in rep["trim"]:
    if not x["agree"]:
        print("TRIM DISAGREE", x)
for x in rep["cover"]:
    print(f"COVER {x['cover'][:60]:60} pages={x['interior_pages']:3} {x['paper']:5} spiderweb={x['spiderweb_valid_and_geometry']} {x['spiderweb_delta_in']} v182={x['v182_cover_geometry']} {x['v182_delta_in']} agree={x['agree']}")
for x in rep["images"]:
    if x["pymupdf_images"] or x["unmatched_count"] or x["edge_zone_pages_pymupdf"] or x["edge_zone_pages_v182_walker"]:
        print(f"IMAGES {x['file'][:60]:60} mupdf={x['pymupdf_images']} matched={x['matched_within_1pt']} unmatched={x['unmatched_count']} zone mupdf={x['edge_zone_pages_pymupdf']} walker={x['edge_zone_pages_v182_walker']} {x['unmatched'][:2]}")
