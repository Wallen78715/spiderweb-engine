"""Path-redirect preload for running the AUTHORS' copied test suites on this host (no test file and no pipeline file is edited).

The suites' fixture records (PREFLIGHT.json "outputs" paths) carry the authors' absolute Linux paths
  /tmp/claude-0/-home-claude/cd00bc73-92bb-5dbc-9a00-d6016094b297/scratchpad/...
This preload maps that one prefix to the rebuilt layout (SWF_REDIRECT_TO). On Windows the target carries the \\\\?\\ prefix because the
authors' relative paths reach 264 characters and this host has LongPathsEnabled = 0. It moves file locations only, never assertions.
One BOOT line per process is appended to SWF_REDIRECT_LOG; a run with zero BOOT lines is INVALID whatever its exit code.
"""
import builtins, io, os, subprocess, sys, time

FROM = os.environ.get("SWF_REDIRECT_FROM", "")
TO = os.environ.get("SWF_REDIRECT_TO", "")
LOG = os.environ.get("SWF_REDIRECT_LOG", "")
_hits = {"n": 0}


def _map(p):
    if not FROM or not TO:
        return p
    try:
        s = os.fspath(p)
    except TypeError:
        return p
    if isinstance(s, bytes):
        return p
    n = s.replace("\\", "/")
    if n.startswith(FROM):
        _hits["n"] += 1
        rest = n[len(FROM):]
        return TO + (rest.replace("/", "\\") if os.name == "nt" else rest)
    return p


def _wrap1(f):
    def g(p, *a, **k):
        return f(_map(p), *a, **k)
    g.__wrapped__ = f
    return g


if FROM and TO:
    builtins.open = _wrap1(builtins.open)
    io.open = _wrap1(io.open)
    for _n in ("stat", "lstat", "listdir", "scandir"):
        setattr(os, _n, _wrap1(getattr(os, _n)))
    _Popen_init = subprocess.Popen.__init__

    def _popen_init(self, args, *a, **k):
        if isinstance(args, (list, tuple)):
            args = [(_map(x) if isinstance(x, (str, os.PathLike)) else x) for x in args]
        return _Popen_init(self, args, *a, **k)
    subprocess.Popen.__init__ = _popen_init
    if LOG:
        with builtins.open.__wrapped__(LOG, "a", encoding="utf-8") as _f:
            _f.write(f"BOOT pid={os.getpid()} utc={time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} exe={sys.executable} argv={getattr(sys, 'argv', [])[:2]}\n")
