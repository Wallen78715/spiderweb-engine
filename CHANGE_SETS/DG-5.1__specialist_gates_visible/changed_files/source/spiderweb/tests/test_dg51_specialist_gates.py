#!/usr/bin/env python3
"""DG-5.1 -- specialist gates SG-### are invisible to the founder-decision check (authors' 00_DEAD_GATES_FIXED.md section 5 item 1: the engine FAILS OPEN on them).
Written by the Standalone Products seat for change set DG-5.1 (r3). Standard library only; imports engine/spiderweb_package.py by path. A FAIL here is the defect, reproduced."""
import importlib.util, tempfile, unittest
from pathlib import Path

ENG = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("spw_pkg_under_test", ENG / "engine" / "spiderweb_package.py")
PKG = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(PKG)
GATES = ["RT-536", "RT-537", "RT-538"]


def decide(text, gates=GATES):
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "decision.txt"
        p.write_text(text, encoding="utf-8")
        return PKG.check_founder_decision(list(gates), str(p))


def md(status):
    return {"status_line": status}


class DG51(unittest.TestCase):
    def test_00_control_an_RT_gate_in_the_status_line_is_seen(self):
        self.assertEqual(PKG.open_gates_from(md("SYNTHETIC. The release WAITS FOR YOUR DECISION (RT-537); made-up identifier."), None), ["RT-537"])

    def test_01_a_specialist_gate_in_the_status_line_is_seen(self):
        self.assertEqual(PKG.open_gates_from(md("SYNTHETIC. The release WAITS FOR YOUR DECISION (SG-101); made-up identifier."), None), ["SG-101"],
                         "a gate the reader cannot see is a gate that cannot block")

    def test_02_both_kinds_together_are_seen_and_sorted(self):
        self.assertEqual(PKG.open_gates_from(md("WAITS FOR YOUR GATE DECISIONS (RT-538, SG-101 and RT-537)"), None), ["RT-537", "RT-538", "SG-101"])

    def test_03_an_open_specialist_gate_with_no_decision_file_fails_closed(self):
        r = PKG.check_founder_decision(PKG.open_gates_from(md("WAITS FOR YOUR DECISION (SG-101)"), None), None)
        self.assertEqual(r["result"], "FAIL")

    def test_04_a_decision_that_names_and_closes_the_specialist_gate_releases_it(self):
        r = decide("Close SG-101.", PKG.open_gates_from(md("WAITS FOR YOUR DECISION (SG-101)"), None))
        self.assertEqual(r["result"], "PASS")

    def test_05_a_decision_that_closes_only_the_RT_gate_does_not_release_the_specialist_gate(self):
        r = decide("Close RT-537.", PKG.open_gates_from(md("WAITS FOR YOUR DECISIONS (RT-537, SG-101)"), None))
        self.assertEqual(r["result"], "FAIL")
        self.assertEqual(r["not_decided"], ["SG-101"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
