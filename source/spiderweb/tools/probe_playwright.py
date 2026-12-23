#!/usr/bin/env python3
"""Probe: can the already-installed Playwright (scratch venv from the 10 Dec repair run) render a 6x9 PDF on this host?
No install is performed. Usage: <venv python> probe_playwright.py <out.pdf>"""
import sys, time
from pathlib import Path
out = Path(sys.argv[1])
t0 = time.time()
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    pg.set_content("<html><head><style>@page { size: 6in 9in; margin: 0.75in; }</style></head><body><h1>Probe</h1><p>Hello 6x9.</p></body></html>", wait_until="load")
    pg.pdf(path=str(out), width="6in", height="9in", print_background=True, prefer_css_page_size=True); b.close()
from pypdf import PdfReader
r = PdfReader(str(out)); pg0 = r.pages[0]
print(f"PROBE_OK pages={len(r.pages)} size_pt={float(pg0.mediabox.width):.2f}x{float(pg0.mediabox.height):.2f} bytes={out.stat().st_size} seconds={time.time()-t0:.1f}")
