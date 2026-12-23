#!/usr/bin/env python3
"""Development run (not the control arm): the planned e2e builds through the REAL v1.8.2 command line, outputs in a NEW scratch folder."""
import concurrent.futures as cf, json, os, subprocess, sys
from pathlib import Path
ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
PP = Path(os.environ.get("PP_PATH", ENG / "engine" / "publish_pipeline_v1.8.2_livegates.py"))
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=False)
FX = ENG / "control_arm" / "fixtures"; FX2 = ENG / "control_arm" / "fixtures_v182"; NAME = "pipe_fx_manuscript.md"
BASE = ["--title", "Synthetic Control Manuscript", "--author", "Fixture Author", "--register", str(FX / "B_PASS" / "pipe_fx_register.csv"), "--kindle-cover", str(FX / "covers" / "pipe_fx_kindle_cover_1600x2560.jpg")]
B = {"B_PASS": (FX / "B_PASS" / NAME, BASE + ["--manifest", str(FX / "B_PASS" / "pipe_fx_manifest.json")]),
     "TRIM_NP": (FX2 / "TRIM_NAMED_PAGE" / NAME, BASE),
     "BLEED_IMG": (FX2 / "BLEED_IMAGE" / NAME, BASE),
     "PAPER_DECL": (FX / "B_PASS" / NAME, BASE + ["--manifest", str(FX / "B_PASS" / "pipe_fx_manifest.json"), "--book-profile", str(FX2 / "profiles" / "profile_cream.json")]),
     "PROFILE_OK": (FX / "B_PASS" / NAME, BASE + ["--manifest", str(FX / "B_PASS" / "pipe_fx_manifest.json"), "--book-profile", str(FX2 / "profiles" / "profile_white.json")])}
only = sys.argv[2].split(",") if len(sys.argv) > 2 else list(B)


def run(k):
    cand, a = B[k]; out = OUT / k
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PLAYWRIGHT_BROWSERS_PATH=str(ENG / "runtime" / "ms-playwright"), PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-B", str(PP), str(cand), str(out)] + a, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=900)
    pf = json.loads((out / "PREFLIGHT.json").read_text(encoding="utf-8")) if (out / "PREFLIGHT.json").is_file() else None
    return k, r.returncode, r.stderr[-800:], pf


with cf.ThreadPoolExecutor(max_workers=5) as ex:
    for k, rc, err, pf in ex.map(run, only):
        if not pf:
            print(k, "exit", rc, "NO PREFLIGHT", err); continue
        c = pf["checks"]
        print(f"{k:11} exit {rc} fail={pf['preflight']['fail']} pages={pf['outputs'].get('interior_pdf', {}).get('pages')} engine_sha={pf.get('engine_sha256', '')[:12]}")
        for g in ("trim_size", "single_pages_no_bleed", "cover_geometry"):
            v = c.get(g, {}); keep = {x: v.get(x) for x in ("wrong_pages", "counts", "bleeding_image_pages", "spread_or_rotated_pages", "beyond_trim_pages", "delta_in", "expected_from", "detail") if v.get(x) not in (None, [], {})}
            print(f"    {g:22} {v.get('result')} {json.dumps(keep)[:300]}")
        if err.strip():
            print("    stderr:", err[-300:])
