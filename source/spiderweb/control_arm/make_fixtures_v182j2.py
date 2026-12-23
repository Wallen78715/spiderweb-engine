#!/usr/bin/env python3
"""EPUBCheck-CLEAN control-arm fixtures for the Java battery (11 Dec 2026). SYNTHETIC text only (derived from the synthetic B_PASS fixture).
Why: the first Java dev run (dead_gates_evidence/epubcheck_raw/) showed two v182 fixtures were never valid EPUB - nothing had ever looked:
  TRIM_NAMED_PAGE  ERROR(RSC-005) element "style" not allowed here (a <style> block in the body)
  BLEED_IMAGE      FATAL(RSC-016) attribute "alt" must be followed by '=' (alt="" came out as a bare HTML attribute in XHTML)
and the v182j traceability plant <bogus-element> was LEGAL markup (a hyphenated name is a valid HTML custom element; EPUBCheck 0/0/0/0).
This writes a NEW folder control_arm/fixtures_v182j2 (refuses to overwrite; v182 and v182j are kept as they are), one planted defect each:
  TRIM_NAMED_PAGE/      named 5.5x8.5 page in Chapter 6; the @page rule comes from <link rel="stylesheet" href="data:text/css,..."/> (body-ok)
  BLEED_IMAGE/          the image pulled 1 in past the left margin in Chapter 2, with a non-empty alt and a self-closing tag
  TRACE_ONLY_INVALID/   a 'not for print' section (dropped from the reader edition) holding <bogus> - not an HTML element, not a custom element
  READER_ONLY_INVALID/  byte copy of fixtures_v182j/READER_ONLY_INVALID (a cross-reference into the dropped section; it already worked)
Each was proven in dead_gates_evidence/fixture_epub_clean_probe_1 (real CLI + EPUBCheck): only the planted gate FAILs, every EPUB is clean
except the planted one. The bytes written here are checked against that probe's manuscripts."""
import hashlib, json, shutil
from pathlib import Path
from urllib.parse import quote

ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
SRC = ENG / "control_arm" / "fixtures"; DST = ENG / "control_arm" / "fixtures_v182j2"; NAME = "pipe_fx_manuscript.md"
PROBE = ENG / "dead_gates_evidence" / "fixture_epub_clean_probe_1"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


if DST.exists():
    raise SystemExit(f"{DST} exists: refusing to overwrite fixtures")
idx = json.loads((SRC / "FIXTURES.json").read_text(encoding="utf-8"))["files"]
src_md = SRC / "B_PASS" / NAME
assert sha(src_md) == idx["B_PASS/" + NAME]
text = src_md.read_text(encoding="utf-8"); lines = text.splitlines(keepends=True)
heads = [i for i, l in enumerate(lines) if l.startswith("# Chapter ")]; assert len(heads) == 12


def after_heading(n, block):
    j = heads[n - 1] + 1
    while j < len(lines) and not lines[j].strip():
        j += 1
    return "".join(lines[:j] + [block] + lines[j:])


css = "@page narrowpage { size: 5.5in 8.5in; margin: 0.75in 0.5in; }"
DIV = '<div style="page: narrowpage"><p>This synthetic passage is set on its own page of a different size, as a typesetting accident would be.</p></div>\n\n'
png = (ENG / "control_arm" / "fixtures_v182" / "BLEED_IMAGE" / NAME).read_text(encoding="utf-8").split('src="data:image/png;base64,', 1)[1].split('"', 1)[0]
BODY = {"TRIM_NAMED_PAGE": after_heading(6, f'<link rel="stylesheet" href="data:text/css,{quote(css)}" />\n\n' + DIV),
        "BLEED_IMAGE": after_heading(2, f'<p><img alt="synthetic bleed test strip" src="data:image/png;base64,{png}" style="display:block; width:6in; height:1.5in; margin-left:-1in" /></p>\n\n'),
        "TRACE_ONLY_INVALID": text.rstrip("\n") + "\n\n# Editor's notes (not for print)\n\nThis synthetic section is for the editors only. It holds <bogus>an element that does not exist in HTML</bogus> on purpose.\n"}
PROBE_NAME = {"TRIM_NAMED_PAGE": "TRIM_LINK", "BLEED_IMAGE": "BLEED_FIX", "TRACE_ONLY_INVALID": "TRACE_FIX"}
DST.mkdir(); files = {}
for sub, body in BODY.items():
    d = DST / sub; d.mkdir(); (d / NAME).write_text(body, encoding="utf-8", newline="")
    assert sha(d / NAME) == sha(PROBE / PROBE_NAME[sub] / NAME), f"{sub}: differs from the proven probe manuscript"
    files[f"{sub}/{NAME}"] = sha(d / NAME)
(DST / "READER_ONLY_INVALID").mkdir()
shutil.copy2(ENG / "control_arm" / "fixtures_v182j" / "READER_ONLY_INVALID" / NAME, DST / "READER_ONLY_INVALID" / NAME)
files[f"READER_ONLY_INVALID/{NAME}"] = sha(DST / "READER_ONLY_INVALID" / NAME)
(DST / "FIXTURES_V182J2.json").write_text(json.dumps({"derived_from": {"B_PASS/" + NAME: sha(src_md)}, "files": files,
                                                        "proven_in": str(PROBE.relative_to(ENG)), "note": "see the docstring of control_arm/make_fixtures_v182j2.py"}, indent=1), encoding="utf-8")
print(json.dumps(files, indent=1))
