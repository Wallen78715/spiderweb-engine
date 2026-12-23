#!/usr/bin/env python3
"""verify_release.py -- check an extracted release against its SHA256SUMS.txt and MANIFEST.json (standard library only, any OS).

    python tools/verify_release.py [release_dir]          # default: the folder above tools/

Checks, and prints a count for each:
  1. SHA256SUMS.txt has LF line endings only (no CR byte), and every line is  <64 hex><two spaces><relative path>
  2. every listed file exists and its sha256 matches
  3. no file on disk is missing from SHA256SUMS.txt (ignored: __pycache__, TEST_RESULTS/_last_run*, and the generated paths named in GENERATED)
  4. every MANIFEST.json file entry exists with the recorded size and sha256
Exit status 0 only if every check is clean.
"""
import hashlib
import json
import os
import sys

IGNORE_DIRS = {"__pycache__", ".pytest_cache"}
# files that installing or testing generates (binary fixtures, outputs, the virtual environment): never part of the release, never reported as unlisted
GENERATED = ("source/spiderweb/control_arm/fixtures/covers/", "source/spiderweb/control_arm/fixtures/db/", "source/spiderweb/books/", "source/spiderweb/out/",
             "source/spiderweb/samples/synthetic_sample_book/files/", ".venv/")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    root = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    raw = open(os.path.join(root, "SHA256SUMS.txt"), "rb").read()
    crs = raw.count(b"\r")
    sums, malformed = {}, 0
    for ln in raw.decode("utf-8").splitlines():
        h, sep, name = ln.partition("  ")
        if len(h) != 64 or not sep or not name:
            malformed += 1
            continue
        sums[name] = h
    missing, bad = [], []
    for name, h in sums.items():
        p = os.path.join(root, *name.split("/"))
        if not os.path.isfile(p):
            missing.append(name)
        elif sha256(p) != h:
            bad.append(name)
    unlisted = []
    for dp, dns, fns in os.walk(root):
        rel_dir = os.path.relpath(dp, root).replace(os.sep, "/")
        dns[:] = [d for d in dns if d not in IGNORE_DIRS and not (rel_dir == "TEST_RESULTS" and d.startswith("_last_run"))]
        for fn in fns:
            rel = (fn if rel_dir == "." else rel_dir + "/" + fn)
            if rel == "SHA256SUMS.txt" or rel.endswith(".pyc") or rel.startswith(GENERATED):
                continue
            if rel not in sums:
                unlisted.append(rel)
    man = json.load(open(os.path.join(root, "MANIFEST.json"), encoding="utf-8"))
    m_missing, m_bad = [], []
    for e in man["files"]:
        p = os.path.join(root, *e["path"].split("/"))
        if not os.path.isfile(p):
            m_missing.append(e["path"])
        elif os.path.getsize(p) != e["bytes"] or sha256(p) != e["sha256"]:
            m_bad.append(e["path"])
    print("release folder        :", root)
    print("SHA256SUMS.txt        : %d entries | CR bytes %d | malformed lines %d" % (len(sums), crs, malformed))
    print("  missing %d | mismatched %d | files on disk not listed %d" % (len(missing), len(bad), len(unlisted)))
    print("MANIFEST.json         : %d file entries | missing %d | size/sha mismatch %d" % (len(man["files"]), len(m_missing), len(m_bad)))
    for tag, lst in (("MISSING", missing), ("MISMATCH", bad), ("UNLISTED", unlisted), ("MANIFEST-MISSING", m_missing), ("MANIFEST-MISMATCH", m_bad)):
        for x in lst[:10]:
            print("  %s: %s" % (tag, x))
    ok = not (crs or malformed or missing or bad or unlisted or m_missing or m_bad)
    print("VERIFY RESULT: %s" % ("OK - every file matches" if ok else "FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
