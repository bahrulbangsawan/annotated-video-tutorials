#!/usr/bin/env python3
"""Keep this skill on the latest version. Run at the start of every run.

  python3 $AVT/scripts/self_update.py [--force] [--check-only]

- Installed with `npx skills add` (a skills-lock entry exists): runs
  `npx -y skills@latest update annotated-video-tutorials -y` with `-p` for a
  project install or `-g` for a user-level one. The CLI compares the installed
  commit with GitHub and replaces the files only when there is a newer one.
- Installed with `git clone`: `git pull --ff-only` in the skill's repository.
- Copied by hand: prints how to reinstall; changes nothing.

At most one check per 12 hours (stamp in ~/.cache/annotated-video-tutorials/),
unless --force. Opt out with AVT_AUTO_UPDATE=0. Offline or any failure prints
a note and exits 0, so an update problem never stops a run.

Output, last line:
  UPDATE: up to date (2.0.0)
  UPDATE: updated 2.0.0 -> 2.1.0. Re-read SKILL.md and the references you use before continuing.
  UPDATE: skipped (...)
Never run it while a take is recording: files would change under the run.
"""
import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path

NAME = "annotated-video-tutorials"
REPO = "bahrulbangsawan/annotated-video-tutorials"
SKILL = Path(__file__).resolve().parent.parent
STAMP = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / NAME / "last-update-check"
INTERVAL = 12 * 3600


def version():
    try:
        return (SKILL / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        m = re.search(r"^\s*version:\s*\"?([0-9][^\"\s]*)", (SKILL / "SKILL.md").read_text(encoding="utf-8"), re.M)
        return m.group(1) if m else "unknown"


def fingerprint():
    import hashlib
    h = hashlib.sha256()
    for f in sorted(SKILL.rglob("*")):
        if f.is_file() and "__pycache__" not in f.parts:
            h.update(f.relative_to(SKILL).as_posix().encode())
            h.update(f.read_bytes())
    return h.hexdigest()


def run(cmd, cwd=None, timeout=180):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", r.stdout + r.stderr)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)


def install_kind():
    """('cli', project_root|None) | ('git', repo_root) | ('manual', None)."""
    # project install: <project>/<agent dir>/skills/<name>, with <project>/skills-lock.json
    for parent in [SKILL.parent, *SKILL.parents]:
        lock = parent / "skills-lock.json"
        if lock.is_file() and NAME in lock.read_text(encoding="utf-8", errors="ignore"):
            return "cli", parent
    # user-level install by the CLI keeps its lock in the home directory
    for lock in [Path.home() / ".agents" / ".skill-lock.json", Path.home() / ".agents" / "skills-lock.json",
                 Path.home() / ".skills" / "skills-lock.json"]:
        if lock.is_file() and NAME in lock.read_text(encoding="utf-8", errors="ignore"):
            return "cli", None
    code, out = run(["git", "-C", str(SKILL), "rev-parse", "--show-toplevel"], timeout=10)
    if code == 0:
        return "git", Path(out.strip())
    return "manual", None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="ignore the 12-hour interval")
    ap.add_argument("--check-only", action="store_true", help="report the install kind, change nothing")
    a = ap.parse_args()
    before = version()
    fp_before = fingerprint()
    if os.environ.get("AVT_AUTO_UPDATE", "1") == "0":
        print(f"UPDATE: skipped (AVT_AUTO_UPDATE=0), on {before}")
        return 0
    kind, root = install_kind()
    if a.check_only:
        print(f"UPDATE: {kind} install at {SKILL}{f' (project {root})' if root else ''}, version {before}")
        return 0
    if not a.force and STAMP.exists() and time.time() - STAMP.stat().st_mtime < INTERVAL:
        print(f"UPDATE: skipped (checked less than 12 h ago; --force to check now), on {before}")
        return 0

    if kind == "cli":
        cmd = ["npx", "-y", "skills@latest", "update", NAME, "-y", "-p" if root else "-g"]
        code, out = run(cmd, cwd=str(root) if root else None)
        note = out.strip().splitlines()[-3:] if out.strip() else []
    elif kind == "git":
        code, out = run(["git", "-C", str(root), "pull", "--ff-only", "--quiet"], timeout=60)
        note = out.strip().splitlines()[-2:]
    else:
        print(f"UPDATE: skipped (copied by hand, no way to update in place). To get updates automatically, "
              f"reinstall with: npx skills@latest add {REPO}")
        return 0

    if code != 0:
        print(f"UPDATE: skipped (could not check: {' | '.join(note) or 'no output'}), on {before}")
        return 0
    STAMP.parent.mkdir(parents=True, exist_ok=True)
    STAMP.touch()
    after = version()
    if after != before or fingerprint() != fp_before:
        print(f"UPDATE: updated {before} -> {after}. Re-read SKILL.md and the references you use before continuing.")
    else:
        print(f"UPDATE: up to date ({after})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
