#!/usr/bin/env python3
"""Preserved-feature probe (read-only on the engine): spiderweb_package.py v1.1's founder-decision parser must still read refusals as refusals
and its PREFLIGHT must still carry its own engine_sha256. Decision files are synthetic and written to a NEW scratch folder (argv[1])."""
import hashlib, importlib.util, json, sys
from pathlib import Path
ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
s = importlib.util.spec_from_file_location("swp", ENG / "engine" / "spiderweb_package.py"); SW = importlib.util.module_from_spec(s); s.loader.exec_module(SW)
D = Path(sys.argv[1]); D.mkdir(parents=True, exist_ok=False)
CASES = [("positive control: plain close", "RT-537: close.", "PASS"),
         ("not authorised", "RT-537: not authorised.", "FAIL"),
         ("not ready", "RT-537 is not ready.", "FAIL"),
         ("not authorised to close", "RT-537: not authorised to close.", "FAIL"),
         ("not ready to close", "I am not ready to close RT-537.", "FAIL"),
         ("do not close", "Do not close RT-537 yet.", "FAIL"),
         ("hold", "Hold RT-537; I will close it next week.", "FAIL"),
         ("keep it open", "RT-537 close? No - keep it open.", "FAIL"),
         ("other gate closed only", "RT-538: close.", "FAIL"),
         ("synthetic marker", "TEST_ONLY. RT-537: close.", "FAIL")]
rows = []
for i, (label, text, want) in enumerate(CASES):
    f = D / f"decision_{i:02d}.txt"; f.write_text(text + "\n", encoding="utf-8")
    r = SW.check_founder_decision(["RT-537"], str(f))
    rows.append({"case": label, "text": text, "expected": want, "result": r["result"], "closed": r.get("closed_by_decision"), "held": r.get("held_by_decision"),
                 "not_decided": r.get("not_decided"), "ok": r["result"] == want})
pf = json.loads((ENG / "out" / "WWW_I_20261210T194554" / "PREFLIGHT.json").read_text(encoding="utf-8"))
eng_sha = hashlib.sha256((ENG / "engine" / "spiderweb_package.py").read_bytes()).hexdigest()
doc = {"engine_sha256_now": eng_sha, "parser_cases": rows, "parser_all_as_expected": all(r["ok"] for r in rows),
       "latest_real_preflight": {"file": "out/WWW_I_20261210T194554/PREFLIGHT.json", "engine": pf.get("engine"), "engine_sha256": pf.get("engine_sha256"),
                                 "stamp_equals_engine_file_now": pf.get("engine_sha256") == eng_sha}}
(ENG / "dead_gates_evidence" / "PRESERVED_FEATURES_SPIDERWEB_v1.1.json").write_text(json.dumps(doc, indent=1), encoding="utf-8")
for r in rows:
    print(f"{r['case']:28} {r['result']:4} expected {r['expected']:4} closed={r['closed']} held={r['held']} not_decided={r['not_decided']}")
print("all as expected:", doc["parser_all_as_expected"], "| PREFLIGHT engine_sha256 stamp == file now:", doc["latest_real_preflight"]["stamp_equals_engine_file_now"], eng_sha[:16])
