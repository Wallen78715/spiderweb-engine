#!/usr/bin/env python3
"""apply_change_set.py -- apply (or reverse) one change set of CHANGE_SETS/ to a release folder.  Standard library only; no git, no patch program.

    python tools/apply_change_set.py CHANGE_SETS/<folder> [--root DIR] [--reverse] [--dry-run]

Reads <folder>/change_set.json (path, kind, before_sha256, after_sha256 per file).  Per file, forward:
  * the file holds the 'before' bytes          -> WRITE the 'after' bytes from <folder>/changed_files/ (re-hashed; must equal after_sha256)
  * the file already holds the 'after' bytes   -> ALREADY_APPLIED, left alone
  * the file holds something else (another change set touched it) -> MERGE: the hunks of <folder>/change.patch are applied by exact
    context match, each hunk exactly once; the new sha256 is printed (it cannot equal after_sha256, which was taken from the base);
    if every hunk is already in the file (its new text present once, its old text absent) -> ALREADY_APPLIED   [v1.1]
  * anything else (hunk not found, found twice, file missing) -> REFUSED
Reverse does the same from the 'after' state back to the 'before' state (from <folder>/original_files/); a file the change set added is deleted.
All-or-nothing: if any file is REFUSED nothing is written.  --root defaults to the folder above tools/ (the release folder).
Exit status: 0 done or nothing to do, 1 refused, 2 usage error.
With git instead:  git -c core.autocrlf=false apply --whitespace=nowarn <folder>/change.patch   (the default core.autocrlf=true rewrites line endings
while applying and the sha256 values then differ)."""
import argparse, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def split_lines(b):
    out, i = [], 0
    while i < len(b):
        j = b.find(b"\n", i)
        j = len(b) if j < 0 else j + 1
        out.append(b[i:j]); i = j
    return out


def parse_patch(b):
    """-> {path: [hunk, ...]}; hunk = [(op, line_bytes_with_eol), ...]; path None-safe; raises ValueError on a no-EOL marker."""
    files, cur, hunk = {}, None, None
    lines = split_lines(b)
    i = 0
    while i < len(lines):
        l = lines[i]
        if l.startswith(b"--- ") and i + 1 < len(lines) and lines[i + 1].startswith(b"+++ "):
            p = lines[i + 1][4:].rstrip(b"\r\n").split(b"\t")[0].decode("utf-8")
            cur = files.setdefault(p[2:] if p.startswith("b/") else p, []); hunk = None; i += 2; continue
        if l.startswith(b"@@"):
            hunk = []; cur.append(hunk); i += 1; continue
        if hunk is not None and l[:1] in (b" ", b"-", b"+"):
            hunk.append((l[:1].decode(), l[1:])); i += 1; continue
        if l.startswith(b"\\"):
            raise ValueError("a 'no newline at end of file' marker: merge mode does not handle it")
        i += 1
    return files


def merge(cur, hunks, reverse):
    """-> (new_bytes, None, already) or (None, why, False).  A hunk whose new text is already there exactly once (and whose old text is not) counts as already applied."""
    lines = split_lines(cur)
    done = 0
    for h in hunks:
        old = [t for o, t in h if o in (" ", "-" if not reverse else "+")]
        new = [t for o, t in h if o in (" ", "+" if not reverse else "-")]
        hits = [k for k in range(len(lines) - len(old) + 1) if lines[k:k + len(old)] == old]
        if len(hits) == 1:
            lines[hits[0]:hits[0] + len(old)] = new
        elif len(hits) == 0 and new != old and len([k for k in range(len(lines) - len(new) + 1) if lines[k:k + len(new)] == new]) == 1:
            done += 1
        else:
            return None, "hunk found %d times" % len(hits), False
    return b"".join(lines), None, bool(hunks) and done == len(hunks)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder"); ap.add_argument("--root", default=os.path.dirname(HERE)); ap.add_argument("--reverse", action="store_true"); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    cj = os.path.join(a.folder, "change_set.json")
    if not os.path.isfile(cj):
        print("no change_set.json in", a.folder); return 2
    cs = json.load(open(cj, encoding="utf-8"))
    patch = None
    plan, bad = [], []
    for f in cs["files"]:
        tgt = os.path.join(a.root, f["path"])
        cur = open(tgt, "rb").read() if os.path.isfile(tgt) else None
        wb, wa = (f["before_sha256"], f["after_sha256"]) if not a.reverse else (f["after_sha256"], f["before_sha256"])
        src = os.path.join(a.folder, "changed_files" if not a.reverse else "original_files", f["path"])
        cs_ = None if cur is None else sha(cur)
        if cs_ is not None and cs_ == wa:
            plan.append((f["path"], tgt, None, "ALREADY_" + ("REVERSED" if a.reverse else "APPLIED"), cs_))
        elif cs_ == wb and wa is None:
            plan.append((f["path"], tgt, None, "DELETE", None))
        elif cs_ == wb and os.path.isfile(src):
            plan.append((f["path"], tgt, open(src, "rb").read(), "WRITE", wa))
        elif cs_ is None and wb is None and os.path.isfile(src):
            plan.append((f["path"], tgt, open(src, "rb").read(), "WRITE", wa))
        elif cs_ is not None:
            try:
                if patch is None:
                    patch = parse_patch(open(os.path.join(a.folder, "change.patch"), "rb").read())
                new, why, already = merge(cur, patch.get(f["path"], []), a.reverse) if patch.get(f["path"]) else (None, "no hunks for this path", False)
            except ValueError as e:
                new, why, already = None, str(e), False
            if new is not None and already:
                plan.append((f["path"], tgt, None, "ALREADY_" + ("REVERSED" if a.reverse else "APPLIED"), None))
            elif new is None:
                bad.append((f["path"], "holds %s, expected %s; merge failed: %s" % (cs_[:12], (wb or "no file")[:12], why)))
            else:
                plan.append((f["path"], tgt, new, "MERGE", sha(new)))
        else:
            bad.append((f["path"], "file missing, expected %s" % (wb or "no file")[:12]))
    print("change set %s (%s) -> %s%s" % (cs["id"], cs["slug"], a.root, "  [REVERSE]" if a.reverse else ""))
    for p, t, d, what, h in plan:
        print("  %-16s %s%s" % (what, p, "  sha256 %s" % h[:12] if h and what == "MERGE" else ""))
    for p, why in bad:
        print("  REFUSED          %s: %s" % (p, why))
    if bad:
        print("nothing was written"); return 1
    if a.dry_run:
        print("dry run: nothing was written"); return 0
    for p, t, d, what, h in plan:
        if what in ("WRITE", "MERGE"):
            os.makedirs(os.path.dirname(t), exist_ok=True); open(t, "wb").write(d)
        elif what == "DELETE":
            os.remove(t)
    for p, t, d, what, h in plan:
        if what in ("WRITE", "MERGE") and sha(open(t, "rb").read()) != h:
            print("  VERIFY FAILED", p); return 1
    print("done; every written file re-hashed"); return 0


if __name__ == "__main__":
    sys.exit(main())
