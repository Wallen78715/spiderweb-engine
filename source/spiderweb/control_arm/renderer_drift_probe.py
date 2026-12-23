#!/usr/bin/env python3
"""C7 renderer-drift probe (10 Dec 2026): Johan's hypothesis was that the dead gates compare a value with itself. Test: change the RENDERER only
(never the assertion) in throw-away copies of v1.8.1 and v1.8.2, build the same synthetic book through each copy's real command line, and read
the three gates. A gate whose verdict does not move when the renderer drifts has no independent reference. Two input-driven drifts (a page of
another size after page 3; a bleeding image) need no engine change. Copies + outputs go to dead_gates_evidence/renderer_drift (new folder)."""
import concurrent.futures as cf, hashlib, json, os, subprocess, sys
from pathlib import Path

ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
D = ENG / "dead_gates_evidence" / "renderer_drift"; (D / "engines").mkdir(parents=True, exist_ok=False); (D / "out").mkdir()
SRC = {"v181": ENG / "engine" / "publish_pipeline_v1.8.1_failclosed.py", "v182": ENG / "engine" / "publish_pipeline_v1.8.2_livegates.py"}
FX = ENG / "control_arm" / "fixtures"; FX2 = ENG / "control_arm" / "fixtures_v182"; NAME = "pipe_fx_manuscript.md"
BASE = ["--title", "Synthetic Control Manuscript", "--author", "Fixture Author", "--register", str(FX / "B_PASS" / "pipe_fx_register.csv"), "--kindle-cover", str(FX / "covers" / "pipe_fx_kindle_cover_1600x2560.jpg")]
DRIFT = {   # renderer-only edits: (anchor that must occur exactly once, replacement, what it models)
    "RD0_none": (None, None, "unchanged copy (control: all three gates must PASS)"),
    "RD1_cover_for_wrong_page_count": ("spine = round(pages * SPINE_FACTOR[paper], 4)", "spine = round((pages + 40) * SPINE_FACTOR[paper], 4)", "the cover renderer is handed a page count 40 too high (a stale cover)"),
    "RD2_renderer_spine_factor_drift": ('SPINE_FACTOR = {"white": 0.002252,', 'SPINE_FACTOR = {"white": 0.0025,', "the renderer's white spine factor drifts to the cream value"),
    "RD3_cover_without_bleed": ("width = round(BLEED + 6 + spine + 6 + BLEED, 4); height = round(BLEED + 9 + BLEED, 4)", "width = round(0 + 6 + spine + 6 + 0, 4); height = round(0 + 9 + 0, 4)", "the cover is rendered with no bleed"),
    "RD4_interior_at_bleed_size": ("@page {{ size: 6in 9in;", "@page {{ size: 6.125in 9.25in;", "every interior page rendered at bleed size 6.125 x 9.25 in"),
}
INPUT = {"RD5_one_page_of_another_size_after_page_3": (FX2 / "TRIM_NAMED_PAGE" / NAME, BASE),
         "RD6_bleeding_image": (FX2 / "BLEED_IMAGE" / NAME, BASE)}
jobs = []
for ev, src in SRC.items():
    s0 = src.read_text(encoding="utf-8")
    for rd, (a, b, what) in DRIFT.items():
        s = s0
        if a:
            assert s.count(a) == 1, (ev, rd, s.count(a)); s = s.replace(a, b)
        p = D / "engines" / f"{ev}_{rd}.py"; p.write_text(s, encoding="utf-8", newline="")
        jobs.append((ev, rd, what, p, FX / "B_PASS" / NAME, BASE + ["--manifest", str(FX / "B_PASS" / "pipe_fx_manifest.json")]))
    for rd, (cand, args) in INPUT.items():
        jobs.append((ev, rd, "input-driven (manuscript raw HTML); engine unchanged", src, cand, list(args)))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run(j):
    ev, rd, what, eng, cand, args = j; out = D / "out" / f"{ev}_{rd}"
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PLAYWRIGHT_BROWSERS_PATH=str(ENG / "runtime" / "ms-playwright"), PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-B", str(eng), str(cand), str(out)] + args, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=1200)
    pf = json.loads((out / "PREFLIGHT.json").read_text(encoding="utf-8")) if (out / "PREFLIGHT.json").is_file() else {}
    c = pf.get("checks", {})
    return {"engine": ev, "drift": rd, "models": what, "engine_copy": str(eng), "engine_copy_sha256": sha(eng), "exit": r.returncode,
            "trim_size": c.get("trim_size", {}).get("result"), "single_pages_no_bleed": c.get("single_pages_no_bleed", {}).get("result"), "cover_geometry": c.get("cover_geometry", {}).get("result"),
            "trim_detail": c.get("trim_size", {}).get("wrong_pages") or c.get("trim_size", {}).get("detail"), "cover_detail": {k: c.get("cover_geometry", {}).get(k) for k in ("measured_pt", "expected_pt", "delta_in")},
            "single_detail": c.get("single_pages_no_bleed", {}).get("counts") or c.get("single_pages_no_bleed", {}).get("detail"), "fail": pf.get("preflight", {}).get("fail"), "stderr_tail": r.stderr[-300:]}


rows = []
with cf.ThreadPoolExecutor(max_workers=int(os.environ.get("RD_PAR", "4"))) as ex:
    for row in ex.map(run, jobs):
        rows.append(row)
        print(f"{row['engine']} {row['drift']:44} exit {row['exit']}  trim_size={row['trim_size']:5} single_pages_no_bleed={row['single_pages_no_bleed']:5} cover_geometry={row['cover_geometry']:5}", flush=True)
(D / "RENDERER_DRIFT_RESULTS.json").write_text(json.dumps({"sources": {k: {"path": str(v), "sha256": sha(v)} for k, v in SRC.items()}, "rows": rows}, indent=1), encoding="utf-8")
