#!/usr/bin/env python3
"""Control-arm fixtures for publish_pipeline v1.8.2 (written 10 Dec 2026). SYNTHETIC text only (derived from the synthetic B_PASS fixture; no real
book). Never touches control_arm/fixtures: it READS B_PASS (sha256-checked against fixtures/FIXTURES.json) and writes a NEW folder
control_arm/fixtures_v182 (refuses to overwrite). One planted defect per repaired gate, each reachable only through a real engine input:
  TRIM_NAMED_PAGE/  B_PASS + a raw-HTML block in Chapter 6 that puts ONE page on a 5.5 x 8.5 in named page (@page narrowpage). Every other page
                    stays 6 x 9 and the odd page lies far beyond page 3 (v1.8.1's trim_size read pages[:3] only). Planted for trim_size.
  BLEED_IMAGE/      B_PASS + a raw-HTML <img> (a 64 x 16 px PNG generated here, data: URI) in Chapter 2 pulled 1 in past the left margin so it
                    runs off the page edge. Page size unchanged. Planted for single_pages_no_bleed.
  profiles/profile_cream.json  the book's declaration says cream paper while the build is run with --paper white: the cover is built for the
                    wrong spine. Planted for cover_geometry.
  profiles/profile_white.json  the same declaration with white paper: positive control (the profile path must be able to PASS).
Writes fixtures_v182/FIXTURES_V182.json (sha256 of every file + the source sha it was derived from)."""
import base64, hashlib, json, struct, zlib
from pathlib import Path

ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
SRC = ENG / "control_arm" / "fixtures"
DST = ENG / "control_arm" / "fixtures_v182"
NAME = "pipe_fx_manuscript.md"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def png(w, h):
    raw = b"".join(b"\x00" + b"".join(bytes((40 + (x * 3) % 180, 70, 150)) for x in range(w)) for _y in range(h))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


if DST.exists():
    raise SystemExit(f"{DST} exists: refusing to overwrite fixtures")
idx = json.loads((SRC / "FIXTURES.json").read_text(encoding="utf-8"))["files"]
src_md = SRC / "B_PASS" / NAME
assert sha(src_md) == idx["B_PASS/" + NAME], "B_PASS manuscript does not match fixtures/FIXTURES.json"
text = src_md.read_text(encoding="utf-8")
lines = text.splitlines(keepends=True)
heads = [i for i, l in enumerate(lines) if l.startswith("# Chapter ")]
assert len(heads) == 12, heads


def insert_after_heading(chapter_no, block):
    i = heads[chapter_no - 1]
    j = i + 1
    while j < len(lines) and not lines[j].strip():   # after the heading's blank line, before the first paragraph
        j += 1
    return "".join(lines[:j] + [block] + lines[j:])


NAMED = ("<style>@page narrowpage { size: 5.5in 8.5in; margin: 0.75in 0.5in; }</style>\n\n"
         "<div style=\"page: narrowpage\"><p>This synthetic passage is set on its own page of a different size, as a typesetting accident would be.</p></div>\n\n")
BLEED = ("<p><img alt=\"\" src=\"data:image/png;base64," + base64.b64encode(png(64, 16)).decode() + "\" "
         "style=\"display:block; width:6in; height:1.5in; margin-left:-1in\"></p>\n\n")
DST.mkdir()
for sub, chap, block in (("TRIM_NAMED_PAGE", 6, NAMED), ("BLEED_IMAGE", 2, BLEED)):
    d = DST / sub; d.mkdir()
    (d / NAME).write_text(insert_after_heading(chap, block), encoding="utf-8", newline="")
(DST / "profiles").mkdir()
for paper in ("cream", "white"):
    (DST / "profiles" / f"profile_{paper}.json").write_text(json.dumps({"book_id": "FIXTURE-01", "note": "SYNTHETIC control-arm declaration (v1.8.2 fixtures); not a book",
                                                                          "trim_in": [6, 9], "paper": paper, "bleed": False}, indent=1) + "\n", encoding="utf-8", newline="")
files = {str(p.relative_to(DST)).replace("\\", "/"): sha(p) for p in sorted(DST.rglob("*")) if p.is_file()}
(DST / "FIXTURES_V182.json").write_text(json.dumps({"derived_from": {"file": str(src_md), "sha256": sha(src_md)}, "files": files}, indent=1) + "\n", encoding="utf-8", newline="")
print(f"fixtures_v182: {len(files)} files")
for k, v in files.items():
    print(v[:16], k)
