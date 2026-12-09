#!/usr/bin/env python3
"""Maintain OUTPUT_DIR/manifest.json: fingerprints, accepted takes, versions.

Paths stored in the manifest are relative to OUTPUT_DIR. Run from the project root.

  # fingerprint of the sources that implement a flow (commit + content hash)
  manifest_tool.py fingerprint --sources 'src/routes/users/**' 'src/lib/users.ts'

  # store the current fingerprint on a flow (after it is recorded)
  manifest_tool.py refresh-fingerprint --out-dir tutorials --flow 03-add-user

  # register an accepted take (sha256, duration, script hash, date, sound, TTS)
  manifest_tool.py record --out-dir tutorials --flow 03-add-user --lang en --viewport desktop \
      [--sound on --tts-provider elevenlabs --tts-model <id> --tts-voice <name>]

  # update run: classify every flow as unchanged / changed / missing-sources
  manifest_tool.py diff --out-dir tutorials

  # version bump with dated changelog entries (manifest, CHANGELOG.md, flows/NN-slug.md)
  manifest_tool.py bump --out-dir tutorials --flow 03-add-user --level minor \
      --change "Users table gained a Status column (a0bfe15)" --rerecorded "en desktop take" \
      --run 20261209T143012Z--a0bfe15
"""
import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone


def now_z():
    """TIMESTAMPZ: ISO 8601 UTC, e.g. 2026-12-09T14:30:12Z."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
from pathlib import Path


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout.strip()
    return round(float(out), 3)


def git_commit(root):
    try:
        return subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return "no-git"


def fingerprint(sources, root="."):
    root = Path(root)
    files = set()
    for g in sources:
        matched = [p for p in root.glob(g) if p.is_file()]
        if not matched and (root / g).is_file():
            matched = [root / g]
        files.update(matched)
    h = hashlib.sha256()
    for p in sorted(files):
        h.update(str(p.relative_to(root)).encode())
        h.update(sha256(p).encode())
    return {"commit": git_commit(root), "contentHash": h.hexdigest(), "files": len(files)}


def load(out_dir):
    p = Path(out_dir) / "manifest.json"
    if not p.exists():
        raise SystemExit(f"{p} does not exist; create it from assets/templates/manifest.json")
    return p, json.loads(p.read_text(encoding="utf-8"))


def save(p, m):
    m["updatedAt"] = now_z()
    p.write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def find_flow(m, fid):
    base = fid[:-7] if fid.endswith("-mobile") else fid
    for f in m["flows"]:
        if f"{int(f['number']):02d}-{f['slug']}" == base:
            return f
    raise SystemExit(f"flow {fid} not in manifest")


def cmd_fingerprint(a):
    print(json.dumps(fingerprint(a.sources, a.root), indent=2))


def cmd_refresh(a):
    p, m = load(a.out_dir)
    f = find_flow(m, a.flow)
    f["fingerprint"] = fingerprint(f.get("sources", []), a.root)
    save(p, m)
    print(json.dumps(f["fingerprint"]))


def cmd_record(a):
    out = Path(a.out_dir)
    p, m = load(a.out_dir)
    f = find_flow(m, a.flow)
    rel = lambda x: str(Path(x).relative_to(out)) if str(x).startswith(str(out)) else str(x)  # noqa: E731
    video = out / "videos" / a.lang / f"{a.flow}.mp4"
    script = out / "scripts" / f"{a.flow}.{a.lang}.json"
    if not video.exists():
        raise SystemExit(f"missing {video}")
    entry = {
        "lang": a.lang,
        "viewport": a.viewport,
        "script": rel(script),
        "scriptHash": sha256(script),
        "video": rel(video),
        "sha256": sha256(video),
        "duration": duration(video),
        "recordedAt": now_z(),
        "sound": a.sound,
        "tts": None,
        "captions": f"captions/{a.lang}/{a.flow}.vtt",
        "guide": f"guides/{a.lang}/{a.flow}.md",
        "timings": f".work/timings/{a.lang}/{a.flow}.json",
        "stepScreenshots": f"screenshots/steps/{a.lang}/{a.flow}",
        "version": f.get("version", "1.0.0"),
    }
    if a.sound == "on":
        silent = out / "videos" / a.lang / f"{a.flow}.silent.mp4"
        if not silent.exists():
            raise SystemExit(f"SOUND=on but {silent} is missing")
        entry["silentVideo"] = rel(silent)
        entry["silentSha256"] = sha256(silent)
        entry["tts"] = {"provider": a.tts_provider, "model": a.tts_model, "voice": a.tts_voice, "language": a.lang}
    media = [x for x in f.setdefault("media", []) if not (x["lang"] == a.lang and x["viewport"] == a.viewport)]
    media.append(entry)
    f["media"] = sorted(media, key=lambda x: (x["lang"], x["viewport"]))
    save(p, m)
    print(json.dumps(entry, indent=2, ensure_ascii=False))


def cmd_diff(a):
    p, m = load(a.out_dir)
    out = Path(a.out_dir)
    rows = []
    for f in m["flows"]:
        fid = f"{int(f['number']):02d}-{f['slug']}"
        if f.get("status") == "retired":
            rows.append((fid, "retired", ""))
            continue
        now = fingerprint(f.get("sources", []), a.root)
        old = (f.get("fingerprint") or {}).get("contentHash")
        if now["files"] == 0:
            state = "missing-sources (feature removed? consider retiring)"
        elif old != now["contentHash"]:
            state = "changed"
        else:
            state = "unchanged"
        stale = []
        for md in f.get("media", []):
            sp = out / md["script"]
            if sp.exists() and sha256(sp) != md.get("scriptHash"):
                stale.append(f"{md['lang']}/{md['viewport']} script edited")
            vp = out / md["video"]
            if not vp.exists():
                stale.append(f"{md['lang']}/{md['viewport']} video missing")
            elif sha256(vp) != md.get("sha256"):
                stale.append(f"{md['lang']}/{md['viewport']} video hash mismatch")
        rows.append((fid, state, "; ".join(stale)))
    w = max(len(r[0]) for r in rows) if rows else 10
    for fid, state, note in rows:
        print(f"{fid:<{w}}  {state:<12} {note}")


def bump_version(v, level):
    ma, mi, pa = (int(x) for x in v.split("."))
    if level == "major":
        return f"{ma + 1}.0.0"
    if level == "minor":
        return f"{ma}.{mi + 1}.0"
    return f"{ma}.{mi}.{pa + 1}"


def cmd_bump(a):
    p, m = load(a.out_dir)
    f = find_flow(m, a.flow)
    old = f.get("version", "1.0.0")
    new = bump_version(old, a.level)
    f["version"] = new
    today = now_z()
    entry = {"date": today, "version": new, "level": a.level, "change": a.change, "rerecorded": a.rerecorded or "nothing",
             "run": a.run}
    f.setdefault("changelog", []).append(entry)
    save(p, m)
    fid = f"{int(f['number']):02d}-{f['slug']}"
    run = f" Run: [{a.run}](history/{a.run}/COMPARE.md)." if a.run else ""
    line = f"- {today} · {fid} {old} → {new} ({a.level}): {a.change}. Re-recorded: {a.rerecorded or 'nothing'}.{run}"
    cl = Path(a.out_dir) / "CHANGELOG.md"
    text = cl.read_text(encoding="utf-8") if cl.exists() else "# Changelog\n\n"
    cl.write_text(text.rstrip("\n") + "\n" + line + "\n", encoding="utf-8")
    fm = Path(a.out_dir) / "flows" / f"{fid}.md"
    if fm.exists():
        t = fm.read_text(encoding="utf-8")
        if "## Changelog" not in t:
            t = t.rstrip("\n") + "\n\n## Changelog\n"
        t = t.rstrip("\n") + "\n" + line + "\n"
        t = t.replace(f"**Version:** {old}", f"**Version:** {new}")
        fm.write_text(t, encoding="utf-8")
    print(line)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".", help="project root for source globs")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("fingerprint")
    s.add_argument("--sources", nargs="+", required=True)
    s = sub.add_parser("refresh-fingerprint")
    s.add_argument("--out-dir", required=True)
    s.add_argument("--flow", required=True)
    s = sub.add_parser("record")
    s.add_argument("--out-dir", required=True)
    s.add_argument("--flow", required=True, help="NN-slug, with -mobile for a mobile take")
    s.add_argument("--lang", required=True)
    s.add_argument("--viewport", choices=["desktop", "mobile"], required=True)
    s.add_argument("--sound", choices=["on", "off"], default="off")
    s.add_argument("--tts-provider")
    s.add_argument("--tts-model")
    s.add_argument("--tts-voice")
    s = sub.add_parser("diff")
    s.add_argument("--out-dir", required=True)
    s = sub.add_parser("bump")
    s.add_argument("--out-dir", required=True)
    s.add_argument("--flow", required=True)
    s.add_argument("--level", choices=["major", "minor", "patch"], required=True)
    s.add_argument("--change", required=True)
    s.add_argument("--rerecorded")
    s.add_argument("--run", help="history run id (history.py start), linked from the changelog")
    a = ap.parse_args()
    {"fingerprint": cmd_fingerprint, "refresh-fingerprint": cmd_refresh, "record": cmd_record,
     "diff": cmd_diff, "bump": cmd_bump}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
