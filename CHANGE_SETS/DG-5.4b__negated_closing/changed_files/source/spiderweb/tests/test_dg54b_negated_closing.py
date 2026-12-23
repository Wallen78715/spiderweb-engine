#!/usr/bin/env python3
"""DG-5.4b -- 'I do not approve closing RT-537' is read as a close (the negation pattern knows 'close' but not 'closing', 'closed', 'closes'). Found by this seat; not in the authors' register.
Written by the Standalone Products seat for change set DG-5.4b (r3). Standard library only; imports engine/spiderweb_package.py by path. A FAIL here is the defect, reproduced."""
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


class DG54b(unittest.TestCase):
    def test_00_control_do_not_close_holds(self):
        self.assertEqual(decide("Do not close RT-537. Close RT-536 and RT-538.")["result"], "FAIL")

    def test_01_I_do_not_approve_closing_holds(self):
        r = decide("I do not approve closing RT-537. Close RT-536 and RT-538.")
        self.assertEqual(r["result"], "FAIL")
        self.assertIn("RT-537", r["held_by_decision"])

    def test_02_we_will_not_be_closing_holds(self):
        self.assertEqual(decide("We will not be closing RT-537; close RT-536 and RT-538.")["result"], "FAIL")

    def test_03_never_closed_holds(self):
        self.assertEqual(decide("RT-537 was never closed by me. Close RT-536 and RT-538.")["result"], "FAIL")

    def test_04_control_a_plain_close_still_passes(self):
        self.assertEqual(decide("Close RT-536, RT-537 and RT-538.")["result"], "PASS")


if __name__ == "__main__":
    unittest.main(verbosity=2)
