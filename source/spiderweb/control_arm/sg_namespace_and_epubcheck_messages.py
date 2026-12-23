#!/usr/bin/env python3
"""Two read-only probes (11 Dec 2026). Run under C:\\Python315.
A. EPUBCheck messages from the raw invocations in dead_gates_evidence/epubcheck_raw/*.stdout.txt (exact `java -jar epubcheck.jar <epub>`,
   the same command the gate runs), unique ERROR/FATAL/WARNING lines and the Messages line, paths shortened.
B. The specialist-gate namespace in spiderweb_package.py v1.1 (unchanged file): what open_gates_from() (line 252) returns for SG-### and RT-###
   metadata, and what check_founder_decision() (line 268) does with the result - fail OPEN or CLOSED. Also the 'waive' vocabulary.
   Synthetic decision files go to a NEW scratch folder (argv[1]). Writes dead_gates_evidence/SG_NAMESPACE_AND_EPUBCHECK_MESSAGES.json."""
import importlib.util, json, re, sys
from pathlib import Path

ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
RAW = ENG / "dead_gates_evidence" / "epubcheck_raw"
msgs = {}
for f in sorted(RAW.glob("*.stdout.txt")):
    lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
    keep = []
    for l in lines:
        if re.match(r"^(ERROR|FATAL|WARNING)", l) or "Messages:" in l or "No errors" in l:
            keep.append(re.sub(r"\([A-Z]:\\[^)]*?\\dev_e2e_java_1\\", "(", l)[:400])
    uniq = sorted(set(keep), key=keep.index)
    msgs[f.name.replace(".stdout.txt", "")] = uniq
    print("===", f.name); [print("   ", u) for u in uniq[:6]]

s = importlib.util.spec_from_file_location("swp", ENG / "engine" / "spiderweb_package.py"); SW = importlib.util.module_from_spec(s); s.loader.exec_module(SW)
D = Path(sys.argv[1]); D.mkdir(parents=True, exist_ok=False)
status = {"RT only": "WAITS FOR YOUR DECISION (RT-537)",
          "SG only": "WAITS FOR YOUR DECISION (SG-101)",
          "SG and RT": "WAITS FOR YOUR DECISION (SG-101, RT-537)",
          "SG, other wording": "Specialist gate SG-101 is OPEN and needs Johan's written decision",
          "RT, other wording": "Gate RT-537 is still open; Johan must decide",
          "RT with 4 digits": "WAITS FOR YOUR DECISION (RT-1234)",
          "no gate line at all": "Production status: ready for upload"}
B = {}
for k, line in status.items():
    ids = SW.open_gates_from({"status_line": line}, None)
    fd = SW.check_founder_decision(ids, None)
    B[k] = {"status_line": line, "open_gates_seen": ids, "founder_release_decision": fd["result"], "detail": fd.get("detail")}
    print(f"{k:22} seen={ids!s:14} founder_release_decision={fd['result']:4} | {fd.get('detail', '')[:90]}")
W = {}
for i, t in enumerate(["RT-537: waived.", "I waive RT-537 in writing and accept the risk.", "RT-537: close."]):
    f = D / f"decision_{i}.txt"; f.write_text(t + "\n", encoding="utf-8")
    r = SW.check_founder_decision(["RT-537"], str(f))
    W[t] = {"result": r["result"], "closed": r.get("closed_by_decision"), "not_decided": r.get("not_decided")}
    print(f"decision {t!r:52} -> {r['result']} closed={r.get('closed_by_decision')} not_decided={r.get('not_decided')}")
(ENG / "dead_gates_evidence" / "SG_NAMESPACE_AND_EPUBCHECK_MESSAGES.json").write_text(json.dumps({"epubcheck_messages": msgs, "namespace_probe": B, "waive_probe": W}, indent=1), encoding="utf-8")
