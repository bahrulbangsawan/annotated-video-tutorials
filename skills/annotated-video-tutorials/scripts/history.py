#!/usr/bin/env python3
"""Versioned screenshot and recording history, one folder per run, named by TIMESTAMPZ.

The current files always stay where guides and the README link them
(screenshots/, videos/, captions/, ...). History keeps what each run replaced,
when, and why (the git commits of the feature update), so nothing is
re-recorded from zero and every change can be shown before | after.

  OUTPUT_DIR/history/
    index.json                          every run, newest last
    HISTORY.md                          human-readable log, generated
    20261209T143012Z--9450e41/          <run id> = TIMESTAMPZ (ISO 8601 basic, UTC) -- short commit
      run.json                          startedAt/closedAt (ISO 8601 UTC, ...Z), commit range, commits,
                                        reason, impact summary, every replaced file with old/new sha256
      IMPACT.md, impact.json            from impact.py
      before/<same relative path>       the replaced files, exactly as they were
      compare/<path>.jpg                before | after images (scripts/side_by_side.mjs)
      COMPARE.md                        table: identical / changed / new / removed, SSIM per screenshot

Commands (run from the project root):
  history.py start   --out-dir tutorials [--root .] --reason "Sidebar redesign" [--since <commit>] [--baseline]
  history.py stash   --out-dir tutorials --run <id> <path relative to OUTPUT_DIR> ...
                     (call BEFORE writing a new version of any file; moves it into before/)
  history.py compare --out-dir tutorials --run <id> [--threshold 0.995]
  history.py check   --out-dir tutorials --current <png> --candidate <png> [--threshold 0.995]
                     (exit 0 = visually identical: keep the old file and do not re-record)
  history.py close   --out-dir tutorials --run <id> [--prune-media]
                     (--prune-media when KEEP_OLD_VERSIONS=no: replaced videos and audio are deleted
                     from before/, their sha256 stays in run.json; screenshots are always kept)
  history.py list    --out-dir tutorials

`start --baseline` marks the first run (nothing replaced). `close` writes
manifest.json `lastRun` {commit, at, run}: impact.py uses it as the next --since.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

SKILL = Path(__file__).resolve().parent
IMG = {".png", ".jpg", ".jpeg", ".webp"}
MEDIA = {".mp4", ".mov", ".webm", ".wav", ".mp3", ".m4a"}


def ts_basic(dt):
    return dt.strftime("%Y%m%dT%H%M%SZ")


def ts_ext(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(root, *args):
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def hist(out):
    return Path(out) / "history"


def load_index(out):
    p = hist(out) / "index.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"schemaVersion": 1, "runs": []}


def save_json(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def run_dir(out, run):
    d = hist(out) / run
    if not (d / "run.json").exists():
        raise SystemExit(f"no run {run} in {hist(out)} (history.py list shows the runs)")
    return d


def cmd_start(a):
    root = Path(a.root).resolve()
    out = Path(a.out_dir)
    t = now()
    head = git(root, "rev-parse", "HEAD") or "no-git"
    short = head[:7] if head != "no-git" else "nogit"
    rid = f"{ts_basic(t)}--{short}"
    d = hist(out) / rid
    if d.exists():
        raise SystemExit(f"{d} exists already")
    m = {}
    mp = out / "manifest.json"
    if mp.exists():
        m = json.loads(mp.read_text(encoding="utf-8"))
    since = a.since or (m.get("lastRun") or {}).get("commit")
    commits = []
    if since and head != "no-git" and not a.baseline:
        for line in git(root, "log", "--reverse", "--format=%H%x09%aI%x09%s", f"{since}..HEAD").splitlines():
            h, when, subj = line.split("\t", 2)
            files = [x for x in git(root, "show", "--name-only", "--format=", h).splitlines() if x]
            out_rel = out.resolve().relative_to(root).as_posix() if out.resolve().is_relative_to(root) else None
            if out_rel and files and all(x.startswith(out_rel + "/") for x in files):
                continue  # only saved tutorials, not a feature
            commits.append({"sha": h, "date": when, "subject": subj, "files": len(files)})
    dirty = bool(git(root, "status", "--porcelain")) if head != "no-git" else False
    run = {"id": rid, "kind": "baseline" if a.baseline else "update", "startedAt": ts_ext(t), "closedAt": None,
           "reason": a.reason, "commitRange": {"since": since, "head": head, "uncommittedChanges": dirty},
           "commits": commits, "replaced": [], "added": [], "removed": [], "impact": None}
    (d / "before").mkdir(parents=True)
    save_json(d / "run.json", run)
    print(rid)


def cmd_stash(a):
    out = Path(a.out_dir).resolve()
    d = run_dir(out, a.run)
    run = json.loads((d / "run.json").read_text(encoding="utf-8"))
    for rel in a.paths:
        rel = Path(rel).as_posix().removeprefix("./")
        if rel.startswith("../") or Path(rel).is_absolute():
            raise SystemExit(f"{rel}: give a path relative to OUTPUT_DIR")
        src = out / rel
        if not src.is_file():
            run["added"].append({"path": rel})
            print(f"new file (nothing to stash): {rel}")
            continue
        dst = d / "before" / rel
        if dst.exists():
            print(f"already stashed: {rel}")
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        old = sha256(src)
        shutil.move(str(src), str(dst))
        run["replaced"].append({"path": rel, "oldSha256": old, "newSha256": None})
        print(f"stashed {rel}")
    save_json(d / "run.json", run)


def size(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    try:
        w, h = r.stdout.strip().split(",")[:2]
        return int(w), int(h)
    except ValueError:
        return None


def ssim(a, b):
    """SSIM of two same-size images via ffmpeg (no Python deps). None if sizes differ."""
    sa, sb = size(a), size(b)
    if not sa or sa != sb:
        return None
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(a), "-i", str(b), "-lavfi", "ssim", "-f",
                        "null", "-"], capture_output=True, text=True)
    m = re.search(r"All:([0-9.]+)", r.stderr)
    return float(m.group(1)) if m else None


def judge(before, after, threshold):
    if sha256(before) == sha256(after):
        return "identical", 1.0
    s = ssim(before, after)
    if s is None:
        return "changed (size)", None
    return ("identical (pixels)" if s >= threshold else "changed"), s


def cmd_check(a):
    st, s = judge(Path(a.current), Path(a.candidate), a.threshold)
    print(f"{st}  ssim={'n/a' if s is None else f'{s:.5f}'}  threshold={a.threshold}")
    return 0 if st.startswith("identical") else 1


def cmd_compare(a):
    out = Path(a.out_dir).resolve()
    d = run_dir(out, a.run)
    run = json.loads((d / "run.json").read_text(encoding="utf-8"))
    rows = []
    for item in run["replaced"]:
        rel = item["path"]
        before, after = d / "before" / rel, out / rel
        if not after.exists():
            rows.append((rel, "removed", None, ""))
            continue
        item["newSha256"] = sha256(after)
        if Path(rel).suffix.lower() not in IMG:
            rows.append((rel, "identical" if item["newSha256"] == item["oldSha256"] else "changed", None, ""))
            continue
        st, s = judge(before, after, a.threshold)
        cmp_rel = ""
        if not st.startswith("identical"):
            cmp = d / "compare" / (rel.replace("/", "__") + ".jpg")
            cmp.parent.mkdir(parents=True, exist_ok=True)
            sz = size(after) or (1920, 1080)
            asp = f"{sz[0]}:{min(sz[1], int(sz[0] * 2.2))}" if sz[1] > sz[0] * 2.2 else f"{sz[0]}:{sz[1]}"
            r = subprocess.run(["node", str(SKILL / "side_by_side.mjs"), "--out", str(cmp), "--aspect", asp,
                                "--height", "720", str(before), str(after)], capture_output=True, text=True)
            cmp_rel = cmp.relative_to(d).as_posix() if r.returncode == 0 else f"(compare failed: {r.stderr.strip()[:80]})"
        rows.append((rel, st, s, cmp_rel))
    for item in run["added"]:
        rows.append((item["path"], "new", None, ""))
    save_json(d / "run.json", run)
    L = [f"# Before | after, run {run['id']}", "", f"Reason: {run['reason']}", "",
         "| File | Result | SSIM | Before / after |", "|---|---|---|---|"]
    for rel, st, s, c in rows:
        link = f"[compare]({c})" if c and not c.startswith("(") else (c or "")
        L.append(f"| `{rel}` | {st} | {'' if s is None else f'{s:.4f}'} | {link} |")
    (d / "COMPARE.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


def cmd_close(a):
    out = Path(a.out_dir).resolve()
    d = run_dir(out, a.run)
    run = json.loads((d / "run.json").read_text(encoding="utf-8"))
    for item in run["replaced"]:
        p = out / item["path"]
        item["newSha256"] = sha256(p) if p.exists() else None
        if not p.exists():
            run["removed"].append({"path": item["path"]})
    for item in run["added"]:
        p = out / item["path"]
        item["sha256"] = sha256(p) if p.exists() else None
    ij = d / "impact.json"
    if ij.exists():
        imp = json.loads(ij.read_text(encoding="utf-8"))
        states = {}
        for f in imp.get("flows", []):
            states.setdefault(f["state"], []).append(f["flow"])
        run["impact"] = {"since": imp.get("since"), "head": imp.get("head"), "flows": states,
                         "global": sorted({g["file"] for g in imp.get("global", [])})}
    if a.prune_media:
        for item in run["replaced"]:
            b = d / "before" / item["path"]
            if b.suffix.lower() in MEDIA and b.exists():
                b.unlink()
                item["prunedBefore"] = True
    run["closedAt"] = ts_ext(now())
    save_json(d / "run.json", run)
    idx = load_index(out)
    idx["runs"] = [r for r in idx["runs"] if r["id"] != run["id"]] + [{
        "id": run["id"], "kind": run["kind"], "startedAt": run["startedAt"], "closedAt": run["closedAt"],
        "head": run["commitRange"]["head"], "reason": run["reason"], "commits": len(run["commits"]),
        "replaced": len(run["replaced"]), "added": len(run["added"]), "removed": len(run["removed"])}]
    save_json(hist(out) / "index.json", idx)
    mp = out / "manifest.json"
    if mp.exists():
        m = json.loads(mp.read_text(encoding="utf-8"))
        m["lastRun"] = {"commit": run["commitRange"]["head"], "at": run["closedAt"], "run": run["id"]}
        save_json(mp, m)
    write_history_md(out, idx)
    print(f"closed {run['id']}: {len(run['replaced'])} replaced, {len(run['added'])} added, "
          f"{len(run['removed'])} removed; manifest lastRun = {run['commitRange']['head'][:7]}")


def write_history_md(out, idx):
    L = ["# Tutorial history", "", "One entry per run, newest first. Times are UTC (ISO 8601, `Z`). "
         "Each run folder keeps the files it replaced in `before/` and before | after images in `compare/`.", ""]
    for r in reversed(idx["runs"]):
        run = json.loads((hist(out) / r["id"] / "run.json").read_text(encoding="utf-8"))
        L.append(f"## {run['startedAt']} · {run['kind']} · `{run['commitRange']['head'][:7]}`")
        L.append("")
        L.append(f"- Reason: {run['reason']}")
        if run["commits"]:
            L.append(f"- Feature commits ({len(run['commits'])}):")
            L += [f"  - `{c['sha'][:7]}` {c['date'][:10]} {c['subject']}" for c in run["commits"]]
        if run["commitRange"].get("uncommittedChanges"):
            L.append("- Included uncommitted changes")
        imp = run.get("impact") or {}
        for st, flows in sorted((imp.get("flows") or {}).items()):
            L.append(f"- {st}: {', '.join(flows)}")
        if imp.get("global"):
            L.append(f"- Global components changed: {', '.join(f'`{g}`' for g in imp['global'])}")
        L.append(f"- Files: {len(run['replaced'])} replaced, {len(run['added'])} new, {len(run['removed'])} removed")
        if (hist(out) / r["id"] / "COMPARE.md").exists():
            L.append(f"- [Before | after]({r['id']}/COMPARE.md)")
        L.append("")
    (hist(out) / "HISTORY.md").write_text("\n".join(L), encoding="utf-8")


def cmd_list(a):
    idx = load_index(a.out_dir)
    if not idx["runs"]:
        print("no runs yet")
        return
    for r in idx["runs"]:
        print(f"{r['id']:<28} {r['kind']:<8} {r['startedAt']}  commits {r['commits']:>3}  replaced {r['replaced']:>4}"
              f"  new {r['added']:>3}  {r['reason']}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start")
    s.add_argument("--out-dir", required=True)
    s.add_argument("--root", default=".")
    s.add_argument("--reason", required=True)
    s.add_argument("--since")
    s.add_argument("--baseline", action="store_true")
    s = sub.add_parser("stash")
    s.add_argument("--out-dir", required=True)
    s.add_argument("--run", required=True)
    s.add_argument("paths", nargs="+")
    s = sub.add_parser("compare")
    s.add_argument("--out-dir", required=True)
    s.add_argument("--run", required=True)
    s.add_argument("--threshold", type=float, default=0.995)
    s = sub.add_parser("check")
    s.add_argument("--out-dir")
    s.add_argument("--current", required=True)
    s.add_argument("--candidate", required=True)
    s.add_argument("--threshold", type=float, default=0.995)
    s = sub.add_parser("close")
    s.add_argument("--out-dir", required=True)
    s.add_argument("--run", required=True)
    s.add_argument("--prune-media", action="store_true")
    s = sub.add_parser("list")
    s.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    return {"start": cmd_start, "stash": cmd_stash, "compare": cmd_compare, "check": cmd_check, "close": cmd_close,
            "list": cmd_list}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
