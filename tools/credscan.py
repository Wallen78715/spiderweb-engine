#!/usr/bin/env python3
"""credscan.py -- find credential-shaped text in a tree, and assemble made-up TEST keys at run time instead of storing them.

NO VALUE IS EVER PRINTED OR STORED. Reports carry: file, line, class, length, and a 12-hex sha256 prefix of the value.

    python tools/credscan.py scan     <dir> [--tsv out.tsv] [--gate P14_TOWER_TRANSPORT/tools]
    python tools/credscan.py assemble <dir> [--tsv out.tsv]        # rewrites .py files IN <dir>: run it on a COPY, never on an original

METHOD (written down so that two seats classifying the same strings can compare their results):
 1. CLASSES = the Tower transport gate's CREDENTIAL_PATTERNS (tower_core.py): PEM_PRIVATE_KEY, AWS_ACCESS_KEY_ID, SK_STYLE_API_KEY,
    GITHUB_TOKEN, SLACK_TOKEN, GOOGLE_API_KEY, STRIPE_KEY, TELEGRAM_BOT_TOKEN, SECRET_VALUE_ASSIGNMENT (32+ chars, at least 6 distinct
    characters, not a placeholder such as xxxxxx / 000000.. / test / dummy / example), plus the file names id_rsa, id_ed25519,
    id_ecdsa, *.pem, *.p12, *.pfx, .env. With --gate the real gate code (tower_core.scan_text) is run as a cross-check.
 2. SPAN = the match (group 2 for SECRET_VALUE_ASSIGNMENT), located inside the Python STRING token that holds it (tokenize).
 3. REWRITE (assemble): the token  "...XYZ..."  becomes  ("...X" + "YZ...")  at the first split point after which a re-scan of
    the whole file no longer matches. Prefix (b/r/u) and quote style are kept. Splits inside an escape sequence are refused.
 4. PROOF per file: compile() the old and the new source. Every str/bytes constant of the old module must still be present in the new
    one, and any extra constant must be a fragment of an old constant (CPython folds "a" + "b" when it compiles, so the value is
    assembled when the test module is compiled and is never stored contiguously in a file; it keeps the unused operand in co_consts).
    A file that fails this is NOT written. Each span value must also still occur inside a compiled constant.
 5. Then the owning battery is run before and after and the counted results compared (done by the release procedure, not here).
Spans that are not inside a plain Python string (f-strings, JS, JSON, Markdown ...) are reported as MANUAL and never rewritten.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import io
import os
import re
import sys
import tokenize

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cred_patterns import CRED  # noqa: E402  (same pattern list as the transport gate)

PLACEHOLDER = re.compile(r"(?i)^(x{6,}|0{8,}|f{8,}|test|dummy|example|changeme|placeholder|your[_-]?)")
FILE_NAMES = re.compile(r"(?i)(^|/)(id_rsa|id_ed25519|id_ecdsa)$|\.pem$|\.p12$|\.pfx$|(^|/)\.env$")
SKIP_EXT = {".bundle", ".zip", ".png", ".jpg", ".jpeg", ".gif", ".db", ".sqlite", ".pyc", ".gz", ".tar", ".pdf", ".ico", ".woff", ".woff2", ".7z", ".exe", ".dll"}
SKIP_DIRS = {"__pycache__", ".git", "node_modules", ".pytest_cache"}


def find_spans(text):
    out = []
    for name, rx in CRED:
        for m in rx.finditer(text):
            if name == "SECRET_VALUE_ASSIGNMENT":
                v = m.group(2)
                if PLACEHOLDER.search(v) or len(set(v)) < 6:
                    continue
                s, e = m.start(2), m.end(2)
            else:
                s, e = m.start(), m.end()
            out.append({"class": name, "start": s, "end": e, "line": text.count("\n", 0, s) + 1})
    return sorted(out, key=lambda d: (d["start"], d["class"]))


def h12(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:12]


def walk(root):
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in SKIP_DIRS)
        for fn in sorted(fns):
            if os.path.splitext(fn)[1].lower() in SKIP_EXT:
                continue
            full = os.path.join(dp, fn)
            yield full, os.path.relpath(full, root).replace(os.sep, "/")


def read_text(path):
    try:
        with open(path, "rb") as f:
            return f.read().decode("utf-8")
    except (UnicodeDecodeError, OSError):
        return None


def string_tokens(text):
    """-> (list of (start, end, tokenstring), list of fstring (start, end)) or None when the file does not tokenize."""
    lines = text.split("\n")
    offs = [0]
    for l in lines:
        offs.append(offs[-1] + len(l) + 1)
    toks, fst, stack = [], [], []
    try:
        for t in tokenize.generate_tokens(io.StringIO(text).readline):
            s = offs[t.start[0] - 1] + t.start[1]
            e = offs[t.end[0] - 1] + t.end[1]
            if t.type == tokenize.STRING:
                toks.append((s, e, t.string))
            elif t.type == getattr(tokenize, "FSTRING_START", -99):
                stack.append(s)
            elif t.type == getattr(tokenize, "FSTRING_END", -98) and stack:
                fst.append((stack.pop(), e))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return None
    return toks, fst


def consts(src, name):
    code = compile(src, name, "exec", dont_inherit=True, optimize=0)
    c = collections.Counter()

    def add(k):
        if isinstance(k, (str, bytes)):
            c[k] += 1
        elif isinstance(k, (tuple, frozenset)):
            for x in k:
                add(x)
        elif hasattr(k, "co_consts"):
            for x in k.co_consts:
                add(x)

    add(code)
    return c


def split_token(tok, k):
    m = re.match(r"(?i)^([rbu]{0,2})('''|\"\"\"|'|\")", tok)
    if not m:
        return None
    prefix, q = m.group(1), m.group(2)
    b0, b1 = len(prefix) + len(q), len(tok) - len(q)
    if not (b0 < k < b1):
        return None
    nbs, i = 0, k - 1
    while i >= b0 and tok[i] == "\\":
        nbs += 1
        i -= 1
    if nbs % 2 == 1:
        return None
    if len(q) == 3 and (tok[k - 1] == q[0] or tok[k] == q[0]):
        return None
    return "(" + tok[:k] + q + " + " + prefix + q + tok[k:] + ")"


def scan_tree(root, gate=None):
    rows, names, nfiles = [], [], 0
    gate_hits = 0
    C = None
    if gate:
        sys.path.insert(0, gate)
        import tower_core as C  # noqa: N813
    for full, rel in walk(root):
        if FILE_NAMES.search(rel):
            names.append(rel)
        text = read_text(full)
        if text is None:
            continue
        nfiles += 1
        for sp in find_spans(text):
            v = text[sp["start"]:sp["end"]]
            rows.append({"file": rel, "line": sp["line"], "class": sp["class"], "length": len(v), "sha12": h12(v)})
        if C is not None:
            h, _ = C.scan_text(text, rel)
            gate_hits += len(h)
    return rows, names, nfiles, gate_hits


def write_tsv(path, rows, cols):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\t".join(cols) + "\n")
        for r in rows:
            f.write("\t".join(str(r.get(c, "")) for c in cols) + "\n")


def cmd_scan(a):
    rows, names, nfiles, gh = scan_tree(a.dir, a.gate)
    by = collections.Counter(r["class"] for r in rows)
    files = sorted({r["file"] for r in rows})
    print("scanned %d text files | credential-shaped spans: %d in %d files | by class: %s | credential file names: %d%s"
          % (nfiles, len(rows), len(files), dict(by), len(names), (" | gate tower_core.scan_text hits: %d" % gh) if a.gate else ""))
    for r in rows[:80]:
        print("  %-52s line %-5d %-24s len %-4d sha12 %s" % (r["file"][:52], r["line"], r["class"], r["length"], r["sha12"]))
    for n in names:
        print("  FILE NAME REFUSED BY GATE:", n)
    if a.tsv:
        write_tsv(a.tsv, rows, ["file", "line", "class", "length", "sha12"])
    return 0


def cmd_assemble(a):
    report, changed = [], 0
    for full, rel in walk(a.dir):
        text = read_text(full)
        if text is None:
            continue
        spans = find_spans(text)
        if not spans:
            continue
        vals = [(text[s["start"]:s["end"]], s) for s in spans]
        if not rel.endswith(".py"):
            for v, s in vals:
                report.append({"file": rel, "line": s["line"], "class": s["class"], "length": len(v), "sha12": h12(v), "action": "MANUAL(not .py)", "constants_equivalent": "", "value_in_constants": ""})
            continue
        new = text
        ok_all = True
        for _ in range(6):
            sp_now = find_spans(new)
            if not sp_now:
                break
            tk = string_tokens(new)
            if tk is None:
                ok_all = False
                break
            toks, fst = tk
            edits = {}
            for sp in sp_now:
                if any(fs <= sp["start"] and sp["end"] <= fe for fs, fe in fst):
                    ok_all = False
                    continue
                host = next(((ts, te, t) for ts, te, t in toks if ts <= sp["start"] and sp["end"] <= te), None)
                if host is None:
                    ok_all = False
                    continue
                ts, te, t = host
                cands = list(range(sp["start"] + 3, sp["end"])) + list(range(sp["start"] + 1, min(sp["start"] + 3, sp["end"])))
                for k in cands:
                    cand = split_token(t, k - ts)
                    if cand is None:
                        continue
                    trial = new[:ts] + cand + new[te:]
                    if not any(s2["class"] == sp["class"] and ts <= s2["start"] <= ts + len(cand) for s2 in find_spans(trial)):
                        edits[(ts, te)] = cand
                        break
            if not edits:
                ok_all = False
                break
            for (ts, te), cand in sorted(edits.items(), reverse=True):
                new = new[:ts] + cand + new[te:]
        left = find_spans(new)
        try:
            co, cn = consts(text, rel), consts(new, rel)
            # equivalent = every old constant is still present AND every extra constant is a fragment of an old constant
            # (CPython keeps the operands of a folded concatenation in co_consts; they are never used on their own)
            same = not (co - cn) and all(any(isinstance(o, type(k)) and k in o for o in co) for k in (cn - co))
        except SyntaxError:
            same, cn = False, collections.Counter()
        in_const = all(any(v in k if isinstance(k, str) else False for k in cn) for v, _ in vals if v)
        status = "SPLIT" if (ok_all and not left and same) else "MANUAL(rewrite failed)"
        for v, s in vals:
            report.append({"file": rel, "line": s["line"], "class": s["class"], "length": len(v), "sha12": h12(v), "action": status,
                           "constants_equivalent": "yes" if same else "NO", "value_in_constants": "yes" if in_const else "NO"})
        if status == "SPLIT" and in_const:
            with open(full, "wb") as f:
                f.write(new.encode("utf-8"))
            changed += 1
    n_manual = sum(1 for r in report if r["action"].startswith("MANUAL"))
    print("assemble: %d span(s) in %d file(s); .py files rewritten: %d; MANUAL: %d" % (len(report), len({r['file'] for r in report}), changed, n_manual))
    for r in report:
        print("  %-48s line %-5d %-24s len %-4d sha12 %s  %s  constants_equivalent=%s value_in_compiled_constant=%s"
              % (r["file"][:48], r["line"], r["class"], r["length"], r["sha12"], r["action"], r["constants_equivalent"], r["value_in_constants"]))
    if a.tsv:
        write_tsv(a.tsv, report, ["file", "line", "class", "length", "sha12", "action", "constants_equivalent", "value_in_constants"])
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan"); s.add_argument("dir"); s.add_argument("--tsv"); s.add_argument("--gate")
    s.set_defaults(fn=cmd_scan)
    t = sub.add_parser("assemble"); t.add_argument("dir"); t.add_argument("--tsv")
    t.set_defaults(fn=cmd_assemble)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
