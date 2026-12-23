#!/usr/bin/env python3
"""Development check (not the control arm): load v1.8.2 by path and run the three ported gates on existing files."""
import importlib.util, json, sys, glob
from pathlib import Path
ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
spec = importlib.util.spec_from_file_location("pp182", ENG / "engine" / "publish_pipeline_v1.8.2_livegates.py"); P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
D = P.declared_print_spec()
print("declaration:", json.dumps(D)[:300])
def show(tag, r):
    keep = {k: r.get(k) for k in ("result", "wrong_count", "wrong_pages", "counts", "bleeding_image_pages", "beyond_trim_pages", "spread_or_rotated_pages", "measured_in", "expected_in", "delta_in", "interior_pages_remeasured", "detail") if r.get(k) not in (None, [], {})}
    print(f"{tag:60} {json.dumps(keep)[:400]}")
probe = Path(sys.argv[1])
for k in ("named_page", "global_override", "bleed_image", "clean_image"):
    p = probe / f"{k}.pdf"
    show(f"probe {k} trim", P.gate_trim_size(p, D)); show(f"probe {k} single", P.gate_single_pages_no_bleed(p, D))
for b in sorted(glob.glob(str(ENG / "CA" / "CA_RUN_002" / "BASELINE_e2e_out" / "*"))):
    ints = sorted(glob.glob(b + "/**/*_INTERIOR_6x9.pdf", recursive=True)); ints = [x for x in ints if "TRACEABILITY" not in x]
    covs = sorted(glob.glob(b + "/**/*_PAPERBACK_COVER_*.pdf", recursive=True))
    if not ints:
        continue
    name = Path(b).name
    show(f"{name} trim", P.gate_trim_size(ints[0], D)); show(f"{name} single", P.gate_single_pages_no_bleed(ints[0], D))
    if covs:
        show(f"{name} cover", P.gate_cover_geometry(covs[0], ints[0], D))
# the authors' real AMC packages (read-only)
for pre in sorted(glob.glob(str(ENG / "L" / "scratchpad" / "SWF_005_BULLETPROOF_2026-11-05" / "out" / "A4" / "06_artifact_gate" / "packages" / "*" / "PREFLIGHT.json"))):
    d = json.loads(Path(pre).read_text(encoding="utf-8")); o = d.get("outputs", {})
    ip = (o.get("interior_pdf") or {}).get("path"); cp = (o.get("paperback_cover_pdf") or {}).get("path")
    print("PKG", Path(pre).parent.name[:70], "paths:", ip and Path(ip).name, cp and Path(cp).name)
    loc = Path(pre).parent
    ip2 = sorted(glob.glob(str(loc / "**" / "*_INTERIOR_6x9.pdf"), recursive=True)); ip2 = [x for x in ip2 if "TRACEABILITY" not in x]
    cp2 = sorted(glob.glob(str(loc / "**" / "*_PAPERBACK_COVER_*.pdf"), recursive=True))
    if ip2:
        dd = P.declared_print_spec(paper=d.get("paper", "white"))
        show("  trim", P.gate_trim_size(ip2[0], dd)); show("  single", P.gate_single_pages_no_bleed(ip2[0], dd))
        if cp2:
            show("  cover", P.gate_cover_geometry(cp2[0], ip2[0], dd))
