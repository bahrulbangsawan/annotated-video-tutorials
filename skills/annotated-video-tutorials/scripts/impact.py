#!/usr/bin/env python3
"""Which tutorials does a feature update affect? Git history → flows, routes, assets.

An update run must not re-record everything from zero. This reads the git
history since the last accepted run, follows imports from every changed file
to the screens that use it, and says exactly which flows (videos, step
screenshots) and which routes (route screenshots) must be refreshed:

  changed-direct   a file in the flow's own sources changed (or a component it imports)
  changed-global   a global component changed (layout, navbar, sidebar, header,
                   footer, theme, tokens, global CSS, fonts); every flow and
                   route that shows it is refreshed, even if its own code did not move
  changed-shared   a shared component used by many flows changed
  verify           only a visual check can tell (e.g. a stylesheet not reachable
                   through imports): recapture the screenshot and compare it;
                   re-record only if it really differs (history.py compare)
  unchanged        keep every file byte-identical
  missing-sources  the flow's files are gone: retire candidate

  impact.py --out-dir tutorials [--root .] [--since <commit>] [--no-uncommitted]
            [--md OUTPUT_DIR/history/<TS>--<sha>/IMPACT.md] [--json .../impact.json]

--since defaults to manifest.json `lastRun.commit`, else the oldest flow
fingerprint commit. Uncommitted and untracked changes are included unless
--no-uncommitted (they are what the human is about to ship).

manifest.json may declare (written in Stage 1 discovery, updated on every run):
  "global": {"sources": ["src/components/layout/**", "src/components/Navbar.tsx", ...]}
  "routes": [{"app": "app", "path": "/settings/users", "sources": [...],
              "usesGlobal": true, "screenshots": ["screenshots/routes/app/_settings_users--filled--desktop.png"]}]
  flows[].sources, flows[].routes, flows[].usesGlobal (default true)
Built-in global patterns (root layouts, global CSS, theme and tokens, tailwind
config, fonts) are always added; the report says which list matched.
"""
import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path

CODE_EXT = [".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte", ".astro"]
STYLE_EXT = [".css", ".scss", ".sass", ".less", ".pcss"]
SCAN_EXT = set(CODE_EXT + STYLE_EXT)
SKIP_DIRS = {"node_modules", ".git", ".next", ".nuxt", ".svelte-kit", ".output", "dist", "build", "out", "coverage",
             ".turbo", ".vercel", ".cache", "vendor", ".100x", "verify"}
DEFAULT_GLOBAL = [
    "**/app/layout.*", "**/app/[[]locale[]]/layout.*", "**/pages/_app.*", "**/pages/_document.*",
    "**/src/routes/+layout.*", "**/app/root.*", "**/layouts/default.*", "**/App.vue", "**/App.tsx", "**/App.jsx",
    "**/globals.css", "**/global.css", "**/app.css", "**/index.css", "**/styles/globals.*", "**/styles/global.*",
    "**/tailwind.config.*", "**/theme.*", "**/tokens.*", "**/design-tokens.*", "**/*navbar*", "**/*nav-bar*",
    "**/*sidebar*", "**/*side-bar*", "**/*header*", "**/*footer*", "**/*topbar*", "**/*app-shell*", "**/*appshell*",
    "**/fonts/**", "**/next.config.*", "**/locales/**", "**/i18n/**", "**/messages/*.json",
]
# Root layouts render on every screen: anything that reaches one through imports is global.
LAYOUT_ROOTS = ["**/app/layout.*", "**/app/[[]locale[]]/layout.*", "**/pages/_app.*", "**/pages/_document.*",
                "**/src/routes/+layout.*", "**/app/root.*", "**/layouts/default.*", "**/App.vue", "**/App.tsx",
                "**/App.jsx"]
IMPORT_RE = re.compile(
    r"""(?:import\s+(?:[^'"]*?\sfrom\s+)?|export\s+[^'"]*?\sfrom\s+|import\(\s*|require\(\s*|@import\s+(?:url\()?)['"]([^'"]+)['"]""")


def git(root, *args, check=True):
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed: {r.stderr.strip()}")
    return r.stdout


def now_z():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_jsonc(p):
    try:
        t = Path(p).read_text(encoding="utf-8")
        t = re.sub(r"//[^\n]*", "", t)
        t = re.sub(r"/\*.*?\*/", "", t, flags=re.S)
        t = re.sub(r",(\s*[}\]])", r"\1", t)
        return json.loads(t)
    except Exception:  # noqa: BLE001
        return {}


def aliases(root):
    """Path aliases from tsconfig/jsconfig, plus the usual @/ and ~/ fallbacks."""
    out = []
    for name in ("tsconfig.json", "jsconfig.json", "tsconfig.base.json"):
        for cfg in [root / name, *root.glob(f"*/{name}"), *root.glob(f"apps/*/{name}"), *root.glob(f"packages/*/{name}")]:
            if not cfg.exists():
                continue
            co = load_jsonc(cfg).get("compilerOptions", {})
            base = cfg.parent / co.get("baseUrl", ".")
            for k, vals in (co.get("paths") or {}).items():
                for v in vals:
                    out.append((k.rstrip("*"), (base / v.rstrip("*")).resolve()))
    src = root / "src"
    for pre in ("@/", "~/", "$lib/"):
        tgt = (src / "lib") if pre == "$lib/" else (src if src.exists() else root)
        out.append((pre, tgt.resolve()))
    return sorted(set(out), key=lambda x: -len(x[0]))


def walk(root, skip_rel):
    for dp, dns, fns in os.walk(root):
        rel_dp = Path(dp).relative_to(root)
        dns[:] = [d for d in dns if d not in SKIP_DIRS and not str(rel_dp / d).startswith(skip_rel)]
        for f in fns:
            if Path(f).suffix in SCAN_EXT:
                yield Path(dp) / f


def resolve(spec, frm, root, al):
    cands = []
    if spec.startswith("."):
        cands.append((frm.parent / spec).resolve())
    else:
        for pre, tgt in al:
            if spec.startswith(pre):
                cands.append((tgt / spec[len(pre):]).resolve())
                break
    for c in cands:
        if c.is_file():
            return c
        for ext in CODE_EXT + STYLE_EXT:
            if c.with_name(c.name + ext).is_file():
                return c.with_name(c.name + ext)
        for ext in CODE_EXT:
            if (c / f"index{ext}").is_file():
                return c / f"index{ext}"
    return None


def import_graph(root, skip_rel):
    al = aliases(root)
    rev = defaultdict(set)  # file -> files that import it
    files = list(walk(root, skip_rel))
    for f in files:
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for spec in IMPORT_RE.findall(text):
            t = resolve(spec, f, root, al)
            if t:
                rev[t.relative_to(root).as_posix() if t.is_relative_to(root) else str(t)].add(f.relative_to(root).as_posix())
    return rev, len(files)


def closure(start, rev, depth=8):
    """Every file that (transitively) imports one of `start`, with the path that leads there."""
    seen = {s: [s] for s in start}
    q = deque((s, 0) for s in start)
    while q:
        cur, d = q.popleft()
        if d >= depth:
            continue
        for dep in rev.get(cur, ()):
            if dep not in seen:
                seen[dep] = seen[cur] + [dep]
                q.append((dep, d + 1))
    return seen


def expand(globs, root):
    out = set()
    for g in globs or []:
        for p in root.glob(g):
            if p.is_file():
                out.add(p.relative_to(root).as_posix())
        if (root / g).is_file():
            out.add(g)
    return out


def match_any(path, patterns):
    return [p for p in patterns if fnmatch.fnmatch(path, p) or fnmatch.fnmatch("/" + path, p)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--root", default=".")
    ap.add_argument("--since")
    ap.add_argument("--no-uncommitted", action="store_true")
    ap.add_argument("--shared-threshold", type=float, default=0.5,
                    help="a changed component reaching at least this share of flows counts as shared (default 0.5)")
    ap.add_argument("--md")
    ap.add_argument("--json")
    a = ap.parse_args()
    root = Path(a.root).resolve()
    out = Path(a.out_dir).resolve()
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    flows = [f for f in m.get("flows", []) if f.get("status") != "retired"]
    head = git(root, "rev-parse", "HEAD").strip()
    since = a.since or (m.get("lastRun") or {}).get("commit")
    if not since:
        fps = [((f.get("fingerprint") or {}).get("commit")) for f in flows]
        fps = [c for c in fps if c and c != "no-git"]
        since = fps[0] if fps else None
    if not since:
        raise SystemExit("no --since and no lastRun/fingerprint commit in the manifest: give --since <commit>")
    since = git(root, "rev-parse", since).strip()

    # 1. What changed, and in which commits (the "features" of this update).
    commits = []
    for line in git(root, "log", "--reverse", "--format=%H%x09%h%x09%aI%x09%s", f"{since}..HEAD").splitlines():
        h, short, when, subj = line.split("\t", 3)
        files = [x for x in git(root, "show", "--name-only", "--format=", h).splitlines() if x]
        out_rel0 = out.relative_to(root).as_posix() if out.is_relative_to(root) else None
        if out_rel0 and files and all(x.startswith(out_rel0 + "/") for x in files):
            continue  # a commit that only saved tutorials is not a feature
        commits.append({"sha": h, "short": short, "date": when, "subject": subj, "files": files})
    changed = {}
    for c in commits:
        for fpath in c["files"]:
            changed.setdefault(fpath, []).append(c["short"])
    if not a.no_uncommitted:
        for line in git(root, "status", "--porcelain", "--untracked-files=all").splitlines():
            p = line[3:].split(" -> ")[-1].strip().strip('"')
            changed.setdefault(p, []).append("uncommitted")
    out_rel = out.relative_to(root).as_posix() if out.is_relative_to(root) else None
    changed = {p: v for p, v in changed.items()
               if not (out_rel and p.startswith(out_rel + "/")) and not p.startswith((".100x/", "verify/"))}

    # 2. Follow imports from each changed file to everything that uses it.
    rev, scanned = import_graph(root, out_rel or "\0")
    reach = closure(list(changed), rev)

    # 3. Global components: declared + built-in patterns.
    declared = (m.get("global") or {}).get("sources", [])
    global_files = expand(declared, root)
    global_hits = []
    for f, path in reach.items():
        if f in global_files:
            why = "declared global"
        elif f in changed and Path(f).suffix in SCAN_EXT and match_any(f, DEFAULT_GLOBAL):
            why = f"built-in pattern {match_any(f, DEFAULT_GLOBAL)[0]}"
        elif f not in changed and match_any(f, LAYOUT_ROOTS):
            why = f"used by the root layout {f}"
        else:
            continue
        global_hits.append({"file": path[0], "via": path, "why": why})
    # A changed non-code global (fonts, locales, config) matches by pattern only.
    for f in changed:
        if Path(f).suffix not in SCAN_EXT and match_any(f, DEFAULT_GLOBAL):
            global_hits.append({"file": f, "via": [f], "why": f"built-in pattern {match_any(f, DEFAULT_GLOBAL)[0]}"})

    seen_g = set()
    global_hits = [g for g in global_hits if not (g["file"] in seen_g or seen_g.add(g["file"]))]

    # Styles nobody imports (linked from HTML, injected by a framework) can only be judged visually.
    unresolved_styles = [f for f in changed if Path(f).suffix in STYLE_EXT and len(reach.get(f, [])) <= 1
                         and not rev.get(f) and not match_any(f, DEFAULT_GLOBAL)]

    # 4. Per flow.
    flow_files = {}
    for f in flows:
        fid = f"{int(f['number']):02d}-{f['slug']}"
        flow_files[fid] = expand(f.get("sources", []), root)
    users = defaultdict(set)  # changed file -> flows reached
    for fid, files in flow_files.items():
        for chg in changed:
            if any(x in files for x, p in reach.items() if p[0] == chg):
                users[chg].add(fid)
    n_flows = max(1, len(flow_files))
    shared = {c: sorted(fs) for c, fs in users.items() if len(fs) / n_flows >= a.shared_threshold and len(fs) > 1}

    rows = []
    for f in flows:
        fid = f"{int(f['number']):02d}-{f['slug']}"
        files = flow_files[fid]
        direct = sorted({p[0] for x, p in reach.items() if x in files})
        state, why = "unchanged", []
        if not files and f.get("sources"):
            state, why = "missing-sources", ["none of its source globs match a file any more"]
        elif global_hits and f.get("usesGlobal", True):
            state = "changed-global"
            why = [f"{g['file']} ({g['why']})" for g in global_hits[:5]]
        elif any(c in shared for c in direct):
            state = "changed-shared"
            why = [f"{c} is used by {len(shared[c])}/{n_flows} flows" for c in direct if c in shared]
        elif direct:
            state = "changed-direct"
            why = list(direct)
        elif unresolved_styles:
            state, why = "verify", [f"{s} changed and is not reachable through imports" for s in unresolved_styles]
        drivers = direct + ([g["file"] for g in global_hits] if state == "changed-global" else [])
        commits_for = sorted({c for d in drivers for c in changed.get(d, [])})
        rows.append({"flow": fid, "title": f.get("title", ""), "version": f.get("version", "1.0.0"), "state": state,
                     "why": why, "commits": commits_for,
                     "refresh": {
                         "video": state.startswith("changed"),
                         "stepScreenshots": state.startswith("changed"),
                         "captionsGuide": state.startswith("changed"),
                         "visualCheckFirst": state == "verify"},
                     "suggestedBump": "minor (major if steps or routes changed)" if state.startswith("changed") else None})

    # 5. Routes (route screenshots).
    route_rows = []
    for r in m.get("routes", []):
        files = expand(r.get("sources", []), root)
        direct = sorted({p[0] for x, p in reach.items() if x in files})
        if global_hits and r.get("usesGlobal", True):
            st = "changed-global"
        elif direct:
            st = "changed-direct"
        elif unresolved_styles:
            st = "verify"
        else:
            st = "unchanged"
        route_rows.append({"app": r.get("app", "app"), "path": r["path"], "state": st, "files": direct,
                           "screenshots": r.get("screenshots", [])})

    report = {
        "generatedAt": now_z(), "root": str(root), "since": since, "head": head,
        "commits": commits, "changedFiles": [{"file": k, "commits": v} for k, v in sorted(changed.items())],
        "scannedFiles": scanned, "global": global_hits, "shared": shared, "unresolvedStyles": unresolved_styles,
        "flows": rows, "routes": route_rows,
    }
    summary = defaultdict(int)
    for r in rows:
        summary[r["state"]] += 1

    # Markdown report for the plan and the human.
    L = [f"# Impact of the update {since[:7]}..{head[:7]}", "",
         f"Generated {report['generatedAt']} · {len(commits)} commits · {len(changed)} changed files · {scanned} source files scanned", "",
         "## Commits (features in this update)", ""]
    L += [f"- `{c['short']}` {c['date'][:10]} {c['subject']} ({len(c['files'])} files)" for c in commits] or ["- none (only uncommitted changes)"]
    if any("uncommitted" in v for v in changed.values()):
        L.append("- uncommitted working-tree changes")
    L += ["", "## Global components changed", ""]
    L += [f"- `{g['file']}`: {g['why']}" + (f", reached through {' → '.join(g['via'][1:])}" if len(g["via"]) > 1 else "")
          for g in global_hits] or ["- none"]
    L += ["", "## Shared components changed", ""]
    L += [f"- `{c}` used by {', '.join(fs)}" for c, fs in shared.items()] or ["- none"]
    if unresolved_styles:
        L += ["", "## Needs a visual check", ""] + [f"- `{s}` is not reachable through imports: recapture and compare" for s in unresolved_styles]
    L += ["", "## Flows", "", "| Flow | Version | State | Why | Commits | Refresh |", "|---|---|---|---|---|---|"]
    for r in rows:
        refresh = "video, step screenshots, captions, guide" if r["refresh"]["video"] else ("screenshots first, then decide" if r["state"] == "verify" else "nothing")
        L.append(f"| {r['flow']} | {r['version']} | {r['state']} | {'; '.join(r['why'][:3]) or '—'} | {', '.join(r['commits']) or '—'} | {refresh} |")
    if route_rows:
        L += ["", "## Route screenshots", "", "| App | Route | State | Changed files |", "|---|---|---|---|"]
        L += [f"| {r['app']} | {r['path']} | {r['state']} | {', '.join(r['files'][:3]) or '—'} |" for r in route_rows]
    L += ["", "## Summary", "", ", ".join(f"{k} {v}" for k, v in sorted(summary.items())) or "no flows"]
    md = "\n".join(L) + "\n"
    if a.md:
        Path(a.md).parent.mkdir(parents=True, exist_ok=True)
        Path(a.md).write_text(md, encoding="utf-8")
    if a.json:
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json).write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(md)


if __name__ == "__main__":
    sys.exit(main())
