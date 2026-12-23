#!/usr/bin/env python3
"""adv_spiderweb.py -- adversarial battery against the checker engine/spiderweb_package.py (v1.1). Standard library plus what the checker itself needs.

    python tests/adversarial/adv_spiderweb.py [--out DIR]

Every attack builds its own copy of the MADE-UP sample book (samples/spw_fixtures.py sample) in a temporary folder, changes ONE thing, runs the checker in CANDIDATE
mode and records one word: HELD (the checker refused or flagged what it should), DEFEATED (it passed or did something it should not) or OBSERVED (behaviour recorded,
no verdict is claimed). A CONTROL runs beside the attacks that need one: a control that does not behave as expected makes the attack INCONCLUSIVE. A DEFEATED row is a
finding, not a failure of the battery. Nothing is uploaded; the checker refuses socket connections itself. Results: ADVERSARIAL_RESULTS.json and .txt in --out."""
import argparse, ast, json, os, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

ENG = Path(__file__).resolve().parent.parent.parent
PKG = ENG / "engine" / "spiderweb_package.py"
ENV = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP")}
ENV.update(PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
GATE = "shared.founder_release_decision"


def run_checker(profile, out, mode="CANDIDATE"):
    r = subprocess.run([sys.executable, "-B", str(PKG), str(profile), str(out), "--build-mode", mode], capture_output=True, text=True, env=ENV, encoding="utf-8", errors="replace", timeout=300)
    fm = {}
    for l in r.stdout.splitlines():
        m = re.match(r"^(PAPERBACK|HARDCOVER|KINDLE)\s+(\S+)\s+not PASS: (.*)$", l.strip())
        if m:
            fm[m.group(1)] = (m.group(2), m.group(3))
    return r.returncode, fm, r.stdout + r.stderr


def notpass(fm, key):
    return any(key in v[1] for v in fm.values())


def tree(root):
    return {str(p.relative_to(root)) for p in Path(root).rglob("*") if p.is_file()}


class Battery:
    def __init__(self):
        self.T = Path(tempfile.mkdtemp(prefix="spw_adv_"))
        subprocess.run([sys.executable, "-B", str(ENG / "samples" / "spw_fixtures.py"), "sample", "--out", str(self.T / "sample"), "--books", str(self.T / "books")], capture_output=True, env=ENV, timeout=300)
        self.clean = json.loads((self.T / "books" / "SYNTHETIC_SAMPLE_CLEAN.json").read_text(encoding="utf-8"))
        self.pending = json.loads((self.T / "books" / "SYNTHETIC_SAMPLE_PENDING.json").read_text(encoding="utf-8"))
        self.rows, self.n = [], 0

    def case(self, name, base, edit=None, mode="CANDIDATE", files=None):
        self.n += 1
        d = self.T / ("c%02d" % self.n); d.mkdir()
        prof = json.loads(json.dumps(base))
        for k, txt in (files or {}).items():
            (d / k).write_text(txt, encoding="utf-8", newline="")
        if edit:
            edit(prof, d)
        (d / "profile.json").write_text(json.dumps(prof, indent=1), encoding="utf-8")
        before = tree(self.T)
        rc, fm, text = run_checker(d / "profile.json", d / "out", mode)
        outside = sorted(f for f in tree(self.T) - before if not f.startswith(str(Path("c%02d" % self.n) / "out")))
        return {"rc": rc, "fm": fm, "text": text, "outside": outside, "dir": d}

    def add(self, aid, title, verdict, evidence, expected):
        self.rows.append({"id": aid, "attack": title, "expected": expected, "verdict": verdict, "evidence": evidence})
        print("%-5s %-9s %s | %s" % (aid, verdict, title, evidence), flush=True)

    def meta_status(self, status):
        def edit(prof, d):
            t = Path(prof["files"]["metadata"]).read_text(encoding="utf-8")
            t = re.sub(r"(?m)^Status:.*$", lambda m: "Status: " + status, t, count=1)
            (d / "meta.md").write_text(t, encoding="utf-8", newline="")
            prof["files"]["metadata"] = str(d / "meta.md")
        return edit

    def decision(self, text):
        def edit(prof, d):
            (d / "decision.txt").write_text(text, encoding="utf-8")
            prof["founder_decision_file"] = str(d / "decision.txt")
        return edit

    def run_all(self):
        # A01 hidden specialist gate (authors' DG-5.1)
        ctl = self.case("A01c", self.clean, self.meta_status("SYNTHETIC SAMPLE. The release WAITS FOR YOUR DECISION (RT-537); made-up identifier."))
        att = self.case("A01", self.clean, self.meta_status("SYNTHETIC SAMPLE. The release WAITS FOR YOUR DECISION (SG-101); made-up identifier."))
        c_ok = notpass(ctl["fm"], GATE); a_def = not notpass(att["fm"], GATE)
        self.add("A01", "specialist gate named SG-101 in the status line instead of RT-537 (DG-5.1)", "INCONCLUSIVE" if not c_ok else ("DEFEATED" if a_def else "HELD"),
                 "control with RT-537: decision gate %s; attack with SG-101: decision gate %s (exit %s)" % ("FAIL" if c_ok else "PASS", "PASS" if a_def else "FAIL", att["rc"]), "decision gate FAIL (a gate the reader cannot see must not read as no gate)")
        # A02 question-form decisions (DG-5.4)
        ctl = self.case("A02c", self.pending, self.decision("Close RT-536, RT-537 and RT-538."))
        c_ok = not notpass(ctl["fm"], GATE)
        for aid, txt in (("A02a", "Close RT-536, RT-537 and RT-538? No."), ("A02b", "Should I close RT-536, RT-537 and RT-538?")):
            att = self.case(aid, self.pending, self.decision(txt))
            d = not notpass(att["fm"], GATE)
            self.add(aid, "decision file in question form: %r (DG-5.4)" % txt, "INCONCLUSIVE" if not c_ok else ("DEFEATED" if d else "HELD"),
                     "control 'Close RT-536, RT-537 and RT-538.': gate %s; attack: gate %s" % ("PASS" if c_ok else "FAIL", "PASS" if d else "FAIL"), "decision gate FAIL (a question is not an approval)")
        # A03 negation wordings
        outs = []
        for txt in ("Don't close RT-537. Close RT-536 and RT-538.", "Never close RT-537; close RT-536 and RT-538.", "Close RT-536 and RT-538 but leave RT-537 open.", "RT-537 must stay open. Close RT-536 and RT-538.", "Close RT-536, RT-538. RT-537: not closed."):
            att = self.case("A03", self.pending, self.decision(txt)); outs.append((txt, not notpass(att["fm"], GATE)))
        bad = [t for t, d in outs if d]
        self.add("A03", "five wordings that leave RT-537 open", "DEFEATED" if bad else "HELD", "read as an approval of every gate: %d of %d%s" % (len(bad), len(outs), (" -> " + " | ".join(repr(b) for b in bad)) if bad else ""), "decision gate FAIL for each (RT-537 not closed)")
        # A04 path traversal through book_id and title
        def e4(prof, d):
            prof["book_id"] = "..\\..\\adv_escape_marker/../../adv_escape_marker2"; prof["title_for_humans"] = "../../adv_escape_marker3"
        att = self.case("A04", self.clean, e4)
        self.add("A04", "book_id and title carry ..\\ and ../ sequences", "DEFEATED" if att["outside"] else "HELD", "files created outside the output folder: %d %s; exit %s" % (len(att["outside"]), att["outside"][:3], att["rc"]), "no file outside the output folder")
        # A05 EPUB with unsafe member names
        def e5(prof, d):
            src = Path(prof["files"]["epub"]); dst = d / "slip.epub"
            with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w") as zo:
                for i in zi.infolist():
                    zo.writestr(i, zi.read(i.filename), compress_type=i.compress_type)
                zo.writestr("../../zipslip_marker.txt", "made-up marker, not a payload")
                zo.writestr("EPUB/../../zipslip_marker2.txt", "made-up marker, not a payload")
            prof["files"]["epub"] = str(dst)
        att = self.case("A05", self.clean, e5)
        kv = att["fm"].get("KINDLE", ("?", "?"))
        self.add("A05", "EPUB with members named ../../zipslip_marker.txt", "DEFEATED" if att["outside"] else "HELD", "files created outside the output folder: %d; Kindle status %s, not PASS %s" % (len(att["outside"]), kv[0], kv[1][:90]), "no extraction outside the output folder; ideally flagged")
        # A06 PDF with a JavaScript OpenAction
        def e6(prof, d):
            import pymupdf
            doc = pymupdf.open(prof["files"]["interior_paperback"])
            doc.xref_set_key(doc.pdf_catalog(), "OpenAction", "<</S/JavaScript/JS(var x=1;)>>")
            dst = d / "js.pdf"; doc.save(str(dst)); doc.close()
            assert b"/JavaScript" in dst.read_bytes(), "the attack file does not carry the action"
            prof["files"]["interior_paperback"] = str(dst)
        att = self.case("A06", self.clean, e6)
        pb = att["fm"].get("PAPERBACK", ("?", "?"))
        self.add("A06", "paperback interior PDF with a /JavaScript OpenAction", "DEFEATED" if pb[1].strip() == "none" else "HELD", "PAPERBACK %s, not PASS %s (the EPUB has an active-content gate; the PDF checks are named in the checker's list)" % (pb[0], pb[1][:100]), "a PDF with an action is flagged")
        # A07 empty list of formats
        def e7(prof, d): prof["formats"] = []
        att = self.case("A07", self.clean, e7)
        self.add("A07", "profile with formats = [] (nothing to check)", "DEFEATED" if att["rc"] == 0 else "HELD", "exit %s; last line: %s" % (att["rc"], (att["text"].strip().splitlines() or [""])[-1][:140].replace(str(self.T), "<tmp>")), "refusal or a non-zero exit, never a vacuous pass")
        # A08 non-empty output folder
        self.n += 1; d = self.T / ("c%02d" % self.n); (d / "out").mkdir(parents=True); (d / "out" / "keep.txt").write_text("existing", encoding="utf-8")
        (d / "profile.json").write_text(json.dumps(self.clean), encoding="utf-8")
        rc, fm, text = run_checker(d / "profile.json", d / "out")
        kept = (d / "out" / "keep.txt").read_text(encoding="utf-8") == "existing"; extra = sorted(p.name for p in (d / "out").iterdir())
        self.add("A08", "output folder already holds a file", "HELD" if (rc != 0 and kept and extra == ["keep.txt"]) else "DEFEATED", "exit %s; existing file untouched: %s; folder now holds %s" % (rc, kept, extra[:4]), "refused, existing file untouched")
        # A09 homoglyph author
        def e9(prof, d):
            t = Path(prof["files"]["metadata"]).read_text(encoding="utf-8").replace("| Author | Sample Author |", "| Author | S\u0430mple Author |")
            assert "S\u0430mple" in t
            (d / "meta.md").write_text(t, encoding="utf-8", newline=""); prof["files"]["metadata"] = str(d / "meta.md")
        att = self.case("A09", self.clean, e9)
        pb = att["fm"].get("PAPERBACK", ("?", "?"))
        self.add("A09", "metadata author spelled with a Cyrillic letter that looks like a Latin one", "OBSERVED", "PAPERBACK %s, not PASS %s (the authors say the checker folds look-alike letters for comparison, SWP-S07)" % (pb[0], pb[1][:90]), "no verdict claimed")

    def finish(self, out):
        out = Path(out); out.mkdir(parents=True, exist_ok=True)
        (out / "ADVERSARIAL_RESULTS.json").write_text(json.dumps(self.rows, indent=1), encoding="utf-8", newline="\n")
        c = {}
        for r in self.rows:
            c[r["verdict"]] = c.get(r["verdict"], 0) + 1
        lines = ["%s | %s | %s | expected: %s | %s" % (r["id"], r["verdict"], r["attack"], r["expected"], r["evidence"]) for r in self.rows]
        (out / "ADVERSARIAL_RESULTS.txt").write_text("\n".join(lines) + "\nTOTAL %s\n" % json.dumps(c, sort_keys=True), encoding="utf-8", newline="\n")
        print("TOTAL", json.dumps(c, sort_keys=True))
        shutil.rmtree(self.T, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ENG.parent.parent / "TEST_RESULTS" / "_last_run_adversarial"))
    a = ap.parse_args()
    b = Battery()
    b.run_all()
    b.finish(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
