#!/usr/bin/env python3
"""Instrument cross-check on a REAL typeset file: image boxes on the WWW_I covers from PyMuPDF (spiderweb_package's instrument) vs the v1.8.2
content-stream walker (_placed_images). Read-only. Runs under C:\\Python315."""
import importlib.util, json
from pathlib import Path
ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
s = importlib.util.spec_from_file_location("pp182", ENG / "engine" / "publish_pipeline_v1.8.2_livegates.py"); P = importlib.util.module_from_spec(s); s.loader.exec_module(P)
import pymupdf as fitz
from pypdf import PdfReader
res = {}
for n in ("WWW_I_PAPERBACK_COVER.pdf", "WWW_I_HARDCOVER_COVER.pdf"):
    f = ENG / "inputs" / "WWW_I_phone_mirror" / n
    d = fitz.open(str(f)); r = PdfReader(str(f)); pg = d[0]; H = pg.rect.height
    mu = []
    for info in pg.get_image_info():
        b = fitz.Rect(info["bbox"]).intersect(pg.rect)
        if b.width >= 1 and b.height >= 1:
            mu.append((b.x0, H - b.y1, b.x1, H - b.y0))
    mb = r.pages[0].mediabox; L, B, R, T = map(float, (mb.left, mb.bottom, mb.right, mb.top))
    my = []
    for x0, y0, x1, y1 in P._placed_images(r, r.pages[0]):
        x0, y0, x1, y1 = max(x0, L) - L, max(y0, B) - B, min(x1, R) - L, min(y1, T) - B
        if x1 - x0 >= 1 and y1 - y0 >= 1:
            my.append((x0, y0, x1, y1))
    matched = sum(1 for b in mu if any(all(abs(b[k] - c[k]) <= 1.0 for k in range(4)) for c in my))
    res[n] = {"pymupdf_boxes": len(mu), "walker_boxes": len(my), "matched_within_1pt": matched,
              "pymupdf": [[round(v, 1) for v in b] for b in mu][:4], "walker": [[round(v, 1) for v in b] for b in my][:4]}
print(json.dumps(res, indent=1))
(ENG / "dead_gates_evidence" / "IMAGE_INSTRUMENT_WWW_I_COVERS.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
