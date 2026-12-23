#!/usr/bin/env python3
"""S2 layout: rebuild the ORIGINAL directory layout the preserved v1.7/v1.8 test suites were written against, from byte copies found in
the estate. No test file and no pipeline file is edited. Every supplied fixture is listed with its source and sha256 in S2_FIXTURES.json.

Original layout (from the authors' own logs): /tmp/claude-0/-home-claude/<uuid>/scratchpad/
    SWF_005_BULLETPROOF_2026-11-05/out/A3/phaseE_pipeline/   publish_pipeline_v1.7.py, test_publish_pipeline_v17.py
    SWF_005_BULLETPROOF_2026-11-05/out/A3/task1_pipeline/    publish_pipeline_v1.6.py   (absent from the estate as a file; rebuilt from
                                                             P-06 patch + RC3 overlay, sha256 checked against OVERLAY_RECORD.json)
    SWF_005_BULLETPROOF_2026-11-05/out/A4/06_artifact_gate/  publish_pipeline_v1.8.py, the adapted v1.7 suite, test_production_artifacts_v18.py,
                                                             packages/ (the authors' real v1.8 builds of AMC B12 and B21)
    SWF_005_BULLETPROOF_2026-11-05/out/B3, out/B4            AMC manuscripts the tests read
    SWF_004_2026-11-05/factory/queue/0028_AMC_B21_BOOK_v0.9/B21_EVIDENCE_REGISTER_v4.csv
    SWF_004_2026-11-05/work/db/swf_poc_v7.db                 estate copy swf_poc_v7_LIVE_POST_MIGRATION_cff966dd.db (its rows match what
                                                             the tests expect: baselines v0.4.3/v0.4.4/v0.9.3, 68 and 96 human-check tasks)
"""
import hashlib, json, os, shutil, sys, zipfile
from pathlib import Path

DL = Path(r"C:\Users\user\Downloads"); PHX = DL / "_SPIDERWEB_PHOENIX" / "00_PRESERVED_BASELINE"
ENG = DL / "_SPIDERWEB_ENGINE_2026-12-10"; L = ENG / "L" / "scratchpad"   # short root: the authors' Linux layout has 264-character relative paths


def lp(p):
    """Windows MAX_PATH (LongPathsEnabled = 0 on this host): write through the \\\\?\\ prefix."""
    s = os.path.abspath(str(p))
    return s if (os.name != "nt" or s.startswith("\\\\?\\")) else "\\\\?\\" + s
if os.path.exists(lp(L)):
    raise SystemExit(f"refusing to overwrite {L}")
OUT = L / "SWF_005_BULLETPROOF_2026-11-05" / "out"; S4 = L / "SWF_004_2026-11-05"
PK01 = DL / "PKG01_SWF_STANDALONE_INSTALL_AND_RECOVERY.zip"; PK06_3 = DL / "PKG06_OUTPUTS_FOLDERS_003.zip"; PK06_0A = DL / "PKG06_OUTPUTS_FOLDERS_000_A.zip"
G = "PKG01_SWF_STANDALONE_INSTALL_AND_RECOVERY/30_SOURCE_FROM_ARCHIVE/out/A4/06_artifact_gate/"
rows = []


def sha(p):
    h = hashlib.sha256()
    with open(lp(p), "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def put_file(src, dst, expect=None, note=""):
    os.makedirs(lp(dst.parent), exist_ok=True); shutil.copyfile(src, lp(dst)); h = sha(dst)
    if expect and h != expect:
        raise SystemExit(f"sha mismatch {dst}: {h} != {expect}")
    rows.append({"dst": str(dst.relative_to(L)), "source": str(src), "sha256": h, "bytes": os.stat(lp(dst)).st_size, "expected_sha256": expect, "note": note})


def put_zip(zpath, member, dst, expect=None, note=""):
    os.makedirs(lp(dst.parent), exist_ok=True)
    with zipfile.ZipFile(zpath) as z, z.open(member) as s, open(lp(dst), "wb") as o:
        shutil.copyfileobj(s, o, 1 << 20)
    h = sha(dst)
    if expect and h != expect:
        raise SystemExit(f"sha mismatch {dst}: {h} != {expect}")
    rows.append({"dst": str(dst.relative_to(L)), "source": f"{zpath.name}!{member}", "sha256": h, "bytes": os.stat(lp(dst)).st_size, "expected_sha256": expect, "note": note})


put_file(PHX / "publish_pipeline_v1.7__ee8f3e911f72.py", OUT / "A3/phaseE_pipeline/publish_pipeline_v1.7.py", "ee8f3e911f72ec351990365a4fb47a77d40209df42e2bc7f2c7c8deddd139ea2")
put_file(PHX / "test_publish_pipeline_v17__7bd68c85d983.py", OUT / "A3/phaseE_pipeline/test_publish_pipeline_v17.py", "7bd68c85d98383f1db472b204dc4b0b6ee1844eb8aaf033cabf14da90a23cbf4")
put_file(ENG / "engine/lineage/publish_pipeline_v1.6_RECONSTRUCTED.py", OUT / "A3/task1_pipeline/publish_pipeline_v1.6.py", "dfaf9d1483495957667e1efc40c8bb48003110e550120fb22e3bcda06eea6b03",
         "rebuilt: RC3 overlay 7606fadb + kit patch P-06; sha equals OVERLAY_RECORD.json 'dfaf9d14... = RC3.1 (v1.6)'")
put_file(PHX / "publish_pipeline_v1.8__78e2ed05c325.py", OUT / "A4/06_artifact_gate/publish_pipeline_v1.8.py", "78e2ed05c32548037b27386a282ea30cfa01fac564fc2a7648d7f4fac960414d")
put_file(PHX / "test_publish_pipeline_v17_adapted_for_v18__8365d41149f5.py", OUT / "A4/06_artifact_gate/test_publish_pipeline_v17_adapted_for_v18.py", "8365d41149f5757830b88f4a9a0be3f4e660b21ca644d8366e21d8e0afa149d4")
put_zip(PK01, G + "test_production_artifacts_v18.py", OUT / "A4/06_artifact_gate/test_production_artifacts_v18.py", None, "4th v1.8 test file; NOT in 00_PRESERVED_BASELINE")
with zipfile.ZipFile(PK01) as z:
    pk = [n for n in z.namelist() if n.startswith(G + "packages/") and not n.endswith("/")]
for n in pk:
    put_zip(PK01, n, OUT / "A4/06_artifact_gate" / n[len(G):], None, "authors' real v1.8 build (2352Z)")
put_zip(PK06_3, "outputs/SWF_005_BULLETPROOF_2026-11-05/B4/AMC_B21_THE_HUMAN_ADVANTAGE_v0.9.3_WORKING_COPY_UNAPPROVED.md", OUT / "B4/AMC_B21_THE_HUMAN_ADVANTAGE_v0.9.3_WORKING_COPY_UNAPPROVED.md",
        "ec2567db8b4aeef99c37cd9ee65f399238182cc0edee0bf3d3009b7fd28b94fc", "sha = the suite's own SHA['v0.9.3']")
put_zip(PK06_3, "outputs/SWF_005_BULLETPROOF_2026-11-05/B3/AMC_B12_THE_AUTOMATION_ECONOMY_v0.4.2_WORKING_COPY_UNAPPROVED.md", OUT / "B3/AMC_B12_THE_AUTOMATION_ECONOMY_v0.4.2_WORKING_COPY_UNAPPROVED.md")
put_zip(PK06_0A, "outputs/AMC_BOOKS_3_4_EDITORIAL_HANDOFF/AMC_BOOK4_B21_THE_HUMAN_ADVANTAGE_EDITORIAL_HANDOFF/03_CHAPTERS_DRAFTS_FRAGMENTS/factory_queue/0028_AMC_B21_BOOK_v0.9/B21_EVIDENCE_REGISTER_v4.csv",
        S4 / "factory/queue/0028_AMC_B21_BOOK_v0.9/B21_EVIDENCE_REGISTER_v4.csv")
put_file(ENG / "tests/S2_dbcand/swf_poc_v7_LIVE_POST_MIGRATION_cff966dd.db", S4 / "work/db/swf_poc_v7.db", None,
         "SUBSTITUTE for the authors' live db: estate copy from PKG06_OUTPUTS_FOLDERS_003.zip A3_FINAL; rows match the suite's expectations")
(OUT / "A3/_tmp").mkdir(parents=True, exist_ok=True); (OUT / "A4/_tmp").mkdir(parents=True, exist_ok=True)
(ENG / "tests/S2_FIXTURES.json").write_text(json.dumps({"layout_root": str(L), "original_prefix": "/tmp/claude-0/-home-claude/cd00bc73-92bb-5dbc-9a00-d6016094b297/scratchpad/",
                                                          "fixtures": rows}, indent=1), encoding="utf-8")
print(f"S2 layout built: {len(rows)} files under {L}")
