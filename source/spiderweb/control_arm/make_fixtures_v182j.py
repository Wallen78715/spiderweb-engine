#!/usr/bin/env python3
"""Control-arm fixtures for the two EPUBCheck gates of publish_pipeline v1.8.2 (written 11 Dec 2026). SYNTHETIC text only (derived from the
synthetic B_PASS fixture). READS control_arm/fixtures/B_PASS (sha256-checked against fixtures/FIXTURES.json); writes a NEW folder
control_arm/fixtures_v182j (refuses to overwrite). One planted defect per gate, each reachable only through a real engine input (the manuscript):
  TRACE_ONLY_INVALID/   B_PASS + a closing top-level section "# Editor's notes (not for print)" that carries invalid XHTML (an element that
                        does not exist in HTML). The reader edition DROPS sections headed 'not for print', so the reader EPUB stays valid;
                        the TRACEABILITY EPUB is built from the raw candidate and carries it. Planted for epubcheck_traceability.
  READER_ONLY_INVALID/  B_PASS + the same closing section with VALID content, plus a cross-reference to it from Chapter 3. The traceability
                        EPUB resolves the link; the reader edition drops the target section, so the reader EPUB carries a link to a fragment
                        that no longer exists. Planted for epubcheck (the reader edition).
Writes fixtures_v182j/FIXTURES_V182J.json (sha256 of every file + the source sha it was derived from)."""
import hashlib, json
from pathlib import Path

ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
SRC = ENG / "control_arm" / "fixtures"
DST = ENG / "control_arm" / "fixtures_v182j"
NAME = "pipe_fx_manuscript.md"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


if DST.exists():
    raise SystemExit(f"{DST} exists: refusing to overwrite fixtures")
idx = json.loads((SRC / "FIXTURES.json").read_text(encoding="utf-8"))["files"]
src_md = SRC / "B_PASS" / NAME
assert sha(src_md) == idx["B_PASS/" + NAME], "B_PASS manuscript does not match fixtures/FIXTURES.json"
text = src_md.read_text(encoding="utf-8")
assert text.count("\n# Chapter 3 ") == 1 and "not for print" not in text.lower()
NOTES_HEAD = "# Editor's notes (not for print)\n\n"
INVALID = NOTES_HEAD + "This synthetic section is for the editors only.\n\n<bogus-element>An element that does not exist in HTML.</bogus-element>\n"
VALID = NOTES_HEAD + "This synthetic section is for the editors only. It lists nothing that a reader needs.\n"
XREF = "The editors kept a list of open questions about this footpath ([see the editor's notes](#editors-notes-not-for-print)).\n\n"
lines = text.splitlines(keepends=True)
i3 = next(i for i, l in enumerate(lines) if l.startswith("# Chapter 3 "))
j = i3 + 1
while j < len(lines) and not lines[j].strip():
    j += 1
with_xref = "".join(lines[:j] + [XREF] + lines[j:])
DST.mkdir()
out = {}
for sub, body in (("TRACE_ONLY_INVALID", text.rstrip("\n") + "\n\n" + INVALID), ("READER_ONLY_INVALID", with_xref.rstrip("\n") + "\n\n" + VALID)):
    d = DST / sub; d.mkdir()
    (d / NAME).write_text(body, encoding="utf-8", newline="")
    out[f"{sub}/{NAME}"] = sha(d / NAME)
(DST / "FIXTURES_V182J.json").write_text(json.dumps({"derived_from": {"B_PASS/" + NAME: sha(src_md)}, "files": out,
                                                       "note": "synthetic; one planted EPUB defect per EPUBCheck gate; see the docstring of control_arm/make_fixtures_v182j.py"}, indent=1), encoding="utf-8")
print(json.dumps(out, indent=1))
