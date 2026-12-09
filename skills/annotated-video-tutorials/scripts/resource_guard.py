#!/usr/bin/env python3
"""Keep the user's machine safe while subagents work in parallel.

Every stage of the run may fan out to subagents (route scans, screenshots,
fixes, wording reviews, TTS, takes). Browsers and recorders are heavy, so
nothing heavy starts unless this guard says there is room, and a watcher
pauses new work when the machine gets tight. It never kills anything.

  resource_guard.py status                    # one-shot table + JSON line
  resource_guard.py slots --kind browser      # how many more of that kind may start now (prints a number)
  resource_guard.py wait --kind recorder      # block until one may start (exit 0), or time out (exit 3)
  resource_guard.py watch --interval 5 --state-dir tutorials/.work/resources &
                                              # background monitor: log + PAUSE flag when over the red line

Kinds and what one of them is assumed to cost:
  light     a subagent with no browser (scan code, write docs, review text, call TTS)   0.5 GB, 0.3 core
  browser   a subagent driving one agent-browser session (rehearsal, screenshots)      1.2 GB, 1.0 core
  recorder  one recorded take (Chrome screencast + ffmpeg x264 at 1080p30)             2.0 GB, 2.0 cores

Safe area (never planned into): RAM kept free = max(2 GB, 20 % of total);
CPU kept free = 30 % of cores (load average per core <= 0.70; <= 0.60 while
a recorder runs, because a busy CPU drops frames). Red line for `watch`:
RAM free < max(1 GB, 12 %) or load per core > 0.90 -> PAUSE flag.
Hard caps regardless of headroom: light 6, browser 3, recorder 1.

macOS (vm_stat, sysctl) and Linux (/proc) supported, standard library only.
"""
import argparse
import json
import os
import platform
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

GB = 1024 ** 3
COST = {"light": (0.5 * GB, 0.3), "browser": (1.2 * GB, 1.0), "recorder": (2.0 * GB, 2.0)}
CAP = {"light": 6, "browser": 3, "recorder": 1}
HEAVY = re.compile(r"(chrome|chromium|ffmpeg|node|agent-browser|python)", re.I)


def mem():
    """(total, available) bytes."""
    if platform.system() == "Darwin":
        total = int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout)
        out = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
        page = int(re.search(r"page size of (\d+)", out).group(1))
        val = lambda k: int(re.search(rf"{k}:\s+(\d+)", out).group(1)) if re.search(rf"{k}:\s+(\d+)", out) else 0  # noqa: E731
        avail = (val("Pages free") + val("Pages inactive") + val("Pages speculative") + val("Pages purgeable")) * page
        # macOS's own view (it counts compressible and file-backed memory the
        # vm_stat sum misses) is the better measure of what can still be used.
        try:
            mp = subprocess.run(["memory_pressure"], capture_output=True, text=True, timeout=10).stdout
            pct = re.search(r"free percentage:\s*(\d+)%", mp)
            if pct:
                avail = max(avail, int(pct.group(1)) / 100 * total)
        except Exception:  # noqa: BLE001
            pass
        return total, min(avail, total)
    info = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        k, v = line.split(":", 1)
        info[k] = int(v.split()[0]) * 1024
    return info["MemTotal"], info.get("MemAvailable", info.get("MemFree", 0))


def heavy_procs():
    try:
        out = subprocess.run(["ps", "-axo", "rss=,pcpu=,comm="], capture_output=True, text=True).stdout
    except Exception:  # noqa: BLE001
        return {}
    agg = {}
    for line in out.splitlines():
        parts = line.strip().split(None, 2)
        if len(parts) < 3:
            continue
        rss, cpu, comm = parts
        m = HEAVY.search(os.path.basename(comm))
        if not m:
            continue
        name = m.group(1).lower().replace("chromium", "chrome")
        a = agg.setdefault(name, {"count": 0, "rss_gb": 0.0, "cpu_pct": 0.0})
        a["count"] += 1
        a["rss_gb"] += int(rss) * 1024 / GB
        a["cpu_pct"] += float(cpu)
    for a in agg.values():
        a["rss_gb"] = round(a["rss_gb"], 2)
        a["cpu_pct"] = round(a["cpu_pct"], 1)
    return agg


def snapshot():
    cores = os.cpu_count() or 1
    load1, load5, _ = os.getloadavg()
    total, avail = mem()
    procs = heavy_procs()
    recording = procs.get("ffmpeg", {}).get("count", 0) > 0
    reserve = max(2 * GB, 0.20 * total)
    max_load = 0.60 if recording else 0.70
    slots = {}
    for kind, (m_cost, c_cost) in COST.items():
        by_mem = (avail - reserve) / m_cost
        by_cpu = (cores * max_load - load1) / c_cost
        n = int(max(0, min(by_mem, by_cpu, CAP[kind])))
        if kind == "recorder" and recording:
            n = 0  # one take at a time
        slots[kind] = n
    red = avail < max(1 * GB, 0.12 * total) or load1 / cores > 0.90
    return {
        "time": datetime.now().isoformat(timespec="seconds"),
        "cores": cores,
        "load1": round(load1, 2),
        "load5": round(load5, 2),
        "load_per_core": round(load1 / cores, 2),
        "mem_total_gb": round(total / GB, 1),
        "mem_avail_gb": round(avail / GB, 1),
        "mem_avail_pct": round(100 * avail / total, 1),
        "recording_active": recording,
        "slots": slots,
        "state": "RED" if red else ("TIGHT" if slots["browser"] == 0 else "OK"),
        "processes": procs,
    }


def paused(state_dir):
    return state_dir and (Path(state_dir) / "PAUSE").exists()


def cmd_status(a):
    s = snapshot()
    print(f"state {s['state']} · CPU load {s['load1']} on {s['cores']} cores ({s['load_per_core']}/core) · "
          f"RAM free {s['mem_avail_gb']}/{s['mem_total_gb']} GB ({s['mem_avail_pct']}%) · recording {'yes' if s['recording_active'] else 'no'}")
    print("may start now: " + ", ".join(f"{k} {v}" for k, v in s["slots"].items()))
    for name, p in sorted(s["processes"].items()):
        print(f"  {name:<14} x{p['count']:<3} {p['rss_gb']:>6.2f} GB  {p['cpu_pct']:>6.1f}% cpu")
    if paused(a.state_dir):
        print("PAUSE flag is set by the watcher: start nothing new")
    print(json.dumps(s))


def cmd_slots(a):
    s = snapshot()
    print(0 if paused(a.state_dir) else s["slots"][a.kind])


def cmd_wait(a):
    start = time.time()
    while True:
        s = snapshot()
        if not paused(a.state_dir) and s["slots"][a.kind] >= 1:
            print(f"go: {a.kind} may start (state {s['state']}, RAM free {s['mem_avail_gb']} GB, load/core {s['load_per_core']})")
            return 0
        if time.time() - start > a.timeout:
            print(f"timeout: no room for a {a.kind} after {a.timeout}s (state {s['state']}). Finish or close other work first.")
            sys.exit(3)
        time.sleep(a.interval)


def cmd_watch(a):
    d = Path(a.state_dir)
    d.mkdir(parents=True, exist_ok=True)
    log = d / "monitor.log"
    flag = d / "PAUSE"
    print(f"watching every {a.interval}s → {log} (PAUSE flag at {flag}); Ctrl-C or kill to stop")
    calm = 0
    while True:
        s = snapshot()
        (d / "status.json").write_text(json.dumps(s, indent=1))
        line = (f"{s['time']} {s['state']:<5} load/core {s['load_per_core']:<5} RAM free {s['mem_avail_gb']} GB "
                f"({s['mem_avail_pct']}%) chrome x{s['processes'].get('chrome', {}).get('count', 0)} "
                f"ffmpeg x{s['processes'].get('ffmpeg', {}).get('count', 0)} slots {s['slots']}")
        with log.open("a") as f:
            f.write(line + "\n")
        if s["state"] == "RED":
            calm = 0
            if not flag.exists():
                flag.write_text(line + "\n")
                print("RED: PAUSE set. " + line, flush=True)
        else:
            calm += 1
            # Lift the pause only after 3 calm readings in a row (no flapping).
            if flag.exists() and calm >= 3:
                flag.unlink()
                print("calm again: PAUSE lifted. " + line, flush=True)
        if a.once:
            return
        time.sleep(a.interval)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state-dir", default="tutorials/.work/resources")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    p = sub.add_parser("slots")
    p.add_argument("--kind", choices=list(COST), required=True)
    p = sub.add_parser("wait")
    p.add_argument("--kind", choices=list(COST), required=True)
    p.add_argument("--timeout", type=int, default=900)
    p.add_argument("--interval", type=int, default=5)
    p = sub.add_parser("watch")
    p.add_argument("--interval", type=int, default=5)
    p.add_argument("--once", action="store_true")
    a = ap.parse_args()
    {"status": cmd_status, "slots": cmd_slots, "wait": cmd_wait, "watch": cmd_watch}[a.cmd](a)


if __name__ == "__main__":
    main()
