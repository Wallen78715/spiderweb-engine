#!/usr/bin/env python3
"""DG-5.4 -- the founder-decision reader counts a question, or a 'close A and B but leave C open' sentence, as an approval (authors' DG-5.4; adversarial rows A02a, A02b, A03).
Written by the Standalone Products seat for change set DG-5.4 (r3). Standard library only; imports engine/spiderweb_package.py by path. A FAIL here is the defect, reproduced."""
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


class DG54(unittest.TestCase):
    def test_00_control_a_plain_close_of_all_three_passes(self):
        self.assertEqual(decide("Close RT-536, RT-537 and RT-538.")["result"], "PASS")

    def test_01_A02a_a_question_with_the_answer_no_is_not_an_approval(self):
        self.assertEqual(decide("Close RT-536, RT-537 and RT-538? No.")["result"], "FAIL")

    def test_02_A02b_an_unanswered_question_is_not_an_approval(self):
        self.assertEqual(decide("Should I close RT-536, RT-537 and RT-538?")["result"], "FAIL")

    def test_03_A03_close_two_but_leave_one_open_keeps_that_one_open(self):
        r = decide("Close RT-536 and RT-538 but leave RT-537 open.")
        self.assertEqual(r["result"], "FAIL")
        self.assertIn("RT-537", r["held_by_decision"] + r["not_decided"])
        self.assertEqual(sorted(r["closed_by_decision"]), ["RT-536", "RT-538"])

    def test_04_the_older_wordings_that_must_keep_holding(self):
        for txt in ("Don't close RT-537. Close RT-536 and RT-538.", "Never close RT-537; close RT-536 and RT-538.",
                    "RT-537 must stay open. Close RT-536 and RT-538.", "Close RT-536 and RT-538. Hold RT-537."):
            with self.subTest(txt=txt):
                self.assertEqual(decide(txt)["result"], "FAIL")

    def test_05_a_question_followed_by_a_plain_close_still_closes(self):
        self.assertEqual(decide("Should we close RT-537? Yes. Close RT-536, RT-537 and RT-538.")["result"], "PASS")

    def test_06_a_file_marked_synthetic_still_cannot_release(self):
        self.assertEqual(decide("SYNTHETIC. Close RT-536, RT-537 and RT-538.")["result"], "FAIL")


if __name__ == "__main__":
    unittest.main(verbosity=2)
