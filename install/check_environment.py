#!/usr/bin/env python3
"""check_environment.py -- report what this machine has and what each missing piece breaks.
Standard library only. Offline: it never opens the network, never installs anything and never launches a browser.

    python install/check_environment.py [--profile verifier|build|all]

verifier = what engine/spiderweb_package.py (the checker behind spiderweb.cmd) imports; build = what the build engines publish_pipeline_v1.8.x need;
all = both. Exit status 0 when every REQUIRED item of the profile is present, 1 otherwise. Items marked optional never change the status."""
import argparse, hashlib, importlib, importlib.metadata as md, os, platform, shutil, subprocess, sys
from pathlib import Path


def mod(names, dist):
    last = "not importable"
    for n in names:
        try:
            m = importlib.import_module(n)
            try:
                v = md.version(dist)
            except Exception:
                v = getattr(m, "__version__", "?")
            return True, "%s %s" % (n, v)
        except Exception as e:  # an import that fails for ANY reason counts as missing, with the reason
            last = "%s: %s" % (type(e).__name__, str(e)[:90])
    return False, last


def prog(name, args):
    p = shutil.which(name)
    if not p:
        return False, "not on PATH"
    try:
        r = subprocess.run([p] + args, capture_output=True, text=True, timeout=25)
        t = (r.stdout + r.stderr).strip().splitlines()
        return True, "%s | %s" % (p, t[0][:70] if t else "")
    except Exception as e:
        return True, "%s | version unreadable (%s)" % (p, type(e).__name__)


def browser():
    cands = []
    env = os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    if env and env != "0":
        cands.append(Path(env))
    if os.name == "nt":
        cands.append(Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright")
    elif sys.platform == "darwin":
        cands.append(Path.home() / "Library" / "Caches" / "ms-playwright")
    else:
        cands.append(Path.home() / ".cache" / "ms-playwright")
    for c in cands:
        if c.is_dir():
            f = sorted(x.name for x in c.iterdir() if x.name.startswith(("chromium_headless_shell-", "chromium-")))
            if f:
                return True, "%s : %s (presence only; no browser was launched)" % (c, ", ".join(f))
    return False, "no chromium folder under " + ", ".join(str(c) for c in cands)


def epubcheck():
    j = os.environ.get("EPUBCHECK_JAR", "")
    if j and Path(j).is_file():
        return True, "%s (sha256 %s...)" % (j, hashlib.sha256(Path(j).read_bytes()).hexdigest()[:16])
    return False, "EPUBCHECK_JAR is not set to an existing file"


# (label, profiles, required, check, what breaks without it)
ITEMS = [
    ("python", "vb", True, lambda: (True, "%s %s" % (platform.python_implementation(), platform.python_version())), "nothing runs; the build host used 3.15.2, 3.12.3 is the WSL interpreter; the lowest working version is UNKNOWN"),
    ("PyMuPDF (pymupdf)", "v", True, lambda: mod(["pymupdf", "fitz"], "PyMuPDF"), "spiderweb_package.py imports it (line 594) to read every interior and cover PDF; behaviour when it is absent was NOT measured"),
    ("Pillow (PIL)", "vb", True, lambda: mod(["PIL"], "pillow"), "spiderweb_package.py line 547 and the build engine line 1217 read images with it; MEASURED: when the import failed the Kindle cover check reported FAIL (fail-closed)"),
    ("pypdf", "b", True, lambda: mod(["pypdf"], "pypdf"), "the build engines count pages and read fonts with it"),
    ("playwright", "b", True, lambda: mod(["playwright"], "playwright"), "MEASURED: render_pdf raises ModuleNotFoundError, so no interior, traceability or cover PDF can be made and the end-to-end suites fail"),
    ("chromium browser build", "b", True, browser, "playwright cannot render without its browser (fetch with: python -m playwright install chromium; NEEDS THE NETWORK)"),
    ("pandoc", "b", True, lambda: prog("pandoc", ["--version"]), "the build engines make the EPUB from markdown with it (the engine's own comments name pandoc 3.1.3; 3.14 was found on the build host)"),
    ("pdftotext (poppler)", "b", True, lambda: prog("pdftotext", ["-v"]), "the build engines extract rendered text with it for the text gates"),
    ("java", "vb", False, lambda: prog("java", ["-version"]), "optional for CANDIDATE builds; without it EPUBCheck cannot run: kindle.epubcheck is UNAVAILABLE, RELEASE mode BLOCKS the Kindle format, and the four *_v182j* suites refuse to load"),
    ("EPUBCHECK_JAR", "vb", False, epubcheck, "optional for CANDIDATE builds; the engine pins EPUBCheck 5.1.0 in its labels while 5.2.1 was what ran on the build host (READ in 00_DEAD_GATES_FIXED.md)"),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", choices=("verifier", "build", "all"), default="all")
    a = ap.parse_args()
    flag = {"verifier": "v", "build": "b", "all": "vb"}[a.profile]
    bad = 0
    print("check_environment: profile=%s  interpreter=%s" % (a.profile, sys.executable))
    for label, prof, req, fn, why in ITEMS:
        if not any(c in flag for c in prof):
            continue
        ok, info = fn()
        status = "OK" if ok else ("MISSING" if req else "MISSING (optional)")
        if not ok and req:
            bad += 1
        print("%-26s %-18s %s" % (label, status, info))
        if not ok:
            print("%-26s %-18s breaks: %s" % ("", "", why))
    print("RESULT: %s" % ("every required item of the profile is present" if not bad else "%d required item(s) missing" % bad))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
