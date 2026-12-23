#!/usr/bin/env python3
"""C9: every pre-existing engine / test / harness / fixture file must hash the same after the work as before it. Reads the two lists written
before any change (dead_gates_evidence/dg_originals_before.sha256, dg_fixtures_before.sha256; GNU sha256sum format, '*' binary marker)."""
import hashlib, json, sys
from pathlib import Path
ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
EV = ENG / "dead_gates_evidence"
rows = []
for lst, root in (("dg_originals_before.sha256", ENG), ("dg_fixtures_before.sha256", ENG / "control_arm")):
    for line in (EV / lst).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        h, name = line.split(" ", 1); name = name.lstrip(" *")
        p = root / name
        now = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
        rows.append({"list": lst, "file": name, "before": h, "after": now, "same": now == h})
extra = {"L/scratchpad/.../publish_pipeline_v1.8.py": (ENG / "L/scratchpad/SWF_005_BULLETPROOF_2026-11-05/out/A4/06_artifact_gate/publish_pipeline_v1.8.py", "78e2ed05c32548037b27386a282ea30cfa01fac564fc2a7648d7f4fac960414d"),
         "authors adapted suite": (ENG / "L/scratchpad/SWF_005_BULLETPROOF_2026-11-05/out/A4/06_artifact_gate/test_publish_pipeline_v17_adapted_for_v18.py", "8365d41149f5757830b88f4a9a0be3f4e660b21ca644d8366e21d8e0afa149d4"),
         "authors prodart suite": (ENG / "L/scratchpad/SWF_005_BULLETPROOF_2026-11-05/out/A4/06_artifact_gate/test_production_artifacts_v18.py", "9f3552d180858d77f94864528aa2aeabea561a09857b88bcfdd2d6ad478d9fbe"),
         "AMC III EPUB (Desktop)": (Path(r"C:\Users\user\Desktop\AMC_B12_v0.9.13_KINDLE_EPUB_R3.epub"), "ef2c335d22b5a7f2ca638edfc80373f2df97fa35b707a6be83ad3698fd81e398")}
for k, (p, h) in extra.items():
    now = hashlib.sha256(p.read_bytes()).hexdigest(); rows.append({"list": "named", "file": k, "before": h, "after": now, "same": now == h})
bad = [r for r in rows if not r["same"]]
doc = {"checked": len(rows), "same": len(rows) - len(bad), "different_or_missing": bad}
(EV / "ORIGINALS_BYTE_IDENTICAL.json").write_text(json.dumps({**doc, "rows": rows}, indent=1), encoding="utf-8")
print(json.dumps(doc, indent=1)); sys.exit(0 if not bad else 1)
