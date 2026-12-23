#!/usr/bin/env python3
"""Feasibility probe (development only, not a measurement of any gate): what does Playwright's Chromium do with
(a) a named @page of another size mid-document, (b) a body-level @page override, (c) an image pushed past the page edge?
Writes only into the scratch folder given as argv[1]."""
import base64, io, json, struct, sys, zlib
from pathlib import Path
from playwright.sync_api import sync_playwright
from pypdf import PdfReader

D = Path(sys.argv[1]); D.mkdir(parents=True, exist_ok=True)


def png(w, h, rgb=(200, 30, 30)):
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


IMG = "data:image/png;base64," + base64.b64encode(png(60, 40)).decode()
CSS = "@page { size: 6in 9in; margin: 0.75in 0.375in 0.75in 0.5in; } body { font-family: serif; font-size: 10.5pt; }"
para = "<p>" + "Plain body text for the probe. " * 40 + "</p>"
docs = {
    "named_page": f"<html><head><style>{CSS} @page odd {{ size: 5.5in 8.5in; }} .odd {{ page: odd; }}</style></head><body>" + para * 12 + "<div class='odd'>" + para + "</div>" + para * 4 + "</body></html>",
    "global_override": f"<html><head><style>{CSS}</style></head><body><style>@page {{ size: 8.5in 11in; }}</style>" + para * 6 + "</body></html>",
    "bleed_image": f"<html><head><style>{CSS}</style></head><body>" + para * 2 + f"<p><img src='{IMG}' style='width:7in; height:2in; margin-left:-1in; display:block'></p>" + para * 2 + "</body></html>",
    "clean_image": f"<html><head><style>{CSS}</style></head><body>" + para * 2 + f"<p><img src='{IMG}' style='width:3in; height:2in; display:block'></p>" + para * 2 + "</body></html>",
}
res = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    for k, h in docs.items():
        pg = b.new_page(); pg.set_content(h, wait_until="load")
        out = D / f"{k}.pdf"
        pg.pdf(path=str(out), width="6in", height="9in", print_background=True, prefer_css_page_size=True, margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
        r = PdfReader(str(out))
        res[k] = {"pages": len(r.pages), "sizes": sorted({(round(float(x.mediabox.width), 2), round(float(x.mediabox.height), 2)) for x in r.pages}),
                  "per_page": [(i + 1, round(float(x.mediabox.width), 2), round(float(x.mediabox.height), 2)) for i, x in enumerate(r.pages)][:30]}
    b.close()
print(json.dumps(res, indent=1))
