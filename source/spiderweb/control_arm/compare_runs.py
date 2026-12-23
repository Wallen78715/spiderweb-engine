#!/usr/bin/env python3
"""C6 determinism: compare two control-arm runs of run_control_arm_v2.py. Deterministic = same pinned subject sha (start and end of BOTH runs),
same harness / battery hashes, identical verdict vector AND identical outcome vector. Any differing row is listed, never averaged away.
Usage: python compare_runs.py CA_RUN_003 CA_RUN_004 > out"""
import json, sys
from pathlib import Path
ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
a, b = (json.loads((ENG / "CA" / r / "CONTROL_ARM_RESULTS.json").read_text(encoding="utf-8")) for r in sys.argv[1:3])


def rows(res):
    v = {k: (r.get("verdict"), r.get("designated_red"), r.get("designated_total"), tuple(r.get("red_tests", []))) for k, r in res["arms"].items()}
    o = {(arm, s, t): oc for arm, r in list(res["arms"].items()) + [("BASELINE", {"battery": res["baseline"]})] for s, su in (r.get("battery") or {}).items() for t, oc in su["tests"].items()}
    return v, o


va, oa = rows(a); vb, ob = rows(b)
hash_diff = {k: (a["hashes_start"][k]["sha256"], b["hashes_start"].get(k, {}).get("sha256")) for k in a["hashes_start"] if a["hashes_start"][k]["sha256"] != b["hashes_start"].get(k, {}).get("sha256")}
doc = {"runs": sys.argv[1:3],
       "subject_sha256": {r["run_id"]: {"pinned": r["subject_sha256_pinned"], "start": r["subject_sha256_start"], "end": r["subject_sha256_end"]} for r in (a, b)},
       "same_subject_all_four_readings": len({a["subject_sha256_start"], a["subject_sha256_end"], b["subject_sha256_start"], b["subject_sha256_end"], a["subject_sha256_pinned"]}) == 1,
       "harness_battery_predeclared_hash_differences": hash_diff,
       "verdict_vector_sha256": {a["run_id"]: a["determinism"]["verdict_vector_sha256"], b["run_id"]: b["determinism"]["verdict_vector_sha256"]},
       "outcome_vector_sha256": {a["run_id"]: a["determinism"]["outcome_vector_sha256"], b["run_id"]: b["determinism"]["outcome_vector_sha256"]},
       "verdict_rows_differing": sorted(k for k in set(va) | set(vb) if va.get(k) != vb.get(k)),
       "outcome_rows_differing": sorted(f"{k[0]}|{k[1]}|{k[2]}: {oa.get(k)} vs {ob.get(k)}" for k in set(oa) | set(ob) if oa.get(k) != ob.get(k)),
       "outcome_rows_compared": len(set(oa) | set(ob)), "verdict_rows_compared": len(set(va) | set(vb)),
       "tally": {a["run_id"]: a["tally"], b["run_id"]: b["tally"]},
       "wall_time": {r["run_id"]: [r["started_utc"], r["finished_utc"]] for r in (a, b)}}
doc["deterministic"] = (doc["same_subject_all_four_readings"] and not hash_diff and not doc["verdict_rows_differing"] and not doc["outcome_rows_differing"]
                        and a["determinism"]["verdict_vector_sha256"] == b["determinism"]["verdict_vector_sha256"] and a["determinism"]["outcome_vector_sha256"] == b["determinism"]["outcome_vector_sha256"])
print(json.dumps(doc, indent=1))
