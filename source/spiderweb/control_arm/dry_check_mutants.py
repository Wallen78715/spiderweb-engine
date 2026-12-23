#!/usr/bin/env python3
"""Dry check: generate every control-arm mutant into a temp folder and compile it (no suite runs)."""
import importlib.util, json, py_compile, sys, tempfile
from pathlib import Path
here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("rca", here / "run_control_arm.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
pred = json.loads(m.PRED.read_text(encoding="utf-8"))
arms = [(g, g) for g in pred["designated_tests"]] + [("X_EXIT_ALWAYS_0", "__none__"), ("X_NO_QUARANTINE", "__none__"), ("X_VERDICT_NEVER_FAILS", "__none__"), ("NOOP", "__none__"), ("KILL", "__none__")]
d = Path(tempfile.mkdtemp(prefix="ca_dry_", dir=str(m.ENG / "CA")))
ok = 0
for arm, target in arms:
    p = d / f"M_{arm}.py"; m.make_mutant(arm, target, p); py_compile.compile(str(p), doraise=True, cfile=str(d / f"{arm}.pyc")); ok += 1
print(f"generated and compiled {ok}/{len(arms)} mutants in {d}")
s = (d / "M_production_residue.py").read_text(encoding="utf-8"); base = m.SUBJECT.read_text(encoding="utf-8")
print("extra lines vs subject:", len(s.splitlines()) - len(base.splitlines()))
print([l for l in s.splitlines() if "CONTROL-ARM" in l or l.startswith("gate_production_residue =")])
