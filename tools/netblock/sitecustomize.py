"""netblock/sitecustomize.py -- loopback-only network guard for the WHITEBOXX test runs.

Python imports `sitecustomize` automatically at start-up when this directory is on PYTHONPATH (tools/run_batteries.py does
that for every battery unless --allow-network is given). It refuses any socket connection / send to a non-loopback
address and any host-name lookup other than `localhost`, and appends one line per event to $WBX_NETBLOCK_LOG:

    boot pid=...        one per interpreter that loaded the guard (proves the guard was actually active)
    ALLOW host:port     a loopback connection (the product's own 127.0.0.1 UI server tests need these)
    REFUSED host:port   a non-loopback connection attempt (raises OSError; nothing leaves the machine)

It is a guard inside Python processes only. It cannot stop a non-Python child. On Linux the release instructions
additionally run the whole suite inside `unshare -n` (a network namespace with no interfaces except loopback).
"""
import os
import socket
import sys

_LOG = os.environ.get("WBX_NETBLOCK_LOG")


def _log(line):
    if not _LOG:
        return
    try:
        with open(_LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


def _local(addr):
    if isinstance(addr, (str, bytes)):          # AF_UNIX path
        return True
    host = addr[0] if isinstance(addr, tuple) and addr else addr
    if isinstance(host, bytes):
        host = host.decode("ascii", "replace")
    if host in ("", "localhost", "::1", "0.0.0.0", "::"):   # '' / 0.0.0.0 are bind-style wildcards, not outbound
        return True
    try:
        import ipaddress
        return ipaddress.ip_address(host.split("%")[0]).is_loopback
    except ValueError:
        return False


def _guard(name, orig):
    def wrapper(self, address, *a, **k):
        if _local(address):
            _log("ALLOW %s %s" % (name, address if isinstance(address, str) else "%s:%s" % (address[0], address[1] if len(address) > 1 else "")))
            return orig(self, address, *a, **k)
        _log("REFUSED %s %s" % (name, address if isinstance(address, str) else "%s:%s" % (address[0], address[1] if len(address) > 1 else "")))
        raise OSError("network disabled by WBX netblock (non-loopback %s refused)" % name)
    return wrapper


_orig_gai = socket.getaddrinfo


def _gai(host, *a, **k):
    if host is None or host in ("localhost", "127.0.0.1", "::1", "") or _local((host, 0)):
        return _orig_gai(host, *a, **k)
    _log("REFUSED getaddrinfo %s" % host)
    raise socket.gaierror("network disabled by WBX netblock (lookup of %r refused)" % (host,))


socket.socket.connect = _guard("connect", socket.socket.connect)
socket.socket.connect_ex = _guard("connect_ex", socket.socket.connect_ex)
socket.socket.sendto = (lambda orig: (lambda self, data, *a: orig(self, data, *a) if (len(a) < 1 or _local(a[-1])) else (_log("REFUSED sendto") or (_ for _ in ()).throw(OSError("network disabled by WBX netblock")))))(socket.socket.sendto)
socket.getaddrinfo = _gai
_log("boot pid=%d exe=%s" % (os.getpid(), os.path.basename(sys.executable)))
