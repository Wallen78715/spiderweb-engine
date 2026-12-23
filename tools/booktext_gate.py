#!/usr/bin/env python3
"""booktext_gate.py -- check that no text of a book travels in a folder. Prints COUNTS only, never a word of either side.

    python tools/booktext_gate.py --corpus FILE [FILE ...] --target DIR [--k 8]
    python tools/booktext_gate.py --selftest

CORPUS files: .md .txt .json .html .xhtml (text); .epub .docx .zip (their xml/html/text members); .pdf (needs PyMuPDF).
METHOD: lower-case words [a-z0-9'] after tags and soft hyphens are removed; every run of K consecutive words (default 8) is hashed (md5, first 8 bytes).
A target file MATCHES when it holds at least one hashed run that also occurs in the corpus.
EXIT: 0 no target file matches, 3 at least one matches, 4 nothing to compare. --selftest uses MADE-UP words only: it plants a run into a temporary folder and shows the gate finds it."""
import argparse, hashlib, html, os, re, sys, tempfile, zipfile
from pathlib import Path

TEXT = {".md", ".txt", ".json", ".html", ".htm", ".xhtml", ".xml", ".opf", ".ncx", ".py", ".sh", ".cmd", ".ps1", ".csv", ".tsv", ".sha256", ".patch", ".log", ".cfg"}


def lp(p):
    p = os.path.abspath(str(p))
    return "\\\\?\\" + p if os.name == "nt" and len(p) > 240 and not p.startswith("\\\\?\\") else p


def words(t):
    t = t.replace("\u00ad", "").replace("\u200b", "")
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.findall(r"[a-z0-9']+", t.lower())


def shingles(ws, k):
    return {int.from_bytes(hashlib.md5(" ".join(ws[i:i + k]).encode()).digest()[:8], "big") for i in range(0, max(0, len(ws) - k + 1))}


def text_of(path):
    e = os.path.splitext(path)[1].lower()
    if e in TEXT:
        return open(lp(path), "rb").read().decode("utf-8", "replace")
    if e == ".pdf":
        import pymupdf
        d = pymupdf.open(lp(path))
        t = "\n".join(p.get_text() for p in d)
        d.close()
        return t
    if e in (".epub", ".docx", ".zip"):
        out = []
        with zipfile.ZipFile(lp(path)) as z:
            for n in z.namelist():
                if n.lower().endswith((".xhtml", ".html", ".htm", ".xml", ".txt", ".md", ".opf")) and not n.endswith("/"):
                    try:
                        out.append(z.read(n).decode("utf-8", "replace"))
                    except Exception:
                        pass
        return "\n".join(out)
    return ""


def corpus_set(files, k):
    s, n_words, unread = set(), 0, 0
    for f in files:
        try:
            ws = words(text_of(f))
        except Exception:
            unread += 1
            continue
        n_words += len(ws)
        s |= shingles(ws, k)
    return s, n_words, unread


def scan(target, corp, k):
    scanned, matched, nbin = 0, [], 0
    for dp, dn, fn in os.walk(lp(target)):
        for f in fn:
            p = os.path.join(dp, f)
            try:
                raw = open(p, "rb").read()
            except OSError:
                continue
            if b"\x00" in raw[:8192]:
                nbin += 1
                continue
            scanned += 1
            ws = words(raw.decode("utf-8", "replace"))
            hit = sum(1 for h in shingles(ws, k) if h in corp)
            if hit:
                matched.append((os.path.relpath(p, lp(target)).replace(os.sep, "/"), hit))
    return scanned, nbin, matched


def selftest(k):
    made_up = " ".join("zorb%d quill%d fandle%d" % (i, i * 7, i * 13) for i in range(1, 12)).split()
    with tempfile.TemporaryDirectory() as td:
        c = Path(td) / "corpus.txt"
        c.write_text(" ".join(made_up), encoding="utf-8")
        t = Path(td) / "target"
        t.mkdir()
        (t / "clean.txt").write_text("nothing here repeats the made up corpus at all, not even eight words in a row", encoding="utf-8")
        (t / "planted.txt").write_text("prefix words then " + " ".join(made_up[5:5 + k + 4]) + " and a suffix", encoding="utf-8")
        corp, nw, _ = corpus_set([c], k)
        s, nb, m = scan(t, corp, k)
        ok = [x[0] for x in m] == ["planted.txt"]
        print("SELFTEST (made-up words): corpus %d words, %d runs; target files scanned %d; matched %s -> %s" % (nw, len(corp), s, [x[0] for x in m], "OK, the gate finds a planted run and ignores a clean file" if ok else "FAILED"))
        return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", nargs="*", default=[])
    ap.add_argument("--target")
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest(a.k)
    if not a.corpus or not a.target:
        print("nothing to compare: give --corpus and --target")
        return 4
    corp, nw, unread = corpus_set(a.corpus, a.k)
    if not corp:
        print("CANNOT_CHECK: the corpus gave no runs (files unreadable: %d)" % unread)
        return 4
    scanned, nbin, matched = scan(a.target, corp, a.k)
    print("corpus: %d files (%d unreadable), %d words, %d distinct %d-word runs" % (len(a.corpus), unread, nw, len(corp), a.k))
    print("target: %d text files scanned, %d binary files skipped; files with a matching run: %d" % (scanned, nbin, len(matched)))
    for rel, n in matched[:40]:
        print("  MATCH %s (%d runs)" % (rel, n))
    print("VERDICT: %s" % ("NO_BOOK_TEXT_FOUND" if not matched else "BOOK_TEXT_FOUND"))
    return 0 if not matched else 3


if __name__ == "__main__":
    sys.exit(main())
