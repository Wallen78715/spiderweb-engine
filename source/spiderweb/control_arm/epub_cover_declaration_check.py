#!/usr/bin/env python3
"""Java question, measured part (read-only, C:\\Python315): which check catches an EPUB with NO declared cover?
  spiderweb_package.py check_epub (line 518: properties="cover-image" or <meta name="cover">) vs the canonical engine's epub_nav_check
  (v1.8.1 / v1.8.2, identical function) - on AMC III's upload EPUB (sha256 ef2c335d..., which EPUBCheck 5.2.1 passed 0/0/0 on 8 Nov per
  _ESTATE_MAP_2026-12-10/00_HARDENING_PLAN.md line 80), on the publish pipeline's OWN EPUB output, and on WWW_I's EPUB."""
import hashlib, importlib.util, json, sys
from pathlib import Path
ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


SW = load("swp", ENG / "engine" / "spiderweb_package.py"); C = SW.load_canonical(); P2 = load("pp182", ENG / "engine" / "publish_pipeline_v1.8.2_livegates.py")
cases = [("AMC III upload EPUB (Desktop copy)", Path(r"C:\Users\user\Desktop\AMC_B12_v0.9.13_KINDLE_EPUB_R3.epub"), "ef2c335d22b5a7f2"),
         ("publish pipeline v1.8.2 own EPUB (dev build B_PASS)", next(Path(sys.argv[1]).glob("*.epub")), None),
         ("WWW_I Kindle EPUB (phone-mirror copy)", ENG / "inputs" / "WWW_I_phone_mirror" / "WWW_I_KINDLE_MANUSCRIPT.epub", None)]
out = []
for label, p, want in cases:
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    ce, _t = SW.check_epub(str(p), C, None, None)
    probs = ce["epub_structure"].get("problems", [])
    out.append({"case": label, "file": str(p), "sha256": h, "sha_prefix_expected": want, "sha_ok": (h.startswith(want) if want else None),
                "spiderweb_epub_structure": ce["epub_structure"]["result"], "spiderweb_no_declared_cover": any("no cover image declared" in x for x in probs), "spiderweb_problems": probs,
                "canonical_v181_epub_nav_check": C.epub_nav_check(str(p))["result"], "v182_epub_nav_check": P2.epub_nav_check(str(p))["result"]})
print(json.dumps(out, indent=1))
(ENG / "dead_gates_evidence" / "EPUB_DECLARED_COVER_CHECK.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
