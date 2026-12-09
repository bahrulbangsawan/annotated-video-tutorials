#!/usr/bin/env python3
"""Prove every app the tutorials need is up, before any browser work.

TARGET=localhost: list EVERY dev app of the project (web, admin, docs, API,
auth server, workers with HTTP, storybook if a flow uses it, mail catcher for
OTP/magic links) with its URL. Each must answer, and its port must be
listening on this machine. Run again before every recording session: a dev
server that died mid-run ruins takes.

TARGET=production: give the production URL(s). They must answer over HTTPS;
nothing is started or changed.

  check_apps.py --target localhost --app web=http://localhost:3000 \
                --app api=http://localhost:4000/health --app mail=http://localhost:8025
  check_apps.py --target production --app web=https://app.example.com
  check_apps.py --target localhost --scan        # list listening dev ports to find apps you missed

Exit 0 only when every app answers (HTTP status < 500).
"""
import argparse
import re
import socket
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse

LOCAL = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}


def probe(url, timeout):
    t = time.time()
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "tutorial-preflight"})
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            return r.status, round((time.time() - t) * 1000), ""
    except urllib.error.HTTPError as e:
        return e.code, round((time.time() - t) * 1000), ""
    except Exception as e:  # noqa: BLE001
        return None, round((time.time() - t) * 1000), str(getattr(e, "reason", e))[:80]


def listening(port):
    for fam, host in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
        try:
            with socket.socket(fam, socket.SOCK_STREAM) as s:
                s.settimeout(0.5)
                if s.connect_ex((host, port)) == 0:
                    return True
        except OSError:
            pass
    return False


def scan():
    """Listening TCP ports with their process, to spot dev apps not yet listed."""
    try:
        out = subprocess.run(["lsof", "-nP", "-iTCP", "-sTCP:LISTEN"], capture_output=True, text=True).stdout
    except FileNotFoundError:  # Linux without lsof
        print(subprocess.run(["ss", "-ltnp"], capture_output=True, text=True).stdout)
        return
    seen = set()
    print(f"{'port':>6}  {'process':<18} pid")
    for line in out.splitlines()[1:]:
        parts = line.split()
        m = re.search(r":(\d+)$", parts[8] if len(parts) > 8 else "")
        if not m:
            continue
        port = int(m.group(1))
        if (port, parts[1]) in seen or port < 1024:
            continue
        seen.add((port, parts[1]))
        print(f"{port:>6}  {parts[0]:<18} {parts[1]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", choices=["localhost", "production"], required=True)
    ap.add_argument("--app", action="append", default=[], help="name=url, repeat for every app")
    ap.add_argument("--timeout", type=float, default=15)
    ap.add_argument("--scan", action="store_true")
    a = ap.parse_args()
    if a.scan:
        scan()
        if not a.app:
            return
    if not a.app:
        print("give every app with --app name=url")
        sys.exit(1)
    bad = 0
    print(f"{'app':<14} {'url':<44} {'port':<6} {'http':<5} {'ms':>6}  result")
    for item in a.app:
        name, _, url = item.partition("=")
        u = urlparse(url)
        host = u.hostname or ""
        port = u.port or (443 if u.scheme == "https" else 80)
        problems = []
        if a.target == "localhost" and host not in LOCAL and not host.endswith(".localhost") and not host.endswith(".test"):
            problems.append("not a local host (TARGET=localhost)")
        if a.target == "production" and u.scheme != "https":
            problems.append("production must be https")
        port_ok = listening(port) if a.target == "localhost" else None
        if port_ok is False:
            problems.append(f"nothing listening on {port}: start this app")
        code, ms, err = probe(url, a.timeout)
        if code is None:
            problems.append(f"no answer ({err})")
        elif code >= 500:
            problems.append(f"HTTP {code}")
        bad += bool(problems)
        pcol = "-" if port_ok is None else ("up" if port_ok else "DOWN")
        print(f"{name:<14} {url[:44]:<44} {pcol:<6} {code or '-':<5} {ms:>6}  {'PASS' if not problems else 'FAIL ' + '; '.join(problems)}")
    print(f"\n{len(a.app) - bad}/{len(a.app)} apps answer ({a.target})")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
