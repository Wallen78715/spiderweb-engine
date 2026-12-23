#!/usr/bin/env python3
"""Control-arm fixtures for the canonical build engine (publish_pipeline v1.8.1). All text is SYNTHETIC (generated 10 Dec 2026 for
testing; no real book). Copies the scratch fixtures (sha256-checked against their own index) into control_arm/fixtures and derives:
  SHORT/   chapters 1-5 of B_PASS (renders < 75 pages: hardcover range + spine-text gates must FAIL)
  TINY/    chapter 1 of B_PASS (renders < 24 pages: page_count_band must FAIL)
  MISSING_CH7/  B_PASS with chapter 7 removed (task-6 probe: does the engine notice a missing chapter?)
  db/empty_handoff.db   an SQLite file whose editorial_handoff table has no row for any candidate (candidate_identity_db must FAIL)
Writes control_arm/fixtures/FIXTURES.json (sha256 of every file). Refuses to overwrite an existing fixtures folder."""
import hashlib, json, os, shutil, sqlite3, sys
from pathlib import Path

ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
SRC = Path(r"C:\Users\user\AppData\Local\hermes\cache\scratch\estate_harden_20261210\pipe_fixtures")
DST = ENG / "control_arm" / "fixtures"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


if DST.exists():
    raise SystemExit(f"{DST} exists: refusing to overwrite fixtures")
idx = json.loads((SRC / "pipe_fixtures_index.json").read_text(encoding="utf-8"))
bad = {k: v for k, v in idx["files"].items() if sha(SRC / k) != v}
if bad:
    raise SystemExit(f"scratch fixtures do not match their index: {bad}")
shutil.copytree(SRC, DST)
B = (DST / "B_PASS" / "pipe_fx_manuscript.md").read_text(encoding="utf-8").splitlines(keepends=True)
heads = [i for i, l in enumerate(B) if l.startswith("# Chapter ")]
assert len(heads) == 12, heads
front = B[:heads[0]]
chap = {n + 1: B[heads[n]:(heads[n + 1] if n + 1 < len(heads) else len(B))] for n in range(12)}


def write(sub, chapters):
    d = DST / sub; d.mkdir()
    (d / "pipe_fx_manuscript.md").write_text("".join(front + [l for n in chapters for l in chap[n]]), encoding="utf-8", newline="")


write("SHORT", range(1, 6)); write("TINY", [1]); write("MISSING_CH7", [n for n in range(1, 13) if n != 7])
(DST / "db").mkdir()
con = sqlite3.connect(DST / "db" / "empty_handoff.db")
con.execute("CREATE TABLE editorial_handoff (queue_entry TEXT, imported_manuscript_id TEXT, candidate_version TEXT, import_status TEXT, candidate_sha256 TEXT)")
con.execute("INSERT INTO editorial_handoff VALUES ('Q-SYNTH', 'M-SYNTH', 'v0', 'INGESTED', '0000000000000000000000000000000000000000000000000000000000000000')")
con.commit(); con.close()
files = {str(p.relative_to(DST)).replace("\\", "/"): sha(p) for p in sorted(DST.rglob("*")) if p.is_file() and p.name != "FIXTURES.json"}
(DST / "FIXTURES.json").write_text(json.dumps({"source": str(SRC), "source_index_verified": len(idx["files"]), "files": files}, indent=1), encoding="utf-8")
print(f"fixtures: {len(files)} files; source index verified {len(idx['files'])}/{len(idx['files'])}")
for k, v in files.items():
    print(v[:16], k)
