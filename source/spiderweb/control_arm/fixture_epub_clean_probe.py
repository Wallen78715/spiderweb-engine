#!/usr/bin/env python3
"""Fixture-cleanliness probe (11 Dec 2026): candidate EPUB-clean versions of the planted fixtures, each built through the REAL v1.8.2 CLI
with --epubcheck (sister seat's tools, used in place via PATH), so we see the planted gate AND both EPUBCheck gates on the same build.
  V1 TRIM_LINK   named 5.5x8.5 page; the @page rule comes from <link rel="stylesheet" href="data:text/css,..."/> (body-ok in HTML) - no <style>
  V2 TRIM_SVG    named page; the @page rule sits in a <style> inside an inline <svg> (style is a valid SVG child)
  V3 BLEED_FIX   the bleeding image with a NON-empty alt and a self-closing tag (the original's alt="" became a bare `alt` -> FATAL RSC-016)
  V4 TRACE_FIX   the not-for-print section carries <bogus> (no hyphen: NOT a valid custom element) instead of <bogus-element>
Manuscripts + outputs go to a NEW folder (argv[1]); raw EPUBCheck stdout is kept next to each EPUB. Nothing in control_arm/ is touched."""
import base64, concurrent.futures as cf, glob, json, os, subprocess, sys
from pathlib import Path

ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
TOOLS = Path(r"C:\Users\user\Downloads\_BOOK_PRODUCTION_2026-12-10\WWW_20_EVIDENCE_BEFORE_CONFIDENCE\_work\tools")
JAVA = TOOLS / "jdk-21.0.13.1+2-jre" / "bin" / "java.exe"; JAR = TOOLS / "epubcheck-5.2.1" / "epubcheck.jar"
PP = ENG / "engine" / "publish_pipeline_v1.8.2_livegates.py"; FX = ENG / "control_arm" / "fixtures"
W = Path(sys.argv[1]); W.mkdir(parents=True, exist_ok=False)
sys.path.insert(0, str(ENG / "control_arm"))
text = (FX / "B_PASS" / "pipe_fx_manuscript.md").read_text(encoding="utf-8")
lines = text.splitlines(keepends=True)
heads = [i for i, l in enumerate(lines) if l.startswith("# Chapter ")]


def after_heading(n, block):
    j = heads[n - 1] + 1
    while j < len(lines) and not lines[j].strip():
        j += 1
    return "".join(lines[:j] + [block] + lines[j:])


css = "@page narrowpage { size: 5.5in 8.5in; margin: 0.75in 0.5in; }"
DIV = '<div style="page: narrowpage"><p>This synthetic passage is set on its own page of a different size, as a typesetting accident would be.</p></div>\n\n'
from urllib.parse import quote
png = (ENG / "control_arm" / "fixtures_v182" / "BLEED_IMAGE" / "pipe_fx_manuscript.md").read_text(encoding="utf-8").split('src="data:image/png;base64,', 1)[1].split('"', 1)[0]
V = {"TRIM_LINK": after_heading(6, f'<link rel="stylesheet" href="data:text/css,{quote(css)}" />\n\n' + DIV),
     "TRIM_SVG": after_heading(6, f'<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"><style>{css}</style></svg>\n\n' + DIV),
     "BLEED_FIX": after_heading(2, f'<p><img alt="synthetic bleed test strip" src="data:image/png;base64,{png}" style="display:block; width:6in; height:1.5in; margin-left:-1in" /></p>\n\n'),
     "TRACE_FIX": text.rstrip("\n") + "\n\n# Editor's notes (not for print)\n\nThis synthetic section is for the editors only. It holds <bogus>an element that does not exist in HTML</bogus> on purpose.\n"}
BASE = ["--title", "Synthetic Control Manuscript", "--author", "Fixture Author", "--register", str(FX / "B_PASS" / "pipe_fx_register.csv"),
        "--kindle-cover", str(FX / "covers" / "pipe_fx_kindle_cover_1600x2560.jpg"), "--epubcheck", str(JAR)]
env = dict(os.environ, PATH=str(JAVA.parent) + os.pathsep + os.environ["PATH"], PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8",
           PLAYWRIGHT_BROWSERS_PATH=str(ENG / "runtime" / "ms-playwright"))


def build(k):
    d = W / k; d.mkdir(); md = d / "pipe_fx_manuscript.md"; md.write_text(V[k], encoding="utf-8", newline="")
    out = d / "out"
    r = subprocess.run([sys.executable, "-B", str(PP), str(md), str(out)] + BASE, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=1200)
    pf = json.loads((out / "PREFLIGHT.json").read_text(encoding="utf-8")) if (out / "PREFLIGHT.json").is_file() else {}
    c = pf.get("checks", {}); raw = {}
    for e in sorted(glob.glob(str(out / "**" / "*.epub"), recursive=True)):
        q = subprocess.run([str(JAVA), "-jar", str(JAR), e], capture_output=True, text=True, encoding="utf-8", errors="replace")
        Path(e + ".epubcheck.stdout.txt").write_text(q.stdout + q.stderr, encoding="utf-8")
        raw["TRACEABILITY" if e.endswith("_TRACEABILITY.epub") else "READER"] = {"exit": q.returncode, "lines": [l[:300] for l in (q.stdout + q.stderr).splitlines() if l.startswith(("ERROR", "FATAL", "WARNING")) or "Messages:" in l][:4]}
    return k, {"exit": r.returncode, "fail": pf.get("preflight", {}).get("fail"), "trim_size": c.get("trim_size", {}).get("result"), "trim_wrong": (c.get("trim_size", {}).get("wrong_pages") or [])[:2],
               "single_pages_no_bleed": c.get("single_pages_no_bleed", {}).get("result"), "epubcheck": {x: c.get("epubcheck", {}).get(x) for x in ("result", "fatals", "errors", "warnings")},
               "epubcheck_traceability": {x: c.get("epubcheck_traceability", {}).get(x) for x in ("result", "fatals", "errors", "warnings")}, "raw_epubcheck": raw, "stderr_tail": r.stderr[-300:]}


res = {}
with cf.ThreadPoolExecutor(max_workers=4) as ex:
    for k, v in ex.map(build, list(V)):
        res[k] = v; print(k, json.dumps(v)[:1500], flush=True)
(W / "FIXTURE_EPUB_CLEAN_PROBE.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
